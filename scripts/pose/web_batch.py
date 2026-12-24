"""姿勢研究：用網頁（實驗室的「姿勢」）整批跑影片，把每一桿算出來的結果倒出來，和離線的、人工標的比。
    python3 scripts/pose/web_batch.py 清單.txt 輸出.jsonl [第幾份/共幾份] [cpu=N]     # 清單一行一支影片；先在根目錄開 http.server 8890"""
import asyncio, os, sys, json, time
from playwright.async_api import async_playwright
L = [l.strip() for l in open(sys.argv[1]) if l.strip()]; OUT = sys.argv[2]; part, parts = (map(int, sys.argv[3].split("/")) if len(sys.argv) > 3 and "/" in sys.argv[3] else (0, 1)); CPU = next((float(a[4:]) for a in sys.argv if a.startswith("cpu=")), 0)
BASE = "http://127.0.0.1:%s/reports/" % os.environ.get("SWING_PORT", "8890"); done = set(json.loads(l)["video"] for l in open(OUT)) if os.path.exists(OUT) else set()
async def one(b, V):
    ctx = await b.new_context(viewport={"width": 393, "height": 780}, device_scale_factor=2); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        await pg.goto(BASE + "swing.html"); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-lab-pose','1');localStorage.removeItem('__swing_oldpose')}"); await pg.reload(); await pg.wait_for_timeout(900)
        await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(500); await pg.set_input_files(".sw-impin", [V]); await pg.locator(".sw-lcard:not(.sw-limp)").wait_for(timeout=240000)
        for i in range(1500):
            X = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.chk)")
            if X and X[0] == 1: break
            await pg.wait_for_timeout(200)
        await pg.wait_for_timeout(500); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-tgl").wait_for(timeout=240000); await pg.wait_for_timeout(1500)
        if CPU: cdp = await ctx.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": CPU})
        if await pg.locator(".sw-tgl button", has_text="姿勢").is_disabled(): return {"video": V, "swings": [], "note": "whole"}
        t0 = time.time(); await pg.locator(".sw-tgl button", has_text="姿勢").click(); first = None
        n = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).length")
        for k in range(n):
            await pg.locator(".sw-list button").nth(k).click()
            for i in range(900):
                if await pg.evaluate("()=>{const S=window.__swing;return !!S.items[S.k].s.po}"): break
                await pg.wait_for_timeout(200)
            if first is None: first = time.time() - t0
        res = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).map(x=>{const o=x.s.po||{},s=x.s;return {keys:s.keys,ok:o.ok,why:o.why,ee:o.ee,up:o.up,ott:o.ott,find:o.find,sh:o.sh,chip:!!s.chip,ms:o.ms,tmk:s.tm&&s.tm.keys}})")
        return {"video": V, "swings": res, "first_s": first, "all_s": time.time() - t0, "errs": errs}
    finally:
        try: await pg.evaluate("async()=>{for(const m of await window.__swing.lib.list())await window.__swing.lib.del(m.id)}")
        except Exception: pass
        await ctx.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"])
        for V in L[part::parts]:
            if V in done: continue
            try: r = await asyncio.wait_for(one(b, V), 900)
            except Exception as e: r = {"video": V, "swings": [], "note": "EXC " + str(e)[:200]}
            open(OUT, "a").write(json.dumps(r) + "\n"); print(os.path.basename(V), len(r["swings"]), r.get("first_s"), r.get("note", ""), flush=True)
        await b.close()
asyncio.run(main())
