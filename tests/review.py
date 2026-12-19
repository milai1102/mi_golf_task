# 場次明細的「回顧」（使用者 2026-12-19：這一場輸在哪裡）：
# ① 失誤清單：筆數＝場次卡片的「失誤 N」、每一行有洞號和球桿、點一行打開桿弟那一洞
# ② 多花的桿數：四類加起來＝用到的洞的總桿 − 期望；只用 3 場（一般球友的表）時，每一類和 Python 另外算的一樣
# ③ 各桿距離和平常比
# ④ 看作者的高爾夫球資料時「桿弟 ›」用預覽打開，回到我的資料之後自己的成績場次不變
# 用法：RV_URL=http://127.0.0.1:埠/reports/ python3 tests/review.py [dark|light] [寬度] [輸出資料夾]
import asyncio, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/src")
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("RV_URL", "http://127.0.0.1:8793/reports/")
SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
OUT = sys.argv[3] if len(sys.argv) > 3 else "/tmp/golf_tests"; os.makedirs(OUT, exist_ok=True)
ROUNDS = [("揚昇", "2026-12-18"), ("第一", "2026-12-15")]
ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
AD = json.load(open(R0 + "reports/author_data.json"))
from report.caddie import GENERIC_E
CAT_N = ["開球", "攻果嶺", "短切", "推桿"]; LIE = {"TeeBox": "T", "Fairway": "F", "Rough": "R", "Unknown": "R", "Bunker": "B", "Waste": "B", "Green": "G"}
async def tab_review(pg):
    b = pg.locator('.dtabs button:has-text("回顧")').first
    if "on" not in (await b.get_attribute("class") or "").split(): await b.click()
def interp(t, d):
    if d <= t[0][0]: return t[0][1]
    if d >= t[-1][0]: return t[-1][1]
    for a, b in zip(t, t[1:]):
        if a[0] <= d <= b[0]: return a[1] + (b[1] - a[1]) * (d - a[0]) / (b[0] - a[0])
def expect_sg(key):
    """用一般球友的表，另外算一遍：{cat: [四類], used, strokes, exp}"""
    x = next(r for r in AD["rounds"] if r["key"] == key); cs = AD["cols"]["h"]; ss = AD["cols"]["s"]; cat = [0.0] * 4; used = strokes = 0; exp = 0.0; skip = 0
    E = {g: [(a, b) for a, b, *_ in GENERIC_E[g]] for g in "FRT"}; green = 2.1; bunker = 0.3
    def e(lie, d):
        g = LIE.get(lie, "R")
        return green if g == "G" else interp(E["R"], d) + bunker if g == "B" else interp(E[g], d)
    for hr in x["h"]:
        h = dict(zip(cs, hr)); shots = sorted([dict(zip(ss, s)) for s in x["s"] if s[0] == h["seq"] and s[3] != "PUTT"], key=lambda s: s["shot_no"]); pen = h["penalties"] or 0
        if h["strokes"] is None: continue
        if not shots or h["putts"] is None or h["unrecorded"] or any(s["to_pin_start_m"] is None for s in shots) or len(shots) + pen + h["putts"] != h["strokes"] or (pen and not any(s["hazard"] for s in shots)): skip += 1; continue
        hz = next(i for i, s in enumerate(shots) if s["hazard"]) if pen else -1
        for k, s in enumerate(shots):
            ds = s["to_pin_start_m"] * 1.09361; before = e(s["start_lie"], ds)
            after = e(shots[k + 1]["start_lie"], shots[k + 1]["to_pin_start_m"] * 1.09361) if k + 1 < len(shots) else (green if h["putts"] > 0 else 0)
            c = 0 if k == 0 and h["par"] >= 4 else 2 if ds <= 50 else 1
            cat[c] += 1 + (pen if k == hz else 0) + after - before
            if k == 0: exp += before
        if h["putts"] > 0: cat[3] += h["putts"] - green
        used += 1; strokes += h["strokes"]
    return {"cat": cat, "used": used, "strokes": strokes, "exp": exp, "skip": skip}
