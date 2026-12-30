"""「傳給作者」在 App 這一端（src/web/swing/send.js）：沒開就馬上說、開了就能一次傳好幾段、每一步都寫出來、斷線接著傳。
    python3 tests/sendup.py 影片1.mp4 [影片2.mp4 …] [light|dark] [寬度]      # App 存出來的「只有揮桿」；iPhone 的 H.264 要用 Chrome。先開 python3 -m http.server（SWING_PORT，預設 8765）
真的跑 scripts/sendup/server.py（暫存的資料夾、另外一個埠），網頁用 localStorage.__send 指過去。截圖在 /tmp/golf_tests/sendup_*.png"""
import asyncio, sys, os, re, json, time, glob, tempfile, subprocess, atexit
from playwright.async_api import async_playwright
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); A = sys.argv[1:]; V = [a for a in A if a.endswith((".mp4", ".mov"))]; TH = "dark" if "dark" in A else "light"; W = next((int(a) for a in A if a.isdigit()), 393); O = f"/tmp/golf_tests/sendup_{TH}{W}_"; os.makedirs("/tmp/golf_tests", exist_ok=True)
PORT = os.environ.get("SWING_PORT", "8765"); SITE = "http://localhost:" + PORT; SP = 18700 + W % 100; fails = []; BOX = tempfile.mkdtemp(); VF = os.path.join(BOX, "..", "sendup_ver_%d" % SP)
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}")); fails.append(n) if not c else None
def server(ver, hours=1):
    open(VF, "w").write(ver); os.utime(VF, (time.time() - 9999,) * 2)
    p = subprocess.Popen([sys.executable, os.path.join(R, "scripts/sendup/server.py"), BOX, "--origin", SITE, "--port", str(SP), "--ver-file", VF, "--hours", str(hours)], stdout=open(BOX + ".log", "a"), stderr=subprocess.STDOUT); atexit.register(p.kill); time.sleep(0.8); return p
