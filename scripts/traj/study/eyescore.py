"""線離球多遠：拿離線找的球（eyeball.py）當答案，量一份結果（all.json）的線離這些點幾個像素。
分兩種：程式自己追到的那一段（線就是照這些點配的，只能看有沒有穿過去）和**程式沒追到的後段**（線是推算的，這才是「準不準」）。
用法：python eyescore.py all.json eye.json [另一份 all.json …] [--list]"""
import sys, json, numpy as np, collections
a = [x for x in sys.argv[1:] if not x.startswith("--")]; E = json.load(open(a[1]))
def klass(r):
    c, n = r.get("club"), r["name"]
    if c == "chip": return "室內切球" if "indoor" in n else "練習場切球"
    return {"iron": "鐵桿", "driver": "一號木", "hybrid": "鐵木桿"}.get(c, c)
def score(f):
    R = {}
    for r in json.load(open(f)):
        q = r.get("phys"); e = E.get(r["name"])
        if not q or not e or not e.get("pts") or not r.get("curve"): continue
        C = np.array(r["curve"]); t0 = q["t0"]; P = np.array(e["pts"]); tl = q.get("tlast") or 0
        # eye 的時間是相對基準版的離開時間（t0abs）；兩版配出來的離開時間可能差一點，換成這一版的再比
        t = P[:, 0] + e["t0abs"] - t0
        u = t / 0.01; i = np.clip(np.floor(u).astype(int), 0, len(C) - 2); w = u - i; ok = (u >= 0) & (u < len(C) - 1)
        mx = C[i, 1] + (C[i + 1, 1] - C[i, 1]) * w; my = C[i, 2] + (C[i + 1, 2] - C[i, 2]) * w; d = np.hypot(P[:, 1] - mx, P[:, 2] - my)
        ins = ok & (t <= tl + 1e-3); oos = ok & (t > tl + 0.1)
        R[r["name"]] = dict(k=klass(r), ins=float(np.median(d[ins])) if ins.sum() >= 3 else None, oos=float(np.median(d[oos])) if oos.sum() >= 3 else None, oosmax=float(d[oos].max()) if oos.sum() >= 3 else None, last=float(d[ok][-1]) if ok.sum() else None, tl=tl, te=float(t[ok][-1]) if ok.sum() else None, n=int(oos.sum()), yd=q["carry_yd"])
    return R
def show(R, tag):
    print(tag); G = collections.defaultdict(list)
    for v in R.values(): G[v["k"]].append(v); G["合計"].append(v)
    for k in ["室內切球", "練習場切球", "鐵桿", "一號木", "鐵木桿", "合計"]:
        L = G.get(k) or []; I = [v["ins"] for v in L if v["ins"] is not None]; O = [v["oos"] for v in L if v["oos"] is not None]; M = [v["oosmax"] for v in L if v["oosmax"] is not None]
        f = lambda X, p: ("%.1f" % np.percentile(X, p)) if X else "-"
        print("  %-6s 有線 %3d｜追到的那一段：線離球 中位 %s px、第 90 %s｜沒追到的後段（%d 桿有）：中位 %s、第 90 %s、最遠的一點 中位 %s／第 90 %s" % (k, len(L), f(I, 50), f(I, 90), len(O), f(O, 50), f(O, 90), f(M, 50), f(M, 90)))
Rs = [score(f) for f in [a[0]] + a[2:]]
for f, R in zip([a[0]] + a[2:], Rs): show(R, f)
if "--list" in sys.argv:
    for n, v in sorted(Rs[0].items(), key=lambda kv: -(kv[1]["oos"] or 0)):
        if v["oos"] is not None: print("  %s %s 追到 %.2f 秒、球看得到 %.2f 秒：後段離線 中位 %.1f 最遠 %.1f px（%d 點）%s" % (v["k"], n[-24:], v["tl"], v["te"], v["oos"], v["oosmax"], v["n"], "".join("｜另一版 %.1f/%.1f" % (R[n]["oos"] or -1, R[n]["oosmax"] or -1) for R in Rs[1:] if n in R)))
