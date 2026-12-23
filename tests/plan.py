# 桿弟的情境與規劃（使用者 2026-12-19）：沒有「正式／預覽／補登」可選，今天由人在不在球場決定（記錄／規劃）；
# 規劃＝在家照常按「＋」記桿，每一洞記下的桿就是那一洞的規劃（跟著球場、不帶日期）；換日期還在；到球場記錄模式還沒打的洞照規劃畫、打了第一桿就收起；
# 從成績打開過去的一場、換球場就回到今天；舊的「預設路線」搬進規劃。
# 2026-12-23 起規劃平常沒有「＋」（落點用拖的，tests/plandrag.py）；這裡用 localStorage.__cad_planadd 開回原本的「＋」，確認以前畫的規劃照樣能用。
# 用法：plan.py [dark|light] [寬度]　（測試固定連 localhost:8765，改 BASE 用環境變數 CAD_BASE）
import asyncio, json, sys, os, datetime
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
BASE = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = cadlib.fill(D); D = cadlib.author_model(D)
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
CJ = [i for i, c in enumerate(sec['data']) if c['short'] != '楊梅'][0]
CN = sec['data'][CJ]['short']
HS = sec['data'][CI]['layouts'][0]['holes']
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/plan_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
TODAY = datetime.date.today(); P2 = lambda d: d.isoformat()
async def newctx(b, geo=None, state=None, clock=None):
    kw = dict(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation=geo or {"latitude": 25.03, "longitude": 121.56, "accuracy": 8})
    if state: kw["storage_state"] = state
    ctx = await b.new_context(**kw); await cadlib.author(ctx); pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    if clock: await pg.clock.set_fixed_time(clock)
    return ctx, pg, errs
async def label(pg): return await pg.evaluate("()=>[document.querySelector('.cad-course').textContent.replace(/\\s+/g,''),(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')).replace(/\\s+/g,''),['add','past'].includes(document.querySelector('.cad-here').dataset.m)]")
async def view(pg): return await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-view')||'{}').holes||{}")
async def next_hole(pg):
    await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(300); await pg.evaluate("()=>{const b=document.querySelector('.cad-msg .askb:not(.ok)');if(b)b.click()}"); await pg.wait_for_timeout(400)
