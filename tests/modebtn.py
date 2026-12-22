# 桿弟第一列最左邊的模式鍵（使用者 2026-12-22：「模式要列出來、兩個字、按那裡換模式；按球場換模式很怪」，docs/2026-12/2026-12-21_桿弟第一列球場名.md）：
# 上場／規劃／補登／過去四種的字、寬度不變、點了開「這一場要做什麼？」；球場名只是顯示（不是按鍵、點了沒事）；球場名後面小字寫這一場的日期（上場＝今天、補登和過去＝那一天、不是今年多寫年、規劃不寫），放不下先不畫小圖、再到第二行；
# 地圖左上角那一格：上場＝定位燈，規劃只寫排的日期、「不算成績」，其他不出現、離旗桿的大字靠回左邊；
# 打開時不會先閃出別的模式；看作者的資料沒有補登；全部球場 × 規劃、上場 × 320／360／393／1280 放得下（360 以上球場名都不截斷）。
# 用法：CAD_BASE=http://127.0.0.1:埠 [MI_OUT=資料夾] python3 tests/modebtn.py [light|dark] [all＝全部球場都量，約 5 分鐘]
import asyncio, datetime, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; ALL = 'all' in sys.argv
BASE = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"
OUTD = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/modebtn_{SCH}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra, flush=True)
YS = (24.8811689, 121.1569974)   # 揚昇第 1 洞發球台
TODAY = datetime.date.today(); iso = lambda n: (TODAY + datetime.timedelta(days=n)).isoformat(); md = lambda s: f"{int(s[5:7])}/{int(s[8:])}"
ROW = """()=>{const q=s=>document.querySelector(s),R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom].map(v=>Math.round(v*10)/10)},T=q('.cad-top'),b=q('.cad-mode'),c=q('.cad-course'),n=c.querySelector('b'),
 vis=[b,c,q('.cad-g18'),q('.cad-seg')].filter(e=>!e.hidden),seg=[...document.querySelectorAll('.cad-seg button')],t=R(T),bx=vis.map(R);
 const nw=()=>n.getBoundingClientRect().width;const k=n.cloneNode(true);k.style.cssText='position:absolute;visibility:hidden;max-width:none;overflow:visible';c.appendChild(k);const full=k.getBoundingClientRect().width;k.remove();const dt=c.querySelector('.dt'),D=R(dt),N=R(n),two=c.classList.contains('two');
 return {m:b.querySelector('.nm').textContent,w:Math.round(b.getBoundingClientRect().width),h:Math.round(b.getBoundingClientRect().height),name:n.textContent,cut:nw()<full-0.2,ic:c.querySelector('.ci').getBoundingClientRect().width,seg:seg.map(e=>e.textContent),segw:seg.map(e=>Math.round(e.getBoundingClientRect().width)),one:q('.cad-seg').classList.contains('one'),g18:q('.cad-g18').hidden?'':q('.cad-g18').textContent,
 over:bx.some((r,i)=>i&&r[0]<bx[i-1][2]-0.5)||bx[bx.length-1][2]>t[2]+1,bcut:[b,q('.cad-g18'),...seg].some(e=>!e.hidden&&e.scrollWidth>e.clientWidth+1),
 dt:dt.textContent,two,fs:parseFloat(getComputedStyle(dt).fontSize),dok:!dt.dataset.d||(D[1]>=t[1]&&D[3]<=t[3]&&D[2]<=R(c)[2]+8.5&&(two?D[1]>=N[1]+15&&D[0]<=N[0]+1:D[0]>=N[2]-8.5)),cy:Math.abs((R(c.querySelector('.cn'))[1]+R(c.querySelector('.cn'))[3])/2-(t[1]+t[3])/2)}}"""
