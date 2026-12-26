"""同一個網站的另一頁（換頁籤後被凍起來的那一頁）佔住資料庫、錄影檔時，錄影和紀錄照樣要能用（2026-12-22：錄影一直沒錄到、紀錄複製出來 0 行，要把 App 滑掉才好）：
python3 tests/swing_hold.py 影片.y4m [log|lib|rec|opfs|all]。SWING_PORT 指定埠。--report：只印結果不檢查（量改版前的版本）
做法：開第二頁，在上面開一個不結束的寫入交易（mi-swing-log、mi-swing-lib、mi-swing-rec），或佔住錄影檔資料夾裡的檔（OPFS），然後在第一頁：重新載入 → 開相機 → 錄 6 秒 → 停止 → 看畫面、暫存區；
再把第二頁關掉（＝App 滑掉重開）→ 重新載入 → 暫存區要有這一段、讀得到。設定頁：複製除錯紀錄不能是 0 行、要寫主要的那一份讀不到"""
import asyncio, json, os, sys, tempfile, time
from playwright.async_api import async_playwright
A = [x for x in sys.argv[1:] if not x.startswith("--")]; Y = A[0]; W = A[1] if len(A) > 1 else "all"; REP = "--report" in sys.argv; B = "http://localhost:%s/reports/" % os.environ.get("SWING_PORT", "8765"); bad = []
def check(m, c, x=""):
    print(("ok   " if c else "FAIL ") + m + ("" if c else "  " + str(x)[:500]))
    if not c and not REP: bad.append(m)
HOLD = "([n,s])=>new Promise((res,rej)=>{const q=indexedDB.open(n,1);q.onsuccess=()=>{const t=q.result.transaction(s,'readwrite'),o=t.objectStore(s);window.__h=t;let k=0;const f=()=>{o.get(1).onsuccess=()=>{if(k++===2)res(1);f()}};f()};q.onerror=()=>rej(q.error)})"
OPF = """()=>new Promise((res,rej)=>{const w=window.__w=new Worker(URL.createObjectURL(new Blob(["(async()=>{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('rec',{create:true});self.hs=[];for await(const [n,h] of d.entries()){try{self.hs.push(await h.createSyncAccessHandle())}catch(e){}}const f=await d.getFileHandle('hold.bin',{create:true});self.hs.push(await f.createSyncAccessHandle());postMessage(self.hs.length)})()"])));w.onmessage=e=>res(e.data);w.onerror=e=>rej(e.message)})"""
async def one(p, kind):
    ctx = await p.chromium.launch_persistent_context(tempfile.mkdtemp(prefix="swhold_"), args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y], viewport={"width": 393, "height": 740}, permissions=["camera", "microphone", "clipboard-read", "clipboard-write"])
    await ctx.add_init_script("try{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__tj_norec','1');localStorage.setItem('__tj_noauto','1')}catch(e){}"); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    async def rec():
        await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=40000); await pg.wait_for_timeout(1500); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(1500); on = await pg.locator(".sw-rec.on").count(); await pg.wait_for_timeout(5000)
        if on: await pg.locator(".sw-rec").click()
        busy = 1; t = time.time()
        while time.time() - t < 40 and busy: await pg.wait_for_timeout(500); busy = await pg.locator(".sw-lthumb em.busy").count()
        return on, busy, await pg.evaluate("()=>[...document.querySelectorAll('.sw-camov .sw-txt,.sw-cnote')].filter(e=>!e.hidden).map(e=>e.textContent).join('｜')")
    LST = "async()=>Promise.race([__swing.lib.list().then(async L=>{const o=[];for(const m of L){const f=await __swing.lib.file(m.id);o.push({s:Math.round(m.secs),mem:!!m.mem,read:!!f})}return o}),new Promise(r=>setTimeout(()=>r('25 秒讀不到'),25000))])"
    await pg.goto(B + "swing.html"); await pg.wait_for_timeout(1500); await rec(); p2 = await ctx.new_page(); await p2.goto(B + "app/icon-192.png")
    if kind == "opfs": print(kind, "佔住", await p2.evaluate(OPF), "個檔")
    else: await p2.evaluate(HOLD, [{"log": "mi-swing-log", "lib": "mi-swing-lib", "rec": "mi-swing-rec"}[kind], {"log": "l", "lib": "meta", "rec": "meta"}[kind]])
    await pg.bring_to_front(); await pg.reload(); await pg.wait_for_timeout(2500); on, busy, tx = await rec(); L = await pg.evaluate(LST); print(f"{kind}：錄影開始 {on}、還在「存檔中」{busy}、畫面寫「{tx}」、暫存區 {L}")
    check(kind + "：另一頁佔住時照樣錄得到、不會卡在「存檔中」", on and not busy, (on, busy, tx)); await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(500)
    if kind == "log":
        await pg.goto(B + "about.html"); await pg.wait_for_timeout(4500); await pg.locator(".ab-dbg .sx-row b").click(); await pg.locator("button.ab-cp").click(); await pg.wait_for_timeout(500); btn = await pg.locator("button.ab-cp").text_content(); c = await pg.evaluate("()=>navigator.clipboard.readText()"); print("   設定頁：", btn, "｜", [l for l in c.split("\n") if l.startswith("紀錄")]); check("log：設定頁不是 0 行、寫主要的那一份讀不到", "・0 行" not in btn and "錄影寫進檔案" in c and "完整的那一份讀不到" in c, (btn, c[:300]))
    await p2.close(); await pg.goto(B + "swing.html"); await pg.wait_for_timeout(6000); L = []
    for i in range(20):
        L = await pg.evaluate(LST)
        if isinstance(L, list) and len(L) >= 2: break
        await pg.wait_for_timeout(1000)
    check(kind + "：另一頁關掉之後，兩段都在暫存區、讀得到", isinstance(L, list) and len(L) == 2 and all(x["read"] and not x["mem"] for x in L), L); check(kind + "：沒有程式錯誤", not errs, errs); await ctx.close()
async def main():
    async with async_playwright() as p:
        for k in (["log", "lib", "rec", "opfs"] if W == "all" else W.split(",")): await one(p, k)
    print("全部通過" if not bad else "沒過：%d 項" % len(bad)); sys.exit(1 if bad else 0)
asyncio.run(main())
