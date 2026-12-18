# 整場重演（2026-12-01 楊梅 18 洞的真實 GPS 與球桿）：照上場的流程一桿一桿做，最後匯出→匯入→和原始成績逐洞比對
# 流程（每一桿）：看規劃 → 打完人還在原地按＋（選從哪裡打、這一桿的結果、球桿）→ 坐球車：上一桿碼數慢慢出來、規劃不動
#   → 車開到球附近按「重新規劃」→ 走路找球：離旗桿慢慢接近 → 到球邊再按「重新規劃」→ 打
# 每洞打完走上果嶺按「記錄成績」：幾 ON（自動）→ 推桿 → 第一推幾步 → 完成；下一洞手動換
# 另外插入一次「第 5 洞第 2 桿打進水裡」，檢查罰桿記在那一桿、匯入後變成下一桿的球位 W
# 用法：fullround.py [dark|light] [寬度]　約 10 分鐘
import asyncio, json, sys, os, math, re, subprocess, glob
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
ABR = D['abbr']; HS = sec['data'][CI]['layouts'][0]['holes']
def p2l(H, q):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = q; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
SRC = json.loads(subprocess.run(['git', '-C', R0, 'show', 'HEAD:data/raw/caddie/2026-12-01_楊梅.json'], capture_output=True, text=True).stdout)
ORDER = sorted(SRC['holes'], key=lambda k: SRC['holes'][k]['shots'][0]['t'])
if os.environ.get('ONLY'): ORDER = [k for k in ORDER if k.endswith('_' + os.environ['ONLY'])]
HZ = {('032570_5', 1): 'W'}          # 插入：第 5 洞第 2 桿下水
O = f"/tmp/golf_tests/full_{SCH}{W}_"; ok = []; bad = []
def check(name, cond, extra=""):
    ok.append(bool(cond))
    if not cond: bad.append(name); print("BAD", name, extra)
def mixll(a, b, t, side=0.0):
    la = a[0] + (b[0] - a[0]) * t; lo = a[1] + (b[1] - a[1]) * t
    if side: dla, dlo = b[0] - a[0], b[1] - a[1]; n = math.hypot(dla, dlo) or 1; la += -dlo / n * side; lo += dla / n * side      # 往旁邊（車道）偏
    return la, lo
