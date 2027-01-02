# 國外、沒有地圖的球場（使用者 2027-01-02，docs/2027-01/2027-01-02_國外沒有地圖.md）。假定位，在世界各地走整場。約 5 分鐘
#   ① 附近沒有認得的球場：「新增這座球場」，名字、洞數 ② 切到還沒設定的洞自己跳出「設定第 N 洞」：Par 一定要點、碼數可以空著；取消只剩正中間一顆「設定球洞」，沒有「＋」和「記錄成績」；示意圖照著畫；記成績不再問 Par ③ 示意圖跟著打過的點彎、人永遠在旗子前面、果嶺沒按過是「?」圓牌、果嶺按過才是紅旗
#   ④ 碼數是真的量到的（誤差 2 碼內）⑤ 少按了寫「少按 N 桿」、不補假的點、那一洞的碼數不進統計 ⑥ 沒有定位、整洞沒按也能記成績 ⑦ 18 洞、9 洞打完進成績頁、桿數推桿都對
#   ⑧ 隔天再來：自己認出來、Par 記得 ⑨ 改名、從名單拿掉：打過的還在 ⑩ 備份到別的手機 ⑪ 台灣的球場照舊、不出現「新增這座球場」 ⑫ 飛航模式關掉重開，回到那一洞
# 用法：CAD_BASE=http://127.0.0.1:埠 worldcourse.py [light|dark] [寬度]；截圖 $MI_OUT（預設 /tmp/golf_tests/）worldcourse_*.png
import asyncio, json, math, os, random, sys
from playwright.async_api import async_playwright
A = sys.argv[1:]; TH = next((a for a in A if a in ("light", "dark")), "light"); W = int(next((a for a in A if a.isdigit()), "393")); HH = {360: 640, 430: 932}.get(W, 793)
B = os.environ.get("CAD_BASE", "http://127.0.0.1:8765") + "/reports/"; OUT = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(OUT, exist_ok=True); O = f"{OUT}worldcourse_{TH[0]}{W}_"
bad = []; n_ok = 0
def check(t, ok, x=""):
    global n_ok
    if ok: n_ok += 1
    else: bad.append(t)
    print("✓" if ok else "✗", t, "" if ok else str(x)[:400], flush=True)
YD = 0.9144; R = 6371008.8
def off(c, n, e): return (c[0] + math.degrees(n * YD / R), (c[1] + math.degrees(e * YD / (R * math.cos(math.radians(c[0])))) + 180) % 360 - 180)
def dist(a, b):
    p1, p2, dl = math.radians(a[0]), math.radians(b[0]), math.radians((b[1] - a[1] + 180) % 360 - 180); return 2 * R * math.asin(math.sqrt(math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)) / YD
async def new(b, ll, skew=0, sw=False, **k):
    c = await b.new_context(viewport={"width": W, "height": HH}, device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme=TH, permissions=["geolocation"] if ll else [], geolocation={"latitude": ll[0], "longitude": ll[1], "accuracy": 5} if ll else None, **k)
    if skew: await c.add_init_script("(()=>{const D=Date,k=%d;class X extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}}window.Date=X})()" % skew)
    g = await c.new_page(); g.set_default_timeout(8000); g.er = []; g.on("pageerror", lambda e: g.er.append(str(e)[:300])); await g.goto(B + "about.html")
    await g.evaluate("([t,w])=>{localStorage['mi-gps-ok']='1';localStorage['mi-theme-cad']=t;localStorage['mi-theme']=t;localStorage.__cad_just='300';if(w)localStorage.__mi_sw='1'}", [TH, sw]); return c, g
at = lambda c, p: c.set_geolocation({"latitude": p[0], "longitude": p[1], "accuracy": 5})
async def live(g): await g.goto(B + "caddie.html"); await g.wait_for_timeout(1500); await g.click(".ch-live"); await g.wait_for_timeout(1300)
async def create(g, name, n=18):
    await g.click(".md-crow.go"); await g.wait_for_timeout(250)
    if name: await g.fill(".cad-sheet .mi-in", name)
    if n == 9: await g.locator(".mi-seg button").nth(1).click()
    await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(1000)
