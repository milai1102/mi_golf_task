"""錄影頁「軌跡」的測試：開一段影片 → 進回看 → 每一桿按「軌跡」→ 印出結果、每一步花多久，截圖。
用法：python3 tests/swing_traj.py 影片.mp4 [輸出資料夾] [--tilt auto|仰角,左右傾] [--cpu N] [--w 393] [--max 桿數] [--dark] [--auto] [--nowk] [--cfg JSON] [--dbg] [--json 結果檔]（預設關掉背景先算、一桿一桿按；--auto：讓背景先算完再按；--nowk：不用 Worker；--dbg：結果檔多帶每一桿的輸入，給 scripts/traj/dump_web.py 倒成 node 可以重跑的畫格）
要先在 repo 根目錄開 python3 -m http.server 8765。影片用 data/swing/.acc/ 裡轉好的（headless Chromium 解不了 HEVC）。"""
import asyncio, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../scripts/ball_model"))
from local_server import browser_channel
from playwright.async_api import async_playwright
def tilt_of(f, how):
    """--tilt P,R：直接給手機的仰角、左右傾；--tilt auto：data/swing/.acc 轉檔時 MIsw 沒有留下來，去 data/swing/<球桿>/raw/ 找同名的原檔讀錄影時記的仰角"""
    if how != "auto":
        p, r = (float(x) for x in how.split(",")); return {"pitch": p, "roll": r}
    import glob
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../scripts")); from swing_meta import find
    club, name = os.path.basename(os.path.dirname(f)), os.path.splitext(os.path.basename(f))[0]
    for c in glob.glob(os.path.join(os.path.dirname(os.path.abspath(f)), "../../%s/raw/%s.*" % (club, name))) + [f]:
        m = find(c).get("MIsw")
        if m:
            t = json.loads(m).get("tilt")
            return {"pitch": t["pitch"], "roll": t.get("roll", 0)} if t else None
    return None
async def main():
    a = sys.argv; f = a[1]; out = a[2] if len(a) > 2 and not a[2].startswith("--") else None; w = int(a[a.index("--w") + 1]) if "--w" in a else 393; mx = int(a[a.index("--max") + 1]) if "--max" in a else 99
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=browser_channel(), args=["--autoplay-policy=no-user-gesture-required"]); pg = await (await b.new_context(viewport={"width": w, "height": 760 if w < 700 else 800}, color_scheme="dark" if "--dark" in a else "light")).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        if "--cpu" in a: cdp = await pg.context.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": float(a[a.index("--cpu") + 1])})
        await pg.goto("http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")); await pg.evaluate("d=>{localStorage.setItem('__swing_delegate','CPU'); if(d[0]) localStorage.setItem('__tj_dbg','1'); if(d[1]) localStorage.setItem('__tj_noauto','1'); if(d[2]) localStorage.setItem('__tj_nowk','1')}", ["--dbg" in a, "--auto" not in a, "--nowk" in a]); tl = tilt_of(f, a[a.index("--tilt") + 1]) if "--tilt" in a else None
        if tl: await pg.evaluate("t=>localStorage.setItem('__swing_tilt',JSON.stringify(t))", tl); print("仰角", tl, flush=True)
        if "--cfg" in a: await pg.evaluate("c=>localStorage.setItem('__swing_cfg',c)", a[a.index("--cfg") + 1])
        await pg.reload(); await pg.wait_for_timeout(300)
        await pg.set_input_files(".sw-wrap input[type=file]", f); await pg.locator(".sw-cf .sw-save").wait_for(timeout=60000); await pg.locator(".sw-cf .sw-save").click()
        for i in range(600):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("()=>window.__swing.items.length>0 && !document.querySelector('.sw-ov')"): break
        n = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).length"); print("桿數", n, flush=True); R = []
        if "--auto" in a:  # 背景先算：等全部算完，再按「軌跡」，量按下去到出現要多久
            t0 = time.time()
            for i in range(900):
                await pg.wait_for_timeout(500)
                if await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).every(x=>x.s.tj)"): break
            print("背景全部算完 %.1f 秒" % (time.time() - t0), flush=True)
        for k in range(min(n, mx)):
            await pg.evaluate("k=>{const b=document.querySelectorAll('.sw-list button')[k]; b&&b.click()}", k); await pg.wait_for_timeout(500); t0 = time.time(); await pg.locator(".sw-acts button", has_text="軌跡").click()
            for i in range(300):
                await pg.wait_for_timeout(500)
                if await pg.evaluate("()=>!window.__swing.tjBusy"): break
            r = await pg.evaluate("()=>{const S=window.__swing.items[window.__swing.k].s; return {hit:S.keys&&S.keys.hit, tj:S.tj, ball:!!S.ball, npts:S.ball&&S.ball.pts.length, p0:S.ball&&S.ball.pts[0], p1:S.ball&&S.ball.pts[S.ball.pts.length-1], now:document.querySelector('video').currentTime, t01:[S.t0,S.t1], dbg:S.tjDbg||null, chip:!!S.chip, keys:S.keys, smp:S.tjDbg?(window.__swing.samples||[]).filter(z=>z&&z.t>S.keys.hit-4&&z.t<S.keys.hit+3):null}}"); r["sec"] = round(time.time() - t0, 1); R.append(r); print(k + 1, json.dumps({x: y for x, y in r.items() if x != "dbg"}, ensure_ascii=False), flush=True)
            if out: os.makedirs(out, exist_ok=True); await pg.wait_for_timeout(900); await pg.screenshot(path=os.path.join(out, "%s_%d_w%d.png" % (os.path.basename(f)[:-4][-24:], k + 1, w)))
        # 全部算完之後再讀一次：備用算法（TRAJ.sib，照同一段其他桿）要等別的桿都算好才會改這一桿
        F = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).map(x=>({tj:x.s.tj,ball:!!x.s.tjBall}))")
        for k, r in enumerate(R):
            if k < len(F) and F[k]["tj"] and json.dumps(F[k]["tj"], sort_keys=True) != json.dumps(r["tj"], sort_keys=True): r["tj0"] = r["tj"]; r["tj"] = F[k]["tj"]; print(k + 1, "照同一段其他桿改了", json.dumps({x: y for x, y in r["tj"].items() if x != "tm"}, ensure_ascii=False), flush=True)
        print("errors", errs); await b.close()
        if "--json" in a: json.dump(dict(file=f, n=n, shots=R, errors=errs), open(a[a.index("--json") + 1], "w"), ensure_ascii=False)
asyncio.run(main())
