"""近的球（室內切球、短切）：球離鏡頭近、大、慢，飛零點幾秒就進網子。和「遠處的小點」不同的做法：
1. 在答案的球位置附近找到球座上的球，量它什麼時候不見（姿勢抓的擊球時間切球會差到 1 秒）
2. 之後每一格和「擊球前」「落地後」的畫面都不同的一團＝在飛的球（不和前後幾格比：球往遠處飛，在畫面上幾乎不動）
3. 任兩團定一條物理軌跡（從球座出發、重力已知），挑最多格對得上的
輸出和 track.py 同一種 track.json，另外存驗證條。用法：python scripts/traj/near.py 輸出資料夾 [--only 片段] [--club chip]"""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../ball_model"))
from lib import *
G_ = 9.81
def load_wide(m, pre=2.0, post=1.6):
    from stand_ball_check import raw_path
    cap = cv2.VideoCapture(raw_path(m["key"])); hit = m["hit"]; cap.set(cv2.CAP_PROP_POS_MSEC, max(0, (hit - pre - 0.5) * 1000)); G = []; T = []
    while True:
        t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000; ok, fr = cap.read()
        if not ok or t > hit + post: break
        if t >= hit - pre: G.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)); T.append(t)
    return np.stack(G), np.array(T) - hit
def tee(G, ts, bx, by, r):
    """球座上的球：中心比外圈亮（或暗）的對比隨時間；回傳修正的位置、離開的那一格"""
    best = None; yy, xx = np.mgrid[-3 * r:3 * r + 1, -3 * r:3 * r + 1]; rr = np.hypot(xx, yy); H, W = G.shape[1:]
    for dy in range(-2 * r, 2 * r + 1, 2):
        for dx in range(-2 * r, 2 * r + 1, 2):
            x0, y0 = int(bx) + dx, int(by) + dy
            if x0 - 3 * r < 0 or y0 - 3 * r < 0 or x0 + 3 * r >= W or y0 + 3 * r >= H: continue
            P = G[:, y0 - 3 * r:y0 + 3 * r + 1, x0 - 3 * r:x0 + 3 * r + 1].astype(np.float32); c = P[:, rr <= 0.7 * r].mean(1) - P[:, (rr > 1.6 * r) & (rr < 3 * r)].mean(1); sp = np.percentile(np.abs(c), 92)
            if best is None or sp > best[0]: best = (sp, x0, y0, c)
    if best is None: return None
    sp, x0, y0, c = best; sg = 1 if np.percentile(c, 92) >= -np.percentile(c, 8) else -1; c = c * sg; hi = np.percentile(c, 92); lo = np.percentile(c, 8)
    if hi - lo < 20: return None
    on = c > (hi + lo) / 2; fd = float(np.median(np.diff(ts))); n = max(3, int(0.15 / fd)); cand = []
    for i in range(n, len(c) - n):
        if on[i - n:i].mean() > 0.8 and not on[i:i + n].any(): cand.append(i)
    if not cand: return None
    i = min(cand, key=lambda i: abs(ts[i])); return x0, y0, i, sg, float(hi - lo)
def blobs(G, ts, i0, bx, by, r, h, fd):
    """離開之後每一格的候選：和擊球前、落地後的參考畫面都不同的一團"""
    T = len(G); pre = [G[max(0, i0 - int(d / fd))] for d in (0.10, 0.18, 0.26)]; post = [G[min(T - 1, i0 + int(d / fd))] for d in (0.9, 1.05, 1.2)]; refs = np.stack(pre + post).astype(np.int16); H, W = G.shape[1:]
    x0, x1 = int(max(0, bx - 0.7 * h)), int(min(W, bx + 0.7 * h)); y0, y1 = int(max(0, by - 1.5 * h)), int(min(H, by + 0.12 * h)); out = []
    for k in range(i0, min(T, i0 + int(0.75 / fd))):
        D = G[k, y0:y1, x0:x1].astype(np.int16)[None] - refs[:, y0:y1, x0:x1]; pos = np.clip(D, 0, None).min(0); neg = np.clip(-D, 0, None).min(0)
        for sg, d in ((1, pos), (-1, neg)):
            d = cv2.GaussianBlur(d.astype(np.float32), (0, 0), 1.0); n, lab, st, cen = cv2.connectedComponentsWithStats((d > 14).astype(np.uint8), 8); t = ts[k] - ts[i0]
            for j in range(1, n):
                a = st[j, 4]; w, hh = st[j, 2], st[j, 3]
                if a < 5 or a > 12 * np.pi * r * r or max(w, hh) > 9 * r: continue
                msk = lab[st[j, 1]:st[j, 1] + hh, st[j, 0]:st[j, 0] + w] == j; pk = float(d[st[j, 1]:st[j, 1] + hh, st[j, 0]:st[j, 0] + w][msk].max()); out.append((k, t, cen[j, 0] + x0, cen[j, 1] + y0, a, max(w, hh) / max(1, min(w, hh)), sg, pk))
    return np.array(out) if out else np.zeros((0, 8))
