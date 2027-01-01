"""左右滑換頁籤，像 iPhone 桌面（src/web/tabswipe.js，使用者 2027-01-01）：看得到四顆頁籤才滑得動；拖到一半兩頁各看到一半；拉出來的樣子和真的那一頁一樣；用真的觸控（CDP）滑。
用法：[TAB_URL=http://127.0.0.1:埠/reports/] python3 tests/tabswipe.py [light|dark] [寬度]　截圖在 /tmp/golf_tests/swipe_*"""
import asyncio, io, json, os, sys
from PIL import Image, ImageChops
from playwright.async_api import async_playwright
B = os.environ.get("TAB_URL", "http://localhost:8765/reports/"); TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; ok = []; os.makedirs("/tmp/golf_tests", exist_ok=True)
RD = {f"2026-12-{d:02d}": {"day": f"2026-12-{d:02d}", "holes": {f"楊梅|0|{h}": {"on": 2 + (h + d) % 3, "putts": 1 + (h * d) % 3, "st": 1764550000000 + d * 86400000 + h * 600000, "s": [{"c": "7i", "t": 1764550000000 + d * 86400000 + h * 600000, "p": [0, 0]}]} for h in range(1, 19)}} for d in range(1, 15)}
def ck(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        async def new(data=False):
            ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme=TH, geolocation={"latitude": 24.9, "longitude": 121.2}, permissions=["geolocation"])
            if data: await ctx.add_init_script("try{if(!localStorage.getItem('mi-caddie-days'))localStorage.setItem('mi-caddie-days',%s)}catch(e){}" % json.dumps(json.dumps(RD)))
            pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); return ctx, pg, await ctx.new_cdp_session(pg)
        async def swipe(cdp, x0, y0, x1, y1, ms=180, n=10, up=True, back=None):
            ev = lambda t, pts: cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y} for x, y in pts]})
            await ev("touchStart", [(x0, y0)])
            for i in range(1, n + 1): await ev("touchMove", [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)]); await asyncio.sleep(ms / n / 1000)
            if back is not None:
                for i in range(1, n + 1): await ev("touchMove", [(x1 + (back - x1) * i / n, y1)]); await asyncio.sleep(0.01)
            if up: await ev("touchEnd", [])
            return ev
        vis = lambda pg: pg.evaluate("()=>document.getElementById('ptabs').offsetHeight>0&&!ASK.on()")
        async def swipe_to(cdp, x0, x1, y=400):
            for i in range(1, 9): await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * i / 8, "y": y}]}); await asyncio.sleep(0.016)
        at = lambda pg: pg.evaluate("()=>location.pathname.split('/').pop()")
        async def go(pg, u, ms=1500): await pg.goto("about:blank"); await pg.goto(B + u); await pg.wait_for_timeout(ms)
        async def settle(pg): await pg.wait_for_timeout(900); await pg.wait_for_load_state(); return await at(pg)
        L, R = W * 0.2, W * 0.8
        for data in (False, True):
            tag = "有成績" if data else "空的"; ctx, pg, cdp = await new(data); await go(pg, "index.html"); res = []; n = await pg.evaluate("()=>document.querySelectorAll('.rcard').length"); ck(f"{tag}：成績頁的場次數", n > 5 if data else n == 0, n)
            for a, z in ((R, L),) * 4 + ((L, R),) * 4: await swipe(cdp, a, 330, z, 336); res.append(await settle(pg)); await pg.wait_for_timeout(900)
            ck(f"{tag}：往左滑 成績→桿弟→影片→設定（到頭不動），往右滑一路回來", res == ["caddie.html", "swing.html", "about.html", "about.html", "swing.html", "caddie.html", "index.html", "index.html"], res)
            await ctx.close()
        ctx, pg, cdp = await new(True); await go(pg, "index.html"); ck("頁籤看得到、沒有對話框（下面的「不換頁」才有意義）", await vis(pg))
        for n, a in (("太短", (R, 400, R - 50, 400)), ("斜的", (R, 300, L, 480)), ("上下捲", (200, 600, 190, 250)), ("從最左邊開始（iPhone 的上一頁）", (8, 400, R, 400)), ("從最右邊開始", (W - 8, 400, L, 400))):
            await swipe(cdp, *a); r = await settle(pg); ck(f"不換頁：{n}", r == "index.html" and not await pg.evaluate("()=>!!document.querySelector('#ptabs .go')"), r)
        POS = "()=>{const w=document.querySelector('.cad-athome .cad-home')||document.querySelector('.wrap'),x=e=>Math.round(new DOMMatrix(getComputedStyle(e).transform).m41);return {w:x(w),p:[...TABSNAP.panels].map(([d,o])=>[d,o.f,o.s,x(o.el),getComputedStyle(o.el).visibility]),iw:innerWidth,lit:[...document.querySelectorAll('#ptabs .go')].map(a=>a.textContent)}}"
        zero = lambda q: q["w"] == 0 and not q["lit"] and all(x[4] == "hidden" for x in q["p"])
        await pg.evaluate("()=>scrollTo(0,0)"); await swipe(cdp, R, 400, R - 90, 400, ms=900); r = await settle(pg); q = await pg.evaluate(POS); ck("不換頁：慢慢拖不到一半，彈回原位", r == "index.html" and zero(q), (r, q))
        await swipe(cdp, R, 400, L, 400, ms=300, back=R - 20); r = await settle(pg); q = await pg.evaluate(POS); ck("不換頁：滑過去又滑回來", r == "index.html" and zero(q), (r, q))
        ev = await swipe(cdp, R, 400, R - W * 0.4, 404, up=False); await pg.wait_for_timeout(100); q = await pg.evaluate(POS); a = next(x for x in q["p"] if x[0] == 1)
        ck("拖到一半：這一頁跟著手指、桿弟從右邊拉出來、兩頁接在一起；還沒打開過的先放圖示", -W * 0.4 <= q["w"] <= -W * 0.3 and a[1:3] == ["caddie.html", False] and a[3] - q["w"] == W and a[4] == "visible" and q["iw"] == W and not q["lit"], q)
        await ev("touchMove", [(L, 404), (L + 60, 480)]); await ev("touchEnd", []); r = await settle(pg); q = await pg.evaluate(POS); ck("不換頁：多一指，彈回原位", r == "index.html" and zero(q), (r, q))
        real = {}; h = (800 - 80) * 2; im = lambda b: Image.open(io.BytesIO(b)).convert("RGB")
        for u in ("index", "data", "caddie", "swing", "about"): await go(pg, u + ".html", 2600); real[u] = im(await pg.screenshot())
        for a, z, d in (("data", "caddie", 1), ("caddie", "data", -1), ("caddie", "swing", 1), ("swing", "caddie", -1), ("swing", "about", 1), ("about", "swing", -1)):
            if a != "data" and "data" in (a, z): await go(pg, "data.html", 300)
            await go(pg, a + ".html", 1800); x0 = W * 0.88 if d > 0 else W * 0.12; await swipe(cdp, x0, 400, x0 - d * W * 0.45, 400, up=False); await pg.wait_for_timeout(120)
            if a == "caddie" and d > 0: await pg.screenshot(path=f"/tmp/golf_tests/swipe_half_{TH}{W}.png")
            await swipe_to(cdp, x0 - d * W * 0.45, x0 - d * (W + 60)); await pg.wait_for_timeout(150); m = im(await pg.screenshot()); lt = (await pg.evaluate(POS))["lit"]
            n = sum(1 for v in ImageChops.difference(m.crop((0, 0, m.width, h)), real[z].crop((0, 0, m.width, h))).convert("L").getdata() if v > 24); ck(f"{a}→{z}：拉出來的樣子和真的那一頁一樣、過一半頁籤就亮", n < 200 and len(lt) == 1, (n, lt)); await cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []})
        await go(pg, "about.html", 1800); await swipe(cdp, R, 400, L, 400, up=False); q = await pg.evaluate(POS); ck("到頭了只拉得動一點", -W * 0.25 < q["w"] < -W * 0.08 and not q["lit"], q); await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); await pg.wait_for_timeout(600); q = await pg.evaluate(POS); ck("放開彈回原位", zero(q), q)
        await go(pg, "swing.html", 1800); n1 = await pg.evaluate("()=>document.querySelectorAll('.tabpan').length"); await pg.evaluate("()=>MITABS.off(true)"); await pg.wait_for_timeout(200); n2 = await pg.evaluate("()=>document.querySelectorAll('.tabpan').length"); await pg.evaluate("()=>MITABS.off(false)"); await pg.wait_for_timeout(900); n3 = await pg.evaluate("()=>document.querySelectorAll('.tabpan').length"); ck("進到裡面，隔壁的樣子整個拿掉；回來再放", (n1, n2, n3) == (2, 0, 2), (n1, n2, n3))
        await go(pg, "index.html")
        await pg.evaluate("()=>{ASK('測試',{ok:'好'})}"); await swipe(cdp, R, 120, L, 120); ck("不換頁：有對話框", await settle(pg) == "index.html")
        for u in ("bag.html", "howto.html", "about.html#backup", "about.html#author"):
            await go(pg, u); h = await pg.evaluate("()=>document.getElementById('ptabs').offsetHeight"); await swipe(cdp, R, 330, L, 330); r1 = await settle(pg); await swipe(cdp, L, 330, R, 330); r2 = await settle(pg); ck(f"不換頁：{u}（頁籤收起來）", h == 0 and r1 == r2 == u.split("#")[0], (h, r1, r2))
        await go(pg, "courses.html"); await swipe(cdp, R, 300, L, 300); ck("成績的「球場」往左滑到桿弟", await settle(pg) == "caddie.html"); await swipe(cdp, L, 330, R, 330); r = await settle(pg); ck("滑回來還是「球場」（和按頁籤一樣）", r == "courses.html", r)
        await go(pg, "index.html"); w = await pg.evaluate("()=>{const d=document.createElement('div');d.id='tw';d.style.cssText='position:absolute;top:200px;left:30px;right:30px;height:120px;overflow-x:auto;z-index:50;background:#ccc';d.innerHTML='<div style=\"width:1500px;height:100px\"></div>';document.body.append(d);return 1}"); await swipe(cdp, R, 250, L, 250); r = await settle(pg); ck("不換頁：手指下面是能左右滑的表，滑的是那個表", r == "index.html" and await pg.evaluate("()=>document.getElementById('tw').scrollLeft") > 50, r)
        await go(pg, "swing.html"); await pg.evaluate("()=>{document.body.dataset.stay=1}"); await swipe(cdp, R, 330, L, 330); r = await settle(pg); ck("不換頁：正在從相簿加入影片", r == "swing.html", r)
        for u, t in (("caddie.html", "swing.html"), ("data.html", "caddie.html")):
            await go(pg, u); y = await pg.evaluate("()=>Math.max(0,document.body.scrollHeight-innerHeight)"); await pg.evaluate("y=>scrollTo(0,y/2)", y); await pg.wait_for_timeout(200); v = await vis(pg); await swipe(cdp, R, 300, L, 300); r = await settle(pg); ck(f"{u} 捲到一半也能滑", v and r == t, (v, r))
        ck("沒有程式錯誤", not errs, errs[:3]); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
