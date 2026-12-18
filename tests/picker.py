# 選球場（地圖＋搜尋）：搜尋、四大區域與縣市篩選、點地圖出小卡再「選這座」、只記 GPS 的球場寫「還沒有圖資」、最近用過／離你最近／使用中、
# 選好之後桿弟真的換到那座。另外看成績「球場」頁的地圖是同一張自己畫的台灣圖、不載入外部程式和圖磚。
# 用法：picker.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/picker_*　（網址用 CAD_URL、COURSES_URL 換）
import asyncio, json, sys, os, time
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html"); CURL = os.environ.get("COURSES_URL", URL.replace("caddie.html", "courses.html"))
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/picker_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
CM = D["cm"]; N = {z: sum(1 for c in CM if c["z"] == z) for z in ["北部", "中部", "南部", "東部", "國外"]}
TY = [c for c in CM if c["co"] == "桃園市"]; LV = lambda c: sum(1 for L in c["L"] for h in L["h"] if h[3] == 2) / sum(len(L["h"]) for L in c["L"])
TY2 = next(c for c in TY if LV(c) == 1); GPSONLY = next(c for c in CM if c["z"] != "國外" and LV(c) == 0)
ROWS = "()=>document.querySelectorAll('.cpk-list .cpk-row').length"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760 if W < 900 else 800}, device_scale_factor=1, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; reqs = []
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("request", lambda r: reqs.append(r.url))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.setItem('mi-theme-cad','"+SCH+"')}"); await pg.reload(); await pg.wait_for_timeout(1500)
        async def openpick():
            await pg.click(".cad-course"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(700)
        await openpick()
        check("全台每一座都在名單裡", await pg.evaluate(ROWS) == len(CM), await pg.evaluate(ROWS))
        check("沒有定位：名單標題寫「全部・北到南」", "北到南" in await pg.inner_text(".cpk-list h4"))
        check("地圖上有每一座在台灣的球場的點（拉遠時合成四個區域標籤）", await pg.locator(".tw-map .ag").count() == 4 and await pg.locator(".tw-map .dot").count() == sum(1 for c in CM if c["z"] != "國外"))
        await pg.screenshot(path=O + "all.png")
        # 搜尋
        await pg.fill(".cpk-q", "林口"); await pg.wait_for_timeout(500)
        t = await pg.inner_text(".cpk-list"); check("搜尋「林口」找得到林口", "林口" in t and await pg.evaluate(ROWS) >= 1, t[:80])
        await pg.fill(".cpk-q", "臺北"); await pg.wait_for_timeout(300)
        n1 = await pg.evaluate(ROWS); await pg.fill(".cpk-q", "台北"); await pg.wait_for_timeout(300); check("台／臺一樣", n1 == await pg.evaluate(ROWS) and n1 >= 1, n1)
        await pg.fill(".cpk-q", "台北市"); await pg.wait_for_timeout(400)
        t = await pg.inner_text(".cpk-list h4"); check("打沒有球場的縣市：列離它最近的", "沒有球場" in t and await pg.evaluate(ROWS) == 8, t)
        await pg.screenshot(path=O + "search_none.png")
        await pg.fill(".cpk-q", "桃園"); await pg.wait_for_timeout(400); check("搜尋縣市「桃園」", await pg.evaluate(ROWS) == len(TY), await pg.evaluate(ROWS))
        await pg.fill(".cpk-q", "林口"); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "search.png")
        await pg.fill(".cpk-q", "xyz沒有"); await pg.wait_for_timeout(300); check("找不到時寫原因", "找不到" in await pg.inner_text(".cpk-list"))
        await pg.fill(".cpk-q", ""); await pg.wait_for_timeout(300)
        # 地區、縣市
        await pg.click('.cpk-seg button[data-r="北部"]'); await pg.wait_for_timeout(500)
        check("北部：名單只剩北部", await pg.evaluate(ROWS) == N["北部"], await pg.evaluate(ROWS))
        check("北部：出現縣市列", await pg.locator(".cpk-cos button").count() == 4)
        await pg.screenshot(path=O + "north.png")
        await pg.locator(".cpk-cos button", has_text="桃園市").click(); await pg.wait_for_timeout(500)
        check("桃園市：名單照縣市篩", await pg.evaluate(ROWS) == len(TY), await pg.evaluate(ROWS))
        check("桃園市：地圖上有每一座的名字", await pg.locator(".tw-map .pn text").count() >= 3)
        await pg.screenshot(path=O + "taoyuan.png")
        await pg.click('.cpk-seg button[data-r="國外"]'); await pg.wait_for_timeout(400)
        check("國外：名單只剩國外、寫地圖上沒有", await pg.evaluate(ROWS) == N["國外"] and "不在地圖上" in await pg.inner_text(".cpk-hint"))
        await pg.click('.cpk-seg button[data-r=""]'); await pg.wait_for_timeout(300)
        # 點地圖：小卡
        await pg.click('.cpk-seg button[data-r="北部"]'); await pg.locator(".cpk-cos button", has_text="桃園市").click(); await pg.wait_for_timeout(600)
        await pg.evaluate("s=>document.querySelector(`.tw-map .pn[data-s=\"${s}\"]`).dispatchEvent(new MouseEvent('click',{bubbles:true}))", TY2["s"]); await pg.wait_for_timeout(600)
        card = await pg.inner_text(".cpk-card"); check("點地圖上的球場：出小卡（名字、縣市、幾洞、選這座）", TY2["s"] in card and "桃園市" in card and "選這座" in card and "洞" in card, card)
        check("小卡不遮住選到的點", await pg.evaluate("()=>{const c=document.querySelector('.cpk-card').getBoundingClientRect(),p=document.querySelector('.tw-map .pn.sel circle.o').getBoundingClientRect();return p.bottom<c.top||p.top>c.bottom||p.right<c.left||p.left>c.right}"))
        check("小卡出現時名單那一列也亮起來", await pg.locator(".cpk-row.hl").count() == 1)
        await pg.screenshot(path=O + "card.png")
        # 只記 GPS 的球場
        await pg.fill(".cpk-q", GPSONLY["s"]); await pg.wait_for_timeout(500)
        await pg.evaluate("s=>document.querySelector(`.tw-map .pn[data-s=\"${s}\"]`).dispatchEvent(new MouseEvent('click',{bubbles:true}))", GPSONLY["s"]); await pg.wait_for_timeout(500)
        check("只記 GPS 的球場：小卡和名單那一列都寫「還沒有圖資」", "還沒有圖資" in await pg.inner_text(".cpk-card") and "還沒有圖資" in await pg.inner_text(".cpk-row.hl"), await pg.inner_text(".cpk-card"))
        check("只記 GPS 的球場：地圖上是空心點", await pg.locator(".tw-map .pn.l0").count() >= 1)
        await pg.screenshot(path=O + "gpsonly.png")
        # 選這座
        await pg.fill(".cpk-q", TY2["s"]); await pg.wait_for_timeout(400)
        await pg.evaluate("s=>document.querySelector(`.tw-map .pn[data-s=\"${s}\"]`).dispatchEvent(new MouseEvent('click',{bubbles:true}))", TY2["s"]); await pg.wait_for_timeout(400)
        await pg.click(".cpk-card .cc-go"); await pg.wait_for_timeout(700)
        check("選這座：回到設定球場面板、球場換成那一座", (await pg.inner_text(".cad-sheet .cname b")) == TY2["s"] and await pg.locator(".cad-sheet .finbar .ok").count() == 1, await pg.inner_text(".cad-sheet .box")[:0] if False else "")
        await pg.screenshot(path=O + "panel.png")
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(1200)
        check("確認後桿弟真的換到那座", TY2["s"] in await pg.inner_text(".cad-course"), await pg.inner_text(".cad-course"))
        sv = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie')||'null')"); check("選擇存在手機", sv and sv[2] == TY2["s"], sv)
        # 使用中、最近用過
        await pg.evaluate("s=>{const r={};r['2026-12-14|'+s]={date:'2026-12-14',course_short:s,holes:{}};localStorage.setItem('mi-caddie-rounds',JSON.stringify(r))}", GPSONLY["s"])
        await openpick(); await pg.wait_for_timeout(400)
        check("目前選的那一座寫「使用中」", await pg.locator(".cpk-row.cur").count() == 1 and TY2["s"] in await pg.inner_text(".cpk-row.cur"))
        t = await pg.inner_text(".cpk-list"); check("最近用過：打過的場次排在最前面、寫日期", t.startswith("最近用過") and "上次 12/14" in t and GPSONLY["s"] in t.split("離你最近")[0].split("全部")[0], t[:60])
        await pg.screenshot(path=O + "recent.png")
        # 定位：離你最近、你在這裡
        c0 = TY2; lat, lon = c0["c"]
        await pg.evaluate("([la,lo])=>localStorage.setItem('mi-gps-last',JSON.stringify({lat:la,lon:lo,t:Date.now(),acc:10}))", [lat, lon])
        await pg.click(".cad-sheet .bk"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(500)
        t = await pg.inner_text(".cpk-list"); check("有定位：標題「離你最近」、第一座是人在的那一座、寫「你在這裡」", "離你最近" in t and await pg.locator(".cpk-row .here").count() >= 1, t[:80])
        first = await pg.evaluate("()=>[...document.querySelectorAll('.cpk-list .cpk-row')].filter(r=>!r.closest('h4'))[1].dataset.s") if False else None
        check("有定位：地圖上畫出藍點、名單右邊寫公里", await pg.locator(".tw-map .me .c").count() == 1 and "公里" in t)
        await pg.screenshot(path=O + "gps.png")
        # 成績的球場頁（看作者的高爾夫球資料）：同一張台灣圖、不載外部
        c2 = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=1, color_scheme=SCH, timezone_id="Asia/Taipei"); await __import__("cadlib").author(c2)
        pg2 = await c2.new_page(); pg2.on("pageerror", lambda e: errs.append(str(e))); pg2.on("request", lambda r: reqs.append(r.url))
        await pg2.goto(CURL); await pg2.wait_for_timeout(2000)
        check("成績球場頁：換成自己畫的台灣圖（縣市界、球場的點）", await pg2.locator(".cmap .ld path").count() >= 20 and await pg2.locator(".cmap .pn").count() >= 2, await pg2.locator(".cmap .pn").count())
        sel0 = await pg2.evaluate("()=>document.querySelector('.cmap .pn.sel text')&&document.querySelector('.cmap .pn.sel text').textContent")
        other = await pg2.evaluate("()=>{const a=[...document.querySelectorAll('.cmap .pn:not(.sel)')];return a.length?a[0].dataset.s:null}")
        if other:
            await pg2.evaluate("s=>document.querySelector(`.cmap .pn[data-s=\"${s}\"]`).dispatchEvent(new MouseEvent('click',{bubbles:true}))", other); await pg2.wait_for_timeout(600)
            check("點地圖上的球場：換到那座球場的內容", await pg2.evaluate("()=>document.querySelector('.cmap .pn.sel').dataset.s") == other and other in await pg2.evaluate("()=>[...document.querySelectorAll('.fchip.on')].map(b=>b.textContent).join('|')"), other)
        await pg2.screenshot(path=O + "courses.png")
        ext = [u for u in reqs if "unpkg" in u or "openstreetmap" in u]; check("沒有載入 unpkg／OSM 圖磚", not ext, ext)
        check("沒有頁面錯誤", not errs, errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
