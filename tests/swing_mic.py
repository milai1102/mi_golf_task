import os
"""沿用的麥克風錄不到（2026-12-22，docs/2026-12/2026-12-22_沿用的麥克風錄不到.md）。
假相機＋假的 MediaRecorder：麥克風寫著 live、錄影機在錄，可是一塊資料都不交（window.__dead＝接下來幾次錄影是壞的）。

    SWING_PORT=8765 python3 tests/swing_mic.py

A. 沿用相機的第二段：錄之前一定換一條新的麥克風（原本寫 live 就直接用）
B. 開始錄之後沒有資料：4 秒左右自己重開相機、重新開始錄，存得下來
C. 重開也沒有：停下來，寫「這一段沒有錄到，請再按一次」；再按就先重開相機，錄得到
D. 要不到麥克風：只錄畫面，照樣錄得到
"""
import asyncio
from playwright.async_api import async_playwright
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765"); fails = []
SHIM = """(()=>{const G=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);window.__g=[];window.__dead=0;navigator.mediaDevices.getUserMedia=c=>{window.__g.push((c.video?'v':'')+(c.audio?'a':''));if(window.__nomic&&!c.video)return Promise.reject(new DOMException('x','NotFoundError'));return G(c)};
const M=window.MediaRecorder;window.MediaRecorder=class extends M{constructor(s,o){super(s,o);this.__d=window.__dead>0;if(this.__d)window.__dead--;window.__mic=s.getAudioTracks().map(t=>t.id).join();}set ondataavailable(f){super.ondataavailable=f&&(e=>{if(!this.__d)f(e)})}get ondataavailable(){return super.ondataavailable}}})()"""
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]); ctx = await b.new_context(viewport={"width": 393, "height": 740}, permissions=["camera", "microphone"]); await ctx.add_init_script(SHIM)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); await pg.goto(URL); await pg.evaluate("()=>localStorage.setItem('__swing_delegate','CPU')"); await pg.reload()
        go = pg.locator(".sw-rec"); txt = lambda: pg.locator(".sw-camov .sw-txt").text_content(); log = lambda k: pg.evaluate("k=>(window.__swing.dbg||[]).filter(l=>l.includes(k))", k); g = lambda: pg.evaluate("()=>window.__g.slice()"); mic = lambda: pg.evaluate("()=>window.__mic")
        async def cam(): await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); await pg.wait_for_timeout(1200)
        async def stop():
            await go.click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=15000)
            for _ in range(80):
                await pg.wait_for_timeout(500)
                if not await pg.locator(".sw-lthumb em.busy").count(): break
        clips = lambda: pg.evaluate("async()=>(await window.__swing.lib.list()).length")
        await cam(); await go.click(); await pg.wait_for_timeout(5000); m1 = await mic(); g1 = await g(); await stop(); n1 = await clips()
        check("A 剛開的相機第一段：直接用、不多要一次麥克風", "a" not in g1 and n1 == 1, (g1, n1))
        await go.click(); await pg.wait_for_timeout(5000); m2 = await mic(); l = await log("錄影聲音"); await stop(); n2 = await clips()
        check("A 第二段：麥克風寫 live 也換一條新的，錄得到", m2 and m2 != m1 and '"was":"live","fix":1' in l[-1] and n2 == 2, (m1, m2, l[-1:], n2))
        await pg.evaluate("()=>{window.__dead=1}"); k = len(await g()); await go.click(); await pg.wait_for_timeout(5200); t = await txt(); await pg.wait_for_timeout(5000); g2 = (await g())[k:]; on = await go.get_attribute("class"); ag = await log('"again":1')
        check("B 沒有資料：自己重開相機、重新開始錄", "va" in g2 and "on" in on.split() and len(ag) == 1, (g2, on, ag, t)); await stop(); n3 = await clips(); check("B 重新錄的那一段存進暫存區", n3 == 3, n3)
        await pg.evaluate("()=>{window.__dead=2}"); await go.click()
        for _ in range(60):
            await pg.wait_for_timeout(500); t = await txt()
            if "沒有錄到" in t: break
        await pg.wait_for_timeout(9000); t = await txt(); vis = await pg.locator(".sw-camov .sw-txt").is_visible(); await pg.screenshot(path="/tmp/swing_mic_fail.png")
        check("C 重開也沒有：停下來、字一直留著", "這一段沒有錄到" in t and vis and "on" not in (await go.get_attribute("class")).split(), t)
        k = len(await g()); await go.click(); await pg.wait_for_timeout(6500); g3 = (await g())[k:]; await stop(); n4 = await clips(); check("C 再按一次：先重開相機，錄得到", g3[:1] == ["va"] and n4 == 4, (g3, n4))
        await pg.evaluate("()=>window.__swing.cam&&[...document.querySelectorAll('video')].forEach(v=>v.srcObject&&v.srcObject.getVideoTracks().forEach(t=>t.stop()))"); await go.click(); await pg.wait_for_timeout(8000); mA = await mic(); await stop(); await go.click(); await pg.wait_for_timeout(5000); mB = await mic(); await stop(); l = await log("錄影聲音"); check("C 錄影前自己重開過相機：再下一段照樣換新的麥克風", mA and mB and mA != mB and '"fix":1' in l[-1], (mA, mB, l[-2:]))
        n4 = await clips()
        await pg.evaluate("()=>{window.__nomic=1}"); await go.click(); await pg.wait_for_timeout(6000); inf = await pg.locator(".sw-camov small").text_content(); await stop(); n5 = await clips(); lg = await pg.evaluate("()=>MILOG.text()"); check("D 要不到麥克風：只錄畫面，畫面上不寫、除錯紀錄有原因", n5 == n4 + 1 and "沒有聲音" not in inf and "錄影聲音" in lg and '"ok":false' in lg, (n5, inf))
        [print("   ",x[:230]) for x in await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/錄影|相機權限|相機自檢|影片庫/.test(l))")] if fails else 0; check("沒有程式錯誤", not errs, errs); await b.close()
    print("全部通過" if not fails else f"失敗 {len(fails)}：{fails}")
asyncio.run(main())