async def card_of(pg, short, date):
    card = pg.locator(".rcard").filter(has_text=short); n = await card.count(); idx = 0
    for i in range(n):
        t = await card.nth(i).inner_text()
        if date[5:].replace("-", "/") in t or date in t: idx = i; break
    return card.nth(idx)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 900}, device_scale_factor=2, color_scheme=SCH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL + "index.html"); await pg.evaluate("t=>{localStorage.clear();localStorage.setItem('mi-theme',t)}", SCH); await pg.reload(); await pg.wait_for_timeout(600)
        await pg.locator(".lfirst .lfc button.go").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1500)
        tabs = await pg.evaluate("()=>{const c=document.querySelector('.rcard');c.click();return [...document.querySelectorAll('.dtabs > *')].map(x=>x.textContent.trim()+'|'+x.tagName)}"); await pg.wait_for_timeout(300)
        check("四個頁籤：明細、回顧、開球、桿弟 ›（揮桿圖、距離、「在桿弟看這一場」都沒了）", tabs[:2] == ["明細|BUTTON", "回顧|BUTTON"] and tabs[-1] == "桿弟 ›|A" and not await pg.locator(".ropen").count(), tabs)
        d = await pg.evaluate("()=>({scg:document.querySelectorAll('.scg,.sclg,.rdh').length,on:[...document.querySelectorAll('.dtabs .on')].map(x=>x.textContent.trim()),next:document.querySelector('.rcard.on')?.nextSibling?.className,rv:!!document.querySelector('.rdet .rv')})")
        check("點開：緊接在卡片下面、沒有重複的計分卡／圖例／收合條，預設選「回顧」", d["scg"] == 0 and d["on"] == ["回顧"] and d["next"] == "rdet" and d["rv"], d)
        await pg.locator(".rcard.on").click(); await pg.wait_for_timeout(300)
        check("再點同一張卡片＝收起來", await pg.locator(".rdet").count() == 0 and await pg.locator(".rcard.on").count() == 0)
        await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        for short, date in ROUNDS:
            key = f"{date}|{short}"; tag = f"{short}{date[5:]}"; card = await card_of(pg, short, date)
            await card.scroll_into_view_if_needed(); await card.click(); await pg.wait_for_timeout(500)
            mist = await pg.evaluate("(k)=>{const c=[...document.querySelectorAll('.rcard.on')][0];const d=[...c.querySelectorAll('.mid > div')].find(x=>x.textContent.startsWith('失誤'));return d?+d.querySelector('b').textContent:null}", key)
            await tab_review(pg); await pg.wait_for_timeout(600)
            gp = await pg.evaluate("()=>[...document.querySelectorAll('.rv .rvq')].map(q=>({t:q.querySelector('.rvx2 b').textContent,open:!q.querySelector('.rvhs').hidden,n:q.querySelectorAll('.rvc').length}))")
            tot_g = sum(int(re.search(r"(\d+) 次", g["t"]).group(1)) for g in gp)
            check(f"{tag} ② 失誤分 {len(gp)} 組（最多 5 行）、次數加總 {tot_g}＝卡片的「失誤 {mist}」", mist is not None and 0 < len(gp) <= 5 and tot_g == mist, (gp, mist))
            check(f"{tag} ② 預設全部收起、每組有洞號方塊", all(not g["open"] and g["n"] > 0 for g in gp), gp)
            sm = await pg.locator(".rv .rvsum").inner_text(); print("   結論：", sm)
            sg = await pg.evaluate("()=>RVW.last")
            if sg:
                check(f"{tag} ② 四格、各自寫幾球", await pg.locator(".rv .rvg").count() == 4 and await pg.locator(".rv .rvg small").count() == 4)
                tt = sg["strokes"] - sg["exp"]; worst = max(range(4), key=lambda k: sg["cat"][k])
                check(f"{tag} ② 結論句寫「比平常{'少' if tt < 0 else '多'} {abs(tt):.1f} 桿」和輸最多的那一類（{CAT_N[worst]}）", f"比平常{'少' if tt < 0 else '多'} {abs(tt):.1f} 桿" in sm and (sg["cat"][worst] <= 0.3 or f"{CAT_N[worst]}（多 {sg['cat'][worst]:.1f} 桿）" in sm), sm)
                print("   四類", [round(v, 2) for v in sg["cat"]], "合計", round(sum(sg["cat"]), 2), "果嶺基準", sg.get("green"))
                tot = sum(sg["cat"]); check(f"{tag} ② 四類加起來＝{sg['strokes']} 桿 − 期望 {sg['exp']:.2f}", abs(tot - (sg["strokes"] - sg["exp"])) < 1e-6, (tot, sg["strokes"], sg["exp"]))
            else: check(f"{tag} ② 沒有位置的場次不畫這一塊", await pg.locator(".rv .rvg").count() == 0)
            check(f"{tag} ③ 「各桿距離和平常比」那一塊拿掉了", await pg.locator(".rv .rvd").count() == 0 and "各桿距離" not in await pg.locator(".rv").inner_text())
            await pg.locator(".rv .rvr2").nth(0).click(); await pg.wait_for_timeout(200)
            check(f"{tag} ③ 點開一組才出現洞號方塊", await pg.locator(".rv .rvq.on .rvc:visible").count() > 0 and await pg.locator(".rv .rvhs:not([hidden])").count() == 1)
            await pg.locator(".rv .rvr2").nth(0).click(); await pg.wait_for_timeout(100)
            await pg.evaluate("()=>document.querySelector('.dtabs').scrollIntoView()"); await pg.wait_for_timeout(300)
            await pg.evaluate("()=>document.querySelectorAll('*').forEach(e=>{const p=getComputedStyle(e).position;if(p==='sticky'||p==='fixed')e.style.visibility='hidden'})")
            await pg.locator(".rdet, .rpane").first.screenshot(path=f"{OUT}/rv_{SCH}{W}_{tag}_review.png")
            await pg.evaluate("()=>document.querySelectorAll('*').forEach(e=>{if(e.style.visibility==='hidden')e.style.visibility=''})")
            await pg.wait_for_timeout(1200)
            if not await pg.locator(".dtabs").count(): card = await card_of(pg, short, date); await card.scroll_into_view_if_needed(); await card.click(); await pg.wait_for_timeout(500)   # 整塊截圖時視窗暫時變大，場次清單會重畫、收起來
            await pg.locator('.dtabs button:has-text("開球")').first.click(); await pg.wait_for_timeout(2200)
            await pg.evaluate("()=>document.querySelectorAll('*').forEach(e=>{const p=getComputedStyle(e).position;if(p==='sticky'||p==='fixed')e.style.visibility='hidden'})")
            await pg.locator(".panel").first.screenshot(path=f"{OUT}/rv_{SCH}{W}_{tag}_drive.png")
            whys = await pg.evaluate("()=>[...document.querySelectorAll('.rmwhy')].map(x=>x.textContent)")
            check(f"{tag} 開球：離譜的球旁邊寫完整（偏右 N 碼、偏左 N 碼、只打 N 碼、OB、下水）", all(__import__('re').fullmatch(r"偏[左右] \d+ 碼|只打 \d+ 碼|OB|下水|罰桿", w) for w in whys), whys)
            bad = await pg.evaluate("()=>{const t=document.querySelector('.rmbad');return t?t.textContent:''}")
            check(f"{tag} 開球：要檢討那一行寫完整", (not bad) or ("偏" in bad or "只打" in bad or "OB" in bad or "下水" in bad) and "（" not in bad, bad)
            await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        # ---- 點一行失誤 → 桿弟那一洞（看作者資料：預覽）----
        short, date = ROUNDS[1]; card = await card_of(pg, short, date); await card.scroll_into_view_if_needed(); await card.click(); await pg.wait_for_timeout(400)
        await tab_review(pg); await pg.wait_for_timeout(500)
        before = await pg.evaluate("()=>({post:localStorage.getItem('mi-caddie-post'),days:localStorage.getItem('mi-caddie-days'),keep:localStorage.getItem('mi-caddie-keep'),rounds:localStorage.getItem('mi-caddie-rounds'),hist:localStorage.getItem('mi-hist')})")
        await pg.locator(".rv .rvr2").last.click(); await pg.wait_for_timeout(200); row = pg.locator(".rv .rvhs:not([hidden]) .rvc").first; txt = await row.inner_text(); hole = int(re.search(r"第 (\d+) 洞", txt).group(1)); await row.click()
        await pg.wait_for_url("**/caddie.html*", timeout=15000); await pg.wait_for_timeout(5000)
        st = await pg.evaluate("()=>({m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),view:Object.keys((JSON.parse(localStorage.getItem('mi-caddie-view'))||{}).holes||{}).length,shots:Object.values((JSON.parse(localStorage.getItem('mi-caddie-view'))||{}).holes||{}).reduce((a,v)=>a+(v.s||[]).length,0),post:localStorage.getItem('mi-caddie-post'),days:localStorage.getItem('mi-caddie-days'),keep:localStorage.getItem('mi-caddie-keep'),rounds:localStorage.getItem('mi-caddie-rounds'),pill:document.querySelector('.cad-mode').textContent.replace(/\\s+/g,''),hole:document.querySelector('.cad-hole').textContent.replace(/\\s+/g,''),url:location.href})")
        check(f"看作者資料：點「{txt[:14]}…」→ 桿弟用預覽、停在第 {hole} 洞", st["m"]["mode"] == "view" and st["sel"][6] == hole and f"第{hole}洞" in st["hole"] and "預覽" in st["pill"], st)
        check("預覽裡有那一場的桿（%d 洞、%d 桿）" % (st["view"], st["shots"]), st["view"] >= 9 and st["shots"] >= 20, st)
        check("沒有寫進自己的正式、補登、keep、成績", st["post"] == before["post"] and st["days"] == before["days"] and st["keep"] == before["keep"] and st["rounds"] == before["rounds"], (st["post"], before["post"]))
        await pg.screenshot(path=f"{OUT}/rv_{SCH}{W}_caddie_preview.png")
        await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        await pg.locator("header .av-pill").click(); await pg.wait_for_timeout(300); await pg.locator(".av-sheet button:has-text('回到我的資料')").click(); await pg.wait_for_timeout(1500)
        n_cards = await pg.locator("#rounds .rcard, .rcard").count(); aft = await pg.evaluate("()=>({post:localStorage.getItem('mi-caddie-post'),rounds:localStorage.getItem('mi-caddie-rounds'),hist:localStorage.getItem('mi-hist')})")
        check("回到我的資料：成績頁沒有場次（自己沒有資料）、自己的資料沒多東西", n_cards == 0 and aft["post"] == before["post"] and aft["rounds"] == before["rounds"] and aft["hist"] == before["hist"], (n_cards, aft))
        # ---- 一般球友的表：只放 3 場，每一類和 Python 另外算的一樣 ----
        keys = [f"{d}|{s}" for s, d in ROUNDS] + [next(r["key"] for r in AD["rounds"] if r["key"].startswith("2026-11"))]
        await pg.evaluate("([ad,keys])=>{const H=LOCAL.fromFile(ad);Object.keys(H.rounds).forEach(k=>{if(!keys.includes(k))delete H.rounds[k]});localStorage.setItem('mi-hist',JSON.stringify(H))}", [AD, keys]); await pg.reload(); await pg.wait_for_timeout(1500)
        for short, date in ROUNDS:
            tag = f"{short}{date[5:]}"; card = await card_of(pg, short, date); await card.scroll_into_view_if_needed(); await card.click(); await pg.wait_for_timeout(400)
            await tab_review(pg); await pg.wait_for_timeout(500)
            got = await pg.evaluate("()=>RVW.last"); want = expect_sg(f"{date}|{short}")
            check(f"{tag} ② 一般球友的表：{want['used']} 洞用到、四類和 Python 另外算的一樣 " + "、".join(f"{c}{v:.2f}" for c, v in zip(CAT_N, want["cat"])),
                  got and got["used"] == want["used"] and not got["own"] and all(abs(a - c) < 0.01 for a, c in zip(got["cat"], want["cat"])), (got, want))
            check(f"{tag} ② 一般球友的表：四類加起來＝這些洞的總桿 {want['strokes']} − 期望 {want['exp']:.2f}，標題也寫出來", got and abs(sum(got["cat"]) - (want["strokes"] - want["exp"])) < 0.01 and abs(got["exp"] - want["exp"]) < 0.01 and "一般球友" in await pg.locator(".rv .rvsum").inner_text(), got)
            await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1200)
        check("沒有 JS 錯誤", not errs, errs[:3])
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
