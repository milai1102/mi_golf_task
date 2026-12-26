# 前九、後九打哪一區（使用者 2026-12-21，docs/2026-12/2026-12-21_前九後九.md）：照真的一場走一遍（假定位）。
# 第一列（使用者 2026-12-22，docs/2026-12/2026-12-21_桿弟第一列球場名.md）：左邊球場名（只是顯示，球場在四顆大鍵選，2026-12-23），右邊：上場記錄、補登、過去＝兩格［前九▾］［後九▾］（後九沒選＝「？▾」；兩格一樣寬），
#   好幾座 18 洞的地方兩格左邊多一顆「阿諾▾」；上場前規劃＝全部的選擇攤開、點一下就換（阿諾｜帕瑪、A｜B｜C），一座 18 洞沒有這一格。模式寫在第一列最左邊的模式鍵（cadlib.mode）。
# 到場的前九（使用者 2026-12-21：停車場的定位不準）：只有站在某一區第一洞的發球台 40 碼內才用那一區，否則第一區（OUT／第一個九洞），不用「上次」。
# (J) 礁溪（一組 18 洞，12/31 真的要去打）：停車場打開 → 上場記錄「OUT▾｜IN▾」→ 球車上才知道從 10 開始：前九改 IN →「IN▾｜OUT▾」（後九自己跟著、不問）→
#     記 10–18、第 18 洞下一洞到第 1 洞（不問）、記 1–9 → 今天的卡片 18 洞、隔天的計分卡 72、順序從 IN 開始；另外站在第 10 洞發球台打開＝自動 IN。
# (A) 新手機在長庚（三個九洞）停車場打開：自動上場記錄、前九＝第一個九洞、後九「？▾」→ 前九改第二個 → 記前九（第 5 洞重新整理）→
#     第 9 洞按下一洞不跳面板、只在「？」下面冒小字（照樣能記、重新整理也不問）→ 自己點「？」→ 定位在第三個的發球台預選它（取消、再點） → 後九（轉場後重新整理）→ 最後一洞下一洞不能按 →
#     成績頁兩區、總桿 72 → 匯出備份裡有這一場。
# (C) 前九選錯：林口站在東的發球台、記了 3 洞 → 點東▾ 改西 →「記過的 3 洞搬到 西？」搬過去 → 紀錄、成績頁都是西；
#     再改南選「不用」→ 西的 3 洞還在；南記 1 洞後改回西＋搬過去 → 第 1 洞兩邊都有、不動。
# (D) 補登一場：① 球場 ② 哪一天 → 從第一區開始、後九「？▾」，在第一列改 → 18 洞成績 → 成績頁；另外舊網址 #open=…|add|f,b 照樣能用。
# (E) 過去比賽打開 (D) 那一場：右上角正好那兩格；按「修改」之後改前九＝同一個面板＋搬過去。
# (F) 第一（阿諾、帕瑪兩座 18 洞）：站在帕瑪第 1 洞發球台＝「帕瑪▾」「OUT▾｜IN▾」，第 9 洞下一洞直接到第 10 洞（不問）；
#     混打：點 IN▾ 改阿諾 IN → 兩格都寫哪一座「帕瑪 OUT▾｜阿諾 IN▾」、一排放得下；再點「帕瑪▾」選阿諾＝已經在阿諾的那一區留著、帕瑪記的問搬不搬；選球場的名單「第一」一列（搜「帕瑪」也找得到）。
# (S) 到第一上場、還不知道打哪一座（停車場）：主畫面點「阿諾▾」改帕瑪（沒記過就不問、直接第 1 洞）→ 記 3 洞 → 改阿諾「搬過去」→ 改帕瑪「不用」→ 再記 1 洞 → 改阿諾「搬過去」（第 1 洞兩邊都有、不動）：
#     每一步紀錄的洞數不變、GPS 原值不動、重新整理還在、成績頁都有；大崗山（右 18、左 14 洞）換過去再換回來一樣不丟。
# (G) 沒有定位權限：一樣能開始上場記錄，前九＝第一區，可以改，記得到。
# (P) 上場前規劃：分區的球場、好幾座 18 洞的地方全部攤開，點一下就換、不跳面板；一座 18 洞（礁溪、揚昇）沒有，1→18 一路下一洞（第 10 洞的 key 照舊）；「重置這座球場的規劃」在規劃球場的面板裡。
# (H) 一直沒改對（礁溪實際打 IN、右上角一直是 OUT）：每一下＋都記下當下的 GPS、每洞記成績、下一洞都不卡 → 成績照樣有這一場、總桿對；
#     事後點 OUT▾ 改 IN →「記過的 18 洞也對調？」對調 → 每一洞的紀錄換到真的那一洞、GPS 原值不動。
# (I) 定位離這一洞 400 碼（圖錯了、人不在圖上）：＋照記、GPS 原值不動、記成績、下一洞照常。另外跑 tests/wrongmap.py。
# (K) mi-caddie-nine 是壞的、前九後九的程式丟例外：頁面照樣能＋、記成績、換洞，沒有頁面錯誤。
# 用法：CAD_BASE=http://localhost:埠 python3 tests/nines.py [light|dark] [寬度] [情境字母…]（截圖 MI_OUT，預設 /tmp/golf_tests/）
import asyncio, datetime, json, os, sys, time
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
BASE = os.environ.get("CAD_BASE", "http://localhost:8941") + "/reports/"
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 360; ONLY = set(sys.argv[3:])
OUTD = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}nine_{SCH}{W}_"; ok = []; bad = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra, flush=True)
    if not cond: bad.append(name)
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = cadlib.fill(D); SEC = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]['data']
def crs(short): return next(c for c in SEC if c['short'] == short)
def lj(short, label): return next(j for j, L in enumerate(crs(short)['layouts']) if L['label'] == label)
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def tee(short, j, n):
    H = crs(short)['layouts'][j]['holes'][n]; return ll(H, H['tee'])
def yd(a, b):
    import math; R = 6371000; p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
    return 2 * R * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)) * 1.09361
def parking(short):   # 球場裡、離每一區第一洞的發球台最遠的一個點（某一洞球道的中間）：停車場、球車上那種定位
    C = crs(short); starts = [tee(short, j, a) for j, L in enumerate(C['layouts']) for a in ((0, 9) if len(L['holes']) == 18 and len(C['layouts']) == 1 else (0,))]
    best = None
    for j, L in enumerate(C['layouts']):
        for H in L['holes']:
            if not H.get('ll') or not H.get('pin') or not H.get('tee'): continue
            p = ll(H, [(H['tee'][0] + H['pin'][0]) / 2, (H['tee'][1] + H['pin'][1]) / 2]); d = min(yd(p, t) for t in starts)   # 球道中間（旗桿常在球場邊上，會被當成不在球場）
            if not best or d > best[0]: best = (d, p)
    return best[1]
TODAY = datetime.date.today().isoformat(); Y1 = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
SEG = "()=>[...document.querySelectorAll('.cad-seg button')].map(b=>(b.classList.contains('on')?'*':'')+b.textContent)"
HN = "()=>document.querySelector('.cad-hole .hn b').textContent"
SH = "()=>{const b=document.querySelector('.ask-card b')||document.querySelector('.cad-sheet:not([hidden]) .hd b');return b?b.textContent.replace(/\\u200b/g,''):null}"
CHIPS = "()=>[...document.querySelectorAll('.cad-sheet:not([hidden]) .nine-g button')].filter(b=>!b.closest('[hidden]')).map(b=>(b.classList.contains('on')?'*':'')+b.textContent)"
NK = "()=>JSON.parse(localStorage.getItem('mi-caddie-nine')||'null')"
HOLES = "k=>Object.keys((JSON.parse(localStorage.getItem(k)||'{}').holes)||{})"
async def wait(pg, ms=300): await pg.wait_for_timeout(ms)
async def score(pg, on=2, putts=2, steps=3):
    await pg.click(".cad-finb"); await wait(pg, 350)
    nb = pg.locator(".cad-sheet .nums")
    await nb.nth(0).locator(f'button:text-is("{on}")').first.click(); await wait(pg, 80)
    await nb.nth(1).locator(f'button:text-is("{putts}")').click(); await wait(pg, 80)
    if putts: await nb.nth(2).locator(f'button:text-is("{steps}")').click(); await wait(pg, 80)
    await pg.locator(".cad-sheet .finbar .ok").click(); await wait(pg, 350)
