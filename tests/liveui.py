# 上場畫面簡化（使用者 2026-12-27，docs/2026-12/2026-12-27_上場畫面簡化.md）：從頭到尾照一場球走（假定位），每個階段截圖。
#   A 建議框：最上面固定「建議 N ON」、① ② ③ 照順序、正在跑的那一桿寫和地圖上一樣的碼數（黃色慢慢閃）、按下一次＋才停住變綠；沒有「重新規劃」，走動、重新載入、看別洞再回來建議都不變
#   B 開打之後還沒打的只寫球桿      C 切上果嶺那一桿寫「切球 約30」（10 碼一格，打球中也寫）、按＋預選自己的兩支切球桿其中一支；球袋的切球桿最多兩支
#   D 18 洞沒有任何區的按鍵、1–18、從第 10 洞開打、好幾座 18 洞只有「阿諾▾」、九洞組合「前九 A」「後九 B」、舊的紀錄照常讀得到
#   E 下面那一列上面的九格：0／+1／+2、漏記「?」、現在這一洞框起來、點了打開成績表
# 情境：w18＝八里整場、w10＝揚昇從第 10 洞開打、nine＝南寶（後九打完前九才選）、g18＝第一（阿諾、混打）、bag＝球袋、old＝舊的紀錄、plan＝規劃、post＝補登
#   steady＝好幾洞從開球逐步記到上果嶺（每一桿都打到建議的距離）：N ON、列數、建議框和「記錄成績」的位置只在按＋時才可能變，不會先少再多；同一桿旁邊只有一張小牌
#   fix＝2026-12-27 測試員從頭走過找到的（記錄成績永遠記這一洞、連點兩下、桿數不合、權限路徑、斷線、一定選一個球位…）
# 用法：CAD_BASE=http://127.0.0.1:埠 liveui.py [light|dark] [寬度] [情境…]；截圖 $MI_OUT（預設 /tmp/golf_tests/）liveui_*.png；MI_H＝高度（預設 793）
import asyncio, os, sys, json, datetime
from playwright.async_api import async_playwright
A = sys.argv[1:]; TH = A[0] if A and A[0] in ("light", "dark") else "light"; W = next((int(x) for x in A if x.isdigit()), 393); HH = int(os.environ.get("MI_H", "793"))
ALL = ["fix", "steady", "w18", "w10", "nine", "g18", "bag", "old", "plan", "post"]; WHAT = [x for x in A if x in ALL] or ALL; SV = list(sys.argv); sys.argv = sys.argv[:1]
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"; sys.path.insert(0, R0 + "tests"); import quickcam as Q, cadlib  # noqa
B = Q.B; O = os.environ.get("MI_OUT", "/tmp/golf_tests/") + f"liveui_{TH[0]}{W}_"; DATA = Q.DATA; CI = Q.CI; ok = []; TD = Q.TD
def check(n, c, x=""):
    ok.append((bool(c), n)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
S = """()=>{const q=(s,r)=>[...(r||document).querySelectorAll(s)].filter(e=>e.getClientRects().length),t=e=>e?e.textContent.replace(/[\\u200b\\s]+/g,' ').trim():null,br=q('.cad-map>.hud.br')[0];
return {hole:t(q('.cad-hole .hn')[0]).replace(/ /g,''),seg:q('.cad-seg button').map(b=>(b.classList.contains('on')?'*':'')+t(b)),g18:t(q('.cad-g18')[0]),hd:br?t(br.querySelector('.hd')):null,first:br&&br.firstElementChild?t(br.firstElementChild):null,
rows:br?q('.r',br).map(r=>({c:r.classList.contains('plan')?'P':'D',i:t(r.querySelector('i')),b:t(r.querySelector('b')),y:t(r.querySelector('span')),x:t(r),col:getComputedStyle(r).color,top:Math.round(r.getBoundingClientRect().top)})):[],live:t(document.querySelector('.cad-map text.cad-seg.live')),segs:[...document.querySelectorAll('.cad-map text.cad-seg')].map(t),
tl:t(q('.cad-map>.hud.tl')[0]),tags:q('.cad-map>.cad-tag.pl').map(t),rp:q('.rplan').length,ns:q('.cad-ns>span').map(e=>({h:t(e.querySelector('u')),v:t(e.querySelector('b')),c:e.className,fs:parseFloat(getComputedStyle(e.querySelector('b')||e).fontSize)})),sc:t(q('.cad-lvb .cad-sc')[0]),nx:!document.querySelector('.cad-nb.nx').disabled,pv:!document.querySelector('.cad-nb.pv').disabled,tip:t(document.querySelector('.cad-ctip')),dec:window.__cadDec}}"""
async def st(g): return await g.evaluate(S)
async def shot(g, n): await g.screenshot(path=O + n + ".png")
CHY = lambda y: y.startswith("約") and y[1:].isdigit() and int(y[1:]) % 10 == 0
NOY = lambda x: CHY(x["y"]) if x["b"] == "切球" else not x["y"]   # 開打之後還沒打的只寫球桿；最後的「切球」照樣寫大約幾碼（使用者 2026-12-31）
def cd(c): return c["d"] if isinstance(c, dict) else c
class Walk:
    """一個人拿著手機走一場：在球洞上的幾成（f）移動，按＋、記成績、下一洞"""
    def __init__(s, c, g, sh): s.c, s.g, s.sh, s.C = c, g, sh, DATA[CI(sh)]
    def H(s, j, h): return next(x for x in s.C["layouts"][j]["holes"] if x["h"] == h)
    async def at(s, j, h, f, ms=700):
        q = Q.ll(s.H(j, h), Q.along(s.H(j, h), f)); await s.c.set_geolocation({"latitude": q[0], "longitude": q[1], "accuracy": 5}); await s.g.wait_for_timeout(ms)
    async def plus(s, club=None, pp=False):
        await s.g.click(".cad-add"); await s.g.wait_for_selector(".cad-sheet .nwclub, .cad-sheet .clubs3"); await s.g.wait_for_timeout(200)
        if pp: await s.g.click('.cad-sheet .lies button[data-l="G"]')
        elif club: await s.g.click(f'.cad-sheet .clubs3 button[data-c="{club}"]')
        sel = await s.g.evaluate("()=>(document.querySelector('.cad-sheet .clubs3 .on')||{dataset:{}}).dataset.c"); await s.g.click(".cad-sheet .finbar .ok"); await s.g.wait_for_timeout(350); return sel
    async def score(s, on, putts=2, steps=5):
        g = s.g; await g.click(".cad-finb"); await g.wait_for_timeout(250)
        for k, v in enumerate([on, putts, steps]):
            b = g.locator(".cad-sheet .nums").nth(k).locator("button", has_text=__import__("re").compile(f"^{v}$"))
            if "on" not in (await b.get_attribute("class") or "").split(): await b.click(); await g.wait_for_timeout(60)
        await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(350)
    async def ask(s, yes=None):
        a = s.g.locator(".ask-card"); 
        if not await a.count(): return None
        t = (await a.inner_text()).replace("​", "")
        if yes is not None: await s.g.wait_for_timeout(600); await s.g.click(".ask-ok" if yes else ".ask-no"); await s.g.wait_for_timeout(400)
        return t
    async def next(s): await s.g.click(".cad-nb.nx"); await s.g.wait_for_timeout(400)
    async def holes(s): return await s.g.evaluate("k=>Object.entries(JSON.parse(localStorage.getItem('mi-caddie-shots')).holes).filter(e=>e[0].startsWith(k+'|')).map(e=>[e[0],e[1].on,e[1].putts,(e[1].s||[]).length])", s.sh)
async def go(b, sh, j=0, h=1, done=(), nine=None, **k):
    o, X = Q.state(sh, j, h, done=done, nine=nine, **k); c = await Q.ctx(b, W, HH, TH, Q.where(X, 0)); er = []; g = await Q.openp(c, o, er, TH); return c, g, Walk(c, g, sh), er
NUM = Q.NUMS

async def twice(g, sel):   # 同一個位置連點兩下（隔 0.12 秒）
    q = await g.locator(sel).bounding_box(); x, y = q["x"] + q["width"] / 2, q["y"] + q["height"] / 2; await g.touchscreen.tap(x, y); await g.wait_for_timeout(120); await g.touchscreen.tap(x, y); return x, y
TT = "()=>{const e=document.querySelector('.cad-sheet:not([hidden]) .hd b');return e?e.textContent.replace(/[\\u200b　]/g,' '):null}"
async def fix_score(b):
    # 1 記錄成績永遠記現在看的這一洞；漏記的從九格進去
    c, g, w, er = await go(b, "八里"); await w.at(0, 1, 0); await w.plus("1W"); await w.next(); await w.ask(False); await w.at(0, 2, 0); z = await st(g); f = (await g.inner_text(".cad-finb")).replace("\n", ""); await shot(g, "f_第1洞漏記到第2洞"); await g.click(".cad-finb"); await g.wait_for_timeout(300); t = await g.evaluate(TT)
    check("第 1 洞漏記、站在第 2 洞：鍵還是「記錄成績」、打開的是第 2 洞", "記錄成績" in f and "補記" not in f and t and "第 2 洞" in t, (f, t)); check("漏記的第 1 洞在九格是黃底「?」、「漏 1 洞」", z["ns"][0]["v"] == "?" and "漏 1 洞" in z["sc"], (z["ns"][0], z["sc"]))
    # 2 連點兩下：完成、取消、確認都不會點到底下的鍵
    n = g.locator(".cad-sheet .nums"); await n.nth(0).locator("button").nth(1).click(); await n.nth(1).locator("button").nth(2).click(); await n.nth(2).locator("button").nth(2).click(); await g.wait_for_timeout(100); x, y = await twice(g, ".cad-sheet .finbar .ok"); await g.wait_for_timeout(500); hs = dict((k, (a, p)) for k, a, p, _ in await w.holes())
    check("「完成」連點兩下：成績記好、還在桿弟同一洞、沒有打開別的", hs.get("八里|0|2") == (2, 2) and "caddie.html" in g.url and "#cam" not in g.url and not await g.locator(".cad-home").count() and await g.evaluate(TT) is None, (hs, g.url, await g.evaluate(TT)))
    await g.wait_for_timeout(500); await g.click(".cad-ns"); await g.wait_for_timeout(300); await g.locator(".scp-g button").nth(0).click(); await g.wait_for_timeout(500); z = await st(g); check("從九格 → 成績表 → 點第 1 洞：換過去補", z["hole"] == "第1洞", z["hole"])
    for sel, nm, k in ((".cad-sheet .finbar .cxl", "取消", 1), (".cad-sheet .finbar .ok", "確認", 2)):
        await g.click(".cad-add"); await g.wait_for_timeout(350); await twice(g, sel); await g.wait_for_timeout(700); hs = {a[0]: a[3] for a in await w.holes()}; check(f"「{nm}」連點兩下：桿數對、沒有跳走、沒有打開錄影或返回", hs.get("八里|0|1") == k and "caddie.html" in g.url and not await g.locator(".cad-home").count() and await g.evaluate(TT) is None, (hs, g.url))
    await g.click(".cad-add"); await g.wait_for_timeout(300); q = await g.locator(".cad-add").bounding_box(); await g.locator(".cad-sheet .finbar .ok").tap(); await g.touchscreen.tap(q["x"] + 20, q["y"] + 20); await g.wait_for_timeout(400); hs = {a[0]: a[3] for a in await w.holes()}; check("確認之後馬上按「＋」（別的位置）：照樣記", hs.get("八里|0|1") == 4 and "第 4 桿" in (await g.evaluate(TT) or ""), (hs, await g.evaluate(TT))); await g.click(".cad-sheet .finbar .cxl"); await g.wait_for_timeout(750)
    q = await g.locator(".cad-lvb .cad-sc").bounding_box(); await g.touchscreen.tap(q["x"] + 20, q["y"] + 30); await g.wait_for_timeout(300); o1 = await g.locator(".cad-sheet .scp").count(); await g.locator(".cad-sheet .scp .x").click(); await g.wait_for_timeout(700); await g.touchscreen.tap(q["x"] + 20, q["y"] + 30); await g.wait_for_timeout(300); check("真的隔開的點擊都有反應", o1 == 1 and await g.locator(".cad-sheet .scp").count() == 1); await g.locator(".cad-sheet .scp .x").click(); await g.wait_for_timeout(700)
    await c.close()
async def fix_edit(b):
    c, g, w, er = await go(b, "八里"); await w.at(0, 1, 0); await w.plus("1W"); await w.at(0, 1, .4); await w.plus("H"); await w.at(0, 1, .7); await w.plus("9i"); await w.at(0, 1, .9); await w.plus("A"); await w.at(0, 1, 1)
    # 9 從哪裡打：再點已選的那一格沒有反應
    await g.click(".cad-add"); await g.wait_for_timeout(300); LI = "()=>[...document.querySelectorAll('.cad-sheet .lies:not(.p2) button.on')].map(b=>b.dataset.l)"; a = await g.evaluate(LI); await g.locator(".cad-sheet .lies:not(.p2) button.on").click(); await g.wait_for_timeout(700); d = await g.evaluate(LI); await g.locator(".cad-sheet .finbar .cxl").click(); await g.wait_for_timeout(700); check("「從哪裡打」再點一次已選的：還是選著", len(a) == 1 and a == d, (a, d))
    # 4 記完成績之後刪一桿：黃底「桿數不合」，點了開記成績；改好就不見
    await w.score(5, 2); r0 = await g.locator(".cmis").count(); await g.wait_for_timeout(600); await g.locator(".hud.br .r.done[data-n='2']").click(); await g.wait_for_timeout(300); await g.locator(".cad-sheet .dl").click(); await g.wait_for_timeout(300); await g.click(".ask-ok"); await g.wait_for_timeout(700); r1 = await g.locator(".cmis").count(); await shot(g, "f_桿數不合"); tot = (await st(g))["rows"][-1]["x"]
    await g.locator(".cmis").click() if r1 else None; await g.wait_for_timeout(300); t = await g.evaluate(TT); lb = (await g.locator(".cad-sheet .lab").first.inner_text()).replace("\u200b", "") if r1 else ""; check("刪一桿之後：黃底「桿數不合」、總桿沒有自己改，點了開這一洞的成績、寫記了幾桿", r0 == 0 and r1 == 1 and "7 桿" in tot.replace("桿", " 桿").replace("  ", " ") and "第 1 洞" in (t or "") and "記了 4 桿" in lb, (r0, r1, tot, t, lb))
    if r1: await g.locator(".cad-sheet .nums").nth(0).locator("button").nth(3).click(); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(500); check("改成 4 ON：提醒不見", await g.locator(".cmis").count() == 0)
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()
async def fix_nine(b):
    # 10 換到後九：沒有「A 第 1 洞」的訊息、上一洞的訊息也收掉
    c, g, w, er = await go(b, "南寶", j=2, h=9, done=[(2, k) for k in range(1, 9)], nine=("2:0", "1:0")); await w.at(2, 9, 0); await w.score(3, 2); await w.next(); z = await st(g); m = (await g.inner_text(".cad-msg")).strip(); check("換到後九：沒有訊息蓋在地圖上", z["hole"] == "A第1洞" and not m, (z["hole"], m)); await c.close()
async def fix_sheet(b):
    # 11 記成績：360×640 第一次打開，第一推看得到兩排以上
    o, X = Q.state("八里", 0, 1); c = await Q.ctx(b, 360, 640, TH, Q.where(X, 0)); er = []; g = await Q.openp(c, o, er, TH); await g.click(".cad-finb"); await g.wait_for_timeout(400); n = await g.evaluate("()=>{const f=document.querySelector('.cad-sheet .finbar').getBoundingClientRect(),b=[...document.querySelectorAll('.cad-sheet .nums')][2].querySelectorAll('button');return [new Set([...b].filter(e=>e.getBoundingClientRect().bottom<=f.top+1).map(e=>Math.round(e.getBoundingClientRect().top))).size,Math.min(...[...b].map(e=>e.getBoundingClientRect().height)),new Set([...[...document.querySelectorAll('.cad-sheet .nums')][1].querySelectorAll('button')].map(e=>Math.round(e.getBoundingClientRect().top))).size]}"); await g.screenshot(path=O + "f_記成績360x640.png"); check("360×640 記成績：第一推幾步至少兩排、推桿一排", n[0] >= 2 and n[1] >= 44 and n[2] == 1, n); await c.close()
async def fix_add(b):
    # 6 補登下面那一條：18 洞寫洞號
    d2 = (datetime.date.today() - datetime.timedelta(days=2)).isoformat(); c = await Q.ctx(b, W, HH, TH, None); g = await c.new_page(); await g.goto(B + "about.html"); await g.evaluate("()=>localStorage.clear()"); await g.goto(B + f"caddie.html#open={d2}|揚昇|||add"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2300); t = (await g.inner_text(".cad-foot .cad-card")).replace("\n", " "); check("補登下面那一條：「1–9 洞」、沒有 OUT", "1–9 洞" in t and "OUT" not in t, t); await c.close()
async def fix_hero(b):
    # 6 從第 10 洞開打的那一場：前、後照打的順序，下面 IN 在上
    c, g, w, er = await go(b, "揚昇", h=18, done=[(0, k) for k in [*range(10, 18)]]); await w.at(0, 18, 0); await w.score(3, 2); await g.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-shots']),v=JSON.parse(JSON.stringify(o.holes['揚昇|0|18']));for(let i=1;i<10;i++){const x=JSON.parse(JSON.stringify(v));x.st=Date.now()+i*1000;x.s.forEach(s=>{s.t=x.st});x.on=4;o.holes['揚昇|0|'+i]=x}localStorage['mi-caddie-shots']=JSON.stringify(o)}"); await g.goto(B + "index.html"); await g.wait_for_timeout(1500); await g.locator(".rcard").first.click() if not await g.locator(".rcard.on").count() else None; await g.wait_for_timeout(500)
    q = await g.evaluate("()=>{const c=document.querySelector('.rcard.on')||document.querySelector('.rcard.rz-hero');return {f:[...c.querySelectorAll('.rz-mf:first-child span')].map(e=>e.textContent),l:[...c.querySelectorAll('.rz-lb')].map(e=>e.textContent),s:[...c.querySelectorAll('.rz-sc')].map(e=>[...e.querySelectorAll('.m')].reduce((a,x)=>a+(+x.textContent||0),0))}}"); await shot(g, "f_從10開打的大卡"); check("從第 10 洞開打的那一場：「前」＝第一列（IN）、「後」＝第二列（OUT）", [x[0] for x in q["f"]] == ["前", "後"] and q["l"] == ["IN", "OUT"] and [int(x[1:]) for x in q["f"]] == q["s"], q); await c.close()
async def fix_net(b):
    # 8 沒有網路
    c, g, w, er = await go(b, "八里"); await c.set_offline(True); await g.click(".cad-ph"); await g.wait_for_timeout(1300); t = (await g.inner_text(".cad-ph")).replace("\n", " "); n = await g.locator(".cad-phtip").count(); check("沒有網路按「空拍」：馬上寫下載失敗、鍵回到「空拍」", t == "空拍" and n == 1, (t, n)); await c.close()
    c, g, w, er = await go(b, "八里"); await c.unroute("**/wmts*/**"); await c.unroute("**/PHOTO2/**"); await c.route("**/PHOTO2/**", lambda r: None); await g.click(".cad-ph"); await g.wait_for_timeout(5000); t0 = (await g.inner_text(".cad-ph")).replace("\n", " "); await g.wait_for_timeout(9500); t = (await g.inner_text(".cad-ph")).replace("\n", " "); check("網路卡住（圖磚一直沒有回應）：12 秒後停下來", "下載中" in t0 and t == "空拍", (t0, t)); await c.close()
    c = await Q.ctx(b, W, HH, TH, (25.03, 121.5)); g = await c.new_page(); await g.goto(B + "about.html"); await g.evaluate("()=>localStorage.clear()"); await c.route("**/course_model/**", lambda r: r.abort()); await g.goto(B + "caddie.html#plan=|礁溪"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(3500); t = await g.inner_text(".cad-map .hud.br"); await shot(g, "f_沒有網路的球場"); await c.unroute("**/course_model/**"); await g.wait_for_timeout(5000); t2 = await g.inner_text(".cad-map .hud.br"); check("沒讀過的球場、連不上：寫「現在沒有網路」，連上了自己讀到", "現在沒有網路" in t and "建議" in t2, (t, t2)); await c.close()
async def fix_text(b):
    # 5 權限的路徑、7 大崗山的區名、12 樣本太少
    UA = {"iPhone Safari": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1", "手機設定→搜尋「Safari」→位置→允許"), "iPhone 主畫面": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148", "手機設定→搜尋「Safari」→位置→允許"), "iPhone Chrome": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/138.0.7204.33 Mobile/15E148 Safari/604.1", "手機設定→搜尋「Chrome」→位置→允許"), "Android Chrome": ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Mobile Safari/537.36", "Chrome右上角⋮→設定→網站設定→位置→允許"), "三星瀏覽器": ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/26.0 Chrome/122.0.0.0 Mobile Safari/537.36", "瀏覽器的設定裡，允許這個網站用位置")}
    for nm, (ua, want) in UA.items(): c = await b.new_context(user_agent=ua, viewport={"width": 390, "height": 800}); g = await c.new_page(); await g.goto(B + "caddie.html"); t = await g.evaluate("()=>typeof PERMWAY==='function'?PERMWAY('位置').replace(/\\s/g,''):''"); check(f"權限的路徑 {nm}", t == want, t); await c.close()
    c = await b.new_context(viewport={"width": 390, "height": 800}); g = await c.new_page(); await g.goto(B + "index.html"); r = await g.evaluate("async()=>{const L=REPORT.cc.courses.find(x=>x.short==='大崗山').layouts.map(x=>x.pl.join()),H=LOCAL.fromFile(await (await fetch('author_data.json')).json()),bad=[];Object.entries(H.rounds).forEach(([k,r])=>{try{LOCAL.caddieModel(LOCAL.makeDb([r]),{bag:REPORT.cc.cad.bag})}catch(e){if(e.message!=='no putts')bad.push(k+' '+e.message)}});return {L,n:Object.keys(H.rounds).length,bad}}"); check("大崗山 18 洞那一座的名字是「右」", sorted(r["L"]) == sorted(["右", "左"]), r["L"]); check(f"只有一場的樣本（{r['n']} 場各試一次）：算各桿的模型不會丟例外", not r["bad"], r["bad"][:3]); await c.close()
async def fix(b):
    for k in ("fix_score", "fix_edit", "fix_nine", "fix_sheet", "fix_add", "fix_hero", "fix_net", "fix_text"):
        try: await globals()[k](b)
        except Exception as e: check(k + " 跑完", False, repr(e)[:300])
BOX = """()=>{const r=e=>e?e.getBoundingClientRect():{},b=document.querySelector('.cad-map>.hud.br'),f=document.querySelector('.cad-finb');return {n:+(/建議 (\\d+)/.exec(b.innerText)||[0,0])[1],rows:b.querySelectorAll('.r').length,go:b.innerText.includes('拼'),box:Math.round(r(b).top),fin:Math.round(r(f).top),ov:(()=>{const F=[...document.querySelectorAll('.cad-map>.hud,.cad-map>.cad-finb,.cad-map .cad-add')].filter(e=>e.getClientRects().length).map(r);return [...document.querySelectorAll('.cad-map>.cad-tag')].filter(e=>getComputedStyle(e).visibility!=='hidden').filter(e=>{const a=r(e);return F.some(q=>a.left<q.right-1&&a.right>q.left+1&&a.top<q.bottom-1&&a.bottom>q.top+1)}).map(e=>e.textContent)})(),tags:[...document.querySelectorAll('.cad-map>.cad-tag:not(.pl):not(.ar):not(.wt)')].map(e=>e.textContent.replace(/[\\u200b\\s]+/g,' ').trim())}}"""
async def steady(b):
    """八里、揚昇、南寶好幾洞：每一桿都打到建議的距離，逐步記 N 和列數"""
    seen_go = 0
    for sh, j, hs in (("八里", 0, (1, 2, 4, 5, 7, 18)), ("揚昇", 0, (1, 4, 6, 9)), ("南寶", 2, (1, 4, 9)), ("八里+", 0, (1, 2, 3, 7, 9, 10)), ("揚昇+", 0, (1, 3, 6, 9))):   # +＝開球多打 4%、上果嶺的那一桿都短 12 碼（使用者遇到的：3 ON → 2 ON → 3 ON）
        lg = sh.endswith("+"); sh = sh.rstrip("+")
        for h in hs:
            c, g, w, er = await go(b, sh, j=j, h=h, nine=("2:0", None) if sh == "南寶" else None); X = w.H(j, h); T = Q.dy(X, X["tee"], X["pin"]); await w.at(j, h, 0, 900); f = 0; log = [await g.evaluate(BOX)]; bad = []; tg = []
            for k in range(8):
                D = await g.evaluate("()=>window.__cadDec.steps"); z0 = log[-1]
                await w.plus(); z = await g.evaluate(BOX); log.append(z); num = NUM[k]; mine = [t for t in z["tags"] if num in t]
                if len(mine) != 1: tg.append((num, z["tags"]))
                if z["ov"]: tg.append(("蓋到框或鍵", z["ov"]))
                if z["rows"] != z["n"]: bad.append(("列數和 N 不一樣", k + 1, z))
                if z["rows"] == z0["rows"] and (abs(z["fin"] - z0["fin"]) > 1 or abs(z["box"] - z0["box"]) > 1): bad.append(("同樣列數卻移動了", k + 1, z0, z))
                D = await g.evaluate("()=>window.__cadDec.steps"); nxt = min(1.0, f + (D[0]["from"] if D and D[0].get("go") else D[0]["adv"] if D else 0) / T)   # 這一桿打到建議的距離；拼的那一桿打到平常距離（短了）
                if D and D[0].get("go"): nxt = min(.94, nxt)
                if lg and not k: nxt = min(.97, nxt * 1.04)
                if lg and k and D and D[0]["on"] and D[0]["from"] > 60: nxt = 1 - 25 / T
                for q in (.3, .7, 1):
                    await w.at(j, h, f + (nxt - f) * q, 350); y = await g.evaluate(BOX)
                    if y["ov"]: tg.append(("走路時蓋到框或鍵", y["ov"]))
                    if (y["n"], y["rows"], y["box"], y["fin"]) != (z["n"], z["rows"], z["box"], z["fin"]): bad.append(("走路時變了", k + 1, z, y))
                f = nxt; d = T * (1 - f)
                if D and D[0]["on"] and d < 12: break
            await w.plus(pp=True); z = await g.evaluate(BOX); log.append(z); N = [x["n"] for x in log]; seen_go += any(x["go"] for x in log); dn = [i for i in range(1, len(N)) if N[i] < N[i - 1]]; up = [i for i in range(1, len(N)) if N[i] > N[i - 1]]
            if any(u > d0 for u in up for d0 in dn): bad.append(("先少再多", N))
            check(f"{sh}{'（開球遠、第二桿短）' if lg else ''} 第 {h} 洞逐步記：N {N}、列數 {[x['rows'] for x in log]}，走路時不變、不先少再多", not bad and not er, (bad[:3], er[:2])); check(f"{sh} 第 {h} 洞：每一桿旁邊只有一張小牌、不蓋到框和鍵", not tg, tg[:3])
            if sh == "八里" and h == 1: await shot(g, "s_八里1_記果嶺")
            await c.close()
    check("這幾洞裡有「拼」", seen_go > 0, seen_go)

async def w18(b):
    """八里（一座 18 洞）：第 1 洞一桿一桿看，之後一路記到第 18 洞"""
    c, g, w, er = await go(b, "八里"); z = await st(g); await shot(g, "18_a_還沒打")
    check("18 洞：第一列右邊沒有任何區的按鍵", not z["seg"] and not z["g18"], (z["seg"], z["g18"]))
    n0 = len(z["rows"]); check("還沒打：最上面「建議 N ON」，每一桿都寫碼數，切上果嶺那一桿寫「切球 約 N0」", z["first"].startswith("建議 ") and z["hd"].endswith("ON") and all(r["c"] == "P" and r["y"] and (r["b"] != "切球" or CHY(r["y"])) for r in z["rows"]), z["rows"])
    await w.at(0, 1, 0.01); a = await w.plus("1W"); await w.at(0, 1, 0.3); z = await st(g); v1 = z["live"]; await shot(g, "18_b_第一桿跑動中")
    r = z["rows"]; check("第一桿跑動中：標題還在最上面，① 是綠的、碼數跟著走，② 以後黃的、只寫球桿（切球多寫大約幾碼）", z["first"].startswith("建議 ") and r[0]["c"] == "D" and r[0]["b"] == "1W" and r[0]["y"].isdigit() and all(x["c"] == "P" and NOY(x) and x["i"] == NUM[i + 1] for i, x in enumerate(r[1:])) and r[0]["col"] != r[-1]["col"], r)
    await w.at(0, 1, 0.42); z2 = await st(g); check("一直變的碼數地圖上和框裡的 ① 一樣，其他列一個字都沒變", z2["live"] and z2["live"] != v1 and z2["live"].split()[0] == z2["rows"][0]["y"] and [x["x"] for x in z2["rows"]][1:] == [x["x"] for x in r][1:], (v1, z2["live"], z2["rows"]))
    dec0 = z2["dec"]; await w.at(0, 1, 0.5); await g.reload(); await g.wait_for_timeout(2300); z3 = await st(g)
    check("重新載入：建議不變", z3["dec"]["steps"] == dec0["steps"] and [x["b"] for x in z3["rows"]] == [x["b"] for x in r], (dec0, z3["dec"]))
    await g.click(".cad-hole"); await g.wait_for_timeout(200); n = await g.locator(".cad-sheet .hgrid button").count(); await shot(g, "18_c_選哪一洞"); await g.locator(".cad-sheet .hgrid button").nth(4).click(); await g.wait_for_timeout(300); a1 = await w.ask(False); z4 = await st(g); await g.click(".cad-hole"); await g.locator(".cad-sheet .hgrid button").nth(0).click(); await g.wait_for_timeout(500); z5 = await st(g)
    check("選洞是 1–18；看第 5 洞再回來：建議不變", n == 18 and z4["hole"] == "第5洞" and z5["dec"]["steps"] == dec0["steps"] and z5["hole"] == "第1洞", (n, z4["hole"], z5["dec"]))
    check("沒有「重新規劃」，也不再存重排的位置", not z5["rp"] and await g.evaluate("()=>localStorage.getItem('mi-caddie-replan')") is None)
    await w.at(0, 1, 0.5); await g.click(".cad-add"); await g.wait_for_timeout(300); await g.click(".cad-sheet .finbar .cxl"); await g.wait_for_timeout(400); z6 = await st(g); check("按了＋又取消：建議、碼數都和原本一樣", z6["dec"]["steps"] == dec0["steps"] and [x["x"] for x in z6["rows"]][1:] == [x["x"] for x in r][1:] and z6["live"] and z6["live"].split()[0] == z6["rows"][0]["y"], (z6["dec"], z6["rows"], z6["live"]))
    top0 = [x["top"] for x in z5["rows"]]; await w.at(0, 1, 0.55); s2 = await w.plus(); z = await st(g); n1 = len(z["rows"]); await w.at(0, 1, 0.75); z = await st(g); await shot(g, "18_d_第二桿跑動中"); check("第二桿是「拼」：備用的那一桿還留著、還是 3 ON", len(z["rows"]) == n1 == 3 and z["hd"] == "建議 3 ON" and z["rows"][2]["b"] == "切球", z["rows"])
    r = z["rows"]; check("按了第二桿：① 的碼數固定下來、② 接著跑、從新的位置重排", r[0]["y"].isdigit() and int(r[0]["y"]) > 100 and r[1]["c"] == "D" and r[1]["y"].isdigit() and z["live"] and r[1]["y"] == z["live"].split()[0] and all(NOY(x) for x in r[2:]), r)
    if len(r) == len(top0): check("桿數沒變時每一列的位置不動", [x["top"] for x in r] == top0, (top0, [x["top"] for x in r]))
    await w.at(0, 1, 0.86); z = await st(g); s3 = await w.plus(); z = await st(g); await w.at(0, 1, 1.0); await shot(g, "18_e_切上果嶺"); check("果嶺邊按＋：預選自己的切球桿（A 或 54°）", s3 in ("A", "54°"), s3)
    await w.plus(pp=True); z = await st(g); check("記了果嶺：切上去那一桿的碼數固定下來、沒有還沒打的", all(x["c"] == "D" and x["y"] for x in z["rows"]), z["rows"])
    await w.score(3, 2); z = await st(g); await shot(g, "18_f_記完成績"); check("記完成績：最下面果嶺推桿、總桿；那一條第 1 洞 +1", "推" in z["rows"][-2]["x"] and "桿" in z["rows"][-1]["x"] and z["ns"][0]["v"] == "+1", (z["rows"], z["ns"][0]))
    P = {h: w.H(0, h)["par"] for h in range(1, 19)}
    for h in range(2, 19):
        await w.next(); z = await st(g)
        if z["hole"] != f"第{h}洞": check(f"第 {h - 1} 洞下一洞＝第 {h} 洞", False, z["hole"]); return
        await w.at(0, h, 0.0, 350)
        if h in (2, 10): await shot(g, f"18_g_第{h}洞還沒打")
        if h == 18:
            await w.plus(); await w.at(0, 18, .5); await shot(g, "18_h_最後一洞跑動中")
        await w.score(P[h] - 2 + [0, 1, 2, 3, 1, 0][h % 6], 2)
        if h == 9: await shot(g, "18_i_第9洞記完"); z = await st(g); check("九格 1–9：顏色和數字", [x["h"] for x in z["ns"]] == [str(k) for k in range(1, 10)] and all(x["fs"] >= 22 for x in z["ns"]) and "cur" in z["ns"][8]["c"], z["ns"])
    t = await w.ask(False); z = await st(g); await shot(g, "18_j_全部記完")
    check("第 18 洞記完：跳「打完了」；下一洞停住；那一條是 10–18", t and "打完了" in t and not z["nx"] and [x["h"] for x in z["ns"]] == [str(k) for k in range(10, 19)], (t, z["nx"], z["ns"]))
    hs = await w.holes(); check("18 洞都在同一組（八里|0|1–18）", sorted(x[0] for x in hs) == sorted(f"八里|0|{h}" for h in range(1, 19)), hs)
    nk = await g.evaluate("()=>[JSON.parse(localStorage['mi-caddie-nine']||'null'),JSON.parse(localStorage['mi-caddie-start']||'null')]"); check("從第 1 洞開打：存的先後 OUT→IN", nk[0] and nk[0]["f"] == "0:0" and nk[0]["b"] == "0:9" and nk[1]["s"] == 1, nk)
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()

async def w10(b):
    """揚昇從第 10 洞開打：站在第 10 洞，10→18→1→9；重新載入、成績表的先後、存的先後"""
    c, g, w, er = await go(b, "揚昇", h=1); await g.click(".cad-hole"); await g.locator(".cad-sheet .hgrid button").nth(9).click(); await w.at(0, 10, 0); z = await st(g); await shot(g, "10_a_第10洞還沒打")
    check("直接選第 10 洞：沒有區的按鍵、那一條 10–18", z["hole"] == "第10洞" and not z["seg"] and z["ns"][0]["h"] == "10", z["hole"]); await w.plus("1W"); await w.at(0, 10, .3); await w.score(3, 2)
    z = await st(g); check("第 10 洞先記：這九洞是「前九」", "前九" in z["sc"], z["sc"])
    for h in [*range(11, 19), *range(1, 10)]:
        await w.next(); z = await st(g)
        if z["hole"] != f"第{h}洞": check(f"下一洞應該是第 {h} 洞", False, z["hole"]); await c.close(); return
        await w.at(0, h, 0, 250)
        if h == 18: await w.score(3, 2); await shot(g, "10_b_第18洞記完"); z = await st(g); check("從第 10 洞開打：第 18 洞的下一洞可以按", z["nx"], z["nx"]); continue
        if h == 1: await shot(g, "10_c_接第1洞"); check("第 18 洞下一洞＝第 1 洞，這九洞變「後九」", "後九" in z["sc"] and z["ns"][0]["h"] == "1", z["sc"])
        await w.score(3, 2)
    t = await w.ask(False); z = await st(g); check("第 9 洞記完就打完了：停住", t and "打完了" in t and not z["nx"], (t, z["nx"]))
    await g.click(".cad-ns"); await g.wait_for_timeout(300); d = await g.evaluate("()=>[...document.querySelectorAll('.scp-n')].map(n=>[n.querySelector('.scp-h').innerText.replace(/\\s+/g,' '),n.querySelector('.scp-g u').textContent])"); await shot(g, "10_d_成績表")
    check("點九格打開成績表：10–18 洞在上、1–9 洞在下，沒有 OUT／IN", len(d) == 2 and d[0][0].startswith("10–18 洞") and d[0][1] == "10" and d[1][0].startswith("1–9 洞") and d[1][1] == "1" and "IN" not in str(d) and "OUT" not in str(d), d)
    nk = await g.evaluate("()=>[JSON.parse(localStorage['mi-caddie-nine']),JSON.parse(localStorage['mi-caddie-start'])]"); check("存的先後 IN→OUT、從第 10 洞", nk[0]["f"] == "0:9" and nk[0]["b"] == "0:0" and nk[1]["s"] == 10, nk)
    lab = await g.evaluate("()=>{MYR.sync();const R=JSON.parse(localStorage['mi-caddie-rounds']);const k=Object.keys(R).find(k=>k.includes('揚昇'));return R[k]?MYR.rowsOf(REPORT.cc,R[k])&&JSON.stringify(R[k]).slice(0,400):null}"); check("成績頁算得出這一場", lab, lab)
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()

async def nine(b):
    """南寶（C、A、B 三區）：前九 B、後九打完前九才選 A"""
    jB, jA = 2, 1; c, g, w, er = await go(b, "南寶", j=jB, h=1, nine=("2:0", None)); await w.at(jB, 1, 0); z = await st(g); await shot(g, "9_a_還沒打")
    check("九洞組合：「前九 B」「後九 選一區」，洞號旁邊寫 B", z["seg"] == ["*前九B▾", "後九選一區"] and z["hole"] == "B第1洞", (z["seg"], z["hole"]))
    L = await g.evaluate("()=>{const t=document.querySelector('.cad-top').getBoundingClientRect(),q=[...document.querySelectorAll('.cad-seg button,.cad-seg .nm,.cad-seg small')],b=document.querySelector('.cad-course b');return {h:t.height,cut:q.filter(e=>e.scrollWidth>e.clientWidth+1&&e.clientWidth).map(e=>e.textContent),nm:b.scrollWidth<=b.clientWidth+1}}"); check("第一列 48 高、沒有截斷", L["h"] == 48 and not L["cut"] and L["nm"], L)
    await w.plus("1W"); await w.at(jB, 1, .35); await shot(g, "9_b_第一桿跑動中"); await w.score(3, 2)
    for h in range(2, 9): await w.next(); await w.at(jB, h, 0, 250); await w.score(w.H(jB, h)["par"] - 2 + h % 3, 2)
    await w.next(); z = await st(g); check("第 9 洞", z["hole"] == "B第9洞", z["hole"]); await w.score(2, 2); await w.next(); z = await st(g); await shot(g, "9_c_後九還沒選")
    check("前九第 9 洞按下一洞、後九沒選：停著、不跳面板，冒小字", z["hole"] == "B第9洞" and z["tip"] == "先選後九打哪一區" and not await g.locator(".cad-sheet:not([hidden])").count(), (z["hole"], z["tip"]))
    await g.locator(".cad-seg button").nth(1).click(); await g.wait_for_timeout(300); await shot(g, "9_d_選後九"); await g.locator(".cad-sheet .nine-g button", has_text="A").click(); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(400); z = await st(g)
    check("選了 A：還停在 B 第 9 洞", z["seg"] == ["*前九B▾", "後九A"] and z["hole"] == "B第9洞", (z["seg"], z["hole"])); await w.next(); z = await st(g); await w.at(jA, 1, 0); await shot(g, "9_e_後九第1洞")
    check("再按下一洞＝A 第 1 洞、那一條換成後九", z["hole"] == "A第1洞" and z["seg"] == ["前九B", "*後九A▾"] and "後九" in z["sc"] and not any(x["v"] for x in z["ns"]), (z["hole"], z["seg"], z["sc"]))
    await w.score(3, 2); await g.locator(".cad-seg button").nth(0).click(); await g.wait_for_timeout(400); z = await st(g); check("按「前九 B」回去看：B 第 1 洞，九格都在", z["hole"] == "B第1洞" and all(x["v"] for x in z["ns"]), (z["hole"], z["ns"]))
    hs = await w.holes(); check("紀錄：B 九洞、A 一洞，key 不變", len(hs) == 10 and sum(x[0].startswith("南寶|2|") for x in hs) == 9 and any(x[0] == "南寶|1|1" for x in hs), hs)
    await g.click(".cad-hole"); await g.wait_for_timeout(200); n = await g.locator(".cad-sheet .hgrid button").count(); t = (await g.inner_text(".cad-sheet .hd b")).replace("​", ""); check("選洞 1–9、寫哪一區", n == 9 and t.startswith("B"), (n, t))
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()

async def pick18(g, nm, yes=None):
    await g.click(".cad-g18"); await g.wait_for_timeout(250); await g.locator(".cad-sheet .nine-g button", has_text=nm).click(); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(400); t = None
    if await g.locator(".ask-card").count():
        t = (await g.inner_text(".ask-card")).replace("​", "")
        if yes is not None: await g.click(".ask-ok" if yes else ".ask-no"); await g.wait_for_timeout(500)
    return t
async def g18(b):
    """第一（阿諾、帕瑪）：選錯整個搬過去；帕瑪前九、第 10 洞換阿諾"""
    c, g, w, er = await go(b, "第一", j=0, h=1); await w.at(0, 1, 0); z = await st(g); await shot(g, "g_a_阿諾第1洞")
    check("兩座 18 洞：只有一顆「阿諾▾」", z["g18"] == "阿諾▾" and not z["seg"] and z["hole"] == "第1洞", (z["g18"], z["seg"]))
    for h in (1, 2): await w.score(3, 2); await w.next()
    z = await st(g); t = await pick18(g, "帕瑪", True); z = await st(g); hs = await w.holes()
    check("選錯了整個搬：「記過的 2 洞搬到 帕瑪？」→ 同一個洞號", t and "記過的 2 洞搬到 帕瑪？" in t and z["g18"] == "帕瑪▾" and z["hole"] == "第3洞" and sorted(x[0] for x in hs) == ["第一|1|1", "第一|1|2"], (t, z["g18"], z["hole"], hs))
    for h in range(3, 10): await w.score(3, 2); await w.next()
    z = await st(g); check("帕瑪第 9 洞下一洞＝帕瑪第 10 洞", z["hole"] == "第10洞" and z["g18"] == "帕瑪▾", (z["hole"], z["g18"]))
    t = await pick18(g, "阿諾"); z = await st(g); await w.at(0, 10, 0); await shot(g, "g_b_混打第10洞"); hs = await w.holes()
    check("混打：第 10 洞換阿諾不問、留在第 10 洞、前面 9 洞還在帕瑪", t is None and z["hole"] == "第10洞" and z["g18"] == "阿諾▾" and sorted(x[0] for x in hs) == [f"第一|1|{h}" for h in range(1, 10)], (t, z["hole"], z["g18"], hs))
    await g.click(".cad-nb.pv"); await g.wait_for_timeout(400); z = await st(g); check("上一洞＝帕瑪第 9 洞（記的那一座），那一條看得到前九", z["hole"] == "第9洞" and z["g18"] == "帕瑪▾" and all(x["v"] for x in z["ns"]), (z["hole"], z["g18"])); await w.next(); z = await st(g); check("再下一洞＝阿諾第 10 洞", z["hole"] == "第10洞" and z["g18"] == "阿諾▾", (z["hole"], z["g18"]))
    for h in range(10, 19):
        await w.score(3, 2)
        if h < 18: await w.next(); z = await st(g)
        if h < 18 and z["hole"] != f"第{h + 1}洞": check(f"阿諾第 {h + 1} 洞", False, z["hole"])
    t = await w.ask(False); hs = await w.holes(); check("混打 18 洞記完", t and "打完了" in t and len(hs) == 18 and sum(x[0].startswith("第一|0|") for x in hs) == 9, (t, hs))
    await g.click(".cad-ns"); await g.wait_for_timeout(300); d = await g.evaluate("()=>[...document.querySelectorAll('.scp-h')].map(e=>e.innerText.replace(/\\s+/g,' '))"); await shot(g, "g_c_混打成績表"); check("成績表：1–9 洞 帕瑪、10–18 洞 阿諾", len(d) == 2 and "帕瑪" in d[0] and d[0].startswith("1–9 洞") and "阿諾" in d[1] and d[1].startswith("10–18 洞"), d)
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()
    c, g, w, er = await go(b, "大崗山", j=next(j for j, L in enumerate(DATA[CI("大崗山")]["layouts"]) if len(L["holes"]) == 14), h=14); z = await st(g); await g.click(".cad-hole"); await g.wait_for_timeout(200); n = await g.locator(".cad-sheet .hgrid button").count(); check("大崗山左 14 洞：選洞 1–14，第 14 洞停", n == 14 and not z["nx"] and z["g18"] == "左▾", (n, z["nx"], z["g18"])); check("沒有 JS 錯誤", not er, er[:3]); await c.close()

async def bag(b):
    """球袋的切球桿最多兩支；存了超過兩支的只取兩支、存的資料不動"""
    c = await Q.ctx(b, W, HH, TH, None); er = []; g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "bag.html"); await g.evaluate("t=>{localStorage.clear();localStorage['mi-theme']=t}", TH); await g.reload(); await g.wait_for_timeout(700)
    row = lambda n: g.locator(".mb-item", has=g.locator(f".mb-lt b:text-is('{n}')"))
    info = lambda: g.evaluate("()=>{const c=MYBAG.read({}).c;return Object.keys(c).filter(n=>c[n][2]&&c[n][3]==='chip')}")
    print("  預設的切球桿", await info()); await row("P").locator(".mb-row").click(); await row("P").locator(".mb-chip .mb-sw").click(); await g.wait_for_timeout(200); t = (await g.inner_text(".mb-tip")).replace("​", ""); await shot(g, "b_切球桿第三支")
    check("第三支不改、寫一句", await info() == ["A杆", "54度"] and "最多兩支" in t, (await info(), t))
    await g.click(".mb-add"); await g.locator(".mb-pg button", has_text="60°").click(); await g.locator(".mb-ok").click(); await g.wait_for_timeout(200); r = await g.evaluate("()=>MYBAG.read({}).c['60度']"); check("把第三支切球用的放進袋子：這支先關掉", r[2] == 1 and r[3] == "full", r); await shot(g, "b_放進第三支")
    r = await g.evaluate("()=>{const c={A:[90,0,1,'chip'],B:[70,0,1,'chip'],C:[60,0,1,'chip'],D:[50,0,0,'chip'],H:[160,0,1,'full']};return [MYBAG.two(c,{}),MYBAG.two(c,{A:3,B:9,C:20}),MYBAG.two(c,{C:4}),MYBAG.two({A:c.A,H:c.H},{}),MYBAG.two({H:c.H},{})]}")
    check("超過兩支：沒有紀錄取最長兩支、有紀錄取最常用兩支（長的在前）、一支就一支、沒有就沒有", r == [["A", "B"], ["B", "C"], ["A", "C"], ["A"], []], r)
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()
    # 桿弟：三支切球桿存著、只寫兩支；存的不動；一支都沒有＝照舊由引擎選
    for nm, cl, want in (("三支", {"A杆": [90, 0, 1, "chip"], "54度": [70, 0, 1, "chip"], "60度": [55, 0, 1, "chip"]}, "切球"), ("一支", {"A杆": [90, 0, 1, "chip"], "54度": [70, 0, 1, "full"]}, "切球"), ("沒有", {"A杆": [90, 0, 1, "full"], "54度": [70, 0, 1, "full"]}, None)):
        o, X = Q.state("南寶", 2, 1, nine=("2:0", None)); o["mi-caddie-ref"] = json.dumps({"c": cl, "ed": 1}); c = await Q.ctx(b, W, HH, TH, Q.where(X, 0)); er = []; g = await Q.openp(c, o, er, TH); z = await st(g); last = z["rows"][-1]; keep = json.loads(await g.evaluate("()=>localStorage['mi-caddie-ref']")) == {"c": cl, "ed": 1}
        check(f"切球桿{nm}：最後一桿「{want or '引擎選的'}」、存的不動", keep and (last["b"] == want and CHY(last["y"]) if want else last["b"] != "切球" and last["y"]), (last, keep)); await c.close()

