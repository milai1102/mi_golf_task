"""核對 baseline.app()：打開真的桿弟網頁，讓網頁自己的 genMissing 跑全部考題，和 Python 那一份比。也把網頁的選桿表倒成 app_clubs.json。
用法：先在 repo 根目錄開 python3 -m http.server 9461，再 python3 check_app.py http://127.0.0.1:9461"""
import asyncio, json, math, os, re, sys
from playwright.async_api import async_playwright
import data as D, cases as C, fit, baseline as B
sys.path.insert(0, os.path.join(D.REPO, "tests")); import cadlib

BASE = sys.argv[1]; NOADJ = "adj" not in sys.argv
HOOK = """window.__gen = (c, s, m) => { const sv = [shots, meta]; window.__cur = c; shots = s; meta = m; try { genMissing(); return shots; } finally { [shots, meta] = sv; window.__cur = null; } };
window.__tab = () => ({ med: Object.fromEntries(Object.keys(M.clubs).map(c => [c, medOf(c)])), chip: CL.chip, driver: CL.driver, fairway: CL.fairway, route: Array.from({ length: 701 }, (_, d) => d ? medOf(((route(d, "F")[0] || {}).club) || CL.chip) : 0) });
const syncEst = """


async def main():
    HS = D.load(); cl = fit.clubs_of(HS); Q = []
    for i, h in enumerate(HS):
        for sc, rm in C.cases(h, cl): Q.append((i, rm))
    async with async_playwright() as p:
        b = await p.chromium.launch(); c = await b.new_context(viewport={"width": 393, "height": 793}); await cadlib.author(c)
        async def patch(r):
            t = await (await r.fetch()).text(); a = "const genMissing = () => { const { H, geo } = cur(),"; assert t.count(a) == 1 and t.count("const syncEst = ") == 1
            if NOADJ: assert t.count("const a = todayAdj()[c];") == 1; t = t.replace("const a = todayAdj()[c];", "const a = null;")      # 「今天的狀況」會照今天打的微調平常距離（幾碼）；關掉才能逐題核對
            await r.fulfill(body=t.replace(a, a.replace("cur()", "(window.__cur || cur())")).replace("const syncEst = ", HOOK), content_type="text/html; charset=utf-8")
        await c.route(re.compile(r"caddie\.html"), patch); g = await c.new_page(); await g.goto(BASE + "/reports/caddie.html"); await g.wait_for_timeout(3000)
        T = await g.evaluate("()=>__tab()"); json.dump(T, open(os.path.join(D.HERE, "app_clubs.json"), "w"), ensure_ascii=False); print({k: v for k, v in T.items() if k != "route"}, [T["route"][d] for d in (70, 100, 150, 200, 300, 400)])
        bad = 0; mx = 0
        for i, rm in Q:
            h = HS[i]; k = h["H"]["k"]; px = lambda q: [q[0] / k, q[1] / k]; q = C.question(h, rm)
            S = [{"p": [B.jsround(v) for v in px(s["p"])], "c": s["c"], "t": 1000 + 1000 * j} for j, s in enumerate(q["shots"])]
            cur = {"H": {"par": h["par"], "k": k, "tee": [B.jsround(v) for v in px(h["tee"])], "pin": px(h["H"]["pin"]), "path": [[B.jsround(v) for v in px(h["tee"])]] + [px(z) for z in h["H"]["path"][1:-1]] + [px(h["H"]["pin"])]}, "geo": {}}
            R = await g.evaluate("([c,s,m])=>__gen(c,s,m)", [cur, S, {"on": h["on"], "putts": h["putts"], "pen": 0}])
            js = [(z["p"][0] * k, z["p"][1] * k) for z in R if z.get("est")]
            q2 = dict(q, tee=tuple(v * k for v in cur["H"]["tee"]), shots=[dict(s, p=(z["p"][0] * k, z["p"][1] * k)) for s, z in zip(q["shots"], S)])
            py, al = B.app(q2, k); d = max([math.dist(a, b) for a, b in zip(js, py)] or [0]); mx = max(mx, d); bad += len(js) != len(py) or d > 0.01
        print("考題", len(Q), "不一樣", bad, "最大差", round(mx, 3), "碼"); await b.close()

asyncio.run(main())
