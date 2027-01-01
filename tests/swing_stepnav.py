"""回看的「‹」「›」（使用者 2026-12-17：影片多了之後都要回到上一個畫面再點選下一個很麻煩；21:00 改成換影片）：
‹＝影片庫的上一段（比較早）、›＝下一段（比較晚），都停在第 1 桿；同一段裡的桿用清單選；選影片進來的不出現。
播放中也一直看得到、按一下就換（原本播放中淡掉，要按兩次）。「返回」在清單那一排的最右邊，照舊回到原本的地方。

    python3 tests/swing_stepnav.py 影片.y4m [dark|light] [寬度] [選影片用的短 mp4]

y4m 同 swing_flow.py（假相機的畫面）；先在專案根目錄開 python3 -m http.server 8765（或設 SWING_PORT）。
iPhone 錄的 mp4 要 Chrome 才開得了，所以用 channel="chrome"。約 3 分鐘，截圖在 $OUT（預設 /tmp）/swing_stepnav_*.png
"""
import asyncio, sys, os
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; TH = sys.argv[2] if len(sys.argv) > 2 else "dark"; W = int(sys.argv[3]) if len(sys.argv) > 3 else 393; MP4 = sys.argv[4] if len(sys.argv) > 4 else None
O = os.path.join(os.environ.get("OUT", "/tmp"), f"swing_stepnav_{TH}{W}_"); fails = []
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
ST = "()=>{const S=window.__swing,b=s=>{const e=document.querySelector('.sw-step.'+s);return !!e&&!e.hidden&&getComputedStyle(e).display!=='none'};return {cur:S.libCur,k:S.k,n:S.items.length,whole:!!(S.items[S.k]||{}).whole,pv:b('prev'),nx:b('next'),fl:(document.querySelector('.sw-segfl')||{}).textContent||'',back:(document.querySelector('.sw-nback')||{}).ariaLabel||'',paused:!!(S.video&&S.video.paused),busy:!!S.libStepping||!document.querySelector('.sw-acts')}}"
GEO = """()=>{const st=document.querySelector('.sw-stage'),g=st.getBoundingClientRect(),R=e=>e&&getComputedStyle(e).display!=='none'&&!e.hidden?e.getBoundingClientRect():null,hit=(a,b)=>!!(a&&b)&&!(a.right<=b.left||a.left>=b.right||a.bottom<=b.top||a.top>=b.bottom);
const tg=document.querySelector('.sw-tgl'),bs=[...tg.querySelectorAll('button')].filter(b=>getComputedStyle(b).display!=='none'),T=bs.map(b=>b.getBoundingClientRect()),u=T.length?{left:Math.min(...T.map(r=>r.left)),right:Math.max(...T.map(r=>r.right)),top:Math.min(...T.map(r=>r.top)),bottom:Math.max(...T.map(r=>r.bottom))}:null;
const nx=R(document.querySelector('.sw-step.next')),pv=R(document.querySelector('.sw-step.prev')),pl=R(document.querySelector('.sw-tbar .sw-play')),rt=R(document.querySelector('.sw-tbar .sw-rt')),ks=R(document.querySelector('.sw-keys')),sv=R(document.querySelector('.sw-rsave')),bk=R(document.querySelector('.sw-nback'));
return {txt:bs.map(b=>b.textContent),on:bs.map(b=>b.classList.contains('on')),h:T.length?Math.round(T[0].height):0,w:T.length?Math.round(T[0].width):0,inStage:!!u&&u.left>=g.left&&u.right<=g.right+0.5&&u.top>=g.top&&u.bottom<=g.bottom,right:!!u&&g.right-u.right<16,
hitNx:hit(u,nx),hitPv:hit(u,pv),hitRt:hit(u,rt),hitPl:hit(u,pl),hitKs:hit(u,ks),bottomTools:document.querySelectorAll('.sw-panel .sw-acts').length,bar:[...document.querySelectorAll('.sw-tbar button')].filter(b=>!b.closest('.sw-rtm')).map(b=>[b.textContent,Math.round(b.getBoundingClientRect().left)]),rowOk:!!sv&&!!bk&&sv.right<=innerWidth&&bk.right<=innerWidth&&sv.left>=0&&bk.width>40}}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y4M])
        ctx = await b.new_context(viewport={"width": W, "height": 740 if W < 700 else 800}, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, permissions=["camera", "microphone"])
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-lab-pose','1');localStorage.setItem('mi-theme','%s');return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-lib');q.onsuccess=q.onerror=q.onblocked=()=>r()})}" % TH); await pg.reload(); await pg.wait_for_timeout(500)
        st = lambda: pg.evaluate(ST)
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000); await pg.wait_for_timeout(1200)
        for n in (1, 2):
            await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(int(os.environ.get("REC", "20")) * 1000); await pg.locator(".sw-rec").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=8000)
            for i in range(120):
                await pg.wait_for_timeout(500)
                if await pg.evaluate("n=>window.__swing.cam.clips===n&&!!window.__swing.lastClip&&!document.querySelector('.sw-lthumb em.busy')", n): break
            await pg.wait_for_timeout(1500)
        L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,t:m.t}))"); print("     影片庫（新到舊）：", [(x["id"], x["n"]) for x in L])
        check("影片庫兩段", len(L) == 2, L)
        new, old = L[0]["id"], L[1]["id"]
        await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(500); await pg.locator(".sw-plib").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        await pg.locator(".sw-lcard").last.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(900)
        s = await st(); check("從暫存區打開比較早的那一段：第 1 桿，‹ 收起來（最早那一段）、› 在", s["cur"] == old and s["k"] == 0 and not s["pv"] and s["nx"], s); await pg.screenshot(path=O + "first.png")
        geo = await pg.evaluate("()=>{const g=document.querySelector('.sw-stage').getBoundingClientRect(),r=e=>e&&e.getBoundingClientRect(),n=r(document.querySelector('.sw-step.next'));return {in:n.right<=g.right+0.5&&n.left>=g.left,mid:Math.abs((n.top+n.bottom)/2-(g.top+g.bottom)/2)<4,sz:Math.round(n.width)}}")
        check("› 在影片右邊、上下置中、約 60 px", geo["in"] and geo["mid"] and 56 <= geo["sz"] <= 64, geo)
        r = await pg.evaluate(GEO); print("     開關：", r)
        check("開關疊在影片右下角：軌跡、姿勢（軌跡開著），左右並排、68×44，不壓到 ›、播放鍵、1×；下面沒有工具列", r["txt"] == ["軌跡", "姿勢"] and r["on"][0] and r["inStage"] and r["right"] and 60 <= r["w"] <= 68 and 24 <= r["h"] <= 45 and not r["hitNx"] and not r["hitRt"] and not r["hitPl"] and r["bottomTools"] == 0 and r["rowOk"], r)
        check("工具列由左到右：刪除｜速度｜播放｜存檔｜返回；影片上沒有垃圾桶", [x[0] for x in r["bar"]] == ["刪除", "1×速度", "", "存檔", "‹返回"] and [x[1] for x in r["bar"]] == sorted(x[1] for x in r["bar"]) and await pg.locator(".sw-stage .sw-del").count() == 0, r["bar"])
        bk = await pg.evaluate("()=>{const b=document.querySelector('.sw-nback');if(!b)return null;const a=b.getBoundingClientRect(),cs=getComputedStyle(b),hit=e=>{if(!e||!e.offsetParent&&getComputedStyle(e).position!=='fixed')return false;const r=e.getBoundingClientRect();return r.width>0&&r.left<a.right&&r.right>a.left&&r.top<a.bottom&&r.bottom>a.top},sel=['.sw-rsave','.sw-del','.sw-list button','.sw-tbar .sw-play','.sw-tbar .sw-rt','.sw-step','.sw-tgl button'];return {fixed:cs.position==='fixed',sq:Math.round(a.width)===88&&Math.round(a.height)===88,corner:Math.abs(innerWidth-a.right)<=14&&Math.abs(innerHeight-a.bottom)<=14,label:b.textContent,over:sel.filter(q=>[...document.querySelectorAll(q)].some(hit)),top:!!document.querySelector('.sw-nav')}}")
        check("返回是最下面工具列最右邊那一格（2026-12-20），在右下角，不蓋到存檔、清單、播放、倍率、‹ ›、開關膠囊（上面沒有導覽列）", bk and bk["corner"] and bk["label"] == "‹返回" and not bk["over"] and not bk["top"], bk)
        if s["n"] > 1:
            await pg.locator(".sw-list button").nth(1).click(); await pg.wait_for_timeout(600); s = await st()
            check("同一段裡的桿用清單換（‹ › 不變）", s["cur"] == old and s["k"] == 1 and not s["pv"] and s["nx"], s)
        await pg.locator(".sw-step.next").click()
        for i in range(120):
            await pg.wait_for_timeout(250); s = await st()
            if s["cur"] == new and not s["busy"]: break
        await pg.wait_for_timeout(250); s = await st(); await pg.screenshot(path=O + "flash.png")
        check("按 ›：到下一段（比較晚錄的）的第 1 桿，中間寫「下一段 HH:MM」；最新那一段 › 收起來", s["cur"] == new and s["k"] == 0 and s["fl"].startswith("下一段 ") and s["pv"] and not s["nx"], s)
        check("換段之後「返回」照舊寫「回暫存區」", s["back"] == "回暫存區", s)
        await pg.wait_for_timeout(1700); check("「下一段」那一行自己淡掉", await pg.locator(".sw-segfl").count() == 0)
        # 播放中 ‹ 照樣看得到、按一下就換（不會先被當成點影片暫停）
        await pg.locator(".sw-tbar .sw-play").click(); await pg.mouse.move(2, 2); await pg.locator(".sw-stage.sw-pl").wait_for(timeout=5000); await pg.wait_for_timeout(500)
        op = await pg.evaluate("()=>{const e=document.querySelector('.sw-step.prev'),c=getComputedStyle(e);return {op:+c.opacity,pe:c.pointerEvents,paused:window.__swing.video.paused}}"); await pg.screenshot(path=O + "playing.png")
        check("播放中 ‹ › 一直看得到、按得到", op["op"] > 0.9 and op["pe"] != "none" and not op["paused"], op)
        sk = pg.locator(".sw-tgl button", has_text="軌跡"); TJ = "()=>({on:[...document.querySelectorAll('.sw-tgl button')].find(b=>b.textContent==='軌跡').classList.contains('on'),paused:window.__swing.video.paused})"
        await sk.click(); await pg.wait_for_timeout(300); a1 = await pg.evaluate(TJ); check("播放中按「軌跡」：一下就關掉，影片照樣在播（不會被當成點影片）", not a1["on"] and not a1["paused"], a1); await sk.click(); await pg.wait_for_timeout(200)
        await pg.locator(".sw-step.prev").click()
        for i in range(120):
            await pg.wait_for_timeout(250); s = await st()
            if s["cur"] == old and not s["busy"]: break
        await pg.wait_for_timeout(250); s = await st()
        check("播放中按一下 ‹：馬上回到上一段的第 1 桿，寫「上一段」", s["cur"] == old and s["k"] == 0 and s["fl"].startswith("上一段 "), s)
        await pg.screenshot(path=O + "paused.png")
        await pg.locator(".sw-step.next").click()
        for i in range(120):
            await pg.wait_for_timeout(250); s = await st()
            if s["cur"] == new and not s["busy"]: break
        await pg.wait_for_timeout(1800)
        # 開「姿勢」：左下的小卡不壓到 ‹ ›、右下的開關、播放列
        await pg.locator(".sw-acts button", has_text="姿勢").click(); await pg.wait_for_timeout(700)
        PO = "()=>{const v=e=>e&&!e.hidden&&getComputedStyle(e).display!=='none',c=document.querySelector('.sw-po');if(!v(c))return {on:0};const a=c.getBoundingClientRect(),g=document.querySelector('.sw-stage').getBoundingClientRect(),hit=[...document.querySelectorAll('.sw-step,.sw-tgl button,.sw-jog,.sw-tbar,.sw-stage>.sw-msg')].filter(v).filter(e=>{const b=e.getBoundingClientRect();return !(a.right<=b.left||a.left>=b.right||a.bottom<=b.top||a.top>=b.bottom)}).map(e=>e.className||e.textContent);return {on:1,hit,in:a.left>=g.left&&a.right<=g.right&&a.top>=g.top&&a.bottom<=g.bottom,cut:c.scrollWidth>c.clientWidth+1,t:c.innerText}}"
        ov = await pg.evaluate(PO); check("開「姿勢」：小卡在影片裡、不壓到 ‹ ›、開關、播放列", ov["on"] and not ov["hit"] and ov["in"] and not ov["cut"], ov)
        # 每一句都放進去量（最長的那一句也不能截斷、不能壓到別的鍵）
        for k, w in (("臀部往前約 12 公分", "練習：臀部貼著椅背揮"), ("頭升高約 12 公分", "練習：前傾留到擊球後"), ("這一桿沒有起身", ""), ("鏡頭在動，沒有判斷", ""), ("切球只畫線，不判斷", ""), ("這一桿看不清楚", "")):
            ov = await pg.evaluate("([a,b])=>{const c=document.querySelector('.sw-po');c.children[0].textContent=a;c.children[1].textContent=b;c.children[1].style.display=b?'':'none';window.dispatchEvent(new Event('resize'));return (%s)()}" % PO, [k, w]); check("小卡放「%s」：不截斷、不壓到別的鍵" % k, ov["on"] and not ov["hit"] and ov["in"] and not ov["cut"], ov)
        r = await pg.evaluate(GEO); check("開「姿勢」：右下的開關（姿勢是綠的）不壓到 ‹ ›、播放列", r["on"][1] and not r["hitNx"] and not r["hitPv"] and not r["hitRt"] and not r["hitPl"], r); await pg.screenshot(path=O + "pose.png")
        await pg.locator(".sw-acts button", has_text="姿勢").click(); await pg.wait_for_timeout(300)
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        check("換過段的回看按「返回」：回到暫存區", await pg.locator(".sw-lcard").count() == 2 and await pg.evaluate("()=>window.__swing.libCur==null"))
        # 選影片進來的：只在這一段裡換，不跨到影片庫
        if MP4:
            await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(400)
            await pg.set_input_files(".sw-wrap input[type=file]", MP4); await pg.locator(".sw-cf .sw-save").wait_for(timeout=20000); await pg.locator(".sw-cf .sw-save").click(); await pg.locator(".sw-acts").wait_for(timeout=180000); await pg.wait_for_timeout(900)
            s = await st(); print("     選影片：", s)
            check("選影片進來的：沒有 ‹ ›，返回寫「回主畫面」", s["cur"] is None and not s["pv"] and not s["nx"] and await pg.locator(".sw-step").count() == 0 and s["back"] == "回主畫面", s)
            r = await pg.evaluate(GEO); check("選影片進來的（多桿）：存檔、返回整顆在畫面裡", r["rowOk"], r)
        check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(main())
