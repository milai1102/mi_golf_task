# 成績 → 球場：球場收集的挑戰（使用者 2026-12-19）。
# 計數、里程碑、縣市數、排行、小卡、「看成績 ›」篩選、「在桿弟規劃 ›」，都和 Python 從 data/course_model（course_index）和作者的檔另外算的比。
# 用法：COL_URL=http://127.0.0.1:埠/reports/ python3 tests/collect.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/col_*
import asyncio, collections, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadlib
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; sys.path.insert(0, R0 + 'src')
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("COL_URL", "http://localhost:8765/reports/")
OUTD = os.environ.get("COL_OUT", "/tmp/golf_tests"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/col_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)

# ---- 另外算的答案 ----
from report.coursedata import course_index
IDX = course_index([]); TW = [c for c in IDX if c["z"] != "國外"]; N = len(TW)
A = json.load(open(R0 + "reports/author_data.json", encoding="utf-8"))
RS = [(r["r"][16], r["r"][1], r["r"][6], r["r"][4]) for r in A["rounds"]]      # 簡稱、日期、總桿、類別
by = collections.defaultdict(list)
for s, d, st, cat in RS: by[s].append((d, st, cat))
def best(rs):
    for k in ("full_18", "short_course", "nine"):
        v = [st for d, st, c in rs if c == k and st is not None]
        if v: return min(v)
