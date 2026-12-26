"""「設定」頁（about.html，使用者 2026-12-26 改版方案一）：順序和右邊的字在 tests/mybag.py、備份頁在 tests/backup.py、除錯紀錄在 tests/swing_dbglog.py；這裡驗其他的——
① 外觀：點了原地展開，一般／桿弟各自選；選了馬上換色、重新載入還在；桿弟沒設過＝淺色，自動存 "auto"，桿弟頁照它開
② 姿勢（試用）開關、除錯模式平常收著 ③ 關於作者：#author、頁籤收起來、返回、重新整理 ④ 版本：檢查後重新載入；沒有網路不換頁
⑤ 有新版：最上面一條黃色「有新版 vN　更新 ↻」 ⑥ 360／393／820、深淺色：不左右捲、字 16 以上、按得到（44 px）、開著的分段放得下
用法：[SET_URL=http://127.0.0.1:埠/reports/] python3 tests/setpage.py　截圖在 /tmp/golf_tests/setpage/（關於作者那一張不拍，有 email）"""
import os, re, sys
from playwright.sync_api import sync_playwright
B = os.environ.get("SET_URL", "http://127.0.0.1:8765/reports/"); O = "/tmp/golf_tests/setpage/"; os.makedirs(O, exist_ok=True); ok = []
def ck(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
LAY = """()=>{const bad=[],W=document.documentElement.clientWidth;document.querySelectorAll('.chart *').forEach(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(!r.width||c.visibility==='hidden')return;if(r.right>W+1||r.left<-1)bad.push('out '+e.className);if(!e.children.length&&e.textContent.trim()&&e.tagName!=='text'){if(parseFloat(c.fontSize)<16)bad.push('small '+e.className+c.fontSize);if(c.display!=='inline'&&e.scrollWidth>e.clientWidth+1)bad.push('clip '+e.className)}if(/^(BUTTON|A)$/.test(e.tagName)&&!e.closest('.ab-map')){const h=e.classList.contains('ab-sw')?e.closest('.sx-row').offsetHeight:r.height;if(h<44)bad.push('low '+e.className+h)}});if(document.documentElement.scrollWidth>innerWidth)bad.push('scroll');return [...new Set(bad)]}"""
with sync_playwright() as p:
    b = p.chromium.launch(channel=os.environ.get("CH") or None); errs = []
    def new(w, h, th): c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, color_scheme=th, timezone_id="Asia/Taipei"); g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e)[:200])); g.goto(B + "about.html"); g.wait_for_timeout(800); return c, g
    for w, h, th in ((393, 798, "light"), (393, 798, "dark"), (360, 700, "light"), (360, 700, "dark"), (820, 1100, "light")):
        c, g = new(w, h, th); t = f"{th}{w}"; g.screenshot(path=O + t + "_1.png"); bad = g.evaluate(LAY)
        g.click(".sx-theme"); g.click(".ab-dbg .sx-row b"); g.wait_for_timeout(250); bad += g.evaluate(LAY); g.screenshot(path=O + t + "_2.png", full_page=True)
        g.click(".sx-bak"); g.wait_for_timeout(200); bad += g.evaluate(LAY); g.screenshot(path=O + t + "_3.png"); g.click(".bksq"); g.wait_for_timeout(200)
        g.click(".sx-who"); g.wait_for_timeout(300); bad += g.evaluate(LAY); g.evaluate("()=>scrollTo(0,1e6)"); g.wait_for_timeout(150); ov = g.evaluate("()=>{const a=document.querySelector('.ab-box').getBoundingClientRect(),k=document.querySelector('.bksq').getBoundingClientRect();return a.bottom<=k.top}")
        ck(f"⑥ {t}：不左右捲、不截斷、字 16 以上、按得到", not bad, bad); ck(f"⑥ {t}：關於作者捲到底，返回鍵不蓋到內容", ov); c.close()
    c, g = new(393, 798, "light"); TH = "()=>[document.documentElement.dataset.theme||'',getComputedStyle(document.body).backgroundColor,localStorage['mi-theme']||null,localStorage['mi-theme-cad']||null]"; V = "()=>document.querySelector('.sx-theme .sx-v').textContent"
    ON = "()=>[...document.querySelectorAll('.sx-seg button.on')].map(e=>e.textContent)"
    seg = lambda i, x: (g.locator(".sx-seg").nth(i).get_by_text(x, exact=True).click(), g.wait_for_timeout(150))
    ck("① 平常收著、右邊寫「自動」", not g.locator(".sx-seg").first.is_visible() and g.evaluate(V) == "自動"); g.click(".sx-theme"); ck("① 展開：一般＝自動、桿弟＝淺色（沒設過）", g.evaluate(ON) == ["自動", "淺色"], g.evaluate(ON)); l0 = g.evaluate(TH)
    seg(0, "深色"); d1 = g.evaluate(TH); ck("① 一般選深色：馬上換色、存 mi-theme、桿弟不動", d1[0] == "dark" and d1[1] != l0[1] and d1[2] == "dark" and d1[3] is None, d1)
    seg(1, "自動"); ck("① 桿弟選自動：存 auto、一般不動", g.evaluate(TH)[2:] == ["dark", "auto"] and g.evaluate(ON) == ["深色", "自動"], g.evaluate(TH))
    g.reload(); g.wait_for_timeout(700); ck("① 重新載入還在：深色、右邊寫「深色」", g.evaluate(TH)[:1] == ["dark"] and g.evaluate(V) == "深色")
    g.goto(B + "caddie.html"); g.wait_for_timeout(1500); ck("① 桿弟頁：自動＝跟著系統（淺色）、不跟一般的深色", g.evaluate("()=>[document.documentElement.dataset.theme||'',DARK]") == ["", False], g.evaluate("()=>[document.documentElement.dataset.theme||'',DARK]"))
    g.goto(B + "about.html"); g.wait_for_timeout(600); g.click(".sx-theme"); seg(1, "深色"); seg(0, "自動"); ck("① 一般選回自動：拿掉 mi-theme、馬上變回來", g.evaluate(TH) == ["", l0[1], None, "dark"], g.evaluate(TH)); g.goto(B + "caddie.html"); g.wait_for_timeout(1500); ck("① 桿弟頁深色", g.evaluate("()=>DARK") is True)
    g.goto(B + "about.html"); g.wait_for_timeout(600); sw = g.locator(".ab-lab .ab-sw"); a0 = sw.get_attribute("aria-checked"); sw.click(); ck("② 姿勢：預設關、打開存 mi-lab-pose", a0 == "false" and g.evaluate("()=>localStorage['mi-lab-pose']") == "1" and sw.get_attribute("aria-checked") == "true"); g.locator(".ab-lab b").click(); ck("② 點整列也切換、關掉就拿掉那個鍵", g.evaluate("()=>localStorage.getItem('mi-lab-pose')") is None)
    dw = g.locator(".ab-dbg .ab-sw"); cp = g.locator("button.ab-cp"); ck("② 除錯模式預設開、收著", dw.get_attribute("aria-checked") == "true" and not cp.is_visible()); g.click(".ab-dbg b"); v1 = cp.is_visible(); dw.click(); ck("② 點這一列展開；關掉就收起來、存 0、再點這一列不展開", v1 and not cp.is_visible() and g.evaluate("()=>localStorage['mi-swing-debug']") == "0"); g.click(".ab-dbg b"); ck("② 關著：沒有東西可以展開", not cp.is_visible()); dw.click(); ck("② 打開：直接展開看得到「複製除錯紀錄」", cp.is_visible() and "複製除錯紀錄" in cp.text_content())
    g.click(".sx-who"); g.wait_for_timeout(200); ck("③ 關於作者：#author、頁籤收起來、有「返回」", g.url.endswith("#author") and not g.locator("#ptabs").is_visible() and g.locator(".ab-box").count() == 1); g.reload(); g.wait_for_timeout(600); ck("③ 重新整理還在", g.locator(".ab-box").count() == 1); g.go_back(); g.wait_for_timeout(300); ck("③ 瀏覽器上一頁：回到設定", g.locator(".sx-ver").count() == 1 and g.locator("#ptabs").is_visible())
    g.click(".sx-ver"); g.wait_for_timeout(2500); ck("④ 版本：重新載入後寫已經是最新版", "?r=" in g.url and "已經是最新版" in g.locator(".ask-card").text_content().replace("​", ""), g.url); g.click(".ask-ok")
    u = g.url; c.set_offline(True); g.click(".sx-ver"); g.wait_for_timeout(600); ck("④ 沒有網路：不換頁、寫「現在沒有網路」", g.url == u and "沒有網路" in g.locator(".ask-card").text_content().replace("​", "")); g.click(".ask-ok"); g.wait_for_timeout(1600); ck("④ 字換回版號", re.match(r"v\d+$", g.locator(".sx-ver .sx-v").text_content()), g.locator(".sx-ver .sx-v").text_content()); c.set_offline(False); c.close()
    c, g = new(393, 798, "light"); g.route(re.compile(r"about\.html\?r="), lambda r: (lambda x: r.fulfill(response=x, body=re.sub(r'"ver": "\d+"', '"ver": "9999"', x.text(), 1)))(r.fetch())); g.reload(); g.wait_for_timeout(6500); ck("⑤ 有新版：最上面一條「有新版 v9999　更新 ↻」、頁籤亮黃點", g.evaluate("()=>{const e=document.querySelector('.ab-stack').firstElementChild;return e.className==='sx-upd'&&e.textContent}") == "有新版 v9999更新 ↻" and g.locator('#ptabs a.upd').count() == 1)
    if g.locator(".ask-ok").count(): g.evaluate("()=>ASK.close()")
    g.screenshot(path=O + "upd.png"); g.click(".sx-bak"); g.wait_for_timeout(200); g.click(".bksq"); g.wait_for_timeout(300); ck("⑤ 進備份頁再回來還在、只有一條", g.locator(".sx-upd").count() == 1); g.click(".sx-upd"); g.wait_for_timeout(2500); ck("⑤ 點了就更新", "?r=" in g.url, g.url); c.close()
    ck("沒有程式錯誤", not errs, errs); b.close()
print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
