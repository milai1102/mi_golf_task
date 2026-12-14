"""站位偵測＋腳前方的球：離線驗證（issue #220，使用者 2026-12-14）。

每一桿（data/swing/truth/swings.json 的 hits）：
  1. 站姿那一格：擊球前 0.4–4 秒內，符合「準備擊球」（和網頁 stand.js 同一套條件：上身前傾、雙手低於髖部）、雙手最低的那一格。
  2. 推的球（比例）：兩腳中間往球那一側 bu 個站姿高度、比腳高 0.083 個站姿高度（和網頁 camera.js 同一套）。
  3. 找的球：在推的位置附近，找又白又圓、大小像一顆球的小點（網頁之後要用的做法）。
  4. 答案：站姿那一格有、擊球後 0.8 秒那一格不見了的白色小點（人和桿子的範圍除外），最靠近推的位置的那一個。
報每一桿：推的球、找的球離答案多遠（單位：站姿高度、畫面高），照球桿分類彙總。

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_check.py [--only 片段] [--jobs 8] [--dump 資料夾]
用原始影片（data/swing/<球桿>/raw/），解析度、格數照原檔。
"""
import glob, json, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
import mediapipe as mp

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL = os.path.join(ROOT, "reports/vendor/mediapipe/pose_landmarker_full.task")
SW = os.path.join(ROOT, "data/swing")
BALLU = {"driver": 0.63, "hybrid": 0.63, "iron": 0.52, "chip": 0.45, "mixed": 0.52, "noball": 0.52}


def raw_path(key):
    club, name = key.split("/", 1)
    c = [p for p in glob.glob(os.path.join(SW, club, "raw", name + ".*")) if not p.endswith(".json")]
    return c[0] if c else None


def frame_at(cap, fps, t):
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(round(t * fps))))
    ok, fr = cap.read()
    return fr if ok else None


def stand(lm, w, h):
    """和 stand.js 同一套條件；回傳 box（像素）、站姿高度、兩腳中間、雙手高度"""
    vis = lambda i: lm[i].visibility
    if min(vis(11), vis(12), vis(23), vis(24)) < 0.5 or max(vis(27), vis(28)) < 0.5:
        return None
    sx, sy = (lm[11].x + lm[12].x) / 2 * w, (lm[11].y + lm[12].y) / 2 * h
    hx, hy = (lm[23].x + lm[24].x) / 2 * w, (lm[23].y + lm[24].y) / 2 * h
    tilt = np.degrees(np.arctan2(abs(sx - hx), hy - sy))
    wy = max(lm[15].y, lm[16].y) * h
    if not (tilt > 12 and wy > sy + 0.6 * (hy - sy)):
        return None
    ids = [i for i in [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32] if vis(i) > 0.3]
    foot = [i for i in range(27, 33) if vis(i) > 0.3]
    fy = max(lm[i].y for i in foot) * h
    fx = np.mean([lm[i].x for i in foot]) * w
    top = min(lm[i].y for i in ids) * h
    hgt = fy - top
    y0 = top - hgt * 0.07
    xs = [lm[i].x * w for i in ids]
    return dict(box=[min(xs), max(xs), y0, fy], h=fy - y0, feet=[fx, fy], wy=wy, wr=[[lm[15].x * w, lm[15].y * h], [lm[16].x * w, lm[16].y * h]], hip=[hx, hy], sh=[sx, sy], hands=[(lm[15].x + lm[16].x) / 2 * w, (lm[15].y + lm[16].y) / 2 * h])


