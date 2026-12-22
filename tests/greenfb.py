# 果嶺前緣、後緣（使用者 2026-12-02）：這一桿有機會上果嶺時（前緣 ≤ 最遠的球道用桿眾數 ×1.1；發球台才算 1W），旗桿距離大字，右邊小字兩行「後 M／前 N」（後緣在上）（使用者 2026-12-16：旗桿是主角）；遠的時候照舊只寫離旗桿；果嶺上不顯示
# 前緣 < 旗桿 < 後緣；位置是 GPS 時跟著人走
# 用法：greenfb.py [dark|light] [寬度]
import asyncio, json, sys, os, re
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
D = __import__("cadlib").author_model(D)   # 公開網站的桿弟頁沒有作者的球桿樣本（PR #360）：照原本的算法算回來，瀏覽器用「看作者的高爾夫球資料」
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
HS = sec['data'][CI]['layouts'][0]['holes']
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def mix(H, t): tx, ty = H['tee']; px, py = H['pin']; return ll(H, [tx + (px - tx) * t, ty + (py - ty) * t])
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/fb_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); H = HS[0]; g = mix(H, 0.25)
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 5})
        await __import__("cadlib").author(ctx)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(__import__("os").environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")); await pg.wait_for_timeout(300)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(3500)
        await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        tl = lambda: pg.evaluate("()=>{const e=document.querySelector('.hud.tl');return e?[e.classList.contains('fb'),e.textContent]:null}")
        r0 = await tl(); check("遠（約 260 碼）：只寫離旗桿", r0 and not r0[0] and '離旗桿' in r0[1], r0)
        g = mix(H, 0.48); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
        r = await tl(); check("約 220 碼（最遠的球道用桿也到不了前緣）：只寫離旗桿", r and not r[0] and '離旗桿' in r[1], r)
        seen = []
        for t in (0.55, 0.7, 0.82):
            g = mix(H, t); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
            r = await tl(); seen.append(r)
            nums = [int(x) for x in re.findall(r'\d+', r[1] if r else '')]
            check(f"走到 {int((1 - t) * 100)}% 的地方：寫前緣、後緣", r and r[0] and len(nums) >= 3 and nums[2] < nums[0] < nums[1], r)
        await pg.screenshot(path=O + "near.png")
        fr = [int(re.findall(r'\d+', r[1])[1]) for r in seen if r and r[0]]
        check("越走越近，前緣碼數越小", len(fr) == 3 and fr[0] > fr[1] > fr[2], fr)
        g = ll(H, H['pin']); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
        r = await tl(); check("在果嶺上：不寫前後緣", not (r and r[0]), r)
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
