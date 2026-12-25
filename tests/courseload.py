# 桿弟讀球場檔沒有回應（2026-12-25 上場：停在「讀取球場…」，只能把 App 滑掉；docs/2026-12/2026-12-25_桿弟卡在讀取球場.md）
# A. 手機的存檔（IndexedDB mi-course）一直沒回應 → 幾秒內改從網路讀到　B. 網路第一次沒回應 → 自己放棄再抓　C. 網路第一次沒回應、切出去再回來 → 馬上重抓
# D. 兩邊都沒回應時按＋兩桿、記「果嶺」→ 讀到之後每一點都在真的 GPS 位置上　E. 上一版已經記歪的果嶺（圖框是暫時的）→ 打開就自己修好；自己拖過的點也換回來
# F. 打到一半手機轉橫再轉回來（整頁重畫）→ 球場還在、位置不動、接著記的桿也對
# 用法：[CAD_URL=http://127.0.0.1:埠/reports/caddie.html] python3 tests/courseload.py　約 1 分鐘
import asyncio, json, os, re, math, sys
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
URL = os.environ.get("CAD_URL") or "http://localhost:8765/reports/caddie.html"
src = open(R + 'tests/gpswait.py', encoding='utf-8').read(); GEO = src.split('GEO = """', 1)[1].split('"""', 1)[0]
C = '南寶'; hs = re.split(r'\n(?=hole )', open(R + f'data/course_model/{C}.txt', encoding='utf-8').read())[1:]
h1 = [h for h in hs if re.match(r'hole 1\b.*nine=A\b', h)][0]; pt = lambda k: [float(v) for v in re.search(rf'\n{k}[^|]*\|\s*([\d.]+),([\d.]+)', h1).groups()]
tee, pin = pt('tee'), pt('pin'); at = lambda f: [tee[i] + (pin[i] - tee[i]) * f for i in (0, 1)]
IDB = "IDBFactory.prototype.open=(o=>function(n,v){return n==='mi-course'&&localStorage.__idb?{}:o.call(this,n,v)})(IDBFactory.prototype.open);"
NET = "window.fetch=(f=>(u,x)=>{if(!/course_model/.test(String(u))||(localStorage.__net!=='all'&&!decodeURIComponent(String(u)).includes('南寶')))return f(u,x);window.__n=(window.__n||0)+1;const k=localStorage.__net;if(k==='all'||(k==='1'&&window.__n===1))return new Promise((ok,no)=>{x&&x.signal&&x.signal.addEventListener('abort',()=>no(new Error('abort')))});return f(u,x)})(window.fetch);"
ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
STUCK = "document.body.innerText.includes('讀取球場')"
VIS = "v=>{Object.defineProperty(document,'visibilityState',{value:v,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"
def yd(a, b): return math.hypot((a[0] - b[0]) * 110540, (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0]))) / 0.9144
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        async def start(flags):
            ctx = await b.new_context(viewport={'width': 393, 'height': 800}, device_scale_factor=2, timezone_id='Asia/Taipei', permissions=['geolocation'])
            await ctx.add_init_script(GEO % (tee[0], tee[1], 'ok')); await ctx.add_init_script("if(!localStorage.__set){localStorage.__set=1;Object.assign(localStorage,%s)}" % json.dumps(flags) + IDB + NET)
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(1200); await pg.get_by_role('button', name='上場記錄').first.click(); await pg.wait_for_timeout(500)
            return ctx, pg
        async def until(pg, sec):
            for i in range(int(sec * 4)):
                if not await pg.evaluate(STUCK) and await pg.evaluate("s=>CD.loaded(s)", C): return i / 4
                await pg.wait_for_timeout(250)
            return None
        ctx, pg = await start({'__idb': '1'}); t = await until(pg, 8); check("A. 手機的存檔沒回應：改從網路讀到", t is not None, t); await ctx.close()
        ctx, pg = await start({'__net': '1'}); t = await until(pg, 18); check("B. 網路第一次沒回應：自己再抓", t is not None, t); await ctx.close()
        ctx, pg = await start({'__net': '1'}); await pg.wait_for_timeout(2500); await pg.evaluate(VIS, 'hidden'); await pg.evaluate(VIS, 'visible'); t = await until(pg, 4); check("C. 切出去再回來：馬上重抓", t is not None, t); await ctx.close()
        # D
        ctx, pg = await start({'__net': 'all', '__idb': '1'}); await pg.wait_for_timeout(500)
        if await pg.locator('.md-crow').count(): await pg.locator('.md-crow').first.click(); await pg.wait_for_timeout(600)
        check("D. 還在讀取", await pg.evaluate(STUCK)); G = [tee, at(.55), at(.97)]
        for i, g in enumerate(G):
            await pg.evaluate("([a,b])=>{__geo.lat=a;__geo.lon=b}", g); await pg.wait_for_timeout(1600)
            await pg.locator('button:visible', has_text=f'第 {i + 1} 桿').first.click(); await pg.wait_for_timeout(500)
            if i == 2: await pg.locator('.cad-sheet button:visible', has_text='果嶺').first.click(); await pg.wait_for_timeout(200)
            await pg.locator('.cad-sheet button:visible', has_text='確認').last.click(); await pg.wait_for_timeout(400)
        if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + 'stuck.png')
        POS = """()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')),d=o.holes?o:Object.values(o)[0],k=Object.keys(d.holes)[0],r=d.holes[k],[s,j,h]=k.split('|');
          return {k,ld:!CD.loaded(s),r,ll:null,cid:j,h}}"""
        await pg.evaluate("()=>{localStorage.removeItem('__net');localStorage.removeItem('__idb');dispatchEvent(new Event('online'))}")
        t = await until(pg, 14); check("D. 恢復之後自己讀到", t is not None, t); await pg.wait_for_timeout(600)
        X = await pg.evaluate(POS); print('   ', X['k'], 'n', len(X['r']['s']))
        H = await pg.evaluate("""async([s,j,h])=>{const t=await (await fetch('../data/course_model/'+encodeURIComponent(s)+'.txt')).text(),c=CD.toCaddie(CD.parse(t)).course;return c.layouts[+j].holes.find(x=>String(x.h)===h).ll}""", [C, X['cid'], X['h']])
        def geo(q): a = H; x, y = q[0] - a[4], q[1] - a[7]; d = a[2] * a[6] - a[3] * a[5]; return [a[0] + (-a[5] * x + a[2] * y) / d, a[1] + (a[6] * x - a[3] * y) / d]
        P = [z['p'] for z in X['r']['s']] + [(X['r'].get('pp') or {}).get('p', [0, 0])]; D = [round(yd(geo(q), g), 1) for q, g in zip(P, G)]
        check("D. 兩桿和果嶺都在真的位置上（差幾碼）", len(P) == 3 and max(D) < 3, D)
        if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + 'loaded.png')
        # E. 上一版留下的：果嶺還是暫時的圖框；第 2 桿是自己拖的（沒有 GPS 可以算）
        await pg.evaluate("""([s,g2,g3])=>{const x=REPORT.cm.find(q=>q.s===s),a=CD.holder(x).layouts[0].holes[0].ll,px=g=>{const q=CD.px(a,g[0],g[1]);return [Math.round(q[0]),Math.round(q[1])]},fr=a.slice(2).map(v=>Math.round(v)).join(':');
          const o=JSON.parse(localStorage.getItem('mi-caddie-shots')),d=o.holes?o:Object.values(o)[0],r=Object.values(d.holes)[0];r.pp.p=px(g3);r.pp.fr=fr;delete r.pp.pg;Object.assign(r.s[1],{p:px(g2),fr,mv:1});localStorage.setItem('mi-caddie-shots',JSON.stringify(o))}""", [C, G[1], G[2]])
        await pg.reload(); await until(pg, 8); await pg.wait_for_timeout(800)
        X = await pg.evaluate(POS); P = [z['p'] for z in X['r']['s']] + [X['r']['pp']['p']]; D = [round(yd(geo(q), g), 1) for q, g in zip(P, G)]
        check("E. 已經記歪的果嶺、拖過的點自己修好（差幾碼）", max(D) < 6, D)
        if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + 'fixed.png')
        # F. 打到一半手機轉橫、再轉回來（寬度變了整頁重畫）：球場不能變回還沒讀到
        for i, (w, hh) in enumerate([(800, 393), (393, 800), (800, 393), (393, 800)]):
            await pg.set_viewport_size({'width': w, 'height': hh}); await pg.wait_for_timeout(900)
            st = await pg.evaluate(STUCK); check(f"F. 轉{'橫' if w > hh else '直'}：球場還在", not st)
        X = await pg.evaluate(POS); P = [z['p'] for z in X['r']['s']] + [X['r']['pp']['p']]; D = [round(yd(geo(q), g), 1) for q, g in zip(P, G)]; check("F. 桿和果嶺沒有動（差幾碼）", max(D) < 6, D)
        await pg.evaluate("([a,b])=>{__geo.lat=a;__geo.lon=b}", at(.8)); await pg.wait_for_timeout(1500); await pg.locator('button:visible', has_text='第 3 桿').first.click(); await pg.wait_for_timeout(500); await pg.locator('.cad-sheet button:visible', has_text='確認').last.click(); await pg.wait_for_timeout(400)
        X = await pg.evaluate(POS); d3 = round(yd(geo(X['r']['s'][-1]['p']), at(.8)), 1); check("F. 轉回來之後記的桿位置對", len(X['r']['s']) == 3 and d3 < 3, d3)
        if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + 'rot.png')
        check("沒有錯誤", not errs, errs[:3]); await b.close()
    print("ALL OK" if all(ok) else "FAILED"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
