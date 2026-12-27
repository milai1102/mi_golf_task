"""儲存空間出問題時錄影不能默默不見（2026-12-22）：python3 tests/swing_recfail.py 影片.y4m [編號,…]（全部約 5 分鐘）。SWING_PORT 指定埠
 1 沒有 OPFS 的瀏覽器：留在記憶體、最長 memMaxSec 秒自己停，照樣存好    2 有 OPFS 卻寫不進去：自己重新載入一次，還是不行就不錄、寫出來怎麼辦
 3 錄到一半空間滿了：馬上停、寫「手機空間不夠，前面 N 秒已經存好」、那一段讀得到    4 寫檔的 handle 斷了一次：重開檔案接著寫，一塊都沒少
 5 IndexedDB 打不開：照樣錄、錄影檔都在、好了之後兩段都回來    6 IndexedDB 一直沒有回應：一樣，不會卡在「存檔中」    7 錄到一半 IndexedDB 斷線
 8 兩邊紀錄都沒有的錄影檔（孤兒）自己回到暫存區；按「返回」、打開別的影片不會弄丟還沒救回來的    9 空間快滿：寫只夠錄幾秒、先刪最舊的存過的、沒存過的不刪
 10 使用者刪掉的不會自己回來；存檔的暫時檔會清掉    11 按了錄影馬上又錄、檢查沒做完就重新載入：都接著做完"""
import asyncio, json, os, sys, tempfile, time
from playwright.async_api import async_playwright
Y = sys.argv[1]; ONLY = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else None; URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765"); OUT = os.environ.get("SHOT", ""); W = int(os.environ.get("VW", "393")); THEME = os.environ.get("THEME", "dark"); bad = []
def check(m, c, x=""):
    print(("ok   " if c else "FAIL ") + m + ("" if c else "  " + str(x)[:600]), flush=True)
    if not c: bad.append(m)
INIT = """(()=>{try{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__tj_norec','1');localStorage.setItem('__tj_noauto','1');
 const o=IDBFactory.prototype.open;IDBFactory.prototype.open=function(...a){const m=localStorage.__idb;if(!m)return o.apply(this,a);const r={};if(m==='fail')setTimeout(()=>{r.error=new DOMException('Connection to Indexed Database server lost','UnknownError');r.onerror&&r.onerror({target:r})},1);return r};
 const tx=IDBDatabase.prototype.transaction;IDBDatabase.prototype.transaction=function(...a){if(localStorage.__idb==='fail')throw new DOMException('Connection to Indexed Database server lost','InvalidStateError');return tx.apply(this,a)};
 const gd=navigator.storage.getDirectory.bind(navigator.storage);if(localStorage.__opfs==='none')Object.defineProperty(navigator.storage,'getDirectory',{value:undefined});if(localStorage.__opfs==='bad')navigator.storage.getDirectory=()=>Promise.reject(new DOMException('storage gone','InvalidStateError'));
 const es=navigator.storage.estimate.bind(navigator.storage);navigator.storage.estimate=async()=>{const e=await es();return localStorage.__free?{usage:e.usage,quota:e.usage+(+localStorage.__free)}:e};
 if(localStorage.__later){const D=Date.now;Date.now=()=>D()+(+localStorage.__later)}}catch(e){}})()"""
