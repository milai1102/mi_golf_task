import os
"""錄影頁的新流程（使用者 2026-12-15）：錄完留在相機 → 自動存進影片庫 → 左下角縮圖 → 瀏覽 → 回看 → 一層一層返回。
用 Chromium 的假相機，拿一段實拍當相機畫面：

    ffmpeg -i data/swing/driver/raw/<一段>.MP4 -vf scale=540:960 -pix_fmt yuv420p -r 30 /tmp/cam.y4m
    python3 tests/swing_flow.py /tmp/cam.y4m [dark|light] [寬度]

先在專案根目錄開 python3 -m http.server 8765。約 2 分鐘。截圖在 /tmp/swing_flow_*.png
"""
import asyncio, sys, re
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; TH = sys.argv[2] if len(sys.argv) > 2 else "dark"; W = int(sys.argv[3]) if len(sys.argv) > 3 else 393; O = f"/tmp/swing_flow_{TH}{W}_"; fails = []
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
COUNT = "(()=>{const md=navigator.mediaDevices;if(!md||md.__n!=null)return;md.__n=0;const g=md.getUserMedia.bind(md);md.getUserMedia=c=>{if(c.video)md.__n++;return g(c)}})()"
TOLIB = "()=>{const S=window.__swing;S.vids.forEach(v=>{if(v.bg)v.bg.x=true});S.replaceAll=true;S.libShow('cam')}"   # 從相機那一串進暫存區（畫面上是「空間不夠 → 去暫存區」；回看的「暫存區」鍵 2026-12-27 拿掉）
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y4M])
        ctx = await b.new_context(viewport={"width": W, "height": 740 if W < 700 else 800}, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, permissions=["camera", "microphone", "geolocation"], geolocation={"latitude": 24.9, "longitude": 121.15, "accuracy": 5}, accept_downloads=True)   # 給過定位權限：全站預先定位照樣在跑（2026-12-18）
        await ctx.add_init_script(COUNT); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme','%s');return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-lib');q.onsuccess=q.onerror=q.onblocked=()=>r()})}" % TH); await pg.reload(); await pg.wait_for_timeout(500)
        gum = lambda: pg.evaluate("()=>navigator.mediaDevices.__n")
        cam = lambda: pg.evaluate("()=>window.__swing.cam")
        check("主畫面：錄影大圖卡、暫存區卡，下面小鍵看範例影片；還沒有影片時沒有橘色數字", await pg.locator(".sw-pcam").inner_text() == "錄影" and not await pg.locator(".vh-n").is_visible() and await pg.locator(".vh-st>i").count() == 0 and "還沒有影片" in await pg.locator(".sw-plib").inner_text() and await pg.locator(".sw-pcam").count() == 1 and await pg.locator(".sw-pick.need").count() == 1 and await pg.locator(".sw-plib").count() == 1 and await pg.locator(".sw-pdemo").count() == 1); await pg.screenshot(path=O + "home.png")
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); await pg.wait_for_timeout(1500)
        check("還沒錄過：左下角沒有縮圖", not await pg.locator(".sw-lthumb").is_visible())
        g0 = await gum()
        # 第一段：錄 12 秒（實拍那一段的揮桿在裡面）→ 停止 → 留在相機
        await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(2500); await pg.screenshot(path=O + "rec.png")
        lab = await pg.evaluate("()=>[getComputedStyle(document.querySelector('.sw-pz'),'::after').content,getComputedStyle(document.querySelector('.sw-camov .sw-rec'),'::after').content]"); check("錄影中兩顆鍵都寫字：暫停、結束", "暫停" in lab[0] and "結束" in lab[1], lab)
        await pg.wait_for_timeout(9500); await pg.locator(".sw-rec").click(); t0 = asyncio.get_event_loop().time()
        await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=6000); dt = asyncio.get_event_loop().time() - t0
        c = await cam(); check("按停止：留在相機畫面、馬上可以再錄（不跳去回看）", c["state"] == "ready" and c.get("last") == "done" and await pg.evaluate("()=>document.querySelector('.sw-wrap').classList.contains('sw-camon')&&!document.querySelector('.sw-acts')") and dt < 4, (c, dt))
        for i in range(60):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("()=>!!window.__swing.lastClip&&!document.querySelector('.sw-lthumb em.busy')"): break
        clip = await pg.evaluate("()=>{const m=window.__swing.lastClip;return m&&{n:m.n,secs:m.secs,size:m.size,thumb:(m.thumb||'').slice(0,22),name:m.name,saved:m.saved,mem:!!m.mem}}")
        check("這一段自動存進影片庫：有長度、有縮圖、算出幾桿、還沒存到相簿", bool(clip) and clip["secs"] > 10 and clip["size"] > 20000 and clip["thumb"].startswith("data:image/jpeg") and clip["n"] is not None and not clip["saved"] and not clip["mem"], clip)
        th = await pg.evaluate("()=>{const b=document.querySelector('.sw-lthumb');if(!b)return null;const r=b.getBoundingClientRect(),g=document.querySelector('.sw-camov .sw-rec').getBoundingClientRect();return {vis:!b.hidden,img:!!b.querySelector('img'),em:(b.querySelector('em')||{}).textContent||'',un:(b.querySelector('b')||{}).textContent||'',left:r.right<g.left,in:r.left>=0&&r.bottom<=innerHeight}}")
        nn = (clip or {}).get("n") or 0  # 這一段實際切到幾桿：0 桿時縮圖不寫「0 桿」（假相機的影片前 12 秒可能沒有真的揮桿，切球要打到球才算，2026-12-16）
        check("左下角出現縮圖：寫幾桿（0 桿不寫）、右上角不寫段數", bool(th) and th["vis"] and th["img"] and ((("%d 桿" % nn) in th["em"]) if nn else "桿" not in th["em"]) and not th["un"] and th["left"] and th["in"], (th, nn)); await pg.screenshot(path=O + "after1.png")
        check("暫存的錄影保險清掉了（已經在影片庫）", await pg.evaluate("async()=>!(await window.__swing.rec.pending())"))
        # 第二段：暫停 → 同一個位置「繼續」→ 再暫停 → 左邊「結束」
        await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(2500); await pg.locator(".sw-pz").click(); await pg.wait_for_timeout(600); await pg.screenshot(path=O + "paused.png")
        pz = await pg.evaluate("()=>{const g=document.querySelector('.sw-camov .sw-rec'),e=document.querySelector('.sw-pend'),z=document.querySelector('.sw-pz'),gr=g.getBoundingClientRect(),er=e.getBoundingClientRect();return {go:getComputedStyle(g,'::after').content,end:e.textContent,endVis:getComputedStyle(e).display!=='none',pzHid:getComputedStyle(z).visibility==='hidden',left:er.right<gr.left&&er.left>=0,wide:Math.abs(gr.width-er.width)<2&&gr.height>=80,cover:(r=>r.left>=gr.left&&r.right<=gr.right+1&&r.top>=gr.top-1)(z.getBoundingClientRect()),in:gr.right<=innerWidth}}")
        check("暫停時：「繼續」在原本「暫停」的位置、左邊「結束」，兩顆一樣大", "繼續" in pz["go"] and pz["end"] == "結束" and pz["endVis"] and pz["pzHid"] and pz["left"] and pz["wide"] and pz["cover"] and pz["in"], pz)
        await pg.locator(".sw-camov .sw-rec").click(); await pg.wait_for_timeout(500); c = await cam(); check("暫停中按「繼續」：繼續錄（不是結束）", c["state"] == "rec", c)
        await pg.wait_for_timeout(2500); r = await pg.locator(".sw-pz").bounding_box(); bx = (r["x"] + r["width"] / 2, r["y"] + r["height"] / 2); fr = await pg.evaluate("()=>{const s=document.querySelector('.sw-stage');return [getComputedStyle(s,'::before').animationName,getComputedStyle(document.querySelector('.sw-rec i')).animationName,getComputedStyle(s).backgroundColor]}"); check("錄影中：整個背景紅色、慢慢一明一暗，鍵自己不閃", fr == ["swRecFr", "none", "rgb(240, 32, 47)"], fr); check("錄影中「暫停」佔右半邊", r["x"] >= W * 0.5 and r["x"] + r["width"] > W * 0.9 and r["width"] >= 150 and r["height"] >= 80, r); await pg.mouse.click(*bx); await pg.wait_for_timeout(100); await pg.mouse.click(*bx); await pg.wait_for_timeout(300); c = await cam(); fr = await pg.evaluate("()=>{const s=document.querySelector('.sw-stage');return [getComputedStyle(s,'::before').content,getComputedStyle(s).backgroundColor]}"); check("暫停：整個背景黃色、不動", fr == ["none", "rgb(255, 202, 26)"], fr); check("連點兩下「暫停」：還是暫停，沒有繼續、沒有結束", c["state"] == "paused", c); await pg.wait_for_timeout(200); await pg.locator(".sw-pend").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=6000)
        for i in range(60):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("()=>window.__swing.cam.clips===2&&!document.querySelector('.sw-lthumb em.busy')"): break
        c = await cam(); check("暫停中按「結束」：這一段也存好，還在相機", c.get("clips") == 2 and c["state"] == "ready", c)
        # 太短
        await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(1200); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(800)
        t = await pg.locator(".sw-camov .sw-txt").text_content(); c = await cam(); check("錄不到 3 秒：寫「太短」、不存、還在相機", "太短" in t and c.get("last") == "short" and c["state"] == "ready", (t, c))
        check("連錄三段，相機只開過一次（沒有再問權限）", await gum() == g0, (g0, await gum()))
        # 返回＝回到上一層（使用者 2026-12-16：從哪裡來就回哪裡）。路線一：相機 → 縮圖（最新那一段）→ 返回 → 相機
        newest = await pg.evaluate("async()=>(await window.__swing.lib.list())[0].id")
        await pg.wait_for_timeout(1500); await pg.locator(".sw-lthumb").click(no_wait_after=True); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600)
        rv0 = await pg.evaluate("()=>({cur:window.__swing.libCur,nav:[...document.querySelectorAll('.sw-rnav button')].filter(b=>b.style.display!=='none').map(b=>b.textContent),acts:[...document.querySelectorAll('.sw-acts button')].filter(b=>b.style.display!=='none').map(b=>b.textContent)})")
        check("相機點縮圖：直接進最新那一段的回看，工具列「刪除｜速度｜播放｜存檔｜返回」（2026-12-27，沒有「暫存區」），開關疊在影片上", rv0["cur"] == newest and rv0["nav"] == ["刪除", "1×速度", "", "存檔", "‹返回"] and await pg.locator(".sw-nav").count() == 0 and not any(t in rv0["acts"] for t in ("返回", "主畫面", "暫存區")), (rv0, newest)); await pg.screenshot(path=O + "thumb_review.png")
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.wait_for_timeout(800)
        check("縮圖進來的回看按「返回」：回到相機（不是清單），沒有重新要權限", await gum() == g0 and (await cam())["state"] == "ready" and await pg.locator(".sw-lib").count() == 0, (g0, await gum()))
        # 路線二：從相機那一串進清單 → 點一段 → 返回＝清單 → 返回＝相機
        await pg.wait_for_timeout(800); await pg.locator(".sw-lthumb").click(no_wait_after=True); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600)
        await pg.evaluate(TOLIB); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        check("相機那一串的清單：清單最下面的返回寫「相機」，回看的返回收起來", not await pg.locator(".sw-nback").is_visible() and await pg.locator(".sw-lback").get_attribute("aria-label") == "回相機" and not await pg.locator(".sw-acts").is_visible(), (await pg.locator(".sw-lback").get_attribute("aria-label"), await pg.locator(".sw-acts").is_visible()))
        await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600)
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        check("清單點進去的回看按「返回」：回到清單", await pg.locator(".sw-lcard").count() == 2)
        await pg.locator(".sw-lback").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.wait_for_timeout(800)
        check("清單按「相機」：回到相機，沒有重新要權限", await gum() == g0 and (await cam())["state"] == "ready")
        # 瀏覽（相機的「全部影片」）
        await pg.wait_for_timeout(1500); await pg.locator(".sw-lthumb").click(no_wait_after=True); await pg.locator(".sw-rsave").wait_for(timeout=120000); await pg.evaluate(TOLIB); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400); await pg.screenshot(path=O + "lib_ask.png")
        check("進瀏覽頁面：不跳詢問框（使用者 2026-12-16）", await pg.locator(".sw-lmodal").count() == 0)
        lb = await pg.evaluate("()=>{const v=e=>!!e&&!e.hidden&&getComputedStyle(e).display!=='none',bar=document.querySelector('.sw-lbar'),r=bar.getBoundingClientRect();return {hd:[...document.querySelectorAll('.sw-ltop button')].length,bar:v(bar),bot:Math.abs(r.bottom-innerHeight)<2,back:v(bar.querySelector('.sw-lback')),sel:v(bar.querySelector('.sw-lsel')),sv:[...bar.querySelectorAll('button')].some(b=>/存到相簿/.test(b.textContent)),all:!!document.querySelector('.sw-lall')||v(bar.querySelector('.sw-lact'))}}")
        check("暫存區（使用者 2026-12-20）：上面標題「暫存區」右邊一顆「選取」和容量；右下角浮動的返回；沒有「全部存到相簿」", (await pg.locator(".sw-lhd b").text_content()).startswith("暫存區") and lb["hd"] == 2 and lb["bar"] and lb["bot"] and lb["back"] and not lb["sel"] and not lb["sv"] and not lb["all"], lb); await pg.screenshot(path=O + "lib_all.png")
        await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(150); sm = await pg.evaluate("()=>({vis:[...document.querySelectorAll('.sw-lbar button')].filter(b=>!b.hidden&&getComputedStyle(b).display!=='none').map(b=>b.textContent),dis:[...document.querySelectorAll('.sw-lbar .sw-ldl,.sw-lbar .sw-lact')].map(b=>b.disabled),t:document.querySelector('.sw-lhd>b').innerText,back:document.querySelector('.sw-lback').hidden,sel:document.querySelector('.sw-lsel').textContent})"); await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(150)
        check("選取模式：標題「已選 0 段」、上面「取消」、最下面「刪除｜存檔｜返回」，還沒選前兩顆變淡", sm["dis"] == [True, True] and sm["t"].strip() == "已選 0 段" and not sm["back"] and sm["sel"] == "取消" and sm["vis"] == ["刪除", "存檔", "‹返回"] and not any("存到相簿" in t for t in sm["vis"]), sm)
        cards = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lcard')].map(c=>{const r=c.getBoundingClientRect();return {img:!!c.querySelector('img'),tag:c.querySelector('em').textContent,tx:c.querySelector('.sw-ltx').textContent,fit:r.left>=0&&r.right<=innerWidth+1&&c.querySelector('.sw-ltx').scrollWidth<=c.clientWidth+1}})")
        check("兩張卡片：縮圖、時間、幾桿、「未存」，沒有超出畫面", len(cards) == 2 and all(x["img"] and x["tag"] == "未存" and re.search(r"\d\d:\d\d", x["tx"]) and "桿" in x["tx"] and x["fit"] for x in cards), cards)
        info = await pg.locator(".sw-lhd>b").text_content(); rule = await pg.locator(".sw-lib .sw-lfoot").text_content(); top = await pg.locator(".sw-lhd .sw-lrule").is_visible(); low = await pg.evaluate("()=>{const f=document.querySelector('.sw-lfoot').getBoundingClientRect(),c=[...document.querySelectorAll('.sw-lcard')].pop().getBoundingClientRect();return f.top>=c.bottom}"); bk = await pg.locator(".sw-lback").get_attribute("aria-label"); one = await pg.evaluate("()=>{const b=document.querySelector('.sw-lhd>b').getBoundingClientRect(),s=document.querySelector('.sw-lhd .sw-lsel').getBoundingClientRect();return b.height<40&&b.right<=s.left+0.5}")
        check("最上面：標題「暫存區（2 段・N MB）」一行、不壓到「選取」；紅字「存過的 7 天後刪除」在卡片最下面、上面沒有紅字；返回寫「相機」", info.startswith("暫存區（2 段・") and "MB" in info and rule == "存過的 7 天後刪除" and low and not top and one and not await pg.locator(".sw-linfo").count() and bk == "回相機", (info, rule, low, top, one, bk)); await pg.screenshot(path=O + "lib.png")
        # 點卡片 → 回看
        await pg.locator(".sw-lcard").last.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(800)
        rv = await pg.evaluate("()=>({n:window.__swing.items.filter(x=>!x.whole).length,nav:[...document.querySelectorAll('.sw-rnav button')].filter(b=>b.style.display!=='none').map(b=>b.textContent),acts:[...document.querySelectorAll('.sw-acts button')].filter(b=>b.style.display!=='none').map(b=>b.textContent),lib:window.__swing.libCur!=null,log:window.__swing.log||[]})")
        check("點卡片：進原本的回看，用錄影中算好的姿勢（不重掃），工具列「刪除｜速度｜播放｜存檔｜返回」", rv["lib"] and rv["nav"] == ["刪除", "1×速度", "", "存檔", "‹返回"] and await pg.locator(".sw-nav").count() == 0 and not any(t in rv["acts"] for t in ("返回", "主畫面", "暫存區")) and "用錄影中算好的姿勢" in rv["log"], rv); await pg.screenshot(path=O + "review.png")
        if rv["n"]:
            await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); mc = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lmodal button')].map(b=>b.textContent||b.getAttribute('aria-label'))"); mb = await pg.locator(".vs-row .vs-nm b").all_inner_texts(); await pg.screenshot(path=O + "savemenu.png"); fitm = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lmodal button')].every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&b.scrollWidth<=b.clientWidth+1})")
            check("回看的「存檔」：沒有垃圾桶、有軌跡／只有揮桿／原始檔案三列、取消，都在畫面內、字沒被截斷", "刪除" not in mc and mc[-1] == "取消" and mb == ["有軌跡", "只有揮桿", "原始檔案"] and fitm, (mc, mb)); await pg.locator(".sw-lmodal button", has_text="取消").click(); await pg.wait_for_timeout(200)
        print("     這一段在回看找到", rv["n"], "桿")
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        check("回看按「返回」：回到暫存區，沒有詢問框", await pg.locator(".sw-lmodal").count() == 0 and await pg.locator(".sw-lcard").count() == 2)
        await pg.locator(".sw-lback").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.wait_for_timeout(1200)
        check("瀏覽頁面按「相機」：回到相機，沒有重新要權限", await gum() == g0 and (await cam())["state"] == "ready" and await pg.locator(".sw-lthumb").is_visible(), (g0, await gum())); await pg.screenshot(path=O + "camback.png")
        await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(500)
        hm = await pg.evaluate("()=>({home:!!document.querySelector('.sw-pcam'),keep:!!window.__swing.camKeep,live:(window.__swing.camAll||[]).some(s=>s.getTracks().some(t=>t.readyState==='live')),sub:document.querySelector('.sw-plib .vh-n').textContent,lab:document.querySelector('.sw-plib').getAttribute('aria-label'),th:document.querySelectorAll('.sw-plib .vh-st img').length})")
        check("相機按「返回」：回主畫面，相機那一條留著（2026-12-18：一頁只要一次權限）；「暫存區」寫幾段沒存、有縮圖", hm["home"] and hm["keep"] and hm["live"] and hm["sub"] == "2 段沒存" and "2 段還沒存" in hm["lab"] and hm["th"] == 2, hm)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.wait_for_timeout(600)
        check("主畫面再按「開相機錄」：沿用同一條，沒有重新要權限", await gum() == g0 and (await cam())["state"] == "ready", (g0, await gum()))
        await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(500)
        # 重新載入：影片還在；從主畫面進去，存到相簿（電腦＝下載）
        await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        check("重新載入後影片還在；從主畫面進來返回寫「主畫面」", await pg.locator(".sw-lcard").count() == 2 and await pg.locator(".sw-lback").get_attribute("aria-label") == "回主畫面")
        await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600)
        check("主畫面 → 清單 → 回看：清單那一排右邊是返回", await pg.locator(".sw-nback").count() == 1)
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        check("回看按「返回」：回到清單，清單的返回寫「主畫面」", await pg.locator(".sw-lback").get_attribute("aria-label") == "回主畫面")
        await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(500); check("清單按「主畫面」：回到主畫面", await pg.locator(".sw-pcam").count() == 1)
        await pg.locator(".sw-plib").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        # 存到相簿只在回看：存檔 → 原始檔案（暫存區的「存到相簿」2026-12-18 拿掉）
        dls = []; pg.on("download", lambda d: dls.append(d)); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600)
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq [data-k=raw]").click()
        for i in range(40):
            await pg.wait_for_timeout(300)
            if len(dls) >= 1: break
        await pg.wait_for_timeout(500)
        if await pg.locator(".sw-ov .sw-cxl", has_text="關閉").count(): await pg.locator(".sw-ov .sw-cxl", has_text="關閉").click(); await pg.wait_for_timeout(300)
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(400)
        tags = await pg.locator(".sw-lcard em").all_inner_texts(); names = [d.suggested_filename for d in dls]
        check("回看 → 存檔 → 原始檔案：存整段（電腦＝下載），那一張卡片變「已存」", len(dls) == 1 and tags == ["已存", "未存"] and all(re.match(r"swing_\d{8}_\d{4}_原始.*\.mp4$", n) for n in names), (names, tags)); await pg.screenshot(path=O + "lib_saved.png")
        check("暫存區平常最下面只有「返回」", await pg.evaluate("()=>!document.querySelector('.sw-lback').hidden&&document.querySelector('.sw-lsel').textContent==='選取'&&!document.querySelector('.sw-lall')&&document.querySelector('.sw-lact').hidden"))
        if dls:
            path = await dls[0].path(); head = open(path, "rb").read(); check("交出去的原始檔案：不分段（沒有 moof）、檔案裡寫了 MIsw（raw）", b"moof" not in head[:200000] and b"MIsw" in head and b'"raw":true' in head, len(head))
        # 選取 → 刪除 → 確認
        await pg.locator(".sw-lsel").click(); await pg.locator(".sw-lcard").first.click(); await pg.wait_for_timeout(200); await pg.screenshot(path=O + "lib_sel.png")
        await pg.locator(".sw-ldl").click(); await pg.wait_for_timeout(300); sure = await pg.locator(".sw-ldel b").text_content(); await pg.locator(".sw-ldel .sw-lok").click(); await pg.wait_for_timeout(600)
        check("選取後刪除先問；刪掉一段剩一張", "刪除這段影片？" in sure and await pg.locator(".sw-lcard").count() == 1, sure)
        # 存過相簿、超過 7 天的自動清掉（6 天的還在）；沒存過的不清
        keep = await pg.evaluate("async()=>{const L=window.__swing.lib,a=await L.list();await L.patch(a[0].id,{saved:Date.now()-6*864e5,sv:{at:1,k:'raw',n:0}});return (await L.list()).some(x=>x.id===a[0].id)}"); check("存到相簿 6 天：還在", keep)
        await pg.evaluate("async()=>{const L=window.__swing.lib,a=await L.list();await L.patch(a[0].id,{saved:Date.now()-8*864e5,sv:{at:1,k:'raw',n:0}})}"); await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(800)
        check("存到相簿超過 7 天：網頁這一份自動清掉", await pg.locator(".sw-lcard").count() == 0 and await pg.locator(".sw-lnone").count() == 1); await pg.screenshot(path=O + "lib_empty.png")
        # 錄影中網頁被關掉（重新載入）：錄影保險自己放進影片庫，有縮圖、有幾桿，進瀏覽、回看是「返回」
        await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); await pg.wait_for_timeout(1500)
        await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(12000); await pg.reload(); await pg.wait_for_timeout(500)
        for i in range(240):
            await pg.wait_for_timeout(500)
            if await pg.locator(".sw-keep .sw-kgo").count(): break
        kt = await pg.locator(".sw-keep b").text_content() if await pg.locator(".sw-keep").count() else ""
        check("重新載入：上次的錄影自己放進影片庫（不走舊的分析→回看）", "已放進暫存區" in kt and await pg.locator(".sw-acts").count() == 0 and await pg.evaluate("async()=>!(await window.__swing.rec.pending())"), kt); await pg.screenshot(path=O + "rescue.png")
        await pg.locator(".sw-keep .sw-kgo").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000)   # 先放進暫存區、再慢慢找揮桿和做縮圖（2026-12-22）：好了卡片自己更新
        await pg.wait_for_function("()=>{const c=document.querySelector('.sw-lcard');return c&&c.querySelector('img')&&/桿/.test(c.textContent)}", timeout=60000)
        rc = await pg.evaluate("()=>{const c=document.querySelector('.sw-lcard');return {img:!!c.querySelector('img'),tx:c.querySelector('.sw-ltx').textContent}}")
        check("救回來的那一段：清單裡有縮圖、寫幾桿", rc["img"] and "桿" in rc["tx"], rc)
        await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600)
        check("救回來的那一段回看：清單那一排右邊是返回", await pg.locator(".sw-nback").count() == 1)
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000)
        crumb = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/上次停止沒做完|錄影保險放進影片庫/.test(l))"); print("    ", crumb[-2:])
        check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(main())
