"""Summary of ev.py output. usage: python tbd_sum.py <base.json> <tbd dir> [truth.json]"""
import sys, os, json, numpy as np, collections
B = json.load(open(sys.argv[1])); D = sys.argv[2]; TR = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
rows = []
for x in B:
    f = os.path.join(D, x["name"] + ".json")
    if not x["line"] or not os.path.exists(f): continue
    o = json.load(open(f)); F = o["found"]; x = dict(x, gain=(F[-1]["t"] - o["app_last"]) if F else 0, nadd=len(F), new_last=F[-1]["t"] if F else o["app_last"], stop=o["stop"], app_last=o["app_last"], lands=o["lands"], frames_to=o["frames_to"]); tr = TR.get(x["name"])
    if tr and F:
        tt = {round(t, 2): (a, b) for t, a, b in zip(tr["t"], tr["x"], tr["y"])}; d = [np.hypot(p["x"] - tt[round(p["t"], 2)][0], p["y"] - tt[round(p["t"], 2)][1]) for p in F if round(p["t"], 2) in tt]; x["tr_n"] = len(d); x["tr_med"] = float(np.median(d)) if d else None; x["tr_bad"] = sum(v > 3 for v in d)
    if tr: x["tr_end"] = tr["end"]
    rows.append(x)
for c in ["chip_indoor", "chip", "iron", "hybrid", "driver"]:
    R = [x for x in rows if x["cls"] == c]
    if not R: continue
    g = [x for x in R if x["gain"] >= .2]; print("%-11s lines %3d | +>=0.2s: %3d  median gain of those %.2fs | last point: app med %.2f -> new med %.2f | followed/flight med %.2f -> %.2f | >=0.8 of flight: %d -> %d" % (c, len(R), len(g), np.median([x["gain"] for x in g]) if g else 0, np.median([x["app_last"] for x in R]), np.median([x["new_last"] for x in R]), np.median([min(1, x["app_last"] / x["lands"]) for x in R]), np.median([min(1, x["new_last"] / x["lands"]) for x in R]), sum(x["app_last"] / x["lands"] >= .8 for x in R), sum(x["new_last"] / x["lands"] >= .8 for x in R)))
print(collections.Counter(x["stop"] for x in rows))
T = [x for x in rows if x.get("tr_n")]; print("found points that the dot-chain path also has: %d swings, %d points, median distance %.2f px, >3 px: %d points in %d swings" % (len(T), sum(x["tr_n"] for x in T), np.median([x["tr_med"] for x in T]), sum(x["tr_bad"] for x in T), sum(x["tr_bad"] > 0 for x in T)))
json.dump(json.loads(json.dumps(rows, default=float)), open(os.path.join(D, "_sum.json"), "w"), ensure_ascii=False, indent=0)
