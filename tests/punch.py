# 長草、樹林出發（issue #291）：球打偏到樹林、離球道很遠的長草時，不建議長桿（1W、木桿、鐵木桿）硬幹；推回球道比較划算（或差不多）時建議「推回球道」，右下寫「推回球道」、按＋選桿面板預選推回的桿。
# 球道上的建議照舊可以用鐵木桿。「我的紀錄」「我設定的距離」都要；完全沒有紀錄的人，長草出發的長桿距離打 rough_k 折。
# 用法：CAD_URL=http://127.0.0.1:埠/reports/caddie.html punch.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/punch_*
import asyncio, json, sys, os
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from cadlib import club
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/punch_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); i = rep.index('const REPORT = ') + 15; D, j = json.JSONDecoder().raw_decode(rep[i:])
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; m = sec['model']
REFC = {n: [d, 0, on] for n, _, d, on, *_z in m['ref']['cat']}
LONG = lambda c: c == '一號木桿' or c == '鐵木桿' or '木' in c
ABR = {"一號木桿": "1W", "鐵木桿": "H", "6鐵": "6i", "7鐵": "7i", "8鐵": "8i", "9鐵": "9i", "5鐵": "5i", "P杆": "P", "A杆": "A", "54度": "54°", "60度": "60°"}
m2 = json.loads(json.dumps(m)); m2['clubs'] = {}; m2['bag'] = []; m2['lat'] = {}; m2['today'] = {}; m2['cov'] = {}
D2 = json.loads(json.dumps(D)); [x for x in D2['sections'] if x.get('kind') == 'caddie'][0]['model'] = m2
NODATA = rep[:i] + json.dumps(D2, ensure_ascii=False) + rep[i + j:]
SET = "([ci,hi,rc])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}));if(rc)localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',ed:1,c:rc}))}"
TREE = (5, [292, 400]); EDGE = (5, [331, 416]); FAR = (3, [294, 478]); FW = (1, [274, 498])        # 楊梅：第 5 洞樹林 238 碼（多邊形裡面 7 碼）、第 5 洞球道外 1.3 碼（從球洞圖描的偏窄，算球道，v499）、第 3 洞離球道 15 碼以上的長草 247 碼、第 1 洞球道 276 碼
async def main():
    ci = [k for k, C in enumerate(sec['data']) if C['short'] == '楊梅'][0]
    hidx = lambda h: [k for k, H in enumerate(sec['data'][ci]['layouts'][0]['holes']) if H['h'] == h][0]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        await pg.goto(URL)
        async def at(h, q, rc=None):                                       # 先在發球台記第一桿（照建議），再把球放到 q（自動判斷球位）
            await pg.evaluate(SET, [ci, hidx(h), rc]); await pg.reload(); await pg.wait_for_function("()=>window.__cadDec && window.__cadAt", timeout=8000)
            await club(pg); await pg.wait_for_timeout(200)
            r = await pg.evaluate("(q)=>window.__cadAt(q)", q); await pg.wait_for_timeout(150); return r
        for tag, rc in (("rec", None), ("set", REFC)):
            r = await at(*TREE, rc); d = r['dec']; s0 = d['steps'][0]
            check(f"{tag} 樹林 {d['d']} 碼：判斷成壞球位（tree）", d.get('bad') == 'tree', d)
            check(f"{tag} 樹林：第一桿不是長桿硬幹（{s0['club']}{'・推回' if s0.get('punch') else ''}）", not LONG(s0['club']), d)
            if s0.get('punch'):
                txt = await pg.evaluate("()=>[...document.querySelectorAll('.hud.br .r.plan em.pb')].pop()?.textContent||''")
                check(f"{tag} 樹林：右下寫「推回球道」", txt == '推回球道', txt)
                check(f"{tag} 樹林：推回之後離旗桿比現在近、不超過鐵桿的推回距離", s0['left'] < d['d'] and s0['adv'] <= 140, s0)
                await pg.screenshot(path=O + f"{tag}_tree.png")
                await pg.click(".cad-add"); await pg.wait_for_timeout(250)
                on = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .clubs3 button.on, .cad-sheet .clubs3 button.sg')].map(b=>b.className.split(' ').filter(c=>c==='on'||c==='sg').join('+')+':'+b.dataset.c)")
                check(f"{tag} 樹林：按＋選桿面板預選、標「建議」的都是推回的桿 {ABR.get(s0['club'])}", on and all(x.endswith(':' + ABR.get(s0['club'])) for x in on), on)
                await pg.screenshot(path=O + f"{tag}_tree_sheet.png")
                await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .cxl');if(b)b.click()}")
            else: await pg.screenshot(path=O + f"{tag}_tree.png")
            r = await at(*FAR, rc); d = r['dec']; s0 = d['steps'][0]
            check(f"{tag} 離球道很遠的長草 {d['d']} 碼：壞球位（far）、第一桿不是長桿（{s0['club']}）", d.get('bad') == 'far' and not LONG(s0['club']), d)
            await pg.screenshot(path=O + f"{tag}_far.png")
            r = await at(*FW, rc); d = r['dec']
            check(f"{tag} 球道 {d['d']} 碼：不是壞球位、照舊用鐵木桿", r['lie'] == 'F' and not d.get('bad') and d['steps'][0]['club'] == '鐵木桿', d)
        r = await at(*EDGE); check("球道外 1.3 碼、不在樹林裡：預選球道（邊上放寬 5 碼）", r['lie'] == 'F', r['lie'])
        # 完全沒有紀錄：長草出發的長桿距離打折，球道一樣
        await pg.route(URL, lambda rt: rt.fulfill(status=200, content_type="text/html; charset=utf-8", body=NODATA))
        await pg.evaluate(SET, [ci, hidx(1), None]); await pg.reload(); await pg.wait_for_timeout(1500)
        R = await pg.evaluate("()=>window.__cadRef()")
        ev = await pg.evaluate("()=>['F','R'].map(l=>window.__cadEval(220,l).list.find(x=>x.club==='鐵木桿'))")
        k = m['lie']['rough_k']
        check(f"沒有紀錄：長草的鐵木桿距離＝球道的 {k} 倍（{ev[0]['med']} → {ev[1]['med']}）", R['use'] == 'set' and abs(ev[1]['med'] - ev[0]['med'] * k) <= 2, ev)
        r = await at(*TREE); d = r['dec']
        check(f"沒有紀錄：樹林第一桿不是長桿（{d['steps'][0]['club']}）", d.get('bad') == 'tree' and not LONG(d['steps'][0]['club']), d)
        await pg.screenshot(path=O + "nodata_tree.png")
        check("沒有 JS 錯誤", not errs, errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
