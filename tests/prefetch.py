# 切頁籤預先抓（src/web/prefetch.js）：打開後閒下來才抓另外幾個頁籤的 HTML；錄影頁、省流量模式不抓；不改畫面、沒有 JS 錯誤
# 用法：PF_URL=http://127.0.0.1:埠/reports/ python3 tests/prefetch.py
import asyncio, os
from playwright.async_api import async_playwright
URL = os.environ.get("PF_URL", "http://127.0.0.1:8797/reports/"); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
async def run(b, page, save=False):
    ctx = await b.new_context(viewport={"width": 393, "height": 852}); reqs = []; errs = []
    if save: await ctx.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
    pg = await ctx.new_page(); pg.on("request", lambda r: reqs.append(r.url.split("/")[-1].split("?")[0]) if r.url.endswith(".html") or ".html?" in r.url else None); pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(URL + page); await pg.wait_for_timeout(3000); early = [r for r in reqs]; await pg.wait_for_timeout(13000)
    await ctx.close(); return early, reqs, errs
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        e, r, er = await run(b, "caddie.html"); other = [x for x in r[1:] if x != "caddie.html"]
        check("桿弟：3 秒內只有自己（不搶開頁的頻寬）", e == ["caddie.html"], e); check("桿弟：閒下來後抓了成績、關於、影片的 HTML", {"index.html", "about.html", "swing.html"} <= set(other), other); check("沒有 JS 錯誤", not er, er)
        e, r, er = await run(b, "swing.html"); check("影片頁：不抓", set(r) == {"swing.html"}, r)
        e, r, er = await run(b, "caddie.html", save=True); check("省流量模式：不抓", set(r) == {"caddie.html"}, r)
        await b.close()
    print("全部通過" if all(ok) else "有失敗")
asyncio.run(main())
