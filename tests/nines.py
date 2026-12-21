# 前九、後九打哪一區（使用者 2026-12-21，docs/2026-12/2026-12-21_前九後九.md）：照真的一場走一遍（假定位）。
# (A) 林口（南／東／西三個九洞）上場記錄：面板預選 GPS 的球場和「② 先打哪一區？」→ 記第 1 洞一桿＋成績、前九每洞記成績 →
#     第 9 洞按下一洞跳「後九打哪一區？」（定位移到西的發球台 → 預選西），改選南 → 南第 1 洞；上面那一排切來切去、點選到的那一格改區，紀錄都不會不見；
#     後九記完 → 下一洞不能按；計分卡條、成績頁的那一場（mi-caddie-rounds、場次卡片）寫東、南。
# (B) 揚昇（一組 18 洞）：定位在第 10 洞發球台 → 預選 IN、從第 10 洞開始，18 洞按下一洞到第 1 洞（不問）；點 IN▾ 改成 OUT 前九。
# (C) 第一（阿諾、帕瑪兩組 18 洞＝四個區）：預選帕瑪 OUT，第 9 洞跳「後九打哪一區？」預選帕瑪 IN，改選阿諾 IN → 阿諾第 10 洞，兩邊的紀錄 key 對。
# (D) 上場前規劃：不問前九；上面那一排列出全部的區（林口 3、第一 4，放不下左右滑、字不截斷），點哪一區就看哪一區；有規劃時「重置這座球場的規劃」在面板裡。
# (E) 補登一場：① 球場 ② 哪一天 ③ 打哪兩區（預選上次的組合）→ 打開補登那一天、從選的前九開始、前九打完接後九。
# 用法：CAD_BASE=http://localhost:埠 python3 tests/nines.py [light|dark] [寬度]（截圖 MI_OUT，預設 /tmp/golf_tests/）
import asyncio, datetime, json, os, sys, time
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
BASE = os.environ.get("CAD_BASE", "http://localhost:8941") + "/reports/"
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 360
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
TODAY = datetime.date.today().isoformat(); Y1 = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
SEG = "()=>[...document.querySelectorAll('.cad-seg button')].map(b=>(b.classList.contains('on')?'*':'')+b.textContent)"
HN = "()=>document.querySelector('.cad-hole .hn b').textContent"
SH = "()=>{const b=document.querySelector('.cad-sheet:not([hidden]) .hd b');return b?b.textContent:null}"
CHIPS = "()=>[...document.querySelectorAll('.cad-sheet:not([hidden]) .nine-g button')].filter(b=>!b.closest('[hidden]')&&!b.closest('.nine-row')).map(b=>(b.classList.contains('on')?'*':'')+b.textContent)"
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
    ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2 if W < 900 else 1, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 6})
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    await pg.goto(BASE + "caddie.html"); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}")
    await pg.reload(); await pg.wait_for_selector(".cad-course"); await wait(pg, 3500)
    return ctx, pg, errs
async def panel(pg, k=None):
    await pg.click(".cad-mode"); await wait(pg, 350)
    if k: await pg.click(f".cad-sheet .md-pick[data-k={k}]"); await wait(pg, 350)
async def pick_course(pg, name):
    await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await wait(pg, 500)
    await pg.wait_for_selector(".cpk-q"); await pg.fill(".cpk-q", name)
    await pg.wait_for_function("n=>{const r=document.querySelector('.cpk-list .cpk-row');return r&&r.textContent.includes(n)}", arg=name, timeout=15000)   # 機器忙的時候名單還沒照搜尋重畫，點到的是舊的第一列
    await wait(pg, 200); await pg.locator(".cpk-list .cpk-row", has_text=name).first.click(); await wait(pg, 500)
    await pg.wait_for_selector(".cad-sheet .mdbox", timeout=15000)
async def shot_html(pg, name, clip=None):
    await pg.screenshot(path=O + name + ".png", clip=clip)

