# 右下那張表由上往下列（使用者 2026-12-25：「一二三四五這樣排下來比較漂亮」，改回 2026-12-24 之前的方向）：「建議 N ON」在最上面 → 重新規劃 → ① ② ③ → 還沒打的；記完成績是 ① … → 果嶺推桿 → 總桿
# 用法：CAD_BASE=http://127.0.0.1:埠 listup.py [light|dark] [寬度]；截圖在 /tmp/golf_tests/listup_*
import asyncio, os, sys, re, json, math
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/listup_{TH}{W}_"; ok = []
def check(n, c, x=""): ok.append(bool(c)); print("OK " if c else "BAD", n, "" if c else x, flush=True)
R = """()=>{const b=document.querySelector(innerWidth<900?'.cad-map>.hud.br':'.cad-plan .hud.br');if(!b)return null;const N='①②③④⑤⑥⑦⑧⑨⑩';return {over:b.scrollHeight-b.clientHeight,top:(b.querySelector('.hd,.fsum')||{}).innerText||'',rows:[...b.querySelectorAll('.r,.rplan,.hd')].map(e=>{const r=e.getBoundingClientRect(),i=e.querySelector('i');return {k:e.matches('.rplan')?'re':e.matches('.hd')?'hd':e.matches('.fsum')?'sum':e.matches('.fput')?'put':e.matches('.plan')?'plan':e.matches('.hero')?'hero':'done',n:i?N.indexOf(i.textContent.trim())+1:0,y:r.y,h:r.height,t:e.innerText.replace(/\\s+/g,' ')}})}}"""
def order(z):   # 由上到下：（正在跑的那一桿，大字）→ 標題 → 1、2、3… →（重新規劃）／（總桿）
    a = sorted(z["rows"], key=lambda r: r["y"]); hero = [r["n"] for r in a if r["k"] == "hero"]; ns = [r["n"] for r in a if r["n"] and r["k"] != "hero"]; ks = [r["k"] for r in a]
    if hero and (ks[0] != "hero" or ks[1] != "hd"): return False
    if not hero and "hd" in ks and ks[0] != "hd": return False
    if "re" in ks and ks[-1] != "re": return False
    return ns == [n for n in range(1, len(ns) + len(hero) + 1) if n not in hero] and ("sum" not in [r["k"] for r in a] or a[-1]["k"] == "sum") and all(a[i]["y"] + a[i]["h"] <= a[i + 1]["y"] + 1 for i in range(len(a) - 1))
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"; sys.path.insert(0, R0 + "tests"); import cadlib  # noqa
rep = open(R0 + "reports/caddie.html", encoding="utf-8").read(); D = cadlib.fill(json.JSONDecoder().raw_decode(rep[rep.index("const REPORT = ") + 15:])[0]); H1 = next(c for c in next(x for x in D["sections"] if x.get("kind") == "caddie")["data"] if c["short"] == "揚昇")["layouts"][0]["holes"][0]
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H["ll"]; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def along(H, f): return [H["tee"][i] + (H["pin"][i] - H["tee"][i]) * f for i in (0, 1)]
CY = "()=>[...document.querySelectorAll('.cad-map>svg circle[data-i]')].map(e=>e.getBoundingClientRect().y)"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def ctx(geo):
            c = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=TH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": geo[0], "longitude": geo[1], "accuracy": 5}); g = await c.new_page(); g.set_default_timeout(8000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("t=>{localStorage.clear();localStorage['mi-theme-cad']=t}", TH); return c, g
        shot = lambda g, n: g.screenshot(path=O + n + ".png")
        # 過去的比賽：揚昇 12/18 十八洞每一洞都看
        c, g = await ctx((25.03, 121.5)); await g.evaluate("async()=>{localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}"); await g.goto(B + "caddie.html#open=2026-12-18|揚昇"); await g.wait_for_selector(".cad-map>svg circle[data-i]"); await g.wait_for_timeout(1500); bad = []; n = 0; mx = 0
        for h in range(18):
            z = await g.evaluate(R); y = await g.evaluate(CY)
            if not z or not order(z) or "桿" not in z["top"]: bad.append((h + 1, z))
            else: n += 1; mx = max(mx, len(z["rows"]))
            if h in (3, 0): await shot(g, f"past{h + 1}")
            if z and len(z["rows"]) >= 8: await shot(g, "pastmany")
            nx = g.locator("button:has-text('下一洞')").first
            if h == 17 or not await nx.is_enabled(): break
            await nx.click(); await g.wait_for_timeout(450)
            if await g.locator(".ask-no").count(): await g.locator(".ask-no").first.click(); await g.wait_for_timeout(400)
        check(f"過去的比賽：{n} 洞都由上往下、總桿在最下面（最多 {mx} 行）", not bad and n >= 9, bad[:2])
        await c.close()
        # 上場：揚昇第 1 洞，一路按＋
        P = [ll(H1, along(H1, f)) for f in (0, .3, .5, .7, .85)]; c, g = await ctx(P[0])
        await g.goto(B + "caddie.html"); await g.wait_for_timeout(3000); await g.locator(".ch-live").click(); await g.wait_for_timeout(1800); z = await g.evaluate(R); check("上場還沒打：「建議 N ON」在最上面、①緊接在下面", z and order(z) and "ON" in z["top"] and z["rows"][1]["n"] == 1, z); await shot(g, "live0")
        for k, q in enumerate(P):
            await c.set_geolocation({"latitude": q[0], "longitude": q[1], "accuracy": 5}); await g.wait_for_timeout(2500); z = await g.evaluate(R)
            if k: ks = [r["k"] for r in z["rows"]]; last = [r for r in z["rows"] if r["n"] == k]; check(f"離開第 {k} 桿往前走：第 {k} 桿在最上面大字、碼數跟著變，還沒打的在打過的下面，「重新規劃」在最下面", order(z) and "re" in ks and last[0]["k"] == "hero" and int(re.findall(r"\d+", last[0]["t"].split("碼")[0])[-1]) > 20 and ks == [x for x in ("hero", "hd", "done", "plan", "re") for r in ks if r == x], ks)
            if k == 2:
                await shot(g, "replan"); await g.locator(".rplan:visible").click(); await g.wait_for_timeout(700); z = await g.evaluate(R); check("按「重新規劃」之後：照順序", order(z), z)
            await g.locator(".cad-add").click(); await g.wait_for_timeout(500); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(600); z = await g.evaluate(R); last = [r for r in z["rows"] if r["n"] == 1]; check(f"按第 {k + 1} 次＋：①在最上面、桿數對", order(z) and sum(r["k"] in ("done", "hero") for r in z["rows"]) == k + 1, z)
            if W < 900: check("放得下，不用捲", z["over"] <= 1, z["over"])
            await shot(g, f"live{k + 1}")
        await g.locator(".hud.br .r.done[data-n='2']:visible").first.click(); await g.wait_for_timeout(500); t = await g.locator(".cad-sheet .box").inner_text(); check("點②開的是第 2 桿", "第 2 桿" in t.replace("​", "") or "第2桿" in t.replace("\n", "").replace(" ", ""), t[:80]); await c.close()
        # 規劃：九洞都照順序；補登：按兩次＋
        c, g = await ctx((25.03, 121.5)); await g.goto(B + "caddie.html#course=南寶"); await g.wait_for_timeout(3000); bad = []
        for h in range(9):
            z = await g.evaluate(R)
            if not z or not order(z) or "ON" not in z["top"]: bad.append((h + 1, z))
            if h == 1: await shot(g, "plan")
            nx = g.locator("button:has-text('下一洞')").first
            if h < 8: await nx.click(); await g.wait_for_timeout(450)
        check("規劃：九洞都由上往下、「建議 N ON」在最上面", not bad, bad[:2]); await c.close()
        c, g = await ctx((25.03, 121.5)); await g.evaluate("()=>{const d=new Date().toLocaleDateString('sv'),y=new Date(Date.now()-864e5).toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage['mi-caddie-mode']=JSON.stringify({day:d,mode:'live',d:y,man:true,k:'add'})}"); await g.goto(B + "caddie.html"); await g.wait_for_timeout(2500)
        for k in range(2): await g.locator(".cad-add").click(); await g.wait_for_timeout(500); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(600)
        z = await g.evaluate(R); m = await g.inner_text(".cad-mode"); check("補登：打過的在上面、還沒打的在下面", "補登" in m and order(z) and [r["n"] for r in z["rows"] if r["k"] == "done"] == [1, 2], (m, z)); await shot(g, "add"); await c.close()
        check("沒有 JS 錯誤", er == [], er); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
