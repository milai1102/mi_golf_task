"""影片不能少一桿（docs/2026-12/2026-12-27_影片不能少一桿.md）：python3 tests/swing_keepall.py [dark|light] [寬度]（約 4 分鐘，用 Chrome；影片用網站的範例影片，不用另外給）
先在專案根目錄開 http.server（SWING_PORT，預設 8765）。截圖在 /tmp/swing_keepall_*
 1 舊檔（檔案裡最後一桿的結尾是 null）從暫存區存：一桿都不少        2 好幾段一起存：沒有揮桿、讀不到的那一段照樣「未存」、寫出來；舊版標錯「已存」的不自動刪
 3 刪掉的一桿：離開再回來、重新載入、換版重找都不回來，卡片桿數、存檔一致；復原也記得        4 錄影中漏掉姿勢的那一段，檢查時補回來
 5 空間不夠：錄影鍵按了說明、不錄；錄到一半因空間停下來，原因留著看得到        6 長按時清單重畫，選取不會不見        7 WebM 沒有「只有揮桿」、相簿影片打不開沒有「存下剛才的錄影」"""
import asyncio, json, os, re, subprocess, sys
from playwright.async_api import async_playwright
A = sys.argv[1:]; TH = "dark" if "dark" in A else "light"; W = next((int(a) for a in A if re.fullmatch(r"\d{3}", a)), 393); ONLY = next((a.split("=")[1] for a in A if a.startswith("only=")), "1234567"); O = f"/tmp/swing_keepall_{TH}{W}_"; HERE = os.path.dirname(os.path.abspath(__file__)); fails = []
URL = "http://127.0.0.1:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765"); DEMO = os.path.join(HERE, "..", "reports", "demo", "swing_demo.mp4"); NOB = O + "nobody.mp4"; WEBM = O + "x.webm"
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"), flush=True)
    if not c: fails.append(n)
def meta(path):
    sys.path.insert(0, os.path.join(HERE, "..", "scripts")); from swing_meta import find
    return json.loads(find(path).get("MIsw", "{}"))
