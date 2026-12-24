"""Stack-along-the-path search for the ball after the app's last point (study, 2026-12-25).
usage: python ev.py <meta dir> <all.json> <out dir> [--only frag,frag] [--jobs 3] [--sec 7] [--pic]
Per swing with a line: from the app's last accepted point onwards, windows of N frames; every smooth continuation (end offset e, bend c) of the
app's curve is scored by the summed matched-filter response |z| of the frames along it; accepted only when the best continuation beats the same
search run on 16 displaced copies of the corridor (the local noise, measured in the same frames). Writes <out>/<name>.json."""
import sys, os, json, subprocess, numpy as np, cv2
from multiprocessing import Pool
cv2.setNumThreads(1); a = sys.argv; ROOT = "/home/milai/mi_golf_task"
opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
LINE = "--noline" not in a
def load(m, SEC):
    ff = list(m["ff"]) if "ff" in m else None; f = m.get("file") or ff[ff.index("-i") + 1]; dt = float(np.median(np.diff(m["tabs"]))); T0 = m["tabs"][0]; W, H = m["W"], m["H"]
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", "-read_intervals", "%.3f%%+%.1f" % (max(0, T0 - 2), SEC + 6), f], capture_output=True, text=True, cwd=ROOT).stdout.split()
    pts = np.array(sorted(float(x.strip(",")) for x in p if x.strip(",") not in ("", "N/A"))); pts = pts[pts > T0 - 0.4 * dt]; pts = pts[pts < m["hit0"] + SEC]; n = len(pts)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-ss", "%.4f" % (T0 - dt * 0.4), "-i", f, "-frames:v", str(n), "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, cwd=ROOT).stdout
    n2 = len(raw) // (W * H); n = min(n, n2); return np.frombuffer(raw, np.uint8, n * W * H).reshape(n, H, W), pts[:n] - m["hit0"]
def shake(G, ts, yh, h, bx):
    H, W = G.shape[1:]; k0 = int(np.argmin(np.abs(ts + 0.15))); y0, y1 = int(max(0, yh - .25 * H)), int(min(H, yh + .25 * H)); mk = np.zeros((H, W), np.uint8); mk[y0:y1] = 255; mk[:, int(max(0, bx - .75 * h)):int(bx + .12 * h)] = 0
    p0 = cv2.goodFeaturesToTrack(G[k0], 300, 0.01, 12, mask=mk); I = np.float64([[1, 0, 0], [0, 1, 0]]); M = [I] * len(G)
    if p0 is None or len(p0) < 12: return M, False
    st = True
    for rng in (range(k0, len(G)), range(k0, -1, -1)):
        prev = p0.copy()
        for k in rng:
            q, s, _ = cv2.calcOpticalFlowPyrLK(G[k0], G[k], p0, prev.copy(), winSize=(25, 25), maxLevel=3, flags=cv2.OPTFLOW_USE_INITIAL_FLOW); ok = s.ravel() == 1
            if ok.sum() < 10: M[k] = M[k - 1]; continue
            A, inl = cv2.estimateAffinePartial2D(q[ok], p0[ok], ransacReprojThreshold=1.5)
            if A is None or inl.sum() < 8: M[k] = M[k - 1]; continue
            M[k] = A; prev = cv2.transform(p0, cv2.invertAffineTransform(A)).astype(np.float32)
            if np.hypot(A[0, 2] + A[0, 0] * W / 2 + A[0, 1] * yh - W / 2, A[1, 2] + A[1, 0] * W / 2 + A[1, 1] * yh - yh) > 1.5: st = False
    return ([I] * len(G), False) if st else (M, True)
