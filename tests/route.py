# 預設桿子規劃：預覽的打法設成上場路線 → 正式模式每洞第一桿前照它畫（落點範圍、到得了／上果嶺的機率）→ 記了第一桿就回到一般建議
# 用法：route.py [dark|light] [寬度]
import asyncio, json, sys, os, math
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
def mid(H, t): return [round(H['tee'][0] + (H['pin'][0] - H['tee'][0]) * t), round(H['tee'][1] + (H['pin'][1] - H['tee'][1]) * t)]
VIEW = {"day": "x", "holes": {}}
for H in HS:
    k = f"楊梅|0|{H['h']}"
    if H['par'] == 3: s = [{"p": [round(v) for v in H['tee']], "c": "鐵木桿", "l": "T"}]
    else: s = [{"p": [round(v) for v in H['tee']], "c": "一號木桿", "l": "T"}, {"p": mid(H, 0.45), "c": "鐵木桿"}] + ([{"p": mid(H, 0.72), "c": "鐵木桿"}] if H['par'] == 5 else []) + [{"p": mid(H, 0.88), "c": "A杆"}]
    VIEW["holes"][k] = {"s": s, "pen": 0, "putts": 2, "on": len(s)}
VIEW["holes"]["楊梅|0|6"]["s"][0]["c"] = "7鐵"
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/route_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        t1 = ll(HS[0], HS[0]['tee'])
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": 25.03, "longitude": 121.56, "accuracy": 8})
        await __import__("cadlib").author(ctx)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(400)
        await pg.evaluate("([ci,V])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');V.day=d;localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}));localStorage.setItem('mi-caddie-view',JSON.stringify(V))}", [CI, VIEW])
        await pg.reload(); await pg.wait_for_timeout(2500)
        await pg.click(".cad-card"); await pg.wait_for_timeout(400); await pg.screenshot(path=O + "1sheet.png")
        t = await pg.inner_text(".cad-sheet")
        check("預覽成績表最上面是預設桿子規劃", "上場的預設桿子規劃" in t and "設成預設" in t, t[:80].replace("\n", " "))
        await pg.locator(".cad-sheet .rtrow button.go").click(); await pg.wait_for_timeout(500)
        R = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-route')||'{}')")
        check("存了 18 洞", len(R) == 18, len(R))
        await pg.click(".cad-card"); await pg.wait_for_timeout(400); t = await pg.inner_text(".cad-sheet"); await pg.screenshot(path=O + "2set.png")
        check("再打開顯示已設定", "已設定" in t, t[:80].replace("\n", " ")); await pg.click(".cad-sheet .hd .x")
        # 正式：在第 1 洞發球台
        await pg.evaluate("()=>{const d=new Date().toLocaleDateString('sv');localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}")
        await ctx.set_geolocation({"latitude": t1[0], "longitude": t1[1], "accuracy": 6}); await pg.reload(); await pg.wait_for_timeout(4000)
        br = await pg.inner_text(".hud.br"); await pg.screenshot(path=O + "3live.png")
        check("正式第一桿前照我的路線", "我的路線" in br and "1W" in br, br.replace("\n", " "))
        npct = await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg text')].filter(t=>/^\\d+%$/.test(t.textContent)&&['#ffb35c','#7dff8a'].includes(t.getAttribute('fill'))).length")
        check("圖上有機率（只有數字）", npct > 0, npct)
        await pg.click(".cad-add"); await pg.wait_for_timeout(200); await pg.locator('.cad-sheet .clubs3 button[data-c="1W"]').first.click(); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(1500)
        br = await pg.inner_text(".hud.br")
        check("記了第一桿就回到一般建議", "我的路線" not in br, br.replace("\n", " "))
        # 每一洞都畫得出來（第 6 洞用沒有資料的 7 鐵）
        bad = []
        for hi in range(1, 18):
            await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(300); await pg.evaluate("()=>{const b=document.querySelector('.cad-msg .askb:not(.ok)');if(b)b.click()}"); await pg.wait_for_timeout(500)
            if await pg.locator(".hud.br").count() == 0 or "我的路線" not in await pg.inner_text(".hud.br"): bad.append(hi + 1)
            if hi == 5: await pg.screenshot(path=O + "4h6.png")
        check("其他 17 洞都照我的路線", not bad, bad)
        # 壞掉的路線資料不能讓桿弟當掉
        await pg.evaluate("()=>localStorage.setItem('mi-caddie-route',JSON.stringify({'楊梅|0|18':{s:[{p:null,c:'x'}]},'楊梅|0|17':'壞'}))"); await pg.reload(); await pg.wait_for_timeout(2500)
        check("路線資料壞掉也不當", await pg.locator(".cad-add").count() > 0)
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
