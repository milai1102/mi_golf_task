# 2026-12-17 只用按鍵記點打一場（使用者：上場只長按動作按鈕記 GPS，記成績時貼一次、點幾 ON・推桿・步數，貼完馬上在圖上看到每一桿）
# 用網站裡真實打過的洞（球桿、每一桿的位置、幾 ON、推桿）當答案，產生「按鍵記的點」：
#   每一桿打之前按一次（GPS 誤差約 4 公尺）；果嶺上推桿前也按（要被濾掉）；有時同一桿按兩下（要合成一桿）；有時忘了按（要補估計的桿）
#   有時發球 OB、在同一個位置重打（是一桿，要猜成 OB +1）；每三洞有一洞先用＋一桿一桿記、再貼上（不能多出桿，MIX=0 不做）
# 照上場流程一洞一洞：記錄成績 → 📋 貼上揮桿紀錄 → 點幾 ON、推桿、步數 → 完成 → 下一洞；最後回上一洞看圖
# 報告：抓到的桿數、推桿有沒有濾掉、按兩下有沒有合併、總桿數和 ON 對不對、球桿猜對幾成（完全一樣／平常距離差 15 碼內）
# 用法：btnround.py [場數] [dark|light] [寬度] [種子]（要先開 python3 -m http.server 8765：桿弟的球場簡圖從網站讀，file:// 讀不到）　一場（9 洞）約 1 分鐘；截圖在 /tmp/golf_tests/btnround_*
import asyncio, json, sys, os, math, random, collections
from datetime import datetime, timedelta, timezone
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
NR = int(sys.argv[1]) if len(sys.argv) > 1 else 4; SCH = sys.argv[2] if len(sys.argv) > 2 else 'dark'
W = int(sys.argv[3]) if len(sys.argv) > 3 else 393; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 1
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D, plays=True)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; MED = {k: v.get('med') for k, v in sec['model']['clubs'].items()}
TW = timezone(timedelta(hours=8)); O = "/tmp/golf_tests/btnround_"; os.makedirs("/tmp/golf_tests", exist_ok=True)
rnd = random.Random(SEED)
def p2l(H, q):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = q; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def jit(H, q, m):  # 往隨機方向偏 m 公尺
    a = rnd.uniform(0, 2 * math.pi); r = abs(rnd.gauss(0, m)) * 1.09361 / H['k']; return [q[0] + r * math.cos(a), q[1] + r * math.sin(a)]
yd = lambda H, a, b: math.hypot(a[0] - b[0], a[1] - b[1]) * H['k']
# 一場＝同一天、同一個球場、同一區的 9 洞，每一洞都有座標、有推桿、有擊球
rounds = collections.defaultdict(dict)
for ci, C in enumerate(sec['data']):
    for li, L in enumerate(C['layouts']):
        for hi, H in enumerate(L['holes']):
            if 'll' not in H: continue
            for pl in H.get('plays') or []:
                if pl.get('putts') is None or not pl.get('shots') or pl.get('st') is None: continue
                if any(len(s) < 7 for s in pl['shots']): continue
                rounds[(ci, li, pl['date'])][hi] = pl
cand = sorted([k for k, v in rounds.items() if len(v) == len(sec['data'][k[0]]['layouts'][k[1]]['holes']) and len(v) >= 9], key=lambda k: k[2], reverse=True)
by_c = collections.OrderedDict()
for k in cand: by_c.setdefault(k[0], []).append(k)
pick = []
while len(pick) < NR and any(by_c.values()):
    for c in list(by_c):
        if by_c[c] and len(pick) < NR: pick.append(by_c[c].pop(0))
