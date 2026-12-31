"""軌跡還在算的時候換到別桿：算好了要自己出現，不用再點一次（使用者 2026-12-31 看到算好了卻沒有線、沒有碼數）。SWING_PORT=埠 python3 tests/swing_tjswitch.py [兩桿以上的影片] [換到第幾桿，要追得到球的]（約 1 分鐘，用 Chrome；預設 tests/fixtures/swing_two.mp4 的第 4 桿，那一桿有線、沒有數字）
先在專案根目錄開 http.server。第 1 桿還在算，馬上點那一桿，等它的線自己出來；標記鍵在左下角、碼數在最上面"""
import asyncio, os, sys
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); V = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "fixtures/swing_two.mp4"); K = int(sys.argv[2]) - 1 if len(sys.argv) > 2 else 3; P = os.environ.get("SWING_PORT", "8765"); bad = []
def ck(n, c, x=""): print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True); bad.append(n) if not c else None
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); c = await b.new_context(viewport={"width": 393, "height": 852}, has_touch=True); g = await c.new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)[:300]))
        await g.goto(f"http://127.0.0.1:{P}/reports/swing.html"); await g.evaluate("()=>localStorage.setItem('__swing_delegate','CPU')"); await g.reload(); await g.wait_for_timeout(600); await g.locator(".sw-plib").click(); await g.set_input_files(".sw-impin", V)
        for _ in range(500):
            await g.wait_for_timeout(300)
            if (await g.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.chk)"))[:1] == [1]: break
        await g.locator(".sw-lcard").first.click(); await g.locator(".sw-list button").nth(1).wait_for(timeout=60000)
        for _ in range(100):
            if await g.evaluate("()=>!!window.__swing.tjBusy"): break
            await g.wait_for_timeout(50)
        ck("第 1 桿正在算", await g.evaluate("()=>!!window.__swing.tjBusy")); await g.locator(".sw-list button").nth(K).click(); L = f"()=>window.__swing.items.filter(x=>!x.whole)[{K}].s"
        for _ in range(400):
            await g.wait_for_timeout(300)
            if await g.evaluate(f"()=>{{const s=({L})();return !!(s.tj&&!window.__swing.tjBusy)}}"): break
        await g.wait_for_timeout(800); r = await g.evaluate(f"()=>{{const s=({L})();return [!!s.tjBall,!!s.ball,s.tjMsg]}}"); ck("那一桿算好：線自己出現，沒有再點", r[0] and r[1], r)
        await g.evaluate(f"()=>{{const s=({L})(),v=document.querySelector('.sw-stage video');v.pause();v.currentTime=Math.min(s.t1-.05,s.keys.hit+1)}}"); await g.wait_for_timeout(900)
        q = await g.evaluate("()=>{const r=x=>document.querySelector(x).getBoundingClientRect(),s=r('.sw-stage'),n=r('.sw-snote'),t=r('.sw-tgl'),i=r('.sw-ibar');return {vis:getComputedStyle(document.querySelector('.sw-ibar')).visibility,mid:Math.abs((i.left+i.right)/2-(s.left+s.right)/2)<=2&&i.top-s.top<=12,left:n.left-s.left<=12&&Math.abs(n.bottom-t.bottom)<=1,ov:n.right>t.left}}"); num = r[2].startswith("約"); ck("標記在左下角、不疊到「軌跡」" + ("；碼數在最上面正中間" if num else "；沒有數字就不寫碼數"), q["left"] and not q["ov"] and (q["vis"] == "visible" and q["mid"] if num else q["vis"] == "hidden"), q)
        print("　每一桿：", await g.evaluate("()=>JSON.stringify(window.__swing.items.filter(x=>!x.whole).map(x=>[x.n,x.s.tjMsg]))"))
        ck("沒有程式錯誤", not er, er); await b.close()
asyncio.run(main()); print("全部通過" if not bad else "BAD %d：%s" % (len(bad), bad)); sys.exit(bool(bad))