got = lambda: sorted(f for f in glob.glob(BOX + "/**", recursive=True) if os.path.isfile(f) and not f.endswith("consent.csv"))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome"); ctx = await b.new_context(viewport={"width": W, "height": 740}, device_scale_factor=2, color_scheme=TH, has_touch=True, is_mobile=True); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        
        async def shot(n): await pg.wait_for_timeout(350); await pg.screenshot(path=O + n + ".png")
        await pg.goto(SITE + "/reports/swing.html"); await pg.evaluate("([t,u])=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t);localStorage.setItem('__send',u)}", [TH, "http://127.0.0.1:%d" % SP]); await pg.reload(); ver = str(await pg.evaluate("REPORT.ver"))
        # 沒開：從設定的除錯模式點進去，馬上說
        await pg.goto(SITE + "/reports/about.html"); check("設定的主清單上看不到，在「除錯模式」裡面", not await pg.locator("a.ab-up").is_visible()); await pg.locator(".ab-dbg .sx-row").click(); await pg.wait_for_timeout(300); await pg.evaluate("document.querySelector('a.ab-up').scrollIntoView({block:'center'})"); await shot("set")
        await pg.locator("a.ab-up").click(); t0 = time.time(); await pg.locator(".sw-wmsg", has_text="目前沒有開放上傳").wait_for(timeout=15000); check("沒開：馬上寫「目前沒有開放上傳」（%.1f 秒）" % (time.time() - t0), time.time() - t0 < 6); await shot("off")
        await pg.locator(".sw-lback").click(); await pg.wait_for_url("**/about.html*"); check("「返回」回設定", True)
        s = server("99999"); await pg.goto(SITE + "/reports/swing.html#send"); await pg.locator(".sw-wmsg", has_text="有新版").wait_for(timeout=9000); check("版號和線上不一樣：叫他更新、有「更新」", await pg.locator(".sw-supd").is_visible()); await shot("ver"); s.kill()
        # 放幾段影片進暫存區
        s = server(ver); await pg.goto("about:blank"); await pg.goto(SITE + "/reports/swing.html"); await pg.evaluate("window.__swing.libShow('home')"); await pg.locator(".sw-ladd").wait_for()
        await pg.locator(".sw-ladd").click(); await pg.set_input_files(".sw-impin", V)
        for _ in range(400):
            L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,chk:m.chk,secs:m.secs}))")
            if len(L) == len(V) and all(m["n"] is not None and m["chk"] != 0 for m in L): break
            await pg.wait_for_timeout(500)
        print("  暫存區：", L); N = sum(m["n"] for m in L)
        await pg.goto("about:blank"); await pg.goto(SITE + "/reports/swing.html#send"); await pg.locator(".sw-lib.snd .sw-lcard").first.wait_for(timeout=15000); await pg.wait_for_timeout(700)
        bt = await pg.locator(".sw-lact").inner_text(); check("開著：最近一天的先勾好，鍵寫「傳送（%d 段）」" % len(V), bt.strip() == "傳送（%d 段）" % len(V), bt); await shot("list")
        await pg.locator(".sw-lcard").first.click(); b1 = await pg.locator(".sw-lact").inner_text(); await pg.locator(".sw-lcard").first.click(); check("點一下拿掉、再點加回，不會打開影片", "%d 段" % (len(V) - 1) in b1 if len(V) > 1 else "紀錄" in b1, b1)
        await pg.locator(".sw-lact").click(); await pg.locator(".sw-lsnd").wait_for(); ct = await pg.locator(".sw-lsnd").inner_text(); print("  ", ct.replace("\n", "｜")); check("同意書：幾段、幾桿、多大、用途、授權、保存、影片裡的人；不寫刪除", all(x in ct for x in ("%d 段・%d 桿" % (len(V), N), "MB", "同意書", "訓練", "無償提供", "著作權還是我的", "長期保存", "不會公開", "都同意提供", "附上除錯紀錄", "同意並上傳", "不同意")) and "刪" not in ct); await shot("ask")
        await pg.set_viewport_size({"width": W, "height": 600}); await pg.wait_for_timeout(200); bx = await pg.evaluate("[...document.querySelectorAll('.sw-lsnd>div>button')].map(e=>{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})"); await shot("ask_low"); await pg.set_viewport_size({"width": W, "height": 740}); check("矮的手機：中間的字可以捲，兩顆鍵都看得到", bx == [True, True], bx)
        await pg.locator(".sw-lsnd .sw-lno").click(); await pg.wait_for_timeout(700); check("按「不同意」：不傳、清單還在", not got() and await pg.locator(".sw-lsvp").count() == 0 and "段" in await pg.locator(".sw-lact").inner_text(), got()); await pg.locator(".sw-lact").click(); await pg.locator(".sw-lsnd").wait_for()
        await pg.evaluate("()=>{window.__st=[];window.__pc=[];new MutationObserver(()=>{const q=document.querySelector('.sw-lsvp .sw-lpct');if(q&&window.__pc[window.__pc.length-1]!==q.textContent)window.__pc.push(q.textContent);const e=document.querySelector('.sw-lsvp small');if(e&&e.textContent&&window.__st[window.__st.length-1]!==e.textContent)window.__st.push(e.textContent)}).observe(document.body,{subtree:true,childList:true,characterData:true})}")
        # 中途斷線一次（第 3 塊起擋 2 秒），要接著傳完
        cut = {"n": 0}
        async def route(r):
            cut["n"] += 1
            await (r.abort() if 4 <= cut["n"] <= 5 else r.continue_())
        await pg.route("**/app/chunk", route); cdp = await ctx.new_cdp_session(pg); await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 20, "downloadThroughput": 5e6, "uploadThroughput": 6e6})
        await pg.locator(".sw-lsnd .sw-lok").click(); await pg.wait_for_timeout(2500)
        if await pg.locator(".sw-lsvp").count(): await shot("run")
        await pg.locator(".sw-ltoast", has_text="傳好了").wait_for(timeout=180000); await pg.wait_for_timeout(400); await shot("done"); st = await pg.evaluate("window.__st"); print("  步驟：", [x.replace("\n", "｜") for x in st][:14])
        j = "".join(st); check("每一段、每一步都寫出來", all(x in j for x in ("整理紀錄", "第 1／%d 段" % len(V), "第 %d／%d 段" % (len(V), len(V)), "讀影片", "剪出", "傳送 ", "伺服器檢查", "連線斷了，再試一次")), st)
        pc = [int(x.strip("%")) for x in await pg.evaluate("window.__pc") if x.strip("%").isdigit()]; mb = [x for x in st if "傳送" in x and "段" in x]; tot = sum(os.path.getsize(f) for f in got() if f.endswith((".mp4", ".mov"))) / 1048576
        check("百分比從頭走到尾、只往前（%d 個不同的數字，最後 %s%%）" % (len(set(pc)), pc[-1] if pc else "?"), len(set(pc)) >= 25 and pc == sorted(pc) and pc[-1] >= 95 and max(b - a for a, b in zip(pc, pc[1:])) <= 20, pc)
        check("傳了幾 MB 一直在動（%.0f MB 跳了 %d 次）" % (tot, len(mb)), len(mb) > tot / 2, mb[:12])
        F = got(); vs = [f for f in F if f.endswith((".mp4", ".mov"))]; lg = [f for f in F if f.endswith(".txt")]; check("伺服器收到 %d 段＋除錯紀錄，沒有半個檔" % len(V), len(vs) == len(V) and len(lg) == 1 and len(F) == len(V) + 1, F)
        sys.path.insert(0, os.path.join(R, "scripts")); from swing_meta import find
        n = [len(json.loads(find(f)["MIsw"])["shots"]) for f in vs]; dec = [subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vsync", "0", "-f", "null", "-"], capture_output=True, text=True).stderr for f in vs]; dec = ["\n".join(x for x in d.splitlines() if "[null @" not in x) for d in dec]; check("收到的每一段都播得完、桿數和清單一樣（%d 桿）" % N, sum(n) == N and not any(dec), (n, dec))
        T = open(lg[0], encoding="utf-8").read(); check("紀錄：有裝置狀況、每一桿的結果；沒有球場、備註", T.startswith("mi_golf 除錯紀錄") and "--- 揮桿 ---" in T and '"note"' not in T and '"loc"' not in T, T[-300:])
        check("傳過的標「已傳」、不再勾", await pg.locator(".sw-lcard em", has_text="已傳").count() == len(V) and "只傳除錯紀錄" in await pg.locator(".sw-lact").inner_text())
        # 只傳紀錄
        await pg.locator(".sw-lact").click(); await shot("asklog"); await pg.locator(".sw-lsnd .sw-lok").click(); await pg.locator(".sw-ltoast", has_text="除錯紀錄傳好了").wait_for(timeout=20000); check("一段都沒勾：可以只傳除錯紀錄", len(got()) == len(F) + 1)
        # 最後一步的回覆沒收到（斷線）、伺服器把半個檔清掉了（離開太久）：都要自己好，不能多一個檔
        await pg.wait_for_timeout(3700); k = len(got()); hit = {"d": 0, "g": 0}
        async def r1(r):
            hit["d"] += 1
            if hit["d"] == 1: await r.fetch(); return await r.abort()
            await r.continue_()
        async def r2(r):
            hit["g"] += 1
            if hit["g"] == 2: return await r.fulfill(status=410, headers={"Access-Control-Allow-Origin": "*"}, body='{"ok":0,"why":"gone"}')
            await r.continue_()
        await pg.route("**/app/done", r1); await pg.route("**/app/chunk", r2); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-lact").click(); await pg.locator(".sw-lsnd .vs-prow").click(); await pg.locator(".sw-lsnd .sw-lok").click(); await pg.locator(".sw-ltoast", has_text="傳好了 1 段").wait_for(timeout=60000); await pg.unroute("**/app/done"); await pg.unroute("**/app/chunk", r2)
        check("最後的回覆沒收到、半個檔被清掉：自己重傳，只多一個檔", len(got()) == k + 1 and hit["d"] == 2 and hit["g"] > 3, (len(got()) - k, hit))
        # 停止、傳到一半關掉
        await pg.wait_for_timeout(3700); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-lact").click(); await pg.locator(".sw-lsnd .sw-lok").click(); await pg.wait_for_timeout(1800); await pg.locator(".sw-lsvp .sw-lno").click(); await pg.locator(".sw-ltoast", has_text="停了").wait_for(timeout=9000); check("按「停止」：停下來、清單還在、那一段還勾著", "傳送（1 段）" in await pg.locator(".sw-lact").inner_text())
        s.kill(); await pg.wait_for_timeout(3700); await pg.locator(".sw-lact").click(); await pg.locator(".sw-lsnd .sw-lok").click(); await pg.locator(".sw-ltoast", has_text="目前沒有開放上傳").wait_for(timeout=20000); check("清單開著時伺服器關了：按傳送也馬上說沒開", True); await shot("closed")
        ov = await pg.evaluate("document.documentElement.scrollWidth-innerWidth"); check("沒有超出畫面、沒有錯誤", ov <= 0 and not errs, (ov, errs)); await b.close()
    os.remove(VF); print("全部通過" if not fails else "BAD %d：%s" % (len(fails), fails)); sys.exit(bool(fails))
asyncio.run(main())
