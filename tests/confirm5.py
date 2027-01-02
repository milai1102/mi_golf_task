# 2026-12-02 檢討的五項：沒記成績換洞會提醒（不擋）、步數沒點不能完成、補一桿用確認／取消、點圈修改有確認／取消（取消還原）、設成預設重按有回應
# 用法：confirm5.py [dark|light] [寬度]
import asyncio, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from playlive import CI  # noqa
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/c5_{SCH}{W}_"; ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, x)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(__import__("os").environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")); await pg.wait_for_timeout(300)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'post',d,man:true}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(2500)
        OK = "()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b)b.click()}"
        for c in ("1W", "H"):
            await pg.click(".cad-add"); await pg.wait_for_timeout(300); await pg.locator(f'.cad-sheet .clubs3 button[data-c="{c}"]').first.click(); await pg.evaluate(OK); await pg.wait_for_timeout(300)
        rec = lambda k: pg.evaluate(f"()=>{{const o=JSON.parse(localStorage.getItem('mi-caddie-post'));const d=Object.values(o)[0];return (d.holes||{{}})['楊梅|0|{k}']||{{}}}}")
        # 1 沒記成績按下一洞：先問（往下一洞有空檔，可以擋）
        await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(500)
        hn = await pg.evaluate("()=>document.querySelector('.cad-hole .hn b').textContent"); m = await pg.locator(".ask-card").inner_text()
        check("1 沒記成績按下一洞：先不換、問「第 1 洞的成績還沒記」", hn == "1" and "第 1 洞的成績還沒記" in m and "記成績" in m and "先跳過" in m, (hn, m.replace("\n", "/"))); await pg.screenshot(path=O + "1remind.png")
        await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(500)
        check("1 按記成績：打開這一洞的記成績", await pg.locator(".cad-sheet .finbar").count() == 1)
        # 2 推桿點了、步數沒點：記成績可以卡住
        await pg.locator(".cad-sheet .nums:not([data-f=pen])").nth(1).locator('button:text-is("2")').click(); await pg.wait_for_timeout(200)
        t = await pg.locator(".cad-sheet .finbar .ok").inner_text(); check("2 步數沒點：按鈕寫「先點第一推幾步」", t == "先點第一推幾步", t); await pg.screenshot(path=O + "2steps.png")
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(300)
        check("2 按了不關，步數那一列在閃", await pg.locator(".cad-sheet .finbar").count() == 1 and await pg.locator(".cad-sheet .nums.need").count() == 1)
        await pg.locator(".cad-sheet .nums:not([data-f=pen])").nth(2).locator('button:text-is("3")').click(); await pg.wait_for_timeout(200)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
        r = await rec(1); hn = await pg.evaluate("()=>document.querySelector('.cad-hole .hn b').textContent")
        check("1 記完按完成：自動到第 2 洞", r.get('putts') == 2 and r.get('steps') == 3 and hn == "2", (r, hn))
        # 上一洞：不問
        await pg.click(".cad-nb.pv"); await pg.wait_for_timeout(400); m = await pg.locator(".cad-msg").inner_text()
        hn = await pg.evaluate("()=>document.querySelector('.cad-hole .hn b').textContent"); check("1 上一洞不問", hn == "1" and "還沒記" not in m, (hn, m))
        # 第 2 洞記一桿、不記成績，按下一洞 → 先跳過
        await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(400)
        await pg.click(".cad-add"); await pg.wait_for_timeout(300); await pg.evaluate(OK); await pg.wait_for_timeout(300)
        await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(400); await pg.locator(".ask-no").click(); await pg.wait_for_timeout(400)
        hn = await pg.evaluate("()=>document.querySelector('.cad-hole .hn b').textContent"); check("1 按先跳過：直接到第 3 洞", hn == "3", hn)
        await pg.click(".cad-nb.pv"); await pg.wait_for_timeout(300); await pg.click(".cad-nb.pv"); await pg.wait_for_timeout(300)
        # 1b 記了成績再換洞：不提醒
        await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(400); m = await pg.locator(".cad-msg").inner_text()
        check("1 記了成績換洞不問", "還沒記" not in m, m)
        await pg.click(".cad-nb.pv"); await pg.wait_for_timeout(500)
        # 4 點圈修改 → 取消還原
        c = await pg.evaluate("()=>{const e=document.querySelector('.cad-map > svg circle[data-i=\"1\"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
        await pg.mouse.click(*c); await pg.wait_for_timeout(500)
        check("4 點圈：面板最下面「確認」「取消」、沒有 ✕", await pg.locator(".cad-sheet .finbar .ok").inner_text() == "確認" and await pg.locator(".cad-sheet .finbar .cxl").count() == 1 and await pg.locator(".cad-sheet .hd .x").count() == 0)
        await pg.locator('.cad-sheet .clubs3 button[data-c="6i"]').click(); await pg.wait_for_timeout(200); await pg.screenshot(path=O + "4edit.png")
        await pg.mouse.click(W // 2, 60); await pg.wait_for_timeout(300); check("4 點外面不關", await pg.locator(".cad-sheet .finbar").count() == 1)
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(400)
        r = await rec(1); check("4 按取消：球桿回到 H", r['s'][1]['c'] == '鐵木桿', r['s'][1]['c'])
        await pg.mouse.click(*c); await pg.wait_for_timeout(500); await pg.locator('.cad-sheet .clubs3 button[data-c="6i"]').click(); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        r = await rec(1); check("4 按確認：改成 6i", r['s'][1]['c'] == '6鐵', r['s'][1]['c'])
        # 3 補一桿
        mb = await pg.locator(".cad-map").bounding_box(); await pg.mouse.click(mb["x"] + mb["width"] * 0.18, mb["y"] + mb["height"] * 0.45); await pg.wait_for_timeout(700)
        if await pg.locator(".cad-msg .askb.ok").count():
            await pg.locator(".cad-msg .askb.ok").click(); await pg.wait_for_timeout(500)
            check("3 補一桿：球桿先選好、確認鈕在閃", await pg.locator(".cad-sheet .clubs3 button.on").count() == 1 and await pg.locator(".cad-sheet .finbar .ok.need").count() == 1); await pg.screenshot(path=O + "3ins.png")
            n0 = len((await rec(1))['s']); await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
            check("3 補一桿按取消：那一桿不加", len((await rec(1))['s']) == n0 - 1, n0)
        else: check("3 點空白有問補一桿", False)
        check("沒有 JS 錯誤", not errs, errs); await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
