# 圖錯了也要記得下來（使用者 2026-12-02）：正式模式下，人站的位置和畫的球洞對不起來時，按＋照樣記下這一桿（原始 GPS 一定存）、記成績照樣能完成、匯出匯入一桿都不少
# 情境：① 離這一洞 300 公尺（在圖框外）② 在別洞的球道上 ③ 離球場 3 公里 ④ 手機沒有 GPS（權限拒絕）
# 用法：wrongmap.py [dark|light] [寬度]
import asyncio, json, sys, os, math, subprocess, glob
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
HS = sec['data'][CI]['layouts'][0]['holes']
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def mv(q, de, dn): return q[0] + dn / 111320, q[1] + de / (111320 * math.cos(math.radians(q[0])))
def dist(a, b): return math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0])))
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/wrong_{SCH}{W}_"; ok = []; bad = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
    if not cond: bad.append(name)
async def main():
    H1 = HS[0]; tee = ll(H1, H1['tee'])
    G = [("離這一洞 300 公尺（圖框外）", mv(tee, -300, -120)), ("在別洞（第 8 洞）的球道上", ll(HS[7], [(HS[7]['tee'][0] + HS[7]['pin'][0]) / 2, (HS[7]['tee'][1] + HS[7]['pin'][1]) / 2])), ("離球場 3 公里", mv(tee, 3000, 1500))]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": G[0][1][0], "longitude": G[0][1][1], "accuracy": 5})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(4000)
        st = lambda: pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}')")
        sh = lambda: pg.evaluate("()=>((JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}').holes||{})['楊梅|0|1']||{s:[]}).s")
        for i, (name, g) in enumerate(G):
            await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
            light = await pg.evaluate("()=>{const e=document.querySelector('.cad-here');return [e.className,e.textContent]}")
            await pg.click(".cad-add"); await pg.wait_for_timeout(500)
            s = await sh()
            check(f"{name}：按＋立刻記下", len(s) == i + 1, light)
            z = s[-1] if s else {}
            f = z.get('f')
            check(f"{name}：原始 GPS 存下來（差 {dist(f, g):.1f} 公尺）" if f else f"{name}：原始 GPS 存下來", bool(f) and dist(f, g) < 1.5)
            check(f"{name}：沒有改成估的位置", not z.get('est'))
            check(f"{name}：面板有確認鈕", await pg.locator(".cad-sheet .finbar .ok").count() == 1)
            await pg.screenshot(path=O + f"{i + 1}.png")
            await pg.locator('.cad-sheet .clubs3 button[data-c="H"]').first.click(); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
            s = await sh()
            check(f"{name}：確認後還在、球桿是 H", len(s) == i + 1 and s[-1]['c'] == '鐵木桿' and not s[-1].get('tc'), [x.get('c') for x in s])
        # ④ 沒有 GPS
        await ctx.clear_permissions(); await ctx.set_geolocation(None); await pg.reload(); await pg.wait_for_timeout(3500)
        n0 = len(await sh())
        await pg.click(".cad-add"); await pg.wait_for_timeout(600)
        s = await sh()
        check("手機沒有 GPS：按＋照樣記下", len(s) == n0 + 1, [x.get('c') for x in s])
        if await pg.locator(".cad-sheet .finbar .ok").count(): await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        check("手機沒有 GPS：確認後還在", len(await sh()) == n0 + 1)
        await pg.screenshot(path=O + "4nogps.png")
        # 記成績
        await pg.click(".cad-finb"); await pg.wait_for_timeout(500)
        on = len(await sh())
        nb = pg.locator(".cad-sheet .nums")
        if not await nb.nth(0).locator("button.on").count(): await nb.nth(0).locator(f'button:text-is("{on}")').first.click(); await pg.wait_for_timeout(200)
        await nb.nth(1).locator('button:text-is("2")').click(); await pg.wait_for_timeout(200)
        await nb.nth(2).locator('button:text-is("3")').click(); await pg.wait_for_timeout(200)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(600)
        o = await st(); hh = o['holes']['楊梅|0|1']
        check("記成績完成（推桿 2）", hh.get('putts') == 2, {k: hh.get(k) for k in ('on', 'putts', 'steps')})
        await pg.screenshot(path=O + "5score.png")
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    # 匯出 → 匯入：四桿都在，三桿的位置就是當時的 GPS
    tmp = "/tmp/wrongmap_log.json"; json.dump({"app": "mi-caddie-log", "ver": 1, "day": o, "days": {}, "post": {}, "cids": {}}, open(tmp, "w"), ensure_ascii=False)
    r = subprocess.run(['python3', R0 + 'src/ingest_caddie.py', tmp], capture_output=True, text=True); print(r.stdout.strip()[-300:], r.stderr.strip()[-300:])
    out = json.load(open(R0 + f"data/raw/caddie/{o['day']}_楊梅.json")); z = out['holes'].get(f"{HS[0].get('cid', '032570')}_1") or next(iter(out['holes'].values()), {})
    ss = z.get('shots', [])
    check("匯入：四桿都在", len(ss) == 4, len(ss)); check("匯入：沒有 GPS 那一桿標成不是 GPS（pos=map）", len(ss) == 4 and ss[3].get('pos') != 'gps', ss[3] if len(ss) == 4 else None)
    for i, (name, g) in enumerate(G):
        if i < len(ss) and ss[i].get('lat') is not None: check(f"匯入：{name} 的位置就是當時的 GPS（差 {dist((ss[i]['lat'], ss[i]['lon']), g):.1f} 公尺）", dist((ss[i]['lat'], ss[i]['lon']), g) < 1.5)
        else: check(f"匯入：{name} 有位置", False, ss[i] if i < len(ss) else None)
    check("匯入：推桿 2", z.get('putts') == 2, z.get('putts'))
    subprocess.run(['git', '-C', R0, 'checkout', '-q', 'data/raw/caddie'])
    for f in glob.glob(R0 + 'data/raw/caddie/*'):
        if subprocess.run(['git', '-C', R0, 'ls-files', '--error-unmatch', f], capture_output=True).returncode: os.remove(f)
    print(f"共檢查 {len(ok)} 項，" + ("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過：" + "、".join(bad)))
asyncio.run(main())