def med4(a, b, c, d): lo = np.minimum(np.minimum(a, b), np.minimum(c, d)); hi = np.maximum(np.maximum(a, b), np.maximum(c, d)); return (a + b + c + d - lo - hi) * 0.5
class Sw:
    def __init__(s, r, m, SEC):
        s.r, s.m = r, m; G, ts = load(m, SEC); s.ts = ts - (r.get("shift") or 0); s.n = len(G); s.W, s.H = m["W"], m["H"]; bx, by = r.get("ball") or m["guess"]; s.h = m["h"]; yh = r.get("sky") or s.H * .55
        s.M, s.shk = shake(G, s.ts, yh, s.h, bx); s.G = G; s.cache = {}
    def patch(s, k, cx, cy, hw):
        """float32 patch of steady frame k, centre (cx,cy) integer, half width hw (replicated at the borders)"""
        key = (k, cx, cy, hw)
        if s.shk:
            M = s.M[k].copy(); Mi = cv2.invertAffineTransform(M); Mi[:, 2] += Mi[:, :2] @ np.array([cx - hw, cy - hw], float)
            return s.inj_add(k, cx, cy, hw, cv2.warpAffine(s.G[k], Mi, (2 * hw + 1, 2 * hw + 1), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(np.float32))
        g = s.G[k]; x0, y0 = cx - hw, cy - hw; xs = np.clip(np.arange(x0, x0 + 2 * hw + 1), 0, s.W - 1); ys = np.clip(np.arange(y0, y0 + 2 * hw + 1), 0, s.H - 1); P = g[np.ix_(ys, xs)].astype(np.float32)
        return s.inj_add(k, cx, cy, hw, P)
    def inj_add(s, k, cx, cy, hw, P):
        """injection test: add a small blob (sigma 0.8 px) of amplitude inj[k][2] at inj[k][:2]"""
        q = getattr(s, "inj", {}).get(k)
        if q is None: return P
        x, y, A = q; gy, gx = np.mgrid[cy - hw:cy + hw + 1, cx - hw:cx + hw + 1]; return P + A * np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / (2 * .8 ** 2)).astype(np.float32)
    def zmap(s, k, cx, cy, hw, lag):
        """signed response / local noise in a patch: frame k minus the median of 4 frames at +-lag, +-(2lag+1); small-blob filter; divided by the local level of the same filter"""
        p, q = lag, 2 * lag + 1; j = [k - q, k - p, k + p, k + q]
        if j[0] < 0 or j[3] >= s.n: j = [max(0, min(s.n - 1, i)) for i in j]
        if len(set(j)) < 3: return None
        P = [s.patch(i, cx, cy, hw + 16) for i in j]; d = s.patch(k, cx, cy, hw + 16) - med4(*P); b = cv2.GaussianBlur(d, (0, 0), 1.0) - cv2.GaussianBlur(d, (0, 0), 3.0); ab = np.abs(b)
        # robust local noise: median of |b| in 31x31 (a club shaft or an edge covers little of it), not the mean
        sd = cv2.medianBlur(np.clip(ab * 40, 0, 255).astype(np.uint8), 31).astype(np.float32) / 40 * 1.4826 + 0.25
        # blob, not a line or an edge: the response must stand above both neighbours 3 px away in every one of 4 directions (same sign counts, opposite sign is ignored)
        if LINE:
            out = []
            for sg in (1, -1):
                p = sg * b; m = None
                for dx, dy in ((3, 0), (0, 3), (2, 2), (2, -2)):
                    n1 = np.roll(p, (dy, dx), (0, 1)); n2 = np.roll(p, (-dy, -dx), (0, 1)); v = p - np.maximum(np.maximum(n1, n2), 0); m = v if m is None else np.minimum(m, v)
                out.append(np.where(m >= .5 * p - sd, np.maximum(m, 0), 0))
            bb = out[0] - out[1]
        else: bb = b
        z = bb / sd
        return z[16:-16, 16:-16], b[16:-16, 16:-16], sd[16:-16, 16:-16]
N, DEC = 14, [(np.cos(a_) * d_, np.sin(a_) * d_) for d_ in (44, 60, 76) for a_ in np.arange(10) * np.pi / 5 + d_]
def hyps(R):
    st = 1 if R <= 10 else 2; e = [(x, y) for x in range(-R, R + 1, st) for y in range(-R, R + 1, st) if x * x + y * y <= R * R]; c = [(x, y) for x in (-3, -1.5, 0, 1.5, 3) for y in (-3, -1.5, 0, 1.5, 3)]
    E = np.array([(ex, ey, cx, cy) for ex, ey in e for cx, cy in c], np.float32); return E
