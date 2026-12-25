# 距離弧線（使用者 2026-12-20）：以球現在的位置為中心，用自己的球桿平常距離畫 2–3 條細弧＋小標籤，只畫在走廊裡、不超過旗桿、在黃色規劃線下面
# (a) 規劃（長按放一個點）：揚昇、楊梅、皇家（示意洞）各一洞，發球台／球道中間／離旗桿 80 碼，檢查弧線數、標籤、不超過旗桿、近旗桿沒有弧
# (b) 正式模式假 GPS：揚昇一洞站在發球台／球道中間／近果嶺
# (c) 關掉（localStorage.__cad_arcs="0"）沒有弧線
# 截圖：/tmp/golf_tests/arcs_<主題><寬度>_*.png
# 用法：[MI_PORT=8860] python3 tests/arcs.py [dark|light] [寬度]
import asyncio, json, sys, os, math
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; PORT = os.environ.get('MI_PORT', '8765')
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = cadlib.fill(D); sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
HT = int(os.environ.get('MI_H', '800')); O = f"/tmp/golf_tests/arcs_{SCH}{W}_"; ok = []
os.makedirs("/tmp/golf_tests", exist_ok=True)
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def along(H, f):
    P = H.get('path') or [H['tee'], H['pin']]; seg = [math.dist(P[i], P[i + 1]) for i in range(len(P) - 1)]; L = sum(seg) * f
    for i, s in enumerate(seg):
        if L <= s or i == len(seg) - 1:
            t = min(1, L / s if s else 0); return [P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t]
        L -= s
def toPin(H, p): return math.hypot(p[0] - H['pin'][0], p[1] - H['pin'][1]) * H['k']
def courseHole(short):
    ci = [i for i, c in enumerate(sec['data']) if c['short'] == short][0]; hs = sec['data'][ci]['layouts'][0]['holes']
    n = max(range(len(hs)), key=lambda i: hs[i]['yd'] or 0); return ci, n, hs[n]
def frac_for(H, yd_left):
    L = H['yd'] or 300; return max(0, min(1, 1 - yd_left / L))
SETUP = "([ci,short,hi,mode,geo])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-theme-cad','__T__');localStorage.setItem('mi-caddie',JSON.stringify([ci,0,short,hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:mode,d,man:true}));if(geo){localStorage.setItem('mi-gps-ok','1')}}"
GEO = """(() => { const G = window.__geo = { lat: %f, lon: %f };
  const mk = () => ({ coords: { latitude: G.lat, longitude: G.lon, accuracy: 4, altitude: null, speed: null, heading: null, altitudeAccuracy: null }, timestamp: Date.now() });
  const geo = { watchPosition(f) { const id = setInterval(() => f(mk()), 1000); setTimeout(() => f(mk()), 30); return id; }, clearWatch(id) { clearInterval(id); }, getCurrentPosition(f) { setTimeout(() => f(mk()), 20); } };
  Object.defineProperty(navigator, 'geolocation', { value: geo, configurable: true }); })();"""
