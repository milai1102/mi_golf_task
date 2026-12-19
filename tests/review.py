# 場次的「回顧」（使用者 2026-12-19：這一場打壞了幾個、平常幾個）：
# ① 一排四格＝打壞、切不上、三推、罰桿的次數，加起來＝場次卡片的「失誤 N」；「平常」＝用 Python 從資料庫另外算的以前同類型場次平均；結論句寫多最多的那一類
# ② 失誤分組、點一組才出現洞號（只寫數字）、點洞號到桿弟那一洞
# ③ 手機：點卡片換到這一場自己的一頁（#r=日期|球場），「成績單｜回顧｜明細｜開球」預設成績單（＝列表那張計分卡），返回回到列表同一個捲動位置；直接開網址、重整都停在同一場同一個頁籤；舊的 |回顧 連結照樣能開；電腦：右欄，沒有成績單、預設回顧
# ④ 看作者的高爾夫球資料時「桿弟 ›」用預覽打開，回到我的資料之後自己的成績場次不變
# 用法：RV_URL=http://127.0.0.1:埠/reports/ python3 tests/review.py [dark|light] [寬度] [輸出資料夾]
import asyncio, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/src")
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("RV_URL", "http://127.0.0.1:8793/reports/")
SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
OUT = sys.argv[3] if len(sys.argv) > 3 else "/tmp/golf_tests"; os.makedirs(OUT, exist_ok=True)
ROUNDS = [("揚昇", "2026-12-18"), ("第一", "2026-12-15"), ("楊梅", "2026-12-01")]
ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
AD = json.load(open(R0 + "reports/author_data.json"))
async def tab_review(pg):
    b = pg.locator('.rseg button:has-text("回顧")').first
    if "on" not in (await b.get_attribute("class") or "").split(): await b.click()
