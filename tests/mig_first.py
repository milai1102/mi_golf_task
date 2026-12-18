# 第一 阿諾／帕瑪的舊紀錄（PR #359 之前都存成「第一|0|洞」）打開桿弟時照 GPS 搬到正確的分區；目標已經有紀錄就不動；任何一筆都不丟
# 用法：mig_first.py　（CAD_URL 可改網址）
import asyncio, json, os
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html"); ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
A = D['mig']['第一']; arn = {x[0]: x for x in A[0]}; pal = {x[0]: x for x in A[1]}
mid = lambda t, u=0.3: [t[1] + (t[3] - t[1]) * u, t[2] + (t[4] - t[2]) * u, 5]
sh = lambda t: {"s": [{"c": "一號木桿", "t": 1, "p": [0, 0], "f": mid(t, 0.0)}, {"c": "鐵木桿", "t": 2, "p": [0, 0], "g": mid(t, 0.6)}], "on": 3, "putts": 2}
DAY = "2026-12-10"; DAY2 = "2026-12-11"
days = {DAY: {"day": DAY, "holes": {"第一|0|1": sh(pal[1]), "第一|0|2": sh(arn[2]), "第一|0|3": {"s": [{"c": "A杆", "t": 1, "p": [10, 10]}], "on": 2, "putts": 2}}},
        DAY2: {"day": DAY2, "holes": {"第一|0|5": sh(pal[5]), "第一|1|5": sh(pal[5])}}}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 393, "height": 760}, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.evaluate("d=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.setItem('mi-caddie-days',d)}", json.dumps(days, ensure_ascii=False))
        await pg.reload(); await pg.wait_for_timeout(2500)
        o = json.loads(await pg.evaluate("()=>localStorage.getItem('mi-caddie-days')")); H = o[DAY]['holes']; H2 = o[DAY2]['holes']
        check("帕瑪第 1 洞的 GPS 搬到 第一|1|1", "第一|1|1" in H and "第一|0|1" not in H and [z.get("f") or z.get("g") for z in H["第一|1|1"]["s"]] == [z.get("f") or z.get("g") for z in days[DAY]["holes"]["第一|0|1"]["s"]] and H["第一|1|1"]["on"] == 3, list(H))
        check("阿諾第 2 洞留在 第一|0|2", "第一|0|2" in H and "第一|1|2" not in H, list(H))
        check("沒有 GPS 的洞不動", "第一|0|3" in H, list(H))
        check("目標已經有紀錄：兩筆都留著", sorted(H2) == sorted(days[DAY2]["holes"]) and all(len(H2[k]["s"]) == 2 for k in H2), list(H2))
        await pg.reload(); await pg.wait_for_timeout(1500)
        check("再打開一次不再變", json.loads(await pg.evaluate("()=>localStorage.getItem('mi-caddie-days')")) == o)
        lg = await pg.evaluate("()=>localStorage.getItem('mi-caddie-log')||''"); check("除錯紀錄有 mig", '"ev":"mig"' in lg, lg[-300:])
        check("沒有 JS 錯誤", not errs, errs)
        await b.close()
    print("全部通過" if all(ok) else f"失敗 {ok.count(False)} 項")
asyncio.run(main())
