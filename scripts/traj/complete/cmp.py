"""Compare two whole-set runs swing by swing. usage: python cmp.py <base.json (classes)> <old all.json> <new dir or all.json> [truth.json]"""
import sys, os, json, glob, numpy as np, collections
B = {x["name"]: x for x in json.load(open(sys.argv[1]))}; OLD = {r["name"]: r for r in json.load(open(sys.argv[2]))}; p = sys.argv[3]
NEW = {}
for f in ([p] if p.endswith(".json") else sorted(glob.glob(os.path.join(p, "*__*.json")))):
    try: NEW.update({r["name"]: r for r in json.load(open(f))})
    except Exception as e: print("bad", f)
TR = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
def curve_at(r, t): C = np.array(r["curve"]); q = r["phys"]; u = (np.asarray(t) - q["t0"]) / .01; return np.interp(u, np.arange(len(C)), C[:, 1]), np.interp(u, np.arange(len(C)), C[:, 2])
rows = []
for n, x in B.items():
    if n not in NEW: continue
    a, b = OLD[n].get("phys"), NEW[n].get("phys"); w = dict(name=n, cls=x["cls"], old=bool(a), new=bool(b), ms0=OLD[n].get("msAll"), ms1=NEW[n].get("msAll"))
    if a and b:
        w.update(dt=b["tlast"] - a["tlast"], yd0=a["carry_yd"], yd1=b["carry_yd"], n0=a["nin"], n1=b["nin"], tr0=a.get("trust"), tr1=b.get("trust"), stack=b.get("stack"), rms1=b["rms"], frac0=min(1, a["tlast"] / a["tflight"]), frac1=min(1, b["tlast"] / b["tflight"]), t1=b["tlast"] + b["t0"], t0=a["tlast"] + a["t0"])
        t = TR.get(n)
        if t and len(t["t"]) >= 5:
            tt = np.array(t["t"]); late = tt > a["tlast"] + a["t0"] + .01
            for k, r in (("off0", OLD[n]), ("off1", NEW[n])):
                cx, cy = curve_at(r, tt); d = np.hypot(cx - t["x"], cy - t["y"]); w[k] = float(np.median(d)); w[k + "late"] = float(np.median(d[late])) if late.sum() >= 3 else None
    rows.append(w)
print("swings compared", len(rows), " lines old", sum(w["old"] for w in rows), "new", sum(w["new"] for w in rows), " gained", [w["name"][-22:] for w in rows if w["new"] and not w["old"]], " lost", [w["name"][-22:] for w in rows if w["old"] and not w["new"]])
for c in ["chip_indoor", "chip", "iron", "hybrid", "driver"]:
    R = [w for w in rows if w["cls"] == c]; L = [w for w in R if w["old"] and w["new"]]
    if not L: continue
    lon = [w for w in L if w["dt"] >= .1]; sho = [w for w in L if w["dt"] <= -.1]; ch = [abs(w["yd1"] / w["yd0"] - 1) for w in lon]
    print("%-11s n %3d lines %3d->%3d | followed >=0.1 s longer: %2d, shorter: %d | last point med %.2f -> %.2f s | followed/flight med %.2f -> %.2f | >=80%% of flight %d -> %d | prior->meas %d, meas->prior %d | distance change of the longer ones: med %.1f%% max %.1f%% | ms mean %d -> %d" % (c, len(R), sum(w["old"] for w in R), sum(w["new"] for w in R), len(lon), len(sho), np.median([w["t0"] for w in L]), np.median([w["t1"] for w in L]), np.median([w["frac0"] for w in L]), np.median([w["frac1"] for w in L]), sum(w["frac0"] >= .8 for w in L), sum(w["frac1"] >= .8 for w in L), sum(w["tr0"] == "prior" and w["tr1"] == "meas" for w in L), sum(w["tr0"] == "meas" and w["tr1"] != "meas" for w in L), 100 * np.median(ch) if ch else 0, 100 * max(ch) if ch else 0, np.mean([w["ms0"] for w in R]), np.mean([w["ms1"] for w in R])))
T = [w for w in rows if w.get("off0late") is not None]; print("line vs dot-chain ball where the old version had no points: %d swings, median %.1f -> %.1f px, p90 %.1f -> %.1f; closer by >0.5 px: %d, farther by >0.5 px: %d" % (len(T), np.median([w["off0late"] for w in T]), np.median([w["off1late"] for w in T]), np.percentile([w["off0late"] for w in T], 90), np.percentile([w["off1late"] for w in T], 90), sum(w["off1late"] < w["off0late"] - .5 for w in T), sum(w["off1late"] > w["off0late"] + .5 for w in T)))
ch = sorted([w for w in rows if w["old"] and w["new"] and abs(w["yd1"] / w["yd0"] - 1) > .05], key=lambda w: -abs(w["yd1"] / w["yd0"] - 1))
print("distance changed >5%:", len(ch))
for w in ch[:40]: print("  %s %s %.0f -> %.0f yd  last %.2f -> %.2f  n %d -> %d  %s->%s  off %s -> %s  stack %s" % (w["name"][-30:], w["cls"], w["yd0"], w["yd1"], w["t0"], w["t1"], w["n0"], w["n1"], w["tr0"], w["tr1"], w.get("off0late") and round(w["off0late"], 1), w.get("off1late") and round(w["off1late"], 1), w["stack"]))
json.dump(rows, open(os.path.join(p if os.path.isdir(p) else os.path.dirname(p), "_cmp.json"), "w"), default=float)
