"""站位偵測＋腳前方的球：把每一桿要用的畫面存成快取，之後調找球的方法時幾秒鐘就能重新打分數（不用每次解碼影片）。

每一桿（data/swing/truth/swings.json 的 hits）存一個 npz（data/swing/eval/stand_cache/<球桿>__<名稱>__<擊球秒數>.npz）：
  addr  站姿那一格（起桿前最後一段站穩、雙手不動的最後一格）
  pre   擊球前 0.2 秒；post1 擊球後 0.5 秒；post2 擊球後 1.0 秒
  每一格只存球附近：以「身高比例推的位置」為中心、邊長 1.8 個站姿高度的原解析度方塊；四格同一個位置
  m_*   每一格的人形遮罩（同一塊）
  meta  JSON：站姿高度、雙手、兩腳中間、球在哪一側、推的位置、方塊左上角、原畫面大小、肩、髖

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_cache.py [--only 片段] [--jobs 8]
"""
import json, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
import mediapipe as mp

sys.path.insert(0, os.path.dirname(__file__))
from stand_ball_check import raw_path, frame_at, SW, MODEL, BALLU

OUT = os.path.join(SW, "eval/stand_cache")


def pose_info(lm, w, h):
    vis = lambda i: lm[i].visibility
    if min(vis(11), vis(12), vis(23), vis(24)) < 0.5 or max(vis(27), vis(28)) < 0.5:
        return None
    sx, sy = (lm[11].x + lm[12].x) / 2 * w, (lm[11].y + lm[12].y) / 2 * h
    hx, hy = (lm[23].x + lm[24].x) / 2 * w, (lm[23].y + lm[24].y) / 2 * h
    tilt = np.degrees(np.arctan2(abs(sx - hx), hy - sy))
    hands = [(lm[15].x + lm[16].x) / 2 * w, (lm[15].y + lm[16].y) / 2 * h]
    ids = [i for i in [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32] if vis(i) > 0.3]
    foot = [i for i in range(27, 33) if vis(i) > 0.3]
    fy = max(lm[i].y for i in foot) * h
    fx = float(np.mean([lm[i].x for i in foot]) * w)
    top = min(lm[i].y for i in ids) * h
    y0 = top - (fy - top) * 0.07
    return dict(stance=bool(tilt > 12 and hands[1] > sy + 0.6 * (hy - sy)), tilt=float(tilt), hands=hands, feet=[fx, fy], h=float(fy - y0), sh=[sx, sy], hip=[hx, hy])


def run(job):
    key, info = job
    try:
        return run1(key, info)
    except Exception as e:
        return [dict(key=key, why="出錯 " + str(e)[:100])]


def run1(key, info):
    club = key.split("/")[0]
    p = raw_path(key)
    if not p:
        return [dict(key=key, why="沒有原檔")]
    opt = mp.tasks.vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=MODEL),
                                                running_mode=mp.tasks.vision.RunningMode.IMAGE, output_segmentation_masks=True)
    cap = cv2.VideoCapture(p)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    out = []
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as lm:
        def det(fr):
            r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
            s = pose_info(r.pose_landmarks[0], fr.shape[1], fr.shape[0]) if r.pose_landmarks else None
            m = None
            if r.segmentation_masks:
                m = cv2.resize(r.segmentation_masks[0].numpy_view()[..., 0], (fr.shape[1], fr.shape[0]))
            return s, m
        for th in info.get("hits", []):
            seq = []
            for t in np.arange(max(0, th - 5.0), th - 0.25, 0.1):
                fr = frame_at(cap, fps, t)
                if fr is None:
                    continue
                s, m = det(fr)
                seq.append((t, fr, s, m))
            # 站姿那一格：站好（前傾、雙手低於髖部）、雙手 0.8 秒以上幾乎不動的最後一段的最後一格；找不到就用離擊球最近、站好的那一格
            best, run_ = None, []
            for it in seq:
                s = it[2]
                ok = s and s["stance"]
                if ok and run_ and np.hypot(s["hands"][0] - run_[-1][2]["hands"][0], s["hands"][1] - run_[-1][2]["hands"][1]) < 0.03 * s["h"]:
                    run_.append(it)
                else:
                    run_ = [it] if ok else []
                if len(run_) >= 8:  # 和網頁一樣要站穩 0.8 秒以上（切球上桿慢，0.3 秒不動會把上桿當成站好，2026-12-14 晚上）
                    best = run_[-1]
            how = "穩"
            if best is None:
                st = [it for it in seq if it[2] and it[2]["stance"]]
                best = st[-1] if st else None
                how = "最後站姿"
            if best is None:
                out.append(dict(key=key, club=club, hit=th, why="沒有站姿"))
                continue
            t, fr, s, m = best
            H, W = fr.shape[:2]
            side = 1 if s["hands"][0] >= s["feet"][0] else -1
            pred = [s["feet"][0] + side * BALLU.get(club, 0.52) * s["h"], s["feet"][1] - 0.083 * s["h"]]
            S = int(1.8 * s["h"])
            x0, y0 = int(pred[0] - S / 2), int(pred[1] - S * 0.55)
            def crop(img, fill=0):
                pad = S + 2
                big = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=fill)
                return big[y0 + pad:y0 + pad + S, x0 + pad:x0 + pad + S].copy()
            arrs = dict(addr=crop(fr), m_addr=crop(m if m is not None else np.zeros((H, W), np.float32)).astype(np.float16))
            for name, dt in (("pre", -0.2), ("post1", 0.5), ("post2", 1.0)):
                f2 = frame_at(cap, fps, th + dt)
                if f2 is None:
                    f2 = np.zeros_like(fr)
                    m2 = np.zeros((H, W), np.float32)
                else:
                    _, m2 = det(f2)
                    m2 = m2 if m2 is not None else np.zeros((H, W), np.float32)
                arrs[name] = crop(f2)
                arrs["m_" + name] = crop(m2).astype(np.float16)
            meta = dict(key=key, club=club, hit=th, t_addr=round(float(t), 2), how=how, W=W, H=H, x0=x0, y0=y0, S=S, side=side,
                        h=s["h"], hands=s["hands"], feet=s["feet"], sh=s["sh"], hip=s["hip"], pred=pred, tilt=s["tilt"])
            name = f"{key.replace('/', '__')}__{th:.2f}.npz"
            np.savez_compressed(os.path.join(OUT, name), meta=json.dumps(meta), **arrs)
            out.append(dict(meta, file=name))
    cap.release()
    return out


if __name__ == "__main__":
    S = json.load(open(os.path.join(SW, "truth/swings.json")))
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    jobs = [(k, v) for k, v in S.items() if "/" in k and isinstance(v, dict) and v.get("hits") and (not only or only in k)]
    n = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 8
    os.makedirs(OUT, exist_ok=True)
    with Pool(n) as pool:
        rows = [r for rs in pool.map(run, jobs, chunksize=1) for r in rs]
    json.dump(rows, open(os.path.join(OUT, "index.json"), "w"), ensure_ascii=False, indent=0)
    import collections
    print(len(rows), "桿", collections.Counter(r.get("why", r.get("how")) for r in rows))