async def run_A(b):
    t0 = time.time(); S = '林口'; jE, jS, jW = lj(S, '東'), lj(S, '南'), lj(S, '西')
    ctx, pg, errs = await newctx(b, tee(S, jE, 0))
    await panel(pg)
    st = await pg.evaluate("()=>{const s=document.querySelector('.cad-sheet .md-sub:not([hidden])');return [document.querySelector('.cad-sheet .md-pick.on').dataset.k,s.querySelector('.md-cn').textContent,[...s.querySelectorAll('.md-st')].map(e=>e.textContent)]}")
    ch = await pg.evaluate(CHIPS)
    check("A 面板：上場記錄、① 林口、② 先打哪一區？", st == ["live", "林口", ["① 球場", "② 先打哪一區？"]], st)
    check("A ② 三區、預選 GPS 所在的東", sorted(x.lstrip('*') for x in ch) == sorted(['東', '南', '西']) and '*東' in ch, ch)
    await shot_html(pg, "live_panel")
    await pg.click(".cad-sheet .mdbox .finbar .ok"); await wait(pg, 600)
    check("A 確認：東第 1 洞、上面「東▾｜後九？」", await pg.evaluate(SEG) == ["*東▾", "後九？"] and await pg.evaluate(HN) == "1", [await pg.evaluate(SEG), await pg.evaluate(HN)])
    nk = await pg.evaluate(NK); check("A mi-caddie-nine：前九東、後九還沒選", nk and nk['f'] == f"{jE}:0" and nk['b'] is None and nk['sh'] == S, nk)
    await shot_html(pg, "live_top", {"x": 0, "y": 0, "width": W, "height": 330})
    # 第 1 洞：一桿＋成績；之後每洞記成績
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3)
    for n in range(2, 10):
        await nxt(pg); await score(pg, 2, 2, 3)
    check("A 第 9 洞記完、還在東", await pg.evaluate(HN) == "9" and (await pg.evaluate(SEG))[0] == "*東▾", [await pg.evaluate(HN), await pg.evaluate(SEG)])
    await ctx.set_geolocation({"latitude": tee(S, jW, 0)[0], "longitude": tee(S, jW, 0)[1], "accuracy": 6}); await wait(pg, 1500)
    await nxt(pg)
    t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check("A 第 9 洞按下一洞：跳「後九打哪一區？」、只有西和南、預選定位所在的西", t == "後九打哪一區？" and sorted(x.lstrip('*') for x in ch) == ['南', '西'] and '*西' in ch, (t, ch))
    await shot_html(pg, "turn_sheet")
    await pg.locator(".cad-sheet .nine-g button", has_text="南").click(); await pg.click(".cad-sheet .finbar .ok"); await wait(pg, 700)
    check("A 改選南：南第 1 洞、上面「東｜南▾」", await pg.evaluate(HN) == "1" and await pg.evaluate(SEG) == ["東", "*南▾"], [await pg.evaluate(HN), await pg.evaluate(SEG)])
    nk = await pg.evaluate(NK); check("A mi-caddie-nine：東＋南", nk['f'] == f"{jE}:0" and nk['b'] == f"{jS}:0", nk)
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 3, 1, 2)
    # 切回東看、再回南：都在
    await pg.locator(".cad-seg button", has_text="東").click(); await wait(pg, 500)
    s1 = await pg.evaluate(SEG); h1 = await pg.evaluate(HN)
    await pg.locator(".cad-seg button", has_text="南").click(); await wait(pg, 500)
    ks = await pg.evaluate(HOLES, "mi-caddie-shots")
    check("A 上面那一排切東、切回南", s1 == ["*東▾", "南"] and h1 == "1" and await pg.evaluate(SEG) == ["東", "*南▾"], (s1, h1))
    check("A 紀錄：東 9 洞、南 1 洞", sum(k.startswith(f"{S}|{jE}|") for k in ks) == 9 and sum(k.startswith(f"{S}|{jS}|") for k in ks) == 1, ks)
    # 點選到的那一格（南▾）改成西 → 南的紀錄還在、上面多一格南；再改回南
    await pg.locator(".cad-seg button.on").click(); await wait(pg, 400)
    t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check("A 點南▾：「後九打哪一區？」預選南", t == "後九打哪一區？" and '*南' in ch and not any('東' in x for x in ch), (t, ch))
    await pg.locator(".cad-sheet .nine-g button", has_text="西").click(); await pg.click(".cad-sheet .finbar .ok"); await wait(pg, 700)
    sg = await pg.evaluate(SEG); msg = await pg.evaluate("()=>document.querySelector('.cad-msg')?.textContent||''")
    check("A 改成西：西第 1 洞、上面「東｜西▾｜南」、南記的還在", await pg.evaluate(HN) == "1" and sg == ["東", "*西▾", "南"] and "南 記的還在" in msg, (sg, msg))
    ks2 = await pg.evaluate(HOLES, "mi-caddie-shots"); check("A 改區不動紀錄", sorted(ks2) == sorted(ks), ks2)
    await shot_html(pg, "fix_top", {"x": 0, "y": 0, "width": W, "height": 330})
    await pg.locator(".cad-seg button.on").click(); await wait(pg, 400)
    await pg.locator(".cad-sheet .nine-g button", has_text="南").click(); await pg.click(".cad-sheet .finbar .ok"); await wait(pg, 700)
    check("A 改回南：「東｜南▾」、南第 1 洞有成績", await pg.evaluate(SEG) == ["東", "*南▾"] and await pg.evaluate(HN) == "1" and await pg.locator(".cad-finb").is_hidden(), await pg.evaluate(SEG))
    for n in range(2, 10):
        await nxt(pg); await score(pg, 2, 2, 3)
    nd = await pg.evaluate("()=>document.querySelector('.cad-nb.nx').disabled")
    check("A 南第 9 洞（後九最後一洞）：下一洞不能按", await pg.evaluate(HN) == "9" and nd, nd)
    for n in range(8): await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 250)
    check("A 上一洞一路回到南第 1 洞", await pg.evaluate(HN) == "1" and (await pg.evaluate(SEG))[1] == "*南▾", await pg.evaluate(SEG))
    await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 400)
    check("A 南第 1 洞按上一洞：東第 9 洞", await pg.evaluate(HN) == "9" and (await pg.evaluate(SEG))[0] == "*東▾", [await pg.evaluate(HN), await pg.evaluate(SEG)])
    run = await pg.evaluate("()=>document.querySelector('.cad-card').innerText")
    check("A 計分卡條：東這九洞＋「南 +」", "南" in run and "東" in run, run)
    await shot_html(pg, "strip", {"x": 0, "y": 0, "width": W, "height": 800})
    # 成績頁
    await pg.goto(BASE + "index.html"); await wait(pg, 2500)
    R = await pg.evaluate("k=>{const A=JSON.parse(localStorage.getItem('mi-caddie-rounds')||'{}');return A[k]?Object.keys(A[k].holes):null}", f"{TODAY}|{S}")
    cE, cS = crs(S)['layouts'][jE]['cid'], crs(S)['layouts'][jS]['cid']
    check("A mi-caddie-rounds：東 9＋南 9", R and sum(k.startswith(cE + "_") for k in R) == 9 and sum(k.startswith(cS + "_") for k in R) == 9, R)
    card = await pg.evaluate("s=>{const c=[...document.querySelectorAll('.rc, .rcard, .card, article, section div')].find(e=>e.innerText&&e.innerText.includes(s)&&e.innerText.length<600);return c?c.innerText:document.body.innerText.slice(0,800)}", S)
    check("A 成績頁的場次卡片寫東、南", "東" in card and "南" in card, card)
    await shot_html(pg, "results")
    check("A 沒有 JS 錯誤", not errs, errs)
    print(f"  (A) {time.time() - t0:.0f} 秒"); return ctx, pg, errs