FILES = "async()=>{try{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('rec');const o=[];for await(const [n,h] of d.entries())o.push([n,(await h.getFile()).size]);return o.sort()}catch(e){return []}}"
LST = "async()=>{const L=await __swing.lib.list(),o=[];for(const m of L){const f=await __swing.lib.file(m.id),s=f?await __swing.saneOf(f):null;o.push({id:m.id,s:Math.round(m.secs*10)/10,n:m.n,chk:m.chk,mem:!!m.mem,saved:!!m.saved,thumb:!!m.thumb,opfs:m.opfs||null,read:!!f,sane:s&&s.ok})}return o}"
TX = "()=>[...document.querySelectorAll('.sw-camov .sw-txt,.sw-cnote')].filter(e=>!e.hidden&&e.offsetWidth).map(e=>e.innerText.replace(/\\n/g,'／')).join('｜')"
async def main():
    async with async_playwright() as p:
        async def fresh():
            ctx = await p.chromium.launch_persistent_context(tempfile.mkdtemp(prefix="swfail_"), args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y], viewport={"width": W, "height": 740}, device_scale_factor=2, color_scheme=THEME, permissions=["camera", "microphone"])
            await ctx.add_init_script(INIT); pg = await ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)[:300])); await pg.goto(URL); await pg.wait_for_timeout(1200); return ctx, pg
        async def shot(pg, n):
            if OUT: await pg.screenshot(path=f"{OUT}_{n}_{THEME}{W}.png")
        async def cam(pg): await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=40000); await pg.wait_for_timeout(1500)
        async def start(pg):
            await pg.locator(".sw-rec").click()
            for _ in range(60):
                await pg.wait_for_timeout(100)
                if await pg.locator(".sw-rec.on").count(): return True
            return False
        async def idle(pg, sec=40):
            for _ in range(sec * 2):
                await pg.wait_for_timeout(500)
                if not await pg.evaluate("()=>!!document.querySelector('.sw-lthumb em.busy')||document.querySelector('.sw-rec.on')||(__swing.cam&&__swing.cam.state!=='ready')"): return True
            return False
        async def rec(pg, s): await start(pg); await pg.wait_for_timeout(int(s * 1000)); await pg.locator(".sw-rec").click(); return await idle(pg)
        async def ls(pg, **k):
            for a, v in k.items(): await pg.evaluate("([a,v])=>v==null?localStorage.removeItem(a):localStorage.setItem(a,v)", [a, v])
        async def settle(pg, n, sec=40):
            L = []
            for _ in range(sec):
                L = await pg.evaluate(LST)
                if len(L) >= n and all(x["chk"] != 0 for x in L) and not await pg.evaluate("()=>__swing.hush.left()"): break
                await pg.wait_for_timeout(1000)
            return L
        async def written(pg):
            """等帳本寫了至少 2 MB（真的收到錄影、寫進檔案）才算錄到；機器忙的時候第一塊會晚好幾秒，沒有寫過任何東西就關掉本來就救不回來"""
            for _ in range(120):
                await pg.wait_for_timeout(250); a = await pg.evaluate("()=>JSON.parse(localStorage['mi-swing-recs']||'[]')")
                if a and a[-1].get("sz", 0) > 2e6 and await pg.locator(".sw-rec.on").count(): return a[-1]
            return None
        ok1 = lambda L, n: len(L) == n and all(x["read"] and not x["mem"] and x["sane"] is not False for x in L)
        dbg = lambda pg, rx: pg.evaluate("rx=>(__swing.dbg||[]).filter(l=>new RegExp(rx).test(l)).map(l=>l.slice(0,200))", rx)
        async def run(k, fn):
            if ONLY and k not in ONLY: return
            ctx, pg = await fresh()
            try: await fn(pg)
            except Exception as e: check(f"{k} 跑完", False, repr(e)[:400])
            check(f"{k} 沒有程式錯誤", not pg.errs, pg.errs); await ctx.close()
        async def t1(pg):
            await ls(pg, __opfs="none", __swing_cfg=json.dumps({"memMaxSec": 5})); await pg.reload(); await pg.wait_for_timeout(1000); await cam(pg); on = await start(pg); await pg.wait_for_timeout(1500); tx = await pg.evaluate(TX); await shot(pg, "mem"); await pg.wait_for_timeout(6000); await idle(pg); L = await settle(pg, 1)
            check("1 沒有 OPFS：畫面寫最長 5 秒、自己停、存好讀得到", on and "最長 5 秒" in tx and ok1(L, 1) and not L[0]["opfs"], (on, tx, L))
        async def t2(pg):
            await ls(pg, __opfs="bad"); await pg.reload(); await pg.wait_for_timeout(1000); t = time.time(); await pg.locator(".sw-pcam").click(); await pg.wait_for_timeout(9000); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=40000); await pg.wait_for_timeout(3000); tx = await pg.evaluate(TX); await shot(pg, "blocked"); on = await start(pg); await pg.wait_for_timeout(500); tx2 = await pg.evaluate(TX); lg = await dbg(pg, "錄影儲存檢查失敗")
            check("2 寫不進去：自己重新載入一次、回來打開相機，還是不行就不錄、寫把 App 滑掉", "滑掉" in tx and not on and "滑掉" in tx2 and any('"reload":1' in l for l in lg), (tx, on, tx2, lg)); await ls(pg, __opfs=None); await pg.evaluate("()=>{}"); await pg.reload(); await pg.wait_for_timeout(1000); await cam(pg); await rec(pg, 5); L = await settle(pg, 1); check("2 好了之後照常錄", ok1(L, 1), L)
        async def t3(pg):
            await cam(pg); await start(pg); await pg.wait_for_timeout(8000); n0 = (await pg.evaluate("()=>__swing.recs&&0")); await pg.evaluate("()=>__swing.recf.call({op:'fail',after:1,only:'rec_',err:'QuotaExceededError',msg:'quota'})")
            for _ in range(100):
                await pg.wait_for_timeout(200)
                if not await pg.locator(".sw-rec.on").count(): break
            await pg.wait_for_timeout(1200); tx = await pg.evaluate(TX); await shot(pg, "full"); await pg.evaluate("()=>__swing.recf.call({op:'fail',off:1})"); await idle(pg); L = await settle(pg, 1)
            check("3 空間滿了：馬上停、寫出來、前面的存好讀得到", "手機空間不夠，前面" in tx and "已經存好" in tx and ok1(L, 1) and L[0]["s"] >= 3, (tx, L)); await rec(pg, 5); L = await settle(pg, 2); check("3 空間好了之後接著錄", ok1(L, 2), L)
        async def t4(pg):
            await cam(pg); await start(pg); await pg.wait_for_timeout(4000); await pg.evaluate("()=>__swing.recf.call({op:'fail',after:0,once:1,only:'rec_',err:'InvalidStateError',msg:'handle lost'})"); await pg.wait_for_timeout(5000); await pg.locator(".sw-rec").click(); await idle(pg); L = await settle(pg, 1); lg = await dbg(pg, "錄影寫進檔案")
            check("4 handle 斷了一次：重開檔案接著寫，一塊都沒少", ok1(L, 1) and any("重開檔案再寫" in l for l in lg) and any('"left":0,"ok":true' in l for l in lg), (L, lg))
        async def idb(pg, k, mode, when):
            await cam(pg); await rec(pg, 5); await pg.evaluate("()=>MILOG.flush()")
            if when == "load": await ls(pg, __idb=mode, __later="600000"); await pg.reload(); await pg.wait_for_timeout(3000); f0 = await pg.evaluate(FILES); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(11000 if mode == "hang" else 1500); lt = await pg.evaluate("()=>document.querySelector('.sw-lib').innerText"); await shot(pg, "libbad"); await pg.locator(".sw-lback").click(); await cam(pg); on = await start(pg); await pg.wait_for_timeout(5000)
            else: f0 = await pg.evaluate(FILES); on = await start(pg); lt = "讀不到"; await pg.wait_for_timeout(3000); await ls(pg, __idb=mode); await pg.wait_for_timeout(3000)
            tx = await pg.evaluate(TX); await pg.locator(".sw-rec").click(); id1 = await idle(pg, 60); tx2 = await pg.evaluate(TX); await shot(pg, "idbcam"); f1 = await pg.evaluate(FILES); rep = await pg.evaluate("()=>__swing.dbgText()")
            check(f"{k} IndexedDB {mode}（{when}）：錄影檔一個都沒少、照樣錄、不卡住、暫存區寫讀不到", len(f0) == 1 and on and id1 and len(f1) == 2 and "讀不到" in lt, (f0, on, id1, f1, lt[:80], tx, tx2)); check(f"{k} 除錯紀錄有內容、寫完整的那一份讀不到" if when == "load" else f"{k} 除錯紀錄有內容", "錄影寫進檔案" in rep and (when != "load" or "讀不到" in rep), rep[:500])
            await ls(pg, __idb=None, __later=None); await pg.reload(); await pg.wait_for_timeout(2500); kt = await pg.evaluate("()=>{const k=document.querySelector('.sw-keep');return k?k.innerText:''}"); await shot(pg, "keep"); L = await settle(pg, 2); check(f"{k} 好了之後兩段都在暫存區", ok1(L, 2) and "放進暫存區" in kt, (kt, L))
        async def t8(pg):
            await cam(pg); await rec(pg, 5)
            for q in range(2): st = await start(pg); w = await written(pg); check(f"8 第 {q + 1} 段錄到一半、已經寫進檔案", st and w, (st, w, await pg.evaluate(TX), await dbg(pg, "錄影|相機"))); await pg.reload(); await pg.wait_for_timeout(150); await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=40000); await pg.wait_for_timeout(700)
            await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(2500); await shot(pg, "keep2"); L = await settle(pg, 3); check("8 連續兩次錄到一半被關掉、馬上又開相機、按返回：三段都在", ok1(L, 3), L); lg = await dbg(pg, "上次錄影沒做完"); check("8 紀錄寫了錄到幾秒", any("錄到" in l for l in lg), lg)
            await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=40000); await pg.wait_for_timeout(800); await start(pg); w = await written(pg); check("8 第三段錄到一半、已經寫進檔案", w, w); await pg.goto("about:blank"); await pg.goto(URL.replace("swing.html", "about.html")); await pg.evaluate("async()=>{localStorage.removeItem('mi-swing-recs');await new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-rec');q.onsuccess=q.onerror=q.onblocked=()=>r()})}"); await pg.goto(URL); await pg.wait_for_timeout(2000); L = await settle(pg, 4); check("8 兩邊紀錄都不見、只剩檔案：照樣回到暫存區", ok1(L, 4), (L, await pg.evaluate(FILES)))
        async def t9(pg):
            await cam(pg); await rec(pg, 5); await rec(pg, 5); await rec(pg, 5); L = await settle(pg, 3); ids = sorted(x["id"] for x in L); await pg.evaluate("ids=>Promise.all(ids.slice(0,2).map(i=>__swing.lib.patch(i,{saved:Date.now(),sv:{at:1,k:'raw',n:0}})))", ids); await pg.locator(".sw-camov .sw-cxl").click(); await pg.wait_for_timeout(500)
            await ls(pg, __free=str(200 * 1048576)); await cam(pg); await pg.wait_for_timeout(1500); tx = await pg.evaluate(TX); await shot(pg, "low"); L = await pg.evaluate(LST); check("9 空間快滿：存過的先刪、沒存過的留著、寫只夠錄幾秒＋去暫存區", [x["id"] for x in L] == [ids[2]] and "空間只夠錄" in tx and "去暫存區" in tx, (tx, L, ids)); await start(pg); await pg.wait_for_timeout(1000); t2 = await pg.evaluate(TX); check("9 錄影上面寫短的上限", "最長" in t2 and "2 分鐘" not in t2, t2); await pg.locator(".sw-rec").click(); await idle(pg)
            await pg.locator(".sw-cnote button").count() and await pg.locator(".sw-cnote button").click()
        async def t10(pg):
            await cam(pg); await rec(pg, 5); await rec(pg, 5); L = await settle(pg, 2); await pg.evaluate("id=>__swing.lib.del(id)", L[0]["id"]); r = await pg.evaluate("async id=>{const f=await __swing.lib.file(id);const o=await __swing.toDisk(new File([f],'swing_test_原始.mp4',{type:'video/mp4'}));__swing.recf.free(o.disk);return !!o.file}", L[1]["id"]); f1 = await pg.evaluate(FILES); await pg.reload(); await pg.wait_for_timeout(1500); await ls(pg, __later="600000"); await pg.reload(); await pg.wait_for_timeout(4000); L2 = await settle(pg, 1); f2 = await pg.evaluate(FILES); check("10 刪掉的不會回來、存檔的暫時檔 5 分鐘後清掉", r and len(f1) == 2 and ok1(L2, 1) and L2[0]["id"] == L[1]["id"] and len(f2) == 1, (f1, f2, L2))
        async def t11(pg):
            await cam(pg); await start(pg); await pg.wait_for_timeout(8000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(700); on = await start(pg); await pg.wait_for_timeout(5000); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(500); await pg.reload(); await pg.wait_for_timeout(1500); L = await settle(pg, 2, 60); check("11 停了馬上又錄、檢查沒做完就重新載入：兩段都檢查完、有縮圖", on and ok1(L, 2) and all(x["chk"] == 1 and x["thumb"] for x in L), (on, L))
        await run(1, t1); await run(2, t2); await run(3, t3); await run(4, t4); await run(5, lambda pg: idb(pg, 5, "fail", "load")); await run(6, lambda pg: idb(pg, 6, "hang", "load")); await run(7, lambda pg: idb(pg, 7, "fail", "mid")); await run(8, t8); await run(9, t9); await run(10, t10); await run(11, t11)
    print("全部通過" if not bad else "沒過：%d 項" % len(bad)); sys.exit(1 if bad else 0)
asyncio.run(main())
