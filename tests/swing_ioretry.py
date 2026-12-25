"""錄完檢查「有沒有打到球」時讀檔失敗（iPhone 2026-12-25：The I/O read operation failed，試揮全部留著）：不當成檢查好了，隔幾秒重新拿檔再檢查。
    python3 tests/swing_ioretry.py 影片.mp4 幾桿      # 影片要有一次完整的試揮（只靠姿勢會多一桿）、有聲音；先在專案根目錄開 http.server（SWING_PORT）。約 1 分鐘，用 Chrome
做法：從相簿加進暫存區，等「站姿有沒有人」做完就讓讀檔（File.arrayBuffer）失敗 2 秒。"""
import asyncio, os, sys
from playwright.async_api import async_playwright
F, WANT = sys.argv[1], int(sys.argv[2]); bad = 0
def check(n, c, x=""):
    global bad; bad += not c; print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"), flush=True)
PATCH = """()=>{const o=Blob.prototype.arrayBuffer;window.__fail=0;Blob.prototype.arrayBuffer=function(){if(window.__fail>performance.now()&&this.size>20000)return Promise.reject(new DOMException('The I/O read operation failed.','NotReadableError'));return o.call(this)};
 let done=0;window.__iv=setInterval(()=>{if(!done&&(window.__swing.dbg||[]).some(l=>/站姿有沒有人.*lib/.test(l))){done=1;window.__fail=performance.now()+2000}},2)}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); pg = await (await b.new_context(viewport={"width": 393, "height": 760})).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto("http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")); await pg.evaluate("()=>localStorage.setItem('__swing_delegate','CPU')"); await pg.reload(); await pg.wait_for_timeout(800)
        async def add(patch):
            if patch: await pg.evaluate(PATCH)
            await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(600); await pg.locator(".sw-ladd").click(); await pg.set_input_files(".sw-impin", F)
            for i in range(900):
                a = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,chk:m.chk,hits:m.hits}))")
                if a and a[0]["chk"] == 1: break
                await pg.wait_for_timeout(200)
            return a, await pg.evaluate("()=>(window.__swing.dbg||[]).filter(l=>/讀不到檔|解碼取格失敗|空揮|擊球聲|檢查好/.test(l)).map(l=>l.slice(0,300))")
        a, log = await add(True)
        check("讀檔失敗過", any("解碼取格失敗" in l for l in log), log); check("沒有當成檢查好了，等一下再試", any("讀不到檔，等一下再試" in l for l in log), log)
        check(f"再檢查之後 {WANT} 桿", a and a[0]["n"] == WANT, (a, log)); check("有聽擊球聲", any("擊球聲" in l for l in log), log); check("沒有網頁錯誤", not errs, errs); await b.close()
    print("全部通過" if not bad else f"{bad} 項沒過"); sys.exit(1 if bad else 0)
asyncio.run(main())
