# 模式、設定球場：沒有 ✕，最下面「確認」（綠）「取消」；點外面不關；取消＝還原成打開前；確認才生效（模式）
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
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'第一',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(3000)
        top = lambda: pg.evaluate("()=>[document.querySelector('.cad-course').textContent, document.querySelector('.cad-mode').textContent]")
        t0 = await top(); check("球場名寫阿諾", '阿諾' in t0[0], t0)
        # 模式
        await pg.click(".cad-mode"); await pg.wait_for_timeout(400)
        check("模式：沒有 ✕", await pg.locator(".cad-sheet .hd .x").count() == 0)
        check("模式：有確認、取消", await pg.locator(".cad-sheet .finbar .ok").count() == 1 and await pg.locator(".cad-sheet .finbar .cxl").count() == 1)
        y = await pg.evaluate("()=>[...document.querySelectorAll('.md-row .md-opt')].map(b=>Math.round(b.getBoundingClientRect().top))")
        check("模式：預覽、正式在同一列", len(y) == 2 and y[0] == y[1], y)
        await pg.screenshot(path=O + "mode.png")
        await pg.locator(".md-row .md-live").click(); await pg.wait_for_timeout(300)
        check("模式：點正式還沒生效", '預覽' in (await top())[1], await top())
        await pg.mouse.click(W // 2, 120); await pg.wait_for_timeout(300)
        check("模式：點外面不關", await pg.locator(".cad-sheet .finbar").count() == 1)
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(400)
        check("模式：取消＝不變", '預覽' in (await top())[1] and await pg.locator(".cad-sheet .finbar").count() == 0, await top())
        await pg.click(".cad-mode"); await pg.wait_for_timeout(400); await pg.locator(".md-row .md-live").click(); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(600)
        check("模式：選正式按確認才生效", '正式' in (await top())[1], await top())
        # 設定球場
        await pg.click(".cad-course"); await pg.wait_for_timeout(400)
        check("設定球場：沒有 ✕", await pg.locator(".cad-sheet .hd .x").count() == 0)
        await pg.screenshot(path=O + "course.png")
        await pg.locator(".cad-sheet .cbr button:has-text('帕瑪')").click(); await pg.wait_for_timeout(500)
        check("設定球場：點帕瑪，畫面先換過去", '帕瑪' in (await top())[0], await top())
        check("設定球場：還有確認、取消", await pg.locator(".cad-sheet .finbar .ok").count() == 1)
        await pg.mouse.click(W // 2, 120); await pg.wait_for_timeout(300)
        check("設定球場：點外面不關", await pg.locator(".cad-sheet .finbar").count() == 1)
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(500)
        check("設定球場：取消＝回到阿諾", '阿諾' in (await top())[0], await top())
        await pg.reload(); await pg.wait_for_timeout(2500)
        check("設定球場：取消後重新整理還是阿諾", '阿諾' in (await top())[0], await top())
        await pg.click(".cad-course"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .cbr button:has-text('帕瑪')").click(); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
        check("設定球場：確認＝帕瑪", '帕瑪' in (await top())[0] and await pg.locator(".cad-sheet .finbar").count() == 0, await top())
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