async def old(b):
    """舊的紀錄、舊的 mi-caddie-nine 都讀得到"""
    for nm, sh, j, h, done, nk, want in (
        ("18 洞、以前選過 IN 開打，打到一半", "揚昇", 0, 13, [(0, k) for k in (10, 11, 12)], ("0:9", "0:0"), dict(hole="第13洞", n=3)),
        ("18 洞、以前存 OUT 先、其實先記 10", "揚昇", 0, 12, [(0, k) for k in (10, 11)], ("0:0", "0:9"), dict(hole="第12洞", n=2, f="0:9")),
        ("第一混打，打到阿諾第 12 洞", "第一", 0, 12, [(1, k) for k in range(1, 10)] + [(0, 10), (0, 11)], ("1:0", "0:9"), dict(hole="第12洞", n=2, g18="阿諾▾")),
        ("南寶後九 A 打到一半", "南寶", 1, 4, [(2, k) for k in range(1, 10)] + [(1, 1), (1, 2), (1, 3)], ("2:0", "1:0"), dict(hole="A第4洞", n=3, seg=["前九B", "*後九A▾"])),
        ("壞掉的 mi-caddie-nine", "揚昇", 0, 3, [(0, 1), (0, 2)], ("9:9", "7:3"), dict(hole="第3洞", n=2))):
        c, g, w, er = await go(b, sh, j=j, h=h, done=done, nine=nk); await w.at(j, h, 0); z = await st(g); a = [x for x in z["ns"] if x["v"]]; s0 = await w.holes()
        okd = z["hole"] == want["hole"] and len(a) == want["n"] and (want.get("g18") in (None, z["g18"])) and ("seg" not in want or z["seg"] == want["seg"]) and len(s0) == len(done)
        if "f" in want: okd = okd and (await g.evaluate("()=>JSON.parse(localStorage['mi-caddie-nine']).f")) == want["f"]
        await w.plus("1W"); await w.score(3, 2); z2 = await st(g); s1 = await w.holes(); check(nm + "：洞、紀錄都在，＋、記成績照常", okd and len(s1) == len(done) + 1 and not er, (z["hole"], z["seg"], z["g18"], a, len(s0), len(s1), er[:2])); await c.close()
    # 漏記、記了桿沒記成績
    c, g, w, er = await go(b, "揚昇", h=6, done=[(0, k) for k in range(1, 6)], miss=[(0, 3)]); z = await st(g); await shot(g, "o_漏記"); check("漏記：第 3 洞黃底「?」，桿數那一格「漏 1 洞」", z["ns"][2]["v"] == "?" and "miss" in z["ns"][2]["c"] and "漏 1 洞" in z["sc"], (z["ns"], z["sc"])); await c.close()
    # 過去的比賽只能看：九洞組合點選到的那一格＝先問要不要修改；看別區不用
    c = await Q.ctx(b, W, HH, TH, (25.03, 121.5)); er = []; g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("async t=>{localStorage.clear();localStorage['mi-theme-cad']=t;localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}", TH); await g.goto(B + "caddie.html#open=2026-12-25|南寶"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2500); z = await st(g); await shot(g, "o_過去的南寶")
    await g.locator(".cad-seg button").nth(0).click(); await g.wait_for_timeout(300); t = await Walk(c, g, "南寶").ask(False); await g.locator(".cad-seg button").nth(1).click(); await g.wait_for_timeout(500); z2 = await st(g)
    check("過去的南寶：前九 B、後九 A；要改先問「修改這一場？」、看後九不用問", z["seg"] == ["*前九B▾", "後九A"] and t and "修改這一場？" in t and z2["hole"] == "A第1洞" and not er, (z["seg"], t, z2["hole"], er[:2])); await c.close()

