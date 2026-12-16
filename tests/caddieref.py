# 各桿參考距離（使用者 2026-12-16）：①沒有任何個人紀錄（REPORT 的球桿樣本清空）時，桿弟照「我設定的距離」算：畫落點圈、選桿、沒有 JS 錯誤；
# ②有紀錄的人在「模式」一點切到「我設定的距離」、改距離，建議跟著變；切回「我的紀錄」回到原本的建議；③設定存在 mi-caddie-ref、寫進複製紀錄；④面板沒有 ✕、點外面不關；⑤設定的碼數＝規劃用的距離（不超過、超過 10% 以內才拼，不然多排一桿）。
# 用法：caddieref.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/cref_*
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/cref_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); i = rep.index('const REPORT = ') + 15; D, j = json.JSONDecoder().raw_decode(rep[i:])
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; m = sec['model']
m['clubs'] = {}; m['bag'] = []; m['lat'] = {}; m['today'] = {}; m['cov'] = {}; m['shots'] = []
NODATA = rep[:i] + json.dumps(D, ensure_ascii=False) + rep[i + j:]
SET = "([ci,mode])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode,d,man:true}));}"
EV = "()=>[230,165,150,120,90,60,25].map(d=>{const r=window.__cadEval(d,d>=230?'T':'F');return [d,r&&r.pick]})"
EX = "()=>[165,150,120].map(d=>window.__cadEval(d,'F').list.map(x=>x.club+':'+x.exp).join(' '))"
async def main():
    ci = [k for k, C in enumerate(sec['data']) if C['short'] == '楊梅'][0]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        # ① 沒有紀錄
        await pg.route(URL, lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=NODATA))
        await pg.goto(URL); await pg.evaluate(SET, [ci, "view"]); await pg.reload(); await pg.wait_for_timeout(1500)
        R = await pg.evaluate("()=>window.__cadRef()")
        check("沒有紀錄：自動用設定的距離、帶了預設的球桿", R['use'] == 'set' and '一號木桿' in R['bag'] and len(R['bag']) >= 7, R)
        dec = await pg.evaluate("()=>window.__cadDec"); E = await pg.evaluate("()=>window.__cadE")
        check("沒有紀錄：第一洞有建議（每一桿都有球桿）", dec and dec.get('steps') and all(s.get('club') for s in dec['steps']), dec)
        check("沒有紀錄：圖上有落點範圍", bool(E) and len(E) >= 1, E)
        ell = await pg.evaluate("()=>document.querySelectorAll('.cad-map svg ellipse').length"); check(f"沒有紀錄：畫了落點橢圓（{ell}）", ell >= 2, ell)
        ev = await pg.evaluate(EV); print("  沒有紀錄的選桿", ev)
        check("沒有紀錄：發球台 230 碼選 1W、165 碼選 H、120 碼選 8 鐵、25 碼選切桿", ev[0][1] == '一號木桿' and ev[1][1] == '鐵木桿' and ev[3][1] == '8鐵' and ev[-1][1] in ('A杆', '54度', '60度'), ev)
        seg = await pg.evaluate("()=>{document.querySelector('.cad-mode').click();document.querySelector('.md-ref .rr-ed').click();const f=document.querySelector('.rfbox .rf-fold');return [document.querySelectorAll('.rf-seg').length,document.querySelectorAll('.rfbox .rf-row').length+(f?f.textContent.split('・').length:0)]}")
        check("沒有紀錄：面板不出現「我的紀錄」、列出全部球桿（不用的收在一列、列出桿名）", seg[0] == 0 and seg[1] >= 10, seg)
        await pg.wait_for_timeout(300); await pg.screenshot(path=O + "nodata_panel.png")
        await pg.click(".cad-sheet .bg", position={"x": 20, "y": 20}); check("點外面不關", await pg.evaluate("()=>!document.querySelector('.cad-sheet').hidden"))
        check("面板沒有 ✕", await pg.evaluate("()=>!document.querySelector('.cad-sheet .x')"))
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        await pg.screenshot(path=O + "nodata_map.png")
        await pg.unroute(URL)
        # ② 有紀錄：切換
        await pg.goto(URL); await pg.evaluate(SET, [ci, "view"]); await pg.reload(); await pg.wait_for_timeout(1500)
        R0_ = await pg.evaluate("()=>window.__cadRef()"); check("有紀錄：預設用我的紀錄", R0_['use'] == 'rec', R0_)
        a0 = await pg.evaluate(EV); x0 = await pg.evaluate(EX); e0 = await pg.evaluate("()=>JSON.stringify(window.__cadE)")
        await pg.click(".cad-mode"); await pg.wait_for_timeout(200); await pg.screenshot(path=O + "mode.png"); await pg.click(".md-ref .rf-seg button:nth-child(2)"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(600)
        check("「模式」裡一點就切到設定的距離（確認後生效、記住）", (await pg.evaluate("()=>window.__cadRef()"))['use'] == 'set' and (await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-ref')).use")) == 'set')
        check("模式沒有跟著變", (await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-mode')).mode")) == 'view')
        await pg.click(".cad-mode"); await pg.click(".md-ref .rr-ed"); await pg.wait_for_timeout(200)
        check("改距離面板打開時停在「我設定的距離」", await pg.evaluate("()=>document.querySelector('.rfbox .rf-seg button.on').textContent==='我設定的距離'"))
        # 鐵木桿 +25 碼、6 鐵改成一般
        await pg.evaluate("()=>{const rows=[...document.querySelectorAll('.rfbox .rf-row')];const r=rows.find(x=>x.querySelector('.rf-c').firstChild.textContent==='H');for(let k=0;k<5;k++)r.querySelectorAll('.rf-pm')[1].click();}")
        await pg.screenshot(path=O + "panel.png")
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(800)
        R1 = await pg.evaluate("()=>window.__cadRef()"); a1 = await pg.evaluate(EV); x1 = await pg.evaluate(EX); e1 = await pg.evaluate("()=>JSON.stringify(window.__cadE)")
        check("切到設定的距離：鐵木桿中位數跟著設定（155±6）", R1['use'] == 'set' and abs(R1['med']['鐵木桿'] - 155) <= 6, R1)
        check("切換後落點圈不同", e0 != e1); check("切換後各桿的期望桿數不同（引擎用了設定的距離）", x0 != x1, (x0, x1)); print("  紀錄", a0, "\n  設定", a1)
        st = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-ref'))"); check("存在 mi-caddie-ref", st and st.get('use') == 'set' and st['c']['鐵木桿'][0] == 155, st)
        await pg.reload(); await pg.wait_for_timeout(1500); check("重新整理後還是設定的距離", (await pg.evaluate("()=>window.__cadRef()"))['use'] == 'set')
        check("右下標「依設定距離」", await pg.evaluate("()=>{const e=document.querySelector('.hud.br .refb.set');return !!e&&e.textContent.includes('依設定')}"))
        await pg.screenshot(path=O + "map.png")
        lg = await pg.evaluate("()=>localStorage.getItem('mi-caddie-log')||''"); check("複製紀錄帶到設定（log 有 ref）", '"ev":"ref"' in lg and '鐵木桿' in lg, lg[-200:])
        await pg.click(".cad-mode"); await pg.click(".md-ref .rf-seg button:nth-child(1)"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(800)
        a2 = await pg.evaluate(EV); e2 = await pg.evaluate("()=>JSON.stringify(window.__cadE)")
        check("切回我的紀錄：建議和落點圈回到原本", a2 == a0 and e2 == e0, (a0, a2))
        check("切回我的紀錄：右下標「依紀錄」", await pg.evaluate("()=>{const e=document.querySelector('.hud.br .refb');return !!e&&!e.classList.contains('set')&&e.textContent.includes('依紀錄')}"))
        # ④ 設定的碼數＝規劃用的距離（使用者 2026-12-16：揚昇第 1 洞 359 碼，1W 190、H 150，不能寫 H 169、2 ON）
        ys = [k for k, C in enumerate(sec['data']) if C['short'] == '揚昇'][0]; rf = sec['model']['ref']; reach = rf.get('reach', 0.1)
        # 使用者另一張截圖：揚昇第 5 洞 374 碼，1W 190＋H 最多 165＝355，不能出現「拼：2 ON」「H 184 拼」
        for hn, c1, d1 in ((1, 190, 150), (1, 190, 160), (1, 200, 160), (5, 190, 150)):
            hix = [k for k, H in enumerate(sec['data'][ys]['layouts'][0]['holes']) if H['h'] == hn][0]
            await pg.evaluate("([ci,hi,a,b])=>{const d=new Date().toLocaleDateString('sv');localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'揚昇',hi,d]));localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',c:{'一號木桿':[a,0,1],'鐵木桿':[b,0,1]}}))}", [ys, hix, c1, d1])
            await pg.reload(); await pg.wait_for_function("()=>window.__cadDec", timeout=8000); dec = await pg.evaluate("()=>window.__cadDec"); R = await pg.evaluate("()=>window.__cadRef()")
            setd = {n: (await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-ref'))"))['c'].get(n, [None])[0] for n in R['bag']}
            setd = {n: (v if v else R['med'][n]) for n, v in setd.items()}
            st = dec['steps']; txt = ' '.join(f"{x['club']}{x['adv']}{'拼' if x['go'] else ''}" for x in st)
            over = [x for x in st if x['club'] in setd and not x['go'] and x['adv'] > setd[x['club']] + 2]
            gos = [x for x in st if x['go'] and x['club'] in setd and x['from'] > setd[x['club']] * (1 + reach) + 2]
            hud = await pg.evaluate("()=>document.querySelector('.hud.br').innerText.replace(/\\n/g,' ')"); L0 = dec['d']
            two = L0 - c1 <= d1 * (1 + reach)      # 1W 之後剩下的在 H 的設定值 ×1.1 以內才可能 2 ON
            check(f"揚昇第 {hn} 洞 {L0} 碼 1W {c1}・H {d1}：{txt}｜{hud}", not over and not gos and (len(st) == 3 and '2 ON' not in hud if not two else len(st) == (3 if dec.get('mode') == 'safe' else 2)), (dec, setd))
            await pg.screenshot(path=O + f"cap_{hn}_{c1}_{d1}.png")
        await pg.screenshot(path=O + "cap.png")
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
