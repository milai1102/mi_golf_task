"""同一段影片裡的幾桿距離差多少（同一個人、同一支桿連著打，通常差不多；差很多的值得看）。只算量到的（meas）。
用法：python consist.py all.json [另一份…]"""
import sys, json, numpy as np, collections
def klass(r):
    c, n = r.get("club"), r["name"]
    if c == "chip": return "室內切球" if "indoor" in n else "練習場切球"
    return {"iron": "鐵桿", "driver": "一號木", "hybrid": "鐵木桿"}.get(c, c)
for f in sys.argv[1:]:
    G = collections.defaultdict(list)
    for r in json.load(open(f)):
        q = r.get("phys")
        if q and q.get("trust") == "meas": G[(klass(r), r["name"].rsplit("__", 1)[0])].append(q["carry_yd"])
    C = collections.defaultdict(list)
    for (k, clip), v in G.items():
        if len(v) >= 2: C[k].append(np.std(v, ddof=1) / np.mean(v)); C["合計"].append(C[k][-1])
    print(f); print("  " + "｜".join("%s %d 段：同一段裡距離的變異係數 中位 %.0f%%、最大 %.0f%%" % (k, len(v), 100 * np.median(v), 100 * max(v)) for k, v in C.items()))
