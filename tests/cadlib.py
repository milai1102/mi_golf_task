BAG = ["1W", "H", "6i", "8i", "P", "A", "54°"]
async def club(pg, sel="sg", lie=None):
    await pg.click(".cad-add"); await pg.wait_for_timeout(120)
    if lie: await pg.locator(f'.cad-sheet .lies button[data-l="{lie}"]').click()
    if isinstance(sel, int): sel = BAG[sel - 1] if sel <= len(BAG) else BAG[0]
    q = ".cad-sheet .clubs3 button.sg" if sel == "sg" else f'.cad-sheet .clubs3 button[data-c="{sel}"]'
    if await pg.locator(q).count() == 0: q = '.cad-sheet .clubs3 button[data-c="H"]'
    await pg.locator(q).first.click()
    await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}")
ROW = "[document.querySelector('.cad-edit').hidden ? '' : document.querySelector('.cad-edit').textContent, document.querySelector('.cad-add').textContent, document.querySelector('.cad-finb').textContent].join(' | ')"

async def hole(pg, n):
    await pg.click(".cad-hole"); await pg.wait_for_timeout(120)
    await pg.locator(f".cad-sheet .hgrid button:nth-of-type({n})").click()

def fill(D, plays=False):
    """桿弟頁用球場簡圖時（REPORT.cm，2026-12-18）頁面裡沒有球場資料：照網頁同一套轉法（node src/course_model/caddie_dump.js）補回 sec.data、geo，
    測試照舊用索引、像素座標。舊的資料（caddie_src: old）原樣回傳。"""
    import json, os, subprocess
    sec = next((x for x in D.get("sections", []) if x.get("kind") == "caddie"), None)
    if not sec or sec.get("data") or not D.get("cm"): return D
    R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    X = json.loads(subprocess.run(["node", os.path.join(R, "src/course_model/caddie_dump.js"), os.path.join(R, "reports/caddie.html")], capture_output=True, text=True, check=True).stdout)
    sec["data"] = X["data"]; D["geo"] = X["geo"]
    if plays: _plays(sec["data"])
    return D

def _plays(data):
    """歷次擊球（H.plays：真實打過的每一桿，btnround.py 拿來當答案）。網頁不用，球場簡圖的頁面裡沒有，從資料庫照舊的算法算出來、照「分區代碼＋洞號」接上。"""
    import os, shutil, sqlite3, sys, tempfile
    R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "src"))
    from report.pages import section_caddie
    tmp = os.path.join(tempfile.mkdtemp(), "g.db"); shutil.copyfile(os.path.join(R, "data/processed/golf.db"), tmp)
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()): old = section_caddie(sqlite3.connect(tmp))
    P = {}
    for c in old["data"]:
        for L in c["layouts"]:
            for H in L["holes"]:
                if H.get("plays"): P.setdefault((L["cid"], H["h"]), H)
    for c in data:
        for L in c["layouts"]:
            for H in L["holes"]:
                o = P.get((L["cid"], H["h"]))
                if o and H.get("ll") and not H.get("nopos"):      # 擊球的像素座標是舊的圖框：打過的洞新舊圖框一樣（tests/coursedata_node.js）
                    H["plays"] = o["plays"]

def author_model(D):
    """公開網站的桿弟頁沒有作者的球桿樣本（PR #360）：要用作者的「依紀錄」測的，Python 這邊照原本的算法從資料庫算回模型，
    瀏覽器那邊用 author(ctx) 打開「看作者的高爾夫球資料」（tests/authorview.py 驗過兩邊一樣）。"""
    import contextlib, io, os, shutil, sqlite3, sys, tempfile
    R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "src"))
    from report.pages import section_caddie
    tmp = os.path.join(tempfile.mkdtemp(), "g.db"); shutil.copyfile(os.path.join(R, "data/processed/golf.db"), tmp)
    with contextlib.redirect_stdout(io.StringIO()): old = section_caddie(sqlite3.connect(tmp))
    sec = next(x for x in D["sections"] if x.get("kind") == "caddie"); sec["model"] = old["model"]
    return D

