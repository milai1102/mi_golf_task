# 2026-12-17 按鍵記的點：iPhone 捷徑每按一次動作按鈕記一行 MIGOLF,時間,緯度,經度[,誤差]，整個檔拷貝到剪貼板；
# 記成績面板最上面「📋 貼上按鍵記的點」把這一天、這一洞的點照時間插進去。
# 1. 剪貼簿：3 個新的點 → 3 桿、照時間排、位置對、src=btn、球桿暫定、實線（不是估的）
# 2. 和按＋記的那一桿 8 公尺、3 分鐘內 → 不收；別洞的點 → 不收；別天的點 → 不收；亂碼不管
# 3. 再貼一次 → 不重複；剪貼簿沒有點 → 出現貼上框，從框裡貼也一樣
# 4. 記成績照樣完成，👉 引導照舊；重新載入還在；匯出的格式 ingest_caddie.py 吃得下
# 5. 球道圖上的「📋 貼上」：沒貼過按鍵的點不出現；貼過之後出現，按了一樣只加新的點、訊息寫在圖上
# 用法：[CAD_URL=http://127.0.0.1:埠/reports/caddie.html] pastepts.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/pastepts_*
import asyncio, json, sys, os, math, socket, subprocess, tempfile, glob
from datetime import datetime, timedelta, timezone
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
HS = sec['data'][CI]['layouts'][0]['holes']
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def px(H, lat, lon):
    lat0, lon0, a, b, c, d, e, f = H['ll']; dx, dy = lon - lon0, lat - lat0
    return [a * dx + b * dy + c, d * dx + e * dy + f]
def pt(H, t, side=0):
    tx, ty = H['tee']; px_, py = H['pin']; L = math.hypot(px_ - tx, py - ty); ux, uy = (px_ - tx) / L, (py - ty) / L
    return [tx + (px_ - tx) * t - uy * side / H['k'], ty + (py - ty) * t + ux * side / H['k']]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/pastepts_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
def base():
    if os.environ.get("CAD_URL"): return os.environ["CAD_URL"]
    s = socket.socket()
    try: s.settimeout(0.3); s.connect(("127.0.0.1", 8765)); return "http://localhost:8765/reports/caddie.html"
    except Exception: return "file://" + R0 + "reports/caddie.html"
    finally: s.close()