def search(Z, ctr, R, u, w):
    """Z: list of (z map, origin x, origin y) for the window frames; ctr: predicted centre per frame; u = fraction 0..1 along the window; w = weights.
    returns best (score, hyp, per-frame z) over all hypotheses around ctr"""
    E = hyps(R); S = np.zeros(len(E), np.float32); per = []
    for (z, ox, oy), c, ui, wi in zip(Z, ctr, u, w):
        if z is None: per.append(None); continue
        x = np.rint(c[0] + E[:, 0] * ui + E[:, 2] * 4 * ui * (1 - ui) - ox).astype(int); y = np.rint(c[1] + E[:, 1] * ui + E[:, 3] * 4 * ui * (1 - ui) - oy).astype(int); ok = (x >= 0) & (y >= 0) & (x < z.shape[1]) & (y < z.shape[0]); v = np.zeros(len(E), np.float32); v[ok] = z[y[ok], x[ok]]; per.append(v); S += wi * np.minimum(v, 6.0)
    i = int(np.argmax(S)); return float(S[i]), E[i], [None if v is None else float(v[i]) for v in per]
def run(s, pol_try=(1, -1), extra=()):
    r = s.r; q = r["phys"]; t0 = q["t0"]; C = np.array(r["curve"]); ts = s.ts
    def at(t): i = (t - t0) / .01; i = np.clip(i, 0, len(C) - 1); return np.array([np.interp(i, np.arange(len(C)), C[:, 1]), np.interp(i, np.arange(len(C)), C[:, 2])])
    tend = t0 + (len(C) - 1) * .01; pts = [p for p, i in zip(r["pts"], q["inl"]) if i]; pts = pts + [[p["t"], p["x"], p["y"]] for p in extra]; hist = [(p[0], np.array(p[1:3]) - at(p[0])) for p in pts][-8:]
    # what the ball looks like where the app followed it (polarity and strength), measured with the same filter
    own = []
    for p in pts[-10:]:
        k = int(np.argmin(np.abs(ts - p[0])))
        if abs(ts[k] - p[0]) > .02: continue
        v = np.hypot(*(at(ts[k] + .033) - at(ts[k]))); lag = int(np.clip(np.ceil(3 / max(v, .05)), 2, 15)); o = s.zmap(k, int(round(p[1])), int(round(p[2])), 4, lag)
        if o is not None: zz = o[0]; i = np.unravel_index(np.argmax(np.abs(zz)), zz.shape); own.append(float(zz[i]))
    pol0 = 1 if not own or np.median(own) >= 0 else -1
    found = []; wins = []; ke = int(np.argmin(np.abs(ts - pts[-1][0]))); fails = 0; gap0 = ts[ke]
    while True:
        ks = [k for k in range(ke + 1, ke + 1 + N) if k < s.n - 5 and ts[k] < tend]
        if len(ks) < 8: why = "end of frames" if ke + N >= s.n - 5 else "landed"; break
        # offset model: linear in time over the last points
        A = np.array([[x[0], *x[1]] for x in hist[-10:]]); o0 = A[-3:, 1:].mean(0); vo = np.zeros(2)
        if len(A) >= 5 and A[-1, 0] - A[0, 0] > .15: vo = np.array([np.polyfit(A[:, 0], A[:, c], 1)[0] for c in (1, 2)]); vo = np.clip(vo, -25, 25); o0 = np.array([np.polyval(np.polyfit(A[:, 0], A[:, c], 1), A[-1, 0]) for c in (1, 2)])
        tl = hist[-1][0]; ctr = [at(ts[k]) + o0 + vo * (ts[k] - tl) for k in ks]; gap = ts[ks[0]] - tl; R = int(min(26, 6 + 14 * gap + 6 * (ts[ks[-1]] - ts[ks[0]]) / .45))
        cx, cy = np.rint(np.mean(ctr, 0)).astype(int); ext = np.max(np.abs(np.array(ctr) - [cx, cy])); hw = int(ext + R + 76 + 8)
        if not (-40 < cx < s.W + 40 and -40 < cy < s.H + 40): why = "left the picture"; break
        Zs = []
        for k, c in zip(ks, ctr):
            v = np.hypot(*(at(ts[k] + .033) - at(ts[k]) + vo * .033)); lag = int(np.clip(np.ceil(3 / max(v, .05)), 2, 15)); o = s.zmap(k, cx, cy, hw, lag); Zs.append(o)
        u = [(ts[k] - tl) / (ts[ks[-1]] - tl) for k in ks]; best = None
        for pol in pol_try:
            Z = [(None, 0, 0) if o is None else (cv2.dilate(np.maximum(pol * o[0], 0), np.ones((3, 3), np.uint8)), cx - hw, cy - hw) for o in Zs]; w = np.ones(len(ks))
            sc, e, per = search(Z, ctr, R, u, w); dec = [search(Z, [c + np.array(d) for c in ctr], R, u, w)[0] for d in DEC]
            mu, sd = np.mean(dec), np.std(dec) + .5; g = (sc - mu) / sd
            if best is None or g > best["g"]: best = dict(g=g, sc=sc, e=e, per=per, pol=pol, dmax=max(dec), mu=mu, sd=sd)
        hit = sum(1 for v in best["per"] if v is not None and v >= 1.5); ok = best["g"] > 5 and best["sc"] > 1.3 * best["dmax"] and hit >= len(ks) // 2
        win = dict(t0=round(float(ts[ks[0]]), 3), t1=round(float(ts[ks[-1]]), 3), R=R, g=round(best["g"], 1), sc=round(best["sc"], 1), dmax=round(best["dmax"], 1), mu=round(float(best["mu"]), 1), hit=hit, n=len(ks), pol=best["pol"], ok=bool(ok), per=[None if v is None else round(v, 1) for v in best["per"]], noise=round(float(np.median([np.median(o[2]) for o in Zs if o is not None])), 2)); wins.append(win)
        if not ok:
            fails += 1; ke += N // 2
            if ts[min(ke, s.n - 1)] - tl > 0.8: why = "nothing within reach for 0.8 s"; break
            continue
        e = best["e"]; last = None
        for k, c, ui, o in zip(ks, ctr, u, Zs):
            if o is None: continue
            p = c + e[:2] * ui + e[2:] * 4 * ui * (1 - ui); x, y = np.rint(p - [cx - hw, cy - hw]).astype(int); zz = best["pol"] * o[0][y - 2:y + 3, x - 2:x + 3]
            if zz.shape != (5, 5): continue
            j = np.unravel_index(np.argmax(zz), zz.shape); v = float(zz[j])
            if v < 1.8: continue
            # sub-pixel centre: centroid of the positive response 5x5 around the peak
            yy, xx = y - 2 + j[0], x - 2 + j[1]; bb = np.maximum(best["pol"] * o[1][yy - 2:yy + 3, xx - 2:xx + 3], 0)
            if bb.shape == (5, 5) and bb.sum() > 0: gy, gx = np.mgrid[-2:3, -2:3]; P = np.array([xx + (bb * gx).sum() / bb.sum() + cx - hw, yy + (bb * gy).sum() / bb.sum() + cy - hw])
            else: P = np.array([xx + cx - hw, yy + cy - hw], float)
            found.append(dict(k=int(k), t=round(float(ts[k]), 4), x=round(float(P[0]), 2), y=round(float(P[1]), 2), z=round(v, 1), amp=round(float(best["pol"] * o[1][yy, xx]), 1))); hist.append((ts[k], P - at(ts[k]))); last = k
        if last is None: fails += 1; ke += N // 2; continue
        ke = last; fails = 0
    return dict(name=r["name"], app_last=round(float(pts[-1][0]), 3), lands=round(float(tend), 2), frames_to=round(float(ts[-1]), 2), own_z=[round(v, 1) for v in own], pol=pol0, found=found, last=found[-1]["t"] if found else None, stop=why, wins=wins, shk=bool(s.shk))
