"""手機投到電腦上看、畫面大小跑掉，最下面的頁籤和按鍵都要在（src/web/smallfit.js、viewfix.js，2026-12-31）。先在專案根目錄開 http.server；VIEW_URL=http://127.0.0.1:埠/reports/ python3 tests/viewfix.py（約 4 分鐘）。截圖在 /tmp/golf_tests/view_*
① 六頁變寬再變回來 ② 假造「網頁以為比較高」（真的 iPhone 做不出來）：往上推、重新載入只有一次 ③ 打字、錄影、地圖、回報問題時不動"""
import asyncio, os, sys
from playwright.async_api import async_playwright
B = os.environ.get("VIEW_URL", "http://localhost:8765/reports/"); bad = []
def ck(n, c, x=""): print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True); bad.append(n) if not c else None
COV = "()=>getComputedStyle(document.body,'::after').content.includes('請轉回直的')"
LOG = "()=>JSON.parse(localStorage.getItem('mi-view-log')||'[]').map(x=>x[2])"
BACK = "()=>document.dispatchEvent(new Event('visibilitychange'))"
TAB = "()=>{const r=document.getElementById('ptabs').getBoundingClientRect();return r.height>50&&Math.round(r.bottom)===innerHeight}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        async def go(page, w, sh, vh, init="", hold=2600):
            c = await b.new_context(viewport={"width": w, "height": vh}, screen={"width": w, "height": sh}, is_mobile=True, has_touch=True, permissions=["geolocation"], geolocation={"latitude": 25.03, "longitude": 121.56}); g = await c.new_page(); n = [0]; g.on("pageerror", lambda e: errs.append(str(e)[:200]))
            if init: await c.add_init_script(init)
            await g.goto(B + page); await g.wait_for_timeout(1800); g.on("framenavigated", lambda f: n.__setitem__(0, n[0] + 1) if f == g.main_frame else None); await g.evaluate(BACK); await g.wait_for_timeout(hold); return c, g, n
        for w in (360, 393, 430):
            c, g, n = await go("index.html", w, 873, 873); await g.set_viewport_size({"width": w, "height": 780}); await g.wait_for_timeout(1500); ck(f"{w} 正常（工具列收起、打開）：不重新載入、頁籤在最下面", n[0] == 0 and await g.evaluate(TAB) and "重新量過" not in await g.evaluate(LOG), (n, await g.evaluate(LOG))); await c.close()
        SA = "Object.defineProperty(navigator,'standalone',{value:true});try{if(!localStorage.getItem('mi-view-ok'))localStorage.setItem('mi-view-ok','[430,873]');sessionStorage.setItem('mi-view-s','1')}catch(e){};"; FIT = "try{localStorage.__fit='1'}catch(e){};"; OUT = "Object.defineProperty(window,'innerHeight',{configurable:true,get:()=>%d});"
        VIS = "h=>{const r=document.getElementById('ptabs').getBoundingClientRect();return r.height>50&&r.top>0&&r.bottom<=h+1}"
        # ① 投到電腦上看：畫面變寬，四頁都要照手機的排法、四顆頁籤在最下面；變回來也一樣
        for pg in ("index.html", "caddie.html", "swing.html", "about.html", "data.html", "courses.html"):
            for w1, h1 in ((820, 1100), (1100, 820), (1600, 1000)):
                c, g, n = await go(pg, 430, 932, 873, FIT, 600); await g.set_viewport_size({"width": w1, "height": h1}); await g.wait_for_timeout(1300); q = await g.evaluate("()=>({iw:innerWidth,sc:document.documentElement.scrollWidth-innerWidth,k:visualViewport.scale})"); wide = await g.evaluate(TAB) and not await g.evaluate(COV)
                if (w1, pg) in ((820, "index.html"), (1100, "caddie.html"), (820, "swing.html"), (820, "about.html")): await g.screenshot(path=f"/tmp/golf_tests/view_{pg[:-5]}_{w1}.png")
                await g.set_viewport_size({"width": 430, "height": 873}); await g.wait_for_timeout(1300); back = await g.evaluate(TAB) and await g.evaluate("()=>innerWidth") == 430
                ck(f"{pg} 變寬 {w1}×{h1}：頁籤還在最下面、手機的排法（寬 {q['iw']}）、沒有左右捲動；變回來也在", wide and back and q["iw"] <= 640 and q["sc"] <= 0 and abs(q["k"] * q["iw"] - w1) < 4 and n[0] == 0, (wide, back, q, n)); await c.close()
        c, g, n = await go("index.html", 820, 932, 1100, FIT + "Object.defineProperty(screen,'width',{get:()=>430});", 600); ck("在電腦上的寬視窗裡才打開 App：一樣是手機的排法", await g.evaluate(TAB) and await g.evaluate("()=>MOB&&innerWidth<=640")); await c.close()
        # 地圖上拉視窗：留在同一洞，不跳回桿弟首頁；真的把手機橫放還是蓋「請轉回直的」
        c, g, n = await go("about.html", 430, 932, 873, FIT, 300); await g.evaluate("async()=>{localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}"); await g.goto("about:blank"); await g.goto(B + "caddie.html#open=2026-12-25|南寶"); await g.wait_for_timeout(4000); await g.get_by_text("下一洞").first.tap(); await g.wait_for_timeout(1200)
        MAP = "()=>{const k=document.querySelector('body>.bksq'),q=k&&k.getBoundingClientRect();return {home:document.documentElement.classList.contains('cad-athome'),h:document.querySelector('.cad-bar').innerText.replace(/\\s+/g,' '),bk:!!q&&q.bottom<=innerHeight&&q.right<=innerWidth&&q.width>40}}"; a = await g.evaluate(MAP); L = []
        for w1, h1 in ((820, 1100), (1100, 820), (428, 873), (430, 873)): await g.set_viewport_size({"width": w1, "height": h1}); await g.wait_for_timeout(1500); L.append(await g.evaluate(MAP))
        ck("地圖上拉視窗、寬差 2 點：留在同一洞、返回還在", all(x == a for x in L) and a["bk"] and not a["home"], (a, L)); await g.set_viewport_size({"width": 873, "height": 400}); await g.wait_for_timeout(900); ck("真的橫放：蓋「請轉回直的」", await g.evaluate(COV)); await c.close()
        # ② 變回手機大小，數字卻是歪的（網頁以為比較高）：整排往上推回來
        for pg in ("index.html", "caddie.html", "swing.html", "about.html"):
            c, g, n = await go(pg, 430, 932, 1000, SA, 4200); L = await g.evaluate(LOG); ck(pg + " 比平常高 127：頁籤推回 873 以內、重新載入只有一次", await g.evaluate(VIS, 873) and L.count("重新載入") == 1 and "重新量過" in L, (L, await g.evaluate("()=>document.getElementById('ptabs').getBoundingClientRect().bottom")))
            await g.evaluate(BACK); await g.wait_for_timeout(2500); L = await g.evaluate(LOG); ck(pg + " 一直不對：不會一直重新載入、頁籤還在", L.count("重新載入") == 1 and await g.evaluate(VIS, 873), L)
            await g.set_viewport_size({"width": 430, "height": 873}); await g.wait_for_timeout(1500); ck(pg + " 恢復正常：貼回最下面", await g.evaluate(TAB) and not await g.evaluate("()=>document.documentElement.classList.contains('vfix')")); await c.close()
        c, g, n = await go("index.html", 430, 932, 873, SA + "Object.defineProperty(screen,'width',{get:()=>432});localStorage.setItem('mi-view-ok','[432,873]');", 4200); L = await g.evaluate(LOG); ck("寬差 2 點（使用者那張截圖）：重新載入一次", L.count("重新載入") == 1, L); await c.close()
        c, g, n = await go("index.html", 430, 932, 873, SA); await g.evaluate("()=>{" + OUT % 1000 + "document.dispatchEvent(new Event('visibilitychange'));setTimeout(()=>{" + OUT % 873 + "},400)}"); await g.wait_for_timeout(2500); ck("重新量過就好了：不重新載入", n[0] == 0 and "重新量過" in await g.evaluate(LOG), n); await c.close()
        c, g, n = await go("index.html", 430, 932, 873, SA); await g.evaluate("()=>{" + OUT % 1000 + "}"); await g.wait_for_timeout(6500); ck("系統沒有通知大小變了：3 秒內自己發現", "重新載入" in await g.evaluate(LOG), await g.evaluate(LOG)); await c.close()
        # ③ 不能動的時候
        c, g, n = await go("about.html", 430, 932, 873, SA); await g.evaluate("()=>{const t=document.createElement('textarea');document.body.append(t);t.focus();" + OUT % 1000 + "document.dispatchEvent(new Event('visibilitychange'))}"); await g.wait_for_timeout(2500); ck("正在打字：不動", n[0] == 0 and "重新量過" not in await g.evaluate(LOG), n)
        r = await g.evaluate("async()=>typeof MILOG==='undefined'?'':String(await MILOG.report())"); ck("除錯紀錄有畫面大小", "畫面大小：" in r and '"sh":932' in r, r[:300]); await c.close()
        c, g, n = await go("about.html", 430, 932, 873, SA); await g.evaluate("()=>{MITABS.off(true);const b=document.createElement('a');b.className='bksq';b.id='tb';b.textContent='x';document.body.append(b);const m=document.querySelector('meta[name=viewport]');window.__m=0;new MutationObserver(()=>__m++).observe(m,{attributes:true});window.__b=tb.getBoundingClientRect().bottom;" + OUT % 1000 + "document.dispatchEvent(new Event('visibilitychange'))}"); await g.wait_for_timeout(2500); ck("頁籤收起來的時候（錄影、地圖、回報問題）：只把按鍵往上推，不重新量、不重新載入", n[0] == 0 and await g.evaluate("()=>__m===0&&Math.round(__b-tb.getBoundingClientRect().bottom)===127"), n); await c.close()
        ck("沒有程式錯誤", not errs, errs[:3]); await b.close()
asyncio.run(main()); print("全部通過" if not bad else "BAD %d：%s" % (len(bad), bad)); sys.exit(bool(bad))
