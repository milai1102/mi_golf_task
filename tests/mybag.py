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
        check("設定的順序（2026-12-26 改版方案一）", [o.split(':')[1] for o in order] == ['我的球袋', '使用說明', '分享給球友', '回報問題', '備份', '外觀', '球速', '姿勢', '除錯模式', '關於作者', '資料來源', '版本'], order)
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
        check("清單：一支桿一列、每一列都有範圍、最上面一把尺", await pg.locator(".mb-row").count() == n0 and await pg.locator(".mb-row .mb-bar i").count() == n0 and await pg.locator(".mb-ax small").count() >= 3)
        await open_("H"); await open_("7i")
        check("點另一列：換過去、一次只開一支", await pg.locator(".mb-ed").count() == 1 and await item("7i").locator(".mb-ed").count() == 1 and await item("H").locator(".mb-ed").count() == 0)
        await pg.screenshot(path=O + "bag_open.png"); check("沒有「穩定度」「在袋子裡」「範圍大」", await pg.evaluate("()=>!/穩定|在袋子裡|範圍大|分類/.test(document.querySelector('.mb-wrap').innerText)"))
        await item("7i").locator(".mb-row").click(); check("再點同一列：收起", await pg.locator(".mb-ed").count() == 0)
        await open_("1W"); a1 = await item("1W").locator(".mb-chip").count(); await open_("6i"); a2 = await item("6i").locator(".mb-chip").count(); await open_("P"); check("「切球用」只在挖起桿和 7 到 9 號鐵出現", (a1, a2, await item("P").locator(".mb-chip").count()) == (0, 0, 1)); await item("P").locator(".mb-row").click()
        # 拉桿：偏短、平常、偏遠
        NUM = "()=>[...document.querySelectorAll('.mb-nm b')].map(e=>parseInt(e.textContent))"; REF = "n=>{const o=JSON.parse(localStorage.getItem('mi-caddie-ref')||'{}');return o.c&&o.c[n]||null}"
        async def drag(k, dx, dy=0):
            q = await pg.locator(f".mb-k.k{k}").bounding_box(); x, y = q["x"] + q["width"] / 2, q["y"] + 30; await pg.mouse.move(x, y); await pg.mouse.down()
            for i in range(1, 9): await pg.mouse.move(x + dx * i / 8, y + dy * i / 8)
            await pg.mouse.up(); await pg.wait_for_timeout(350)
        await open_("1W"); v0 = await pg.evaluate(NUM); check("1W 沒拉過：平常 200、一般球友的範圍 160–225", v0 == [160, 200, 225], v0)
        await drag(1, -30); v1 = await pg.evaluate(NUM); r1 = await pg.evaluate(REF, "一號木桿"); check("兩邊沒拉過：拉平常三個一起走，存碼數、不存範圍", v1[1] < 200 and v1[0] < 160 and v1[2] < 225 and r1[0] == v1[1] and len(r1) == 4, (v1, r1))
        await drag(0, -40); v2 = await pg.evaluate(NUM); r2 = await pg.evaluate(REF, "一號木桿"); check("拉偏短：只有它動、存第五格", v2[0] < v1[0] and v2[1:] == v1[1:] and r2[4] == [v2[0], v2[2]], (v2, r2))
        await drag(1, 20); v3 = await pg.evaluate(NUM); check("自己拉過之後：拉平常，兩邊不動", v3[1] > v2[1] and v3[0] == v2[0] and v3[2] in (v2[2], v3[1] + 5), (v2, v3))
        await drag(2, -300); v4 = await pg.evaluate(NUM); check("偏遠拉過頭：最少比平常多 5 碼", v4[2] == v4[1] + 5, v4); await drag(0, -600); await drag(0, -600); v5 = await pg.evaluate(NUM); check("偏短最多到平常的六成（打壞的不算）", v5[0] >= v5[1] * 0.58, v5)
        ov = await pg.evaluate("()=>{const r=[...document.querySelectorAll('.mb-nm span')].map(e=>e.getBoundingClientRect()),w=document.querySelector('.mb-ed').getBoundingClientRect();return [r[0].right<=r[1].left+1&&r[1].right<=r[2].left+1,r[0].left>=w.left-1&&r[2].right<=w.right+1,document.documentElement.scrollWidth<=innerWidth]}"); check("三個數字不重疊、不超出", all(ov), ov)
        q0 = await pg.locator(".mb-k.k1").bounding_box(); q2 = await pg.locator(".mb-k.k2").bounding_box(); check("平常在線上面、偏遠在線下面，靠很近也按得到", q0["y"] + 52 <= q2["y"] + 14, (q0, q2)); await pg.screenshot(path=O + "bag_near.png")
        await pg.locator(".mb-k.k1").focus(); await pg.keyboard.press("ArrowRight"); v6 = await pg.evaluate(NUM); check("鍵盤左右鍵一次 5 碼", v6[1] == v5[1] + 5, (v5, v6))
        # 切球用、加桿
        await open_("8i"); await item("8i").locator(".mb-chip .mb-sw").click(); await pg.wait_for_timeout(150); tp = (await pg.locator(".mb-tip").inner_text()).replace("\u200b", ""); check("第三支切球用的不改、寫一句（2026-12-27）", "最多兩支" in tp and await item("8i").locator(".mb-chip .mb-sw.on").count() == 0, tp)
        await open_("54°"); await item("54°").locator(".mb-chip .mb-sw").click(); await open_("8i"); await item("8i").locator(".mb-chip .mb-sw").click(); await pg.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-ref']);o.c['8鐵'][0]=130;o.c['一號木桿']=[200,1,1,'full'];localStorage['mi-caddie-ref']=JSON.stringify(o)}"); await pg.reload(); await pg.wait_for_timeout(500)
        await open_("1W"); v = await pg.evaluate(NUM); check("以前設「不穩定」的 1W：範圍直接畫寬 1.8 倍（125–245）", v == [125, 200, 245], v); await item("1W").locator(".mb-row").click()
        PK = lambda t: pg.locator(".mb-pg button", has=pg.locator(f"xpath=self::*[normalize-space(.)='{t}']"))
        await pg.locator(".mb-add").click(); await pg.wait_for_timeout(150); await pg.screenshot(path=O + "pick.png"); r = await pg.evaluate("()=>{const c=document.querySelector('.mb-pc').getBoundingClientRect(),o=document.querySelector('.mb-ok').getBoundingClientRect(),b=[...document.querySelectorAll('.mb-pg button')];return {n:b.length,on:b.filter(e=>e.classList.contains('on')).length,ok:o.bottom<=innerHeight&&c.right<=innerWidth,w:Math.min(...b.map(e=>e.getBoundingClientRect().width)),h:Math.min(...b.map(e=>e.getBoundingClientRect().height)),t:b.map(e=>e.textContent)}}"); check("加桿：全部的桿都在、袋子裡的是綠的、「完成」看得到、鍵夠大", r["on"] == n0 and r["ok"] and r["w"] >= 46 and r["h"] >= 48 and all(x in r["t"] for x in ("4W", "7H", "52°", "56°", "58°", "60°", "G", "S")), r)
        for t in ("52°", "58°", "H"): await pg.locator(".mb-pg button").filter(has_text=__import__("re").compile(f"^{t}$")).click()
        hd = (await pg.locator(".mb-ph").inner_text()).replace("\u200b", ""); await pg.locator(".mb-ok").click(); await pg.wait_for_timeout(200); nm = await pg.evaluate("()=>[...document.querySelectorAll('.mb-lt b')].map(e=>e.textContent)"); check("放進 52°、58°，拿掉 H：清單馬上變、標題寫幾支", "52°" in nm and "58°" in nm and "H" not in nm and f"袋子裡 {n0 + 1} 支" in hd, (nm, hd))
        await pg.locator(".mb-add").click(); await pg.locator(".mb-pg button").filter(has_text=__import__("re").compile("^H$")).click(); await pg.locator(".mb-ok").click(); check("放回來：原本的碼數還在", (await pg.evaluate(REF, "鐵木桿"))[:3] == [160, 0, 1], await pg.evaluate(REF, "鐵木桿"))
        await pg.locator(".mb-add").click()
        for _ in range(20):
            q = pg.locator(".mb-pg button.on")
            if await q.count() <= 1: break
            await q.first.click()
        await pg.locator(".mb-pg button.on").first.click(); check("最後一支桿不能拿掉", await pg.locator(".mb-pg button.on").count() == 1); await pg.locator(".mb-ok").click()
        await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-ref'));Object.keys(o.c).forEach(n=>{o.c[n][2]=0});['一號木桿','6鐵','7鐵','8鐵','9鐵','P杆','A杆','54度'].forEach(n=>{o.c[n][2]=1});localStorage.setItem('mi-caddie-ref',JSON.stringify(o))}")
        await pg.reload(); await pg.wait_for_timeout(600)
        await open_("8i")
        check("重新載入還在：沒有 H、8 鐵 130 碼、切球用", await pg.locator(".mb-lt b:text-is('H')").count() == 0 and (await pg.evaluate(NUM))[1] == 130 and await item("8i").locator(".mb-chip .mb-sw.on").count() == 1)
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
        wd = {}
        for k in ("3W", "H", "6i", "7i"): await open_(k); wd[k] = await pg.evaluate(NUM)
        check("舊的資料：範圍大（3W、6i）畫寬、其他照一般", wd["3W"][0] <= 105 and wd["H"] == [110, 150, 175] and wd["6i"][0] <= 85 and wd["7i"] == [95, 130, 150], wd)
        await open_("9i"); await pg.locator(".mb-k.k1").focus(); await pg.keyboard.press("ArrowRight"); await pg.wait_for_timeout(100); st = (await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-ref'))"))["c"]; bad = {k: (v, st[k]) for k, v in OLD.items() if k != "9鐵" and st[k][:4] != v[:3] + ["chip" if v[3] == "chip" else "full"]}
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