async def run_E(ctx, pg, errs):
    t0 = time.time(); S = '林口'; jE, jS, jW = lj(S, '東'), lj(S, '南'), lj(S, '西')
    await pg.goto(BASE + "caddie.html"); await wait(pg, 3000)
    await panel(pg, "add")
    st = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-sub:not([hidden]) .md-st')].map(e=>e.textContent)")
    check("E 補登：① 球場 ② 哪一天？③ 打哪兩區？", st == ["① 球場", "② 哪一天？", "③ 打哪兩區？"], st)
    rows = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-sub:not([hidden]) .nine-row')].map(r=>[...r.querySelectorAll('button')].map(b=>(b.classList.contains('on')?'*':'')+b.textContent))")
    check("E ③ 預選上次的組合：前九東、後九南（後九不列前九）", len(rows) == 2 and '*東' in rows[0] and '*南' in rows[1] and not any('東' in x for x in rows[1]), rows)
    await pg.evaluate("()=>document.querySelector('.cad-sheet .md-sub:not([hidden]) .nine-row').scrollIntoView({block:'center'})"); await wait(pg, 200)
    await shot_html(pg, "add_panel")
    await pg.locator(".cad-sheet .md-sub:not([hidden]) .nine-row").nth(0).locator("button", has_text="西").click(); await wait(pg, 200)
    rows = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-sub:not([hidden]) .nine-row')].map(r=>[...r.querySelectorAll('button')].map(b=>(b.classList.contains('on')?'*':'')+b.textContent))")
    check("E 前九改西：後九還是南、不列西", '*西' in rows[0] and '*南' in rows[1] and not any('西' in x for x in rows[1]), rows)
    await pg.locator(".cad-sheet .md-sub:not([hidden]) .nine-row").nth(1).locator("button", has_text="東").click(); await wait(pg, 200)
    await pg.click(".cad-sheet .mdbox .finbar .ok"); await wait(pg, 3500)
    m = (await pg.inner_text(".cad-mode")).strip(); md = f"{int(Y1[5:7])}/{int(Y1[8:])}"
    check("E 確認：補登昨天、西第 1 洞、上面「西▾｜東」", m == "補登 " + md and await pg.evaluate(HN) == "1" and await pg.evaluate(SEG) == ["*西▾", "東"], (m, await pg.evaluate(SEG)))
    nk = await pg.evaluate(NK); check("E mi-caddie-nine：d＝昨天、西＋東", nk and nk['d'] == Y1 and nk['f'] == f"{jW}:0" and nk['b'] == f"{jE}:0", nk)
    await score(pg, 2, 2, 3)
    post = await pg.evaluate("d=>Object.keys(((JSON.parse(localStorage.getItem('mi-caddie-post')||'{}')[d])||{}).holes||{})", Y1)
    check("E 補登的成績記在西第 1 洞", f"{S}|{jW}|1" in post, post)
    for n in range(8): await nxt(pg)
    await nxt(pg)
    check("E 西第 9 洞按下一洞：東第 1 洞、不問", await pg.evaluate(HN) == "1" and await pg.evaluate(SEG) == ["西", "*東▾"] and await pg.evaluate(SH) is None, (await pg.evaluate(SEG), await pg.evaluate(SH)))
    check("E 沒有 JS 錯誤", not errs, errs)
    print(f"  (E) {time.time() - t0:.0f} 秒")

