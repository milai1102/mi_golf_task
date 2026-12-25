import os
"""背景正在算軌跡時按下錄影，後面的存檔、回看不能卡住（2026-12-22）：python3 tests/swing_interrupt.py 影片.y4m（裡面要有揮桿）。SWING_PORT 指定埠。
原本：錄影中沒算到姿勢的那一段（手機太忙）要離開相機才檢查，「存檔中」卻一直等它，縮圖點不開；還在存的時候點縮圖也沒反應。
做法：錄一段有揮桿的，等背景開始算軌跡，在不同的時間點打斷它，每次都要排隊的做得完；最後真的再錄一段、打開回看。"""
import asyncio, sys
from playwright.async_api import async_playwright
Y = sys.argv[1]; URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765"); fails = []
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"))
    if not c: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y]); ctx = await b.new_context(viewport={"width": 393, "height": 740}, permissions=["camera", "microphone"])
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); await pg.goto(URL); await pg.evaluate("()=>localStorage.setItem('__swing_delegate','CPU')"); await pg.reload()
        await pg.locator(".sw-pcam").click(); go = pg.locator(".sw-rec"); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); await pg.wait_for_timeout(1500)
        await go.click(); await pg.wait_for_timeout(12000); await go.click()
        idle = "async ms=>{const H=window.__swing.hush,t0=performance.now();while(performance.now()-t0<ms){if(!H.left())return true;await new Promise(r=>setTimeout(r,50))}return false}"
        # 背景的軌跡開始解碼（VideoDecoder 開著）之後才打斷
        hit = await pg.evaluate("""async()=>{const D=window.VideoDecoder;window.__vd=0;const d0=D.prototype.decode;D.prototype.decode=function(c){window.__vd++;return d0.call(this,c)};const H=window.__swing.hush,t0=performance.now();while(performance.now()-t0<60000){if(H.left()&&(window.__swing.dbg||[]).some(l=>/影片庫存一段/.test(l)))return true;await new Promise(r=>setTimeout(r,20))}return false}""")
        check("背景開始做", hit)
        for w in (0, 60, 150, 300, 500, 800, 1200):
            r = await pg.evaluate("""async w=>{const H=window.__swing.hush;const v=window.__vd,t0=performance.now();while(window.__vd===v&&H.left()&&performance.now()-t0<20000)await new Promise(r=>setTimeout(r,5));if(!H.left())return 'done';await new Promise(r=>setTimeout(r,w));await H.begin(700);const k=H.busy();H.level(1);return k?'still':'cut'}""", w)
            await pg.wait_for_timeout(300)
            if r == "done": break
        check("打斷很多次之後，排隊的都做得完", await pg.evaluate(idle, 60000), await pg.evaluate("()=>[window.__swing.hush.left(),...(window.__swing.dbg||[]).slice(-8)]"))
        check("沒有靠「跳過」才過", not await pg.evaluate("()=>(window.__swing.dbg||[]).some(l=>/背景工作卡住/.test(l))"))
        # 最刁的時間點：解碼剛做完、還沒交給 Worker 算的那一刻按下錄影（解碼器一關就打斷）
        r = await pg.evaluate("""async()=>{const H=window.__swing.hush,C=VideoDecoder.prototype.close,L=await window.__swing.lib.list(),m=await window.__swing.lib.meta(L[0].id),f=await window.__swing.lib.file(m.id);let hit=0;VideoDecoder.prototype.close=function(){if(!hit&&H.busy()&&H.names()[0]==='*停止後算軌跡'&&window.__sh){hit=1;H.begin(700).then(()=>H.level(1))}return C.call(this)};window.__sh=1;const P0=Worker.prototype.postMessage;
            const D0=SWING.detect,out=[];SWING.detect=()=>({swings:[{keys:{addr:K,top:K+.7,hit:K+1,fin:K+1.6},t0:K-.5,t1:K+3}],rejected:[]});SWING.CFG.hitChk=false;SWING.CFG.emptyChk=false;SWING.CFG.addrChk=false;let K=0;
            for(K of [2,4,6,8]){hit=0;window.__swing.tjRec.after(m.id,{list:[],wait:Promise.resolve()},m.live,m.secs,null,1,()=>true,null);const t0=performance.now();await new Promise(r=>setTimeout(r,100));while(performance.now()-t0<25000&&H.left())await new Promise(r=>setTimeout(r,50));out.push([hit,H.left()]);if(H.left())break}
            SWING.detect=D0;VideoDecoder.prototype.close=C;delete SWING.CFG.hitChk;delete SWING.CFG.emptyChk;delete SWING.CFG.addrChk;return [out,(window.__swing.dbg||[]).slice(-6)]}""")
        print("    ", r[0]); check("剛解碼完就按下錄影：排隊的照樣做得完", all(x[0] == 1 and x[1] == 0 for x in r[0]), r)
        await go.click(); await pg.wait_for_timeout(5000); await go.click(); await pg.wait_for_timeout(60)
        await pg.locator(".sw-lthumb").click(no_wait_after=True)
        try: await pg.locator(".sw-acts").wait_for(timeout=60000); v = True
        except Exception: v = False
        check("停止之後馬上點縮圖：存好就自己打開", v); await pg.evaluate(idle, 60000); check("再錄的那一段有存好", await pg.evaluate("async()=>(await window.__swing.lib.list()).length") == 2, await pg.evaluate("async()=>[window.__swing.hush.lvl(),window.__swing.hush.names(),(await window.__swing.lib.list()).length,window.__swing.cam,...(window.__swing.dbg||[]).slice(-30)]")) if False else None
        # 手機太忙、邊錄邊算整段放棄（沒有姿勢）：檢查要等離開相機才做，但「存檔中」不能一直等它，縮圖要點得開
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); await pg.wait_for_timeout(1000); await pg.evaluate("()=>{SWING.CFG.live=false}"); await go.click(); await pg.wait_for_timeout(5000); await go.click(); await pg.wait_for_timeout(4000)
        bz = await pg.locator(".sw-lthumb em.busy").count(); await pg.locator(".sw-lthumb").click(no_wait_after=True)
        try: await pg.locator(".sw-acts").wait_for(timeout=60000); v = True
        except Exception: v = False
        L = await pg.evaluate("async()=>{const l=await window.__swing.lib.list();return [l.length,l.findIndex(m=>m.id===window.__swing.libCur),!!(await window.__swing.lib.meta(l[0].id)).live]}"); check("錄影中沒算到姿勢的那一段：存好、點得開", not bz and v and L[:2] == [3, 0] and not L[2], (bz, v, L))
        # 保險：有一件真的永遠不回來，後面的照樣做
        r = await pg.evaluate("""async()=>{const H=window.__swing.hush;H.job('壞的',1,1,()=>new Promise(()=>{})).catch(()=>{});await new Promise(r=>setTimeout(r,200));await H.begin(300);H.level(1);const t0=performance.now();const v=await Promise.race([H.job('後面的',1,9,async()=>1),new Promise(r=>setTimeout(()=>r(0),40000))]);return [v,Math.round(performance.now()-t0)]}""")
        check("一件永遠不回來的：跳過、後面的照做", r[0] == 1, r); check("沒有程式錯誤", not errs, errs); await b.close()
    print("全部通過" if not fails else f"失敗 {fails}")
asyncio.run(main())
