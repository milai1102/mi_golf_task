# 手指拖落點、拖打過的桿（使用者 2026-12-24：「拉一下子就跳掉，好像會卡住」）：真的觸控事件、處理器放慢 4 倍。點一直跟著手指、不頓、拖到比最長那支桿更遠也不卡；
# 第二根手指碰到、系統中斷（pointercancel）、拖到一半定位進來，都不會跳掉；放開一定問。規劃、過去的比賽（修改）、上場三種
# 用法：CAD_BASE=http://127.0.0.1:埠 dragtouch.py [light|dark] [寬度]；截圖在 /tmp/golf_tests/dragtouch_*
import asyncio, os, sys, json, math
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/dragtouch_{TH}{W}_"; ok = []
def check(n, c, x=""): ok.append(bool(c)); print("OK " if c else "BAD", n, "" if c else x, flush=True)
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"; sys.path.insert(0, R0 + "tests"); import cadlib  # noqa
rep = open(R0 + "reports/caddie.html", encoding="utf-8").read(); D = cadlib.fill(json.JSONDecoder().raw_decode(rep[rep.index("const REPORT = ") + 15:])[0]); H1 = next(c for c in next(x for x in D["sections"] if x.get("kind") == "caddie")["data"] if c["short"] == "揚昇")["layouts"][0]["holes"][0]
def ll(H, f):
    lat0, lon0, a, b, c, d, e, g = H["ll"]; x, y = [H["tee"][i] + (H["pin"][i] - H["tee"][i]) * f for i in (0, 1)]; det = a * e - b * d
    return {"latitude": lat0 + (a * (y - g) - d * (x - c)) / det, "longitude": lon0 + ((x - c) * e - b * (y - g)) / det, "accuracy": 5}