async def author(ctx):
    """這個瀏覽器 context 的每一頁都在「看作者的高爾夫球資料」（reports/author_data.json），localStorage 清掉之後重新載入也一樣。"""
    import json, os
    R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    txt = open(os.path.join(R, "reports/author_data.json"), encoding="utf-8").read(); o = json.loads(txt); ds = sorted(r["r"][1] for r in o["rounds"])
    flag = json.dumps({"on": 1, "n": len(ds), "first": ds[0], "last": ds[-1], "at": o.get("exported", "")})
    await ctx.add_init_script("(()=>{try{localStorage.setItem('mi-av',%s);localStorage.setItem('mi-av-data',%s)}catch(e){}})()" % (json.dumps(flag), json.dumps(txt)))

async def mode(pg):
    """現在是哪一種（第一列最左邊的模式鍵，2026-12-22）：上場回「上場記錄」；其他回模式鍵的兩個字＋日期（規劃在地圖左上角那一格、補登和過去在球場名後面）（「規劃」「規劃 12/25」「補登 12/18」「過去 12/18」）"""
    return await pg.evaluate("()=>(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('').replace(/^預計 /,'');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode'))")

async def open_course(pg):
    """選球場的畫面（2026-12-23 起：左上角 → 四顆大鍵；上場記錄中＝「換球場」→「其他球場」，其他＝「規劃球場」→「其他球場」；沒有可以列的就直接是選球場）。
    上場的選好直接進地圖；規劃的選好還有一頁「② 加進行事曆？」要按確認（sheet_ok）"""
    m = await pg.evaluate("()=>document.querySelector('.cad-mode').dataset.m")
    await go_home(pg)
    if m == "live" and await pg.locator(".cad-home .chc-w").count(): await pg.evaluate("()=>__cadChange()")
    else: await pg.click(".cad-home .ch-" + ("live" if m == "live" else "view"))
    await pg.wait_for_timeout(350)
    if await pg.locator(".cad-sheet .lv-oth").count(): await pg.click(".cad-sheet .lv-oth"); await pg.wait_for_timeout(300)

async def sheet_ok(pg, sel=".cad-sheet .finbar .ok"):
    """按面板的確認（上場記錄換球場選好就直接進地圖，沒有這一頁）"""
    if await pg.locator(sel).count(): await pg.click(sel); await pg.wait_for_timeout(250)

async def at_home(pg):
    """現在看的是不是四顆大鍵"""
    if await pg.locator(".ask-card", has_text="知道了").count(): await pg.click(".ask-ok"); await pg.wait_for_timeout(150)   # 沒有定位權限的說明
    return await pg.locator(".cad-home").is_visible()

async def go_home(pg):
    """回到桿弟的三張圖卡：按右下角「返回」（2026-12-26）；從成績進來的那一場返回是回成績，再打開桿弟"""
    if await at_home(pg): return
    base = pg.url.split("/reports/")[0] + "/reports/"; await pg.click("body>.bksq"); await pg.wait_for_timeout(300)
    if "caddie.html" not in pg.url: await pg.goto(base + "caddie.html"); await pg.wait_for_timeout(1800)
    if not await at_home(pg): await pg.click("body>.bksq"); await pg.wait_for_timeout(300)

async def pick(pg, name):
    """選球場的畫面：搜尋、點那一座"""
    await pg.wait_for_selector(".cad-sheet .cpk-q"); await pg.wait_for_timeout(300); await pg.fill(".cad-sheet .cpk-q", name); await pg.wait_for_timeout(400)
    await pg.locator(f'.cad-sheet .cpk-list .cpk-row[data-s="{name}"]').first.click(); await pg.wait_for_timeout(700)

