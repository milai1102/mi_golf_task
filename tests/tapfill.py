# 事後補一洞的兩種走法（使用者 2026-12-28：「第一個就是他輸入最後結果，第二個就是他在圖上一個點一個點先點之後再輸入最後的答案…點到一半的時候就亂掉了」）：① 直接輸入成績 ② 先在圖上一點一點點、再輸入成績。
# 「補登」和「在家按上場」都測。每點一下都檢查：打過的線照順序往旗桿走、接下來的虛線從最後那一桿開始（不是發球台）、建議 N ON 不會多出來
# 用法：CAD_BASE=http://127.0.0.1:埠 tapfill.py [寬度]；截圖 /tmp/golf_tests/tapfill_*.png
import asyncio, json, math, os, re, sys, datetime
W = next((int(x) for x in sys.argv[1:] if x.isdigit()), 393); sys.argv = sys.argv[:1]
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import quickcam as Q  # noqa
B = Q.B; ok = []
def check(n, c, x=""): ok.append((bool(c), n)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
ST = """k=>{const o=JSON.parse(localStorage['mi-caddie-shots']||'{}'),P=JSON.parse(localStorage['mi-caddie-post']||'{}'),r=((o.holes||{})[k])||Object.values(P).map(d=>(d.holes||{})[k]).find(Boolean)||{s:[]};
const sv=document.querySelector('.cad-map>svg'),pt=e=>e.getAttribute('points').trim().split(/\\s+/).map(q=>q.split(',').map(Number)),pl=[...sv.querySelectorAll('polyline.cad-plan')].map(pt),tr=[...sv.querySelectorAll('polyline.cad-trk')].map(pt);
const br=document.querySelector('.cad-map .hud.br');return{s:r.s.map(z=>({p:z.p,est:z.est||0,c:z.c,l:z.l})),on:r.on,putts:r.putts,plan:pl.length?pl[0][0]:null,trk:tr.flat(),t:br?br.textContent.replace(/\\s+/g,' '):'',mis:!!document.querySelector('.cmis')}}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []; zo = []; Y = [(0, h) for h in range(1, 5)]; key = "礁溪|0|5"
        async def new(md):
            o, X = Q.state("礁溪", 0, 5, done=Y)
            if md == "補登":
                d = (datetime.date.today() - datetime.timedelta(days=1)).isoformat(); h = json.loads(o["mi-caddie-shots"])["holes"]; o["mi-caddie-post"] = json.dumps({d: {"day": d, "holes": h}}); del o["mi-caddie-shots"]; del o["mi-caddie-today"]; o["mi-caddie-mode"] = json.dumps({"day": Q.TD, "mode": "post", "d": d, "man": True, "k": "add"})
            c = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, timezone_id="Asia/Taipei", geolocation={"latitude": 25.3, "longitude": 121.0, "accuracy": 8}, permissions=["geolocation"]); g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300]))
            await g.goto(B + "about.html"); await g.evaluate("o=>{localStorage.clear();for(const k in o)localStorage[k]=o[k];localStorage['mi-gps-ok']='1'}", o); await g.goto(B + "caddie.html"); await g.wait_for_timeout(2500); return c, g, X
        async def tap(g, X, q, no=False):
            AT = "([x,y])=>{const t=document.querySelector('.cad-map>svg').getScreenCTM(),m=document.querySelector('.cad-map').getBoundingClientRect(),X=x*t.a+t.e,Y=y*t.d+t.f,e=document.elementFromPoint(X,Y);return [X,Y,Y>m.top+8&&Y<m.bottom-8&&!!e&&!!e.closest('.cad-map>svg')]}"
            u = await g.evaluate(AT, list(q))
            if not u[2]:   # 放大到剩下那一段、點不到前面的：點兩下回到整洞
                m = await g.evaluate("()=>{const m=document.querySelector('.cad-map').getBoundingClientRect();return [m.left+m.width*.3,m.top+m.height*.6]}"); await g.mouse.dblclick(*m); await g.wait_for_timeout(900); u = await g.evaluate(AT, list(q)); zo.append(u[2])
            await g.mouse.click(*u[:2]); await g.wait_for_timeout(600)
            await g.locator(".cad-undo.ok").click(); await g.wait_for_timeout(350); await g.locator(".cad-sheet .finbar .ok" if not no else ".cad-sheet .finbar .cxl").click(); await g.wait_for_timeout(700)
        async def score(g, on, pu):
            await g.locator(".cad-finb").click(); await g.wait_for_timeout(300); N = g.locator(".cad-sheet .nums:not([data-f=pen])"); await N.nth(0).get_by_text(str(on), exact=True).click(); await N.nth(1).get_by_text(str(pu), exact=True).click(); await N.nth(2).get_by_text("5", exact=True).click(); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(700)
        def good(X, z, n):
            Y0 = [math.dist(s["p"], X["pin"]) for s in z["s"]]; last = z["s"][-1]["p"]
            a = len(z["s"]) == n and all(Y0[i] > Y0[i + 1] for i in range(len(Y0) - 1)); f = z["plan"] is None or math.dist(z["plan"], last) * X["k"] < 12; r = [math.dist(q, X["pin"]) for q in z["trk"]]
            m = re.search(r"(\d) ON", z["t"]); return a and f and (z["on"] is not None or all(q >= min(Y0) - 25 / X["k"] for q in r)) and (not m or int(m.group(1)) <= n + 2)
        for md in ("補登", "上場"):
            for nm, order in (("照順序", (.0, .3, .55, .85)), ("跳著點", (.0, .85, .3, .55))):
                c, g, X = await new(md); al = []; z = None
                for i, a in enumerate(order):
                    if i == 0 and nm == "照順序": await g.locator(".cad-add").click(); await g.wait_for_timeout(350); await (g.locator(".cad-sheet .finbar .ok").click() if md == "補登" else asyncio.sleep(0)); await g.wait_for_timeout(500)
                    else: await tap(g, X, Q.along(X, a))
                    z = await g.evaluate(ST, key); al.append(good(X, z, i + 1)); 
                    if not al[-1]: print("   第", i + 1, "點", z)
                check(f"{md}・{nm}點 4 點：每一點之後線都照順序、虛線從最後那一桿接下去", all(al), al); await g.screenshot(path=f"/tmp/golf_tests/tapfill_{'post' if md == '補登' else 'live'}_{1 if nm == '照順序' else 2}.png")
                await score(g, 4, 2); z = await g.evaluate(ST, key); check(f"{md}・{nm}：再輸入 4 ON 2 推，桿數對、沒有補估的", len(z["s"]) == 4 and not any(s["est"] for s in z["s"][1:]) and (z["on"], z["putts"]) == (4, 2) and not z["mis"], z); await g.screenshot(path=f"/tmp/golf_tests/tapfill_{'post' if md == '補登' else 'live'}_{1 if nm == '照順序' else 2}s.png"); await c.close()
            c, g, X = await new(md); await score(g, 4, 2); z = await g.evaluate(ST, key); check(f"{md}・直接輸入 4 ON 2 推：自己補 4 桿、照順序", good(X, z, 4) and (z["on"], z["putts"]) == (4, 2), z); await c.close()
            # 先輸入成績，再去拉圖上補出來的球：放開按「確認」，只有那一顆動、桿數不變
            c, g, X = await new(md); await score(g, 3, 2); z0 = await g.evaluate(ST, key); al = []
            for i, a, sd in ((1, .45, 14), (2, .82, -10)):
                q0 = z0["s"][i]["p"]; q1 = Q.along(X, a); q1 = (q1[0] + sd / X["k"], q1[1]); u = await g.evaluate("a=>{const t=document.querySelector('.cad-map>svg').getScreenCTM();return a.map(([x,y])=>[x*t.a+t.e,y*t.d+t.f])}", [q0, list(q1)])
                await g.mouse.move(*u[0]); await g.mouse.down(); await g.wait_for_timeout(420)
                for k in range(1, 11): await g.mouse.move(u[0][0] + (u[1][0] - u[0][0]) * k / 10, u[0][1] + (u[1][1] - u[0][1]) * k / 10); await g.wait_for_timeout(25)
                await g.mouse.up(); await g.wait_for_timeout(500); ask = await g.evaluate("()=>(document.querySelector('.cad-msg,.cad-dragq')||{}).textContent||''"); bt = g.locator(".cad-dragq button, .cad-msg button").filter(has_text="確認"); await bt.first.click(); await g.wait_for_timeout(700); z = await g.evaluate(ST, key)
                oth = all(math.dist(z["s"][j]["p"], z0["s"][j]["p"]) < 1 for j in range(3) if j != i); al.append(len(z["s"]) == 3 and oth and math.dist(z["s"][i]["p"], q1) * X["k"] < 12 and (z["on"], z["putts"]) == (3, 2) and not z["mis"]);
                if not al[-1]: print("   拉第", i + 1, "顆", ask, q1, z0["s"], z)
                z0 = z
            check(f"{md}・先輸入 3 ON 2 推，再拉第 2、3 顆球：只有那一顆動、成績不變", all(al) and good(X, z0, 3), (al, z0)); await g.screenshot(path=f"/tmp/golf_tests/tapfill_{'post' if md == '補登' else 'live'}_drag.png"); await c.close()
            c, g, X = await new(md); n = []
            for a in (0, .5, .9): await tap(g, X, Q.along(X, a)); z = await g.evaluate(ST, key); n.append(good(X, z, len(n) + 1))
            await g.screenshot(path=f"/tmp/golf_tests/tapfill_{'post' if md == '補登' else 'live'}_tap3.png"); check(f"{md}・開球、中間、果嶺旁各點一個：剛好 3 桿、照順序到旗桿", all(n) and len(z["s"]) == 3, (n, z)); await score(g, 3, 2); z = await g.evaluate(ST, key); check(f"{md}・再輸入 3 ON 2 推：還是那 3 桿", len(z["s"]) == 3 and not z["mis"] and z["on"] == 3, z); await g.screenshot(path=f"/tmp/golf_tests/tapfill_{'post' if md == '補登' else 'live'}_tap3s.png"); await c.close()
            c, g, X = await new(md); await tap(g, X, Q.along(X, 0)); await tap(g, X, Q.along(X, .5)); await score(g, 4, 2); z = await g.evaluate(ST, key); check(f"{md}・只點 2 點就輸入 4 ON：缺的補估的、點過的兩點還在原地", good(X, z, 4) and sum(1 for s in z["s"] if not s["est"]) == 2, z); await c.close()
            c, g, X = await new(md); await tap(g, X, Q.along(X, 0)); await tap(g, X, Q.along(X, .5)); await tap(g, X, Q.along(X, .8), no=True); z = await g.evaluate(ST, key); check(f"{md}・點了又按「取消」：那一點拿掉，虛線回到前一桿", good(X, z, 2), z)
            for _ in range(2): await g.locator(".cad-add").click(); await g.wait_for_timeout(350); await (g.locator(".cad-sheet .finbar .ok").click() if md == "補登" else asyncio.sleep(0)); await g.wait_for_timeout(500)
            z = await g.evaluate(ST, key); check(f"{md}・再用「＋」加兩桿：往前放、標（估）、不疊在一起", len(z["s"]) == 4 and all(math.dist(z["s"][i]["p"], X["pin"]) > math.dist(z["s"][i + 1]["p"], X["pin"]) for i in range(3)) and z["s"][2]["est"] or md == "x", z); await g.screenshot(path=f"/tmp/golf_tests/tapfill_{'post' if md == '補登' else 'live'}_3.png"); await c.close()
        check("放大之後點兩下就回到整洞、點得到前面", all(zo), zo); check("沒有程式錯誤", not er, er); await b.close(); bad = [n for x, n in ok if not x]; print(f"{len(ok)-len(bad)}/{len(ok)}", "全部通過" if not bad else bad)
asyncio.run(main())
