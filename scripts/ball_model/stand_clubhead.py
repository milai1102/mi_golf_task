"""站好那一格：順著桿身從雙手往下找到盡頭（桿頭），球＝緊貼桿頭的白點（沒有就用桿頭）。

使用者 2026-12-14：室內滿地都是球，要找的不是球，是「球和桿頭在一起的東西」；球記號框得到球就算對。
讀 stand_cache 的 meta（哪一桿、站好的時間），回原始影片取整張畫面重新算（快取的方塊會切掉腳下方的桿頭）。

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_clubhead.py 輸出資料夾 [--jobs 12]
輸出：每一桿一張小圖（以腳為原點、每 0.1 個身高一格），result.json
"""
import glob, json, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
import mediapipe as mp

sys.path.insert(0, os.path.dirname(__file__))
from stand_ball_check import raw_path, frame_at, MODEL
from stand_ball_cache import pose_info
import stand_ball_score as S

R_MARK = 0.05  # 球記號的半徑（站姿高度）


def trace(g, person, hands, side, h):
    """桿身＝一條比兩側周圍的紋理明顯強的細線（亮暗都可以）。先掃角度，再順著走到斷掉超過 0.06 個身高的地方"""
    H, W = g.shape
    hx, hy = hands
    k = max(2.0, 0.006 * h)

    def lv(x, y, nx, ny, o):
        x2, y2 = x + nx * o, y + ny * o
        xa, ya, xb, yb = x2 + nx * k, y2 + ny * k, x2 - nx * k, y2 - ny * k
        if not (0 <= min(xa, xb, x2) and max(xa, xb, x2) < W - 1 and 0 <= min(ya, yb, y2) and max(ya, yb, y2) < H - 1):
            return None
        return abs(g[int(y2), int(x2)] - (g[int(ya), int(xa)] + g[int(yb), int(xb)]) / 2)

    def resp(x, y, nx, ny, o=0.0):
        """這一點的線條強度 ÷ 兩側 3k、5k 外的紋理強度"""
        c = lv(x, y, nx, ny, o)
        if c is None:
            return None
        bg = [lv(x, y, nx, ny, o + s_ * k) for s_ in (-5, -3, 3, 5)]
        bg = [b for b in bg if b is not None]
        if not bg:
            return None
        return c / (np.mean(bg) + 4.0)

    def score(deg):
        th = np.radians(deg)
        dx, dy = side * np.sin(th), np.cos(th)
        nx, ny = dy, -dx
        v = []
        for t in np.arange(0.08 * h, 0.5 * h, 1.0):
            x, y = hx + dx * t, hy + dy * t
            if not (0 <= x < W and 0 <= y < H) or person[int(y), int(x)]:
                continue
            r = resp(x, y, nx, ny)
            if r is not None:
                v.append(r)
        if len(v) < 0.06 * h:
            return -1
        return float(np.percentile(v, 40))

    degs = np.arange(-20, 80, 1.0)
    sc = [score(d) for d in degs]
    i = int(np.argmax(sc))
    best, bs = degs[i], sc[i]
    for d in np.arange(best - 1, best + 1.01, 0.25):
        s_ = score(d)
        if s_ > bs:
            best, bs = d, s_
    if bs <= 0:
        return None
    th = np.radians(best)
    dx, dy = side * np.sin(th), np.cos(th)
    nx, ny = dy, -dx
    gap = max(6, 0.06 * h)
    off, last_good, miss, out = 0.0, None, 0, False
    for t in np.arange(0.08 * h, 1.8 * h, 1.0):
        x, y = hx + dx * t, hy + dy * t
        if not (0 <= x < W and 0 <= y < H):
            out = miss < gap
            break
        if person[int(y), int(x)]:
            continue
        bo, bv = off, -1
        for o in np.arange(off - 1.0, off + 1.01, 0.5):
            r = resp(x, y, nx, ny, o)
            if r is not None and r > bv:
                bo, bv = o, r
        if bv >= 2.0:
            off = 0.8 * off + 0.2 * bo
            last_good, miss = (x + nx * off, y + ny * off), 0
        else:
            miss += 1
            if miss > gap:
                break
    if last_good is None:
        return None
    return dict(deg=float(best), score=bs, end=list(last_good), out=out)


def white_near(fr, person, p, h):
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    db = h * 0.029
    x0, y0 = int(max(0, p[0] - 0.12 * h)), int(max(0, p[1] - 0.12 * h))
    x1, y1 = int(min(g.shape[1], p[0] + 0.12 * h)), int(min(g.shape[0], p[1] + 0.12 * h))
    if x1 - x0 < 5 or y1 - y0 < 5:
        return None
    sub = g[y0:y1, x0:x1]
    kk = max(5, int(db * 4) | 1)
    on = (sub - cv2.blur(sub, (kk, kk)) > 18) & (sub > 120) & ~person[y0:y1, x0:x1]
    cs = S.comps(on, db * 0.4, db * 2.2)
    best = None
    for c in cs:
        x, y = c["x"] + x0, c["y"] + y0
        dd = np.hypot(x - p[0], y - p[1])
        if dd < 0.08 * h and (best is None or dd < best[2]):
            best = (x, y, dd)
    return best and [best[0], best[1]]