async def nxt(pg): await pg.locator(".cad-nb.nx").first.click(); await wait(pg, 400)
async def newctx(b, g):
    kw = dict(permissions=["geolocation"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 6}) if g else {}
    ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2 if W < 900 else 1, color_scheme=SCH, timezone_id="Asia/Taipei", **kw)
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    await pg.goto(BASE + "caddie.html"); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}")
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3500)
    if g and g[0] != 25.03:   # 在球場：等定位＋球場資料讀到、自動切成上場記錄（機器忙的時候會超過 3.5 秒）
        try: await pg.wait_for_function("()=>(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')).startsWith('上場記錄')&&document.querySelectorAll('.cad-seg button').length===2", timeout=30000); await wait(pg, 800)
        except Exception:   # 沒有自己切（機器忙）：照使用者的走法，按「上場記錄」
            if not await cadlib.at_home(pg): await pg.click("body>.bksq"); await wait(pg, 400)
            await pg.click(".cad-home .ch-live"); await wait(pg, 1800)
    return ctx, pg, errs
async def panel(pg, k=None):   # 左上角 → 四顆大鍵（→ 其中一顆）
    if not await cadlib.at_home(pg): await pg.click("body>.bksq"); await wait(pg, 350)
    if k: await pg.click(f".cad-home .ch-{k}"); await wait(pg, 350)
async def pick_course(pg, name):   # 面板的「換球場 ›」→ 名單點一座 → 回到面板
    await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await wait(pg, 500)
    await pg.wait_for_selector(".cpk-q"); await pg.fill(".cpk-q", name)
    sel = f'.cpk-list .cpk-row[data-s="{name}"]'
    await pg.wait_for_selector(sel, timeout=15000)   # 照簡稱找那一列（全名裡有「林口」的別座球場會排在前面）
    await wait(pg, 200); await pg.locator(sel).first.click(); await wait(pg, 500)
    await pg.wait_for_selector(".cad-sheet .mdbox", timeout=15000)
async def shot_html(pg, name, clip=None):
    await pg.screenshot(path=O + name + ".png", clip=clip)

SLOTS = "()=>[...document.querySelectorAll('.cad-seg button')].length"
MSG = "()=>document.querySelector('.cad-msg')?.textContent||''"
async def top_fit(pg):
    return await pg.evaluate("()=>{const t=document.querySelector('.cad-top').getBoundingClientRect(),q=[...document.querySelectorAll('.cad-top>button:not([hidden]), .cad-seg button')].filter(e=>e.offsetParent);const cut=q.filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent);const out=q.filter(e=>{const r=e.getBoundingClientRect();return r.right>t.right+1||r.left<t.left-1}).map(e=>e.textContent);const rs=q.map(e=>e.getBoundingClientRect()),rows=Math.max(...rs.map(r=>r.top))<Math.min(...rs.map(r=>r.bottom))?1:2;const c=document.querySelector('.cad-course b');return {cut,out,rows,course:c?c.scrollWidth<=c.clientWidth+1:true}}")
def fit_ok(L): return not L['cut'] and not L['out'] and L['rows'] == 1 and L['course']
async def scores(pg, n, on=2, putts=2):
    for i in range(n):
        if i: await nxt(pg)
        await score(pg, on, putts, 3)
async def card_txt(pg, S):
    """成績頁這座球場的那一張：打過的先點開（計分卡、哪一區在展開的大卡片裡），回傳整張的字"""
    return await pg.evaluate("""s=>{const e=[...document.querySelectorAll('.td-card, .rcard')].find(e=>e.innerText.includes(s)&&e.innerText.length<600);if(!e)return '';if(e.matches('.td-card'))return e.innerText;if(!e.matches('.on'))(e.querySelector('.rz-top')||e).click();return document.querySelector('.rcard.on').innerText}""", S)
async def round_of(pg, day, S):
    await pg.goto(BASE + "index.html"); await wait(pg, 2500)
    R = await pg.evaluate("k=>{const A=JSON.parse(localStorage.getItem('mi-caddie-rounds')||'{}');const r=A[k];return r?{holes:Object.keys(r.holes),r}:null}", f"{day}|{S}")
    card = await card_txt(pg, S)
    return R, card
async def next_day(pg, S):   # 隔天打開成績：今天的卡片收進打過的（把存的今天改成昨天來看，看完還原）；回傳完整計分卡的字
    await pg.evaluate("([a,b])=>{const o={};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);o[k]=localStorage[k]}sessionStorage.setItem('__ls',JSON.stringify(o));Object.keys(o).forEach(k=>localStorage.setItem(k,o[k].split(a).join(b)));localStorage.removeItem('mi-caddie-rounds')}", [TODAY, Y1])
    await pg.goto(BASE + "index.html"); await wait(pg, 2500); card = await card_txt(pg, S); n = await pg.locator(".td-card").count(); await shot_html(pg, "nextday_" + S)
    await pg.evaluate("()=>{const o=JSON.parse(sessionStorage.getItem('__ls'));localStorage.clear();Object.keys(o).forEach(k=>localStorage.setItem(k,o[k]))}"); return card if not n else "還有今天的卡片"
async def ask_slot(pg, i):   # 點右上角第 i 格的 ▾
    await pg.locator(".cad-seg button").nth(i).locator(".dd").click(); await wait(pg, 400)
G18 = "()=>{const e=document.querySelector('.cad-g18');return e.hidden?null:e.textContent}"
async def pick18(pg, name):   # 「阿諾▾」→ 選哪一座 18 洞 → 確認
    await pg.click(".cad-g18"); await wait(pg, 400); t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS); await choose(pg, name); return t, ch
STEPS = "()=>[...document.querySelectorAll('.cad-sheet .md-sub:not([hidden]) .md-st')].map(e=>e.textContent)"
async def choose(pg, name):
    await pg.locator(".cad-sheet .nine-g button").filter(has_text=__import__('re').compile('^' + name + '$')).click(); await pg.click(".cad-sheet .finbar .ok"); await wait(pg, 600)

async def run_J(b):
    t0 = time.time(); S = '礁溪'
    ctx, pg, errs = await newctx(b, parking(S))
    m = await cadlib.mode(pg); sg = [x.lstrip('*') for x in await pg.evaluate(SEG)]
    check("J 礁溪停車場打開：上場記錄、右上角「OUT▾｜IN▾」", m.startswith("上場記錄") and (await pg.inner_text(".cad-course")).strip().startswith(S) and sg == ["OUT▾", "IN▾"], (m, sg))
    L = await top_fit(pg); check("J 一排放得下", fit_ok(L), L)
    await shot_html(pg, "j_top0", {"x": 0, "y": 0, "width": W, "height": 330})
    await ask_slot(pg, 0); t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check("J 點 OUT 的 ▾：「前九打哪一區？」OUT／IN", t == "前九打哪一區？" and [x.lstrip('*') for x in ch] == ["OUT", "IN"], (t, ch))
    await choose(pg, "IN")
    check("J 前九改 IN：「IN▾｜OUT▾」（後九自己跟著、不問）、第 10 洞", await pg.evaluate(SEG) == ["*IN▾", "OUT▾"] and await pg.evaluate(HN) == "10" and await pg.evaluate(SH) is None, (await pg.evaluate(SEG), await pg.evaluate(HN)))
    await shot_html(pg, "j_top1", {"x": 0, "y": 0, "width": W, "height": 330})
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3)
    for n in range(8): await nxt(pg); await score(pg, 2, 2, 3)
    await nxt(pg)
    check("J 第 18 洞按下一洞：第 1 洞、不問、「IN▾｜OUT▾」", await pg.evaluate(HN) == "1" and await pg.evaluate(SH) is None and await pg.evaluate(SEG) == ["IN▾", "*OUT▾"], [await pg.evaluate(HN), await pg.evaluate(SEG)])
    await scores(pg, 9)
    nd = await pg.evaluate("()=>document.querySelector('.cad-nb.nx').disabled"); check("J 第 9 洞（最後一洞）：下一洞不能按", await pg.evaluate(HN) == "9" and nd, nd)
    R, card = await round_of(pg, TODAY, S)
    check("J 成績：18 洞、記滿了馬上在打過的（2026-12-25）", R and len(R['holes']) == 18 and "進行中" not in card and "72" in card, (R and len(R['holes']), card))
    await shot_html(pg, "j_results"); card = await next_day(pg, S); check("J 隔天：打過的那一張總桿 72、計分卡 IN 在前", "72" in card and 0 <= card.find("IN") < card.find("OUT"), card)
    check("J 沒有 JS 錯誤", not errs, errs); await ctx.close()
    ctx, pg, errs = await newctx(b, tee(S, 0, 9))
    check("J 站在第 10 洞發球台打開：自動「IN▾｜OUT▾」、第 10 洞", await pg.evaluate(SEG) == ["*IN▾", "OUT▾"] and await pg.evaluate(HN) == "10", [await pg.evaluate(SEG), await pg.evaluate(HN)])
    check("J 沒有 JS 錯誤（2）", not errs, errs)
    await ctx.close(); print(f"  (J) {time.time() - t0:.0f} 秒")

