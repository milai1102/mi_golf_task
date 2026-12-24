"""Are two whole-set runs the same? Compares every swing's fitted numbers and points (not the timings).
usage: python same.py <all.json A> <all.json B>"""
import sys, json
A = {r["name"]: r for r in json.load(open(sys.argv[1]))}; B = {r["name"]: r for r in json.load(open(sys.argv[2]))}
def key(r):
    q = r.get("phys") or {}
    return json.dumps([bool(r.get("curve")), [q.get(k) for k in ("carry_yd", "speed", "elev", "azim", "tlast", "nin", "npts", "rms", "trust", "method")], r.get("pts"), (r.get("curve") or [])[-1:]], sort_keys=True)
d = [n for n in A if n in B and key(A[n]) != key(B[n])]
print("swings", len(A), len(B), "in both", len([n for n in A if n in B]), "different", len(d)); [print("  ", n) for n in d[:20]]
tot = lambda X: sum((r.get("ms") or {}).get("all", 0) + ((r.get("ms") or {}).get("all2") or 0) for r in X.values()) / max(1, len(X))
print("mean ms per swing (run + second stage): %.0f -> %.0f" % (tot(A), tot(B)))