TW = timezone(timedelta(hours=8))
def line(H, p, dt, acc=5):
    a, b = ll(H, p); return f"MIGOLF,{dt.isoformat(timespec='seconds')},{a:.6f},{b:.6f},{acc}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); HI = [i for i, h in enumerate(HS) if h['par'] in (4, 5) and (h.get('yd') or 0) > 330][0]; H = HS[HI]
        HO = HS[(HI + 9) % len(HS)] if len(HS) > 9 else HS[(HI + 3) % len(HS)]
        g = ll(H, pt(H, 0.45))
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation", "clipboard-read", "clipboard-write"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 5})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        await pg.goto(base()); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,hi])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI, HI])
        await pg.reload(); await pg.wait_for_timeout(3500)
        # 按＋記一桿（在 45% 的地方）
        await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(2500)
        store = lambda: pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');const k=Object.keys(o.holes||{})[0];return k?o.holes[k]:null}")
        r0 = await store(); check("按＋記了一桿", r0 and len(r0['s']) == 1, r0)
        tp = r0['s'][0]['t'] / 1000; now = datetime.fromtimestamp(tp, TW)
        P1, P2, P4 = pt(H, 0.01), pt(H, 0.22, 6), pt(H, 0.8, -5)
        txt = "\n".join(["golf points", line(H, P1, now - timedelta(minutes=12)), "亂碼,MIGOLF,xx", line(H, P2, now - timedelta(minutes=7)),
                         line(H, pt(H, 0.45, 3), now + timedelta(seconds=40)),                       # 按＋那一桿：3 碼、40 秒 → 已經記過
                         line(HO, pt(HO, 0.5), now + timedelta(minutes=2)),                          # 別洞
                         line(H, pt(H, 0.6), now - timedelta(days=1)),                               # 昨天
                         line(H, P4, now + timedelta(minutes=5), 7.3)]) + "\n"
        check("沒貼過按鍵的點：球道圖上沒有「📋 貼上」", await pg.locator(".cad-map .cad-pst").count() == 0)
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", txt)
        await pg.click(".cad-finb"); await pg.wait_for_timeout(500)
        check("記成績面板有「貼上按鍵記的點」、在幾 ON 前面", await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .cad-paste .pbtn'),n=document.querySelector('.cad-sheet .nums');return !!b&&!!n&&!!(b.compareDocumentPosition(n)&Node.DOCUMENT_POSITION_FOLLOWING)&&!b.closest('.need')}"))
        await pg.screenshot(path=O + "panel.png")
        await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(600)
        msg = await pg.locator(".cad-sheet .cad-paste .pm").inner_text()
        check("訊息：加了 3 桿・1 個已經記過・1 個不在這一洞", msg == "加了 3 桿・1 個已經記過・1 個不在這一洞", msg)
        await pg.screenshot(path=O + "pasted.png")
        r1 = await store(); s = r1['s']
        check("4 桿，照時間排", len(s) == 4 and [z['t'] for z in s] == sorted(z['t'] for z in s), [z['t'] for z in s])
        check("順序：P1、P2、按＋的、P4", len(s) == 4 and [z.get('src') for z in s] == ['btn', 'btn', None, 'btn'], [z.get('src') for z in s])
        if len(s) == 4:
            bad = [(i, z['p'], q) for i, (z, q) in enumerate(zip([s[0], s[1], s[3]], [P1, P2, P4])) if math.hypot(z['p'][0] - q[0], z['p'][1] - q[1]) * H['k'] > 1.5]
            check("位置就是那一點的 GPS（1.5 碼內）", not bad, bad)
            check("貼上的有 GPS、球桿暫定、不是估的、有球桿", all(z.get('g') and z.get('f') and z.get('tc') == 1 and not z.get('est') and z.get('c') for z in (s[0], s[1], s[3])), s)
            check("第一桿從發球台", s[0].get('l') == 'T', s[0])
            check("誤差照記", s[3]['g'][2] == 7.3, s[3]['g'])
        # 圖上是實線圈（不是虛線）
        # 再貼一次：不重複
        await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(600)
        msg2 = await pg.locator(".cad-sheet .cad-paste .pm").inner_text(); r2 = await store()
        check("再貼一次不重複", len(r2['s']) == 4 and msg2 == "4 個已經記過・1 個不在這一洞", (len(r2['s']), msg2))
        # 剪貼簿沒有點：出現貼上框；框裡貼一個新的點
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", "hello")
        await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(500)
        msg3 = await pg.locator(".cad-sheet .cad-paste .pm").inner_text()
        check("剪貼簿沒有點：寫「剪貼簿裡沒有按鍵記的點」、出現貼上框", msg3 == "剪貼簿裡沒有按鍵記的點" and await pg.locator(".cad-sheet .cad-paste textarea").count() == 1, msg3)
        await pg.screenshot(path=O + "textarea.png")
        P5 = pt(H, 0.93, 4)
        await pg.locator(".cad-sheet .cad-paste textarea").fill(txt + line(H, P5, now + timedelta(minutes=9)) + "\n")
        await pg.locator(".cad-sheet .cad-paste .padd").click(); await pg.wait_for_timeout(500)
        msg4 = await pg.locator(".cad-sheet .cad-paste .pm").inner_text(); r3 = await store()
        check("貼上框：只加新的那一點", len(r3['s']) == 5 and msg4.startswith("加了 1 桿") and r3['s'][4].get('src') == 'btn', (len(r3['s']), msg4))
        check("貼完框收起來", await pg.locator(".cad-sheet .cad-paste textarea").count() == 0)
        only_other = "\n".join([line(H, pt(H, 0.5), now - timedelta(days=2))])
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", only_other)
        await pg.locator(".cad-sheet .cad-paste .pbtn").click(); await pg.wait_for_timeout(500)
        msg5 = await pg.locator(".cad-sheet .cad-paste .pm").inner_text()
        check("只有別天的點：寫「沒有 M/D 的點」", msg5.startswith("沒有 ") and msg5.endswith(" 的點") and len((await store())['s']) == 5, msg5)
        # 記成績照樣完成
        need = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .lab.needl')].map(x=>x.textContent)")
        check("👉 引導照舊在推桿（ON 已經照桿數猜好）", need and "推桿" in need[0], need)
        await pg.locator(".cad-sheet .nums").nth(1).locator("button", has_text="2").first.click(); await pg.wait_for_timeout(200)
        await pg.locator(".cad-sheet .nums").nth(2).locator("button").nth(2).click(); await pg.wait_for_timeout(200)
        t = await pg.locator(".cad-sheet .finbar .ok").inner_text(); check("按鈕變「完成」", t == "完成", t)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(600)
        r4 = await store(); check("成績記好（ON、推桿）", r4.get('on') and r4.get('putts') == 2 and len(r4['s']) == 5, {k: r4.get(k) for k in ('on', 'putts', 'steps')})
        circ = await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg circle')].filter(c=>c.getAttribute('stroke-dasharray')).length")
        await pg.screenshot(path=O + "map.png")
        await pg.reload(); await pg.wait_for_timeout(3000); r5 = await store()
        check("重新載入還在、src 留著", len(r5['s']) == 5 and sum(1 for z in r5['s'] if z.get('src') == 'btn') == 4, [z.get('src') for z in r5['s']])
        check("貼過之後球道圖上有「📋 貼上」", await pg.locator(".cad-map .cad-pst").is_visible())
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", txt + line(H, pt(H, 0.97, -3), now + timedelta(minutes=11)) + "\n")
        await pg.locator(".cad-map .cad-pst").click(); await pg.wait_for_timeout(600)
        mm = await pg.locator(".cad-map .cad-msg").inner_text(); r6 = await store()
        check("圖上貼上：只加新的那一點、訊息在圖上", len(r6['s']) == 6 and r6['s'][5].get('src') == 'btn' and mm.startswith("加了 1 桿"), (len(r6['s']), mm))
        await pg.screenshot(path=O + "mappaste.png")
        await pg.evaluate("t=>navigator.clipboard.writeText(t)", "hello")
        await pg.locator(".cad-map .cad-pst").click(); await pg.wait_for_timeout(500)
        mm2 = await pg.locator(".cad-map .cad-msg").inner_text()
        check("圖上貼上：剪貼簿沒有點就寫出來", mm2 == "剪貼簿裡沒有按鍵記的點" and len((await store())['s']) == 6, mm2)
        # 匯出 → ingest_caddie.py
        exp = await pg.evaluate("()=>({day:JSON.parse(localStorage.getItem('mi-caddie-shots')),days:{},post:{}})")
        tmpd = tempfile.mkdtemp(); fp = os.path.join(tmpd, "exp.json"); json.dump(exp, open(fp, "w"), ensure_ascii=False)
        before = set(glob.glob(R0 + "data/raw/caddie/*.json")); dst = R0 + f"data/raw/caddie/{exp['day']['day']}_楊梅.json"
        if os.path.exists(dst): fp = None; print("（略過匯入檢查：", dst, "已經存在，不覆寫）")
        pr = subprocess.run([sys.executable, R0 + "src/ingest_caddie.py", fp], capture_output=True, text=True, cwd=R0) if fp else None
        new = set(glob.glob(R0 + "data/raw/caddie/*.json")) - before; got = None
        for f in new:
            got = json.load(open(f, encoding="utf-8")); os.remove(f)
        hs = list((got or {}).get("holes", got or {}).values()) if got else []
        n_ll = sum(1 for hh in hs if isinstance(hh, dict) for z in hh.get("shots", []) if z.get("lat"))
        if pr: check("ingest_caddie.py 吃得下、6 桿都有座標", pr.returncode == 0 and n_ll == 6, (pr.returncode, pr.stdout[-300:], pr.stderr[-300:], n_ll))
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