CHIP = """()=>{const e=document.querySelector('.cad-here'),m=document.querySelector('.cad-map').getBoundingClientRect(),t=document.querySelector('.cad-map .hud.tl');return {vis:!!e.offsetWidth,hidden:e.hidden,t:e.innerText.trim().split('\\n'),al:e.getAttribute('aria-label'),r:Math.round(e.getBoundingClientRect().right-m.left),tl:t?Math.round(t.getBoundingClientRect().left-m.left):null}}"""
# 打開的過程中模式鍵出現過哪些字
WATCH = "()=>{window.__modes=[];const f=()=>{const e=document.querySelector('.cad-mode .nm');const t=e&&e.textContent;if(t&&window.__modes[window.__modes.length-1]!==t)window.__modes.push(t)};new MutationObserver(f).observe(document,{subtree:true,childList:true,characterData:true})}"
async def newpg(b, w, geo=None, av=False, h=800):
    kw = dict(permissions=["geolocation"], geolocation={"latitude": geo[0], "longitude": geo[1], "accuracy": 8}) if geo else {}
    ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", **kw)
    if av: await cadlib.author(ctx)
    await ctx.add_init_script("(" + WATCH + ")()"); await ctx.add_init_script("try{localStorage.setItem('mi-theme-cad','%s')}catch(e){}" % SCH)
    pg = await ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e))); return ctx, pg
async def go(pg, h="", ms=1500):
    await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html" + h); await pg.wait_for_selector(".cad-course b"); await pg.wait_for_timeout(ms)
