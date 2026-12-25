# 電腦版只有一頁介紹（使用者 2026-12-25，docs/2026-12/2026-12-25_電腦版只留介紹.md）：電腦打開任何一頁都到 pc.html；手機、平板、電腦上的小視窗測試不受影響；QR code 讀得回這個網站的網址；手機開到 pc.html 會回到手機的網站
# 用法：CAD_BASE=http://127.0.0.1:埠 pcpage.py；截圖在 $MI_OUT（預設 /tmp/）pcpage_*.png。無頭瀏覽器會被當成測試、不轉頁，要 localStorage.__pc = "1" 才照真的電腦走（gate.js）
import asyncio, os, sys
from playwright.async_api import async_playwright
R = os.environ.get("CAD_BASE", "http://localhost:8765"); B = R + "/reports/"; O = os.environ.get("MI_OUT", "/tmp/") + "pcpage_"; ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
PAGES = ("index.html", "data.html", "courses.html", "caddie.html", "swing.html", "about.html", "bag.html", "howto.html")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def ctx(flag=True, **k):
            c = await b.new_context(**k); await c.add_init_script("try{localStorage.__pc='1'}catch(e){}" if flag else ""); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:200])); return c, g
        end = lambda g: g.url.split("?")[0].split("#")[0].split("/")[-1]
        c, g = await ctx(viewport={"width": 1280, "height": 800}); asked = []; g.on("dialog", lambda d: asked.append(d.message)); bad = []
        for x in PAGES + ("caddie.html#live=%E6%8F%9A%E6%98%87",):
            await g.goto("about:blank"); await g.goto(B + x); await g.wait_for_timeout(700)
            if end(g) != "pc.html": bad.append((x, g.url))
        check("電腦：每一頁都到介紹頁", not bad, bad)
        await c.close()
        for th in ("light", "dark"):
            for w, h in ((1440, 900), (1280, 800), (1024, 768)):
                c, g = await ctx(viewport={"width": w, "height": h}, color_scheme=th); await g.goto(B + "pc.html"); await g.wait_for_timeout(900)
                s = await g.evaluate("()=>({over:document.documentElement.scrollWidth-innerWidth,img:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),qr:document.getElementById('qr').getBoundingClientRect().bottom,h:innerHeight,a:document.body.innerText,left:/__[A-Z0-9]+__/.test(document.documentElement.outerHTML.replace(/<script[\\s\\S]*?<\\/script>/g,''))})")
                check(f"{th} {w}：不超出、圖都有、QR 不用捲就看得到", s["over"] <= 0 and not s["img"] and s["qr"] <= s["h"] and not s["left"], {k: s[k] for k in s if k != "a"}); await g.screenshot(path=f"{O}{th}{w}.png", full_page=True)
                if th == "light" and w == 1280: await g.locator("#qr svg").screenshot(path=O + "qr.png"); u = await g.get_attribute("#qr", "data-u"); check("email 不放明文", "@" not in s["a"] and "mailto:" in await g.locator("a[data-m]").get_attribute("href") if await g.locator("a[data-m]").count() else True)
                await c.close()
        import cv2; t = cv2.QRCodeDetector().detectAndDecode(cv2.resize(cv2.imread(O + "qr.png"), None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST))[0]; check("QR 讀得回網址", t == u and u == R + "/", (t, u))
        c, g = await ctx(viewport={"width": 1280, "height": 800}); await g.goto(B + "pc.html"); bad = []; dec = cv2.QRCodeDetector()
        import numpy as np
        for n in (5, 14, 15, 26, 27, 42, 43, 62, 63, 84, 85, 106, 107, 122, 123, 152, 153, 180, 181, 213):
            tx = ("https://a.example/" + "x7Kq-" * 60)[:n]; m = np.array(await g.evaluate("t=>QR.matrix(t)", tx), np.uint8); im = np.kron(np.pad(1 - m, 4, constant_values=1) * 255, np.ones((8, 8))).astype(np.uint8)
            if dec.detectAndDecode(im)[0] != tx: bad.append((n, len(m)))
        check("QR 每一種長度（版本 1–10）都讀得回來", not bad, bad); await c.close()
        for nm in ("iPhone 13", "Pixel 5", "iPad Pro 11", "iPad Pro 11 landscape"):
            c, g = await ctx(**p.devices[nm]); await g.goto(B + "caddie.html"); await g.wait_for_timeout(600); a = end(g); await g.goto(B + "pc.html"); await g.wait_for_timeout(900); check(f"{nm}：照樣用、開到介紹頁會回來", a == "caddie.html" and end(g) == "index.html", (a, g.url)); await c.close()
        c, g = await ctx(False, viewport={"width": 1280, "height": 800}); await g.goto(B + "index.html"); await g.wait_for_timeout(500); check("自動測試不被轉走", end(g) == "index.html", g.url); await c.close()
        check("沒有 JS 錯誤", not er, er[:4]); await b.close()
    print(f"{sum(ok)}/{len(ok)}"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