SETUP = SETUP.replace("__T__", SCH)
INFO = "()=>({arcs:[...document.querySelectorAll('svg .cad-arc')].filter(e=>e.style.display!=='none').length,labs:[...document.querySelectorAll('.cad-tag.ar')].map(e=>({t:e.textContent,vis:e.style.visibility!=='hidden'&&e.offsetWidth>0})),gap:(()=>{const pl=document.querySelector('svg .cad-plan');const sv=document.querySelector('.cad-map > svg');if(!pl||!sv)return null;const k=sv.getScreenCTM().a,R=pl.getAttribute('points').trim().split(' ').map(z=>z.split(',').map(Number));let mn=1e9;document.querySelectorAll('svg .cad-arc').forEach(a=>{if(a.style.display==='none')return;a.getAttribute('points').trim().split(' ').map(z=>z.split(',').map(Number)).forEach(q=>{for(let i=0;i<R.length-1;i++){const [A,B]=[R[i],R[i+1]],vx=B[0]-A[0],vy=B[1]-A[1],l=vx*vx+vy*vy||1,t=Math.max(0,Math.min(1,((q[0]-A[0])*vx+(q[1]-A[1])*vy)/l));mn=Math.min(mn,Math.hypot(q[0]-A[0]-t*vx,q[1]-A[1]-t*vy)*k)}})});return mn})(),pieces:document.querySelectorAll('svg .cad-arc').length})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        async def newctx(geo=None, init=None):
            ctx = await b.new_context(viewport={"width": W, "height": HT}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": geo[0], "longitude": geo[1], "accuracy": 5} if geo else None)
            if init: await ctx.add_init_script(init)
            pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load" not in m.text else None)
            return ctx, pg
        async def start(pg, ci, short, hi, mode, geo=False, off=False):
            await pg.goto(f"http://localhost:{PORT}/reports/caddie.html"); await pg.wait_for_timeout(300)
            await pg.evaluate(SETUP, [ci, short, hi, mode, geo])
            if off: await pg.evaluate("localStorage.__cad_arcs='0'")
            await pg.reload(); await pg.wait_for_timeout(3500)
        async def longpress(pg, pt):
            xy = await pg.evaluate("""p=>{const s=document.querySelector('.cad-map > svg');const q=s.createSVGPoint();q.x=p[0];q.y=p[1];const m=q.matrixTransform(s.getScreenCTM());return [m.x,m.y]}""", pt)
            await pg.mouse.move(xy[0], xy[1]); await pg.mouse.down(); await pg.wait_for_timeout(700); await pg.mouse.up(); await pg.wait_for_timeout(900)
        for short in ['揚昇', '楊梅', '皇家']:
            ci, hi, H = courseHole(short); sch = bool(H.get('sch'))
            ctx, pg = await newctx()
            await start(pg, ci, short, hi, 'view')
            for name, left in [('tee', None), ('mid', 0.5), ('near', 80)]:
                if name == 'tee': pt = H['tee']
                elif name == 'mid': pt = along(H, 0.5)
                else: pt = along(H, frac_for(H, left))
                if name != 'tee': await longpress(pg, pt)
                await pg.wait_for_timeout(300)
                r = await pg.evaluate(INFO); dp = toPin(H, pt) if name != 'tee' else toPin(H, H['tee'])
                vals = [int(x['t'].split()[-1]) for x in r['labs']]
                tag = f"{short}{'(示意)' if sch else ''} {name} 離旗桿約 {dp:.0f}"
                if name == 'near': check(f"{tag}：沒有弧線", r['arcs'] == 0 or all(v <= dp - 10 for v in vals), r)
                else: check(f"{tag}：有弧線（{r['arcs']} 段）", r['arcs'] >= 1, r)
                check(f"{tag}：最多 3 種距離、標籤不超過旗桿 {dp - 10:.0f}", len(set(vals)) <= 3 and all(v <= dp - 10 + 1 for v in vals), (vals, r['arcs']))
                check(f"{tag}：標籤是 10 的倍數、離黃線至少 6 px（{r['gap']}）", all(v % 10 == 0 for v in vals) and (r['gap'] is None or r['gap'] >= 6), r)
                check(f"{tag}：有弧就有看得到的標籤（標籤放不下只拿掉那一端，弧照畫）", (sum(1 for x in r['labs'] if x['vis']) > 0) == (r['arcs'] > 0), r)
                await pg.screenshot(path=f"{O}{short}_{name}.png")
            await ctx.close()
        # (b) 正式模式假 GPS
        ci, hi, H = courseHole('揚昇')
        for name, f in [('tee', 0.0), ('mid', 0.45), ('near', 0.88)]:
            g = ll(H, along(H, f)); ctx, pg = await newctx(g, GEO % g)
            await start(pg, ci, '揚昇', hi, 'live', geo=True); await pg.wait_for_timeout(2000)
            if f: check(f"GPS 揚昇 {name}：還沒記桿、人不在發球台，弧線從發球台畫、有「重新規劃」（2026-12-25）", await pg.locator('.rplan').count() == 1); await pg.click('.rplan'); await pg.wait_for_timeout(600)   # 自己按了才從人站的地方
            r = await pg.evaluate(INFO); dp = toPin(H, along(H, f))
            vals = [int(x['t'].split()[-1]) for x in r['labs']]
            check(f"GPS 揚昇 {name} 離旗桿約 {dp:.0f}：弧線 {r['arcs']}，標籤 {vals} 不超過旗桿", len(set(vals)) <= 3 and all(v <= dp - 10 + 1 for v in vals) and (r['arcs'] >= 1 if dp > 120 else True), r)
            await pg.screenshot(path=f"{O}gps_{name}.png")
            if name == 'mid':
                PAN = """()=>{const s=document.querySelector('.cad-map > svg');const a=[...document.querySelectorAll('.cad-tag.ar')].filter(e=>e.style.visibility!=='hidden'&&e.offsetWidth);if(!a.length)return null;const e=a[0],b=e.getBoundingClientRect(),q=s.createSVGPoint();q.x=(b.left+b.right)/2;q.y=(b.top+b.bottom)/2;const u=q.matrixTransform(s.getScreenCTM().inverse());return {e:[(b.left+b.right)/2,(b.top+b.bottom)/2],u:[u.x,u.y]}}"""
                MV = """(u)=>{const s=document.querySelector('.cad-map > svg');const e=[...document.querySelectorAll('.cad-tag.ar')].filter(e=>e.style.visibility!=='hidden'&&e.offsetWidth)[0];const b=e.getBoundingClientRect(),q=s.createSVGPoint();q.x=u[0];q.y=u[1];const m=q.matrixTransform(s.getScreenCTM());return [m.x-(b.left+b.right)/2,m.y-(b.top+b.bottom)/2]}"""
                p0 = await pg.evaluate(PAN); mb = await pg.evaluate("()=>{const b=document.querySelector('.cad-map').getBoundingClientRect();return [b.left+b.width*0.35,b.top+b.height*0.7]}")
                await pg.mouse.move(*mb); await pg.mouse.down(); await pg.mouse.move(mb[0] + 20, mb[1] - 30, steps=4); await pg.mouse.move(mb[0] + 40, mb[1] - 60, steps=4); await pg.wait_for_timeout(100)
                d = await pg.evaluate(MV, p0['u']) if p0 else None
                await pg.screenshot(path=f"{O}gps_pan.png"); await pg.mouse.up()
                check(f"拖地圖時弧線的數字跟著地圖走（差 {d}）", d is not None and abs(d[0]) < 2 and abs(d[1]) < 2, d)
            await ctx.close()
        # (c) 關掉
        ctx, pg = await newctx(); await start(pg, ci, '揚昇', hi, 'view', off=True)
        r = await pg.evaluate(INFO); check("(c) __cad_arcs=0：沒有弧線", r['arcs'] == 0 and not r['labs'], r); await ctx.close()
        check("沒有 JS 錯誤", not errs, errs[:3]); await b.close()
    print(f"{sum(ok)}/{len(ok)} 通過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
