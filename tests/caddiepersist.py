# 桿弟記住使用者的選擇（使用者 2026-12-16：換成揚昇之後重新載入也要在揚昇，設定不能跑掉）：
# ①設定球場換球場（18 洞、前後九 IN、九洞一區的組合）→ 重新載入還在；②模式（預覽、補登＋日期）、底圖照片、球桿距離依據 → 重新載入還在；
# ③隔天：球場、前後九照舊，洞回到前九第 1 洞；④球場的順序變了（多打一場）、兩筆同簡稱（第一）照「簡稱＋區的代碼」找回來；
# ⑤localStorage 被測試紀錄塞滿時，換球場照樣存得進去（先丟最舊的測試紀錄）。
# 用法：caddiepersist.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/persist_*
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/persist_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
D = __import__("cadlib").author_model(D)   # 公開網站的桿弟頁沒有作者的球桿樣本（PR #360）：照原本的算法算回來，瀏覽器用「看作者的高爾夫球資料」
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; DATA = sec['data']
IDX = lambda sh: [k for k, C in enumerate(DATA) if C['short'] == sh]
ST = "()=>({c:document.querySelector('.cad-course b').textContent,h:document.querySelector('.cad-hole .hn b').textContent,m:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')),seg:[...document.querySelectorAll('.cad-seg button.on')].map(b=>b.textContent.replace('▾','')).join(','),ph:localStorage.getItem('mi-caddie-photo'),ref:(window.__cadRef()||{}).use,sv:JSON.parse(localStorage.getItem('mi-caddie')||'null')})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        await __import__("cadlib").author(ctx)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        st = lambda: pg.evaluate(ST)
        async def reload(): await pg.reload(); await pg.wait_for_timeout(1500)
        async def pick(sh, nine=None):
            await __import__("cadlib").open_course(pg); await pg.wait_for_timeout(200)   # 2026-12-21 起球場在「這一場要做什麼？」的「換球場 ›」
            await pg.locator(".cad-sheet .cr .n", has_text=sh).first.click(); await pg.wait_for_timeout(300)
            if nine is not None: await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(300)
            NINE[0] = nine
        NINE = [None]
        async def ok_():   # 確認 → 前九在右上角第一格的 ▾ 選（2026-12-21 晚上起面板不問）
            await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(300)
            if await pg.locator(".cad-sheet .mdbox").count(): await pg.click(".cad-sheet .mdbox .finbar .ok")
            await pg.wait_for_timeout(500)
            if NINE[0] is not None:
                await pg.locator(".cad-seg button").nth(0).locator(".dd").click(); await pg.wait_for_timeout(300)
                bs = pg.locator(".cad-sheet .nine-g button"); nine = NINE[0]
                if isinstance(nine, int): await bs.nth(nine if nine >= 0 else await bs.count() + nine).click()
                else: await bs.filter(has_text=nine).first.click()
                await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500); NINE[0] = None
        async def live():   # 不在球場重新載入＝回到規劃（一座 18 洞沒有 OUT／IN）；切回上場記錄看前九還在不在
            await pg.click(".cad-mode"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .md-pick[data-k=live]"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .mdbox .finbar .ok"); await pg.wait_for_timeout(600)
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}"); await reload()
        # ① 18 洞球場
        await pick("揚昇"); await ok_(); await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(300); await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(300)
        a = await st(); await reload(); r = await st()
        check("換成揚昇、走到第 3 洞，重新載入還是揚昇第 3 洞", r['c'] == '揚昇' and r['h'] == '3' and a['c'] == r['c'], (a, r))
        check("存的是簡稱＋區的代碼＋洞號", r['sv'] and len(r['sv']) > 6 and r['sv'][2] == '揚昇' and str(r['sv'][5]) == str(DATA[IDX('揚昇')[0]]['layouts'][0]['cid']) and str(r['sv'][6]) == '3', r['sv'])
        await pg.screenshot(path=O + "sunrise.png")
        # 前後九：楊梅 IN 開打
        await pick("楊梅", "IN"); await ok_()
        a = await st(); await reload(); r = await st()
        check("楊梅從 IN 開打（第 10 洞），重新載入：不在球場＝規劃，還是楊梅第 10 洞", a['seg'] == 'IN' and r['c'] == '楊梅' and r['h'] == '10' and r['m'] == '規劃' and r['seg'] == '', (a, r))
        await live(); r = await st(); check("切回上場記錄：楊梅 IN 第 10 洞還在", r['c'] == '楊梅' and r['h'] == '10' and r['seg'] == 'IN' and r['m'] == '上場記錄', r)
        # 九洞一區的組合
        nine = next((C for C in DATA if len(C['layouts']) > 2 and all(len(L['holes']) <= 9 for L in C['layouts'])), None)
        if nine:
            await pick(nine['short'], -1); await ok_()
            await pg.click(".cad-seg button.q"); await pg.wait_for_timeout(300); await pg.locator(".cad-sheet .nine-g button").nth(0).click(); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400)
            cb0 = await pg.evaluate("()=>localStorage.getItem('mi-caddie-combo')"); a = await st(); await reload(); r = await st()
            check(f"{nine['short']} 選了前後九組合，重新載入組合和球場都在", r['c'] == a['c'] and r['seg'] == a['seg'] and r['seg'] and cb0, (a, r, cb0))
            await pg.screenshot(path=O + "nine.png")
        # ② 模式、照片、球桿距離（揚昇的圖本身就是空拍，沒有照片鍵，用楊梅；球場簡圖版沒下載空拍圖就沒有照片鍵）
        await pick("楊梅"); await ok_()
        await pg.evaluate("()=>localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',ed:1,c:{}}))")   # 在「我的球袋」設的（tests/mybag.py）；桿弟只讀
        await pg.reload(); await pg.wait_for_timeout(1500)
        ph = await pg.evaluate("()=>{const b=[...document.querySelectorAll('.cad-map button')].find(x=>/^(照片|線圖)$/.test(x.textContent));if(b)b.click();return localStorage.getItem('mi-caddie-photo')}")
        await pg.wait_for_timeout(5500); a = await st(); await reload(); await pg.wait_for_timeout(5500); r = await st()
        check("規劃、我設定的距離、底圖照片開關，重新載入都在", r['m'].startswith('規劃') and r['ref'] == 'set' and r['ph'] == a['ph'] and (ph is not None or D.get('cm')) and r['c'] == '楊梅', (a, r))
        await pg.evaluate("()=>{const d=new Date();d.setDate(d.getDate()-1);const p=v=>String(v).padStart(2,'0');const k=d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate());const sv=JSON.parse(localStorage.getItem('mi-caddie'));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:new Date().toLocaleDateString('sv'),mode:'post',d:k,man:true,onc:false}));sessionStorage.setItem('mi-cad-past',k);setTimeout(()=>location.reload(),0)}"); await pg.wait_for_timeout(2500)
        a = await st(); await reload(); r = await st()
        check("補登（過去的一天），同一次開著重新載入還是那一天", __import__('re').match(r'(補登|過去) \d+/\d+$', r['m']) and r['m'] == a['m'], (a, r))
        await pg.click(".cad-mode"); await pg.click(".cad-sheet .md-pick[data-k=view]"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400)
        # ③ 隔天
        await pick("楊梅", "IN"); await ok_(); await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const y='2026-01-01';for(const k of ['mi-caddie-start','mi-caddie-combo']){const o=JSON.parse(localStorage.getItem(k)||'null');if(o){o.day=y;localStorage.setItem(k,JSON.stringify(o));}}const a=JSON.parse(localStorage.getItem('mi-caddie'));a[4]=y;localStorage.setItem('mi-caddie',JSON.stringify(a));}")
        await reload(); r = await st()
        check("隔天打開：球場照舊，洞回到上次開打的第 10 洞、不在球場＝規劃", r['c'] == '楊梅' and r['h'] == '10' and r['m'] == '規劃', r)
        # ④ 球場順序變了、同簡稱兩筆
        ys = IDX('揚昇')[0]; cid = DATA[ys]['layouts'][0]['cid']; d = await pg.evaluate("()=>new Date().toLocaleDateString('sv')")
        await pg.evaluate("([a])=>localStorage.setItem('mi-caddie',JSON.stringify(a))", [[(ys + 3) % len(DATA), 0, '揚昇', 4, d, cid, 5]]); await reload(); r = await st()
        check("存的索引不對（球場順序變了），照簡稱＋代碼找回揚昇第 5 洞", r['c'] == '揚昇' and r['h'] == '5', r)
        await pg.evaluate("([a])=>localStorage.setItem('mi-caddie',JSON.stringify(a))", [[(ys + 3) % len(DATA), 0, '揚昇', 4, d]]); await reload(); r = await st()
        check("舊格式（沒有代碼）索引不對，照簡稱找回揚昇", r['c'] == '揚昇', r)
        fs = IDX('第一')
        if len(fs) > 1:
            j = fs[-1]; L = DATA[j]['layouts'][0]
            await pg.evaluate("([a])=>localStorage.setItem('mi-caddie',JSON.stringify(a))", [[0, 0, '第一', 0, d, L['cid'], L['holes'][0]['h']]]); await reload()
            got = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie'))")
            check(f"兩筆「第一」：照代碼回到第 {j} 筆（{L['cid']}）", got[0] == j and str(got[5]) == str(L['cid']), got)
        # ⑤ 空間被測試紀錄塞滿
        await pick("揚昇"); await ok_()
        full = await pg.evaluate("()=>{localStorage.setItem('mi-caddie','0');const a=JSON.parse(localStorage.getItem('mi-caddie-log')||'[]');const pad='x'.repeat(400);let n=0;for(;;){for(let k=0;k<500;k++)a.push({t:new Date().toISOString(),ev:'gps',pad});try{localStorage.setItem('mi-caddie-log',JSON.stringify(a));n=a.length;}catch(e){a.splice(a.length-500);break;}}let k=0;for(let sz=1<<20;sz>=16;sz>>=1){for(;;){try{localStorage.setItem('__fill'+(k++),'y'.repeat(sz));}catch(e){break;}}}let ok=1;try{localStorage.setItem('__probe','z'.repeat(2000));localStorage.removeItem('__probe');}catch(e){ok=0;}return [n,ok]}")
        LH = next(C['short'] for C in DATA if len(C['short']) >= 8 and len(C['layouts']) == 1 and len(C['layouts'][0]['holes']) == 18)      # 簡稱比較長的球場：要存的字變多，空間滿了一定存不進去
        await pick(LH); await ok_(); r0 = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie'))[2]")
        n1 = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-log')||'[]').length"); await reload(); r = await st()
        check(f"空間滿了（測試紀錄 {full[0]} 筆、塞滿 {not full[1]}）換成 {LH}，存得進去、重新載入還在", full[1] == 0 and r0 == LH and r['c'] == LH, (full, r0, r))
        check(f"為了存設定只丟掉最舊的測試紀錄（剩 {n1} 筆，不是全部清掉）", 0 < n1 < full[0], (n1, full))
        await pg.evaluate("()=>Object.keys(localStorage).filter(k=>k.startsWith('__fill')).forEach(k=>localStorage.removeItem(k))")
        # 測試紀錄改成記憶體＋每 10 秒寫一次（2026-12-16 卡頓）：切換球桿距離後馬上重新載入，那一筆（ref）也要在
        LAST = "()=>{const a=JSON.parse(localStorage.getItem('mi-caddie-log')||'[]');return a.slice(-12).map(x=>x.ev+'@'+x.t)}"
        n0 = await pg.evaluate(LAST)
        await pg.evaluate("()=>localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',ed:1,c:{'8鐵':[125,0,1]}}))"); await pg.reload(); await pg.wait_for_timeout(1000)
        n_mid = await pg.evaluate(LAST)
        await pg.reload(); await pg.wait_for_timeout(1500)
        lg = await pg.evaluate(LAST)
        check("測試紀錄在重新載入前一定寫進去（有 ref）", any(x.startswith('ref@') for x in lg) and lg != n0, (n0, n_mid, lg))
        await pg.screenshot(path=O + "end.png")
        print("errs:", errs); check("沒有 JS 錯誤", not errs, errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
