"""量每段影片裡人站著時有多高（佔畫面高的比例），和錄影時設定的目標距離（MIsw.aim.d）對照（issue #220）。
用網頁同一個姿勢模型（reports/vendor/mediapipe/pose_landmarker_full.task）的分割遮罩，每 0.5 秒取一格，
只留「站姿（準備擊球）」的格子：兩腳踝都在、雙手併在一起而且低於髖部、上身前傾 15° 以上；
取遮罩上下緣的距離（網頁人形 SILP 的高度就是站姿的高度），報中位數。

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/measure_person.py 影片… > 輸出.tsv
"""
import json, os, re, sys
import cv2
import numpy as np
import mediapipe as mp

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL = os.path.join(ROOT, "reports/vendor/mediapipe/pose_landmarker_full.task")


def aim(path):
    with open(path, "rb") as f:
        b = f.read(4 << 20)
    m = re.search(rb'"aim":(\{[^}]*\}|null)', b)
    try:
        return json.loads(m.group(1)) if m else None
    except Exception:
        return None


def measure(path, step=0.5):
    opt = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=MODEL),
        running_mode=mp.tasks.vision.RunningMode.IMAGE, output_segmentation_masks=True)
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    hs, foot = [], []
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as lm:
        for i in range(0, n, max(1, int(round(fps * step)))):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, fr = cap.read()
            if not ok:
                break
            r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
            if not r.pose_landmarks:
                continue
            L = r.pose_landmarks[0]
            la, ra, lw, rw = L[27], L[28], L[15], L[16]
            if min(la.visibility, ra.visibility, lw.visibility, rw.visibility) < 0.5:
                continue
            sx, sy = (L[11].x + L[12].x) / 2 * w, (L[11].y + L[12].y) / 2 * h
            hx, hy = (L[23].x + L[24].x) / 2 * w, (L[23].y + L[24].y) / 2 * h
            tilt = np.degrees(np.arctan2(abs(sx - hx), hy - sy))
            hands_low = min(lw.y, rw.y) * h > hy and np.hypot((lw.x - rw.x) * w, (lw.y - rw.y) * h) < 0.25 * (hy - sy + 1e-6) * 2
            if not (hands_low and tilt > 15):
                continue
            m = r.segmentation_masks[0].numpy_view()[..., 0] > 0.5
            rows = np.where(m.any(axis=1))[0]
            if len(rows) < 10:
                continue
            hs.append((rows[-1] - rows[0]) / m.shape[0])
            foot.append(rows[-1] / m.shape[0])
    cap.release()
    return w, h, fps, hs, foot


if __name__ == "__main__":
    print("video\td_yd\tw\th\tfps\tframes\theight_med\theight_p25\theight_p75\tfoot_med")
    for p in sys.argv[1:]:
        a = aim(p)
        w, h, fps, hs, foot = measure(p)
        q = np.percentile(hs, [50, 25, 75]) if hs else [float("nan")] * 3
        print(f"{os.path.basename(p)}\t{a.get('d') if a else ''}\t{w}\t{h}\t{fps:.0f}\t{len(hs)}\t{q[0]:.3f}\t{q[1]:.3f}\t{q[2]:.3f}\t{np.median(foot) if foot else float('nan'):.3f}", flush=True)
