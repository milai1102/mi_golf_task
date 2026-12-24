"""姿勢研究共用：讀每一格的骨架（dense_pose.py 的 npz）、照網頁同一套規則校正關鍵畫面、算各種量。座標：x 乘上寬高比，所以 x、y 同一個單位（畫面高）。"""
import numpy as np, os, glob, json
NOSE, LEAR, REAR, LS, RS, LE, RE, LW, RW, LH, RH, LK, RK, LA, RA, LHEEL, RHEEL, LTOE, RTOE = 0, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32
def load(f, model="lite"):
    z = np.load(f, allow_pickle=True); L = z[model].astype(float); asp = z["wh"][0] / z["wh"][1]; P = L[:, :, :2].copy(); P[:, :, 0] *= asp
    return dict(t=z["t"], P=P, V=L[:, :, 3], Z=L[:, :, 2], keys=dict(zip(("addr", "take", "top", "hit", "fin"), z["keys"])), chip=bool(z["chip"]), asp=asp, f=os.path.basename(f))
def mid(P, a, b): return (P[:, a] + P[:, b]) / 2
def hands(D):
    P, V = D["P"], D["V"]; wa, wb = np.maximum(V[:, LW], 0.05)[:, None], np.maximum(V[:, RW], 0.05)[:, None]; return (P[:, LW] * wa + P[:, RW] * wb) / (wa + wb)
def series(D):
    P = D["P"]; S, H, W = mid(P, LS, RS), mid(P, LH, RH), hands(D); tor = np.hypot(*(S - H).T); return S, H, W, tor
def refine(D):
    """照 analyze.js 的 refine：起桿＝雙手最後一次還停在站姿位置；頂點＝雙手最高；擊球＝頂點之後雙手回到最接近站姿位置的那一格"""
    t, K = D["t"], dict(D["keys"]); S, H, W, tor = series(D); ok = np.isfinite(tor) & (tor > 0.04); T0 = np.nanmedian(tor[ok]) if ok.any() else np.nan
    h, x = (H[:, 1] - W[:, 1]) / tor, (W[:, 0] - H[:, 0]) / tor; fd = np.median(np.diff(t)); out = dict(K); out["fine"] = False
    w0 = min(K["take"], K["top"] - 0.6) - 0.9; b = (t >= w0) & (t <= w0 + 0.45) & ok
    i_t = [i for i in range(len(t)) if w0 <= t[i] <= K["top"] - 0.1 and ok[i]]
    if b.sum() >= 3 and len(i_t) > 3:
        rh, rx = np.median(h[b]), np.median(x[b]); d = np.hypot(h - rh, x - rx); j = next((k for k, i in enumerate(i_t) if d[i] > 0.18 and all(d[q] > 0.12 for q in i_t[k:])), -1)
        if j >= 1:
            i = j
            while i > 0 and d[i_t[i]] > 0.05: i -= 1
            nt = (t[i_t[i]] + t[i_t[min(i + 1, j)]]) / 2
            if nt < K["top"] - 0.25: out["take"] = nt; out["addr"] = nt - 0.3
    ia = int(np.argmin(np.abs(t - out["addr"]))); win = [i for i in range(len(t)) if K["top"] - 0.25 <= t[i] <= K["hit"] + 0.25 and ok[i]]
    if len(win) >= 4:
        c = [i for i in win if t[i] <= K["top"] + 0.2]; it = max(c, key=lambda i: h[i]) if c else win[0]; aft = [i for i in win if t[i] > t[it] + 0.05]
        if aft:
            ih = min(aft, key=lambda i: np.hypot(h[i] - h[ia], x[i] - x[ia])) if ok[ia] else min(aft, key=lambda i: h[i])
            if 0.08 <= t[ih] - t[it] <= 0.75: out["top"], out["hit"], out["fine"] = t[it], t[ih], True; out["fin"] = max(out["fin"], out["hit"] + 0.3)
    return out
def ix(D, tt): return int(np.argmin(np.abs(D["t"] - tt)))
def ang(a, b, c):
    v1, v2 = a - b, c - b; return np.degrees(np.arccos(np.clip((v1 * v2).sum(-1) / (np.hypot(*v1.T) * np.hypot(*v2.T) + 1e-9), -1, 1)))
