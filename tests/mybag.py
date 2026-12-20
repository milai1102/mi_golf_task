# 我的球袋（bag.html，使用者 2026-12-20）：關於 → 我的球袋 → 設一支桿不在袋子、改距離、改分類 → 存在 mi-caddie-ref、重新載入還在；桿弟的球袋和距離跟著變；
# 統計頁的分組讀自己的分類（匯入作者的檔當自己的資料）；備份包含它；看作者的資料時分組用作者的分類。
# 用法：MB_URL=http://127.0.0.1:埠/reports/ python3 tests/mybag.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/mybag/
import asyncio, json, os, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("MB_URL", "http://127.0.0.1:8765/reports/")
SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/mybag/t_{SCH}{W}_"; os.makedirs("/tmp/golf_tests/mybag", exist_ok=True); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
GRP = "()=>{const s=REPORT.sections.find(x=>x.id==='club-distance');return s?Object.fromEntries(s.data.map(d=>[d.club,d.role])):null}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 860}, device_scale_factor=2, color_scheme=SCH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL + "about.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(600)
        order = await pg.evaluate("()=>[...document.querySelectorAll('.ab-stack>*')].map(e=>e.className.split(' ')[0]+':'+(e.querySelector('b,h3')||{}).textContent)")
        check("關於的順序：能做什麼 → 我的球袋 → 資料與備份 → 關於作者 → 除錯模式", [o.split(':')[1] for o in order] == ['這個網站能做什麼', '我的球袋', '資料與備份', '關於作者', '除錯模式'], order)
        check("關於作者裡沒有「看作者的高爾夫球資料」", '看作者的高爾夫球資料' not in await pg.inner_text("body"))
        check("資料與備份有「換成作者的資料（範例）」", await pg.locator(".bk-box .ab-av .ab-avb:has-text('換成作者的資料（範例）')").count() == 1)
        await pg.screenshot(path=O + "about.png", full_page=True)
        await pg.click(".ab-bag"); await pg.wait_for_url("**/bag.html", timeout=8000); await pg.wait_for_timeout(600)
        check("我的球袋：頁籤亮「關於」", await pg.evaluate("()=>document.querySelector('#ptabs a.on,#ptabs a.cur,#ptabs a[aria-current]')?.textContent") == '關於')
        n0 = await pg.locator(".mb-row").count(); check(f"預設在袋子裡的桿 {n0} 支、沒有「我的紀錄」切換", n0 == 9 and await pg.locator(".mb-seg:not([hidden])").count() == 0, n0)
        await pg.screenshot(path=O + "bag0.png", full_page=True)
        row = lambda ab: pg.locator(".mb-row", has=pg.locator(f".mb-nm b:text-is('{ab}')"))
        # 鐵木桿移出袋子、8 鐵 +10 碼並改成切球桿、1W 範圍大
        await row("H").locator(".mb-sw").click(); await pg.wait_for_timeout(200)
        check("H 移出袋子：收進「不在袋子裡」那一列", 'H' in await pg.locator(".mb-fold").text_content() and await pg.locator(".mb-row").count() == n0 - 1)
        for _ in range(2): await row("8i").locator(".mb-pm").nth(1).click()
        await row("8i").locator(".mb-role").select_option("chip"); await row("1W").locator(".mb-rng").click(); await pg.wait_for_timeout(200)
        st = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-ref'))")
        check("存在 mi-caddie-ref：H 不在、8 鐵 130 碼切球桿、1W 範圍大", st['c']['鐵木桿'][2] == 0 and st['c']['8鐵'][0] == 130 and st['c']['8鐵'][3] == 'chip' and st['c']['一號木桿'][1] == 1 and st.get('ed') == 1, st)
        await pg.locator(".mb-fold").click(); await pg.wait_for_timeout(200)
        oc = await pg.locator(".mb-row.off").count(); check("展開不在袋子裡：不在的桿各一列", oc == 5, oc); await pg.screenshot(path=O + "bag1.png", full_page=True)
        for ab in ("1W", "6i", "7i", "8i", "9i", "P", "A", "54°"):
            if await row(ab).count() and await row(ab).locator(".mb-sw.on").count(): await row(ab).locator(".mb-sw").click(); await pg.wait_for_timeout(50)
        check("最後一支桿不能移出袋子", await pg.locator(".mb-row:not(.off)").count() == 1 and await pg.locator(".mb-msg:not([hidden])").count() == 1, await pg.locator(".mb-row:not(.off)").count())
        # 把其他桿放回去（只留這個測試要的狀態）
        await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-ref'));['一號木桿','6鐵','7鐵','8鐵','9鐵','P杆','A杆','54度'].forEach(n=>{o.c[n][2]=1});localStorage.setItem('mi-caddie-ref',JSON.stringify(o))}")
        await pg.reload(); await pg.wait_for_timeout(600)
        check("重新載入還在：沒有 H、8 鐵 130 碼、切球桿", await pg.locator(".mb-nm b:text-is('H')").count() == 0 and await row("8i").locator(".mb-v").text_content() == "130 碼" and await row("8i").locator(".mb-role").input_value() == "chip")
        await pg.click(".mb-back"); await pg.wait_for_url("**/about.html", timeout=8000)
        # 桿弟
        await pg.goto(URL + "caddie.html"); await pg.wait_for_timeout(2000)
        R = await pg.evaluate("()=>window.__cadRef()")
        check("桿弟：球袋沒有鐵木桿、8 鐵約 130 碼、依設定", R['use'] == 'set' and '鐵木桿' not in R['bag'] and abs(R['med']['8鐵'] - 130) <= 8, R)
        await pg.click(".cad-course"); await pg.wait_for_timeout(300)
        check("桿弟的球場面板沒有球桿距離", await pg.locator(".md-ref,.rr-ed").count() == 0)
        # 備份
        await pg.goto(URL + "about.html"); await pg.wait_for_timeout(500)
        ks = await pg.evaluate("()=>MIBK.keys()"); check("匯出備份包含 mi-caddie-ref", "mi-caddie-ref" in ks, ks)
        # 統計頁分組：匯入作者的檔當自己的資料
        async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
        await (await fc.value).set_files(R0 + "reports/author_data.json"); await pg.wait_for_timeout(500)
        await pg.locator(".bk-conf .bk-b.go").click(); await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',ed:1,c:{'8鐵':[130,0,1,'chip']}}))")
        await pg.goto(URL + "data.html"); await pg.wait_for_timeout(1200); g = await pg.evaluate(GRP)
        check("統計頁：自己的資料，8 鐵歸「切球桿」、其他鐵桿全揮桿（讀我的球袋）", g and g.get('8鐵') == 'chip' and g.get('7鐵') == 'full', g)
        await pg.screenshot(path=O + "data.png", full_page=False)
        await pg.evaluate("()=>localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',ed:1,c:{'8鐵':[130,0,1,'practice']}}))")
        await pg.reload(); await pg.wait_for_timeout(1200); g2 = await pg.evaluate(GRP)
        check("改成練習中，統計頁跟著變", g2 and g2.get('8鐵') == 'practice', g2)
        # 看作者的資料：分組用作者的（club_roles.csv），不被自己的球袋改掉
        await pg.goto(URL + "about.html"); await pg.evaluate("()=>{localStorage.removeItem('mi-hist')}"); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.locator(".ab-av .ab-avb:has-text('換成作者的資料（範例）')").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1000)
        await pg.goto(URL + "data.html"); await pg.wait_for_timeout(1200); g3 = await pg.evaluate(GRP)
        check("看作者的資料：8 鐵是作者的分類（全揮桿），6 鐵是救球桿", g3 and g3.get('8鐵') == 'full' and g3.get('6鐵') == 'recovery', g3)
        await pg.goto(URL + "about.html"); await pg.wait_for_timeout(500)
        check("已經在用作者的資料：這一列變成「回到我的資料」", await pg.locator(".ab-av .ab-avb:has-text('回到我的資料')").count() == 1)
        await pg.screenshot(path=O + "about_av.png", full_page=True)
        check("沒有程式錯誤", not errs, errs[:3])
        await b.close()
    print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過")
asyncio.run(main())
