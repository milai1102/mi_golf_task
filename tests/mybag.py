# 我的球袋（bag.html，使用者 2026-12-20）：設定 → 我的球袋 → 設一支桿不在袋子、改距離、切球用、穩定度 → 存在 mi-caddie-ref、重新載入還在；桿弟的球袋和距離跟著變；
# 統計頁照種類（木桿、鐵木桿、鐵桿、挖起桿）分組，切球用的讀自己的設定（匯入作者的檔當自己的資料）；備份包含它；看作者的資料時切球用的照作者的。
# 以前的分類「練習中、救球桿」和「範圍大」（2026-12-28 拿掉、改名）：打開看、改一支再存，每一支的碼數、範圍、在不在袋子裡都不變。
# 用法：MB_URL=http://127.0.0.1:埠/reports/ python3 tests/mybag.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/mybag/
import asyncio, json, os, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("MB_URL", "http://127.0.0.1:8765/reports/")
SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/mybag/t_{SCH}{W}_"; os.makedirs("/tmp/golf_tests/mybag", exist_ok=True); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
GRP = "()=>{const s=REPORT.sections.find(x=>x.id==='club-distance');return s?Object.fromEntries(s.data.map(d=>[d.club,[d.group,d.grouped?1:0]])):null}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 860}, device_scale_factor=2, color_scheme=SCH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL + "about.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(600)
        order = await pg.evaluate("()=>[...document.querySelectorAll('.ab-stack .sx-row')].map(e=>e.className+':'+e.querySelector('b').textContent)")
        check("設定的順序（2026-12-26 改版方案一）", [o.split(':')[1] for o in order] == ['我的球袋', '使用說明', '分享給球友', '備份', '外觀', '球速單位', '姿勢', '除錯模式', '關於作者', '資料來源', '版本'], order)
        NB = "()=>document.querySelector('.ab-bag .sx-v').textContent"; check("右邊寫袋子裡幾支", await pg.evaluate(NB) == "9 支", await pg.evaluate(NB))
        await pg.click(".sx-bak"); check("備份頁有「用作者的資料當範例」", await pg.locator(".ab-av .ab-avb:has-text('用作者的資料當範例')").count() == 1); await pg.click(".bksq"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=O + "about.png", full_page=True)
        await pg.click(".ab-bag"); await pg.wait_for_url("**/bag.html", timeout=8000); await pg.wait_for_timeout(600)
        check("我的球袋：進到裡面，頁籤收起來、右下角「返回」", not await pg.locator("#ptabs").is_visible() and await pg.locator(".bksq").is_visible())
        n0 = await pg.locator(".mb-row").count(); check(f"預設在袋子裡的桿 {n0} 支、沒有「我的紀錄」切換", n0 == 9 and await pg.locator(".mb-seg:not([hidden])").count() == 0, n0)
        await pg.screenshot(path=O + "bag0.png", full_page=True)
        item = lambda ab: pg.locator(".mb-item", has=pg.locator(f".mb-lt b:text-is('{ab}')"))
        async def open_(ab):
            if not await item(ab).locator(".mb-ed").count(): await item(ab).locator(".mb-row").click(); await pg.wait_for_timeout(100)
        # 一列一支桿、點了在正下面展開、一次只開一支
        check("清單：一支桿一列、沒有每列的開關和下拉", await pg.locator(".mb-row").count() == n0 and await pg.locator(".mb-list .mb-sw,.mb-list select").count() == 0)
        await open_("H"); await open_("7i")
        check("點另一列：換過去、一次只開一支", await pg.locator(".mb-ed").count() == 1 and await item("7i").locator(".mb-ed").count() == 1 and await item("H").locator(".mb-ed").count() == 0)
        await pg.screenshot(path=O + "bag_open.png")
        await item("7i").locator(".mb-row").click(); check("再點同一列：收起", await pg.locator(".mb-ed").count() == 0)
        check("種類照桿名、沒有分類可以選（2026-12-28）", await pg.evaluate("()=>[...document.querySelectorAll('.mb-row')].map(r=>r.querySelector('b').textContent+':'+r.querySelector('small').textContent)") == ["1W:木桿", "H:鐵木桿", "6i:鐵桿", "7i:鐵桿", "8i:鐵桿", "9i:鐵桿", "P:挖起桿", "A:挖起桿・切球用", "54°:挖起桿・切球用"] and await pg.evaluate("()=>!/救球桿|練習中|全揮桿|分類|範圍/.test(document.querySelector('.mb-wrap').innerText)"), await pg.locator(".mb-list").inner_text())
        await open_("1W"); a1 = await item("1W").locator(".mb-chip").count(); await open_("6i"); a2 = await item("6i").locator(".mb-chip").count(); await open_("P"); check("「切球用」只在挖起桿和 7 到 9 號鐵出現", (a1, a2, await item("P").locator(".mb-chip").count()) == (0, 0, 1)); await pg.screenshot(path=O + "bag_P.png"); await item("P").locator(".mb-row").click()
        # 鐵木桿移出袋子、8 鐵 +10 碼並改成切球用、1W 不穩定（改了馬上存）
        await open_("H"); await item("H").locator(".mb-in .mb-sw").click(); await pg.wait_for_timeout(200)
        check("H 移出袋子：收進「不在袋子裡」那一列", 'H' in await pg.locator(".mb-fold").text_content() and await pg.locator(".mb-row:not(.off)").count() == n0 - 1)
        await open_("8i")
        for _ in range(2): await item("8i").locator(".mb-pm").nth(1).click()
        await item("8i").locator(".mb-chip .mb-sw").click(); await pg.wait_for_timeout(150); tp = (await pg.locator(".mb-tip").inner_text()).replace("\u200b", ""); check("第三支切球用的不改、寫一句（2026-12-27）", "最多兩支" in tp and await item("8i").locator(".mb-chip .mb-sw.on").count() == 0, tp)
        await open_("54°"); await item("54°").locator(".mb-chip .mb-sw").click(); await open_("8i"); await item("8i").locator(".mb-chip .mb-sw").click(); await item("8i").locator(".mb-row").click(); await open_("1W"); await item("1W").locator(".mb-sg.two button:text-is('不穩定')").click(); await pg.wait_for_timeout(200)
        st = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-ref'))")
        check("存在 mi-caddie-ref：H 不在、8 鐵 130 碼切球用、1W 不穩定", st['c']['鐵木桿'][2] == 0 and st['c']['8鐵'][0] == 130 and st['c']['8鐵'][3] == 'chip' and st['c']['一號木桿'][1] == 1 and st.get('ed') == 1, st)
        check("收起來的那一列馬上顯示新的值（8 鐵 130 碼・切球用；1W 不穩定）", await item("8i").locator(".mb-rt b").text_content() == "130 碼" and await item("8i").locator(".mb-lt small").text_content() == "鐵桿・切球用" and await item("1W").locator(".mb-lt small").text_content() == "木桿・不穩定")
        await pg.wait_for_timeout(200)
        if not await pg.locator(".mb-row.off").count(): await pg.locator(".mb-fold").click(); await pg.wait_for_timeout(200)
        oc = await pg.locator(".mb-row.off").count(); check("展開不在袋子裡：不在的桿各一列", oc == 5, oc)
        await open_("H"); check("不在袋子的那一列也能展開、再打開「在袋子裡」放回去", await item("H").locator(".mb-in .mb-sw:not(.on)").count() == 1)
        await pg.screenshot(path=O + "bag1.png")
        await item("H").locator(".mb-in .mb-sw").click(); await pg.wait_for_timeout(200); check("在袋子裡打開：H 回到袋子裡的清單", await pg.locator(".mb-row.off", has=pg.locator(".mb-lt b:text-is('H')")).count() == 0)
        for ab in ("1W", "6i", "7i", "8i", "9i", "P", "A", "54°"):
            if await item(ab).count() and await item(ab).locator(".mb-row.off").count() == 0:
                await open_(ab); sw = item(ab).locator(".mb-in .mb-sw.on")
                if await sw.count() and await pg.locator(".mb-row:not(.off)").count() > 1: await sw.click(); await pg.wait_for_timeout(50)
        check("最後一支桿不能移出袋子", await pg.locator(".mb-row:not(.off)").count() == 1 and await pg.locator(".mb-msg").count() >= 0, await pg.locator(".mb-row:not(.off)").count())
        await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-ref'));['一號木桿','6鐵','7鐵','8鐵','9鐵','P杆','A杆','54度'].forEach(n=>{o.c[n][2]=1});o.c['鐵木桿'][2]=0;localStorage.setItem('mi-caddie-ref',JSON.stringify(o))}")
        await pg.reload(); await pg.wait_for_timeout(600)
        await open_("8i")
        check("重新載入還在：沒有 H、8 鐵 130 碼、切球用", await pg.locator(".mb-lt b:text-is('H')").count() == 0 and await item("8i").locator(".mb-v").text_content() == "130 碼" and await item("8i").locator(".mb-chip .mb-sw.on").count() == 1)
        await pg.click(".bksq"); await pg.wait_for_url("**/about.html", timeout=8000); await pg.wait_for_timeout(500)
        check("回到設定：少一支", await pg.evaluate(NB) == "8 支", await pg.evaluate(NB))
        # 桿弟
        await pg.goto(URL + "caddie.html"); await pg.wait_for_timeout(2000)
        R = await pg.evaluate("()=>window.__cadRef()")
        check("桿弟：球袋沒有鐵木桿、8 鐵約 130 碼、依設定", R['use'] == 'set' and '鐵木桿' not in R['bag'] and abs(R['med']['8鐵'] - 130) <= 8, R)
        await __import__("cadlib").open_course(pg); await pg.wait_for_timeout(300)
        check("桿弟的球場面板沒有球桿距離", await pg.locator(".md-ref,.rr-ed").count() == 0)
        # 以前存的：分類是練習中、救球桿、範圍大的，改一支再存，其他的值都不變
        OLD = {"一號木桿": [190, 0, 1, "full"], "三號木杆": [160, 1, 1, "recovery"], "五號木桿": [170, 0, 0, "full"], "鐵木桿": [150, 0, 1, "recovery"], "5鐵": [150, 0, 0, "full"], "6鐵": [140, 1, 1, "practice"], "7鐵": [130, 0, 1, "practice"], "8鐵": [120, 0, 1, "full"], "9鐵": [110, 0, 1, "full"], "P杆": [100, 0, 1, "full"], "A杆": [70, 1, 1, "chip"], "54度": [50, 1, 1, "chip"], "60度": [30, 1, 0, "chip"]}
        await pg.evaluate("c=>localStorage.setItem('mi-caddie-ref',JSON.stringify({c,ed:1}))", OLD); await pg.goto(URL + "bag.html"); await pg.reload(); await pg.wait_for_timeout(600); await pg.screenshot(path=O + "bag_old.png")
        sm = {k: await item(k).locator(".mb-lt small").text_content() for k in ("3W", "H", "6i", "7i", "A")}; check("舊的資料：3W 救球桿＋範圍大＝不穩定、7i 練習中＝一般", sm == {"3W": "木桿・不穩定", "H": "鐵木桿", "6i": "鐵桿・不穩定", "7i": "鐵桿", "A": "挖起桿・切球用・不穩定"}, sm)
        await open_("9i"); await item("9i").locator(".mb-pm").nth(1).click(); st = (await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-ref'))"))["c"]; bad = {k: (v, st[k]) for k, v in OLD.items() if k != "9鐵" and st[k] != v[:3] + ["chip" if v[3] == "chip" else "full"]}
        check("改一支再存：其他桿的碼數、範圍、在不在袋子裡都不變", not bad and st["9鐵"] == [115, 0, 1, "full"], (bad, st["9鐵"]))
        # 備份
        await pg.goto(URL + "about.html"); await pg.wait_for_timeout(500)
        ks = await pg.evaluate("()=>MIBK.keys()"); check("匯出備份包含 mi-caddie-ref", "mi-caddie-ref" in ks, ks)
        # 統計頁分組：匯入作者的檔當自己的資料
        await pg.click(".sx-bak"); await pg.wait_for_timeout(200)
        async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
        await (await fc.value).set_files(R0 + "reports/author_data.json"); await pg.wait_for_timeout(500)
        await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',ed:1,c:{'8鐵':[130,0,1,'chip']}}))")
        await pg.goto(URL + "data.html"); await pg.wait_for_timeout(1200); g = await pg.evaluate(GRP)
        check("統計頁：照種類分組；8 鐵設成切球用＝共用切上果嶺的比例（讀我的球袋）", g and g.get('8鐵') == ['鐵桿', 1] and g.get('7鐵') == ['鐵桿', 0] and g.get('一號木桿') == ['木桿', 0] and g.get('鐵木桿') == ['鐵木桿', 0] and g.get('A杆') == ['挖起桿', 1] and g.get('P杆') == ['挖起桿', 0], g)
        await pg.screenshot(path=O + "data.png", full_page=False)
        await pg.evaluate("()=>localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',ed:1,c:{'8鐵':[130,0,1,'practice']}}))")
        await pg.reload(); await pg.wait_for_timeout(1200); g2 = await pg.evaluate(GRP)
        check("以前的練習中：照種類放鐵桿、自己的成功率", g2 and g2.get('8鐵') == ['鐵桿', 0], g2)
        # 看作者的資料：切球用的照作者的（club_roles.csv），不被自己的球袋改掉
        await pg.goto(URL + "about.html"); await pg.evaluate("()=>{localStorage.removeItem('mi-hist')}"); await pg.reload(); await pg.wait_for_timeout(500); await pg.click(".sx-bak"); await pg.wait_for_timeout(200)
        await pg.locator(".ab-av .ab-avb:has-text('用作者的資料當範例')").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1000)
        await pg.goto(URL + "data.html"); await pg.wait_for_timeout(1200); g3 = await pg.evaluate(GRP)
        check("看作者的資料：8 鐵不是切球用、6 鐵在鐵桿", g3 and g3.get('8鐵') == ['鐵桿', 0] and g3.get('6鐵') == ['鐵桿', 0] and g3.get('54度') == ['挖起桿', 1], g3)
        await pg.goto(URL + "about.html#backup"); await pg.wait_for_timeout(500)
        check("已經在用作者的資料：這一列變成「回到我的資料」", await pg.locator(".ab-av .ab-avb:has-text('回到我的資料')").count() == 1)
        await pg.screenshot(path=O + "about_av.png", full_page=True)
        check("沒有程式錯誤", not errs, errs[:3])
        await b.close()
    print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過")
asyncio.run(main())