async def run_A(b):
    t0 = time.time(); S = '長庚'; C = crs(S)
    ctx, pg, errs = await newctx(b, parking(S))
    m = await cadlib.mode(pg); sg = await pg.evaluate(SEG)
    await ask_slot(pg, 0); ALL = [x.lstrip('*') for x in await pg.evaluate(CHIPS)]; await pg.click(".cad-sheet .finbar .cxl"); await wait(pg, 300)
    check("A 新手機在長庚停車場：自動上場記錄、長庚、前九＝第一個九洞、「？▾」", m.startswith("上場記錄") and (await pg.inner_text(".cad-course")).strip().startswith(S) and len(ALL) == 3 and [x.lstrip('*') for x in sg] == [ALL[0] + "▾", "？▾"], (m, sg, ALL))
    A1, A2, A3 = ALL; jA2, jA3 = lj(S, next(L['label'] for L in C['layouts'] if A2 in (L['label'],))), lj(S, next(L['label'] for L in C['layouts'] if A3 in (L['label'],)))
    L = await top_fit(pg); check("A 360 寬：［長庚］［X▾］［？▾］一排不截斷", fit_ok(L), L)
    W2 = await pg.evaluate("()=>[...document.querySelectorAll('.cad-seg button')].map(b=>Math.round(b.getBoundingClientRect().width))"); check("A 兩格一樣寬（X 和 ？）", len(W2) == 2 and abs(W2[0] - W2[1]) <= 1, W2)
    await shot_html(pg, "live_top", {"x": 0, "y": 0, "width": W, "height": 330})
    await panel(pg, "live"); check("A 左上角 → 上場記錄：直接回到長庚的地圖、什麼都不問、兩格照舊", not await cadlib.at_home(pg) and await pg.evaluate(SH) is None and (await pg.inner_text(".cad-course")).strip().startswith(S) and await pg.evaluate(SEG) == sg, await pg.evaluate(SEG))
    await ask_slot(pg, 0); await choose(pg, A2)
    check(f"A 前九改 {A2}：「{A2}▾｜？▾」、第 1 洞、不問搬", await pg.evaluate(SEG) == [f"*{A2}▾", "？▾"] and await pg.evaluate(HN) == "1" and await pg.evaluate(SH) is None, (await pg.evaluate(SEG), await pg.evaluate(HN)))
    jA1 = lj(S, next(L['label'] for L in C['layouts'] if L['label'] == A1))
    await ctx.set_geolocation({"latitude": tee(S, jA1, 0)[0], "longitude": tee(S, jA1, 0)[1], "accuracy": 6}); await wait(pg, 2500)
    check(f"A 自己改過前九、球車經過 {A1} 的發球台：前九不被定位改回去", await pg.evaluate(SEG) == [f"*{A2}▾", "？▾"] and await pg.evaluate(HN) == "1", (await pg.evaluate(SEG), await pg.evaluate(HN)))
    await ctx.set_geolocation({"latitude": tee(S, jA2, 0)[0], "longitude": tee(S, jA2, 0)[1], "accuracy": 6}); await wait(pg, 1500)
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3)
    for n in range(2, 6): await nxt(pg); await score(pg, 2, 2, 3)
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000)
    check("A 第 5 洞重新整理：同一座、同兩格、第 5 洞", (await pg.inner_text(".cad-course")).strip().startswith(S) and await pg.evaluate(SEG) == [f"*{A2}▾", "？▾"] and await pg.evaluate(HN) == "5", (await pg.evaluate(SEG), await pg.evaluate(HN)))
    for n in range(6, 10): await nxt(pg); await score(pg, 2, 2, 3)
    await ctx.set_geolocation({"latitude": tee(S, jA3, 0)[0], "longitude": tee(S, jA3, 0)[1], "accuracy": 6}); await wait(pg, 1500)
    await nxt(pg); await wait(pg, 200); tp = await pg.evaluate(TIP)
    check("A 第 9 洞按下一洞：不跳面板、留在第 9 洞、「？」下面冒一行小字", await pg.evaluate(SH) is None and await pg.evaluate(HN) == "9" and tp and "後九" in tp, (await pg.evaluate(SH), tp))
    await shot_html(pg, "hole9_tip")
    await pg.locator(".cad-add:visible").first.click(); await wait(pg, 400); okc = await pg.locator(".cad-sheet:not([hidden]) .finbar .ok").count(); await pg.click(".cad-sheet .finbar .cxl"); await wait(pg, 300)
    check("A 後九還沒選：第 9 洞照樣能記（改成績的面板打得開）", okc == 1)
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000)
    check("A 第 9 洞重新整理：不跳面板、還是「？▾」", await pg.evaluate(SH) is None and await pg.evaluate(SEG) == [f"*{A2}▾", "？▾"] and await pg.evaluate(HN) == "9", await pg.evaluate(SEG))
    await pg.locator(".cad-seg button").nth(1).click(); await wait(pg, 500); t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check(f"A 自己點「？」：「後九打哪一區？」只有 {A1}、{A3}，預選定位所在的 {A3}", t == "後九打哪一區？" and sorted(x.lstrip('*') for x in ch) == sorted([A1, A3]) and f'*{A3}' in ch, (t, ch))
    await shot_html(pg, "turn_sheet")
    await pg.click(".cad-sheet .finbar .cxl"); await wait(pg, 400)
    check("A 取消：留在第 9 洞、「？▾」", await pg.evaluate(HN) == "9" and await pg.evaluate(SEG) == [f"*{A2}▾", "？▾"] and await pg.evaluate(SH) is None, await pg.evaluate(SEG))
    await nxt(pg); check("A 取消後再按下一洞：還是只冒小字、不跳面板", await pg.evaluate(SH) is None and await pg.evaluate(HN) == "9")
    await pg.locator(".cad-seg button").nth(1).click(); await wait(pg, 500)
    await pg.click(".cad-sheet .finbar .ok"); await wait(pg, 700); h9 = await pg.evaluate(HN); await nxt(pg)
    check(f"A 確認（還在第 {h9} 洞）→ 下一洞：{A3} 第 1 洞、「{A2}▾｜{A3}▾」", await pg.evaluate(HN) == "1" and await pg.evaluate(SEG) == [f"{A2}▾", f"*{A3}▾"], [await pg.evaluate(HN), await pg.evaluate(SEG)])
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000)
    check("A 轉場後重新整理：同兩格、後九第 1 洞", await pg.evaluate(SEG) == [f"{A2}▾", f"*{A3}▾"] and await pg.evaluate(HN) == "1", await pg.evaluate(SEG))
    await pg.locator(".cad-seg button").nth(0).click(); await wait(pg, 500)
    check("A 點前九那一格：去前九第 1 洞（看、不改）", await pg.evaluate(SEG) == [f"*{A2}▾", f"{A3}▾"] and await pg.evaluate(HN) == "1" and await pg.evaluate(SH) is None, await pg.evaluate(SEG))
    await pg.locator(".cad-seg button").nth(1).click(); await wait(pg, 500)
    await scores(pg, 9)
    nd = await pg.evaluate("()=>document.querySelector('.cad-nb.nx').disabled"); check("A 後九第 9 洞（最後一洞）：下一洞不能按", await pg.evaluate(HN) == "9" and nd, nd)
    await shot_html(pg, "strip", {"x": 0, "y": 0, "width": W, "height": 800})
    ks = await pg.evaluate(HOLES, "mi-caddie-shots")
    check("A 紀錄：兩區各 9 洞、第一個九洞沒有", sum(k.startswith(f"{S}|{jA2}|") for k in ks) == 9 and sum(k.startswith(f"{S}|{jA3}|") for k in ks) == 9 and len(ks) == 18, ks)
    R, card = await round_of(pg, TODAY, S); c2, c3 = C['layouts'][jA2]['cid'], C['layouts'][jA3]['cid']
    check("A 成績：mi-caddie-rounds 兩區各 9", R and sum(k.startswith(c2 + "_") for k in R['holes']) == 9 and sum(k.startswith(c3 + "_") for k in R['holes']) == 9, R and R['holes'])
    await shot_html(pg, "results"); check("A 成績頁：記滿 18 洞馬上在打過的，總桿 72", "進行中" not in card and "72" in card, card)
    card = await next_day(pg, S); check("A 隔天的場次卡片：兩區的名字、總桿 72", A2 in card and A3 in card and "72" in card, card)
    await pg.goto(BASE + "about.html"); await wait(pg, 1200)
    async with pg.expect_download() as dl: await pg.evaluate("()=>MIBK.export()")
    bk = json.loads(open(await (await dl.value).path(), encoding='utf-8').read()); K = bk.get('keys', bk)
    sh = json.loads(K.get('mi-caddie-shots', '{}')) if isinstance(K.get('mi-caddie-shots'), str) else K.get('mi-caddie-shots', {})
    rr = json.loads(K.get('mi-caddie-rounds', '{}')) if isinstance(K.get('mi-caddie-rounds'), str) else K.get('mi-caddie-rounds', {})
    check("A 匯出備份：有今天 18 洞的紀錄和這一場的成績", len([k for k in (sh.get('holes') or {}) if k.startswith(S + '|')]) == 18 and f"{TODAY}|{S}" in rr and 'mi-caddie-nine' not in K, list(K)[:12])
    check("A 沒有 JS 錯誤", not errs, errs)
    print(f"  (A) {time.time() - t0:.0f} 秒"); await ctx.close()

