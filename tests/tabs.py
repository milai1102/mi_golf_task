"""手機的頁籤（使用者 2026-12-26 改版方案一）：四頁都固定在最下面、有圖示，捲動也不動，最後一個叫「設定」；進到裡面（我的球袋、使用說明、備份、關於作者）收起來、右下角有「返回」。
用法：[TAB_URL=http://127.0.0.1:埠/reports/] python3 tests/tabs.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/tab_*"""
import asyncio, os, sys
from playwright.async_api import async_playwright
B = os.environ.get("TAB_URL", "http://localhost:8765/reports/"); TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; ok = []; os.makedirs("/tmp/golf_tests", exist_ok=True)
def ck(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
S = "()=>{const n=document.getElementById('ptabs'),r=n.getBoundingClientRect();return {h:r.height,bot:Math.round(innerHeight-r.bottom),t:[...n.querySelectorAll('a')].map(a=>a.textContent),ic:[...n.querySelectorAll('svg')].filter(s=>s.getBoundingClientRect().width===28).length,on:(n.querySelector('.on')||{}).textContent,ah:Math.min(...[...n.querySelectorAll('a')].map(a=>a.getBoundingClientRect().height)),bk:[...document.querySelectorAll('.bksq')].filter(e=>e.offsetHeight>0).length,sc:document.documentElement.scrollWidth-innerWidth}}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        for pg_name, lab in (("index", "成績"), ("data", "成績"), ("courses", "成績"), ("caddie", "桿弟"), ("swing", "影片"), ("about", "設定"), ("bag", None), ("howto", None), ("about.html#backup", None), ("about.html#author", None)):
            ctx = await b.new_context(viewport={"width": W, "height": 760}, color_scheme=TH); pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto(B + (pg_name if "#" in pg_name else pg_name + ".html")); await pg.wait_for_timeout(1200); a = await pg.evaluate(S); await pg.mouse.wheel(0, 600); await pg.wait_for_timeout(300); r = await pg.evaluate(S)
            if lab: ck(f"{pg_name}：頁籤在最下面、捲了不動、四個都有圖示、亮「{lab}」", r["h"] > 60 and r["bot"] == 0 and a["bot"] == 0 and r["t"] == ["成績", "桿弟", "影片", "設定"] and r["ic"] == 4 and r["on"] == lab and r["ah"] >= 44 and r["sc"] <= 0, r)
            else: ck(f"{pg_name}：頁籤收起來、有「返回」", r["h"] == 0 and r["bk"] == 1 and r["sc"] <= 0, r)
            if "author" not in pg_name: await pg.screenshot(path=f"/tmp/golf_tests/tab_{pg_name.split('#')[-1]}_{TH}{W}.png")
            await ctx.close()
        ck("沒有程式錯誤", not errs, errs[:3]); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
