"""連續錄很多段（2026-12-22：iPhone 錄到一半網頁跳掉好幾次）：python3 tests/swing_soak.py 影片.y4m [段數 6] [每段秒數 20] [兩段之間秒數 1]
一打開網頁就有一段「上次錄到一半」要救回來（先錄幾秒、重新載入），馬上開相機連錄 N 段、兩段之間只停一下，暫存區先放好幾段。
量：每一段錄影中，網頁程序多幾 MB（--gpu 用真的顯示卡，量記憶體要加）；錄影中、暫停中有沒有別的東西在跑（VideoDecoder、軌跡的 Worker、縮圖的影片、救回錄影這些背景工作）。
檢查：錄影中沒有別的解碼、沒有背景工作；每一段都進暫存區、讀得到；記憶體每多一段平均多不到 75 MB；最後救回來的那一段也在。
SWING_PORT 指定埠、SOAK_CFG 是 swing_cfg 覆寫（JSON）。--report：只印量到的，不檢查（量改版前的版本用）"""
import asyncio, json, os, sys, tempfile, threading, time, psutil
from playwright.async_api import async_playwright
A = [x for x in sys.argv[1:] if not x.startswith("--")]; Y = A[0]; N = int(A[1]) if len(A) > 1 else 6; SEC = float(A[2]) if len(A) > 2 else 20; GAP = float(A[3]) if len(A) > 3 else 1
GPU = "--gpu" in sys.argv; REP = "--report" in sys.argv; CFG = os.environ.get("SOAK_CFG", ""); URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765"); MB = 1048576; bad = []
def check(m, c, x=""):
    print(("ok   " if c else "FAIL ") + m + ("" if c else "  " + str(x)[:400]))
    if not c: bad.append(m)
# 數一數現在開著幾個解碼器、幾個 Worker（terminate 才算關）；錄影中每 100 ms 看一次
SPY = """(()=>{if(window.__spy)return;const S=window.__spy={dec:0,wk:[],mx:{dec:0,wk:0,vid:0,job:0},hits:{},n:0};const VD=window.VideoDecoder;if(VD)window.VideoDecoder=class extends VD{constructor(i){super(i);S.dec++;this.__o=1}close(){if(this.__o){this.__o=0;S.dec--}return super.close()}};
 const W=window.Worker;window.Worker=class extends W{constructor(...a){super(...a);S.wk.push(this)}terminate(){S.wk=S.wk.filter(w=>w!==this);return super.terminate()}};
 setInterval(()=>{const T=window.__swing;if(!T||!T.cam||!/^(rec|paused)$/.test(T.cam.state||''))return;S.n++;const v={dec:S.dec,wk:Math.max(0,S.wk.length-1),vid:[...document.querySelectorAll('video')].filter(v=>v.getAttribute('src')).length,job:T.hush?(T.hush.busy()?1:0):(T.recFixing?1:0)};for(const k in v){S.mx[k]=Math.max(S.mx[k],v[k]);if(v[k]>0)S.hits[k]=(S.hits[k]||0)+1}},100)})()"""
samples = []; stop = False
def sampler():
    me = psutil.Process()
    while not stop:
        t = 0
        for c in me.children(recursive=True):
            try:
                if "--type=renderer" in " ".join(c.cmdline()): t += c.memory_full_info().uss
            except Exception: pass
        samples.append((time.time(), t / MB)); time.sleep(0.3)
def peak(a, b): return round(max([m for t, m in samples if a <= t <= b] or [0]))
async def main():
    global stop
    args = ["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y] + (["--enable-gpu", "--use-angle=vulkan", "--enable-features=Vulkan", "--ignore-gpu-blocklist"] if GPU else [])
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(tempfile.mkdtemp(prefix="swsoak_"), args=args, viewport={"width": 393, "height": 740}, permissions=["camera", "microphone"])
        await ctx.add_init_script("try{localStorage.setItem('mi-swing-debug','1');" + ("" if GPU else "localStorage.setItem('__swing_delegate','CPU');") + ("localStorage.setItem('__swing_cfg',%s);" % json.dumps(CFG) if CFG else "") + "}catch(e){}" + SPY)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); await pg.goto(URL); print("版本", await pg.evaluate("()=>(document.querySelector('.pmeta')||{}).textContent.slice(0,40)"))
        # 上次錄到一半：錄 12 秒就重新載入
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=60000); await pg.wait_for_timeout(1000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(12000); await pg.reload()
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=60000); threading.Thread(target=sampler, daemon=True).start(); await pg.wait_for_timeout(1500); base = peak(time.time() - 1, time.time()); print("相機開著", base, "MB"); rows = []
        for k in range(N):
            await pg.locator(".sw-rec:not([disabled]):not(.on)").wait_for(timeout=60000); await pg.evaluate("()=>{Object.keys(__spy.mx).forEach(k=>__spy.mx[k]=0);__spy.hits={};__spy.n=0}"); t0 = time.time(); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(int(SEC * 1000)); r = await pg.evaluate("()=>({mx:__spy.mx,hits:__spy.hits,n:__spy.n})"); t1 = time.time(); await pg.locator(".sw-rec").click()
            r["mem"] = peak(t0, t1) - base; rows.append(r); print("第 %d 段 錄影中 +%d MB　同時在跑（100 ms 看一次、共 %d 次）：%s" % (k + 1, r["mem"], r["n"], json.dumps(r["hits"]) if r["hits"] else "沒有")); await pg.wait_for_timeout(int(GAP * 1000))
        for i in range(600):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("()=>!document.querySelector('.sw-lthumb em.busy')&&__swing.cam.state==='ready'"): break
        await pg.locator(".sw-camov .sw-cxl").click()
        for i in range(240):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("async()=>(await __swing.lib.list()).length") >= N + 1 and not await pg.evaluate("()=>!!(__swing.recFixing||(__swing.hush&&__swing.hush.left()))"): break
        L = await pg.evaluate("async()=>{const L=await __swing.lib.list(),o=[];for(const m of L){const f=await __swing.lib.file(m.id),s=f?await __swing.saneOf(f):null;o.push({secs:m.secs,n:m.n,mem:!!m.mem,read:!!f,sane:s&&s.ok})}return o}"); print("暫存區", json.dumps(L)); stop = True
        print("除錯紀錄裡的錯", await pg.evaluate("()=>(__swing.dbg||[]).filter(l=>/錯|失敗|ERROR|REJECT/.test(l)).map(l=>l.slice(0,160))"))
        if not REP:
            check("錄影中沒有別的東西在跑（解碼、第二個 Worker、縮圖的影片、背景工作）", not any(sum(r["hits"].values()) > 2 for r in rows), [r["hits"] for r in rows]); check("每一段都在暫存區、讀得到（含救回來的那一段）", len(L) == N + 1 and all(x["read"] and not x["mem"] and x["sane"] is not False for x in L), L)
            g = (rows[-1]["mem"] - rows[0]["mem"]) / max(1, N - 1); check("網頁程序每多錄一段多 %d MB（v493 約 90，--gpu 量的才算）" % g, g < 75, rows); check("沒有程式錯誤", not errs, errs)
        await ctx.close()
    if not REP: print("全部通過" if not bad else "沒過：%d 項" % len(bad)); sys.exit(1 if bad else 0)
asyncio.run(main())
