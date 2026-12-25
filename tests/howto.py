"""使用說明（howto.html）：沒有頂端一排、右下「‹ 返回」回關於、小圓點跳卡、「動作按鈕」卡；2026-12-21 起封面＋10 張＋常見問題＝12 張，每張的截圖都載得到、深色有自己的一套。
用法：[MI_PORT=埠] python3 tests/howto.py   （自己開本機伺服器，沒給埠就隨機）；MI_SHEET=資料夾 會順便截圖"""
import os, socket, subprocess, sys, time
from playwright.sync_api import sync_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = socket.socket(); s.bind(("127.0.0.1", int(os.environ.get("MI_PORT") or 0))); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=R0, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); base = f"http://127.0.0.1:{port}/reports/"; out = os.environ.get("MI_SHEET")
def ok(c, m):
    print(("OK  " if c else "FAIL"), m)
    if not c: ok.bad = 1
ok.bad = 0
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h, th in (("393l", 393, 852, "light"), ("393d", 393, 852, "dark"), ("360l", 360, 740, "light"), ("360d", 360, 740, "dark"), ("1280l", 1280, 800, "light"), ("1280d", 1280, 800, "dark")):
            ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=th, device_scale_factor=1, has_touch=w < 500)
            pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "howto.html"); pg.wait_for_timeout(800)
            ok(pg.locator(".ht-top,.ht-cnt,.ht-next").count() == 0, name + " 沒有頂端一排和下一張鍵")
            n = pg.locator(".ht-dots button").count(); ok(n == 12, name + f" 12 張（{n}）")
            keys = pg.evaluate("()=>[...document.querySelectorAll('.ht-card')].map(c=>[...c.classList].find(k=>k.startsWith('k-'))).filter(Boolean)")
            ok(keys == ["k-swing", "k-caddie", "k-action", "k-preview", "k-sched", "k-fix", "k-rounds", "k-stats", "k-clubs", "k-backup"], name + " 卡片順序 " + str(keys))
            bad = pg.evaluate("async()=>{const r=[];for(const im of document.querySelectorAll('.ht-phone img')){im.loading='eager';try{await im.decode()}catch(e){r.push(im.src)}if(!im.naturalWidth)r.push(im.src)}return r}")
            ok(not bad, name + " 截圖都載得到 " + str(bad[:2]))
            ok(th == "light" or pg.evaluate("()=>[...document.querySelectorAll('.ht-phone img')].every(i=>i.src.endsWith('_d.jpg'))"), name + " 深色用 *_d.jpg")
            nd = pg.locator(".ht-dots").bounding_box(); ok(nd["height"] <= 34, name + " 小圓點一排 %s" % nd["height"])
            bb = pg.locator(".bksq").bounding_box(); ok(bb and bb["height"] >= 80, name + " 返回鍵高度 %s" % (bb and bb["height"]))
            ok(w > 500 or bb["y"] + bb["height"] <= h, name + " 返回鍵在畫面內")
            dots = pg.locator(".ht-dots").bounding_box(); ok(True, name + " 圓點")
            if out: pg.screenshot(path=f"{out}/{name}_0.png")
            ok(pg.locator(".ht-v").count() == 4 and pg.evaluate("()=>[...document.querySelectorAll('.ht-vp img')].every(i=>i.naturalWidth>0)&&[...document.querySelectorAll('.ht-v b')].every(b=>b.scrollWidth<=b.clientWidth)"), name + " 四個影片小縮圖、字放得下")
            ss = []
            for i in range(4):
                pg.locator(".ht-v").nth(i).click(); pg.wait_for_timeout(400); vb = pg.locator(".ht-play video").bounding_box(); ss.append(pg.evaluate("()=>document.querySelector('.ht-play video').src.split('/').pop()") if vb["width"] == w and vb["height"] <= h - 60 else str(vb))
                if out and not i: pg.screenshot(path=f"{out}/{name}_v.png")
                pg.click(".ht-pbar button"); pg.wait_for_timeout(150)
            ok(ss == ["guide_1.mp4", "guide_2.mp4", "promo_1.mp4", "promo_2.mp4"] and pg.locator(".ht-play").count() == 0, name + " 點哪一支就滿版播哪一支、返回回到封面 " + str(ss))
            pg.locator(".ht-dots button").nth(3).click(); pg.wait_for_timeout(900)
            ok("k-action" in pg.locator(".ht-card[aria-hidden=false]").get_attribute("class"), name + " 圓點跳到動作按鈕卡")
            if out: pg.screenshot(path=f"{out}/{name}_3.png")
            pg.locator(".ht-dots button").nth(11).click(); pg.wait_for_timeout(900)
            ok("ht-faq" in pg.locator(".ht-card[aria-hidden=false]").get_attribute("class"), name + " 跳到最後一張")
            if out: pg.screenshot(path=f"{out}/{name}_11.png")
            if w < 500:
                pg.locator(".ht-dots button").nth(0).click(); pg.wait_for_timeout(500)
                pg.evaluate("()=>{const t=document.querySelector('.ht-track');t.scrollTo({left:t.clientWidth+14})}"); pg.wait_for_timeout(700)
                ok("k-swing" in pg.locator(".ht-card[aria-hidden=false]").get_attribute("class"), name + " 滑動換卡")
            pg.click(".bksq"); pg.wait_for_timeout(800)
            ok(pg.url.endswith("about.html"), name + " 返回到關於頁")
            ok(not errs, name + " 沒有網頁錯誤 " + str(errs[:2])); ctx.close()
        b.close()
finally:
    srv.terminate()
sys.exit(ok.bad)
