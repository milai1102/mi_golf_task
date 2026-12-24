"""姿勢研究：把「實驗室 → 揮桿姿勢分析」現在的每一個畫面截下來（v520 的樣子）。
    python3 scripts/pose/cap_old.py 影片 輸出資料夾 [dark|light] [寬度] [第幾桿]     # 先在根目錄開 http.server 8890"""
import asyncio, os, re, sys
from playwright.async_api import async_playwright
V = sys.argv[1]; O = sys.argv[2]; TH = "dark" if "dark" in sys.argv else "light"; N = [int(a) for a in sys.argv[3:] if a.isdigit()]; W = N[0] if N else 393; KSW = N[1] if len(N) > 1 else 1
os.makedirs(O, exist_ok=True); H = 780 if W < 700 else 800; BASE = "http://127.0.0.1:%s/reports/" % os.environ.get("SWING_PORT", "8890")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=3 if W < 700 else 1.5, color_scheme=TH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); sh = lambda n: pg.screenshot(path=f"{O}/{n}.png")
        await pg.goto(BASE + "swing.html"); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t);localStorage.setItem('mi-lab-pose','1');localStorage.setItem('__swing_oldpose','1')}", TH); await pg.reload(); await pg.wait_for_timeout(900)
        await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(500); await pg.set_input_files(".sw-impin", [V]); await pg.locator(".sw-lcard:not(.sw-limp)").wait_for(timeout=180000)
        for i in range(900):
            L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.chk)")
            if L and L[0] == 1: break
            await pg.wait_for_timeout(200)
        await pg.wait_for_timeout(700); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-tgl").wait_for(timeout=180000); await pg.wait_for_timeout(800)
        for i in range(300):
            if await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).every(x=>x.s.tj)"): break
            await pg.wait_for_timeout(500)
        if KSW > 1: await pg.locator(".sw-list button").nth(KSW).click(); await pg.wait_for_timeout(700)
        seek = lambda k, d=0: pg.evaluate("([k,d])=>{const S=window.__swing,v=document.querySelector('.sw-stage video');v.pause();v.currentTime=S.items[S.k].s.keys[k]+d}", [k, d])
        tg = lambda t: pg.locator(".sw-tgl button", has_text=t).click()
        await seek("hit", 1.0); await pg.wait_for_timeout(1000); await sh("01_review")
        await tg("骨架"); await seek("top"); await pg.wait_for_timeout(1500); await sh("02_skel"); await tg("骨架")
        await tg("分析"); await pg.wait_for_timeout(1500); await sh("03_busy")
        for i in range(400):
            if not await pg.evaluate("()=>window.__swing.bgBusy()"): break
            await pg.wait_for_timeout(500)
        await seek("take", 0.3); await pg.wait_for_timeout(1200); await sh("04_plane")
        for n, k in (("05", "站姿"), ("06", "起桿"), ("07", "頂點"), ("08", "擊球"), ("09", "收桿")):
            await pg.locator(".sw-keys button", has_text=k).click(); await pg.wait_for_timeout(1300); await sh(f"{n}_{k}")
        print(await pg.evaluate("()=>JSON.stringify(window.__swing.items.filter(x=>!x.whole).map(x=>[x.s.keys,x.s.m]))"))
        if W < 900:
            await pg.locator(".sw-keys .more").click(); await pg.wait_for_timeout(600); await sh("10_detail")
            hh = await pg.evaluate("()=>{const e=document.querySelector('.sw-full');return [e.scrollHeight,e.clientHeight]}"); k = 0
            while (k + 1) * hh[1] * 0.85 < hh[0] and k < 5:
                k += 1; await pg.evaluate("y=>{document.querySelector('.sw-full').scrollTop=y}", k * hh[1] * 0.85); await pg.wait_for_timeout(300)
                if k == 1: await pg.evaluate("()=>document.querySelectorAll('.sw-full details').forEach(d=>d.open=true)")
                await sh(f"1{k}_detail")
            await pg.locator(".sw-keys .more").click(); await pg.wait_for_timeout(400)
        else:
            await pg.evaluate("()=>document.querySelectorAll('details.sw-num').forEach(d=>d.open=true)"); await pg.wait_for_timeout(300); await sh("10_detail")
        await tg("頻閃"); await pg.wait_for_timeout(9000)
        for i in range(120):
            if await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');return v.paused&&!document.querySelector('.sw-busy')}"): break
            await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(2500); await sh("20_strobe"); await tg("頻閃")
        await pg.evaluate("async()=>{for(const m of await window.__swing.lib.list())await window.__swing.lib.del(m.id)}"); print("errs", errs); await b.close()
asyncio.run(main())
