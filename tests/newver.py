# 有新版自己問（使用者 2026-12-26，src/web/boot.js 的 MIUPD）：四個主頁跳「有新版本」、只有「更新」；地圖上、今天那一場還沒打完不跳（只亮「設定」頁籤的黃點）；沒有網路按了不換頁；按了更新會重新載入
# 用法：CAD_BASE=http://127.0.0.1:埠 python3 tests/newver.py
import asyncio, os, sys, json, datetime
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; ok = []; TD = datetime.date.today().isoformat()
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def ctx(st=None):
            c = await b.new_context(viewport={"width": 393, "height": 780}, is_mobile=True, has_touch=True, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": 25.03, "longitude": 121.5}); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:200]))
            async def newer(r):
                if r.request.resource_type != "fetch": return await r.continue_()
                await r.fulfill(status=200, content_type="text/html", body='"ver": "999999"')
            await c.route("**/*.html?r=*", newer); await g.goto(B + "about.html")
            if st: await g.evaluate("o=>Object.keys(o).forEach(k=>localStorage.setItem(k,o[k]))", st)
            return c, g
        ASKED = "()=>{const e=document.querySelector('.ask-card');return e?[e.querySelector('b').textContent.replace(/\\u200b/g,''),[...e.querySelectorAll('button')].map(x=>x.textContent)]:null}"; DOT = "()=>!!document.querySelector('#ptabs a.upd')"
        for pg in ("index.html", "caddie.html", "swing.html", "about.html"):
            c, g = await ctx(); await g.goto(B + pg); await g.wait_for_timeout(6500); q = await g.evaluate(ASKED); check(f"{pg}：跳「有新版本」，只有「更新」", q == ["有新版本", ["更新"]], q); check(f"{pg}：設定亮黃點", await g.evaluate(DOT)); await c.close()
        c, g = await ctx(); await g.goto(B + "index.html"); await g.wait_for_timeout(6500); await c.unroute("**/*.html?r=*"); await c.set_offline(True); await g.click(".ask-ok"); await g.wait_for_timeout(1200); q = await g.evaluate(ASKED); check("沒有網路：不換頁、寫一句", q and "沒有網路" in q[0] and "index.html" in g.url, (q, g.url))
        await g.click(".ask-ok"); await g.wait_for_timeout(4500); check("沒有網路：不會一直跳", await g.evaluate(ASKED) is None); await c.set_offline(False); await g.evaluate("()=>document.dispatchEvent(new Event('visibilitychange'))"); await g.wait_for_timeout(800); q = await g.evaluate(ASKED); check("有網路、回到畫面會再問", q and q[0] == "有新版本", q); await g.click(".ask-ok"); await g.wait_for_timeout(2500); q = await g.evaluate(ASKED); check("按更新：重新載入，寫現在是哪一版", "?r=" in g.url and q and "版" in q[0] and q[1] == ["確定"], (g.url, q)); await c.close()
        c, g = await ctx({"mi-caddie-today": json.dumps({"d": TD, "c": "揚昇", "s": {"揚昇": {"t": 1, "li": 0, "h": 3}}})})
        for pg in ("index.html", "caddie.html"): await g.goto(B + pg); await g.wait_for_timeout(8000); check(f"今天那一場還沒打完（{pg}）：不跳、只亮黃點", await g.evaluate(ASKED) is None, await g.evaluate(ASKED)); check("  黃點", await g.evaluate(DOT))
        await c.close(); c, g = await ctx(); await g.goto(B + "caddie.html#plan=|揚昇"); await g.wait_for_timeout(8000); check("地圖上：不跳", await g.evaluate(ASKED) is None); await g.locator("body>.bksq").click(); await g.wait_for_timeout(4500); q = await g.evaluate(ASKED); check("回到桿弟首頁才問", q and q[0] == "有新版本", q)
        check("沒有程式錯誤", not er, er[:3]); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