def predict(p, t, e):
    a, b, c = p; den = 1 + c * t; return a * t / den, (b * t + e * t * t) / den
def ransac(B, e, fd, r, h):
    """B: 候選（時間已經是離開球座之後的秒、座標相對球座）。回傳最好的 (a,b,c)、對得上的候選"""
    best = None; fr = B[:, 0].astype(int); tol0 = max(4.0, 0.7 * r); RB = np.sqrt(B[:, 4] / np.pi); ASP = B[:, 5]; WT = np.clip(B[:, 6] / 40.0, 0.3, 2.0)
    for dt in (-1.0, -0.5, 0.0):
        t = B[:, 1] + (1 + dt) * fd; U, Y = B[:, 2], B[:, 3]; I, J = np.nonzero((t[None, :] - t[:, None] > 1.5 * fd) & (t[None, :] - t[:, None] < 0.3) & (t[:, None] < 0.3)); 
        if len(I) == 0: continue
        if len(I) > 60000: s = np.random.RandomState(1).choice(len(I), 60000, False); I, J = I[s], J[s]
        """每一對 4 條方程式、3 個未知數（a,b,c）：U − a t + c U t = 0；Y − b t + c Y t = e t²"""
        A = np.zeros((len(I), 4, 3)); y = np.zeros((len(I), 4))
        for q, K in enumerate((I, J)):
            A[:, 2 * q, 0] = -t[K]; A[:, 2 * q, 2] = U[K] * t[K]; y[:, 2 * q] = -U[K]; A[:, 2 * q + 1, 1] = -t[K]; A[:, 2 * q + 1, 2] = Y[K] * t[K]; y[:, 2 * q + 1] = e * t[K] ** 2 - Y[K]
        AtA = np.einsum("nij,nik->njk", A, A) + 1e-6 * np.eye(3); Aty = np.einsum("nij,ni->nj", A, y); P = np.linalg.solve(AtA, Aty[..., None])[..., 0]
        ok = (P[:, 2] > 0.05) & (P[:, 2] < 12) & (P[:, 1] < -0.15 * h) & (np.abs(P[:, 0]) < 1.3 * np.abs(P[:, 1])); P = P[ok]
        for s in range(0, len(P), 4000):
            Q = P[s:s + 4000]; den = 1 + Q[:, 2:3] * t[None]; pu = Q[:, 0:1] * t[None] / den; py = (Q[:, 1:2] * t[None] + e * t[None] ** 2) / den; d = np.hypot(pu - U[None], py - Y[None]); inl = d < tol0
            """大小要對：球越遠越小，那一團的半徑要接近 r/(1+ct)（剛打出去拖成一條的放寬）；0.12 秒之後要是圓的"""
            rp = r / den; rat = RB[None] / rp; inl &= (rat > 0.45) & (rat < np.where(t[None] < 0.1, 5.0, 3.0)) & ((t[None] < 0.12) | (ASP[None] < 2.1))
            """一格只算一次；要從很早就對得上（頭 0.12 秒內至少兩格）"""
            for q in range(len(Q)):
                f = np.unique(fr[inl[q]]); 
                if len(f) < 4: continue
                early = len(np.unique(fr[inl[q] & (t < 0.13)]))
                if early < 2: continue
                ww = np.zeros(int(fr.max()) + 1); np.maximum.at(ww, fr[inl[q]], WT[inl[q]]); sc = float(ww.sum())
                if best is None or sc > best[0]: best = (sc, Q[q].copy(), dt)
    if best is None: return None
    sc, p, dt = best; t = B[:, 1] + (1 + dt) * fd
    for _ in range(3):
        pu, py = predict(p, t, e); d = np.hypot(pu - B[:, 2], py - B[:, 3]); sel = []
        for f in np.unique(fr):
            ii = np.nonzero(fr == f)[0]; j = ii[d[ii].argmin()]
            rat = RB[j] / (r / (1 + p[2] * t[j]))
            if d[j] < tol0 and 0.45 < rat < (5.0 if t[j] < 0.1 else 3.0) and (t[j] < 0.12 or ASP[j] < 2.1): sel.append(j)
        if len(sel) < 4: return None
        sel = np.array(sel); A = np.zeros((2 * len(sel), 3)); y = np.zeros(2 * len(sel)); ts_, U, Y = t[sel], B[sel, 2], B[sel, 3]
        A[0::2, 0] = -ts_; A[0::2, 2] = U * ts_; y[0::2] = -U; A[1::2, 1] = -ts_; A[1::2, 2] = Y * ts_; y[1::2] = e * ts_ ** 2 - Y; p = np.linalg.lstsq(A, y, rcond=None)[0]
    return p, dt, sel, t, float(WT[sel].sum())
