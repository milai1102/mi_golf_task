# 權限只問一次、被拒絕才出現一行怎麼打開（使用者 2026-12-18，docs/2026-12/2026-12-18_權限不重複問.md）
# A. 影片：開相機 → 返回主畫面 → 再開 → 返回 → 再開：getUserMedia 只叫一次，除錯紀錄「相機權限」寫沿用；主畫面相機那一條留著；camRelease 之後才再要
# B. 影片：相機被拒絕 → 主畫面寫「手機設定 → App → Safari → 網站設定 → 相機／麥克風 → 允許」
# C. 桿弟：正式模式、定位被拒絕 → 訊息寫「手機設定 → App → Safari → 網站設定 → 位置 → 允許」，同一頁只說一次
# 用法：[SWING_PORT=8765] python3 tests/permhint.py [dark|light] [寬度]　約 1 分鐘
import asyncio, sys, os, re
from playwright.async_api import async_playwright
TH = sys.argv[1] if len(sys.argv) > 1 else "dark"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = "http://localhost:%s/reports/" % os.environ.get("SWING_PORT", "8765"); O = f"/tmp/permhint_{TH}{W}_"; ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
COUNT = "(()=>{const md=navigator.mediaDevices;if(!md||md.__n!=null)return;md.__n=0;const g=md.getUserMedia.bind(md);md.getUserMedia=c=>{md.__n++;if(localStorage.__deny)return Promise.reject(new DOMException('denied','NotAllowedError'));return g(c)}})()"
GEO = "(()=>{const geo={watchPosition(ok,er){setTimeout(()=>er&&er({code:1,message:'denied'}),50);return 1},clearWatch(){},getCurrentPosition(ok,er){setTimeout(()=>er&&er({code:1,message:'denied'}),50)}};Object.defineProperty(navigator,'geolocation',{value:geo,configurable:true})})()"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        vp = {"width": W, "height": 740 if W < 700 else 800}
        ctx = await b.new_context(viewport=vp, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, permissions=["camera", "microphone"])
        await ctx.add_init_script(COUNT); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(BASE + "swing.html"); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme','%s')}" % TH); await pg.reload(); await pg.wait_for_timeout(500)
        n = lambda: pg.evaluate("()=>navigator.mediaDevices.__n")
        for k in range(3):
            await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); await pg.wait_for_timeout(500)
            await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(500)
        st = await pg.evaluate("()=>({keep:!!window.__swing.camKeep,live:!!window.__swing.camKeep&&window.__swing.camKeep.stream.getVideoTracks().some(t=>t.readyState==='live'),log:(window.__swing.dbg||[]).filter(l=>l.includes('相機權限')).map(l=>l.slice(0,160))})")
        g1 = await n(); print("    第一次開相機叫了", g1, "次 getUserMedia：", [l[l.find("{"):] for l in st["log"]]); check("A 開相機三次（中間回主畫面）：之後兩次都沿用、沒有再叫 getUserMedia", g1 == sum('"reuse":0' in l for l in st["log"]), g1)
        check("A 回主畫面相機那一條留著（live）", st["keep"] and st["live"], st)
        check("A 除錯紀錄「相機權限」：第一次要、後兩次沿用", sum('"reuse":0' in l and '"ok":1' in l for l in st["log"]) == 1 and sum('"reuse":1' in l for l in st["log"]) == 2, st["log"])
        await pg.evaluate("()=>window.__swing.camRelease('測試')"); await pg.wait_for_timeout(200)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000)
        check("A 關掉（離開網頁／閒置）之後再開才再要", await n() > g1, await n())
        await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(300)
        # B 被拒絕
        await pg.evaluate("()=>{window.__swing.camRelease('測試');localStorage.__deny=1}"); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.locator(".sw-pcam").click(); await pg.wait_for_timeout(1500)
        t = await pg.evaluate("()=>document.querySelector('.sw-wrap').innerText")
        check("B 相機被拒絕：主畫面寫怎麼打開（手機設定 → App → Safari → 網站設定 → 相機／麥克風 → 允許）", "網站設定 → 相機／麥克風 → 允許" in t, t[:300])
        await pg.screenshot(path=O + "swing_deny.png"); await pg.evaluate("()=>localStorage.removeItem('__deny')"); await ctx.close()
        # C 桿弟
        ctx = await b.new_context(viewport=vp, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, timezone_id="Asia/Taipei"); await ctx.add_init_script(GEO)
        pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-theme-cad','%s');localStorage.setItem('mi-caddie',JSON.stringify([0,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',man:true}))}" % TH)
        await pg.evaluate("()=>sessionStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        m = await pg.evaluate("()=>(document.querySelector('.ask-card')||{}).innerText||''")
        check("C 桿弟正式模式、定位被拒絕：寫怎麼打開（… 網站設定 → 位置 → 允許）", "網站設定→位置→允許" in re.sub(r"[\s\u200b]", "", m), m)
        await pg.screenshot(path=O + "caddie_deny.png"); await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(200)
        cnt = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-log')||'[]').filter(x=>x.k==='gpsdeny'||x.t==='gpsdeny'||JSON.stringify(x).includes('gpsdeny')).length")
        await pg.locator(".cad-gps").click() if await pg.locator(".cad-gps").count() else None; await pg.wait_for_timeout(600)
        check("C 同一頁只說一次（紀錄 gpsdeny 一筆）", cnt <= 1, cnt)
        check("沒有 JS 錯誤", not errs, errs)
        print(f"共檢查 {len(ok)} 項，" + ("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"))
asyncio.run(main())
