"""每一格的候選點：和擊球前背景、和前後幾格都不一樣的小點（球只在那一格出現在那裡）。存成 data/swing/eval/traj_cand/<名稱>.npz
cand 每列：t（擊球後幾秒）、x、y、面積、峰值（對比）、長、寬、z（對比÷那個位置平常的抖動）、長、寬、正負、pre（1＝擊球前那裡也會閃）、原始對比
用法：python scripts/traj/detect.py [--only 片段]"""
import sys, os, cv2, numpy as np, json
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
OUT = os.path.join(SW, "eval/traj_cand"); T1 = 3.5
def roi_of(m, H, W):
    """只看球的上方一個扇形：球不會比起點低，左右最多和上升的高度一樣寬"""
    bx, by = m["ball"]; y1 = int(min(H, by + 0.02 * H)); return bx, by, y1
def prep(G, ts, m):
    H, W = G.shape[1:]; bx, by, y1 = roi_of(m, H, W); G = G[:, :y1]; pre_i = np.where(ts < -0.25)[0]
    if len(pre_i) < 4: pre_i = np.arange(min(6, len(G)))
    P = G[pre_i[-14:]].astype(np.int16); pre = np.median(P, axis=0).astype(np.int16)
    """每個點平常會抖多少（擊球前相鄰兩格差的中位數）：草、網子大，天空小"""
    N = np.sort(np.abs(P - pre), axis=0)[int(0.8 * (len(P) - 1))].astype(np.float32); N = cv2.dilate(cv2.GaussianBlur(N, (0, 0), 2), np.ones((7, 7), np.uint8))
    yy, xx = np.mgrid[0:y1, 0:W]; cone = (np.abs(xx - bx) < 1.0 * (by - yy) + 0.06 * H) & (yy < by + 0.004 * H); return G, pre, N, cone
def frame_cands(G, i, pre, N, cone, K=150):
    f = G[i].astype(np.int16); r1 = f - pre; r2 = resid(G, i, gap=2, n=2); r3 = resid(G, i, gap=6, n=2)
    pos = np.minimum(r1, np.maximum(r2, r3)); neg = np.minimum(-r1, np.maximum(-r2, -r3)); d = np.maximum(pos, neg).astype(np.float32); sg = np.where(pos >= neg, 1, -1)
    d = cv2.GaussianBlur(d, (0, 0), 0.8); z = d / (1.5 + 1.5 * N); H, W = d.shape; S = max(G.shape[1], W) / 1280.0 if W < G.shape[1] else W / 720.0
    m = ((z > 2.5) & cone).astype(np.uint8); n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
    mv = (np.abs(r2) > 14).astype(np.uint8); n2, lab2, st2, _ = cv2.connectedComponentsWithStats(mv, connectivity=8); big = np.zeros((H, W), np.uint8)
    for j in range(1, n2):
        if st2[j, 4] > 350 * S * S: x, y, w, h = st2[j, :4]; big[y:y + h, x:x + w][lab2[y:y + h, x:x + w] == j] = 1
    big = cv2.dilate(big, np.ones((int(13 * S) | 1, int(13 * S) | 1), np.uint8)); out = []
    """和擊球前比，變了一大塊的地方＝人換了位置（收桿的身體、手、球桿）；球只是一小點"""
    ch = (np.abs(r1) > 18).astype(np.uint8); ch = cv2.morphologyEx(ch, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); n3, lab3, st3, _ = cv2.connectedComponentsWithStats(ch, connectivity=8); big1 = np.zeros((H, W), np.uint8)
    for j in range(1, n3):
        if st3[j, 4] > 500 * S * S: x, y, w, h = st3[j, :4]; big1[y:y + h, x:x + w][lab3[y:y + h, x:x + w] == j] = 1
    D1 = cv2.distanceTransform(1 - big1, cv2.DIST_L2, 3)
    mvf = (np.abs(r2) > 10).astype(np.float32); E1 = cv2.boxFilter(mvf, -1, (int(41 * S) | 1, int(41 * S) | 1)); E2 = cv2.boxFilter(mvf, -1, (int(101 * S) | 1, int(101 * S) | 1))
    for j in range(1, n):
        x, y, w, h, a = st[j]
        if a < 2 or a > 300 * S * S or max(w, h) > 70 * S: continue
        cx, cy = cen[j]
        if big[int(cy), int(cx)]: continue
        sub = lab[y:y + h, x:x + w] == j; out.append((cx, cy, a, float(z[y:y + h, x:x + w][sub].max()), max(w, h), min(w, h), sg[int(cy), int(cx)], float(d[y:y + h, x:x + w][sub].max()), float(E1[int(cy), int(cx)]), float(E2[int(cy), int(cx)]), float(D1[int(cy), int(cx)]) / S))
    out.sort(key=lambda c: -c[3]); return out[:K]
def run(f):
    o = os.path.join(OUT, os.path.basename(f)); G, ts, bg, m = load(f); H, W = G.shape[1:]
    if not m["ball"]: return os.path.basename(f), -1
    G, pre, N, cone = prep(G, ts, m); C = []; clutter = np.zeros(G.shape[1:], np.uint8)
    for i in range(len(G)):
        if ts[i] > T1: break
        if ts[i] < -0.02:
            if -0.45 < ts[i] and i > 8:
                for c in frame_cands(G, i, np.median(G[max(0, i - 14):i - 4], axis=0).astype(np.int16), N, cone): cv2.circle(clutter, (int(c[0]), int(c[1])), 3, 1, -1)
            continue
        for c in frame_cands(G, i, pre, N, cone): C.append((ts[i], c[0], c[1], c[2], c[3], c[4], c[5], c[6], clutter[int(c[1]), int(c[0])], c[7], c[8], c[9], c[10]))
    np.savez(o, cand=np.array(C, np.float32).reshape(-1, 13), ts=ts, meta=json.dumps(m), shape=np.array([H, W])); return os.path.basename(f), len(C)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); a = sys.argv
    with Pool(12) as P:
        for r in P.imap_unordered(run, files(a[a.index("--only") + 1] if "--only" in a else None)): print(r, flush=True)