async def run_B(b):
    t0 = time.time(); S = '揚昇'
    ctx, pg, errs = await newctx(b, tee(S, 0, 9))
    await panel(pg); ch = await pg.evaluate(CHIPS)
    check("B 揚昇：② OUT／IN、預選定位所在的 IN", ch == ["OUT", "*IN"], ch)
    await pg.click(".cad-sheet .mdbox .finbar .ok"); await wait(pg, 600)
    check("B 確認：第 10 洞、上面「IN▾｜OUT」（後九不用問）", await pg.evaluate(HN) == "10" and await pg.evaluate(SEG) == ["*IN▾", "OUT"], [await pg.evaluate(HN), await pg.evaluate(SEG)])
    for n in range(8): await nxt(pg)
    await nxt(pg)
    check("B 第 18 洞按下一洞：第 1 洞、不問", await pg.evaluate(HN) == "1" and await pg.evaluate(SH) is None and await pg.evaluate(SEG) == ["IN", "*OUT"], [await pg.evaluate(HN), await pg.evaluate(SEG)])
    await pg.locator(".cad-nb.pv").first.click(); await wait(pg, 400)
    check("B 第 1 洞按上一洞：第 18 洞", await pg.evaluate(HN) == "18")
    await pg.locator(".cad-seg button.on").click(); await wait(pg, 400)
    t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check("B 點 IN▾：「前九打哪一區？」OUT／IN、預選 IN", t == "前九打哪一區？" and ch == ["OUT", "*IN"], (t, ch))
    await pg.locator(".cad-sheet .nine-g button", has_text="OUT").click(); await pg.click(".cad-sheet .finbar .ok"); await wait(pg, 600)
    check("B 改成 OUT 開始：第 9 洞（同一個位置）、上面「OUT▾｜IN」", await pg.evaluate(HN) == "9" and await pg.evaluate(SEG) == ["*OUT▾", "IN"], [await pg.evaluate(HN), await pg.evaluate(SEG)])
    await nxt(pg); check("B 第 9 洞按下一洞：第 10 洞", await pg.evaluate(HN) == "10")
    check("B 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (B) {time.time() - t0:.0f} 秒")

