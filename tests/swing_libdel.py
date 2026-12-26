"""刪除影片（使用者 2026-12-16：瀏覽影片裡錄錯的要能直接刪）：瀏覽頁長按卡片／右鍵、回看的「存檔」→「刪除這段影片」（2026-12-18 放回來：刪完換到下一段，沒有就照「返回」回去），以及刪掉還在背景算軌跡的那一段。
    python3 tests/swing_libdel.py 影片.y4m [dark|light] [寬度]     # y4m 同 swing_flow.py；先在專案根目錄開 python3 -m http.server 8765（或設 SWING_PORT）。約 1.5 分鐘，截圖在 /tmp/swing_libdel_*.png"""
import re, asyncio, sys, os
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; TH = sys.argv[2] if len(sys.argv) > 2 else "dark"; W = int(sys.argv[3]) if len(sys.argv) > 3 else 393; O = f"/tmp/swing_libdel_{TH}{W}_"; fails = []
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
COUNT = "(()=>{const md=navigator.mediaDevices;if(!md||md.__n!=null)return;md.__n=0;const g=md.getUserMedia.bind(md);md.getUserMedia=c=>{if(c.video)md.__n++;return g(c)}})()"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y4M])
        ctx = await b.new_context(viewport={"width": W, "height": 740 if W < 700 else 800}, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, permissions=["camera", "microphone"], has_touch=W < 700)
        await ctx.add_init_script(COUNT); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-swing-debug','1');localStorage.setItem('mi-theme','%s');return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-lib');q.onsuccess=q.onerror=q.onblocked=()=>r()})}" % TH); await pg.reload(); await pg.wait_for_timeout(500)
        cards = lambda: pg.locator(".sw-lcard").count(); nlib = lambda: pg.evaluate("async()=>(await window.__swing.lib.list()).length")
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000); await pg.wait_for_timeout(1200); g0 = await pg.evaluate("()=>navigator.mediaDevices.__n")
        async def rec(secs, n):
            await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(int(secs * 1000)); await pg.locator(".sw-rec").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=8000)
            for i in range(80):
                await pg.wait_for_timeout(300)
                if await pg.evaluate("n=>window.__swing.cam.clips===n&&!!window.__swing.lastClip", n): break
        # 刪掉還在背景算的那一段：剛停止、縮圖還在算（停止後接著算軌跡）就刪
        await rec(11, 1); id1 = await pg.evaluate("()=>window.__swing.lastClip.id"); await pg.evaluate("id=>window.__swing.lib.del(id)", id1); await pg.wait_for_timeout(6000)
        gone = await pg.evaluate("async id=>({meta:!!(await window.__swing.lib.meta(id)),file:!!(await window.__swing.lib.file(id)),n:(await window.__swing.lib.list()).length,dead:window.__swing.lib.dead(id)})", id1)
        check("還在背景算的那一段被刪掉：沒有被寫回來、沒有出錯", not gone["meta"] and not gone["file"] and gone["n"] == 0 and gone["dead"] and not errs, (gone, errs))
        await rec(4, 2); await rec(4, 3); await rec(4, 4); await pg.wait_for_timeout(800)
        await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-nall").wait_for(timeout=120000); await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        if await pg.locator(".sw-lmodal").count(): await pg.locator(".sw-lmodal .sw-lno").click()
        check("瀏覽頁：三張卡片", await cards() == 3, await cards())
        box = await pg.locator(".sw-lcard").first.bounding_box(); cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        # 按住但手指移開（捲動）：不觸發、也不點開
        await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.wait_for_timeout(150); await pg.mouse.move(cx, cy + 14, steps=3); await pg.wait_for_timeout(700); n0 = await pg.locator(".sw-lmodal").count(); await pg.mouse.move(cx, 8, steps=3); await pg.mouse.up(); await pg.wait_for_timeout(300)
        check("按住之後移開（捲動）：不跳確認框", n0 == 0 and await pg.locator(".sw-lmodal").count() == 0 and await cards() == 3)
        # 長按 0.5 秒：這一段的選單（存檔／刪除這段影片／取消，使用者 2026-12-21），放開不會點開那一段
        await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.wait_for_timeout(700); shown = await pg.locator(".sw-lmodal.sw-lpress").count(); await pg.mouse.up(); await pg.wait_for_timeout(500)
        tp = await pg.locator(".sw-lmodal").inner_text() if await pg.locator(".sw-lmodal").count() else ""
        bt = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lpress button')].map(b=>[b.className,b.textContent||b.getAttribute('aria-label')])")
        check("長按卡片：左上膠卷（原始影片）、右上垃圾桶、第一張圖磚是綠的、最下面「取消」，上面寫日期時間", shown == 1 and [x for x in bt if x[0] == "sw-ldx delx ic"] == [["sw-ldx delx ic", "刪除"]] and ["sw-lnp", "備註"] in bt and (["vs-raw", "原始影片"] in bt or ["vs-tile on", "原始影片"] in bt) and [x[0] for x in bt if x[0].startswith("vs-tile")][0] == "vs-tile on" and bt[-1] == ["sw-lno", "取消"] and re.search(r"\d+/\d+ \d\d:\d\d", tp), (tp, bt)); await pg.screenshot(path=O + "press.png")
        fit0 = await pg.evaluate("()=>{const c=document.querySelector('.sw-lmodal>div').getBoundingClientRect();return c.left>=0&&c.right<=innerWidth&&c.top>=0&&c.bottom<=innerHeight&&[...document.querySelectorAll('.sw-lmodal>div>*')].every(e=>e.scrollWidth<=e.clientWidth+1)}")
        check("長按選單在畫面內、字沒有被截斷", fit0); await pg.locator(".sw-lmodal .sw-lno").click(); await pg.wait_for_timeout(200); check("選單按「取消」：關掉、沒刪", await pg.locator(".sw-lmodal").count() == 0 and await cards() == 3)
        await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.wait_for_timeout(700); await pg.mouse.up(); await pg.wait_for_timeout(300); await pg.locator(".sw-lpress .sw-ldx").click(); await pg.wait_for_timeout(300); shown = await pg.locator(".sw-lmodal.sw-ldel").count()
        tx = await pg.locator(".sw-lmodal").inner_text() if await pg.locator(".sw-lmodal").count() else ""
        check("長按 →「刪除這段影片」：再問「刪除這段影片？」，還沒存的多一行提醒，「刪除／取消」", shown == 1 and "刪除這段影片？" in tx and "還沒存，刪了就沒有了" in tx and "刪除" in tx and "取消" in tx, tx); await pg.screenshot(path=O + "ask.png")
        fit = await pg.evaluate("()=>{const c=document.querySelector('.sw-lmodal>div').getBoundingClientRect();return c.left>=0&&c.right<=innerWidth&&c.top>=0&&c.bottom<=innerHeight&&[...document.querySelectorAll('.sw-lmodal>div>*')].every(e=>e.scrollWidth<=e.clientWidth+1)}")
        check("確認框在畫面內、字沒有被截斷", fit); check("長按放開：沒有點開那一段（還在瀏覽頁）", await pg.locator(".sw-lib").count() == 1 and await pg.evaluate("()=>window.__swing.libCur==null"))
        await pg.locator(".sw-lmodal .sw-lno").click(); await pg.wait_for_timeout(200); check("按「取消」：沒刪", await cards() == 3 and await nlib() == 3)
        # 右鍵（電腦）→ 刪除這段影片 → 刪除
        await pg.locator(".sw-lcard").first.click(button="right"); await pg.wait_for_timeout(300); await pg.locator(".sw-lpress .sw-ldx").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lmodal .sw-lok").click(); await pg.wait_for_timeout(700)
        t = await pg.locator(".sw-ltoast").text_content() if await pg.locator(".sw-ltoast").count() else ""; check("右鍵 → 刪除：清單少一張，寫「刪了 1 段」", await cards() == 2 and await nlib() == 2 and "刪了 1 段" in t, (await cards(), t))
        # 選取模式裡長按不作用
        await pg.locator(".sw-lsel").click(); box = await pg.locator(".sw-lcard").first.bounding_box(); await pg.mouse.move(box["x"] + 30, box["y"] + 30); await pg.mouse.down(); await pg.wait_for_timeout(700); await pg.mouse.up(); await pg.wait_for_timeout(200)
        check("選取模式：長按不跳確認框（照舊勾選）", await pg.locator(".sw-lmodal").count() == 0); await pg.locator(".sw-lsel").click()
        # 存過相簿的：沒有那一行提醒
        await pg.evaluate("async()=>{const L=window.__swing.lib,a=await L.list();await L.patch(a[0].id,{saved:Date.now()})}"); await pg.locator(".sw-lback").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.wait_for_timeout(600); await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-nall").wait_for(timeout=120000); await pg.locator(".sw-nall").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=8000); await pg.wait_for_timeout(300)
        if await pg.locator(".sw-lmodal").count(): await pg.locator(".sw-lmodal .sw-lno").click()
        await pg.locator(".sw-lcard.saved").first.click(button="right"); await pg.wait_for_timeout(300); tp = await pg.locator(".sw-lmodal").inner_text(); await pg.locator(".sw-lpress .sw-ldx").click(); await pg.wait_for_timeout(300); tx = await pg.locator(".sw-lmodal").inner_text(); check("已經存到相簿的：不寫「刪了就沒有了」", "刪除這段影片？" in tx and "刪了就沒有了" not in tx, tx); await pg.locator(".sw-lmodal .sw-lno").click()
        # 回看的「刪除這段影片」（使用者 2026-12-18）：在「存檔」選單最下面；刪完換到下一段（比較晚的，沒有就比較早的）
        ids = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.id)")
        await pg.locator(".sw-lcard").last.click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(800)
        acts = await pg.evaluate("()=>[...document.querySelectorAll('.sw-acts button')].filter(b=>b.style.display!=='none').map(b=>({t:b.textContent,ok:b.scrollWidth<=b.clientWidth+1&&b.scrollHeight<=b.clientHeight+1,r:b.getBoundingClientRect().right<=innerWidth}))")
        check("回看的開關每一顆的字都沒有被截斷、沒有超出畫面", all(a["ok"] and a["r"] for a in acts), acts); await pg.screenshot(path=O + "review.png")
        nv = await pg.evaluate("()=>[...document.querySelectorAll('.sw-rnav button,.sw-shotbar button')].map(b=>b.textContent)")
        check("清單那一排、影片上緣都沒有刪整段（整段在「存檔」選單裡）", not any("這段" in t for t in nv), nv)
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "savemenu.png")
        await pg.locator(".sw-lpress .sw-ldx").click(); await pg.wait_for_timeout(300); tx = await pg.locator(".sw-lmodal").inner_text() if await pg.locator(".sw-lmodal").count() else ""
        check("回看 → 存檔 → 刪除這段影片：先問「刪除這段影片？」，還沒存的多一行提醒", "刪除這段影片？" in tx and "刪了就沒有了" in tx, tx); await pg.screenshot(path=O + "review_ask.png")
        await pg.locator(".sw-lmodal .sw-lno").click(); await pg.wait_for_timeout(200); check("按「取消」：沒刪、還在同一段", await nlib() == 2 and await pg.evaluate("id=>window.__swing.libCur===id", ids[-1]))
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lpress .sw-ldx").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lmodal .sw-lok").click()
        for i in range(60):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("id=>window.__swing.libCur===id&&!!document.querySelector('.sw-acts')", ids[0]): break
        await pg.wait_for_timeout(300); t = await pg.locator(".sw-ltoast").text_content() if await pg.locator(".sw-ltoast").count() else ""
        st = await pg.evaluate("()=>({cur:window.__swing.libCur,back:(document.querySelector('.sw-nback')||{}).ariaLabel,nx:!!document.querySelector('.sw-step.next:not([hidden])'),pv:!!document.querySelector('.sw-step.prev:not([hidden])')})")
        check("刪了 → 換到下一段（比較晚的那一段），寫「刪了 1 段」，返回照舊回暫存區", await nlib() == 1 and st["cur"] == ids[0] and "刪了 1 段" in t and st["back"] == "回暫存區" and not st["nx"] and not st["pv"], (st, t)); await pg.screenshot(path=O + "review_next.png")
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); tx2 = await pg.locator(".sw-lpress").inner_text(); await pg.locator(".sw-lpress .sw-ldx").click(); await pg.wait_for_timeout(300)
        nosv = "刪了就沒有了" not in await pg.locator(".sw-lmodal").inner_text(); await pg.locator(".sw-lmodal .sw-lok").click(); await pg.locator(".sw-lib").wait_for(timeout=8000); await pg.wait_for_timeout(400)
        t = await pg.locator(".sw-ltoast").text_content() if await pg.locator(".sw-ltoast").count() else ""; await pg.screenshot(path=O + "after.png")
        check("最後一段（已存）：不寫「刪了就沒有了」；刪了 → 沒有別段，回到暫存區（清單進來的），寫「刪了 1 段」", nosv and await nlib() == 0 and await cards() == 0 and "刪了 1 段" in t and await pg.locator(".sw-lmodal").count() == 0, (tx2, t))
        live = await pg.evaluate("()=>!!(window.__swing.camKeep&&window.__swing.camKeep.stream.getVideoTracks().some(t=>t.readyState==='live'))"); await pg.locator(".sw-lback").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000)
        check("相機留著：返回相機不用再要權限", live and await pg.evaluate("()=>navigator.mediaDevices.__n") == g0, (live, g0))
        # 相機縮圖直接打開、只有這一段：刪了回相機
        await rec(4, 5); await pg.wait_for_timeout(1500); await pg.locator(".sw-lthumb").click(); await pg.locator(".sw-acts").wait_for(timeout=120000); await pg.wait_for_timeout(600)
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lpress .sw-ldx").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lmodal .sw-lok").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=15000); await pg.wait_for_timeout(300)
        t = await pg.locator(".sw-ltoast").text_content() if await pg.locator(".sw-ltoast").count() else ""; await pg.screenshot(path=O + "cam_after.png")
        check("相機縮圖進來的回看刪掉唯一一段：回到相機、寫「刪了 1 段」、沒有重新要權限", await nlib() == 0 and "刪了 1 段" in t and await pg.evaluate("()=>navigator.mediaDevices.__n") == g0, (t, await nlib()))
        await pg.wait_for_timeout(1500); check("沒有程式錯誤", not errs, errs); print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await b.close()
asyncio.run(main())