WATCH = """()=>{window.__f=[];let l=performance.now();const f=()=>{const n=performance.now(),h=document.querySelector('.cad-dg circle');let r=null;if(h){const b=h.getBoundingClientRect();r=[b.x+b.width/2,b.y+b.height/2]}__f.push([n-l,r]);l=n;requestAnimationFrame(f)};f()}"""
MSG = "()=>document.querySelector('.cad-msg').innerText.replace(/\\s+/g,'')"; SVG = "()=>{const s=document.querySelector('.cad-map>svg');s.__id=s.__id||Math.random();return s.__id}"
CEN = "s=>[...document.querySelectorAll(s)].map(e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def ctx(geo):
            c = await b.new_context(viewport={"width": W, "height": 780}, device_scale_factor=3, has_touch=True, is_mobile=True, color_scheme=TH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation=geo); g = await c.new_page(); g.set_default_timeout(8000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("t=>{localStorage.clear();localStorage.__cad_pluspanel=1;localStorage['mi-theme-cad']=t}", TH); cd = await c.new_cdp_session(g); return c, g, cd
        async def touch(cd, t, pts): await cd.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
        async def drag(g, cd, q, dx, dy, nm="", press=450, mid=None, end="touchEnd", n=40):
            await g.evaluate("()=>{__f.length=0}"); await touch(cd, "touchStart", [q]); await g.wait_for_timeout(press)
            for k in range(1, n + 1):
                pt = (q[0] + dx * k / n, q[1] + dy * k / n); await touch(cd, "touchMove", [pt]); await asyncio.sleep(.012)
                if k == n // 2 and mid: await mid(pt)
            await g.wait_for_timeout(250); f = await g.evaluate("()=>__f"); at = f[-1][1]
            if nm: await g.screenshot(path=O + nm + ".png")
            await touch(cd, end, []); await g.wait_for_timeout(600); ms = sorted(x[0] for x in f if x[1]); return at, (ms[int(len(ms) * .95)] if ms else 999), await g.evaluate(MSG)
        near = lambda a, q, d=3: bool(a) and math.dist(a, q) <= d
        async def undo(g): await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(400)
        async def slow(cd): await cd.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        OFF = "()=>!document.querySelector('.cad-dg,.cad-dgl,.cad-dging')"
        # 規劃
        c, g, cd = await ctx({"latitude": 25.03, "longitude": 121.56}); await g.goto(B + "caddie.html#course=南寶"); await g.wait_for_timeout(3500); await g.evaluate(WATCH); await slow(cd); q = (await g.evaluate(CEN, ".cad-hd"))[0]; await g.screenshot(path=O + "plan0.png")
        check("落點上沒有畫十字箭頭", await g.evaluate("()=>[...document.querySelectorAll('.cad-hds path')].length===0&&[...document.querySelectorAll('.cad-hd')].every(e=>e.getAttribute('fill-opacity')==='0')"))
        for nm, dx, dy in (("往旗桿方向（比最長那支桿還遠）", 25, -90), ("往回", -20, 60), ("往旁邊", 60, 0)):
            a, ms, m = await drag(g, cd, q, dx, dy, "plan_" + str(dy)); check(f"規劃，{nm}：點跟著手指", near(a, (q[0] + dx, q[1] + dy)), (a, q)); check(f"　不頓（95% 的格 {ms:.0f} ms）", ms < 34, ms); check("　放開就問", "第1桿改到這裡" in m, m); check("　線收乾淨", await g.evaluate(OFF)); z = (await g.evaluate(CEN, ".cad-hd"))[0]; await g.screenshot(path=O + "planask.png"); await undo(g); q2 = (await g.evaluate(CEN, ".cad-hd"))[0]; check("　復原回原位", near(q2, q), (q2, q))
        async def two(pt): await touch(cd, "touchStart", [pt, (40, 600)]); await g.wait_for_timeout(80); await touch(cd, "touchMove", [pt, (60, 560)]); await touch(cd, "touchMove", [pt])
        a, ms, m = await drag(g, cd, q, 20, 50, mid=two); check("拖到一半第二根手指碰到：不會跳掉、照樣跟著", near(a, (q[0] + 20, q[1] + 50)) and "第1桿改到這裡" in m, (a, q, m)); await undo(g)
        a, ms, m = await drag(g, cd, q, 20, 50, end="touchCancel"); check("手機系統中斷：停在那裡問，不會跳掉", "第1桿改到這裡" in m and await g.evaluate(OFF), m); await undo(g)
        a, ms, m = await drag(g, cd, q, 10, -80); await g.locator(".cad-msg .cad-planq").click(); await g.wait_for_timeout(700); s = await g.evaluate("()=>JSON.parse(localStorage['mi-caddie-view']).holes"); check("確認才存、存的就是放開的位置", len(s) == 1, s); z = (await g.evaluate(CEN, ".cad-hd"))[0]; await g.screenshot(path=O + "plansaved.png"); check("　重畫之後落點還在路線上、可以再拖", bool(z)); a, ms, m = await drag(g, cd, z, 15, 40); check("　再拖一次：跟著手指、放開就問", near(a, (z[0] + 15, z[1] + 40)) and "改到這裡" in m, (a, z, m)); await undo(g); await c.close()
        # 過去的比賽按了修改
        c, g, cd = await ctx({"latitude": 25.03, "longitude": 121.56}); await g.evaluate("async()=>{localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}"); await g.goto(B + "caddie.html#open=2026-12-18|揚昇"); await g.wait_for_selector(".cad-map>svg circle[data-i]"); await g.wait_for_timeout(1500); await g.evaluate(WATCH); await g.locator(".cad-add").tap(); await g.wait_for_timeout(600)
        if await g.locator(".cad-sheet .finbar .cxl").count(): await g.locator(".cad-sheet .finbar .cxl").tap(); await g.wait_for_timeout(500)
        if await g.locator(".cad-msg .ok").count(): await g.locator(".cad-msg .ok").tap(); await g.wait_for_timeout(500)
        await slow(cd); q = (await g.evaluate(CEN, "circle[data-i]"))[1]; a, ms, m = await drag(g, cd, q, 30, -60, "past"); check("過去的比賽：點跟著手指、不頓、放開就問", near(a, (q[0] + 30, q[1] - 60)) and ms < 34 and "第2桿移到這裡" in m and await g.evaluate(OFF), (a, q, ms, m)); await g.screenshot(path=O + "pastask.png"); await undo(g); q2 = (await g.evaluate(CEN, "circle[data-i]"))[1]; check("　復原回原位", near(q2, q), (q2, q)); await c.close()
        # 上場：記了兩桿，走到前面，拖第 2 桿；拖到一半定位進來
        c, g, cd = await ctx(ll(H1, 0)); await g.goto(B + "caddie.html"); await g.wait_for_timeout(3000); await g.locator(".ch-live").tap(); await g.wait_for_timeout(1800)
        for f in (0, .4): await c.set_geolocation(ll(H1, f)); await g.wait_for_timeout(2500); await g.locator(".cad-add").tap(); await g.wait_for_timeout(500); await g.locator(".cad-sheet .finbar .ok").tap(); await g.wait_for_timeout(700)
        await c.set_geolocation(ll(H1, .7)); await g.wait_for_timeout(2500); await g.evaluate(WATCH); await slow(cd); q = (await g.evaluate(CEN, "circle[data-i]"))[1]; i0 = await g.evaluate(SVG)
        async def gps(pt):
            for f in (.72, .74, .76): await c.set_geolocation(ll(H1, f)); await g.wait_for_timeout(900)
        a, ms, m = await drag(g, cd, q, 30, 30, "live", mid=gps); check("上場：拖到一半定位進來也不斷、點跟著手指、放開就問", near(a, (q[0] + 30, q[1] + 30)) and "第2桿移到這裡" in m and await g.evaluate(OFF), (a, q, m)); s0 = await g.evaluate("()=>localStorage['mi-caddie-shots']"); await g.screenshot(path=O + "liveask.png"); await undo(g); check("　復原：這一桿的位置沒有變", await g.evaluate("()=>{const h=Object.values(JSON.parse(localStorage['mi-caddie-shots']).holes)[0];return h.s.length===2&&!h.s[1].mv}"), s0)
        await c.set_geolocation(ll(H1, .85)); await g.wait_for_timeout(2500); t1 = await g.evaluate("()=>document.querySelector('.hud.tl b').textContent"); await c.set_geolocation(ll(H1, .95)); await g.wait_for_timeout(2500); t2 = await g.evaluate("()=>document.querySelector('.hud.tl b').textContent"); check("拖完之後定位照樣更新（離旗桿的碼數會變）", t1 != t2, (t1, t2)); n = await g.inner_text(".cad-add"); await g.locator(".cad-add").tap(); await g.wait_for_timeout(500); check("拖完之後＋照樣能記", await g.locator(".cad-sheet .finbar .ok").count() == 1, n); await c.close()
        check("沒有 JS 錯誤", er == [], er); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
