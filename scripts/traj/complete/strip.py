"""Enlarged frame strip along the app's curve after its last point: top row = the picture (contrast stretched), bottom row = frame minus the median of 4 neighbours (grey = no change).
Tick marks = where the curve says the ball is; green dot = point the stack search accepted. Under each frame: seconds after impact and the response/noise at the best continuation.
usage: python strip.py <meta> <all.json> <tbd dir> <out dir> name[,name] [--from s] [--n 24] [--step 1] [--hw 40]"""
import sys, os, json, numpy as np, cv2
sys.argv, a = sys.argv[:1], sys.argv; import importlib.util
sp = importlib.util.spec_from_file_location("ev", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ev.py")); ev = importlib.util.module_from_spec(sp); sp.loader.exec_module(ev)
opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
META, RES, TBD, OUT = a[1:5]; os.makedirs(OUT, exist_ok=True); RESD = {r["name"]: r for r in json.load(open(RES))}; NF, STEP, HW, SC = opt("--n", 24), opt("--step", 1), opt("--hw", 40), 3
for n in [x for f in a[5].split(",") for x in RESD if f in x]:
    r = RESD[n]; q = r.get("phys")
    if not q: continue
    m = json.load(open(os.path.join(META, n, "meta.json"))); s = ev.Sw(r, m, 7.0); C = np.array(r["curve"]); t0 = q["t0"]; o = json.load(open(os.path.join(TBD, n + ".json"))) if os.path.exists(os.path.join(TBD, n + ".json")) else {"found": [], "app_last": [p for p, i in zip(r["pts"], q["inl"]) if i][-1][0]}
    at = lambda t: np.array([np.interp(np.clip((t - t0) / .01, 0, len(C) - 1), np.arange(len(C)), C[:, c]) for c in (1, 2)]); F = {p["k"]: p for p in o["found"]}; AP = {int(np.argmin(np.abs(s.ts - p[0]))): p for p, i in zip(r["pts"], q["inl"]) if i}
    k0 = int(np.argmin(np.abs(s.ts - opt("--from", o["app_last"] - .07)))); tiles = []
    for k in range(k0, min(s.n - 1, k0 + NF * STEP), STEP):
        c = at(s.ts[k]); cx, cy = np.rint(c).astype(int); P = s.patch(k, cx, cy, HW); v = np.hypot(*(at(s.ts[k] + .033) - c)); lag = int(np.clip(np.ceil(3 / max(v, .05)), 2, 15)); j = [max(0, min(s.n - 1, i)) for i in (k - 2 * lag - 1, k - lag, k + lag, k + 2 * lag + 1)]; d = P - ev.med4(*[s.patch(i, cx, cy, HW) for i in j])
        lo, hi = np.percentile(P, 1), np.percentile(P, 99); A = np.clip((P - lo) / max(8, hi - lo) * 255, 0, 255).astype(np.uint8); B = np.clip(128 + d * 6, 0, 255).astype(np.uint8); T = [cv2.cvtColor(cv2.resize(x, None, fx=SC, fy=SC, interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR) for x in (A, B)]
        for im in T:
            u = (c - [cx, cy] + HW + .5) * SC; cv2.line(im, (int(u[0]) - 16, int(u[1])), (int(u[0]) - 7, int(u[1])), (0, 255, 255), 1); cv2.line(im, (int(u[0]) + 7, int(u[1])), (int(u[0]) + 16, int(u[1])), (0, 255, 255), 1)
            for dic, col in ((F, (0, 255, 0)), (AP, (255, 160, 0))):
                if k in dic: p = dic[k]; xy = (p["x"], p["y"]) if isinstance(p, dict) else (p[1], p[2]); w = (np.array(xy) - [cx, cy] + HW + .5) * SC; cv2.circle(im, (int(w[0]), int(w[1])), 9, col, 1)
        lab = np.zeros((16, T[0].shape[1], 3), np.uint8); cv2.putText(lab, "%.2fs%s" % (s.ts[k], (" z%.1f" % F[k]["z"]) if k in F else ""), (2, 12), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 255, 255), 1); tiles.append(np.vstack([T[0], T[1], lab]))
    per = 12; rows = [np.hstack(tiles[i:i + per] + [np.zeros_like(tiles[0])] * (per - len(tiles[i:i + per]))) for i in range(0, len(tiles), per)]; img = np.vstack(rows); f = os.path.join(OUT, n.split("__", 1)[-1].replace("原始_", "") + ".jpg") ; cv2.imwrite(f, img, [cv2.IMWRITE_JPEG_QUALITY, 85]); print(f, img.shape)
