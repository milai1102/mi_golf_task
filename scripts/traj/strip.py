"""驗證條：把一條軌跡上的點逐格放大（上排原畫面、下排和背景的差），用眼睛確認那裡是不是一顆球。
用法：python scripts/traj/strip.py fit.json所在資料夾 輸出前綴"""
import sys, os, json, cv2, numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
D = sys.argv[1]; N = 8; R = 20; Z = 64
def run(r):
    lab = np.zeros((2 * Z, 150, 3), np.uint8); f = r["file"]; cv2.putText(lab, f[:6], (2, 14), 0, 0.42, (255, 255, 255), 1); cv2.putText(lab, f[-24:-4], (2, 30), 0, 0.36, (255, 255, 255), 1)
    cv2.putText(lab, "n%d>%d v%.0f/%s" % (r.get("n", 0), r.get("n2", 0), r.get("val", 0), r.get("null", "-")), (2, 50), 0, 0.38, (0, 255, 255), 1); cv2.putText(lab, "%s sp%.2f t%.2f-%.2f" % (r.get("grade", "-"), r.get("span", 0), r.get("t0", 0), r.get("t1", 0)), (2, 66), 0, 0.38, (0, 255, 255), 1)
    row = np.zeros((2 * Z, N * Z, 3), np.uint8)
    if r.get("ok") and r.get("pts"):
        G, ts, bg, m = load(os.path.join(CACHE, f)); pts = r["pts"]; sel = [pts[int(round(i))] for i in np.linspace(0, len(pts) - 1, min(N, len(pts)))]; pre = np.median(G[ts < -0.25][-8:], axis=0)
        for k, q in enumerate(sel):
            t, x, y = q[:3]
            i = int(np.abs(ts - t).argmin()); x0, y0 = int(x) - R, int(y) - R; pad = np.pad(G[i], R + 2, mode="edge"); a = pad[y0 + R + 2:y0 + 3 * R + 2, x0 + R + 2:x0 + 3 * R + 2].astype(np.float32); pp = np.pad(pre, R + 2, mode="edge")[y0 + R + 2:y0 + 3 * R + 2, x0 + R + 2:x0 + 3 * R + 2]
            lo, hi = a.min(), a.max(); a8 = ((a - lo) / max(hi - lo, 25) * 255).astype(np.uint8); d8 = np.clip(128 + (a - pp) * 5, 0, 255).astype(np.uint8)
            row[:Z, k * Z:(k + 1) * Z] = cv2.cvtColor(cv2.resize(a8, (Z, Z), interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR); row[Z:, k * Z:(k + 1) * Z] = cv2.cvtColor(cv2.resize(d8, (Z, Z), interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR); cv2.putText(row, "%.2f" % t, (k * Z + 2, 10), 0, 0.3, (0, 255, 0), 1)
    return f, np.hstack([lab, row])
if __name__ == "__main__":
    Rr = sorted(json.load(open(os.path.join(D, "track.json") if os.path.exists(os.path.join(D, "track.json")) else os.path.join(D, "fit.json"))), key=lambda r: r["file"]); only = sys.argv[3] if len(sys.argv) > 3 else None
    if only: Rr = [r for r in Rr if only in r["file"]]
    with Pool(6) as P: out = dict(P.map(run, Rr))
    ims = [out[r["file"]] for r in Rr]; per = 14
    for s in range(0, len(ims), per):
        ch = ims[s:s + per]; ch += [np.zeros_like(ch[0])] * (per - len(ch)); cv2.imwrite("%s_%02d.jpg" % (sys.argv[2], s // per), np.hstack([np.vstack(ch[:7]), np.vstack(ch[7:])]), [1, 85])
    print(len(ims))
