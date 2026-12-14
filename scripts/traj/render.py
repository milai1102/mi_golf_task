"""把結果畫成給人看的圖：紅色實線＝量到的那一段（起點 → 最後看到球的地方，平滑過），紅色虛線＝模型往後預測的。
每一類球桿排成一張總表。用法：python scripts/traj/render.py track.json所在資料夾 輸出資料夾"""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *; import fit as F
D, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
def smooth(P, n=5):
    if len(P) < n: return P
    k = np.ones(n) / n; pad = n // 2; x = np.convolve(np.pad(P[:, 0], pad, mode="edge"), k, "valid"); y = np.convolve(np.pad(P[:, 1], pad, mode="edge"), k, "valid"); return np.stack([x, y], 1)
def refit(r):
    """用全部追到的點重配模型（阻力幾種都試），給虛線用；配不好（誤差大）就不畫虛線"""
    P = np.array(r["pts"]); bx, by = r["ball"]; pts = np.stack([P[:, 0], P[:, 1] - bx, P[:, 2] - by], 1); best = None; g = r["g"]
    for kap in (0.0, 0.1, 0.25, 0.5, 0.9, 1.5):
        s = F.solve(pts, kap, r["p"][5])
        if s is None: continue
        q = np.array([*s, kap, r["p"][5]]); u, y = F.predict(q, pts[:, 0]); e = float(np.sqrt(((u - pts[:, 1]) ** 2 + (y - pts[:, 2]) ** 2).mean()))
        if F.plausible(q[None], g)[0] and (best is None or e < best[1]): best = (q, e)
    return best
def one(r, bgs={}):
    f = r["file"]; z = np.load(os.path.join(CACHE, f), allow_pickle=True); im = z["bg"].copy(); H, W = im.shape[:2]; S = max(H, W) / 1280.0; bx, by = r["ball"]; cv2.circle(im, (int(bx), int(by)), int(9 * S), (255, 255, 255), max(1, int(2 * S)))
    if r.get("found"):
        P = np.array(r["pts"]); path = np.concatenate([[[bx, by]], smooth(P[:, 1:3])]); cv2.polylines(im, [path.astype(np.int32)], False, (0, 0, 0), int(7 * S), cv2.LINE_AA); cv2.polylines(im, [path.astype(np.int32)], False, (40, 40, 255), int(4 * S), cv2.LINE_AA)
        b = refit(r)
        if b and b[1] < 0.03 * r["g"]["h"] and not r.get("apex"):
            tt = np.arange(r["t1"], r["t1"] + 2.5, 0.02); u, y = F.predict(b[0], tt); u += bx; y += by; off = np.array([P[-1, 1] - u[0], P[-1, 2] - y[0]])
            for i in range(0, len(tt) - 1, 3):
                a_, b_ = (u[i] + off[0], y[i] + off[1]), (u[i + 1] + off[0], y[i + 1] + off[1])
                if b_[1] > by - 0.3 * r["g"]["h"] and i > 5 and y[i + 1] > y[i]: break
                if not (0 <= b_[0] < W and 0 <= b_[1] < H): break
                cv2.line(im, (int(a_[0]), int(a_[1])), (int(b_[0]), int(b_[1])), (40, 40, 255), int(2 * S), cv2.LINE_AA)
        cv2.circle(im, (int(P[-1, 1]), int(P[-1, 2])), int(6 * S), (0, 255, 255), max(1, int(2 * S)))
    k = 640 / max(H, W); im = cv2.resize(im, (int(W * k), int(H * k))); txt = "%s %s  %s" % (r["club"], f[:-4][-22:], {"A": "A %.1fs" % r.get("dur", 0), "B": "B %.2fs" % r.get("dur", 0)}.get(r.get("grade"), "--"))
    cv2.rectangle(im, (0, 0), (im.shape[1], 20), (0, 0, 0), -1); cv2.putText(im, txt, (3, 14), 0, 0.42, (255, 255, 255), 1, cv2.LINE_AA); cv2.imwrite(os.path.join(OUT, f[:-4] + ".jpg"), im, [1, 86]); return f
if __name__ == "__main__":
    from multiprocessing import Pool
    R = sorted(json.load(open(os.path.join(D, "track.json"))), key=lambda r: r["file"])
    with Pool(8) as P: P.map(one, R)
    for club in sorted(set(r["club"] for r in R)):
        ims = [cv2.imread(os.path.join(OUT, r["file"][:-4] + ".jpg")) for r in R if r["club"] == club]; cell = (360, 640); tiles = []
        for i in ims:
            h, w = i.shape[:2]; k = min(cell[0] / w, cell[1] / h); j = cv2.resize(i, (int(w * k), int(h * k))); t = np.zeros((cell[1], cell[0], 3), np.uint8); t[:j.shape[0], :j.shape[1]] = j; tiles.append(t)
        n = 6; tiles += [np.zeros_like(tiles[0])] * ((n - len(tiles) % n) % n); cv2.imwrite(os.path.join(OUT, "_sheet_%s.jpg" % club), np.vstack([np.hstack(tiles[i:i + n]) for i in range(0, len(tiles), n)]), [1, 80])
    print("ok")