def inject(job):
    """sensitivity where the search stopped: put a blob of z times the local noise on a path that drifts away from the curve (random direction, 3-10 px/s) and see whether the same search finds it"""
    r, META, OUT, SEC, ZL = job
    try:
        o0 = json.load(open(os.path.join(OUT, r["name"] + ".json")))
        if o0["stop"] == "landed": return r["name"], "landed"
        m = json.load(open(os.path.join(META, r["name"], "meta.json"))); s = Sw(r, m, SEC); q = r["phys"]; t0 = q["t0"]; C = np.array(r["curve"]); ts = s.ts; import zlib; rng = np.random.RandomState(zlib.crc32(r["name"].encode()) % 2 ** 31)
        at = lambda t: np.array([np.interp(np.clip((t - t0) / .01, 0, len(C) - 1), np.arange(len(C)), C[:, c]) for c in (1, 2)]); F = o0["found"]; pts = [p for p, i in zip(r["pts"], q["inl"]) if i]; lastp = [F[-1]["t"], F[-1]["x"], F[-1]["y"]] if F else pts[-1]; tl = lastp[0]; off = np.array(lastp[1:3]) - at(tl)
        W = [w for w in o0["wins"] if not w["ok"]]; noise = float(np.median([w["noise"] for w in W])) if W else .4; res = {}
        for z in ZL:
            a_ = rng.uniform(0, 2 * np.pi); dr = rng.uniform(3, 10) * np.array([np.cos(a_), np.sin(a_)]); pol = o0["pol"]; s.inj = {}
            for k in range(len(ts)):
                if tl + .01 < ts[k] < tl + 1.0: p = at(ts[k]) + off + dr * (ts[k] - tl); s.inj[k] = (p[0], p[1], pol * z * noise / .42)
            o = run(s, extra=F); G = [p for p in o["found"] if p["t"] > tl + .01]; d = [np.hypot(p["x"] - s.inj[p["k"]][0], p["y"] - s.inj[p["k"]][1]) for p in G if p["k"] in s.inj]; res[str(z)] = dict(n=len(d), ok=int(sum(v < 2 for v in d)), zmed=float(np.median([p["z"] for p in G])) if G else 0)
        json.dump(dict(name=r["name"], noise=noise, res=res), open(os.path.join(OUT, "inj_" + r["name"] + ".json"), "w")); return r["name"], str(res)
    except Exception:
        import traceback; return r["name"], "ERR " + traceback.format_exc()[-600:]
