# 場次明細的「揮桿圖」和「開球」（使用者 2026-12-19）：
# ① 揮桿圖：每一洞一張，用桿弟的單洞插畫（canvas.cad-terr）畫底，沒有舊地圖的多邊形；第 1 洞有路線的白線和第幾桿的圈
# ② 開球：圖下最多兩行結論（第二行＝要檢討的洞）、離譜球旁邊直接寫原因；只有一張圖（一個 svg），點數＝這一場 Par 4、5 一號木開球的洞數，每個點寫洞號；沒有一號木就寫一行說明
# 用法：RM_URL=http://127.0.0.1:埠/reports/ python3 tests/roundmap.py [dark|light] [寬度] [輸出資料夾]　約 1 分鐘
import asyncio, json, os, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("RM_URL", "http://127.0.0.1:8791/reports/")
SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
OUT = sys.argv[3] if len(sys.argv) > 3 else "/tmp/golf_tests"; os.makedirs(OUT, exist_ok=True)
ROUNDS = [("揚昇", "2026-12-18"), ("第一", "2026-12-15"), ("霧峰", "2026-11-12")]
ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
AD = json.load(open(R0 + "reports/author_data.json"))
def expect_drive(key):
    x = next(r for r in AD["rounds"] if r["key"] == key); holes = {h[0]: h for h in x["h"]}; n = 0
    for cur in x["x"]["gps"]["holes"]:
        s0 = cur["shots"][0] if cur["shots"] else None; par = cur.get("par") or (x["h"][cur["n"] - 1][3] if cur["n"] - 1 < len(x["h"]) else None)
        if s0 and s0[1] == "d" and par and par >= 4: n += 1
    return n
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 900}, device_scale_factor=2, color_scheme=SCH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL + "index.html"); await pg.evaluate("t=>{localStorage.clear();localStorage.setItem('mi-theme',t)}", SCH); await pg.reload(); await pg.wait_for_timeout(600)
        await pg.locator(".lfirst .lfc button.go").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1500)
        for short, date in ROUNDS:
            key = f"{date}|{short}"; tag = f"{short}{date[5:]}"
            card = pg.locator(".rcard", has_text=date[5:].replace("-", "/")) if False else pg.locator(".rcard").filter(has_text=short)
            n = await card.count(); idx = 0
            for i in range(n):
                t = await card.nth(i).inner_text()
                if (date[5:].replace("-", "/") in t or date in t): idx = i; break
            await card.nth(idx).scroll_into_view_if_needed(); await card.nth(idx).click(); await pg.wait_for_timeout(600)
            await pg.locator('.dtabs button:has-text("揮桿圖")').first.click(); await pg.wait_for_timeout(2500)
            await pg.evaluate("()=>document.querySelector('.dtabs').scrollIntoView()"); await pg.wait_for_timeout(500)
            cv = await pg.locator(".maps.rm canvas.cad-terr").count(); old = await pg.locator(".maps svg polygon[fill='#2f5d2a'],.maps svg polygon[fill='#1c3a1e']").count()
            figs = await pg.locator(".maps.rm figure").count()
            check(f"{tag} ① 有 {figs} 張球洞圖、新插畫底圖（canvas {cv}）、沒有舊多邊形", figs >= 9 and cv >= 1 and old == 0, (figs, cv, old))
            check(f"{tag} ① 有白線", await pg.locator(".maps.rm svg polyline[stroke='#fff']").count() >= 1)
            await pg.screenshot(path=f"{OUT}/rm_{SCH}{W}_{tag}_map1.png")
            if W < 640: await pg.evaluate("()=>{const g=document.querySelector('.maps.rm');g.scrollLeft=g.clientWidth*6}")
            else: await pg.locator('.sub.holes button:has-text("7"), .sub button:has-text("7")').first.click()
            await pg.wait_for_timeout(1800); await pg.screenshot(path=f"{OUT}/rm_{SCH}{W}_{tag}_map7.png")
            check(f"{tag} ① 第 7 洞也有畫底圖", await pg.evaluate("()=>{const g=document.querySelector('.maps.rm'),r=g.getBoundingClientRect();return [...g.querySelectorAll('figure')].some(f=>{const q=f.getBoundingClientRect();return q.left>=r.left-5&&q.right<=r.right+5&&f.querySelector('canvas.cad-terr')&&f.querySelector('canvas.cad-terr').width>0})}"))
            await pg.locator('.dtabs button:has-text("開球")').first.click(); await pg.wait_for_timeout(2200)
            await pg.evaluate("()=>document.querySelector('.dtabs').scrollIntoView()"); await pg.wait_for_timeout(300)
            svgs = await pg.locator(".panel svg[aria-label]").count(); dots = await pg.locator(".panel svg g[data-hole]").count(); want = expect_drive(key)
            check(f"{tag} ② 開球只有一張圖、點數＝{want}", svgs == 1 and dots == want, (svgs, dots, want))
            if want:
                lines = await pg.locator(".rmsum > div").count(); odd = await pg.evaluate("()=>[...document.querySelectorAll('.panel svg g[data-odd=\"1\"]')].map(g=>+g.dataset.hole).sort((a,b)=>a-b)")
                bad = await pg.evaluate("()=>{const t=document.querySelector('.rmbad');return t?[...t.textContent.matchAll(/第 (\\d+) 洞/g)].map(m=>+m[1]).sort((a,b)=>a-b):[]}")
                check(f"{tag} ② 圖下最多兩行；第二行的洞號＝有外圈的點 {odd}", 1 <= lines <= 2 and (lines == 2) == bool(odd) and bad == odd, (lines, odd, bad))
                whys = await pg.locator(".panel text.rmwhy").count(); check(f"{tag} ② 離譜球旁邊都有短原因", whys == len(odd), (whys, odd))
            await pg.evaluate("()=>document.querySelectorAll('*').forEach(e=>{const p=getComputedStyle(e).position;if(p==='sticky'||p==='fixed')e.style.visibility='hidden'})")
            await pg.locator(".panel").first.screenshot(path=f"{OUT}/rm_{SCH}{W}_{tag}_drive.png")
            await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        check("沒有 JS 錯誤", not errs, errs[:3])
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