num = lambda s: int(re.sub(r'\D', '', s or '') or 0)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); s0 = SRC['holes'][ORDER[0]]['shots'][0]
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": s0['lat'], "longitude": s0['lon'], "accuracy": 5})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,hi])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI, int(ORDER[0].split('_')[1]) - 1])
        await pg.reload(); await pg.wait_for_timeout(3500)
        geo = lambda q: ctx.set_geolocation({"latitude": q[0], "longitude": q[1], "accuracy": 5})
        tl = lambda: pg.evaluate("()=>{const e=document.querySelector('.hud.tl b');return e?e.textContent:''}")
        seg = lambda: pg.evaluate("()=>{const e=document.querySelector('.cad-map svg text.cad-seg.live');return e?e.textContent:''}")
        plan = lambda: pg.evaluate("()=>[...document.querySelectorAll('.hud.br .r.plan')].map(e=>e.innerText.replace(/\\s+/g,' ')).join(' / ')")
        hole = lambda: pg.evaluate("()=>document.querySelector('.cad-hole .hn b').textContent")
        light = lambda: pg.evaluate("()=>document.querySelector('.cad-here').classList.contains('live')")
        for hn_i, key in enumerate(ORDER):
            nb0 = len(bad); H = SRC['holes'][key]; hnum = int(key.split('_')[1]); S = H['shots']
            if hn_i: await pg.locator(".cad-step.nx, button:has-text('下一洞')").first.click(); await pg.wait_for_timeout(700)
            check(f"{hnum} 洞：手動換到這一洞", str(hnum) == await hole(), await hole())
            await geo((S[0]['lat'], S[0]['lon'])); await pg.wait_for_timeout(1500)
            check(f"{hnum} 洞：在發球台定位燈綠", await light())
            for i, s in enumerate(S):
                here = (s['lat'], s['lon'])
                # 打完，人還在原地，按＋
                await pg.click(".cad-add"); await pg.wait_for_timeout(350)
                if s.get('lie') in ('T', 'F', 'R', 'B') and await pg.locator(f'.cad-sheet .lies:not(.p2) button[data-l="{s["lie"]}"]').count():
                    if 'on' not in (await pg.locator(f'.cad-sheet .lies:not(.p2) button[data-l="{s["lie"]}"]').get_attribute('class') or ''):
                        await pg.locator(f'.cad-sheet .lies:not(.p2) button[data-l="{s["lie"]}"]').click(); await pg.wait_for_timeout(150)
                r0 = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .lies.p2 button')].map(b=>b.textContent+(b.classList.contains('on')?'*':''))")
                check(f"{hnum} 洞第 {i+1} 桿：結果預設「正常」", r0[:1] == ['正常*'] and r0[1:] == ['下水 +1', 'OB +1', 'OB +2'], r0)
                hz = HZ.get((key, i))
                if hz: await pg.locator(f'.cad-sheet .lies.p2 button[data-l="{hz}"]').click(); await pg.wait_for_timeout(150); await pg.screenshot(path=O + f"{hnum}_{i+1}_hz.png")
                cb = pg.locator(f'.cad-sheet .clubs3 button[data-c="{ABR[s["club"]]}"]').first
                if 'on' not in (await cb.get_attribute('class') or ''): await cb.click(); await pg.wait_for_timeout(150)
                check(f"{hnum} 洞第 {i+1} 桿：球桿選好、確認鈕在閃", await pg.locator(".cad-sheet .clubs3 button.on").get_attribute('data-c') == ABR[s["club"]] and await pg.locator(".cad-sheet .finbar .ok.need").count() == 1)
                await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(350)
                check(f"{hnum} 洞第 {i+1} 桿：按確認面板關掉", await pg.locator(".cad-sheet .clubs3").count() == 0)
                if hnum == 13 and i == 0: await pg.screenshot(path=O + "13_1_after.png")
                p0 = await plan()
                info = await pg.evaluate("()=>({done:document.querySelectorAll('.hud.br .r.done').length, hd:(document.querySelector('.hud.br .hd')||{}).textContent||'', ell:document.querySelectorAll('.cad-map > svg ellipse').length/2, rows:document.querySelectorAll('.hud.br .r.plan').length, lb:document.querySelectorAll('.hud.br .lb').length})")
                check(f"{hnum} 洞第 {i+1} 桿：右下列出已打的 {i+1} 桿", info['done'] == i + 1, info)
                check(f"{hnum} 洞第 {i+1} 桿：右下最上面只寫「建議 N ON」", re.fullmatch(r'建議 \d+ ON', info['hd'] or '') is not None and not info['lb'], info)
                check(f"{hnum} 洞第 {i+1} 桿：剛打的那一桿和上果嶺那一桿不畫橢圓", info['ell'] <= max(0, info['rows'] - 1), info)
                nxt = (S[i + 1]['lat'], S[i + 1]['lon']) if i + 1 < len(S) else None
                if not nxt: break
                # 坐球車（走在旁邊的車道）：上一桿碼數慢慢變大、規劃不動
                sg, pl = [], []
                for t in (0.35, 0.65, 0.85):
                    await geo(mixll(here, nxt, t, 0.00012)); await pg.wait_for_timeout(1300); sg.append(num(await seg())); pl.append(await plan())
                    if os.environ.get('DBG'): print('   t', t, await seg(), await tl(), await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg text.cad-seg')].map(e=>e.textContent+(e.classList.contains('live')?'*':''))"), await light())
                if not hz: check(f"{hnum} 洞第 {i+1} 桿：坐車時上一桿碼數變大", 0 < sg[0] < sg[1] < sg[2], sg)
                check(f"{hnum} 洞第 {i+1} 桿：坐車時規劃不動", all(x == p0 for x in pl), (p0, pl))
                if hnum == 13 and i == 1: await pg.screenshot(path=O + "13_2_cart.png")
                # 車到球附近：按重新規劃
                rb = pg.locator('.hud.br .rplan')
                check(f"{hnum} 洞第 {i+1} 桿：車上有重新規劃", await rb.count() == 1)
                if await rb.count(): await rb.click(); await pg.wait_for_timeout(400)
                pc = await plan()
                if hnum == 13 and i == 1: await pg.screenshot(path=O + "13_2_replan_cart.png")
                # 走路找球：離旗桿慢慢接近（看左上）
                d1 = num(await tl()); await geo(mixll(here, nxt, 0.95)); await pg.wait_for_timeout(1100); d2 = num(await tl())
                await geo(nxt); await pg.wait_for_timeout(1100); d3 = num(await tl())
                check(f"{hnum} 洞第 {i+1} 桿：走路時規劃還是車上那份", (await plan()) == pc)
                # 到球邊再按一次
                if await rb.count(): await rb.click(); await pg.wait_for_timeout(400)
                if hnum == 13 and i == 1: await pg.screenshot(path=O + "13_2_ball.png")
            # 走上果嶺，記成績
            await geo(p2l(HS[hnum - 1], HS[hnum - 1]['pin'])); await pg.wait_for_timeout(800)
            await pg.click(".cad-finb"); await pg.wait_for_timeout(400)
            exp_on = H['on'] + (1 if any(k[0] == key for k in HZ) else 0)
            onb = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .nums')][0].querySelector('button.on')?.textContent")
            check(f"{hnum} 洞：幾 ON 自動是 {exp_on}", onb == str(exp_on), onb)
            if onb != str(exp_on): await pg.locator(".cad-sheet .nums").nth(0).locator("button", has_text=str(exp_on)).first.click(); await pg.wait_for_timeout(200)
            check(f"{hnum} 洞：推桿那一列在閃", '推桿' in (await pg.locator(".cad-sheet .lab.needl").text_content() or ''))
            await pg.locator(".cad-sheet .nums").nth(1).locator(f'button:text-is("{H["putts"]}")').click(); await pg.wait_for_timeout(200)
            if H['putts'] and H.get('steps'):
                await pg.locator(".cad-sheet .nums").nth(2).locator(f'button:text-is("{H["steps"]}")').click(); await pg.wait_for_timeout(200)
                check(f"{hnum} 洞：完成變綠色", await pg.locator(".cad-sheet .ok.go").count() == 1)
            await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
            nb = len(bad) - nb0; print(f"{hnum:>2} 洞 {len(S)} 桿：" + ("OK" if not nb else f"{nb} 項沒過"), flush=True)
        await pg.screenshot(path=O + "end.png")
        st = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots'))")
        await b.close()
    # 匯出 → 匯入 → 逐洞比對
    tmp = "/tmp/fullround_log.json"; json.dump({"app": "mi-caddie-log", "ver": 1, "day": st, "days": {}, "post": {}, "cids": {}}, open(tmp, "w"), ensure_ascii=False)
    subprocess.run(['python3', R0 + 'src/ingest_caddie.py', tmp], capture_output=True, text=True)
    out = json.load(open(R0 + f"data/raw/caddie/{st['day']}_楊梅.json"))
    for key in ORDER:
        a, z = SRC['holes'][key], out['holes'].get(key, {})
        sa, sz = a['shots'], z.get('shots', [])
        hz = [k[1] for k in HZ if k[0] == key]
        check(f"匯入 {key}：桿數", len(sa) == len(sz), (len(sa), len(sz)))
        check(f"匯入 {key}：球桿", [x['club'] for x in sa] == [x['club'] for x in sz], ([x['club'] for x in sa], [x['club'] for x in sz]))
        check(f"匯入 {key}：推桿、步數", (a['putts'], a.get('steps')) == (z.get('putts'), z.get('steps')), (a['putts'], z.get('putts')))
        dmax = max([math.hypot((x['lat'] - y['lat']) * 111320, (x['lon'] - y['lon']) * 101000) for x, y in zip(sa, sz)] or [0])
        check(f"匯入 {key}：位置和 GPS 一樣（差 {dmax:.1f} 公尺）", dmax < 1.5)
        for i in hz:
            check(f"匯入 {key}：第 {i+1} 桿下水 → 第 {i+2} 桿球位 W、罰 1", sz[i + 1].get('lie') == 'W' and sz[i + 1].get('pen') == 1 and not sz[i].get('pen'), sz[i + 1])
    subprocess.run(['git', '-C', R0, 'checkout', '-q', 'data/raw/caddie'])
    for f in glob.glob(R0 + 'data/raw/caddie/*'):
        if subprocess.run(['git', '-C', R0, 'ls-files', '--error-unmatch', f], capture_output=True).returncode: os.remove(f)
    print("errs:", errs); check("沒有 JS 錯誤", not errs)
    print(f"共檢查 {len(ok)} 項，" + ("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過：" + "、".join(bad[:10])))
asyncio.run(main())
