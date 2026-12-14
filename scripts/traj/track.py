"""第二段：有了初步的線（fit.py），沿著預測的位置回原始畫面用低門檻找球——往後追到看不到為止，往前補到起點。
每一桿輸出：pts（t、x、y、z、來源 0＝第一段候選點 1＝往後追 2＝往前補）、模型參數、分數。存 <輸出資料夾>/track.json
用法：python scripts/traj/track.py 輸出資料夾 [--only 片段] [--draw]"""
import sys, os, json, cv2, numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__)); from lib import *; import fit as F
def patch_resp(G, pre, k, x, y, R, sgn=0, db=4.0):
    if sgn == 0:
        """球相對背景有時亮有時暗（上升時被太陽照亮、下降時背光），兩種都看，取明顯的"""
        a, b = patch_resp1(G, pre, k, x, y, R, 1, db), patch_resp1(G, pre, k, x, y, R, -1, db); return a if (a and (not b or a[2] >= b[2])) else b
    return patch_resp1(G, pre, k, x, y, R, sgn, db)
def patch_resp1(G, pre, k, x, y, R, sgn, db=4.0):
    """第 k 格在 (x,y) 附近 R 像素內，「只有這一格才有」的亮（暗）點：回傳最強的位置和它比周圍雜訊高幾倍"""
    H, W = G.shape[1:]; r0 = max(5.0, 0.8 * db + 2); B = int(R + r0 + 8); x0, x1, y0, y1 = int(max(0, x - B)), int(min(W, x + B + 1)), int(max(0, y - B)), int(min(H, y + B + 1))
    if x1 - x0 < 8 or y1 - y0 < 8: return None
    f = G[k, y0:y1, x0:x1].astype(np.int16); T = len(G)
    def ref(gap):
        idx = [j for j in (k - gap - 1, k - gap, k + gap, k + gap + 1) if 0 <= j < T]; return med4(G[idx][:, y0:y1, x0:x1])
    r1 = f - pre[y0:y1, x0:x1]; r2 = f - ref(2); r3 = f - ref(6); r4 = f - ref(14); r5 = f - ref(28); d = (np.minimum(sgn * r1, np.maximum.reduce([sgn * r2, sgn * r3, sgn * r4, sgn * r5]))).astype(np.float32); d = cv2.GaussianBlur(d, (0, 0), 0.8)
    yy, xx = np.mgrid[y0:y1, x0:x1]; inside = (xx - x) ** 2 + (yy - y) ** 2 <= R * R
    if not inside.any(): return None
    noise = 1.4826 * np.median(np.abs(d - np.median(d))) + 0.6; dm = np.where(inside, d, -1e9); j = int(dm.argmax()); py, px = divmod(j, d.shape[1]); pk = float(d[py, px])
    """重心：峰值附近一半以上的點"""
    hw = int(max(3, 0.6 * db)); a0, a1, b0, b1 = max(0, py - hw), min(d.shape[0], py + hw + 1), max(0, px - hw), min(d.shape[1], px + hw + 1); w = np.clip(d[a0:a1, b0:b1] - 0.5 * pk, 0, None); 
    if w.sum() <= 0: return None
    cy = (w * np.mgrid[a0:a1, b0:b1][0]).sum() / w.sum() + y0; cx = (w * np.mgrid[a0:a1, b0:b1][1]).sum() / w.sum() + x0
    """大小：超過一半峰值的點有幾個（太大的不是球）"""
    big = int((d > 0.5 * pk).sum()) if pk > 0 else 999
    """孤立的一點才是球：峰值外面一圈（半徑 5–8 像素）不能也很強（線、邊緣上的點外圈也強）"""
    rr = np.hypot(xx - cx, yy - cy); ring = d[(rr >= r0) & (rr <= r0 + 3)]; ratio = float(np.percentile(ring, 97) / pk) if (pk > 0 and ring.size) else 9.0
    """形狀：球是圓的（快的時候沿著飛的方向拖長一點）；球桿、桿身的碎片是長條"""
    msk = d[a0:a1, b0:b1] > 0.5 * pk; elong = 1.0
    if msk.sum() >= 6:
        ys_, xs_ = np.nonzero(msk); cv_ = np.cov(np.stack([xs_, ys_]).astype(np.float64)); ev = np.linalg.eigvalsh(cv_ + 0.08 * np.eye(2)); elong = float(np.sqrt(ev[1] / ev[0]))
    return cx, cy, pk / noise, pk, big, ratio, elong
