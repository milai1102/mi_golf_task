# 看作者的高爾夫球資料（authorview.js，使用者 2026-12-18）：
# ① 一場都沒有：場次、統計三張圖卡「看範例｜記一場｜錄揮桿」，沒有範例卡片
# ② 按「看作者的高爾夫球資料」：成績四頁和桿弟「依紀錄」的數字和改版前的網站（REF_DIR 的 reports/*.html，預設 git origin/main 之前的一版）一樣；
#    標題寫「作者打過 N 場」、頁籤收起來、右下角「返回」（手機的改版方案一）、內容的位置和關掉前一樣；這台裝置自己的資料（mi-* 除了 mi-av*）一個位元組都沒變
# ③ 「返回」：回到空的、自己的資料一樣沒變、mi-av / mi-av-data 拿掉
# ④ 作者把同一個檔用「匯入備份」放進來變成自己的：場次和看作者的高爾夫球資料時一樣，而且不顯示「正在看作者的高爾夫球資料」
# 用法：AV_URL=http://127.0.0.1:埠/reports/ REF=舊網站的 reports 資料夾 python3 tests/authorview.py [dark|light] [寬度]
import asyncio, json, os, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("AV_URL", "http://127.0.0.1:8765/reports/"); REF = os.environ.get("REF", "")
SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/authorview_{SCH}{W}_"; os.makedirs("/tmp/golf_tests", exist_ok=True); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
def rep(path):
    s = open(path, encoding="utf-8").read(); return json.JSONDecoder().raw_decode(s[s.index("const REPORT = ") + 15:])[0]
