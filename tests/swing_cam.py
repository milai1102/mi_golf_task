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
        b = await p.chromium.launch(args=args); ctx = await b.new_context(viewport={"width": 393, "height": 740}, device_scale_factor=2, color_scheme="dark", permissions=["camera", "geolocation"], geolocation={"latitude": 24.9, "longitude": 121.15, "accuracy": 5})   # 給過定位權限：全站預先定位（gps_pre.js）照樣在跑，相機、錄影不受影響（2026-12-18）
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(("http://localhost:%s/reports/swing.html" % __import__("os").environ.get("SWING_PORT", "8765"))); await pg.evaluate("()=>localStorage.setItem('__swing_delegate','CPU')"); await pg.reload(); await pg.wait_for_timeout(400)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.wait_for_timeout(500)
        cam = await pg.evaluate("()=>window.__swing.cam"); inf = await pg.locator(".sw-camov small").text_content()
        check("開相機：有預覽、每秒幾格；影像上不寫格數這種使用者沒辦法處理的（使用者 2026-12-30）", cam["state"] == "ready" and cam["fps"] > 0 and "格" not in inf and "螢幕" not in inf, (cam, inf)); check("相機有收音（錄下來的影片有聲音）", cam.get("audio") is True, cam)
        lay = await pg.evaluate("()=>{const s=document.querySelector('.sw-stage').getBoundingClientRect(),p=document.querySelector('.sw-stage .sw-pane').getBoundingClientRect(),r=document.querySelector('.sw-rec').getBoundingClientRect(),x=document.querySelector('.sw-cxl').getBoundingClientRect(),t=document.querySelector('.sw-camov .sw-txt').getBoundingClientRect(),g=document.querySelector('.sw-stage .sw-guide');return {full:s.top<=1&&s.left<=1&&s.width>=innerWidth-1&&s.height>=innerHeight-1,big:r.height>=80&&r.width>=180,rdy:getComputedStyle(document.querySelector('.sw-rdy')).display!=='none'&&getComputedStyle(document.querySelector('.sw-stage')).backgroundColor==='rgb(21, 128, 61)',even:Math.abs(p.left-(innerWidth-p.right))<1&&Math.abs(p.height/p.width-16/9)<0.01,below:r.top>=p.bottom-1&&r.bottom<=innerHeight+1,right:x.left>r.right&&innerWidth-x.right<=21&&Math.abs(x.height-r.height)<1&&x.width>=70,above:(q=>q.bottom<=p.top&&q.top>=0)(document.querySelector('.sw-rdy').getBoundingClientRect()),hand:(q=>Math.abs(p.right-q.right-10)<2&&q.top>p.top&&q.top<p.top+20)(document.querySelector('.sw-hand').getBoundingClientRect()),txtOn:document.querySelector('.sw-camov .sw-txt').hidden||(t.top<p.bottom&&t.bottom>p.top),guide:!!g}}")
        await pg.screenshot(path=O + "ready.png")
        check("全螢幕、綠色「可以錄了」寫在影像上面（不疊到影像）、右打／左打在影像右上角、影像是 9:16 的卡片兩邊一樣寬、「錄影」大鍵、「返回」在右邊一樣高、有站位框", all(lay.values()), lay)
        await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(400); check("還沒錄就按返回：回到主畫面，相機關掉", await pg.locator(".sw-pick.need").count() == 1 and await pg.locator(".sw-pcam").count() == 1 and await pg.evaluate("()=>!window.__swing.camStop"))
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(1200); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(1500)
        t = await pg.locator(".sw-camov .sw-txt").text_content(); check("錄不到 3 秒：不存，寫出原因，人還在相機（使用者 2026-12-15：錄完留在相機）", "太短" in t and await pg.evaluate("()=>document.querySelector('.sw-wrap').classList.contains('sw-camon')"), t)
        await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(2000)
        t = await pg.locator(".sw-camov .sw-txt").text_content(); check("錄影中寫「錄影中 0:02」、右邊有暫停鍵，錄影鍵變成紅色方塊（停止）", __import__("re").match(r"^錄影中 \d+:\d\d$", t) and await pg.locator(".sw-pz").is_visible() and await pg.locator(".sw-rec").get_attribute("aria-label") == "停止並分析", t); await pg.screenshot(path=O + "rec.png")
        md = await pg.evaluate("()=>({stand:window.__swing.stand.state().on,job:window.__swing.hush.busy(),lvl:window.__swing.hush.lvl(),tj:(window.__swing.tjRec.state()||{}).off})"); check("錄影中只做邊錄邊算（2026-12-18、2026-12-22）：站位偵測停了、沒有背景工作、錄影中不算軌跡", not md["stand"] and not md["job"] and md["lvl"] == 2 and md["tj"] == "錄影中不算", md)
        check("目標整組收起來（使用者 2026-12-16）：錄影中只寫時間，沒有滾輪", not await pg.locator(".sw-tctl").is_visible() and "目標" not in t, t)
        await pg.wait_for_timeout(7200 if Y4M else 2500); await pg.locator(".sw-rec").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=8000)
        for i in range(120):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("()=>!!window.__swing.lastClip&&!document.querySelector('.sw-lthumb em.busy')"): break
        cam = await pg.evaluate("()=>window.__swing.cam"); check("停止後留在相機、這一段存進影片庫，錄到的檔案有長度", cam["state"] == "ready" and cam.get("last") == "done" and cam["size"] > 20000 and await pg.locator(".sw-lthumb").is_visible(), cam)
        check("存進影片庫後，暫存的錄影清掉了", await pg.evaluate("async()=>!(await window.__swing.rec.pending())")); await pg.screenshot(path=O + "done.png")
        await pg.evaluate("()=>window.__swing.libShow('cam')"); await pg.locator(".sw-lcard").first.wait_for(timeout=8000)
        if await pg.locator(".sw-lmodal").count(): await pg.locator(".sw-lmodal .sw-lno").click()
        await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-acts").wait_for(timeout=400000); await pg.wait_for_timeout(600)
        n = await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).length")
        if WANT is not None:
            v = await pg.evaluate("()=>window.__swing.vids.map(v=>({name:v.name,dur:v.dur}))"); check(f"從影片庫點進去走同一套流程，找到 {WANT} 桿", n == WANT and v and v[0]["name"].startswith("swing_") and v[0]["dur"] > 3, (n, v))
        else:
            # 一桿都找不到也進回看、整段當一桿，存檔選「原始檔案」（使用者 2026-12-13 22:08、2026-12-18）
            wh = await pg.evaluate("()=>({items:window.__swing.items.map(x=>!!x.whole),note:window.__swing.vids[0]&&window.__swing.vids[0].note||''})"); check("假畫面裡沒有人：照樣進回看、整段當一桿，寫出原因", wh["items"] == [True] and "找不到" in wh["note"], wh)
            ly = await pg.evaluate("()=>{const a=document.querySelector('.sw-acts').getBoundingClientRect(),n=document.querySelector('.sw-onv');return {bottom:Math.round(a.bottom),h:innerHeight,onv:!!n}}"); check("整段：影片上不疊說明（2026-12-20），開關都在畫面裡（使用者 2026-12-14 01:46：被擠到畫面外）", not ly["onv"] and ly["bottom"] <= ly["h"], ly)
            dis = await pg.evaluate("()=>[...document.querySelectorAll('.sw-acts button')].filter(b=>b.disabled).map(b=>b.textContent)"); check("畫面裡沒有人：「骨架」「分析」灰掉（使用者 2026-12-14 01:58）", "骨架" in dis and "分析" in dis, dis)
            await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); mb = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lmodal button')].map(b=>b.textContent||b.getAttribute('aria-label'))"); check("整段的存檔只有「原始檔案」一列、下面取消", mb == ["原始檔案存檔", "取消"], mb); await pg.screenshot(path=O + "raw.png")
            async with pg.expect_download(timeout=8000) as dl: await pg.locator(".sw-lsvq [data-k=raw]").click()
            d = await dl.value; lc = await pg.evaluate("()=>window.__swing.lastCut"); check("存下來的是整段原始錄影（剪接、第一格在 0 秒）", "原始" in d.suggested_filename and lc and lc.get("info") and lc["info"]["raw"], (d.suggested_filename, lc and lc.get("why")))
            await pg.locator(".sw-ov button", has_text="關閉").click(); await pg.wait_for_timeout(300)
            df = await pg.evaluate("()=>{localStorage.setItem('mi-swing-debug','1');const f=window.__swing.dbgFiles().map(x=>x.name);localStorage.removeItem('mi-swing-debug');return f}"); check("存檔不帶除錯紀錄的檔案（用「複製除錯紀錄」，使用者 2026-12-14 02:00）", len(df) == 0, df)
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); check("回看按「‹ 回暫存區」（清單那一排最右邊，2026-12-17）：回到暫存區", await pg.locator(".sw-lib").count() == 1)
        # 保險：錄到一半網頁被關掉（重新載入）→ 下次打開自己放進影片庫（2026-12-16，不再問「繼續分析」）。暫停、連錄、存到相簿、返回的層次在 tests/swing_flow.py
        await pg.goto(("http://localhost:%s/reports/swing.html" % __import__("os").environ.get("SWING_PORT", "8765"))); await pg.wait_for_timeout(600)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(14000); await pg.reload(); await pg.wait_for_timeout(800)
        for i in range(240):
            await pg.wait_for_timeout(500)
            if await pg.locator(".sw-keep .sw-kgo").count(): break
        kp = await pg.evaluate("()=>{const k=document.querySelector('.sw-keep');if(!k)return null;const r=k.getBoundingClientRect();return {t:k.querySelector('b').textContent,fit:r.left>=0&&r.right<=innerWidth&&[...k.querySelectorAll('button')].every(b=>b.scrollWidth<=b.clientWidth+1)}}")
        check("錄到一半網頁被關掉：重新打開，自己放進影片庫", bool(kp) and "已放進暫存區" in kp["t"] and kp["fit"], kp); await pg.screenshot(path=O + "keep.png")
        await pg.locator(".sw-kgo").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.locator(".sw-lcard").first.click()
        for i in range(300):
            await pg.wait_for_timeout(1000)
            if (await pg.locator(".sw-acts").count() and not await pg.locator(".sw-ov").count()) or await pg.locator(".sw-err").count(): break
        rv = await pg.evaluate("()=>({log:(window.__swing.log||[]),n:window.__swing.vids.length,err:(document.querySelector('.sw-err')||{}).textContent||'',back:!!document.querySelector('.sw-nback')})"); check("救回來的那一段從影片庫打開：走完同一套分析，清單那一排最右邊有「‹ 回暫存區」", rv["n"] == 1 and rv["back"] and "打不開" not in rv["err"], rv)
        check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(main())
