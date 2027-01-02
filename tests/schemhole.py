# 示意洞（2026-12-19，使用者：缺資料的洞退化到最簡單的狀態，只有碼數也能規劃、上場能記）
# 全台每座球場現在都有位置（2026-12-20），所以測試自己做一座沒有位置的：拿皇家的球場檔，只留球場層級的行和計分卡（hole 行），
# 索引用正式的 course_index() 重算，網頁要球場檔、索引時由測試回答；data/ 和 reports/ 不動。
# (a) 沒有任何位置的球場：每一洞畫得出示意洞、有建議、寫「示意圖」，Par 3／4／5 各一
# (b) 正式模式假 GPS 走一洞：第一桿錨定、朝向、之後的桿畫在示意圖上、GPS 原值沒變、重新整理後錨定還在、燈號不是「不在此洞」
# (c) 補登、預覽：照樣記桿、記成績
# 用法：schemhole.py [dark|light] [寬度]（網頁伺服器埠用環境變數 MI_PORT，預設 8765）
import asyncio, json, sys, os, math
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; PORT = os.environ.get('MI_PORT', '8765')
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
sys.path.insert(0, R0 + 'src'); from report import coursedata as CDX
def nopos():
    """皇家只剩計分卡：回傳（球場檔文字, 索引那一筆, 整頁 HTML）"""
    import tempfile
    L, inh = [], False
    for l in open(R0 + 'data/course_model/皇家.txt', encoding='utf-8').read().splitlines():
        if l.startswith('hole '): inh = True; L += ['', l]
        elif not inh: L.append(l)
    txt = '\n'.join(L).rstrip() + '\n'
    with tempfile.TemporaryDirectory() as T:
        open(os.path.join(T, '皇家.txt'), 'w', encoding='utf-8').write(txt); CDX.MODEL_DIR = T; ix = CDX.course_index([])[0]
    assert all(h[3] == 0 for x in ix['L'] for h in x['h']), '索引應該每一洞都沒有位置'
    i0 = rep.index('const REPORT = ') + 15; R, n = json.JSONDecoder().raw_decode(rep[i0:]); k = [i for i, x in enumerate(R['cm']) if x['s'] == '皇家'][0]
    R['cm'][k] = ix; return txt, k, ix, rep[:i0] + json.dumps(R, ensure_ascii=False).replace('</', '<\\/') + rep[i0 + n:]
TXT, CI, IX, HTML = nopos(); HS = [{'par': h[1], 'yd': h[2]} for h in IX['L'][0]['h']]; T0 = IX['c']
async def fake(ctx):
    await ctx.route('**/reports/caddie.html*', lambda r: r.fulfill(body=HTML, content_type='text/html; charset=utf-8'))
    await ctx.route(lambda u: 'course_model/' in u and '皇家' in __import__('urllib.parse').parse.unquote(u), lambda r: r.fulfill(body=TXT, content_type='text/plain; charset=utf-8'))
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = os.environ.get('MI_OUT', '/tmp/golf_tests/') + f"schem_{SCH}{W}_"; ok = []; bad = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
    if not cond: bad.append(name)
def mv(q, de, dn): return [q[0] + dn / 111320, q[1] + de / (111320 * math.cos(math.radians(q[0])))]
def dist(a, b): return math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0])))
SETUP = "([ci,mode,i0])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.__cad_planadd='1';localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'皇家',i0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:mode,d,man:true}))}"
async def newpg(b, geo=None):
    ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"] if geo else [], geolocation={"latitude": geo[0], "longitude": geo[1], "accuracy": 5} if geo else None); await fake(ctx)
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    return ctx, pg, errs
async def start(pg, mode, hole=0):
    await pg.goto(f"http://localhost:{PORT}/reports/caddie.html"); await pg.wait_for_timeout(300)
    await pg.evaluate(SETUP, [CI, mode, hole]); await pg.reload(); await pg.wait_for_timeout(3500)
hud = "()=>[...document.querySelectorAll('.hud')].map(e=>e.textContent).join(' | ')"
HREC = "k=>{for(const key of ['mi-caddie-shots','mi-caddie-view','mi-caddie-post']){try{const o=JSON.parse(localStorage.getItem(key)||'null');if(!o)continue;if(o.holes&&o.holes[k])return o.holes[k];for(const v of Object.values(o)){if(v&&v.holes&&v.holes[k])return v.holes[k]}}catch(e){}}return {s:[]}}"
hrec = lambda pg, k="皇家|0|1": pg.evaluate(HREC, k)
async def shots(pg, k="皇家|0|1"): return (await hrec(pg, k)).get('s') or []
TODAY = __import__('datetime').date.today().isoformat(); AK = f'{TODAY}|皇家|0|1'
anchor = lambda pg: pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-anchor')||'{}')")
async def add(pg, club="H"):
    await pg.click(".cad-add"); await pg.wait_for_timeout(300)
    await pg.locator(f'.cad-sheet .clubs3 button[data-c="{club}"]').first.click(); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
