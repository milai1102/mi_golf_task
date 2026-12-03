# 當天收縮：今天鐵木桿打得比平常遠，建議的鐵木桿距離只往上調一部分（n/(n+k)）；預覽模式不調；記桿面板列出今天的調整
# 用法：todayadj.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/todayadj_*
import asyncio, json, sys, os, math
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; M = sec['model']; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '揚昇'][0]
HS = sec['data'][CI]['layouts'][0]['holes']; HY = '鐵木桿'; C = M['clubs'][HY]; K = M['today'][HY][0]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/todayadj_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
check("模型有近期權重（每一筆樣本第 8 欄）", all(len(x) == 8 and 0 < x[7] <= 1 for x in C['s']), C['s'][:2])
check("最近一天的權重是 1、最舊的小於 1", max(x[7] for x in C['s']) == 1 and min(x[7] for x in C['s']) < 1)
check("長桿都有 k，A 桿沒有", set(M['today']) == {c for c in D['sections'][0:0] or M['bag'] if c in ('一號木桿', '鐵木桿', '6鐵', '8鐵', 'P杆')} and 'A杆' not in M['today'], M['today'])
GO = 160
def holes_with(n):        # 前 n 個五桿洞：發球台打鐵木桿 GO 碼，下一桿接著打
    hs, out = [h for h in HS if h['par'] == 5][:n], {}
    for H in hs:
        L = math.hypot(H['pin'][0] - H['tee'][0], H['pin'][1] - H['tee'][1]); ux, uy = (H['pin'][0] - H['tee'][0]) / L, (H['pin'][1] - H['tee'][1]) / L
        b = [H['tee'][0] + ux * GO / H['k'], H['tee'][1] + uy * GO / H['k']]
        out[f"揚昇|0|{H['h']}"] = {"s": [{"p": H['tee'], "c": HY, "t": 1, "l": "T"}, {"p": b, "c": "8鐵", "t": 2}], "pen": 0}
    return out
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
        n = 3; st = holes_with(n)
        for mode in ("view", "post"):
            await pg.evaluate("([ci,st,mode])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'揚昇',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode,d,man:true}));const o={day:d,holes:st};if(mode==='view')localStorage.setItem('mi-caddie-view',JSON.stringify(o));else{const A={};A[d]=o;localStorage.setItem('mi-caddie-post',JSON.stringify(A));}}", [CI, st, mode])
            await pg.reload(); await pg.wait_for_timeout(2500)
            await pg.click(".cad-add"); await pg.wait_for_timeout(500)
            t = await pg.evaluate("()=>{const e=document.querySelector('.cad-sheet .tdadj');return e?e.textContent:''}")
            if mode == "view": check("預覽模式不調整（面板沒有「今天」）", t == "", t)
            else:
                use = round(C['med'] + round(n / (n + K) * (GO - C['fm'])))
                want = f"今天 {'鐵木'} {n} 桿平均 {GO}・常態 {C['med']} → {use}"
                check(f"正式/補登：面板寫「{want}」", want.replace('鐵木', '') in t.replace('鐵木', '').replace('H', ''), t)
                check("調整只往上一部分（不到今天和常態差距的一半）", C['med'] < use < C['med'] + (GO - C['fm']) / 2, (C['med'], use, C['fm']))
                await pg.screenshot(path=O + "panel.png")
            await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