print("模擬的場次：", [(sec['data'][k[0]]['short'], k[1], k[2]) for k in pick])
P_MISS, P_DBL, P_OB = 0.08, 0.12, float(os.environ.get('OB', '0.15')); MIX = os.environ.get('MIX', '1') != '0'
async def play(b, key, rid, tot):
    ci, li, date = key; C = sec['data'][ci]; HS = C['layouts'][li]['holes']; today = datetime.now(TW).date()
    T0 = datetime.now(TW) - timedelta(hours=8)
    g0 = p2l(HS[0], HS[0]['tee'])
    ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation", "clipboard-read", "clipboard-write"], geolocation={"latitude": g0[0], "longitude": g0[1], "accuracy": 5})
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
    await pg.evaluate("([ci,li,sh])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,li,sh,0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [ci, li, C['short']])
    await pg.reload(); await pg.wait_for_timeout(3500)
    # 猜球桿是和過去每一桿比；被模擬的這一場本身也在過去的紀錄裡，扣掉才公平（LOO=0 不扣）
    if os.environ.get('LOO', '1') != '0': await pg.evaluate("a=>{window.__cadLoo=a}", [[s[0], s[6]] for pl in rounds[key].values() for s in pl['shots']])
    lines = []; truth = []; t = T0
    for hi, H in enumerate(HS):
        pl = rounds[key][hi]; on = pl['st'] - pl['putts']; sh = pl['shots']; mixed = MIX and hi % 3 == 1
        tr = {'h': H['h'], 'par': H['par'], 'on': on, 'putts': pl['putts'], 'shots': [], 'putt_pts': 0, 'miss': 0, 'dbl': 0, 'ob': 0, 'mixed': mixed}
        plan = [dict(c=s[0], p=[s[2], s[3]], d=s[6]) for s in sh]
        if not mixed and H['par'] >= 4 and len(plan) > 1 and rnd.random() < P_OB:   # 發球 OB，在同一個位置重打：多一桿、多一桿罰桿
            plan.insert(1, dict(plan[0], ob=1)); tr['ob'] = 1; tr['on'] += 2
        if mixed:   # 這一洞用＋一桿一桿記（打完在原地按＋、確認），之後一樣貼上整個檔
            for k, ts in enumerate(plan):
                la, lo = p2l(H, jit(H, ts['p'], 3)); await ctx.set_geolocation({"latitude": la, "longitude": lo, "accuracy": 5}); await pg.wait_for_timeout(1300)
                await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
            # 測試跑得比真的打球快很多：把＋記的時間改成模擬的打球時間（打之前按鍵，打完 40–90 秒按＋），重新載入
            tts = []
            for ts in plan: t += timedelta(seconds=rnd.uniform(90, 240)); tts.append(t)
            await pg.evaluate("([k,a])=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');const r=(o.holes||{})[k];if(r)r.s.forEach((z,i)=>{if(a[i]!=null)z.t=a[i]});localStorage.setItem('mi-caddie-shots',JSON.stringify(o))}", [f"{C['short']}|{li}|{H['h']}", [int((x + timedelta(seconds=rnd.uniform(40, 90))).timestamp() * 1000) for x in tts]])
            await pg.reload(); await pg.wait_for_timeout(3000)
            if os.environ.get('LOO', '1') != '0': await pg.evaluate("a=>{window.__cadLoo=a}", [[s[0], s[6]] for pl in rounds[key].values() for s in pl['shots']])
        for k, ts in enumerate(plan):
            tr['shots'].append(ts)
            if mixed: tt = tts[k]
            else:
                t += timedelta(seconds=rnd.uniform(150, 260) if ts.get('ob') else rnd.uniform(90, 240)); tt = t
            if not ts.get('ob') and rnd.random() < P_MISS and len(sh) > 1: tr['miss'] += 1; continue
            q = jit(H, ts['p'], 4); la, lo = p2l(H, q); lines.append(f"MIGOLF,{tt.isoformat(timespec='seconds')},{la:.7f},{lo:.7f}")
            if rnd.random() < P_DBL:
                tr['dbl'] += 1; q2 = jit(H, q, 1.5); la, lo = p2l(H, q2); lines.append(f"MIGOLF,{(tt + timedelta(seconds=rnd.uniform(2, 8))).isoformat(timespec='seconds')},{la:.7f},{lo:.7f}")
        # 推桿前也按：第一推在最後一桿的落點，之後往今天的旗桿靠近
        last = [sh[-1][4], sh[-1][5]]; pin = pl.get('pin') or H['pin']; tp = tt
        for k in range(pl['putts']):
            f = 0 if k == 0 else min(0.92, 0.75 + 0.1 * k); q = [last[0] + (pin[0] - last[0]) * f, last[1] + (pin[1] - last[1]) * f]
            tp += timedelta(seconds=rnd.uniform(40, 90)); la, lo = p2l(H, jit(H, q, 3)); lines.append(f"MIGOLF,{tp.isoformat(timespec='seconds')},{la:.7f},{lo:.7f}"); tr['putt_pts'] += 1
        t = tp
        t += timedelta(minutes=4); truth.append(tr); on = tr['on']
        lines.sort(key=lambda l: l.split(',')[1])
        # 記成績：剪貼簿是到現在為止的整個檔
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", "\n".join(lines) + "\n")
        await pg.click(".cad-finb"); await pg.wait_for_timeout(450)
        await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(500)
        tr['msg'] = await pg.locator(".cad-sheet .cad-paste .pm").inner_text()
        tr['on_pre'] = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .nums button.on');return b?+b.textContent:null}")
        nums = pg.locator(".cad-sheet .nums")
        await nums.nth(0).locator(f"button:text-is('{on}')").click(); await pg.wait_for_timeout(150)
        await nums.nth(1).locator(f"button:text-is('{pl['putts']}')").click(); await pg.wait_for_timeout(150)
        if pl['putts'] > 0: await pg.locator(".cad-sheet .nums").nth(2).locator("button:text-is('3')").click(); await pg.wait_for_timeout(150)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(700)
        if hi in (0, 3, 6) or hi == len(HS) - 1: await pg.screenshot(path=f"{O}{rid}_h{H['h']}.png")
        if hi < len(HS) - 1:
            await pg.locator("button:has-text('下一洞')").first.click(); await pg.wait_for_timeout(700)
    await pg.locator("button:has-text('上一洞')").first.click(); await pg.wait_for_timeout(800)
    await pg.screenshot(path=f"{O}{rid}_back.png")
    store = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}')")
    await ctx.close()
    return truth, store, errs
