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
    ctx = await b.new_context(viewport={"width": w or W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": 25.04, "longitude": 121.56, "accuracy": 20})   # 給定位權限、人在台北市區：不然「沒有定位權限」的對話框會蓋住四顆大鍵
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
        ks = await pg.locator(".cad-home .chc b").all_inner_texts(); check("(c) 第一次打開桿弟：四顆大鍵", ks == ["上場", "規劃", "補登"], ks)
        await cadlib.at_home(pg)   # 沒有定位權限的說明先關掉
        # 規劃球場：直接開選球場（前九後九在第一列選）
        await pg.click(".cad-home .ch-view"); await pg.wait_for_selector(".cad-sheet .cpk"); await pg.wait_for_timeout(500); await pg.screenshot(path=O + "pick.png")
        t = await pg.inner_text(".cad-sheet"); check("(c) 規劃球場直接開選球場；沒有球桿距離（搬到我的球袋）、日期、補記", "選球場" in t and "球桿距離" not in t and "補記" not in t and "補登" not in t and await pg.locator(".cad-sheet .md-d").count() == 0, t[:80])
        await cadlib.pick(pg, "楊梅"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(600); m0 = await cadlib.mode(pg)
        check("(b) 選到楊梅、模式鍵寫規劃", "楊梅" in await pg.inner_text(".cad-course") and m0 == "規劃", m0)
        # 補登成績：① 球場 ② 哪一天？
        add = "()=>{const x=document.querySelector('.cad-sheet:not([hidden]) .mdbox[data-fn=add]');return x?(x.querySelector('.rc-d.on')||{dataset:{}}).dataset.d||'':null}"
        await pg.click("body>.bksq"); await pg.wait_for_selector(".cad-home"); await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(300)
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
        pos = await pg.evaluate("()=>{const q=s=>document.querySelector(s).getBoundingClientRect();return [q('.cad-mode').left,q('.cad-course').left,q('.cad-mode').height,q('.cad-course').height,q('.cad-seg').width+q('.cad-g18').width]}")
        check("(c) 補登 18 洞：模式、球場名，右邊沒有區的按鍵（2026-12-27）", pos[0] < pos[1] and abs(pos[2] - pos[3]) < 1 and pos[4] == 0, pos)
        # 補登的日子 → 再開補登、規劃、上場記錄
        await pg.click("body>.bksq"); await pg.wait_for_selector(".cad-home"); await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(300)
        check("(b) 補登的日子再按補登成績：預選那一天", await pg.evaluate(add) == y, await pg.evaluate(add)); await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(200)
        await cadlib.go_mode(pg, "view"); m = await cadlib.mode(pg)
        check("(c) 換成規劃", m == "規劃" and await pg.get_attribute(".cad-here", "data-m") == "view", m); await pg.screenshot(path=O + "cad_today.png")
        await cadlib.live(pg); await pg.wait_for_timeout(6500); m = await cadlib.mode(pg)
        check("(c) 不在球場也能選上場記錄、5 秒後不會自己跳回規劃", m == "上場記錄" and "楊梅" in await pg.inner_text(".cad-course"), m)
        # (e) 過去的比賽：桿弟首頁沒有清單了（2026-12-26），從成績點那一場的「桿弟」打開（#open=日期|球場）
        await pg.click("body>.bksq"); await pg.wait_for_selector(".cad-home"); check("(e) 桿弟首頁沒有「過去的比賽」", not await pg.locator(".cad-home .ch-past").count())
        md5 = f"{int(d5[5:7])}/{int(d5[8:])}"; await pg.goto("about:blank"); await pg.goto(BASE + f"caddie.html#open={d5}|楊梅"); await pg.wait_for_timeout(4000)
        st = await pg.evaluate("()=>({m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),mode:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')).trim(),u:location.href})")
        check("(e) 打開那一場、球場名後面「M/D」", st["m"]["d"] == d5 and st["m"].get("k") == "past" and st["sel"][2] == "楊梅" and st["mode"] == f"過去 {md5}" and await pg.get_attribute(".cad-here", "data-m") == "past" and "#" not in st["u"], st)
        await pg.screenshot(path=O + "past_open.png")
        check("(e) 桿弟自己選的過去比賽：沒有「‹ 成績」", await pg.evaluate("()=>{return !document.querySelector('.cad-back')}"))
        await pg.reload(); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        check("(e) 重新整理還是「過去 M/D」、只能看（右上角是修改）", await cadlib.mode(pg) == f"過去 {md5}" and "修改" in await pg.inner_text(".cad-add"), await cadlib.mode(pg))
        await pg.click("body>.bksq"); await pg.wait_for_timeout(300); check("(e) 過去的日子點模式鍵：四顆大鍵", await cadlib.at_home(pg))
        errs_all += errs; await ctx.close()
        # (a) 場次頁
        for w in sorted({W, 360}):
            ctx, pg, errs = await ctx_pg(b, w)
            await pg.goto(BASE + "index.html"); await pg.evaluate("([d,days])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d5, to_phone(r)]); await pg.reload()
            await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
            await pg.click('#rounds .rlist .rcard'); await pg.wait_for_timeout(400)
            a = await pg.evaluate("()=>{const c=document.querySelector('.rcard.on'),bs=[...c.querySelectorAll('.rseg > *')],R=bs.map(e=>{const q=e.getBoundingClientRect();return [q.left,q.right,q.top,q.height].map(Math.round)});return {t:bs.map(e=>e.textContent),on:c.querySelector('.rseg .on').textContent,R,vw:innerWidth,next:c.nextElementSibling.className}}")
            check(f"(a) {w}：大卡片最下面一排「回顧｜明細｜（開球）｜桿弟」、預設回顧、內容接在卡片下面", a["t"][:2] == ["回顧", "明細"] and a["t"][-1] == "桿弟" and a["on"] == "回顧" and a["next"] == "rinl" and all(r[3] >= 44 and r[1] <= a["vw"] - 16 and r[2] == a["R"][0][2] for r in a["R"]), a)
            await pg.screenshot(path=O + f"round_{w}.png")
            href = await pg.get_attribute(".rcard.on .rgo", "href"); check(f"(a) {w}：桿弟鍵連到 #open", "caddie.html#open=" in href, href)
            errs_all += errs; await ctx.close()
        # 看作者資料：沒有「補登成績」
        ctx, pg, errs = await ctx_pg(b)
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_selector(".lfirst button.go"); await pg.click(".lfirst button.go"); await pg.wait_for_selector('#rounds .rlist .rcard', timeout=20000); await pg.wait_for_timeout(500)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_selector(".cad-home"); await pg.wait_for_timeout(1500)
        ks = await pg.evaluate("()=>[...document.querySelectorAll('.cad-home .chc')].map(e=>e.dataset.k)"); check("(b) 看作者資料（範例）時四顆大鍵沒有「補登成績」", ks == ["live", "view"], ks); await cadlib.at_home(pg); await pg.click(".cad-home .ch-view"); await pg.wait_for_timeout(500)
        check("(b) 看作者資料（範例）時選球場沒有補記", await pg.locator(".md-addp").count() == 0 and await pg.locator(".cad-sheet .cpk").count() == 1)
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard', timeout=20000); await pg.wait_for_timeout(500)
        # (d) 一場一張、同樣大小，最近一場是綠的；點一張原地變綠、往下展開
        nfew = await pg.locator("#rounds .rlist .rcard").count(); MC = await pg.evaluate("()=>{const c=[...document.querySelectorAll('#rounds .rlist .rcard')].map(e=>e.dataset.r.slice(0,7)),k=[...new Set(c)];return {n:c.length,k,m:[...document.querySelectorAll('button.rz-mth')].map(b=>[b.dataset.m,parseInt(b.querySelector('span').textContent)])}}"); check("(d) 平常列最近整個月（不到 3 場再加前一個月），那個月不會又出現在下面", nfew >= 3 and not {m[0] for m in MC["m"]} & set(MC["k"]), MC); check("(d) 小卡寫前、後九洞", all(re.search(r"\d{2}\D+\d{2}|打了", t.replace("\n", " ")) for t in await pg.locator("#rounds .rz-mini .rz-mf:first-child").all_inner_texts())); ZR = await pg.evaluate("""()=>{const q=[...document.querySelectorAll('#rounds .rz-mini')];return {w:new Set(q.map(c=>Math.round(c.querySelector('.rz-pt').getBoundingClientRect().right))).size,one:q.every((c,i)=>!i||c.getBoundingClientRect().top>q[i-1].getBoundingClientRect().bottom-1),tw:q.some(c=>c.querySelector('svg')),putt:q.filter(c=>/推/.test(c.innerText)).length,m:[...document.querySelectorAll('button.rz-mth')].filter(b=>b.querySelector('em')).map(b=>b.querySelector('em').innerText)}}"""); check("(d) 一場一列、總桿靠右對齊、沒有台灣圖、寫推桿，綠的那一張也一樣", ZR["w"] == 1 and ZR["one"] and not ZR["tw"] and ZR["putt"], ZR); check("(d) 月份列寫平均和最少–最多", any(re.search(r"平均\s*\d{2,3}\s*\d{2,3}–\d{2,3}", t) for t in ZR["m"]), ZR["m"]); M_ = pg.locator("button.rz-mth"); n0 = await M_.count(); await M_.nth(0).scroll_into_view_if_needed(); y0 = await M_.nth(0).evaluate("e=>e.getBoundingClientRect().top"); await M_.nth(0).click(); await pg.wait_for_timeout(300); y1 = await M_.nth(0).evaluate("e=>e.getBoundingClientRect().top"); k1 = await pg.locator("#rounds .rlist .rcard").count(); check("(d) 點一個月：在那一列下面展開、那一列不動、其他月份還收著", k1 > nfew and abs(y1 - y0) < 2 and await pg.locator("button.rz-mth[aria-expanded=true]").count() == 1 and await M_.count() == n0, (y0, y1, k1)); await pg.evaluate("()=>{const q=document.querySelector('button.rz-mth.on');scrollBy(0,q.getBoundingClientRect().top+140)}"); await pg.wait_for_timeout(300); st = await pg.evaluate("()=>{const r=document.querySelector('.rsub').getBoundingClientRect(),q=document.querySelector('button.rz-mth.on').getBoundingClientRect(),e=document.elementFromPoint(q.left+60,q.top+q.height/2);return [Math.round(r.bottom),Math.round(q.top),!!(e&&e.closest('button.rz-mth'))]}"); check("(d) 往下看的時候那個月停在最上面，按得到", abs(st[0] - st[1]) <= 3 and st[2], st); await pg.locator("button.rz-mth.on").click(); await pg.wait_for_timeout(300); check("(d) 在那裡點就收起來，那一列還在畫面內", await pg.locator("#rounds .rlist .rcard").count() == nfew and await M_.nth(0).evaluate("e=>{const y=e.getBoundingClientRect().top;return y>=0&&y<innerHeight}")); await pg.evaluate("()=>{let m;while(m=document.querySelector('button.rz-mth[aria-expanded=false]'))m.click()}"); await pg.wait_for_timeout(300)
        nrow = await pg.locator("#rounds .rlist .rcard").count(); nbig = await pg.locator("#rounds .rlist .rz-hero").count(); rows = await pg.locator("#rounds .rlist .rcard.rz-mini").count()
        check("(d) 展開全部：綠的 1 張、其餘小卡", nbig == 1 and rows == nrow - 1 and rows > 0, (nrow, nbig, rows))
        hh = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rcard.rz-mini')].every(x=>x.getBoundingClientRect().height>=44)"); check("(d) 小卡至少 44 px 高", hh)
        hs = await pg.evaluate("()=>[...new Set([...document.querySelectorAll('#rounds .rz-mini')].map(x=>x.getBoundingClientRect().height))]"); check("(d) 綠的那一張和其他場一樣高", max(hs) - min(hs) < 1, hs)
        txt = [t.replace("\n", " ") for t in await pg.locator("#rounds .rcard.rz-mini").all_inner_texts()]; check("(d) 每張小卡有日期、球場、總桿，去年的有年份", all(re.search(r"\d+月 ?\d+ ", t) and re.search(r"\b\d{2,3}\b", t) for t in txt) and await pg.locator("button.rz-mth small:has-text('年'), button.rz-mth:has-text('2025'), .rz-yr").count() > 0, txt)
        ys = await pg.evaluate("()=>{const a=document.querySelector('.rsub').getBoundingClientRect();return [a.top,a.height]}")
        await pg.locator("#rounds .rcard.rz-mini").nth(9).scroll_into_view_if_needed(); await pg.screenshot(path=O + "d_list.png")
        nm = await pg.locator("#rounds .rcard.rz-mini").nth(9).locator(".rname").inner_text(); await pg.locator("#rounds .rcard.rz-mini").nth(9).click(); await pg.wait_for_selector(".rinl"); await pg.wait_for_timeout(300)
        check("(d) 點一行：那一場變綠、只有一張、列表還在、「場次｜統計｜球場」沒動", await pg.locator(".rcard.on.rz-hero .rname").inner_text() == nm and await pg.locator(".rz-hero").count() == 1 and await pg.locator("#rounds .rlist .rcard").count() == nrow and abs((await pg.evaluate("()=>document.querySelector('.rsub').getBoundingClientRect().height")) - ys[1]) < 1)
        await pg.screenshot(path=O + "d_page.png")
        await pg.locator(".rcard.on .rz-top").click(); await pg.wait_for_timeout(300); check("(d) 再點卡片上半部收起來", await pg.locator(".rinl").count() == 0)
        errs_all += errs; await ctx.close(); await b.close()
        check("沒有 JavaScript 錯誤", not errs_all, errs_all)
    print("errs:", errs_all, "全部通過" if all(ok) else "有失敗")
if __name__ == "__main__": asyncio.run(main())
