# 打球中打開 App，直接到桿弟（使用者 2026-12-28；src/web/golive.js、gps_pre.js 的 jump）：不問、不記；進來之後可以自己切去別頁；沒在打球照舊
# 用法：CAD_BASE=http://127.0.0.1:埠 golive.py [寬度]
import asyncio, json, os, sys
W = next((int(x) for x in sys.argv[1:] if x.isdigit()), 393); sys.argv = sys.argv[:1]
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import quickcam as Q  # noqa
B = Q.B; ok = []
def check(n, c, x=""): ok.append((bool(c), n)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
VIS = "(()=>{let v='visible';const g=Object.getOwnPropertyDescriptor(Document.prototype,'visibilityState').get,f=()=>g.call(document)==='hidden'?'hidden':v;Object.defineProperty(document,'visibilityState',{get:f});Object.defineProperty(document,'hidden',{get:()=>f()!=='visible'});window.__vis=x=>{v=x;document.dispatchEvent(new Event('visibilitychange'))}})()"
AT = "()=>{const m=document.querySelector('.cad-map'),k=JSON.parse(localStorage['mi-caddie-shots']||'{}').holes||{};return {p:location.pathname.split('/').pop(),live:!!(window.__cadLive&&window.__cadLive()),h:((document.querySelector('.cad-hole')||{}).textContent||'').replace(/\\s/g,''),n:Object.values(k).reduce((a,r)=>a+(r.s||[]).length,0),ask:!!document.querySelector('.ask-bg,.oq')}}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []; Y = [(0, h) for h in range(1, 5)]
        async def new(o, page="caddie.html", gps=(24.83, 121.745), sess=True):
            c = await b.new_context(viewport={"width": W, "height": 793}, timezone_id="Asia/Taipei", geolocation={"latitude": gps[0], "longitude": gps[1], "accuracy": 5}, permissions=["geolocation"]); await c.add_init_script(VIS); g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300]))
            await g.goto(B + "about.html"); await g.evaluate("o=>{localStorage.clear();for(const k in o)localStorage[k]=o[k];localStorage['mi-gps-ok']='1'}", o)
            if not sess: await g.evaluate("()=>sessionStorage.clear()")
            await g.goto(B + page); await g.wait_for_timeout(2300); return c, g
        async def reopen(g, ms=2600): await g.evaluate("()=>__vis('hidden')"); await g.wait_for_timeout(300); await g.evaluate("()=>{setTimeout(()=>__vis('visible'),20)}"); await g.wait_for_timeout(ms); return await g.evaluate(AT)
        st = lambda **k: Q.state("礁溪", 0, 5, done=Y, shots=2, **k)[0]
        c, g = await new(st()); r0 = await g.evaluate(AT); r = await reopen(g); check("已經在上場的地圖：不動、不問、不記", r["live"] and r == r0 and "第5洞" in r["h"], (r0, r))
        for pg in ("index.html", "about.html", "bag.html", "courses.html", "swing.html", "howto.html"):
            await g.goto(B + pg); await g.wait_for_timeout(1500); a = await g.evaluate(AT); r = await reopen(g); check(f"自己切到 {pg}：留在那一頁；鎖上再打開：到桿弟第 5 洞、什麼都沒記", a["p"] == pg and r["p"] == "caddie.html" and r["live"] and "第5洞" in r["h"] and r["n"] == r0["n"] and not r["ask"], (a, r))
        await g.locator("body>.bksq").click(); await g.wait_for_timeout(600); a = await g.evaluate(AT); r = await reopen(g); check("停在三張圖卡：打開回到第 5 洞的地圖", not a["live"] and r["live"] and "第5洞" in r["h"], (a, r))
        await g.locator("body>.bksq").click(); await g.wait_for_timeout(600); check("地圖按返回：到三張圖卡，沒有被拉回來", not (await g.evaluate(AT))["live"])
        await g.goto(B + "index.html"); await g.wait_for_timeout(800); await g.goto(B + "about.html"); await g.wait_for_timeout(800); await g.go_back(); await g.wait_for_timeout(2500); check("站內回上一頁：不跳", (await g.evaluate(AT))["p"] == "index.html", await g.evaluate(AT))
        await g.goto(B + "about.html"); await g.wait_for_timeout(1200); await g.evaluate("()=>{const i=document.createElement('input');i.type='file';i.addEventListener('click',e=>e.preventDefault());document.body.append(i);i.click()}"); r = await reopen(g); check("選檔案中：不跳", r["p"] == "about.html", r)
        await g.goto(B + "swing.html"); await g.wait_for_timeout(1500); await g.evaluate("()=>document.body.classList.add('sw-camon')"); r = await reopen(g); check("相機開著：不跳", r["p"] == "swing.html", r); await g.evaluate("()=>{document.body.classList.remove('sw-camon');const d=document.createElement('div');d.className='sw-lsvp';document.body.append(d)}"); r = await reopen(g); check("正在存影片：不跳", r["p"] == "swing.html", r); await g.evaluate("()=>document.querySelector('.sw-lsvp').remove()"); r = await reopen(g); check("存完：打開就到桿弟", r["p"] == "caddie.html" and r["live"], r); await c.close()
        for pg in ("index.html", "about.html", "caddie.html"):
            c, g = await new(st()); q = await g.evaluate("()=>localStorage['mi-live']"); await g.evaluate("()=>sessionStorage.clear()"); await g.goto(B + "404x.html"); await g.evaluate("()=>sessionStorage.clear()"); await g.goto(B + pg); await g.wait_for_timeout(3000); r = await g.evaluate(AT); check(f"App 被關掉、從 {pg} 重開：到第 5 洞的地圖", q and r["p"] == "caddie.html" and r["live"] and "第5洞" in r["h"], (q, r)); await c.close()
        c, g = await new(st(), gps=(25.3, 121.0)); await g.goto(B + "index.html"); await g.wait_for_timeout(1000); r = await reopen(g); check("在家按上場試：一樣到桿弟", r["live"], r); await c.close()
        o = Q.state("礁溪", 0, 18, done=[(0, h) for h in range(1, 18)], shots=2, score=(2, 2))[0]; c, g = await new(o); q = await g.evaluate("()=>localStorage['mi-live']||null"); await g.goto(B + "index.html"); await g.wait_for_timeout(1000); r = await reopen(g); check("18 洞都打完：照舊，不跳", q is None and r["p"] == "index.html", (q, r)); await c.close()
        c, g = await new(st()); await g.evaluate("()=>{const o=JSON.parse(localStorage['mi-live']);o.d='2020-01-01';localStorage['mi-live']=JSON.stringify(o)}"); await g.goto(B + "about.html"); await g.wait_for_timeout(1000); r = await reopen(g); check("昨天的：不跳", r["p"] == "about.html", r); await c.close()
        c, g = await new(st()); await g.locator("body>.bksq").click(); await g.wait_for_timeout(500); await g.locator(".ch-del").first.click(); await g.locator(".ask-ok").click(); await g.wait_for_timeout(500); await g.goto(B + "index.html"); await g.wait_for_timeout(1000); r = await reopen(g); check("那一場刪掉了：不跳", r["p"] == "index.html", r); await c.close()
        c, g = await new({}, "index.html"); r = await reopen(g); check("沒有在打球：照舊", r["p"] == "index.html", r); await c.close()
        check("沒有程式錯誤", not er, er); await b.close(); bad = [n for x, n in ok if not x]; print(f"{len(ok)-len(bad)}/{len(ok)}", "全部通過" if not bad else bad)
asyncio.run(main())