def run(a):
    f, out = a; b = os.path.basename(f); G, ts, bg, m = load(f); r = dict(file=b, club=m["club"], ball=m["ball"], method="near", found=False, grade="-", ok=False, pts=[], S=max(G.shape[1:]) / 1280.0, shape=list(G.shape[1:]))
    try:
        h = m["stand"]["h"]; r["g"] = dict(h=h, pxm=h / 1.55); fd = float(np.median(np.diff(ts))); rb = int(max(3, 0.011 * h)); tq = tee(G, ts, m["ball"][0], m["ball"][1], rb)
        if tq is None or ts[tq[2]] > 1.0 or tq[2] + int(0.5 / fd) >= len(G):
            G, ts = load_wide(m); tq = tee(G, ts, m["ball"][0], m["ball"][1], rb); r["wide"] = True
        if tq is None: r["why"] = "球座上找不到球"; return r
        x0, y0, i0, sg, con = tq; r["dep"] = float(ts[i0]); r["tee"] = [x0, y0]; B = blobs(G, ts, i0, x0, y0, rb, h, fd); r["nb"] = len(B)
        if len(B) < 4: r["why"] = "沒有候選"; return r
        B = B[np.hypot(B[:, 2] - x0, B[:, 3] - y0) > 2.0 * rb]; e = 0.5 * G_ * r["g"]["pxm"]; q = None
        for sgn in (1, -1):
            Bs = B[B[:, 6] == sgn]
            if len(Bs) < 4: continue
            B2 = Bs[:, [0, 1, 2, 3, 4, 5, 7]].copy(); B2[:, 2] -= x0; B2[:, 3] -= y0; qq = ransac(B2, e, fd, rb, h)
            if qq is not None and (q is None or qq[4] > q[4]): q = qq; Bq = Bs
        if q is not None: B = Bq
        if q is None: r["why"] = "配不出軌跡"; return r
        p, dt, sel, t, wsum = q; r["w"] = wsum; sel = sel[np.argsort(t[sel])]; pts = [[float(ts[i0] + B[j, 1]), float(B[j, 2]), float(B[j, 3]), float(B[j, 7]), int(B[j, 6])] for j in sel]; P = np.array(pts)
        r.update(ok=True, pts=pts, p=[float(v) for v in p], dtf=dt, n2=len(pts), t0=float(P[0, 0]), t1=float(P[-1, 0]), fd=fd, tdep=float(ts[i0] - (1 + dt) * fd + fd)); r["span"] = float(np.hypot(P[:, 1] - x0, P[:, 2] - y0).max() / h); r["dur"] = r["t1"] - r["dep"]
        r["found"] = bool(len(pts) >= 5 and r["span"] >= 0.08 and wsum >= 6); r["grade"] = "B" if r["found"] else "-"
        """驗證條：8 格放大"""
        if out:
            Z = 80; R = int(max(16, 3.2 * rb)); selp = [pts[int(round(i))] for i in np.linspace(0, len(pts) - 1, min(8, len(pts)))]; row = np.zeros((Z, 150 + 8 * Z, 3), np.uint8); cv2.putText(row, b[-26:-4], (2, 14), 0, 0.36, (255, 255, 255), 1); cv2.putText(row, "n%d w%.0f dep%.2f sp%.2f c%.1f" % (len(pts), wsum, r["dep"], r["span"], p[2]), (2, 34), 0, 0.38, (0, 255, 255), 1)
            for k, (tt, x, y, _, _) in enumerate(selp):
                i = int(np.abs(ts - tt).argmin()); pad = np.pad(G[i], R, mode="edge"); c = pad[int(y):int(y) + 2 * R, int(x):int(x) + 2 * R]; row[:, 150 + k * Z:150 + (k + 1) * Z] = cv2.cvtColor(cv2.resize(c, (Z, Z), interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR); cv2.putText(row, "%.2f" % (tt - r["dep"]), (152 + k * Z, 10), 0, 0.3, (0, 255, 0), 1)
            cv2.imwrite(os.path.join(out, "strip_" + b[:-4] + ".png"), row)
    except Exception as ex:
        import traceback; r["why"] = "err " + repr(ex)[:80]; traceback.print_exc()
    return r
if __name__ == "__main__":
    from multiprocessing import Pool
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); a = sys.argv; only = a[a.index("--only") + 1] if "--only" in a else None; club = a[a.index("--club") + 1] if "--club" in a else None
    F = [f for f in files(only) if (not club or os.path.basename(f).startswith(club))]; F = [f for f in F if json.loads(str(np.load(f, allow_pickle=True)["meta"]))["ball"]]
    with Pool(10) as P: R = P.map(run, [(f, out) for f in F])
    json.dump(R, open(os.path.join(out, "track.json"), "w"), default=float)
    for r in sorted(R, key=lambda r: r["file"]): print(r["file"][6:-4][-34:], r["grade"], "n", r.get("n2", 0), "dep", round(r.get("dep", 9), 2), "span", round(r.get("span", 0), 2), "w", round(r.get("w", 0), 1), "nb", r.get("nb", 0), r.get("why", ""), "wide" if r.get("wide") else "")
    ims = [cv2.imread(os.path.join(out, "strip_" + r["file"][:-4] + ".png")) for r in sorted(R, key=lambda r: r["file"])]; ims = [i for i in ims if i is not None]
    for s in range(0, len(ims), 24): cv2.imwrite(os.path.join(out, "_strips_%d.jpg" % (s // 24)), np.vstack(ims[s:s + 24]), [1, 88])