async def panel_on(pg): return await pg.evaluate("()=>{const s=document.querySelector('.cad-sheet');return !s||s.hidden?null:(s.querySelector('.hd b')||{}).textContent+'|'+(s.querySelector('.md-pick.on')||{dataset:{}}).dataset.k}")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); W0 = {}
        # ---- 四種模式（393） ----
        ctx, pg = await newpg(b, 393, (25.03, 121.56)); dn, dp = iso(3), iso(-4)
        for h, k, want, chip in (("#plan=|南寶", "view", "規劃", None), (f"#plan={dn}|南寶", "view", "規劃", md(dn)), (f"#open={dp}|揚昇|||add", "add", "補登", md(dp)), (f"#open={dp}|揚昇", "past", "過去", md(dp)), ("#live=南寶", "live", "上場", "燈")):
            if k == "view" and chip: await go(pg); await pg.evaluate("d=>localStorage.setItem('mi-caddie-sched',JSON.stringify([{c:'南寶',d,t:1}]))", dn)
            await go(pg, h, 2500); r = await pg.evaluate(ROW); c = await pg.evaluate(CHIP); ms = await pg.evaluate("()=>window.__modes"); W0.setdefault(393, set()).add(r["w"])
            check(f"模式鍵「{want}」{'（' + chip + '）' if chip else ''}：兩個字、48 高、寫得下", r["m"] == want and r["h"] == 48 and not r["bcut"] and not r["over"] and not r["cut"] and r["cy"] < 1.5, r)
            check(f"「{want}」打開時沒有閃出別的模式", ms == [want], ms)
            if chip == "燈": check("上場：地圖左上角是定位燈、不寫模式", c["vis"] and c["t"][0] in ("定位", "沒有GPS", "不在此洞", "不在球場") and c["al"] is None, c)
            elif chip and k == "view": check(f"「{want}」：地圖左上角只寫「{chip}」", c["vis"] and c["t"] == [chip] and c["al"] == chip + "，換模式", c)
            else: check(f"「{want}」{'沒排日期' if k == 'view' else ''}：地圖左上角那一格不出現", not c["vis"] and c["hidden"], c)
            wd = "" if k == "view" else f"（{md(iso(0) if k == 'live' else dp)}）"; check(f"「{want}」：球場名後面{'寫' + wd if wd else '不寫日期'}、小字、同一行", r["dt"] == wd and r["dok"] and not r["two"] and 14 <= r["fs"] <= 15, r)
            await pg.screenshot(path=O + f"393_{k}{'_d' if chip and k == 'view' else ''}.png")
            await pg.click(".cad-course b"); await pg.wait_for_timeout(200); check(f"「{want}」點球場名：沒事", await panel_on(pg) is None, await panel_on(pg))
            await pg.click(".cad-mode"); await pg.wait_for_timeout(250); check(f"「{want}」點模式鍵：開「這一場要做什麼？」、預選這一種", await panel_on(pg) == "這一場要做什麼？|" + k, await panel_on(pg))
            await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(200)
            if chip and k == "view": await pg.click(".cad-here"); await pg.wait_for_timeout(250); check(f"「{want}」點地圖左上角的日期：開同一個面板", await panel_on(pg) == "這一場要做什麼？|" + k); await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(200)
        check("四種模式的模式鍵一樣寬", len(W0[393]) == 1, W0)
        a = await pg.evaluate("()=>{const c=document.querySelector('.cad-course'),s=getComputedStyle(c),m=document.querySelector('.cad-mode');return [c.tagName,c.tabIndex,c.getAttribute('role'),s.cursor,s.borderTopWidth,m.tagName,m.getAttribute('aria-label'),m.getAttribute('aria-haspopup'),!!m.querySelector('.dd')]}")
        check("球場名不是按鍵（div、不能 focus、沒有框、游標照舊）；模式鍵有說明和 ▾", a == ["DIV", -1, None, "default", "0px", "BUTTON", "上場記錄，換模式", "dialog", True], a)
        # 換球場只在面板裡：換了照舊、取消還原
        await go(pg, "#plan=|南寶", 2000); await pg.click(".cad-mode"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .md-sub:not([hidden]) .md-crow"); await pg.wait_for_selector(".cpk-list .cpk-row"); await pg.fill(".cpk-q", "揚昇"); await pg.wait_for_timeout(400); await pg.click('.cpk-list .cpk-row[data-s="揚昇"]'); await pg.wait_for_timeout(400); await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(400)
        r = await pg.evaluate(ROW); check("面板換球場再取消：還是南寶、規劃", (r["name"], r["m"]) == ("南寶", "規劃"), r)
        await pg.evaluate("()=>localStorage.removeItem('mi-caddie-sched')"); await go(pg, "#plan=|南寶", 2000)
        # 長按放球 → 左上有離旗桿的大字：那一格不出現時靠回左邊
        m = await pg.locator(".cad-map").bounding_box(); await pg.mouse.move(m["x"] + m["width"] * .4, m["y"] + m["height"] * .5); await pg.mouse.down(); await pg.wait_for_timeout(700); await pg.mouse.up(); await pg.wait_for_timeout(600)
        c = await pg.evaluate(CHIP); check("那一格不出現：離旗桿的大字靠左（8 px）", c["tl"] is not None and 6 <= c["tl"] <= 12, c); await pg.screenshot(path=O + "393_nochip_tl.png")
        await pg.evaluate("d=>localStorage.setItem('mi-caddie-sched',JSON.stringify([{c:'南寶',d,t:1}]))", dn); await pg.mouse.move(m["x"] + m["width"] * .4, m["y"] + m["height"] * .55); await pg.mouse.down(); await pg.wait_for_timeout(700); await pg.mouse.up(); await pg.wait_for_timeout(600)
        c = await pg.evaluate(CHIP); check("排了日期：大字往右讓開日期", c["vis"] and c["tl"] >= c["r"] + 4, c)
        check("沒有 JS 錯誤", not pg.errs, pg.errs); await ctx.close()
        # ---- 不是今年的一場：多寫年；隔天打開：日期跟著變；上場時和紀錄存在哪一天同一個日期 ----
        ctx, pg = await newpg(b, 393, (25.03, 121.56)); y = TODAY.year - 1; await go(pg, f"#open={y}-12-18|揚昇", 2500); r = await pg.evaluate(ROW)
        check("去年的一場：「（YY/12/18）」、放得下", r["m"] == "過去" and r["dt"] == f"（{y % 100:02d}/12/18）" and not r["cut"] and r["dok"], r); await pg.screenshot(path=O + "393_lastyear.png")
        await pg.click(".cad-mode"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500); r = await pg.evaluate(ROW); check("切到規劃：日期馬上拿掉", r["m"] == "規劃" and r["dt"] == "", r)
        await pg.click(".cad-mode"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(700); r = await pg.evaluate(ROW); check("切到上場：馬上寫今天", r["m"] == "上場" and r["dt"] == f"（{md(iso(0))}）", r); await ctx.close()
        ctx, pg = await newpg(b, 393, (25.03, 121.56)); await ctx.add_init_script("(()=>{const D=Date,o=864e5;class X extends D{constructor(...a){a.length?super(...a):super(D.now()+o)}static now(){return D.now()+o}}window.Date=X})()")
        await go(pg, "#live=揚昇", 2000); await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500); r = await pg.evaluate(ROW); dy = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')).day")
        check("隔天打開：寫隔天的日期、和紀錄存的那一天一樣", r["dt"] == f"（{md(iso(1))}）" and dy == iso(1), (r["dt"], dy)); await ctx.close()
        # ---- 找不到球場的訊息 ----
        ctx, pg = await newpg(b, 393, (25.03, 121.56)); await go(pg, "#plan=|沒有這座", 300); t = await pg.inner_text(".cad-msg"); await pg.wait_for_timeout(700)
        check("找不到球場：叫人點左上角、自己打開面板", "請點左上角換球場" in t and (await panel_on(pg) or "").startswith("這一場要做什麼"), (t, await panel_on(pg))); await ctx.close()
        # ---- 人在球場卻是規劃 ----
        ctx, pg = await newpg(b, 393, YS); await go(pg, "", 3000); await ctx.set_geolocation({"latitude": YS[0] + 0.00001, "longitude": YS[1], "accuracy": 8}); await pg.wait_for_timeout(1500); r = await pg.evaluate(ROW); ms = await pg.evaluate("()=>window.__modes"); check("在揚昇打開：上場（決定之前寫規劃）", r["m"] == "上場" and ms in (["規劃", "上場"], ["上場"]), (r, ms))
        await pg.click(".cad-mode"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(900)
        r = await pg.evaluate(ROW); c = await pg.evaluate(CHIP); check("在球場選規劃：模式鍵「規劃」、左上角只寫「不算成績」", r["m"] == "規劃" and c["vis"] and c["t"] == ["不算成績"], (r, c)); await pg.screenshot(path=O + "393_nocount.png"); await ctx.close()
        # ---- 看作者的資料：沒有補登 ----
        ctx, pg = await newpg(b, 393, (25.03, 121.56), av=True); await go(pg, "", 2500); await pg.click(".cad-mode"); await pg.wait_for_timeout(300)
        ks = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-pick')].map(e=>e.dataset.k)"); check("看作者的資料：面板沒有補登", ks == ["live", "view", "past"], ks); await ctx.close()
        # ---- 放得下 ----
        ctx, pg = await newpg(b, 393, (25.03, 121.56)); await go(pg); IDX = await pg.evaluate("()=>CD.IDX.filter(c=>c.L.length).map(c=>[c.s,c.L.length,c.L.reduce((a,l)=>a+l.h.length,0)])"); await ctx.close(); names = [x[0] for x in IDX]
        lens = sorted(names, key=lambda s: -len(s.encode("utf-8")))[:4]; pick = names if ALL else list(dict.fromkeys(["揚昇", "礁溪", "南寶", "斑芝花", "第一", "南一", "大崗山", "台北", "美麗華", "林口"] + lens))
        for w in (320, 360, 393, 1280):
            ctx, pg = await newpg(b, w, (25.03, 121.56), h=700); rep = {"cut": [], "one": [], "noic": [], "two": []}; bad = []; ws = set()
            for md_ in ("plan", "live"):
                for S in pick:
                    await go(pg, ("#plan=|" if md_ == "plan" else "#live=") + S, 350); r = await pg.evaluate(ROW); ws.add(r["w"]); tag = f"{S}{'規' if md_ == 'plan' else '上'}"
                    if r["name"] != S or r["m"] != ("規劃" if md_ == "plan" else "上場") or r["over"] or r["bcut"] or r["h"] != 48 or r["cy"] > 1.5 or not r["dok"] or bool(r["dt"]) != (md_ == "live"): bad.append((tag, r))
                    if r["cut"]: rep["cut"].append(tag)
                    if r["one"]: rep["one"].append(tag)
                    if r["ic"] < 1: rep["noic"].append(tag)
                    if r["two"]: rep["two"].append(tag)
                    if not ALL: await pg.screenshot(path=O + f"{w}_{md_}_{S}.png", clip={"x": 0 if w < 900 else 780, "y": 0, "width": min(w, 500), "height": 330})
            check(f"{w} 寬 {len(pick)} 座 × 規劃、上場：不重疊、不超出、格子不截斷、模式鍵一樣寬、上場有日期而且在這一列裡", not bad and len(ws) == 1, (ws, bad[:4])); print("     名字「…」", rep["cut"], "｜退成一顆", rep["one"], "｜不畫小圖", rep["noic"], "｜日期第二行", rep["two"], flush=True)
            if w == 320: check("320 寬：日期沒有讓球場名多截斷（只有本來就放不下的）", set(rep["cut"]) <= {"大崗山上", "Legend Hill上"}, rep["cut"])
            if w >= 360: check(f"{w} 寬：球場名都不截斷、不退成一顆", not rep["cut"] and not rep["one"], rep)
            await ctx.close()
        await b.close(); print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
