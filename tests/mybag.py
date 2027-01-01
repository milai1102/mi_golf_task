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
        check("設定的順序（2026-12-26 改版方案一）", [o.split(':')[1] for o in order] == ['我的球袋', '使用說明', '分享給球友', '回報問題', '備份', '外觀', '姿勢', '除錯模式', '關於作者', '資料來源', '版本'], order)
        NB = "()=>document.querySelector('.ab-bag .sx-v').textContent"; check("右邊寫袋子裡幾支", await pg.evaluate(NB) == "9 支", await pg.evaluate(NB))
        await pg.click(".sx-bak"); check("備份頁有「用作者的資料當範例」", await pg.locator(".ab-av .ab-avb:has-text('用作者的資料當範例')").count() == 1); await pg.click(".bksq"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=O + "about.png", full_page=True)
        await pg.click(".ab-bag"); await pg.wait_for_url("**/bag.html", timeout=8000); await pg.wait_for_timeout(600)
        check("我的球袋：進到裡面，頁籤收起來、右下角「返回」", not await pg.locator("#ptabs").is_visible() and await pg.locator(".bksq").is_visible())
        n0 = await pg.locator(".mb-tl:not(.t-putter)").count(); check(f"預設在袋子裡的桿 {n0} 支、沒有「我的紀錄」切換", n0 == 9 and await pg.locator(".mb-seg:not([hidden])").count() == 0, n0)
        await pg.screenshot(path=O + "bag0.png", full_page=True)
        NAMES = "()=>[...document.querySelectorAll('.mb-tl .mb-nmk')].map(e=>e.textContent)"; item = lambda ab: pg.locator(".mb-tl", has=pg.locator(f"xpath=.//span[@class='mb-nmk'][normalize-space(.)='{ab}']")); ED = pg.locator(".mb-ed")
        async def shut():
            if await pg.locator(".mb-pk").count(): await pg.locator(".mb-ok").click(); await pg.wait_for_timeout(60)
        async def open_(ab):
            await shut(); await item(ab).click(); await pg.wait_for_timeout(100)
        # 一列一支桿、點了在正下面展開、一次只開一支
        check("一支桿一格、一排四格、只有桿名和碼數、碼數比桿名大；木桿｜鐵桿｜挖起桿和推桿三組各自換行", await pg.evaluate("()=>{const G=[...document.querySelectorAll('.mb-g4')],k=g=>new Set([...g.children].map(e=>e.className.replace(/.*t-/,''))),z=e=>parseFloat(getComputedStyle(e).fontSize),t=[...document.querySelectorAll('.mb-tl')];return G.length===3&&[...k(G[0])].every(x=>x==='wood'||x==='hybrid')&&[...k(G[1])].join()==='iron'&&[...k(G[2])].every(x=>x==='wedge'||x==='putter')&&t.at(-1).innerText.trim()==='推桿'&&t.slice(0,-1).every(e=>/^\\d+$/.test(e.querySelector('b').textContent)&&z(e.querySelector('b'))>=1.15*z(e.querySelector('.mb-nmk')))&&G.every(g=>new Set([...g.children].slice(0,4).map(e=>e.offsetTop)).size===1)}"))
        await open_("H"); await open_("7i")
        check("點一列：從下面滑上來一張、是那一支、蓋住「返回」", await ED.count() == 1 and await pg.inner_text(".mb-eh b") == "7i" and await pg.evaluate("()=>{const r=document.querySelector('.bksq').getBoundingClientRect();return !!document.elementFromPoint(r.x+r.width/2,r.y+r.height/2).closest('.mb-pk')}"))
        await pg.screenshot(path=O + "bag_open.png"); check("沒有「穩定度」「在袋子裡」「範圍大」", await pg.evaluate("()=>!/穩定|在袋子裡|範圍大|分類/.test(document.querySelector('.mb-wrap').innerText)"))
        await pg.locator(".mb-ok").click(); await pg.evaluate("()=>document.querySelector('.bksq').click()"); await pg.wait_for_timeout(200); check("「完成」收起來；連點第二下不會變成返回", await ED.count() == 0 and "bag.html" in pg.url)
        await open_("1W"); a1 = await ED.locator(".mb-chip").count(); await open_("6i"); a2 = await ED.locator(".mb-chip").count(); await open_("P"); check("「切球用」只在挖起桿和 7 到 9 號鐵出現", (a1, a2, await ED.locator(".mb-chip").count()) == (0, 0, 1)); await shut()
        # 拉桿：偏短、平常、偏遠
        NUM = "()=>[...document.querySelectorAll('.mb-nm b')].map(e=>parseInt(e.textContent))"; REF = "n=>{const o=JSON.parse(localStorage.getItem('mi-caddie-ref')||'{}');return o.c&&o.c[n]||null}"
        async def drag(k, dx, dy=0):
            q = await pg.locator(f".mb-k.k{k}").bounding_box(); x, y = q["x"] + q["width"] / 2, q["y"] + 30; await pg.mouse.move(x, y); await pg.mouse.down()
            for i in range(1, 9): await pg.mouse.move(x + dx * i / 8, y + dy * i / 8)
            await pg.mouse.up(); await pg.wait_for_timeout(350)
        await open_("1W"); v0 = await pg.evaluate(NUM); check("1W 沒拉過：平常 200、一般球友的範圍 160–225", v0 == [160, 200, 225], v0); tk = await pg.evaluate("()=>{const X=e=>{const r=e.getBoundingClientRect();return r.x+r.width/2},t=[...document.querySelectorAll('.mb-tk i')].map(X);return [...document.querySelectorAll('.mb-k')].map(e=>Math.min(...t.map(x=>Math.abs(x-X(e)))))}"); await shut(); await open_("7i"); tk2 = await pg.evaluate("()=>{const X=e=>{const r=e.getBoundingClientRect();return r.x+r.width/2},t=[...document.querySelectorAll('.mb-tk i')].map(X);return [...document.querySelectorAll('.mb-k')].map(e=>Math.min(...t.map(x=>Math.abs(x-X(e)))))}"); check("7i 的三個把手都停在刻度線上（小刻度一格 5 碼）", max(tk2) < 2, (tk, tk2)); await open_("1W")
        await drag(1, -30); v1 = await pg.evaluate(NUM); r1 = await pg.evaluate(REF, "一號木桿"); check("兩邊沒拉過：拉平常三個一起走，存碼數、不存範圍", v1[1] < 200 and v1[0] < 160 and v1[2] < 225 and r1[0] == v1[1] and len(r1) == 4, (v1, r1))
        await drag(0, -40); v2 = await pg.evaluate(NUM); r2 = await pg.evaluate(REF, "一號木桿"); check("拉偏短：只有它動、存第五格", v2[0] < v1[0] and v2[1:] == v1[1:] and r2[4] == [v2[0], v2[2]], (v2, r2))
        X = "()=>[...document.querySelectorAll('.mb-k')].map(e=>Math.round(e.getBoundingClientRect().x))"; await drag(1, 40); v3 = await pg.evaluate(NUM); dd = v3[1] - v2[1]; check("自己拉過之後：拉平常，三個照樣一起走、差距不變（使用者 2027-01-01）", dd > 0 and v3 == [v2[0] + dd, v2[1] + dd, v2[2] + dd], (v2, v3))
        r = await pg.locator(".mb-k.k1").bounding_box(); x, y = r["x"] + r["width"] / 2, r["y"] + 30; await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x - 45, y, steps=9); await pg.wait_for_timeout(200); a = [await pg.evaluate(NUM), await pg.evaluate(X)]; await pg.mouse.up(); await pg.wait_for_timeout(450); z = [await pg.evaluate(NUM), await pg.evaluate(X)]; check("放手停在哪裡就是哪裡，把手不會自己滑走", a == z, (a, z))
        await pg.mouse.move(x - 45, y); await pg.mouse.down(); await pg.mouse.move(x - 38, y, steps=3); await pg.mouse.up(); check("手抖不到 10 點不算拉", await pg.evaluate(NUM) == z[0])
        PM = pg.locator(".mb-pm2 button"); v3 = z[0]; await PM.nth(1).click(); p1 = await pg.evaluate(NUM); await PM.nth(0).click(); p2 = await pg.evaluate(NUM); await pg.locator(".mb-nm button").nth(2).click(); await PM.nth(1).click(); p3 = await pg.evaluate(NUM); await PM.nth(0).click(); check("「＋ 5」「− 5」：平常三個一起；點上面的「偏遠」就只調偏遠", p1 == [q + 5 for q in v3] and p2 == v3 and p3 == [v3[0], v3[1], v3[2] + 5], (v3, p1, p2, p3))
        r = await PM.nth(1).bounding_box(); await pg.locator(".mb-nm button").nth(1).click(); await pg.mouse.move(r["x"] + 20, r["y"] + 20); await pg.mouse.down(); await pg.wait_for_timeout(1100); await pg.mouse.up(); p4 = await pg.evaluate(NUM); check("按住一直走、放開就停、不多算一下", p4[1] >= v3[1] + 15, (v3, p4)); await pg.wait_for_timeout(300); check("放開之後不再動", await pg.evaluate(NUM) == p4)
        await drag(2, -300); v4 = await pg.evaluate(NUM); check("偏遠拉過頭：最少比平常多 5 碼", v4[2] == v4[1] + 5, v4); await drag(0, -600); await drag(0, -600); v5 = await pg.evaluate(NUM); check("偏短最多到平常的六成（打壞的不算）", v5[0] >= v5[1] * 0.58, v5)
        ov = await pg.evaluate("()=>{const r=[...document.querySelectorAll('.mb-nm button')].map(e=>e.getBoundingClientRect()),w=document.querySelector('.mb-ed').getBoundingClientRect();return [r[0].right<=r[1].left+1&&r[1].right<=r[2].left+1,r[0].left>=w.left-1&&r[2].right<=w.right+1,document.documentElement.scrollWidth<=innerWidth]}"); check("三個數字不重疊、不超出", all(ov), ov)
        q0 = await pg.locator(".mb-k.k1").bounding_box(); q2 = await pg.locator(".mb-k.k2").bounding_box(); check("平常在線上面、偏遠在線下面，靠很近也按得到", q0["y"] + 52 <= q2["y"] + 14, (q0, q2)); await pg.screenshot(path=O + "bag_near.png")
        await pg.locator(".mb-k.k1").focus(); await pg.keyboard.press("ArrowRight"); v6 = await pg.evaluate(NUM); check("鍵盤左右鍵一次 5 碼", v6[1] == v5[1] + 5, (v5, v6))
        # 切球用、加桿
        await open_("8i"); await ED.locator(".mb-chip .mb-sw").click(); await pg.wait_for_timeout(150); cs = await pg.evaluate("()=>MYBAG.chips(MYBAG.read({}).c)"); check("第三支切球用的照樣開得了（使用者 2027-01-01：不限幾支）", await ED.locator(".mb-chip .mb-sw.on").count() == 1 and len(cs) == 3 and "8鐵" in cs, cs); await shut(); fl = await pg.evaluate("()=>[...document.querySelectorAll('.mb-tl')].filter(e=>e.querySelector('.mb-flg')).map(e=>e.dataset.n)"); check("切球用的右上角有綠色小旗子，其他沒有", sorted(fl) == sorted(cs), (fl, cs))
        await open_("54°"); await ED.locator(".mb-chip .mb-sw").click(); await pg.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-ref']);o.c['8鐵'][0]=130;o.c['一號木桿']=[200,1,1,'full'];localStorage['mi-caddie-ref']=JSON.stringify(o)}"); await pg.reload(); await pg.wait_for_timeout(500)
        await open_("1W"); v = await pg.evaluate(NUM); check("以前設「不穩定」的 1W：範圍直接畫寬 1.8 倍（125–245）", v == [125, 200, 245], v); await shut()
        PK = lambda t: pg.locator(".mb-pg button", has=pg.locator(f"xpath=self::*[normalize-space(.)='{t}']"))
        await pg.locator(".mb-add").click(); await pg.wait_for_timeout(150); await pg.screenshot(path=O + "pick.png"); r = await pg.evaluate("()=>{const c=document.querySelector('.mb-pc').getBoundingClientRect(),o=document.querySelector('.mb-ok').getBoundingClientRect(),b=[...document.querySelectorAll('.mb-pg button')];return {n:b.length,on:b.filter(e=>e.classList.contains('on')).length,ok:o.bottom<=innerHeight&&c.right<=innerWidth,w:Math.min(...b.map(e=>e.getBoundingClientRect().width)),h:Math.min(...b.map(e=>e.getBoundingClientRect().height)),t:b.map(e=>e.textContent)}}"); check("加桿：全部的桿都在、袋子裡的是綠的、「完成」看得到、鍵夠大", r["on"] == n0 and r["ok"] and r["w"] >= 46 and r["h"] >= 48 and all(x in r["t"] for x in ("5W", "6H", "52°", "56°", "58°", "60°", "G", "S")), r)
        for t in ("52°", "58°", "H"): await pg.locator(".mb-pg button").filter(has_text=__import__("re").compile(f"^{t}$")).click()
        hd = (await pg.locator(".mb-ph").inner_text()).replace("\u200b", ""); await pg.locator(".mb-ok").click(); await pg.wait_for_timeout(200); nm = await pg.evaluate("()=>[...document.querySelectorAll('.mb-tl .mb-nmk')].map(e=>e.textContent)"); check("放進 52°、58°，拿掉 H：清單馬上變、標題寫幾支", "52°" in nm and "58°" in nm and "H" not in nm and f"袋子裡 {n0 + 1} 支" in hd, (nm, hd))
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
        check("重新載入還在：沒有 H、8 鐵 130 碼、切球用", await item("H").count() == 0 and (await pg.evaluate(NUM))[1] == 130 and await ED.locator(".mb-chip .mb-sw.on").count() == 1)
        await shut()
        # 廠牌型號、返回（使用者 2027-01-01）
        MM = "()=>JSON.parse(localStorage.getItem('mi-caddie-ref')).m||{}"; SAME = lambda t: ED.locator(".mb-mg button", has_text=__import__("re").compile(f"^{t}$"))
        check("格子上不寫型號（點開才看）", await pg.evaluate("()=>[...document.querySelectorAll('.mb-tl')].every(e=>e.innerText.replace(/\\s/g,'').length<=8)"))
        await open_("7i"); check("只調碼數的人看不到型號的鍵", not await ED.locator(".mb-mt").is_visible()); await ED.locator(".mb-in").click(); check("點進格子：常見的廠牌按一下帶進去", await ED.locator(".mb-mg.txt button").count() == 6)
        await SAME("Callaway").click(); await pg.keyboard.type("AI200"); await pg.wait_for_timeout(80); check("廠牌＋自己打的", await pg.evaluate(MM) == {"7鐵": "Callaway AI200"}, await pg.evaluate(MM)); await pg.screenshot(path=O + "model.png")
        for t in ("6i", "8i", "9i", "P"): await SAME(t).click()
        m = await pg.evaluate(MM); check("同型號：按一下就一起寫，一套的才列（A 也在、54° 不在）", set(m) == {"6鐵", "7鐵", "8鐵", "9鐵", "P杆"} and len(set(m.values())) == 1 and await SAME("A").count() == 1 and await SAME("54°").count() == 0, m)
        await SAME("P").click(); check("再按一下：還原成沒寫", "P杆" not in await pg.evaluate(MM)); await SAME("P").click()
        await ED.locator(".mb-in").fill(""); m = await pg.evaluate(MM); await ED.locator(".mb-in").fill("Mizuno Pro 245"); m2 = await pg.evaluate(MM); check("整個刪掉重打：其他幾支不會被清掉，打好一起變", "7鐵" not in m and m.get("8鐵") == "Callaway AI200" and len(m2) == 5 and set(m2.values()) == {"Mizuno Pro 245"}, (m, m2)); await shut()
        await pg.locator(".mb-tl.t-putter").click(); check("推桿只有型號：沒有弧線、沒有切球用", await ED.locator(".mb-rl,.mb-chip").count() == 0 and await pg.inner_text(".mb-eh b") == "推桿"); await ED.locator(".mb-in").fill("Odyssey"); await shut(); m = await pg.evaluate(MM); check("推桿的型號存得進去", m.get("推桿") == "Odyssey", m)
        await open_("54°"); await ED.locator(".mb-in").click(); await SAME("Mizuno Pro 245").click(); await ED.locator(".mb-in").fill("<b>Vokey</b> SM10 " + "W" * 30); await shut(); m = await pg.evaluate(MM); await open_("54°"); check("最多 30 個字、標籤照字面寫、不撐破畫面", len(m["54度"]) <= 30 and (await ED.locator(".mb-in").input_value()).startswith("<b>Vokey") and await pg.evaluate("()=>document.documentElement.scrollWidth<=innerWidth"), m["54度"]); await shut()
        await open_("7i"); await pg.locator(".mb-k.k1").focus(); await pg.keyboard.press("ArrowRight"); await pg.keyboard.press("ArrowLeft"); await shut(); await pg.reload(); await pg.wait_for_timeout(500); check("改碼數、重新載入：型號還在", (await pg.evaluate(MM)).get("7鐵") == "Mizuno Pro 245")
        # 清單裡沒有的：每一種標題右邊「＋ 其他號碼」自己打；桿弟選球桿的那一張照球袋（使用者 2027-01-01）
        keep = await pg.evaluate("()=>localStorage.getItem('mi-caddie-ref')"); MK = "a=>{const n=MYBAG.make(a[0],a[1]);return n?[n,MYBAG.nm(n),MYBAG.typeOf(n)]:''}"
        for a, w in ((("wedge", "57"), ["57度", "57°", "wedge"]), (("wedge", "５７度"), ["57度", "57°", "wedge"]), (("wedge", "PW"), ["P杆", "P", "wedge"]), (("wedge", "d"), ["D杆", "D", "wedge"]), (("wedge", "5"), ""), (("iron", "2"), ["2鐵", "2i", "iron"]), (("iron", "18"), ["18度鐵", "18°", "iron"]), (("iron", "0"), ""), (("wood", "3"), ["三號木杆", "3W", "wood"]), (("wood", "4"), ["四號木桿", "4W", "wood"]), (("wood", "13w"), ["13號木桿", "13W", "wood"]), (("wood", "10.5"), ["10.5度木桿", "10.5°", "wood"]), (("wood", "3HL"), ["3HL木桿", "3HL", "wood"]), (("hybrid", "7"), ["7號鐵木桿", "7H", "hybrid"]), (("hybrid", "22"), ["22度鐵木桿", "22°", "hybrid"]), (("wedge", "wood"), ""), (("wedge", ""), "")):
            r = await pg.evaluate(MK, list(a)); check(f"打 {a[1]!r}（{a[0]}）→ {w and w[1]}", r == w, r)
        ds = await pg.evaluate("()=>[['1鐵','2鐵','3鐵','4鐵'],['44度','46度','48度','49度','50度','57度','62度','64度'],['一號木桿','二號木桿','三號木杆','四號木桿','11號木桿']].map(a=>a.map(n=>MYBAG.spec(n)[2]))"); check("沒有的桿預設碼數照號碼排、不顛倒", all(all(x >= y for x, y in zip(a, a[1:])) and 30 <= a[-1] and a[0] <= 230 for a in ds), ds)
        await pg.locator(".mb-add").click(); OT = pg.locator(".mb-oth"); nk = await pg.locator(".mb-pg button").count(); check("四種標題右邊都有「＋ 其他號碼（度數）」", await OT.count() == 4)
        for k, t, ab in ((3, "57", "57°"), (2, "2", "2i"), (1, "22", "22°"), (0, "4", "4W")):
            await OT.nth(k).click(); okb = pg.locator(".mb-ob .mb-ok"); z0 = await okb.is_disabled(); await pg.keyboard.type(t); pv = await pg.inner_text(".mb-pv .mb-nmk"); await pg.wait_for_timeout(50)
            if t == "57": await pg.screenshot(path=O + "other.png"); bx = await pg.evaluate("()=>[...document.querySelectorAll('.mb-ot,.mb-ot button,.mb-ot input,.mb-pv')].every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<innerHeight*.55})"); check("打號碼的卡片在上半、不超出（鍵盤在下面）", bx)
            await okb.click(); check(f"打 {t}：空的不能加、桿頭上就是 {ab}、加了是綠的", z0 and pv == ab and await pg.locator(".mb-pg button.on").filter(has_text=ab).count() == 1, (z0, pv))
        await OT.nth(3).click(); await pg.keyboard.type("57"); await pg.locator(".mb-ob .mb-ok").click(); check("再打一次同一支：不會變兩支", await pg.locator(".mb-pg button").count() == nk + 4); await pg.screenshot(path=O + "pick2.png")
        await OT.nth(3).click(); await pg.locator(".mb-abc").click(); md = await pg.locator(".mb-ot .mb-in").evaluate("e=>[e.inputMode,document.activeElement===e]"); await pg.locator(".mb-ob button").first.click(); check("「改打字母」換成一般鍵盤；「取消」不加", md == ["text", True] and await pg.locator(".mb-pg button").count() == nk + 4, md)
        await pg.locator(".mb-pg button").filter(has_text="22°").click(); await pg.locator(".mb-pc>.mb-ok").click(); await pg.reload(); await pg.wait_for_timeout(500); nm = await pg.evaluate(NAMES); check("重新載入還在，拿掉的 22° 不在", all(x in nm for x in ("57°", "2i", "4W")) and "22°" not in nm, nm)
        await pg.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-ref']);o.c['<img src=x onerror=1>度']=[60,0,1,'chip'];localStorage['mi-caddie-ref']=JSON.stringify(o)}"); await pg.reload(); await pg.wait_for_timeout(400); check("看不懂的桿名不算、不壞頁", await pg.evaluate(NAMES) == nm)
        await pg.evaluate("k=>localStorage.setItem('mi-caddie-ref',k)", keep); await pg.reload(); await pg.wait_for_timeout(400)
        # 支數多：只有格子在動，球袋口、加桿、返回不動；返回後面按不到桿子；滑到底最後一格整格看得到
        R1 = "()=>['.mb-dock','.mb-add','.bksq'].map(q=>Math.round(document.querySelector(q).getBoundingClientRect().top))"; keep = await pg.evaluate("()=>localStorage.getItem('mi-caddie-ref')"); await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-ref'));REPORT.bag.cat.slice(0,20).forEach(z=>{o.c[z[0]]=o.c[z[0]]||[z[2],0,1,z[4]];o.c[z[0]][2]=1});localStorage.setItem('mi-caddie-ref',JSON.stringify(o))}"); await pg.reload(); await pg.wait_for_timeout(500)
        t0 = await pg.evaluate(R1); bad = []
        for y in range(0, 900, 45):
            await pg.evaluate("y=>scrollTo(0,y)", y); z = await pg.evaluate("()=>{const k=document.querySelector('.bksq').getBoundingClientRect(),d=document.querySelector('.mb-dock').getBoundingClientRect();return [[k.left+4,k.top+4],[k.right-4,k.top+4],[k.left+k.width/2,d.top+6]].filter(p=>{const e=document.elementFromPoint(...p);return e&&e.closest('.mb-tl')}).length}")
            if z: bad.append((y, z))
        await pg.evaluate("()=>scrollTo(0,99999)"); t1 = await pg.evaluate(R1); e = await pg.evaluate("()=>[...document.querySelectorAll('.mb-tl')].pop().getBoundingClientRect().bottom<=document.querySelector('.mb-dock').getBoundingClientRect().top+1"); check("20 支：滑的時候球袋和按鍵不動、按不到後面的桿子、最後一格整格看得到", t0 == t1 and not bad and e, (t0, t1, bad, e)); await pg.screenshot(path=O + "bag_20.png"); await pg.evaluate("v=>localStorage.setItem('mi-caddie-ref',v)", keep); await pg.reload(); await pg.wait_for_timeout(500)
        ov = await pg.evaluate("()=>[...document.querySelectorAll('.mb-tl')].filter(e=>{const r=document.createRange();r.selectNodeContents(e.querySelector('b'));const a=r.getBoundingClientRect(),b=e.getBoundingClientRect();return a.width>b.width-8}).length"); check("碼數不碰到格子的邊", ov == 0, ov); await pg.screenshot(path=O + "bag_model.png")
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