def score(key, truth, store):
    ci, li, _ = key; C = sec['data'][ci]; HS = C['layouts'][li]['holes']; R = collections.Counter(); rows = []
    for hi, (H, tr) in enumerate(zip(HS, truth)):
        r = store.get('holes', {}).get(f"{C['short']}|{li}|{H['h']}") or {}; s = r.get('s') or []
        btn = [z for z in s if z.get('src') == 'btn']; est = [z for z in s if z.get('est')]
        want = len(tr['shots']) - tr['miss']; hand = [z for z in s if not z.get('est') and z.get('src') != 'btn']
        R['ob'] += tr['ob']; spen = sum(z.get('pen') or 0 for z in s) + (r.get('pen') or 0); R['ob_ok'] += tr['ob'] and any(z.get('hz') == 'O1' for z in s) and len(s) + spen == tr['on']
        R['mixed'] += tr['mixed']; R['mixed_ok'] += tr['mixed'] and not btn and len(hand) == len(tr['shots'])
        if tr['mixed']: want = len(tr['shots'])
        R['holes'] += 1; R['truth_shots'] += len(tr['shots']); R['pressed'] += 0 if tr['mixed'] else want; R['got'] += len(btn); R['est'] += len(est)
        R['putt_pts'] += tr['putt_pts']; R['dbl'] += tr['dbl']; R['miss'] += tr['miss']
        R['msg_ok'] += tr['msg'] == f"抓到 {want} 桿"
        R['on_pre_ok'] += tr['on_pre'] == want
        R['total_ok'] += len(s) + spen == tr['on'] and r.get('on') == tr['on'] and r.get('putts') == tr['putts']
        # 每一個按鍵桿配回答案的那一桿（起點 15 碼內最近的）；配不上＝多出來的（推桿、按兩下沒合到）
        used = set(); extra = 0
        for z in (btn if not tr['mixed'] else []):
            bd, bk = 1e9, None
            for k, ts in enumerate(tr['shots']):
                if k in used: continue
                d = yd(H, z['p'], ts['p'])
                if d < bd: bd, bk = d, k
            if bk is None or bd > 15: extra += 1; continue
            used.add(bk); ts = tr['shots'][bk]; R['matched'] += 1
            R['club_exact'] += z.get('c') == ts['c']
            a, b2 = MED.get(z.get('c')), MED.get(ts['c'])
            R['club_near'] += z.get('c') == ts['c'] or (a is not None and b2 is not None and abs(a - b2) <= 15)
            R['club_tried'] += 1
            if os.environ.get('CONF') and z.get('c') != ts['c']: print('  猜錯', H['h'], ts['c'], ts['d'], '→', z.get('c'))
        R['extra'] += extra
        if extra and os.environ.get('DBG'): print('  多出來', H['h'], 'on', r.get('on'), 'putts', r.get('putts'), [(z.get('c'), round(yd(H, z['p'], H['pin'])), z.get('src'), z.get('tc'), z.get('est'), z['t'] % 10000000) for z in s])
        rows.append((H['h'], H['par'], tr['on'], tr['putts'], len(tr['shots']), tr['miss'], tr['dbl'], tr['putt_pts'], len(btn), len(est), extra, tr['msg'], tr['on_pre'], ('＋記' if tr['mixed'] else '') + (' OB' if tr['ob'] else '')))
    return R, rows
