"""錄影、停止、存進影片庫的記憶體（2026-12-16：iPhone 按停止網頁被系統關掉，要找真正的原因）。
量的是 Chromium 每一個程序的 USS（只算它自己的、不重複算共用的），每 0.3 秒一次，分成：
  page＝網頁的程序（畫面、JS、Worker、解碼都在這裡）、browser＝瀏覽器本體（Chrome 把 Blob 放在這裡）、gpu、其他。
兩種量法：
  1. 假相機實錄：python3 tests/swing_mem.py rec 影片.y4m 秒數 [--cfg '{"live":false}'] [--norec]
     開相機錄 N 秒 → 停止 → 等存進影片庫、停止後的軌跡算完。分成「錄影中」「停止到存好」「之後」三段，各列最高。
     --norec：關掉錄影中先算軌跡；--cfg：swing_cfg 覆寫（例如關掉邊錄邊算 {"live":false}）。
     --disk：存進去的寫到硬碟（一般的使用者資料夾）；不加是 Playwright 的無痕模式，IndexedDB、OPFS 都在瀏覽器程序的記憶體裡（「瀏覽器」那一欄會包含存進去的檔）。
     --gpu：用真的顯示卡（沒有的話 Chromium 用軟體畫，網頁從相機取格就固定多約 500 MB，手機不會這樣）。
     --pause 錄,停：每錄幾秒就按暫停、停幾秒再繼續（一段錄好幾個人，2026-12-18）；秒數只算錄的時間。--max 秒：swing_cfg.camMax（預設照網頁）。
  2. 直接餵停止那一段：python3 tests/swing_mem.py stop 分段的錄影.mp4（檔案要放在網站根目錄、叫 __src.mp4，例如 ln -s 檔案 __src.mp4；做測試檔：
     ffmpeg -f lavfi -i "testsrc2=s=1080x1920:r=30,noise=alls=40:allf=t" -f lavfi -i sine -t 75 -c:v libx264 -preset ultrafast -b:v 30M -minrate 30M -maxrate 30M -bufsize 15M -g 30 -c:a aac -movflags frag_keyframe+empty_moov+default_base_moof frag75.mp4）
     把檔案切成每秒一塊放進記憶體（和 MediaRecorder 一樣），交給影片庫存（LIB.add：重排、剪接、寫 IndexedDB、縮圖），量最高。
SWING_PORT 指定網站的埠（預設 8765），SWING_PAGE 指定頁面（預設 swing.html，改版前後比較時放另一份）。結果多印一行 JSON 方便貼進開發紀錄。"""
import asyncio, sys, os, json, time, threading, psutil
from playwright.async_api import async_playwright
MODE = sys.argv[1]; SRC = sys.argv[2]; SECS = float(sys.argv[3]) if MODE == "rec" and len(sys.argv) > 3 else 0
GPU = "--gpu" in sys.argv; CFG = sys.argv[sys.argv.index("--cfg") + 1] if "--cfg" in sys.argv else ""; NOREC = "--norec" in sys.argv; DISK = "--disk" in sys.argv; IDLE = "--idle" in sys.argv; JS = sys.argv[sys.argv.index("--js") + 1] if "--js" in sys.argv else ""
PZ = [float(x) for x in sys.argv[sys.argv.index("--pause") + 1].split(",")] if "--pause" in sys.argv else None
if "--max" in sys.argv:
    _c = json.loads(CFG) if CFG else {}; _c["camMax"] = float(sys.argv[sys.argv.index("--max") + 1]); CFG = json.dumps(_c)
URL = "http://localhost:%s/reports/%s" % (os.environ.get("SWING_PORT", "8765"), os.environ.get("SWING_PAGE", "swing.html"))
MB = 1048576

def procs():
    me = psutil.Process(); out = []
    for c in me.children(recursive=True):
        try:
            if "chrom" not in c.name().lower() and "headless" not in c.name().lower(): continue
            cl = " ".join(c.cmdline()); t = "browser"
            if "--type=renderer" in cl: t = "page"
            elif "--type=gpu-process" in cl: t = "gpu"
            elif "--type=" in cl: t = "other"
            out.append((c, t))
        except Exception: pass
    return out

samples = []; stop_flag = False
def sampler():
    while not stop_flag:
        row = {"t": time.time(), "page": 0, "browser": 0, "gpu": 0, "other": 0}
        for c, t in procs():
            try: row[t] += c.memory_full_info().uss
            except Exception: pass
        row["all"] = row["page"] + row["browser"] + row["gpu"] + row["other"]; samples.append(row); time.sleep(0.3)

