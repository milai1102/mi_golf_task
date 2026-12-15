"""每一桿在幾個時間點的骨架（站姿、擊球後 0.15／0.4／0.8／1.3／2.0／3.0 秒），用來把人身上的候選點去掉。存 data/swing/eval/traj_pose/<名稱>.json
用法：python scripts/traj/pose.py"""
import sys, os, json, cv2, numpy as np, mediapipe as mp
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../ball_model")); from stand_ball_check import MODEL
OUT = os.path.join(SW, "eval/traj_pose"); TT = [-0.3, 0.15, 0.4, 0.8, 1.3, 2.0, 3.0]
def run(f):
    o = os.path.join(OUT, os.path.basename(f)[:-4] + ".json")
    if os.path.exists(o): return o
    z = np.load(f, allow_pickle=True); g = z["g"]; m = json.loads(str(z["meta"])); ts = z["ts"] - m["hit"]; H, W = g.shape[1:]; out = []
    opt = mp.tasks.vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=MODEL), running_mode=mp.tasks.vision.RunningMode.IMAGE)
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as L:
        for t in TT:
            i = int(np.abs(ts - t).argmin()); rgb = cv2.cvtColor(g[i], cv2.COLOR_GRAY2RGB); r = L.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            if r.pose_landmarks: out.append(dict(t=float(ts[i]), lm=[[round(p.x * W, 1), round(p.y * H, 1), round(p.visibility, 2)] for p in r.pose_landmarks[0]]))
    json.dump(out, open(o, "w")); return o
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(8) as P:
        for r in P.imap_unordered(run, files()): pass
    print(len(os.listdir(OUT)))
