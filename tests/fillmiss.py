# 記完成績，漏的桿自己補在對的地方（caddie/fillmiss.js、genMissing、syncEst）：走真的網頁，漏開球、漏中間、漏最後、把握低的「?」、拖過的、改成績、罰桿、示意洞、補登、球場還沒讀到、算不出來
# 每一種都檢查：真的按的那幾桿一動都不動（位置、GPS、時間）、桿數剛好等於幾 ON、時間照順序
# 用法：CAD_BASE=http://127.0.0.1:埠 fillmiss.py [light|dark] [寬度]；截圖 $MI_OUT（預設 /tmp/golf_tests/）fillmiss_*.png
import asyncio, datetime, json, math, os, sys
W = next((int(x) for x in sys.argv[1:] if x.isdigit()), 393); TH = next((x for x in sys.argv[1:] if x in ("light", "dark")), "light"); sys.argv = sys.argv[:1]
from playwright.async_api import async_playwright
import cadlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import quickcam as Q  # noqa
B = Q.B; OUT = os.environ.get("MI_OUT", "/tmp/golf_tests/"); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
ST = """k=>{const P=JSON.parse(localStorage['mi-caddie-post']||'{}'),r=((JSON.parse(localStorage['mi-caddie-shots']||'{}').holes||{})[k])||Object.values(P).map(d=>(d.holes||{})[k]).find(Boolean)||{s:[]};return{s:r.s.map(z=>({p:z.p,c:z.c,l:z.l,est:z.est||0,lc:z.lc||0,ins:z.ins||0,f:z.f||null,t:z.t})),on:r.on,putts:r.putts,q:document.querySelectorAll('.cad-map>svg .cad-lc').length,n:document.querySelectorAll('.cad-map>svg circle[data-i]').length,mis:/桿數不合/.test(document.body.innerText),msg:(document.querySelector('.cad-msg')||{}).textContent||'',log:JSON.parse(localStorage['mi-caddie-log']||'[]').filter(z=>z.ev==='err').map(z=>z.m)}}"""
real = lambda z: [(s["p"], s["f"], s["c"]) for s in z["s"] if not s["est"]]
def good(z, on, before, pen=0): return len(z["s"]) + pen == on and real(z) == real(before) and [s["t"] for s in z["s"]] == sorted({s["t"] for s in z["s"]}) and not z["mis"]


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def new(sh="揚昇", j=0, h=1, post=False, hold=None):
            o, X = Q.state(sh, j, h)
            if post:
                d = (datetime.date.today() - datetime.timedelta(days=1)).isoformat(); o["mi-caddie-post"] = json.dumps({d: {"day": d, "holes": {}}}); del o["mi-caddie-shots"]; del o["mi-caddie-today"]; o["mi-caddie-mode"] = json.dumps({"day": Q.TD, "mode": "post", "d": d, "man": True, "k": "add"})
            q = Q.ll(X, X["tee"]) if X.get("ll") and not X.get("sch") else (24.9, 121.1)
            c = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme=TH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": q[0], "longitude": q[1], "accuracy": 5}); await c.route("**/wmts*/**", lambda r: r.abort())
            if hold is not None: await c.route("**/course_model/*.txt*", lambda r: hold.append(r))
            g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("([o,t])=>{localStorage.clear();for(const k in o)localStorage[k]=o[k];localStorage['mi-gps-ok']='1';localStorage['mi-theme-cad']=t}", [o, TH]); await g.goto(B + "caddie.html"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2200); return c, g, X, f"{sh}|{j}|{h}"
        async def hit(c, g, X, f, acc=5, club=None, res=None, post=False):
            if not post:
                q = Q.ll(X, Q.along(X, f)) if not isinstance(f, tuple) else f; await c.set_geolocation({"latitude": q[0], "longitude": q[1], "accuracy": acc}); await g.wait_for_timeout(2900)
            await g.locator(".cad-add").click(); await g.wait_for_timeout(450)
            if not post:
                if club or res: await cadlib.edit3(g, club, hz=res)
                return
            if club: await g.locator(f'.cad-sheet .clubs3 button[data-c="{club}"]').click(); await g.wait_for_timeout(120)
            if res: await g.locator(f'.cad-sheet .lies.p2 button[data-l="{res}"]').click(); await g.wait_for_timeout(120)
            await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(350)
        async def score(g, on, pu=2):
            await g.locator(".cad-add" if "改成績" in await g.locator(".cad-add").inner_text() else ".cad-finb").click(); await g.wait_for_timeout(300); N = g.locator(".cad-sheet .nums:not([data-f=pen])")
            for i, v in enumerate((on, pu, 5)):
                e = N.nth(i).get_by_text(str(v), exact=True).first
                if not await e.count(): await N.nth(i).locator(".mo").click()
                if "on" not in (await e.get_attribute("class") or "").split(): await e.click(); await g.wait_for_timeout(80)
            await g.locator(".cad-sheet .ok").last.click(); await g.wait_for_timeout(800)
        get = lambda g, k: g.evaluate(ST, k); shot = lambda g, n: g.screenshot(path=f"{OUT}fillmiss_{n}_{TH}_{W}.png"); yd = lambda X, a, f: math.dist(a, Q.along(X, f)) * X["k"]
        frac = lambda X, a: sum((a[i] - X["tee"][i]) * (X["pin"][i] - X["tee"][i]) for i in (0, 1)) / math.dist(X["tee"], X["pin"]) ** 2
        # 1 第一下按在第二桿、今天這一洞刪過自動補的開球（不會當場補），記成績才補
        c, g, X, k = await new(); await g.evaluate("([d,k])=>{localStorage['mi-caddie-notee']=JSON.stringify({d,k:[k]})}", [Q.TD, k]); await hit(c, g, X, .5, 5, "H"); await hit(c, g, X, .88, 5, "A"); z0 = await get(g, k); check("記成績之前什麼都沒補", len(z0["s"]) == 2 and not any(s["est"] for s in z0["s"]), z0); await score(g, 3); z = await get(g, k)
        check("漏開球：補在發球台、是第 1 桿、沒有「?」", good(z, 3, z0) and z["s"][0]["est"] and yd(X, z["s"][0]["p"], 0) < 1.5 and z["s"][0]["l"] == "T" and z["s"][0]["c"] == "一號木桿" and z["q"] == 0, z); await shot(g, "1_開球"); await c.close()
        # 2 中間、3 最後、4 開球＋中間
        c, g, X, k = await new(); await hit(c, g, X, 0, 5, "1W"); await hit(c, g, X, .88, 5, "A"); z0 = await get(g, k); await score(g, 3); z = await get(g, k); f = frac(X, z["s"][1]["p"]); check("漏中間：補在兩桿中間、沒有「?」", good(z, 3, z0) and z["s"][1]["est"] and .35 < f < .7 and z["q"] == 0, (f, z)); await shot(g, "2_中間"); await c.close()
        c, g, X, k = await new(); await hit(c, g, X, 0, 5, "1W"); await hit(c, g, X, .5, 5, "H"); z0 = await get(g, k); await score(g, 3); z = await get(g, k); f = frac(X, z["s"][2]["p"]); check("漏最後一桿：補在果嶺前，不是球道中間", good(z, 3, z0) and z["s"][2]["est"] and .68 < f < 1, (f, z)); await shot(g, "3_最後"); await c.close()
        # 5 沒把握的：圈旁有「?」，拖過就不見，別的不動；再改成績
        c, g, X, k = await new(h=Q.P5); await hit(c, g, X, 0, 5, "1W"); await hit(c, g, X, .36, 5, "H"); await hit(c, g, X, .63, 5, "H"); await hit(c, g, X, .88, 5, "A"); await hit(c, g, X, .955, 5, "54°"); z0 = await get(g, k); await score(g, 6); z = await get(g, k); check("果嶺邊切來切去漏一下：補了，標「?」", good(z, 6, z0) and sum(s["lc"] for s in z["s"]) == 1 and z["q"] == 1, z); await shot(g, "4_沒把握")
        await g.goto(B + "caddie.html"); await g.wait_for_timeout(2400); y = await get(g, k); check("重新打開：「?」還在、位置一樣", y["s"] == z["s"] and y["q"] == 1, y)
        i = next(i for i, s in enumerate(z["s"]) if s["lc"]); m = await g.evaluate("()=>{const m=document.querySelector('.cad-map').getBoundingClientRect();return [m.left+m.width*.15,m.top+m.height*.6]}"); r = await g.evaluate("i=>{const r=document.querySelector(`.cad-map>svg circle[data-i='${i}']`).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}", i)
        await g.mouse.move(*r); await g.mouse.down(); await g.wait_for_timeout(420)
        for n in range(1, 9): await g.mouse.move(r[0] + 3 * n, r[1] + 2 * n); await g.wait_for_timeout(25)
        await g.mouse.up(); await g.wait_for_timeout(500); await g.locator(".cad-dragq").click(); await g.wait_for_timeout(600); y = await get(g, k); check("拖過：不再是估的、「?」不見，別的桿沒動、桿數一樣", len(y["s"]) == 6 and not y["s"][i]["est"] and y["q"] == 0 and [s["p"] for n, s in enumerate(y["s"]) if n != i] == [s["p"] for n, s in enumerate(z["s"]) if n != i] and y["s"][i]["p"] != z["s"][i]["p"], y); d1 = y; await shot(g, "5_拖過"); await g.wait_for_timeout(900)
        await score(g, 7); y = await get(g, k); check("改成 7 ON：再補一桿，拖過的和自己按的都沒動", good(y, 7, d1) and sum(s["est"] for s in y["s"]) == 1, y)
        await score(g, 8); y = await get(g, k); check("改成 8 ON：補兩桿", good(y, 8, d1) and sum(s["est"] for s in y["s"]) == 2, y); await score(g, 6); y = await get(g, k); check("改回 6 ON：補的都拿掉，拖過的留著", good(y, 6, d1) and not any(s["est"] for s in y["s"]), y); e0 = y; await score(g, 6, 3); y = await get(g, k); check("只改推桿：桿一動都沒動", y["s"] == e0["s"] and y["putts"] == 3, y); await c.close()
        # 6 罰桿：下水 +1
        c, g, X, k = await new(); await hit(c, g, X, 0, 5, "1W", "W"); await hit(c, g, X, .42, 5, "H"); z0 = await get(g, k); await score(g, 4); z = await get(g, k); check("開球下水、漏一桿，4 ON：只補一桿（罰桿算一桿）", good(z, 4, z0, 1) and z["s"][2]["est"], z); await c.close()
        # 7 示意洞
        if Q.SCH:
            c, g, X, k = await new(*Q.SCH); await hit(c, g, X, (24.9, 121.1), 5, "1W"); await hit(c, g, X, (24.9014, 121.1), 5, "H"); z0 = await get(g, k); await score(g, 4); z = await get(g, k); check("示意洞：照樣補滿、按的沒動", good(z, 4, z0), (z0, z)); await shot(g, "6_示意洞"); await c.close()
        # 8 補登：估的位置是自己按的，不能換掉
        c, g, X, k = await new(post=True); await hit(c, g, X, 0, post=True); await hit(c, g, X, 0, post=True); z0 = await get(g, k); await score(g, 4); z = await get(g, k); P0 = [(s["p"], s["t"]) for s in z0["s"]]; check("補登按兩下再記 4 ON：補兩桿，按的那兩桿沒動", len(z0["s"]) == 2 and len(z["s"]) == 4 and all(q in [(s["p"], s["t"]) for s in z["s"]] for q in P0) and sum(s["ins"] for s in z["s"]) == 2, (z0, z)); await score(g, 3); z = await get(g, k); check("改成 3 ON：留按的兩桿、補一桿", len(z["s"]) == 3 and all(q in [(s["p"], s["t"]) for s in z["s"]] for q in P0), z); await c.close()
        # 9 一桿都沒記，只輸入成績
        c, g, X, k = await new(); await score(g, 4); z = await get(g, k); fr = [frac(X, s["p"]) for s in z["s"]]; check("一桿都沒記、輸入 4 ON：開球在發球台，照順序往旗桿", len(z["s"]) == 4 and abs(fr[0]) < .01 and fr == sorted(fr) and fr[-1] < 1, fr); await shot(g, "7_只有成績"); await c.close()
        # 10 算不出來：用最簡單的，不擋
        c, g, X, k = await new(); await g.evaluate("()=>{FILLMISS.fill=()=>{throw new Error('test')}}"); await hit(c, g, X, 0, 5, "1W"); z0 = await get(g, k); await score(g, 4); await g.evaluate("()=>__cadLogFlush()"); z = await get(g, k); check("算的程式壞掉：照樣補滿、記在除錯紀錄", good(z, 4, z0) and any("fillmiss" in (m or "") for m in z["log"]), z); await c.close()
        # 11 球場還沒讀到就記成績，讀到之後換到真的球洞上
        H = []; c, g, X, k = await new(hold=H); await hit(c, g, X, .5, 5); await hit(c, g, X, .88, 5); await score(g, 3); z0 = await get(g, k); n0 = len(H); await c.unroute("**/course_model/*.txt*")
        for r in H:
            try: await r.continue_()
            except Exception: pass
        await g.wait_for_timeout(6000); z = await get(g, k); fr = [round(frac(X, s["p"]), 2) for s in z["s"]]; check("球場晚讀到：補的開球換到真的發球台", n0 > 0 and len(z0["s"]) == 3 and len(z["s"]) == 3 and [s["f"] for s in z["s"] if not s["est"]] == [s["f"] for s in z0["s"] if not s["est"]] and z["s"][0]["est"] and abs(fr[0]) < .02 and abs(fr[1] - .5) < .02, (n0, z0["s"], fr, z["s"])); await c.close()
        check("沒有程式錯誤", not er, er); print("全部通過" if all(ok) else f"有 {ok.count(False)} 個 BAD"); await b.close()

asyncio.run(main())
