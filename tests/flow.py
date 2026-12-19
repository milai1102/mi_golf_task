# 場次頁和桿弟最上面的整理（使用者 2026-12-19）：
# (a) 場次頁「桿弟 ›」在「回顧｜明細｜開球」那排最右邊（和分段切換同一排、同高）；手機標題列只有「‹ 場次」，沒有日期球場；電腦右欄保留日期球場。
# (b) 場次列表最上面「＋ 補記一場」：選 12/10＋楊梅 → 桿弟是 12/10、楊梅、空白一場；看作者資料時不出現。
# (c) 桿弟最上面：日期在最前面、純顯示（點了沒反應）、球場▾ 開「球場」面板，面板沒有日期。
# 用法：FLOW_URL=http://127.0.0.1:埠/reports/ python3 tests/flow.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/flow_*
import asyncio, datetime, json, os, re, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("FLOW_URL", "http://localhost:8765/reports/")
OUTD = os.environ.get("FLOW_OUT", "/tmp/golf_tests"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/flow_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
ago = lambda n: (datetime.date.today() - datetime.timedelta(days=n)).isoformat()
RAW = json.load(open(R0 + 'data/raw/caddie/2026-12-01_楊梅.json', encoding='utf-8'))
def to_phone(r):
    """data/raw/caddie 的一場 → 桿弟在手機上存的格式（和 tests/reopen.py 一樣）"""
    D = json.loads(re.search(r"const REPORT = (\{.*?\});\n", open(R0 + "reports/index.html", encoding="utf-8").read(), re.S).group(1))["cc"]
    C = next(c for c in D["courses"] if c["short"] == r["course_short"]); holes = {}
    for ck, v in r["holes"].items():
        cid, h = ck.split("_"); li = next(i for i, L in enumerate(C["layouts"]) if L["cid"] == cid); s = []
        for x in v["shots"]:
            o = {"c": x["club"], "t": x["t"], "p": [0, 0]}
            q = x.get("drag") or ([x["lat"], x["lon"]] if x.get("lat") is not None else None)
            if q: o["f"] = [q[0], q[1], 5, 1]
            s.append(o)
        holes[f"{r['course_short']}|{li}|{h}"] = {"on": v["on"], "putts": v["putts"], "s": s}
    return {"day": r["date"], "holes": holes}
async def ctx_pg(b, w=None):
    ctx = await b.new_context(viewport={"width": w or W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); return ctx, pg, errs
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs_all = []
        d5 = ago(5); r = json.loads(json.dumps(RAW)); r['date'] = d5
        ctx, pg, errs = await ctx_pg(b)
        await pg.goto(BASE + "index.html"); await pg.evaluate("([d,days])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d5, to_phone(r)]); await pg.reload()
        await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(400)
        # (b) 補記一場
        _r = await pg.evaluate("()=>{const m=document.querySelector('#rounds .rlist .rmonth'),b=m.querySelector('.radd');const bb=b.getBoundingClientRect(),mb=m.getBoundingClientRect();return [document.querySelectorAll('.radd').length,bb.height,bb.right,mb.right,mb.height]}"); check("(b) 補記鍵在第一個月份標題右邊、不佔一排、只有一顆", _r[0] == 1 and _r[1] >= 44 and _r[2] <= _r[3] + 1 and _r[4] < 36, _r)
        y1 = await pg.evaluate("document.querySelector('#rounds .rlist .rcard').getBoundingClientRect().top"); await pg.evaluate("document.querySelector('.radd').remove()"); y2 = await pg.evaluate("document.querySelector('#rounds .rlist .rcard').getBoundingClientRect().top"); check("(b) 有沒有補記鍵，第一張卡片的位置一樣", abs(y1 - y2) < 0.5, (y1, y2)); await pg.reload(); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(400)
        await pg.screenshot(path=O + "list.png")
        await pg.click(".radd"); await pg.wait_for_selector(".cad-sheet .md-days"); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "add.png")
        t = await pg.inner_text(".cad-sheet"); check("(b) 補記面板：日期＋球場＋確認", "日期" in t and "昨天" in t and "確認" in t and "球場" in t, t)
        y = ago(9); await pg.evaluate("(v)=>{const i=document.querySelector('.cad-sheet .md-in');i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}))}", ago(9))
        check("(b) 其他日期選得到", await pg.evaluate("(v)=>!document.querySelector('.cad-sheet .md-d.on')&&true", y))
        await pg.click(".cad-sheet .md-course .rr-ed"); await pg.wait_for_selector(".cad-sheet .cpk"); await pg.wait_for_timeout(500); await pg.screenshot(path=O + "pick.png")
        await pg.fill(".cad-sheet .cpk-q", "楊梅"); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const r=[...document.querySelectorAll('.cad-sheet .cpk-list .tap, .cad-sheet .cpk-list [class*=row]')].find(x=>x.textContent.includes('楊梅'));r.click()}"); await pg.wait_for_timeout(400)
        t = await pg.inner_text(".cad-sheet .md-course"); check("(b) 選到楊梅", "楊梅" in t, t)
        await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(4000)
        st = await pg.evaluate("()=>({m:JSON.parse(localStorage.getItem('mi-caddie-mode')),sel:JSON.parse(localStorage.getItem('mi-caddie')),post:JSON.parse(localStorage.getItem('mi-caddie-post')||'{}'),mode:document.querySelector('.cad-mode').textContent,u:location.href})")
        check("(b) 桿弟：補登、日期是選的那天、楊梅、空白", st["m"]["d"] == y and st["m"]["mode"] == "post" and st["sel"][2] == "楊梅" and not st["post"].get(y, {}).get("holes") and "#" not in st["u"], st)
        check("(c) 日期鍵顯示過去的日子（橘色）", st["mode"].strip() == f"{int(y[5:7])}/{int(y[8:])}" and "past" in await pg.get_attribute(".cad-mode", "class"), st["mode"])
        await pg.screenshot(path=O + "cad_past.png")
        # (c) 日期鍵純顯示、球場面板
        await pg.click(".cad-mode", force=True, timeout=1500) if False else None
        before = await pg.evaluate("()=>document.querySelector('.cad-sheet')&&!document.querySelector('.cad-sheet').hidden")
        await pg.evaluate("()=>document.querySelector('.cad-mode').click()"); await pg.wait_for_timeout(300)
        check("(c) 點日期鍵沒反應", await pg.evaluate("()=>{const s=document.querySelector('.cad-sheet');return !s||s.hidden}"))
        pos = await pg.evaluate("()=>{const q=s=>document.querySelector(s).getBoundingClientRect();return [q('.cad-mode').left,q('.cad-course').left,q('.cad-seg').left,q('.cad-mode').height,q('.cad-course').height]}")
        check("(c) 順序：日期、球場、OUT IN；同高", pos[0] < pos[1] < pos[2] and abs(pos[3] - pos[4]) < 1, pos)
        await pg.click(".cad-course"); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "cad_panel.png")
        t = await pg.inner_text(".cad-sheet"); check("(c) 「球場」面板：有球場、球桿距離；沒有日期", "球場" in t and "球桿距離" in t and "日期" not in t and "今天＝" not in t and "球場和日期" not in t and await pg.locator(".cad-sheet .md-d").count() == 0, t)
        await pg.click(".cad-sheet .md-course .rr-ed"); await pg.wait_for_timeout(500)
        check("(c) 面板的「換球場 ›」開設定球場（選球場在裡面）", await pg.locator(".cad-sheet .combo .cname").count() == 1)
        await pg.screenshot(path=O + "cad_set.png"); await pg.click(".cad-sheet .finbar .cxl")
        # 回到今天（細排）→ 今天／規劃
        await pg.click(".cad-today"); await pg.wait_for_timeout(600); m = (await pg.inner_text(".cad-mode")).strip()
        check("(c) 回到今天後日期鍵是今天／規劃", m in ("今天", "規劃", "…"), m); await pg.screenshot(path=O + "cad_today.png")
        errs_all += errs; await ctx.close()
        # (a) 場次頁
        for w in sorted({W, 360, 1280}):
            ctx, pg, errs = await ctx_pg(b, w)
            await pg.goto(BASE + "index.html"); await pg.evaluate("([d,days])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:days}));localStorage.setItem('mi-caddie-saved',JSON.stringify({[d+'|楊梅']:'x'}))}", [d5, to_phone(r)]); await pg.reload()
            await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(300)
            if w < 900: await pg.click('#rounds .rlist .rcard'); await pg.wait_for_timeout(400)
            a = await pg.evaluate("()=>{const q=s=>{const e=document.querySelector(s);return e&&e.getBoundingClientRect()};const g=q('.rgo'),sg=q('.rseg');const t=document.querySelector('.rpt');const cb=q('.rpc .rcb');return {cb:cb&&[cb.width,cb.height],cbt:document.querySelector('.rpc .rttl')?.textContent,go:g&&[g.left,g.right,g.top,g.height],seg:sg&&[sg.left,sg.right,sg.top,sg.height],vw:innerWidth,title:t?t.textContent.replace(/\\s+/g,''):null,old:!!document.querySelector('.rpt a')}}")
            ok1 = a["go"] and a["seg"] and a["seg"][1] <= a["go"][0] and abs(a["go"][2] - a["seg"][2]) < 1 and abs(a["go"][3] - a["seg"][3]) < 1 and a["go"][1] <= a["vw"] + 0.5
            check(f"(a) {w}：「桿弟 ›」在分段切換同一排最右邊、同高", ok1, a)
            if w < 900: check(f"(a) {w}：沒有獨立返回那排，‹ 在卡片裡、至少 44x44", a["title"] is None and a["cb"] and a["cb"][0] >= 44 and a["cb"][1] >= 44 and a["cbt"].startswith("‹"), a)
            else: check(f"(a) {w}：右欄保留日期球場標題", a["title"] and "楊梅" in a["title"], a)
            await pg.screenshot(path=O + f"round_{w}.png")
            href = await pg.get_attribute(".rgo", "href"); check(f"(a) {w}：桿弟鍵連到 #open", "caddie.html#open=" in href, href)
            errs_all += errs; await ctx.close()
        # 看作者資料：沒有「＋ 補記一場」
        ctx, pg, errs = await ctx_pg(b)
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_selector(".lfirst button.go"); await pg.click(".lfirst button.go"); await pg.wait_for_selector('#rounds .rlist .rcard', timeout=20000); await pg.wait_for_timeout(500)
        check("(b) 看作者資料（範例）時沒有「＋ 補記一場」", await pg.locator(".radd").count() == 0)
        # (d) 第 11 場起縮成一行；場次頁保留「場次｜數據｜球場」，位置和列表一樣，點「場次」回列表
        nrow = await pg.locator("#rounds .rlist .rcard").count(); nfull = await pg.locator("#rounds .rlist .rcard:not(.rrow)").count(); rows = await pg.locator("#rounds .rlist .rrow").count()
        check("(d) 完整卡片 10 張、其餘一行", nfull == 10 and rows == nrow - 10 and rows > 0, (nrow, nfull, rows))
        hh = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rrow')].every(x=>x.getBoundingClientRect().height>=44)"); check("(d) 一行至少 44 px 高", hh)
        txt = (await pg.locator("#rounds .rrow").first.inner_text()).replace("\n", " "); check("(d) 一行有日期、球場、總桿", re.search(r"\d\d/\d\d.+\d+$", txt) is not None, txt)
        ys = await pg.evaluate("()=>{const a=document.querySelector('.rsub').getBoundingClientRect();return [a.top,a.height]}")
        if W < 900:
            await pg.locator("#rounds .rrow").first.scroll_into_view_if_needed(); await pg.screenshot(path=O + "d_list.png")
            await pg.locator("#rounds .rrow").first.click(); await pg.wait_for_selector(".rpage"); await pg.wait_for_timeout(300)
            ys2 = await pg.evaluate("()=>{const a=document.querySelector('.rsub');if(!a)return null;const r=a.getBoundingClientRect();return [r.top+scrollY,r.height,getComputedStyle(a).display]}")
            check("(d) 場次頁有「場次｜數據｜球場」、同一個 y", ys2 and ys2[2] != "none" and abs(ys2[0] - (ys[0] + 0)) < 60 and abs(ys2[1] - ys[1]) < 1, (ys, ys2))
            await pg.screenshot(path=O + "d_page.png"); await pg.evaluate("()=>scrollTo(0,0)")
            await pg.click(".rsub a.on"); await pg.wait_for_timeout(300); check("(d) 點「場次」回列表", await pg.locator(".rpage").count() == 0 and await pg.locator("#rounds .rlist .rcard").count() == nrow)
        else:
            await pg.locator("#rounds .rrow").first.click(); await pg.wait_for_timeout(300); check("(d) 電腦點一行右欄換那一場、選到的一行有 on", await pg.locator("#rounds .rrow.on").count() == 1)
            await pg.screenshot(path=O + "d_wide.png")
        errs_all += errs; await ctx.close(); await b.close()
        check("沒有 JavaScript 錯誤", not errs_all, errs_all)
    print("errs:", errs_all, "全部通過" if all(ok) else "有失敗")
asyncio.run(main())
