"""選人（暫存區 → 存檔卡片的「選人」→ 這裡有幾個人 → 他的揮桿 → 存成一支；使用者 2026-12-27）走完整流程。
    python3 tests/swing_who.py 影片A_z70.mp4 影片B_z70.mp4 …（2–12 段，同一天）[light|dark] [寬度] [--prof 資料夾] [--ids 結果.json] [--out 資料夾] [--nosave] [--who 第幾位] [--two]
先在專案根目錄開 python3 -m http.server（SWING_PORT，預設 8765）。iPhone 錄的 H.264 要 Chrome。
--prof：留著用的瀏覽器資料夾（已經加過、找好揮桿的影片不用再加一次）；沒有就從「＋ 相簿」加（一段約一分鐘）。
--ids：把瀏覽器裡分出來的結果寫成 json（段落的時間、擊球秒數、第幾位），拿去和離線的逐桿比（scripts/swing_who/cmpweb.py；答案不進版控）。
--two：存檔那一次點兩個人（同一個人被拆成兩個時就這樣用）。
檢查：什麼時候出現「選人」、超過 12 段變淡、進度和停止、人數和桿數、拿掉加回、返回一層一層退、存出來的檔有聲音有畫面、來源不標「已存」、第二次用算好的顏色。截圖在 --out（真的人，不進版控）。"""
import asyncio, json, os, re, subprocess, sys, tempfile, time
from playwright.async_api import async_playwright
A = sys.argv[1:]; opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d
V = [a for a in A if re.search(r"\.(mp4|mov)$", a, re.I)]; TH = "dark" if "dark" in A else "light"; W = next((int(a) for i, a in enumerate(A) if a.isdigit() and (i == 0 or not A[i - 1].startswith("--"))), 393); H = 793 if W > 370 else 740
O = opt("--out", f"/tmp/swing_who_{TH}{W}"); os.makedirs(O, exist_ok=True); fails = []; URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"), flush=True)
    if not c: fails.append(n)
