# 桿弟：失誤的那一桿圖上是紅圈、右下那一行是紅字，正常的是白圈（使用者 2026-12-20，v436）；近距離切球的碼數字不壓到圈。
# 資料：作者的歷史（reports/author_data.json，只拿來算各桿中位數、眾數）＋揚昇 2026-12-18 的桿弟紀錄（有 GPS 位置），第 3 洞第 2 桿鐵木桿只打 91 碼（打壞）、第 3、4 桿切球沒上果嶺（切不上），三桿都要紅（和成績頁回顧同一套定義）；第 1、5 桿正常。
# 用法：MI_URL=http://localhost:埠/reports/ python3 tests/badred.py [dark|light] [寬度] [洞號] [photo]　截圖在 /tmp/golf_tests/badred/
import asyncio, json, os, re, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
HOLE = int(sys.argv[3]) if len(sys.argv) > 3 else 3; PHOTO = len(sys.argv) > 4 and sys.argv[4] == 'photo'
BASE = os.environ.get("MI_URL", "http://localhost:8765/reports/"); OUT = "/tmp/golf_tests/badred"; os.makedirs(OUT, exist_ok=True)
ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
RAW = json.load(open(R0 + 'data/raw/caddie/2026-12-18_揚昇.json', encoding='utf-8'))
def to_phone(r):
    D = json.loads(re.search(r"const REPORT = (\{.*?\});\n", open(R0 + "reports/index.html", encoding="utf-8").read(), re.S).group(1))["cc"]
    C = next(c for c in D["courses"] if c["short"] == r["course_short"]); holes = {}
    for ck, v in r["holes"].items():
        cid, h = ck.split("_"); li = next(i for i, L in enumerate(C["layouts"]) if L["cid"] == cid); s = []
        for x in v["shots"]:
            o = {"c": x["club"], "t": x["t"], "p": [0, 0]}
            q = x.get("drag") or ([x["lat"], x["lon"]] if x.get("lat") is not None else None)
            if q: o["f"] = [q[0], q[1], 5, 1]
            for a, b in (("lie", "l"), ("pen", "pen"), ("est", "est"), ("hz", "hz")):
                if x.get(a): o[b] = x[a]
            s.append(o)
        holes[f"{r['course_short']}|{li}|{h}"] = {"on": v["on"], "putts": v["putts"], "s": s, **({"steps": v["steps"]} if v.get("steps") is not None else {}), **({"st": v["st"]} if v.get("st") else {})}
    return {"day": r["date"], "holes": holes}
async def main():
    A = json.load(open(R0 + 'reports/author_data.json', encoding='utf-8')); rs = {x["key"]: dict(x, t="2026-12-19T00:00:00Z") for x in A["rounds"] if x["key"] != RAW["date"] + "|揚昇"}
    hist = {"v": 1, "at": "2026-12-19T00:00:00Z", "rounds": rs}
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(BASE + "index.html")
        await pg.evaluate("([d,days,sv,hist,th])=>{localStorage.clear();localStorage.__cad_noask=1;localStorage['mi-theme-cad']=th;localStorage.setItem('mi-hist',JSON.stringify(hist));localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|揚昇']:'x'}))}", [RAW["date"], to_phone(RAW), 1, hist, SCH])
        await pg.goto(BASE + f"caddie.html#open={RAW['date']}|揚昇"); await pg.wait_for_timeout(4500)
        for _ in range(HOLE - 1): await pg.click("button:has-text('下一洞')"); await pg.wait_for_timeout(700)
        if PHOTO:
            await pg.evaluate("()=>{const b=[...document.querySelectorAll('.cad-map button')].find(x=>x.textContent.trim()==='空拍');b&&b.click()}"); await pg.wait_for_timeout(6000)
        await pg.wait_for_timeout(800)
        circ = await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg circle[data-i]')].map(c=>[+c.getAttribute('data-i')+1,c.getAttribute('fill'),c.getAttribute('data-bad')||''])")
        rows = await pg.evaluate("()=>[...document.querySelectorAll('.hud.br .r.done:not(.fsum)')].reverse().map(r=>[r.classList.contains('bad'),r.textContent])")
        ov = await pg.evaluate("""()=>{const sv=document.querySelector('.cad-map svg'),cs=[...sv.querySelectorAll('circle[data-i]')].map(c=>c.getBoundingClientRect()),ts=[...sv.querySelectorAll('text.cad-seg')].map(t=>t.getBoundingClientRect());let n=0;ts.forEach(t=>cs.forEach(c=>{if(t.left<c.right&&t.right>c.left&&t.top<c.bottom&&t.bottom>c.top)n++}));return [n,ts.length]}""")
        print(circ, rows, ov, errs)
        if HOLE == 3:
            check("第 2 桿打壞、第 3、4 桿切不上：圈是紅的", [c[1] for c in circ if c[0] in (2, 3, 4)] == ["#e5252a"] * 3 and [c[2] for c in circ if c[0] in (2, 3, 4)] == ["mis", "chip", "chip"], circ)
            check("第 1、5 桿正常、白圈", [c[1] for c in circ if c[0] in (1, 5)] == ["#fff"] * 2, circ)
            check("右下第 2、3、4 行紅字、其他不是", [r[0] for r in rows if "果嶺" not in r[1]] == [False, True, True, True, False], rows)
        if HOLE == 10:
            nz = await pg.evaluate("()=>[...document.querySelectorAll('.cad-map svg text.cad-hzt')].map(t=>t.textContent)")
            check("第 10 洞第 2 桿下水：紅圈、圖上紅字「下水」", [c[2] for c in circ if c[0] == 2] == ["pen"] and nz == ["下水"], (circ, nz))
        cols = await pg.evaluate("()=>[...document.querySelectorAll('.hud.br .r.bad')].reverse().map(r=>[...r.children].filter(x=>x.tagName!=='SMALL').map(x=>getComputedStyle(x).color))")
        check("失誤那幾行：桿號、球桿、碼數、下水／OB 全是同一個紅", cols and len({c for row in cols for c in row}) == 1, cols)
        sm = await pg.evaluate("()=>[...document.querySelectorAll('.hud.br .r.bad small')].map(x=>getComputedStyle(x).color)")
        check("「估」不被染紅", not sm or all(c != 'rgb(255, 107, 107)' for c in sm), sm)
        check("碼數字不壓到任何圈", ov[0] == 0, ov); check("沒有 JS 錯誤", not errs, errs)
        await pg.screenshot(path=f"{OUT}/h{HOLE}_{SCH}{W}{'_photo' if PHOTO else ''}.png"); await b.close()
asyncio.run(main()); sys.exit(0 if all(ok) else 1)
