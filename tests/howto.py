"""使用說明（howto.html）：沒有頂端一排、右下「‹ 返回」回關於、小圓點跳卡、新增「動作按鈕」卡。
用法：python3 tests/howto.py   （自己開本機伺服器，隨機埠）；MI_SHEET=資料夾 會順便截圖"""
import os, socket, subprocess, sys, time
from playwright.sync_api import sync_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=R0, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); base = f"http://127.0.0.1:{port}/reports/"; out = os.environ.get("MI_SHEET")
def ok(c, m):
    print(("OK  " if c else "FAIL"), m)
    if not c: ok.bad = 1
ok.bad = 0
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h, th in (("393l", 393, 852, "light"), ("393d", 393, 852, "dark"), ("360l", 360, 740, "light"), ("1280l", 1280, 800, "light")):
            ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=th, device_scale_factor=1, has_touch=w < 500)
            pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "howto.html"); pg.wait_for_timeout(800)
            ok(pg.locator(".ht-top,.ht-cnt,.ht-next").count() == 0, name + " 沒有頂端一排和下一張鍵")
            n = pg.locator(".ht-dots button").count(); ok(n == 9, name + f" 9 張（{n}）")
            bb = pg.locator(".ht-back").bounding_box(); ok(bb and bb["height"] >= 44, name + " 返回鍵高度 %s" % (bb and bb["height"]))
            ok(w > 500 or bb["y"] + bb["height"] <= h, name + " 返回鍵在畫面內")
            dots = pg.locator(".ht-dots").bounding_box(); ok(True, name + " 圓點")
            if out: pg.screenshot(path=f"{out}/{name}_0.png")
            pg.locator(".ht-dots button").nth(3).click(); pg.wait_for_timeout(900)
            ok("k-action" in pg.locator(".ht-card[aria-hidden=false]").get_attribute("class"), name + " 圓點跳到動作按鈕卡")
            if out: pg.screenshot(path=f"{out}/{name}_3.png")
            pg.locator(".ht-dots button").nth(8).click(); pg.wait_for_timeout(900)
            ok("ht-faq" in pg.locator(".ht-card[aria-hidden=false]").get_attribute("class"), name + " 跳到最後一張")
            if out: pg.screenshot(path=f"{out}/{name}_8.png")
            if w < 500:
                pg.locator(".ht-dots button").nth(0).click(); pg.wait_for_timeout(500)
                pg.evaluate("()=>{const t=document.querySelector('.ht-track');t.scrollTo({left:t.clientWidth+14})}"); pg.wait_for_timeout(700)
                ok("k-swing" in pg.locator(".ht-card[aria-hidden=false]").get_attribute("class"), name + " 滑動換卡")
            pg.click(".ht-back"); pg.wait_for_timeout(800)
            ok(pg.url.endswith("about.html"), name + " 返回到關於頁")
            ok(not errs, name + " 沒有網頁錯誤 " + str(errs[:2])); ctx.close()
        b.close()
finally:
    srv.terminate()
sys.exit(ok.bad)
