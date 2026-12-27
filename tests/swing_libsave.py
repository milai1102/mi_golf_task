"""暫存區存檔、回看的錄影時間、全段、備註（使用者 2026-12-21）。
    python3 tests/swing_libsave.py 影片.y4m [dark|light] [寬度]     # y4m 同 swing_flow.py；先在專案根目錄開 python3 -m http.server 8765（或設 SWING_PORT）。約 2 分鐘，截圖在 /tmp/swing_libsave_*.png
檢查：回看上緣寫「12/21 15:32・1:05 第 1 桿」、「全段」從 0 秒播到結尾（不放大、沒有開關、沒有刪除），點 1 回到那一桿；
全段時刻度上寫時間、影片最下緣一條進度條；存大檔（saveBigMB 設極小）先騰記憶體、存完放回去、手機上按「存入相簿」才交；
備註寫進影片庫、卡片看得到、存出去的 MIsw.note 有；除錯紀錄只有字數；暫存區選兩段 → 存檔 → 原始檔案／全部 N 桿：電腦一段一段下載、MIsw 對、卡片變「已存」；沒選就按寫「先點選要存的影片」。
另一種：真的 iPhone 錄的長影片（2026-12-21 iPhone v482：好幾段合成「全部桿＋軌跡」，第二段起畫面停住、資訊列一直是第 1 桿）
    python3 tests/swing_libsave.py --real tests/fixtures/libtj_1221.json [--sim decslow|nodec,elstall|nodec,playrej|nodec,eldead] [--cpu 4] [--tjcache 檔] [--out 資料夾]
    影片從 fixture 的 dir（或環境變數 SWING_INBOX，要在專案根目錄底下，http 伺服器讀得到；可以用符號連結）讀，放進影片庫、配上 fixture 的揮桿時間，選全部 → 存檔 →「全部桿＋軌跡」；--cpu 只在錄製時放慢；--tjcache 存／讀算好的軌跡（第二次起不用重算）。
    iPhone 錄的 H.264 要 Chrome 才解得開（channel="chrome"）。檢查：每一桿都做完（除錯紀錄「錄製每一桿」沒有失敗、播到結尾）、存出來的影片沒有停住超過 1.2 秒的畫面（ffmpeg freezedetect，片尾總表除外）、長度≈每一桿＋片尾總表、每 0.5 秒一格的總覽圖在 --out。"""
import asyncio, sys, os, re, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from swing_meta import find
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; TH = sys.argv[2] if len(sys.argv) > 2 else "dark"; W = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 393; O = f"/tmp/swing_libsave_{TH}{W}_"; fails = []
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
TL = "()=>{const s=document.querySelector('.sw-stage'),v=s.querySelector('video'),j=s.querySelector('.sw-jog').getBoundingClientRect(),R=s.getBoundingClientRect(),vis=e=>e&&getComputedStyle(e).display!=='none',lab=[...s.querySelectorAll('.sw-tmk')].map(e=>({t:e.textContent,r:e.getBoundingClientRect()})).filter(o=>o.r.right>j.left&&o.r.left<j.right),bar=s.querySelector('.sw-abar'),br=bar&&bar.getBoundingClientRect(),fill=bar&&bar.firstChild.getBoundingClientRect(),others=[...s.querySelectorAll('.sw-step,.sw-acts button,.sw-keys button,.sw-msg')].filter(x=>getComputedStyle(x).display!=='none'&&!x.hidden).map(x=>x.getBoundingClientRect()).filter(b=>b.width>0),hit=a=>others.filter(b=>!(b.right<=a.left||b.left>=a.right||b.bottom<=a.top||b.top>=a.bottom)).length,xs=lab.map(o=>(o.r.left+o.r.right)/2);let gap=1e9;for(let i=1;i<xs.length;i++)gap=Math.min(gap,xs[i]-xs[i-1]);return {labs:lab.map(o=>o.t),x0:xs.length?Math.round(xs[0]):null,gap:Math.round(gap),inJog:lab.every(o=>o.r.top>=j.top-0.5&&o.r.bottom<=j.bottom+0.5),labHit:lab.reduce((n,o)=>n+hit(o.r),0),bar:vis(bar),barBottom:br?Math.round(R.bottom-br.bottom):null,barW:br?Math.round(br.width-R.width):null,barHit:br&&vis(bar)?hit(br):0,frac:br&&vis(bar)&&br.width?+(fill.width/br.width).toFixed(3):null,pos:+(v.currentTime/v.duration).toFixed(3),pill:!!s.querySelector('.sw-atime'),tlab:!!s.querySelector('.sw-tlab.on'),fs:lab.length?getComputedStyle(s.querySelector('.sw-tmk')).fontSize:null}}"
async def toast(pg):
    """存好之後面板自己關掉，只冒一行字（2026-12-22）：回那一行字；面板還在就回空的"""
    try: await pg.locator(".sw-ltoast", has_text="存好了").wait_for(timeout=3000)
    except Exception: return ""
    return "" if await pg.locator(".sw-lsvp").count() else await pg.locator(".sw-ltoast").last.inner_text()


