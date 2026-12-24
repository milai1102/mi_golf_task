"""Why a strong ball vanishes: brightness of the ball at the app's last points against the background on the curve before and 0.2-0.5 s after it is lost.
usage: python bgafter.py <meta> <all.json> <verdict.json> <out.json>"""
import sys, os, json, numpy as np
sys.argv, a = sys.argv[:1], sys.argv; import importlib.util
sp = importlib.util.spec_from_file_location("ev", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ev.py")); ev = importlib.util.module_from_spec(sp); sp.loader.exec_module(ev)
A = {r["name"]: r for r in json.load(open(a[2]))}; out = []
for v in json.load(open(a[3])):
    try:
        r = A[v["name"]]; m = json.load(open(os.path.join(a[1], v["name"], "meta.json"))); t1 = v["app_last"] + (v.get("gain") or 0); s = ev.Sw(r, m, t1 + .7); q = r.get("phys") or {}; cur = r.get("curve") or q.get("curve"); pts = [p for p in (r.get("pts") or q.get("pts") or []) if p[0] <= t1 + .01][-4:]
        ball, bg0 = [], []
        for p in pts:
            k = int(np.argmin(np.abs(s.ts - p[0]))); P = s.G[k][max(0, int(p[2]) - 14):int(p[2]) + 15, max(0, int(p[1]) - 14):int(p[1]) + 15].astype(float); c = P[P.shape[0] // 2 - 2:P.shape[0] // 2 + 3, P.shape[1] // 2 - 2:P.shape[1] // 2 + 3]; med = float(np.median(P)); bg0.append(med); ball.append(float(c.max() if c.max() - med > med - c.min() else c.min()))
        bg1 = []
        for dt in (.2, .3, .4, .5):
            c = min(cur, key=lambda c: abs(c[0] - (t1 + dt))); k = int(np.argmin(np.abs(s.ts - (t1 + dt)))); x, y = int(c[1]), int(c[2])
            if 15 <= x < s.W - 15 and 15 <= y < s.H - 15 and abs(s.ts[k] - t1 - dt) < .03: bg1.append(float(np.median(s.G[k][y - 14:y + 15, x - 14:x + 15])))
        o = dict(name=v["name"], cls=v["cls"], verdict=v["verdict"], ball=round(float(np.median(ball)), 1), bg0=round(float(np.median(bg0)), 1), bg1=round(float(np.median(bg1)), 1) if bg1 else None); out.append(o); print(o, flush=True)
    except Exception as e: print("ERR", v["name"], e, flush=True)
json.dump(out, open(a[4], "w"))