FIT = """()=>{const v=e=>{const r=e.getBoundingClientRect();return r.width>0&&getComputedStyle(e).visibility!=='hidden'},bad=[],W=innerWidth;document.querySelectorAll('.sw-who b,.sw-who span,.sw-who em,.sw-who h3,.sw-who p,.vs-row[data-k=who] *').forEach(e=>{if(!v(e)||e.closest('svg'))return;const r=e.getBoundingClientRect(),f=parseFloat(getComputedStyle(e).fontSize);if(r.right>W+0.5||r.left<-0.5)bad.push('出界 '+e.textContent);if(e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline')bad.push('截斷 '+e.textContent);if(f<16&&e.textContent.trim())bad.push('字 '+f+' '+e.textContent)});const a=document.querySelector('.sw-who .sw-lact'),b=document.querySelector('.sw-who .bksq');if(a&&b){const p=a.getBoundingClientRect(),q=b.getBoundingClientRect();if(p.right>q.left-4)bad.push('存檔和返回重疊');if(p.height<60)bad.push('存檔太矮')}if(document.documentElement.scrollWidth>W)bad.push('橫向捲動');return bad}"""
async def main():
    async with async_playwright() as p:
        prof = opt("--prof") or tempfile.mkdtemp(prefix="who_")
        ctx = await p.chromium.launch_persistent_context(prof, channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"], viewport={"width": W, "height": H}, device_scale_factor=2, color_scheme=TH, accept_downloads=True)
        pg = ctx.pages[0]; errs = []; dls = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("download", lambda d: dls.append(d))
        sh = lambda n, full=False: pg.screenshot(path=f"{O}/{n}.png", full_page=full); fit = lambda: pg.evaluate(FIT); L = lambda: pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,chk:m.chk,t:m.t,saved:m.saved||0,loc:m.loc,key:m.key}))")
        await pg.goto(URL); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t)}", TH); await pg.reload(); await pg.wait_for_timeout(900)
        await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(900); have = {m["key"].split("|")[0] for m in await L() if m.get("key")}
        for v in V:
            if os.path.basename(v) not in have: await pg.locator(".sw-ladd").click(); await pg.set_input_files(".sw-impin", [v]); await pg.wait_for_timeout(2000)
        names = [os.path.basename(v) for v in V]
        while True:
            a = [m for m in await L() if m.get("key") and m["key"].split("|")[0] in names]
            if len(a) == len(V) and all(m["chk"] == 1 for m in a): break
            await pg.wait_for_timeout(3000)
        ids = sorted(m["id"] for m in a); allm = await L(); await pg.wait_for_timeout(800); sv0 = {m["id"]: m["saved"] for m in a}
        pick = lambda q: pg.evaluate("ids=>{const c=[...document.querySelectorAll('.sw-lcard')];const on=c.filter(e=>e.classList.contains('on'));on.forEach(e=>e.click());ids.forEach(i=>document.querySelector(`.sw-lcard[data-id='${i}']`).click())}", q)
        await pg.locator(".sw-lsel").click(); await pick(ids[:1]); await pg.locator(".sw-lact").first.click(); await pg.wait_for_timeout(300); check("只選一段：沒有「選人」", not await pg.locator(".vs-row[data-k=who]").count()); await pg.locator(".sw-lmodal .sw-lno").click()
        if len(allm) > 12:
            await pick([m["id"] for m in allm][:13]); await pg.locator(".sw-lact").first.click(); await pg.wait_for_timeout(300); r = pg.locator(".vs-row[data-k=who]"); d = set(time.strftime("%Y%m%d", time.localtime(m["t"] / 1000)) for m in allm[:13])
            if len(d) == 1: check("選 13 段：「選人」變淡、寫「一次最多 12 段」、按不到", await r.is_disabled() and "一次最多 12 段" in await r.inner_text(), await r.inner_text()); check("版面", not await fit(), await fit()); await sh("1_card13")
            else: check("不同天：不出現", not await r.count())
            await pg.locator(".sw-lmodal .sw-lno").click()
        await pick(ids); await pg.locator(".sw-lact").first.click(); await pg.wait_for_timeout(300); r = pg.locator(".vs-row[data-k=who]"); check("選 %d 段：存檔卡片最下面一列「選人　實驗」" % len(ids), await r.count() == 1 and re.sub(r"\s", "", await r.inner_text()) == "選人實驗選一位", await r.inner_text()); check("版面", not await fit(), await fit()); await sh("1_card")
        # 停止：回到選取，選好的還在
        await r.click(); await pg.wait_for_timeout(750)   # 0.6 秒內按同一個位置會被防連點擋掉（ask.js）
        if await pg.locator(".sw-lsvp").count():
            check("進度面板寫「找人」", "找人" in await pg.locator(".sw-lsvp").inner_text()); await pg.locator(".sw-lsvp .sw-lno").click(); await pg.wait_for_timeout(400)
            check("按停止：面板關掉、選好的還在", not await pg.locator(".sw-lmodal").count() and await pg.locator(".sw-lcard.on").count() == len(ids) and not await pg.locator(".sw-who").count())
        else: await pg.locator(".sw-who .bksq").last.click(); await pg.wait_for_timeout(200)   # 兩三桿、算過的一下就好了，來不及按停止
        async def find():
            await pg.locator(".sw-lact").first.click(); await pg.wait_for_timeout(200); t0 = time.time(); await pg.locator(".vs-row[data-k=who]").click(); shot = 0
            while not await pg.locator(".sw-who").count():
                if not shot and await pg.locator(".sw-lpct").count() and int((await pg.locator(".sw-lpct").inner_text()).rstrip("%") or 0) >= 30: shot = 1; await sh("2_finding")
                if time.time() - t0 > 900: break
                await pg.wait_for_timeout(100)
            return time.time() - t0
        async def nxt(): await pg.locator(".sw-who .sw-lact").click(); await pg.wait_for_timeout(300)
        s1 = await find(); await pg.wait_for_timeout(500); R = await pg.evaluate("()=>window.__swing.whoLast"); print("  找人 %.1f 秒" % s1, [len(q["i"]) for q in R["people"]], "看不出來", len(R["unsure"]), R["lg"])
        if opt("--ids"): json.dump(R, open(opt("--ids"), "w"))
        n = len(R["people"]); np = 0
        if n > 1:
            tx = await pg.locator(".sw-wman").all_inner_texts(); check("「這裡有 %d 個人」，每人一張大圖＋桿數" % n, f"這裡有 {n} 個人" in await pg.locator(".sw-whd").inner_text() and [int(re.sub(r"\D", "", t)) for t in tx] == [len(q["i"]) for q in R["people"]] and await pg.locator(".sw-wman img").count() == n, tx); check("版面", not await fit(), await fit()); await sh("3_people", True)
            np = min(n, int(opt("--who", 1))) - 1; check("還沒點：下一步不能按", await pg.locator(".sw-who .sw-lact").is_disabled()); await pg.locator(".sw-wman").nth(np).click(); await sh("3_picked"); await nxt()
        me = len(R["people"][np]["i"]); cells = pg.locator(".sw-wcell:not(.add)"); bt = pg.locator(".sw-who .sw-lact"); lab = await cells.locator("span").all_inner_texts()
        check("他的揮桿：%d 個小圖都亮著，下面「第 N 洞」或時間，存檔（%d 桿）" % (me, me), await cells.count() == me and await pg.locator(".sw-wcell.on").count() == me and all(re.fullmatch(r"第\s*\d+\s*洞|\d\d:\d\d", t) for t in lab) and f"存檔（{me} 桿）" in await bt.inner_text(), (lab, await bt.inner_text())); check("版面", not await fit(), await fit()); await sh("4_his", True); await sh("4_his_top")
        await cells.nth(0).click(); check("點一下拿掉：變淡、桿數少一", await pg.locator(".sw-wcell:not(.add).on").count() == me - 1 and (f"（{me - 1} 桿）" in await bt.inner_text() or me == 1)); await pg.wait_for_timeout(150); await sh("5_off"); await cells.nth(0).click(); check("再點加回來", f"（{me} 桿）" in await bt.inner_text())
        if await pg.locator(".sw-wcell.add").count(): check("還有他嗎：預設不放", "還有他嗎？" in await pg.locator(".sw-who").inner_text() and not await pg.locator(".sw-wcell.add.on").count())
        await pg.locator(".sw-who .bksq").click(); await pg.wait_for_timeout(200)
        if n > 1: check("返回：回到有幾個人", await pg.locator(".sw-wman").count() == n); await pg.locator(".sw-who .bksq").click(); await pg.wait_for_timeout(200)
        check("再返回：回暫存區，選好的還在", not await pg.locator(".sw-who").count() and await pg.locator(".sw-lcard.on").count() == len(ids) and await pg.locator(".sw-lgrid").is_visible())
        s2 = await find(); await pg.wait_for_timeout(300); R2 = await pg.evaluate("()=>window.__swing.whoLast"); check("第二次用算好的（%.1f 秒 → %.1f 秒），分出來一樣" % (s1, s2), R2["lg"]["cached"] >= len(R["ids"]) - R["lg"]["none"] and [q["i"] for q in R2["people"]] == [q["i"] for q in R["people"]], R2["lg"])
        mt = await pg.evaluate("async id=>{const m=await window.__swing.lib.meta(id);return JSON.stringify(m.who)}", ids[0]); check("影片庫只存顏色數字（這一段 %d 個字），沒有圖" % len(mt), "data:" not in mt and len(mt) < 4000, mt[:200])
        if "--nosave" not in A:
            if n > 1:
                await pg.locator(".sw-wman").nth(np).click()
                if "--two" in A: k2 = (np + 1) % n; await pg.locator(".sw-wman").nth(k2).click(); me += len(R["people"][k2]["i"])
                await nxt()
            if me > 2: await pg.locator(".sw-wcell:not(.add)").nth(me - 1).click(); me -= 1
            t0 = time.time(); await bt.click(); shot = 0
            while not dls and time.time() - t0 < 1800:
                if not shot and await pg.locator(".sw-lprev").count(): shot = 1; await pg.wait_for_timeout(1500); await sh("6_saving")
                await pg.wait_for_timeout(300)
            check("存成一支（%.0f 秒）" % (time.time() - t0), len(dls) == 1, await pg.locator("body").inner_text() if not dls else "")
            if dls:
                f = f"{O}/{dls[0].suggested_filename}"; await dls[0].save_as(f); await pg.wait_for_timeout(1500); await sh("7_done"); q = await pg.evaluate("()=>window.__swing.lastLibTj"); pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", f], capture_output=True, text=True).stdout)
                print("  檔案", os.path.basename(f), round(os.path.getsize(f) / 1e6, 1), "MB", pr["format"]["duration"], q); check("檔名有「一位」（兩個人是「選人」）、%d 桿、每一桿都錄到、720×1280、有聲音" % me, ("選人" if "--two" in A else "一位") in f and q["shots"] == me and not q["fails"] and any(s.get("height") == 1280 for s in pr["streams"]) and any(s["codec_type"] == "audio" for s in pr["streams"]), (q, pr))
                sv1 = {m["id"]: m["saved"] for m in await L() if m["id"] in sv0}; check("來源那幾段沒有被標「已存」", sv1 == sv0, (sv0, sv1)); check("存完回到他的揮桿", await pg.locator(".sw-wcell").count() > 0 and not await pg.locator(".sw-lmodal").count())
        if n > 1 and len(R["people"][1]["i"]) > 1:   # 超過上限（把上限改成 1 來試）：照樣列出來，點兩個一起存（同一個人被拆成兩個；2026-12-30 礁溪 10–18 洞分出 5 個）
            await pg.evaluate("()=>localStorage.setItem('__swing_cfg',JSON.stringify({who:{max:1}}))"); await pg.reload(); await pg.wait_for_timeout(900); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(900); await pg.locator(".sw-lsel").click(); await pick(ids); await find(); await pg.wait_for_timeout(300)
            R3 = await pg.evaluate("()=>window.__swing.whoLast"); two = len(R3["people"][0]["i"]) + len(R3["people"][1]["i"]); check("超過上限也照樣列出來，寫兩個都點", await pg.locator(".sw-wman").count() == len(R3["people"]) and "兩個都點" in await pg.locator(".sw-wtip").inner_text())
            await pg.locator(".sw-wman").nth(0).click(); await pg.locator(".sw-wman").nth(1).click(); check("點兩個：桿數加起來", f"（{two} 桿）" in await bt.inner_text(), await bt.inner_text()); check("版面", not await fit(), await fit()); await sh("8_over"); await nxt(); check("選到的揮桿：兩個人的都在、照先後排", await cells.count() == two and "選到的揮桿" in await pg.locator(".sw-whd").inner_text() and f"存檔（{two} 桿）" in await bt.inner_text()); check("版面", not await fit(), await fit()); await sh("9_two")
            await pg.locator(".sw-who .bksq").click(); await pg.wait_for_timeout(200); check("返回：剛才點的還在", await pg.locator(".sw-wman.on").count() == 2); await pg.evaluate("()=>localStorage.removeItem('__swing_cfg')")
        lg = await pg.evaluate("async()=>{try{return MILOG.text()}catch(e){return ''}}"); print("  紀錄：", *[l[:260] for l in lg.split("\n") if "選人" in l][-6:], sep="\n    ")
        check("沒有網頁錯誤", not errs, errs[:3]); await ctx.close()
    print("全部通過" if not fails else f"沒過 {len(fails)}：" + "、".join(fails)); sys.exit(bool(fails))
asyncio.run(main())
