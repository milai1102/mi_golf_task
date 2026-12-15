"""錄影中先算軌跡的測試（traj_rec.js；使用者 2026-12-15：錄影的時間要拿來算）。
用 Chromium 的假相機播一段 1080p 的實拍（y4m），錄 N 秒、按停止：
  停止那一刻已經算好幾桿、每桿幾毫秒、錄影有沒有掉格（除錯紀錄「錄影中先算軌跡」）→ 等停止後把剩下的算完 →
  從瀏覽進回看，每一桿按「軌跡」到出現幾毫秒 → 清掉、從整個檔重算一次，兩邊的球速、起飛角、距離要一樣。
    python3 tests/swing_trajrec.py 影片.y4m 錄幾秒 至少幾桿 [--cpu 4] [--off]
--off：關掉錄影中先算（swing_cfg.tjRec false），當對照。先在專案根目錄開 python3 -m http.server 8765。"""
import asyncio, sys, json, os
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; SECS = float(sys.argv[2]); WANT = int(sys.argv[3]); CPU = float(sys.argv[sys.argv.index("--cpu") + 1]) if "--cpu" in sys.argv else 1; OFF = "--off" in sys.argv
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y4M])
        ctx = await b.new_context(viewport={"width": 393, "height": 740}, permissions=["camera"]); await ctx.add_init_script("try{localStorage.setItem('mi-swing-debug','1')}catch(e){}"); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto("http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")); await pg.evaluate("o=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__tj_noauto','1');if(location.hash!=='#x')localStorage.setItem('__tj_dbg','1');if(o)localStorage.setItem('__tj_norec','1')}", OFF); await pg.reload(); await pg.wait_for_timeout(1500)
        if CPU > 1:
            cdp = await ctx.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": CPU})
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000); await pg.wait_for_timeout(1500)
        await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(int(SECS * 1000))
        atStop = await pg.evaluate("()=>{const s=window.__swing.tjRec.state();return {n:s.n,ok:s.list.filter(x=>x.tj.done).length,off:s.off}}"); await pg.locator(".sw-rec").click()
        for i in range(600):
            await pg.wait_for_timeout(100)
            if await pg.evaluate("()=>!!window.__swing.lastClip&&!document.querySelector('.sw-lthumb em.busy')"): break
        # 停止後接著算：等到除錯紀錄不再增加（最多 90 秒）
        last = -1; same = 0
        for i in range(180):
            await pg.wait_for_timeout(500); n = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/軌跡/.test(l)).length"); same = same + 1 if n == last else 0; last = n
            if same >= 16: break
        logs = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/錄影中先算軌跡|停止後接著算|軌跡用先算好的|邊錄邊算結果|邊錄邊算先停|相機能力|影片庫存一段/.test(l))")
        await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000)
        if await pg.locator(".sw-lmodal").count(): await pg.locator(".sw-lmodal .sw-lno").click()
        await pg.locator(".sw-lcard").first.click()
        for i in range(600):
            await pg.wait_for_timeout(100)
            if await pg.evaluate("()=>window.__swing.items.length>0 && !document.querySelector('.sw-ov')"): break
        await pg.wait_for_timeout(600); n = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).length"); R = []
        get = "()=>{const S=window.__swing.items[window.__swing.k].s,t=S.tj||{};return {hit:+S.keys.hit.toFixed(2),pre:!!S.tjBall||!!(S.tj&&!S.tj.done),done:!!t.done,why:t.why,v:t.v,th:t.th,yd:t.yd,trust:t.trust,ball:!!S.ball,p0:S.ball&&S.ball.pts[0],npts:S.ball&&S.ball.pts.length}}"
        for k in range(n):
            await pg.evaluate("k=>{const b=document.querySelectorAll('.sw-list button')[k]; b&&b.click()}", k); await pg.wait_for_timeout(500)
            had = await pg.evaluate("()=>!!window.__swing.items[window.__swing.k].s.tj")
            await pg.evaluate("()=>{window.__c0=performance.now();window.__c1=0;const S=window.__swing.items[window.__swing.k].s;const iv=setInterval(()=>{if(!window.__swing.tjBusy&&(S.ball||(S.tj&&!S.tj.done))){window.__c1=performance.now();clearInterval(iv)}},10)}"); await pg.locator(".sw-acts button", has_text="軌跡").click()
            for i in range(900):
                await pg.wait_for_timeout(100)
                if await pg.evaluate("()=>window.__c1>0"): break
            a = await pg.evaluate(get); a["ms"] = await pg.evaluate("()=>Math.round(window.__c1-window.__c0)"); a["had"] = had
            if k == 0: await pg.wait_for_timeout(900); await pg.screenshot(path="/tmp/swing_trajrec_1.png")
            # 清掉，從整個檔重算
            await pg.evaluate("()=>{const S=window.__swing.items[window.__swing.k].s;S.tj=null;S.tjBall=null;S.ball=null;S.tjMsg=null;window.__c1=0;window.__c0=performance.now();const iv=setInterval(()=>{if(!window.__swing.tjBusy&&S.tj){window.__c1=performance.now();clearInterval(iv)}},10)}"); await pg.locator(".sw-acts button", has_text="軌跡").click()
            for i in range(900):
                await pg.wait_for_timeout(100)
                if await pg.evaluate("()=>window.__c1>0"): break
            print("DBG", json.dumps(await pg.evaluate("()=>{const S=window.__swing.items[window.__swing.k].s,f=d=>d&&({tA:d.tA,hit0:d.hit0+(d.tA||0),aT:d.aT+(d.tA||0),back:d.back,W:d.W,H:d.H,guess:d.guess,h:d.h,zoom:d.zoom,chip:d.chip,aR:d.aR,np:d.pose.length,pt:d.pose.map(p=>+(p.t).toFixed(3)),n:d.tabs.length,t0:d.tabs[0]+(d.tA||0),tN:d.tabs[d.tabs.length-1]+(d.tA||0),keys:null});return [f(S.tjDbg0),f(S.tjDbg),S.keys]}"))); c = await pg.evaluate(get); c["ms"] = await pg.evaluate("()=>Math.round(window.__c1-window.__c0)"); R.append((a, c)); print(k + 1, "先算", json.dumps(a, ensure_ascii=False)); print(k + 1, "重算", json.dumps(c, ensure_ascii=False), flush=True)
        await b.close()
    print("停止那一刻", atStop); [print(" ", l[:400]) for l in logs]; print("errors", errs)
    same = all(a["done"] == c["done"] and (not a["done"] or (abs(a["v"] - c["v"]) <= max(1.0, 0.1 * c["v"]) and abs(a["yd"] - c["yd"]) <= max(1.0, 0.12 * c["yd"]))) for a, c in R)
    fast = all(a["ms"] <= 1500 for a, c in R if a["had"]); pre = sum(1 for a, c in R if a["had"])
    ok = n >= WANT and not errs and same and (OFF or (pre >= 1 and fast))
    print(("全部通過" if ok else "沒過") + f"：{n} 桿，停止時已算 {atStop['n']} 桿，進回看時先算好 {pre} 桿，按軌跡到出現 {[a['ms'] for a, c in R]} ms（重算 {[c['ms'] for a, c in R]} ms），兩邊結果{'一樣' if same else '不一樣'}，CPU 慢 {CPU} 倍")
asyncio.run(main())
