"""暫存區存檔、回看的錄影時間、全段、備註（使用者 2026-12-21）。
    python3 tests/swing_libsave.py 影片.y4m [dark|light] [寬度]     # y4m 同 swing_flow.py；先在專案根目錄開 python3 -m http.server 8765（或設 SWING_PORT）。約 2 分鐘，截圖在 /tmp/swing_libsave_*.png
檢查：回看上緣寫「12/21 15:32・1:05 第 1 桿」、「全段」從 0 秒播到結尾（不放大、沒有開關、沒有刪除），點 1 回到那一桿；
全段時刻度上寫時間、影片最下緣一條進度條；存大檔（saveBigMB 設極小）先騰記憶體、存完放回去、手機上按「存到手機」才交；
備註寫進影片庫、卡片看得到、存出去的 MIsw.note 有；除錯紀錄只有字數；暫存區選兩段 → 存檔 → 原始影片／全部 N 桿：電腦一段一段下載、MIsw 對、卡片變「已存」；沒選就按寫「先點選要存的影片」。"""
import asyncio, sys, os, re, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from swing_meta import find
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; TH = sys.argv[2] if len(sys.argv) > 2 else "dark"; W = int(sys.argv[3]) if len(sys.argv) > 3 else 393; O = f"/tmp/swing_libsave_{TH}{W}_"; fails = []
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
TL = "()=>{const s=document.querySelector('.sw-stage'),v=s.querySelector('video'),j=s.querySelector('.sw-jog').getBoundingClientRect(),R=s.getBoundingClientRect(),vis=e=>e&&getComputedStyle(e).display!=='none',lab=[...s.querySelectorAll('.sw-tmk')].map(e=>({t:e.textContent,r:e.getBoundingClientRect()})).filter(o=>o.r.right>j.left&&o.r.left<j.right),bar=s.querySelector('.sw-abar'),br=bar&&bar.getBoundingClientRect(),fill=bar&&bar.firstChild.getBoundingClientRect(),others=[...s.querySelectorAll('.sw-step,.sw-acts button,.sw-keys button,.sw-msg')].filter(x=>getComputedStyle(x).display!=='none'&&!x.hidden).map(x=>x.getBoundingClientRect()).filter(b=>b.width>0),hit=a=>others.filter(b=>!(b.right<=a.left||b.left>=a.right||b.bottom<=a.top||b.top>=a.bottom)).length,xs=lab.map(o=>(o.r.left+o.r.right)/2);let gap=1e9;for(let i=1;i<xs.length;i++)gap=Math.min(gap,xs[i]-xs[i-1]);return {labs:lab.map(o=>o.t),x0:xs.length?Math.round(xs[0]):null,gap:Math.round(gap),inJog:lab.every(o=>o.r.top>=j.top-0.5&&o.r.bottom<=j.bottom+0.5),labHit:lab.reduce((n,o)=>n+hit(o.r),0),bar:vis(bar),barBottom:br?Math.round(R.bottom-br.bottom):null,barW:br?Math.round(br.width-R.width):null,barHit:br&&vis(bar)?hit(br):0,frac:br&&vis(bar)&&br.width?+(fill.width/br.width).toFixed(3):null,pos:+(v.currentTime/v.duration).toFixed(3),pill:!!s.querySelector('.sw-atime'),tlab:!!s.querySelector('.sw-tlab.on'),fs:lab.length?getComputedStyle(s.querySelector('.sw-tmk')).fontSize:null}}"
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
        top = await pg.evaluate("()=>{const sb=document.querySelector('.sw-shotbar');if(!sb)return null;const r=sb.getBoundingClientRect(),kids=[...sb.children].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.getBoundingClientRect());let ov=false;for(let i=1;i<kids.length;i++)if(kids[i].left<kids[i-1].right-0.5)ov=true;return {t:sb.textContent,ov,in:kids.every(k=>k.left>=r.left-0.5&&k.right<=r.right+0.5),nt:!!sb.querySelector('.sw-snote')}}")
        L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,secs:m.secs,t:m.t}))"); nsw = L[0]["n"] or 0; print("  回看之後：", L)
        check("回看上緣：錄影的「月/日 時:分」＋第 N 桿（或整段影片）＋「備註」，不重疊、不出界", bool(top) and re.search(r"\d{1,2}/\d{1,2} \d\d:\d\d", top["t"]) and ("第 1 桿" in top["t"] if nsw else "整段影片" in top["t"]) and top["nt"] and not top["ov"] and top["in"], top)
        await pg.screenshot(path=O + "strip.png")
        FIT = "()=>{const r=e=>e&&e.getBoundingClientRect(),tb=r(document.querySelector('.sw-tbar')),m=document.querySelector('.sw-stage>.sw-msg'),mv=m&&getComputedStyle(m).display!=='none'&&m.textContent,ac=r(document.querySelector('.sw-acts')),mr=mv?r(m):null,row=[...document.querySelectorAll('.sw-lwhole,.sw-list button')].map(r);const wide=innerWidth>900;return {msg:mv||'',scroll:document.scrollingElement.scrollHeight-innerHeight,rowOk:row.every(b=>b.bottom<=(wide?innerHeight:tb.top)+0.5&&b.top>=0),msgAct:!(mr&&ac&&getComputedStyle(document.querySelector('.sw-acts')).display!=='none'&&mr.right>ac.left&&mr.bottom>ac.top&&mr.top<ac.bottom)}}"
        for k in range(2):
            f = await pg.evaluate(FIT); check("回看%s：「全段／1」整排在工具列上面、頁面不能捲、狀態字不蓋開關" % ("（算軌跡中…）" if f["msg"] else ""), f["rowOk"] and f["scroll"] <= 1 and f["msgAct"], f)
            if k == 0:
                for i in range(60):
                    if not (await pg.evaluate(FIT))["msg"]: break
                    await pg.wait_for_timeout(500)
        await pg.locator(".sw-snote").click(); await pg.locator(".sw-lnote input").wait_for(timeout=3000); ph = await pg.locator(".sw-lnote input").get_attribute("placeholder"); await pg.screenshot(path=O + "note_ask.png")
        await pg.locator(".sw-lnote input").fill("木桿兩次"); await pg.locator(".sw-lnote .sw-lok").click(); await pg.wait_for_timeout(500)
        nm = await pg.evaluate("async id=>(await window.__swing.lib.meta(id)).note", L[0]["id"]); nt = await pg.locator(".sw-snote").text_content()
        check("備註：例字「例：木桿兩次」、確認後上緣寫備註、存進影片庫", ph == "例：木桿兩次" and "木桿兩次" in nt and nm == "木桿兩次", (ph, nt, nm)); await pg.screenshot(path=O + "note.png")
        logtxt = await pg.evaluate("async()=>{try{return MILOG.text()}catch(e){return ''}}")
        if logtxt: check("除錯紀錄不寫備註的字", "木桿兩次" not in logtxt and "備註" in logtxt, logtxt[-300:])
        # 全段
        if nsw:
            await pg.locator(".sw-lwhole").click(); await pg.wait_for_timeout(1500)
            st = await pg.evaluate("()=>{const S=window.__swing;const v=document.querySelector('.sw-stage video');return {all:!!S.allSeg,whole:!!S.whole,ct:v.currentTime,paused:v.paused,dur:v.duration,on:document.querySelector('.sw-lwhole').classList.contains('on'),swOn:document.querySelectorAll('.sw-list button.on').length,del:!!document.querySelector('.sw-shotbar .sw-sdel'),acts:getComputedStyle(document.querySelector('.sw-acts')).display,t:document.querySelector('.sw-shotbar').textContent,inW:(()=>{const i=document.querySelector('.sw-stage .sw-in'),p=document.querySelector('.sw-stage .sw-pane');return i.getBoundingClientRect().width<=p.getBoundingClientRect().width+1})()}}")
            check("點「全段」：從 0 秒開始播、整段不放大、沒有開關、沒有刪除、清單的桿都沒亮", st["all"] and st["whole"] and st["on"] and st["swOn"] == 0 and not st["del"] and st["acts"] == "none" and st["ct"] < 1.6 and not st["paused"] and "全段" in st["t"] and st["inW"], st)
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
            check("全段：刻度上寫時間（%s，間隔 %s px、%s）、跟著滾輪走、最下緣進度條＝整段播到哪裡（%.0f%%）、沒有浮動的時間、不蓋 ‹ › 和其他鍵" % ("、".join(d1["labs"]), d1["gap"], d1["fs"], (d1["frac"] or 0) * 100), okd(d1, False) and d1["frac"] < d0["frac"] and okd(d2) and d1["x0"] != d0["x0"] and 0.3 < d2["pos"] < 0.7, (d0, d1, d2))
            await pg.screenshot(path=O + "whole_time.png")
            await pg.locator(".sw-list button").first.click(); await pg.wait_for_timeout(1200)
            st2 = await pg.evaluate("()=>({all:!!window.__swing.allSeg,on:document.querySelector('.sw-list button').classList.contains('on'),w:document.querySelector('.sw-lwhole').classList.contains('on'),t:document.querySelector('.sw-shotbar').textContent})")
            check("再點 1：回到第 1 桿", not st2["all"] and st2["on"] and not st2["w"] and "第 1 桿" in st2["t"], st2)
            d3 = await pg.evaluate(TL); check("一般的一桿：刻度不寫時間、沒有進度條", not d3["labs"] and not d3["bar"], d3)
        else: print("  （第一段沒有揮桿，「全段」不出現）"); check("沒有揮桿的那一段沒有「全段」", await pg.locator(".sw-lwhole").count() == 0)
        # 回看 → 存檔 → 原始影片：MIsw 有 note；門檻設成極小＝當成大檔，先騰記憶體（停背景軌跡、放掉影片的解碼），存完放回去（2026-12-21）
        await pg.evaluate("()=>{SWING.CFG.saveBigMB=0.0001;window.__lg0=(window.__swing.dbg||[]).length}")
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-menu button", has_text="原始影片").click()
        for i in range(60):
            await pg.wait_for_timeout(300)
            if len(dls) >= 1: break
        await pg.wait_for_timeout(500)
        if await pg.locator(".sw-ov .sw-cxl", has_text="關閉").count(): await pg.locator(".sw-ov .sw-cxl", has_text="關閉").click(); await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(1200); dg = await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');return {log:(window.__swing.dbg||[]).slice(window.__lg0).filter(l=>/存大檔先騰記憶體/.test(l)).map(l=>l.slice(0,200)),hold:!!window.__swing.tjHold,src:!!(v&&v.getAttribute('src')),rs:v?v.readyState:-1}}")
        check("大檔（門檻設極小）：存之前先騰記憶體（回看）、存完軌跡恢復、影片放回去", len(dg["log"]) == 1 and "回看" in dg["log"][0] and not dg["hold"] and dg["src"] and dg["rs"] >= 1, dg)
        if dls: mi = json.loads(find(await dls[0].path()).get("MIsw", "{}")); check("回看存原始影片：MIsw 有 note「木桿兩次」、raw", mi.get("note") == "木桿兩次" and mi.get("raw") is True, mi.get("note"))
        else: check("回看存原始影片有下載", False)
        # 暫存區
        await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        cn = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lcard')].map(c=>{const n=c.querySelector('.sw-lnt');return n?{t:n.textContent,fit:n.getBoundingClientRect().right<=c.getBoundingClientRect().right+0.5}:null})")
        check("暫存區卡片：有備註的那一張寫備註（一行、不出界）", cn[0] and cn[0]["t"] == "木桿兩次" and cn[0]["fit"] and cn[1] is None, cn)
        # 長按（電腦右鍵）一段 →「存檔」→「原始影片」（使用者 2026-12-21）：走同一個 saveRun，下載一個 _原始 檔、卡片變「已存」
        await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0})}"); nd0 = len(dls)
        await pg.locator(".sw-lcard").first.click(button="right"); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "press.png"); await pg.locator(".sw-lpress .sw-lok").click(); await pg.wait_for_timeout(300)
        q = await pg.locator(".sw-lsvq").inner_text() if await pg.locator(".sw-lsvq").count() else ""; n0c = (await pg.evaluate("async()=>(await window.__swing.lib.list())[0].n"))
        check("長按 →「存檔」：問「要存哪一種？」（全部 N 桿（剪好的）／原始影片／取消，和選取的存檔同一個）", "要存哪一種" in q and "原始影片" in q and "取消" in q and (("全部 %d 桿" % n0c) in q if n0c else True), (q, n0c)); await pg.screenshot(path=O + "press_kind.png")
        t0 = asyncio.get_event_loop().time(); await pg.locator(".sw-lsvq button", has_text="原始影片").click()
        for i in range(100):
            await pg.wait_for_timeout(300)
            if await pg.locator(".sw-lsvp b", has_text="存好了").count(): break
        dtp = asyncio.get_event_loop().time() - t0; pv = await pg.locator(".sw-lsvp").inner_text() if await pg.locator(".sw-lsvp").count() else ""
        if await pg.locator(".sw-lsvp button", has_text="關閉").count(): await pg.locator(".sw-lsvp button", has_text="關閉").click()
        await pg.wait_for_timeout(800); newp = dls[nd0:]; mi = json.loads(find(await newp[0].path()).get("MIsw", "{}")) if newp else {}; tg = await pg.locator(".sw-lcard em").all_inner_texts()
        check("長按 →「存檔」→「原始影片」：一個 _原始 檔（%.1f 秒）、MIsw raw、那一張變「已存」、存好了 1／1 段" % dtp, len(newp) == 1 and "_原始" in newp[0].suggested_filename and mi.get("raw") is True and tg[0] == "已存" and "存好了 1／1 段" in pv, ([d.suggested_filename for d in newp], tg, pv))
        if n0c:
            nd2 = len(dls); await pg.locator(".sw-lcard").first.click(button="right"); await pg.wait_for_timeout(300); await pg.locator(".sw-lpress .sw-lok").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="全部").click()
            for i in range(100):
                await pg.wait_for_timeout(300)
                if await pg.locator(".sw-lsvp b", has_text="存好了").count(): break
            if await pg.locator(".sw-lsvp button", has_text="關閉").count(): await pg.locator(".sw-lsvp button", has_text="關閉").click()
            await pg.wait_for_timeout(600); nw = dls[nd2:]; mi = json.loads(find(await nw[0].path()).get("MIsw", "{}")) if nw else {}
            check("長按 →「存檔」→「全部 N 桿」：一個剪好的檔、桿數和影片庫一樣、不是原始影片", len(nw) == 1 and len(mi.get("shots") or []) == n0c and not mi.get("raw"), ([d.suggested_filename for d in nw], len(mi.get("shots") or []), n0c))
        nd1 = len(dls)
        await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0})}"); await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(600)
        await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600); await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
        bb = await pg.evaluate("()=>{const r=e=>e.getBoundingClientRect(),a=r(document.querySelector('.sw-lsv')),d=r(document.querySelector('.sw-ldl')),k=r(document.querySelector('.sw-lback'));return {a:[a.left,a.right,a.width,a.height],d:[d.left,d.right],k:[k.left,k.right],ok:a.right<=d.left+0.5&&d.right<=k.left+0.5&&a.left>=0&&Math.abs(a.width-d.right+d.left)<1}}")
        check("選取：「存檔」在「刪除」左邊、一樣大、在畫面內", bb["ok"], bb)
        await pg.locator(".sw-lsv").click(); await pg.wait_for_timeout(300); t = await pg.locator(".sw-ltoast").text_content() if await pg.locator(".sw-ltoast").count() else ""
        check("沒選就按存檔：寫「先點選要存的影片」", "先點選要存的影片" in t, t)
        for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
        await pg.screenshot(path=O + "select.png")
        await pg.locator(".sw-lsv").click(); await pg.wait_for_timeout(300); q = await pg.locator(".sw-lsvq").inner_text(); await pg.screenshot(path=O + "ask.png")
        check("「要存哪一種？」：全部桿（剪好的）、原始影片、取消", "要存哪一種" in q and "原始影片" in q and "取消" in q and ("全部" in q) == any(m["n"] for m in L), q)
        await pg.locator(".sw-lsvq .sw-lno").click(); await pg.wait_for_timeout(200); check("取消：沒有存", len(dls) == nd1 and not await pg.locator(".sw-lmodal").count())
        async def batch(kind):
            n0 = len(dls); t0 = asyncio.get_event_loop().time(); await pg.locator(".sw-lsv").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text=kind).click(); await pg.wait_for_timeout(300)
            if await pg.locator(".sw-lsvh").count(): await pg.locator(".sw-lsvh button", has_text="每段各一個檔").click()
            for i in range(100):
                await pg.wait_for_timeout(300)
                if await pg.locator(".sw-lsvp b", has_text="存好了").count(): break
            await pg.screenshot(path=O + "done_%s.png" % ("raw" if kind == "原始影片" else "all")); dt = asyncio.get_event_loop().time() - t0
            await pg.locator(".sw-lsvp button", has_text="關閉").click(); await pg.wait_for_timeout(800); return dls[n0:], dt
        await pg.evaluate("()=>{window.__lg0=(window.__swing.dbg||[]).length}")
        new, dt = await batch("原始影片"); infos = [json.loads(find(await d.path()).get("MIsw", "{}")) for d in new]
        dg = await pg.evaluate("()=>({n:(window.__swing.dbg||[]).slice(window.__lg0).filter(l=>/存大檔先騰記憶體/.test(l)&&/暫存區/.test(l)).length,hold:!!window.__swing.tjHold})")
        check("暫存區存大檔：每一段先騰記憶體、結束後軌跡恢復", dg["n"] == 2 and not dg["hold"], dg)
        await pg.evaluate("()=>{delete SWING.CFG.saveBigMB}")
        tags = await pg.locator(".sw-lcard em").all_inner_texts()
        check("暫存區 → 存檔 → 原始影片：兩段各一個檔（%.1f 秒）、MIsw raw、備註跟著那一段、卡片都變「已存」" % dt, len(new) == 2 and all(i.get("raw") is True for i in infos) and sorted([i.get("note") or "" for i in infos]) == ["", "木桿兩次"] and tags == ["已存", "已存"] and all("_原始" in d.suggested_filename for d in new), ([d.suggested_filename for d in new], [i.get("note") for i in infos], tags))
        await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0})}"); await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(600); await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600); await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
        for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
        L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,secs:m.secs,t:m.t}))")
        if any(m["n"] for m in L):
            new, dt = await batch("全部"); infos = [json.loads(find(await d.path()).get("MIsw", "{}")) for d in new]
            exp = sorted(len([1]) * (m["n"] or 0) for m in L)
            got = sorted(len(i.get("shots") or []) for i in infos); raws = [bool(i.get("raw")) for i in infos]
            check("暫存區 → 存檔 → 全部桿：兩段各一個剪好的檔（%.1f 秒），桿數和影片庫一樣，沒有揮桿的改存原始影片" % dt, len(new) == 2 and got == exp and all(r == (m["n"] == 0) for r, m in zip(raws, sorted(L, key=lambda m: m["t"]))) and await pg.locator(".sw-lcard em").all_inner_texts() == ["已存", "已存"], ([d.suggested_filename for d in new], got, exp, raws))
        # 兩段都有揮桿：選兩段 → 存檔 → 全部 → 「怎麼存？」合成一個檔／每段各一個檔（2 個）（使用者 2026-12-21）。沒有揮桿的那一段在影片庫記成和另一段同樣的一桿
        mg = await pg.evaluate("async()=>{const L=window.__swing.lib,a=await L.list(),A=await L.meta(a.find(m=>m.n>0).id);if(!A.sw||!A.sw.length)return false;for(const m of a){await L.patch(m.id,{saved:0});if(!(m.n>0))await L.patch(m.id,{n:1,sw:[A.sw[0]]})}return true}")
        if mg:
            await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(600); await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600); await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
            async def merged(pick):
                n0 = len(dls); await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
                for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
                await pg.locator(".sw-lsv").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="全部").click(); await pg.wait_for_timeout(300)
                q = await pg.locator(".sw-lsvh").inner_text() if await pg.locator(".sw-lsvh").count() else ""; await pg.screenshot(path=O + "how.png")
                # 進度：畫面一有變化就記（MutationObserver，另外每 80 ms 也記）百分比、正在做的那一段、哪一步；CPU 放慢 8 倍才看得到中間
                await pg.evaluate("()=>{window.__pg=[];clearInterval(window.__pgT);const rec=()=>{const p=document.querySelector('.sw-lsvp .sw-lpct');if(!p)return;const c=document.querySelector('.sw-lsvp .sw-lclip'),m=document.querySelector('.sw-lsvp small'),f=document.querySelector('.sw-lsvp .sw-lpbar i'),r=[parseInt(p.textContent),c?c.textContent:'',m?m.textContent:'',f?parseFloat(f.style.width)||0:0],l=window.__pg[window.__pg.length-1];if(!l||l.join()!==r.join())window.__pg.push(r)};if(window.__pgO)window.__pgO.disconnect();window.__pgO=new MutationObserver(rec);window.__pgO.observe(document.body,{subtree:true,childList:true,characterData:true});window.__pgT=setInterval(rec,80)}")
                cdp = await ctx.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 8}); shot = False
                await pg.locator(".sw-lsvh button", has_text=pick).click()
                for i in range(150):
                    await pg.wait_for_timeout(100)
                    v = await pg.evaluate("()=>{const p=document.querySelector('.sw-lsvp .sw-lpct');return p?parseInt(p.textContent):-1}")
                    if not shot and 5 <= v <= 90:
                        await pg.screenshot(path=O + "progress_%s.png" % ("merge" if pick.startswith("合成") else "each")); shot = True
                    if v >= 100 or await pg.locator(".sw-lsvp b", has_text="存好了").count(): break
                await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
                PG = await pg.evaluate("()=>{clearInterval(window.__pgT);window.__pgO&&window.__pgO.disconnect();return window.__pg}")
                ps = [x[0] for x in PG]; labs = set(x[1] for x in PG); steps = set(x[2].split(" ")[0] for x in PG if x[2])
                check("%s：進度一直往上（%d 次取樣、%d 種百分比、%s）、寫第 1／2、第 2／2 段、步驟（%s）、有中間的截圖" % (pick, len(ps), len(set(ps)), "→".join(str(v) for v in sorted(set(ps))[:12]), "、".join(sorted(steps))), len(ps) >= 3 and all(b >= a for a, b in zip(ps, ps[1:])) and len(set(ps)) >= 4 and any("第 1／2 段" in l for l in labs) and any("第 2／2 段" in l for l in labs) and any("讀進記憶體" in t for t in steps) and (("合成" in steps) if pick.startswith("合成") else True) and shot, (PG[:5], PG[-5:], labs, steps))
                for i in range(100):
                    await pg.wait_for_timeout(300)
                    if await pg.locator(".sw-lsvp b", has_text="存好了").count(): break
                pv = await pg.locator(".sw-lsvp").inner_text() if await pg.locator(".sw-lsvp").count() else ""
                if await pg.locator(".sw-lsvp button", has_text="關閉").count(): await pg.locator(".sw-lsvp button", has_text="關閉").click()
                await pg.wait_for_timeout(800); nw = dls[n0:]; return q, pv, nw, [json.loads(find(await d.path()).get("MIsw", "{}")) for d in nw]
            q, pv, nw, I = await merged("合成一個檔")
            cl = I[0].get("clips") if I else None; sh = I[0].get("shots") if I else None
            import subprocess
            if nw:
                pth = await nw[0].path(); dec = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pth), "-f", "null", "-"], capture_output=True, text=True)
                pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", str(pth)], capture_output=True, text=True).stdout.split()
                err = [l for l in dec.stderr.splitlines() if l.strip() and "non monotonically increasing dts" not in l]  # Chromium 假相機錄的檔有重複的 dts，單獨一段剪出來（mp4Cut）就有，不是合成造成的
                check("合成的檔：ffmpeg 整個解得開（%s）" % " ".join(pr), dec.returncode == 0 and not err, err[:3])
            check("選兩段 → 全部 →「怎麼存？」合成一個檔／每段各一個檔（2 個）；合成：一個檔、MIsw 有兩段（各自的錄影時間）、2 桿照先後、第二桿的時間在第二段之後、兩段都變已存", "怎麼存" in q and "合成一個檔" in q and "每段各一個檔（2 個）" in q and len(nw) == 1 and I[0].get("joined") == 2 and cl and len(cl) == 2 and cl[0]["srcWhen"] < cl[1]["srcWhen"] and sh and [x["n"] for x in sh] == [1, 2] and sh[1]["hit"] > cl[1]["at"] and "_2桿" in nw[0].suggested_filename and await pg.locator(".sw-lcard em").all_inner_texts() == ["已存", "已存"], (q, pv, [d.suggested_filename for d in nw], cl, sh))
            await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0})}"); await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(600); await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600); await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
            q, pv, nw, I = await merged("每段各一個檔")
            check("每段各一個檔：兩個檔、各 1 桿", len(nw) == 2 and all(len(i.get("shots") or []) == 1 for i in I), ([d.suggested_filename for d in nw], pv))
        else: check("影片庫有一段有 sw，可以做合成的測試", False)
        # 手機的分享選單（模擬）：第一段直接交被拒絕（不是跟在點按後面）→ 出現「存第 1 段」；存好 → 「已存 1／2」「存下一段（2／2）」；第二段取消分享 → 沒存
        await pg.evaluate("""async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:0});const mm=window.matchMedia.bind(window);window.matchMedia=q=>/hover/.test(q)?{matches:false}:mm(q);window.__sh=[];navigator.canShare=()=>true;navigator.share=async o=>{const n=window.__sh.length;window.__sh.push(o.files[0].name+':'+o.files[0].size);if(n===0){const e=new Error('x');e.name='NotAllowedError';throw e}if(n===2){const e=new Error('x');e.name='AbortError';throw e}}}""")
        await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(600); await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600); await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
        for c in await pg.locator(".sw-lcard").all(): await c.click(); await pg.wait_for_timeout(100)
        await pg.locator(".sw-lsv").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq button", has_text="原始影片").click()
        g1 = pg.locator(".sw-lsvp .sw-lok:not([hidden])"); await g1.wait_for(timeout=20000); t1 = await g1.text_content(); await pg.screenshot(path=O + "m_first.png"); await g1.click()
        for i in range(60):
            await pg.wait_for_timeout(300)
            if await pg.locator(".sw-lsvp .sw-lok:not([hidden])", has_text="存下一段").count(): break
        p2 = await pg.locator(".sw-lsvp").inner_text(); await pg.screenshot(path=O + "progress.png"); await pg.locator(".sw-lsvp .sw-lok", has_text="存下一段").click()
        for i in range(60):
            await pg.wait_for_timeout(300)
            if await pg.locator(".sw-lsvp b", has_text="存好了").count(): break
        p3 = await pg.locator(".sw-lsvp").inner_text(); sh = await pg.evaluate("()=>window.__sh"); await pg.locator(".sw-lsvp button", has_text="關閉").click(); await pg.wait_for_timeout(800)
        tags = sorted(await pg.locator(".sw-lcard em").all_inner_texts())
        check("手機：第一段被拒絕就出現「存第 1 段（1／2）」；存好出現「已存 1／2」「存下一段（2／2）」「停止」；第二段取消＝沒存；最後「存好了 1／2 段」、一張已存", "存第 1 段（1／2）" in t1 and "已存 1／2" in p2 and "存下一段（2／2）" in p2 and "停止" in p2 and "存好了 1／2 段" in p3 and len(sh) == 3 and tags == ["已存", "未存"], (t1, p2, p3, sh, tags))
        # 手機存大檔（回看 → 原始影片）：讀好不自動交分享選單，出現「存到手機」，按了才交
        await pg.evaluate("()=>{SWING.CFG.saveBigMB=0.0001;window.__sh=[];navigator.share=async o=>{window.__sh.push(o.files[0].name+':'+o.files[0].size)}}")
        await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(800)
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-menu button", has_text="原始影片").click()
        sv = pg.locator(".sw-ov .sw-save", has_text="存到手機"); await sv.wait_for(timeout=20000); await pg.wait_for_timeout(300); sh0 = await pg.evaluate("()=>window.__sh.length"); await pg.screenshot(path=O + "big_tap.png")
        await sv.click(); await pg.wait_for_timeout(1200); sh1 = await pg.evaluate("()=>({sh:window.__sh,hold:!!window.__swing.tjHold,ov:!!document.querySelector('.sw-ov')})")
        check("手機存大檔：不自動交、按「存到手機」才交（一個檔）、存完關掉、軌跡恢復", sh0 == 0 and len(sh1["sh"]) == 1 and "_原始" in sh1["sh"][0] and not sh1["hold"] and not sh1["ov"], (sh0, sh1))
        await pg.evaluate("()=>{delete SWING.CFG.saveBigMB}")
        await pg.wait_for_timeout(800); check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(main())
