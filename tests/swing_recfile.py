"""錄影直接寫進檔案（2026-12-18，src/web/swing/recstore.js）：錄影中每一塊寫進 OPFS 的檔、不留在記憶體；這個檔就是錄影保險，也是影片庫的原始錄影。
用法：python3 tests/swing_recfile.py [影片.y4m]（約 2 分鐘；沒給影片就用 Chromium 內建的假畫面）。SWING_PORT 指定網站的埠（預設 8765）。
檢查：
  1. 這台（Chromium）用 OPFS：除錯紀錄「錄影寫進檔案」mode opfs；影片庫那一筆記 opfs 檔名、IndexedDB 沒有另外存一份原始錄影（只有剪接頭）；
     OPFS 的檔大小＝meta.raw；讀回來 mp4Sane 對；錄影保險清掉了。
  2. 連錄兩段：兩個檔各自存在；刪第一段，它的檔跟著刪、第二段照樣讀得到。
  3. 錄影中重新載入（網頁被關掉）：主畫面自己把那一段放進影片庫，用的是同一個 OPFS 檔、讀回來對。
  4. 退路：swing_cfg.recFile=false 時照舊（記憶體＋IndexedDB 保險），影片庫另外存一份原始錄影，讀回來對。"""
import asyncio, sys, os, json
from playwright.async_api import async_playwright
Y4M = sys.argv[1] if len(sys.argv) > 1 else ""
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
bad = 0
def check(name, ok, info=""):
    global bad
    print(("OK " if ok else "NG ") + name, "" if ok else info); bad += 0 if ok else 1

CLEAN = """async()=>{await Promise.all(['mi-swing-lib','mi-swing-rec'].map(n=>new Promise(r=>{const q=indexedDB.deleteDatabase(n);q.onsuccess=q.onerror=q.onblocked=()=>r()})));
  try{const d=await navigator.storage.getDirectory();await d.removeEntry('rec',{recursive:true})}catch(e){}}"""
INFO = """async id=>{const ST=window.__swing,M=await ST.lib.meta(id);const db=await new Promise(r=>{const q=indexedDB.open('mi-swing-lib',1);q.onsuccess=()=>r(q.result)});
  const keys=await new Promise(r=>{const g=db.transaction(['blob']).objectStore('blob').getAllKeys();g.onsuccess=()=>r(g.result.map(String))});db.close();
  let fsz=null;if(M&&M.opfs){const f=await ST.recf.file(M.opfs);fsz=f?f.size:null}
  const f=await ST.lib.file(id),s=f?await ST.saneOf(f):null;
  return {opfs:M&&M.opfs||null,raw:M&&M.raw||0,size:M&&M.size,fsz,blob:keys.includes(String(id)),head:keys.includes('h'+id),read:!!f,rd:f&&f.size,sane:s&&s.ok,why:s&&s.why,pend:!!(await ST.rec.pending())}}"""
FILES = """async()=>{try{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('rec');const o=[];for await(const [n] of d.entries())o.push(n);return o.sort()}catch(e){return []}}"""

async def rec(pg, secs):
    await pg.locator(".sw-rec:not([disabled]):not(.on)").wait_for(timeout=30000); await pg.wait_for_timeout(800)
    n0 = await pg.evaluate("()=>window.__swing.lastClip?window.__swing.lastClip.id:0")
    await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(int(secs * 1000)); await pg.locator(".sw-rec").click()
    for i in range(400):
        await pg.wait_for_timeout(250)
        if await pg.evaluate("n0=>!!window.__swing.lastClip&&window.__swing.lastClip.id!==n0&&!document.querySelector('.sw-lthumb em.busy')", n0): break
    return await pg.evaluate("()=>window.__swing.lastClip.id")

