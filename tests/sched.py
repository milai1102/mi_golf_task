# 打球行事曆（使用者 2026-12-21，src/web/caddie/sched.js）：
# 成績 → 場次最上面「即將上場・N」（有日期的照日期、不排日期的排後面；今天那一筆綠框「上場 ›」）、「打過的・M」；
# 日期過了：那天那座球場打過 → 拿掉，沒打 → 改成不排日期；點卡片 → 桿弟那座球場（規劃：「規劃 M/D」；今天：上場記錄），右下角有返回；
# 桿弟「這一場要做什麼？」選上場前規劃 →「① 去哪一座？」「② 加進行事曆？」不加｜日期未定｜選日期（月曆）：一定有一格選到、不加就不加、已經在名單裡的沒有「不加」、換球場照那一座的預設、取消整個還原；「從行事曆拿掉」（先問）。
# 用法：SCHED_URL=http://127.0.0.1:埠/reports/ python3 tests/sched.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/sched_*
import asyncio, datetime, json, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.environ.setdefault("FLOW_URL", os.environ.get("SCHED_URL", os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"))
sys.argv = sys.argv[:1] + [SCH, str(W)]
import flow
BASE = os.environ.get("SCHED_URL", os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/")
OUTD = os.environ.get("SCHED_OUT", "/tmp/golf_tests"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/sched_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
fut = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
md = lambda d: f"{int(d[5:7])}/{int(d[8:])}"
async def calpick(pg, d):
    """月曆（cal.js）：上場前規劃先點「選日期」展開（2026-12-22），翻到那個月、點那一天"""
    if await pg.locator(".cad-sheet .rs-pick .rs-dd").is_visible() and not await pg.locator(".cad-sheet .md-sub:not([hidden]) .rc").count(): await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(80)
    for _ in range(14):
        if await pg.locator(f'.cad-sheet .md-sub:not([hidden]) .rc-d[data-d="{d}"]').count(): break
        await pg.click(".cad-sheet .md-sub:not([hidden]) .rc-nv >> nth=1"); await pg.wait_for_timeout(60)
    await pg.click(f'.cad-sheet .md-sub:not([hidden]) .rc-d[data-d="{d}"]'); await pg.wait_for_timeout(100)
CELLS = "()=>[...document.querySelectorAll('.cad-sheet .rs-pick .rs-nd .md-d')].map(e=>(e.classList.contains('on')?'*':'')+e.textContent)"
SNAP = "()=>JSON.parse(localStorage.getItem('mi-caddie-sched')||'[]').map(e=>[e.c,e.d]).sort((a,b)=>(a[0]+(a[1]||'')).localeCompare(b[0]+(b[1]||'')))"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs_all = []
        T, d9, d8, d3 = flow.ago(0), fut(9), flow.ago(8), flow.ago(3)
        r8 = json.loads(json.dumps(flow.RAW)); r8['date'] = d8
        ctx, pg, errs = await flow.ctx_pg(b, W)
        await pg.goto(BASE + "index.html")
        await pg.evaluate("""([d8,p8,T,d9,d3])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify({[d8]:p8}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d8+'|楊梅']:'x'}));
          localStorage.setItem('mi-caddie-view',JSON.stringify({day:'x',holes:{'揚昇|0|1':{s:[{c:'1W',p:[1,1],t:1}]},'揚昇|0|2':{s:[{c:'7鐵',p:[1,1],t:2}]},'楊梅|0|1':{s:[]}}}));
          localStorage.setItem('mi-caddie-sched',JSON.stringify([{c:'揚昇',d:d9,t:5},{c:'楊梅',d:null,t:1},{c:'礁溪',d:T,t:3},{c:'楊梅',d:d8,t:4},{c:'霧峰',d:d3,t:2}]))}""", [d8, flow.to_phone(r8), T, d9, d3])
        if SCH == 'dark': await pg.evaluate("()=>{localStorage.setItem('mi-theme','dark');localStorage.setItem('mi-theme-cad','dark')}")
        await pg.reload(); await pg.wait_for_selector('#rounds .rs-card'); await pg.wait_for_timeout(500)
        await pg.screenshot(path=O + "list.png")
        hd = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rs-hd')].map(e=>e.textContent)")
        check("標題「即將上場・4」「打過的・1」", hd == ["即將上場・4", "打過的・1"], hd)
        names = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rs-card .rs-nm')].map(e=>e.textContent)")
        check("順序：今天、有日期的、不排日期的（照加進來的先後）", names == ["礁溪", "揚昇", "楊梅", "霧峰"], names)
        check("即將上場在打過的場次上面", await pg.evaluate("()=>{const a=document.querySelector('#rounds .rs-sec'),r=document.querySelector('#rounds .rcard');return !!(a.compareDocumentPosition(r)&Node.DOCUMENT_POSITION_FOLLOWING)}"))
        s = await pg.evaluate(SNAP)
        check("過了日期：打過的（楊梅 d8）拿掉、沒打的（霧峰 d3）改成不排日期", s == [["揚昇", d9], ["楊梅", None], ["礁溪", T], ["霧峰", None]], s)
        c0 = await pg.evaluate("()=>{const c=document.querySelector('#rounds .rs-card');return [c.classList.contains('now'),c.querySelector('.rs-band').textContent,c.querySelector('.rs-go').textContent,getComputedStyle(c).borderTopWidth]}")
        check("今天那一筆：綠框、「今天」、「上場 ›」", c0[0] and c0[1] == "今天" and c0[2] == "上場 ›" and c0[3] == "2px", c0)
        c1 = await pg.evaluate("()=>{const c=document.querySelectorAll('#rounds .rs-card')[1];return [c.querySelector('.rs-band').textContent,c.querySelector('.rs-day').textContent,c.querySelector('.rs-wd').textContent,c.querySelector('.rs-sub').textContent,c.querySelector('.rs-go').textContent]}")
        wd = "日一二三四五六"[(datetime.date.fromisoformat(d9).weekday() + 1) % 7]
        check("有日期的：月、日、週幾、「還有 9 天・已規劃 2/18 洞」、「規劃 ›」", c1 == [f"{int(d9[5:7])}月", str(int(d9[8:])), "週" + wd, "還有 9 天・已規劃 2/18 洞", "規劃 ›"], c1)
        c2 = await pg.evaluate("()=>{const c=document.querySelectorAll('#rounds .rs-card')[2];return [c.querySelector('.rs-und')&&c.querySelector('.rs-und').textContent,c.querySelector('.rs-sub').textContent]}")
        check("不排日期的：「未定」、「還沒規劃」", c2 == ["未定", "還沒規劃"], c2)
        ov = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rs-card')].map(c=>{const r=c.getBoundingClientRect();return [...c.querySelectorAll('.rs-tile,.rs-mid,.rs-go')].every(e=>{const q=e.getBoundingClientRect();return q.left>=r.left-1&&q.right<=r.right+1})&&c.scrollWidth<=c.clientWidth+1})")
        check("卡片裡沒有超出、截斷", all(ov), ov)
        check("成績頁沒有刪除", await pg.locator("#rounds .rs-sec button").count() == 0)
        # 點有日期的那一張 → 桿弟：揚昇、規劃 M/D、右下角返回
        await pg.click("#rounds .rs-card >> nth=1"); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        m = (await __import__("cadlib").mode(pg)).split(); crs = (await pg.inner_text(".cad-course")).strip()
        check("點卡片 → 桿弟揚昇、「規劃 M/D」", m == ["規劃", md(d9)] and "揚昇" in crs, (m, crs))
        bk = await pg.evaluate("()=>{const a=document.querySelector('body>.bksq');return a&&a.getAttribute('href')}")
        check("右下角返回 → 成績", bool(bk) and bk.split("#")[0] == "index.html", bk)
        await pg.screenshot(path=O + "cad.png")
        # 面板：上場前規劃選到、「哪一天去打？」預選這一天、「從行事曆拿掉」
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .rs-pick"); await pg.wait_for_timeout(300)
        nc = await pg.locator(".cad-sheet .rs-pick .rc").count(); wd = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .rs-pick .rs-nd .md-d')].map(e=>Math.round(e.getBoundingClientRect().width))"); await pg.screenshot(path=O + "panel0.png"); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(100)
        g = await pg.evaluate("()=>{const p=document.querySelector('.cad-sheet .rs-pick'),v=document.querySelector('.cad-sheet .md-pick[data-k=view]');const w=v.nextElementSibling;return [document.querySelector('.cad-sheet .md-pick.on').dataset.k,!p.hidden,w&&w.classList.contains('md-sub')&&w.contains(p)&&!w.hidden,[...p.querySelectorAll('.md-d')].map(e=>e.textContent),(p.querySelector('.rc-d.on')||{dataset:{}}).dataset.d,!!p.querySelector('.rs-rml'),[...w.querySelectorAll('.md-st')].map(e=>e.textContent),[...p.querySelectorAll('.rc-d')].filter(b=>!b.disabled).every(b=>b.dataset.d>=new Date().toLocaleDateString('sv'))]}")
        wk = await pg.evaluate("()=>RSCHED.weekend()")
        mdw = lambda d: md(d) + " " + "日一二三四五六"[(datetime.date.fromisoformat(d).weekday() + 1) % 7]
        exp9 = mdw(d9)
        check("面板：預選上場前規劃、下面緊接「① 去哪一座？」「② 加進行事曆？」", g[0] == "view" and g[1] and g[2] and g[6] == ["① 去哪一座？", "② 加進行事曆？"], g)
        check("已經在名單裡：只有「日期未定｜那一天」兩格（沒有「不加」）、一樣寬、月曆點了才展開（今天以前不能選），預選那一天", nc == 0 and len(wd) == 2 and wd[0] == wd[1] and len(g[3]) == 2 and g[3][0] == "日期未定" and g[3][1].startswith(md(d9) + "（") and g[4] == d9 and g[5] and g[7], g)
        await pg.screenshot(path=O + "panel.png")
        await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(150)
        check("選上場記錄：日期收起來", await pg.evaluate("()=>document.querySelector('.cad-sheet .rs-pick').hidden"))
        await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.wait_for_timeout(150)
        await pg.click(".cad-sheet .rs-pick .rs-rml"); await pg.wait_for_timeout(150)
        t = await pg.inner_text(".cad-sheet .rs-rm"); check("拿掉先問「拿掉 揚昇 M/D？」", f"拿掉 揚昇 {md(d9)}？" in t and await pg.locator(".cad-sheet .rs-pick .rs-rmy").count() == 1, t)
        await pg.screenshot(path=O + "panel_rm.png")
        await pg.click(".cad-sheet .rs-pick .rs-rmn"); await pg.wait_for_timeout(100)
        check("取消：什麼都沒拿掉", ["揚昇", d9] in await pg.evaluate(SNAP))
        await pg.click(".cad-sheet .rs-pick .rs-rml"); await pg.click(".cad-sheet .rs-pick .rs-rmy"); await pg.wait_for_timeout(300)
        s = await pg.evaluate(SNAP); pv = await pg.evaluate("()=>Object.keys(JSON.parse(localStorage.getItem('mi-caddie-view')).holes).filter(k=>k.startsWith('揚昇|')).length")
        check("拿掉：名單沒有揚昇、規劃還在、變回三格選「不加」、沒有拿掉的連結", all(e[0] != "揚昇" for e in s) and pv == 2 and await pg.evaluate(CELLS) == ["*不加", "日期未定", "選日期"] and await pg.locator(".cad-sheet .rs-pick .rs-rml").count() == 0, (s, pv, await pg.evaluate(CELLS)))
        # 不排日期 → 確認＝加一筆不排日期的
        await pg.click(".cad-sheet .rs-pick .md-d[data-k=none]"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500)
        s = await pg.evaluate(SNAP); m = (await __import__("cadlib").mode(pg)).strip()
        check("選「日期未定」確認：加進名單（不排日期），「規劃」", ["揚昇", None] in s and m == "規劃", (s, m))
        # 再開：預選不排日期；改成週末第一天 → 那一筆改日期（還是一筆）
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .rs-pick"); await pg.wait_for_timeout(200)
        check("再開：預選「日期未定」、沒有「不加」", await pg.evaluate(CELLS) == ["*日期未定", "選日期"], await pg.evaluate(CELLS))
        await calpick(pg, wk[0]); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500)
        s = await pg.evaluate(SNAP); m = (await __import__("cadlib").mode(pg)).split()
        check("改成週末：同一筆改日期、「規劃 M/D」", [e for e in s if e[0] == "揚昇"] == [["揚昇", wk[0]]] and m == ["規劃", md(wk[0])], (s, m))
        # 月曆換到下個月選一天
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .rs-pick"); await pg.wait_for_timeout(200)
        d20 = fut(40); await calpick(pg, d20)
        check("選好一天：月曆收起來、那一格寫日期", await pg.locator(".cad-sheet .rs-pick .rc").count() == 0 and await pg.get_attribute(".cad-sheet .rs-pick .rs-dd.on", "data-d") == d20); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(80)
        check("月曆往後翻：選到的那一天綠底、標題是那個月", (await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .rs-pick .rc-d.on');return b&&b.dataset.d}")) == d20 and f"{int(d20[5:7])} 月" in await pg.inner_text(".cad-sheet .rs-pick .rc-tl"))
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400)
        s = await pg.evaluate(SNAP); check("確認：改成那一天", [e for e in s if e[0] == "揚昇"] == [["揚昇", d20]], s)
        # 沒在名單裡的球場：三格、預設「不加」，確認只是打開、什麼都不加
        pan = lambda: pg.evaluate("()=>{const s=document.querySelector('.cad-sheet');return !s.hidden&&!!s.querySelector('.mdbox')}"); wdn = lambda d: "日一二三四五六"[(datetime.date.fromisoformat(d).weekday() + 1) % 7]
        async def openp(): await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .rs-pick"); await pg.wait_for_timeout(200)
        async def swap(n):
            await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await pg.wait_for_selector(".cpk-q"); await pg.wait_for_timeout(300); await pg.fill(".cpk-q", n); await pg.wait_for_timeout(400)
            await pg.locator(f'.cpk-list .cpk-row[data-s="{n}"]').first.click(); await pg.wait_for_selector(".cad-sheet .mdbox"); await pg.wait_for_timeout(400)
        await pg.goto(BASE + "caddie.html#course=" + "八里"); await pg.reload(); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2000)
        await openp(); s0 = await pg.evaluate(SNAP); c = await pg.evaluate(CELLS); await pg.screenshot(path=O + "no.png")
        check("不在名單的球場：「不加｜日期未定｜選日期」，預設不加、沒有拿掉", c == ["*不加", "日期未定", "選日期"] and await pg.locator(".cad-sheet .rs-pick .rs-rml").count() == 0, c)
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400); m = (await __import__("cadlib").mode(pg)).strip()
        check("不加 → 確認：打開八里規劃、行事曆一筆都沒多", not await pan() and await pg.evaluate(SNAP) == s0 and m == "規劃" and "八里" in await pg.inner_text(".cad-course"), (m, await pg.evaluate(SNAP)))
        # 「選日期」展開還沒選一天：不能確認；收起來＝回到原本那一格
        await openp(); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(100); c = await pg.evaluate(CELLS)
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(300)
        check("選日期展開、還沒選一天：按確認不會過（面板還在、沒有加）", c == ["不加", "日期未定", "*選日期"] and await pan() and await pg.evaluate(SNAP) == s0, (c, await pg.evaluate(SNAP))); await pg.screenshot(path=O + "need.png")
        await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(100); check("沒選就收起來：回到「不加」", await pg.evaluate(CELLS) == ["*不加", "日期未定", "選日期"] and await pg.locator(".cad-sheet .rs-pick .rc").count() == 0, await pg.evaluate(CELLS))
        await pg.click(".cad-sheet .rs-pick .md-d[data-k=none]"); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.click(".cad-sheet .rs-pick .rs-dd"); await pg.wait_for_timeout(100); check("先選日期未定再展開、收起來：回到「日期未定」", await pg.evaluate(CELLS) == ["不加", "*日期未定", "選日期"], await pg.evaluate(CELLS))
        # 選一天 → 那一格寫日期、一行放得下；再改回不加＝不加；取消＝什麼都沒變
        await calpick(pg, d9); c = await pg.evaluate(CELLS); fit = await pg.evaluate("()=>{const b=[...document.querySelectorAll('.cad-sheet .rs-pick .rs-nd .md-d')];return [new Set(b.map(e=>Math.round(e.getBoundingClientRect().width))).size,b.every(e=>{const B=e.getBoundingClientRect(),q=document.createRange();q.selectNodeContents(e.lastElementChild||e);const po=e.querySelector('.rs-po'),z=q.getBoundingClientRect();return e.scrollHeight<=e.clientHeight+1&&z.right-(e.querySelector('.rs-pc')?8:0)<=B.right-1&&(!po||e.firstElementChild.getBoundingClientRect().left>=B.left+1)})]}")
        check("選一天：那一格「M/D（週）」、三格一樣寬、寫得下", c == ["不加", "日期未定", f"*{md(d9)}（{wdn(d9)}）"] and fit == [1, True], (c, fit)); await pg.screenshot(path=O + "day.png")
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(300); check("取消：行事曆沒變、還是八里", await pg.evaluate(SNAP) == s0 and "八里" in await pg.inner_text(".cad-course"), await pg.evaluate(SNAP))
        await openp(); await calpick(pg, d9); await pg.click(".cad-sheet .rs-pick .md-d[data-k=no]"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400); check("選了一天又改回不加 → 確認：沒有加", await pg.evaluate(SNAP) == s0, await pg.evaluate(SNAP))
        # 面板裡換球場：在名單的 ⇄ 不在名單的，照那一座的預設，不把選過的日期帶過去
        await openp(); await calpick(pg, d9); await swap("揚昇"); c = await pg.evaluate(CELLS); check("換到在名單裡的揚昇：沒有「不加」、預選它的那一天、有「從行事曆拿掉」", c == ["日期未定", f"*{md(d20)}（{wdn(d20)}）"] and await pg.locator(".cad-sheet .rs-pick .rs-rml").count() == 1, c)
        await swap("美麗華"); c = await pg.evaluate(CELLS); check("換到不在名單的美麗華：「不加」回來、是預設", c == ["*不加", "日期未定", "選日期"] and await pg.locator(".cad-sheet .rs-pick .rs-rml").count() == 0, c)
        await pg.click(".cad-sheet .rs-pick .md-d[data-k=none]"); await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.wait_for_timeout(200); check("切到上場記錄再切回來：選過的還在", await pg.evaluate(CELLS) == ["不加", "*日期未定", "選日期"], await pg.evaluate(CELLS))
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(500); check("取消：換過的球場、選過的日期整個還原", await pg.evaluate(SNAP) == s0 and "八里" in await pg.inner_text(".cad-course"), (await pg.evaluate(SNAP), await pg.inner_text(".cad-course")))
        await openp(); await swap("美麗華"); await calpick(pg, d9); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500); s = await pg.evaluate(SNAP); m = (await __import__("cadlib").mode(pg)).split()
        check("換到美麗華、選一天 → 確認：只多那一筆", sorted(map(str, s)) == sorted(map(str, s0 + [["美麗華", d9]])) and m == ["規劃", md(d9)], (s, m))
        # 今天那一張 → 上場記錄、礁溪
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rs-card'); await pg.wait_for_timeout(400)
        await pg.click("#rounds .rs-card.now"); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        m = (await __import__("cadlib").mode(pg)).strip(); crs = (await pg.inner_text(".cad-course")).strip()
        check("今天那一張 → 上場記錄、礁溪", m == "上場記錄" and "礁溪" in crs, (m, crs))
        # 不排日期的那一張 → 上場前規劃
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rs-card'); await pg.wait_for_timeout(400)
        await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rs-card')].find(c=>c.querySelector('.rs-nm').textContent==='霧峰').click()"); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        m = (await __import__("cadlib").mode(pg)).strip(); crs = (await pg.inner_text(".cad-course")).strip()
        check("不排日期那一張 → 上場前規劃、霧峰", m == "規劃" and "霧峰" in crs, (m, crs))
        # 備份：合併
        mg = await pg.evaluate("()=>JSON.parse(MIBK.mergers['mi-caddie-sched'](JSON.stringify([{c:'A',d:null,t:1},{c:'B',d:'2030-01-01',t:5}]),JSON.stringify([{c:'A',d:null,t:3},{c:'C',d:null,t:2}]))).map(e=>[e.c,e.d,e.t]).sort()") if await pg.evaluate("()=>typeof MIBK!=='undefined'") else None
        check("備份合併：同一座同一天取新的、其他都留", mg is None or mg == [["A", None, 3], ["B", "2030-01-01", 5], ["C", None, 2]], mg)
        # 名單空了：成績頁沒有這一段
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>localStorage.removeItem('mi-caddie-sched')"); await pg.reload(); await pg.wait_for_selector('#rounds .rcard'); await pg.wait_for_timeout(300)
        check("名單空了：沒有即將上場、沒有「打過的」", await pg.locator("#rounds .rs-hd").count() == 0)
        errs_all += errs; await ctx.close(); await b.close()
        check("沒有 JS 錯誤", not errs_all, errs_all)
    print("全部通過" if all(ok) else "有失敗")
asyncio.run(main())
