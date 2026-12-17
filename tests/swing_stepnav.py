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
ST = "()=>{const S=window.__swing,b=s=>{const e=document.querySelector('.sw-step.'+s);return !!e&&!e.hidden&&getComputedStyle(e).display!=='none'};return {cur:S.libCur,k:S.k,n:S.items.length,whole:!!(S.items[S.k]||{}).whole,pv:b('prev'),nx:b('next'),fl:(document.querySelector('.sw-segfl')||{}).textContent||'',back:(document.querySelector('.sw-nback')||{}).textContent||'',paused:!!(S.video&&S.video.paused),busy:!!S.libStepping||!document.querySelector('.sw-acts')}}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y4M])
        ctx = await b.new_context(viewport={"width": W, "height": 740 if W < 700 else 800}, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, permissions=["camera", "microphone"])
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme','%s');return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-lib');q.onsuccess=q.onerror=q.onblocked=()=>r()})}" % TH); await pg.reload(); await pg.wait_for_timeout(500)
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
        bk = await pg.evaluate("()=>{const b=document.querySelector('.sw-nback'),r=document.querySelector('.sw-row'),l=document.querySelector('.sw-list');if(!b)return null;const a=b.getBoundingClientRect(),rr=r.getBoundingClientRect(),lr=l.getBoundingClientRect();return {inRow:r.contains(b),right:Math.abs(a.right-rr.right)<2,afterList:a.left>=lr.right-0.5,top:!!document.querySelector('.sw-nav'),vis:a.width>0&&a.right<=innerWidth}}")
        check("「‹ 暫存區」在清單那一排的最右邊（上面沒有導覽列）", bk and bk["inRow"] and bk["right"] and bk["afterList"] and not bk["top"] and bk["vis"], bk)
        if s["n"] > 1:
            await pg.locator(".sw-list button").nth(1).click(); await pg.wait_for_timeout(600); s = await st()
            check("同一段裡的桿用清單換（‹ › 不變）", s["cur"] == old and s["k"] == 1 and not s["pv"] and s["nx"], s)
        await pg.locator(".sw-step.next").click()
        for i in range(120):
            await pg.wait_for_timeout(250); s = await st()
            if s["cur"] == new and not s["busy"]: break
        await pg.wait_for_timeout(250); s = await st(); await pg.screenshot(path=O + "flash.png")
        check("按 ›：到下一段（比較晚錄的）的第 1 桿，中間寫「下一段 HH:MM」；最新那一段 › 收起來", s["cur"] == new and s["k"] == 0 and s["fl"].startswith("下一段 ") and s["pv"] and not s["nx"], s)
        check("換段之後「返回」照舊寫「暫存區」", s["back"] == "暫存區", s)
        await pg.wait_for_timeout(1700); check("「下一段」那一行自己淡掉", await pg.locator(".sw-segfl").count() == 0)
        # 播放中 ‹ 照樣看得到、按一下就換（不會先被當成點影片暫停）
        await pg.locator(".sw-ctl .sw-play").click(); await pg.mouse.move(2, 2); await pg.locator(".sw-stage.sw-pl").wait_for(timeout=5000); await pg.wait_for_timeout(500)
        op = await pg.evaluate("()=>{const e=document.querySelector('.sw-step.prev'),c=getComputedStyle(e);return {op:+c.opacity,pe:c.pointerEvents,paused:window.__swing.video.paused}}"); await pg.screenshot(path=O + "playing.png")
        check("播放中 ‹ › 一直看得到、按得到", op["op"] > 0.9 and op["pe"] != "none" and not op["paused"], op)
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
        # 開「分析」：‹ 不和左邊那一排關鍵畫面鍵重疊
        await pg.locator(".sw-acts button", has_text="分析").click(); await pg.wait_for_timeout(700)
        ov = await pg.evaluate("()=>{const k=document.querySelector('.sw-keys'),p=document.querySelector('.sw-step.prev'),c=document.querySelector('.sw-ctl'),g=document.querySelector('.sw-stage').getBoundingClientRect();if(!p||p.hidden)return {skip:1};const a=p.getBoundingClientRect(),hit=e=>{if(!e||getComputedStyle(e).display==='none')return false;const b=e.getBoundingClientRect();return !(a.right<=b.left||a.left>=b.right||a.bottom<=b.top||a.top>=b.bottom)};return {keys:hit(k),ctl:hit(c),in:a.top>=g.top&&a.bottom<=g.bottom,kon:document.querySelector('.sw-stage').classList.contains('kon')}}")
        check("開「分析」：‹ 不壓到關鍵畫面鍵、也不壓到下面的播放列", ov.get("skip") or (ov["kon"] and not ov["keys"] and not ov["ctl"] and ov["in"]), ov); await pg.screenshot(path=O + "analysis.png")
        await pg.locator(".sw-acts button", has_text="分析").click(); await pg.wait_for_timeout(300)
        await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        check("換過段的回看按「返回」：回到暫存區", await pg.locator(".sw-lcard").count() == 2 and await pg.evaluate("()=>window.__swing.libCur==null"))
        # 選影片進來的：只在這一段裡換，不跨到影片庫
        if MP4:
            await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(400)
            await pg.set_input_files(".sw-wrap input[type=file]", MP4); await pg.locator(".sw-cf .sw-save").wait_for(timeout=20000); await pg.locator(".sw-cf .sw-save").click(); await pg.locator(".sw-acts").wait_for(timeout=180000); await pg.wait_for_timeout(900)
            s = await st(); print("     選影片：", s)
            check("選影片進來的：沒有 ‹ ›，返回寫「主畫面」", s["cur"] is None and not s["pv"] and not s["nx"] and await pg.locator(".sw-step").count() == 0 and s["back"] == "主畫面", s)
        check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(main())
