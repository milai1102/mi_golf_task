"""離線整組（run_set.sh 的 all.json）的成績表，和 scripts/traj/score.py 同一套規則：每一類球桿 桿數／有畫出線／其中離譜／算對／比例。
用法：python table.py all.json [另一份 all.json（比較：列出有變的每一桿）] [--web 瀏覽器結果的資料夾（比對離線和網頁一不一樣）] [--md]
離譜＝寫了距離（trust 不是 none）而且明顯不可能：切球超過 60 碼、鐵桿超過 180 碼、一號木不到 100 碼、鐵木桿不到 90 碼。
桿數照答案 data/swing/truth/counts.json（沒切出來的桿也算在分母裡；切多了的不算）。"""
import json, sys, os, glob, re, collections
WEB = sys.argv[sys.argv.index("--web") + 1] if "--web" in sys.argv else None; a = [x for x in sys.argv[1:] if not x.startswith("--") and x != WEB]; md = "--md" in sys.argv
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "data", "swing")
CL = ["室內切球", "練習場切球", "鐵桿", "一號木", "鐵木桿", "空揮"]
def klass(c, n):
    if c == "chip": return "室內切球" if "indoor" in n else "練習場切球"
    return {"iron": "鐵桿", "driver": "一號木", "hybrid": "鐵木桿", "noball": "空揮"}.get(c, c)
def absurd(k, q):
    if not q or q.get("trust") == "none": return False
    yd = q.get("carry_yd") or 0
    return (k in ("室內切球", "練習場切球") and yd > 60) or (k == "鐵桿" and yd > 180) or (k == "一號木" and yd < 100) or (k == "鐵木桿" and yd < 90)
def load(f):
    R = {}
    for r in json.load(open(f)):
        q = r.get("phys"); k = klass(r.get("club"), r["name"]); R[r["name"]] = dict(name=r["name"], k=k, line=bool(q), bad=absurd(k, q), yd=q and q.get("carry_yd"), v=q and q.get("speed"), trust=q and q.get("trust"), n=q and q.get("nin"), seen=q and q.get("tlast"), method=q and (("launch" if q.get("launch") else "hunt" if q.get("hunt") else q.get("method"))), why=None if q else (r.get("bad") or r.get("odd") or (r.get("far") or {}).get("why") or (r.get("near") or {}).get("why") or "配不上"), ms=r.get("msAll"), rms=q and q.get("rms"))
    return R
def truthn():
    c = json.load(open(os.path.join(ROOT, "truth", "counts.json"))); d = collections.Counter()
    for k, v in c.items(): d[klass(k.split("/")[0], k)] += v["n"]
    return d
def table(R, tag=""):
    T = truthn(); tot = [0, 0, 0, 0, 0]; rows = []
    for k in CL:
        L = [r for r in R.values() if r["k"] == k]
        if not L and not T.get(k): continue
        n, l, b = len(L), sum(r["line"] for r in L), sum(r["bad"] for r in L); ok = l - b; tot = [tot[0] + n, tot[1] + l, tot[2] + b, tot[3] + ok, tot[4] + T.get(k, 0)]; rows.append((k, n, T.get(k, 0), l, b, ok))
    rows.append(("合計", tot[0], tot[4], tot[1], tot[2], tot[3]))
    print(("| %s | 切出的桿 | 答案的桿 | 有畫出線 | 其中離譜 | 算對 | 比例（÷切出的桿） |\n|---|---|---|---|---|---|---|" % tag) if md else tag)
    for k, n, t, l, b, ok in rows: print(("| %s | %d | %d | %d | %d | %d | %.0f%% |" if md else "%-6s 切出 %3d（答案 %3d）線 %3d 離譜 %d 算對 %3d　%3.0f%%") % (k, n, t, l, b, ok, 100 * ok / max(1, n)))
    bad = [r for r in R.values() if r["bad"]]
    if bad: print("離譜的：" + "；".join("%s %.0f 碼（%s）" % (r["name"][-22:], r["yd"], r["trust"]) for r in bad))
    w = collections.Counter((r["k"], r["why"]) for r in R.values() if not r["line"]); print("沒有線的原因：" + "；".join("%s %s×%d" % (c, y, n) for (c, y), n in w.most_common()))
    tr = collections.Counter((r["k"], r["trust"]) for r in R.values() if r["line"]); print("線的種類：" + "；".join("%s %s×%d" % (c, y, n) for (c, y), n in sorted(tr.items())))
R = load(a[0]); table(R, os.path.basename(os.path.dirname(a[0])))
if len(a) > 1:
    R2 = load(a[1]); print(); table(R2, os.path.basename(os.path.dirname(a[1]))); print("\n有變的（前 → 後）：")
    for n in sorted(set(R) | set(R2)):
        x, y = R.get(n), R2.get(n)
        if not x or not y: print("  只有一邊", n); continue
        if x["line"] != y["line"]: print("  %s %s：%s → %s" % (x["k"], n[-24:], ("%.0f 碼 %s" % (x["yd"], x["trust"])) if x["line"] else "沒有線(" + str(x["why"]) + ")", ("%.0f 碼 %s n%d %.2f秒 %s" % (y["yd"], y["trust"], y["n"], y["seen"], y["method"])) if y["line"] else "沒有線(" + str(y["why"]) + ")"))
        elif x["line"] and abs(y["yd"] / max(1, x["yd"]) - 1) > 0.1: print("  %s %s：%.0f → %.0f 碼（%s→%s，n %d→%d，看得到 %.2f→%.2f 秒）" % (x["k"], n[-24:], x["yd"], y["yd"], x["trust"], y["trust"], x["n"], y["n"], x["seen"], y["seen"]))
if WEB:
    wd = WEB; same = diff = 0; print("\n離線和網頁比：")
    for f in sorted(glob.glob(os.path.join(wd, "*.json"))):
        j = json.load(open(f)); base = os.path.basename(j["file"])[:-4]
        for i, s in enumerate(j.get("shots", [])):
            t = s.get("tj0") or s.get("tj") or {}; r = R.get("%s__%d" % (base, i + 1))
            if not r: continue
            wl = bool(t.get("done")); ok = wl == r["line"] and (not wl or (abs((t.get("yd") or 0) - r["yd"]) <= max(1.0, 0.02 * r["yd"]) and t.get("trust") == r["trust"]))
            if ok: same += 1
            else: diff += 1; print("  不一樣 %s__%d：網頁 %s／離線 %s" % (base[-24:], i + 1, ("%.1f 碼 %s n%s" % (t.get("yd") or 0, t.get("trust"), t.get("n"))) if wl else "沒有線 " + str(t.get("why")), ("%.1f 碼 %s n%s" % (r["yd"], r["trust"], r["n"])) if r["line"] else "沒有線 " + str(r["why"])))
    print("一樣 %d 桿、不一樣 %d 桿" % (same, diff))
