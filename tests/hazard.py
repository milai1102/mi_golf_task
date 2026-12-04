# 攻略引擎看落點：放球（不是攻果嶺）的落點範圍中心不能在沙坑或水裡；攻果嶺的那一桿照實畫（打不到就是會掉在果嶺前）；揚昇第 2 洞（129 碼三桿洞，果嶺前兩個沙坑）要直接攻果嶺，不是用 8 鐵放到沙坑前
# 用法：hazard.py [dark|light] [寬度]　全部球場每一洞的發球台都檢查；截圖在 /tmp/golf_tests/hazard_*
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; GEO = D['geo']
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/hazard_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
def inside(p, poly):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
    return c
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); bad = []; n = 0
        for ci, C in enumerate(sec['data']):
            if C['short'] not in ('揚昇', '楊梅', '南寶', '第一'): continue
            for li, L in enumerate(C['layouts']):
                for hi, H in enumerate(L['holes']):
                    if H.get('unk'): continue
                    await pg.evaluate("([ci,li,s,hi])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,li,s,hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}))}", [ci, li, C['short'], hi])
                    await pg.reload(); await pg.wait_for_function("()=>window.__cadDec && window.__cadE", timeout=8000)
                    dec = await pg.evaluate("()=>window.__cadDec"); E = await pg.evaluate("()=>window.__cadE"); g = GEO.get(L['cid'], {}).get(str(H['h']), {}); n += 1
                    for x, y, club, ch in E:
                        if ch: continue
                        for kk in ('sand', 'water'):
                            if any(inside((x, y), poly) for poly in g.get(kk, []) if len(poly) > 2): bad.append((C['short'], L.get('label'), H['h'], club, kk))
                    if C['short'] == '揚昇' and H['h'] == 2:
                        st = dec['steps'][0]; check("揚昇第 2 洞第一桿直接攻果嶺（寫旗桿距離 129）", st['go'] and st['adv'] <= 129 and st['club'] != '8鐵', dec)
                        await pg.screenshot(path=O + "ys2.png")
        check(f"{n} 洞發球台：放球的落點範圍中心都不在沙坑或水裡", not bad, bad)
        check("沒有 JS 錯誤", not errs, errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