SKIPK = ("lmine", "lempty")
TGK = ("targets", "target", "targetLabel", "legendNote", "note")   # 個人目標（推桿 40、總桿 95…）2026-12-18 起預設不放：和改版前比的時候不比這些
def _nt(o): return {k: _nt(v) for k, v in o.items() if k not in TGK} if isinstance(o, dict) else [_nt(v) for v in o] if isinstance(o, list) else o
def norm(secs): return json.loads(json.dumps([_nt({k: v for k, v in x.items() if k not in ("short",)}) for x in secs if x.get("kind") not in SKIPK], ensure_ascii=False))
OWN = {"mi-caddie-ref": json.dumps({"on": 1, "c": {"一號木桿": [200, 0]}}), "mi-caddie-shots": json.dumps({"day": "2026-12-18", "holes": {"南寶|0|5": {"s": [{"p": [1, 2], "c": "一號木桿", "t": 1}]}}}), "mi-theme": "dark" if SCH == "dark" else "light", "mi-swing-hand": "R"}
DUMP = "()=>{const o={};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);o[k]=localStorage.getItem(k)}return o}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 860}, device_scale_factor=2, color_scheme=SCH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL + "index.html"); await pg.evaluate("o=>{localStorage.clear();for(const k in o)localStorage.setItem(k,o[k])}", OWN); await pg.reload(); await pg.wait_for_timeout(800)
        # ①
        txt = await pg.locator(".lfirst .rz-f b").all_inner_texts(); check("① 空的：三張圖卡", txt == ["看範例", "記一場", "錄揮桿"], txt)
        check("① 去哪裡：看範例是按鍵、記一場 → 桿弟的上場、錄揮桿 → 影片", await pg.locator(".lfirst button.go").count() == 1 and await pg.locator(".lfirst a").evaluate_all("a=>a.map(x=>x.getAttribute('href'))") == ["caddie.html#start", "swing.html"])
        check("① 沒有範例卡片", await pg.locator(".rcard,.lsmp").count() == 0 and await pg.evaluate("()=>!REPORT.sections.some(s=>s.sample)"))
        await pg.screenshot(path=O + "1empty.png", full_page=False)
        for pgname in ("data.html",):
            await pg.goto(URL + pgname); await pg.wait_for_timeout(500)
            check(f"① {pgname} 也有同樣三張", await pg.locator(".lfirst .rz-f").count() == 3)
        await pg.goto(URL + "courses.html"); await pg.wait_for_timeout(800)
        check("① 球場頁是球場收集（0 座）、沒有那三張", await pg.locator(".cl-num b").text_content() == "0" and await pg.locator(".lfirst").count() == 0)
        before = await pg.evaluate(DUMP)
        # ②
        await pg.goto(URL + "index.html"); await pg.wait_for_timeout(500)
        await pg.locator(".lfirst button.go").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1500)
        check("② 沒有橘色框", await pg.locator(".av-top,.av-bar").count() == 0)
        check("② 標題寫「作者打過 N 場」、頁籤收起來、右下角「返回」", (await pg.locator(".rz-h").inner_text()).startswith("作者打過 ") and not await pg.locator("#ptabs").is_visible() and await pg.locator("body > .bksq").inner_text() == "‹\n返回" and await pg.locator(".av-pill").count() == 0)
        L = "()=>({tabh:getComputedStyle(document.body).getPropertyValue('--tabh'),y:Math.round(document.querySelector('.rsub').getBoundingClientRect().bottom)})"
        lay_on = await pg.evaluate(L)
        check("② 場次最下面沒有「用桿弟記你的第一場」（右下角「返回」就離開）", await pg.locator("#mine a[href='caddie.html']").count() == 0)
        await pg.screenshot(path=O + "2av_index.png")
        if REF:
            for pgname in ("index.html", "data.html"):
                await pg.goto(URL + pgname); await pg.wait_for_timeout(1200)
                got = norm(await pg.evaluate("()=>REPORT.sections")); want = norm(rep(os.path.join(REF, pgname))["sections"])
                if pgname == "data.html":   # 統計頁減法（使用者 2026-12-19）：只留三張，舊網站多的差點、推桿不比
                    check("② data.html 只有球桿距離、總桿、參考差點、洞型四張", [g.get("id") for g in got] == ["club-distance", "score-trend", "hcp-trend", "score-par"], [g.get("id") for g in got])
                    want = [w for w in want if w.get("id") in ("club-distance", "score-trend", "hcp-trend", "score-par")]
                diff = [w.get("id") for g, w in zip(got, want) if g != w]
                check(f"② {pgname}：{len(got)} 張和改版前的網站一樣", len(got) == len(want) and not diff, (len(got), len(want), diff[:5]))
                if pgname == "data.html": await pg.screenshot(path=O + "2av_data.png")
            await pg.goto(URL + "caddie.html"); await pg.wait_for_timeout(2500)
            m = await pg.evaluate("()=>{const s=REPORT.sections.find(x=>x.kind==='caddie');return s&&s.model}")
            m0 = [x for x in rep(os.path.join(REF, "caddie.html"))["sections"] if x.get("kind") == "caddie"][0]["model"]
            same = {k: (m or {}).get(k) == m0.get(k) for k in ("clubs", "bag", "lat", "cov", "E")}
            check("② 桿弟「依紀錄」的球桿樣本、球袋、左右偏差和改版前一樣", all(same[k] for k in ("clubs", "bag", "lat", "cov")), same)
            await pg.screenshot(path=O + "2av_caddie.png")
        for pgname in ("swing.html", "about.html"):
            await pg.goto(URL + pgname); await pg.wait_for_timeout(800)
            check(f"② {pgname} 沒有「範例」鍵、沒有橘色框", await pg.locator(".av-pill,.av-bar").count() == 0)
        await pg.screenshot(path=O + "2av_about.png")
        mid = await pg.evaluate(DUMP)
        VISIT = ("mi-res", "mi-persist", "mi-caddie", "mi-caddie-force", "mi-caddie-log", "mi-backup-state", "mi-last-page", "mi-caddie-last", "mi-swing-ring")   # 只是打開那一頁就會寫的狀態（選的球場、操作紀錄、除錯紀錄的備份、最後看的那一頁、提醒），和看不看作者的高爾夫球資料無關
        mine = lambda d: {k: v for k, v in d.items() if not k.startswith("mi-av") and k not in VISIT}
        check("② 自己的資料一個位元組都沒變", mine(mid) == mine(before), [k for k in set(mine(mid)) | set(mine(before)) if mid.get(k) != before.get(k)])
        # ③
        await pg.goto(URL + "data.html"); await pg.wait_for_timeout(800)
        await pg.screenshot(path=O + "3data.png"); await pg.locator("body > .bksq").click(); await pg.wait_for_url("**/index.html"); await pg.wait_for_timeout(1500)
        after = await pg.evaluate(DUMP)
        check("③ 「返回」：mi-av、mi-av-data 拿掉", "mi-av" not in after and "mi-av-data" not in after)
        check("③ 自己的資料一個位元組都沒變", mine(after) == mine(before), [k for k in set(mine(after)) | set(mine(before)) if after.get(k) != before.get(k)])
        check("③ 按「返回」：回到空的、頁籤回來", await pg.locator(".lfirst .rz-f").count() == 3 and await pg.locator("#ptabs").is_visible() and await pg.locator("body > .bksq").count() == 0)
        await pg.goto(URL + "index.html"); await pg.evaluate("o=>{localStorage.clear();for(const k in o)localStorage.setItem(k,o[k])}", OWN)
        # 開關前後內容位置：自己有資料（匯入作者的檔當自己的）時和範例開著時比，頁首高度、切換列的位置要一樣
        lay_off = None
        # ④
        fp = os.environ.get("AV_FILE", R0 + "reports/author_data.json")
        await pg.goto(URL + "about.html#backup"); await pg.wait_for_timeout(600)
        async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
        await (await fc.value).set_files(fp); await pg.wait_for_timeout(500)
        await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(1500)
        await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        n_own = await pg.evaluate("()=>{const s=REPORT.sections.find(x=>x.kind==='roundlist');return s?s.data.length:0}")
        lay_off = await pg.evaluate(L)
        check("④ 內容位置：範例開著和自己的資料一樣（--tabh、頁首、切換列）", lay_on == lay_off, (lay_on, lay_off))
        check("④ 匯入備份變成自己的：場次出現、不是「正在看作者的高爾夫球資料」", n_own > 30 and await pg.locator(".av-top,.av-bar,.av-pill,body > .bksq").count() == 0, n_own)
        if REF:
            got = norm(await pg.evaluate("()=>REPORT.sections")); want = norm(rep(os.path.join(REF, "index.html"))["sections"])
            check("④ 和改版前的網站一樣", got == want)
        check("沒有程式錯誤", not errs, errs[:3])
        await b.close()
    print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過")
asyncio.run(main())