ZC = 5.0; RING = 0.55
def refine(r, G, ts, m):
    S = r["S"]; fd = r["fd"]; bx, by = m["ball"]; pre = np.median(G[ts < -0.25][-12:], axis=0).astype(np.int16) if (ts < -0.25).sum() >= 3 else G[0].astype(np.int16)
    """先確認第一段的每一點：回原始畫面看那裡是不是一個小而明顯的點（和周圍的紋理比）。屋頂、網子、電線上的假點在這裡會被刷掉；留下最密的一段"""
    pf = pre.astype(np.float32); TEX = np.sqrt(np.maximum(cv2.blur(pf * pf, (9, 9)) - cv2.blur(pf, (9, 9)) ** 2, 0)); texat = lambda x_, y_: float(TEX[int(np.clip(y_, 0, TEX.shape[0] - 1)), int(np.clip(x_, 0, TEX.shape[1] - 1))])
    DB = 0.0427 * r["g"]["pxm"]; 
    def ELM(t):
        """可以拖多長：圓的 1.8，加上那一格球走幾個像素（快的球會拖成一條）"""
        u1, y1 = F.predict(r["p"], np.array([t])); u2, y2 = F.predict(r["p"], np.array([t + fd])); return 1.8 + float(np.hypot(u2 - u1, y2 - y1)[0]) / 3.0
    BIG = max(60 * S * S, 2.0 * DB * DB); conf = []
    for (t, x, y), sz in zip(r["pts"], r["sgz"]):
        k = int(np.abs(ts - t).argmin()); o = patch_resp(G, pre, k, x, y, int(np.ceil(2.5 * S)), db=DB)
        conf.append([float(t), float(o[0]), float(o[1]), float(o[2]), 0] if (o and o[2] >= ZC and o[3] >= 3.5 and o[4] <= BIG and o[5] < RING and o[6] < ELM(t) and (texat(o[0], o[1]) <= 8 or o[2] >= 2 * ZC)) else None)
    fr = {round(float(t), 4): i for i, t in enumerate(ts)}; i0 = int(np.abs(ts - r["pts"][0][0]).argmin()); i1 = int(np.abs(ts - r["pts"][-1][0]).argmin()); byk = {int(np.abs(ts - c[0]).argmin()): c for c in conf if c}
    best = cur = 0.0; s0 = i0; seg = None
    for k in range(i0, i1 + 1):
        if cur <= 0: cur = 0.0; s0 = k
        cur += (1.0 if k in byk else -1.2) * fd * 60
        if cur > best: best = cur; seg = (s0, k)
    r["nconf"] = len(byk); r["conf_score"] = float(best)
    if not seg: return [], 0
    pts = [byk[k] for k in range(seg[0], seg[1] + 1) if k in byk]
    if len(pts) < 3: return pts, 0
    _unused = [[float(t), float(x), float(y), float(sz[1]), 0] for (t, x, y), sz in zip(r["pts"], r["sgz"])]; sg = np.array([q[0] for q in r["sgz"]]); sgn = 1 if (sg > 0).mean() >= 0.5 else -1; ZMIN, PKMIN = ZC, 3.5
    """往後追：背景有紋理的地方（樹、橋、草）門檻加倍；不能比起點低；過了最高點之後只能往下（左右的速度不能比往下的大）——落地之後地平線上會動的東西很多"""
    k = int(np.abs(ts - pts[-1][0]).argmin()) + 1; miss = 0; MAXMISS = max(5, int(0.2 / fd))
    while k < len(ts) and ts[k] < 3.6 and miss <= MAXMISS:
        P = np.array(pts[-7:]); tt = P[:, 0]; deg = 2 if len(P) >= 6 else 1; w = np.linspace(0.4, 1, len(P)); px = np.polyfit(tt - tt[-1], P[:, 1], deg, w=w); py = np.polyfit(tt - tt[-1], P[:, 2], deg, w=w); d_t = ts[k] - tt[-1]; xp, yp = np.polyval(px, d_t), np.polyval(py, d_t); sp = np.hypot(px[-2], py[-2]) * fd
        if not (2 <= xp < G.shape[2] - 2 and 2 <= yp < G.shape[1] - 2): break
        o = patch_resp(G, pre, k, xp, yp, int(np.ceil(max(8 * S, 1.5 * sp + 2 * S) * (1 + 0.3 * miss))), db=DB)
        ok = bool(o and o[2] >= ZMIN and o[3] >= PKMIN and o[4] <= 1.3 * BIG and o[5] < RING and o[6] < 1.8 + sp / 3.0)
        if ok:
            tex = TEX[int(np.clip(o[1], 0, TEX.shape[0] - 1)), int(np.clip(o[0], 0, TEX.shape[1] - 1))]; vx, vy = (o[0] - pts[-1][1]) / max(ts[k] - pts[-1][0], fd) * fd, (o[1] - pts[-1][2]) / max(ts[k] - pts[-1][0], fd) * fd
            if tex > 6 and o[2] < 2 * ZMIN: ok = False
            if o[1] > by - 0.03 * r["g"]["h"]: break
            if py[-2] * fd > 0.3 and (vy < -1.0 * S or abs(vx) > abs(vy) + 1.0 * S): ok = False
        if ok: pts.append([float(ts[k]), float(o[0]), float(o[1]), float(o[2]), 1]); miss = 0
        else: miss += 1
        k += 1
    """往前補：照模型的位置，一格一格往起點找"""
    k = int(np.abs(ts - pts[0][0]).argmin()) - 1; front = []
    while k >= 0 and ts[k] > r["p"][5] + 0.5 * fd and ts[k] > 0:
        u, y = F.predict(r["p"], np.array([ts[k]])); xp, yp = float(u[0]) + bx, float(y[0]) + by; dist = np.hypot(xp - bx, yp - by)
        if dist < 0.05 * r["g"]["h"]: break
        o = patch_resp(G, pre, k, xp, yp, int(np.ceil(3 * S + 0.02 * dist)), db=DB) if (2 <= xp < G.shape[2] - 2 and 2 <= yp < G.shape[1] - 2) else None
        if o and o[2] >= ZMIN and o[3] >= PKMIN and o[5] < RING and o[6] < ELM(ts[k]): front.append([float(ts[k]), float(o[0]), float(o[1]), float(o[2]), 2])
        k -= 1
    return front[::-1] + pts, sgn