LST = "async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,chk:m.chk,saved:!!m.saved,sv:m.sv||null,rm:m.rm||[],secs:m.secs,sw:m.sw?m.sw.length:null}))"
# 檔案裡寫的 MIsw 改掉（長度不變）：最後一桿的 t1 → null，像 v557 以前存的
NULL = """id=>new Promise((res,rej)=>{const q=indexedDB.open('mi-swing-lib');q.onsuccess=()=>{const db=q.result,g=db.transaction('blob').objectStore('blob').get('h'+id);g.onsuccess=async()=>{const u=new Uint8Array(await g.result.arrayBuffer());let i=0;for(;i<u.length;i++)if(u[i]===77&&u[i+1]===73&&u[i+2]===115&&u[i+3]===119)break;const z=new DataView(u.buffer).getUint32(i-4),a=i+4,b=i-4+z,o=JSON.parse(new TextDecoder().decode(u.subarray(a,b))),n=o.shots.length;o.shots[n-1].t1=null;const s=new TextEncoder().encode(JSON.stringify(o).padEnd(b-a,' '));u.set(s.subarray(0,b-a),a);const t=db.transaction('blob','readwrite');t.objectStore('blob').put(new Blob([u]),'h'+id);t.oncomplete=()=>{db.close();res([n,s.length===b-a])}}}})"""
async def main():
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=540x960:r=30:d=6", "-f", "lavfi", "-i", "sine=f=200:d=6", "-c:v", "libx264", "-g", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", NOB], check=True); subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=15:d=4", "-c:v", "libvpx", WEBM], check=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        ctx = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, color_scheme=TH, permissions=["camera", "microphone"], has_touch=True, accept_downloads=True); pg = await ctx.new_page(); errs = []; dls = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("download", lambda d: dls.append(d))
        await pg.goto(URL); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t)}", TH)
        L = lambda: pg.evaluate(LST)
        async def lib(): await pg.goto(URL + "?r=1"); await pg.wait_for_timeout(700); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(900)
        async def done(n, secs=240):
            for _ in range(secs * 4):
                a = await L()
                if len(a) == n and all(m["chk"] == 1 for m in a): return a
                await pg.wait_for_timeout(250)
            return await L()
        async def save(ids, k="cut", secs=90):   # 選好 → 存檔 → 哪一種；回傳 (檔案的 MIsw 或 None, 最後的字)
            n0 = len(dls); await pg.locator(".sw-lsel").click(); [await pg.locator(f'.sw-lcard[data-id="{i}"]').click() for i in ids]; await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(250); await pg.locator(f".sw-lsvq [data-k={k}]").click(); tx = ""
            for _ in range(secs * 5):
                await pg.wait_for_timeout(200); q = await pg.evaluate("()=>{const m=document.querySelector('.sw-lsvp'),t=document.querySelector('.sw-ltoast'),g=m&&m.querySelector('.sw-lno.sw-lok,.sw-lok.sw-lno'),c=m&&[...m.querySelectorAll('button')].find(b=>b.textContent==='關閉');return m&&!c?null:((m||t||{}).innerText||'').replace(/\\u200b/g,'')}")
                if q: tx = q; break
            await pg.wait_for_timeout(300)
            if await pg.locator(".sw-lsvp button", has_text="關閉").count(): await pg.screenshot(path=O + "miss.png"); await pg.locator(".sw-lsvp button", has_text="關閉").click()
            await pg.wait_for_timeout(1500); return (meta(await dls[-1].path()) if len(dls) > n0 else None), tx
        async def opn(i):
            await pg.locator(f'.sw-lcard[data-id="{i}"]').click(); await pg.locator(".sw-rsave").wait_for(timeout=60000)
            for _ in range(240):
                if await pg.evaluate("()=>!window.__swing.vids.some(v=>v.finding)&&window.__swing.items.length>0"): break
                await pg.wait_for_timeout(250)
            await pg.wait_for_timeout(700)
        RV = "()=>({n:window.__swing.items.filter(x=>!x.whole).length,foot:document.querySelector('.sw-foot')?document.querySelector('.sw-foot').innerText.replace(/\\s/g,''):''})"
        await lib(); await pg.set_input_files(".sw-impin", [DEMO, NOB]); await pg.wait_for_timeout(1500); a = await done(2); S, Z = max(a, key=lambda m: m["n"] or 0), min(a, key=lambda m: m["n"] or 0); sid, zid, N = S["id"], Z["id"], S["n"]; check("範例影片找到好幾桿、另一段沒有人", N >= 3 and Z["n"] == 0, a)
        fresh = lambda: pg.evaluate("async()=>{for(const m of await window.__swing.lib.list())await window.__swing.lib.patch(m.id,{alb:0,saved:0,sv:null})}")
        if "1" in ONLY:
            r = await pg.evaluate(NULL, sid); await fresh(); await lib(); m, tx = await save([sid]); s = m["shots"]; check(f"1 舊檔最後一桿的結尾是 null：存出來 {len(s)} 桿（清單 {N} 桿）、每一桿都有起訖", r[0] == N and len(s) == N and all(x["t1"] is not None and x["t1"] > x["t0"] for x in s) and "存好了" in tx, (r, N, s, tx))
            check("1 存好標「已存」", next(x for x in await L() if x["id"] == sid)["saved"]); await pg.evaluate(NULL, sid); m, tx = await save([sid], "tj", 200); q = await pg.evaluate("()=>window.__swing.lastLibTj"); check("1 有軌跡也一桿都不少", q and q["shots"] == N, q)
            # 真的少了（清單寫的比找得到的多）：說得出來、不標已存
            await fresh(); await pg.evaluate("async i=>{await window.__swing.lib.patch(i,{n:%d,sw:null})}" % (N + 1), sid); await lib(); m, tx = await save([sid]); x = next(x for x in await L() if x["id"] == sid); check("1 還是少一桿：寫「少了 1 桿」、那一段照樣未存", "少了 1 桿" in tx and not x["saved"], (tx, x)); await pg.evaluate("async i=>{await window.__swing.lib.patch(i,{n:%d})}" % N, sid)
        if "2" in ONLY:
            await fresh(); await lib(); m, tx = await save([sid, zid]); a = {x["id"]: x for x in await L()}; check("2 一起存：沒有揮桿的那一段照樣「未存」，寫「存好了 1 段」「1 段沒有揮桿，沒放進去」", a[sid]["saved"] and not a[zid]["saved"] and "存好了 1 段" in tx and "1 段沒有揮桿" in tx, (a, tx)); await pg.screenshot(path=O + "2.png")
            await pg.evaluate("async()=>{const L=window.__swing.lib;for(const m of await L.list())await L.patch(m.id,{saved:Date.now()-8*864e5,sv:null})}"); await pg.evaluate(NULL, sid); await pg.evaluate("i=>window.__swing.lib.patch(i,{sw:null})", sid); await lib(); a = await L(); check("2 舊版標錯的「已存」（沒放進去的、少一桿的）過了 8 天：不刪，改回未存", len(a) == 2 and not any(x["saved"] for x in a), a)
            await pg.evaluate("async i=>{await window.__swing.lib.patch(i,{saved:Date.now()-8*864e5,sv:{at:1,k:'raw',n:0}})}", zid); await lib(); a = await L(); check("2 真的存過的照樣 7 天後清掉", [x["id"] for x in a] == [sid], a)
        if "3" in ONLY:
            await fresh(); await lib(); await opn(sid); await pg.locator(".sw-list button").nth(1).click(); await pg.wait_for_timeout(400); hit = await pg.evaluate("()=>window.__swing.items[window.__swing.k].s.keys.hit"); await pg.locator(".sw-del").click(); await pg.locator(".sw-dyes").click(); await pg.locator(".sw-nback").click(); await pg.wait_for_timeout(900)
            x = next(x for x in await L() if x["id"] == sid); tx = await pg.locator(f'.sw-lcard[data-id="{sid}"]').inner_text(); check("3 刪一桿、馬上離開：卡片少一桿", x["n"] == N - 1 and f"{N - 1} 桿" in tx, (x, tx)); m, t = await save([sid]); check("3 從暫存區存：沒有刪掉的那一桿", len(m["shots"]) == N - 1 and all(abs(q["srcHit"] - hit) > 0.5 for q in m["shots"]), (len(m["shots"]), hit))
            await opn(sid); r = await pg.evaluate(RV); check("3 再打開：還是少一桿，下面有「已刪 1 桿 復原」", r["n"] == N - 1 and r["foot"] == "已刪1桿復原", r); await pg.screenshot(path=O + "3.png")
            await lib(); await pg.evaluate("i=>window.__swing.lib.patch(i,{det:null,rm:[%f],sw:null})" % (hit + 0.3), sid); await opn(sid); r = await pg.evaluate(RV); check("3 重新載入、換版重新找（擊球時間差 0.3 秒）：不復活", r["n"] == N - 1, r)
            await pg.evaluate("i=>window.__swing.lib.patch(i,{chk:0,n:null})", sid); await lib(); await pg.evaluate("()=>window.__swing.lib.kick()"); a = await done(len(await L())); check("3 背景重新檢查：桿數也不算刪掉的", next(x for x in a if x["id"] == sid)["n"] == N - 1, a)
            await opn(sid); await pg.locator(".sw-undo").click(); await pg.wait_for_timeout(700); await pg.locator(".sw-nback").click(); await pg.wait_for_timeout(900); x = next(x for x in await L() if x["id"] == sid); await opn(sid); r = await pg.evaluate(RV); check("3 復原：卡片、再打開都是全部", x["n"] == N and x["rm"] == [] and r["n"] == N and r["foot"] == "" and not x["saved"], (x, r))
        if "4" in ONLY:
            await lib(); r = await pg.evaluate("""async i=>{const B=window.__swing.lib,M=await B.meta(i),h=(M.det?M.det.D.swings[1].keys:M.sw[1]).hit,a=h-3.5,b=h+3,L=Object.assign({},M.live);L.samples=L.samples.filter(s=>!s||s.t<a||s.t>b);L.gaps=[[a,b]];await B.patch(i,{live:L,chk:0,n:%d,sw:null,det:null,rm:[]});return [h,M.live.samples.length,L.samples.length]}""" % (N - 1), sid); await lib(); a = await done(len(await L())); x = next(x for x in a if x["id"] == sid); check("4 錄影中漏掉 6.5 秒的姿勢：檢查時補回來，卡片桿數和打開看到的一樣", x["n"] == N, (r, x))
        if "6" in ONLY:
            await lib(); c = pg.locator(".sw-lcard").first; q = await c.bounding_box(); cd = await ctx.new_cdp_session(pg); await cd.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": q["x"] + 30, "y": q["y"] + 40}]}); await pg.evaluate("w=>{window.__re=0;new MutationObserver(()=>window.__re++).observe(document.querySelector('.sw-lgrid'),{childList:true});w.forEach(t=>setTimeout(()=>window.__swing.impPaint(true),t))}", [150, 620]); await pg.wait_for_timeout(1000); await cd.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); await pg.wait_for_timeout(400); r = await pg.evaluate("()=>[window.__re,document.querySelector('.sw-lhd>b').innerText.trim(),document.querySelectorAll('.sw-lcard.on').length]"); check("6 長按到一半清單重畫：照樣「已選 1 段」", r[0] >= 1 and r[1] == "已選 1 段" and r[2] == 1, r); await pg.locator(".sw-lsel").click()
        if "7" in ONLY:
            await pg.locator(".sw-lback").click(); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(500); await opn(sid); await pg.locator(".sw-nback").click(); await pg.wait_for_timeout(500); n = len(await L()); await pg.set_input_files(".sw-impin", [WEBM]); await done(n + 1); wid = [x["id"] for x in await L() if x["id"] not in (sid, zid)][0]; await pg.evaluate("i=>window.__swing.lib.patch(i,{n:1,sw:[{t0:0.5,t1:3,addr:1,top:1.5,hit:2,fin:2.5}]})", wid); await lib(); await pg.locator(f'.sw-lcard[data-id="{wid}"]').click(button="right"); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); r = [await x.inner_text() for x in await pg.locator(".vs-row .vs-nm b").all()]; check("7 WebM 剪不了：不列「只有揮桿」", r == ["有軌跡", "原始檔案"], r)
            await pg.locator(".sw-lmodal .sw-lno").click(); await pg.locator(".sw-lsel").click(); await opn(sid); await pg.locator(".sw-nback").click(); await pg.locator(".sw-lback").click(); await pg.wait_for_timeout(400); r = await pg.evaluate("()=>window.__swing.rawRec||null"); check("7 看過暫存區的影片：不當成「剛才的錄影」", r is None, r)
        check("沒有程式錯誤", not errs, errs)
        if "5" in ONLY:   # 空間：假裝只剩一點
            pg2 = await ctx.new_page(); await pg2.add_init_script("(()=>{const S=navigator.storage;S.estimate=async()=>({usage:1e9-(+localStorage.__free||9e11),quota:1e9})})()"); await pg2.goto(URL); await pg2.evaluate("()=>{localStorage.__free='5e6'}"); await pg2.reload(); await pg2.wait_for_timeout(500); await pg2.locator(".sw-pcam").click(); await pg2.locator(".sw-rec:not([disabled])").wait_for(timeout=40000); await pg2.wait_for_timeout(2500)
            await pg2.locator(".sw-rec").click(); await pg2.wait_for_timeout(2500); r = await pg2.evaluate("()=>({rec:document.querySelector('.sw-wrap').classList.contains('sw-camrec'),tx:document.querySelector('.sw-camov .sw-txt').innerText.replace(/\\u200b/g,''),dim:getComputedStyle(document.querySelector('.sw-rec')).opacity})"); await pg2.screenshot(path=O + "5.png"); check("5 空間不夠：按了不錄、馬上說明，錄影鍵變淡", not r["rec"] and "空間不夠，沒有開始錄" in r["tx"] and float(r["dim"]) < 0.6, r)
            await pg2.evaluate("()=>{localStorage.__free=String(64e6)}"); await pg2.locator(".sw-rec").click(); await pg2.wait_for_timeout(1500); r = await pg2.evaluate("()=>document.querySelector('.sw-wrap').classList.contains('sw-camrec')"); lim = await pg2.locator(".sw-camov .sw-txt").inner_text()
            for _ in range(160):
                await pg2.wait_for_timeout(250)
                if not await pg2.evaluate("()=>document.querySelector('.sw-wrap').classList.contains('sw-camrec')"): break
            await pg2.wait_for_timeout(12000); tx = (await pg2.locator(".sw-camov .sw-txt").inner_text()).replace("​", ""); await pg2.screenshot(path=O + "5b.png"); check("5 清出一點空間：能錄；到了自己停，十幾秒後原因還在畫面上", r and "手機空間不夠，只錄了" in tx and "已經存好" in tx, (r, lim, tx)); await pg2.evaluate("()=>{delete localStorage.__free}")
        await b.close()
    print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); sys.exit(1 if fails else 0)
asyncio.run(main())
