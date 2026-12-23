# 當天收縮：今天鐵木桿 160、160、155、60（最後一桿打壞），打壞的不算，建議的鐵木桿距離只往上調一部分（n/(n+k)）；預覽模式不調；樣本不夠的桿沒有 k
# 用法：todayadj.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/todayadj_*
import asyncio, json, sys, os, math
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
D = __import__("cadlib").author_model(D)   # 公開網站沒有作者的球桿樣本（PR #360）：照原本的算法算回來，瀏覽器用「看作者的高爾夫球資料」
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; M = sec['model']; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '揚昇'][0]
HS = sec['data'][CI]['layouts'][0]['holes']; HY = '鐵木桿'; C = M['clubs'][HY]; K = M['today'][HY][0]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/todayadj_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
check("模型有近期權重（每一筆樣本第 8 欄）", all(len(x) == 8 and 0 < x[7] <= 1 for x in C['s']), C['s'][:2])
check("最近一天的權重是 1、最舊的小於 1", max(x[7] for x in C['s']) == 1 and min(x[7] for x in C['s']) < 1)
check("只有樣本夠的長桿有 k（1W、鐵木桿），A 桿和樣本少的鐵桿沒有", set(M['today']) == {'一號木桿', '鐵木桿'}, M['today'])
GOS = [160, 160, 155, 60]
def holes_with(n):        # 前 n 個五桿洞：發球台打鐵木桿 GOS[i] 碼，下一桿接著打
    hs, out = [h for h in HS if h['par'] in (4, 5) and h['yd'] > 300][:n], {}
    for H, GO in zip(hs, GOS):
        L = math.hypot(H['pin'][0] - H['tee'][0], H['pin'][1] - H['tee'][1]); ux, uy = (H['pin'][0] - H['tee'][0]) / L, (H['pin'][1] - H['tee'][1]) / L
        b = [H['tee'][0] + ux * GO / H['k'], H['tee'][1] + uy * GO / H['k']]
        out[f"揚昇|0|{H['h']}"] = {"s": [{"p": H['tee'], "c": HY, "t": 1, "l": "T"}, {"p": b, "c": "8鐵", "t": 2}], "pen": 0}
    return out
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        await __import__("cadlib").author(ctx)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        await pg.goto(os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")); await pg.wait_for_timeout(300)
        n = 4; st = holes_with(n)
        for mode in ("view", "post"):
            await pg.evaluate("([ci,st,mode])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'揚昇',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode,d,man:true}));const o={day:d,holes:st};if(mode==='view')localStorage.setItem('mi-caddie-view',JSON.stringify(o));else{const A={};A[d]=o;localStorage.setItem('mi-caddie-post',JSON.stringify(A));}}", [CI, st, mode])
            await pg.reload(); await pg.wait_for_timeout(2500)
            await pg.click(".cad-add"); await pg.wait_for_timeout(500)
            a = await pg.evaluate("()=>window.__cadAdj()")
            pan = await pg.evaluate("()=>document.querySelector('.cad-sheet').innerText")
            check("記桿面板沒有多一行「今天…」", "今天" not in pan, pan[-80:])
            if mode == "view": check("預覽模式不調整", a == {}, a)
            else:
                g = [x for x in GOS if x >= C['med'] * M['mishit']]; mean = sum(g) / len(g); use = C['med'] + round(len(g) / (len(g) + K) * (mean - C['fm']))
                r = a.get(HY, {})
                check(f"打壞的 60 不算：好球 {len(g)} 桿、平均 {round(mean)}", r.get('n') == len(g) and r.get('mean') == round(mean), r)
                check(f"建議距離 = 常態 {C['med']} + {len(g)}/({len(g)}+{K})×({round(mean)}−{C['fm']}) = {round(use)}", r.get('use') == round(use), r)
                check("調整只往上一部分（不到今天和常態差距的一半）", C['med'] < r.get('use', 0) < C['med'] + (mean - C['fm']) / 2, r)
                await pg.screenshot(path=O + "panel.png")
            await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
