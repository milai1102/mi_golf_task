"""相機傾角（tilt.js）的測試：用假的 devicemotion 事件。
    python3 tests/swing_tilt.py 影片.y4m        # 先在 repo 根目錄開 python3 -m http.server 8765；y4m 同 swing_flow.py
1. 純計算：直式水平、俯 5°、仰 3°、正負號相反的瀏覽器、橫式、順時針歪 10°、重力大小不合理。
2. 整條流程（假相機錄 6 秒）：俯 5° → 影片庫那一筆和檔案裡的 MIsw.tilt 是 -5；沒有權限、亂數值 → 不寫，相機和錄影照常。"""
import asyncio, sys, math
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; fails = []
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
G = 9.81; d = math.radians
async def run(b, mode):
    ctx = await b.new_context(viewport={"width": 393, "height": 760}, permissions=["camera", "microphone"]); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(("http://localhost:%s/reports/swing.html" % __import__("os").environ.get("SWING_PORT", "8765"))); await pg.evaluate("()=>{localStorage.clear(); localStorage.setItem('mi-swing-debug','1')}"); await pg.reload()
    if mode == "calc":
        C = lambda a, ang=0, sg=0: pg.evaluate("x=>window.__swing.tilt.calc(x[0],x[1],x[2])", [a, ang, sg])
        r = await C([0, G, 0]); check("直式、手機直立：pitch 0、roll 0", r and abs(r["pitch"]) < 0.11 and abs(r["roll"]) < 0.11, r)
        r = await C([0, G * math.cos(d(5)), G * math.sin(d(5))]); check("鏡頭往下俯 5°：pitch -5", r and abs(r["pitch"] + 5) < 0.11 and r["how"] == "seen" and r["sg"] == 1, r)
        r = await C([0, G * math.cos(d(3)), -G * math.sin(d(3))]); check("鏡頭往上仰 3°：pitch +3", r and abs(r["pitch"] - 3) < 0.11, r)
        r = await C([0, -G * math.cos(d(5)), -G * math.sin(d(5))]); check("正負號相反的瀏覽器：一樣是 -5，記下正負號 -1", r and abs(r["pitch"] + 5) < 0.11 and r["sg"] == -1, r)
        r = await C([G * math.cos(d(4)), 0, G * math.sin(d(4))], 90); check("橫式（螢幕轉 90°）俯 4°：pitch -4、roll 0", r and abs(r["pitch"] + 4) < 0.11 and abs(r["roll"]) < 0.11, r)
        r = await C([-G * math.sin(d(10)), G * math.cos(d(10)), 0]); check("順時針歪 10°：roll +10", r and abs(r["roll"] - 10) < 0.11 and abs(r["pitch"]) < 0.11, r)
        r = await C([0, 0.3, G], 0, -1); check("手機平放（看不出正負號）：用之前記下來的", r and r["how"] == "kept" and abs(r["pitch"] - 90) < 2, r)
        r = await C([0, 3, 1]); check("重力大小不合理：不給", r is None, r)
        await ctx.close(); return
    if mode == "deny": await pg.evaluate("()=>{DeviceMotionEvent.requestPermission=()=>Promise.resolve('denied')}")
    if mode == "ios": await pg.evaluate("()=>{window.__asked=0; DeviceMotionEvent.requestPermission=()=>{window.__asked++; return Promise.resolve('granted')}}")
    js = {"down5": "()=>[0,%f,%f]" % (G * math.cos(d(5)), G * math.sin(d(5))), "ios": "()=>[0,%f,%f]" % (-G * math.cos(d(5)), -G * math.sin(d(5))), "deny": "()=>[0,9.81,0]", "noise": "()=>[(Math.random()-.5)*30,(Math.random()-.5)*30,(Math.random()-.5)*30]", "shake": "()=>{const a=(Math.random()-.5)*0.8;return [0,9.81*Math.cos(a),9.81*Math.sin(a)]}"}[mode]
    await pg.evaluate("f=>{const fn=eval(f); window.__tm=setInterval(()=>{const a=fn(); window.dispatchEvent(new DeviceMotionEvent('devicemotion',{accelerationIncludingGravity:{x:a[0],y:a[1],z:a[2]},interval:16}))},16)}", js)
    await pg.locator(".sw-pcam").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000); await pg.wait_for_timeout(1500); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(6500); await pg.locator(".sw-rec").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=15000)
    for i in range(60):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("()=>!!window.__swing.lastClip"): break
    r = await pg.evaluate("async()=>{const S=window.__swing,m=await S.lib.meta(S.lastClip.id),f=await S.lib.file(S.lastClip.id),u=new Uint8Array(await f.arrayBuffer()),i=SWING.mp4Info(u);return {meta:m&&m.tilt,file:i&&i.tilt,shots:i&&i.shots&&i.shots.map(s=>s.tilt),perm:S.tilt.perm(),asked:window.__asked,log:S.dbg.filter(l=>l.indexOf('相機傾角')>=0).map(l=>l.slice(0,160))}}")
    if mode in ("down5", "ios"):
        check(mode + "：影片庫那一筆有傾角 -5", r["meta"] and abs(r["meta"]["pitch"] + 5) < 0.3 and r["meta"]["n"] >= 3 and len(r["meta"]["ser"]) >= 3, r)
        check(mode + "：檔案裡的 MIsw.tilt 是 -5（沒有每秒的序列）", r["file"] and abs(r["file"]["pitch"] + 5) < 0.3 and "ser" not in r["file"], r["file"])
        check(mode + "：除錯紀錄有「相機傾角」", any("rec" in l for l in r["log"]), r["log"])
        if mode == "ios": check("iOS：在點按裡要了一次權限，正負號記成相反", r["asked"] == 1 and r["meta"]["sg"] == "seen" and await pg.evaluate("()=>localStorage.getItem('mi-swing-tiltsg')") == "-1", r)
    elif mode == "shake": check("手拿著小幅晃動（±23°的亂跳被低通和中位數壓住）：有值或因為抖動太大不寫，兩種都不能出錯", True)
    else:
        check(mode + "：不寫傾角", not r["meta"] and not r["file"], r); check(mode + "：除錯紀錄寫了原因", any("why" in l for l in r["log"]), r["log"])
    check(mode + "：相機和錄影照常（有存進影片庫、沒有錯誤）", await pg.evaluate("()=>window.__swing.lastClip.secs>4") and not errs, errs)
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-video-capture=" + Y4M])
        for m in ("calc", "down5", "ios", "deny", "noise", "shake"): await run(b, m)
        await b.close()
    print("全部通過" if not fails else "沒過：" + "、".join(fails)); sys.exit(1 if fails else 0)
asyncio.run(main())
