# 一支桿從哪裡打到哪裡（使用者 2026-12-31，docs/2026-12/2026-12-31_球袋拉桿.md；取代 12-28 的「穩定度」，docs/2026-12/2026-12-28_球桿分類.md）。以前存的「不穩定」照舊有用：
#   ① 1W 不穩定：楊梅第 8、17 洞（窄、旁邊有水有樹）換成鐵木桿，第 1、4 洞（寬）照樣 1W；一般的時候四洞都是 1W
#   ② 落點圈比一般的大、前後兩條距離弧比較開、平常距離不變
#   ③ 不穩定的桿不拼（Legend Hill 第 3 洞 175 碼，鐵木桿 160：一般是拼，不穩定是 160＋切）
#   ④ 以前存的「練習中」「救球桿」和「全揮桿」建議一模一樣（範圍存 0 的不變成不穩定）；「切球用」只打開 54 度，15 碼內就用 54 度
#   ⑤ 自己拉的範圍：拉窄、拉寬，落點圈跟著變；拉到以前不穩定的寬度，建議就和不穩定一樣；偏遠拉近就少拼
# 用法：CAD_URL=http://127.0.0.1:埠/reports/caddie.html python3 tests/stable.py [light|dark] [寬度]　截圖 $MI_OUT（預設 /tmp/golf_tests/）stable_*.png（約 40 秒）
import asyncio, json, os, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html"); SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(O, exist_ok=True); O += f"stable_{SCH}{W}_"; ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
rep = open(R0 + "reports/caddie.html", encoding="utf-8").read(); D = json.JSONDecoder().raw_decode(rep[rep.index("const REPORT = ") + 15:])[0]
D = __import__("cadlib").fill(D); DATA = [x for x in D["sections"] if x.get("kind") == "caddie"][0]["data"]
SET = "([ci,s,hi,c])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,s,hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}));if(c)localStorage.setItem('mi-caddie-ref',JSON.stringify({c,ed:1}))}"
GET = "()=>({d:window.__cadDec.d,s:window.__cadDec.steps.map(x=>[x.club,x.adv,x.go?1:0,x.cs||null]),arcs:[...new Set([...document.querySelectorAll('.cad-tag.ar')].map(e=>+e.textContent.replace(/\\D/g,'')))].sort((a,b)=>a-b),rx:[...document.querySelectorAll('.cad-map svg ellipse[stroke=\"#ffe24a\"]')].slice(0,1).map(e=>[+e.getAttribute('rx'),+e.getAttribute('ry')])[0]||null,med:window.__cadRef().med,ref:localStorage.getItem('mi-caddie-ref'),h:document.querySelector('.cad-hole').textContent})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL)
        async def at(s, h, c=None, name=None):
            ci = next(k for k, C in enumerate(DATA) if C["short"] == s); hi = next(k for k, H in enumerate(DATA[ci]["layouts"][0]["holes"]) if H["h"] == h)
            for _ in range(4):
                await pg.evaluate(SET, [ci, s, hi, c]); await pg.reload(); await pg.wait_for_function("()=>window.__cadDec&&window.__cadE", timeout=20000); await pg.wait_for_timeout(500); r = await pg.evaluate(GET)
                if f"第{h}洞" in r["h"]: break
            if name: await pg.screenshot(path=O + name + ".png")
            return r
        U1 = {"一號木桿": [200, 1, 1, "full"]}; first = lambda r: r["s"][0][0]
        for h, want in ((8, "鐵木桿"), (17, "鐵木桿"), (1, "一號木桿"), (4, "一號木桿")):
            a, z = await at("楊梅", h, None, f"ym{h}_a"), await at("楊梅", h, U1, f"ym{h}_b")
            check(f"楊梅第 {h} 洞：一般 1W，1W 不穩定 → {want}", first(a) == "一號木桿" and first(z) == want, (a["s"], z["s"]))
            if h == 1: check("不穩定：落點圈左右、前後都比較大，前後兩條弧比較開，平常距離一樣", z["rx"] and a["rx"] and z["rx"][0] > a["rx"][0] * 1.1 and z["rx"][1] > a["rx"][1] * 1.5 and z["arcs"][-1] - z["arcs"][0] > a["arcs"][-1] - a["arcs"][0] and abs(z["med"]["一號木桿"] - a["med"]["一號木桿"]) <= 2, (a["rx"], z["rx"], a["arcs"], z["arcs"], a["med"], z["med"]))
        a, z = await at("Legend Hill", 3), await at("Legend Hill", 3, {"鐵木桿": [160, 1, 1, "full"]}); check("不穩定的桿不拼", any(x[2] for x in a["s"]) and not any(x[2] for x in z["s"]), (a["s"], z["s"]))
        # 自己拉的範圍（2026-12-31）
        R = lambda lo, hi: {"一號木桿": [200, 0, 1, "full", [lo, hi]]}
        a, n, w = await at("楊梅", 1), await at("楊梅", 1, R(180, 210)), await at("楊梅", 1, R(125, 245), "range_wide"); check("拉窄：落點圈前後變小、左右不變；拉寬：變大，平常距離一樣", n["rx"][0] < a["rx"][0] * 0.7 and w["rx"][0] > a["rx"][0] * 1.6 and n["rx"][1] >= a["rx"][1] * 0.99 and n["s"][0][1] == w["s"][0][1] == a["s"][0][1], (n["rx"], a["rx"], w["rx"], n["s"], w["s"]))
        for h in (8, 17): z, u = await at("楊梅", h, R(125, 245)), await at("楊梅", h, U1); check(f"楊梅第 {h} 洞：拉到 125–245 和以前設「不穩定」建議一樣（換成鐵木桿）", z["s"] == u["s"] and first(z) == "鐵木桿", (z["s"], u["s"]))
        z = await at("楊梅", 8, R(160, 225)); a = await at("楊梅", 8); check("拉到和預設一樣：建議不變", z["s"] == a["s"], (z["s"], a["s"]))
        a, z, u = await at("Legend Hill", 3), await at("Legend Hill", 3, {"鐵木桿": [160, 0, 1, "full", [120, 165]]}), await at("Legend Hill", 3, {"鐵木桿": [160, 0, 1, "full", [120, 200]]}); check("偏遠只有 165：175 碼不叫他拼；拉到 200 照拼", any(x[2] for x in a["s"]) and not any(x[2] for x in z["s"]) and any(x[2] for x in u["s"]), (a["s"], z["s"], u["s"]))
        C0 = {"一號木桿": [200, 0, 1, "full"], "鐵木桿": [160, 0, 1, "full"], "7鐵": [130, 0, 1, "full"]}
        for h in (8, 18):
            a, z = await at("楊梅", h, C0), await at("楊梅", h, {"一號木桿": [200, 0, 1, "practice"], "鐵木桿": [160, 0, 1, "recovery"], "7鐵": [130, 0, 1, "practice"]})
            check(f"以前的練習中、救球桿：第 {h} 洞建議和一般的桿一樣、存的不動", a["s"] == z["s"] and '"practice"' in z["ref"] and '"recovery"' in z["ref"], (a["s"], z["s"]))
        z = await at("楊梅", 1, {"A杆": [85, 0, 1, "full"], "54度": [70, 0, 1, "chip"]}); k = await pg.evaluate("()=>window.__cadEval(12,'F').list.map(x=>x.club)"); check("只有 54 度是切球用：最近的距離用 54 度", k and k[0] == "54度" or z["s"][-1][3] == ["54度"], (k, z["s"]))
        check("沒有 JS 錯誤", not errs, errs[:3]); await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