async def to_day(pg, d, short=None, kind="past"):
    """過去的日子：成績「＋ 補記一場」走 #open（tests/flow.py 驗）；這裡的測試在「看作者的資料」下跑，#open 會改用預覽，所以直接寫 reopen.js 打開補記／正式那一天會寫的模式"""
    await pg.evaluate("([d,k])=>{const o=JSON.parse(localStorage.getItem('mi-caddie-days')||'{}');const t=new Date().toLocaleDateString('sv');localStorage.setItem('mi-caddie-mode',JSON.stringify({day:t,mode:o[d]&&o[d].holes&&Object.keys(o[d].holes).length?'live':'post',d:d,man:true,onc:false,k:k}));localStorage.setItem('mi-caddie-last',JSON.stringify({day:t,at:'map',t:Date.now(),v:String(REPORT.ver||'')}));setTimeout(()=>location.reload(),0)}", [d, kind]); await pg.wait_for_timeout(2000)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # ---------- ① 在家（不在球場）：規劃 ----------
        ctx, pg, errs = await newctx(b)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,d])=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]))}", [CI, P2(TODAY)])
        await pg.reload(); await pg.wait_for_timeout(2500)
        lb = await label(pg); check("① 不在球場：模式鍵寫「規劃」", lb[1] == "規劃" and lb[0].startswith("楊梅") and not lb[2], lb)
        await pg.screenshot(path=O + "1a_plan_empty.png")
        await cadlib.open_course(pg); await pg.wait_for_timeout(300); t = await pg.inner_text(".cad-sheet"); await pg.screenshot(path=O + "1b_panel.png")
        check("① 換球場：直接選球場、沒有球桿距離（搬到我的球袋）、沒有日期和「預覽／正式／補登」可選", "選球場" in t and "球桿距離" not in t and "日期" not in t and "預覽" not in t and "正式" not in t and "補登" not in t, t[:90].replace("\n", " "))
        check("① 小面板：球桿距離不在這裡", "球桿距離" not in t)
        await pg.click(".cad-sheet .bksq"); await pg.wait_for_timeout(200); await cadlib.plan(pg, "楊梅"); await pg.wait_for_timeout(200)
        await cadlib.club(pg, "1W"); await cadlib.club(pg, "H"); await cadlib.club(pg, "A"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=O + "1c_plan_h1.png")
        V = await view(pg); k1 = "楊梅|0|1"
        check("① 規劃記第 1 洞：3 桿、存在 mi-caddie-view（key＝球場|分區|洞號，沒有日期）", k1 in V and len(V[k1]["s"]) == 3, list(V))
        await next_hole(pg); await cadlib.club(pg, "1W"); await cadlib.club(pg, "P"); await pg.wait_for_timeout(300)
        V = await view(pg); check("① 規劃再記第 2 洞", "楊梅|0|2" in V and len(V["楊梅|0|2"]["s"]) == 2, list(V))
        st = await pg.evaluate("()=>({shots:localStorage.getItem('mi-caddie-shots'),post:localStorage.getItem('mi-caddie-post'),mode:localStorage.getItem('mi-caddie-mode'),td:localStorage.getItem('mi-caddie-today')})")
        check("① 規劃不寫進正式／補登、沒有今天的卡片、存的模式是規劃", not json.loads(st["shots"] or '{"holes":{}}')["holes"] and st["post"] in (None, "{}") and st["td"] is None and json.loads(st["mode"])["mode"] == "view", st)
        # 規劃沒有計分卡（使用者 2026-12-22），地圖拉到底；清掉一洞在「選哪一洞？」下面
        g = await pg.evaluate("()=>({card:document.querySelector('.cad-card').offsetHeight,fin:document.querySelector('.cad-finb').offsetHeight,gap:innerHeight-document.querySelector('.cad-map').getBoundingClientRect().bottom,narrow:innerWidth<=640})")
        check("① 規劃：沒有計分卡、沒有「記錄成績」、地圖拉到畫面底", g["card"] == 0 and g["fin"] == 0 and (not g["narrow"] or 0 <= g["gap"] <= 24), g)
        await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(400); q = await pg.locator(".cad-map").inner_text(); hn = await pg.inner_text(".cad-hole"); check("① 規劃按「下一洞」：直接到第 3 洞，不問成績", "還沒記" not in q and "3" in hn, (hn, q[:60])); await pg.click(".cad-nb.pv"); await pg.wait_for_timeout(400)
        await pg.click(".cad-hole"); await pg.wait_for_timeout(300); t = await pg.inner_text(".cad-sheet"); pl = await pg.locator(".cad-sheet .hgrid button.pl b").all_inner_texts(); await pg.screenshot(path=O + "1d_card.png")
        check("① 選哪一洞：規劃過的第 1、2 洞有藍點、下面有「清掉第 2 洞的規劃」", "清掉第 2 洞的規劃" in t and pl == ["1", "2"], (t[:100].replace("\n", " "), pl))
        await pg.locator(".cad-sheet .rs-rml").click(); await pg.locator(".cad-sheet .rs-rmn").click(); V = await view(pg); check("① 按「取消」：沒清", "楊梅|0|2" in V)
        await pg.locator(".cad-sheet .rs-rml").click(); await pg.screenshot(path=O + "1e_clear.png"); await pg.locator(".cad-sheet .rs-rmy").click(); await pg.wait_for_timeout(400)
        V = await view(pg); check("① 清掉第 2 洞的規劃（第 1 洞還在）", "楊梅|0|2" not in V and "楊梅|0|1" in V, list(V))
        old2 = V["楊梅|0|2"]["s"][0]["c"] if "楊梅|0|2" in V else None; await cadlib.club(pg, "6i"); await cadlib.club(pg, "P"); await cadlib.club(pg, "A"); V = await view(pg)
        check("① 重記第 2 洞＝新的一份（舊的蓋掉）", len(V["楊梅|0|2"]["s"]) == 3 and V["楊梅|0|2"]["s"][0]["c"] != "一號木桿" and V["楊梅|0|2"]["s"][0]["c"] != old2, [z["c"] for z in V["楊梅|0|2"]["s"]])
        # 重記：已經有成績的洞再按「＋」＝問一次「重新規劃第 N 洞？」
        await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-view'));const h=o.holes['楊梅|0|2'];h.putts=2;h.on=3;localStorage.setItem('mi-caddie-view',JSON.stringify(o))}"); await pg.reload(); await pg.wait_for_timeout(3000)
        lab = await pg.inner_text(".cad-add"); check("① 規劃的洞記完成績：按鍵寫「重新規劃」（不是改成績）", "重新規劃" in lab, lab.replace("\n", " "))
        await pg.click(".cad-add"); await pg.wait_for_timeout(300); t = await pg.inner_text(".cad-msg"); await pg.screenshot(path=O + "1f_replan.png")
        check("① 先問「重新規劃第 2 洞？」＋重新規劃／取消", "重新規劃第 2 洞" in t and await pg.locator(".cad-msg .askb:not(.ok)").count() == 1, t.replace("\n", " "))
        await pg.locator(".cad-msg .askb:not(.ok)").click(); await pg.wait_for_timeout(300); V = await view(pg)
        check("① 取消：規劃不動", len(V["楊梅|0|2"]["s"]) == 3)
        await pg.click(".cad-add"); await pg.wait_for_timeout(300); await pg.locator(".cad-msg .askb.ok").click(); await pg.wait_for_timeout(800)
        await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(500); V = await view(pg)
        check("① 重新規劃：清掉舊的、記第一桿（只剩 1 桿、沒有成績）", len(V["楊梅|0|2"]["s"]) == 1 and V["楊梅|0|2"].get("putts") is None, V.get("楊梅|0|2"))
        # 補記：選過去的日子
        d3 = P2(TODAY - datetime.timedelta(days=3))
        await to_day(pg, d3, kind="add")
        lb = await label(pg); mm = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-mode'))")
        check("① 補登：選過去的日期、最上面寫「補登 M/D」", lb[2] and lb[1] == f"補登{(TODAY - datetime.timedelta(days=3)).month}/{(TODAY - datetime.timedelta(days=3)).day}" and mm["mode"] == "post" and mm["d"] == d3, (lb, mm))
        await pg.screenshot(path=O + "1e_post.png")
        await pg.reload(); await pg.wait_for_timeout(2500); lb = await label(pg)
        check("① 補記的日子重新載入還在", lb[2], lb)
        await cadlib.go_mode(pg, "view"); lb = await label(pg); check("① 四顆大鍵選「規劃球場」", lb[1] == "規劃" and not lb[2], lb)
        state = await ctx.storage_state(); check("① 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- ② 隔天到球場：記錄模式照規劃畫 ----------
        tm = datetime.datetime.combine(TODAY + datetime.timedelta(days=1), datetime.time(9, 0)); t1 = ll(HS[0], HS[0]['tee'])
        ctx, pg, errs = await newctx(b, {"latitude": t1[0], "longitude": t1[1], "accuracy": 6}, state, tm)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,d])=>{localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.removeItem('mi-caddie-mode');sessionStorage.clear()}", [CI, P2(TODAY + datetime.timedelta(days=1))])
        await pg.reload(); await pg.wait_for_timeout(4500); await __import__("cadlib").live(pg); await pg.wait_for_timeout(900)   # 2026-12-23 起自己按「上場記錄」，不自動判斷
        lb = await label(pg); check("② 隔天在球場：最上面寫「上場記錄」", lb[1] == "上場記錄" and not lb[2], lb)
        V = await view(pg); check("② 換日期後規劃還在（兩洞）", "楊梅|0|1" in V and "楊梅|0|2" in V, list(V))
        br = await pg.inner_text(".hud.br"); await pg.screenshot(path=O + "2a_live_plan.png")
        check("② 第 1 洞還沒打：照規劃畫（右下寫「規劃」）", "規劃" in br and "1W" in br, br.replace("\n", " "))
        n = await pg.evaluate("()=>[document.querySelectorAll('.cad-map .cad-tag.pl').length,document.querySelectorAll('.cad-map .cad-plantags circle').length]"); check("② 圖上每個規劃點一個圈（裡面寫號碼）＋最多一張「① 1W」小牌", n[1] == 3 and 1 <= n[0] <= 3, n)
        ov = await pg.evaluate("""()=>{const r=e=>e.getBoundingClientRect(),T=[...document.querySelectorAll('.cad-map .cad-tag.pl')].filter(e=>e.style.visibility!=='hidden').map(r),X=[...document.querySelectorAll('.cad-map svg text')].filter(t=>t.textContent.trim()&&!/^[123]$/.test(t.textContent.trim())).map(r),hit=(a,b)=>a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top;let n=0;T.forEach((a,i)=>{T.slice(i+1).forEach(b=>{if(hit(a,b))n++});X.forEach(b=>{if(hit(a,b))n++})});return n}""")
        check("② 規劃小牌不和別的小牌、碼數、機率數字重疊", ov == 0, ov)
        pl = await pg.evaluate("()=>{const a=document.querySelector('.cad-map .cad-plan');return a&&[a.getAttribute('stroke'),a.getAttribute('stroke-dasharray')]}")
        check("② 規劃是黃色虛線", pl and pl[0] == "#ffe24a" and pl[1], pl)
        await pg.click(".cad-add"); await pg.wait_for_timeout(200); await pg.locator('.cad-sheet .clubs3 button[data-c="1W"]').first.click()
        await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(600)
        br = await pg.inner_text(".hud.br"); n = await pg.evaluate("()=>document.querySelectorAll('.cad-map .cad-plantags circle, .cad-map .cad-tag.pl').length"); await pg.screenshot(path=O + "2b_live_shot.png")
        check("② 打了第一桿：規劃收起來、回到即時建議", "規劃" not in br and n == 0, br.replace("\n", " "))
        S = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes"); V2 = await view(pg)
        check("② 記錄寫進正式、規劃一個位元組都沒動", len(S["楊梅|0|1"]["s"]) == 1 and V2 == V)
        await next_hole(pg); br = await pg.inner_text(".hud.br") if await pg.locator(".hud.br").count() else ""
        check("② 瀏覽下一洞（第 2 洞）只是看：照規劃畫、不記東西", "規劃" in br and "楊梅|0|2" not in await pg.evaluate("()=>localStorage.getItem('mi-caddie-shots')"), br.replace("\n", " "))
        await pg.screenshot(path=O + "2c_live_h2.png")
        check("② 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- ③ 從成績打開過去的一場、去規劃別的球場回到今天 ----------
        d5 = P2(TODAY - datetime.timedelta(days=5))
        days = {d5: {"day": d5, "holes": {"楊梅|0|1": {"s": [{"p": [0, 0], "c": "1W", "t": 1, "f": [t1[0], t1[1], 5, 1]}], "putts": 2, "on": 3, "pen": 0, "steps": None}}}}
        ctx, pg, errs = await newctx(b)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([d,days])=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-caddie-days',JSON.stringify(days))}", [d5, days])
        await pg.goto(BASE + "index.html"); await pg.goto(BASE + "caddie.html#open=" + d5 + "|楊梅"); await pg.wait_for_timeout(3500)
        lb = await label(pg); md = (TODAY - datetime.timedelta(days=5)); check("③ 從成績打開 12/18 這類過去的一場：「過去」、球場名後面「M/D」、沒有「‹ 成績」", lb[2] and lb[1] == f"過去{md.month}/{md.day}" and await pg.locator(".cad-back").count() == 0 and await pg.locator(".cad-today").count() == 0, lb)
        await pg.screenshot(path=O + "3a_past.png")
        # 直接點頁籤（沒有 #open、sessionStorage 也清掉）：停在最後看的那一場、只能看（2026-12-23）
        await pg.evaluate("()=>sessionStorage.clear()"); await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(2500); lb = await label(pg)
        check("③ 重開（沒有 #open）停在過去那一場", lb[2] and lb[1] == f"過去{md.month}/{md.day}", lb)
        await cadlib.plan(pg, CN); await pg.wait_for_timeout(500)
        lb = await label(pg); check("③ 去規劃別的球場＝回到今天（不再寫過去的日期）", not lb[2] and lb[1] == "規劃" and lb[0].startswith(CN), lb)
        mm = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-mode'))"); check("③ 存著的過去模式清掉", mm["d"] == P2(TODAY) and mm["mode"] == "view", mm)
        await pg.screenshot(path=O + "3b_back.png")
        check("③ 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- ④ 舊的預設路線搬進規劃 ----------
        ctx, pg, errs = await newctx(b)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(300)
        old = {"楊梅|0|3": {"s": [{"p": [round(v) for v in HS[2]['tee']], "c": "1W", "l": "T"}, {"p": [round(v) for v in HS[2]['pin']], "c": "A"}], "at": "2026-12-01"}, "楊梅|0|4": "壞", "楊梅|0|5": {"s": [{"p": None, "c": "x"}]}}
        await pg.evaluate("([ci,o,d])=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',2,d]));localStorage.setItem('mi-caddie-route',JSON.stringify(o))}", [CI, old, P2(TODAY)])
        await pg.reload(); await pg.wait_for_timeout(2500)
        V = await view(pg); check("④ 舊預設路線搬進規劃（壞資料不搬）、舊的鍵拿掉", list(V) == ["楊梅|0|3"] and await pg.evaluate("()=>localStorage.getItem('mi-caddie-route')") is None, list(V))
        check("④ 搬過來的第 3 洞照樣畫成規劃（記錄模式才畫；這裡是規劃：看得到自己記的桿）", await pg.locator(".cad-add").count() > 0)
        check("④ 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- ⑤ 重置這座球場的規劃 ----------
        ctx, pg, errs = await newctx(b)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(300)
        st = lambda hs: {"s": [{"p": [round(v) for v in hs['tee']], "c": "1W", "l": "T"}, {"p": [round(v) for v in hs['pin']], "c": "A"}], "at": "2026-12-01"}
        yv = {CN+"|0|1": st(HS[0]), CN+"|0|2": st(HS[1]), "楊梅|0|1": st(HS[0])}
        await pg.evaluate("([ci,o,d])=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'"+CN+"',0,d]));localStorage.setItem('mi-caddie-view',JSON.stringify({day:d,holes:o}))}", [CJ, yv, P2(TODAY)])
        await pg.reload(); await pg.wait_for_timeout(2500)
        lb = await label(pg); print("  ⑤ 球場", lb)
        # 「重置這座球場的規劃」在四顆大鍵 → 規劃球場的面板裡（淡淡的底線字，和「從行事曆拿掉」同一種）
        SUB = ".cad-sheet .md-sub:not([hidden])"
        await cadlib.plan(pg, CN, ok=False); t = await pg.inner_text(SUB); await pg.screenshot(path=O + "5a_btn.png")
        check("⑤ 規劃球場面板下面有「重置這座球場的規劃（2 洞）」", "重置這座球場的規劃（2 洞）" in t, t[:160].replace("\n", " "))
        await pg.locator(SUB + " .md-rst .rs-rml").click(); await pg.wait_for_timeout(200); t = await pg.inner_text(SUB); await pg.screenshot(path=O + "5b_ask.png")
        check("⑤ 先問：重置／取消", f"重置{CN}的 2 洞規劃？" in t and await pg.locator(SUB + " .md-rst .rs-rmy").count() == 1, t[-80:].replace("\n", " "))
        await pg.locator(SUB + " .md-rst .rs-rmn").click(); await pg.wait_for_timeout(200)
        check("⑤ 取消：規劃不動、連結回來", len(await view(pg)) == 3 and await pg.locator(SUB + " .md-rst .rs-rml").count() == 1)
        await pg.locator(SUB + " .md-rst .rs-rml").click(); await pg.locator(SUB + " .md-rst .rs-rmy").click(); await pg.wait_for_timeout(500); V = await view(pg); await pg.screenshot(path=O + "5c_done.png")
        check("⑤ 重置：CN 0 洞、楊梅還在", list(V) == ["楊梅|0|1"], list(V))
        check("⑤ 重置後留在規劃球場面板、連結不見", await pg.locator(".cad-sheet .mdbox").count() == 1 and await pg.locator(SUB + " .md-rst").count() == 0)
        await pg.click(".cad-sheet .mdbox .finbar .cxl"); await pg.wait_for_timeout(300)
        await cadlib.plan(pg, CN, ok=False); check("⑤ 再開面板：不再有重置", await pg.locator(SUB + " .md-rst").count() == 0)
        await pg.click(".cad-sheet .mdbox .finbar .cxl"); await pg.wait_for_timeout(200)
        check("⑤ 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # 記錄模式（今天、在球場）面板沒有這顆鍵
        t1 = ll(HS[0], HS[0]['tee'])
        ctx, pg, errs = await newctx(b, {"latitude": t1[0], "longitude": t1[1], "accuracy": 6})
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,o,d])=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-view',JSON.stringify({day:d,holes:o}));localStorage.setItem('mi-caddie-shots',JSON.stringify({day:d,holes:{'楊梅|0|1':{s:[{p:[0,0],c:'1W',t:1,f:[25.03,121.5,5,1]}]}}}))}", [CI, {"楊梅|0|1": st(HS[0])}, P2(TODAY)])
        await pg.reload(); await pg.wait_for_timeout(4500); lb = await label(pg)
        for _ in range(10):
            if lb[1] == '上場記錄': break
            await pg.wait_for_timeout(1500); lb = await label(pg)
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300)
        check("⑤ 記錄模式：四顆大鍵沒有重置", lb[1] == "上場記錄" and await cadlib.at_home(pg) and await pg.locator(".md-rst").count() == 0, lb)
        await ctx.close()
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
