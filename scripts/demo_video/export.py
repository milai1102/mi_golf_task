"""範例影片的第二步（docs/2026-12/2026-12-21_範例影片.md）。要先在 repo 根目錄開 python3 -m http.server。python3 export.py 來源影片 輸出檔(不含副檔名)：在 swing.html 開影片、等軌跡算完、開著軌跡存「全部 N 桿」，把 lastFile 存下來"""
import asyncio, base64, json, os, sys, time
from playwright.async_api import async_playwright
src, out = sys.argv[1], sys.argv[2]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"])
        pg = await (await b.new_context(viewport={"width": 393, "height": 760})).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto("http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU')}"); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.set_input_files(".sw-wrap input[type=file]", src); await pg.locator(".sw-cf .sw-save").wait_for(timeout=60000); await pg.locator(".sw-cf .sw-save").click()
        for i in range(900):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("()=>window.__swing.items.length>0 && !document.querySelector('.sw-ov')"): break
        t0 = time.time()
        for i in range(1200):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).every(x=>x.s.tj)"): break
        info = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).map(x=>({hit:+x.s.keys.hit.toFixed(2),t0:+x.s.t0.toFixed(2),t1:+x.s.t1.toFixed(2),tj:x.s.tj&&{trust:x.s.tj.trust,method:x.s.tj.method,yd:x.s.tj.yd,v:x.s.tj.v,th:x.s.tj.th,az:x.s.tj.az,why:x.s.tj.why,chip:x.s.tj.chip,sib:x.s.tj.sib||null,tilt:x.s.tilt}}))")
        print("桿數", len(info), "軌跡算完 %.0f 秒" % (time.time() - t0)); [print(json.dumps(x, ensure_ascii=False)) for x in info]
        print("tjOn", await pg.evaluate("()=>window.__swing.tjOn"))
        if "--noexp" in sys.argv or not info:
            print(json.dumps(await pg.evaluate("()=>({rej:(window.__swing.vids[0]||{}).rejected, log:window.__swing.milog.lines().filter(l=>/揮桿|空揮|切球|分析|掃描|找/.test(l)).slice(-40)})"), ensure_ascii=False)[:6000]); await b.close(); return
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300)
        await pg.locator(".sw-menu.sw-modal button", has_text="全部").click(); t0 = time.time()
        for i in range(1200):
            await pg.wait_for_timeout(500)
            if await pg.locator(".sw-ov .sw-save").count() or await pg.evaluate("()=>!!window.__swing.lastFile"): break
        await pg.wait_for_timeout(1000)
        ex = await pg.evaluate("()=>window.__swing.lastExport"); print("export %.0f 秒" % (time.time() - t0), json.dumps(ex, ensure_ascii=False))
        nm = await pg.evaluate("()=>window.__swing.lastFile.name"); b64 = await pg.evaluate("async()=>{const b=await window.__swing.lastFile.arrayBuffer();let s='';const u=new Uint8Array(b);for(let i=0;i<u.length;i+=0x8000)s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));return btoa(s)}")
        path = out + "." + nm.split(".")[-1]; open(path, "wb").write(base64.b64decode(b64)); print("saved", path, nm)
        print("errors", errs); await b.close()
asyncio.run(main())
