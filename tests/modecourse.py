# 選球場（2026-12-23 四顆大鍵，docs/2026-12/2026-12-23_桿弟四顆大鍵與今天的卡片.md；原本在「這一場要做什麼？」裡選）：第一列只是顯示，球場從四顆大鍵選。
# 上場記錄：在球場直接進地圖不問；「換球場」→ 你在這裡／其他球場，選好直接進地圖，之後照自己選的、不被 GPS 蓋掉。
# 規劃球場：選球場 → 面板「① 去哪一座？」（換球場 ›）「② 加進行事曆？」（月曆）→ 確認；選球場按返回＝回到面板、取消＝整個還原。補登成績：「① 球場」「② 哪一天？」→ 確認。
# 用法：CAD_BASE=http://localhost:埠 python3 tests/modecourse.py [light|dark] [寬度]
import asyncio, datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
from playwright.async_api import async_playwright
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"
OUTD = "/tmp/golf_tests"; os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/modecourse_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
YS = (24.88266, 121.15565)   # 揚昇（REPORT.cm 的中心）
CRS = "()=>document.querySelector('.cad-course').textContent"
ROW = "()=>{const r=document.querySelector('.cad-sheet .md-sub:not([hidden]) .md-crow');return r?r.querySelector('.md-cn').textContent:null}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=1, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": YS[0], "longitude": YS[1], "accuracy": 8})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(BASE + "caddie.html"); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}")
        await pg.goto(BASE + "caddie.html#course=第一"); await pg.reload(); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(4000)
        c0 = await pg.evaluate(CRS); m0 = (await cadlib.mode(pg)).strip()
        check("從球場頁進來看第一的規劃：人在揚昇也不會自己切成上場", m0.startswith("規劃") and "第一" in c0, (m0, c0))
        one = await pg.evaluate("()=>[document.querySelectorAll('.cad-top .cad-mode').length,document.querySelector('.cad-course b').textContent]"); check("第一列一顆模式鍵、球場名「第一」", one == [1, "第一"], one)
        closed = "()=>document.querySelector('.cad-sheet').hidden"; home = "()=>!!document.querySelector('.cad-home')"; md = lambda d: f"{int(d[5:7])}/{int(d[8:])}"; today = datetime.date.today().isoformat()
        sub = ".cad-sheet .md-sub"; sched = "()=>JSON.parse(localStorage.getItem('mi-caddie-sched')||'[]').map(e=>[e.c,e.d])"
        # 四顆大鍵 → 上場記錄：在球場直接進地圖
        await pg.click("body>.bksq"); await pg.wait_for_timeout(300); check("左上角：四顆大鍵、沒有面板", await pg.evaluate(home) and await pg.evaluate(closed)); await pg.screenshot(path=O + "home.png")
        await pg.click(".cad-home .ch-live"); await pg.wait_for_timeout(500); check("上場記錄：在揚昇直接進地圖、不問", not await pg.evaluate(home) and await pg.evaluate(closed) and "揚昇" in await pg.evaluate(CRS) and (await cadlib.mode(pg)) == "上場記錄")
        await pg.click(".cad-here"); await pg.wait_for_timeout(200); check("上場記錄地圖左上角是定位燈，點它不開面板、不離開地圖", await pg.evaluate("()=>document.querySelector('.cad-here').dataset.m") == "live" and await pg.evaluate(closed) and not await pg.evaluate(home))
        # 規劃球場：沒有可以列的 → 直接是選球場 → 第一 → 「① 去哪一座？」「② 加進行事曆？」
        await pg.click("body>.bksq"); await pg.wait_for_timeout(300); await pg.click(".cad-home .ch-view"); await pg.wait_for_timeout(300)
        check("規劃球場：沒有可以列的，直接是選球場", "選球場" in await pg.inner_text(".cad-sheet") and await pg.locator(".cad-sheet .cpk").count() == 1); await pg.screenshot(path=O + "picker.png")
        await cadlib.pick(pg, "第一"); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(100)
        st = await pg.evaluate("()=>{const s=document.querySelector('.cad-sheet .md-sub');return [...s.querySelectorAll('.md-st')].map(e=>e.textContent).concat([s.querySelectorAll('.rc-d').length>27,!s.querySelector('input'),s.querySelector('.rc-d.td')&&s.querySelector('.rc-d.td').dataset.d,document.querySelector('.cad-sheet .hd b').textContent])}")
        check("規劃球場面板：① 去哪一座？② 加進行事曆？月曆、沒有日期輸入、今天有框", st[:2] == ["① 去哪一座？", "② 加進行事曆？"] and st[2] and st[3] and st[4] == today and st[5] == "規劃球場", st)
        r = await pg.evaluate(ROW); check("列上寫第一", r and r.startswith("第一"), r)
        check("規劃：今天以前不能選", await pg.evaluate("t=>[...document.querySelectorAll('.cad-sheet .md-sub .rc-d')].filter(b=>b.disabled).every(b=>b.dataset.d<t)", today))
        # 選一天（下個月）→ 換球場 › 按返回 → 日期還在
        await pg.click(sub + " .rc-nv >> nth=1"); await pg.wait_for_timeout(100)
        dsel = await pg.evaluate("()=>{const b=[...document.querySelectorAll('.cad-sheet .md-sub .rc-d')].find(b=>!b.disabled&&b.dataset.d.endsWith('-15'));b.click();return b.dataset.d}"); await pg.wait_for_timeout(100)
        await pg.click(sub + " .md-crow"); await pg.wait_for_timeout(300); check("換球場 ›：直接開選球場", await pg.locator(".cad-sheet .cpk").count() == 1); await pg.click(".cad-sheet .bksq"); await pg.wait_for_timeout(300)
        on = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .rs-pick .rs-dd.on');return b&&b.dataset.d}")
        check("選球場按返回：回到面板、選的那一天還在", on == dsel and (await pg.evaluate(ROW)).startswith("第一"), (on, dsel)); await pg.screenshot(path=O + "view.png")
        # 取消：整個還原（揚昇、上場記錄、行事曆沒加），回到四顆大鍵
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(500)
        c1 = await pg.evaluate(CRS); m1 = await cadlib.mode(pg); sc = await pg.evaluate("()=>localStorage.getItem('mi-caddie-sched')")
        check("取消：回到四顆大鍵，還是揚昇、上場記錄，行事曆沒變", await pg.evaluate(home) and "揚昇" in c1 and m1 == "上場記錄" and not sc, (c1, m1, sc))
        # 規劃第一＋那一天 → 確認
        await cadlib.plan(pg, "第一", ok=False); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(100); await pg.click(sub + " .rc-nv >> nth=1"); await pg.wait_for_timeout(100)
        await pg.evaluate("d=>document.querySelector(`.cad-sheet .md-sub .rc-d[data-d=\"${d}\"]`).click()", dsel); await pg.wait_for_timeout(100); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(800)
        c2 = await pg.evaluate(CRS); m2 = (await cadlib.mode(pg)).split(); sc = await pg.evaluate(sched)
        check("確認：第一、「規劃 M/D」、行事曆加一筆、在地圖", "第一" in c2 and m2 == ["規劃", md(dsel)] and sc == [["第一", dsel]] and not await pg.evaluate(home), (c2, m2, sc))
        await pg.screenshot(path=O + "top.png", clip={"x": 0, "y": 0, "width": W, "height": 260})
        # 地圖左上角的日期：直接開同一個面板，預選那一天、藍點在那一天；換到揚昇再取消＝還是第一
        await pg.click(".cad-here"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(100); r0 = await pg.evaluate(ROW); dot = await pg.evaluate("d=>!!document.querySelector(`.cad-sheet .md-sub .rc-d[data-d=\"${d}\"] .rc-dot`)", dsel)
        check("點日期：規劃球場面板、第一、那一天有藍點", r0.startswith("第一") and dot, (r0, dot))
        await pg.click(sub + " .md-crow"); await cadlib.pick(pg, "揚昇"); r = await pg.evaluate(ROW); await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(400)
        check("面板裡換到揚昇再取消：還是第一、規劃、在地圖", r.startswith("揚昇") and "第一" in await pg.evaluate(CRS) and (await cadlib.mode(pg)).split() == ["規劃", md(dsel)] and not await pg.evaluate(home) and await pg.evaluate(closed), r)
        # 規劃過、排了的在清單最上面，點了直接進去
        await pg.click("body>.bksq"); await pg.wait_for_timeout(300); await pg.click(".cad-home .ch-view"); await pg.wait_for_timeout(300); L = [t.split("\n") for t in await pg.locator(".cad-sheet .lv-ls .md-crow").all_inner_texts()]
        check("規劃哪一座？：排好的第一（預計日期）、＋ 新增一場", L[0][:2] == ["第一", "預計 " + md(dsel)] and L[-1][0] == "＋ 新增一場" and len(L) == 2, L); await pg.locator(".cad-sheet .lv-ls .md-crow").first.click(); await pg.wait_for_timeout(500)
        check("點排好的那一場：直接進規劃", not await pg.evaluate(home) and await pg.evaluate(closed) and "第一" in await pg.evaluate(CRS) and (await cadlib.mode(pg)).split() == ["規劃", md(dsel)])
        # 上場記錄：回到今天的揚昇；換球場 → 你在這裡／其他球場 → 第一（直接進地圖）；切走再回來留著第一，不被 GPS 蓋掉
        await cadlib.go_mode(pg, "live"); check("上場記錄：回到今天那一場（揚昇），不是規劃的第一", "揚昇" in await pg.evaluate(CRS) and (await cadlib.mode(pg)) == "上場記錄", await pg.evaluate(CRS))
        await pg.click("body>.bksq"); await pg.wait_for_timeout(300); await pg.click(".cad-home .ch-tr .ch-no"); await pg.wait_for_timeout(500); L = [t.split("\n") for t in await pg.locator(".cad-sheet .lv-ls .md-crow").all_inner_texts()]
        check("換球場：不列現在這一座，列最近的一座（公里）、最後是選球場", len(L) == 2 and L[0][0] != "揚昇" and "公里" in L[0][1] and L[-1][0] == "選球場", L); await pg.screenshot(path=O + "change.png")
        await pg.click(".cad-sheet .lv-oth"); await cadlib.pick(pg, "第一"); check("自己選第一：直接進地圖、上場記錄、沒有確認", "第一" in await pg.evaluate(CRS) and (await cadlib.mode(pg)) == "上場記錄" and await pg.evaluate(closed) and not await pg.evaluate(home))
        await cadlib.go_mode(pg, "view"); await cadlib.go_mode(pg, "live"); r3 = await pg.evaluate(CRS); check("自己換過：切走再按上場記錄還是第一", "第一" in r3 and (await cadlib.mode(pg)) == "上場記錄", r3)
        # 補登：「① 球場」「② 哪一天？」預選昨天、只能選今天以前；換到揚昇 → 確認＝#open=昨天|揚昇|||add
        await pg.click("body>.bksq"); await pg.wait_for_timeout(300); await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(200)
        y1 = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        st = await pg.evaluate("t=>{const s=document.querySelector('.cad-sheet .md-sub');return [[...s.querySelectorAll('.md-st')].map(e=>e.textContent),s.querySelector('.rc-d.on')&&s.querySelector('.rc-d.on').dataset.d,[...s.querySelectorAll('.rc-d')].filter(b=>!b.disabled).every(b=>b.dataset.d<t)]}", today)
        check("補登（第一，好幾座 18 洞）：只有 ① 球場 ② 哪一天？預選昨天、今天以後不能選", st[0] == ["① 球場", "② 哪一天？"] and st[1] == y1 and st[2], st); await pg.screenshot(path=O + "add.png")
        await pg.click(sub + " .md-crow"); await cadlib.pick(pg, "揚昇"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(3000)
        m3 = await cadlib.mode(pg); c3 = await pg.evaluate(CRS); check("補登確認：「補登 M/D」、揚昇", m3 == "補登 " + md(y1) and "揚昇" in c3, (m3, c3))
        await pg.click("body>.bksq"); await pg.wait_for_timeout(300); check("補登時點模式鍵：也是四顆大鍵", await pg.evaluate(home) and await pg.evaluate(closed))
        await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(200); check("再按補登成績：預選剛剛補的那一天、揚昇", await pg.evaluate("()=>(document.querySelector('.cad-sheet .rc-d.on')||{dataset:{}}).dataset.d") == y1 and (await pg.evaluate(ROW)).startswith("揚昇")); await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(200)
        check("沒有 JS 錯誤", not errs, errs)
        await ctx.close(); await b.close()
    print("全部通過" if all(ok) else "有失敗")
asyncio.run(main())