TOLIB = "()=>{const S=window.__swing;S.vids.forEach(v=>{if(v.bg)v.bg.x=true});S.replaceAll=true;S.libShow('cam')}"   # 從相機那一串進暫存區（畫面上是「空間不夠 → 去暫存區」；回看的「暫存區」鍵 2026-12-27 拿掉）
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y4M])
        ctx = await b.new_context(viewport={"width": W, "height": 740 if W < 700 else 800}, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, permissions=["camera", "microphone"], accept_downloads=True)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); dls = []; pg.on("download", lambda d: dls.append(d))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-swing-debug','1');localStorage.setItem('mi-theme','%s');return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-lib');q.onsuccess=q.onerror=q.onblocked=()=>r()})}" % TH); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000); await pg.wait_for_timeout(1200)
        async def rec(secs, n):
            await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(int(secs * 1000)); await pg.locator(".sw-rec").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=8000)
            for i in range(100):
                await pg.wait_for_timeout(300)
                if await pg.evaluate("n=>window.__swing.cam.clips===n&&!!window.__swing.lastClip&&!document.querySelector('.sw-lthumb em.busy')", n): break
        await rec(12, 1); await rec(12, 2); await pg.wait_for_timeout(1500)
        L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,secs:m.secs,t:m.t}))"); print("  影片庫：", L)
        # 回看：上緣的時間・長度、第 N 桿、備註
        await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(900)
        top = await pg.evaluate("()=>{const sb=document.querySelector('.sw-shotbar');if(!sb)return null;const r=sb.getBoundingClientRect(),kids=[...sb.children].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.getBoundingClientRect());let ov=false;for(let i=1;i<kids.length;i++)if(kids[i].top<kids[i-1].bottom-0.5&&kids[i-1].top<kids[i].bottom-0.5&&kids[i].left<kids[i-1].right-0.5&&kids[i-1].left<kids[i].right-0.5)ov=true;return {t:sb.textContent,ov,in:kids.every(k=>k.left>=r.left-0.5&&k.right<=r.right+0.5),nt:!!sb.querySelector('.sw-snote')}}")
        L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,secs:m.secs,t:m.t}))"); nsw = L[0]["n"] or 0; print("  回看之後：", L)
        check("回看上緣：錄影的「月/日 時:分」＋「備註」，沒有別的，不重疊、不出界", bool(top) and re.search(r"\d{1,2}/\d{1,2} \d\d:\d\d", top["t"]) and "桿" not in top["t"] and "影片" not in top["t"] and top["nt"] and not top["ov"] and top["in"], top)
        await pg.screenshot(path=O + "strip.png")
        FIT = "()=>{const r=e=>e&&e.getBoundingClientRect(),tb=r(document.querySelector('.sw-tbar')),m=document.querySelector('.sw-stage>.sw-msg'),mv=m&&getComputedStyle(m).display!=='none'&&m.textContent,ac=r(document.querySelector('.sw-acts')),mr=mv?r(m):null,row=[...document.querySelectorAll('.sw-lwhole,.sw-list button')].map(r);const wide=innerWidth>900;return {msg:mv||'',scroll:document.scrollingElement.scrollHeight-innerHeight,rowOk:row.every(b=>b.bottom<=(wide?innerHeight:tb.top)+0.5&&b.top>=0),msgAct:!(mr&&ac&&getComputedStyle(document.querySelector('.sw-acts')).display!=='none'&&mr.right>ac.left&&mr.bottom>ac.top&&mr.top<ac.bottom)}}"
        for k in range(2):
            f = await pg.evaluate(FIT); check("回看%s：「全段／1」整排在工具列上面、頁面不能捲、狀態字不蓋開關" % ("（算軌跡中…）" if f["msg"] else ""), f["rowOk"] and f["scroll"] <= 1 and f["msgAct"], f)
            if k == 0:
                for i in range(60):
                    if not (await pg.evaluate(FIT))["msg"]: break
                    await pg.wait_for_timeout(500)
        await pg.locator(".sw-snote").click(); await pg.locator(".sw-lnote textarea").wait_for(timeout=3000); ph = await pg.locator(".sw-lnote textarea").get_attribute("placeholder"); await pg.screenshot(path=O + "note_ask.png")
        await pg.locator(".sw-lnote textarea").fill("木桿兩次"); await pg.locator(".sw-lnote .sw-lok").click(); await pg.wait_for_timeout(500)
        nm = await pg.evaluate("async id=>(await window.__swing.lib.meta(id)).note", L[0]["id"]); nt = await pg.locator(".sw-snote").text_content()
        check("備註：例字「唸一句：7 鐵兩次 大右曲」、確認後上緣寫備註、存進影片庫", ph == "唸一句：7 鐵兩次 大右曲" and "木桿兩次" in nt and nm == "木桿兩次", (ph, nt, nm)); await pg.screenshot(path=O + "note.png")
        logtxt = await pg.evaluate("async()=>{try{return MILOG.text()}catch(e){return ''}}")
        if logtxt: check("除錯紀錄不寫備註的字", "木桿兩次" not in logtxt and "備註" in logtxt, logtxt[-300:])
        # 全段
        if nsw:
            await pg.locator(".sw-lwhole").click(); await pg.wait_for_timeout(1500)
            st = await pg.evaluate("()=>{const S=window.__swing;const v=document.querySelector('.sw-stage video');return {all:!!S.allSeg,whole:!!S.whole,ct:v.currentTime,paused:v.paused,dur:v.duration,on:document.querySelector('.sw-lwhole').classList.contains('on'),swOn:document.querySelectorAll('.sw-list button.on').length,del:!!document.querySelector('.sw-tbar .sw-del:not(:disabled)'),acts:getComputedStyle(document.querySelector('.sw-acts')).display,t:document.querySelector('.sw-shotbar').textContent,inW:(()=>{const i=document.querySelector('.sw-stage .sw-in'),p=document.querySelector('.sw-stage .sw-pane');return i.getBoundingClientRect().width<=p.getBoundingClientRect().width+1})()}}")
            check("點「全段」：從 0 秒開始播、整段不放大、沒有開關、「刪除」按得到、清單的桿都沒亮", st["all"] and st["whole"] and st["on"] and st["swOn"] == 0 and st["del"] and st["acts"] == "none" and st["ct"] < 1.6 and not st["paused"] and st["inW"], st)
            await pg.screenshot(path=O + "whole.png")
            tape = await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');v.pause();v.currentTime=v.duration-0.3;return new Promise(r=>setTimeout(()=>r({ct:v.currentTime,dur:v.duration}),700))}")
            check("全段：可以停在影片最後（整段都在範圍裡）", tape["ct"] > tape["dur"] - 1, tape)
            # 全段：刻度上寫時間、影片最下緣一條細的進度條（2026-12-21 使用者：浮在上面跳動的「0:10 / 0:12」不是主流的做法）
            await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');v.pause();v.currentTime=v.duration*0.55;return new Promise(r=>setTimeout(r,700))}")
            jb = await pg.locator(".sw-stage .sw-jog").bounding_box(); y = jb["y"] + jb["height"] / 2; x0 = jb["x"] + jb["width"] / 2
            await pg.mouse.move(x0, y); await pg.mouse.down(); await pg.mouse.move(x0 + 20, y, steps=2); await pg.wait_for_timeout(150); d0 = await pg.evaluate(TL)
            await pg.mouse.move(x0 + 140, y, steps=8); await pg.wait_for_timeout(250); d1 = await pg.evaluate(TL); await pg.screenshot(path=O + "whole_drag.png")
            await pg.mouse.up(); await pg.wait_for_timeout(900); d2 = await pg.evaluate(TL)
            rx = r"^\d+:\d\d$"; okd = lambda d, z=True: len(d["labs"]) >= 2 and all(re.match(rx, t) for t in d["labs"]) and d["labs"] == sorted(d["labs"]) and d["gap"] >= 80 and d["inJog"] and d["labHit"] == 0 and d["bar"] and d["barBottom"] == 0 and abs(d["barW"]) <= 1 and d["barHit"] == 0 and d["frac"] is not None and (abs(d["frac"] - d["pos"]) < 0.03 or not z) and not d["pill"] and not d["tlab"]
            check("全段：刻度上寫時間（%s，間隔 %s px、%s）、跟著滾輪走、最下緣進度條＝整段播到哪裡（%.0f%%）、沒有浮動的時間、不蓋 ‹ › 和其他鍵" % ("、".join(d1["labs"]), d1["gap"], d1["fs"], (d1["frac"] or 0) * 100), okd(d1, False) and d1["frac"] < d0["frac"] and okd(d2) and (d1["x0"] != d0["x0"] or d1["labs"] != d0["labs"]) and 0.3 < d2["pos"] < 0.7, (d0, d1, d2))
            await pg.screenshot(path=O + "whole_time.png")
            await pg.locator(".sw-list button").first.click(); await pg.wait_for_timeout(1200)
            st2 = await pg.evaluate("()=>({all:!!window.__swing.allSeg,on:document.querySelector('.sw-list button').classList.contains('on'),w:document.querySelector('.sw-lwhole').classList.contains('on'),t:document.querySelector('.sw-shotbar').textContent})")
            check("再點 1：回到第 1 桿", not st2["all"] and st2["on"] and not st2["w"], st2)
            d3 = await pg.evaluate(TL); check("一般的一桿：刻度不寫時間、沒有進度條", not d3["labs"] and not d3["bar"], d3)
        else: print("  （第一段沒有揮桿，「全段」不出現）"); check("沒有揮桿的那一段沒有「全段」", await pg.locator(".sw-lwhole").count() == 0)
        # 回看 → 存檔 → 原始檔案：MIsw 有 note；門檻設成極小＝當成大檔，先騰記憶體（停背景軌跡、放掉影片的解碼），存完放回去（2026-12-21）
        await pg.evaluate("()=>{SWING.CFG.saveBigMB=0.0001;SWING.CFG.memMaxMB=0.0001;window.__lg0=(window.__swing.dbg||[]).length}")
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq [data-k=raw]").click()
        for i in range(60):
            await pg.wait_for_timeout(300)
            if len(dls) >= 1: break
        await pg.wait_for_timeout(500)
        if await pg.locator(".sw-ov .sw-cxl", has_text="關閉").count(): await pg.locator(".sw-ov .sw-cxl", has_text="關閉").click(); await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(1200); dg = await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');return {log:(window.__swing.dbg||[]).slice(window.__lg0).filter(l=>/存大檔先騰記憶體/.test(l)).map(l=>l.slice(0,200)),hold:!!window.__swing.tjHold,src:!!(v&&v.getAttribute('src')),rs:v?v.readyState:-1}}")
        dk = await pg.evaluate("()=>(window.__swing.dbg||[]).slice(window.__lg0).filter(l=>/存檔輸出/.test(l)).map(l=>l.slice(9,160))"); await pg.evaluate("()=>{delete SWING.CFG.memMaxMB}")
        check("回看存原始檔案（門檻設極小）：寫成磁碟上的一個檔（%s），不讀進記憶體" % " | ".join(dk), len(dk) == 1 and '"how":"disk"' in dk[0], dk)
        check("大檔（門檻設極小）：存之前先騰記憶體（回看）、存完軌跡恢復、影片放回去", len(dg["log"]) == 1 and "回看" in dg["log"][0] and not dg["hold"] and dg["src"] and dg["rs"] >= 1, dg)
        if dls: mi = json.loads(find(await dls[0].path()).get("MIsw", "{}")); check("回看存原始檔案：MIsw 有 note「木桿兩次」、raw", mi.get("note") == "木桿兩次" and mi.get("raw") is True, mi.get("note"))
        else: check("回看存原始檔案有下載", False)
        # 暫存區
        await pg.evaluate(TOLIB); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        cn = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lcard')].map(c=>{const n=c.querySelector('.sw-lnt');return n?{t:n.textContent,fit:n.getBoundingClientRect().right<=c.getBoundingClientRect().right+0.5}:null})")
        check("暫存區卡片：有備註的那一張寫備註（一行、不出界）", cn[0] and cn[0]["t"] == "木桿兩次" and cn[0]["fit"] and cn[1] is None, cn)
        # 長按（電腦右鍵）一段 →「存檔」→「原始檔案」（使用者 2026-12-21）：走同一個 saveRun，下載一個 _原始 檔、卡片變「已存」
        await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0})}"); nd0 = len(dls)
        await pg.locator(".sw-lcard").first.click(button="right"); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "press.png"); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300)
        q = await pg.locator(".sw-lsvq").inner_text() if await pg.locator(".sw-lsvq").count() else ""; n0c = (await pg.evaluate("async()=>(await window.__swing.lib.list())[0].n"))
        check("長按：有軌跡／只有揮桿／原始檔案一種一列、取消", not q.startswith("刪除") and await pg.locator(".sw-lsvq [data-k=raw]").count() == 1 and "取消" in q and (("・%d 桿" % n0c) in q and "有軌跡" in q and "只有揮桿" in q if n0c else True), (q, n0c)); await pg.screenshot(path=O + "press_kind.png")
        t0 = asyncio.get_event_loop().time(); await pg.locator(".sw-lsvq [data-k=raw]").click()
        for i in range(100):
            await pg.wait_for_timeout(300)
            if not await pg.locator(".sw-lsvp").count(): break
        dtp = asyncio.get_event_loop().time() - t0; pv = await toast(pg)
        assert not await pg.locator(".sw-lsvp").count(), "存好了面板要自己關掉"
        await pg.wait_for_timeout(800); newp = dls[nd0:]; mi = json.loads(find(await newp[0].path()).get("MIsw", "{}")) if newp else {}; tg = await pg.locator(".sw-lcard em").all_inner_texts()
        check("長按 →「存檔」→「原始檔案」：一個 _原始 檔（%.1f 秒）、MIsw raw、那一張變「已存」、面板自己關掉、冒「存好了 1 段」" % dtp, len(newp) == 1 and "_原始" in newp[0].suggested_filename and mi.get("raw") is True and tg[0] == "已存" and "存好了 1 段" in pv, ([d.suggested_filename for d in newp], tg, pv))
        if n0c:
            nd2 = len(dls); await pg.locator(".sw-lcard").first.click(button="right"); await pg.wait_for_timeout(300); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="只有揮桿").click()
            for i in range(100):
                await pg.wait_for_timeout(300)
                if not await pg.locator(".sw-lsvp").count(): break
            assert not await pg.locator(".sw-lsvp").count(), "存好了面板要自己關掉"
            await pg.wait_for_timeout(600); nw = dls[nd2:]; mi = json.loads(find(await nw[0].path()).get("MIsw", "{}")) if nw else {}
            check("長按 →「存檔」→「全部 N 桿」：一個剪好的檔、桿數和影片庫一樣、不是原始檔案", len(nw) == 1 and len(mi.get("shots") or []) == n0c and not mi.get("raw"), ([d.suggested_filename for d in nw], len(mi.get("shots") or []), n0c))
        nd1 = len(dls)
        await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0})}"); await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(600)
        await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600); await pg.evaluate(TOLIB); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
        check("選取：還沒選，「存檔」變淡", await pg.locator(".sw-lact").is_disabled())
        for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
        await pg.screenshot(path=O + "select.png")
        await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); q = await pg.locator(".sw-lsvq").inner_text(); await pg.screenshot(path=O + "ask.png")
        check("好幾段：「已選 N 段（N 桿）」存成一支影片，有軌跡／只有揮桿／取消，沒有「原始檔案」", "存成一支影片" in q and "只有揮桿" in q and not await pg.locator(".sw-lsvq [data-k=raw]").count() and "取消" in q, q)
        await pg.locator(".sw-lsvq .sw-lno").click(); await pg.wait_for_timeout(200); check("取消：沒有存", len(dls) == nd1 and not await pg.locator(".sw-lmodal").count())
        # 選好幾段按存檔＝一律合成一個檔（使用者 2026-12-21：不另外問「怎麼存？」）；合成的檔直接寫進 OPFS 的一個新檔（不進記憶體），電腦直接下載那個檔
        RELIB = "async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0})}"
        async def reopen():
            if await pg.locator(".sw-lib.sel").count(): await pg.locator(".sw-lsel").click()   # 選取中按返回只離開選取
            await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(600); await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600); await pg.evaluate(TOLIB); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        async def pickall():
            await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
            for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
        async def batch(kind):
            n0 = len(dls); t0 = asyncio.get_event_loop().time(); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text=kind).click(); await pg.wait_for_timeout(300); hv = await pg.locator(".sw-lsvh").count()
            for i in range(200):
                await pg.wait_for_timeout(300)
                if not await pg.locator(".sw-lsvp").count(): break
            await pg.screenshot(path=O + "done_%s.png" % ("raw" if kind == "原始檔案" else "all")); dt = asyncio.get_event_loop().time() - t0
            await pg.wait_for_timeout(800); return dls[n0:], dt, hv
        def phash(pth):
            import subprocess
            o = {}
            for st in ("v", "a"):
                r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", st, "-show_packets", "-show_data_hash", "MD5", "-show_entries", "packet=data_hash", "-of", "csv=p=0", str(pth)], capture_output=True, text=True); o[st] = [l.strip() for l in r.stdout.splitlines() if l.strip()]
            return o
        await pg.evaluate(RELIB); await reopen(); await pickall()
        L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,secs:m.secs,t:m.t}))")
        if any(m["n"] for m in L):
            await pg.evaluate("()=>{window.__lg0=(window.__swing.dbg||[]).length}")
            new, dt, hv = await batch("只有揮桿"); infos = [json.loads(find(await d.path()).get("MIsw", "{}")) for d in new]
            dg = await pg.evaluate("()=>{const L=(window.__swing.dbg||[]).slice(window.__lg0);return {n:L.filter(l=>/存大檔先騰記憶體/.test(l)&&/暫存區/.test(l)).length,disk:L.filter(l=>/存檔輸出/.test(l)&&/disk/.test(l)).length,mem:L.filter(l=>/存檔輸出/.test(l)&&/mem/.test(l)).length,hold:!!window.__swing.tjHold}}")
            check("暫存區合成（saveBigMB 設極小）：寫成磁碟上的一個檔、沒有讀進記憶體、交之前騰記憶體一次、結束後軌跡恢復", dg["n"] == 1 and dg["disk"] == 1 and not dg["mem"] and not dg["hold"], dg)
            await pg.evaluate("()=>{delete SWING.CFG.saveBigMB}")
            check("選兩段 → 全部桿（剪好的）：不問怎麼存、一個檔（%.1f 秒）、桿數和影片庫加起來一樣（沒有揮桿的那一段不放）" % dt, not hv and len(new) == 1 and len(infos[0].get("shots") or []) == sum(m["n"] or 0 for m in L) and await pg.locator(".sw-lcard em").all_inner_texts() == ["已存", "已存"], ([d.suggested_filename for d in new], infos[0].get("shots") if infos else None))
        # 兩段都有揮桿（沒有揮桿的那一段在影片庫記成和另一段同樣的一桿）：合成剪好的、進度、ffmpeg 解得開
        mg = await pg.evaluate("async()=>{const L=window.__swing.lib,a=await L.list(),A=await L.meta(a.find(m=>m.n>0).id);if(!A.sw||!A.sw.length)return false;for(const m of a){await L.patch(m.id,{saved:0});if(!(m.n>0))await L.patch(m.id,{n:1,sw:[A.sw[0]]})}return true}")
        if mg:
            await reopen(); await pickall(); n0 = len(dls); NT = await pg.evaluate("async()=>(await window.__swing.lib.list()).reduce((a,m)=>a+(m.n||0),0)")   # 這支影片每一段錄到幾桿看錄的時候轉到哪裡，不寫死
            await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "kind3.png"); q = await pg.locator(".sw-lsvq").inner_text()
            check("存成一支影片：兩種", "存成一支影片" in q and f"（{NT} 桿）" in q and "有軌跡" in q and "只有揮桿" in q and not await pg.locator(".sw-lsvq [data-k=raw]").count(), q)
            await pg.evaluate("()=>{window.__pg=[];clearInterval(window.__pgT);const rec=()=>{const p=document.querySelector('.sw-lsvp .sw-lpct');if(!p)return;const c=document.querySelector('.sw-lsvp .sw-lclip'),m=document.querySelector('.sw-lsvp small'),f=document.querySelector('.sw-lsvp .sw-lpbar i'),r=[parseInt(p.textContent),c?c.textContent:'',m?m.textContent:'',f?parseFloat(f.style.width)||0:0],l=window.__pg[window.__pg.length-1];if(!l||l.join()!==r.join())window.__pg.push(r)};if(window.__pgO)window.__pgO.disconnect();window.__pgO=new MutationObserver(rec);window.__pgO.observe(document.body,{subtree:true,childList:true,characterData:true});window.__pgT=setInterval(rec,80)}")
            cdp = await ctx.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 8}); shot = False
            await pg.locator(".sw-lsvq button", has_text="只有揮桿").click()
            for i in range(300):
                await pg.wait_for_timeout(100)
                v = await pg.evaluate("()=>{const p=document.querySelector('.sw-lsvp .sw-lpct');return p?parseInt(p.textContent):-1}")
                if not shot and 5 <= v <= 90: await pg.screenshot(path=O + "progress_merge.png"); shot = True
                if v >= 100 or not await pg.locator(".sw-lsvp").count(): break
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            PG = await pg.evaluate("()=>{clearInterval(window.__pgT);window.__pgO&&window.__pgO.disconnect();return window.__pg}")
            ps = [x[0] for x in PG]; labs = set(x[1] for x in PG); steps = set(x[2].split(" ")[0] for x in PG if x[2])
            check("合成：進度一直往上（%d 次取樣、%s）、寫第 1／2、第 2／2 段、步驟（%s）" % (len(ps), "→".join(str(v) for v in sorted(set(ps))[:12]), "、".join(sorted(steps))), len(ps) >= 3 and all(b >= a for a, b in zip(ps, ps[1:])) and len(set(ps)) >= 4 and any("第 1／2 段" in l for l in labs) and any("第 2／2 段" in l for l in labs) and "寫進檔案" in steps and "合成" in steps and shot, (PG[:5], PG[-5:], labs, steps))
            for i in range(100):
                await pg.wait_for_timeout(300)
                if not await pg.locator(".sw-lsvp").count(): break
            assert not await pg.locator(".sw-lsvp").count(), "存好了面板要自己關掉"
            await pg.wait_for_timeout(800); nw = dls[n0:]; I = [json.loads(find(await d.path()).get("MIsw", "{}")) for d in nw]
            cl = I[0].get("clips") if I else None; sh = I[0].get("shots") if I else None
            import subprocess
            if nw:
                pth = await nw[0].path(); dec = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pth), "-f", "null", "-"], capture_output=True, text=True)
                err = [l for l in dec.stderr.splitlines() if l.strip() and "non monotonically increasing dts" not in l]  # Chromium 假相機錄的檔有重複的 dts，單獨一段剪出來（mp4Cut）就有，不是合成造成的
                check("合成的檔：ffmpeg 整個解得開", dec.returncode == 0 and not err, err[:3])
            check("合成：一個檔、MIsw 有兩段（各自的錄影時間）、2 桿照先後、第二桿的時間在第二段之後、兩段都變已存", len(nw) == 1 and I[0].get("joined") == 2 and cl and len(cl) == 2 and cl[0]["srcWhen"] < cl[1]["srcWhen"] and sh and [x["n"] for x in sh] == list(range(1, NT + 1)) and sh[-1]["hit"] > cl[1]["at"] and f"_{NT}桿" in nw[0].suggested_filename and await pg.locator(".sw-lcard em").all_inner_texts() == ["已存", "已存"], ([d.suggested_filename for d in nw], cl, sh))
            await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list()){const M=await L.meta(m.id);if(M.sw)continue;const f=await L.file(m.id),I=SWING.mp4Info(new Uint8Array(await f.slice(0,4<<20).arrayBuffer()));if(I&&I.shots)await L.patch(m.id,{sw:I.shots})}}")   # 沒在回看打開過的那一段沒有 meta.sw：照檔案裡的 MIsw 補（存檔本來也是這樣讀）
            # 全部 N 桿＋軌跡（使用者 2026-12-21）：第一段那一桿配上先算好的軌跡（假的、有數字，影片庫的 meta.tj），第二段沒有、要現算（同一個 TRAJ）。
            # 選兩段＝一次錄影、一個重新壓縮的檔：有聲音、長度＝每一桿的片段加起來＋片尾總表。中途按「停止」要收乾淨
            await pg.evaluate("""async()=>{const L=window.__swing.lib,a=(await L.list()).sort((x,y)=>x.t-y.t),A=await L.meta(a[0].id),s=A.sw[0],hit=s.hit,ad=s.addr!=null&&s.addr<hit-0.2?s.addr:null,pts=[];for(let i=0;i<=20;i++){const f=i/20;pts.push({t:hit+0.05+f*2.5,x:0.55+0.12*f,y:0.8-0.45*Math.sin(f*Math.PI),e:f>0.3?1:0,d:150*f})}
              await L.patch(a[0].id,{saved:0,tj:[{hit:+hit.toFixed(3),ad:ad==null?null:+ad.toFixed(3),tj:{done:true,trust:'meas',method:'far',v:52,th:14,yd:165,land:+(hit+2.55).toFixed(2)},vr:SWING.TJV,msg:'約 165 碼',ball:{tj:true,pts,src:'tj',gnd:null,q:{fl:{tg:1,carry:150.9,v:52,th:14}}}}]});for(const m of a.slice(1))await L.patch(m.id,{saved:0,tj:[]})}""")
            SEGS = await pg.evaluate("async()=>{const L=window.__swing.lib,a=(await L.list()).sort((x,y)=>x.t-y.t);const r=[];for(const m of a){const M=await L.meta(m.id);r.push((M.sw||[]).reduce((s,x)=>s+x.t1-x.t0,0))}return r}")
            async def tjsave(pick, stop_at=None):
                await reopen(); n0 = len(dls); nv0 = await pg.evaluate("()=>document.querySelectorAll('video').length"); nb0 = await pg.evaluate("()=>[...document.querySelectorAll('video')].filter(v=>/^blob:/.test(v.getAttribute('src')||'')).length"); await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
                for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
                await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); q = await pg.locator(".sw-lsvq").inner_text(); 
                qh = ""; t0 = asyncio.get_event_loop().time(); await pg.locator(".sw-lsvq button", has_text="有軌跡").click(); PG = []; shot = False
                for i in range(1200):
                    await pg.wait_for_timeout(120)
                    r = await pg.evaluate("()=>{const p=document.querySelector('.sw-lsvp .sw-lpct');if(!p)return null;const c=document.querySelector('.sw-lsvp .sw-lclip'),m=document.querySelector('.sw-lsvp small'),b=document.querySelector('.sw-lsvp b');return [parseInt(p.textContent),c?c.textContent:'',m?m.textContent:'',!!document.querySelector('.sw-lsvp .sw-lprev'),b?b.textContent:'']}")
                    if r is None: break
                    if not PG or PG[-1][:4] != r[:4]: PG.append(r)
                    if not shot and r[3] and "錄製" in r[2] and r[0] >= 40:
                        await pg.wait_for_timeout(400); await pg.screenshot(path=O + "tj_progress_%s.png" % ("merge" if pick.startswith("合成") else "each")); shot = True
                        if stop_at: await pg.locator(".sw-lsvp button", has_text="停止").click(); await pg.wait_for_timeout(1500); break
                    if "存好了" in r[4]: break
                dt = asyncio.get_event_loop().time() - t0
                if stop_at:
                    st = await pg.evaluate("n=>({modal:!!document.querySelector('.sw-lmodal'),v:document.querySelectorAll('video').length,blob:[...document.querySelectorAll('video')].filter(v=>/^blob:/.test(v.getAttribute('src')||'')).length})", nv0); await pg.wait_for_timeout(2500)
                    return q, qh, PG, dls[n0:], dt, dict(st, v0=nv0, b0=nb0)
                pv = await toast(pg)
                assert not await pg.locator(".sw-lsvp").count(), "存好了面板要自己關掉"
                await pg.wait_for_timeout(800); nv1 = await pg.evaluate("()=>document.querySelectorAll('video').length")
                return q, qh, PG, dls[n0:], dt, {"pv": pv, "v0": nv0, "v1": nv1, "lt": await pg.evaluate("()=>window.__swing.lastLibTj")}
            def probe(pth):
                import subprocess
                dec = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pth), "-f", "null", "-"], capture_output=True, text=True)
                pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json", str(pth)], capture_output=True, text=True).stdout; J = json.loads(pr or "{}")
                return {"ok": dec.returncode == 0, "err": [l for l in dec.stderr.splitlines() if l.strip()][:3], "types": [s["codec_type"] for s in J.get("streams", [])], "dur": float(J.get("format", {}).get("duration") or 0)}
            q, qh, PG, nw, dt, X = await tjsave("合成一個檔")
            ps = [x[0] for x in PG]; labs = set(x[1] for x in PG); steps = set(x[2].split("・")[0].split(" ")[0] for x in PG if x[2]); lt = X["lt"] or {}
            check("＋軌跡 合成（%.1f 秒）：進度只往上（%s）、寫第 1／2、第 2／2 段和第幾桿、步驟（%s）、製作中看得到畫面、有中間的截圖" % (dt, "→".join(str(v) for v in sorted(set(ps))[:14]), "、".join(sorted(steps))), len(ps) >= 5 and all(b >= a for a, b in zip(ps, ps[1:])) and any("第 1／2 段" in l for l in labs) and any("第 2／2 段" in l for l in labs) and {"算軌跡", "錄製", "寫進檔案"} <= steps and any("第 2／2 桿" in x[2] for x in PG) and any(x[3] for x in PG), (PG[:6], PG[-4:], labs, steps))
            P1 = probe(await nw[0].path()) if len(nw) == 1 else {}
            SEGS = await pg.evaluate("async()=>{const L=window.__swing.lib,a=(await L.list()).sort((x,y)=>x.t-y.t),r=[];for(const m of a){const M=await L.meta(m.id),W=M.sw||[];r.push(W.reduce((s,w,i)=>{const p=(M.tj||[]).find(p=>p.tj&&Math.abs(p.hit-w.hit)<0.35),S={t0:w.t0,t1:w.t1,chip:w.chip,keys:{hit:w.hit,fin:w.fin},tj:p&&p.tj,t1Max:Math.max(w.t1,Math.min(w.hit+(w.chip?4:7),M.secs,W[i+1]?W[i+1].t0:1e9))};SWING.tjEnd(S);return s+S.t1-S.t0},0))}return r}")   # 有落地的到落地後 1 秒（2026-12-22）
            exp = sum(SEGS) + (lt.get("tbl") or 0)
            check("＋軌跡 合成：一個檔「…_2桿_軌跡」、解得開、有影像和聲音、長度 %.1f 秒≈每一桿的片段 %.1f＋片尾總表 %.1f、畫了軌跡和資訊列、第二段的軌跡現算了、兩段都已存、影片元件都放掉了" % (P1.get("dur", 0), sum(SEGS), lt.get("tbl") or 0), len(nw) == 1 and f"_{NT}桿_軌跡" in nw[0].suggested_filename and P1["ok"] and "video" in P1["types"] and "audio" in P1["types"] and abs(P1["dur"] - exp) < 1 + 0.2 * NT and (lt.get("tbl") or 0) >= 3 and lt.get("ball", 0) > 0 and lt.get("num", 0) > 0 and lt.get("adopt") == 1 and lt.get("calc") == NT - 1 and lt.get("w") == 720 and lt.get("h") == 1280 and await pg.locator(".sw-lcard em").all_inner_texts() == ["已存", "已存"] and X["v1"] == X["v0"], ([d.suggested_filename for d in nw], P1, lt, X["v0"], X["v1"]))
            if len(nw) == 1:
                import subprocess; fr = O + "tj_frames.png"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(await nw[0].path()), "-vf", "fps=1,scale=180:-2,tile=6x2", "-frames:v", "1", fr]); print("  合成的影片每秒一格：", fr)
            q, qh, PG, nw, dt, X = await tjsave("合成一個檔", stop_at=True)
            check("＋軌跡 錄製中按「停止」：面板關掉、沒有下載、影片元件都放掉了", not X["modal"] and not nw and X["v"] == X["v0"] and X["blob"] == X["b0"], X)
        else: check("影片庫有一段有 sw，可以做合成的測試", False)
        # 手機（模擬分享選單）：合成的檔在磁碟上，直接交；第一次不是跟在點按後面被拒絕 → 「存入相簿」；按了，分享選單不到 1 秒就回來（iPhone 閃一下就關的樣子）→ 只出現「存到檔案」（不讀進記憶體）
        MOCK = """(lat)=>{const mm=window.matchMedia.__o||window.matchMedia.bind(window);window.matchMedia=q=>/hover/.test(q)?{matches:false}:mm(q);window.matchMedia.__o=mm;window.__sh=[];navigator.canShare=()=>true;navigator.share=async o=>{const n=window.__sh.length;window.__sh.push(o.files[0].name+':'+o.files[0].size);if(n===0){const e=new Error('x');e.name='NotAllowedError';throw e}if(n===1)return;await new Promise(r=>setTimeout(r,lat))}}"""
        await pg.evaluate(RELIB); await pg.evaluate(MOCK, 1300); await reopen(); await pickall(); n0 = len(dls); await pg.evaluate("()=>{window.__lg0=(window.__swing.dbg||[]).length}")
        await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="只有揮桿").click()
        g1 = pg.locator(".sw-lsvp .sw-lok:not([hidden])", has_text="存入相簿"); await g1.wait_for(timeout=30000); await g1.click()
        g2 = pg.locator(".sw-lsvp .sw-lok:not([hidden])", has_text="存到檔案"); await g2.wait_for(timeout=10000); await pg.wait_for_timeout(300); p1 = await pg.locator(".sw-lsvp").inner_text(); await pg.screenshot(path=O + "m_flash.png")
        hb2 = await pg.locator(".sw-lsvp .sw-lalt").count(); await g2.click()
        for i in range(60):
            await pg.wait_for_timeout(300)
            if not await pg.locator(".sw-lsvp").count(): break
        p2 = await toast(pg); sh = await pg.evaluate("()=>window.__sh"); lg = await pg.evaluate("()=>(window.__swing.dbg||[]).slice(window.__lg0).filter(l=>/存檔直接交檔|存檔輸出/.test(l)).map(l=>l.slice(9,200))")
        await pg.wait_for_timeout(800); tags = await pg.locator(".sw-lcard em").all_inner_texts(); nw = dls[n0:]
        check("手機合成：寫成磁碟上的檔（不讀進記憶體）→ 交分享選單被拒絕出現「存入相簿」→ 分享選單閃一下 → 只出現「存到檔案」→ 下載那個檔 → 存好了、兩段已存；除錯紀錄有每一次（%s）" % " | ".join(lg), "存到檔案" in p1 and hb2 == 0 and len(sh) == 2 and "桿" in sh[0] and len(nw) == 1 and "桿" in nw[0].suggested_filename and "存好了" in p2 and tags == ["已存", "已存"] and any('"flash":1' in l for l in lg) and any("a-download" in l for l in lg) and any('"how":"disk"' in l for l in lg) and not any('"how":"mem"' in l for l in lg), (p1, p2, sh, lg, tags))
        # 分享選單正常打開（1.3 秒後才回來）：磁碟上的檔直接交出去就好，沒有「存到檔案」
        await pg.evaluate(RELIB); await pg.evaluate("()=>{window.__sh=[];window.__n=0;navigator.share=async o=>{if(!window.__n++){const e=new Error('x');e.name='NotAllowedError';throw e}window.__sh.push(o.files[0].name+':'+o.files[0].size);await new Promise(r=>setTimeout(r,1300))}}"); await reopen(); await pickall(); await pg.evaluate("()=>{window.__lg0=(window.__swing.dbg||[]).length}")
        await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="只有揮桿").click()
        g1 = pg.locator(".sw-lsvp .sw-lok:not([hidden])", has_text="存入相簿"); await g1.wait_for(timeout=30000); await g1.click()
        for i in range(60):
            await pg.wait_for_timeout(300)
            if not await pg.locator(".sw-lsvp").count(): break
        p4 = await toast(pg); sh = await pg.evaluate("()=>window.__sh"); lg = await pg.evaluate("()=>(window.__swing.dbg||[]).slice(window.__lg0).filter(l=>/存檔直接交檔/.test(l)).map(l=>l.slice(9,200))"); await pg.wait_for_timeout(800)
        check("手機合成、分享選單正常：自動交被擋（不是跟在點按後面）→ 按「存入相簿」交磁碟上的檔一次就存好（%s）" % " | ".join(lg), len(sh) == 1 and "存好了" in p4 and len(lg) == 2 and '"r":"tap"' in lg[0] and '"flash":0' in lg[1].replace(" ", ""), (sh, p4, lg))
        # 取消分享（沒存成）：面板留著「沒有存」＋「再存一次」；再按一次存好了，面板自己關掉（2026-12-22）
        await pg.evaluate(RELIB); await pg.evaluate("()=>{window.__n=0;navigator.share=async o=>{const n=window.__n++;if(n===0){const e=new Error('x');e.name='NotAllowedError';throw e}await new Promise(r=>setTimeout(r,1300));if(n===1){const e=new Error('x');e.name='AbortError';throw e}}}"); await reopen(); await pickall()
        await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="只有揮桿").click()
        g1 = pg.locator(".sw-lsvp .sw-lok:not([hidden])", has_text="存入相簿"); await g1.wait_for(timeout=30000); await g1.click()
        g2 = pg.locator(".sw-lsvp .sw-lok:not([hidden])", has_text="再存一次"); await g2.wait_for(timeout=10000); p5 = await pg.locator(".sw-lsvp").inner_text(); tg5 = await pg.locator(".sw-lcard em").all_inner_texts(); await pg.screenshot(path=O + "m_cancel.png"); await g2.click()
        await pg.locator(".sw-lsvp").wait_for(state="detached", timeout=10000); p6 = await toast(pg); await pg.screenshot(path=O + "m_done.png"); await pg.wait_for_timeout(500); tg6 = await pg.locator(".sw-lcard em").all_inner_texts()
        check("取消分享：「沒有存」＋「再存一次」＋「關閉」、還是未存；再存一次成功：面板自己關掉、兩段已存", "沒有存" in p5 and "關閉" in p5 and "已存" not in tg5 and "存好了" in p6 and tg6 == ["已存", "已存"], (p5, tg5, p6, tg6))
        # 手機存大檔（回看 → 原始檔案，大於 saveBigMB）：寫成磁碟上的檔；先騰記憶體，不自動交，按「存入相簿」才把磁碟上的檔交給分享選單（不另外讀進記憶體）
        await pg.evaluate("()=>{SWING.CFG.saveBigMB=0.0001;window.__sh=[];window.__lg0=(window.__swing.dbg||[]).length;navigator.share=async o=>{window.__sh.push(o.files[0].name+':'+o.files[0].size);await new Promise(r=>setTimeout(r,1300))}}")
        await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(800)
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq [data-k=raw]").click()
        sv = pg.locator(".sw-ov .sw-save", has_text="存入相簿"); await sv.wait_for(timeout=20000); await pg.wait_for_timeout(300); sh0 = await pg.evaluate("()=>window.__sh.length"); await pg.screenshot(path=O + "big_tap.png")
        await sv.click(); await pg.wait_for_timeout(2200); sh1 = await pg.evaluate("()=>({sh:window.__sh,hold:!!window.__swing.tjHold,ov:!!document.querySelector('.sw-ov'),lg:(window.__swing.dbg||[]).slice(window.__lg0).filter(l=>/存檔輸出|存檔直接交檔/.test(l)).map(l=>l.slice(9,160))})")
        check("手機存大檔（回看）：磁碟上的檔、不自動交、按「存入相簿」交一個檔（沒有讀進記憶體）、存完關掉、軌跡恢復（%s）" % " | ".join(sh1["lg"]), sh0 == 0 and len(sh1["sh"]) == 1 and "_原始" in sh1["sh"][0] and not sh1["hold"] and not sh1["ov"] and any('"how":"disk"' in l for l in sh1["lg"]) and not any('"how":"mem"' in l for l in sh1["lg"]), (sh0, sh1))
        await pg.evaluate("()=>{delete SWING.CFG.saveBigMB}")
        # 回看拿到的檔，剪接頭要在記憶體裡（不是資料庫的 Blob）：iPhone 上「檢查好一段」換掉剪接頭之後，舊的那一份讀不到（2026-12-24 17:47；Chromium 不會壞，所以查建檔的材料）
        await pg.reload(); await pg.wait_for_timeout(1200); pt = await pg.evaluate("""async()=>{const L=window.__swing.lib,F0=window.File,rec=[];window.File=class extends F0{constructor(p,n,o){super(p,n,o);if(p.length>1)rec.push(p[0] instanceof Blob?'blob':'mem')}};const m=(await L.list())[0],f=await L.file(m.id);window.File=F0;return {rec,size:f&&f.size,sz:m.size}}""")
        check("影片庫讀檔：剪接頭在記憶體，不留資料庫的 Blob", pt["rec"] == ["mem"] and pt["size"] == pt["sz"], pt)
        # 很大的檔（saveCamMB 以上）：先關相機，存完按「返回」照樣回到相機
        await pg.evaluate("()=>{SWING.CFG.saveBigMB=SWING.CFG.saveCamMB=0.0001;window.__sh=[];const S=o=>{window.__sh.push(o.files[0].size);return new Promise(r=>setTimeout(r,1300))};navigator.share=S;navigator.canShare=()=>true;window.matchMedia=(m=>q=>/hover: hover/.test(q)?{matches:false,addEventListener(){},addListener(){}}:m.call(window,q))(window.matchMedia)}")
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000); await pg.wait_for_function("()=>window.__swing.camKeep||document.querySelector('.sw-rec')"); await pg.wait_for_timeout(1500)
        await pg.locator(".sw-lthumb, .sw-last").first.click() if await pg.locator(".sw-lthumb, .sw-last").count() else await pg.evaluate("()=>window.__swing.libShow('cam')"); await pg.wait_for_timeout(1500)
        if await pg.locator(".sw-lcard").count(): await pg.locator(".sw-lcard").first.click()
        await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(1000); c0 = await pg.evaluate("()=>[!!window.__swing.camKeep,window.__swing.libFrom,window.__swing.libVia]")
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq [data-k=raw]").click()
        await sv.wait_for(timeout=20000); c1 = await pg.evaluate("()=>[!!window.__swing.camKeep,!!window.__swing.camOff]"); await sv.click(); await pg.wait_for_timeout(2500); await pg.evaluate("()=>{window.__swing.libVia='direct';window.__swing.libBack()}"); await pg.wait_for_timeout(3500); c2 = await pg.evaluate("()=>[!!document.querySelector('.sw-rec'),!!window.__swing.camOff,!!document.querySelector('.sw-empty'),window.__sh.length]")
        check("很大的檔：存之前相機關掉，存完返回照樣回相機", c0[0] and c0[1] == "cam" and c1 == [False, True] and c2 == [True, False, False, 1], (c0, c1, c2)); await pg.screenshot(path=O + "big_cam_back.png")
        # 檔案讀不到：不交出去、不標已存
        bad = await pg.evaluate("""async()=>{const g={size:9000,name:'x.mp4',type:'video/mp4',slice:()=>({arrayBuffer:()=>Promise.reject(new DOMException('x','NotFoundError'))})};return window.__swing.toOut(g,null,null,'測試')}"""); check("檔案讀不到：不給壞的檔", bad["how"] == "bad" and bad["file"] is None, bad)
        await pg.wait_for_timeout(800); check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
