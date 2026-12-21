# 模式、後九打哪一區（2026-12-21 晚上起沒有「設定球場」）：沒有 ✕，最下面「確認」（綠）「取消」；點外面不關；取消＝還原成打開前；確認才生效（模式）
# 用法：sheets.py [dark|light] [寬度]
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '第一'][0]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/sheets_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'第一',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(3000)
        top = lambda: pg.evaluate("()=>[document.querySelector('.cad-course').textContent+' '+[...document.querySelectorAll('.cad-seg button.on')].map(b=>b.textContent).join(''), document.querySelector('.cad-mode').textContent]")
        t0 = await top(); check("上面那一排選到阿諾", '阿諾' in t0[0], t0)
        # 模式
        await pg.click(".cad-mode"); await pg.wait_for_timeout(400)
        check("模式：沒有 ✕", await pg.locator(".cad-sheet .hd .x").count() == 0)
        check("模式：有確認、取消", await pg.locator(".cad-sheet .finbar .ok").count() == 1 and await pg.locator(".cad-sheet .finbar .cxl").count() == 1)
        await pg.screenshot(path=O + "mode.png")
        await pg.mouse.click(W // 2, 120); await pg.wait_for_timeout(300)
        check("模式：點外面不關", await pg.locator(".cad-sheet .finbar").count() == 1)
        await __import__("cadlib").sheet_cxl(pg); await pg.wait_for_timeout(400)
        check("模式：取消＝不變", ('上場前規劃' in (await top())[1] or '上場記錄' in (await top())[1]) and await pg.locator(".cad-sheet .finbar").count() == 0, await top())
        # 後九打哪一區？（2026-12-21 晚上：原本的「設定球場」拿掉，前九後九在上面那一排改）：上場記錄
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(300)
        await pg.click(".cad-sheet .mdbox .finbar .ok"); await pg.wait_for_timeout(600)
        await pg.locator(".cad-seg button").nth(0).locator(".dd").click(); await pg.wait_for_timeout(300); await pg.locator(".cad-sheet .nine-g button", has_text="阿諾 OUT").click(); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500)
        seg = lambda: pg.evaluate("()=>[...document.querySelectorAll('.cad-seg button')].map(b=>b.textContent)")
        check("上場記錄：上面「阿諾 OUT▾｜後九？▾」", await seg() == ["阿諾 OUT▾", "後九？▾"], await seg())
        await pg.locator(".cad-seg button.q").click(); await pg.wait_for_timeout(400)
        check("後九：沒有 ✕、有確認、取消", await pg.locator(".cad-sheet .hd .x").count() == 0 and await pg.locator(".cad-sheet .finbar .ok").count() == 1 and await pg.locator(".cad-sheet .finbar .cxl").count() == 1)
        await pg.screenshot(path=O + "course.png")
        await pg.locator(".cad-sheet .nine-g button:has-text('帕瑪 IN')").click(); await pg.wait_for_timeout(200)
        await pg.mouse.click(W // 2, 120); await pg.wait_for_timeout(300)
        check("後九：點外面不關", await pg.locator(".cad-sheet .finbar").count() == 1)
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(400)
        check("後九：取消＝不變", await seg() == ["阿諾 OUT▾", "後九？▾"] and await pg.locator(".cad-sheet .finbar").count() == 0, await seg())
        nk = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-nine')||'null')"); check("後九：取消不寫後九", nk and nk['b'] is None, nk)
        await pg.locator(".cad-seg button.q").click(); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .nine-g button:has-text('帕瑪 IN')").click(); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500)
        check("後九：確認＝帕瑪 IN、還在阿諾 OUT", await seg() == ["阿諾 OUT▾", "帕瑪 IN▾"] and await pg.locator(".cad-sheet .finbar").count() == 0, await seg())
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
