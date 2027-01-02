"""小台的手機整頁等比縮小（src/web/smallfit.js，2026-12-26）：先在專案根目錄開 http.server；[CAD_BASE=http://127.0.0.1:埠] python3 tests/smallfit.py。截圖在 $MI_OUT（預設 /tmp/golf_tests/）smallfit_*.png"""
import asyncio, os, sys
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; O = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(O, exist_ok=True); bad = []
def check(n, c, x=""):
    print(("OK  " if c else "BAD ") + n, "" if c else x); bad.append(n) if not c else None
Q = "()=>({w:innerWidth,h:innerHeight,sw:document.documentElement.scrollWidth,k:window.visualViewport.scale})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")
        for w, h, vis, W in ((375, 667, 667, 450), (360, 640, 640, 450), (320, 568, 568, 451), (393, 852, 793, 393), (393, 852, 660, 393), (360, 800, 700, 360)):
            c = await b.new_context(viewport={"width": w, "height": vis}, screen={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme="dark", timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": 25.03, "longitude": 121.56})
            await c.add_init_script("try{localStorage.__fit='1'}catch(e){}"); g = await c.new_page(); g.set_default_timeout(9000); er = []; g.on("pageerror", lambda e: er.append(str(e)[:200]))
            await g.goto(B + "about.html"); await g.evaluate("async()=>{localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}")
            for pg in ("about.html", "index.html", "data.html", "courses.html", "bag.html", "howto.html", "caddie.html", "swing.html"):
                await g.goto(B + pg); await g.wait_for_timeout(900); q = await g.evaluate(Q); check(f"{w}×{h} {pg}：版面寬 {W}、剛好縮進螢幕、沒有左右捲動", abs(q["w"] - W) <= 1 and q["sw"] <= q["w"] and abs(q["k"] - w / W) < .02, q)
            await g.goto("about:blank"); await g.goto(B + "caddie.html#open=2026-12-25|南寶"); await g.wait_for_timeout(4000)
            q = await g.evaluate("()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),k=r('body>.bksq'),c=r('.cad-card.big'),m=r('.cad-map');return {sh:document.documentElement.scrollHeight,ih:innerHeight,bk:[k.width,innerHeight-k.bottom],over:c.bottom>k.top,map:m.height}}"); check(f"{w}×{h}（看得到 {vis}）看過去的比賽：不用滑、返回不蓋計分卡、地圖至少 215", q["sh"] <= q["ih"] + 1 and not q["over"] and q["map"] >= 215, q); await g.screenshot(path=O + f"smallfit_{w}_{vis}.png")
            await g.locator(".cad-pst>.cad-add").tap(); await g.wait_for_timeout(500); check(f"{w}×{h} 縮小之後點得準：修改成績打得開", await g.locator(".cad-sheet .nums:not([data-f=pen])").count() > 0); await g.locator(".cad-sheet .finbar .cxl").tap(); await g.wait_for_timeout(300)
            check(f"{w}×{h} 沒有 JS 錯誤", not er, er); await c.close()
        await b.close()
    print("全部通過" if not bad else f"有 {len(bad)} 項沒過"); sys.exit(1 if bad else 0)
asyncio.run(main())