async def main():
    tot = collections.Counter(); allerr = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for n, key in enumerate(pick):
            truth, store, errs = await play(b, key, n, tot); R, rows = score(key, truth, store); tot.update(R); allerr += errs
            C = sec['data'][key[0]]; print(f"\n== {C['short']} 第 {key[1]} 區 {key[2]}（答案）")
            print("洞 Par ON 推 | 實際桿 忘按 按兩下 推桿點 | 抓到 補估 多出來 | 訊息 / 預選ON")
            for r in rows: print(f"{r[0]:>2} {r[1]}  {r[2]}  {r[3]} | {r[4]:>3} {r[5]:>4} {r[6]:>5} {r[7]:>5} | {r[8]:>3} {r[9]:>4} {r[10]:>5} | {r[11]} / {r[12]} {r[13]}")
        await b.close()
    t = tot; pc = lambda a, b: f"{a}/{b}（{100 * a / b:.0f}%）" if b else "0/0"
    print(f"\n==== 合計 {len(pick)} 場、{t['holes']} 洞 ====")
    print("真正的擊球", t['truth_shots'], "；按了的", t['pressed'], "；忘了按", t['miss'], "；按兩下", t['dbl'], "；果嶺上的推桿點", t['putt_pts'])
    print("抓到的桿（按鍵）", t['got'], "；應該是", t['pressed'], "；多出來（配不上答案）", t['extra'])
    print("補估計的桿", t['est'], "（忘了按的", t['miss'], "＋本來就沒有記錄的）")
    print("「抓到 N 桿」寫對", pc(t['msg_ok'], t['holes']), "；幾 ON 預選＝抓到的桿數", pc(t['on_pre_ok'], t['holes']))
    print("記完成績：這一洞的桿數＝幾 ON、成績對", pc(t['total_ok'], t['holes']))
    print("球桿猜對（完全一樣）", pc(t['club_exact'], t['club_tried']), "；平常距離差 15 碼內", pc(t['club_near'], t['club_tried']))
    print("發球 OB 重打：猜成 OB +1、沒有多補桿", pc(t['ob_ok'], t['ob']), "；先用＋記再貼上：沒有多出按鍵桿、桿數不變", pc(t['mixed_ok'], t['mixed']))
    print("JS 錯誤：", allerr[:5] if allerr else "無")
asyncio.run(main())
