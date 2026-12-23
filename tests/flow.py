# 場次頁和桿弟最上面的整理（使用者 2026-12-19）：
# (a) 場次頁「桿弟 ›」在「成績單｜回顧｜明細｜開球」那排最右邊（和分段切換同一排、同高）；手機沒有標題列、卡片沒有「‹」，預設成績單；電腦右欄保留日期球場、沒有成績單。
# (b) 補登在桿弟的四顆大鍵「補登成績」（2026-12-23；場次列表沒有補記鍵）：① 球場 ② 哪一天？ → 桿弟是那一天、楊梅、空白一場，沒有細排；看作者資料時沒有「補登成績」。
# (c) 桿弟：第一次打開是四顆大鍵；規劃球場直接開選球場，沒有球桿距離、日期、補記；第一列球場只是顯示。(e) 過去比賽：清單點一列就打開，沒有確認。
# 用法：FLOW_URL=http://127.0.0.1:埠/reports/ python3 tests/flow.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/flow_*
import asyncio, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("FLOW_URL", os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/")
OUTD = os.environ.get("FLOW_OUT", "/tmp/golf_tests"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/flow_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
ago = lambda n: (datetime.date.today() - datetime.timedelta(days=n)).isoformat()
RAW = json.load(open(R0 + 'data/raw/caddie/2026-12-01_楊梅.json', encoding='utf-8'))
def to_phone(r):
    """data/raw/caddie 的一場 → 桿弟在手機上存的格式（和 tests/reopen.py 一樣）"""
    D = json.loads(re.search(r"const REPORT = (\{.*?\});\n", open(R0 + "reports/index.html", encoding="utf-8").read(), re.S).group(1))["cc"]
    C = next(c for c in D["courses"] if c["short"] == r["course_short"]); holes = {}
    for ck, v in r["holes"].items():
        cid, h = ck.split("_"); li = next(i for i, L in enumerate(C["layouts"]) if L["cid"] == cid); s = []
        for x in v["shots"]:
            o = {"c": x["club"], "t": x["t"], "p": [0, 0]}
            q = x.get("drag") or ([x["lat"], x["lon"]] if x.get("lat") is not None else None)
            if q: o["f"] = [q[0], q[1], 5, 1]
            s.append(o)
        holes[f"{r['course_short']}|{li}|{h}"] = {"on": v["on"], "putts": v["putts"], "s": s}
    return {"day": r["date"], "holes": holes}
async def ctx_pg(b, w=None):
    ctx = await b.new_context(viewport={"width": w or W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); return ctx, pg, errs
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs_all = []
        d5 = ago(5); r = json.loads(json.dumps(RAW)); r['date'] = d5
        ctx, pg, errs = await ctx_pg(b)
        await pg.goto(BASE + "index.html"); await pg.evaluate("([d,days])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d5, to_phone(r)]); await pg.reload()
        await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(400)
        check("(b) 場次列表沒有補記鍵", await pg.locator(".radd").count() == 0 and "補記" not in await pg.inner_text("#rounds"))
        await pg.screenshot(path=O + "list.png")
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_selector(".cad-home"); await pg.wait_for_timeout(1500); await pg.screenshot(path=O + "home.png")
        ks = await pg.locator(".cad-home .lbig b").all_inner_texts(); check("(c) 第一次打開桿弟：四顆大鍵", ks == ["上場記錄", "規劃球場", "補登成績", "過去比賽"], ks)
        # 規劃球場：直接開選球場（前九後九在第一列選）
        await pg.click(".cad-home .ch-view"); await pg.wait_for_selector(".cad-sheet .cpk"); await pg.wait_for_timeout(500); await pg.screenshot(path=O + "pick.png")
        t = await pg.inner_text(".cad-sheet"); check("(c) 規劃球場直接開選球場；沒有球桿距離（搬到我的球袋）、日期、補記", "選球場" in t and "球桿距離" not in t and "補記" not in t and "補登" not in t and await pg.locator(".cad-sheet .md-d").count() == 0, t[:80])
        await cadlib.pick(pg, "楊梅"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(600); m0 = await cadlib.mode(pg)
        check("(b) 選到楊梅、模式鍵寫規劃", "楊梅" in await pg.inner_text(".cad-course") and m0 == "規劃", m0)
        # 補登成績：① 球場 ② 哪一天？
        add = "()=>{const x=document.querySelector('.cad-sheet:not([hidden]) .mdbox[data-fn=add]');return x?(x.querySelector('.rc-d.on')||{dataset:{}}).dataset.d||'':null}"
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-home"); await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(300)
        t = await pg.inner_text(".cad-sheet"); check("(b) 補登成績：「補登哪一場？」「① 球場」楊梅「② 哪一天？」月曆、預選昨天、沒有日期輸入", "補登哪一場？" in t and "① 球場" in t and "楊梅" in t and "② 哪一天？" in t and await pg.evaluate(add) == ago(1) and await pg.locator(".cad-sheet input").count() == 0, t)
        await pg.screenshot(path=O + "add.png"); await pg.mouse.click(5, 5); await pg.wait_for_timeout(300); check("(b) 點外面不會關", await pg.evaluate(add) is not None)
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(300)
        check("(b) 取消：什麼都沒變、回到四顆大鍵", await cadlib.mode(pg) == m0 and await cadlib.at_home(pg) and await pg.evaluate("()=>{const s=document.querySelector('.cad-sheet');return !s||s.hidden}"))
        await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(200)
        y = ago(40)
        for _ in range(3):
            if await pg.locator(f'.cad-sheet .rc-d[data-d="{y}"]').count(): break
            await pg.click(".cad-sheet .rc-nv >> nth=0"); await pg.wait_for_timeout(60)
        await pg.click(f'.cad-sheet .rc-d[data-d="{y}"]'); await pg.wait_for_timeout(100)
        check("(b) 月曆往前翻、選得到上個月的一天", await pg.evaluate("(y)=>{const b=document.querySelector('.cad-sheet .rc-d.on');return !!b&&b.dataset.d===y}", y))
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(4000)
        st = await pg.evaluate("()=>({m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),post:JSON.parse(localStorage.getItem('mi-caddie-post')||'{}'),mode:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')),u:location.href})")
        check("(b) 桿弟：補登、日期是選的那天、楊梅、空白", st["m"]["d"] == y and st["m"]["mode"] == "post" and st["sel"][2] == "楊梅" and not st["post"].get(y, {}).get("holes") and "#" not in st["u"], st)
        check("(c) 寫「補登 M/D」", st["mode"].strip() == f"補登 {int(y[5:7])}/{int(y[8:])}" and await pg.get_attribute(".cad-here", "data-m") == "add", st["mode"])
        check("(b) 從桿弟補登：沒有細排（沒有「‹ 成績」、沒有「回到今天」）", await pg.evaluate("()=>{const bk=document.querySelector('.cad-back');return !bk&&!document.querySelector('.cad-today')&&!document.querySelector('.cad-top').classList.contains('sub')}"))
        await pg.screenshot(path=O + "cad_past.png")
        pos = await pg.evaluate("()=>{const q=s=>document.querySelector(s).getBoundingClientRect();return [q('.cad-course').left,q('.cad-seg').left,q('.cad-course').height,q('.cad-seg').height,q('.cad-course').top,q('.cad-seg').top]}")
        check("(c) 順序：球場、OUT IN；同高、同一排", pos[0] < pos[1] and abs(pos[2] - pos[3]) < 1 and abs(pos[4] - pos[5]) < 1, pos)
        # 補登的日子 → 再開補登、規劃、上場記錄
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-home"); await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(300)
        check("(b) 補登的日子再按補登成績：預選那一天", await pg.evaluate(add) == y, await pg.evaluate(add)); await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(200)
        await cadlib.go_mode(pg, "view"); m = await cadlib.mode(pg)
        check("(c) 換成規劃", m == "規劃" and await pg.get_attribute(".cad-here", "data-m") == "view", m); await pg.screenshot(path=O + "cad_today.png")
        await cadlib.live(pg); await pg.wait_for_timeout(6500); m = await cadlib.mode(pg)
        check("(c) 不在球場也能選上場記錄、5 秒後不會自己跳回規劃", m == "上場記錄" and "楊梅" in await pg.inner_text(".cad-course"), m)
        # (e) 過去比賽：清單（新的在上、一列＝日期、球場、總桿，44 px、16 px），點一列就打開那一場，沒有確認、球場名後面「M/D」
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-home"); await pg.click(".cad-home .ch-past"); await pg.wait_for_timeout(300)
        pr = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-prow')].map(e=>{const r=e.getBoundingClientRect();return [e.querySelector('.pd').textContent,e.querySelector('.pn').textContent,e.querySelector('.pt').textContent,r.height,parseFloat(getComputedStyle(e.querySelector('.pn')).fontSize)]})")
        md5 = f"{int(d5[5:7])}/{int(d5[8:])}"
        check("(e) 清單有那一場：日期、楊梅、總桿；44 px、16 px", any(x[0] == md5 and x[1].startswith("楊梅") and x[2].isdigit() and x[3] >= 44 and x[4] >= 16 for x in pr), pr)
        check("(e) 上場記錄的「今天」不在清單裡", all(x[0] != f"{datetime.date.today().month}/{datetime.date.today().day}" for x in pr), pr)
        await pg.screenshot(path=O + "past_list.png")
        check("(e) 清單只有「取消」，沒有「確認」", await pg.locator(".cad-sheet .finbar .ok").count() == 0 and await pg.locator(".cad-sheet .finbar .cxl").count() == 1)
        await pg.evaluate("(md)=>{[...document.querySelectorAll('.cad-sheet .md-prow')].find(e=>e.querySelector('.pd').textContent===md).click()}", md5); await pg.wait_for_timeout(4000)
        st = await pg.evaluate("()=>({m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),mode:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')).trim(),u:location.href})")
        check("(e) 點一列就打開那一場、球場名後面「M/D」", st["m"]["d"] == d5 and st["m"].get("k") == "past" and st["sel"][2] == "楊梅" and st["mode"] == f"過去 {md5}" and await pg.get_attribute(".cad-here", "data-m") == "past" and "#" not in st["u"], st)
        await pg.screenshot(path=O + "past_open.png")
        check("(e) 桿弟自己選的過去比賽：沒有「‹ 成績」", await pg.evaluate("()=>{return !document.querySelector('.cad-back')}"))
        await pg.reload(); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        check("(e) 重新整理還是「過去 M/D」、只能看（右上角是修改）", await cadlib.mode(pg) == f"過去 {md5}" and "修改" in await pg.inner_text(".cad-add"), await cadlib.mode(pg))
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300); check("(e) 過去的日子點模式鍵：四顆大鍵", await cadlib.at_home(pg))
        errs_all += errs; await ctx.close()
        # (a) 場次頁
        for w in sorted({W, 360, 1280}):
            ctx, pg, errs = await ctx_pg(b, w)
            await pg.goto(BASE + "index.html"); await pg.evaluate("([d,days])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d5, to_phone(r)]); await pg.reload()
            await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
            if w < 900: await pg.click('#rounds .rlist .rcard'); await pg.wait_for_timeout(400)
            a = await pg.evaluate("()=>{const q=s=>{const e=document.querySelector(s);return e&&e.getBoundingClientRect()};const g=q(innerWidth<900?'.rcard.on .rcgo':'.rgo'),sg=q('.rseg');const t=document.querySelector('.rpt');return {cb:document.querySelectorAll('.rcb').length,on:document.querySelector('.rseg .on')?.textContent,first:document.querySelector('.rseg button')?.textContent,prev:document.querySelector('.rcard.on+.rinl')&&document.querySelector('.rinl').firstElementChild.className,go:g&&[g.left,g.right,g.top,g.height],seg:sg&&[sg.left,sg.right,sg.top,sg.height],vw:innerWidth,title:t?t.textContent.replace(/\\s+/g,''):null,old:!!document.querySelector('.rpt a')}}")
            if w < 900: ok1 = a["go"] and a["seg"] and a["go"][3] >= 0 and a["go"][2] < a["seg"][2] and a["go"][1] <= a["vw"] - 20 and await pg.locator(".rsegrow .rgo").count() == 0
            else: ok1 = a["go"] and a["seg"] and a["seg"][1] <= a["go"][0] and abs(a["go"][2] - a["seg"][2]) < 1 and abs(a["go"][3] - a["seg"][3]) < 1 and a["go"][1] <= a["vw"] + 0.5
            check(f"(a) {w}：「桿弟 ›」手機在卡片右下角（下面那一排不再放）、電腦在分段切換同一排最右邊", ok1, a)
            if w < 900: check(f"(a) {w}：沒有標題列、沒有「‹」；切換列緊接在卡片下面，第一個「回顧」、預設選它", a["title"] is None and a["cb"] == 0 and a["first"] == "回顧" and a["on"] == "回顧" and a["prev"] == "rsegrow", a)
            else: check(f"(a) {w}：右欄保留日期球場標題", a["title"] and "楊梅" in a["title"], a)
            await pg.screenshot(path=O + f"round_{w}.png")
            href = await pg.get_attribute(".rcgo", "href"); check(f"(a) {w}：桿弟鍵連到 #open", "caddie.html#open=" in href, href)
            errs_all += errs; await ctx.close()
        # 看作者資料：沒有「補登成績」
        ctx, pg, errs = await ctx_pg(b)
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_selector(".lfirst button.go"); await pg.click(".lfirst button.go"); await pg.wait_for_selector('#rounds .rlist .rcard', timeout=20000); await pg.wait_for_timeout(500)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_selector(".cad-home"); await pg.wait_for_timeout(1500)
        ks = await pg.evaluate("()=>[...document.querySelectorAll('.cad-home .lbig')].map(e=>e.dataset.k)"); check("(b) 看作者資料（範例）時四顆大鍵沒有「補登成績」", ks == ["live", "view", "past"], ks); await pg.click(".cad-home .ch-view"); await pg.wait_for_timeout(500)
        check("(b) 看作者資料（範例）時選球場沒有補記", await pg.locator(".md-addp").count() == 0 and await pg.locator(".cad-sheet .cpk").count() == 1)
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard', timeout=20000); await pg.wait_for_timeout(500)
        # (d) 第 11 場起縮成一行；場次頁保留「場次｜統計｜球場」，位置和列表一樣，點「場次」回列表
        nrow = await pg.locator("#rounds .rlist .rcard").count(); nfull = await pg.locator("#rounds .rlist .rcard:not(.rrow)").count(); rows = await pg.locator("#rounds .rlist .rrow").count()
        check("(d) 完整卡片 10 張、其餘一行", nfull == 10 and rows == nrow - 10 and rows > 0, (nrow, nfull, rows))
        hh = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rrow')].every(x=>x.getBoundingClientRect().height>=44)"); check("(d) 一行至少 44 px 高", hh)
        txt = (await pg.locator("#rounds .rrow").first.inner_text()).replace("\n", " "); check("(d) 一行有日期、球場、總桿", re.search(r"\d\d/\d\d.+\d+$", txt) is not None, txt)
        ys = await pg.evaluate("()=>{const a=document.querySelector('.rsub').getBoundingClientRect();return [a.top,a.height]}")
        if W < 900:
            await pg.locator("#rounds .rrow").first.scroll_into_view_if_needed(); await pg.screenshot(path=O + "d_list.png")
            await pg.locator("#rounds .rrow").first.click(); await pg.wait_for_selector(".rinl"); await pg.wait_for_timeout(300)
            check("(d) 點一行：緊接在那一行後面展開、列表還在、「場次｜統計｜球場」沒動", await pg.evaluate("()=>{const r=document.querySelector('#rounds .rrow.on');return !!r&&r.nextElementSibling===document.querySelector('.rinl')}") and await pg.locator("#rounds .rlist .rcard").count() == nrow and abs((await pg.evaluate("()=>document.querySelector('.rsub').getBoundingClientRect().height")) - ys[1]) < 1)
            await pg.screenshot(path=O + "d_page.png")
            await pg.locator("#rounds .rrow").first.click(); await pg.wait_for_timeout(300); check("(d) 再點一次收起來", await pg.locator(".rinl").count() == 0)
        else:
            await pg.locator("#rounds .rrow").first.click(); await pg.wait_for_timeout(300); check("(d) 電腦點一行右欄換那一場、選到的一行有 on", await pg.locator("#rounds .rrow.on").count() == 1)
            await pg.screenshot(path=O + "d_wide.png")
        errs_all += errs; await ctx.close(); await b.close()
        check("沒有 JavaScript 錯誤", not errs_all, errs_all)
    print("errs:", errs_all, "全部通過" if all(ok) else "有失敗")
if __name__ == "__main__": asyncio.run(main())
