# 2026-12-18 揚昇上場的致命問題（docs/2026-12/2026-12-18_桿弟定位停住與多份頁面.md）：
# A. 連續定位停了（iPhone 從背景回來之後 watch 一筆都不送，同一下的單次定位是對的）：看門狗另外要位置、重開 watch，燈號不會一直「沒有GPS」
# B. 按＋那一刻的定位已經很舊：這一桿的位置改用同一下另外要的那一次定位（shotfix）
# C. 頁面寬度變了整頁重畫（手機轉橫再轉回來）：舊的那一份要收掉，只剩一個 watch；重畫之後記的桿照樣存得住
# D. 兩個分頁同時開著：各自記的桿合併，不會後寫的蓋掉先寫的
# E. 同一桿長按捷徑又按＋（第 5、6 洞：差 3–25 秒）→ 貼上不重複；第 4 洞只按了發球台的＋、其他三桿長按，記完成績已經補了 3 個估計的桿 → 貼上之後換成真的點、不多不少
# F. 已經記壞的紀錄（f 很舊、g 是對的）打開時自己修好：第 5 洞 1W 184、H 149、16、15；第 6 洞 1W 191、H 127、H 129、10（±6 碼）
# 點：有 ~/golf_private/golf_pts_20261218.txt（GOLF_PTS 可改）就用使用者當天真的按鍵點（不進版控），沒有就沿球洞路線造一組一樣結構的點
# 用法：[CAD_URL=http://127.0.0.1:埠/reports/caddie.html] python3 tests/gpsfreeze.py [dark|light] [寬度]　約 2 分鐘
import asyncio, json, sys, os, math
from datetime import datetime, timedelta, timezone
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '揚昇'][0]
HS = sec['data'][CI]['layouts'][0]['holes']; HN = {H['h']: n for n, H in enumerate(HS)}
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
TW = timezone(timedelta(hours=8)); ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def along(H, f):
    P = H.get('path') or [H['tee'], H['pin']]; seg = [math.dist(P[i], P[i + 1]) for i in range(len(P) - 1)]; L = sum(seg) * f
    for i, s in enumerate(seg):
        if L <= s or i == len(seg) - 1:
            t = min(1, L / s if s else 0); return [P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t]
        L -= s
def yd(a, b): return math.hypot((a[0] - b[0]) * 111200, (a[1] - b[1]) * 111200 * math.cos(math.radians(a[0]))) * 1.09361
# 當天的按鍵點：第 4 洞 4 點（發球台＋3）、第 5 洞 3 點、第 6 洞 3 點（時間是當地時間 12-18）
PF = os.environ.get("GOLF_PTS", os.path.expanduser("~/golf_private/golf_pts_20261218.txt"))
T0 = datetime(2026, 12, 18, 8, 37, 24, tzinfo=TW)
if os.path.exists(PF):
    REAL = []
    for ln in open(PF):
        p = ln.strip().split(",")
        if len(p) >= 4 and p[0] == "MIGOLF": REAL.append((datetime.fromisoformat(p[1]), float(p[2]), float(p[3])))
    PTS = {4: [z for z in REAL if T0 <= z[0] < T0 + timedelta(minutes=8)]}
    print("用使用者當天的按鍵點", len(REAL), "點")
