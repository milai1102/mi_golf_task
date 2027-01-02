# 打完一場之後（使用者 2026-12-25，docs/2026-12/2026-12-25_打完直接進成績.md）：最後一洞按完成，跳一張卡片寫幾桿＋「看成績／留在這裡」，不問備份；那一場馬上排進「打過的」第一張，照樣可以改；還沒記滿的留在「進行中」
# 用法：roundend.py [light|dark] [寬度]（CAD_BASE 指定網頁伺服器，預設 http://localhost:8765）；截圖在 $MI_OUT（預設 /tmp/）roundend_*.png
import asyncio, os, sys, json, datetime
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; O = os.environ.get("MI_OUT", "/tmp/") + f"roundend_{TH}{W}_"; ok = []
TD = datetime.date.today().isoformat()
def check(n, c, x=""):
    ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
# 南寶今天：前九 B、後九 A，記好 n 洞（最後一洞留給畫面上記）；行事曆今天也排了這一場
SEED = """([n,td])=>{localStorage.clear();localStorage.__cad_noask=1;const t0=Date.now()-n*600000,H={},K=[];for(const j of [2,1])for(let h=1;h<=9;h++)K.push('南寶|'+j+'|'+h);K.slice(0,n).forEach((k,i)=>{H[k]={s:[{p:[0,0],c:'一號木桿',l:'T',t:t0+i*600000}],pen:0,on:3,putts:2,steps:5,st:t0+i*600000+300000,ed:t0+i*600000+300000}});
const [s,j,h]=K[n].split('|'),sec=REPORT.sections.find(x=>x.kind==='caddie'),ci=sec.data.findIndex(c=>c.short==='南寶'),L=sec.data[ci].layouts[+j];localStorage['mi-caddie-shots']=JSON.stringify({day:td,holes:H});localStorage['mi-caddie-sched']=JSON.stringify([{c:'南寶',d:td,t:1}]);
localStorage['mi-caddie-today']=JSON.stringify({d:td,c:'南寶',s:{'南寶':{t:t0,li:+j,h:h}}});localStorage['mi-caddie-nine']=JSON.stringify({day:td,d:td,sh:'南寶',f:[2,0],b:[1,0]});localStorage['mi-caddie']=JSON.stringify([ci,+j,'南寶',+h-1,td,L.cid,h]);localStorage['mi-caddie-mode']=JSON.stringify({day:td,mode:'live',d:td,man:true})}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        c = await b.new_context(viewport={"width": W, "height": 780}, device_scale_factor=2, color_scheme=TH, timezone_id="Asia/Taipei", geolocation={"latitude": 23.1522, "longitude": 120.3724, "accuracy": 6}, permissions=["geolocation"]); g = await c.new_page(); g.set_default_timeout(8000); g.on("pageerror", lambda e: er.append(str(e)[:300]))
        async def go(u, ms=2000): await g.goto("about:blank"); await g.goto(B + u); await g.wait_for_timeout(ms)
        shot = lambda n: g.screenshot(path=O + n + ".png")
        async def score(on, putts, steps):
            for row, v in ((0, on), (1, putts), (2, steps)):
                x = g.locator(".cad-sheet .nums:not([data-f=pen])").nth(row).get_by_text(str(v), exact=True).first
                if "on" not in (await x.get_attribute("class") or "").split(): await x.click()
                await g.wait_for_timeout(150)
            await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(500)
        asks = lambda: g.locator(".ask-card").count()
        print("— 記到第 17 洞：還在進行中"); await go("caddie.html"); await g.evaluate(SEED, [16, TD]); await go("caddie.html", 3000)
        await g.click(".cad-finb"); await g.wait_for_timeout(400); await score(4, 2, 3); check("第 17 洞：不跳卡片", not await asks())
        await go("index.html"); t = await g.locator(".td-card").all_inner_texts(); check("還差一洞：留在進行中", len(t) == 1 and "記了 17 洞" in t[0] and not await g.locator(".rcard").count(), t)
        print("— 第 18 洞按完成"); await go("caddie.html"); await g.evaluate(SEED, [17, TD]); await go("caddie.html", 3000)
        await g.click(".cad-finb"); await g.wait_for_timeout(400); await score(4, 2, 3); t = (await g.locator(".ask-card").inner_text()).replace("\u200b", "").replace("\n", ""); await shot("1"); check("跳一張卡片：幾桿、看成績、留在這裡", "打完了，91桿（+19）" in t.replace(" ", "") and "看成績" in t and "留在這裡" in t and "備份" not in t, t)
        await g.click(".ask-no"); await g.wait_for_timeout(3500); check("留在這裡：卡片收起來、不再問別的", not await asks() and "caddie.html" in g.url)
        await g.evaluate(SEED, [17, TD]); await go("caddie.html", 3000); await g.click(".cad-finb"); await g.wait_for_timeout(400); await score(4, 2, 3); await g.click(".ask-ok"); await g.wait_for_timeout(2500); check("看成績：直接打開這一場", "index.html" in g.url and await g.locator("button:has-text('回顧')").first.is_visible() and await g.locator(".rcard").first.is_visible(), g.url); await shot("2b")
        await go("index.html"); check("不再是進行中", not await g.locator(".td-card").count()); check("即將上場不再列今天這一場", not await g.locator(".rs-card").count())
        r = await g.locator(".rcard").all_inner_texts(); check("馬上是打過的第一張", len(r) == 1 and "南寶" in r[0] and "91" in r[0], r); await shot("2")
        await g.locator(".rcard").first.click(); await g.wait_for_timeout(900); check("當場看得到回顧", await g.locator("button:has-text('回顧'), .rx button:has-text('回顧')").count() > 0); await shot("3")
        for q in ("data.html", "courses.html"): await go(q); check(f"{q} 打得開", await g.locator(".rsub").count() > 0)
        print("— 再改"); await go("index.html"); await g.locator(".rcard").first.click(); await g.wait_for_timeout(500); await g.locator(".rcard.on .rgo").click(); await g.wait_for_timeout(3000)
        s = await g.evaluate("()=>({m:document.querySelector('.cad-mode').innerText,f:(document.querySelector('.cad-finb')||{}).innerText,t:document.querySelector('.cad-pn,.cad-map,body').innerText.includes('改成績'),h:document.querySelector('.cad-hole').innerText})"); check("桿弟 ›：和過去的比賽一樣先只能看", s["m"].startswith("過去") and await g.get_attribute(".cad-add", "data-ro") == "1", s); await shot("4"); await g.click(".cad-add"); await g.wait_for_timeout(500); await g.locator(".cad-sheet .finbar .cxl").click(); await g.wait_for_timeout(400)   # ✎ 修改（2026-12-25 晚上：打完的一場不再停在上場）
        await g.get_by_text("改成績").first.click(); await g.wait_for_timeout(500); await score(3, 3, 5); check("改已經記過的洞：不再跳卡片", not await asks())
        await go("index.html"); r = await g.locator(".rcard").all_inner_texts(); check("改完成績頁跟著變", len(r) == 1 and "92" in r[0], r)
        print("— 隔天"); await g.evaluate("()=>{const y=new Date(Date.now()-864e5).toLocaleDateString('sv'),o=JSON.parse(localStorage['mi-caddie-shots']);o.day=y;localStorage['mi-caddie-shots']=JSON.stringify(o);const R=JSON.parse(localStorage['mi-caddie-rounds']);Object.keys(R).forEach(k=>delete R[k]);localStorage['mi-caddie-rounds']=JSON.stringify(R);const T=JSON.parse(localStorage['mi-caddie-today']);T.d=y;localStorage['mi-caddie-today']=JSON.stringify(T);localStorage['mi-caddie-sched']='[]';localStorage.removeItem('mi-caddie-mode')}"); await go("index.html"); r = await g.locator(".rcard").count(); check("隔天還是那一張", r == 1 and not await g.locator(".td-card").count(), r)
        check("沒有 JS 錯誤", not er, er[:4]); await b.close()
    print(f"{sum(ok)}/{len(ok)}"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
