# 2026-12-15 上場回報：
# 1. 修改面板開著時 GPS 一直進來（坐車、走路），點球桿要改得成功（原本每筆 GPS 重讀擊球，面板改到舊的那一份）
# 2. 開球的發球台離圖上的超過 40 碼：還沒記任何一桿、離旗桿超過全長 75% 就當發球台，建議一號木
# 3. 不建議用長桿打小半桿（離旗桿不到那支桿常態距離的 85%）
# 4. 在果嶺上按「＋」預選「開始推桿」（2026-12-20；點掉它之後的球桿預設是切桿，不是一號木）
# 5. 成績面板和背景分得開、✕ 有底（截圖）
# 用法：editgps.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/editgps_*
import asyncio, json, sys, os, math, socket
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
D = __import__("cadlib").author_model(D)   # 公開網站的桿弟頁沒有作者的球桿樣本（PR #360）：照原本的算法算回來，瀏覽器用「看作者的高爾夫球資料」
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; M = sec['model']; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
HS = sec['data'][CI]['layouts'][0]['holes']; CL = D.get('clubs') or {}
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def pt(H, t, side=0):      # 沿發球台→旗桿 t 的地方，往旁邊 side 碼
    tx, ty = H['tee']; px, py = H['pin']; L = math.hypot(px - tx, py - ty); ux, uy = (px - tx) / L, (py - ty) / L
    return [tx + (px - tx) * t - uy * side / H['k'], ty + (py - ty) * t + ux * side / H['k']]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/editgps_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
def base():
    if os.environ.get("MI_PORT"): return f"http://localhost:{os.environ['MI_PORT']}/reports/caddie.html"
    s = socket.socket()
    try: s.settimeout(0.3); s.connect(("127.0.0.1", 8765)); return "http://localhost:8765/reports/caddie.html"
    except Exception: return "file://" + R0 + "reports/caddie.html"
    finally: s.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); HI = [i for i, h in enumerate(HS) if h['par'] in (4, 5) and (h.get('yd') or 0) > 330][0]; H = HS[HI]
        async def at(q): g = ll(H, q); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
        g = ll(H, pt(H, 0.02, 55))
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 5})
        await __import__("cadlib").author(ctx)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        await pg.goto(base()); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,hi])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI, HI])
        await pg.reload(); await pg.wait_for_timeout(3500)
        dec = await pg.evaluate("()=>window.__cadDec"); c0 = dec and dec['steps'] and dec['steps'][0]['club']
        check("發球台離圖上的 55 碼：照樣建議一號木", c0 == CL.get('driver'), dec)
        await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        await at(pt(H, 0.5)); await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        store = lambda: pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');const k=Object.keys(o.holes||{})[0];return (o.holes[k].s||[]).map(z=>[z.c,z.l||'',z.hz||''])}")
        s0 = await store(); check("記了兩桿", len(s0) == 2, s0)
        # 打開修改第 2 桿的面板：計分卡 → 這一洞 → 第 2 桿
        await pg.click(".cad-card"); await pg.wait_for_timeout(300); await pg.locator(".cad-sheet .fsc .rsc > *").nth(HI).click(); await pg.wait_for_timeout(300)
        await pg.locator(".cad-sheet .shots button").nth(1).click(); await pg.wait_for_timeout(300)
        check("修改面板開著", await pg.locator(".cad-sheet .clubs3").count() == 1)
        # 面板開著，人在移動：GPS 進來三筆
        for t in (0.53, 0.56, 0.6): await at(pt(H, t))
        btns = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .clubs3 button')].map(b=>b.dataset.c).filter(c=>c!=='PT')")
        # 用最後一顆（和原本不同的球桿）
        idx = len(btns) - 1; await pg.locator(".cad-sheet .clubs3 button").nth(idx).click(); await pg.wait_for_timeout(300)
        s1 = await store(); check("GPS 一直進來時改球桿：第一次就存進去", s1[1][0] != s0[1][0] and s1[1][0], (s0, s1, btns[idx]))
        await at(pt(H, 0.63))
        await pg.locator('.cad-sheet .lies.p2 button[data-l="W"]').click(); await pg.wait_for_timeout(300)
        s2 = await store(); check("GPS 進來後改結果（下水）：存進去", s2[1][2] == "W", s2)
        await at(pt(H, 0.66)); await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(400)
        s3 = await store(); check("取消：還原成打開前", s3[1] == s0[1], (s0, s3))
        await pg.evaluate("()=>{const x=document.querySelector('.cad-sheet .x');if(x)x.click()}"); await pg.wait_for_timeout(200)
        # 果嶺上按＋：預選切桿
        await at(H['pin']); await pg.click(".cad-add"); await pg.wait_for_timeout(500)
        on = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .clubs3 button.on');return b?b.dataset.c:null}")
        s4 = await store(); check("果嶺上按＋：預選切桿、不自動選推桿（使用者 2026-12-20：果嶺邊判斷不準）", len(s4) == 3 and s4[2][0] == CL.get("chip") and await pg.locator(".cad-sheet .lies button[data-l=G].on").count() == 0, (s4, on))
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        # 不建議用長桿打小半桿
        bad = []
        for l in ("F", "R"):
            for d in range(20, 260, 4):
                r = await pg.evaluate("([d,l])=>window.__cadEval(d,l)", [d, l])
                if r and r['pick'] not in (CL.get('chip'), CL.get('sand')) and d < M['clubs'][r['pick']]['med'] * 0.84: bad.append((d, l, r['pick']))
        check("不建議用長桿打不到常態 85% 的距離", not bad, bad[:6])
        # 成績面板
        await pg.click(".cad-card"); await pg.wait_for_timeout(400); await pg.screenshot(path=O + "round.png")
        box = await pg.evaluate("()=>{const b=getComputedStyle(document.querySelector('.cad-sheet .box')),x=getComputedStyle(document.querySelector('.cad-sheet .hd .x'));return [b.backgroundColor,b.borderTopWidth,x.backgroundColor]}")
        check("成績面板有上緣邊線、✕ 有底色", box[1] != "0px" and box[2] not in ("rgba(0, 0, 0, 0)", box[0]), box)
        await pg.locator(".cad-sheet .fsc .rsc > *").nth(HI).click(); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "hole.png")
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
