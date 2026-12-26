"""使用說明（howto.html，2026-12-26 改版）：一支影片 → 一場球分五步（原地展開）→ 常見問題 → 其他影片；右下「‹ 返回」回設定。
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
            ok(pg.evaluate("()=>document.documentElement.scrollWidth<=innerWidth"), name + " 沒有左右捲")
            hd = pg.evaluate("()=>[...document.querySelectorAll('.ht-h')].map(e=>e.textContent)"); ok(hd == ["一場球，這樣用", "常見問題", "其他影片"], name + " 三段 " + str(hd))
            tg = pg.evaluate("()=>[...document.querySelectorAll('.steps .ht-row small')].map(e=>e.textContent)"); ok(tg == ["第一次", "出發前", "上場", "錄揮桿", "打完後"], name + " 五步 " + str(tg))
            ok(pg.evaluate("()=>[...document.querySelectorAll('.ht button:not(.ht-hero)')].every(b=>b.getBoundingClientRect().height>=44&&b.scrollWidth<=b.clientWidth+1)"), name + " 每一列 44 px 以上、字放得下")
            ok(pg.evaluate("()=>[...document.querySelectorAll('.ht svg')].every(b=>b.getBoundingClientRect().width<=30)"), name + " 圖示沒有撐大")
            if out: pg.screenshot(path=f"{out}/{name}_0.png", full_page=True)
            bad = []
            for i in range(5):
                pg.locator(".steps .ht-row").nth(i).click(); pg.wait_for_timeout(350)
                r = pg.evaluate("""async()=>{const o=[...document.querySelectorAll('.ht-more')].filter(e=>!e.hidden),m=o[0],im=m&&m.querySelector('img');if(im)try{await im.decode()}catch(e){}const hb=document.getElementById('ptabs').getBoundingClientRect().bottom,row=m.previousElementSibling.getBoundingClientRect();return {n:o.length,img:im&&im.naturalWidth>0,src:im&&im.src.split('/').pop(),li:m.querySelectorAll('li').length,vis:row.top>=hb-1,fit:[...m.querySelectorAll('li,p')].every(e=>e.scrollWidth<=e.clientWidth+1)}}""")
                if not (r["n"] == 1 and r["img"] and r["li"] == 3 and r["vis"] and r["fit"] and (th == "light" or r["src"].endswith("_d.jpg") or r["src"] == "setup.svg")): bad.append((i, r))
                if out: pg.screenshot(path=f"{out}/{name}_{i+1}.png")
            ok(not bad, name + " 五步都原地展開：一次一列、截圖載得到（深色有自己的）、三個步驟、那一列看得到 " + str(bad[:1]))
            pg.locator(".steps .ht-row").nth(4).click(); pg.wait_for_timeout(200); ok(pg.evaluate("()=>[...document.querySelectorAll('.ht-more')].every(e=>e.hidden)"), name + " 再點一次收起")
            n = pg.locator(".faq .ht-row").count()
            for i in range(n): pg.locator(".faq .ht-row").nth(i).click(); pg.wait_for_timeout(60); ok(pg.locator(".faq .ht-more:visible").count() == 1, name + " 問題 %d" % (i + 1)) if i in (0, n - 1) else None
            bb = pg.locator(".bksq").bounding_box(); ok(bb and bb["height"] >= 80 and bb["y"] + bb["height"] <= h, name + " 返回鍵在右下角")
            pg.evaluate("()=>scrollTo(0,1e6)"); pg.wait_for_timeout(200); lv = pg.locator(".vids .ht-row").last.bounding_box(); ok(lv["y"] + lv["height"] <= bb["y"], name + " 捲到底，返回鍵不蓋到最後一支影片")
            ss = []
            for i, q in enumerate([".ht-hero", ".vids .ht-row >> nth=0", ".vids .ht-row >> nth=1", ".vids .ht-row >> nth=2"]):
                pg.locator(q).click(); pg.wait_for_timeout(400); vb = pg.locator(".ht-play video").bounding_box(); ss.append(pg.evaluate("()=>document.querySelector('.ht-play video').src.split('/').pop()") if vb["width"] == w and vb["height"] <= h - 60 else str(vb)); pg.click(".ht-pbar button"); pg.wait_for_timeout(150)
            ok(ss == ["guide_1.mp4", "guide_2.mp4", "promo_1.mp4", "promo_2.mp4"] and pg.locator(".ht-play").count() == 0, name + " 點哪一支就滿版播哪一支 " + str(ss))
            pg.goto("about:blank"); pg.goto(base + "howto.html#swing"); pg.wait_for_timeout(700); ok(pg.locator(".steps .ht-it").nth(3).get_attribute("class").endswith("on"), name + " #swing 直接展開那一步")
            pg.click(".bksq"); pg.wait_for_timeout(800)
            ok(pg.url.endswith("about.html"), name + " 返回到設定頁")
            ok(not errs, name + " 沒有網頁錯誤 " + str(errs[:2])); ctx.close()
        b.close()
finally:
    srv.terminate()
sys.exit(ok.bad)
