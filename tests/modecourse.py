# 球場在「這一場要做什麼？」裡選（使用者 2026-12-21：「全部都在第一個選單裡面選，外面只是顯示」，docs/2026-12/2026-12-21_打球行事曆.md）：
# 外面的球場只是顯示（點了只冒「球場在左上角選」）；選到的選項下面「① 球場」「① 去哪一座？」＋「② 哪一天？」（月曆）；
# 「換球場 ›」開設定球場，確認／取消都回到面板；面板「取消」整個還原；上場記錄預選 GPS 所在的球場，自己換過就不動。
# 用法：CAD_BASE=http://localhost:埠 python3 tests/modecourse.py [light|dark] [寬度]
import asyncio, datetime, os, sys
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
        c0 = await pg.evaluate(CRS); m0 = (await pg.inner_text(".cad-mode")).strip()
        check("在揚昇有定位：上場記錄、揚昇", m0 == "上場記錄" and "揚昇" in c0, (m0, c0))
        # 外面的球場只是顯示
        await pg.click(".cad-course"); await pg.wait_for_timeout(200)
        tip = await pg.evaluate("()=>[document.querySelector('.cad-ctip')&&document.querySelector('.cad-ctip').textContent,document.querySelector('.cad-sheet').hidden]")
        check("點球場：只冒「球場在左上角選」、不開面板", tip == ["球場在左上角選", True], tip)
        sty = await pg.evaluate("()=>{const s=getComputedStyle(document.querySelector('.cad-course'));return [s.borderTopWidth,s.backgroundColor,document.querySelector('.cad-course').textContent.includes('▾')]}")
        check("球場那一格沒有框、沒有 ▾", sty[0] == "0px" and not sty[2], sty)
        # 面板：上場記錄「① 球場」
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300)
        st = await pg.evaluate("()=>{const s=document.querySelector('.cad-sheet .md-sub:not([hidden])');return [document.querySelector('.cad-sheet .md-pick.on').dataset.k,s&&s.querySelector('.md-st').textContent,s&&!!s.querySelector('.md-crow')]}")
        check("面板：上場記錄下面「① 球場」＋換球場", st == ["live", "① 球場", True], st)
        await pg.screenshot(path=O + "live.png")
        # 上場前規劃：「① 去哪一座？」「② 哪一天？」月曆
        await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.wait_for_timeout(200)
        st = await pg.evaluate("()=>{const s=document.querySelector('.cad-sheet .md-sub:not([hidden])');return [...s.querySelectorAll('.md-st')].map(e=>e.textContent).concat([s.querySelectorAll('.rc-d').length>27,!s.querySelector('input'),s.querySelector('.rc-d.td')&&s.querySelector('.rc-d.td').dataset.d])}")
        today = datetime.date.today().isoformat()
        check("上場前規劃：① 去哪一座？② 哪一天？月曆、沒有日期輸入、今天有框", st[:2] == ["① 去哪一座？", "② 哪一天？"] and st[2] and st[3] and st[4] == today, st)
        dis = await pg.evaluate("t=>[...document.querySelectorAll('.cad-sheet .md-sub:not([hidden]) .rc-d')].filter(b=>b.disabled).every(b=>b.dataset.d<t)", today)
        check("規劃：今天以前不能選", dis)
        # 換球場 → 第一 → 確認 → 回到面板（還是上場前規劃，列上寫第一）
        await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await pg.wait_for_timeout(300)
        check("換球場 ›：開設定球場", "設定球場" in await pg.inner_text(".cad-sheet"))
        await pg.screenshot(path=O + "picker.png")
        await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(600); await pg.fill(".cpk-q", "第一"); await pg.wait_for_timeout(400)
        await pg.locator(".cpk-list .cpk-row", has_text="第一").first.click(); await pg.wait_for_timeout(500)
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400)
        st = await pg.evaluate("()=>[document.querySelector('.cad-sheet .md-pick.on')&&document.querySelector('.cad-sheet .md-pick.on').dataset.k]")
        r = await pg.evaluate(ROW)
        check("設定球場確認：回到面板、上場前規劃、列上寫第一", st == ["view"] and r and r.startswith("第一"), (st, r))
        # 選一天（下個月）→ 換球場取消 → 日期還在
        await pg.click(".cad-sheet .md-sub:not([hidden]) .rc-nv >> nth=1"); await pg.wait_for_timeout(100)
        dsel = await pg.evaluate("()=>{const b=[...document.querySelectorAll('.cad-sheet .md-sub:not([hidden]) .rc-d')].find(b=>!b.disabled&&b.dataset.d.endsWith('-15'));b.click();return b.dataset.d}"); await pg.wait_for_timeout(100)
        await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(300)
        on = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .md-sub:not([hidden]) .rc-d.on');return b&&b.dataset.d}")
        check("設定球場取消：回到面板、選的那一天還在", on == dsel and (await pg.evaluate(ROW)).startswith("第一"), (on, dsel))
        await pg.screenshot(path=O + "view.png")
        # 面板取消：整個還原（揚昇、上場記錄、行事曆沒加）
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(500)
        c1 = await pg.evaluate(CRS); m1 = (await pg.inner_text(".cad-mode")).strip(); sc = await pg.evaluate("()=>localStorage.getItem('mi-caddie-sched')")
        check("面板取消：揚昇、上場記錄、行事曆沒變", "揚昇" in c1 and m1 == "上場記錄" and not sc, (c1, m1, sc))
        # 規劃第一＋那一天 → 確認
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.wait_for_timeout(200)
        await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(600)
        await pg.fill(".cpk-q", "第一"); await pg.wait_for_timeout(400); await pg.locator(".cpk-list .cpk-row", has_text="第一").first.click(); await pg.wait_for_timeout(500); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(300)
        await pg.click(".cad-sheet .md-sub:not([hidden]) .rc-nv >> nth=1"); await pg.wait_for_timeout(100)
        await pg.evaluate("d=>document.querySelector(`.cad-sheet .md-sub:not([hidden]) .rc-d[data-d=\"${d}\"]`).click()", dsel); await pg.wait_for_timeout(100)
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(800)
        c2 = await pg.evaluate(CRS); m2 = (await pg.inner_text(".cad-mode")).split(); sc = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-sched')||'[]').map(e=>[e.c,e.d])")
        md = lambda d: f"{int(d[5:7])}/{int(d[8:])}"
        check("確認：第一、左上角「上場前規劃／M/D」、行事曆加一筆", "第一" in c2 and m2 == ["上場前規劃", md(dsel)] and sc == [["第一", dsel]], (c2, m2, sc))
        await pg.screenshot(path=O + "top.png", clip={"x": 0, "y": 0, "width": W, "height": 260})
        # 再開：規劃預選、藍點在那一天；切到上場記錄 → 列上預選 GPS 的揚昇；切回規劃 → 第一
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300)
        r0 = await pg.evaluate(ROW); dot = await pg.evaluate("d=>!!document.querySelector(`.cad-sheet .md-sub:not([hidden]) .rc-d[data-d=\"${d}\"] .rc-dot`)", dsel)
        check("再開：上場前規劃、第一、那一天有藍點", r0.startswith("第一") and dot, (r0, dot))
        await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(500)
        r1 = await pg.evaluate(ROW); check("切到上場記錄：預選 GPS 所在的揚昇", r1 and r1.startswith("揚昇"), r1)
        await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.wait_for_timeout(400)
        r2 = await pg.evaluate(ROW); check("切回上場前規劃：回到第一", r2 and r2.startswith("第一"), r2)
        # 上場記錄、自己換成第一 → 切走切回都不被 GPS 蓋掉
        await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(400)
        await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(600)
        await pg.fill(".cpk-q", "第一"); await pg.wait_for_timeout(400); await pg.locator(".cpk-list .cpk-row", has_text="第一").first.click(); await pg.wait_for_timeout(500); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(300)
        await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(400)
        r3 = await pg.evaluate(ROW); check("自己換過：上場記錄留著第一", r3 and r3.startswith("第一"), r3)
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(400)
        # 補登：「① 球場」「② 哪一天？」預選昨天、只能選今天以前；換到揚昇 → 確認＝#open=昨天|揚昇|||add
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .md-pick[data-k=add]"); await pg.wait_for_timeout(200)
        y1 = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        st = await pg.evaluate("t=>{const s=document.querySelector('.cad-sheet .md-sub:not([hidden])');return [[...s.querySelectorAll('.md-st')].map(e=>e.textContent),s.querySelector('.rc-d.on')&&s.querySelector('.rc-d.on').dataset.d,[...s.querySelectorAll('.rc-d')].filter(b=>!b.disabled).every(b=>b.dataset.d<t)]}", today)
        check("補登：① 球場 ② 哪一天？預選昨天、今天以後不能選", st[0] == ["① 球場", "② 哪一天？"] and st[1] == y1 and st[2], st)
        await pg.screenshot(path=O + "add.png")
        await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(600)
        await pg.fill(".cpk-q", "揚昇"); await pg.wait_for_timeout(400); await pg.locator(".cpk-list .cpk-row", has_text="揚昇").first.click(); await pg.wait_for_timeout(500); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(300)
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(3000)
        m3 = (await pg.inner_text(".cad-mode")).strip(); c3 = await pg.evaluate(CRS)
        check("補登確認：左上角「補登 M/D」、揚昇", m3 == "補登 " + md(y1) and "揚昇" in c3, (m3, c3))
        await pg.click(".cad-course"); await pg.wait_for_timeout(200)
        check("補登時點球場：一樣只冒小字", await pg.evaluate("()=>document.querySelector('.cad-sheet').hidden&&document.querySelector('.cad-ctip').textContent==='球場在左上角選'"))
        check("沒有 JS 錯誤", not errs, errs)
        await ctx.close(); await b.close()
    print("全部通過" if all(ok) else "有失敗")
asyncio.run(main())
