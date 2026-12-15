"""從已知的球位出發，把候選點串成一條軌跡。
模型（相機在後面、球往遠處飛，拋物線投影到畫面）：相對起點 U、Y（往下為正），
  U·(1+c·τ) = a·τ      Y·(1+c·τ) = b·τ + e·t²      τ = ln(1+κt)/κ（阻力讓球越飛越慢；κ ≈ 0.0047·c·Z0）
c＝往前速度÷球離相機的距離；e＝重力項（f·g/2Z0，上升力會讓它變小）。四個未知數對點是線性的 → 兩點（e 先給定）定一條，數有幾格的候選點落在線上。
用法：python scripts/traj/fit.py 輸出資料夾 [--only 片段] [--null]"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
CAND = os.path.join(SW, "eval/traj_cand"); T1C = float(os.environ.get("TRAJ_T1", 9)); Z0 = 3.5; E1MAX = 0.08; E2MAX = 0.05; DMIN = 14
def tau(t, kap): k = np.maximum(kap, 1e-9); return np.where(kap > 1e-6, np.log1p(k * t) / k, t)
def predict(p, t):
    """p: (...,6) a,b,c,e,kap,dt；t: (F,) → U,Y (...,F)"""
    p = np.asarray(p, float); a, b, c, e, kap, dt = [p[..., i, None] for i in range(6)]; t = np.maximum(t - dt, 0); ta = tau(t, kap); den = 1 + c * ta; return a * ta / den, (b * ta + e * t * t) / den
def solve(pts, kap, dt, e_fix=None):
    t = np.maximum(pts[:, 0] - dt, 1e-4); ta = tau(t, kap); U, Y = pts[:, 1], pts[:, 2]; n = len(t); z = np.zeros(n)
    if e_fix is None: A = np.concatenate([np.stack([ta, z, -U * ta, z], 1), np.stack([z, ta, -Y * ta, t * t], 1)]); r = np.concatenate([U, Y])
    else: A = np.concatenate([np.stack([ta, z, -U * ta], 1), np.stack([z, ta, -Y * ta], 1)]); r = np.concatenate([U, Y - e_fix * t * t])
    try: s = np.linalg.lstsq(A, r, rcond=None)[0]
    except Exception: return None
    return (s[0], s[1], s[2], s[3]) if e_fix is None else (s[0], s[1], s[2], e_fix)
def solve2(P1, P2, dt, ef):
    """一次解很多組兩點（e 給定、κ=0 先解，再用 c 定 κ 解一次）：P1,P2 (n,3)"""
    def go(kap):
        out = []
        t1 = np.maximum(P1[:, 0] - dt, 1e-4); t2 = np.maximum(P2[:, 0] - dt, 1e-4); a1 = tau(t1, kap); a2 = tau(t2, kap)
        """U1(1+c a1)=a a1；U2(1+c a2)=a a2 → c = (U2/a2 − U1/a1)/(U1 − U2)… 用 Y 也有一條，取最小平方（3 未知 4 式）"""
        n = len(t1); A = np.zeros((n, 4, 3)); r = np.zeros((n, 4)); A[:, 0, 0] = a1; A[:, 0, 2] = -P1[:, 1] * a1; r[:, 0] = P1[:, 1]; A[:, 1, 0] = a2; A[:, 1, 2] = -P2[:, 1] * a2; r[:, 1] = P2[:, 1]
        A[:, 2, 1] = a1; A[:, 2, 2] = -P1[:, 2] * a1; r[:, 2] = P1[:, 2] - ef * t1 * t1; A[:, 3, 1] = a2; A[:, 3, 2] = -P2[:, 2] * a2; r[:, 3] = P2[:, 2] - ef * t2 * t2
        AtA = np.einsum("nij,nik->njk", A, A) + 1e-9 * np.eye(3); Atr = np.einsum("nij,ni->nj", A, r); return np.linalg.solve(AtA, Atr[..., None])[..., 0]
    s = go(np.zeros(len(P1))); kap = 0.0047 * np.clip(s[:, 2], 0, 80) * Z0; s = go(kap); return np.concatenate([s, np.full((len(s), 1), ef), kap[:, None], np.full((len(s), 1), dt)], 1)
def geom(m, H):
    st = m.get("stand") or {}; h = st.get("h") or 0.36 * H; pxm = h / 1.55; return dict(h=h, pxm=pxm, e0=4.9 * pxm)
def plausible(P, g):
    a, b, c, e = P[:, 0], P[:, 1], P[:, 2], P[:, 3]; return (c > 0.3) & (c < 45) & (e >= 0.05 * g["e0"]) & (e <= 1.6 * g["e0"]) & (b < -0.2 * g["h"]) & (np.abs(a) < 1.0 * np.abs(b))
SEG = [(11, 12, 1.0), (11, 23, 1.3), (12, 24, 1.3), (23, 24, 1.3), (11, 24, 1.3), (12, 23, 1.3), (11, 13, 0.7), (13, 15, 0.7), (12, 14, 0.7), (14, 16, 0.7), (23, 25, 1.0), (25, 27, 0.8), (24, 26, 1.0), (26, 28, 0.8), (27, 31, 0.7), (28, 32, 0.7), (0, 0, 1.3), (15, 16, 0.8)]
def on_body(c, name, g, R=0.075):
    """候選點是不是在人身上：骨架每一段當成一條粗線（半徑 R×身高×各段的倍數），用時間最近的前後兩個骨架"""
    try: P = json.load(open(os.path.join(SW, "eval/traj_pose", name + ".json")))
    except Exception: return np.zeros(len(c), bool)
    if not P: return np.zeros(len(c), bool)
    pt = np.array([q["t"] for q in P]); out = np.zeros(len(c), bool)
    for qi, q in enumerate(P):
        lo = -9 if qi == 0 else pt[qi - 1]; hi = 9 if qi == len(P) - 1 else pt[qi + 1]; sel = (c[:, 0] >= lo) & (c[:, 0] <= hi)
        if not sel.any(): continue
        L = np.array(q["lm"]); X = c[sel, 1:3]; bad = np.zeros(len(X), bool)
        for i, j, k in SEG:
            if L[i, 2] < 0.3 or L[j, 2] < 0.3: continue
            A, B = L[i, :2], L[j, :2]; d = B - A; tt = np.clip(((X - A) @ d) / max(d @ d, 1e-6), 0, 1); bad |= np.hypot(*(X - (A + tt[:, None] * d)).T) < R * k * g["h"]
        out[sel] |= bad
    return out
def prep_c(c, m, g, S, fd, K=40, name=None):
    """整理候選點：擊球前也會閃的不要；一格裡擠在一起的（草屑、網子、棚頂）不要；每格留對比最高的 K 個"""
    bx, by = m["ball"]; c = c if os.environ.get("NOCLUT") else c[c[:, 8] == 0]; c = c[((c[:, 10] < E1MAX) | bool(os.environ.get("NOE1"))) & ((c[:, 11] < E2MAX) | bool(os.environ.get("NOE2"))) & ((c[:, 12] > DMIN) | bool(os.environ.get("NOD1")))]; c = c[np.hypot(c[:, 1] - bx, c[:, 2] - by) > 0.04 * g["h"]];
    if name: c = c[~on_body(c, name, g)]
    fts = np.unique(c[:, 0]); fts = fts[fts > 0]; out = []
    for t in fts:
        x = c[c[:, 0] == t]; d = np.hypot(x[:, None, 1] - x[None, :, 1], x[:, None, 2] - x[None, :, 2]); nb = (d < 28 * S).sum(1) - 1; x = x[nb < 3]; x = x[np.argsort(-x[:, 4])[:K]]; out.append(x)
    """同一個位置（3 像素內）隔開來出現三次以上＝固定在閃的東西（球上去、掉下來經過同一點只有兩次）"""
    if out:
        A = np.concatenate(out); q = np.round(A[:, 1:3] / (3 * S)).astype(int); key = q[:, 0] * 100000 + q[:, 1]; bad = set()
        for k in np.unique(key):
            tt = A[key == k, 0]
            tt = np.sort(tt)
            if len(tt) >= 3 and (np.diff(tt) > 0.25).sum() >= 2: bad.add(k)
        out = [x[[(int(round(r[1] / (3 * S))) * 100000 + int(round(r[2] / (3 * S)))) not in bad for r in x]] for x in out]
    """每個候選點的證據強度：那個位置平常每格會冒出幾個候選點（λ）。空的天空上的一點很有份量，雜點堆裡的一點幾乎不算。
    w = log(0.7 ÷ (λ＋0.004))，0 到 5"""
    if out and sum(len(x) for x in out):
        A = np.concatenate(out); cell = 8 * S; qx = np.floor(A[:, 1] / cell).astype(int); qy = np.floor(A[:, 2] / cell).astype(int); gx, gy = qx.max() + 3, qy.max() + 3; Hh = np.zeros((gy, gx), np.float32); np.add.at(Hh, (qy + 1, qx + 1), 1.0)
        import cv2 as _cv; lam = _cv.blur(Hh, (3, 3)) * 9 / 9 / max(len(out), 1) * 1.0; lam = np.maximum(lam, _cv.blur(Hh, (3, 3)) / max(len(out), 1)); own = 1.0 / max(len(out), 1) / 9
        out = [np.concatenate([x, np.clip(np.log(0.7 / (np.maximum(lam[np.floor(x[:, 2] / cell).astype(int) + 1, np.floor(x[:, 1] / cell).astype(int) + 1] - own, 0) + 0.004)), 0, 5)[:, None]], 1) if len(x) else np.zeros((0, x.shape[1] + 1), np.float32) for x in out]
    return fts, out
def score_many(P, fts, T, tol0, tolk, fd):
    """T: (F,K,2) 補 NaN。每個假設、每一格：離預測最近的候選點在容許內、而且預測的球那一格還在動（每格 ≥0.3 像素）才算"""
    out = np.zeros((len(P), len(fts)), bool); dmin_all = np.zeros((len(P), len(fts)), np.float32); arg = np.zeros((len(P), len(fts)), np.int32)
    for s in range(0, len(P), 400):
        p = P[s:s + 400]; u, y = predict(p, fts); u2, y2 = predict(p, fts + fd); sp = np.hypot(u2 - u, y2 - y); d = np.hypot(T[None, :, :, 0] - u[:, :, None], T[None, :, :, 1] - y[:, :, None]); d = np.where(np.isnan(d), 1e9, d); j = d.argmin(2); dm = np.take_along_axis(d, j[..., None], 2)[..., 0]
        out[s:s + 400] = (dm <= tol0 + tolk * np.hypot(u, y)) & (fts[None, :] > p[:, 5:6] + 0.5 * fd) & (sp >= 0.3); dmin_all[s:s + 400] = np.minimum(dm, 1e6); arg[s:s + 400] = j
    return out, dmin_all, arg
GAP = lambda fd: max(2, int(round(0.07 / fd)))
def run_len(mask, gap):
    """最長的一串：中間最多連續漏 gap 格"""
    best = cur = miss = 0
    for v in mask:
        if v: cur += 1; miss = 0; best = max(best, cur)
        else:
            miss += 1
            if miss > gap: cur = 0
    return best
def fit(f, seed=0, shuffle=False, nh=5000):
    z = np.load(f, allow_pickle=True); m = json.loads(str(z["meta"])); H, W = [int(v) for v in z["shape"]]; g = geom(m, H); bx, by = m["ball"]; S = max(H, W) / 1280.0; fd = float(np.median(np.diff(z["ts"]))); rng = np.random.default_rng(seed)
    cz = z["cand"]; cz = cz[cz[:, 0] <= T1C]; fts, C = prep_c(cz, m, g, S, fd, name=os.path.basename(f)[:-4])
    if shuffle:
        """對照：把每一格的候選點換到別的時間（雜訊照舊，只有時間順序沒了）"""
        perm = rng.permutation(len(C)); C = [C[i] for i in perm]
    if not len(C) or sum(len(x) for x in C) < 6: return dict(ok=False, why="沒有候選點", m=m, g=g, n=0)
    K = max(len(x) for x in C); T = np.full((len(C), K, 2), np.nan); WT = np.zeros((len(C), K))
    for k, x in enumerate(C): T[k, :len(x), 0] = x[:, 1] - bx; T[k, :len(x), 1] = x[:, 2] - by; WT[k, :len(x)] = x[:, -1]
    def dense(mk_, ar_, pen=2.0):
        """最好的一段「連續命中」：命中加那一點的證據強度，沒命中扣分；零零星星的命中加不起來。回傳分數和那一段的起訖"""
        sc_ = np.where(mk_, WT[np.arange(len(mk_)), ar_], -pen) * (fd * 60); best_ = cur = 0.0; s0 = 0; seg = (0, -1)
        for i_, v_ in enumerate(sc_):
            if cur <= 0: cur = 0.0; s0 = i_
            cur += v_
            if cur > best_: best_ = cur; seg = (s0, i_)
        return float(best_), seg
    A = np.concatenate([np.stack([np.full(len(x), fts[k]), x[:, 1] - bx, x[:, 2] - by, x[:, 4], np.full(len(x), k), x[:, -1]], 1) for k, x in enumerate(C) if len(x)]); ang = np.arctan2(A[:, 1], -A[:, 2]); rad = np.hypot(A[:, 1], A[:, 2]); wz = np.minimum(A[:, 3], 10.0) ** 1.5 * (0.2 + A[:, 5]); pw = wz / wz.sum()
    I = rng.choice(len(A), size=nh, p=pw); pairs = []
    for i in I:
        ok = np.where((np.abs(ang - ang[i]) < 0.21) & (A[:, 0] > A[i, 0] + 1.5 * fd) & (rad > rad[i] * 1.03) & (A[:, 0] < A[i, 0] + 1.0))[0]
        if len(ok): pairs.append((i, rng.choice(ok, p=wz[ok] / wz[ok].sum())))
    if not pairs: return dict(ok=False, why="串不起來", m=m, g=g, n=0)
    pairs = np.array(list(set(pairs))); P1, P2 = A[pairs[:, 0], :3], A[pairs[:, 1], :3]; Ps = []
    for dt in (-fd, 0.0, fd):
        for ef in (0.2, 0.5, 0.9): Ps.append(solve2(P1, P2, dt, ef * g["e0"]))
    P = np.concatenate(Ps); P = P[np.all(np.isfinite(P), 1)]; P = P[plausible(P, g)]
    if not len(P): return dict(ok=False, why="沒有合理的線", m=m, g=g, n=0)
    tol0, tolk = 1.5 * S, 0.008; inl, dm, arg = score_many(P, fts, T, tol0, tolk, fd); sc = (inl * np.take_along_axis(WT[None].repeat(1, 0), arg[..., None].clip(0), 2)[..., 0] if False else inl * WT[np.arange(len(fts))[None, :], arg]).sum(1); order = np.argsort(-sc)[:40]; best = None
    for o in order:
        p = P[o]; mk = inl[o]; ar = arg[o]
        for it in range(5):
            if mk.sum() < 5: break
            pts = np.array([[fts[k], T[k, ar[k], 0], T[k, ar[k], 1]] for k in np.where(mk)[0]]); cand = []
            """阻力（κ）幾種都試，取落在線上最多的；容許誤差後面幾輪放寬一點（模型不是完全對）"""
            for kap in (0.0, 0.1, 0.25, 0.5, 0.9, 1.5):
                s_ = solve(pts, kap, p[5])
                if s_ is None: continue
                q = np.array([*s_, kap, p[5]])
                if plausible(q[None], g)[0]: cand.append(q)
            if not cand: break
            Q = np.array(cand); i2, d2, a2 = score_many(Q, fts, T, tol0, tolk * (1.0 if it < 2 else 1.5), fd); j = int(i2.sum(1).argmax())
            if i2[j].sum() < mk.sum() and it >= 2: break
            p, mk, ar = Q[j], i2[j], a2[j]
        ks_ = np.where(mk)[0]
        if len(ks_) >= 3:
            ext = np.hypot(T[ks_[-1], ar[ks_[-1]], 0] - T[ks_[0], ar[ks_[0]], 0], T[ks_[-1], ar[ks_[-1]], 1] - T[ks_[0], ar[ks_[0]], 1]) / g["h"]; val, seg = dense(mk, ar); val = val if ext >= 0.03 else 0.0
            if best is None or val > best[3]: mk2 = mk.copy(); mk2[:seg[0]] = False; mk2[seg[1] + 1:] = False; best = (p, mk2, ar, val, ext)
    if best is None: return dict(ok=False, why='串不起來', m=m, g=g, n=0)
    p, mk, ar, val, ext = best
    if mk.sum() < 3: return dict(ok=False, why='串不起來', m=m, g=g, n=0)
    """順著往後追：模型只是近似（風、側旋、阻力），最後幾點配一條二次曲線往後預測，附近有候選點就收，連續漏太多格就停"""
    ks = list(np.where(mk)[0]); ar = ar.copy(); grown = 0; miss = 0; k = ks[-1] + 1
    while k < len(fts) and miss <= max(4, int(0.12 / fd)) and len(ks) >= 5:
        kk = ks[-8:]; tt = fts[kk]; X = np.array([T[q, ar[q], 0] for q in kk]); Y = np.array([T[q, ar[q], 1] for q in kk]); deg = 2 if len(kk) >= 6 else 1; w = np.linspace(0.5, 1, len(kk))
        px = np.polyfit(tt - tt[-1], X, deg, w=w); py = np.polyfit(tt - tt[-1], Y, deg, w=w); d_t = fts[k] - tt[-1]; xp, yp = np.polyval(px, d_t), np.polyval(py, d_t); sp = np.hypot(px[-2], py[-2]) * fd
        d = np.hypot(T[k, :, 0] - xp, T[k, :, 1] - yp); d = np.where(np.isnan(d), 1e9, d); j = int(d.argmin())
        if d[j] <= max(2.5 * S, 0.6 * sp) * (1 + 0.5 * miss): ks.append(k); ar[k] = j; mk[k] = True; grown += 1; miss = 0
        else: miss += 1
        k += 1
    sgz = [[float(C[k][ar[k], 7]), float(C[k][ar[k], 4]), float(C[k][ar[k], 3]), float(C[k][ar[k], -1])] for k in ks]
    ks = np.array(ks); pts = np.array([[fts[k], T[k, ar[k], 0] + bx, T[k, ar[k], 1] + by] for k in ks]); u, y = predict(p, fts[ks]); res = np.hypot(pts[:, 1] - bx - u, pts[:, 2] - by - y)
    path = float(np.hypot(np.diff(pts[:, 1]), np.diff(pts[:, 2])).sum()) if len(pts) > 1 else 0.0
    return dict(ok=True, n=int(mk.sum()), run=run_len(mk, GAP(fd)), p=[float(x) for x in p], t0=float(fts[ks].min()), t1=float(fts[ks].max()), pts=[[float(v) for v in q] for q in pts], m=m, g=g, fd=fd, shape=[H, W], rms=float(np.sqrt((res ** 2).mean())), path=path / g["h"], S=S, ext=float(ext), val=float(val), grown=grown, sgz=sgz)
def draw(r, f, outd):
    import cv2
    G, ts, bg, m = load(os.path.join(CACHE, os.path.basename(f))); del G; im = (bg * 0.6).astype(np.uint8); z = np.load(f, allow_pickle=True); g = geom(m, bg.shape[0]); fts, C = prep_c(z["cand"], m, g, max(bg.shape[:2]) / 1280.0, 0, name=os.path.basename(f)[:-4])
    for t, x in zip(fts, C):
        col = cv2.cvtColor(np.uint8([[[int(min(t, 2.5) / 2.5 * 120), 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0].tolist()
        for q in x: cv2.circle(im, (int(q[1]), int(q[2])), 2, col, -1)
    if r["ok"]:
        tt = np.linspace(0, r["t1"], 200); u, y = predict(r["p"], tt); pl = np.stack([u + m["ball"][0], y + m["ball"][1]], 1).astype(np.int32); cv2.polylines(im, [pl], False, (255, 255, 255), 1)
        for q in r["pts"]: cv2.circle(im, (int(q[1]), int(q[2])), 7, (255, 0, 255) if len(q) < 5 or q[4] == 0 else (255, 255, 0) if q[4] == 1 else (0, 165, 255), 1)
    cv2.circle(im, (int(m["ball"][0]), int(m["ball"][1])), 12, (255, 255, 255), 2); H, W = im.shape[:2]; k = 960 / max(H, W); im = cv2.resize(im, (int(W * k), int(H * k)))
    cv2.putText(im, os.path.basename(f)[:-4][-44:], (4, 16), 0, 0.45, (255, 255, 255), 1); cv2.putText(im, "n%d run%d val%.0f null%s ext%.2f t%.2f-%.2f" % (r.get("n", 0), r.get("run", 0), r.get("val", 0), r.get("null", "-"), r.get("ext", 0), r.get("t0", 0), r.get("t1", 0)), (4, 34), 0, 0.5, (0, 255, 255), 1)
    cv2.imwrite(os.path.join(outd, os.path.basename(f)[:-4] + ".jpg"), im, [1, 85])
def job(args):
    f, outd, null = args; r = fit(f)
    if null: r["null"] = round(max(fit(f, seed=s, shuffle=True).get("val", 0) for s in (1, 2, 3)), 1)
    if outd: draw(r, f, outd)
    r.pop("m", None); r["file"] = os.path.basename(f); return r
if __name__ == "__main__":
    from multiprocessing import Pool
    a = sys.argv; outd = a[1]; os.makedirs(outd, exist_ok=True); only = a[a.index("--only") + 1] if "--only" in a else None
    fs = [f for f in sorted(glob.glob(os.path.join(CAND, "*.npz"))) if (not only or only in f) and np.load(f, allow_pickle=True)["cand"].shape[1] == 13]; R = []
    with Pool(14) as P:
        for r in P.imap_unordered(job, [(f, outd, "--null" in a) for f in fs]): R.append(r); print(r["file"][:52], r["ok"], "n", r.get("n"), "run", r.get("run"), "null", r.get("null"), "t", round(r.get("t0", 0), 2), round(r.get("t1", 0), 2), "rms", round(r.get("rms", 0), 1), "ext", round(r.get("ext", 0), 2), "val", round(r.get("val", 0), 1), flush=True)
    json.dump(R, open(os.path.join(outd, "fit.json"), "w"))
