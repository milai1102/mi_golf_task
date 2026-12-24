"""Steadiness: the same swing under small disturbances (steady.sh). For old and new: line kept?, distance change against the undisturbed run, how far the curve moves (px at 0.5 s and at the last common time).
usage: python steady_sum.py <steady dir> <base.json>"""
import sys, os, json, numpy as np, collections
D = sys.argv[1]; B = {b["name"]: b["cls"] for b in json.load(open(sys.argv[2]))}
def load(tag):
    o = {}
    for f in os.listdir(os.path.join(D, tag)):
        if f.endswith(".json"):
            try: r = json.load(open(os.path.join(D, tag, f)))[0]; o[r["name"]] = r
            except Exception: pass
    return o
def info(r):
    q = r.get("phys") or {}
    if not r.get("curve"): return None
    return dict(yd=q.get("carry_yd"), trust=q.get("trust"), tl=q.get("tlast"), C=np.array(r["curve"]), t0=q["t0"])
def at(i, t): C = i["C"]; u = np.clip((t - i["t0"]) / .01, 0, len(C) - 1); return np.array([np.interp(u, np.arange(len(C)), C[:, 1]), np.interp(u, np.arange(len(C)), C[:, 2])])
out = {}
for ver in ("old", "new"):
    base = load("base_" + ver); print("==", ver, "undisturbed:", len(base), "swings, lines", sum(1 for r in base.values() if info(r)))
    for tag, sh in (("drop", (0, 0)), ("guess", (0, 0)), ("roll", (7, -5)), ("reenc", (0, 0))):
        X = load(tag + "_" + ver); dy, d5, dl, lost, gained, tr, n = [], [], [], 0, 0, 0, 0; per = collections.defaultdict(list)
        for k, r0 in base.items():
            if k not in X: continue
            a, b = info(r0), info(X[k]); n += 1
            if a and not b: lost += 1; continue
            if b and not a: gained += 1; continue
            if not a: continue
            if a["trust"] != b["trust"]: tr += 1
            if a["yd"] and b["yd"] and a["trust"] != "none" and b["trust"] != "none": dy.append(abs(b["yd"] / a["yd"] - 1) * 100); per[B.get(k, "?")].append(dy[-1])
            tl = min(a["tl"], b["tl"]); d5.append(float(np.hypot(*(at(b, min(.5, tl)) - at(a, min(.5, tl)) - np.array(sh))))); dl.append(float(np.hypot(*(at(b, tl + 1) - at(a, tl + 1) - np.array(sh)))))
        q = lambda v, p: float(np.percentile(v, p)) if v else float("nan")
        print("%-6s n %d  line lost %d gained %d  label changed %d | distance change %%: median %.1f  p90 %.1f  max %.1f  (>10%%: %d) | curve moved px at 0.5 s: median %.1f p90 %.1f | 1 s after the last point: median %.1f p90 %.1f" % (tag, n, lost, gained, tr, q(dy, 50), q(dy, 90), max(dy or [0]), sum(v > 10 for v in dy), q(d5, 50), q(d5, 90), q(dl, 50), q(dl, 90)))
        print("        by class (median / max %): " + "  ".join("%s %.1f/%.1f (n%d)" % (c, np.median(v), max(v), len(v)) for c, v in sorted(per.items())))
        out[ver + "_" + tag] = dict(n=n, lost=lost, gained=gained, label=tr, dy_med=q(dy, 50), dy_p90=q(dy, 90), dy_max=max(dy or [0]), d5_med=q(d5, 50), dl_med=q(dl, 50), dl_p90=q(dl, 90))
json.dump(out, open(os.path.join(D, "_sum.json"), "w"), indent=1)
