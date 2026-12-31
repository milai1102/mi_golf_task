"""回看的滾輪（使用者 2026-12-28）：慢慢滑＝一格一格、滑得快＝快轉；點「全段」停在開頭、不自己播；球速照設定寫。
SWING_PORT=埠 python3 tests/swing_wheel.py [影片，預設用網站的範例影片]"""
import asyncio, os, sys, time
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = next((a for a in sys.argv[1:] if a.endswith(".mp4")), os.path.join(R, "tests/fixtures/swing_two.mp4")); fails = []; O = "/tmp/golf_tests/"; os.makedirs(O, exist_ok=True)
def check(n, ok, x=""): print("  OK " if ok else "  XX ", n, x if not ok else "", flush=True); ok or fails.append(n)
CT = "()=>{const v=document.querySelector('.sw-stage video');return [v.currentTime,v.duration,v.paused]}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); pg = await (await b.new_context(viewport={"width": 393, "height": 793}, device_scale_factor=2)).new_page(); er = []; pg.on("pageerror", lambda e: er.append(str(e)[:300]))
        await pg.goto("http://127.0.0.1:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-spd','mph');localStorage.setItem('__swing_cfg',JSON.stringify({spd:true}))}"); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.set_input_files(".sw-wrap input[type=file]", F); await pg.locator(".sw-cf .sw-save").wait_for(timeout=60000); await pg.locator(".sw-cf .sw-save").click(); await pg.locator(".sw-lwhole").wait_for(timeout=240000); await pg.wait_for_timeout(1500)
        async def at(t): await pg.evaluate("t=>{const v=document.querySelector('.sw-stage video');v.pause();v.currentTime=t}", t); await pg.wait_for_timeout(700)
        async def swipe(dx, ms, hold=0):
            j = await pg.locator(".sw-stage .sw-jog").bounding_box(); y = j["y"] + j["height"] / 2; x = j["x"] + j["width"] / 2 - dx / 2; t0 = (await pg.evaluate(CT))[0]; await pg.mouse.move(x, y); await pg.mouse.down(); s = time.time(); n = max(4, ms // 16)
            for i in range(1, n + 1):
                await pg.mouse.move(x + dx * i / n, y); w = s + ms * i / n / 1000 - time.time()
                if w > 0: await asyncio.sleep(w)
            if hold: await pg.wait_for_timeout(hold)
            await pg.mouse.up(); await pg.wait_for_timeout(2600); return (await pg.evaluate(CT))[0] - t0
        await pg.locator(".sw-lwhole").click(); await pg.wait_for_timeout(1500); c = await pg.evaluate(CT); D = c[1]
        check("點「全段」：停在開頭、不自己播", c[2] and c[0] < 0.2, c)
        await at(D * 0.5); s = await swipe(-120, 1500, 200); check("全段：慢慢滑 120 px＝20 格上下（%.2f 秒），不加速" % s, 0.55 < s < 0.8, s)
        await at(0.3); f = await swipe(-260, 130); check("全段：用力滑一下，走掉整段的 %.0f%%（%.1f／%.1f 秒）" % (f / D * 100, f, D), f > 0.2 * D and f > 4, f); await pg.screenshot(path=O + "wheel_fast.png")
        await at(D - 0.5); r = await swipe(260, 130); check("全段：往回用力滑一樣快（%.1f 秒）" % r, r < -4 and abs(r) > 0.2 * D, r)
        await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');v.pause()}"); await pg.locator(".sw-list button").first.click(); await pg.wait_for_timeout(1500); sg = await pg.evaluate("()=>{const s=window.__swing.items[0].s;return [s.t0,s.t1,s.keys.hit]}")
        await at(sg[2]); s = await swipe(-60, 900, 200); check("一桿：慢慢滑 60 px＝10 格上下（%.2f 秒）" % s, 0.25 < s < 0.45, s)
        await at(sg[0] + .1); f = await swipe(-240, 130); e = (await pg.evaluate(CT))[0]; check("一桿：用力滑一下走掉大半（%.1f／%.1f 秒），不超出這一桿" % (f, sg[1] - sg[0]), f > 0.45 * (sg[1] - sg[0]) and e <= sg[1] + 0.05, (f, e, sg))
        u = await pg.locator(".sw-ibar .c3 i").first.text_content(); check("球速的單位照設定：mph", u == "mph", u); check("沒有程式錯誤", not er, er); await b.close()
    print("全部通過" if not fails else "失敗 %d 項：%s" % (len(fails), fails)); raise SystemExit(bool(fails))
asyncio.run(main())