PL = {s: dict(n=len(v), best=best(v), last=max(d for d, _, _ in v), first=min(d for d, _, _ in v)) for s, v in by.items()}
K = sum(1 for c in TW if c["s"] in PL)
COS = collections.defaultdict(list)
for c in TW: COS[c["co"]].append(c["s"])
FULL = sum(1 for co, ss in COS.items() if any(s in PL for s in ss))
TOP = sorted(PL.items(), key=lambda kv: (-kv[1]["n"], kv[1]["best"] if kv[1]["best"] is not None else 9e9, [-ord(x) for x in kv[1]["last"]]))[:3]
YR = str(datetime.date.today().year); NEW = sorted((v["first"], s) for s, v in PL.items() if v["first"][:4] == YR)
MS = [m for m in (1, 5, 10, 20, 30) if m < N] + [N]
print(f"分母 {N}、分子 {K}、縣市 {len(COS)}、足跡 {FULL}、前三 {[(s, v['n']) for s, v in TOP]}、今年新打 {len(NEW)}")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def new(author=True):
            ctx = await b.new_context(viewport={"width": W, "height": 900}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
            if author: await cadlib.author(ctx)
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None); return ctx, pg, errs
        # ---------- 看作者的資料 ----------
        ctx, pg, errs = await new(); await pg.goto(BASE + "courses.html"); await pg.wait_for_selector(".cl-hero .cl-num b"); await pg.wait_for_timeout(800)
        T = lambda sel: pg.evaluate("s=>{const e=document.querySelector(s);return e?e.textContent.trim():null}", sel)
        check("分子", await T(".cl-num b") == str(K), await T(".cl-num b")); check("分母", (await T(".cl-num span")) == f"/ {N}", await T(".cl-num span"))
        check("百分比", (await T(".cl-pct b")) == f"{round(100 * K / N)}%", await T(".cl-pct b"))
        nxt = next(m for m in MS if m > K); check("下一個里程碑", await T(".cl-next") == f"再 {nxt - K} 座 → 解鎖「{ {5:'五座',10:'十座球場',20:'二十座',30:'三十座'}.get(nxt, '全台制霸') }」", await T(".cl-next"))
        check("徽章數字和達到的", await pg.evaluate("()=>[...document.querySelectorAll('.cl-b')].map(b=>[+b.querySelector('i').textContent,b.classList.contains('on')])") == [[m, K >= m] for m in MS])
        ab = sorted(s for s in PL if s in {c["s"] for c in IDX if c["z"] == "國外"})
        check("國外一行", (await T(".cl-abroad")) == (f"國外 {len(ab)} 座：" + "、".join(c["s"] for c in IDX if c["s"] in ab)), await T(".cl-abroad"))
        check("足跡縣市", await T(".cl-cty") == f"足跡 {FULL} / {len(COS)} 個縣市", await T(".cl-cty"))
        check("沒有區域那排、沒有揮桿圖、沒有洞號", await pg.locator(".fchip,.maps,.cstat,svg.cl-hole").count() == 0)
        got = await pg.evaluate("()=>[...document.querySelectorAll('.cl-map .pn.got')].map(g=>g.dataset.s).sort()")
        check("實心點＝打過的台灣球場", got == sorted(c["s"] for c in TW if c["s"] in PL), got)
        check("空心點＝沒打過", await pg.locator(".cl-map .pn.l0").count() == N - K)
        lv = await pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('.cl-map .ld path')].map(p=>[p.dataset.co,p.dataset.lv]))")
        exp = {co: ("3" if all(s in PL for s in ss) else "1" if sum(s in PL for s in ss) / len(ss) < .5 and any(s in PL for s in ss) else "2" if any(s in PL for s in ss) else "0") for co, ss in COS.items()}
        check("縣市顏色階", all(lv.get(co) == v for co, v in exp.items()) and all(v == "x" for co, v in lv.items() if co not in COS), (lv, exp))
        rows = await pg.evaluate("()=>[...document.querySelectorAll('.cl-row')].map(r=>[r.querySelector('.nm').textContent,r.querySelector('.n').textContent,r.querySelector('.bs').textContent,r.getAttribute('href')])")
        check("前三名", [(r[0], r[1], r[2]) for r in rows] == [(s, f"{v['n']} 場", f"最好 {v['best']}" if v["best"] is not None else "") for s, v in TOP], rows)
        import urllib.parse
        check("前三名連到場次篩選", all(r[3] == "index.html#c=" + urllib.parse.quote(r[0], safe="") for r in rows))
        nw = await T(".cl-new"); check("今年新打", (nw == f"今年新打 {len(NEW)} 座：" + "、".join(s for _, s in NEW[:5]) + ("等" if len(NEW) > 5 else "")) if NEW else nw is None, nw)
        await pg.screenshot(path=O + "1author.png", full_page=True); await pg.wait_for_timeout(600)
        # 小卡：打過的
        s1 = TOP[0][0]; v = PL[s1]
        async def tap(s): await pg.evaluate("s=>document.querySelector(`.cl-map .pn[data-s=\"${s}\"]`).dispatchEvent(new MouseEvent('click',{bubbles:true}))", s); await pg.wait_for_timeout(500)
        await tap(s1); md = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
        check("小卡（打過）", await T(".cl-card .cc-m") == f"打過 {v['n']} 次・最好 {v['best']}・最近 {md(v['last'])}" and (await T(".cl-card .cc-t")).startswith(s1), await T(".cl-card .cc-m"))
        check("小卡按鍵＝看成績", await pg.evaluate("()=>document.querySelector('.cl-card .cc-go').getAttribute('href')") == "index.html#c=" + urllib.parse.quote(s1, safe=""))
        await pg.locator(".cl-mapw").screenshot(path=O + "2card_played.png")
        s0 = next(c["s"] for c in TW if c["s"] not in PL and c["c"]); await tap(s0)
        check("小卡（沒打過）", "還沒打過" in await T(".cl-card .cc-m") and await T(".cl-card .cc-go") == "在桿弟規劃 ›", await T(".cl-card .cc-m"))
        await pg.locator(".cl-mapw").screenshot(path=O + "3card_unplayed.png")
        href = await pg.evaluate("()=>document.querySelector('.cl-card .cc-go').getAttribute('href')"); check("規劃連結", href == "caddie.html#course=" + urllib.parse.quote(s0, safe=""), href)
        await pg.evaluate("()=>document.querySelector('.cl-card .cc-x').click()"); check("✕ 關小卡", await pg.evaluate("()=>document.querySelector('.cl-card').hidden"))
        # 看成績 ›：場次頁只看那座
        await pg.goto(BASE + "index.html#c=" + urllib.parse.quote(s1, safe="")); await pg.wait_for_selector(".rlist .rcard"); await pg.wait_for_timeout(600)
        names = await pg.evaluate("()=>[...document.querySelectorAll('.rlist .rcard .rname')].map(e=>e.textContent)")
        check("場次頁只列這座球場", len(names) == PL[s1]["n"] and set(names) == {s1}, names)
        check("最上面「只看 X ✕」", await T(".rfilt span") == f"只看 {s1}")
        await pg.screenshot(path=O + "4filter.png")
        await pg.click(".rfilt button"); await pg.wait_for_timeout(500)
        n_all = await pg.locator(".rlist .rcard").count(); check("點 ✕ 回到全部場次", n_all == len(RS) and await pg.locator(".rfilt").evaluate("e=>e.hidden"), n_all)
        # 在桿弟規劃 ›
        await pg.goto(BASE + "courses.html"); await pg.wait_for_selector(".cl-num b"); await pg.wait_for_timeout(500); await tap(s0)
        await pg.click(".cl-card .cc-go"); await pg.wait_for_url("**/caddie.html**"); await pg.wait_for_timeout(2500)
        sel = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie')||'null')"); mode = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-mode')||'null')")
        check("桿弟選好那座球場、規劃（預覽）", sel and sel[2] == s0 and mode and mode.get("mode") == "view", (sel, mode))
        check("桿弟頁上寫著那座球場", s0 in (await pg.evaluate("()=>document.querySelector('.cad-course')?document.querySelector('.cad-course').textContent:document.body.innerText.slice(0,400)")))
        await pg.screenshot(path=O + "5caddie.png")
        check("網址的 # 拿掉", await pg.evaluate("()=>location.hash") == "")
        check("沒有頁面錯誤（作者）", not errs, errs); await ctx.close()
        # ---------- 空的訪客 ----------
        ctx, pg, errs = await new(False); await pg.goto(BASE + "courses.html"); await pg.wait_for_selector(".cl-num b"); await pg.wait_for_timeout(800)
        T = lambda sel: pg.evaluate("s=>{const e=document.querySelector(s);return e?e.textContent.trim():null}", sel)
        check("空：0 / N", await T(".cl-num b") == "0" and await T(".cl-num span") == f"/ {N}")
        check("空：打完第一場", await T(".cl-next") == "打完第一場，這裡就開始收集")
        check("空：沒有排行、全白點", await pg.locator(".cl-rank .cl-row").count() == 0 and await pg.locator(".cl-map .pn.got").count() == 0 and await pg.locator(".cl-map .pn.l0").count() == N)
        check("空：沒有「還沒有成績」的大塊", await pg.locator(".lfirst").count() == 0)
        await pg.screenshot(path=O + "6empty.png", full_page=True)
        check("沒有頁面錯誤（空）", not errs, errs); await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
