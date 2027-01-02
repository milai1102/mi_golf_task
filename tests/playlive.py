# 正式上場的即時互動（issue #43）：按＋立刻記、面板沒有 ✕、刪掉這一桿、走路時上一桿碼數與離旗桿即時變、紅點／藍點、定位燈、正式不估
# 用法：playlive.py [dark|light] [寬度]
import asyncio, json, sys, os, math, re
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
HS = sec['data'][CI]['layouts'][0]['holes']
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def mix(H, t, side=0):
    tx, ty = H['tee']; px, py = H['pin']; return ll(H, [tx + (px - tx) * t + side, ty + (py - ty) * t])
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/play_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); H = HS[0]
        g0 = mix(H, -0.12, 25)   # 真正的發球台在畫的發球台後面偏右（第一桿離畫的發球台 > 40 碼也不能估）
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g0[0], "longitude": g0[1], "accuracy": 5})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(__import__("os").environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")); await pg.wait_for_timeout(300)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(4500)
        st = lambda: pg.evaluate("()=>(JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}').holes||{})['楊梅|0|1']||{s:[]}")
        check("沒按定位，定位燈自己亮", 'live' in (await pg.get_attribute(".cad-here", "class") or ""))
        # 按＋：還沒選桿就已經記下
        await pg.click(".cad-add"); await pg.wait_for_timeout(500)
        s = (await st())['s']
        check("按＋立刻記下（GPS、暫定球桿）", len(s) == 1 and s[0].get('f') and s[0].get('tc') and s[0].get('c'), s)
        check("正式第一桿離畫的發球台遠也不估", len(s) == 1 and not s[0].get('est'))
        check("面板沒有 ✕", await pg.locator(".cad-sheet .hd .x").count() == 0)
        await pg.screenshot(path=O + "1sheet.png")
        await pg.mouse.click(5, 300); await pg.wait_for_timeout(300)
        check("點面板外面不會關", await pg.locator(".cad-sheet .clubs3").count() > 0)
        await pg.locator('.cad-sheet .clubs3 button[data-c="1W"]').first.click(); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(500)
        s = (await st())['s']
        check("選了球桿：改成 1W、不再暫定", len(s) == 1 and s[0]['c'] == '一號木桿' and not s[0].get('tc'), s)
        # 按＋後按錯了刪掉
        await pg.click(".cad-add"); await pg.wait_for_timeout(400)
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(400)
        check("按取消＝不新增這一桿", len((await st())['s']) == 1)
        # 走路：上一桿碼數、離旗桿跟著變；紅點不出現
        segs = []; tl = []
        for t in (0.15, 0.3, 0.45):
            g = mix(H, t); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
            segs.append(await pg.evaluate("()=>{const e=document.querySelector('.cad-map svg text.cad-seg.live');return e?e.textContent:''}"))
            tl.append(await pg.evaluate("()=>{const e=document.querySelector('.hud.tl b');return e?e.textContent:''}"))
        n = [int(re.sub(r'\D', '', x) or 0) for x in segs]
        check("走路時上一桿碼數一直增加", n[0] > 0 and n[0] < n[1] < n[2], segs)
        m = [int(re.sub(r'\D', '', x) or 0) for x in tl]
        check("走路時左上角離旗桿一直變小", m[0] > m[1] > m[2] > 0, tl)
        red = await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg circle')].filter(c=>c.getAttribute('fill')==='#e03131').length")
        blue = await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg circle')].filter(c=>c.getAttribute('fill')==='#2f8cff').length")
        check("正式有定位：只有藍點、沒有紅點", red == 0 and blue >= 1, (red, blue))
        await pg.screenshot(path=O + "2walk.png")
        # 第二桿：按＋就確定上一桿碼數
        await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator('.cad-sheet .clubs3 button[data-c="H"]').first.click(); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(500)
        fixed = await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg text.cad-seg:not(.live)')].map(e=>e.textContent)")
        check("記了第二桿，上一桿碼數固定顯示", any(str(n[2]) in x for x in fixed), fixed)
        s = (await st())['s']
        check("兩桿都是 GPS 實線", len(s) == 2 and all(z.get('f') and not z.get('est') for z in s), s)
        # 按＋後重新整理（面板消失）：那一桿還在
        await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.reload(); await pg.wait_for_timeout(3000)
        s = (await st())['s']
        check("按＋後面板沒選就離開，那一桿還在", len(s) == 3 and s[2].get('tc'), [z.get('c') for z in s])
        await pg.screenshot(path=O + "3after.png")
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
if __name__ == "__main__": asyncio.run(main())