def files(d): return sorted(glob.glob(d + "/*.npz"))
def measure(D, K=None):
    """一桿的量（從正後方拍，都是畫面裡看得到的方向）。長度單位：站姿高度 SH（腳踝到耳朵）；+x＝往球的方向。"""
    K = K or refine(D); t, P, V = D["t"], D["P"], D["V"]; S, H, W, tor = series(D); head = (P[:, NOSE] + P[:, LEAR] + P[:, REAR]) / 3; A = mid(P, LA, RA); r = {}
    wa = (t >= K["take"] - 0.45) & (t <= K["take"] - 0.08) & np.isfinite(tor)
    if wa.sum() < 3: return None
    m = lambda X: np.nanmedian(X[wa], axis=0); S0, H0, W0, N0, A0, tor0 = m(S), m(H), m(W), m(head), m(A), np.nanmedian(tor[wa]); SH = A0[1] - N0[1]; sg = 1 if W0[0] > H0[0] else -1
    sp = lambda s, h: np.degrees(np.arctan2(abs(s[0] - h[0]), h[1] - s[1])); spS = np.degrees(np.arctan2(np.abs(S[:, 0] - H[:, 0]), H[:, 1] - S[:, 1]))
    r.update(sg=sg, tor0=tor0, SH=SH, spine=sp(S0, H0), spine_sd=np.nanstd(spS[wa]), n_addr=int(wa.sum()), shW=abs(m(P[:, LS])[0] - m(P[:, RS])[0]) / tor0)
    side = LK if (V[wa][:, [LK, LA]].sum() >= V[wa][:, [RK, RA]].sum()) else RK; kn = 180 - ang(P[:, side - 2], P[:, side], P[:, side + 2]); r["knee"] = np.nanmedian(kn[wa]); r["knee_sd"] = np.nanstd(kn[wa])
    r["armhang"] = (W0[0] - S0[0]) * sg / SH; r["handsHip"] = (W0[0] - H0[0]) * sg / SH; r["headFwd"] = (N0[0] - A0[0]) * sg / SH; r["hipBack"] = (H0[0] - A0[0]) * sg / SH; r["shFwd"] = (S0[0] - A0[0]) * sg / SH
    it, ih, ifn = ix(D, K["top"]), ix(D, K["hit"]), ix(D, K["fin"]); med3 = lambda X, i: np.nanmedian(X[max(0, i - 1):i + 2], axis=0)
    for nm, i in (("top", it), ("hit", ih)):
        r["spine_" + nm] = sp(med3(S, i), med3(H, i)); r["rise_" + nm] = r["spine"] - r["spine_" + nm]; r["hip_" + nm] = (med3(H, i)[0] - H0[0]) * sg / SH; r["hipUp_" + nm] = (H0[1] - med3(H, i)[1]) / SH
        r["headUp_" + nm] = (N0[1] - med3(head, i)[1]) / SH; r["headFwd_" + nm] = (med3(head, i)[0] - N0[0]) * sg / SH; r["ankle_" + nm] = np.hypot(*(med3(A, i) - A0)) / SH
    dn = slice(it, ih + 1); r["hip_max"] = np.nanmax((H[dn, 0] - H0[0]) * sg) / SH if ih > it else np.nan; r["headUp_max"] = np.nanmax(N0[1] - head[dn, 1]) / SH if ih > it else np.nan; r["headUp_min"] = np.nanmin(N0[1] - head[dn, 1]) / SH if ih > it else np.nan
    r["topHands"] = (S[it, 1] - W[it, 1]) / tor0; r["topDepth"] = (W[it, 0] - S[it, 0]) * sg / SH; r["topHandsSH"] = (S[it, 1] - W[it, 1]) / SH
    bend = lambda s, e, w: 180 - ang(P[it, s], P[it, e], P[it, w]); bl, br = bend(LS, LE, LW), bend(RS, RE, RW); r["trailElbow"], r["leadArm"] = max(bl, br), min(bl, br)
    r["finHands"] = (head[ifn, 1] - W[ifn, 1]) / tor0; r["back"], r["down"] = K["top"] - K["take"], K["hit"] - K["top"]; r["tempo"] = r["back"] / r["down"] if r["down"] > 0.03 else np.nan
    # 手的路徑：下桿和上桿在同一個高度時，手離身體的水平差（+＝下桿比較外面、往球那邊＝過頂的方向）
    i0 = ix(D, K["take"]); bx, by = (W[i0:it + 1, 0] - H0[0]) * sg / SH, (H0[1] - W[i0:it + 1, 1]) / SH; dx, dy = (W[it:ih + 1, 0] - H0[0]) * sg / SH, (H0[1] - W[it:ih + 1, 1]) / SH
    r["ott"] = np.nan; r["ott_n"] = 0
    if len(by) >= 4 and len(dy) >= 3 and np.nanmax(by) - np.nanmin(by) > 0.15:
        lo, hi = max(np.nanmin(by), np.nanmin(dy)), min(np.nanmax(by), np.nanmax(dy)); lv = np.linspace(lo + 0.35 * (hi - lo), lo + 0.85 * (hi - lo), 6)
        ob, od = np.argsort(by), np.argsort(dy); xb, xd = np.interp(lv, by[ob], bx[ob]), np.interp(lv, dy[od], dx[od]); r["ott"] = float(np.mean(xd - xb)); r["ott_n"] = int(((dy > lv[0]) & (dy < lv[-1])).sum())
    r["vis_w"] = float(np.nanmin(V[[it, ih]][:, [LW, RW]].max(1))); r["K"] = K
    return r
