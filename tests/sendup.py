"""「回報問題」裡的揮桿影片（src/web/about/note.js、src/web/swing/send.js）：選影片 → 回到回報那一頁 → 送出 → 同意書 → 傳。沒開就馬上說、開了就能一次傳好幾段、每一步都寫出來、斷線接著傳。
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
    p = subprocess.Popen(["/usr/bin/python3", os.path.join(R, "scripts/sendup/server.py"), BOX, "--origin", SITE, "--port", str(SP), "--ver-file", VF, "--hours", str(hours)], stdout=open(BOX + ".log", "a"), stderr=subprocess.STDOUT); atexit.register(p.kill); time.sleep(1.2); return p
got = lambda: sorted(f for f in glob.glob(BOX + "/**", recursive=True) if os.path.isfile(f) and not f.endswith("consent.csv"))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome"); ctx = await b.new_context(viewport={"width": W, "height": 740}, device_scale_factor=2, color_scheme=TH, has_touch=True, is_mobile=True); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        
        async def shot(n): await pg.wait_for_timeout(350); await pg.screenshot(path=O + n + ".png")
        await pg.goto(SITE + "/reports/swing.html"); await pg.evaluate("([t,u])=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t);localStorage.setItem('__send',u)}", [TH, "http://127.0.0.1:%d" % SP]); await pg.reload(); ver = str(await pg.evaluate("REPORT.ver"))
        # 沒開：在「回報問題」點影片，馬上說、留在那一頁
        note = SITE + "/reports/about.html#note"; ask = lambda: pg.locator(".ask-card"); clean = lambda t: t.replace("\u200b", "")
        await pg.goto(SITE + "/reports/about.html"); await pg.locator(".ab-dbg .sx-row").click(); await pg.wait_for_timeout(300); check("「除錯模式」裡沒有傳影片了", "影片給作者" not in clean(await pg.locator(".ab-dbg").inner_text())); await pg.locator(".sx-note").click(); await pg.wait_for_timeout(300)
        kv = pg.locator(".nt-k button").nth(1); t0 = time.time(); await kv.click(); await ask().wait_for(timeout=12000); t = clean(await ask().inner_text()); check("沒開：馬上說「現在不收影片」（%.1f 秒）" % (time.time() - t0), "現在不收影片" in t and time.time() - t0 < 9, t); await shot("off"); await pg.get_by_text("知道了").click(); await pg.wait_for_timeout(700)
        s = server("99999"); await kv.click(); await ask().wait_for(timeout=9000); t = clean(await ask().inner_text()); check("版號和線上不一樣：叫他先更新", "先更新再傳影片" in t, t); await pg.get_by_text("知道了").click(); s.kill()
        # 放幾段影片進暫存區
        s = server(ver); await pg.goto(SITE + "/reports/swing.html"); await pg.evaluate("window.__swing.libShow('home')"); await pg.locator(".sw-ladd").wait_for()
        await pg.locator(".sw-ladd").click(); await pg.set_input_files(".sw-impin", V)
        for _ in range(400):
            L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,chk:m.chk,secs:m.secs}))")
            if len(L) == len(V) and all(m["n"] is not None and m["chk"] != 0 for m in L): break
            await pg.wait_for_timeout(500)
        print("  暫存區：", L); N = sum(m["n"] for m in L)
        # 寫字、加圖、點影片 → 清單 → 選好了 → 回來，字和圖都還在
        import io; from PIL import Image; im = io.BytesIO(); Image.new("RGB", (600, 1200), (20, 90, 200)).save(im, "PNG")
        await pg.goto(SITE + "/reports/index.html"); await pg.goto(note); await pg.wait_for_timeout(500); await pg.locator(".nt-t").fill("這兩桿的線歪掉了"); await pg.set_input_files(".ab-stack input[type=file]", {"name": "a.png", "mimeType": "image/png", "buffer": im.getvalue()}); await pg.locator(".nt-im").wait_for()
        lact = pg.locator(".sw-lact"); lab = lambda: lact.inner_text(); kv = pg.locator(".nt-k button").nth(1); await kv.click(); await pg.locator(".sw-lib.snd .sw-lcard").first.wait_for(timeout=20000); await pg.wait_for_timeout(700)
        check("清單：標題「選影片」、還沒勾、鍵寫「不傳影片」", "選影片" in await pg.locator(".sw-lhd").inner_text() and (await lab()).strip() == "不傳影片", await lab()); await shot("list0"); await pg.locator(".sw-lsel").click(); check("「選最近」：最近一天的都勾", (await lab()).strip() == "選好了（%d 段）" % len(V), await lab()); await pg.locator(".sw-lcard").first.click(); b1 = await lab(); await pg.locator(".sw-lcard").first.click(); check("點一下拿掉、再點加回，不會打開影片", b1 != await lab() and "%d 段" % len(V) in await lab(), b1); await shot("list")
        await lact.click(); await pg.wait_for_url("**/about.html#note"); await pg.locator(".nt-im").wait_for(timeout=9000); kv = pg.locator(".nt-k button").nth(1); check("有影片時寫清楚：影片長期保存、其他一週後刪除", "影片會長期保存" in clean(await pg.locator(".nt-w").inner_text())); check("選好了：回到回報那一頁，寫「影片 %d 段」，字和圖都還在" % len(V), (await kv.inner_text()).strip() == "影片 %d 段" % len(V) and await pg.locator(".nt-t").input_value() == "這兩桿的線歪掉了" and await pg.locator(".nt-im").count() == 1, await kv.inner_text()); await shot("note")
        await kv.click(); await pg.locator(".sw-lib.snd .sw-lcard").first.wait_for(timeout=20000); await pg.wait_for_timeout(600); check("再進去：剛才勾的還勾著", "%d 段" % len(V) in await lab(), await lab()); await pg.locator(".sw-lback").click(); await pg.wait_for_url("**/about.html#note"); await pg.wait_for_timeout(700); check("按「返回」：不改，照樣是 %d 段" % len(V), "%d 段" % len(V) in await pg.locator(".nt-k button").nth(1).inner_text())
        # 送出 → 字和圖先到、同意書
        await pg.locator(".nt-go").click(); await pg.wait_for_url("**/swing.html#send=go"); await pg.locator(".sw-lsnd").wait_for(timeout=20000); nt = [f for f in got() if f.endswith("_note.json")]; q = json.load(open(nt[0])) if nt else {}; check("字、圖先送到了，寫著後面有幾段影片", q.get("text") == "這兩桿的線歪掉了" and q.get("imgs") == 1 and q.get("vids") == len(V), q); base = set(got())
        ct = await pg.locator(".sw-lsnd").inner_text(); print("  ", ct.replace("\n", "｜")); check("同意書：兩句話，不寫幾桿、幾 MB、刪除", all(x in ct for x in ("同意書", "無償提供作者研究", "長期保存，不公開", "作者和 AI 會看", "同意並上傳", "不同意")) and "MB" not in ct and "刪" not in ct and "除錯" not in ct); await shot("ask")
        await pg.set_viewport_size({"width": W, "height": 600}); await pg.wait_for_timeout(200); bx = await pg.evaluate("[...document.querySelectorAll('.sw-lsnd>div>button')].map(e=>{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})"); await pg.set_viewport_size({"width": W, "height": 740}); check("矮的手機：兩顆鍵都看得到", bx == [True, True], bx)
        await pg.locator(".sw-lsnd .sw-lno").click(); await pg.wait_for_timeout(700); check("按「不同意」：影片不傳，還勾著、可以再按「傳送」", set(got()) == base and "傳送（%d 段）" % len(V) in await lab(), await lab()); await lact.click(); await pg.locator(".sw-lsnd").wait_for()
        await pg.evaluate("()=>{window.__st=[];window.__pc=[];new MutationObserver(()=>{const q=document.querySelector('.sw-lsvp .sw-lpct');if(q&&window.__pc[window.__pc.length-1]!==q.textContent)window.__pc.push(q.textContent);const e=document.querySelector('.sw-lsvp small');if(e&&e.textContent&&window.__st[window.__st.length-1]!==e.textContent)window.__st.push(e.textContent)}).observe(document.body,{subtree:true,childList:true,characterData:true})}")
        # 中途斷線一次（第 3 塊起擋 2 秒），要接著傳完
        cut = {"n": 0}
        async def route(r):
            cut["n"] += 1
            await (r.abort() if 4 <= cut["n"] <= 5 else r.continue_())
        await pg.route("**/app/chunk", route); cdp = await ctx.new_cdp_session(pg); await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 20, "downloadThroughput": 5e6, "uploadThroughput": 6e6})
        await pg.locator(".sw-lsnd .sw-lok").click(); await pg.wait_for_timeout(2500)
        if await pg.locator(".sw-lsvp").count(): await shot("run")
        await pg.locator(".sw-wmsg", has_text="謝謝你的回報").wait_for(timeout=180000); await pg.wait_for_timeout(400); await shot("done"); st = await pg.evaluate("window.__st"); print("  步驟：", [x.replace("\n", "｜") for x in st][:14])
        j = "".join(st); check("每一段、每一步都寫出來", all(x in j for x in ("第 1／%d 段" % len(V), "第 %d／%d 段" % (len(V), len(V)), "讀影片", "剪出", "傳送 ", "伺服器檢查", "連線斷了，再試一次")), st)
        pc = [int(x.strip("%")) for x in await pg.evaluate("window.__pc") if x.strip("%").isdigit()]; mb = [x for x in st if "傳送" in x and "段" in x]; tot = sum(os.path.getsize(f) for f in got() if f.endswith((".mp4", ".mov"))) / 1048576
        check("百分比從頭走到尾、只往前（%d 個不同的數字，最後 %s%%）" % (len(set(pc)), pc[-1] if pc else "?"), len(set(pc)) >= 25 and pc == sorted(pc) and pc[-1] >= 95 and max(b - a for a, b in zip(pc, pc[1:])) <= 20, pc)
        check("傳了幾 MB 一直在動（%.0f MB 跳了 %d 次）" % (tot, len(mb)), len(mb) > tot / 2, mb[:12])
        F = [f for f in got() if f not in base]; vs = [f for f in F if f.endswith((".mp4", ".mov"))]; check("伺服器收到 %d 段，沒有半個檔" % len(V), len(vs) == len(V) and len(F) == len(V), F)
        sys.path.insert(0, os.path.join(R, "scripts")); from swing_meta import find
        n = [len(json.loads(find(f)["MIsw"])["shots"]) for f in vs]; dec = [subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vsync", "0", "-f", "null", "-"], capture_output=True, text=True).stderr for f in vs]; dec = ["\n".join(x for x in d.splitlines() if "[null @" not in x) for d in dec]; check("收到的每一段都播得完、桿數和清單一樣（%d 桿）" % N, sum(n) == N and not any(dec), (n, dec))
        await pg.locator(".sw-lback").click(); await pg.wait_for_url("**/about.html"); await pg.locator(".sx-note").click(); await pg.wait_for_timeout(400); check("返回到設定；再進「回報問題」是空的", (await pg.locator(".nt-k").inner_text()).split() == ["圖片", "影片"] and await pg.locator(".nt-t").input_value() == "")
        # 什麼都不寫、只傳一段
        async def one():
            await pg.goto(SITE + "/reports/index.html"); await pg.goto(note); await pg.wait_for_timeout(500); await pg.locator(".nt-k button").nth(1).click(); await pg.locator(".sw-lib.snd .sw-lcard").first.wait_for(timeout=20000); await pg.wait_for_timeout(500); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-lact").click(); await pg.wait_for_url("**/about.html#note"); await pg.wait_for_timeout(500); await pg.locator(".nt-go").click(); await pg.wait_for_url("**/swing.html#send=go")
        await one(); await pg.locator(".sw-lsnd").wait_for(timeout=20000); check("傳過的標「已傳」；不寫字也能只傳影片", await pg.locator(".sw-lcard em", has_text="已傳").count() == len(V))
        # 最後一步的回覆沒收到（斷線）、伺服器把半個檔清掉了（離開太久）：都要自己好，不能多一個檔
        k = len(got()); hit = {"d": 0, "g": 0}
        async def r1(r):
            hit["d"] += 1
            if hit["d"] == 1: await r.fetch(); return await r.abort()
            await r.continue_()
        async def r2(r):
            hit["g"] += 1
            if hit["g"] == 2: return await r.fulfill(status=410, headers={"Access-Control-Allow-Origin": "*"}, body='{"ok":0,"why":"gone"}')
            await r.continue_()
        await pg.route("**/app/done", r1); await pg.route("**/app/chunk", r2); await pg.locator(".sw-lsnd .sw-lok").click(); await pg.locator(".sw-wmsg", has_text="謝謝你的回報").wait_for(timeout=60000); await pg.unroute("**/app/done"); await pg.unroute("**/app/chunk", r2)
        check("最後的回覆沒收到、半個檔被清掉：自己重傳，只多一個檔", len(got()) == k + 1 and hit["d"] == 2 and hit["g"] > 3, (len(got()) - k, hit))
        # 停止、傳到一半關掉
        await one(); await pg.locator(".sw-lsnd").wait_for(timeout=20000); await pg.locator(".sw-lsnd .sw-lok").click(); await pg.wait_for_timeout(1800); await pg.locator(".sw-lsvp .sw-lno").click(); await pg.locator(".sw-ltoast", has_text="停了").wait_for(timeout=9000); check("按「停止」：停下來、清單還在、那一段還勾著", "傳送（1 段）" in await pg.locator(".sw-lact").inner_text())
        s.kill(); await pg.wait_for_timeout(3700); await pg.locator(".sw-lact").click(); await pg.locator(".sw-lsnd .sw-lok").click(); await pg.locator(".sw-ltoast", has_text="現在不收影片").wait_for(timeout=20000); check("清單開著時伺服器關了：按傳送也馬上說", True); await shot("closed"); s = server(ver)
        # 選好之後、按送出時收件剛好關了：字留在手機、謝謝，說影片這次沒有傳
        await pg.goto(SITE + "/reports/index.html"); await pg.goto(note); await pg.wait_for_timeout(500); await pg.locator(".nt-k button").nth(1).click(); await pg.locator(".sw-lib.snd .sw-lcard").first.wait_for(timeout=20000); await pg.wait_for_timeout(500); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-lact").click(); await pg.wait_for_url("**/about.html#note"); await pg.wait_for_timeout(500); await pg.locator(".nt-t").fill("剛好關了"); s.kill(); await pg.wait_for_timeout(300); await pg.locator(".nt-go").click(); await pg.locator(".sw-wmsg", has_text="影片這次沒有傳").wait_for(timeout=30000); t = clean(await pg.locator(".sw-wmsg").inner_text()); check("按送出時剛好關了：謝謝＋影片這次沒有傳，字留在手機等補送", "謝謝你的回報" in t and await pg.evaluate("MINOTE.left()") == 1, t); await shot("late")
        ov = await pg.evaluate("document.documentElement.scrollWidth-innerWidth"); check("沒有超出畫面、沒有錯誤", ov <= 0 and not errs, (ov, errs)); await b.close()
    os.remove(VF); print("全部通過" if not fails else "BAD %d：%s" % (len(fails), fails)); sys.exit(bool(fails))
asyncio.run(main())
