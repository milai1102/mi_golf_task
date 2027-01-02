# 資料與備份（backup.js，使用者 2026-12-16）：
# ①匯出：設定 → 備份「匯出備份」得到一個 JSON 檔，包了該包的鍵、沒包不該包的；記下上次備份；②清空後匯入：每一個鍵都和原本一樣；
# ③合併：手機上有第 3 場、檔案有第 1、2 場 → 三場都在；同一場兩邊都有，新的為準；④壞檔、別的檔：寫原因、什麼都不動；
# ⑤提醒：超過 7 天而且有新紀錄才在成績、設定頁跳；「之後再說」隔 3 天；備份後沒有新紀錄不跳；桿弟頁不跳；
# ⑥桿弟：記完一場不問備份（使用者 2026-12-25；打完的卡片在 tests/roundend.py）。
# 用法：BK_URL=http://127.0.0.1:PORT/reports tests/backup.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/bk_*
import asyncio, json, sys, os, datetime
from playwright.async_api import async_playwright
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("BK_URL", "http://localhost:8765/reports").rstrip("/")
OD = os.environ.get("BK_SHOTS", "/tmp/golf_tests"); os.makedirs(OD, exist_ok=True); O = f"{OD}/bk_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
TODAY = datetime.date.today(); D = lambda n: (TODAY - datetime.timedelta(days=n)).isoformat()
T = lambda n, h=8: int(datetime.datetime.combine(TODAY - datetime.timedelta(days=n), datetime.time(h)).timestamp() * 1000)
def rnd(day, t, holes=2):
    return {"day": day, "holes": {f"楊梅|0|{k + 1}": {"s": [{"p": [100 + k, 200], "c": "一號木桿", "t": t + k * 600000}], "pen": 0, "putts": 2, "on": 2, "steps": 3, "st": t + k * 600000 + 300000} for k in range(holes)}}
