# 刪除一場（2026-12-23 四顆大鍵，docs/2026-12/2026-12-23_桿弟四顆大鍵與今天的卡片.md）：過去的比賽只能看、沒有刪除；按右上角「修改」之後地圖左上角才有「刪除這一場」；補登的（自己要補的）有紀錄就有。
# 先問「刪除 M/D 球場？」＋記了幾洞＋「刪除／取消」。看作者的資料時沒有修改、沒有刪除；上場記錄、規劃沒有（今天的在四顆大鍵下面刪，tests/caddiehome.py）。刪掉 → 成績頁不見、其他場次和其他鍵一個字都不動、回到四顆大鍵。
# 用法：DEL_URL=http://127.0.0.1:埠/reports/ python3 tests/delround.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/del_*
import asyncio, json, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.environ.setdefault("FLOW_URL", os.environ.get("DEL_URL", "http://localhost:8765/reports/"))
sys.argv = sys.argv[:1] + [SCH, str(W)]
import flow, cadlib
BASE = os.environ.get("DEL_URL", "http://localhost:8765/reports/")
OUTD = os.environ.get("DEL_OUT", "/tmp/golf_tests"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}/del_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs_all = []
        d5, d8 = flow.ago(5), flow.ago(8)
        r5 = json.loads(json.dumps(flow.RAW)); r5['date'] = d5; r8 = json.loads(json.dumps(flow.RAW)); r8['date'] = d8
        ctx, pg, errs = await flow.ctx_pg(b, W)
        await pg.goto(BASE + "index.html")
        await pg.evaluate("""([d5,p5,d8,p8])=>{localStorage.clear();localStorage.setItem('mi-caddie-post',JSON.stringify({[d5]:p5}));localStorage.setItem('mi-caddie-days',JSON.stringify({[d8]:p8}));
          localStorage.setItem('mi-caddie-saved',JSON.stringify({[d5+'|楊梅']:'x',[d8+'|楊梅']:'x'}));localStorage.setItem('mi-caddie-keep',JSON.stringify([d5]));
          localStorage.setItem('mi-caddie-view',JSON.stringify({day:'x',holes:{'楊梅|0|1':{s:[{c:'1W',p:[1,1],t:1}]}}}));localStorage.setItem('mi-zz-other','keep me')}""", [d5, flow.to_phone(r5), d8, flow.to_phone(r8)])
        if SCH == 'dark': await pg.evaluate("()=>localStorage.setItem('mi-theme-cad','dark')")
        await pg.reload(); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(500)
        n0 = await pg.locator('#rounds .rlist .rcard').count(); check("一開始兩場", n0 == 2, n0)
        snap = lambda: pg.evaluate("()=>{const o={};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);o[k]=localStorage.getItem(k)}return o}")
        await pg.goto(BASE + "caddie.html#open=" + d5 + "|楊梅"); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        before = await snap()
        check("從成績打開：沒有「‹ 成績」", await pg.evaluate("()=>!document.querySelector('.cad-back, .cad-subrow')"))
        md = f"{int(d5[5:7])}/{int(d5[8:])}"
        check("從成績打開＝過去的比賽：球場名後面「M/D」", await cadlib.mode(pg) == f"過去 {md}", await cadlib.mode(pg))
        md8 = f"{int(d8[5:7])}/{int(d8[8:])}"; chip = lambda: pg.evaluate("()=>{const e=document.querySelector('.cad-here');return e.getClientRects().length?e.innerText.trim():''}")
        check("只能看：右上角「修改」、沒有「刪除這一場」", (await pg.inner_text(".cad-add")).split() == ["✎", "修改"] and await chip() == "", await chip()); await pg.screenshot(path=O + "view.png")
        await cadlib.edit(pg); check("按「修改」之後：左上角「刪除這一場」、右上角「改成績」", await chip() == "刪除這一場" and "改成績" in await pg.inner_text(".cad-add"), (await chip(), await pg.inner_text(".cad-add"))); await pg.screenshot(path=O + "edit.png")
        await pg.click(".cad-here"); await pg.wait_for_timeout(300); t = await pg.inner_text(".cad-sheet .dlr")
        check("先問「刪除 M/D 楊梅？」、寫記了 18 洞、刪了就沒有了", f"刪除 {md} 楊梅？" in t and "18 洞" in t and "刪了就沒有了" in t, t); await pg.screenshot(path=O + "ask.png")
        g = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .dlr .finbar button')].map(e=>[e.textContent,e.getBoundingClientRect().height>=44,parseFloat(getComputedStyle(e).fontSize)>=16])"); check("「刪除」「取消」都 44 px 以上、16 px 字", g == [["刪除", True, True], ["取消", True, True]], g)
        await pg.mouse.click(W // 2, 80); await pg.wait_for_timeout(200); check("點外面不關、不刪", await pg.locator(".cad-sheet .dlr").count() == 1)
        await pg.click(".cad-sheet .dlr .cxl"); await pg.wait_for_timeout(200)
        check("取消：面板關掉、什麼都沒刪", await pg.locator(".cad-sheet .dlr").count() == 0 and (await snap()).get('mi-caddie-post') == before.get('mi-caddie-post'))
        await pg.click(".cad-here"); await pg.wait_for_timeout(200); await pg.click(".cad-sheet .dlr .dly"); await pg.wait_for_timeout(800)
        check("刪完回到四顆大鍵", await cadlib.at_home(pg) and await pg.locator(".cad-sheet .box").count() == 0); await pg.screenshot(path=O + "after.png")
        after = await snap()
        post = json.loads(after.get('mi-caddie-post') or '{}'); rr = json.loads(after.get('mi-caddie-rounds') or '{}'); keep = json.loads(after.get('mi-caddie-keep') or '[]'); sv = json.loads(after.get('mi-caddie-saved') or '{}')
        check("補登、成績、keep、saved 裡的那一場都拿掉", d5 not in post and f"{d5}|楊梅" not in rr and d5 not in keep and f"{d5}|楊梅" not in sv, (list(post), list(rr), keep, list(sv)))
        check("另一場（正式 d8）和其他鍵不動", all(after.get(k) == before.get(k) for k in ('mi-caddie-days', 'mi-caddie-view', 'mi-zz-other', 'mi-theme-cad')) and f"{d8}|楊梅" in rr and f"{d8}|楊梅" in sv, [k for k in ('mi-caddie-days', 'mi-caddie-view', 'mi-zz-other') if after.get(k) != before.get(k)])
        await pg.click(".cad-home .ch-past"); await pg.wait_for_timeout(300); pr = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-prow .pd')].map(e=>e.textContent)")
        check("過去比賽的清單只剩另一場", pr == [md8], pr); await pg.click(".cad-sheet .finbar .cxl")
        # 規劃、上場記錄：沒有「刪除這一場」
        await cadlib.plan(pg, "楊梅"); check("規劃：沒有刪除這一場", "刪除" not in await chip(), await chip())
        await cadlib.live(pg, "楊梅"); check("上場記錄：沒有刪除這一場（左上角是定位燈）", "刪除" not in await chip() and await cadlib.mode(pg) == "上場記錄", await chip())
        # 補登（從桿弟自己補登，|||add）：直接能改，有紀錄就有「刪除這一場」；沒有紀錄的一天沒有
        await pg.goto(BASE + "caddie.html#open=" + d8 + "|楊梅|||add"); await pg.reload(); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        check("補登的一天：「補登 M/D」、有「刪除這一場」", await cadlib.mode(pg) == f"補登 {md8}" and await chip() == "刪除這一場", (await cadlib.mode(pg), await chip()))
        await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html#open=" + flow.ago(3) + "|楊梅|||add"); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        check("空白的補登：沒有「刪除這一場」", (await cadlib.mode(pg)).startswith("補登 ") and await chip() == "", await chip())
        await pg.goto(BASE + "index.html"); await pg.wait_for_selector('#rounds .rlist .rcard'); await pg.wait_for_timeout(500)
        cards = await pg.evaluate("()=>[...document.querySelectorAll('#rounds .rlist .rcard')].map(e=>e.textContent)")
        check("成績頁只剩另一場", len(cards) == 1, cards)
        # 匯入的歷史（mi-hist）裡的那一場也拿掉：直接呼叫 REOPEN.drop
        await pg.goto(BASE + "caddie.html"); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(800)
        hk = await pg.evaluate("(d)=>{localStorage.setItem('mi-hist',JSON.stringify({v:1,rounds:{[d+'|楊梅']:{r:[],h:[]},['2020-01-01|楊梅']:{r:[],h:[]}}}));const n=REOPEN.drop(d,'楊梅');return [n,Object.keys(JSON.parse(localStorage.getItem('mi-hist')).rounds)]}", d8)
        check("mi-hist 裡的那一場拿掉、其他的留著", hk[1] == ['2020-01-01|楊梅'] and hk[0] > 0, hk)
        errs_all += errs; await ctx.close()
        # 看作者的資料：沒有刪除鍵
        ctx, pg, errs = await flow.ctx_pg(b, W)
        await pg.goto(BASE + "index.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_selector(".lfirst button.go"); await pg.click(".lfirst button.go"); await pg.wait_for_selector('#rounds .rlist .rcard', timeout=20000); await pg.wait_for_timeout(500)
        href = await pg.evaluate("()=>{const c=document.querySelector('#rounds .rlist .rcard');c.click();return document.querySelector('.rcgo,.rgo')&&document.querySelector('.rcgo,.rgo').getAttribute('href')}"); await pg.wait_for_timeout(300)
        href = href or await pg.get_attribute(".rcgo,.rgo", "href")
        await pg.goto(BASE + href); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        check("看作者的資料：從成績打開也是「M/D」", (await cadlib.mode(pg)).startswith("過去 "), await cadlib.mode(pg))
        c = await pg.evaluate("()=>['.cad-here','.cad-add','.cad-finb'].map(q=>{const e=document.querySelector(q);return e.getClientRects().length?e.innerText:''})"); check("看作者的資料：沒有修改、沒有刪除、沒有記錄成績", c == ["", "", ""], c); await pg.screenshot(path=O + "av.png")
        await pg.click(".cad-mode"); await pg.wait_for_timeout(300); await pg.click(".cad-home .ch-past"); await pg.wait_for_timeout(300); check("看作者的資料：過去比賽列作者的場次、沒有刪除", await pg.locator(".cad-sheet .md-prow").count() > 3 and "刪除" not in await pg.inner_text(".cad-sheet"))
        errs_all += errs; await ctx.close(); await b.close()
        check("沒有 JS 錯誤", not errs_all, errs_all)
    print("全部通過" if all(ok) else "有失敗")
asyncio.run(main())
