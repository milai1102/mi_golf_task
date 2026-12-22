# 模式（好幾組 18 洞的球場在這裡選哪一座）、後九打哪一區：沒有 ✕，最下面「確認」（綠）「取消」；點外面不關；取消＝還原成打開前；確認才生效（模式）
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
        top = lambda: pg.evaluate("()=>[document.querySelector('.cad-course b').textContent+' '+[...document.querySelectorAll('.cad-seg button.on')].map(b=>b.textContent).join(''), (b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode'))]")
        t0 = await top(); check("第一列「阿諾｜帕瑪」選到阿諾", '阿諾' in t0[0], t0)
        # 模式
        await pg.click(".cad-mode"); await pg.wait_for_timeout(400)
        check("模式：沒有 ✕", await pg.locator(".cad-sheet .hd .x").count() == 0)
        check("模式：有確認、取消", await pg.locator(".cad-sheet .finbar .ok").count() == 1 and await pg.locator(".cad-sheet .finbar .cxl").count() == 1)
        await pg.screenshot(path=O + "mode.png")
        await pg.mouse.click(W // 2, 120); await pg.wait_for_timeout(300)
        check("模式：點外面不關", await pg.locator(".cad-sheet .finbar").count() == 1)
        await __import__("cadlib").sheet_cxl(pg); await pg.wait_for_timeout(400)
        check("模式：取消＝不變", ('規劃' in (await top())[1] or '上場記錄' in (await top())[1]) and await pg.locator(".cad-sheet .finbar").count() == 0, await top())
        # 上場記錄：第一有兩組 18 洞，在第一列兩格左邊那顆「阿諾▾」選（2026-12-22）；兩格是那一組的 OUT／IN，後九預設同一組的另一半
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300); await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=O + "live.png")
        check("上場記錄的面板只有「① 球場」", await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-sub:not([hidden]) .md-st')].map(e=>e.textContent)") == ["① 球場"])
        await pg.click(".cad-sheet .mdbox .finbar .ok"); await pg.wait_for_timeout(600)
        g18 = lambda: pg.evaluate("()=>{const e=document.querySelector('.cad-g18');return e.hidden?null:e.textContent}")
        seg = lambda: pg.evaluate("()=>[...document.querySelectorAll('.cad-seg button')].map(b=>b.textContent)")
        nine = lambda: pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-nine')||'null')")
        check("上場記錄：球場「第一」、「阿諾▾」「OUT▾｜IN▾」", (await top())[0].startswith("第一 ") and await g18() == "阿諾▾" and await seg() == ["OUT▾", "IN▾"], [await top(), await seg()])
        # 後九打哪一區？：點 IN 那一格的 ▾
        async def back():
            await pg.locator(".cad-seg button").nth(1).locator(".dd").click(); await pg.wait_for_timeout(400)
        await back(); q = pg.locator(".cad-sheet .nine-g button")
        check("後九：四區都在，同一組寫 OUT、IN，別組寫組名", await q.all_text_contents() == ["OUT", "IN", "帕瑪 OUT", "帕瑪 IN"], await q.all_text_contents())
        check("後九：沒有 ✕、有確認、取消", await pg.locator(".cad-sheet .hd .x").count() == 0 and await pg.locator(".cad-sheet .finbar .ok").count() == 1 and await pg.locator(".cad-sheet .finbar .cxl").count() == 1)
        await pg.screenshot(path=O + "back.png"); n0 = await nine()
        await q.filter(has_text="帕瑪 IN").click(); await pg.wait_for_timeout(200)
        await pg.mouse.click(W // 2, 120); await pg.wait_for_timeout(300)
        check("後九：點外面不關", await pg.locator(".cad-sheet .finbar").count() == 1)
        await pg.click(".cad-sheet .finbar .cxl"); await pg.wait_for_timeout(400)
        check("後九：取消＝不變", await seg() == ["OUT▾", "IN▾"] and await pg.locator(".cad-sheet .finbar").count() == 0, await seg())
        check("後九：取消不寫進設定", await nine() == n0, [n0, await nine()])
        await back(); await q.filter(has_text="帕瑪 IN").click(); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500); n1 = await nine()
        check("後九：確認＝帕瑪 IN、混打兩格都寫哪一座", await seg() == ["阿諾OUT▾", "帕瑪IN▾"] and (await top())[0].startswith("第一 ") and await pg.locator(".cad-sheet .finbar").count() == 0, [await seg(), await top()])
        check("後九：確認後設定只有後九換了", n1 and n1["b"] != (n0 or {}).get("b") and n1["f"] == (n0 or n1)["f"], [n0, n1])
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
