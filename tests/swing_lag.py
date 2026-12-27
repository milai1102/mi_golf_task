"""錄影中算的姿勢和檔案對時（live.js 的 LIVE.align，2026-12-27）：手機上那一段姿勢比檔案晚 0.04 秒左右，擊球時間跟著晚，軌跡會走到不同的結果。
把一段影片加進暫存區（從檔案掃的姿勢＝正確答案）→ 把姿勢的時間往後挪、像錄影中那樣隨機早晚一點、當成「邊錄邊算」的 → 再檢查一次 → 擊球時間要回到檔案的（差一個取樣格以內）、第二次檢查不再挪。
    SWING_PORT=8765 python3 tests/swing_lag.py 有揮桿的影片.mp4 [挪幾秒，預設 0.045]     # 先在專案根目錄開 http.server"""
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../scripts/ball_model"))
from local_server import browser_channel
from playwright.async_api import async_playwright
F = sys.argv[1]; LAG = float(sys.argv[2]) if len(sys.argv) > 2 else 0.045; bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print(("  OK  " if c else "  XX  ") + n + ("  " + str(x) if x != "" else ""), flush=True)
WAIT = "async()=>{const S=window.__swing;const l=await S.lib.list();const m=l[0]&&await S.lib.meta(l[0].id);return m&&m.n!=null&&m.chk!==0?{id:m.id,n:m.n,hits:((m.det||{}).D||{swings:[]}).swings.map(s=>s.keys.hit),lag:m.live&&m.live.lag}:null}"
PUT = """async([id,lag])=>{const S=window.__swing,m=await S.lib.meta(id);let r=7;const rnd=()=>{r=(r*16807)%2147483647;return r/2147483647};
 const L=Object.assign({},m.live,{decoded:false,lag:undefined,gaps:[],live:true,samples:m.live.samples.map(z=>z?Object.assign({},z,{t:+(z.t+lag+(rnd()-0.5)*0.02).toFixed(4)}):z)}); delete L.lag;
 await S.lib.patch(id,{live:L,det:null,chk:0,n:null}); await S.lib.finish(id); }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=browser_channel()); pg = await (await b.new_context(viewport={"width": 393, "height": 852})).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto("http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")); await pg.evaluate("()=>localStorage.setItem('__swing_delegate','CPU')"); await pg.reload(); await pg.wait_for_timeout(800)
        await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(600); await pg.locator(".sw-ladd").click(); await pg.set_input_files(".sw-impin", F); a = None
        for i in range(400):
            await pg.wait_for_timeout(500); a = await pg.evaluate(WAIT)
            if a: break
        ok("從檔案掃的：找得到揮桿", bool(a) and a["n"] > 0, a)
        await pg.evaluate("()=>{window.__swing.libCur=null}"); await pg.evaluate(PUT, [a["id"], LAG]); c = await pg.evaluate(WAIT); lg = await pg.evaluate("async()=>(await MILOG.report()).split('\\n').filter(l=>/對時/.test(l))")
        ok("量到差多少（挪 %.3f 秒）" % LAG, c and c["lag"] is not None and abs(c["lag"] - LAG) < 0.02, (c and c["lag"], [l[:400] for l in lg])); ok("桿數一樣", c["n"] == a["n"], (a["n"], c["n"]))
        ok("擊球時間回到檔案的（差 0.07 秒以內、平均不偏）", len(c["hits"]) == len(a["hits"]) and all(abs(x - y) < 0.07 for x, y in zip(a["hits"], c["hits"])) and abs(sum(y - x for x, y in zip(a["hits"], c["hits"])) / max(1, len(a["hits"]))) < 0.035, [round(y - x, 3) for x, y in zip(a["hits"], c["hits"])])
        await pg.evaluate("async id=>{const S=window.__swing;await S.lib.patch(id,{chk:0,det:null});await S.lib.finish(id)}", a["id"]); d = await pg.evaluate(WAIT); ok("再檢查一次：不再挪", d["lag"] == c["lag"] and d["hits"] == c["hits"], d); ok("沒有程式錯誤", not errs, errs or ""); await b.close()
asyncio.run(main()); print("全部通過" if not bad else "%d 項沒過" % bad); sys.exit(1 if bad else 0)
