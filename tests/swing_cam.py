"""揮桿頁「開相機錄」的測試。用 Chromium 的假相機，不需要真的鏡頭。

    python3 tests/swing_cam.py                 # 內建的假畫面（沒有人）：錄 → 停 → 走同一套分析 → 「找不到人，沒有加進來」
    python3 tests/swing_cam.py 影片.y4m 1       # 拿一段實拍當相機畫面（ffmpeg -i x.webm -pix_fmt yuv420p -r 30 x.y4m），第二個參數＝應該找到幾桿

先在專案根目錄開 python3 -m http.server 8765。
"""
import asyncio, sys
from playwright.async_api import async_playwright
Y4M = sys.argv[1] if len(sys.argv) > 1 else None; WANT = int(sys.argv[2]) if len(sys.argv) > 2 else None; O = "/tmp/swing_cam_"; fails = []
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"));
    if not cond: fails.append(name)
async def main():
    async with async_playwright() as p:
        args = ["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] + (["--use-file-for-fake-video-capture=" + Y4M] if Y4M else [])
        b = await p.chromium.launch(args=args); ctx = await b.new_context(viewport={"width": 393, "height": 740}, device_scale_factor=2, color_scheme="dark", permissions=["camera"])
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto("http://localhost:8765/reports/swing.html"); await pg.evaluate("()=>localStorage.setItem('__swing_delegate','CPU')"); await pg.reload(); await pg.wait_for_timeout(400)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000)
        cam = await pg.evaluate("()=>window.__swing.cam"); inf = await pg.locator(".sw-camov small").text_content()
        check("開相機：有預覽，寫出解析度和每秒幾格", cam["state"] == "ready" and cam["fps"] > 0 and "格" in inf, (cam, inf)); check("相機有收音（錄下來的影片有聲音）", cam.get("audio") is True, cam)
        lay = await pg.evaluate("()=>{const s=document.querySelector('.sw-stage').getBoundingClientRect(),p=document.querySelector('.sw-stage .sw-pane').getBoundingClientRect(),r=document.querySelector('.sw-rec').getBoundingClientRect(),x=document.querySelector('.sw-cxl').getBoundingClientRect(),t=document.querySelector('.sw-camov .sw-txt').getBoundingClientRect(),g=document.querySelector('.sw-stage .sw-guide');return {full:s.top<=1&&s.left<=1&&s.width>=innerWidth-1&&s.height>=innerHeight-1,round:Math.abs(r.width-r.height)<2&&r.width>=70,below:r.top>=p.bottom-1&&r.bottom<=innerHeight+1,right:x.left>r.right&&x.right<=innerWidth+1,txtOn:document.querySelector('.sw-camov .sw-txt').hidden||(t.top<p.bottom&&t.bottom>p.top),guide:!!g}}")
        await pg.screenshot(path=O + "ready.png")
        check("相機和 iPhone 相機一樣：全螢幕、圓形錄影鍵在畫面下方中間、「取消」在右邊、提示疊在畫面上（準備好時不寫提示，使用者 2026-12-10 22:29）、有站位框（使用者 2026-12-09 22:32）", all(lay.values()), lay)
        await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(400); check("還沒錄就按取消：回到空白畫面，相機關掉", await pg.locator(".sw-pick.need").count() == 1 and await pg.evaluate("()=>!window.__swing.camStop"))
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(1200); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(1500)
        check("錄不到 3 秒：不分析，寫出原因", "太短" in (await pg.locator(".sw-err").text_content() if await pg.locator(".sw-err").count() else ""))
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(2000)
        t = await pg.locator(".sw-camov .sw-txt").text_content(); check("錄影中顯示時間（紅底，只寫時間）、左邊有暫停鍵，錄影鍵變成閃動的紅色方塊（停止並分析）", __import__("re").match(r"^\d+:\d\d", t) and await pg.locator(".sw-pz").is_visible() and await pg.locator(".sw-rec").get_attribute("aria-label") == "停止並分析", t); await pg.screenshot(path=O + "rec.png")
        check("錄影中直尺收起來、時間旁邊寫目標幾碼（使用者 2026-12-14 14:15）", not await pg.locator(".sw-tctl").is_visible() and "目標" in t, t)
        await pg.wait_for_timeout(7200 if Y4M else 2500); await pg.locator(".sw-rec").click()
        for i in range(400):
            await pg.wait_for_timeout(1000)
            if not await pg.locator(".sw-ov").count() or await pg.locator(".sw-err").count(): break
        cam = await pg.evaluate("()=>window.__swing.cam"); check("停止後直接分析（不再問一次），錄到的檔案有長度", cam["state"] == "done" and cam["size"] > 20000, cam)
        n = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).length"); await pg.screenshot(path=O + "done.png")
        if WANT is not None:
            v = await pg.evaluate("()=>window.__swing.vids.map(v=>({name:v.name,dur:v.dur}))"); check(f"錄下來的影片走同一套流程，找到 {WANT} 桿", n == WANT and v and v[0]["name"].startswith("camera_") and v[0]["dur"] > 3, (n, v))
            await pg.locator(".sw-acts button").nth(4).click(); await pg.wait_for_timeout(300); check("「主畫面」：選影片、開相機錄、回到剛才的影片", await pg.locator(".sw-pick.need").count() == 1 and await pg.locator(".sw-pcam").count() == 1 and await pg.locator(".sw-hback").count() == 1); await pg.locator(".sw-hback").click(); await pg.wait_for_timeout(500)
        else:
            # 一桿都找不到也進回看、整段當一桿，存檔選「原始檔」（使用者 2026-12-13 22:08）
            wh = await pg.evaluate("()=>({items:window.__swing.items.map(x=>!!x.whole),note:window.__swing.vids[0]&&window.__swing.vids[0].note||''})"); check("假畫面裡沒有人：照樣進回看、整段當一桿，寫出原因", wh["items"] == [True] and "找不到" in wh["note"], wh)
            ly = await pg.evaluate("()=>{const a=document.querySelector('.sw-acts').getBoundingClientRect(),n=document.querySelector('.sw-onv');return {bottom:Math.round(a.bottom),h:innerHeight,onv:!!n}}"); check("整段的說明疊在影片上，「存檔」「主畫面」都在畫面裡（使用者 2026-12-14 01:46：被擠到畫面外）", ly["onv"] and ly["bottom"] <= ly["h"], ly)
            dis = await pg.evaluate("()=>[...document.querySelectorAll('.sw-acts button')].filter(b=>b.disabled).map(b=>b.textContent)"); check("畫面裡沒有人：「骨架」「分析」灰掉（使用者 2026-12-14 01:58）", "骨架" in dis and "分析" in dis, dis)
            await pg.locator(".sw-acts button", has_text="存檔").click(); await pg.wait_for_timeout(300); mb = await pg.locator(".sw-menu button").all_inner_texts(); check("整段的存檔選單只有「原始檔」和「取消」", mb == ["原始檔", "取消"], mb); await pg.screenshot(path=O + "raw.png")
            async with pg.expect_download(timeout=8000) as dl: await pg.locator(".sw-menu button", has_text="原始檔").click()
            d = await dl.value; lc = await pg.evaluate("()=>window.__swing.lastCut"); check("存下來的是整段原始錄影（剪接、第一格在 0 秒）", "原始" in d.suggested_filename and lc and lc.get("info") and lc["info"]["raw"], (d.suggested_filename, lc and lc.get("why")))
            await pg.locator(".sw-ov button", has_text="關閉").click(); await pg.wait_for_timeout(300)
            df = await pg.evaluate("()=>{localStorage.setItem('mi-swing-debug','1');const f=window.__swing.dbgFiles().map(x=>x.name);localStorage.removeItem('mi-swing-debug');return f}"); check("存檔不帶除錯紀錄的檔案（用「複製除錯紀錄」，使用者 2026-12-14 02:00）", len(df) == 0, df)
        if WANT is not None: check("分析成功後，暫存的錄影清掉了", await pg.evaluate("async()=>!(await window.__swing.rec.pending())"))
        # 保險：錄到一半網頁被關掉（重新載入）→ 下次打開問要不要繼續
        await pg.reload(); await pg.wait_for_timeout(600)
        if WANT is None: check("進了回看就清掉暫存的錄影（要留就存「原始檔」），重新載入後不再問", await pg.locator(".sw-keep").count() == 0 and await pg.evaluate("async()=>!(await window.__swing.rec.pending())"))
        # 暫停中按中間那一顆（完成）就直接結束，不用先按繼續（使用者 2026-12-11 16:23）
        await pg.goto("http://localhost:8765/reports/swing.html"); await pg.wait_for_timeout(600); await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(3600)
        await pg.locator(".sw-pz").click(); await pg.wait_for_timeout(700); await pg.screenshot(path="/tmp/swing_cam_paused.png"); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(3500)
        st = await pg.evaluate("()=>window.__swing.cam&&window.__swing.cam.state"); check("暫停中按「完成」直接結束錄影", st == "done", st)
        for i in range(60):  # 停止後會分析，一桿都沒有就進回看（整段）；等它做完再回主畫面
            await pg.wait_for_timeout(1000)
            if not await pg.locator(".sw-ov").count(): break
        await pg.goto("http://localhost:8765/reports/swing.html"); await pg.wait_for_timeout(600)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(14000); await pg.reload(); await pg.wait_for_timeout(800)
        kp = await pg.evaluate("()=>{const k=document.querySelector('.sw-keep');if(!k)return null;const r=k.getBoundingClientRect();return {t:k.querySelector('b').textContent,fit:r.left>=0&&r.right<=innerWidth&&[...k.querySelectorAll('button')].every(b=>b.scrollWidth<=b.clientWidth+1)}}")
        check("錄到一半網頁被關掉：重新打開，問「上次有一段錄影還沒分析完」", bool(kp) and "還沒分析完" in kp["t"] and kp["fit"], kp); await pg.screenshot(path=O + "keep.png")
        await pg.locator(".sw-kgo").click(); await pg.wait_for_timeout(1500)
        for i in range(300):
            await pg.wait_for_timeout(1000)
            if not await pg.locator(".sw-ov").count() or await pg.locator(".sw-err").count(): break
        rv = await pg.evaluate("()=>({log:(window.__swing.log||[]),n:window.__swing.vids.length,err:(document.querySelector('.sw-err')||{}).textContent||''})"); check("按「繼續分析」：救回來的錄影打得開、走完同一套分析", "找揮桿" in rv["log"] and "打不開" not in rv["err"], rv)
        check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(main())
