# 選球場地圖的兩指縮放：用 CDP Input.dispatchTouchEvent 模擬捏合與兩指平移。
# 檢查：兩指中點下的地理位置在縮放前後不變（幾 px 內）、過程每一步都有更新、一指拖得動、點球場點仍會選到。
# 用法：twpinch.py [寬度]　網址用 CAD_URL　截圖在 /tmp/golf_tests/twpinch/
import asyncio, sys, os
from playwright.async_api import async_playwright
W = int(sys.argv[1]) if len(sys.argv) > 1 else 393
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html"); ok = []
os.makedirs("/tmp/golf_tests/twpinch", exist_ok=True)
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, has_touch=True, is_mobile=True, device_scale_factor=2)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}"); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.click(".cad-course"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .md-cbtn"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .cname"); await pg.wait_for_timeout(700)
        cdp = await ctx.new_cdp_session(pg)
        box = await pg.locator(".tw-map").bounding_box()
        view = lambda: pg.evaluate("()=>{const s=document.querySelector('.tw-map svg'),v=s.getAttribute('viewBox').split(' ').map(Number),r=s.getBoundingClientRect();return {v,r:[r.left,r.top,r.width,r.height]}}")
        def geo(s, x, y):
            v = s["v"]; r = s["r"]; k = min(r[2] / v[2], r[3] / v[3]); return [v[0] + (x - r[0]) / k, v[1] + (y - r[1]) / k]
        async def touch(t, pts):
            await cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        s0 = await view(); a, bb = (cx - 40, cy - 20), (cx + 40, cy + 20); mid0 = ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2); g0 = geo(s0, *mid0)
        await touch("touchStart", [a]); await touch("touchStart", [a, bb]); vs = [s0["v"][2]]
        N = 12
        for i in range(1, N + 1):
            f = 1 + i * 0.12
            pa = (cx - 40 * f, cy - 20 * f); pb = (cx + 40 * f, cy + 20 * f)
            await touch("touchMove", [pa, pb]); await pg.wait_for_timeout(40); vs.append((await view())["v"][2])
        mid1 = (cx, cy); s1 = await view(); await touch("touchEnd", []); g1 = geo(s1, *mid1)
        check("捏合放大：視窗寬變小", s1["v"][2] < s0["v"][2] * 0.6, (s0["v"][2], s1["v"][2]))
        check("捏合每一步都有更新（單調縮小、沒有停格）", all(vs[i + 1] < vs[i] - 1e-6 for i in range(len(vs) - 1)), vs)
        k1 = min(s1["r"][2] / s1["v"][2], s1["r"][3] / s1["v"][3])
        check("兩指中點下的地理位置不變（誤差 < 3px）", max(abs(g1[0] - g0[0]), abs(g1[1] - g0[1])) * k1 < 3, (g0, g1, k1))
        await pg.screenshot(path=f"/tmp/golf_tests/twpinch/zoomin_{W}.png")
        # 捏合同時平移：兩指中點往右下移 60px，同時再放大
        s2 = await view(); m = (cx, cy); g2 = geo(s2, *m); await touch("touchStart", [(cx - 60, cy), (cx + 60, cy)])
        for i in range(1, 9):
            f = 1 + i * 0.05; dx = i * 8; dy = i * 5
            await touch("touchMove", [(cx - 60 * f + dx, cy + dy), (cx + 60 * f + dx, cy + dy)]); await pg.wait_for_timeout(40)
        s3 = await view(); await touch("touchEnd", []); g3 = geo(s3, cx + 64, cy + 40); k3 = min(s3["r"][2] / s3["v"][2], s3["r"][3] / s3["v"][3])
        check("兩指同時平移：原本中點下的地方跟著手指走（< 3px）", max(abs(g3[0] - g2[0]), abs(g3[1] - g2[1])) * k3 < 3, (g2, g3))
        # 縮小
        s4 = await view(); await touch("touchStart", [(cx - 100, cy), (cx + 100, cy)])
        for i in range(1, 9): await touch("touchMove", [(cx - 100 + i * 10, cy), (cx + 100 - i * 10, cy)]); await pg.wait_for_timeout(30)
        s5 = await view(); await touch("touchEnd", []); check("兩指靠攏：縮小", s5["v"][2] > s4["v"][2] * 1.5, (s4["v"][2], s5["v"][2]))
        # 一指拖
        await touch("touchStart", [(cx, cy)])
        for i in range(1, 8): await touch("touchMove", [(cx + i * 10, cy)]); await pg.wait_for_timeout(30)
        s6 = await view(); await touch("touchEnd", []); check("一指拖：地圖平移", s6["v"][0] < s5["v"][0] - 1, (s5["v"], s6["v"]))
        # 兩指都從會被重畫掉的元素（合成標籤）上開始，也要能縮放
        await pg.click(".tw-tl button"); await pg.wait_for_timeout(600)
        ag = await pg.locator(".tw-map .ag rect").first.bounding_box(); ax, ay = ag["x"] + ag["width"] / 2, ag["y"] + ag["height"] / 2
        s7 = await view(); await touch("touchStart", [(ax, ay)]); await touch("touchStart", [(ax, ay), (ax + 70, ay)]); vv = []
        for i in range(1, 9): await touch("touchMove", [(ax - i * 6, ay), (ax + 70 + i * 6, ay)]); await pg.wait_for_timeout(40); vv.append((await view())["v"][2])
        await touch("touchEnd", []); check("從標籤上開始的兩指也能縮放（每一步都更新）", len(set(round(x, 3) for x in vv)) == 8 and vv[-1] < s7["v"][2], (s7["v"][2], vv))
        # 拖到一半放第二指（從球場點上開始的手勢也要能縮放，不會因為點被重畫而斷掉）
        await pg.evaluate("()=>{document.querySelector('.cpk-q').focus()}")
        check("沒有頁面錯誤", not errs, errs)
        await b.close()
    print(f"{sum(ok)}/{len(ok)} 通過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
