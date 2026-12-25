# 手機一律直的（使用者 2026-12-25）：轉橫蓋住整頁、下面不重畫，轉回來和原本一樣；直的時候鍵盤打開（寬比高大）、平板、電腦都不蓋
# 用法：CAD_BASE=http://127.0.0.1:埠 python3 tests/portrait.py [截圖資料夾]　約 1 分鐘
import asyncio, os, sys, io
from playwright.async_api import async_playwright
from PIL import Image, ImageChops
B = os.environ.get("CAD_BASE", "http://127.0.0.1:8765") + "/reports/"; O = sys.argv[1] if len(sys.argv) > 1 else None; ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
COV = "()=>{const s=getComputedStyle(document.body,'::after');return s.content.includes('請轉回直的')&&s.position==='fixed'&&parseFloat(s.width)>=innerWidth-1&&parseFloat(s.height)>=innerHeight-1}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]); errs = []
        man = await (await b.new_context()).request.get(B + "manifest.webmanifest"); check("manifest 只准直的", (await man.json()).get("orientation") == "portrait")
        for sch in ("light", "dark"):
            ctx = await b.new_context(viewport={"width": 393, "height": 760}, device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme=sch, reduced_motion="reduce")
            for f in ("index", "data", "courses", "caddie", "caddie#course=南寶", "swing", "about", "bag", "howto"):
                pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append(f + " " + str(e))); await pg.goto(B + f.replace("caddie#", "caddie.html#") + ("" if "#" in f else ".html")); await pg.wait_for_timeout(2500)
                await pg.evaluate("()=>{const m=document.querySelector('main')||document.body;(m.querySelector('section')||m).__keep=1}")
                a = Image.open(io.BytesIO(await pg.screenshot())).convert("RGB"); c0 = await pg.evaluate(COV)
                await pg.set_viewport_size({"width": 852, "height": 340}); await pg.wait_for_timeout(700); c1 = await pg.evaluate(COV)
                if O and sch == "light" and f in ("caddie#course=南寶",): await pg.screenshot(path=O + "land.png")
                await pg.set_viewport_size({"width": 393, "height": 760}); await pg.wait_for_timeout(900); c2 = await pg.evaluate(COV)
                keep = await pg.evaluate("()=>{const m=document.querySelector('main')||document.body;return !!(m.querySelector('section')||m).__keep}")
                z = Image.open(io.BytesIO(await pg.screenshot())).convert("RGB"); d = ImageChops.difference(a, z).convert("L").point(lambda v: 255 if v > 24 else 0); n = sum(1 for v in d.getdata() if v) / (a.width * a.height)
                check(f"{sch} {f}：轉橫蓋住、轉回來一樣", not c0 and c1 and not c2 and keep and n < 0.002, (c0, c1, c2, keep, round(n, 4), d.getbbox()))
                if n >= 0.002 and O: a.save(O + "a.png"); z.save(O + "z.png")
                await pg.set_viewport_size({"width": 393, "height": 330}); await pg.wait_for_timeout(200)
                if await pg.evaluate(COV): check(f"{f}：鍵盤打開不蓋", False)
                await pg.close()
            await ctx.close()
        for n, w, h, t in (("平板橫的", 1180, 820, True), ("電腦矮視窗", 900, 420, False)):
            ctx = await b.new_context(viewport={"width": w, "height": h}, has_touch=t, is_mobile=t); pg = await ctx.new_page(); await pg.goto(B + "caddie.html"); await pg.wait_for_timeout(800); check(n + "不蓋", not await pg.evaluate(COV)); await ctx.close()
        check("沒有錯誤", not errs, errs[:3]); await b.close()
    print("ALL OK" if all(ok) else "FAILED"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
