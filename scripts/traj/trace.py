"""痕跡圖：擊球後每一格的殘差取最大、照時間上色（紅→黃→綠→藍），疊在擊球前那一格上；用眼睛看球留下多少痕跡。
用法：python scripts/traj/trace.py 輸出資料夾 [--only 片段] [--t1 2.5]"""
import sys, os, cv2, numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
a = sys.argv; OUTD = a[1]; T1 = float(a[a.index("--t1") + 1]) if "--t1" in a else 2.5
def run(f):
    G, ts, bg, m = load(f); H, W = G.shape[1:]; mx = np.zeros((H, W), np.float32); tt = np.zeros((H, W), np.float32)
    for i in range(len(G)):
        if ts[i] < 0.0 or ts[i] > T1: continue
        r = np.abs(resid(G, i)).astype(np.float32); r = cv2.GaussianBlur(r, (0, 0), 1.0); k = r > mx; mx[k] = r[k]; tt[k] = ts[i]
    hsv = np.zeros((H, W, 3), np.uint8); hsv[..., 0] = np.clip(tt / T1 * 120, 0, 120); hsv[..., 1] = 255; hsv[..., 2] = np.clip((mx - 6) * 14, 0, 255); col = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    out = cv2.addWeighted(bg, 0.45, col, 1.0, 0)
    if m["ball"]: cv2.circle(out, (int(m["ball"][0]), int(m["ball"][1])), 14, (255, 255, 255), 2)
    k = 960 / H; out = cv2.resize(out, (int(W * k), 960)); cv2.putText(out, os.path.basename(f)[:-4][-46:], (4, 18), 0, 0.5, (255, 255, 255), 1)
    cv2.imwrite(os.path.join(OUTD, os.path.basename(f)[:-4] + ".jpg"), out, [1, 88]); return f
if __name__ == "__main__":
    os.makedirs(OUTD, exist_ok=True)
    with Pool(8) as P:
        for r in P.imap_unordered(run, files(a[a.index("--only") + 1] if "--only" in a else None)): pass