async def real():
    import subprocess
    a = sys.argv; spec = json.load(open(a[a.index("--real") + 1])); arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    sim = arg("--sim", ""); cpu = float(arg("--cpu", "1")); cache = arg("--tjcache"); out = arg("--out", "/tmp/swing_libtj"); os.makedirs(out, exist_ok=True)
    tag = (sim or "plain").replace(",", "+") + ("_cpu%g" % cpu if cpu > 1 else ""); inbox = os.environ.get("SWING_INBOX", spec["dir"])
    clips = spec["clips"]; [c.update(url=os.path.relpath(os.path.join(inbox, c["file"]))) for c in clips]; tjc = json.load(open(cache)) if cache and os.path.exists(cache) else {}
    shots = [[{"n": i + 1, "t0": round(x["hit"] - 1.8, 3), "t1": round(min(c["dur"] - 0.05, x["hit"] + spec.get("end", 5)), 3), "addr": round(x["hit"] - 1.3, 3), "top": round(x["hit"] - 0.35, 3), "hit": x["hit"], "fin": round(x["hit"] + 1.2, 3), "chip": False, "box": x["box"]} for i, x in enumerate(c["shots"])] for c in clips]
    SEG = sum(x["t1"] - x["t0"] for L in shots for x in L)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": 393, "height": 800}, color_scheme="dark", accept_downloads=True)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); dls = []; pg.on("download", lambda d: dls.append(d))
        await pg.goto(URL); await pg.evaluate("s=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-swing-debug','1');localStorage.setItem('__tj_sim',s);return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-lib');q.onsuccess=q.onerror=q.onblocked=()=>r()})}", sim); await pg.reload(); await pg.wait_for_timeout(800)
        for k, c in enumerate(clips):
            r = await pg.evaluate("""async([k,c,sw,tj])=>{const ST=window.__swing,bl=await (await fetch('/'+c.url)).blob(),f=new File([bl],c.file,{type:'video/mp4'});const m=await ST.lib.add({file:f,when:c.when,secs:c.dur,zoom:c.zoom,tilt:c.tilt,cuts:[],live:null,fps:30,pf:null});await ST.lib.patch(m.id,{sw,n:sw.length,tj:tj||[]});return {id:m.id,size:m.size}}""", [k, c, shots[k], tjc.get(c["file"])])
            print("  放進影片庫：", c["file"], r, "先算好的軌跡 %d 桿" % len(tjc.get(c["file"]) or []))
        await pg.locator(".sw-plib").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=15000); await pg.wait_for_timeout(500)
        await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
        for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
        await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="有軌跡").click(); t0 = asyncio.get_event_loop().time(); thr = False; cdp = await ctx.new_cdp_session(pg); last = ""
        for i in range(6000):
            await pg.wait_for_timeout(200)
            r = await pg.evaluate("()=>{const p=document.querySelector('.sw-lsvp');if(!p)return null;const m=p.querySelector('small');return [m?m.textContent:'',p.textContent]}")
            if r is None or "存好了" in r[1] or "已下載" in r[1] or dls: print("    結束：", r and r[1][:80], len(dls)); break
            if r[0] != last and i % 10 == 0: print("   ", r[0]); last = r[0]
            if cpu > 1 and not thr and "錄製" in r[0]: await cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu}); thr = True; print("    CPU 放慢 %g 倍（錄製開始）" % cpu)
        if thr: await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
        await pg.wait_for_timeout(1500); dt = asyncio.get_event_loop().time() - t0
        lt = await pg.evaluate("()=>window.__swing.lastLibTj") or {}; SEG0 = SEG
        T = await pg.evaluate("""()=>{const f=(o,tj)=>{const S=Object.assign({t0:8.2,t1:12.5,keys:{hit:10,fin:11},tj},o);SWING.tjEnd(S);const a=+S.t1.toFixed(2);SWING.tjEnd(S);return [a,+S.t1.toFixed(2)]};const L=(land,trust)=>({done:true,land,trust:trust||'prior'});
          const g=S=>{SWING.tjEnd(S);const a=S.t1;S.tj={why:'x'};SWING.tjEnd(S);return [a,S.t1]};
          return {long:f({t1Max:17},L(14.2)),shrink:f({t1:15,t1Max:17},L(12.6)),next:f({t1Max:13.4},L(14.2)),none:f({t1Max:17},L(14.2,'none')),no:f({t1Max:17},{why:'x'}),chip:f({t1:11.8,t1Max:14,chip:true},L(10.9)),chipfin:f({t1:11.8,t1Max:14,chip:true,keys:{hit:10,fin:11.9}},L(10.5)),ind:f({t1:11.8,t1Max:14,chip:true},Object.assign(L(12.8),{ind:1})),off:g({t0:8.2,t1:12.5,t1Max:17,keys:{hit:10,fin:11},tj:L(14.2)})}}""")
        check("片段結尾＝落地後 1 秒：延長、縮短、下一桿擋住、沒有軌跡照舊、切球、至少到收桿後、軌跡拿掉恢復", T == {"long": [15.2, 15.2], "shrink": [13.6, 13.6], "next": [13.4, 13.4], "none": [12.5, 12.5], "no": [12.5, 12.5], "chip": [11.9, 11.9], "chipfin": [12.2, 12.2], "ind": [12, 12], "off": [15.2, 12.5]}, T)
        EX = await pg.evaluate("async()=>{const L=window.__swing.lib,r=[];for(const m of await L.list()){const M=await L.meta(m.id);const W=M.sw||[];W.forEach((w,i)=>{const p=(M.tj||[]).find(p=>Math.abs(p.hit-w.hit)<0.35&&p.tj&&p.tj.land>0&&p.tj.trust!=='none');r.push({hit:w.hit,t0:w.t0,t1:w.t1,lim:Math.min(w.hit+7,M.secs,W[i+1]?W[i+1].t0:1e9),land:p?p.tj.land:0,yd:p?p.tj.yd:0,ind:p&&p.tj.ind?1:0})})}return r}")
        SEG = sum((min(max(e["land"] + 1, e["hit"] + 1.5), max(e["lim"], e["t1"])) if e["land"] else e["t1"]) - e["t0"] for e in EX)
        print("  每一桿：", [(e["hit"], "擊球到落地 %.2f" % (e["land"] - e["hit"]) if e["land"] else "沒有落地", "%.1f 碼" % e["yd"], "室內" if e["ind"] else "") for e in EX])
        if spec.get("end"): check("軌跡有算出落地、比原本的結尾晚（%s）" % [(e["hit"], e["land"], e["yd"]) for e in EX], len(EX) == sum(len(c["shots"]) for c in clips) and all(e["land"] for e in EX) and SEG > SEG0 + 1, (EX, SEG0, SEG))
        lg = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/錄製每一桿|軌跡 \\{|存檔的長度|片尾總表 |錄製換影片元件|暫存區＋軌跡|存檔停止錄影|錄影沒有資料|存檔完成|存檔輸出|存檔直接交檔/.test(l)).map(l=>l.slice(0,900))")
        print("  用了 %.0f 秒" % dt); [print("   ", l) for l in lg]
        if cache and not tjc and sum(len(v) for v in (await pg.evaluate("async()=>{const L=window.__swing.lib,o={};for(const m of await L.list()){const M=await L.meta(m.id);o[M.name]=M.tj||[]}return o}")).values()):
            T = await pg.evaluate("async()=>{const L=window.__swing.lib,o={};for(const m of await L.list()){const M=await L.meta(m.id);o[M.name]=M.tj||[]}return o}"); src = {}
            for c in clips:
                for nm, v in T.items():
                    if c["file"][:22] in nm or str(c["when"]) in nm: src[c["file"]] = v
            if len(src) < len(clips): src = {c["file"]: v for c, v in zip(sorted(clips, key=lambda c: c["when"]), [T[k] for k in sorted(T)])}
            json.dump(src, open(cache, "w")); print("  軌跡存到", cache)
        check("有下載一個檔", len(dls) == 1, [d.suggested_filename for d in dls])
        if dls:
            f = os.path.join(out, "out_%s.mp4" % tag); await dls[0].save_as(f)
            pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json", f], capture_output=True, text=True).stdout or "{}"); dur = float(pr.get("format", {}).get("duration") or 0)
            fz = subprocess.run(["ffmpeg", "-v", "info", "-i", f, "-map", "0:v", "-vf", "freezedetect=n=-60dB:d=1.2", "-f", "null", "-"], capture_output=True, text=True).stderr
            st = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", fz)]; en = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", fz)] + [dur] * 9; tb = lt.get("tbl") or 0
            frz = [(round(s0, 2), round(e0 - s0, 2)) for s0, e0 in zip(st, en) if s0 < dur - tb - 0.5]
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", "fps=2,scale=144:-2,tile=12x%d" % (int(dur * 2) // 12 + 1), "-frames:v", "1", os.path.join(out, "sheet_%s.jpg" % tag)])
            segs = lt.get("segs") or []; bad = [L for L in segs if L.get("why")]; short = [L for L in segs if (L.get("end") or 0) < (min([(min(max(e["land"] + 1, e["hit"] + 1.5), max(e["lim"], e["t1"])) if e["land"] else e["t1"]) - e["t0"] for e in EX] or [6.8]) - 0.4)]
            print("  輸出 %s：%.1f 秒（揮桿 %.1f＋總表 %.1f），停住的畫面 %s，總覽圖 %s" % (f, dur, SEG, tb, frz, os.path.join(out, "sheet_%s.jpg" % tag)))
            check("[%s] 每一桿都做完（%d 桿，失敗 %d、沒播到結尾 %d）" % (tag, len(segs), len(bad), len(short)), len(segs) == len(shots[0]) * 0 + sum(map(len, shots)) and not bad and not short and not lt.get("fails"), segs)
            check("[%s] 沒有停住超過 1.2 秒的畫面（片尾總表除外）" % tag, not frz, frz)
            rl = [json.loads(l[l.index("{"):]) for l in lg if "存檔的長度" in l]; check("[%s] 紀錄裡的真正長度和檔案一樣（%s）" % (tag, rl), len(rl) == 1 and abs((rl[0].get("real") or 0) - dur) < 0.5 and rl[0]["short"] == 0 and rl[0]["hum"], (rl, dur))
            check("[%s] 長度 %.1f ≈ 揮桿 %.1f＋總表 %.1f、有影像和聲音、畫了軌跡和資訊列" % (tag, dur, SEG, tb), -0.5 < dur - SEG - tb < 1.0 + (0.8 if cpu > 1 else 0.25) * len(segs) + 0.2 * sum(L.get("stall") or 0 for L in segs) and {"video", "audio"} <= {s["codec_type"] for s in pr.get("streams", [])} and lt.get("ball", 0) > 0 and lt.get("num", 0) > 0, (dur, lt))
            if "eldead" in sim: check("[%s] 影片元件換過一支新的（錄製換影片元件）" % tag, any("錄製換影片元件" in l for l in lg) and any("rebuilt" in str(L) for L in segs), lg)
            if "decslow" in sim: check("[%s] 解碼跟不上時錄影先暫停（stall＞0）" % tag, any((L.get("stall") or 0) > 0 for L in segs), segs)
        check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(real() if "--real" in sys.argv else main())
