# 「成績→我的」（使用者 2026-12-16：桿弟記的就是他的場次）：
# ① 沒有桿弟紀錄：預設「範例」＝網站上的場次；切到「我的」是空狀態「用桿弟記一場，這裡就會出現」；切換記在這台裝置。
# ② 塞入桿弟的紀錄（從 data/raw/caddie/ 轉回手機上的格式，只在測試裡產生）：沒按「儲存這一場」不列；按過的預設「我的」，卡片的總桿、推桿、每洞桿數和網站同一場一樣；
#    存了一份到 mi-caddie-rounds；數據頁寫「範例」；切回「範例」看得到原本全部的場次。
# ③ 桿弟頁打開也會存一份，桿弟自己的紀錄不動、沒有 JS 錯誤。
# ④ 桿弟「成績明細」的「儲存這一場」：每一洞都記好才出現（南寶 9 洞不出現、18 洞出現），按了列進「成績→我的」；預覽沒有。
# 用法：MYR_URL=http://127.0.0.1:埠/reports/ python3 tests/myrounds.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/myr_*
import asyncio, glob, json, os, re, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("MYR_URL", "http://localhost:8765/reports/")
OUTD = os.environ.get("MYR_OUT", "/tmp/golf_tests"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/myr_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
REP = json.loads(re.search(r"const REPORT = (\{.*?\});\n", open(R0 + "reports/index.html", encoding="utf-8").read(), re.S).group(1))
CC = REP["cc"]; SITE = REP["sections"][0]["data"]; CI = next(i for i, c in enumerate(CC["courses"]) if c["short"] == "南寶")

def to_phone(r):
    """data/raw/caddie 的一場 → 桿弟在手機上存的格式（鍵是「簡稱|第幾個分區|洞號」；下水／OB 記在打出去的那一桿）。"""
    C = next(c for c in CC["courses"] if c["short"] == r["course_short"]); holes = {}
    for ck, v in r["holes"].items():
        cid, h = ck.split("_"); li = next(i for i, L in enumerate(C["layouts"]) if L["cid"] == cid); s = []
        for x in v["shots"]:
            o = {"c": x["club"], "t": x["t"], "p": [0, 0]}
            q = x.get("drag") or ([x["lat"], x["lon"]] if x.get("lat") is not None else None)
            if q: o["f"] = [q[0], q[1], 5, 1]
            for a, b in (("lie", "l"), ("pen", "pen"), ("est", "est")):
                if x.get(a): o[b] = x[a]
            s.append(o)
        for i, o in enumerate(s):
            if i + 1 < len(s) and s[i + 1].get("l") in ("W", "O1", "O2"): o["hz"] = s[i + 1].pop("l"); o["pen"] = s[i + 1].pop("pen", 1)
        holes[f"{r['course_short']}|{li}|{h}"] = {"on": v["on"], "putts": v["putts"], "s": s, **({"steps": v["steps"]} if v.get("steps") is not None else {}), **({"st": v["st"]} if v.get("st") else {})}
    return {"day": r["date"], "holes": holes}

RAW = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(R0 + "data/raw/caddie/*.json"))]
PICK = [r for r in RAW if r["date"] in ("2026-12-01", "2026-12-15")]
DAYS = {r["date"]: to_phone(r) for r in PICK}

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        cards = "()=>document.querySelectorAll('#rounds .rcard').length"
        # ① 沒有紀錄
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_selector(".srcsw2 button"); await pg.wait_for_timeout(300)
        on = await pg.evaluate("()=>[...document.querySelectorAll('.srcsw2 button')].map(b=>b.textContent+(b.classList.contains('on')?'*':''))")
        check("沒有紀錄：預設範例", on == ["我的", "範例*"], on)
        n0 = await pg.evaluate(cards); full = len([r for r in SITE if r["cat"] == "full"])
        check("範例＝網站上的場次", n0 == full, (n0, full))
        await pg.screenshot(path=O + "1demo.png")
        await pg.click(".srcsw2 button:first-child"); await pg.wait_for_timeout(300)
        t = await pg.evaluate("()=>(document.querySelector('.srcempty')||{}).textContent||''")
        check("我的：空狀態", "按「儲存這一場」，這裡就會出現" in t and await pg.evaluate(cards) == 0, t)
        await pg.screenshot(path=O + "2empty.png")
        await pg.reload(); await pg.wait_for_timeout(400)
        check("切換記住（重新整理還是我的）", await pg.evaluate("()=>localStorage.getItem('mi-src')") == "mine" and await pg.evaluate("()=>!!document.querySelector('.srcempty')"))
        # ② 有桿弟紀錄
        await pg.evaluate("(d)=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify(d));}", DAYS); await pg.reload(); await pg.wait_for_selector(".srcsw2 button"); await pg.wait_for_timeout(300)
        check("沒按「儲存這一場」的不列（預設範例）", await pg.evaluate(cards) == full)
        await pg.evaluate("()=>{localStorage.removeItem('mi-src');localStorage.setItem('mi-caddie-saved',JSON.stringify({'2026-12-01|楊梅':'x','2026-12-15|第一':'x'}));}"); await pg.reload(); await pg.wait_for_selector(".srcsw2 button"); await pg.wait_for_timeout(300)
        on = await pg.evaluate("()=>[...document.querySelectorAll('.srcsw2 button')].map(b=>b.textContent+(b.classList.contains('on')?'*':''))")
        check("有紀錄：預設我的", on == ["我的*", "範例"], on)
        got = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rcard')].map(c=>[c.querySelector('.rdate').textContent,c.querySelector('.rname').textContent,+c.querySelector('.rtot b').textContent,c.querySelector('.rstk b').textContent,[...c.querySelectorAll('.rsc .c b')].map(x=>x.textContent).join(',')])")
        check("我的：2 場、最新在上", len(got) == 2 and got[0][0] == "12/15", got)
        for g, r in zip(got, sorted(PICK, key=lambda r: r["date"], reverse=True)):
            s = next(x for x in SITE if x["date"] == r["date"] and x["short"] == r["course_short"])
            lv = ",".join((str(d) if d > 0 else "●" if d == 0 else "−" + str(-d)) for d in (x[6] - x[1] for x in s["holes"]))
            check(f"{r['date']} {r['course_short']}：總桿 {g[2]}、推桿 {g[3]} 和網站一樣、每洞一樣", g[2] == s["strokes"] and g[3] == str(s["putts"]) and g[4] == lv, (g, s["strokes"], s["putts"], lv))
        A = await pg.evaluate("()=>Object.keys(JSON.parse(localStorage.getItem('mi-caddie-rounds')||'{}')).sort()")
        check("存了一份到 mi-caddie-rounds", A == ["2026-12-01|楊梅", "2026-12-15|第一"], A)
        await pg.screenshot(path=O + "3mine.png")
        await pg.click("#rounds .rcard"); await pg.wait_for_timeout(300)
        if W < 900: await pg.locator(".rdet").scroll_into_view_if_needed()
        await pg.click(".dtabs button:first-child"); await pg.wait_for_timeout(300)
        tot = await pg.evaluate("()=>[...document.querySelectorAll('.rt tr.tot')].map(r=>r.textContent)")
        check("明細有前後九的合計", len(tot) == 2, tot)
        await pg.screenshot(path=O + "4detail.png", full_page=W < 900)
        # 數據頁：還是範例
        await pg.goto(BASE + "data.html"); await pg.wait_for_timeout(500)
        t = await pg.evaluate("()=>(document.querySelector('.srcdemo')||{}).textContent||''")
        check("數據頁寫「範例」", "範例" in t, t); await pg.screenshot(path=O + "5data.png")
        # 切回範例
        await pg.goto(BASE + "index.html"); await pg.wait_for_timeout(400); await pg.click(".srcsw2 button:last-child"); await pg.wait_for_timeout(300)
        check("切回範例：原本的場次都在", await pg.evaluate(cards) == full)
        await pg.goto(BASE + "data.html"); await pg.wait_for_timeout(300)
        check("範例時數據頁不寫", not await pg.evaluate("()=>!!document.querySelector('.srcdemo')"))
        # ③ 桿弟頁：打開也存一份；桿弟自己的紀錄不動
        await pg.goto(BASE + "caddie.html"); await pg.evaluate("(d)=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.setItem('mi-caddie-days',JSON.stringify(d));}", DAYS); await pg.reload(); await pg.wait_for_timeout(1500)
        A = await pg.evaluate("()=>Object.keys(JSON.parse(localStorage.getItem('mi-caddie-rounds')||'{}')).sort()")
        d2 = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-days')||'{}')")
        core = lambda D: {k: {h: [v.get("on"), v.get("putts"), [[x.get(q) for q in ("c", "t", "f", "l", "hz", "pen")] for x in v["s"]]] for h, v in d["holes"].items()} for k, d in D.items()}   # 桿弟自己會補圖上的位置（p、fr），其他不能變
        check("桿弟頁也存一份、桿弟的紀錄不動", A == ["2026-12-01|楊梅", "2026-12-15|第一"] and core(d2) == core(DAYS), A)
        # ④ 桿弟「成績明細」的「儲存這一場」：正式模式有，按了存進「成績→我的」、可以再按一次更新；預覽沒有這顆
        SETDAY = "([m,nl])=>{const day=new Date().toLocaleDateString('sv');localStorage.clear();localStorage.__cad_noask=1;const h={};for(let j=0;j<nl;j++)for(let i=1;i<=9;i++)h['南寶|'+j+'|'+i]={s:[],on:3,putts:2,st:Date.now()+j*100+i};localStorage.setItem(m==='view'?'mi-caddie-view':'mi-caddie-shots',JSON.stringify({day,holes:h}));localStorage.setItem('mi-caddie-mode',JSON.stringify({day,mode:m,d:day,man:true}));localStorage.setItem('mi-caddie',JSON.stringify([CI,0,'南寶',0,day]));}".replace("CI", str(CI))
        await pg.evaluate(SETDAY, ["live", 1]); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.click(".cad-card"); await pg.wait_for_timeout(400)
        check("只記了 9 洞（南寶要 18 洞）：沒有「儲存這一場」", await pg.evaluate("()=>!!document.querySelector('.cad-sheet .cad-log') && !document.querySelector('.cad-sheet .mysave')"))
        await pg.evaluate(SETDAY, ["live", 2]); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.click(".cad-card"); await pg.wait_for_timeout(400)
        t0 = await pg.evaluate("()=>(document.querySelector('.cad-sheet .mysave')||{}).textContent||''")
        await pg.screenshot(path=O + "6save.png")
        await pg.click(".cad-sheet .mysave"); await pg.wait_for_timeout(200)
        t1 = await pg.evaluate("()=>[document.querySelector('.cad-sheet .mysave').textContent, document.querySelector('.cad-sheet .cad-log .lm').textContent, Object.keys(JSON.parse(localStorage.getItem('mi-caddie-saved')||'{}'))]")
        check("正式：「儲存這一場」→ 已存、變成「更新這一場」", t0 == "儲存這一場" and t1[0] == "更新這一場" and "已存到" in t1[1] and len(t1[2]) == 1, (t0, t1))
        await pg.screenshot(path=O + "7saved.png")
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector(".srcsw2 button"); await pg.wait_for_timeout(300)
        g = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rcard')].map(c=>[c.querySelector('.rname').textContent,+c.querySelector('.rtot b').textContent])")
        check("存了的那一場在「成績→我的」", g == [["南寶", 90]], g)
        await pg.goto(BASE + "caddie.html"); await pg.evaluate(SETDAY, ["view", 2]); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.click(".cad-card"); await pg.wait_for_timeout(400)
        check("預覽的成績明細沒有「儲存這一場」", await pg.evaluate("()=>!!document.querySelector('.cad-sheet') && !document.querySelector('.cad-sheet .mysave')"))
        check("沒有 JS 錯誤", not errs, errs[:5])
        await b.close()
    print("全部通過" if all(ok) else f"失敗 {ok.count(False)} 項"); sys.exit(0 if all(ok) else 1)

asyncio.run(main())