async def run_C(b):
    t0 = time.time(); S = '林口'; jE, jS, jW = lj(S, '東'), lj(S, '南'), lj(S, '西')
    ctx, pg, errs = await newctx(b, tee(S, jE, 0))
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3); await nxt(pg); await score(pg, 3, 2, 3); await nxt(pg); await score(pg, 2, 1, 2)
    g0 = await pg.evaluate("k=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes[k].s.map(z=>z.g||z.f)", f"{S}|{jE}|1")
    await ask_slot(pg, 0); t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check("C 點東▾：「前九打哪一區？」三區、預選東", t == "前九打哪一區？" and sorted(x.lstrip('*') for x in ch) == sorted(['東', '南', '西']) and '*東' in ch, (t, ch))
    await choose(pg, "西"); q = await pg.evaluate(SH)
    check("C 選西：問「記過的 3 洞搬到 西？」", q == "記過的 3 洞搬到 西？", q)
    await shot_html(pg, "move_ask")
    await pg.click(".ask-ok"); await wait(pg, 700)
    ks = await pg.evaluate(HOLES, "mi-caddie-shots"); g1 = await pg.evaluate("k=>{const r=JSON.parse(localStorage.getItem('mi-caddie-shots')).holes[k];return r&&r.s?r.s.map(z=>z.g||z.f):null}", f"{S}|{jW}|1")
    check("C 搬過去：「西▾｜？▾」、還在第 3 洞、西 1–3 有紀錄、東沒有", await pg.evaluate(SEG) == ["*西▾", "？▾"] and await pg.evaluate(HN) == "3" and all(f"{S}|{jW}|{n}" in ks for n in (1, 2, 3)) and not any(k.startswith(f"{S}|{jE}|") for k in ks), (await pg.evaluate(SEG), ks))
    check("C 搬過去：那一桿的 GPS 原值不動", g1 == g0 and g0, (g0, g1))
    check("C 搬過去：第 3 洞的成績看得到（✎ 改成績）", await pg.locator(".cad-finb").is_hidden(), "")
    R, card = await round_of(pg, TODAY, S); cE, cW, cS = (crs(S)['layouts'][j]['cid'] for j in (jE, jW, jS))
    check("C 成績頁：西 1–3、沒有東", R and sorted(R['holes']) == sorted(f"{cW}_{n}" for n in (1, 2, 3)), R and R['holes'])
    await pg.goto(BASE + "caddie.html"); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000)
    await ask_slot(pg, 0); await choose(pg, "南"); q = await pg.evaluate(SH)
    check("C 改南：再問搬不搬（3 洞）", q == "記過的 3 洞搬到 南？", q)
    await pg.click(".ask-no"); await wait(pg, 600); ks = await pg.evaluate(HOLES, "mi-caddie-shots"); msg = await pg.evaluate(MSG)
    check("C 不用：「南▾｜？▾」、西的 3 洞還在、訊息寫西記的還在", await pg.evaluate(SEG) == ["*南▾", "？▾"] and all(f"{S}|{jW}|{n}" in ks for n in (1, 2, 3)) and "西 記的還在" in msg, (await pg.evaluate(SEG), ks, msg))
    await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 300); await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 300)
    check("C 南第 1 洞", await pg.evaluate(HN) == "1")
    await score(pg, 2, 2, 3)
    await ask_slot(pg, 0); await choose(pg, "西"); q = await pg.evaluate(SH)
    check("C 南記 1 洞後改回西：問搬 1 洞", q == "記過的 1 洞搬到 西？", q)
    await pg.click(".ask-ok"); await wait(pg, 600); ks = await pg.evaluate(HOLES, "mi-caddie-shots"); msg = await pg.evaluate(MSG)
    check("C 目標那一洞已經有東西：兩邊都不動、訊息寫出來", f"{S}|{jS}|1" in ks and f"{S}|{jW}|1" in ks and "第 1 洞兩邊都有" in msg and await pg.evaluate(SEG) == ["*西▾", "？▾"], (ks, msg))
    R, card = await round_of(pg, TODAY, S)
    check("C 「不用」不丟資料：成績頁西 1–3＋南 1", R and sorted(R['holes']) == sorted([f"{cW}_1", f"{cW}_2", f"{cW}_3", f"{cS}_1"]), R and R['holes'])
    check("C 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (C) {time.time() - t0:.0f} 秒")