async def plan(b):
    """規劃：寫碼數（切球桿不寫）、九洞組合一區一區看到第 9 洞停、兩座 18 洞、一座 18 洞；沒有九格那一條"""
    for sh, segs, n, end in (("南寶", 3, 9, "B第9洞"), ("第一", 2, 18, "第18洞"), ("八里", 0, 18, "第18洞")):
        c = await Q.ctx(b, W, HH, TH, (25.03, 121.5)); er = []; g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("t=>{localStorage.clear();localStorage['mi-theme-cad']=t}", TH); await g.goto(B + "caddie.html#plan=|" + sh); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2300)
        if segs == 3: await g.locator(".cad-seg button", has_text="B").click(); await g.wait_for_timeout(400)
        z = await st(g); await shot(g, "p_" + sh); check(f"規劃 {sh}：{segs} 格直接點、碼數照寫、沒有九格", len(z["seg"]) == segs and not z["g18"] and not z["ns"] and z["rows"][0]["y"].isdigit() and all(x["y"] for x in z["rows"]), (z["seg"], z["g18"], z["rows"]))
        for _ in range(n - 1): await g.click(".cad-nb.nx"); await g.wait_for_timeout(120)
        z = await st(g); check(f"規劃 {sh}：到最後一洞停", z["hole"] == end and not z["nx"] and not er, (z["hole"], z["nx"], er[:2])); await c.close()