async def score(pg, on, putts, steps):
    await pg.click(".cad-finb"); await pg.wait_for_timeout(500)
    nb = pg.locator(".cad-sheet .nums:not([data-f=pen])")
    if not await nb.nth(0).locator("button.on").count(): await nb.nth(0).locator(f'button:text-is("{on}")').first.click(); await pg.wait_for_timeout(200)
    await nb.nth(1).locator(f'button:text-is("{putts}")').click(); await pg.wait_for_timeout(200)
    await nb.nth(2).locator(f'button:text-is("{steps}")').click(); await pg.wait_for_timeout(200)
    await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(600)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # (a) 預覽：Par 3／4／5 各一洞（皇家第 3 洞 Par 3、第 1 洞 Par 4、第 2 洞 Par 5）
        ctx, pg, errs = await newpg(b)
        for name, hi in (("Par 4", 0), ("Par 5", 1), ("Par 3", 2)):
            await start(pg, 'view', hi); t = await pg.evaluate(hud); at = await pg.evaluate("()=>[...document.querySelectorAll('.cad-attr')].map(e=>e.textContent).join('')")
            par = int(HS[hi]['par']); check(f"預覽 {name}（第 {hi + 1} 洞）：Par {par}、碼數 {HS[hi]['yd']}", f"Par {par}" in (await pg.locator('.cad-hole').text_content()))
            check(f"預覽 {name}：有建議幾 ON", "建議" in t and "ON" in t, t[:60]); check(f"預覽 {name}：寫示意圖、沒有「只記 GPS」", "示意圖" in at and "只記 GPS" not in t and "圖未確認" not in t, at)
            check(f"預覽 {name}：有畫地形（島、樹）", await pg.locator(".cad-vec, svg").count() > 0 and await pg.evaluate("()=>!!document.querySelector('.cad-map canvas, .cad-terr, svg image, canvas')"))
            await pg.screenshot(path=O + f"a{par}.png")
        # (c) 預覽：記桿、記成績
        await start(pg, 'view', 0); await add(pg, "H"); s = await shots(pg); check("預覽：按＋記下一桿", len(s) == 1, len(s)); await add(pg, "H")
        check("預覽：記到第 2 桿、規劃沒有「記錄成績」（#487）", len(await shots(pg)) == 2 and await pg.locator(".cad-finb").is_hidden(), len(await shots(pg)))
        await ctx.close()
        # (c) 補登
        ctx, pg, errs2 = await newpg(b); await start(pg, 'post', 0); await add(pg, "H"); await add(pg, "H")
        n = await pg.evaluate("()=>JSON.stringify(Object.keys(localStorage).filter(k=>k.startsWith('mi-caddie')))"); s = await shots(pg); check("補登：按＋記下兩桿", len(s) == 2, n)
        await score(pg, 2, 2, 8); hh = await hrec(pg); check("補登：記成績完成（推桿 2）", hh.get('putts') == 2, {k: hh.get(k) for k in ('on', 'putts', 'steps')})
        await ctx.close(); errs += errs2
        # (b) 正式：假 GPS 走第 1 洞
        ctx, pg, errs3 = await newpg(b, T0); errs += errs3; await start(pg, 'live', 0)
        light = await pg.evaluate("()=>document.querySelector('.cad-here').textContent"); check("正式：還沒錨定，燈號不是「不在此洞」", "不在" not in light, light)
        await add(pg, "1W"); s = await shots(pg); a = await anchor(pg); a1 = a.get(AK)
        check("第一桿：錨定在第一桿的 GPS", bool(a1) and bool(s) and s[0].get('f') and dist([a1['la'], a1['lo']], s[0]['f'][:2]) < 1, a1)
        check("第一桿：朝向還沒定（還沒走出 30 碼）", a1 and a1.get('br') is None)
        check("第一桿：畫在發球台上（像素 365,650）", s and abs(s[0]['p'][0] - 365) <= 1 and abs(s[0]['p'][1] - 650) <= 1, s[0]['p'] if s else None)
        f1 = list(s[0]['f'][:2]); E = mv(T0, 80, 0)
        await ctx.set_geolocation({"latitude": E[0], "longitude": E[1], "accuracy": 5}); await pg.wait_for_timeout(3500)
        a1 = (await anchor(pg)).get(AK); check("走出 80 公尺：朝向定出來（東 90°）", a1 and a1.get('br') is not None and abs(a1['br'] - 90) <= 3, a1)
        t = await pg.evaluate(hud); light = await pg.evaluate("()=>document.querySelector('.cad-here').textContent"); print("  HUD:", t[:120], "| 燈:", light)
        check("走出去之後燈號不是「不在此洞」「不在球場」", "不在" not in light and "沒有" not in light, light)
        await add(pg, "H"); s = await shots(pg); await pg.screenshot(path=O + "b2.png")
        check("第二桿記下、GPS 原值沒變", len(s) == 2 and s[0]['f'][:2] == f1 and dist(s[1]['f'][:2], E) < 1.5, [x.get('f') for x in s])
        up = 80 / 0.9144 / (365 / 540)
        check("第一桿像素不變、第二桿畫在示意圖上（往上 80 公尺）", len(s) == 2 and abs(s[0]['p'][1] - 650) <= 1 and abs(s[1]['p'][0] - 365) <= 3 and abs(s[1]['p'][1] - (650 - up)) <= 3, [x['p'] for x in s])
        await pg.reload(); await pg.wait_for_timeout(3500)
        a2 = (await anchor(pg)).get(AK); s2 = await shots(pg)
        check("重新整理後錨定還在、朝向一樣", a2 == a1, a2); check("重新整理後每一桿的位置一樣", [x['p'] for x in s2] == [x['p'] for x in s], [x['p'] for x in s2])
        await pg.screenshot(path=O + "b3.png")
        # 繞路：人現在的定位跑去別的地方，只影響藍點，朝向不變；後面的桿離發球台更遠而且方向差 25° 以上，朝向由桿決定
        W1 = mv(T0, -200, 30); await ctx.set_geolocation({"latitude": W1[0], "longitude": W1[1], "accuracy": 5}); await pg.wait_for_timeout(3000)
        a3 = (await anchor(pg)).get(AK); check("定位繞去別處：朝向不變（桿才算）", a3 and a3['br'] == 90, a3)
        N1 = mv(T0, 60, 160); await ctx.set_geolocation({"latitude": N1[0], "longitude": N1[1], "accuracy": 5}); await pg.wait_for_timeout(3000)
        await add(pg, "H"); s3 = await shots(pg); a3 = (await anchor(pg)).get(AK)
        check("最遠的一桿定朝向（約北偏東 20°）", a3 and abs(a3['br'] - 20) <= 3, a3); check("GPS 原值沒變", len(s3) == 3 and s3[0]['f'][:2] == f1 and dist(s3[2]['f'][:2], N1) < 1.5)
        check("第三桿畫在發球台正上方偏右一點（朝向 20° 時 x 在 365 附近）", len(s3) == 3 and abs(s3[2]['p'][0] - 365) <= 3, [x['p'] for x in s3])
        await ctx.close()
        # 隔天不沿用：預先放昨天的錨定（和舊格式沒有日期的），今天第一桿要重新錨定
        ctx, pg, e4 = await newpg(b, T0); errs += e4; await pg.goto(f"http://localhost:{PORT}/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate(SETUP, [CI, 'live', 0]); await pg.evaluate("()=>localStorage.setItem('mi-caddie-anchor',JSON.stringify({'2020-01-01|皇家|0|1':{la:10,lo:10,br:200},'皇家|0|1':{la:11,lo:11,br:100}}))")
        await pg.reload(); await pg.wait_for_timeout(3500); await add(pg, "1W"); A = await anchor(pg); s = await shots(pg)
        check("隔天：今天的第一桿重新錨定（昨天、舊格式的不用、也不動）", A.get(AK) and abs(A[AK]['la'] - T0[0]) < 0.001 and A['2020-01-01|皇家|0|1']['br'] == 200 and A['皇家|0|1']['br'] == 100, A)
        check("隔天：第一桿在發球台", s and s[0]['p'] == [365, 650], s[0]['p'] if s else None)
        # 備份匯入：合併、手機上有的不刪
        m = await pg.evaluate("()=>{const f=MIBK.mergers['mi-caddie-anchor'];return f(JSON.stringify({a:{la:1,lo:1,br:90},b:{la:2,lo:2,br:null}}),JSON.stringify({a:{la:5,lo:5,br:10},b:{la:2,lo:2,br:30},c:{la:3,lo:3,br:0}}))}")
        m = json.loads(m); check("備份合併：手機上有的不刪、檔案新的加進來、沒定朝向的拿檔案的", set(m) == {'a', 'b', 'c'} and m['a']['br'] == 90 and m['b']['br'] == 30, m)
        await ctx.close()
        await b.close()
    print("errs:", errs); check("沒有 JS 錯誤", not errs)
    print(f"共檢查 {len(ok)} 項，" + ("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過：" + "、".join(bad)))
asyncio.run(main())