async def run_DE(b):
    t0 = time.time(); S = '林口'; jE, jS, jW = lj(S, '東'), lj(S, '南'), lj(S, '西')
    ctx, pg, errs = await newctx(b, (25.03, 121.56))
    await panel(pg, "add"); await pick_course(pg, S); await wait(pg, 300)
    st = await pg.evaluate(STEPS); check("D 補登：只有 ① 球場 ② 哪一天？", st == ["① 球場", "② 哪一天？"], st)
    await shot_html(pg, "add_panel")
    await pg.click(".cad-sheet .mdbox .finbar .ok"); await wait(pg, 3500)
    m = await cadlib.mode(pg); md = f"{int(Y1[5:7])}/{int(Y1[8:])}"; sg0 = await pg.evaluate(SEG); hn0 = await pg.evaluate(HN)
    await ask_slot(pg, 0); ALL = [x.lstrip('*') for x in await pg.evaluate(CHIPS)]
    check("D 確認：補登昨天、從第一區開始、後九「？▾」、第 1 洞", m == "補登 " + md and sg0 == [f"*{ALL[0]}▾", "？▾"] and hn0 == "1", (m, sg0, hn0, ALL))
    await choose(pg, "南"); check("D 前九改南：還沒記過就不問、直接南第 1 洞", await pg.evaluate(SEG) == ["*南▾", "？▾"] and await pg.evaluate(HN) == "1" and await pg.evaluate(SH) is None, await pg.evaluate(SEG))
    await ask_slot(pg, 0); await choose(pg, "西"); await pg.locator(".cad-seg button").nth(1).click(); await wait(pg, 400); await choose(pg, "東")
    check("D 前九西、後九東：「西▾｜東▾」、西第 1 洞", await pg.evaluate(SEG) == ["*西▾", "東▾"] and await pg.evaluate(HN) == "1", await pg.evaluate(SEG))
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000); check("D 重新整理：同一天、同兩格", (await cadlib.mode(pg)) == "補登 " + md and await pg.evaluate(SEG) == ["*西▾", "東▾"], await pg.evaluate(SEG))
    await scores(pg, 9); await nxt(pg)
    check("D 西第 9 洞按下一洞：東第 1 洞、不問", await pg.evaluate(HN) == "1" and await pg.evaluate(SEG) == ["西▾", "*東▾"] and await pg.evaluate(SH) is None, await pg.evaluate(SEG))
    await scores(pg, 9)
    R, card = await round_of(pg, Y1, S); cE, cW = crs(S)['layouts'][jE]['cid'], crs(S)['layouts'][jW]['cid']
    check("D 成績：西 9＋東 9、總桿 72", R and sum(k.startswith(cW + "_") for k in R['holes']) == 9 and sum(k.startswith(cE + "_") for k in R['holes']) == 9 and "72" in card, (R and R['holes'], card))
    print(f"  (D) {time.time() - t0:.0f} 秒"); t0 = time.time()
    await pg.goto(BASE + "caddie.html"); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000)
    await pg.goto("about:blank"); await pg.goto(BASE + f"caddie.html#open={Y1}|{S}"); await pg.wait_for_selector(".cad-course"); await wait(pg, 3500)   # 從成績點那一場進來（桿弟首頁的「過去的比賽」2026-12-26 拿掉了）
    m = await cadlib.mode(pg)
    check("E 過去的比賽：「過去」、球場名後面 M/D、右上角正好「西▾｜東▾」", m == "過去 " + md and await pg.evaluate(SEG) == ["*西▾", "東▾"], (m, await pg.evaluate(SEG)))
    await pg.click(".cad-add"); await wait(pg, 400)
    if await pg.locator(".cad-sheet .finbar .cxl").count(): await pg.click(".cad-sheet .finbar .cxl"); await wait(pg, 300)
    await ask_slot(pg, 0); t = await pg.evaluate(SH); await choose(pg, "南"); q = await pg.evaluate(SH)
    check("E 按「修改」之後改前九：同一個面板、問「記過的 9 洞搬到 南？」", t == "前九打哪一區？" and q == "記過的 9 洞搬到 南？", (t, q))
    await pg.click(".ask-ok"); await wait(pg, 700)
    post = await pg.evaluate("d=>Object.keys(((JSON.parse(localStorage.getItem('mi-caddie-post')||'{}')[d])||{}).holes||{})", Y1)
    check("E 搬過去：「南▾｜東▾」、紀錄南 9＋東 9", await pg.evaluate(SEG) == ["*南▾", "東▾"] and sum(k.startswith(f"{S}|{jS}|") for k in post) == 9 and sum(k.startswith(f"{S}|{jE}|") for k in post) == 9 and not any(k.startswith(f"{S}|{jW}|") for k in post), (await pg.evaluate(SEG), post))
    R, card = await round_of(pg, Y1, S); cS = crs(S)['layouts'][jS]['cid']
    check("E 成績頁：南 9＋東 9、總桿 72", R and sum(k.startswith(cS + "_") for k in R['holes']) == 9 and sum(k.startswith(cE + "_") for k in R['holes']) == 9 and "南" in card and "72" in card, (R and R['holes'], card))
    y2 = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()   # 舊網址帶「前九,後九」照樣能用
    await pg.goto(BASE + "about.html"); await pg.goto(BASE + f"caddie.html#open={y2}|{S}|||add|{jE}:0,{jW}:0"); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000)
    check("D 舊網址 |add|f,b：「東▾｜西▾」", await pg.evaluate(SEG) == ["*東▾", "西▾"] and (await cadlib.mode(pg)).startswith("補登 "), await pg.evaluate(SEG))
    check("D／E 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (E) {time.time() - t0:.0f} 秒")

async def run_F(b):
    t0 = time.time(); S = '第一'; jA, jP = lj(S, 'Arnold'), lj(S, 'Palmer')
    ctx, pg, errs = await newctx(b, tee(S, jP, 0))
    crsn = lambda: pg.evaluate("()=>document.querySelector('.cad-course b').textContent")
    check("F 第一帕瑪發球台：「第一」「帕瑪▾」「OUT▾｜IN▾」", await pg.evaluate(SEG) == ["*OUT▾", "IN▾"] and await crsn() == "第一" and await pg.evaluate(G18) == "帕瑪▾", [await pg.evaluate(SEG), await crsn(), await pg.evaluate(G18)])
    L = await top_fit(pg); check("F 一排放得下（球場名不截斷）", fit_ok(L), L)
    await shot_html(pg, "first_live", {"x": 0, "y": 0, "width": W, "height": 330})
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3)
    for n in range(8): await nxt(pg)
    await nxt(pg); check("F 第 9 洞按下一洞：不問、到帕瑪第 10 洞、「OUT▾｜*IN▾」", await pg.evaluate(SH) is None and await pg.evaluate(HN) == "10" and await pg.evaluate(SEG) == ["OUT▾", "*IN▾"], (await pg.evaluate(SH), await pg.evaluate(HN), await pg.evaluate(SEG)))
    await ask_slot(pg, 1); t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check("F 點 IN▾：「後九打哪一區？」同一組寫 OUT／IN 在前、別組寫組名，預選 IN", t == "後九打哪一區？" and ch == ["OUT", "*IN", "阿諾 OUT", "阿諾 IN"], (t, ch))
    await shot_html(pg, "first_turn")
    await choose(pg, "阿諾 IN")
    check("F 混打改阿諾 IN：第 10 洞、兩格都寫哪一座「帕瑪OUT▾｜阿諾IN▾」", await pg.evaluate(HN) == "10" and await pg.evaluate(SEG) == ["帕瑪OUT▾", "*阿諾IN▾"] and await crsn() == "第一", [await pg.evaluate(HN), await pg.evaluate(SEG), await crsn()])
    L = await top_fit(pg); check("F 混打一排不截斷", fit_ok(L), L)
    W2 = await pg.evaluate("()=>[...document.querySelectorAll('.cad-seg button')].map(b=>Math.round(b.getBoundingClientRect().width))"); check("F 兩格一樣寬", len(W2) == 2 and abs(W2[0] - W2[1]) <= 1, W2)
    await score(pg, 2, 2, 3); await shot_html(pg, "first_top", {"x": 0, "y": 0, "width": W, "height": 330})
    ks = await pg.evaluate(HOLES, "mi-caddie-shots"); check("F 紀錄：第一|帕瑪|1、第一|阿諾|10", f"{S}|{jP}|1" in ks and f"{S}|{jA}|10" in ks, ks)
    R, card = await round_of(pg, TODAY, S); cA, cP = crs(S)['layouts'][jA]['cid'], crs(S)['layouts'][jP]['cid']
    check("F 成績：帕瑪 1、阿諾 10 各在自己的分區", R and f"{cP}_1" in R['holes'] and f"{cA}_10" in R['holes'], R and R['holes'])
    check("F 沒有 JS 錯誤", not errs, errs)
    await ctx.close()
    # 選球場：第一只有一列、小卡「選這座」；選好直接進地圖，哪一座 18 洞在主畫面選
    ctx, pg, errs = await newctx(b, (25.03, 121.56))
    await panel(pg, "live"); await pg.click(".cad-sheet .lv-oth"); await wait(pg, 500); await pg.fill(".cpk-q", "帕瑪"); await wait(pg, 600)
    rows = await pg.evaluate("()=>[...document.querySelectorAll('.cpk-list .cpk-row')].map(r=>r.dataset.s)")
    check("F 搜「帕瑪」找到第一、一列", rows == [S], rows)
    await pg.fill(".cpk-q", S); await wait(pg, 600)
    rows = await pg.evaluate("s=>[...document.querySelectorAll(`.cpk-list .cpk-row[data-s=\"${s}\"] .n`)].map(n=>n.firstChild.textContent)", S)
    check("F 選球場的名單：「第一」一列", rows == ["第一"], rows)
    await pg.evaluate("s=>document.querySelector(`.tw-map .pn[data-s=\"${s}\"]`).dispatchEvent(new MouseEvent('click',{bubbles:true}))", S); await wait(pg, 600)
    cb = await pg.evaluate("()=>[...document.querySelectorAll('.cpk-card .cc-go')].map(b=>b.textContent)"); check("F 地圖小卡：「選這座」", cb == ["選這座"], cb)
    await shot_html(pg, "first_picker")
    await pg.locator(".cpk-card .cc-go").first.click(); await wait(pg, 1200)
    check("F 選這座：直接進地圖、沒有面板，「第一」「阿諾▾」「OUT▾｜IN▾」、第 1 洞", await pg.evaluate(SH) is None and await cadlib.mode(pg) == "上場記錄" and await crsn() == "第一" and await pg.evaluate(G18) == "阿諾▾" and await pg.evaluate(SEG) == ["*OUT▾", "IN▾"] and await pg.evaluate(HN) == "1", (await crsn(), await pg.evaluate(SEG), await pg.evaluate(HN)))
    await cadlib.plan(pg, S, ok=False); st = await pg.evaluate(STEPS); check("F 規劃球場面板：① 去哪一座？② 加進行事曆？，不問哪一座 18 洞", st == ["① 去哪一座？", "② 加進行事曆？"] and await pg.evaluate(CHIPS) == [], st); await pg.click(".cad-sheet .finbar .cxl"); await wait(pg, 300)
    await panel(pg, "add"); st = await pg.evaluate(STEPS); check("F 補登面板：① 球場 ② 哪一天？，不問哪一座 18 洞", st == ["① 球場", "② 哪一天？"] and await pg.evaluate(CHIPS) == [], st); await pg.click(".cad-sheet .finbar .cxl"); await wait(pg, 300)
    await cadlib.live(pg)
    t, ch = await pick18(pg, "帕瑪")
    check("F 點「阿諾▾」：「打哪一座 18 洞？」阿諾、帕瑪 → 帕瑪 OUT▾｜IN▾、紀錄的 key 是帕瑪", t == "打哪一座 18 洞？" and ch == ["*阿諾", "帕瑪"] and await pg.evaluate(G18) == "帕瑪▾" and await pg.evaluate(SEG) == ["*OUT▾", "IN▾"] and (await pg.evaluate(NK))['f'] == f"{jP}:0" and (await pg.evaluate(NK))['b'] == f"{jP}:9", (t, ch, await pg.evaluate(SEG), await pg.evaluate(NK)))
    check("F 選球場沒有 JS 錯誤", not [e for e in errs if 'eolocation' not in e], errs)
    await ctx.close(); print(f"  (F) {time.time() - t0:.0f} 秒")

