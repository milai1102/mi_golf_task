# 揚昇（沒打過、不用 Garmin 圖資）：18 洞的洞號、Par、碼數照計分卡；每洞都畫得出來、有建議；站在第 5 洞發球台按＋照樣記下
# 用法：sunrise18.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/sunrise_*
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '揚昇'][0]
HS = sec['data'][CI]['layouts'][0]['holes']
PAR = [4, 3, 4, 3, 4, 5, 4, 4, 5, 4, 3, 4, 5, 4, 4, 3, 4, 5]
YD = [362, 129, 339, 171, 372, 470, 344, 319, 529, 352, 164, 390, 478, 327, 338, 148, 382, 495]
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/sunrise_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
check("揚昇 18 洞，洞號 1–18", [H['h'] for H in HS] == list(range(1, 19)), [H['h'] for H in HS])
check("Par 和計分卡一樣（72）", [H['par'] for H in HS] == PAR, [H['par'] for H in HS])
check("碼數和計分卡一樣", [H['yd'] for H in HS] == YD, [H['yd'] for H in HS])
check("沒有圖未確認的洞", not any(H.get('unk') for H in HS))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); H5 = HS[4]; g = ll(H5, H5['tee'])
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 5})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'揚昇',4,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI])
        await pg.reload(); await pg.wait_for_timeout(3500)
        hb = (await pg.locator(".cad-hole").text_content() or "")
        check("打開在第 5 洞", "5" in hb, hb)
        txt = await pg.evaluate("()=>[...document.querySelectorAll('.hud')].map(e=>e.textContent).join(' | ')")
        check("第 5 洞發球台：定位綠燈、有建議", "建議" in txt, txt)
        check("第 5 洞第一桿建議 1W", "1W" in txt, txt)
        await pg.screenshot(path=O + "h5.png")
        await pg.click(".cad-add"); await pg.wait_for_timeout(500)
        s = await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}').holes||{};return Object.entries(o).filter(([k])=>k.endsWith('|5')).map(([k,v])=>v.s)}")
        check("按＋記下第 5 洞第 1 桿、有原始 GPS", s and len(s[0]) == 1 and s[0][0].get('f'), s)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        await pg.screenshot(path=O + "h5_after.png")
        for k in range(18):
            await pg.evaluate("(h)=>{const a=JSON.parse(localStorage.getItem('mi-caddie'));a[3]=h;localStorage.setItem('mi-caddie',JSON.stringify(a))}", k)
            await pg.evaluate("()=>localStorage.setItem('mi-caddie-mode',JSON.stringify({day:new Date().toLocaleDateString('sv'),mode:'view',d:new Date().toLocaleDateString('sv'),man:true}))")
            await pg.reload(); await pg.wait_for_timeout(1800)
            await pg.screenshot(path=O + f"p{k + 1:02d}.png")
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