else:
    PTS = {4: [(T0 + timedelta(seconds=s), *ll(HS[HN[4]], along(HS[HN[4]], f))) for s, f in ((0, 0.0), (261, 0.45), (362, 0.62), (416, 0.72))]}
    print("沒有真的點，沿路線造一組")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); H4 = HS[HN[4]]; g0 = ll(H4, H4['tee'])
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation", "clipboard-read", "clipboard-write"])
        # 假的定位：watch 可以停（dead＝新舊都不送；kill＝之前的停、之後開的照送），單次定位一直照常（iPhone 當天的樣子）
        await ctx.add_init_script("""(() => { const G = window.__geo = { lat: %f, lon: %f, acc: 3, watch: 'ok', gcp: 'ok', ws: {}, id: 0, ep: 0, made: 0, cleared: 0, gcpN: 0 };
          const mk = () => ({ coords: { latitude: G.lat, longitude: G.lon, accuracy: G.acc, altitude: null, speed: null, heading: null, altitudeAccuracy: null }, timestamp: Date.now() });
          const geo = { watchPosition(ok) { const id = ++G.id, ep = G.ep; G.made++; G.ws[id] = setInterval(() => { if (G.watch === 'dead' || ep !== G.ep) return; ok(mk()); }, 1000); setTimeout(() => { if (G.ws[id] && G.watch !== 'dead' && ep === G.ep) ok(mk()); }, 30); return id; },
            clearWatch(id) { if (G.ws[id]) { clearInterval(G.ws[id]); delete G.ws[id]; G.cleared++; } },
            getCurrentPosition(ok, er) { G.gcpN++; if (G.gcp === 'ok') setTimeout(() => ok(mk()), 20); else setTimeout(() => er && er({ code: 3, message: 'timeout' }), 30); } };
          Object.defineProperty(navigator, 'geolocation', { value: geo, configurable: true }); })();""" % g0)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        url = os.environ.get("CAD_URL") or "http://localhost:8765/reports/caddie.html"
        await pg.goto(url); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,hi])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'揚昇',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI, HN[4]])
        await pg.reload(); await pg.wait_for_timeout(3000)
        store = lambda k: pg.evaluate("k=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');return (o.holes||{})[k]||null}", k)
        logs = lambda ev: pg.evaluate("ev=>{window.__cadLogFlush&&window.__cadLogFlush();return JSON.parse(localStorage.getItem('mi-caddie-log')||'[]').filter(x=>x.ev===ev)}", ev)
        light = lambda: pg.evaluate("()=>document.querySelector('.cad-here span').textContent")
        setpos = lambda q: pg.evaluate("q=>{__geo.lat=q[0];__geo.lon=q[1]}", list(q))
        async def open_score():                                         # 記完成績的洞：下面那一條是成績明細，從「修改成績」進記成績面板
            if await pg.locator(".cad-add.fix").count(): await pg.click(".cad-add.fix"); await pg.wait_for_timeout(500); return   # #357 之後：右上「✎ 改成績」直接開
            await pg.click(".cad-finb"); await pg.wait_for_timeout(500)
            if not await pg.locator(".cad-sheet .cad-paste").count():
                await pg.locator(".cad-sheet button", has_text="修改成績").first.click(); await pg.wait_for_timeout(500)
        async def plus():
            await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(600)
        check("一開始有定位", await light() != "沒有GPS", await light())
        check("打開頁面馬上要一次單次定位", await pg.evaluate("__geo.gcpN") >= 1, await pg.evaluate("__geo.gcpN"))
        # A. watch 全停（新開的也不送）：看門狗 3 秒要單次定位、5 秒重開 watch，7 秒內就把位置拿回來
        await pg.evaluate("__geo.watch='dead'"); q1 = ll(H4, along(H4, 0.4)); await setpos(q1); await pg.wait_for_timeout(7000)
        age = await pg.evaluate("()=>{window.__cadLogFlush();const a=JSON.parse(localStorage.getItem('mi-caddie-log')||'[]').filter(x=>x.ev==='gps');return a.length?a[a.length-1]:null}")
        dg = await logs("gpsdog")
        check("A. watch 停了：看門狗重開 watch（gpsdog）", len(dg) >= 1, dg)
        check("A. 單次定位補上位置（gps m=dog、在新位置）", age and age.get("m") in ("dog", "vis") and yd([age['lat'], age['lon']], q1) < 3, age)
        check("A. 燈號不是「沒有GPS」", await light() != "沒有GPS", await light())
        # watch 恢復（之前開的停、新開的照送）：重開之後又有連續定位
        await pg.evaluate("__geo.ep++; __geo.watch='ok'"); await pg.wait_for_timeout(14000)
        live = await pg.evaluate("()=>{window.__cadLogFlush();const a=JSON.parse(localStorage.getItem('mi-caddie-log')||'[]').filter(x=>x.ev==='gps'&&x.m==='dog');return a.length}")
        check("A. 舊 watch 死掉、看門狗重開的那一個照常送", live >= 3, live)
        # B. 按＋那一刻定位已經舊了（watch 停、時間往後撥 6 秒，超過 5 秒）→ 這一桿的位置用同一下的單次定位
        await pg.evaluate("__geo.watch='dead'"); q2 = ll(H4, along(H4, 0.7)); await setpos(q2)
        await pg.evaluate("localStorage.setItem('__cad_skew','6000')"); await plus()
        await pg.evaluate("localStorage.removeItem('__cad_skew')"); await pg.wait_for_timeout(800)
        r = await store("揚昇|0|4"); last = r and r['s'][-1]
        sf = await logs("shotfix")
        got = ll(H4, last['p']) if last else None
        check("B. 舊定位按＋：位置改用單次定位（shotfix 或看門狗先補上）", got and yd(got, q2) < 4, (got, q2, sf))
        await pg.evaluate("__geo.ep++; __geo.watch='ok'"); await pg.wait_for_timeout(2500)
        # C. 寬度變了整頁重畫兩次：只剩一個 watch、事件不重複
        for w in (W + 200, W):
            await pg.set_viewport_size({"width": w, "height": 800}); await pg.wait_for_timeout(1500)
        act = await pg.evaluate("__geo.made-__geo.cleared")
        check("C. 重畫兩次之後只剩 1 個 watch", act == 1, act)
        await pg.evaluate("()=>{window.__cadLogFlush()}"); n0 = len(await logs("vis")); gc0 = await pg.evaluate("__geo.gcpN")
        await pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}")
        await pg.wait_for_timeout(1500); n1 = len(await logs("vis"))
        check("C. 回到畫面馬上要一次單次定位", await pg.evaluate("__geo.gcpN") > gc0, (gc0, await pg.evaluate("__geo.gcpN")))
        check("C. 切到背景再回來：vis 只記 2 筆（不是 6 筆）", n1 - n0 == 2, n1 - n0)
        check("C. 回來之後還是只有 1 個 watch", await pg.evaluate("__geo.made-__geo.cleared") == 1, await pg.evaluate("__geo.made-__geo.cleared"))
        nb = len((await store("揚昇|0|4"))['s']); q3 = ll(H4, along(H4, 0.85)); await setpos(q3); await pg.wait_for_timeout(2500); await plus(); await pg.wait_for_timeout(1500)
        check("C. 重畫之後按＋存得住", len((await store("揚昇|0|4"))['s']) == nb + 1, (nb, len((await store("揚昇|0|4"))['s'])))
        # D. 第二個分頁：各自按＋，兩邊的都在
        pg2 = await ctx.new_page(); pg2.on("pageerror", lambda e: errs.append("p2 " + str(e)))
        await pg2.goto(url); await pg2.wait_for_timeout(3000)
        q4 = ll(H4, along(H4, 0.92)); await pg2.evaluate("q=>{__geo.lat=q[0];__geo.lon=q[1]}", list(q4)); await pg2.wait_for_timeout(2500)
        await pg2.click(".cad-add"); await pg2.wait_for_timeout(400); await pg2.locator(".cad-sheet .finbar .ok").click(); await pg2.wait_for_timeout(800)
        await pg.bring_to_front(); await setpos(q4); await pg.wait_for_timeout(1500)
        n2 = len((await store("揚昇|0|4"))['s'])
        mem = await pg.evaluate("()=>document.querySelectorAll('.cad-map svg circle[data-i]').length")
        check("D. 第二個分頁記的桿：第一個分頁也看得到", n2 == nb + 2 and mem >= n2, (n2, mem))
        await pg.click(".cad-map svg circle[data-i='0']", force=True); await pg.wait_for_timeout(300)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(600)
        check("D. 第一個分頁改了一桿、寫回去：第二個分頁那一桿還在", len((await store("揚昇|0|4"))['s']) == n2, len((await store("揚昇|0|4"))['s']))
        await pg2.close()
        # E. 第 4 洞：只按了發球台的＋、記完成績補了估計的桿 → 貼上換成真的點
        await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots'));delete o.holes['揚昇|0|4'];localStorage.setItem('mi-caddie-shots',JSON.stringify(o))}")
        await pg.reload(); await pg.wait_for_timeout(2500)
        await setpos(PTS[4][0][1:]); await pg.wait_for_timeout(2500); await plus()
        tee_t = (await store("揚昇|0|4"))['s'][0]['t'] / 1000; tee_dt = datetime.fromtimestamp(tee_t, TW)
        sh = tee_dt - (T0 + timedelta(seconds=60))                     # 當天：長按 08:37:24、按＋ 08:38:24
        pts4 = [(z[0] + sh, z[1], z[2]) for z in PTS[4]]
        await pg.click(".cad-finb"); await pg.wait_for_timeout(500)
        await pg.locator(".cad-sheet .nums").nth(0).locator("button", has_text="4").first.click(); await pg.wait_for_timeout(150)
        await pg.locator(".cad-sheet .nums").nth(1).locator("button", has_text="1").first.click(); await pg.wait_for_timeout(150)
        await pg.locator(".cad-sheet .nums").nth(2).locator("button", has_text="6").first.click(); await pg.wait_for_timeout(150)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(800)
        r = await store("揚昇|0|4"); check("E. 記完成績：補了 3 個估計的桿", r and len(r['s']) == 4 and sum(1 for z in r['s'] if z.get('est')) == 3, r and [z.get('est') for z in r['s']])
        txt = "\n".join(f"MIGOLF,{t.isoformat(timespec='seconds')},{a:.6f},{c:.6f}" for t, a, c in pts4)
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", txt)
        await open_score()
        await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(700)
        msg = await pg.locator(".cad-sheet .cad-paste .pm").inner_text()
        await pg.screenshot(path=f"/tmp/golf_tests/gpsfreeze_{SCH}{W}_paste4.png")
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(800)
        r = await store("揚昇|0|4"); s = r['s']; bp = await logs("btnpaste")
        print("   第 4 洞貼上：", msg, bp[-1] if bp else None, [(z.get('c'), z.get('src'), z.get('est')) for z in s])
        check("E. 貼上：沒有估計的桿、發球台那一點和＋是同一桿", len(s) == 4 and not any(z.get('est') for z in s) and sum(1 for z in s if z.get('src') == 'btn') == 3, [(z.get('src'), z.get('est')) for z in s])
        check("E. 訊息寫抓到 4 桿", msg == "抓到 4 桿", msg)
        # 一般的順序：先貼上、再點幾 ON → 果嶺邊上那一點先當推桿，幾 ON 點完還少一桿時拿來補（不補估計的桿）
        await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots'));delete o.holes['揚昇|0|4'];localStorage.setItem('mi-caddie-shots',JSON.stringify(o))}")
        await pg.reload(); await pg.wait_for_timeout(2500); await setpos(PTS[4][0][1:]); await pg.wait_for_timeout(2500); await plus()
        sh = datetime.fromtimestamp((await store("揚昇|0|4"))['s'][0]['t'] / 1000, TW) - (T0 + timedelta(seconds=60)); pts4 = [(z[0] + sh, z[1], z[2]) for z in PTS[4]]
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", "\n".join(f"MIGOLF,{t.isoformat(timespec='seconds')},{a:.6f},{c:.6f}" for t, a, c in pts4))
        await open_score(); await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(700)
        await pg.locator(".cad-sheet .nums").nth(0).locator("button", has_text="4").first.click(); await pg.wait_for_timeout(150)
        await pg.locator(".cad-sheet .nums").nth(1).locator("button", has_text="1").first.click(); await pg.wait_for_timeout(150)
        await pg.locator(".cad-sheet .nums").nth(2).locator("button", has_text="6").first.click(); await pg.wait_for_timeout(150)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(800)
        s = (await store("揚昇|0|4"))['s']
        check("E. 先貼再記成績：4 桿都是真的點、沒有估計的桿", len(s) == 4 and not any(z.get('est') for z in s), [(z.get('src'), z.get('est')) for z in s])
        # 第 5 洞：＋和長按同一下（差 3–25 秒、位置一樣）→ 貼上不多
        H5 = HS[HN[5]]; await pg.evaluate("n=>{const o=JSON.parse(localStorage.getItem('mi-caddie'));o[3]=n;delete o[6];localStorage.setItem('mi-caddie',JSON.stringify(o))}", HN[5])
        await pg.reload(); await pg.wait_for_timeout(2500); lines = []
        for f, dt in ((0.0, -4), (0.5, -25), (0.93, -13)):
            q = ll(H5, along(H5, f)); await setpos(q); await pg.wait_for_timeout(2300); await plus()
            t = datetime.fromtimestamp((await store("揚昇|0|5"))['s'][-1]['t'] / 1000, TW) + timedelta(seconds=dt)
            lines.append(f"MIGOLF,{t.isoformat(timespec='seconds')},{q[0] + 0.00002:.6f},{q[1]:.6f}")
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", "\n".join(lines))
        await pg.click(".cad-finb"); await pg.wait_for_timeout(500); await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(700)
        msg5 = await pg.locator(".cad-sheet .cad-paste .pm").inner_text(); s5 = (await store("揚昇|0|5"))['s']
        check("E. 第 5 洞＋和長按同一桿：貼上之後還是 3 桿、都是＋記的", len(s5) == 3 and not any(z.get('src') == 'btn' for z in s5) and msg5 == "抓到 3 桿", (len(s5), msg5))
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        # F. 已經記壞的紀錄打開時修好（用使用者當天匯出的第 5、6 洞，有的話）
        EX = os.path.expanduser("~/golf_private/caddie_20261218_before.json")
        if os.path.exists(EX):
            dd = json.load(open(EX))['day']['holes']; hs = {k: dd[k] for k in ('揚昇|0|5', '揚昇|0|6')}
            await pg.evaluate("hs=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots'));Object.assign(o.holes,hs);localStorage.setItem('mi-caddie-shots',JSON.stringify(o))}", hs)
            await pg.reload(); await pg.wait_for_timeout(2500)
            fx = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes")
            for k, want in (('揚昇|0|5', [184, 149, 16, 15]), ('揚昇|0|6', [191, 127, 129, 10])):
                H = HS[HN[int(k.split('|')[2])]]; P = [ll(H, z['p']) for z in fx[k]['s']] + [fx[k]['hg']]
                d = [round(yd(P[i], P[i + 1])) for i in range(len(P) - 1)]
                check(f"F. {k} 打開時修好：{d}（應約 {want}）", len(d) == len(want) and all(abs(a - w) <= 6 for a, w in zip(d, want)), d)
        else: print("（沒有當天匯出的紀錄，略過 F）")
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
os.makedirs("/tmp/golf_tests", exist_ok=True)
asyncio.run(main())