R1, R2, R3 = rnd(D(5), T(5)), rnd(D(3), T(3), 3), rnd(D(1), T(1), 4)
SEED = {
    "mi-caddie-ref": json.dumps({"use": "set", "c": {"一號木桿": [210, 0, 1], "8鐵": [130, 0, 1]}}),
    "mi-caddie-days": json.dumps({D(5): R1}),
    "mi-caddie-post": json.dumps({D(3): R2}),
    "mi-caddie-shots": json.dumps({"day": TODAY.isoformat(), "holes": {}}),
    "mi-caddie-view": json.dumps({"day": D(2), "holes": {"楊梅|0|1": {"s": [], "pen": 0}}}),
    "mi-caddie-photo": "0",
    "mi-caddie-log": json.dumps([{"t": "2026-12-10T01:00:00.000Z", "ev": "score", "c": "楊梅"}]),
    "mi-swing-hand": "L", "mi-swing-lens": "1", "mi-swing-debug": "1", "mi-swing-tgt2": json.dumps({"d": 150, "sz": "中"}),
    "mi-theme": "dark" if SCH == "dark" else "light",
    "mi-caddie-rounds": json.dumps({f"{D(20)}|楊梅": {"date": D(20), "course_short": "楊梅", "holes": {"1": {"on": 2, "putts": 2, "st": T(20), "shots": [{"t": T(20)}]}}}, f"{D(18)}|楊梅": {"date": D(18), "course_short": "楊梅", "holes": {"1": {"on": 3, "putts": 2, "st": T(18), "shots": [{"t": T(18)}]}}}}),   # 桿弟只留 14 天，更早的只剩這一份；設定頁打開時也會把桿弟的場次轉一份進來（2026-12-26 起，和成績頁一樣）
    "mi-caddie-saved": json.dumps({f"{D(20)}|楊梅": "2026-12-11T10:00:00.000Z"}),
    "mi-src": "mine",
}
SKIPPED = {"mi-caddie-mode": json.dumps({"day": TODAY.isoformat(), "mode": "live"}), "mi-res": "data.html", "mi-swing-crumb": "{}", "mi-swing-sharen": "5", "mi-persist": "1", "mi-caddie-avview": json.dumps({"day": TODAY.isoformat(), "holes": {}})}
SETLS = "o=>{localStorage.clear();for(const k in o)localStorage.setItem(k,o[k]);}"
DUMP = "()=>{const o={};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);o[k]=localStorage.getItem(k);}return o;}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", accept_downloads=True)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(BASE + "/about.html"); await pg.evaluate(SETLS, {**SEED, **SKIPPED}); await pg.reload(); await pg.wait_for_timeout(600)
        SEED["mi-caddie-rounds"] = await pg.evaluate("()=>localStorage.getItem('mi-caddie-rounds')"); check("桿弟的兩場也轉好在成績裡（共 4 場）", len(json.loads(SEED["mi-caddie-rounds"])) == 4)
        VAL = "()=>document.querySelector('.sx-bak .sx-v').textContent"
        check("設定頁：「備份」一列寫「還沒備份」，點了進備份頁（#backup）、頁籤收起來、右下角「返回」", await pg.evaluate(VAL) == "還沒備份" and await pg.locator(".bk-box").count() == 0)
        await pg.click(".sx-bak"); await pg.wait_for_timeout(200)
        check("備份頁：網址 #backup、頁籤收起來、右下角「返回」", pg.url.endswith("#backup") and not await pg.locator("#ptabs").is_visible() and await pg.locator(".bksq").is_visible(), pg.url)
        check("備份頁：兩顆鍵、還沒備份過", await pg.locator(".bk-box .bk-b").count() == 2 and (await pg.locator(".bk-last").text_content()) == "還沒備份過")
        hb = await pg.evaluate("()=>[...document.querySelectorAll('.bk-box .bk-b')].map(e=>e.getBoundingClientRect().height)")
        check(f"按鍵夠大（{hb}）", all(x >= 44 for x in hb), hb)
        await pg.locator(".bk-box").scroll_into_view_if_needed(); await pg.screenshot(path=O + "01about.png")
        # ① 匯出
        async with pg.expect_download() as dl: await pg.locator(".bk-box .bk-b.go").click()
        d = await dl.value; fp = O + "export.json"; await d.save_as(fp); F = json.load(open(fp, encoding="utf-8"))
        print("   檔名", d.suggested_filename)
        check("檔名：網站名_備份_YYYYMMDD.json", d.suggested_filename.endswith("_備份_" + TODAY.strftime("%Y%m%d") + ".json") and " " not in d.suggested_filename, d.suggested_filename)
        check("檔案有格式版本、版號、匯出時間、裝置", F.get("app") == "mi-golf-backup" and F.get("fmt") == 1 and F.get("ver") and F.get("exported") and F.get("ua"), {k: F.get(k) for k in ("app", "fmt", "ver", "exported", "ua")})
        check("包了全部該包的鍵", all(F["keys"].get(k) == v for k, v in SEED.items()), set(SEED) - set(F["keys"]))
        check("沒包今天的狀態、暫存", not (set(SKIPPED) & set(F["keys"])), set(SKIPPED) & set(F["keys"]))
        await pg.wait_for_timeout(300); lt = await pg.locator(".bk-last").text_content()
        check(f"記下上次備份（{lt}）", lt == f"上次備份：{TODAY.month}/{TODAY.day}" and await pg.evaluate("()=>!!localStorage.getItem('mi-backup-last')"), lt)
        await pg.click(".bksq"); await pg.wait_for_timeout(300)
        check("「返回」：回到設定、頁籤出現、那一列變成「上次 M/D」", "#" not in pg.url and await pg.locator("#ptabs").is_visible() and await pg.evaluate(VAL) == f"上次 {TODAY.month}/{TODAY.day}", (pg.url, await pg.evaluate(VAL)))
        await pg.go_forward(); await pg.wait_for_timeout(200); check("瀏覽器的下一頁：又是備份頁", await pg.locator(".bk-box").count() == 1)
        await pg.reload(); await pg.wait_for_timeout(500); check("重新整理：還在備份頁；直接打開網址再按「返回」也回到設定", await pg.locator(".bk-box").count() == 1)
        p2 = await ctx.new_page(); await p2.goto(BASE + "/about.html#backup"); await p2.wait_for_timeout(500); await p2.click(".bksq"); await p2.wait_for_timeout(300); check("直接打開 #backup 按「返回」：到設定首頁，不會離開網站", p2.url.endswith("/about.html") and await p2.locator(".sx-bak").count() == 1, p2.url); await p2.close()
        # ② 清空 → 匯入
        await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(400)
        async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
        await (await fc.value).set_files(fp); await pg.wait_for_timeout(400)
        items = await pg.evaluate("()=>document.querySelector('.ask-card small').textContent.replace(/\\u200b/g,'').split('\\n').slice(1)")
        print("   檔案裡有", items, await pg.locator(".ask-card small").text_content())
        check("匯入前列出內容（各桿距離、4 場成績、2 場桿弟紀錄、錄影設定）", "各桿距離" in items and "4 場成績" in items and "2 場桿弟紀錄" in items and "錄影設定" in items, items)
        await pg.screenshot(path=O + "02confirm.png")
        check("按「放回來」之前什麼都沒動", await pg.evaluate("()=>localStorage.getItem('mi-caddie-ref')") is None)
        await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(1500)
        L = await pg.evaluate(DUMP)
        check("放回來後每一個鍵都和原本一樣", all(L.get(k) == v for k, v in SEED.items()), [k for k, v in SEED.items() if L.get(k) != v])
        # ③ 合併：手機有第 3 場（正式，昨天），檔案有第 1、2 場；第 2 場手機上也有但比較舊
        R2old = rnd(D(3), T(3) - 3600000, 1)
        await pg.evaluate(SETLS, {"mi-caddie-days": json.dumps({D(1): R3}), "mi-caddie-post": json.dumps({D(3): R2old}), "mi-caddie-shots": json.dumps({"day": TODAY.isoformat(), "holes": {}}), "mi-caddie-log": json.dumps([{"t": "2026-12-12T01:00:00.000Z", "ev": "vis"}]), "mi-caddie-rounds": json.dumps({f"{D(16)}|楊梅": {"date": D(16), "course_short": "楊梅", "holes": {"1": {"st": T(16)}}}, f"{D(18)}|楊梅": {"date": D(18), "course_short": "楊梅", "holes": {"1": {"st": T(18) - 3600000}}}}), "mi-caddie-saved": json.dumps({f"{D(16)}|楊梅": "2026-12-15T10:00:00.000Z"})})
        await pg.reload(); await pg.wait_for_timeout(400)
        async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
        await (await fc.value).set_files(fp); await pg.wait_for_timeout(400); await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(1500)
        L = await pg.evaluate(DUMP); dy = json.loads(L["mi-caddie-days"]); ps = json.loads(L["mi-caddie-post"])
        check("合併：三場都在（第 1、3 場正式、第 2 場補登）", D(5) in dy and D(1) in dy and D(3) in ps and dy[D(1)] == R3 and dy[D(5)] == R1, (list(dy), list(ps)))
        check("合併：同一場兩邊都有，留新的（檔案的 3 洞）", ps[D(3)] == R2, len(ps[D(3)]["holes"]))
        check("合併：測試紀錄兩邊都留", len(json.loads(L["mi-caddie-log"])) == 2)
        rr = json.loads(L["mi-caddie-rounds"]); sv = json.loads(L["mi-caddie-saved"])
        check("合併：成績場次（mi-caddie-rounds）三場都在、同一場留新的", all(f"{D(k)}|楊梅" in rr for k in (20, 18, 16, 5, 3, 1)) and rr[f"{D(18)}|楊梅"]["holes"]["1"].get("on") == 3, list(rr))
        check("合併：按過儲存的兩邊都留", len(sv) == 2, sv)
        # 反過來：手機上的比較新就留手機的
        R2new = rnd(D(3), T(3) + 7200000, 5)
        await pg.evaluate(SETLS, {"mi-caddie-post": json.dumps({D(3): R2new})}); await pg.reload(); await pg.wait_for_timeout(400)
        async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
        await (await fc.value).set_files(fp); await pg.wait_for_timeout(400); await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(1500)
        L = await pg.evaluate(DUMP); check("合併：手機上那一場比較新就留手機的", json.loads(L["mi-caddie-post"])[D(3)] == R2new)
        # 記錄的時間一樣、手機上事後改過（改的時間 ed，2026-12-18）：留手機的；只看按下去的時間會被檔案蓋掉
        R2ed = json.loads(json.dumps(R2)); R2ed["holes"]["楊梅|0|1"]["s"][0]["c"] = "鐵木桿"; R2ed["holes"]["楊梅|0|1"]["ed"] = T(0, 9)
        await pg.evaluate(SETLS, {"mi-caddie-post": json.dumps({D(3): R2ed})}); await pg.reload(); await pg.wait_for_timeout(400)
        async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
        await (await fc.value).set_files(fp); await pg.wait_for_timeout(400); await pg.locator(".ask-ok").click(); await pg.wait_for_timeout(1500)
        L = await pg.evaluate(DUMP); check("合併：手機上事後改過（ed 比較新）就留手機的", json.loads(L["mi-caddie-post"])[D(3)] == R2ed)
        # ④ 壞檔、別的檔
        bad = {"notjson": "這不是 JSON {", "other": json.dumps({"app": "something", "keys": {}}), "cadlog": json.dumps({"app": "mi-caddie-log", "ver": 1, "log": []}), "newer": json.dumps({"app": "mi-golf-backup", "fmt": 99, "keys": {"mi-theme": "dark"}}), "empty": json.dumps({"app": "mi-golf-backup", "fmt": 1, "keys": {}})}
        await pg.evaluate(SETLS, SEED); await pg.reload(); await pg.wait_for_timeout(1800); before = await pg.evaluate(DUMP)
        for name, txt in bad.items():
            bp = O + "bad_" + name + ".json"; open(bp, "w", encoding="utf-8").write(txt)
            async with pg.expect_file_chooser() as fc: await pg.locator(".bk-box .bk-b:not(.go)").click()
            await (await fc.value).set_files(bp); await pg.wait_for_timeout(400)
            m = await pg.locator(".bk-msg").text_content(); after = await pg.evaluate(DUMP)
            check(f"壞檔（{name}）：寫原因「{m}」、什麼都沒動、沒有「放回來」", m.strip() and {k: v for k, v in after.items() if k != "mi-use"} == {k: v for k, v in before.items() if k != "mi-use"} and await pg.locator(".ask-ok").count() == 0, (m, set(after.items()) ^ set(before.items())))
            if name == "cadlog": await pg.screenshot(path=O + "03bad.png")
        # ⑤ 提醒
        NAG = "()=>!!document.querySelector('.bk-nag')"
        async def at(page, lsobj, wait=1800):
            await pg.goto(BASE + "/" + page); await pg.evaluate(SETLS, lsobj); await pg.reload(); await pg.wait_for_timeout(wait); return await pg.evaluate(NAG)
        iso = lambda n: (datetime.datetime.utcnow() - datetime.timedelta(days=n)).isoformat() + "Z"
        st = lambda **k: json.dumps(k)
        check("提醒：上次備份 8 天前、之後有新紀錄 → 成績頁跳", await at("index.html", {**SEED, "mi-backup-last": iso(8), "mi-backup-state": st(sig="old")}))
        await pg.screenshot(path=O + "04nag.png")
        check("提醒：小卡在頁籤上面，不蓋到頁籤", await pg.evaluate("()=>document.querySelector('.bk-nag').getBoundingClientRect().bottom<=document.getElementById('ptabs').getBoundingClientRect().top"))
        check("提醒：小卡不蓋住整個畫面（沒有遮罩）", await pg.evaluate("()=>{const r=document.querySelector('.bk-nag').getBoundingClientRect();return r.height<innerHeight*0.4&&!document.querySelector('.ask-bg')}"))
        await pg.locator(".bk-nag .bk-b:not(.go)").click(); await pg.wait_for_timeout(200)
        check("「之後再說」：小卡收起來", not await pg.evaluate(NAG))
        await pg.reload(); await pg.wait_for_timeout(1800); check("「之後再說」之後重新打開：不跳", not await pg.evaluate(NAG))
        s0 = json.loads(await pg.evaluate("()=>localStorage.getItem('mi-backup-state')")); s0["snooze"] -= 4 * 86400000
        await pg.evaluate("s=>localStorage.setItem('mi-backup-state',s)", json.dumps(s0)); await pg.reload(); await pg.wait_for_timeout(1800)
        check("「之後再說」過了 3 天：再跳", await pg.evaluate(NAG))
        check("提醒：上次備份 3 天前 → 不跳", not await at("index.html", {**SEED, "mi-backup-last": iso(3), "mi-backup-state": st(sig="old")}))
        check("提醒：從來沒備份、第一次看到紀錄 8 天前 → 設定頁跳", await at("about.html", {**SEED, "mi-backup-state": st(first=T(8))}))
        await pg.click(".sx-bak"); await pg.wait_for_timeout(200); check("提醒：進備份頁時小卡收起來", not await pg.locator(".bk-nag").is_visible())
        await pg.click(".bksq"); await pg.wait_for_timeout(200)
        async with pg.expect_download(): await pg.locator(".bk-nag .bk-b.go").click()
        await pg.wait_for_timeout(300); check("提醒：在設定頁按「現在備份」，備份那一列馬上變成今天", await pg.evaluate(VAL) == f"上次 {TODAY.month}/{TODAY.day}" and not await pg.evaluate(NAG))
        check("提醒：沒有任何場次紀錄 → 不跳", not await at("index.html", {"mi-caddie-ref": SEED["mi-caddie-ref"], "mi-backup-state": st(first=T(30))}))
        check("提醒：從來沒備份、第一次看到紀錄是今天 → 不跳（記下第一次的時間）", not await at("data.html", SEED) and "first" in json.loads(await pg.evaluate("()=>localStorage.getItem('mi-backup-state')")))
        # 現在備份 → 之後沒有新紀錄，過了 8 天也不跳
        await at("index.html", {**SEED, "mi-backup-last": iso(8), "mi-backup-state": st(sig="old")})
        async with pg.expect_download(): await pg.locator(".bk-nag .bk-b.go").click()
        await pg.wait_for_timeout(300); check("「現在備份」：存好、小卡收起來", not await pg.evaluate(NAG))
        await pg.evaluate("()=>localStorage.setItem('__bk_skew',String(8*86400000))"); await pg.reload(); await pg.wait_for_timeout(1800)
        check("備份後 8 天、沒有新紀錄 → 不跳", not await pg.evaluate(NAG))
        await pg.evaluate("r=>{const o=JSON.parse(localStorage.getItem('mi-caddie-days'));o[r.day]=r;localStorage.setItem('mi-caddie-days',JSON.stringify(o));}", rnd(D(0), T(0), 1)); await pg.reload(); await pg.wait_for_timeout(1800)
        check("備份後 8 天、多了一場 → 跳", await pg.evaluate(NAG))
        for pgn in ("caddie.html", "swing.html", "plan.html"):
            r = await pg.goto(BASE + "/" + pgn)
            if not r or r.status != 200: continue
            await pg.evaluate(SETLS, {**SEED, "mi-backup-last": iso(20), "mi-backup-state": st(sig="old"), "mi-caddie-mode": json.dumps({"day": TODAY.isoformat(), "mode": "live", "d": TODAY.isoformat(), "man": True})}); await pg.reload(); await pg.wait_for_timeout(2500)
            check(f"提醒：{pgn} 不跳", not await pg.evaluate(NAG))
        # ⑥ 桿弟：記完最後一洞不問備份（補登昨天；補登今天會當成規劃）
        await pg.goto(BASE + "/caddie.html"); await pg.wait_for_timeout(300)
        info = await pg.evaluate("()=>{const s=REPORT.sections.find(x=>x.kind==='caddie');const ci=s.data.findIndex(C=>C.short==='楊梅');const C=s.data[ci];return [ci,C.layouts[0].holes.length,C.layouts.length]}")
        ci, nh, nl = info
        async def score(hi, mode):
            await pg.evaluate("([ci,hi,mode])=>{localStorage.clear();const y0=new Date();y0.setDate(y0.getDate()-1);const yd=y0.toLocaleDateString('sv');const td=new Date().toLocaleDateString('sv'),d=mode==='post'?yd:td;localStorage.__cad_noask=1;localStorage.setItem('mi-caddie-ref',JSON.stringify({use:'set',c:{}}));localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',hi,td]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:td,mode,d,man:true,k:'add'}));const H={},t0=Date.now()-hi*900000;for(let k=0;k<hi;k++)H['楊梅|0|'+(k+1)]={s:[{p:[0,0],c:'一號木桿',t:t0+k*900000}],pen:0,putts:2,on:2,steps:3,st:t0+k*900000+60000};const R={day:d,holes:H};if(mode==='post')localStorage.setItem('mi-caddie-post',JSON.stringify({[d]:R}));else localStorage.setItem('mi-caddie-view',JSON.stringify(R));}", [ci, hi, mode])
            await pg.reload(); await pg.wait_for_timeout(2500)
            await pg.click(".cad-finb"); await pg.wait_for_timeout(400)
            for row, v in ((0, "4"), (1, "2"), (2, "3")):
                await pg.locator(".cad-sheet .nums:not([data-f=pen])").nth(row).locator("button", has_text=v).first.click(); await pg.wait_for_timeout(150)
            await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(3500)
            return await pg.evaluate("()=>[...document.querySelectorAll('.ask-card')].some(e=>/備份(今天|這一場)的紀錄/.test(e.textContent.replace(/\\u200b/g,'')))")
        print("   楊梅", nh, "洞，區數", nl)
        check("桿弟：記完第 1 洞不問", not await score(0, "post"))
        check(f"桿弟補登：記完最後一洞（第 {nh} 洞）也不問備份", not await score(nh - 1, "post"))
        await pg.evaluate("()=>localStorage.clear()"); await pg.goto(BASE + "/index.html"); await pg.goto(BASE + "/caddie.html"); await pg.wait_for_timeout(1500)
        check("桿弟規劃：沒有「記錄成績」，不會問備份（2026-12-22）", not await pg.locator(".cad-finb").is_visible())
        check("沒有 JS 錯誤", not errs, errs[:5])
        await b.close()
    print(f"\n{sum(ok)}/{len(ok)} 通過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