async def run_S(b):
    t0 = time.time(); S = '第一'; jA, jP = lj(S, 'Arnold'), lj(S, 'Palmer'); C = crs(S); cA, cP = C['layouts'][jA]['cid'], C['layouts'][jP]['cid']
    ctx, pg, errs = await newctx(b, parking(S))
    if await pg.evaluate(G18) != "阿諾▾": await pick18(pg, "阿諾")   # 停車場的定位落在哪一座的球道不一定
    check("S 到第一（停車場）：上場記錄、「阿諾▾」「OUT▾｜IN▾」", await cadlib.mode(pg) == "上場記錄" and await pg.evaluate(G18) == "阿諾▾" and [x.lstrip('*') for x in await pg.evaluate(SEG)] == ["OUT▾", "IN▾"], (await pg.evaluate(G18), await pg.evaluate(SEG)))
    await pick18(pg, "帕瑪")
    check("S 改帕瑪：沒記過就不問、直接第 1 洞", await pg.evaluate(G18) == "帕瑪▾" and await pg.evaluate(SEG) == ["*OUT▾", "IN▾"] and await pg.evaluate(HN) == "1" and await pg.evaluate(SH) is None, (await pg.evaluate(SEG), await pg.evaluate(HN)))
    G = {}
    for n in range(3):
        g = tee(S, jP, n); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 6}); await wait(pg, 1300)
        if n: await nxt(pg)
        await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3); G[n + 1] = await pg.evaluate(GS, f"{S}|{jP}|{n + 1}")
    ks = await pg.evaluate(HOLES, "mi-caddie-shots"); check("S 記了帕瑪 1–3", sorted(ks) == sorted(f"{S}|{jP}|{n}" for n in (1, 2, 3)) and all(G[n] and near(G[n][0], tee(S, jP, n - 1)) for n in G), (ks, G))
    t, ch = await pick18(pg, "阿諾"); q = await pg.evaluate(SH)
    check("S 再改阿諾：問「記過的 3 洞搬到 阿諾？」", q == "記過的 3 洞搬到 阿諾？", q); await shot_html(pg, "s_move_ask")
    await pg.click(".ask-ok"); await wait(pg, 700); ks = await pg.evaluate(HOLES, "mi-caddie-shots"); g1 = [await pg.evaluate(GS, f"{S}|{jA}|{n}") for n in (1, 2, 3)]
    check("S 搬過去：阿諾 1–3、帕瑪沒有、GPS 原值不動、還在第 3 洞", sorted(ks) == sorted(f"{S}|{jA}|{n}" for n in (1, 2, 3)) and g1 == [G[n] for n in (1, 2, 3)] and await pg.evaluate(HN) == "3" and await pg.evaluate(G18) == "阿諾▾", (ks, await pg.evaluate(HN)))
    await pick18(pg, "帕瑪"); await pg.click(".ask-no"); await wait(pg, 600); ks = await pg.evaluate(HOLES, "mi-caddie-shots"); msg = await pg.evaluate(MSG); await pg.locator(".cad-sc").click(); await wait(pg, 300); card = await pg.inner_text(".cad-sheet .scp"); await pg.click(".cad-sheet .scp-h .x")
    check("S 改帕瑪「不用」：阿諾 1–3 還在、訊息寫出來、成績表照樣列阿諾", len(ks) == 3 and all(k.startswith(f"{S}|{jA}|") for k in ks) and "阿諾記的 3 洞還在" in msg.replace("\n", "") and await pg.evaluate(G18) == "帕瑪▾" and "阿諾" in card, (ks, msg, card))
    for _ in range(3):
        if await pg.evaluate(HN) != "1": await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 300)
    await score(pg, 3, 2, 3)
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3500); ks = await pg.evaluate(HOLES, "mi-caddie-shots")
    check("S 重新整理：帕瑪、4 洞都在", await pg.evaluate(G18) == "帕瑪▾" and len(ks) == 4 and f"{S}|{jP}|1" in ks, ks)
    await pick18(pg, "阿諾"); q = await pg.evaluate(SH); await pg.click(".ask-ok"); await wait(pg, 600); ks = await pg.evaluate(HOLES, "mi-caddie-shots"); msg = await pg.evaluate(MSG)
    check("S 再改阿諾「搬過去」：第 1 洞兩邊都有、都不動，寫出來", q == "記過的 1 洞搬到 阿諾？" and len(ks) == 4 and "第 1 洞兩邊都有" in msg, (q, ks, msg))
    R, card = await round_of(pg, TODAY, S); check("S 成績頁：4 洞一洞不少", R and sorted(R['holes']) == sorted([f"{cA}_1", f"{cA}_2", f"{cA}_3", f"{cP}_1"]), R and R['holes'])
    check("S 沒有 JS 錯誤", not errs, errs); await ctx.close()
    # 大崗山：右 18 洞、左 14 洞
    S = '大崗山'; Ls = crs(S)['layouts']; j18 = next(j for j, L in enumerate(Ls) if len(L['holes']) == 18); j14 = 1 - j18
    ctx, pg, errs = await newctx(b, (25.03, 121.56))
    await cadlib.live(pg, S); await wait(pg, 900)
    n18 = (await pg.evaluate(G18) or "").rstrip("▾"); check("S 大崗山：18 洞那一座、「OUT▾｜IN▾」", await pg.evaluate(SEG) == ["*OUT▾", "IN▾"], (n18, await pg.evaluate(SEG)))
    await score(pg, 2, 2, 3); await pg.locator(".cad-seg button").nth(1).click(); await wait(pg, 500)
    for n in range(7):
        await score(pg, 2, 2, 3)
        if n < 6: await nxt(pg)
    k0 = await pg.evaluate(HOLES, "mi-caddie-shots"); await pg.click(".cad-g18"); await wait(pg, 400); nm14 = [x for x in await pg.evaluate(CHIPS) if not x.startswith('*')][0]; await choose(pg, nm14)
    q = await pg.evaluate(SH); await pg.click(".ask-ok"); await wait(pg, 700); ks = await pg.evaluate(HOLES, "mi-caddie-shots"); msg = await pg.evaluate(MSG)
    check("S 大崗山 1、10–16 搬到 14 洞那一座：對得到的 1、10–14 搬、15、16 留在原本那一座", len(k0) == 8 and q == f"記過的 8 洞搬到 {nm14}？" and len(ks) == 8 and sum(k.startswith(f"{S}|{j14}|") for k in ks) == 6 and f"{n18}記的 2 洞還在" in msg.replace("\n", ""), (q, ks, msg))
    L = await top_fit(pg); check("S 大崗山 14 洞那一座：一排放得下", fit_ok(L), (L, await pg.evaluate(SEG)))
    await pick18(pg, n18); await pg.click(".ask-ok"); await wait(pg, 700); ks = await pg.evaluate(HOLES, "mi-caddie-shots")
    check("S 大崗山再搬回來：8 洞和原本一樣", sorted(ks) == sorted(k0), (k0, ks))
    check("S 大崗山沒有 JS 錯誤", not [e for e in errs if 'eolocation' not in e], errs)
    await ctx.close(); print(f"  (S) {time.time() - t0:.0f} 秒")

