# 桿弟一條路＋不等 GPS（使用者 2026-12-18 晚上，docs/2026-12/2026-12-18_桿弟一條路與不等GPS.md）
# A. 預先定位（gps_pre.js）：成績頁已經給過權限就開始定位、存最後一個位置；沒給過權限不碰定位；切到背景停、回來先要一次再連續定位
# B. 桿弟一打開就用存著的位置畫（定位一直不回也有藍點和距離），之後新的進來再更新
# C. ＋不等 GPS：手上的定位舊了，按＋馬上記（面板照開），圈旁寫「定位中」；3 秒後新的定位進來 → 位置填上、字拿掉、紀錄 shotfill
# D. 20 秒都沒有新的定位 → 用最後一個定位、標 gfb、紀錄 timeout
# E. 重開 App（加到主畫面、這一次的第一頁）：回到上次看的那一頁（桿弟、成績的哪一頁、影片的主畫面…）；站內換頁、一般瀏覽器、上次就是這一頁、網址帶 ? 都不換
# F. 影片頁開著相機時預先定位停住，關掉相機再開始
# G. 記成績面板沒有「📋 貼上揮桿紀錄」（2026-12-18 晚上整個拿掉）；以前貼進來的按鍵點（src: "btn"）照樣讀得到、畫得出來
# 用法：[CAD_URL=http://127.0.0.1:埠/reports/caddie.html] python3 tests/gpswait.py [dark|light] [寬度]　約 1.5 分鐘
import asyncio, json, sys, os, math
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
sys.path.insert(0, R0 + 'tests')
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '揚昇'][0]
HS = sec['data'][CI]['layouts'][0]['holes']; HN = {H['h']: n for n, H in enumerate(HS)}
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
URL = os.environ.get("CAD_URL") or "http://localhost:8765/reports/caddie.html"; BASE = URL.rsplit("/", 1)[0] + "/"
ok = []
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
# 假的定位：mode 'ok' 照送、'none' 什麼都不回（單次、連續都一樣）；記每一次呼叫
GEO = """(() => { const G = window.__geo = { lat: %f, lon: %f, acc: 4, mode: '%s', ws: {}, id: 0, made: 0, cleared: 0, gcpN: 0 };
  const mk = () => ({ coords: { latitude: G.lat, longitude: G.lon, accuracy: G.acc, altitude: null, speed: null, heading: null, altitudeAccuracy: null }, timestamp: Date.now() });
  const geo = { watchPosition(ok) { const id = ++G.id; G.made++; G.ws[id] = setInterval(() => { if (G.mode === 'ok') ok(mk()); }, 1000); setTimeout(() => { if (G.ws[id] && G.mode === 'ok') ok(mk()); }, 30); return id; },
    clearWatch(id) { if (G.ws[id]) { clearInterval(G.ws[id]); delete G.ws[id]; G.cleared++; } },
    getCurrentPosition(ok) { G.gcpN++; if (G.mode === 'ok') setTimeout(() => ok(mk()), 20); } };
  Object.defineProperty(navigator, 'geolocation', { value: geo, configurable: true }); })();"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); H4 = HS[HN[4]]; g0 = ll(H4, H4['tee'])
        errs = []
        async def mkctx(perm=True, mode='ok', at=g0):
            ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"] if perm else [])
            await ctx.add_init_script(GEO % (at[0], at[1], mode))
            pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
            return ctx, pg
        logs = lambda pg, ev: pg.evaluate("ev=>{window.__cadLogFlush&&window.__cadLogFlush();return JSON.parse(localStorage.getItem('mi-caddie-log')||'[]').filter(x=>x.ev===ev)}", ev)
        # A. 成績頁：有權限 → 開始連續定位、存位置；切到背景停，回來先要一次
        ctx, pg = await mkctx(True)
        await pg.goto(BASE + "index.html"); await pg.wait_for_timeout(2500)
        st = await pg.evaluate("()=>({made:__geo.made-__geo.cleared,gcp:__geo.gcpN,last:JSON.parse(localStorage.getItem('mi-gps-last')||'null'),ok:localStorage.getItem('mi-gps-ok')})")
        check("A. 有權限：成績頁開了連續定位", st['made'] == 1, st)
        check("A. 一打開先要一次單次定位", st['gcp'] >= 1, st)
        check("A. 存了最後一個位置", st['last'] and abs(st['last']['lat'] - g0[0]) < 1e-5 and st['ok'] == "1", st)
        await pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}")
        hid = await pg.evaluate("__geo.made-__geo.cleared")
        check("A. 切到背景：定位停了", hid == 0, hid)
        g1 = await pg.evaluate("__geo.gcpN")
        await pg.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"); await pg.wait_for_timeout(300)
        back = await pg.evaluate("[__geo.made-__geo.cleared,__geo.gcpN]")
        check("A. 回來：先要一次、再連續定位", back[0] == 1 and back[1] > g1, back)
        tm = await pg.evaluate("MIGPS && (()=>{const a=[];MIGPS.onTime(e=>a.push(e));return a})()")
        check("A. 記了打開→第一個定位、回來→第一個定位的時間", any(e['k'] == 'open' for e in tm) and any(e['k'] == 'vis' for e in tm), tm)
        await ctx.close()
        ctx, pg = await mkctx(False)
        await pg.goto(BASE + "index.html"); await pg.wait_for_timeout(1500)
        no = await pg.evaluate("[__geo.made,__geo.gcpN]")
        check("A. 沒給過權限：成績頁完全不碰定位（不跳詢問）", no == [0, 0], no)
        await ctx.close()
        # B. 桿弟：定位一直不回，用存著的位置先畫；C／D 都在定位不回的情況下
        q1 = ll(H4, along(H4, 0.35))
        ctx, pg = await mkctx(True, 'none', q1)
        await pg.goto(URL); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,hi,q])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'揚昇',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}));localStorage.setItem('mi-gps-last',JSON.stringify({lat:q[0],lon:q[1],acc:5,t:Date.now()-2000}));localStorage.setItem('mi-gps-ok','1')}", [CI, HN[4], list(q1)])
        await pg.reload(); await pg.wait_for_timeout(2500)
        sd = await logs(pg, "gpsseed")
        hud = await pg.evaluate("()=>{const t=document.querySelector('.cad-map .hud.tl');return t?t.textContent:''}")
        check("B. 定位還沒回來就用存著的位置（gpsseed）", len(sd) == 1 and sd[0]['age'] <= 4, sd)
        check("B. 左上照樣寫離旗桿的距離", "碼" in hud or any(ch.isdigit() for ch in hud), hud)
        await pg.screenshot(path=f"/tmp/golf_tests/gpswait_seed_{SCH}_{W}.png")
        # C. ＋：定位舊了（存的那個 2 秒＋等了 2.5 秒＞5 秒）→ 馬上記、寫「定位中」
        await pg.wait_for_timeout(3000)
        await pg.click(".cad-add"); await pg.wait_for_timeout(300)
        opened = await pg.locator(".cad-sheet .finbar .ok").count()
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        r = await pg.evaluate("k=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');return (o.holes||{})[k]||null}", "揚昇|0|4")
        tags = await pg.evaluate("()=>[...document.querySelectorAll('.cad-tag.wt')].filter(e=>e.offsetWidth).map(e=>e.textContent)")
        check("C. 按＋馬上記一桿、面板照開", opened == 1 and r and len(r['s']) == 1, r)
        check("C. 這一桿標「等定位」", r and r['s'][0].get('wf') == 1, r)
        check("C. 圈旁寫「定位中」", tags == ["定位中"], tags)
        await pg.wait_for_timeout(2600); await pg.screenshot(path=f"/tmp/golf_tests/gpswait_wait_{SCH}_{W}.png")
        q2 = ll(H4, along(H4, 0.4))
        await pg.evaluate("q=>{__geo.lat=q[0];__geo.lon=q[1];__geo.mode='ok'}", list(q2)); await pg.wait_for_timeout(2500)
        r = await pg.evaluate("k=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');return (o.holes||{})[k]||null}", "揚昇|0|4")
        fl = await logs(pg, "shotfill"); pl = await logs(pg, "plus")
        tags = await pg.evaluate("()=>[...document.querySelectorAll('.cad-tag.wt')].filter(e=>e.offsetWidth).length")
        s0 = r['s'][0]
        check("C. 新的定位進來：位置填上（離新定位 3 碼內）", not s0.get('wf') and yd(ll(H4, s0['p']), q2) < 3, (s0, q2))
        check("C. 「定位中」拿掉", tags == 0, tags)
        check("C. 紀錄 shotfill（按＋到填上幾毫秒）、plus（回到畫面到按＋）", fl and fl[0].get('ms') is not None and fl[0].get('why') != 'timeout' and pl and pl[-1].get('vis') is not None and pl[-1].get('wait') == 1, (fl, pl))
        # 定位新的時候按＋：不等
        await pg.click(".cad-add"); await pg.wait_for_timeout(300); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        r = await pg.evaluate("k=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');return (o.holes||{})[k]||null}", "揚昇|0|4")
        check("C. 定位是新的：不標等待", r and len(r['s']) == 2 and not r['s'][1].get('wf'), r)
        # D. 定位停了 → 20 秒後用最後一個定位、標 gfb
        await pg.evaluate("__geo.mode='none'"); await pg.wait_for_timeout(6000)
        await pg.click(".cad-add"); await pg.wait_for_timeout(300); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(21500)
        r = await pg.evaluate("k=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');return (o.holes||{})[k]||null}", "揚昇|0|4")
        fl = await logs(pg, "shotfill"); s2 = r['s'][2]
        check("D. 20 秒沒有定位：不再等、標 gfb、位置是最後一個定位", not s2.get('wf') and s2.get('gfb') == 1 and yd(ll(H4, s2['p']), q2) < 3, s2)
        check("D. 紀錄 shotfill timeout", any(x.get('why') == 'timeout' for x in fl), fl)
        await ctx.close()
        # E. 重開 App 回到上次那一頁（每一頁打開時記 mi-last-page；加到主畫面、這一次的第一頁才換）
        c2, p2 = await mkctx(True)
        async def visit(path, sa=True, fresh=True):
            if fresh: await p2.evaluate("()=>sessionStorage.clear()")
            await p2.evaluate("s=>{if(s)localStorage.__mi_sa='1';else localStorage.removeItem('__mi_sa')}", sa)
            await p2.goto(BASE + path); await p2.wait_for_timeout(1200); return p2.url.split("/")[-1]
        await p2.goto(BASE + "about.html"); await p2.wait_for_timeout(300); await p2.evaluate("()=>{localStorage.clear()}")
        await visit("data.html", fresh=False)
        u = await visit("index.html")
        check("E. 上次在成績的「統計」、重開在起始頁 → 回到統計", u == "data.html", u)
        await visit("caddie.html", fresh=False); u = await visit("index.html")
        check("E. 上次在桿弟 → 回到桿弟", u == "caddie.html", u)
        jl = await logs(p2, "relaunch")
        check("E. 桿弟記一筆 relaunch（從哪一頁換過來）", jl and jl[-1].get("from") == "index.html" and jl[-1].get("to") == "caddie.html", jl)
        await visit("swing.html#cam", fresh=False); await visit("about.html", fresh=False); await visit("swing.html", fresh=False); u = await visit("index.html")
        check("E. 上次在影片 → 回到影片的主畫面（不帶 #、?）", p2.url.endswith("/swing.html"), p2.url)
        await visit("howto.html", fresh=False); u = await visit("index.html", fresh=False)
        check("E. 同一次開啟裡在站內換到成績 → 不換", u == "index.html", u)
        await visit("howto.html", fresh=False); u = await visit("index.html", sa=False)
        check("E. 一般瀏覽器（不是加到主畫面）→ 不換", u == "index.html", u)
        u = await visit("index.html")
        check("E. 上次就是這一頁 → 不換", u == "index.html", u)
        await visit("about.html", fresh=False); u = await visit("index.html?r=1")
        check("E. 網址帶 ?（按版號重新載入）→ 不換", "index.html" in u, u)
        await c2.close()
        # F. 影片頁：相機開著時停
        c3, p3 = await mkctx(True)
        await p3.goto(BASE + "swing.html"); await p3.wait_for_timeout(1500)
        a0 = await p3.evaluate("__geo.made-__geo.cleared")
        await p3.evaluate("()=>{const r=document.querySelector('.swing,#main');(r||document.body).classList.add('sw-camon')}"); await p3.wait_for_timeout(2500)
        a1 = await p3.evaluate("__geo.made-__geo.cleared")
        await p3.evaluate("()=>document.querySelectorAll('.sw-camon').forEach(e=>e.classList.remove('sw-camon'))"); await p3.wait_for_timeout(2500)
        a2 = await p3.evaluate("__geo.made-__geo.cleared")
        check("F. 影片頁：平常定位、開相機時停、關掉再開始", (a0, a1, a2) == (1, 0, 1), (a0, a1, a2))
        await c3.close()
        # G. 「📋 貼上揮桿紀錄」拿掉了；以前貼進來的按鍵點（src: "btn"）照樣讀得到、畫得出來、匯出得到
        c4, p4 = await mkctx(True)
        await p4.goto(URL); await p4.wait_for_timeout(300)
        H4p = [list(map(round, along(H4, f))) for f in (0.0, 0.45, 0.7)]
        await p4.evaluate("([ci,hi,P])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'揚昇',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}));const t=Date.now()-3600000;localStorage.setItem('mi-caddie-shots',JSON.stringify({day:d,holes:{'揚昇|0|4':{s:[{p:P[0],c:'鐵木桿',t,l:'T'},{p:P[1],c:'54度',t:t+60000,src:'btn',tc:1,g:[1,2,3]},{p:P[2],c:'A杆',t:t+120000,src:'btn',tc:1,g:[1,2,3]}],pen:0,putts:2,on:3,steps:5,bp:[[t+130000,1,2,3]]}}}));localStorage.setItem('mi-caddie-btnraw',JSON.stringify({[t]:[1,2,3]}))}", [CI, HN[4], H4p])
        await p4.reload(); await p4.wait_for_timeout(2500)
        circ = await p4.evaluate("()=>document.querySelectorAll('.cad-map svg circle[data-i]').length")
        kept = await p4.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots'));return [o.holes['揚昇|0|4'].s.map(z=>z.src||''),!!localStorage.getItem('mi-caddie-btnraw')]}")
        check("G. 以前貼進來的按鍵點照樣畫出來、紀錄沒動", circ >= 3 and kept == [["", "btn", "btn"], True], (circ, kept))
        await p4.click(".cad-add.fix" if await p4.locator(".cad-add.fix").count() else ".cad-finb"); await p4.wait_for_timeout(500)
        if not await p4.locator(".cad-sheet .nums:not([data-f=pen])").count(): await p4.locator(".cad-sheet button", has_text="修改成績").first.click(); await p4.wait_for_timeout(500)
        n = await p4.locator(".cad-sheet .cad-paste").count(); await p4.screenshot(path=f"/tmp/golf_tests/gpswait_score_{SCH}_{W}.png")
        check("G. 記成績面板沒有「貼上揮桿紀錄」", n == 0 and await p4.locator(".cad-sheet .nums:not([data-f=pen])").count() >= 2, n)
        await p4.locator(".cad-sheet .finbar .ok").click(); await p4.wait_for_timeout(600)
        s2 = await p4.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes['揚昇|0|4'].s.map(z=>[z.src||'',z.c])")
        check("G. 再按完成：按鍵點的桿和球桿不動", s2 == [["", "鐵木桿"], ["btn", "54度"], ["btn", "A杆"]], s2)
        await c4.close()
        await b.close()
        print("errs:", errs[:5]); check("沒有 JS 錯誤", not errs, errs[:5])
        print("全部通過" if all(ok) else "有失敗")
asyncio.run(main())