async def plan(pg, name=None, ok=True):
    """左上角 → 規劃球場 →（有清單就「其他球場」）→ 選球場 →「規劃球場」面板（① 去哪一座？ ② 加進行事曆？）；ok＝按確認。name 沒給＝現在這一座"""
    name = name or await pg.evaluate("()=>document.querySelector('.cad-course b').textContent")
    await go_home(pg)
    await pg.click(".cad-home .ch-view"); await pg.wait_for_timeout(300)
    if await pg.locator(".cad-sheet .lv-oth").count(): await pg.click(".cad-sheet .lv-oth")
    await pick(pg, name); await pg.wait_for_selector(".cad-sheet .mdbox[data-fn=view]")
    if ok: await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500)

async def live(pg, name=None):
    """左上角 → 上場記錄 name（自己選：今天已經有一場就「換球場」，其他照「上場記錄」；有清單就「其他球場」→ 選球場，選好直接進地圖）。name 沒給＝回到今天那一場，沒有就現在這一座"""
    await go_home(pg)
    cur = await pg.evaluate("()=>document.querySelector('.cad-course b').textContent")
    if name and await pg.locator(".cad-home .chc-w").count(): await pg.evaluate("()=>__cadChange()")
    else: await pg.click(".cad-home .ch-live")
    await pg.wait_for_timeout(500)
    if await pg.locator(".cad-sheet .lv-ls").count(): await pg.click(".cad-sheet .lv-oth"); await pick(pg, name or cur)

async def go_mode(pg, k):
    """左上角 → 四顆大鍵 → 上場記錄（live）／規劃現在這一座（view）"""
    await (plan(pg) if k == "view" else live(pg))

async def edit(pg):
    """過去的比賽只能看：先按「修改」（已經可以改的就不動）。打完的一場那顆鍵在計分卡下面、寫「修改成績」，按了直接打開這一洞的成績：先取消"""
    if await pg.get_attribute(".cad-add", "data-ro") == "1":
        await pg.click(".cad-add"); await pg.wait_for_timeout(400)
        if await pg.locator(".cad-pst > .cad-add").count() and await pg.locator(".cad-sheet .cxl").count(): await sheet_cxl(pg); await pg.wait_for_timeout(300)

async def sheet_cxl(pg, sel=".cad-sheet .finbar .cxl"):
    """按面板的取消（沒有面板就算了：規劃的選球場按返回直接回到四顆大鍵）"""
    if await pg.locator(sel).count(): await pg.click(sel); await pg.wait_for_timeout(250)

async def edit3(g, club=None, pp=False, lie=None, hz=None):
    """改最後記的那一桿（「＋」按一下就記好，球桿事後補）：點建議框那一列；還沒選球桿的先跳出三支，都走「其他」到原本的面板"""
    await g.locator(".hud.br .r.done:not(.fput):not(.fsum)").last.click(); await g.wait_for_timeout(250)
    if await g.locator(".cad-sheet .pk4").count(): await g.click(".cad-sheet .pk4 .ot"); await g.wait_for_timeout(250)
    if lie: await g.locator(f'.cad-sheet .lies button[data-l="{lie}"]').click()
    if pp: await g.click('.cad-sheet .lies button[data-l="G"]')
    if hz: await g.locator(f'.cad-sheet .lies.p2 button[data-l="{hz}"]').click()
    if club: await g.click(f'.cad-sheet .clubs3 button[data-c="{club}"]')
    sel = await g.evaluate("()=>(document.querySelector('.cad-sheet .clubs3 .on')||{dataset:{}}).dataset.c"); await g.wait_for_timeout(550); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(250); return sel

async def del3(g):
    """刪掉最後記的那一桿：點那一列 →（還沒選球桿的走「其他」）→ 垃圾桶 → 刪除"""
    await g.locator(".hud.br .r.done:not(.fput):not(.fsum)").last.click(); await g.wait_for_timeout(300)
    if await g.locator(".cad-sheet .pk4").count(): await g.click(".cad-sheet .pk4 .ot"); await g.wait_for_timeout(600)
    await g.click(".cad-sheet .delx"); await g.wait_for_timeout(300); await g.click(".ask-ok"); await g.wait_for_timeout(300)
