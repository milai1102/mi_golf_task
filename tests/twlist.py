# 選球場：地圖拖動、縮放之後，名單只列地圖範圍內的球場；按「全台」恢復。用法：twlist.py [dark|light] [寬度]　網址用 CAD_URL　截圖 /tmp/golf_tests/twlist/
import asyncio, sys, os
from playwright.async_api import async_playwright
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html"); O = f"/tmp/golf_tests/twlist/{SCH}{W}_"; os.makedirs("/tmp/golf_tests/twlist", exist_ok=True); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 800 if W > 900 else 760}, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.setItem('mi-theme-cad','" + SCH + "')}"); await pg.reload(); await pg.wait_for_timeout(1500)
        await __import__("cadlib").open_course(pg); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(700)
        names = "()=>[...document.querySelectorAll('.cpk-row .n')].map(n=>n.firstChild.textContent)"
        h4 = "()=>[...document.querySelectorAll('.cpk-list h4')].map(h=>h.textContent)"
        all0 = await pg.evaluate(names); check("全台名單很多", len(all0) > 40, len(all0))
        await pg.screenshot(path=O + "all.png")
        tb = await pg.evaluate("()=>REPORT.cm.find(c=>c.s==='台北').c")
        async def scr(lat, lon):
            s = await pg.evaluate("()=>{const s=document.querySelector('.tw-map svg'),v=s.getAttribute('viewBox').split(' ').map(Number),r=s.getBoundingClientRect();return {v,r:[r.left,r.top,r.width,r.height]}}")
            x, y = await pg.evaluate(f"()=>TWM.xy({lat},{lon})"); k = min(s["r"][2] / s["v"][2], s["r"][3] / s["v"][3]); return s["r"][0] + (x - s["v"][0]) * k, s["r"][1] + (y - s["v"][1]) * k, s
        for _ in range(80):
            x, y, s = await scr(*tb)
            if s["v"][2] <= 60: break
            await pg.mouse.move(x, y); await pg.mouse.wheel(0, -120); await pg.wait_for_timeout(30)
        await pg.wait_for_timeout(600)
        z = await pg.evaluate(names); hs = await pg.evaluate(h4); await pg.screenshot(path=O + "zoom.png")
        check("放大後名單變少", 0 < len(z) < len(all0) / 2, len(z)); check("有台北、沒有高雄的球場", "台北" in z, z[:10])
        check("標題寫地圖範圍內", any("地圖範圍內" in t for t in hs), hs)
        co = await pg.evaluate("()=>{const m={};REPORT.cm.forEach(c=>m[c.s]=c.co);return m}"); check("名單全在北部縣市", all(co[n] in ("臺北市","台北市","新北市","桃園市","基隆市","新竹縣","新竹市") for n in z), [n for n in z if co[n] not in ("臺北市","台北市","新北市","桃園市","基隆市","新竹縣","新竹市")])
        await pg.click(".tw-tl button >> text=全台"); await pg.wait_for_timeout(700)
        a1 = await pg.evaluate(names); check("按全台恢復", len(a1) == len(all0), (len(a1), len(all0))); await pg.screenshot(path=O + "back.png")
        for _ in range(40):
            await pg.mouse.move(200 if W < 900 else 300, 300); await pg.mouse.wheel(0, -120); await pg.wait_for_timeout(20)
        await pg.mouse.move(60, 300); await pg.mouse.down(); await pg.mouse.move(60, 330, steps=3); await pg.mouse.up()
        await pg.evaluate("()=>{const s=document.querySelector('.tw-map svg');const v=s.getAttribute('viewBox').split(' ').map(Number);return v}")
        for _ in range(3): await pg.evaluate("()=>{}") 
        await pg.wait_for_timeout(600); await pg.screenshot(path=O + "empty.png")
        e = await pg.evaluate("()=>document.querySelector('.cpk-list .note')?.textContent||''")
        print("空範圍測試（可能不在海上，僅供參考）:", e)
        check("沒有頁面錯誤", not errs, errs); await b.close()
    print("ALL OK" if all(ok) else "FAILED"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