def run(job):
    n, f = job
    m = S.load(f)["meta"]
    opt = mp.tasks.vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=MODEL),
                                                running_mode=mp.tasks.vision.RunningMode.IMAGE, output_segmentation_masks=True)
    cap = cv2.VideoCapture(raw_path(m["key"]))
    fr = frame_at(cap, cap.get(5), m["t_addr"])
    cap.release()
    H, W = fr.shape[:2]
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as lm:
        r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
    if not r.pose_landmarks:
        return dict(n=n, f=f, err="沒有人")
    s = pose_info(r.pose_landmarks[0], W, H) or dict(hands=m["hands"], feet=m["feet"], h=m["h"])
    h, side = s["h"], (1 if s["hands"][0] >= s["feet"][0] else -1)
    mask = r.segmentation_masks[0].numpy_view() > 0.4
    db = int(max(3, h * 0.012))
    person = cv2.dilate(mask.astype(np.uint8), np.ones((db, db), np.uint8)) > 0
    g = cv2.GaussianBlur(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (3, 3), 0).astype(np.float32)
    tr = trace(g, person, s["hands"], side, h)
    ball = None
    if tr and not tr["out"]:
        ball = white_near(fr, person, tr["end"], h) or tr["end"]
    res = dict(n=n, f=f, club=m["club"], key=m["key"], hit=m["hit"], h=h, side=side, feet=s["feet"], hands=s["hands"], tr=tr, ball=ball)
    # 小圖
    fx, fy = s["feet"]
    img = fr.copy()
    if tr:
        cv2.line(img, tuple(int(v) for v in s["hands"]), tuple(int(v) for v in tr["end"]), (0, 255, 255), max(1, int(h * 0.004)))
    if ball:
        cx, cy, rr = ball[0], ball[1], R_MARK * h
        lw = max(2, int(h * 0.009))
        for col, w in (((0, 0, 0), lw + 3), ((255, 255, 255), lw)):
            cv2.circle(img, (int(cx), int(cy)), int(rr), col, w, cv2.LINE_AA)
            for ax, ay in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                cv2.line(img, (int(cx + ax * rr * 0.7), int(cy + ay * rr * 0.7)), (int(cx + ax * rr * 1.35), int(cy + ay * rr * 1.35)), col, w, cv2.LINE_AA)
    if side < 0:
        img = img[:, ::-1].copy(); fx = W - fx
    X0, X1, Y0, Y1 = -0.2, 0.9, -0.5, 0.45
    sc = 400 / ((X1 - X0) * h)
    M = np.float32([[sc, 0, -(fx + X0 * h) * sc], [0, sc, -(fy + Y0 * h) * sc]])
    cell = cv2.warpAffine(img, M, (400, int((Y1 - Y0) * h * sc)), flags=cv2.INTER_AREA, borderValue=(60, 0, 60))
    t = "#%d %s%s" % (n, m["club"], " OUT" if tr and tr["out"] else (" NO" if not tr else ""))
    cv2.putText(cell, t, (8, 22), 0, 0.65, (0, 0, 0), 3); cv2.putText(cell, t, (8, 22), 0, 0.65, (255, 255, 255), 1)
    res["cell"] = cell
    return res


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 12
    fs = sorted(glob.glob(os.path.join(S.CACHE, "*.npz")))
    with Pool(jobs) as p:
        rs = sorted(p.map(run, list(enumerate(fs))), key=lambda r: r["n"])
    cells = [r.pop("cell") for r in rs if "cell" in r]
    json.dump(rs, open(os.path.join(out, "result.json"), "w"), ensure_ascii=False, default=float, indent=0)
    Hc = max(c.shape[0] for c in cells)
    cells = [cv2.copyMakeBorder(c, 0, Hc - c.shape[0], 0, 4, cv2.BORDER_CONSTANT) for c in cells]
    for k in range(0, len(cells), 12):
        p = cells[k:k + 12]; p += [np.zeros_like(cells[0])] * (12 - len(p))
        cv2.imwrite(os.path.join(out, "c%02d.jpg" % (k // 12)), np.vstack([np.hstack(p[j:j + 4]) for j in range(0, 12, 4)]))
    print(len(rs), "out", sum(1 for r in rs if r.get("tr") and r["tr"]["out"]), "none", sum(1 for r in rs if not r.get("tr")))
