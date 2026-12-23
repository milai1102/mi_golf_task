"""整組揮桿測試影片跑一遍（使用者 2026-12-12 15:47、17:13：演算法一改，資料夾裡全部的影片都要驗證過）。

資料夾照球桿分（data/swing/<club>/影片，club = driver／hybrid／iron／chip／mixed／noball；chip 是 50 碼以內（含挖起桿）；檔名「情況__原檔名」，例如 night_range_behind__IMG_9711、bad_ 開頭是品質差、應該不判斷的；noball 是空揮、室內沒有球的影片：揮桿要找得到、球一條線都不能畫），影片不進版控。
瀏覽器（headless Chromium）跑的是網站上同一套找揮桿、找球的程式；影片先用 build_acc.sh 換成 H.264（Chromium 解不了 HEVC；解析度、格數照原檔）。

用法（repo 根目錄；本機網頁伺服器由程式自己開、跑完自己關，見 local_server.py）：
  python3 scripts/ball_model/eval_set.py 影片資料夾 輸出資料夾 [--only 名稱片段] [--dirs iron,hybrid] [--cpu 4] [--gatelog] [--jobs N]
每段影片寫一個 <club>__<名稱>.json（和 dump_tracks.py 同格式，多 club、log），已經有的跳過（要重跑就刪掉）。
接著 python3 scripts/ball_model/eval_report.py 輸出資料夾 產生報告。"""
import asyncio, json, os, sys, time
from playwright.async_api import async_playwright
from local_server import serve, browser_channel

EXT = (".mp4", ".mov", ".webm", ".m4v")


def videos(root, only=None, clubs=None):
    for club in sorted(os.listdir(root)):
        if clubs and club not in clubs:
            continue
        d = os.path.join(root, club)
        if club.startswith(".") or not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(EXT) and not f.startswith(".") and (not only or only in f):
                yield club, os.path.join(d, f)


GRAB = """()=>({w:window.__swing.video?window.__swing.video.videoWidth:0,h:window.__swing.video?window.__swing.video.videoHeight:0,
 dur:window.__swing.video?window.__swing.video.duration:0,
 swings:window.__swing.items.filter(x=>!x.whole).map(x=>({hit:x.s.keys&&x.s.keys.hit,chip:!!x.s.chip,box:x.s.tbox||x.s.box,
  src:x.s.ball&&x.s.ball.src,gate:x.s.gate||'',fl:x.s.ball&&x.s.ball.q&&x.s.ball.q.fl,down:x.s.ball&&x.s.ball.down,o:x.s.ball&&x.s.ball.o,
  pts:x.s.ball?x.s.ball.pts.map(q=>({t:q.t,x:q.x,y:q.y,e:q.e?1:0})):[]})),
 hitchk:window.__swing.hitLog||null, rejected:(window.__swing.last||{}).rejected||null,
 log:(window.__swing.dbg||[]).filter(l=>/找球|追球|掃描|揮桿|補掃|先給看|擊球聲/.test(l))})"""


async def one(b, f):
    ctx = await b.new_context(viewport={"width": 393, "height": 760}); await ctx.add_init_script("try{localStorage.setItem('mi-swing-debug','1')}catch(e){}"); pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    if "--cpu" in sys.argv:  # 模擬比較慢的手機：CPU 慢 N 倍（Chrome DevTools 的節流）
        cdp = await pg.context.new_cdp_session(pg)
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": float(sys.argv[sys.argv.index("--cpu") + 1])})
    await pg.goto(os.environ.get("SWING_URL", "http://localhost:%s/reports/swing.html" % __import__("os").environ.get("SWING_PORT", "8765")))  # 另一份網站（例如改版前、改版後同時跑）
    await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__swing_autobg','1')}")
    if "--nonear" in sys.argv:  # 不用「近距離的球」（ball_near.js），和原本的比
        await pg.evaluate("()=>{localStorage.setItem('__swing_nonear','1')}")
    if "--cfg" in sys.argv:  # 暫時改門檻（JSON，合併進 SWING.CFG），例如 --cfg '{"rescan":true}'
        await pg.evaluate("c=>{localStorage.setItem('__swing_cfg',c)}", sys.argv[sys.argv.index("--cfg") + 1])
    if "--gatelog" in sys.argv:  # 出手關卡只記結果、不擋（看關卡擋掉了哪些線）
        await pg.evaluate("()=>{localStorage.setItem('__swing_gate','log')}")
    await pg.reload()
    await pg.wait_for_timeout(300)
    await pg.set_input_files(".sw-wrap input[type=file]", f)
    await pg.locator(".sw-cf .sw-save").wait_for(timeout=60000)
    await pg.locator(".sw-cf .sw-save").click()
    t0 = time.time()
    for i in range(900):
        await pg.wait_for_timeout(1000)
        if await pg.evaluate("f=>window.__swing.items.length>0 && !document.querySelector('.sw-ov') && (f || !window.__swing.bgBusy())", "--fast" in sys.argv):  # --fast：進回看就停（只看找揮桿，不等背景分析）
            break
        if i > 20 and await pg.evaluate("()=>!!document.querySelector('.sw-empty') && !window.__swing.items.length"):
            break
    d = await pg.evaluate(GRAB)
    d["sec"] = round(time.time() - t0)
    if "--samples" in sys.argv:
        d["samples"] = await pg.evaluate("()=>JSON.parse(JSON.stringify(window.__swing.lastSamples||[]))")
    d["errors"] = errs
    await pg.context.close()
    return d


async def main():
    root, out = sys.argv[1], sys.argv[2]
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else max(1, min(8, (os.cpu_count() or 2) // 2))  # 同時跑幾段（每段一個瀏覽器）
    os.makedirs(out, exist_ok=True)
    todo = []
    for club, f in videos(root, only, sys.argv[sys.argv.index("--dirs") + 1].split(",") if "--dirs" in sys.argv else None):
        name = os.path.splitext(os.path.basename(f))[0]
        o = os.path.join(out, f"{club}__{name}.json")
        if not os.path.exists(o):
            todo.append((club, f, name, o))
    print(f"要跑 {len(todo)} 段，同時 {jobs} 段", flush=True)
    t_all = time.time()
    async with async_playwright() as p:
        q = asyncio.Queue()
        for x in todo:
            q.put_nowait(x)

        async def worker():
            b = await p.chromium.launch(channel=browser_channel(), args=["--autoplay-policy=no-user-gesture-required"])
            while not q.empty():
                club, f, name, o = q.get_nowait()
                try:
                    d = await one(b, f)
                except Exception as e:
                    d = {"swings": [], "errors": [str(e)[:300]]}
                d.update(video=os.path.basename(f), club=club)
                json.dump(d, open(o, "w"), ensure_ascii=False)
                n = [sum(1 for q2 in s["pts"] if not q2["e"]) for s in d["swings"]]
                print(club, name, "揮桿", len(d["swings"]), "量到點數", n, f'{d.get("sec", 0)}s', flush=True)
            await b.close()

        await asyncio.gather(*[worker() for _ in range(min(jobs, len(todo)) or 1)])
    print(f"全部 {round(time.time() - t_all)}s", flush=True)


with serve():
    asyncio.run(main())
