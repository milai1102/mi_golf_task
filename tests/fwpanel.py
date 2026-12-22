"""「開球」那一張圖：桿弟記的一場沒記球位（2026-11-26 南寶）時，上球道照球場檔判斷。
網路、快取的各種狀況：① 有網路：畫出來就是判斷好的 ② 存過之後斷網重開：一樣的數字，中間沒閃過「沒有判斷」③ 沒存過又沒網路：馬上寫記下來的、不畫圖（沒有路線，左右偏幾碼是錯的），有網路之後再點就有
④ 網路很慢：先寫沒有判斷，讀到了換成圖（只變一次）⑤ 球場檔沒有描過球道：寫沒有判斷，不是「上球道 0 球」⑥ 看作者的資料（有記的）不受影響。
用法：FW_URL=http://127.0.0.1:埠/reports/ python3 tests/fwpanel.py [light|dark] [寬度] [輸出資料夾]　約 25 秒
"""
import asyncio, json, os, re, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("FW_URL", "http://127.0.0.1:8791/reports/"); SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
OUT = sys.argv[3] if len(sys.argv) > 3 else "/tmp/golf_tests"; os.makedirs(OUT, exist_ok=True); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
RAW = json.load(open(R0 + "data/raw/caddie/2026-11-26_南寶.json", encoding="utf-8")); KEY = "2026-11-26|南寶"
SEEN = "window.__seen=[];new MutationObserver(()=>{const t=document.querySelector('.rmsum>div');const s=t&&t.textContent;if(s&&__seen[__seen.length-1]!==s)__seen.push(s)}).observe(document,{subtree:true,childList:true,characterData:true});"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        async def ctx(): c = await b.new_context(viewport={"width": W, "height": 900}, device_scale_factor=2, color_scheme=SCH); await c.add_init_script(SEEN); await c.add_init_script("if(location.protocol!=='about:'&&!localStorage.getItem('mi-caddie-rounds'))localStorage.setItem('mi-caddie-rounds'," + json.dumps(json.dumps({KEY: RAW}, ensure_ascii=False)) + ")"); return c
        async def panel(pg, wait=1200):
            await pg.goto("about:blank"); await pg.goto(URL + "index.html#r=" + KEY + "|開球"); await pg.wait_for_selector(".rmsum", timeout=8000); t0 = await pg.locator(".rmsum > div").first.text_content(); await pg.wait_for_timeout(wait); return t0, await pg.locator(".rmsum > div").first.text_content(), await pg.evaluate("()=>__seen")
        want = re.compile(r"一號木 14 球・平均 \d+ 碼・上球道 5 球$")
        c = await ctx(); pg = await c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        v = await (await c.request.get(URL + "../VERSION")).text(); await pg.goto(URL + "index.html"); check(f"伺服器是這一版 v{v.strip()}", open(R0 + "VERSION").read().strip() == v.strip() == await pg.evaluate("()=>String(REPORT.ver)"))
        a, z, s = await panel(pg); check("有網路：上球道 5 球（手錶同一場記的是 2、5、7、10、11、13 洞），沒閃過別的數字", want.search(z) and len(s) == 1, s); await pg.locator(".panel").first.screenshot(path=f"{OUT}/fw_{SCH}{W}_net.png")
        await c.route("**/data/course_model/**", lambda r: r.abort()); a, z, s = await panel(pg); check("存過之後斷網重開：同一個數字、沒閃過「沒有判斷」", want.search(z) and len(s) == 1, s); await c.close()
        c = await ctx(); pg = await c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); await c.route("**/data/course_model/**", lambda r: r.abort())
        a, z, s = await panel(pg); check("沒存過又沒網路：寫幾球、沒有判斷、球場還沒下載，不畫錯的圖", z == "一號木 14 球・上球道沒有判斷" and "球場還沒下載" in await pg.locator(".panel").inner_text() and await pg.locator(".panel svg").count() == 0, z); await pg.locator(".panel").first.screenshot(path=f"{OUT}/fw_{SCH}{W}_off.png")
        lab = await pg.evaluate("()=>{const e=document.querySelector('.rmsum'),r=e.getBoundingClientRect();return [r.right<=innerWidth+0.5,e.scrollWidth<=e.clientWidth+1]}"); check("那一行沒有超出畫面", all(lab), lab)
        await c.unroute("**/data/course_model/**"); await pg.locator('.rseg button:has-text("回顧")').first.click(); await pg.locator('.rseg button:has-text("開球")').first.click(); await pg.wait_for_timeout(1500); z = await pg.locator(".rmsum > div").first.text_content(); check("有網路之後再點「開球」就有", want.search(z), z); await c.close()
        c = await ctx(); pg = await c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        async def slow(r): await asyncio.sleep(4.5); await r.continue_()
        await c.route("**/data/course_model/**", slow); a, z, s = await panel(pg, 4000); check("網路很慢：先寫沒有判斷，讀到了補上，只變一次", "沒有判斷" in a and want.search(z) and len(s) == 2, s); await c.close()
        c = await ctx(); pg = await c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        async def nofw(r): t = open(R0 + "data/course_model/南寶.txt", encoding="utf-8").read(); await r.fulfill(body="\n".join(x for x in t.split("\n") if not x.startswith("fairway")), content_type="text/plain; charset=utf-8")
        await c.route("**/data/course_model/**", nofw); a, z, s = await panel(pg); check("球場檔沒有描過球道：沒有判斷，不是上球道 0 球", z.endswith("上球道沒有判斷"), z); await c.close()
        c = await ctx(); pg = await c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); await pg.goto(URL + "index.html")
        AD = open(R0 + "reports/author_data.json", encoding="utf-8").read(); await pg.evaluate("t=>{localStorage.setItem('mi-av-data',t);localStorage.setItem('mi-av','1')}", AD); x = next(r for r in json.loads(AD)["rounds"] if r["key"] == KEY); n = sum(1 for d in x["x"]["gps"]["drive"] if d["fw"])
        got = await pg.evaluate("()=>{try{return AV.on()}catch(e){return String(e)}}")
        if got is True: a, z, s = await panel(pg); check(f"作者的資料：照手錶記的，上球道 {n} 球", z.endswith(f"上球道 {n} 球"), z)
        else: print("（AV 沒打開：", got, "，這一項由 authorview.py 看）")
        check("沒有 JS 錯誤", not errs, errs[:3]); await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
