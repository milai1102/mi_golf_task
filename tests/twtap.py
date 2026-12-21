# 選球場地圖放大後可以點選（iPhone 回報：放大到台北附近點不到「台北」）：用 CDP 的真觸控點，檢查
# 放大後點球場點和名字 → 出小卡 → 按「選這座」→ 桿弟換到這座；字和點隨放大變大但有上限；成績「球場」頁的地圖一樣點得到。
# 用法：twtap.py [dark|light] [寬度]　網址用 CAD_URL（caddie.html）、COURSES_URL　截圖 /tmp/golf_tests/twtap/
import asyncio, sys, os
from playwright.async_api import async_playwright
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html"); CURL = os.environ.get("COURSES_URL", URL.replace("caddie.html", "courses.html"))
O = f"/tmp/golf_tests/twtap/{SCH}{W}_"; os.makedirs("/tmp/golf_tests/twtap", exist_ok=True); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 800 if W > 900 else 760}, has_touch=W < 900, is_mobile=W < 900, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.setItem('mi-theme-cad','" + SCH + "')}"); await pg.reload(); await pg.wait_for_timeout(1500)
        cdp = await ctx.new_cdp_session(pg)
        async def tap(x, y):
            if W < 900:
                await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 1}]}); await pg.wait_for_timeout(60)
                await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            else: await pg.mouse.click(x, y)
            await pg.wait_for_timeout(400)
        VW = "()=>{const s=document.querySelector('.tw-map svg'),v=s.getAttribute('viewBox').split(' ').map(Number),r=s.getBoundingClientRect();return {v,r:[r.left,r.top,r.width,r.height]}}"
        async def scr(lat, lon):
            s = await pg.evaluate(VW); x, y = await pg.evaluate(f"()=>TWM.xy({lat},{lon})"); k = min(s["r"][2] / s["v"][2], s["r"][3] / s["v"][3])
            return s["r"][0] + (x - s["v"][0]) * k, s["r"][1] + (y - s["v"][1]) * k, s
        async def openpick():
            await __import__("cadlib").open_course(pg); await pg.wait_for_timeout(250); await pg.wait_for_timeout(700)
        async def zoomto(lat, lon, w=45):
            for _ in range(80):
                x, y, s = await scr(lat, lon)
                if s["v"][2] <= w: break
                await pg.mouse.move(x, y); await pg.mouse.wheel(0, -120); await pg.wait_for_timeout(30)
            await pg.wait_for_timeout(300)
        await openpick()
        tb = await pg.evaluate("()=>REPORT.cm.find(c=>c.s==='台北').c")
        fs0 = await pg.evaluate("()=>document.querySelector('.tw-map .pn text')?.getBoundingClientRect().height||0")
        await zoomto(*tb); x, y, s = await scr(*tb); await pg.screenshot(path=O + "zoom.png")
        px = await pg.evaluate("()=>[...document.querySelectorAll('.tw-map .pn text')].map(t=>t.getBoundingClientRect().height)")
        check("放大後球場名字變大（有上限）", px and 12 <= max(px) <= 26, px[:6])
        check("放大後仍有標籤的球場", len(px) >= 3, len(px))
        # 點小圓點（點的位置偏離中心 12px，也要點得到）
        for name, dx, dy in [("點的中心", 0, 0), ("點旁邊 14px", 14, 6)]:
            await tap(x + dx, y + dy); vis = await pg.evaluate("()=>{const c=document.querySelector('.cpk-card');return !!c&&!c.hidden&&c.textContent.includes('台北')}")
            check("放大後 " + name + " → 出台北小卡", vis)
            if vis: break
        await pg.screenshot(path=O + "card.png")
        box = await pg.locator(".tw-map").bounding_box(); await tap(box["x"] + 10, box["y"] + 40); check("點空白關小卡", await pg.evaluate("()=>document.querySelector('.cpk-card').hidden"))
        await pg.wait_for_timeout(500); x, y, s = await scr(*tb); await tap(x, y)
        await pg.screenshot(path=O + "pre_go.png");         ct = await pg.evaluate("()=>document.querySelector('.cpk-card').textContent"); check("小卡是台北", "台北" in ct, ct)
        await pg.click(".cc-go"); await pg.wait_for_timeout(500); print("panel", await pg.inner_text(".cad-sheet .md-sub:not([hidden]) .md-crow")); await __import__("cadlib").sheet_ok(pg); await pg.wait_for_timeout(3500)
        await pg.screenshot(path=O + "after_ok.png"); t = await pg.inner_text(".cad-course"); check("按「選這座」→ 桿弟換到台北", "台北" in t, t)
        await openpick(); await zoomto(*tb)
        lb = await pg.evaluate("()=>{const g=[...document.querySelectorAll('.tw-map .pn')].find(g=>g.querySelector('text')&&g.dataset.s!=='台北');if(!g)return null;const r=g.querySelector('text').getBoundingClientRect();return [g.dataset.s,r.left+r.width/2,r.top+r.height/2]}")
        check("放大後有別座的名字", bool(lb))
        if lb:
            await tap(lb[1], lb[2]); nm = await pg.evaluate("()=>{const c=document.querySelector('.cpk-card');return c&&!c.hidden?c.textContent:''}")
            check("點名字 → 出那一座的小卡", lb[0] in nm, (lb, nm[:40]))
            await pg.click(".cc-go"); await pg.wait_for_timeout(500); print("panel", await pg.inner_text(".cad-sheet .md-sub:not([hidden]) .md-crow")); await __import__("cadlib").sheet_ok(pg); await pg.wait_for_timeout(1000); t = await pg.inner_text(".cad-course"); check("選這座 → 換成" + lb[0], lb[0] in t, t)
        # 成績「球場」頁
        await pg.goto(CURL); await pg.wait_for_timeout(1500)
        if await pg.locator(".tw-map").count():
            await zoomto(*tb); x, y, s = await scr(*tb); await tap(x, y)
            vis = await pg.evaluate("()=>{const c=document.querySelector('.cl-card');return !!c&&!c.hidden&&c.textContent.includes('台北')}")
            await pg.evaluate("()=>document.querySelector('.cl-map').scrollIntoView()"); await pg.screenshot(path=O + "courses.png"); check("成績「球場」頁放大後點得到球場", vis)
        else: check("成績「球場」頁有地圖", False)
        check("沒有頁面錯誤", not errs, errs)
        print(f"{sum(ok)}/{len(ok)} 通過"); await b.close()
asyncio.run(main())
