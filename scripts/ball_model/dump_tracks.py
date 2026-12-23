"""用錄影頁現在的找球算法，把一段影片裡每一桿量到的球的位置倒出來，當第一批標記的初稿。
用法：python3 scripts/ball_model/dump_tracks.py 影片 輸出.json   （本機網頁伺服器由程式自己開、跑完自己關）
輸出：{video, w, h, swings:[{hit, box, src, o, pts:[{t,x,y,e}]}]}，x、y 是 0–1；e=1 是算出來的、不是量到的。"""
import asyncio, json, sys
from playwright.async_api import async_playwright
from local_server import serve, browser_channel
async def main():
    f, out = sys.argv[1], sys.argv[2]
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=browser_channel(), args=["--autoplay-policy=no-user-gesture-required"])
        pg = await (await b.new_context(viewport={"width": 393, "height": 760})).new_page()
        await pg.goto("http://localhost:%s/reports/swing.html" % __import__("os").environ.get("SWING_PORT", "8765")); await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__swing_autobg','1')}"); await pg.reload(); await pg.wait_for_timeout(300)
        await pg.set_input_files(".sw-wrap input[type=file]", f); await pg.locator(".sw-cf .sw-save").wait_for(timeout=30000); await pg.locator(".sw-cf .sw-save").click()
        for i in range(1500):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("()=>window.__swing.items.length>0 && !document.querySelector('.sw-ov') && !window.__swing.bgBusy()"): break
            if await pg.evaluate("()=>!!document.querySelector('.sw-empty') && !document.querySelector('.sw-ov')") and i > 20: break
        d = await pg.evaluate("()=>({w:window.__swing.video?window.__swing.video.videoWidth:0,h:window.__swing.video?window.__swing.video.videoHeight:0,swings:window.__swing.items.filter(x=>!x.whole).map(x=>({hit:x.s.keys&&x.s.keys.hit,chip:!!x.s.chip,box:x.s.tbox||x.s.box,src:x.s.ball&&x.s.ball.src,fl:x.s.ball&&x.s.ball.q&&x.s.ball.q.fl,down:x.s.ball&&x.s.ball.down,o:x.s.ball&&x.s.ball.o,pts:x.s.ball?x.s.ball.pts.map(q=>({t:q.t,x:q.x,y:q.y,e:q.e?1:0})):[]}))})")
        d["video"] = f.split("/")[-1]; json.dump(d, open(out, "w")); print(out, len(d["swings"]), [sum(1 for q in s["pts"] if not q["e"]) for s in d["swings"]])
with serve():
    asyncio.run(main())