async def run_C(b):
    t0 = time.time(); S = '第一'; jA, jP = lj(S, 'Arnold'), lj(S, 'Palmer')
    ctx, pg, errs = await newctx(b, tee(S, jP, 0))
    await panel(pg); ch = await pg.evaluate(CHIPS)
    check("C 第一：② 四區、預選帕瑪 OUT", sorted(x.lstrip('*') for x in ch) == sorted(["阿諾 OUT", "阿諾 IN", "帕瑪 OUT", "帕瑪 IN"]) and "*帕瑪 OUT" in ch, ch)
    await shot_html(pg, "first_panel")
    await pg.click(".cad-sheet .mdbox .finbar .ok"); await wait(pg, 600)
    check("C 確認：帕瑪第 1 洞、「帕瑪 OUT▾｜後九？」", await pg.evaluate(HN) == "1" and await pg.evaluate(SEG) == ["*帕瑪 OUT▾", "後九？"] and (await pg.inner_text(".cad-course")).strip() == "第一", [await pg.evaluate(SEG), await pg.inner_text(".cad-course")])
    await cadlib.club(pg); await wait(pg, 300); await score(pg, 2, 2, 3)
    for n in range(8): await nxt(pg)
    await nxt(pg); t = await pg.evaluate(SH); ch = await pg.evaluate(CHIPS)
    check("C 第 9 洞按下一洞：「後九打哪一區？」三區、預選帕瑪 IN", t == "後九打哪一區？" and len(ch) == 3 and "*帕瑪 IN" in ch, (t, ch))
    await shot_html(pg, "first_turn")
    await pg.locator(".cad-sheet .nine-g button", has_text="阿諾 IN").click(); await pg.click(".cad-sheet .finbar .ok"); await wait(pg, 700)
    check("C 改選阿諾 IN：第 10 洞、「帕瑪 OUT｜阿諾 IN▾」", await pg.evaluate(HN) == "10" and await pg.evaluate(SEG) == ["帕瑪 OUT", "*阿諾 IN▾"], [await pg.evaluate(HN), await pg.evaluate(SEG)])
    await score(pg, 2, 2, 3)
    ks = await pg.evaluate(HOLES, "mi-caddie-shots")
    check("C 紀錄：第一|帕瑪|1、第一|阿諾|10", f"{S}|{jP}|1" in ks and f"{S}|{jA}|10" in ks, ks)
    await shot_html(pg, "first_top", {"x": 0, "y": 0, "width": W, "height": 330})
    await pg.goto(BASE + "index.html"); await wait(pg, 2000)
    R = await pg.evaluate("k=>{const A=JSON.parse(localStorage.getItem('mi-caddie-rounds')||'{}');return A[k]?Object.keys(A[k].holes):null}", f"{TODAY}|{S}")
    cA, cP = crs(S)['layouts'][jA]['cid'], crs(S)['layouts'][jP]['cid']
    check("C mi-caddie-rounds：帕瑪 1、阿諾 10 各在自己的分區", R and f"{cP}_1" in R and f"{cA}_10" in R, R)
    check("C 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (C) {time.time() - t0:.0f} 秒")