async def main():
    args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] + (["--use-file-for-fake-video-capture=" + Y4M] if Y4M else [])
    async with async_playwright() as p:
        b = await p.chromium.launch(args=args); ctx = await b.new_context(viewport={"width": 393, "height": 740}, permissions=["camera", "microphone"])
        await ctx.add_init_script("try{localStorage.setItem('mi-swing-debug','1');localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__tj_norec','1');localStorage.setItem('__tj_noauto','1')}catch(e){}")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.evaluate("()=>localStorage.removeItem('__swing_cfg')"); await pg.evaluate(CLEAN); await pg.reload(); await pg.wait_for_timeout(1500)
        # 1、2：OPFS、連錄兩段
        await pg.locator(".sw-pcam").click()
        a = await rec(pg, 6); x = await pg.evaluate(INFO, a)
        log = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/錄影寫進檔案/.test(l)).map(l=>l.slice(0,200))")
        check("這台用 OPFS（除錯紀錄 mode opfs）", any('"mode":"opfs"' in l for l in log), log)
        check("影片庫記 OPFS 檔名、IndexedDB 不另外存原始錄影（只有剪接頭）", x["opfs"] and not x["blob"] and x["head"], x)
        check("OPFS 的檔大小＝存的時候的原始錄影大小", x["fsz"] and x["fsz"] == x["raw"], x)
        check("讀回來大小對、內容對（mp4Sane；Chromium 錄的不是 H.264 時不檢查內容）", x["read"] and x["sane"] is not False and x["rd"] == x["size"], x)
        check("錄影保險清掉了", not x["pend"], x)
        bb = await rec(pg, 5); y = await pg.evaluate(INFO, bb); fl = await pg.evaluate(FILES)
        check("第二段另一個檔，兩個都在", y["opfs"] and y["opfs"] != x["opfs"] and x["opfs"] in fl and y["opfs"] in fl and y["sane"] is not False, (fl, y))
        await pg.evaluate("id=>window.__swing.lib.del(id)", a); fl2 = await pg.evaluate(FILES); y2 = await pg.evaluate(INFO, bb)
        check("刪第一段：它的檔跟著刪，第二段照樣讀得到", x["opfs"] not in fl2 and y["opfs"] in fl2 and y2["sane"] is not False, (fl2, y2))
        # 3：錄影中重新載入
        await pg.locator(".sw-rec:not([disabled]):not(.on)").wait_for(timeout=30000); await pg.wait_for_timeout(800)
        await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(9000)
        cur = await pg.evaluate("async()=>(await window.__swing.rec.all()).filter(v=>v.opfs).map(v=>({opfs:v.opfs,size:v.size,n:v.n}))")
        await pg.reload(); kt = ""
        for i in range(240):
            await pg.wait_for_timeout(500); kt = await pg.evaluate("()=>{const k=document.querySelector('.sw-keep');return k?k.textContent:''}")
            if "已放進影片庫" in kt or "讀不出來" in kt: break
        ids = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.id)"); new = [i for i in ids if i != bb]
        z = await pg.evaluate(INFO, new[0]) if new else {}
        check("錄影中重新載入：自己放進影片庫，用同一個 OPFS 檔、讀回來對", "已放進影片庫" in kt and cur and z.get("opfs") == cur[-1]["opfs"] and z.get("sane") is not False and not z.get("pend"), (kt, cur, z))
        # 4：退路
        await pg.evaluate("()=>localStorage.setItem('__swing_cfg',JSON.stringify({recFile:false}))"); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.locator(".sw-pcam").click(); c = await rec(pg, 5); w = await pg.evaluate(INFO, c)
        log = await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/錄影寫進檔案/.test(l)).map(l=>l.slice(0,200))")
        check("swing_cfg.recFile=false：照舊存一份在 IndexedDB、讀回來對", any('"mode":"mem"' in l for l in log) and not w["opfs"] and w["blob"] and w["sane"] is not False and not w["pend"], (log, w))
        await pg.evaluate("()=>localStorage.removeItem('__swing_cfg')")
        if errs: print("pageerror", errs); bad_errs = 1
        else: bad_errs = 0
        await b.close()
    global bad; bad += bad_errs
    print("結果", "全部通過" if not bad else "%d 項不對" % bad); sys.exit(1 if bad else 0)
asyncio.run(main())
