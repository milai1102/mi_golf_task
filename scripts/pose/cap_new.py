"""姿勢研究：新的「姿勢」每一個畫面截下來，並印出每一桿算出來的結果。
    python3 scripts/pose/cap_new.py 影片 輸出資料夾 [dark|light] [寬度] [第幾桿] [cpu=N]     # 先在根目錄開 http.server 8890"""
import asyncio, os, sys, json
from playwright.async_api import async_playwright
V = sys.argv[1]; O = sys.argv[2]; TH = "dark" if "dark" in sys.argv else "light"; N = [int(a) for a in sys.argv[3:] if a.isdigit()]; W = N[0] if N else 393; KSW = N[1] if len(N) > 1 else 1; CPU = next((float(a[4:]) for a in sys.argv if a.startswith("cpu=")), 0)
os.makedirs(O, exist_ok=True); H = {360: 740, 393: 780}.get(W, 800); BASE = "http://127.0.0.1:%s/reports/" % os.environ.get("SWING_PORT", "8890")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=3 if W < 700 else 1.5, color_scheme=TH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); sh = lambda n: pg.screenshot(path=f"{O}/{n}.png")
        await pg.goto(BASE + "swing.html"); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t);localStorage.setItem('mi-lab-pose','1');localStorage.removeItem('__swing_oldpose')}", TH); await pg.reload(); await pg.wait_for_timeout(900)
        await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(500); await pg.set_input_files(".sw-impin", [V]); await pg.locator(".sw-lcard:not(.sw-limp)").wait_for(timeout=180000)
        for i in range(900):
            L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.chk)")
            if L and L[0] == 1: break
            await pg.wait_for_timeout(200)
        await pg.wait_for_timeout(700); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-tgl").wait_for(timeout=180000); await pg.wait_for_timeout(800)
        for i in range(300):
            if await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).every(x=>x.s.tj)"): break
            await pg.wait_for_timeout(500)
        if KSW > 1: await pg.locator(".sw-list button").nth(KSW - 1).click(); await pg.wait_for_timeout(700)
        await sh("01_review"); CFG = next((a[4:] for a in sys.argv if a.startswith("cfg=")), "")
        if CFG: print("cfg", await pg.evaluate("c=>{try{SWING.CFG.pose=JSON.parse(c);return 'ok'}catch(e){return String(e)}}", CFG))
        if CPU:
            cdp = await ctx.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": CPU})
        t0 = await pg.evaluate("()=>performance.now()"); await pg.locator(".sw-tgl button", has_text="姿勢").click(); await pg.wait_for_timeout(250); await sh("02_wait")
        for i in range(1200):
            if await pg.evaluate("()=>{const S=window.__swing,it=S.items[S.k];return !!it.s.po}"): break
            await pg.wait_for_timeout(100)
        t1 = await pg.evaluate("()=>performance.now()"); print("ms to first result", round(t1 - t0), "cpu", CPU)
        if CPU: await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
        await pg.wait_for_timeout(1200); await sh("03_hit")
        seek = lambda k, d=0: pg.evaluate("([k,d])=>{const S=window.__swing,v=document.querySelector('.sw-stage video');v.pause();v.currentTime=S.items[S.k].s.keys[k]+d}", [k, d])
        await seek("addr"); await pg.wait_for_timeout(1200); await sh("04_addr"); await seek("top"); await pg.wait_for_timeout(1200); await sh("05_top")
        n = await pg.locator(".sw-list button").count()
        resx = 0
        res0 = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).map(x=>{const o=x.s.po||{};return {hit:x.s.keys.hit,ok:o.ok,why:o.why,ee:o.ee,up:o.up,ott:o.ott,find:o.find,sh:o.sh,chip:!!x.s.chip}})"); print(json.dumps(res0))
        for k in range(0, min(n, 6)):
            if k == KSW - 1: continue
            await pg.locator(".sw-list button").nth(k).click()
            for i in range(900):
                if await pg.evaluate("()=>{const S=window.__swing;return !!S.items[S.k].s.po}"): break
                await pg.wait_for_timeout(200)
            await pg.wait_for_timeout(1500); await sh(f"1{k}_swing")
            if await pg.evaluate("()=>{const S=window.__swing,o=S.items[S.k].s.po;return !!(o&&o.find&&o.find.k==='ott')}"): await seek("top", 0.12); await pg.wait_for_timeout(1200); await sh(f"1{k}_swing_path")
        res = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).map(x=>{const o=x.s.po||{};return {hit:x.s.keys.hit,ok:o.ok,why:o.why,ee:o.ee,up:o.up,ott:o.ott,find:o.find,sh:o.sh,chip:!!x.s.chip}})"); print(json.dumps(res))
        await pg.locator(".sw-tgl button", has_text="姿勢").click(); await pg.wait_for_timeout(500); await sh("20_off")
        await pg.evaluate("async()=>{for(const m of await window.__swing.lib.list())await window.__swing.lib.del(m.id)}"); print("errs", errs); await b.close()
asyncio.run(main())