def seg_measure(D, Z, K=None):
    """人形遮罩的量：背的線（站姿）、臀部最後面的點（站姿→擊球往球移動多少）、頭頂的高度。Z＝seg_edge.py 的 npz"""
    K = K or refine(D); t, P = D["t"], D["P"]; S, H, W, tor = series(D); head = (P[:, NOSE] + P[:, LEAR] + P[:, REAR]) / 3; A = mid(P, LA, RA); r = {}
    if "addr" not in Z: return None
    def fr(nm):
        E = Z[nm]; i = int(E[0, 3]); return E, i
    E, i = fr("addr"); sg = 1 if W[i, 0] > H[i, 0] else -1; SH = A[i, 1] - head[i, 1]; rear = lambda E: E[:, 1] if sg > 0 else E[:, 2]; ty = H[i, 1] - S[i, 1]
    def backline(E, i):
        y = E[:, 0]; x = rear(E); ok = (y > S[i, 1] + 0.12 * ty) & (y < H[i, 1] - 0.22 * ty) & np.isfinite(x)
        if ok.sum() < 6: return np.nan, None
        a, b = np.polyfit(y[ok], x[ok], 1); res = x[ok] - (a * y[ok] + b); k2 = np.abs(res) < 2.5 * np.std(res) + 1e-6
        if k2.sum() >= 6: a, b = np.polyfit(y[ok][k2], x[ok][k2], 1)
        return float(np.degrees(np.arctan(-a * sg))), (a, b)
    def butt(E, i):
        y = E[:, 0]; x = rear(E); ok = (y > H[i, 1] - 0.18 * ty) & (y < H[i, 1] + 0.30 * ty) & np.isfinite(x)
        return float((np.min(x[ok]) if sg > 0 else np.max(x[ok]))) if ok.sum() >= 3 else np.nan
    def headtop(E, i):
        y = E[:, 0]; ok = np.isfinite(E[:, 1]); return float(y[ok].min()) if ok.any() else np.nan
    r["back"], ln = backline(E, i); r["butt0"] = butt(E, i); r["htop0"] = headtop(E, i); r["sg"], r["SH"], r["i0"], r["line"] = sg, SH, i, ln
    for nm in ("top", "mid", "hit"):
        if nm not in Z: continue
        E2, j = fr(nm); r["butt_" + nm] = (butt(E2, j) - r["butt0"]) * sg / SH; r["bx_" + nm] = butt(E2, j); r["back_" + nm] = backline(E2, j)[0]
        if nm == "hit": r["htop_hit"] = (r["htop0"] - headtop(E2, j)) / SH; r["hy_hit"] = headtop(E2, j)
    return r