def blobs(gray, mask_bad, cx, cy, rad, dmin, dmax):
    """(cx,cy) 附近 rad 以內、比周圍亮、圓、直徑 dmin–dmax 的小點"""
    H, W = gray.shape
    x0, x1, y0, y1 = int(max(0, cx - rad)), int(min(W, cx + rad)), int(max(0, cy - rad)), int(min(H, cy + rad))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return []
    g = gray[y0:y1, x0:x1].astype(np.float32)
    k = max(3, int(dmax * 3) | 1)
    bg = cv2.medianBlur(gray[y0:y1, x0:x1], min(k, 255) if k % 2 else k + 1).astype(np.float32)
    top = (g - bg > 25) & (g > 150)
    if mask_bad is not None:
        top &= ~mask_bad[y0:y1, x0:x1]
    n, lab, st, cen = cv2.connectedComponentsWithStats(top.astype(np.uint8), 8)
    out = []
    for i in range(1, n):
        x, y, ww, hh, a = st[i]
        d = (ww + hh) / 2
        if not (dmin <= d <= dmax) or a < 0.5 * ww * hh or max(ww, hh) > 1.8 * min(ww, hh):
            continue
        px, py = cen[i][0] + x0, cen[i][1] + y0
        out.append(dict(x=float(px), y=float(py), d=float(d), bright=float(g[lab == i].mean())))
    return out


def shaft(gray, hands, feet_y, side, h):
    """從雙手往下找桿身：每個角度（往球那一側，離垂直 -15°–80°）一條射線，量線上每一點和兩側的明暗差，最像細線的那一條＝桿身；
    沿著它往外走，明暗差連續消失的地方＝桿身的末端（桿頭）。回傳 (末端, 角度, 分數)"""
    Hh, Ww = gray.shape
    g = cv2.GaussianBlur(gray, (3, 3), 0).astype(np.float32)
    k = max(2.0, 0.006 * h)
    L = max(10.0, feet_y - hands[1])
    def at(x, y):
        xi, yi = int(round(x)), int(round(y))
        return g[yi, xi] if 0 <= xi < Ww and 0 <= yi < Hh else np.nan
    def contrast(th, t):
        dx, dy = side * np.sin(th), np.cos(th)
        x, y = hands[0] + dx * t, hands[1] + dy * t
        c = at(x, y)
        a1, a2 = at(x + dy * k, y - dx * k), at(x - dy * k, y + dx * k)
        return abs(c - (a1 + a2) / 2) if not np.isnan(c + a1 + a2) else 0.0
    best = (0, 0, -1)
    for deg in np.arange(-15, 80, 1.5):
        th = np.radians(deg)
        Lt = L / max(0.2, np.cos(th))
        ts = np.arange(0.15 * Lt, 0.9 * Lt, max(1.5, Lt / 120))
        sc = float(np.median([contrast(th, t) for t in ts])) if len(ts) else 0
        if sc > best[2]:
            best = (th, Lt, sc)
    th, Lt, sc = best
    prof = [(t, contrast(th, t)) for t in np.arange(0.4 * Lt, 1.4 * Lt, max(1.0, Lt / 200))]
    thr = max(6.0, 0.4 * sc)
    end, miss = 0.4 * Lt, 0
    for t, c in prof:
        if c >= thr:
            end, miss = t, 0
        else:
            miss += 1
            if miss > 6:
                break
    dx, dy = side * np.sin(th), np.cos(th)
    return [hands[0] + dx * end, hands[1] + dy * end], float(np.degrees(th)), sc


def person_mask(r, shape, grow):
    if not r.segmentation_masks:
        return None
    m = (r.segmentation_masks[0].numpy_view()[..., 0] > 0.3).astype(np.uint8)
    m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST)
    return cv2.dilate(m, np.ones((grow, grow), np.uint8)) > 0


def run(job):
    try:
        return run1(job)
    except Exception as e:  # 一段出錯不要拖垮整組
        return [dict(key=job[0], club=job[0].split("/")[0], hit=None, why="出錯 " + str(e)[:80])]