def job(args):
    f, outd, draw = args; r = F.fit(f); r["null"] = round(max(F.fit(f, seed=s, shuffle=True).get("val", 0) for s in (1, 2, 3)), 1); m = r.pop("m"); r["file"] = os.path.basename(f); r["club"] = m["club"]; r["ball"] = m["ball"]
    if r.get("ok"):
        G, ts, bg, _ = load(os.path.join(CACHE, os.path.basename(f))); pts, sgn = refine(r, G, ts, m); r["pts0"] = r["pts"]; r["pts"] = pts; r["sgn"] = sgn; r["n2"] = len(pts)
        if len(pts) < 3: r["ok2"] = False; r["t0"] = r["t1"] = 0.0; r["ext2"] = 0.0; return (F.draw(dict(r, m=m, pts=[]), f, outd) if draw else None, r)[1]
        r["ok2"] = True; P = np.array(pts); r["t0"], r["t1"] = float(P[:, 0].min()), float(P[:, 0].max())
        r["span"] = float(np.hypot(P[:, 1] - P[0, 1], P[:, 2] - P[0, 2]).max() / r["g"]["h"]); it = int(P[:, 2].argmin()); r["apex"] = bool(it < len(P) - 3 and P[-1, 2] - P[it, 2] > 4 * r["S"]); r["dur"] = r["t1"] - r["t0"]
        r["found"] = bool(len(P) >= 5 and r["span"] >= 0.06); r["grade"] = ("A" if (r["apex"] or r["dur"] >= 0.8) else "B") if r["found"] else "-"
        r["ext2"] = float(np.hypot(P[-1, 1] - P[0, 1], P[-1, 2] - P[0, 2]) / r["g"]["h"]); r["rise"] = float((m["ball"][1] - P[:, 2].min()) / r["g"]["h"])
    if draw: F.draw(dict(r, m=m), f, outd)
    return r
if __name__ == "__main__":
    a = sys.argv; outd = a[1]; os.makedirs(outd, exist_ok=True); only = a[a.index("--only") + 1] if "--only" in a else None
    fs = [f for f in sorted(glob.glob(os.path.join(F.CAND, "*.npz"))) if not only or only in f]; R = []
    with Pool(10) as P:
        for r in P.imap_unordered(job, [(f, outd, '--draw' in a) for f in fs]): R.append(r); print(r["file"][:6], r["file"][-24:-4], "n", r.get("n"), "conf", r.get("nconf"), "→", r.get("n2"), "val", round(r.get("val", 0), 1), "null", r.get("null"), "t", round(r.get("t0", 0), 2), round(r.get("t1", 0), 2), "span", round(r.get("span", 0), 2), r.get("grade", "-"), flush=True)
    json.dump(R, default=float, fp=open(os.path.join(outd, "track.json" if not only else "track_part.json"), "w"))