def one(job):
    r, META, OUT, SEC = job
    try:
        m = json.load(open(os.path.join(META, r["name"], "meta.json"))); s = Sw(r, m, SEC); o = run(s); json.dump(o, open(os.path.join(OUT, r["name"] + ".json"), "w")); return r["name"], "app %.2f -> %s (%d pts) lands %.1f stop: %s" % (o["app_last"], o["last"], len(o["found"]), o["lands"], o["stop"])
    except Exception:
        import traceback; return r["name"], "ERR " + traceback.format_exc()[-600:]
if __name__ == "__main__":
    META, RES, OUT = a[1:4]; ONLY = [x for x in opt("--only", "").split(",") if x]; os.makedirs(OUT, exist_ok=True)
    A = [r for r in json.load(open(RES)) if r.get("phys") and r.get("curve") and (not ONLY or any(o in r["name"] for o in ONLY)) and not os.path.exists(os.path.join(OUT, r["name"] + ".json"))]
    if "--inject" in a:
        A = [r for r in json.load(open(RES)) if r.get("phys") and r.get("curve") and (not ONLY or any(o in r["name"] for o in ONLY)) and os.path.exists(os.path.join(OUT, r["name"] + ".json")) and not os.path.exists(os.path.join(OUT, "inj_" + r["name"] + ".json"))]
        with Pool(opt("--jobs", 3)) as p:
            for i, (n, msg) in enumerate(p.imap_unordered(inject, [(r, META, OUT, opt("--sec", 7.0), [float(v) for v in opt("--inject", "3").split(",")]) for r in A], chunksize=1)): print(i + 1, len(A), n[-34:], msg, flush=True)
        sys.exit()
    with Pool(opt("--jobs", 3)) as p:
        for i, (n, msg) in enumerate(p.imap_unordered(one, [(r, META, OUT, opt("--sec", 7.0)) for r in A], chunksize=1)): print(i + 1, len(A), n[-34:], msg, flush=True)