def expected(date, short):
    """用 report.roundlist 的資料另外算：這場四類失誤次數、以前同類型（同洞數、有擊球紀錄）的每場平均"""
    import sqlite3, shutil, tempfile
    from report.roundlist import section_roundlist
    t = os.path.join(tempfile.mkdtemp(), "g.db"); shutil.copyfile(R0 + "data/processed/golf.db", t)
    d = section_roundlist(sqlite3.connect(t))["data"]; m = {"mis": 0, "chip": 1, "pen": 3}
    def cnt(r):
        c = [0] * 4
        for h in r["holes"]:
            for s in h[3]:
                if s[5] in m: c[m[s[5]]] += 1
            if h[4] is not None and h[4] >= 3: c[2] += 1
        return c
    r = next(x for x in d if x["date"] == date and x["short"] == short)
    P = [x for x in d if x["site"] and x["cat"] == r["cat"] and x["n"] == r["n"] and x["date"] < date]
    return cnt(r), ([sum(cnt(x)[k] for x in P) / len(P) for k in range(4)] if P else None)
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
        await pg.evaluate("()=>{scrollTo(0,300)}"); y0 = await pg.evaluate("scrollY")
        await pg.evaluate("()=>{const c=[...document.querySelectorAll('.rcard')].find(c=>c.getBoundingClientRect().top>150)||document.querySelector('.rcard');c.click()}"); await pg.wait_for_timeout(500)
        tabs = await pg.evaluate("()=>[...document.querySelectorAll('.rseg button')].map(x=>x.textContent.trim())")
        want = ["成績單", "回顧", "明細"] if W < 900 else ["回顧", "明細"]
        check("頁籤：" + "、".join(want) + "、開球（桿弟 › 在同一排最右邊、不在頁籤裡）", tabs[:len(want)] == want and "桿弟" not in "".join(tabs) and await pg.locator(".rsegrow a.rgo").count() == 1 and await pg.locator(".rseg a").count() == 0, tabs)
        d = await pg.evaluate("()=>({scg:document.querySelectorAll('.scg,.sclg,.rdh,.rdet,.dtabs').length,on:[...document.querySelectorAll('.rseg .on')].map(x=>x.textContent.trim()),rv:!!document.querySelector('.rv'),card:!!document.querySelector('.rpc .rsc9')})")
        if W < 900: check("手機點開：切換列、預設「成績單」＝計分卡；卡片沒有「‹」、沒有推桿在標題", d["scg"] == 0 and d["on"] == ["成績單"] and d["card"] and await pg.locator(".rcb, .rstk").count() == 0, d)
        else: check("電腦點開：標題列、切換列、內容；預設選「回顧」", d["scg"] == 0 and d["on"] == ["回顧"] and d["rv"], d)
        pt = await pg.evaluate("()=>{const c=document.querySelector('.rpc, .rcard.on');const ds=[...c.querySelectorAll('.rsum .mid > div')].map(x=>x.textContent.trim());return ds}")
        check("推桿寫在卡片最下面那一行的最後（失誤後面）", pt and pt[-1].startswith("推桿") and not any(x.startswith("推桿") for x in pt[:-1]), pt)
        if W < 900:
            check("手機：網址 #r=日期|球場、列表和別的區塊收起來", "#r=" in pg.url and await pg.evaluate("()=>document.body.classList.contains('rpg')") and not await pg.locator(".r1").is_visible())
            await pg.locator(".rseg button:has-text('明細')").click(); await pg.wait_for_timeout(300)
            check("切到明細：網址帶頁籤、重新整理還在", "%7C%E6%98%8E%E7%B4%B0" in pg.url); await pg.reload(); await pg.wait_for_timeout(1500)
            check("重新整理停在這一場的明細", await pg.evaluate("()=>document.querySelector('.rseg .on')?.textContent") == "明細" and await pg.locator(".rpage").count() == 1)
            await pg.evaluate("()=>scrollTo(0,99999)"); await pg.wait_for_timeout(300)
            stuck = await pg.evaluate("()=>[document.querySelector('.rsegrow').getBoundingClientRect().top,document.getElementById('ptabs').getBoundingClientRect().bottom]")
            check("往下捲到底：切換列黏在頁首下面", abs(stuck[0] - stuck[1]) < 2, stuck)
            await pg.locator(".rseg button:has-text('回顧')").click(); await pg.wait_for_timeout(400)
            st2 = await pg.evaluate("()=>[document.querySelector('.rsegrow').getBoundingClientRect().top,document.getElementById('ptabs').getBoundingClientRect().bottom]")
            check("深處切頁籤：切換列停在剛好黏住的地方（沒跳回最上面）", abs(st2[0] - st2[1]) < 2 and await pg.evaluate("scrollY") > 40, st2)
            await pg.go_back(); await pg.wait_for_timeout(500)
            ysb = await pg.evaluate("scrollY"); check("瀏覽器返回：回到列表、捲動位置一樣", "#r=" not in pg.url and abs(ysb - y0) < 60 and await pg.locator(".rpage").count() == 0, (ysb, y0, pg.url))
            await pg.goto(URL + "index.html#r=2026-12-15%7C%E7%AC%AC%E4%B8%80%7C%E6%98%8E%E7%B4%B0"); await pg.wait_for_timeout(1500)
            check("直接開網址：停在明細", await pg.evaluate("()=>document.querySelector('.rseg .on')?.textContent") == "明細")
            await pg.evaluate("()=>scrollTo(0,0)"); await pg.locator(".rsub a.on").click(); await pg.wait_for_timeout(400)
            check("沒有上一頁時點「場次」＝回列表", await pg.locator(".rpage").count() == 0 and await pg.locator(".rcard").first.is_visible())
            await pg.goto(URL + "index.html#r=2026-12-15%7C%E7%AC%AC%E4%B8%80"); await pg.wait_for_timeout(1500)
            check("網址沒有頁籤＝成績單", await pg.evaluate("()=>document.querySelector('.rseg .on')?.textContent") == "成績單" and await pg.locator(".rpage .rpc .rsc9").count() > 0)
            await pg.goto(URL + "index.html#r=2026-12-15%7C%E7%AC%AC%E4%B8%80%7C%E5%9B%9E%E9%A1%A7"); await pg.wait_for_timeout(1500)
            check("舊的 |回顧 連結：停在回顧", await pg.evaluate("()=>document.querySelector('.rseg .on')?.textContent") == "回顧" and await pg.locator(".rv").count() == 1)
        else:
            check("電腦：右欄有標題、切換列（桿弟 › 在同一排）、沒有計分卡；網址 #r=", await pg.locator(".rpane .rpt2 .rpti").count() == 1 and await pg.locator(".rpane .rsegrow a.rgo").count() == 1 and await pg.locator(".rpane .rpc, .rpane .rsc9").count() == 0 and await pg.locator(".rpane .rseg").count() == 1 and "#r=" in pg.url)
        await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        d_ = await pg.evaluate("()=>{const c=document.querySelector('.rcard');c.click();return 1}"); await pg.wait_for_timeout(300)
        await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        for short, date in ROUNDS:
            key = f"{date}|{short}"; tag = f"{short}{date[5:]}"; card = await card_of(pg, short, date)
            await card.scroll_into_view_if_needed(); await card.click(); await pg.wait_for_timeout(500)
            mist = await pg.evaluate("(k)=>{const c=document.querySelector('.rpc, .rcard.on');const d=[...c.querySelectorAll('.mid > div')].find(x=>x.textContent.startsWith('失誤'));return d?+d.querySelector('b').textContent:null}", key)
            await tab_review(pg); await pg.wait_for_timeout(600)
            gp = await pg.evaluate("()=>[...document.querySelectorAll('.rv .rvq')].map(q=>({t:q.querySelector('.rvx2 b').textContent,open:!q.querySelector('.rvhs').hidden,n:q.querySelectorAll('.rvc').length}))")
            tot_g = sum(int(re.search(r"(\d+) 次", g["t"]).group(1)) for g in gp)
            check(f"{tag} ② 失誤分 {len(gp)} 組（最多 5 行）、次數加總 {tot_g}＝卡片的「失誤 {mist}」", mist is not None and 0 < len(gp) <= 5 and tot_g == mist, (gp, mist))
            check(f"{tag} ② 預設全部收起、每組有洞號方塊", all(not g["open"] and g["n"] > 0 for g in gp), gp)
            sm = await pg.locator(".rv .rvsum").inner_text(); print("   結論：", sm)
            lastv = await pg.evaluate("()=>RVW.last"); cn, us = expected(date, short)
            cells = await pg.evaluate("()=>[...document.querySelectorAll('.rv .rvg')].map(g=>({k:g.querySelector('.rvl').textContent,n:+g.querySelector('b').textContent,u:g.querySelector('small').textContent.trim(),cls:g.querySelector('b').className}))")
            check(f"{tag} ② 一排四格：打壞｜切不上｜三推｜罰桿，次數和 Python 另外算的一樣 {cn}", [c["k"] for c in cells] == ["打壞", "切不上", "三推", "罰桿"] and [c["n"] for c in cells] == cn, cells)
            check(f"{tag} ② 四格加起來＝卡片的「失誤 {mist}」", sum(cn) == mist == sum(c["n"] for c in cells), (cn, mist))
            if us:
                fu = lambda v: str(round(v, 1)) if v < 1 else str(int(v + 0.5))
                check(f"{tag} ② 平常＝以前同類型場次的平均 {[round(v, 2) for v in us]}", [c["u"] for c in cells] == ["平常 " + fu(v) for v in us], (cells, us))
                check(f"{tag} ② 比平常多 1 以上紅、少 1 以上綠、其他一般", all(c["cls"] == ("ls" if n - u >= 1 else "sv" if n - u <= -1 else "") for c, n, u in zip(cells, cn, us)), cells)
                tot, ut = sum(cn), sum(us); d_ = tot - ut; ex = [a - b for a, b in zip(cn, us)]; k = max(range(4), key=lambda k: ex[k]); N = ['打壞', '切不上', '三推', '罰桿']
                if d_ >= 1: want = f"失誤 {tot} 次，比平常多 {int(d_ + 0.5)} 次，主要多在{N[k]}（{cn[k]} 次，平常 {fu(us[k])} 次）。"
                else:
                    want = f"失誤 {tot} 次，和平常差不多" if abs(d_) < 1 else f"失誤 {tot} 次，比平常少 {int(-d_ + 0.5)} 次"
                    want += (f"，但{N[k]}多了{'一倍' if us[k] > 0 and abs(cn[k] / us[k] - 2) < 0.1 else ' %d 次' % int(cn[k] - (us[k] if us[k] < 1 else int(us[k] + 0.5)) + 0.5)}（{cn[k]} 次，平常 {fu(us[k])} 次）。" if ex[k] >= 2 else "。")
                check(f"{tag} ② 結論句：{want}", sm == want, sm)
            check(f"{tag} ② 「多花的桿數」拿掉了", "桿）" not in sm and await pg.locator(".rv .rvg small:has-text('球')").count() == 0)
            await pg.locator(".rv .rvr2").nth(0).click(); await pg.wait_for_timeout(200)
            check(f"{tag} ③ 點開一組才出現洞號方塊", await pg.locator(".rv .rvq.on .rvc:visible").count() > 0 and await pg.locator(".rv .rvhs:not([hidden])").count() == 1)
            bx = await pg.evaluate("()=>[...document.querySelectorAll('.rv .rvhs:not([hidden]) .rvc')].map(a=>[a.textContent,Math.round(a.getBoundingClientRect().width),Math.round(a.getBoundingClientRect().height),a.getAttribute('href')])")
            check(f"{tag} ③ 洞號方塊只寫數字、44×44、連到 caddie.html#open=", bx and all(re.fullmatch(r"\d+", t) and w == 44 and h == 44 and x.startswith("caddie.html#open=") for t, w, h, x in bx), bx)
            await pg.locator(".rv .rvr2").nth(0).click(); await pg.wait_for_timeout(100)
            await pg.evaluate("()=>document.querySelector('.rseg').scrollIntoView()"); await pg.wait_for_timeout(300)
            await pg.evaluate("()=>document.querySelectorAll('*').forEach(e=>{const p=getComputedStyle(e).position;if(p==='sticky'||p==='fixed')e.style.visibility='hidden'})")
            await pg.locator(".rpage, .rpane").first.screenshot(path=f"{OUT}/rv_{SCH}{W}_{tag}_review.png")
            await pg.evaluate("()=>document.querySelectorAll('*').forEach(e=>{if(e.style.visibility==='hidden')e.style.visibility=''})")
            await pg.wait_for_timeout(1200)
            if not await pg.locator(".rseg").count(): card = await card_of(pg, short, date); await card.scroll_into_view_if_needed(); await card.click(); await pg.wait_for_timeout(500)   # 整塊截圖時視窗暫時變大，場次清單會重畫、收起來
            await pg.locator('.rseg button:has-text("開球")').first.click(); await pg.wait_for_timeout(2200)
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
        await pg.locator(".rv .rvr2").last.click(); await pg.wait_for_timeout(200); row = pg.locator(".rv .rvhs:not([hidden]) .rvc").first; txt = await row.inner_text(); hole = int(txt); await row.click()
        await pg.wait_for_url("**/caddie.html*", timeout=15000); await pg.wait_for_timeout(5000)
        st = await pg.evaluate("()=>({m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),view:Object.keys((JSON.parse(localStorage.getItem('mi-caddie-avview'))||{}).holes||{}).length,shots:Object.values((JSON.parse(localStorage.getItem('mi-caddie-avview'))||{}).holes||{}).reduce((a,v)=>a+(v.s||[]).length,0),post:localStorage.getItem('mi-caddie-post'),days:localStorage.getItem('mi-caddie-days'),keep:localStorage.getItem('mi-caddie-keep'),rounds:localStorage.getItem('mi-caddie-rounds'),pill:document.querySelector('.cad-mode').textContent.replace(/\\s+/g,''),hole:document.querySelector('.cad-hole').textContent.replace(/\\s+/g,''),url:location.href})")
        check(f"看作者資料：點「{txt[:14]}…」→ 桿弟用預覽、停在第 {hole} 洞", st["m"]["mode"] == "view" and st["sel"][6] == hole and f"第{hole}洞" in st["hole"], st)
        check("預覽裡有那一場的桿（%d 洞、%d 桿）" % (st["view"], st["shots"]), st["view"] >= 9 and st["shots"] >= 20, st)
        check("沒有寫進自己的正式、補登、keep、成績", st["post"] == before["post"] and st["days"] == before["days"] and st["keep"] == before["keep"] and st["rounds"] == before["rounds"], (st["post"], before["post"]))
        await pg.screenshot(path=f"{OUT}/rv_{SCH}{W}_caddie_preview.png")
        await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        await pg.locator("header .av-pill").click(); await pg.wait_for_timeout(300); await pg.locator(".av-sheet button:has-text('回到我的資料')").click(); await pg.wait_for_timeout(1500)
        n_cards = await pg.locator("#rounds .rcard, .rcard").count(); aft = await pg.evaluate("()=>({post:localStorage.getItem('mi-caddie-post'),rounds:localStorage.getItem('mi-caddie-rounds'),hist:localStorage.getItem('mi-hist')})")
        check("回到我的資料：成績頁沒有場次（自己沒有資料）、自己的資料沒多東西", n_cards == 0 and aft["post"] == before["post"] and aft["rounds"] == before["rounds"] and aft["hist"] == before["hist"], (n_cards, aft))
        check("沒有 JS 錯誤", not errs, errs[:3])
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
