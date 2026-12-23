# 成績 → 場次明細「在桿弟看這一場」（使用者 2026-12-19）：
# (a) 14 天內桿弟本地有的一場：按鍵 → 桿弟切到那天（正式）、第 1 洞、桿都在；改第 3 洞推桿 → 回成績那一場跟著變。
# (b) 40 天前只在 mi-caddie-rounds 的一場：打開、有成績、補一桿（點圖）、改推桿、重新整理還在、成績跟著變、沒被 14 天清掉。
# (c) 只在 mi-hist 的一場：沒有位置（只有每洞成績）、有位置（x.gps）兩種都能打開、補一桿。
# (d) 「看作者的高爾夫球資料」（mi-av）開著不出現按鍵。
# (e) 打開但不改：每一洞 ed 都沒有、成績頁的總桿不變。
# (f) 球場對不上：照樣出現按鍵，回到四顆大鍵、上面寫找不到（2026-12-23）。
# 過去的比賽一打開只能看，按右上角「修改」才能改（cadlib.edit），重新整理就收回。
# 用法：REO_URL=http://127.0.0.1:埠/reports/ python3 tests/reopen.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/reo_*
import asyncio, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("REO_URL", "http://localhost:8765/reports/")
OUTD = os.environ.get("REO_OUT", "/tmp/golf_tests"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/reo_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
ago = lambda n: (datetime.date.today() - datetime.timedelta(days=n)).isoformat()
RAW = json.load(open(R0 + 'data/raw/caddie/2026-12-01_楊梅.json', encoding='utf-8'))
def raw_on(date):
    r = json.loads(json.dumps(RAW)); r['date'] = date; return r
def to_phone(r):
    """data/raw/caddie 的一場 → 桿弟在手機上存的格式（和 tests/myrounds.py 一樣）"""
    import re
    D = json.loads(re.search(r"const REPORT = (\{.*?\});\n", open(R0 + "reports/index.html", encoding="utf-8").read(), re.S).group(1))["cc"]
    C = next(c for c in D["courses"] if c["short"] == r["course_short"]); holes = {}
    for ck, v in r["holes"].items():
        cid, h = ck.split("_"); li = next(i for i, L in enumerate(C["layouts"]) if L["cid"] == cid); s = []
        for x in v["shots"]:
            o = {"c": x["club"], "t": x["t"], "p": [0, 0]}
            q = x.get("drag") or ([x["lat"], x["lon"]] if x.get("lat") is not None else None)
            if q: o["f"] = [q[0], q[1], 5, 1]
            for a, b in (("lie", "l"), ("pen", "pen"), ("est", "est")):
                if x.get(a): o[b] = x[a]
            s.append(o)
        holes[f"{r['course_short']}|{li}|{h}"] = {"on": v["on"], "putts": v["putts"], "s": s, **({"steps": v["steps"]} if v.get("steps") is not None else {}), **({"st": v["st"]} if v.get("st") else {})}
    return {"day": r["date"], "holes": holes}

SHORTS = "()=>[...document.querySelectorAll('#rounds .rlist .rcard')].map(c=>[c.querySelector('.rdate').textContent,+c.querySelector('.rtot b').textContent,([...c.querySelectorAll('.rsum .mid > div')].find(x=>x.textContent.startsWith('推桿'))||{textContent:'推桿 —'}).textContent.replace('推桿','').trim()])"
async def card_open(pg):
    await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
    await pg.click('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
async def new_ctx(b, geo=False):
    ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", **({"permissions": ["geolocation"], "geolocation": {"latitude": 24.8858, "longitude": 121.1267, "accuracy": 8}} if geo else {}))
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
    return ctx, pg, errs
async def setup(pg, js, arg):
    await pg.goto(BASE + "index.html"); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}"); await pg.evaluate(js, arg); await pg.reload()
async def holes_of(pg, key='mi-caddie-post', day=None):
    return await pg.evaluate("([k,d])=>{const o=JSON.parse(localStorage.getItem(k)||'{}');const v=d?o[d]:o;return v&&v.holes||{}}", [key, day])
async def set_putts(pg, hole_idx_clicks, val):
    """第 N 洞：下一洞 N-1 次，改成績，推桿改成 val，完成"""
    for _ in range(hole_idx_clicks): await pg.click(".cad-next-hole, .cad-nh, button:has-text('下一洞')"); await pg.wait_for_timeout(250)
    await cadlib.edit(pg); await pg.click(".cad-add"); await pg.wait_for_timeout(400)
    await pg.evaluate("(v)=>{const g=[...document.querySelectorAll('.cad-sheet .nums')];const b=[...g[1].querySelectorAll('button')].find(x=>x.textContent.trim()===String(v));b.click()}", val); await pg.wait_for_timeout(150)
    await pg.evaluate("()=>document.querySelector('.cad-sheet .finbar .ok').click()"); await pg.wait_for_timeout(500)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); shots = []
        # ---------- (a) 14 天內、桿弟本地有（正式 days）----------
        d5 = ago(5); ctx, pg, errs = await new_ctx(b)
        await setup(pg, "([d,days,sv])=>{localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d5, to_phone(raw_on(d5)), 0])
        await card_open(pg); before = (await pg.evaluate(SHORTS))[0]
        a = await pg.evaluate("()=>{const a=document.querySelector('.rcard.on .rcgo,.rsegrow a.rgo');return a&&[a.textContent,a.href,a.getBoundingClientRect().height]}")
        check("(a) 展開的卡片右下角「桿弟 ›」（沒有另外一顆大按鍵）", a and "桿弟" in a[0] and a[2] >= 28 and not await pg.locator(".ropen").count(), a)
        await pg.locator('.rcard.on .rcgo,.rsegrow a.rgo').first.scroll_into_view_if_needed(); await pg.screenshot(path=O + "sheet.png"); shots.append("sheet")
        days0 = await pg.evaluate("()=>localStorage.getItem('mi-caddie-days')")
        await pg.locator('.rcard.on .rcgo,.rsegrow a.rgo').first.click(); await pg.wait_for_timeout(5000)
        st = await pg.evaluate("()=>({u:location.href,m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),hole:document.querySelector('.cad-hole').textContent.replace(/\\s+/g,''),pill:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')).replace(/\\s+/g,'')})")
        check("(a) 切到那一天（正式、過去的一天）、楊梅、第 1 洞、網址的 # 拿掉", st["m"]["mode"] == "live" and st["m"]["d"] == d5 and st["sel"][2] == "楊梅" and st["sel"][3] == 0 and st["hole"].startswith("第1洞") and "#" not in st["u"], st)
        check("(a) 過去的比賽只能看：右上角是「修改」、左上角沒有「刪除這一場」", (await pg.inner_text(".cad-add")).split() == ["✎", "修改"] and not await pg.locator(".cad-here").is_visible(), await pg.inner_text(".cad-add"))
        n = await pg.evaluate("()=>document.querySelectorAll('.cad-map svg circle, .cad-map svg .shot, .cad-map svg [data-shot]').length")
        await pg.screenshot(path=O + "open.png"); shots.append("open")
        days1 = json.loads(await pg.evaluate("()=>localStorage.getItem('mi-caddie-days')"))
        check("(e) 打開不改：每一洞都沒有 ed、這一天的內容和打開前一樣（除了桿弟自己補的圖上位置）", not any("ed" in v for v in days1[d5]["holes"].values()) and {k: (v["on"], v["putts"], len(v["s"])) for k, v in days1[d5]["holes"].items()} == {k: (v["on"], v["putts"], len(v["s"])) for k, v in json.loads(days0)[d5]["holes"].items()})
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
        check("(e) 成績頁總桿、推桿不變", (await pg.evaluate(SHORTS))[0] == before, before)
        # 改第 3 洞推桿
        await pg.go_back(); await pg.wait_for_timeout(100)
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(3500)
        old = (await holes_of(pg, 'mi-caddie-days', d5)) if False else json.loads(await pg.evaluate("()=>localStorage.getItem('mi-caddie-days')"))[d5]["holes"]
        k3 = [k for k in old if k.split('|')[2] == '3'][0]; pv = old[k3]["putts"]; nv = 4 if pv != 4 else 5
        await set_putts(pg, 2, nv)
        days2 = json.loads(await pg.evaluate("()=>localStorage.getItem('mi-caddie-days')"))[d5]["holes"]
        check("(a) 改第 3 洞推桿：只有那一洞蓋 ed", days2[k3]["putts"] == nv and [k for k, v in days2.items() if v.get("ed")] == [k3], (days2[k3]["putts"], [k for k, v in days2.items() if v.get("ed")]))
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(500)
        after = (await pg.evaluate(SHORTS))[0]
        check("(a) 回成績：這一場的推桿跟著變（+%d）" % (nv - pv), int(after[2]) == int(before[2]) + nv - pv and after[1] == before[1] + nv - pv, (before, after))
        check("(a) 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- (b) 40 天前、只在 mi-caddie-rounds ----------
        d40 = ago(40); ctx, pg, errs = await new_ctx(b); R40 = raw_on(d40)
        await setup(pg, "([d,r])=>{localStorage.setItem('mi-caddie-rounds',JSON.stringify({[d+'|楊梅']:r}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d40, R40])
        await card_open(pg); before = (await pg.evaluate(SHORTS))[0]
        await pg.locator('.rcard.on .rcgo,.rsegrow a.rgo').first.click(); await pg.wait_for_timeout(5000)
        st = await pg.evaluate("()=>({m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),keep:localStorage.getItem('mi-caddie-keep'),pill:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')).replace(/\\s+/g,'')})")
        P = await holes_of(pg, 'mi-caddie-post', d40)
        check("(b) 打開：補登模式、那一天、第 1 洞、18 洞都轉進來、每洞桿數照放", st["m"]["mode"] == "post" and st["m"]["d"] == d40 and st["sel"][3] == 0 and len(P) == 18 and all(P[k]["putts"] == R40["holes"][[c for c in R40["holes"] if c.split('_')[1] == k.split('|')[2]][0]]["putts"] for k in P), (st, len(P)))
        await pg.screenshot(path=O + "b_open.png"); shots.append("b_open")
        e = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-rounds'))")
        check("(b) 打開之後 mi-caddie-rounds 這一場還在、18 洞", len(e[d40 + "|楊梅"]["holes"]) == 18, list(e))
        old = {k: v["putts"] for k, v in P.items()}; k5 = [k for k in P if k.split('|')[2] == '5'][0]; pv = old[k5]; nv = 4 if pv != 4 else 5
        await pg.click(".cad-hole"); await pg.wait_for_timeout(150); await pg.locator(".cad-sheet .hgrid button:nth-of-type(5)").click(); await pg.wait_for_timeout(500)
        await cadlib.edit(pg); await pg.click(".cad-add"); await pg.wait_for_timeout(400)
        await pg.evaluate("(v)=>{const g=[...document.querySelectorAll('.cad-sheet .nums')];[...g[1].querySelectorAll('button')].find(x=>x.textContent.trim()===String(v)).click()}", nv); await pg.wait_for_timeout(150)
        await pg.evaluate("()=>document.querySelector('.cad-sheet .finbar .ok').click()"); await pg.wait_for_timeout(500)
        # 補一桿：第 1 洞點圖上兩桿中間
        await pg.click(".cad-hole"); await pg.wait_for_timeout(150); await pg.locator(".cad-sheet .hgrid button:nth-of-type(1)").click(); await pg.wait_for_timeout(800)
        P = await holes_of(pg, 'mi-caddie-post', d40); k1 = [k for k in P if k.split('|')[2] == '1'][0]; n1 = len(P[k1]["s"])
        sc = await pg.evaluate("""(k)=>{const o=JSON.parse(localStorage.getItem('mi-caddie-post'));const s=Object.values(o)[0].holes[k].s;const q=[(s[0].p[0]+s[1].p[0])/2,(s[0].p[1]+s[1].p[1])/2];const sv=document.querySelector('.cad-map > svg');const pt=sv.createSVGPoint();pt.x=q[0];pt.y=q[1];const r=pt.matrixTransform(sv.getScreenCTM());return [r.x,r.y]}""", k1)
        await pg.mouse.click(sc[0], sc[1]); await pg.wait_for_timeout(700)
        await pg.click('.cad-msg button:has-text("補一桿")'); await pg.wait_for_timeout(500)
        await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b)b.click()}"); await pg.wait_for_timeout(500)
        await pg.reload(); await pg.wait_for_timeout(3500); check("(b) 重新整理：收回成只能看", (await pg.inner_text(".cad-add")).split() == ["✎", "修改"], await pg.inner_text(".cad-add"))
        P = await holes_of(pg, 'mi-caddie-post', d40)
        check("(b) 補一桿、改第 5 洞推桿，重新整理還在（那一天沒被 14 天清掉）", len(P[k1]["s"]) == n1 + 1 and P[k5]["putts"] == nv, (n1, len(P[k1]["s"]), P[k5]["putts"], nv))
        check("(b) 改過的洞蓋了 ed，沒改的洞沒有", bool(P[k5].get("ed")) and not any(v.get("ed") for k, v in P.items() if k not in (k5, k1)), [k for k, v in P.items() if v.get("ed")])
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(500)
        after = (await pg.evaluate(SHORTS))[0]
        check("(b) 回成績：推桿、總桿跟著變（+%d；補一桿不改總桿）" % (nv - pv), int(after[2]) == int(before[2]) + nv - pv and after[1] == before[1] + nv - pv, (before, after))
        check("(b) 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- (c) 只在 mi-hist：沒有位置／有位置 ----------
        for variant in ("nogps", "gps"):
            d60 = ago(60 if variant == "nogps" else 61); ctx, pg, errs = await new_ctx(b); R60 = raw_on(d60)
            await setup(pg, "([d,r])=>{localStorage.setItem('mi-caddie-rounds',JSON.stringify({[d+'|楊梅']:r}))}", [d60, R60]); await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(1500)
            await pg.evaluate("([d,v])=>{const R=JSON.parse(JSON.stringify(MYR.rowsAll(true)[0]));if(v==='nogps')R.x.gps=null;R.t=new Date().toISOString();delete R.ed;localStorage.setItem('mi-hist',JSON.stringify({v:1,at:R.t,rounds:{[R.key]:R},cad:null}));localStorage.removeItem('mi-caddie-rounds');localStorage.removeItem('mi-caddie-post');localStorage.removeItem('mi-caddie-days');localStorage.removeItem('mi-caddie-shots');localStorage.removeItem('mi-caddie-saved')}", [d60, variant])
            await pg.goto(BASE + "index.html"); await card_open(pg); before = (await pg.evaluate(SHORTS))[0]
            await pg.locator('.rcard.on .rcgo,.rsegrow a.rgo').first.click(); await pg.wait_for_timeout(5000)
            P = await holes_of(pg, 'mi-caddie-post', d60); ns = sum(len(v["s"]) for v in P.values())
            check(f"(c) 只在 mi-hist（{variant}）：打開、18 洞成績、{'沒有桿' if variant == 'nogps' else '有桿的位置'}", len(P) == 18 and (ns == 0 if variant == "nogps" else ns > 20) and all(v["on"] is not None and v["putts"] is not None for v in P.values()), (len(P), ns))
            await pg.screenshot(path=O + f"c_{variant}.png"); shots.append(f"c_{variant}")
            k2 = [k for k in P if k.split('|')[2] == '2'][0]
            await pg.click(".cad-hole"); await pg.wait_for_timeout(150); await pg.locator(".cad-sheet .hgrid button:nth-of-type(2)").click(); await pg.wait_for_timeout(600)
            await cadlib.edit(pg); await pg.click(".cad-add"); await pg.wait_for_timeout(400)
            if variant == "nogps":
                await pg.evaluate("()=>document.querySelector('.cad-sheet .finbar .ok').click()"); await pg.wait_for_timeout(400)
            await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
            check(f"(c)/(e) {variant}：打開沒改成績 → 成績頁還是匯入的那一份、數字不變", (await pg.evaluate(SHORTS))[0] == before, (before, await pg.evaluate(SHORTS)))
            SNAP = "()=>{const R=LOCAL.allRounds()[0];const s3=R.h.find(h=>h[1]===3)[0];return {s3,h:R.h.filter(h=>h[1]!==3),s:R.s.filter(r=>r[0]!==s3),g:((R.x.gps||{}).holes||[]).filter(g=>g.n!==s3),h3:R.h.find(h=>h[1]===3),tot:R.r[6]}}"
            snap0 = await pg.evaluate(SNAP)
            await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(3000)
            old3 = snap0["h3"][6]; nv3 = 5 if old3 != 5 else 4
            await pg.click(".cad-hole"); await pg.wait_for_timeout(150); await pg.locator(".cad-sheet .hgrid button:nth-of-type(3)").click(); await pg.wait_for_timeout(600)
            await set_putts(pg, 0, nv3)
            await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(500)
            snap1 = await pg.evaluate(SNAP)
            check(f"(逐洞) {variant}：只在匯入檔的場次改第 3 洞推桿 → 第 3 洞變了（{old3}→{nv3}）、總桿跟著、其他洞的成績、球桿、距離、擊球路線逐欄一樣", snap1["h3"][6] == nv3 and snap1["tot"] == snap0["tot"] + nv3 - old3 and snap1["h"] == snap0["h"] and snap1["s"] == snap0["s"] and snap1["g"] == snap0["g"] and len(snap0["s"]) > 0, (snap0["h3"], snap1["h3"], snap0["tot"], snap1["tot"], snap1["h"] == snap0["h"], snap1["s"] == snap0["s"], snap1["g"] == snap0["g"]))
            after = (await pg.evaluate(SHORTS))[0]
            check(f"(c) {variant}：在桿弟改過之後成績頁換成桿弟的（推桿 {before[2]} → {after[2]}）", after[2] != before[2] and after[1] != before[1], (before, after))
            check(f"(c) {variant}：沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- (d) 看作者的資料：不出現 ----------
        ctx, pg, errs = await new_ctx(b)
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_selector(".lfirst button.go"); await pg.click(".lfirst button.go"); await pg.wait_for_selector('#rounds .rlist .rcard', timeout=20000); await pg.wait_for_timeout(500)
        await pg.click('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
        check("(d) 看作者的高爾夫球資料時：「桿弟 ›」照樣有", await pg.evaluate("()=>!!document.querySelector('.rcard.on .rcgo,.rsegrow a.rgo')"))
        await pg.locator('.rcard.on .rcgo,.rsegrow a.rgo').first.click(); await pg.wait_for_url("**/caddie.html*", timeout=15000); await pg.wait_for_timeout(5000)
        check("(d) 點了：桿弟用預覽、沒有寫進補登", await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-mode')).mode==='view'&&!localStorage.getItem('mi-caddie-post')"))
        await ctx.close()
        # ---------- (g) 從指定的洞開始 ----------
        d6 = ago(6); ctx, pg, errs = await new_ctx(b)
        await setup(pg, "([d,days])=>{localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}))}", [d6, to_phone(raw_on(d6))])
        ln = await pg.evaluate("()=>{const c=REPORT.cc.courses.find(c=>c.short==='楊梅');return c.layouts[0].lname}")
        await pg.goto(BASE + "caddie.html#open=" + __import__('urllib.parse').parse.quote(f"{d6}|楊梅|{ln}|7", safe="")); await pg.wait_for_timeout(5000)
        st = await pg.evaluate("()=>({sel:JSON.parse(localStorage.getItem('mi-caddie')),hole:document.querySelector('.cad-hole').textContent.replace(/\\s+/g,'')})")
        check("(g) 帶分區名和洞號：停在第 7 洞", st["sel"][6] == 7 and st["sel"][3] == 6 and st["hole"].startswith("第7洞"), st)
        check("(g) 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- (h) 用作者的資料當範例：三個九洞的球場（斑芝花 11/20、Mountain＋Lake）每一條路都打得開（使用者 2026-12-20：點進去看不到內容）----------
        # 原因：場次檔的分區名是 Garmin 的英文（Bombax … ~ Mountain），球場資料裡是中文（青山），對不上就「18 洞對不上」、一洞都沒放進來
        ctx, pg, errs = await new_ctx(b)
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}"); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.locator(".lfirst .lfc button.go").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1500)
        AVJ = json.load(open(R0 + 'reports/author_data.json', encoding='utf-8'))
        multi = [x for x in AVJ['rounds'] if len({h[2] for h in x['h']}) >= 2 or '~' in (x['h'][0][2] if x['h'] else '')]
        # (h1) 路 (a)：成績的回顧點一洞（帶英文分區名和洞號）、「桿弟 ›」；斑芝花 Lake 第 3 洞
        await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html#open=" + __import__('urllib.parse').parse.quote("2026-11-20|斑芝花|Bombax Golf Country Club ~ Lake|3", safe="")); await pg.wait_for_timeout(4500)
        st = await pg.evaluate("()=>({sel:JSON.parse(localStorage.getItem('mi-caddie')),av:JSON.parse(localStorage.getItem('mi-caddie-avview')||'{}'),last:REOPEN.last,hole:document.querySelector('.cad-hole').textContent.replace(/\\s+/g,''),area:(document.querySelector('.cad-seg button.on')||document.querySelector('.cad-course')).textContent})")
        ks = sorted((st["av"].get("holes") or {}).keys())
        check("(h) 斑芝花 Lake 第 3 洞：沒有「對不上」、18 洞都放進來", st["last"]["ok"] and not st["last"]["msg"] and len(ks) == 18, (st["last"], len(ks)))
        check("(h) 斑芝花：Mountain＝分區 0、Lake＝分區 1，各 9 洞", sum(k.startswith("斑芝花|0|") for k in ks) == 9 and sum(k.startswith("斑芝花|1|") for k in ks) == 9, ks)
        check("(h) 停在綠水（分區 1）第 3 洞", st["sel"][1] == 1 and st["sel"][3] == 2 and st["hole"].startswith("第3洞"), st)
        await pg.screenshot(path=O + "h_lake3.png"); shots.append("h_lake3")
        # (h2) 路 (a) 預設：只帶日期和球場，從第一個打的分區（青山）第 1 洞
        await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html#open=2026-11-20%7C%E6%96%91%E8%8A%9D%E8%8A%B1"); await pg.wait_for_timeout(4500)
        st = await pg.evaluate("()=>({sel:JSON.parse(localStorage.getItem('mi-caddie')),hole:document.querySelector('.cad-hole').textContent.replace(/\\s+/g,''),n:document.querySelectorAll('.cad-shot,.cad-pin').length})")
        check("(h) 斑芝花 11/20：第 1 洞、青山", st["sel"][1] == 0 and st["sel"][3] == 0 and st["hole"].startswith("第1洞"), st)
        await pg.screenshot(path=O + "h_first.png"); shots.append("h_first")
        # (h3) 路 (b)：左上角 → 四顆大鍵 → 過去比賽 → 11/20 斑芝花，點了就打開
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_timeout(3500)
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300)
        await pg.click(".cad-home .ch-past"); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "h_past.png"); shots.append("h_past")
        await pg.locator(".md-prow:has-text('斑芝花')").filter(has_text="11/20").first.click(); await pg.wait_for_timeout(5000)
        st = await pg.evaluate("()=>({last:REOPEN.last,mode:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')),hole:document.querySelector('.cad-hole').textContent.replace(/\\s+/g,''),n:Object.keys((JSON.parse(localStorage.getItem('mi-caddie-avview')||'{}').holes)||{}).length})")
        check("(h) 過去的比賽選 11/20 斑芝花：18 洞、第 1 洞、球場名後面寫 11/20", st["n"] == 18 and st["hole"].startswith("第1洞") and "11/20" in st["mode"].replace(" ", ""), st)
        q = await pg.evaluate("()=>({ps:new Set(JSON.parse(localStorage.getItem('mi-caddie-avview')).holes['斑芝花|0|1'].s.map(z=>z.p.join())).size,add:document.querySelector('.cad-add').textContent.replace(/\\s+/g,''),full:document.querySelectorAll('.rsc9').length,combo:[...document.querySelectorAll('.cad-seg button')].map(x=>x.textContent)})")
        check("(h) 沒有位置的桿照 GPS 放到圖上（不是都在原地）", q["ps"] >= 3, q)
        check("(h) 過去的比賽：不寫「重新規劃」、是完整計分卡（兩個九洞）、青山｜綠水兩個鍵", "重新規劃" not in q["add"] and q["full"] == 2 and [x.rstrip("▾") for x in q["combo"]] == ["青山", "綠水"], q)
        await pg.screenshot(path=O + "h_past_open.png"); shots.append("h_past_open")
        # (h4) 全部有 ~ 的場次（所有多分區球場）：打開都沒有「對不上」、每洞都放進來
        bad = []
        for x in multi:
            d_, sh_ = x['key'].split('|'); n_ = len({(h[2], h[1]) for h in x['h']})   # 同一個九洞連打兩圈（大衛營 Left）桿弟一個洞只存一份
            await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html#open=" + __import__('urllib.parse').parse.quote(f"{d_}|{sh_}", safe="")); await pg.wait_for_timeout(1800)
            q = await pg.evaluate("()=>[REOPEN.last&&REOPEN.last.msg,Object.keys((JSON.parse(localStorage.getItem('mi-caddie-avview')||'{}').holes)||{}).length]")
            if q[0] or q[1] != n_: bad.append((x['key'], q, n_))
        check(f"(h) 全部 {len(multi)} 場多分區的場次都打得開、每洞都放進來", not bad, bad[:6])
        check("(h) 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- (f) 球場對不上 ----------
        ctx, pg, errs = await new_ctx(b, True); d3 = ago(3)
        await setup(pg, "([d,r])=>{r.course_short='不存在球場';localStorage.setItem('mi-caddie-rounds',JSON.stringify({[d+'|不存在球場']:r}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|不存在球場']:'x'}))}", [d3, raw_on(d3)])
        await pg.goto(BASE + "caddie.html#open=" + d3 + "%7C%E4%B8%8D%E5%AD%98%E5%9C%A8%E7%90%83%E5%A0%B4"); await pg.wait_for_timeout(900)
        q = await pg.evaluate("()=>[(document.querySelector('.cad-home .ch-note')||{}).textContent,document.querySelectorAll('.cad-home .lbig').length,!!document.querySelector('.cad-sheet .box')]")
        check("(f) 球場對不上：四顆大鍵、上面寫找不到球場、沒有面板", q[0] and "找不到球場" in q[0] and q[1] == 4 and not q[2], q)
        check("(f) 沒有 JS 錯誤", not errs, errs); await ctx.close()
        # ---------- (f) 桿弟最上面的從成績進桿弟：沒有「‹ 成績」 ----------
        d6 = ago(6); ctx, pg, errs = await new_ctx(b)
        await setup(pg, "([d,days,sv])=>{localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d6, to_phone(raw_on(d6)), 0])
        await card_open(pg); await pg.locator(".rseg button:has-text('明細')").first.click(); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>scrollBy(0,40)"); await pg.click('.rcard.on .rcgo,.rsegrow a.rgo'); await pg.wait_for_timeout(4500)
        vis = await pg.evaluate("()=>!document.querySelector('.cad-back, .cad-subrow')")
        check("(f) 從成績進桿弟：沒有「‹ 成績」", vis)
        await pg.screenshot(path=O + "back_top.png"); shots.append("back_top")
        check("(f) 沒有 JS 錯誤", not errs, errs); await ctx.close()
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
    sys.exit(0 if all(ok) else 1)
asyncio.run(main())