async def run_G(b):
    t0 = time.time(); S = '林口'
    ctx, pg, errs = await newctx(b, None)
    await cadlib.live(pg, S); await wait(pg, 800)
    if await pg.locator(".ask-ok").count(): await pg.click(".ask-ok"); await wait(pg, 200)   # 沒有定位權限的說明
    sg = await pg.evaluate(SEG); m = await cadlib.mode(pg)
    await ask_slot(pg, 0); ALL = [x.lstrip('*') for x in await pg.evaluate(CHIPS)]
    check("G 沒有定位權限：上場記錄、林口、右上角兩格（前九＝第一區）、第 1 洞", m.startswith("上場記錄") and sg == [f"*{ALL[0]}▾", "？▾"] and await pg.evaluate(HN) == "1", (m, sg, ALL))
    await choose(pg, "東")
    check("G 改成東：沒有紀錄就不問、「東▾｜？▾」", await pg.evaluate(SEG) == ["*東▾", "？▾"] and await pg.evaluate(SH) is None, await pg.evaluate(SEG))
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3); await nxt(pg); await score(pg, 2, 2, 3)
    ks = await pg.evaluate(HOLES, "mi-caddie-shots"); jE = lj(S, '東')
    check("G 記得到：東 1、2 洞", f"{S}|{jE}|1" in ks and f"{S}|{jE}|2" in ks, ks)
    check("G 沒有 JS 錯誤", not [e for e in errs if 'eolocation' not in e], errs)
    await ctx.close(); print(f"  (G) {time.time() - t0:.0f} 秒")

async def run_P(b):
    t0 = time.time()
    ctx, pg, errs = await newctx(b, (25.03, 121.56))
    for S, want, pick in (('林口', ['西', '東', '南'], '南'), ('南寶', ['A', 'B', 'C'], 'B'), ('斑芝花', ['青山', '黃金', '綠水'], '綠水'), ('台北', ['A', 'B', 'C', 'D'], 'D')):
        await cadlib.plan(pg, S); await wait(pg, 900)
        sg = await pg.evaluate(SEG); m = await cadlib.mode(pg); L = await top_fit(pg); W2 = await pg.evaluate("()=>[...document.querySelectorAll('.cad-seg button')].map(b=>Math.round(b.getBoundingClientRect().width))"); hh = await pg.evaluate("()=>document.querySelector('.cad-seg').getBoundingClientRect().height")
        check(f"P {S} 規劃：{'｜'.join(want)} 全部攤開、一樣寬、44 px 以上、一排放得下", m == "規劃" and sorted(x.lstrip('*') for x in sg) == sorted(want) and len(set(W2)) == 1 and hh >= 44 and fit_ok(L), (m, sg, W2, hh, L))
        await shot_html(pg, f"plan_top_{S}", {"x": 0, "y": 0, "width": W, "height": 330})
        await pg.locator(".cad-seg button").filter(has_text=pick).click(); await wait(pg, 500); hn = await pg.evaluate(HN)
        check(f"P {S} 點{pick}：一下就換、不跳面板、那一區第一洞", "*" + pick in await pg.evaluate(SEG) and hn in ("1", "10") and await pg.evaluate(SH) is None, (await pg.evaluate(SEG), hn))
    # 第一的阿諾、帕瑪是兩座 18 洞：規劃時「阿諾｜帕瑪」點一下就換，各自 1→18、不分 OUT／IN
    S = '第一'; jP = lj(S, 'Palmer')
    await cadlib.plan(pg, S); await wait(pg, 900)
    sg = await pg.evaluate(SEG); check("P 第一規劃：「阿諾｜帕瑪」", sg == ["*阿諾", "帕瑪"] and await pg.evaluate(G18) is None, sg)
    await pg.locator(".cad-seg button").filter(has_text="帕瑪").click(); await wait(pg, 600)
    L = await top_fit(pg); check("P 第一點帕瑪：第 1 洞、一排放得下", await pg.evaluate(SEG) == ["阿諾", "*帕瑪"] and fit_ok(L) and await pg.evaluate(HN) == "1", (await pg.evaluate(SEG), L, await pg.evaluate(HN)))
    await shot_html(pg, "plan_top_第一", {"x": 0, "y": 0, "width": W, "height": 330})
    for i in range(9): await nxt(pg)
    hn = await pg.evaluate(HN)
    check("P 第一 帕瑪規劃：第 9 洞下一洞＝第 10 洞", hn == "10", hn)
    for i in range(8): await nxt(pg)
    nd = await pg.evaluate("()=>document.querySelector('.cad-nb.nx').disabled")
    check("P 第一 帕瑪規劃：第 18 洞下一洞按不下去（不跳到阿諾）", await pg.evaluate(HN) == "18" and nd, (await pg.evaluate(HN), nd))
    # 一組 18 洞（揚昇、礁溪）的規劃不分 OUT／IN（使用者 2026-12-21）：右上角沒有那一格、球場名拿到寬度，1→18 一路下一洞
    for S in ('礁溪', '揚昇'):
        await cadlib.plan(pg, S); await wait(pg, 900)
        sg = await pg.evaluate(SEG); hid = await pg.evaluate("()=>document.querySelector('.cad-seg').hidden"); L = await top_fit(pg)
        cw = await pg.evaluate("()=>{const t=document.querySelector('.cad-top').getBoundingClientRect(),c=document.querySelector('.cad-course').getBoundingClientRect();return Math.round(t.right-c.right)}")
        check(f"P {S} 規劃（一組 18 洞）：右上角沒有 OUT／IN、球場名拿到寬度", sg == [] and hid and fit_ok(L) and cw <= 2, (sg, hid, L, cw))
        await shot_html(pg, f"plan_top_{S}", {"x": 0, "y": 0, "width": W, "height": 330})
    while await pg.evaluate(HN) != "1": await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 300)
    for i in range(9): await nxt(pg)
    hn = await pg.evaluate(HN)
    check("P 揚昇規劃：第 9 洞下一洞＝第 10 洞（不問、不跳面板）", hn == "10" and await pg.evaluate(SH) is None, (hn, await pg.evaluate(SH)))
    q = await pg.evaluate("()=>{const r=document.querySelector('.cad-hd').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}"); await pg.mouse.move(*q); await pg.mouse.down(); await wait(pg, 450); await pg.mouse.move(q[0] + 4, q[1] + 40, steps=8); await wait(pg, 150); await pg.mouse.up(); await wait(pg, 400); await pg.click(".cad-msg .cad-planq"); await wait(pg, 500)   # 規劃沒有「＋」，拖落點、按確認（2026-12-23）
    v = await pg.evaluate("()=>Object.keys((JSON.parse(localStorage.getItem('mi-caddie-view')||'{}').holes)||{}).filter(k=>k.startsWith('揚昇|'))")
    check("P 揚昇規劃第 10 洞：key 照舊「揚昇|0|10」", v == ["揚昇|0|10"], v)
    for i in range(8):
        await nxt(pg)
        if i == 0 and await pg.locator(".ask-card button", has_text="先跳過").count(): await pg.locator(".ask-card button", has_text="先跳過").click(); await wait(pg, 400)   # 第 10 洞規劃了一桿、沒記成績：先問一次
    hn = await pg.evaluate(HN); nd = await pg.evaluate("()=>document.querySelector('.cad-nb.nx').disabled")
    check("P 揚昇規劃：第 18 洞下一洞按不下去", hn == "18" and nd and await pg.evaluate(SEG) == [], (hn, nd))
    await cadlib.plan(pg, "揚昇", ok=False)
    rl = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .md-sub:not([hidden]) .md-rst .rs-rml');return b?b.textContent:null}")
    check("P 有規劃：規劃球場面板下面「重置這座球場的規劃（1 洞）」", rl == "重置這座球場的規劃（1 洞）", rl)
    await pg.click(".cad-sheet .md-sub:not([hidden]) .md-rst .rs-rml"); await wait(pg, 200)
    q = await pg.evaluate("()=>document.querySelector('.ask-card').innerText.replace(/\u200b/g,'')")
    await pg.click(".ask-ok"); await wait(pg, 600)
    v = await pg.evaluate("()=>Object.keys((JSON.parse(localStorage.getItem('mi-caddie-view')||'{}').holes)||{}).filter(k=>k.startsWith('揚昇|'))")
    check("P 重置：先問再清、清完連結不見", "重置揚昇的規劃？" in q and "1 洞" in q and v == [] and await pg.locator(".cad-sheet .md-rst").count() == 0, (q, v))
    await pg.click(".cad-sheet .mdbox .finbar .cxl"); await wait(pg, 300)
    check("P 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (P) {time.time() - t0:.0f} 秒")

