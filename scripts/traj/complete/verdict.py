"""Q1 table: for every swing with a line that was not followed to landing, one of
  missed    = the stack search (ev.py, frames to 7 s) follows it >= 0.2 s further, or the dot chain (found without the app) sees >= 0.25 s more
  not_there = nothing found, and a faint ball injected at the same place (nominal 5 = about 3.5x noise per frame) is recovered (>= 10 points): the search is sensitive there
  undecided = nothing found and the injected ball is not recovered either (clutter, club, edge of picture)
usage: python verdict.py base.json lost2.json tbd2 > table"""
import sys, json, os, collections
B = {b["name"]: b for b in json.load(open(sys.argv[1]))}; L = json.load(open(sys.argv[2])); D = sys.argv[3]; out = []; C = collections.defaultdict(collections.Counter)
for r in L:
    n = r["name"]; p = os.path.join(D, "inj_" + n + ".json"); inj = json.load(open(p))["res"] if os.path.exists(p) else None
    if (r.get("gain") or 0) >= .2 or (r.get("tr_more") or 0) >= .25: v = "missed"
    elif inj and inj.get("5.0", {}).get("ok", 0) >= 10: v = "not_there"
    else: v = "undecided"
    C[r["cls"]][v] += 1; out.append(dict(name=n, cls=r["cls"], verdict=v, app_last=r["app_last"], gain=r.get("gain"), chain_more=r.get("tr_more"), zend=r.get("zend"), inj5=inj and inj.get("5.0", {}).get("ok"), inj3=inj and inj.get("3.0", {}).get("ok")))
json.dump(out, open(os.path.join(D, "_verdict.json"), "w"), indent=0)
tot = collections.Counter(b["cls"] for b in B.values()); lines = collections.Counter(b["cls"] for b in B.values() if b["line"])
print("class        n  line  to_end  missed  not_there  undecided  | ceiling(lines to end): now -> if every missed one is followed")
for c in ("chip_indoor", "chip", "iron", "hybrid", "driver"):
    k = C[c]; lost = sum(k.values()); end = lines[c] - lost; print("%-11s %3d  %3d   %3d     %3d     %3d        %3d" % (c, tot[c], lines[c], end, k["missed"], k["not_there"], k["undecided"]))
