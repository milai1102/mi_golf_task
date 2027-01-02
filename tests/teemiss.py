# 開球忘了按（上場的第一下「＋」按在球道中間）：馬上在發球台補一桿估的，按的那一下是第 2 桿；不該補的一次都不補（使用者 2027-01-01）
# 判斷本身用真的打球位置考，在 tests/teemiss_node.js；這一支走真的網頁、模擬定位
# 用法：CAD_BASE=http://127.0.0.1:埠 teemiss.py [light|dark] [寬度]；截圖 $MI_OUT（預設 /tmp/golf_tests/）teemiss_*.png
import asyncio, json, math, os, sys
W = next((int(x) for x in sys.argv[1:] if x.isdigit()), 393); TH = next((x for x in sys.argv[1:] if x in ("light", "dark")), "light"); sys.argv = sys.argv[:1]
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import quickcam as Q, cadlib  # noqa
B = Q.B; OUT = os.environ.get("MI_OUT", "/tmp/golf_tests/"); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
# 定位換成自己控制的：__fix(緯度, 經度, 誤差) 送一次；__hold＝另外要的那一次先不回，__rel() 才回
GEO = """(()=>{const S=window.__g={w:[],c:null,hold:false,p:[]},mk=c=>({coords:{latitude:c[0],longitude:c[1],accuracy:c[2],altitude:null,heading:null,speed:null},timestamp:Date.now()}),G={watchPosition:f=>{S.w.push(f);if(S.c)setTimeout(()=>f(mk(S.c)),30);return S.w.length},clearWatch:i=>{S.w[i-1]=null},getCurrentPosition:f=>{if(S.hold||!S.c){S.p.push(f);return}setTimeout(()=>f(mk(S.c)),40)}};
Object.defineProperty(navigator,'geolocation',{value:G,configurable:true});try{S.c=JSON.parse(sessionStorage.__c||'null')}catch(e){}window.__fix=(a,b,c)=>{S.c=[a,b,c];sessionStorage.__c=JSON.stringify(S.c);S.w.forEach(f=>f&&f(mk(S.c)))};window.__rel=()=>{S.hold=false;const p=S.p;S.p=[];p.forEach(f=>f(mk(S.c)))}})()"""
ST = """k=>{const r=((JSON.parse(localStorage['mi-caddie-shots']||'{}').holes||{})[k])||{s:[]};const br=document.querySelector('.cad-map .hud.br'),hd=document.querySelector('.cad-sheet:not([hidden]) .hd b');return{s:r.s.map(z=>({p:z.p,c:z.c,l:z.l,est:z.est||0,at:z.at||0,f:z.f,t:z.t})),on:r.on,putts:r.putts,br:br?br.innerText.replace(/\\s+/g,' '):'',hd:hd?hd.textContent:'',ci:[...document.querySelectorAll('.cad-map>svg circle[data-i]')].length,msg:(document.querySelector('.cad-msg')||{}).textContent||''}}"""


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def new(sh="揚昇", j=0, h=1, at=0.0, acc=5, off=None, view=True):
            o, X = Q.state(sh, j, h); o["__cad_just"] = "900"; c = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme=TH, timezone_id="Asia/Taipei"); await c.route("**/wmts*/**", lambda r: r.abort()); await c.add_init_script(GEO)
            g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("([o,t])=>{localStorage.clear();for(const k in o)localStorage[k]=o[k];localStorage['mi-gps-ok']='1';localStorage['mi-theme-cad']=t}", [o, TH])
            q = off or (Q.ll(X, Q.along(X, at)) if X.get("ll") and not X.get("sch") else (24.9, 121.1)); await g.evaluate("([a,b,c])=>__fix(a,b,c)", [*q, acc]); await g.goto(B + "caddie.html"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2200); return c, g, X, f"{sh}|{j}|{h}", q
        async def fix(g, q, acc=5, ms=700): await g.evaluate("([a,b,c])=>__fix(a,b,c)", [*q, acc]); await g.wait_for_timeout(ms)
        async def plus(g, yes=True):
            await fix(g, [*(await g.evaluate("()=>__g.c"))[:2]], (await g.evaluate("()=>__g.c"))[2], 200); await g.locator(".cad-add").click(); await g.wait_for_timeout(250)   # 「＋」按一下就記好；yes=False＝馬上按「復原」
            if yes is False: await cadlib.del3(g); await g.wait_for_timeout(450)
            else: await g.wait_for_timeout(950)
        async def score(g, on, pu=2):
            await g.locator(".cad-finb").click(); await g.wait_for_timeout(300); N = g.locator(".cad-sheet .nums:not([data-f=pen])"); await N.nth(0).get_by_text(str(on), exact=True).click(); await N.nth(1).get_by_text(str(pu), exact=True).click(); await N.nth(2).get_by_text("5", exact=True).first.click(); await g.locator(".cad-sheet .ok").last.click(); await g.wait_for_timeout(700)
        yd = lambda X, a, q: math.dist(a, q) * X["k"]; shot = lambda g, n: g.screenshot(path=f"{OUT}teemiss_{n}_{TH}_{W}.png")
        # 1 第一下按在第二桿
        c, g, X, k, q = await new(at=.5); await plus(g, None); z = await g.evaluate(ST, k); await shot(g, "1_panel")
        check("第一下按在第二桿：發球台補一桿估的，按的是第 2 桿", len(z["s"]) == 2 and z["s"][0]["est"] and z["s"][0]["at"] and yd(X, z["s"][0]["p"], X["tee"]) < 1.5 and not z["s"][0]["c"] and not z["s"][1]["est"], z)
        check("按的那一桿：GPS 原值沒動、位置就是人站的地方、球位不是發球台、球桿不是一號木", math.dist(z["s"][1]["f"][:2], q) < 2e-6 and yd(X, z["s"][1]["p"], Q.along(X, .5)) < 2 and z["s"][1]["l"] in ("F", "R", "B") and z["s"][1]["c"] != "一號木桿", z["s"][1:])
        z = await g.evaluate(ST, k); await shot(g, "1_map"); n1 = z["br"]; check("圖上兩顆、建議框從第 1 桿排起、沒有跳問句", z["ci"] == 2 and "①" in n1 and "②" in n1 and "？" not in z["msg"], z)
        q3 = Q.ll(X, Q.along(X, .88)); await fix(g, q3); await plus(g); z = await g.evaluate(ST, k); check("下一桿接著是第 3 桿、沒有再補", len(z["s"]) == 3 and sum(s["est"] for s in z["s"]) == 1, z["s"]); s0 = z["s"]
        await score(g, 3); z = await g.evaluate(ST, k); check("成績 3 ON：桿數已經對，不再加、不再動", [(s["p"], s["t"]) for s in z["s"]] == [(s["p"], s["t"]) for s in s0] and z["on"] == 3, z); await shot(g, "1_score"); await c.close()
        # 成績說只有真的按的那幾桿：自動補的先拿掉
        c, g, X, k, q = await new(at=.5); await plus(g); await fix(g, Q.ll(X, Q.along(X, .88))); await plus(g); s0 = (await g.evaluate(ST, k))["s"]; await score(g, 2); z = await g.evaluate(ST, k); check("成績 2 ON（開球其實有按）：補的開球拿掉，真的兩桿一動都沒動", [(s["p"], s["f"]) for s in z["s"]] == [(s["p"], s["f"]) for s in s0[1:]], z["s"]); await c.close()
        # 2 在發球台、打壞的開球、3 別洞的發球台、4 定位差
        for nm, kw in (("在發球台", dict(at=0)), ("開球只走 15%（打壞）", dict(at=.15)), ("定位誤差 60 公尺", dict(at=.5, acc=60)), ("三桿洞的發球台", dict(h=next(x["h"] for x in Q.DATA[Q.CI("揚昇")]["layouts"][0]["holes"] if x["par"] == 3)))):
            c, g, X, k, q = await new(**kw); await plus(g); z = await g.evaluate(ST, k); check(nm + "：不補", len(z["s"]) == 1 and not z["s"][0]["est"], z["s"]); await c.close()
        bad = []
        for h2 in (2, 5, 9, 18):
            Y = next(x for x in Q.DATA[Q.CI("揚昇")]["layouts"][0]["holes"] if x["h"] == h2); c, g, X, k, q = await new(h=1, off=Q.ll(Y, Y["tee"])); await plus(g); z = await g.evaluate(ST, k); bad += [h2] if len(z["s"]) != 1 or z["s"][0]["est"] else []; await c.close()
        check("畫面停在第 1 洞、人在第 2、5、9、18 洞的發球台：不補", not bad, bad)
        # 5 刪掉之後不再補；取消的不算刪
        c, g, X, k, q = await new(at=.5); await plus(g, False); z = await g.evaluate(ST, k); check("按了又刪掉：兩顆都不見", not z["s"], z["s"]); await plus(g); z = await g.evaluate(ST, k); check("再按：照樣補", len(z["s"]) == 2, z["s"])
        async def dele(i):
            await g.locator('.cad-map .hud.br .r.done').nth(i).click(); await g.wait_for_timeout(500)
            if await g.locator(".cad-sheet .pk4").count(): await g.click(".cad-sheet .pk4 .ot"); await g.wait_for_timeout(700)
            await g.locator(".cad-sheet .delx").click(); await g.wait_for_timeout(300); await g.locator(".ask-card button", has_text="刪除").first.click(); await g.wait_for_timeout(500)
        await g.wait_for_timeout(2600); await dele(0); z = await g.evaluate(ST, k); check("刪掉補的開球：只剩自己按的", len(z["s"]) == 1 and not z["s"][0]["est"], z["s"]); await dele(0); z = await g.evaluate(ST, k); check("自己的也刪掉：空的", not z["s"], z["s"]); await g.wait_for_timeout(700); await plus(g); z = await g.evaluate(ST, k); check("同一洞再按：不再補", len(z["s"]) == 1 and not z["s"][0]["est"], z["s"])
        await g.goto(B + "caddie.html"); await g.wait_for_timeout(2200); z = await g.evaluate(ST, k); check("重新打開還是一桿", len(z["s"]) == 1, z["s"]); await c.close()
        # 6 定位晚到：按的時候手上只有 9 秒前的舊定位，面板還開著
        c, g, X, k, q = await new(at=0); await g.evaluate("()=>{__g.hold=true;__g.w=[]}"); await g.wait_for_timeout(8600); await g.locator(".cad-add").click(); await g.wait_for_timeout(500); z = await g.evaluate(ST, k); q2 = Q.ll(X, Q.along(X, .5)); await g.evaluate("([a,b])=>{__g.c=[a,b,5];__rel()}", list(q2)); await g.wait_for_timeout(900); y = await g.evaluate(ST, k)
        check("定位晚到：等到了才補，按的那一下變成第 2 桿、不會寫成一號木", len(z["s"]) == 1 and len(y["s"]) == 2 and y["s"][0]["at"] and yd(X, y["s"][1]["p"], Q.along(X, .5)) < 2 and y["s"][1]["c"] != "一號木桿" and y["s"][1]["l"] != "T", (z["hd"], z["s"], y["hd"], y["s"])); await shot(g, "6_late"); await g.wait_for_timeout(400); z = await g.evaluate(ST, k); check("之後兩桿都在", len(z["s"]) == 2 and z["s"][1]["l"] != "T", z["s"]); await c.close()
        # 7 拖補的開球：變成自己的，成績不會拿掉它
        c, g, X, k, q = await new(at=.5); await plus(g); await g.wait_for_timeout(2600); m = await g.evaluate("()=>{const m=document.querySelector('.cad-map').getBoundingClientRect();return [m.left+m.width*.3,m.top+m.height*.5]}"); await g.mouse.dblclick(*m); await g.wait_for_timeout(900); r = await g.evaluate("()=>{const r=document.querySelector(`.cad-map>svg circle[data-i='0']`).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}"); await g.mouse.move(*r); await g.mouse.down(); await g.wait_for_timeout(420)
        for i in range(1, 9): await g.mouse.move(r[0] + 3 * i, r[1] - 2 * i); await g.wait_for_timeout(25)
        await g.mouse.up(); await g.wait_for_timeout(500); await g.locator(".cad-dragq").click(); await g.wait_for_timeout(500); z = await g.evaluate(ST, k); check("拖過的開球不再是估的，按的那一桿沒動", len(z["s"]) == 2 and not z["s"][0]["est"] and yd(X, z["s"][0]["p"], X["tee"]) > 3 and math.dist(z["s"][1]["f"][:2], q) < 2e-6, z["s"]); await c.close()
        # 8 在家試、示意洞
        c, g, X, k, q = await new(at=.5, off=(25.3, 121.9)); await plus(g); z = await g.evaluate(ST, k); check("離球場很遠（在家試）：照舊，只有一桿估在發球台、不是自動補的", len(z["s"]) == 1 and not z["s"][0]["at"], z["s"]); await c.close()
        if Q.SCH: c, g, X, k, q = await new(*Q.SCH); await plus(g); z = await g.evaluate(ST, k); check("示意洞：不補", len(z["s"]) == 1 and not z["s"][0]["at"], z["s"]); await c.close()
        check("沒有程式錯誤", not er, er); print("全部通過" if all(ok) else f"有 {ok.count(False)} 個 BAD"); await b.close()

asyncio.run(main())