def peak(a, b, base=None):
    s = [x for x in samples if a <= x["t"] <= b]
    if not s: return {}
    o = {k: round(max(x[k] for x in s) / MB) for k in ("page", "browser", "gpu", "other", "all")}
    if base: o["+all"] = o["all"] - base["all"]; o["+page"] = o["page"] - base["page"]; o["+browser"] = o["browser"] - base["browser"]
    return o

async def main():
    global stop_flag
    args = ["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--enable-precise-memory-info", "--js-flags=--expose-gc"]
    # --gpu：用真的顯示卡（2026-12-18）。沒有顯示卡時 Chromium 用軟體畫，網頁只要從相機的畫面取格（drawImage、VideoFrame、createImageBitmap 都一樣）就多佔約 500 MB、
    # 和取幾格、畫面多大、錄多久都無關；手機都有 GPU，所以量手機的情況要加 --gpu（姿勢模型也照手機用 GPU）
    if GPU: args += ["--enable-gpu", "--use-angle=vulkan", "--enable-features=Vulkan", "--ignore-gpu-blocklist"]
    if MODE == "rec": args.append("--use-file-for-fake-video-capture=" + SRC)
    async with async_playwright() as p:
        if DISK:
            # Playwright 的 new_context 是無痕的：IndexedDB、OPFS 都放在瀏覽器程序的記憶體裡，量出來的「瀏覽器」那一欄會把存進去的檔也算進去（2026-12-18）。
            # --disk 用一般的使用者資料夾（存進去的寫到硬碟），和手機上一樣
            import tempfile; ud = tempfile.mkdtemp(prefix="swmem_"); ctx = await p.chromium.launch_persistent_context(ud, args=args, viewport={"width": 393, "height": 740}, permissions=["camera", "microphone"]); b = ctx
        else:
            b = await p.chromium.launch(args=args); ctx = await b.new_context(viewport={"width": 393, "height": 740}, permissions=["camera", "microphone"])
        await ctx.add_init_script("try{localStorage.setItem('mi-swing-debug','1')}catch(e){}"); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.evaluate("o=>{" + ("localStorage.removeItem('__swing_delegate');" if GPU else "localStorage.setItem('__swing_delegate','CPU');") + "localStorage.setItem('__tj_noauto','1');o.cfg?localStorage.setItem('__swing_cfg',o.cfg):localStorage.removeItem('__swing_cfg');o.norec?localStorage.setItem('__tj_norec','1'):localStorage.removeItem('__tj_norec');return Promise.all(['mi-swing-lib','mi-swing-rec'].map(n=>new Promise(r=>{const q=indexedDB.deleteDatabase(n);q.onsuccess=q.onerror=q.onblocked=()=>r()})))}", {"cfg": CFG, "norec": NOREC})
        await pg.reload(); await pg.wait_for_timeout(2000)
        th = threading.Thread(target=sampler, daemon=True); th.start(); await pg.wait_for_timeout(1500)
        T = {}; R = {}
        if MODE == "rec":
            await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000); await pg.wait_for_timeout(2500)
            if JS: await pg.evaluate(JS)
            cdp = await ctx.new_cdp_session(pg); await cdp.send("Performance.enable"); heap = []
            async def hp():
                m = {x["name"]: x["value"] for x in (await cdp.send("Performance.getMetrics"))["metrics"]}; return round(m.get("JSHeapUsedSize", 0) / MB)
            T["cam"] = time.time()
            if not IDLE: await pg.locator(".sw-rec").click()
            T["rec"] = time.time()
            R["暫停"] = []
            for k in range(int(SECS)):
                await pg.wait_for_timeout(1000)
                if k % 10 == 9: heap.append(await hp())
                if PZ and (k + 1) % int(PZ[0]) == 0 and k + 1 < int(SECS):
                    t1 = time.time(); await pg.locator(".sw-pz").click(); await pg.wait_for_timeout(int(PZ[1] * 1000)); await pg.locator(".sw-rec").click(); R["暫停"].append(peak(t1, time.time()).get("page"))
            R["JS heap 每10秒"] = heap
            if IDLE:
                T["stop"] = time.time(); await pg.evaluate("()=>{if(window.gc)gc()}"); await pg.wait_for_timeout(3000); R["base(相機開著)"] = base = peak(T["cam"] - 1.2, T["cam"]); R["相機開著不錄"] = peak(T["rec"], T["stop"], base); R["gc 之後"] = peak(T["stop"] + 1.5, T["stop"] + 3, base); R["每10秒"] = [peak(T["rec"] + k, T["rec"] + k + 10, base).get("+page") for k in range(0, int(SECS), 10)]
                stop_flag = True; th.join(); print("JSON", json.dumps(R, ensure_ascii=False)); await b.close(); return
            T["stop"] = time.time(); await pg.locator(".sw-rec").click()
            for i in range(1200):
                await pg.wait_for_timeout(100)
                if await pg.evaluate("()=>!!window.__swing.lastClip&&!document.querySelector('.sw-lthumb em.busy')"): break
            T["stored"] = time.time(); last = -1; same = 0
            for i in range(240):
                await pg.wait_for_timeout(500); n = await pg.evaluate("()=>(window.__swing.dbg||[]).length"); same = same + 1 if n == last else 0; last = n
                if same >= 16: break
            T["idle"] = time.time(); await pg.evaluate("()=>{if(window.gc)gc()}"); await pg.wait_for_timeout(3000); T["gc"] = time.time(); R["JS heap gc 之後"] = await hp()
            R["log"] = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/錄影中先算軌跡|停止後接著算|邊錄邊算結果|影片庫存一段|重建影片|停止到可再錄|錄影停止|錄影寫進檔案|錄影檔清掉|放掉單張模型|drop|影片庫讀檔失敗|影片庫的檔內容不對/.test(l)).map(l=>l.slice(0,220))")
            base = peak(T["cam"] - 1.2, T["rec"]); R["base(相機開著)"] = base
            R["錄影中"] = peak(T["rec"], T["stop"], base); R["停止到存好"] = peak(T["stop"], T["stored"], base); R["之後"] = peak(T["stored"], T["idle"], base); R["gc 之後"] = peak(T["gc"] - 1.5, T["gc"], base)
            R["秒"] = {"錄": round(T["stop"] - T["rec"], 1), "停止到存好": round(T["stored"] - T["stop"], 1), "之後": round(T["idle"] - T["stored"], 1)}
            # 錄影中每一段時間的最高（看是不是越錄越高＝整段留在記憶體）
            R["錄影中每10秒"] = [peak(T["rec"] + k, T["rec"] + k + 10, base).get("+page") for k in range(0, int(SECS), 10)]
        else:
            T["load0"] = time.time()
            info = await pg.evaluate("""async()=>{const r=await fetch(new URL('../__src.mp4',location.href));const ab=await r.arrayBuffer();const u=new Uint8Array(ab);const parts=[];let p=0;
              while(p+8<=u.length){let sz=((u[p]<<24)|(u[p+1]<<16)|(u[p+2]<<8)|u[p+3])>>>0;const t=String.fromCharCode(u[p+4],u[p+5],u[p+6],u[p+7]);if(sz<8)break;parts.push([p,sz,t]);p+=sz}
              const chunks=[];let s=0;for(const [a,z,t] of parts){if(t==='moof'&&a>s){chunks.push(new Blob([u.slice(s,a)]));s=a}}chunks.push(new Blob([u.slice(s)]));window.__chunks=chunks;return {n:chunks.length,size:u.length}}""")
            await pg.evaluate("()=>new Promise(r=>setTimeout(r,3000))"); await pg.evaluate("()=>{if(window.gc)gc()}"); await pg.wait_for_timeout(4000)
            T["ready"] = time.time(); base = peak(T["ready"] - 1, T["ready"])
            T["add0"] = time.time()
            m = await pg.evaluate("async()=>{const ST=window.__swing,f=new File([new Blob(window.__chunks,{type:'video/mp4'})],'camera_x.mp4',{type:'video/mp4'});window.__chunks=null;const t0=performance.now();const m=await ST.lib.add({file:f,when:Date.now(),secs:75,zoom:1,cuts:[],live:null,fps:30,pf:null});return {ms:Math.round(performance.now()-t0),size:m.size,thumb:!!m.thumb,mem:!!m.mem}}")
            T["add1"] = time.time(); await pg.wait_for_timeout(3000)
            R["檔案"] = info; R["結果"] = m; R["base(一段錄影在記憶體)"] = base; R["停止到存好"] = peak(T["add0"], T["add1"] + 3, base)
            R["log"] = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/影片庫存一段|重建影片/.test(l)).map(l=>l.slice(0,220))")
        stop_flag = True; th.join()
        R["errs"] = errs
        for k, v in R.items(): print(k, ":", json.dumps(v, ensure_ascii=False) if not isinstance(v, list) else "")
        for l in R.get("log", []): print("   ", l)
        print("JSON", json.dumps({k: v for k, v in R.items() if k != "log"}, ensure_ascii=False))
        await b.close()
asyncio.run(main())