async def run_D(b):
    t0 = time.time()
    ctx, pg, errs = await newctx(b, (25.03, 121.56))
    for S, n in (('林口', 3), ('第一', 4), ('揚昇', 2)):
        await panel(pg, "view")
        check(f"D {S} 規劃：面板裡不問前九", await pg.locator(".cad-sheet .md-sub:not([hidden]) .md-nine").count() == 0)
        await pick_course(pg, S); await pg.click(".cad-sheet .mdbox .finbar .ok"); await wait(pg, 900)
        sg = await pg.evaluate(SEG); m = await pg.evaluate("()=>document.querySelector('.cad-mode').textContent")
        lay = await pg.evaluate("()=>{const s=document.querySelector('.cad-seg'),r=s.getBoundingClientRect(),top=document.querySelector('.cad-top').getBoundingClientRect();return {cut:[...s.querySelectorAll('button')].some(b=>b.scrollWidth>b.clientWidth+1||b.getBoundingClientRect().height>r.height),wrap:new Set([...s.querySelectorAll('button')].map(b=>Math.round(b.offsetTop))).size,inrow:r.right<=top.right+1&&r.left>=top.left-1,course:(()=>{const c=document.querySelector('.cad-course b');return c.scrollWidth<=c.clientWidth+1})()}}")
        check(f"D {S} 規劃：上面那一排列出全部 {n} 區、字不截斷不換行、在這一排裡、球場名完整", m.startswith("上場前規劃") and len(sg) == n and not any("後九" in x or "▾" in x for x in sg) and not lay['cut'] and lay['wrap'] == 1 and lay['inrow'] and lay['course'], (m, sg, lay))
        if S != '揚昇': await shot_html(pg, f"plan_top_{S}", {"x": 0, "y": 0, "width": W, "height": 330})
        last = sg[-1].lstrip('*')
        await pg.evaluate("t=>{const b=[...document.querySelectorAll('.cad-seg button')].find(x=>x.textContent===t);b.click()}", last); await wait(pg, 600)
        on = await pg.evaluate("()=>document.querySelector('.cad-seg button.on')?.textContent"); hn = await pg.evaluate(HN)
        check(f"D {S} 規劃：點最後一區（{last}）就看那一區", on == last and hn in ("1", "10"), (on, hn))
        vis = await pg.evaluate("()=>{const s=document.querySelector('.cad-seg').getBoundingClientRect(),b=document.querySelector('.cad-seg button.on').getBoundingClientRect();return b.left>=s.left-1&&b.right<=s.right+1}")
        check(f"D {S} 規劃：選到的那一區在看得到的地方", vis)
    # 規劃記一桿 → 面板「重置這座球場的規劃（1 洞）」
    await pg.click(".cad-add"); await wait(pg, 400); await pg.locator(".cad-sheet .finbar .ok").click(); await wait(pg, 500)
    await panel(pg)
    rl = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .md-sub:not([hidden]) .md-rst .rs-rml');return b?b.textContent:null}")
    check("D 有規劃：上場前規劃下面「重置這座球場的規劃（1 洞）」", rl == "重置這座球場的規劃（1 洞）", rl)
    await pg.click(".cad-sheet .md-sub:not([hidden]) .md-rst .rs-rml"); await wait(pg, 200)
    q = await pg.evaluate("()=>document.querySelector('.cad-sheet .md-rst').textContent")
    await pg.click(".cad-sheet .md-sub:not([hidden]) .md-rst .rs-rmy"); await wait(pg, 600)
    v = await pg.evaluate("()=>Object.keys((JSON.parse(localStorage.getItem('mi-caddie-view')||'{}').holes)||{}).filter(k=>k.startsWith('揚昇|'))")
    check("D 重置：先問再清、清完連結不見", "重置揚昇的 1 洞規劃？" in q and v == [] and await pg.locator(".cad-sheet .md-rst").count() == 0, (q, v))
    await pg.click(".cad-sheet .mdbox .finbar .cxl"); await wait(pg, 300)
    check("D 沒有 JS 錯誤", not errs, errs)
    await ctx.close(); print(f"  (D) {time.time() - t0:.0f} 秒")

async def main():
    T = time.time()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg, errs = await run_A(b); await run_E(ctx, pg, errs); await ctx.close()
        await run_B(b); await run_C(b); await run_D(b)
        await b.close()
    print(f"共 {time.time() - T:.0f} 秒；" + ("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過：" + "、".join(bad)))
asyncio.run(main())