def run1(job):
    key, info = job
    club = key.split("/")[0]
    p = raw_path(key)
    if not p:
        return []
    opt = mp.tasks.vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=MODEL),
                                                running_mode=mp.tasks.vision.RunningMode.IMAGE, output_segmentation_masks=True)
    cap = cv2.VideoCapture(p)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    rows = []
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as lm:
        def det(fr):
            r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
            return r, (stand(r.pose_landmarks[0], fr.shape[1], fr.shape[0]) if r.pose_landmarks else None)
        for th in info.get("hits", []):
            # 站姿那一格（第二版）：擊球前 0.3–5 秒裡，「站好、雙手 0.5 秒以上幾乎不動」的最後一段的最後一格＝起桿前；和網頁「站穩才算」同一個意思
            seq = []
            for t in np.arange(max(0, th - 5.0), th - 0.3, 0.1):
                fr = frame_at(cap, fps, t)
                if fr is None:
                    continue
                r, s = det(fr)
                seq.append((t, fr, s, r))
            best, run = None, []
            for it in seq:
                s = it[2]
                if s and run and np.hypot(s["hands"][0] - run[-1][2]["hands"][0], s["hands"][1] - run[-1][2]["hands"][1]) < 0.03 * s["h"]:
                    run.append(it)
                else:
                    run = [it] if s else []
                if len(run) >= 5:
                    best = run[-1]
            row = dict(key=key, club=club, hit=th, w=0, H=0)
            if not best:
                rows.append(dict(row, why="沒有站姿"))
                continue
            t, fr, s, r = best
            H, W = fr.shape[:2]
            row.update(w=W, H=H, t_addr=round(float(t), 2), h=s["h"] / H)
            hand = 1 if s["hands"][0] >= s["feet"][0] else -1  # 球在手的那一側
            bu = BALLU.get(club, 0.52)
            pred = [s["feet"][0] + hand * bu * s["h"], s["feet"][1] - 0.083 * s["h"]]
            dball = s["h"] * 0.029  # 球的直徑約站姿高度的 3%
            gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            pm = person_mask(r, gray.shape, max(3, int(dball * 2)))
            # 答案：站姿那一格、擊球前 0.25 秒都在原地（亮），擊球後 0.5、1.2 秒都不見了（暗）的白點；兩個以上符合＝看不清楚，不打分數
            truth, amb = None, 0
            fb, fa1, fa2 = frame_at(cap, fps, th - 0.25), frame_at(cap, fps, th + 0.5), frame_at(cap, fps, th + 1.2)
            if "--notruth" not in sys.argv and fb is not None and fa1 is not None and fa2 is not None:
                bad = pm
                for f2 in (fa1, fa2):
                    r2, _ = det(f2)
                    m2 = person_mask(r2, gray.shape, max(3, int(dball * 2)))
                    if m2 is not None:
                        bad = m2 if bad is None else (bad | m2)
                gb, g1, g2 = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in (fb, fa1, fa2)]
                cand = blobs(gray, bad, pred[0], pred[1], s["h"] * 0.9, dball * 0.35, dball * 3)
                rr = lambda g, c: float(g[max(0, int(c["y"]) - 1):int(c["y"]) + 2, max(0, int(c["x"]) - 1):int(c["x"]) + 2].mean())
                ok = [c for c in cand if rr(gb, c) > c["bright"] - 25 and rr(g1, c) < c["bright"] - 40 and rr(g2, c) < c["bright"] - 40]
                amb = len(ok)
                if len(ok) == 1:
                    truth = ok[0]
            row["n_truth"] = amb
            # 找的球：推的位置附近最像球的（不看擊球後）
            end, ang, ssc = shaft(gray, s["hands"], s["feet"][1], hand, s["h"])
            row.update(club_end=[round(end[0] / W, 4), round(end[1] / H, 4)], shaft_deg=round(ang, 1), shaft_sc=round(ssc, 1))
            # 找的球（第二版）：桿頭（桿身末端）附近 0.18 個站姿高度內、最靠近桿頭的白點；沒有就退回推的位置附近
            cand = blobs(gray, pm, end[0], end[1], s["h"] * 0.18, dball * 0.35, dball * 3)
            found = min(cand, key=lambda c: np.hypot(c["x"] - end[0], c["y"] - end[1]) / s["h"] + abs(np.log(c["d"] / dball)) * 0.05) if cand else None
            if not cand:
                cand = blobs(gray, pm, pred[0], pred[1], s["h"] * 0.5, dball * 0.35, dball * 3)
                found = min(cand, key=lambda c: np.hypot(c["x"] - pred[0], c["y"] - pred[1]) / s["h"] + abs(np.log(c["d"] / dball)) * 0.1) if cand else None
                row["found_by"] = "pred" if found else None
            else:
                row["found_by"] = "club"
            row.update(hands=[round(s['hands'][0] / W, 4), round(s['hands'][1] / H, 4)], hip=[round(s['hip'][0] / W, 4), round(s['hip'][1] / H, 4)], pred=[round(pred[0] / W, 4), round(pred[1] / H, 4)], feet=[round(s["feet"][0] / W, 4), round(s["feet"][1] / H, 4)],
                       truth=[round(truth["x"] / W, 4), round(truth["y"] / H, 4)] if truth else None,
                       found=[round(found["x"] / W, 4), round(found["y"] / H, 4)] if found else None, ncand=len(cand))
            if truth:
                e = lambda q: float(np.hypot(q[0] - truth["x"], q[1] - truth["y"]) / s["h"])
                row["err_pred"] = round(e(pred), 3)
                row["err_found"] = round(e([found["x"], found["y"]]), 3) if found else None
            if "--dump" in sys.argv:
                d = sys.argv[sys.argv.index("--dump") + 1]
                os.makedirs(d, exist_ok=True)
                im = fr.copy()
                b = [int(v) for v in s["box"]]
                cv2.ellipse(im, ((b[0] + b[1]) // 2, (b[2] + b[3]) // 2), (int((b[1] - b[0]) / 2 * 1.25), int((b[3] - b[2]) / 2 * 1.12)), 0, 0, 360, (155, 255, 124), 4)
                cv2.circle(im, (int(pred[0]), int(pred[1])), int(dball * 3), (255, 255, 255), 3)
                cv2.line(im, (int(s["hands"][0]), int(s["hands"][1])), (int(end[0]), int(end[1])), (255, 120, 0), 2)
                if found:
                    cv2.circle(im, (int(found["x"]), int(found["y"])), int(dball * 1.5), (0, 200, 255), 3)
                if truth:
                    cv2.circle(im, (int(truth["x"]), int(truth["y"])), int(dball * 2.2), (0, 0, 255), 2)
                cv2.imwrite(os.path.join(d, f"{key.replace('/', '__')}_{th:.2f}.jpg"), cv2.resize(im, (W * 720 // max(W, H), H * 720 // max(W, H))))
            rows.append(row)
    cap.release()
    return rows


if __name__ == "__main__":
    S = json.load(open(os.path.join(SW, "truth/swings.json")))
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    jobs = [(k, v) for k, v in S.items() if "/" in k and isinstance(v, dict) and v.get("hits") and (not only or only in k)]
    n = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 6
    with Pool(n) as pool:
        rows = [r for rs in pool.map(run, jobs, chunksize=1) for r in rs]
    out = os.path.join(SW, "eval/stand_ball.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(rows, open(out, "w"), ensure_ascii=False, indent=0)
    print(f"{'球桿':8}{'桿數':>5}{'有站姿':>7}{'有答案':>7}{'推的誤差中位':>12}{'推<0.1':>8}{'找到':>6}{'找的<0.05':>10}")
    for c in sorted(set(r["club"] for r in rows)) + ["全部"]:
        R = [r for r in rows if c == "全部" or r["club"] == c]
        A = [r for r in R if "pred" in r]
        T = [r for r in A if r.get("truth")]
        ep = [r["err_pred"] for r in T]
        ef = [r["err_found"] for r in T if r.get("err_found") is not None]
        print(f"{c:8}{len(R):>5}{len(A):>7}{len(T):>7}{(np.median(ep) if ep else float('nan')):>12.3f}{sum(e < 0.1 for e in ep):>8}{len(ef):>6}{sum(e < 0.05 for e in ef):>10}")
    print("誤差單位：站姿高度。答案＝擊球後不見的白點；推＝身高比例；找＝推的位置附近最像球的白點。結果：", out)