async def to_h1(pg):   # 停車場的定位可能把人帶到前九的別洞：往回走到第 1 洞
    for _ in range(18):
        if await pg.evaluate(HN) == "1": return
        await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 250)
TIP = "()=>{const e=document.querySelector('.cad-ctip');return e?e.textContent:null}"
GS = "k=>{const r=(JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}').holes||{})[k];return r&&r.s?r.s.map(z=>z.g||z.f||null):null}"
def near(a, b, tol=2e-5): return a and b and abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol

async def run_H(b):
    t0 = time.time(); S = '礁溪'
    ctx, pg, errs = await newctx(b, parking(S))
    check("H 礁溪停車場：「OUT▾｜IN▾」", [x.lstrip('*') for x in await pg.evaluate(SEG)] == ["OUT▾", "IN▾"], await pg.evaluate(SEG))
    await to_h1(pg)
    want = {}; okp = True
    for n in range(18):
        real = (n + 9) % 18; g = tee(S, 0, real)
        await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 6}); await wait(pg, 1300)
        if n: await nxt(pg)
        await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3)
        hn = await pg.evaluate(HN); want[hn] = g
        gs = await pg.evaluate(GS, f"{S}|0|{hn}"); okp = okp and bool(gs) and near(gs[0], g)
    check("H 一直沒改：18 洞每一下＋都記到當下的 GPS（實際在另一半的發球台）", okp and len(want) == 18, list(want)[:4])
    nd = await pg.evaluate("()=>document.querySelector('.cad-nb.nx').disabled"); check("H 打完 18 洞、下一洞一路沒卡", await pg.evaluate(HN) == "18" and nd)
    R, card = await round_of(pg, TODAY, S)
    check("H 成績頁照樣有這一場：記滿 18 洞、總桿 72", R and len(R['holes']) == 18 and "72" in card, (R and len(R['holes']), card))
    await pg.goto("about:blank"); await pg.goto(BASE + f"caddie.html#open={TODAY}|{S}"); await pg.wait_for_selector(".cad-course"); await wait(pg, 3000)   # 打完的一場先只能看，按「修改」才改得了（2026-12-25）
    await pg.click(".cad-add"); await wait(pg, 400)
    if await pg.locator(".cad-sheet .finbar .cxl").count(): await pg.click(".cad-sheet .finbar .cxl"); await wait(pg, 300)   # 打完的一場那顆是「修改成績」，直接打開這一洞的成績
    await ask_slot(pg, 0); await choose(pg, "IN"); q = await pg.evaluate(SH)
    check("H 事後改前九 IN：問「記過的 18 洞也對調？」", q == "記過的 18 洞也對調？", q)
    await shot_html(pg, "swap_ask")
    await pg.click(".ask-ok"); await wait(pg, 800)
    okg = True
    for hn, g in want.items():
        real = str((int(hn) + 8) % 18 + 1); gs = await pg.evaluate(GS, f"{S}|0|{real}"); okg = okg and bool(gs) and near(gs[0], g)
    check("H 對調：每一洞的紀錄到了真的那一洞、GPS 原值不動、「IN▾｜OUT▾」", okg and [x.lstrip('*') for x in await pg.evaluate(SEG)] == ["IN▾", "OUT▾"], await pg.evaluate(SEG))
    R, card = await round_of(pg, TODAY, S); card = await next_day(pg, S)
    check("H 改過之後成績：18 洞，隔天的計分卡 72、IN 在前", R and len(R['holes']) == 18 and "72" in card and 0 <= card.find("IN") < card.find("OUT"), card)
    check("H 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (H) {time.time() - t0:.0f} 秒")

async def run_I(b):
    t0 = time.time(); S = '礁溪'
    ctx, pg, errs = await newctx(b, parking(S))
    far = tee(S, 0, 0); far = (far[0] + 0.0036, far[1] + 0.0036)
    check("I 這個點離第 1 洞發球台 400 碼以上", yd(far, tee(S, 0, 0)) > 400, yd(far, tee(S, 0, 0)))
    await to_h1(pg)
    await ctx.set_geolocation({"latitude": far[0], "longitude": far[1], "accuracy": 6}); await wait(pg, 2500)
    m = await cadlib.mode(pg)
    await cadlib.club(pg); await wait(pg, 600); await score(pg, 3, 2, 3)
    gs = await pg.evaluate(GS, f"{S}|0|1"); p0 = await pg.evaluate("k=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes[k].s[0].p", f"{S}|0|1")
    check("I 離圖 400 碼：還是上場記錄、＋記下 GPS 原值、成績記好", m.startswith("上場記錄") and gs and near(gs[0], far) and await pg.locator(".cad-finb").is_hidden(), (m, gs))
    await nxt(pg); check("I 下一洞照常", await pg.evaluate(HN) == "2")
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 4000)
    gs2 = await pg.evaluate(GS, f"{S}|0|1"); p1 = await pg.evaluate("k=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes[k].s[0].p", f"{S}|0|1")
    check("I 重新整理之後：那一桿的 GPS、位置都沒被自動改", gs2 == gs and p1 == p0, (gs, gs2, p0, p1))
    check("I 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (I) {time.time() - t0:.0f} 秒")

async def run_K(b):
    t0 = time.time(); S = '林口'; jE = lj(S, '東')
    for i, bad in enumerate([f'{{"day":"{TODAY}","d":"{TODAY}","sh":"林口","f":"9:9","b":{{"x":1}},"mem":"bad"}}', 'not json{', f'{{"day":"{TODAY}","d":"{TODAY}","sh":"林口","f":"{jE}:0","b":"{jE}:0","man":1}}', '[1,2,3]']):
        ctx, pg, errs = await newctx(b, tee(S, jE, 0))
        await pg.evaluate("v=>localStorage.setItem('mi-caddie-nine',v)", bad); await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3500)
        h0 = await pg.evaluate(HN); await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3); await nxt(pg); h1 = await pg.evaluate(HN)
        ks = await pg.evaluate(HOLES, "mi-caddie-shots")
        check(f"K 壞的 mi-caddie-nine（{i + 1}）：＋、記成績、下一洞照常、右上角最多兩格", len(ks) == 1 and h1 != h0 and await pg.evaluate(SLOTS) <= 2, (h0, h1, ks, await pg.evaluate(SEG)))
        check(f"K（{i + 1}）沒有頁面錯誤", not errs, errs); await ctx.close()
    ctx, pg, errs = await newctx(b, tee(S, jE, 0))
    await pg.evaluate("()=>{RNINE.parts=()=>{throw new Error('boom')}}")
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3); await nxt(pg); h1 = await pg.evaluate(HN)
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3)
    ks = await pg.evaluate(HOLES, "mi-caddie-shots"); lg = await pg.evaluate("()=>{try{if(window.__cadLogFlush)__cadLogFlush()}catch(e){}return localStorage.getItem('mi-caddie-log')||''}")
    check("K 前九後九的程式丟例外：還是能＋、記成績、到下一洞", len(ks) == 2 and h1 == "2", (ks, h1))
    check("K 例外記在紀錄（nineerr）、沒有頁面錯誤", "nineerr" in lg and not errs, (errs, len(lg)))
    await ctx.close(); print(f"  (K) {time.time() - t0:.0f} 秒")

async def main():
    T = time.time()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for k, f in (("J", run_J), ("A", run_A), ("C", run_C), ("D", run_DE), ("F", run_F), ("S", run_S), ("G", run_G), ("H", run_H), ("I", run_I), ("K", run_K), ("P", run_P)):
            if ONLY and k not in ONLY: continue
            try: await f(b)
            except Exception as e: check(f"{k} 跑到一半出錯", False, repr(e)[:400])
        await b.close()
    print(f"共 {time.time() - T:.0f} 秒；" + ("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過：" + "、".join(bad)))
asyncio.run(main())
sys.exit(0 if all(ok) else 1)