async def post(b):
    """補登：九洞組合兩格、18 洞沒有；打過的寫碼數、還沒打的只寫球桿"""
    d = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
    for sh, segs in (("南寶", 2), ("揚昇", 0), ("第一", 0)):
        c = await Q.ctx(b, W, HH, TH, None); er = []; g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("t=>{localStorage.clear();localStorage['mi-theme-cad']=t}", TH); await g.goto(B + f"caddie.html#open={d}|{sh}|||add"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2300)
        if await g.locator(".ask-card button").count(): await g.locator(".ask-card button").first.click()
        w = Walk(c, g, sh); z = await st(g); r0 = z["rows"]; a = len(z["seg"]) == segs and bool(z["g18"]) == (sh == "第一") and r0[0]["y"].isdigit() and not z["ns"]
        await w.plus("1W"); await w.plus(); z = await st(g); await shot(g, "a_補登_" + sh); r = z["rows"]; check(f"補登 {sh}", a and r[0]["y"] and r[1]["c"] == "D" and not r[1]["y"] and all(NOY(x) for x in r[2:]) and not er, (z["seg"], z["g18"], r0, r, er[:2])); await c.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for k in WHAT:
            print("—", k, flush=True)
            try: await globals()[k](b)
            except Exception as e: check(k + " 跑完", False, repr(e)[:400])
        await b.close()
    n = sum(1 for a, _ in ok if a); print(f"{n}/{len(ok)}" + ("  全部通過" if n == len(ok) else "  沒過：" + "、".join(t for a, t in ok if not a)))
if __name__ == "__main__": asyncio.run(main())
