# 刪除一場（使用者 2026-12-19）：桿弟左上角「這一場要做什麼？」選「過去的比賽」才有紅框「🗑 刪除這一場（M/D 球場）」，刪的是清單裡選到的那一場。
# 上場記錄、上場前規劃、補登一場沒有這顆鍵；看作者的資料時也沒有。過去的一場刪掉 → 成績頁不見、其他場次和其他鍵一個字都不動、切到上場前規劃。
# 用法：DEL_URL=http://127.0.0.1:埠/reports/ python3 tests/delround.py [dark|light] [寬度]　截圖在 /tmp/golf_tests/del_*
import asyncio, json, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.environ.setdefault("FLOW_URL", os.environ.get("DEL_URL", "http://localhost:8765/reports/"))
sys.argv = sys.argv[:1] + [SCH, str(W)]
import flow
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
        check("從成績打開：有「‹ 成績」", await pg.evaluate("()=>{const b=document.querySelector('.cad-back');return !!b&&!b.hidden&&b.offsetParent!==null}"))
        md = f"{int(d5[5:7])}/{int(d5[8:])}"
        check("從成績打開＝過去的比賽：左上角「M/D」", (await pg.inner_text(".cad-mode")).strip() == f"{md}", await pg.inner_text(".cad-mode"))
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .md-pick"); await pg.wait_for_timeout(300); await pg.screenshot(path=O + "panel.png")
        check("預選「過去的比賽」、清單選到這一場", await pg.evaluate("(md)=>{const o=document.querySelector('.cad-sheet .md-pick.on');const r=document.querySelector('.cad-sheet .md-prow.on');return o&&o.dataset.k==='past'&&r&&r.querySelector('.pd').textContent===md}", md))
        t = (await pg.inner_text(".cad-sheet .md-rdel .rst")).strip(); check("過去的比賽：有「🗑 刪除這一場（M/D 楊梅）」", t == f"🗑 刪除這一場（{md} 楊梅）", t)
        g = await pg.evaluate("()=>{const e=document.querySelector('.cad-sheet .md-rdel .rst');const bx=e.closest('.box');bx.scrollTop=bx.scrollHeight;const r=e.getBoundingClientRect(),f=document.querySelector('.cad-sheet .finbar').getBoundingClientRect(),o=document.querySelector('.cad-sheet .md-past').getBoundingClientRect();return [r.height,parseFloat(getComputedStyle(e).fontSize),r.top>o.bottom,r.bottom<=f.top+1,r.bottom,f.top]}")
        check("刪除鍵 44 px 高、16 px 字、在清單下面、確認上面", g[0] >= 44 and g[1] >= 16 and g[2] and g[3], g)
        vis = "()=>{const e=document.querySelector('.cad-sheet .md-rdel');return !!e&&!e.hidden&&!!e.offsetHeight}"
        for k, nm in (("live", "上場記錄"), ("view", "上場前規劃"), ("add", "補登一場")):
            await pg.click(f".cad-sheet .md-pick[data-k={k}]"); await pg.wait_for_timeout(150)
            check(f"選「{nm}」：沒有刪除鍵", not await pg.evaluate(vis))
            if k == "live": await pg.screenshot(path=O + "panel_live.png")
        await pg.click(".cad-sheet .md-pick[data-k=past]"); await pg.wait_for_timeout(150); check("回到「過去的比賽」：刪除鍵又出現", await pg.evaluate(vis))
        md8 = f"{int(d8[5:7])}/{int(d8[8:])}"
        await pg.evaluate("(md)=>{[...document.querySelectorAll('.cad-sheet .md-prow')].find(e=>e.querySelector('.pd').textContent===md).click()}", md8); await pg.wait_for_timeout(150)
        t = (await pg.inner_text(".cad-sheet .md-rdel .rst")).strip(); check("點清單另一場：刪除鍵換成那一場", t == f"🗑 刪除這一場（{md8} 楊梅）", t)
        await pg.evaluate("(md)=>{[...document.querySelectorAll('.cad-sheet .md-prow')].find(e=>e.querySelector('.pd').textContent===md).click()}", md); await pg.wait_for_timeout(150)
        await pg.screenshot(path=O + "panel_end.png")
        await pg.click(".cad-sheet .md-rdel .rst"); await pg.wait_for_timeout(200)
        t = await pg.inner_text(".cad-sheet .md-rdel"); check("先問「確定刪除 M/D 楊梅 這一場嗎？」＋刪除／取消", f"確定刪除 {md} 楊梅 這一場嗎？" in t and "刪除" in t and "取消" in t, t)
        await pg.screenshot(path=O + "ask.png")
        await pg.click(".cad-sheet .md-rdel .cxl"); await pg.wait_for_timeout(200)
        check("取消：回到刪除鍵、什麼都沒刪", await pg.locator(".cad-sheet .md-rdel .rst").count() == 1 and (await snap()).get('mi-caddie-post') == before.get('mi-caddie-post'))
        await pg.click(".cad-sheet .md-rdel .rst"); await pg.click(".cad-sheet .md-rdel .rst-yes"); await pg.wait_for_timeout(800)
        m = (await pg.inner_text(".cad-mode")).strip(); msg = await pg.inner_text(".cad-msg")
        check("刪完切到上場前規劃、寫「已刪除 M/D 楊梅」", m == "上場前規劃" and f"已刪除 {md} 楊梅" in msg, (m, msg)); await pg.screenshot(path=O + "after.png")
        after = await snap()
        post = json.loads(after.get('mi-caddie-post') or '{}'); rr = json.loads(after.get('mi-caddie-rounds') or '{}'); keep = json.loads(after.get('mi-caddie-keep') or '[]'); sv = json.loads(after.get('mi-caddie-saved') or '{}')
        check("補登、成績、keep、saved 裡的那一場都拿掉", d5 not in post and f"{d5}|楊梅" not in rr and d5 not in keep and f"{d5}|楊梅" not in sv, (list(post), list(rr), keep, list(sv)))
        check("另一場（正式 d8）和其他鍵不動", all(after.get(k) == before.get(k) for k in ('mi-caddie-days', 'mi-caddie-view', 'mi-zz-other', 'mi-theme-cad')) and f"{d8}|楊梅" in rr and f"{d8}|楊梅" in sv, [k for k in ('mi-caddie-days', 'mi-caddie-view', 'mi-zz-other') if after.get(k) != before.get(k)])
        # 規劃：沒有刪除鍵；切到過去的比賽，清單只剩另一場
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .md-pick"); await pg.wait_for_timeout(200)
        check("上場前規劃：沒有刪除鍵", not await pg.evaluate(vis))
        await pg.click(".cad-sheet .md-pick[data-k=past]"); await pg.wait_for_timeout(150)
        pr = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .md-prow .pd')].map(e=>e.textContent)")
        check("清單只剩另一場、還沒選就沒有刪除鍵", pr == [md8] and not await pg.evaluate(vis), pr); await pg.click(".cad-sheet .finbar .cxl")
        # 補登一場（從桿弟自己補登，|||add）：沒有刪除鍵
        await pg.goto(BASE + "caddie.html#open=" + d8 + "|楊梅|||add"); await pg.reload(); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        check("補登的一天：左上角「補登 M/D」", (await pg.inner_text(".cad-mode")).strip() == f"補登 {md8}", await pg.inner_text(".cad-mode"))
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .md-pick"); await pg.wait_for_timeout(200)
        check("補登的一天：預選補登、沒有刪除鍵", await pg.evaluate("()=>document.querySelector('.cad-sheet .md-pick.on').dataset.k==='add'") and not await pg.evaluate(vis)); await pg.click(".cad-sheet .finbar .cxl")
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
        href = await pg.evaluate("()=>{const c=document.querySelector('#rounds .rlist .rcard');c.click();return document.querySelector('.rgo')&&document.querySelector('.rgo').getAttribute('href')}"); await pg.wait_for_timeout(300)
        href = href or await pg.get_attribute(".rgo", "href")
        await pg.goto(BASE + href); await pg.wait_for_selector(".cad-course"); await pg.wait_for_timeout(2500)
        await pg.click(".cad-mode"); await pg.wait_for_selector(".cad-sheet .finbar"); await pg.wait_for_timeout(200)
        check("看作者的資料：從成績打開也是「M/D」", (await pg.inner_text(".cad-mode")).strip().startswith("12/"), await pg.inner_text(".cad-mode"))
        await pg.click(".cad-sheet .md-pick[data-k=past]"); await pg.wait_for_timeout(150)
        check("看作者的資料：過去的比賽列作者的場次、沒有刪除鍵", await pg.locator(".cad-sheet .md-prow").count() > 3 and not await pg.evaluate(vis)); await pg.screenshot(path=O + "av.png")
        errs_all += errs; await ctx.close(); await b.close()
        check("沒有 JS 錯誤", not errs_all, errs_all)
    print("全部通過" if all(ok) else "有失敗")
asyncio.run(main())