async def setup(g, par, dg="", yd=""):
    if par: await g.click(f'.mi-seg button[data-v="{par}"]')
    await g.click(f'.mi-seg.dg button[data-v="{dg}"]'); await g.fill(".mi-ydr .mi-yd", str(yd)); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(300)
async def score(g, par, on, pu=2, st=5, pen=0):
    await g.click(".cad-finb"); await g.wait_for_timeout(200)
    for f, v in (("on", on), ("putts", pu), ("steps", st), ("pen", pen)):
        if f == "steps" and not pu: continue
        if f == "pen" and pen and await g.locator('.cad-sheet .nums[data-f="pen"] button[data-v="y"]').count(): await g.click('.cad-sheet .nums[data-f="pen"] button[data-v="y"]')
        e = g.locator(f'.cad-sheet .nums[data-f="{f}"] button[data-v="{v}"]')
        if not await e.count(): await g.click(f'.cad-sheet .nums[data-f="{f}"] .mo')
        if "on" not in (await e.get_attribute("class") or "").split(): await e.click()
    await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(450)
ST = "([s,h])=>JSON.parse(localStorage['mi-caddie-shots']||'{\"holes\":{}}').holes[s+'|0|'+h]"
MAP = "()=>{const q=s=>document.querySelector('.cad-map '+s),t=document.querySelector('.hud.tl');return {tl:t?t.innerText.replace(/\\s+/g,' '):'',no:!!q('.cad-noflag'),fl:!!q('.cad-flag'),tr:!!q('canvas.cad-terr'),at:(q('.cad-attr')||{}).textContent||'',br:(document.querySelector('.hud.br')||{}).innerText||'',seg:[...document.querySelectorAll('.cad-seg')].map(e=>e.textContent)}}"
LAY = "()=>{const W=innerWidth,bad=[];document.querySelectorAll('.cad-map .hud,.cad-map .hud b,.cad-map .hud button,.cad-sheet .box *').forEach(e=>{const r=e.getBoundingClientRect();if(!r.width||getComputedStyle(e).visibility==='hidden')return;if(r.right>W+1||r.left<-1)bad.push('out '+e.className+e.textContent.slice(0,20));if(e.children.length===0&&e.textContent.trim()&&e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline')bad.push('cut '+e.textContent.slice(0,20))});return bad}"
async def hole(c, g, org, br, par, rnd, press):
    """從 org 往 br 方向打一洞；press：all 都按（含果嶺）、nogreen 果嶺沒按、miss 中間漏一桿、tee 只按開球、none 都沒按。回傳（按的點, 幾 ON）"""
    L = {3: 155, 4: 370, 5: 505}[par] * rnd.uniform(.9, 1.1); on = par - 1 + rnd.choice((-1, 0, 0, 1) if par > 3 else (0, 0, 1)); fr = [0] + [L * (i + rnd.uniform(-.12, .12)) / on for i in range(1, on)] + [L]; bd = rnd.choice((0, 0, 35, -45)); P = []
    for i, d in enumerate(fr): a = math.radians(br + bd * (d / L) ** 1.5); P.append(off(org, d * math.cos(a), d * math.sin(a)))
    use = {"all": range(on + 1), "nogreen": range(on), "miss": [i for i in range(on) if i != 1], "tee": [0], "none": []}[press]
    for i in use: await at(c, P[i]); await g.wait_for_timeout(1250); await g.click(".cad-add"); await g.wait_for_timeout(420)
    return P, [P[i] for i in use], on
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); SHT = lambda g, n: g.screenshot(path=O + n + ".png"); rnd = random.Random(7)
        # 一場 18 洞 × 四個地方（第一個地方細看，其他走 4 洞）
        for name, org, N in (("St Andrews Old Course", (56.3467, -2.8120), int(os.environ.get("MI_HOLES", 18))), ("Queenstown 皇后鎮", (-45.0302, 168.6616), 4), ("Waikiki", (21.2860, -157.8300), 3), ("Taveuni 換日線", (-16.8000, 179.9990), 3)):
            if os.environ.get("MI_ONLY", "") not in name: continue
            c, g = await new(b, org); await live(g); tx = await g.inner_text(".cad-sheet"); check(f"① {name}：附近沒有認得的球場，可以新增", "新增這座球場" in tx, tx); await create(g, name); tot = pt = 0; kinds = ["all", "nogreen", "miss", "tee", "none", "all"]; o2 = org; errs = []; pars = []
            for h in range(1, N + 1):
                par = [4, 5, 3, 4][(h - 1) % 4]; k = kinds[(h - 1) % 6]; br = rnd.uniform(0, 360); await at(c, o2); await g.wait_for_timeout(500)
                lay = await g.evaluate(LAY); gate = await g.evaluate("()=>[(document.querySelector('.cad-sheet:not([hidden]) .hd')||{}).textContent,(document.querySelector('.cad-sheet .finbar .ok')||{}).textContent]")
                if h <= 3: await SHT(g, f"{name[:4]}_{h}a")
                await g.click(".cad-sheet .finbar .ok"); await g.click(".cad-sheet .finbar .cxl"); await g.wait_for_timeout(250); m = await g.evaluate(MAP); blk = not await g.locator(".cad-add").is_visible() and not await g.locator(".cad-finb").is_visible() and await g.locator(".mi-setb").is_visible()
                if h <= 3: await SHT(g, f"{name[:4]}_{h}c0"); check(f"② {name} 第 {h} 洞：自己跳出來、Par 沒點不能完成；取消只剩正中間一顆，沒有「＋」「記錄成績」", gate == [f"設定第 {h} 洞", "先點 Par"] and blk and m["tr"] and m["no"] and not m["fl"] and "示意圖" in m["at"] and not lay, (gate, blk, m, lay))
                elif not blk or gate[0] != f"設定第 {h} 洞": errs.append((h, "沒有卡住", gate, blk))
                y0 = {3: 155, 4: 370, 5: 505}[par] if h % 2 else ""; dg = ("L", "", "R")[h % 3] if h % 2 else ""; await g.click(".mi-setb"); await g.wait_for_timeout(150); await setup(g, par, dg, y0)
                q = await g.evaluate("()=>{const f=document.querySelector('.cad-map .cad-noflag'),t=document.querySelector('.hm');return {x:f?+f.getAttribute('cx'):0,hm:t?t.innerText.replace(/\\s+/g,' '):'',tl:(document.querySelector('.hud.tl:not([hidden])')||{}).innerText||''}}"); okx = q["x"] < 330 if dg == "L" else q["x"] > 400 if dg == "R" else abs(q["x"] - 365) < 3
                if not (okx and f"Par {par}" in q["hm"] and (not y0 or f"{y0} 碼" in q["hm"]) and not q["tl"] and await g.locator(".cad-add").is_visible()): errs.append((h, "設定完", dg, q))
                if h <= 5: await SHT(g, f"{name[:4]}_{h}p")
                P, used, on = await hole(c, g, o2, br, par, rnd, k); m = await g.evaluate(MAP)
                if h <= 3: await SHT(g, f"{name[:4]}_{h}b")
                pu, pen = rnd.choice((1, 2, 2, 3)), 1 if h % 7 == 0 else 0; await score(g, par, on + pen, pu, 5, pen); tot += on + pen + pu; pt += pu; pars.append(par); z = await g.evaluate(ST, [name, h]); m = await g.evaluate(MAP); lay = await g.evaluate(LAY)
                if h <= 6: await SHT(g, f"{name[:4]}_{h}c")
                S = z["s"]; got = [(q["f"][0], q["f"][1]) for q in S if q.get("f")]; want = used[:on]; pp = z.get("pp")
                if len(S) != len(want) or any(dist(a, q) > 2 for a, q in zip(got, want)) or z["on"] != on + pen or z["putts"] != pu or z.get("par") != par or bool(pp) != (k == "all") or lay: errs.append((h, k, len(S), len(want), on, pp, z.get("par"), lay))
                if m["fl"] != (k == "all"): errs.append((h, k, "旗子", m))
                mis = on - len(want)
                if (f"少按 {mis} 桿" in m["br"]) != (mis > 0 and bool(want)) and not (k == "none"): errs.append((h, k, "少按", m["br"]))
                ds = [round(dist(want[i], want[i + 1])) for i in range(len(want) - 1)]; miss = [d for d in ds if d >= 15 and not any(str(d + e) in m["br"] for e in (-2, -1, 0, 1, 2))]
                if miss and k in ("all", "nogreen"): errs.append((h, k, "碼數", ds, m["br"]))
                o2 = off(P[-1], rnd.uniform(-60, 60), rnd.uniform(-60, 60))
                if h < N: await g.click(".cad-nb.nx"); await g.wait_for_timeout(450)
            check(f"③④⑤⑥ {name}：{N} 洞每一洞的點、碼數、旗子、少按幾桿都對", not errs, errs); check(f"{name}：沒有程式錯誤", not g.er, g.er)
            mc = await g.evaluate("()=>Object.values(JSON.parse(localStorage['mi-mycourses']))[0]"); check(f"{name}：名字、Par 記下來了", mc["s"] == name and [mc["p"].get(str(i + 1)) for i in range(N)] == pars and mc["y"].get("1") == 370 and all(mc.get("d", {}).get(str(i)) == ("L", None, "R")[i % 3] for i in range(1, N + 1, 2)), mc)
            if name[:2] == "St":
                await g.evaluate("()=>localStorage.removeItem('mi-live')"); await g.goto(B + "index.html"); await g.wait_for_timeout(1800); await SHT(g, "成績"); t = await g.inner_text("body"); check("⑦ 成績頁：有這一場、總桿和推桿都對", name in t and (N < 18 or (str(tot) in t and str(pt) in t)), (tot, pt, t[:500]))
                await g.locator("text=" + name).first.click(); await g.wait_for_timeout(1200); await SHT(g, "成績_明細"); t = await g.inner_text("body"); check("⑦ 明細打得開、沒有 undefined", "undefined" not in t and "NaN" not in t and "null" not in t and not g.er, t[:600])
                w = await g.evaluate("n=>{const r=Object.values(JSON.parse(localStorage['mi-caddie-rounds'])).find(z=>JSON.stringify(z).includes(n));return Object.keys(r.holes||{}).length}", name); check(f"⑦ 存了 {N} 洞", w == N, w)
                for pg in ("data.html", "courses.html"): await g.goto(B + pg); await g.wait_for_timeout(1500); await SHT(g, pg[:-5])
                check("⑦ 統計、收集頁：不出錯", not g.er, g.er)
                bk = await g.evaluate("()=>MIBK.text()"); await c.close()
                # ⑧ 隔天再來（換一台手機：備份匯入）
                c, g = await new(b, off(org, 200, 100), 86400000); await g.goto(B + "about.html#backup"); await g.wait_for_timeout(600); open(OUT + "world_bk.json", "w").write(bk)
                async with g.expect_file_chooser() as fc: await g.locator(".bk-box .bk-b:not(.go)").first.click()
                await (await fc.value).set_files(OUT + "world_bk.json"); await g.wait_for_timeout(600); await g.click(".ask-ok"); await g.wait_for_timeout(2500)
                check("⑩ 備份到別的手機：球場和成績都在", await g.evaluate("n=>localStorage['mi-mycourses']?.includes(n)&&(localStorage['mi-caddie-rounds']||localStorage['mi-caddie-days']||'').includes(n)", name), await g.evaluate("()=>Object.keys(localStorage)"))
                await live(g); await SHT(g, "隔天"); t = await g.inner_text("body"); check("⑧ 隔天再來按「上場」：直接就是那一座", name in t and await g.locator(".cad-add").is_visible(), t[:200])
                t = await g.inner_text("body"); check("⑧ Par 記得", f"Par {pars[0]}" in t, t[:200]); check("⑧ 隔天是新的一場", not await g.evaluate("()=>Object.values(JSON.parse(localStorage['mi-caddie-shots']||'{\"holes\":{}}').holes).some(z=>z.s&&z.s.length)"))
                # 從成績打開昨天那一場：點、旗子、少按幾桿和當天一樣；沒有存方向的（從成績那一份放回來）也一樣
                for anc in (True, False) if N >= 6 else ():
                    if not anc: await g.evaluate("()=>{['mi-caddie-anchor','mi-caddie-days','mi-caddie-post'].forEach(k=>localStorage.removeItem(k))}")
                    day = await g.evaluate("()=>Object.keys(JSON.parse(localStorage['mi-caddie-rounds']))[0]"); await g.goto(B + "index.html"); await g.wait_for_timeout(1000); await g.goto(B + "caddie.html#open=" + day); await g.wait_for_timeout(2000); rs = []
                    for h in range(1, 7):
                        m = await g.evaluate(MAP); rs.append((m["fl"], m["no"], m["tr"], m["br"].replace("\n", " "), m["seg"])); await SHT(g, f"昨天{'' if anc else '_無方向'}_{h}"); await g.click(".cad-nb.nx"); await g.wait_for_timeout(450)
                    check(f"⑦ 從成績打開昨天那一場{'' if anc else '（只剩成績那一份）'}：第 1、6 洞果嶺按過是紅旗、其他問號，碼數都在", [x[0] for x in rs] == [True, False, False, False, False, True] and all(x[2] for x in rs) and len(rs[0][4]) >= 2 and "少按" in rs[3][3] and not g.er, (rs, g.er))
                # ⑨ 改名、拿掉
                r = await g.evaluate("n=>{const t=MYC.rename(n,'老球場');return [t,Object.keys(localStorage).filter(k=>k!=='mi-caddie-log'&&localStorage[k].includes(n)).join(),(localStorage['mi-caddie-rounds']||'').includes('老球場')]}", name); check("⑨ 改名：每一份紀錄都換了", r == ["老球場", "", True], r)
                await g.goto(B + "index.html"); await g.wait_for_timeout(1500); t = await g.inner_text("body"); check("⑨ 改名後成績頁寫新名字、桿數不變", "老球場" in t and (N < 18 or str(tot) in t), t[:300]); await g.evaluate("()=>{MYC.hide('老球場');localStorage.removeItem('mi-live')}"); await g.goto(B + "index.html"); await g.wait_for_timeout(1500); check("⑨ 從名單拿掉：成績還在", "老球場" in await g.inner_text("body")); mc = await g.evaluate("()=>localStorage['mi-mycourses']"); c2, g2 = await new(b, org); await g2.evaluate("v=>{localStorage['mi-mycourses']=v}", mc); await live(g2); t = await g2.inner_text(".cad-sheet"); check("⑨ 拿掉後「上場」不再認成那一座", "老球場" not in t and "新增這座球場" in t, t); await c2.close(); check("⑧⑨ 沒有程式錯誤", not g.er, g.er)
            await c.close()
        # 名字空著、9 洞、沒開定位
        c, g = await new(b, (35.3, 138.9)); await live(g); await create(g, "", 9); k = await g.evaluate("()=>Object.values(JSON.parse(localStorage['mi-mycourses']))[0]"); check("① 名字空著：先叫「新球場 幾月幾日」、9 洞", k["s"].startswith("新球場 ") and k["n"] == 9, k)
        for h in range(1, 10):
            await setup(g, 3 if h % 3 == 0 else 4); await score(g, 0, 3, 2)
            if h < 9: await g.click(".cad-nb.nx"); await g.wait_for_timeout(300)
        await SHT(g, "9洞"); await g.evaluate("()=>localStorage.removeItem('mi-live')"); await g.goto(B + "index.html"); await g.wait_for_timeout(1500); t = await g.inner_text("body"); check("⑥⑦ 9 洞、一下都沒按：只記成績也進成績頁", "新球場" in t and "45" in t, t[:300]); check("⑥ 沒有程式錯誤", not g.er, g.er); await c.close()
        # 定位突然跳到 60 公里外、又跳回來：不卡住，跳走的那一下照記
        c, g = await new(b, (52.0, 5.0)); await live(g); await create(g, "跳點"); await setup(g, 4); o = (52.0, 5.0)
        for q in (o, off(o, 200, 0), off(o, 60000, 30000), off(o, 330, 10)): await at(c, q); await g.wait_for_timeout(1250); await g.click(".cad-add"); await g.wait_for_timeout(420)
        m = await g.evaluate(MAP); await SHT(g, "跳點"); await score(g, 4, 4, 2); z = await g.evaluate(ST, ["跳點", 1]); check("③ 定位突然跳到很遠：畫面不卡住，四下都在，圖還是這一洞", len(z["s"]) == 4 and m["tr"] and not g.er, (len(z["s"]), m, g.er)); await c.close()
        # 出發前在家設：規劃 → 新增球場 → 一洞一洞設好；到場不再問
        c, g = await new(b, (25.03, 121.56)); await g.goto(B + "caddie.html"); await g.wait_for_timeout(1500); await g.click(".ch-view"); await g.wait_for_timeout(900); await SHT(g, "規劃_選球場"); await g.fill(".cpk-q", "巴黎"); await g.wait_for_timeout(500); await g.locator("button", has_text="自己新增這一座").click(); await g.wait_for_timeout(300); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(1000); await g.locator(".cad-sheet button", has_text="確認").click(); await g.wait_for_timeout(1000); await SHT(g, "規劃_設定")
        for h in range(1, 4): t = await g.inner_text(".cad-sheet"); check(f"② 在家規劃：第 {h} 洞也自己跳出來", f"設定第 {h} 洞" in t, t[:60]); await setup(g, 4, "R", 388 + h); await SHT(g, f"規劃_{h}"); await g.click(".cad-nb.nx"); await g.wait_for_timeout(600)
        await g.click(".cad-sheet .finbar .cxl"); await g.wait_for_timeout(800); await g.click(".bksq"); await g.wait_for_timeout(600); await at(c, (48.8, 2.1)); await g.wait_for_timeout(600); await g.click(".ch-live"); await g.wait_for_timeout(1300); await SHT(g, "規劃_到場"); t = await g.inner_text(".cad-sheet"); check("② 到場按「上場」：事先設好的排在最前面", "巴黎" in t.split("\n")[1] and "事先設好的" in t, t); await g.locator(".cad-sheet button", has_text="巴黎").first.click(); await g.wait_for_timeout(1000)
        t = await g.inner_text("body"); check("② 到場：事前設好的洞直接打，不再問", "389 碼" in t and "Par 4" in t and await g.locator(".cad-add").is_visible(), t[:200]); await g.click(".cad-add"); await g.wait_for_timeout(400); check("⑧ 第一次到場按「＋」，球場的位置換成這裡", abs((await g.evaluate("()=>MYC.get('巴黎')"))["ll"][0] - 48.8) < .01, await g.evaluate("()=>MYC.get('巴黎')"))
        await g.click(".cad-finb"); await g.wait_for_timeout(200); t = await g.inner_text(".cad-sheet"); check("② 記成績不再問 Par 和碼數", "先點 Par" not in t and "碼數" not in t and "第 1 洞　Par 4" in t, t[:200]); await g.click(".cad-sheet .finbar .cxl"); await g.click(".mi-hb"); await g.wait_for_timeout(200); await setup(g, 5, "L", 512); await g.click(".cad-finb"); await g.wait_for_timeout(200); t = await g.inner_text(".cad-sheet"); check("② 點錯了：圖上的「✎ 球洞」改，記成績跟著換", "Par 5" in t, t[:200])
        for f, v in (("on", 4), ("putts", 2), ("steps", 5)): await g.click(f'.cad-sheet .nums[data-f="{f}"] button[data-v="{v}"]')
        await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(500); z = await g.evaluate(ST, ["巴黎", 1]); t = await g.inner_text("body"); check("② 改過的 Par、碼數都寫對", z["par"] == 5 and "512 碼" in t and "Bogey" in t, (z, t[:200])); await SHT(g, "修改"); await g.click(".mi-hb"); await g.wait_for_timeout(200); on = await g.evaluate("()=>[...document.querySelectorAll('.mi-seg .on')].map(b=>b.dataset.v).concat(document.querySelector('.mi-ydr .mi-yd').value)"); check("② 打開時原來的值都先選好", on == ["5", "L", "512"], on); await g.click(".cad-sheet .cxl"); await g.click(".cad-hole .hm"); await g.wait_for_timeout(200); check("② 點上面的 Par、碼數也打開設定；點「第 1 洞」是選洞", "設定第 1 洞" in await g.inner_text(".cad-sheet")); await setup(g, 4, "", ""); t = await g.inner_text("body"); z = await g.evaluate(ST, ["巴黎", 1]); check("② 記過成績之後改 Par：成績跟著換（6 桿 +1 變 +2）、碼數清掉", z["par"] == 4 and "+2" in t and "512 碼" not in t, (z["par"], t[:200])); check("② 沒有程式錯誤", not g.er, g.er); await c.close()
        # 沒有開放定位：找其他球場 → 自己新增
        c, g = await new(b, None); await g.goto(B + "caddie.html"); await g.wait_for_timeout(1800); k = g.locator(".ask-card button").last
        if await k.count(): await SHT(g, "沒定位_問"); await k.click(); await g.wait_for_timeout(800)
        await g.click(".ch-live"); await g.wait_for_timeout(1500); await SHT(g, "沒定位"); await g.locator(".cad-sheet button", has_text="新增").last.click(); await g.wait_for_timeout(300); await g.fill(".mi-in", "沒開定位"); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(900)
        k = g.locator(".ask-card button").last
        if await k.count() and await k.is_visible(): await k.click(); await g.wait_for_timeout(800)
        if not await g.locator(".mi-seg").count(): await g.click(".mi-setb"); await g.wait_for_timeout(200)
        await setup(g, 4, "L", 400); await g.click(".cad-add"); await g.wait_for_timeout(600); await SHT(g, "沒定位_按"); k = g.locator(".ask-card button").last
        if await k.count() and await k.is_visible(): await k.click(); await g.wait_for_timeout(800)
        await score(g, 0, 4, 2); z = await g.evaluate(ST, ["沒開定位", 1]); await SHT(g, "沒定位_記好"); check("⑥ 沒有開放定位：一樣能新增、按「＋」、記成績，不出錯", z["on"] == 4 and z["putts"] == 2 and not g.er, (z, g.er)); await c.close()
        # 台灣名單上沒有的球場
        c, g = await new(b, (24.05, 120.60)); await live(g); await g.locator(".cad-sheet button", has_text="新增球場").click(); await g.fill(".mi-in", "新開的"); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(700); check("⑪ 台灣名單上沒有的也能新增", "新開的" in await g.inner_text("body") and "設定第 1 洞" in await g.inner_text(".cad-sheet")); await c.close()
        # ⑪ 台灣
        c, g = await new(b, (24.8838, 121.1552)); await live(g); t = await g.inner_text("body"); check("⑪ 在台灣的球場：直接就是那一座，不出現新增", "揚昇" in t and "新增" not in t, t); await c.close()
        # ⑫ 飛航模式
        org = (56.3467, -2.8120); c, g = await new(b, org, 0, True); await g.goto(B + "index.html"); await g.wait_for_function("window.__miOff"); await live(g); await create(g, "離線"); await setup(g, 4, "L", 400); await g.click(".cad-add"); await g.wait_for_timeout(500); await c.set_offline(True); await at(c, off(org, 190, 0)); await g.wait_for_timeout(1500); await g.click(".cad-add"); await g.wait_for_timeout(500); await g.close()
        g = await c.new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)[:200])); await g.goto(B + "index.html"); await g.wait_for_timeout(3000); z = await g.evaluate(ST, ["離線", 1]); check("⑫ 飛航模式關掉重開：直接回到那一洞，兩個點都在", "caddie.html" in g.url and len(z["s"]) == 2 and await g.locator(".cad-add").is_visible() and not er, (g.url, z, er))
        await score(g, 4, 3, 2); z = await g.evaluate(ST, ["離線", 1]); check("⑫ 沒有網路照樣記成績", z["on"] == 3 and z["putts"] == 2, z); check("⑫ 沒有網路時，檢查新版會知道沒有網路（不會拿到舊的）", await g.evaluate("()=>fetch(location.pathname+'?r=1',{cache:'no-store'}).then(()=>false,()=>true)")); await c.close(); await b.close()
    print(f"\n通過 {n_ok}，失敗 {len(bad)}", bad); sys.exit(1 if bad else 0)
asyncio.run(main())
