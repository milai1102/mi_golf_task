# 桿弟的入口：四顆大鍵、今天的卡片、過去的比賽只能看、刪除先問（2026-12-23，docs/2026-12/2026-12-23_桿弟四顆大鍵與今天的卡片.md）。照使用者討論的情境從頭走一遍
# 用法：caddiehome.py [light|dark] [寬度]（CAD_BASE 指定網頁伺服器，預設 http://localhost:8765）；截圖在 /tmp/caddiehome_*.png
import asyncio, os, sys, json, datetime
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; O = f"/tmp/caddiehome_{TH}{W}_"; ok = []
D0 = datetime.date.today(); DAY = lambda n: (D0 + datetime.timedelta(days=n)).isoformat(); MD = lambda n: f"{(D0 + datetime.timedelta(days=n)).month}/{(D0 + datetime.timedelta(days=n)).day}"
def check(n, c, x=""):
    ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
SEE = """()=>{const t=s=>{const e=document.querySelector(s);return e&&e.getClientRects().length?e.innerText.replace(/\\s+/g,''):''},home=!!document.querySelector('.cad-home');return {home,mode:home?'':t('.cad-mode').replace('▾',''),course:t('.cad-course'),hole:t('.cad-hole').replace(/洞.*/,'洞'),add:t('.cad-add'),fin:t('.cad-finb'),chip:t('.cad-here'),back:t('.bksq'),live:t('.ch-live')}}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def ctx(geo=(25.03, 121.5)):
            c = await b.new_context(viewport={"width": W, "height": 780}, device_scale_factor=2, color_scheme=TH, timezone_id="Asia/Taipei", **({"geolocation": {"latitude": geo[0], "longitude": geo[1], "accuracy": 8}, "permissions": ["geolocation"]} if geo else {})); g = await c.new_page(); g.set_default_timeout(6000); g.on("pageerror", lambda e: er.append(str(e)[:300])); return c, g
        async def go(g, u, ms=1800): await g.goto("about:blank"); await g.goto(B + u); await g.wait_for_timeout(ms); return await g.evaluate(SEE)
        async def tap(g, s, ms=700): await g.locator(s).first.click(); await g.wait_for_timeout(ms); return await g.evaluate(SEE)
        async def pick(g, name):   # 選球場的畫面
            await g.wait_for_selector(".cad-sheet input", timeout=8000); await g.fill(".cad-sheet input", name); await g.wait_for_timeout(500); await g.locator(".cad-sheet button, .cad-sheet .cr").filter(has_text=name).last.click(); await g.wait_for_timeout(900)
        shot = lambda g, n: g.screenshot(path=O + n + ".png")
        print("— A 在家：第一次用"); c, g = await ctx()
        s = await go(g, "caddie.html", 2500); check("第一次點桿弟：四顆大鍵", s["home"] and await g.locator(".cad-home .chc b").all_inner_texts() == ["上場", "規劃", "補登"], s); await shot(g, "A1")
        s = await go(g, "caddie.html"); check("什麼都沒選、重新整理：還是四顆大鍵", s["home"], s)
        await tap(g, ".ch-view"); await pick(g, "揚昇"); await shot(g, "A2"); s = await tap(g, ".mdbox .finbar .ok", 1500); check("規劃球場 → 選揚昇 → 規劃", s["mode"] == "規劃" and s["course"] == "揚昇" and s["add"] == "" and not s["fin"], s)
        await tap(g, "button:has-text('下一洞')", 900); s = await go(g, "about.html"); s = await go(g, "caddie.html"); check("規劃到一半去關於再回來：還在剛剛那一洞", s["mode"] == "規劃" and s["hole"] == "第2洞", s)
        check("規劃不會變成今天的卡片", not await g.evaluate("()=>localStorage['mi-caddie-today']"))
        s = await tap(g, "body>.bksq"); check("左上角 → 四顆大鍵", s["home"], s)
        await tap(g, ".ch-view"); check("沒有排好的、沒有規劃過的：直接到選球場", await g.locator(".cad-sheet input").count() == 1); await tap(g, ".cad-sheet .bksq"); s = await g.evaluate(SEE); check("選球場按返回：回到四顆大鍵", s["home"] and not await g.locator(".cad-sheet .box").count(), s)
        await c.close()
        print("— B 不在球場按上場：不擋、可以選"); c, g = await ctx(); await go(g, "caddie.html")
        await g.evaluate("d=>localStorage.setItem('mi-caddie-sched',JSON.stringify([{c:'礁溪',d,t:1}]))", DAY(0)); await go(g, "caddie.html"); await tap(g, ".ch-live", 1200); t = await g.locator(".lv-ls").inner_text(); check("只列最近的一座（公里）和選球場", "公里" in t and "選球場" in t and "礁溪" not in t and await g.locator(".lv-ls .md-crow").count() == 2, t); await shot(g, "B1")
        await tap(g, ".lv-oth"); await pick(g, "礁溪"); await g.wait_for_timeout(1200); s = await g.evaluate(SEE); check("選了就進地圖、直接能記", s["mode"] == "上場" and s["course"].startswith("礁溪") and "第1桿" in s["add"], s)
        s = await go(g, "index.html"); t = await g.locator(".td-card").inner_text(); check("成績頁馬上有今天的卡片（一桿都還沒記）", "進行中" in t and "礁溪" in t and "還沒記" in t and "回到球場" in t, t); check("同一場不重複出現在即將上場", not await g.locator(".rs-card:not(.td-card)").count()); await shot(g, "B2")
        await g.locator(".td-card").click(); await g.wait_for_timeout(2000); s = await g.evaluate(SEE); check("點今天的卡片 → 回到球場；右下角有返回", s["mode"] == "上場" and s["course"].startswith("礁溪") and "返回" in s["back"], s)
        await g.locator("body>.bksq").click(); await g.wait_for_url("**/index.html*"); check("從成績進來的上場：返回回到成績", True); await go(g, "caddie.html"); s = await tap(g, "body>.bksq"); check("三張圖卡：第一張寫回球場、哪一座", "回球場礁溪" in s["live"], s); await shot(g, "B3")
        check("選定之後沒有「換球場」，只有垃圾桶（2026-12-26 晚上）", "換球場" not in await g.locator(".cad-home").inner_text() and await g.locator(".chc-w>.ch-del").count() == 1); await tap(g, ".ch-del"); await tap(g, ".ask-ok"); await tap(g, ".ch-live"); check("刪掉之後再按上場：不自動選回同一座，問今天打哪一座", "今天打哪一座" in (await g.locator(".cad-sheet .box").inner_text()).replace("\u200b", "")); await tap(g, ".lv-oth"); await pick(g, "揚昇"); await g.wait_for_timeout(900); s = await g.evaluate(SEE); L = await g.evaluate("()=>RTODAY.list().map(e=>e.c)"); check("選錯球場：刪掉、重選，不會兩張", s["mode"] == "上場" and s["course"].startswith("揚昇") and L == ["揚昇"], (s, L))
        await tap(g, "body>.bksq"); await tap(g, ".ch-del"); t = await g.locator(".ask-card").inner_text(); check("刪除今天先問、寫清楚記了多少", "刪除今天的揚昇" in t.replace(" ", "") and "還沒記" in t, t); await shot(g, "B4")
        await tap(g, ".ask-no"); check("取消就不刪", await g.evaluate("()=>RTODAY.list().length") == 1); await tap(g, ".ch-del"); s = await tap(g, ".ask-ok"); check("刪了：今天沒有卡片、回到四顆大鍵", s["home"] and await g.evaluate("()=>RTODAY.list().length") == 0 and s["live"] == "上場", s)
        s = await go(g, "caddie.html"); check("刪掉之後再進來還是四顆大鍵", s["home"], s); await go(g, "index.html"); check("成績頁也沒有了", not await g.locator(".td-card").count()); await c.close()
        print("— C 在球場"); tee = None
        c, g = await ctx(); await go(g, "caddie.html"); tee = await g.evaluate("async()=>{await CD.load('揚昇');const C=CD.IDX.map(CD.holder).find(x=>x.short==='揚昇');for(let i=0;i<40&&!(C.layouts[0].holes[0].ll);i++)await new Promise(r=>setTimeout(r,200));const H=C.layouts[0].holes[0],g=H.ll,X=H.tee[0]-g[4],Y=H.tee[1]-g[7],d=g[2]*g[6]-g[3]*g[5];return [g[0]+(-g[5]*X+g[2]*Y)/d,g[1]+(g[6]*X-g[3]*Y)/d]}"); await c.close()
        c, g = await ctx(tuple(tee)); await go(g, "caddie.html", 3500); s = await tap(g, ".ch-live", 1800); check("在球場按上場：自動選好揚昇、直接進地圖，不問", s["mode"] == "上場" and s["course"].startswith("揚昇") and not await g.locator(".mdbox").count(), s)
        await tap(g, ".cad-add"); await tap(g, ".cad-sheet .finbar .ok"); n = await g.evaluate("()=>Object.values(JSON.parse(localStorage['mi-caddie-shots']).holes).reduce((a,r)=>a+r.s.length,0)"); check("按＋就存了", n == 1, n)
        s = await go(g, "swing.html"); s = await go(g, "caddie.html", 2500); check("切去影片再回來：還在今天這一洞", s["mode"] == "上場" and s["hole"] == "第1洞" and "第2桿" in s["add"], s)
        await tap(g, "button:has-text('下一洞')", 600); 
        if await g.locator(".ask-no").count(): await tap(g, ".ask-no", 900)
        s = await g.evaluate(SEE); h2 = s["hole"]; s = await go(g, "caddie.html", 2500); check("App 被關掉再開：同一洞", s["hole"] == h2 and s["mode"] == "上場", (h2, s))
        await tap(g, "button:has-text('上一洞')", 900)
        # 刪一桿先問
        await tap(g, ".hud.br .r.done"); await tap(g, ".hd .dl", 300); t = await g.locator(".ask-card").inner_text(); check("刪一桿先問", "刪除第 1 桿？" in t, t); await shot(g, "C1"); await tap(g, ".ask-no", 300); check("不刪：桿還在、鍵恢復", await g.locator(".acts3 button").count() == 2 and await g.evaluate("()=>Object.values(JSON.parse(localStorage['mi-caddie-shots']).holes).reduce((a,r)=>a+r.s.length,0)") == 1)
        await tap(g, ".hd .dl", 300); await tap(g, ".ask-ok"); check("確認才刪", await g.evaluate("()=>Object.values(JSON.parse(localStorage['mi-caddie-shots']).holes).reduce((a,r)=>a+((r.s||[]).length),0)") == 0)
        # 記三洞成績 → 去看別的 → 回來
        await g.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-shots']);[1,2,3].forEach(h=>{o.holes['揚昇|0|'+h]={s:[],pen:0,on:3,putts:2,steps:3,st:Date.now()}});localStorage['mi-caddie-shots']=JSON.stringify(o)}"); s = await go(g, "index.html"); t = await g.locator(".td-card").inner_text(); check("今天的卡片寫記了幾洞、超出標準桿", "記了 3 洞" in t and ("+" in t or "E" in t), t); check("沒打完的今天不在打過的清單", not await g.locator(".rcard").count()); await shot(g, "C2")
        await go(g, "caddie.html"); await tap(g, "body>.bksq"); await tap(g, ".ch-view"); await pick(g, "礁溪"); s = await tap(g, ".mdbox .finbar .ok", 1500); check("上場中去看別座的規劃", s["mode"] == "規劃" and s["course"] == "礁溪", s); s = await go(g, "caddie.html", 2500); check("切走再回來：停在最後那一頁（規劃），在球場也不會自己跳", s["mode"] == "規劃" and s["course"] == "礁溪", s)
        await tap(g, "body>.bksq"); s = await tap(g, ".ch-live", 1800); check("左上角 → 上場記錄：回到今天剛剛那一洞", s["mode"] == "上場" and s["course"].startswith("揚昇") and s["hole"] == "第1洞", s)
        # 按＋時還沒有定位、馬上切去看別的：回來那一桿的位置要補得上
        c2 = await b.new_context(viewport={"width": W, "height": 780}, timezone_id="Asia/Taipei"); g2 = await c2.new_page(); g2.set_default_timeout(6000); await g2.add_init_script("window.__on=0;const P={latitude:%f,longitude:%f,accuracy:6};const G=navigator.geolocation,f=ok=>window.__on&&ok({coords:P,timestamp:Date.now()});G.watchPosition=ok=>{setInterval(()=>f(ok),700);return 1};G.getCurrentPosition=ok=>setTimeout(()=>f(ok),300);G.clearWatch=()=>{}" % tuple(tee))
        await go(g2, "caddie.html#live=揚昇", 2500); await tap(g2, ".cad-add"); await tap(g2, ".cad-sheet .finbar .ok"); wf = await g2.evaluate("()=>JSON.parse(localStorage['mi-caddie-shots']).holes['揚昇|0|1'].s[0].wf"); await tap(g2, "body>.bksq"); await tap(g2, ".ch-view"); await pick(g2, "礁溪"); await tap(g2, ".mdbox .finbar .ok"); await g2.evaluate("()=>{window.__on=1}"); await g2.wait_for_timeout(2500); await tap(g2, "body>.bksq"); await tap(g2, ".ch-live", 3500); z = await g2.evaluate("()=>JSON.parse(localStorage['mi-caddie-shots']).holes['揚昇|0|1'].s[0]"); check("按＋時還在定位、馬上切去看規劃：回來位置補上", wf == 1 and not z.get("wf") and z.get("g"), (wf, z)); await c2.close()
        # 放著 3 小時、更新到新版 → 四顆大鍵；沒超過的停在原地（使用者 2026-12-23）
        LAST = "([dt,v])=>{const o=JSON.parse(localStorage['mi-caddie-last']);o.t=Date.now()-dt*3600e3;if(v)o.v=v;localStorage['mi-caddie-last']=JSON.stringify(o)}"; REC = "()=>JSON.stringify(JSON.parse(localStorage['mi-caddie-shots']).holes)"
        s = await go(g, "caddie.html", 2500); h0 = s["hole"]; r0 = await g.evaluate(REC)
        await g.goto(B + "about.html"); await g.evaluate(LAST, [2.9, None]); s = await go(g, "caddie.html", 2500); check("離開 2.9 小時再點桿弟：還在剛剛那一洞", not s["home"] and s["hole"] == h0 and s["mode"] == "上場", s)
        await g.goto(B + "about.html"); await g.evaluate(LAST, [3.1, None]); s = await go(g, "caddie.html", 2500); check("離開 3.1 小時再點桿弟：四顆大鍵，寫回到哪一洞", s["home"] and "回球場揚昇" in s["live"] and h0.replace("洞", "") in s["live"].replace(" ", ""), s); await shot(g, "C3h")
        s = await tap(g, ".ch-live", 1800); r1 = await g.evaluate(REC); check("按上場記錄：回到同一洞、紀錄一個字都沒動", s["mode"] == "上場" and s["hole"] == h0 and r1 == r0, (s, r0, r1))
        await g.goto(B + "about.html"); await g.evaluate(LAST, [0.1, "1"]); s = await go(g, "caddie.html", 2500); check("更新到新的一版：四顆大鍵", s["home"], s); s = await tap(g, ".ch-live", 1800); s = await go(g, "caddie.html", 2500); check("同一版再進來：停在那一洞", not s["home"] and s["hole"] == h0, s)
        VIS = "()=>document.dispatchEvent(new Event('visibilitychange'))"
        await g.evaluate(LAST, [2.5, None]); await g.evaluate(VIS); await g.wait_for_timeout(400); s = await g.evaluate(SEE); check("桿弟開著、2.5 小時後回來：不動", not s["home"], s)
        await g.evaluate(LAST, [3.5, None]); await g.evaluate(VIS); await g.wait_for_timeout(500); s = await g.evaluate(SEE); check("桿弟開著、3.5 小時後回來：四顆大鍵", s["home"], s); s = await tap(g, ".ch-live", 1800); check("再按回去：同一洞、紀錄沒動", s["hole"] == h0 and await g.evaluate(REC) == r0, s)
        await tap(g, ".cad-add"); await g.evaluate(LAST, [3.5, None]); await g.evaluate(VIS); await g.wait_for_timeout(500); check("＋的面板開著：不打斷", await g.locator(".cad-sheet .finbar .ok").count() == 1 and not (await g.evaluate(SEE))["home"]); await g.locator(".cad-sheet .finbar button:not(.ok)").first.click(); await g.wait_for_timeout(400)
        await g.goto(B + "index.html"); await g.evaluate(LAST, [5, None]); await g.locator(".td-card").click(); await g.wait_for_timeout(2200); s = await g.evaluate(SEE); check("放很久，從成績今天的卡片進來：直接到那一洞，不繞四顆大鍵", not s["home"] and s["hole"] == h0, s)
        # 返回鍵（使用者 2026-12-23）：上場沒有、規劃有，按了回四顆大鍵；從成績進來的只有一顆、回成績
        BK = "()=>[...document.querySelectorAll('body>.bksq')].filter(e=>e.getClientRects().length).map(e=>e.getAttribute('aria-label'))"
        s = await go(g, "caddie.html", 2500); check("上場：右下角也是同一顆返回", s["mode"] == "上場" and await g.evaluate(BK) == ["返回桿弟首頁"], (s, await g.evaluate(BK)))
        await tap(g, "body>.bksq"); check("四顆大鍵：沒有返回", await g.evaluate(BK) == []); await tap(g, ".ch-view", 900); r = g.locator(".cad-sheet .lv-ls .md-crow")
        if await r.count(): await r.first.click()
        else: await g.locator(".cad-sheet .bksq").click()
        await g.wait_for_timeout(1500); s = await g.evaluate(SEE)
        if s["mode"] == "規劃" and not s["home"]:
            ov = await g.evaluate("()=>{const b=document.querySelector('body>.bksq').getBoundingClientRect();return [...document.querySelectorAll('.cad-map>.hud.br,.cad-map>.cad-finb,.cad-map .cad-add')].filter(e=>e.getClientRects().length).filter(e=>{const r=e.getBoundingClientRect();return r.right>b.left&&r.left<b.right&&r.bottom>b.top&&r.top<b.bottom}).map(e=>e.className)}")
            m = await g.locator(".cad-map").bounding_box(); await g.mouse.click(m["x"] + m["width"] * .35, m["y"] + m["height"] * .62); await g.wait_for_timeout(600)
            check("規劃只看：沒有「＋」、點空白不問要不要補一桿（使用者 2026-12-23）", not await g.locator(".cad-add").is_visible() and "補一桿" not in await g.locator(".cad-msg").inner_text() and "規劃" == (await g.evaluate(SEE))["mode"])
            check("規劃：右下角一顆返回、沒有蓋到建議框和按鍵", await g.evaluate(BK) == ["返回桿弟首頁"] and ov == [], (await g.evaluate(BK), ov)); await shot(g, "Cbk"); s = await tap(g, "body>.bksq"); check("按返回：四顆大鍵、返回不見", s["home"] and await g.evaluate(BK) == [], s)
        s = await tap(g, ".ch-live", 1500); check("再按上場：回到同一洞、返回還在", s["mode"] == "上場" and s["hole"] == h0 and await g.evaluate(BK) == ["返回桿弟首頁"], (s, await g.evaluate(BK)))
        await g.goto(B + "index.html"); await g.locator(".td-card").click(); await g.wait_for_timeout(2200); bk = await g.evaluate(BK); check("從成績的卡片進來：返回回成績，只有一顆", bk == ["返回成績"], bk)
        print("— D 隔天"); ls = await g.evaluate("()=>JSON.stringify(localStorage)"); await c.close()
        c, g = await ctx(); await go(g, "index.html", 500)
        await g.evaluate("""([s,t,y])=>{const o=JSON.parse(s);localStorage.clear();Object.keys(o).forEach(k=>localStorage.setItem(k,o[k].split(t).join(y)));const d=JSON.parse(localStorage['mi-caddie-days']||'{}');localStorage.removeItem('mi-caddie-rounds')}""", [ls, DAY(0), DAY(-1)])
        s = await go(g, "caddie.html", 2500); check("隔天點桿弟：回到四顆大鍵", s["home"] and s["live"] == "上場", s); await go(g, "index.html"); t = " ".join(await g.locator(".rcard").all_inner_texts()); check("昨天沒打完的那一場自動在打過的裡面，寫幾洞", "揚昇" in t and "打了3洞" in "".join(t.split()) and not await g.locator(".td-card").count(), t); await shot(g, "D1")
        await go(g, "caddie.html?r=123"); check("桿弟首頁沒有「過去的比賽」（2026-12-26）", not await g.locator(".ch-past").count()); s = await go(g, "caddie.html#open=" + DAY(-1) + "|揚昇", 2800); check("過去的比賽只能看：沒有＋、沒有記錄成績，只有「修改」", s["mode"] == "過去" and s["add"] == "✎修改" and not s["fin"], s); await shot(g, "D3")
        await g.locator(".cad-seg button").first.click(); await g.wait_for_timeout(400); t = await g.locator(".ask-card").inner_text(); check("只能看時點 OUT▾：不開換區（會把整場對調），先問要不要修改", not await g.locator(".cad-sheet .box").count() and "修改這一場？" in t.replace("\n", ""), t); await g.locator(".ask-no").click()
        await g.locator(".cad-card").click(); await g.wait_for_timeout(500); check("成績明細裡也沒有會改的鍵", not await g.locator(".cad-sheet .simrow button:visible, .cad-sheet .owe button:visible").count()); await g.locator(".cad-sheet .hd .x").click()
        await g.reload(); await g.wait_for_timeout(2500); s = await g.evaluate(SEE); check("看過去那一場、同一頁重新載入：還在那裡、還是只能看", s["mode"] == "過去" and s["add"] == "✎修改", s)
        await go(g, "about.html", 600); s = await go(g, "caddie.html"); check("離開再點桿弟：過去的比賽不記，回到四顆大鍵（2026-12-25）", s["home"], s); await go(g, "caddie.html#open=" + DAY(-1) + "|揚昇", 2800)
        s = await tap(g, ".cad-add"); check("按修改才出現改成績、刪除這一場", "改成績" in s["add"] and "刪除這一場" in s["chip"], s); await shot(g, "D4"); await tap(g, ".cad-here"); t = await g.locator(".ask-card").inner_text(); check("刪除整場先問、寫記了幾洞", "刪除 " + MD(-1) + " 揚昇？" in t and "3 洞" in t, t); await shot(g, "D5"); await tap(g, ".ask-no"); await tap(g, ".cad-here"); s = await tap(g, ".ask-ok"); check("刪了回到四顆大鍵、成績頁沒有了", s["home"], s); await go(g, "index.html"); check("成績頁沒有那一場", not await g.locator(".rcard").count()); await c.close()
        print("— E 其他"); c, g = await ctx(); await go(g, "caddie.html"); await g.evaluate("([a,b])=>{localStorage['mi-caddie-today']=JSON.stringify({d:a,c:'揚昇',s:{'揚昇':{t:1,li:0,h:1}}});localStorage['mi-caddie-post']=JSON.stringify({[a]:{day:a,holes:{'礁溪|0|1':{s:[{p:[0,0],c:'1號木桿',t:1,f:[24.8,121.7,5,1]}],pen:0,putts:null,on:null}}}})}", [DAY(-1), ""])
        await go(g, "index.html"); check("昨天按了上場、一桿都沒記：自動消失", not await g.locator(".td-card").count() and "揚昇" not in await g.locator("body").inner_text()); t = await g.locator(".rbare").all_inner_texts(); check("只記了桿、沒有成績的那一場也看得到", len(t) == 1 and "礁溪" in t[0], t); await shot(g, "E1")
        s = await go(g, "caddie.html#plan=" + DAY(3) + "|揚昇", 2500); check("從行事曆進來直接到規劃", s["mode"] == "規劃" and s["course"].startswith("揚昇"), s)
        await go(g, "caddie.html"); await tap(g, "body>.bksq"); await tap(g, ".ch-add"); await tap(g, ".mdbox .finbar .ok", 2800); s = await g.evaluate(SEE); check("補登：打開昨天、直接能記", s["mode"] == "補登" and "第1桿" in s["add"], s); await shot(g, "E2")
        check("沒有程式錯誤", not er, er[:3]); ov = await g.evaluate("()=>document.documentElement.scrollWidth-innerWidth"); check("沒有左右溢出", ov <= 0, ov); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
