"""Browser timing per swing (tests/swing_traj.py --json, run by webrun.sh): mean ms per step for each run folder, and whether the lines are the same as in the first folder.
usage: python websum.py <dir> [<dir> ...]"""
import sys, json, glob, os
def load(d):
    o = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        try: j = json.load(open(f))
        except Exception: continue
        for i, s in enumerate(j["shots"]): o[(os.path.basename(f)[:-5], i + 1)] = s.get("tj") or {}
    return o
base = None
for d in sys.argv[1:]:
    X = load(d); n = len(X); S = {}
    def add(k, v):
        if v is not None: S[k] = S.get(k, 0) + v
    for t in X.values():
        tm = t.get("tm") or {}; p = tm.get("parts") or {}; fd = p.get("fd") or {}; fp = p.get("fp") or {}; p2 = tm.get("p2") or {}
        add("all", tm.get("all")); add("decode", tm.get("decode")); add("run", tm.get("run")); add("more", tm.get("more")); add("run2", tm.get("run2"))
        for k in ("bg", "detect", "refine"): add("far." + k, fd.get(k))
        for k in ("near", "hunt", "seek", "far2", "steady", "launch"): add(k, p.get(k))
        for k in ("fit", "follow", "chase", "stack"): add(k, (fp.get(k) or 0) + (p2.get(k) or 0))
    print("==", d, "swings", n); print("  mean ms per swing:", "  ".join("%s %d" % (k, round(v / n)) for k, v in S.items()))
    if base is None: base = X
    else:
        diff = [k for k in base if k in X and (base[k].get("yd"), base[k].get("trust"), base[k].get("seen"), base[k].get("n")) != (X[k].get("yd"), X[k].get("trust"), X[k].get("seen"), X[k].get("n"))]
        print("  lines different from the first folder:", diff or "none", "(compared", len([k for k in base if k in X]), "swings)")
