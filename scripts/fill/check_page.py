"""從頭到尾考一次真的網頁：打開桿弟，讓網頁自己的 genMissing 補全部考題，量差幾碼、補對段沒有、標了「?」的準不準。
用法：在 repo 根目錄開 python3 -m http.server 埠，再 python3 check_page.py http://127.0.0.1:埠 [default]（default＝不用作者的紀錄，用預設球袋，和新使用者一樣）"""
import asyncio, json, math, os, pickle, re, sys
import numpy as np
from playwright.async_api import async_playwright
import data as D, cases as C, fit, sim
sys.path.insert(0, os.path.join(D.REPO, "tests")); import cadlib

BASE = sys.argv[1]; DEF = "default" in sys.argv
HOOK = """window.__gen = (c, s, m) => { const sv = [shots, meta, li, hi]; window.__cur = c; shots = s; meta = m; try { genMissing(); return shots; } finally { [shots, meta, li, hi] = sv; window.__cur = null; } };
  const syncEst = """


async def main():
    HS = [h for h in D.load() if h["src"] == "app" or h["rid"] >= fit.TUNE_END]; cl = fit.clubs_of(HS); R = []; er = []
    async with async_playwright() as p:
        b = await p.chromium.launch(); c = await b.new_context(viewport={"width": 393, "height": 793})
        if not DEF: await cadlib.author(c)
        async def patch(r):
            t = await (await r.fetch()).text(); a = "const genMissing = () => { const { H, geo } = cur(),"; assert t.count(a) == 1 and t.count("const syncEst = ") == 1
            await r.fulfill(body=t.replace(a, a.replace("cur()", "(window.__cur || cur())")).replace("const syncEst = ", HOOK), content_type="text/html; charset=utf-8")
        await c.route(re.compile(r"caddie\.html"), patch); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e))); await g.goto(BASE + "/reports/caddie.html"); await g.wait_for_timeout(3000)
        for h in HS:
            k = h["H"]["k"]; px = lambda q: [round(q[0] / k), round(q[1] / k)]; T = px(h["tee"])
            for sc, rm in C.cases(h, cl):
                S = [{"p": px(s["p"]), "c": s["c"], "t": 1000 + 1000 * j} for j, s in enumerate(h["S"]) if j not in rm]
                cur = {"H": {"par": h["par"], "k": k, "tee": T, "tees": [T], "pin": px(h["H"]["pin"]), "path": [T] + [px(z) for z in h["H"]["path"][1:-1]] + [px(h["H"]["pin"])]}, "geo": {}}
                Z = await g.evaluate("([c,s,m])=>__gen(c,s,m)", [cur, S, {"on": h["on"], "putts": h["putts"], "pen": 0}]); ans, al = C.answer(h, rm); E = [z for z in Z if z.get("est")]; a2 = [0]
                assert len(Z) == h["on"] and [z["p"] for z in Z if not z.get("est")] == [s["p"] for s in S] and [z["t"] for z in Z] == sorted(z["t"] for z in Z), (h["rid"], h["key"], rm)
                for z in Z:
                    if z.get("est"): a2[-1] += 1
                    else: a2.append(0)
                R.append(dict(rid=h["rid"], src=h["src"], key=h["key"], par=h["par"], on=h["on"], sc=sc, rm=rm, e={"page": [math.dist(x, (z["p"][0] * k, z["p"][1] * k)) for x, z in zip(ans, E)]}, ok={"page": tuple(a2) == al}, lc=[z.get("lc", 0) for z in E]))
        await b.close()
    print("程式錯誤", er[:3])
    for s in ("app", "watch"):
        X = [r for r in R if r["src"] == s]; print("==", s, len(X), "題"); sim.show(X, ["page"]); Y = [r for r in X if r["sc"] in C.MIX]; n = {k: sum(r["sc"] == k for r in Y) for k in C.MIX}; w = np.array([C.MIX[r["sc"]] / n[r["sc"]] for r in Y for _ in r["lc"]]); lc = np.array([v for r in Y for v in r["lc"]]); e = np.array([v for r in Y for v in r["e"]["page"]]); ok = np.array([r["ok"]["page"] for r in Y for _ in r["lc"]])
        for v, n_ in ((0, "沒有「?」"), (1, "有「?」")): m = lc == v; print("  ", n_, f"佔 {w[m].sum() / w.sum():.0%}", f"誤差中位 {np.median(e[m]):.0f}、90% {np.percentile(e[m], 90):.0f}、超過 100 碼 {(e[m] > 100).mean():.0%}、段分對 {ok[m].mean():.0%}")

asyncio.run(main())
