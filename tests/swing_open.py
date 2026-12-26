"""點進去馬上看得到、刪除馬上消失（使用者 2026-12-26：隨便錄一段沒有揮桿的，點進去卡在「找揮桿…」很久；刪除必須即時）。
    python3 tests/swing_open.py 有揮桿的.y4m [dark|light] [寬度]     # 影片每 13 秒內要有一次完整的揮桿；沒有揮桿的用 Chrome 內建的假鏡頭。先在專案根目錄開 python3 -m http.server 8765（或設 SWING_PORT）。CPU 放慢 4 倍（模擬手機；剛離開相機那一下主執行緒還在算站位，平常 0.3–0.5 秒、偶爾 2 秒），約 4 分鐘，截圖在 /tmp/swing_open_*.png"""
import asyncio, os, sys
from playwright.async_api import async_playwright
Y4M = sys.argv[1]; TH = sys.argv[2] if len(sys.argv) > 2 else "dark"; W = int(sys.argv[3]) if len(sys.argv) > 3 else 393; O = f"/tmp/swing_open_{TH}{W}_"; fails = []; MAXMS = 2500
URL = "http://127.0.0.1:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"), flush=True)
    if not cond: fails.append(name)
WAIT = "const w=f=>new Promise(r=>{const t0=performance.now(),k=()=>{let v=null;try{v=f()}catch(e){}v||performance.now()-t0>60000?r(v):setTimeout(k,10)};k()});"
# 點一個東西 → 回看看得到（有播放鍵、有畫格、沒有進度框）要多久、那時候是不是整段
OPEN = "async sel=>{" + WAIT + "const S=window.__swing,id0=S.libCur,t0=performance.now(),el=typeof sel==='string'?[...document.querySelectorAll(sel)].pop():null;el.click();await w(()=>{const b=document.querySelector('.sw-tbar .sw-play'),v=document.querySelector('.sw-stage video');return S.libCur!==id0&&b&&b.offsetParent&&v&&v.readyState>=2&&!document.querySelector('.sw-ov')});return {ms:Math.round(performance.now()-t0),whole:!!S.items[S.k].whole,finding:!!S.vids[0].finding,id:S.libCur}}"
ST = "()=>{const S=window.__swing,q=s=>document.querySelector(s),v=q('.sw-stage video');return {n:S.items.filter(x=>!x.whole).length,whole:!!(S.items[S.k]||{}).whole,all:!!S.allSeg,k:S.k,finding:S.vids.some(x=>x.finding),list:[...document.querySelectorAll('.sw-row button')].filter(b=>b.offsetParent).map(b=>b.querySelector('b').textContent),find:!!q('.sw-lfind'),no:(q('.sw-sno')||{}).textContent,cur:S.libCur,lib:(S.vids[0]||{}).lib,vids:S.vids.length,play:!!v&&!v.paused,tj:S.tjOn,ov:!!q('.sw-ov'),msg:(q('.sw-msg')||{style:{display:'none'}}).style.display!=='none'?q('.sw-msg').textContent:''}}"
async def start(p, y4m, cfg="{}"):
    a = ["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] + (["--use-file-for-fake-video-capture=" + y4m] if y4m else [])
    b = await p.chromium.launch(channel="chrome", args=a); ctx = await b.new_context(viewport={"width": W, "height": 852 if W > 370 else 740}, device_scale_factor=2, color_scheme=TH, permissions=["camera", "microphone"], has_touch=True)
    pg = await ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)[:300])); await pg.goto(URL)
    await pg.evaluate("c=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__swing_cfg',c)}", cfg); await pg.reload(); await pg.wait_for_timeout(2500); await toCam(pg)
    cdp = await ctx.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4}); return b, pg
async def toCam(pg):
    if await pg.locator(".sw-pcam").count(): await pg.locator(".sw-pcam").click()
    await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=40000); await pg.wait_for_timeout(1000)
async def rec(pg, secs):   # 錄一段，等到存好（縮圖點得開）就回來，不等背景檢查
    n = await pg.evaluate("async()=>(await window.__swing.lib.list()).length"); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(int(secs * 1000)); await pg.locator(".sw-rec").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=30000)
    for i in range(300):
        if await pg.evaluate("async n=>(await window.__swing.lib.list()).length===n+1", n): break
        await pg.wait_for_timeout(100)
    await pg.wait_for_timeout(200)
async def found(pg, secs=90):
    for i in range(secs * 5):
        s = await pg.evaluate(ST)
        if not s["finding"]: return s
        await pg.wait_for_timeout(200)
    return s
async def back(pg): await pg.locator(".sw-nback").click(); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=30000)
async def askDel(pg): await pg.locator(".sw-rsave").click(); await pg.locator(".sw-lpress .sw-ldx").click(); await pg.locator(".sw-ldel .sw-lok").wait_for()
DEL = "async()=>{const S=window.__swing,id=S.libCur,v=document.querySelector('.sw-stage video'),t0=performance.now();document.querySelector('.sw-ldel .sw-lok').click();while((v&&v.isConnected||document.querySelector('.sw-ldel'))&&performance.now()-t0<20000)await new Promise(r=>setTimeout(r,2));return {ms:Math.round(performance.now()-t0),id,left:(await S.lib.list()).map(m=>m.id)}}"
FILES = "async()=>(await window.__swing.recf.list()).map(f=>f.name).filter(n=>/^rec_/.test(n)).map(n=>+n.slice(4).split('.')[0])"
async def main():
    async with async_playwright() as p:
        print("沒有揮桿的錄影"); b, pg = await start(p, None)
        await rec(pg, 7); r = await pg.evaluate(OPEN, ".sw-lthumb"); s = await found(pg)
        check(f"剛錄完就點開：{r['ms']} ms 就看得到整段（上限 {MAXMS}）", r["ms"] < MAXMS and r["whole"], r); check("找不到揮桿：維持整段影片、沒有訊息、沒有進度框、清單沒有多東西", s["whole"] and s["n"] == 0 and s["list"] == ["整段"] and not s["find"] and not s["ov"] and not s["msg"] and s["no"] == "整段影片", s)
        await pg.locator(".sw-play").click(); await pg.wait_for_timeout(900); check("播得動", await pg.evaluate("()=>document.querySelector('.sw-stage video').currentTime>0.4")); await pg.screenshot(path=O + "none.png")
        await back(pg); await pg.wait_for_timeout(500); m = await pg.evaluate("()=>MILOG.mark()"); r = await pg.evaluate(OPEN, ".sw-lthumb"); lg = await pg.evaluate("m=>MILOG.since(m)", m)
        check(f"再點開一次：{r['ms']} ms，不重找", r["ms"] < MAXMS and not r["finding"] and "解碼掃描" not in lg and "補算" not in lg, (r, lg[-600:])); await back(pg)
        check("沒有程式錯誤", not pg.errs, pg.errs); await b.close()
        # 有揮桿；錄影中不算姿勢（像邊錄邊算停掉、救回來的），點開要整段重找，背後找得比較久
        print("有揮桿的錄影（要整段重找）"); b, pg = await start(p, Y4M, '{"live":false}')
        await rec(pg, 13); r = await pg.evaluate(OPEN, ".sw-lthumb"); s0 = await pg.evaluate(ST); await pg.screenshot(path=O + "finding.png")
        check(f"背後還在找就看得到整段：{r['ms']} ms，清單寫「找揮桿…」", r["ms"] < MAXMS and r["whole"] and r["finding"] and s0["find"], (r, s0))
        s = await found(pg); await pg.wait_for_timeout(400); check("找到了、使用者沒動過：跳到第 1 桿，清單出現 1、2…，軌跡開著", s["n"] >= 1 and not s["whole"] and not s["all"] and s["k"] == 0 and s["list"][:2] == ["全段", "1"] and s["no"] == "第 1 桿" and s["tj"] and not s["find"], s); await pg.screenshot(path=O + "found.png")
        n1 = s["n"]; mt = await pg.evaluate("async()=>{const m=await window.__swing.lib.meta(window.__swing.libCur);return {n:m.n,sw:(m.sw||[]).length,det:!!m.det,live:!!m.live}}"); check("找好的記進影片庫（暫存區存檔用的揮桿、下次不重找）", mt == {"n": n1, "sw": n1, "det": True, "live": True}, mt)
        await back(pg); r = await pg.evaluate(OPEN, ".sw-lthumb"); s = await pg.evaluate(ST); check(f"再點開：{r['ms']} ms 直接第 1 桿、桿數一樣", r["ms"] < MAXMS and not r["whole"] and s["n"] == n1, (r, s)); await back(pg)
        # 正在播的時候找到：不打斷
        await rec(pg, 13); r = await pg.evaluate(OPEN, ".sw-lthumb"); id2 = r["id"]; await pg.locator(".sw-play").click()
        await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video'),L=window.__pl={v,ps:0,bk:0,t:0};v.addEventListener('pause',()=>{if(v.currentTime<v.duration-0.4&&window.__swing.vids.some(x=>1)&&!L.done)L.ps++});const f=()=>{if(v.currentTime<L.t-0.05)L.bk++;L.t=v.currentTime;requestAnimationFrame(f)};f()}")
        s = await found(pg); pl = await pg.evaluate("()=>{const L=window.__pl;L.done=1;return {same:L.v.isConnected&&L.v===document.querySelector('.sw-stage video'),ps:L.ps,bk:L.bk,t:L.t}}"); await pg.screenshot(path=O + "playing.png")
        check("正在播的時候找到：同一支影片、沒有停、沒有跳，清單補上 1、2…，停在「全段」", r["finding"] and pl["same"] and pl["ps"] == 0 and pl["bk"] == 0 and s["n"] >= 1 and s["all"] and s["list"][:2] == ["全段", "1"] and s["no"] == "全段影片" and not s["find"], (r, pl, s))
        await pg.locator(".sw-list button").first.click(); await pg.wait_for_timeout(500); s = await pg.evaluate(ST); check("點「1」照舊到第 1 桿", not s["whole"] and not s["all"] and s["no"] == "第 1 桿", s); await back(pg)
        # 還在找就返回、換段
        await rec(pg, 13); r = await pg.evaluate(OPEN, ".sw-lthumb"); id3 = r["id"]; await back(pg); r = await pg.evaluate(OPEN, ".sw-lthumb"); check(f"還在找就返回、馬上再點開：{r['ms']} ms", r["ms"] < MAXMS and r["id"] == id3, r)
        await pg.locator(".sw-step.prev:not([hidden])").wait_for(timeout=10000); r = await pg.evaluate(OPEN, ".sw-step.prev"); s = await pg.evaluate(ST); check(f"還在找就換到上一段：{r['ms']} ms，看到的是那一段的揮桿", r["ms"] < MAXMS and s["cur"] == id2 and s["lib"] == id2 and s["vids"] == 1 and s["n"] >= 1, (r, s))
        await pg.wait_for_timeout(2500); s = await pg.evaluate(ST); check("前一段的結果沒有跑到這一段來", s["lib"] == id2 and s["cur"] == id2 and s["vids"] == 1, s)
        r = await pg.evaluate(OPEN, ".sw-step.next"); ids = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.id)")
        # 還在找的那一段刪掉：馬上消失
        await askDel(pg); fd = (await pg.evaluate(ST))["finding"]; d = await pg.evaluate(DEL); check(f"刪掉還在找揮桿的那一段：{d['ms']} ms 就消失", fd and d["ms"] < 150 and d["id"] == id3 and id3 not in d["left"], (fd, d))
        for i in range(50):
            s = await pg.evaluate(ST)
            if s["cur"] == id2 and s["list"]: break
            await pg.wait_for_timeout(100)
        check("換到旁邊那一段", s["cur"] == id2 and s["vids"] == 1, s); await pg.wait_for_timeout(3000)
        a = await pg.evaluate("async id=>({m:!!(await window.__swing.lib.meta(id)),l:(await window.__swing.lib.list()).length})", id3); f = await pg.evaluate(FILES); check("背後清乾淨、沒有寫回來，別段的錄影檔都在", not a["m"] and a["l"] == 2 and id3 not in f and all(i in f for i in ids if i != id3), (a, f, ids)); await back(pg)
        # 剛錄完、背景正在檢查就刪；檔案刪得很慢也不等；刪完馬上錄下一段
        await rec(pg, 6); await pg.evaluate(OPEN, ".sw-lthumb"); await askDel(pg); await pg.evaluate("()=>{const R=window.__swing.recf,f=R.remove;window.__rm=f;R.remove=async n=>{if(/^rec_/.test(n)){await new Promise(r=>setTimeout(r,6000));return false}return f(n)}}")
        d = await pg.evaluate(DEL); check(f"檔案刪很慢、刪不掉也不用等：{d['ms']} ms", d["ms"] < 150 and len(d["left"]) == 2, d); idx = d["id"]
        await pg.locator(".sw-tbar .sw-nback").wait_for(timeout=10000); await back(pg); await rec(pg, 6); L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.id)"); f = await pg.evaluate(FILES)
        check("刪完馬上錄下一段：存好了，三段都在、刪掉的沒有回來", len(L) == 3 and idx not in L and all(i in f for i in L), (L, f, idx)); check("刪不掉的檔還在、記著是使用者刪的", idx in f and await pg.evaluate("n=>MIREC.isGone(n)", next(x for x in await pg.evaluate("async()=>(await window.__swing.recf.list()).map(f=>f.name)") if str(idx) in x)), f)
        # 刪到一半網頁被關掉（檔名已經記下來、資料庫那一筆還在）：下次打開不列出來、清掉；刪不掉的檔也清掉；別段一段都不能少
        half = L[1]; await pg.evaluate("async id=>{const m=await window.__swing.lib.meta(id);MIREC.gone(m.opfs)}", half); await pg.reload(); await pg.wait_for_timeout(1500); await pg.locator(".sw-plib").click(); await pg.locator(".sw-lcard").first.wait_for(timeout=15000); await pg.wait_for_timeout(4000)
        L2 = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.id)"); f = await pg.evaluate(FILES); m = await pg.evaluate("async id=>!!(await window.__swing.lib.meta(id))", half); check("重開：刪到一半的清完、刪不掉的檔也清了，別段都在", L2 == [i for i in L if i != half] and sorted(f) == sorted(L2) and not m, (L, half, L2, f, m))
        # 存檔卡片的垃圾桶
        await pg.locator(".sw-lcard").last.click(button="right"); await pg.locator(".sw-lpress .sw-ldx").wait_for(); await pg.wait_for_timeout(600); g = await pg.evaluate("()=>{const q=s=>document.querySelector('.sw-lpress '+s).getBoundingClientRect(),d=q('.sw-ldx'),v=q('.sw-ldx svg'),t=q('.vs-hd b'),r=q('.vs-raw'),c=document.querySelector('.sw-lpress>div').getBoundingClientRect(),a=q('.vs-tile');return {d:[d.width,d.height],v:v.width,oneLine:t.height<34,apart:t.right<=d.left&&r.right<=t.left,inside:d.right<=c.right&&d.top>=c.top,raw:r.width,gap:a.top-d.bottom,col:getComputedStyle(document.querySelector('.sw-lpress .sw-ldx')).color}}")
        check("存檔卡片：垃圾桶 60 px、圖示 38 px，標題一行、不重疊，膠卷維持小", g["d"] == [60, 60] and abs(g["v"] - 38) < 1 and g["oneLine"] and g["apart"] and g["inside"] and g["raw"] == 48, g); await pg.screenshot(path=O + "card.png")
        await pg.locator(".sw-lpress .sw-ldx").click(); check("按了照舊先問", await pg.locator(".sw-ldel .sw-lok").count() == 1); n = await pg.evaluate("async()=>{const n0=document.querySelectorAll('.sw-lcard').length,t0=performance.now();document.querySelector('.sw-ldel .sw-lok').click();return [n0,document.querySelectorAll('.sw-lcard').length,Math.round(performance.now()-t0)]}")
        check(f"暫存區刪除：同一瞬間卡片就少一張（{n[2]} ms）", n[1] == n[0] - 1, n); check("沒有程式錯誤", not pg.errs, pg.errs); await b.close()
    async with async_playwright() as p:
        print("剛錄完就刪、縮圖打開的 ‹ ›"); b, pg = await start(p, None); arrows = "()=>['prev','next'].map(k=>{const e=document.querySelector('.sw-step.'+k);return !!(e&&e.offsetParent)})"
        # 只有一段、沒有揮桿：影片上緣就有「刪除」，刪了回相機
        await rec(pg, 5); r = await pg.evaluate(OPEN, ".sw-lthumb"); t = await pg.evaluate("()=>{const d=document.querySelector('.sw-shotbar .sw-sdel');if(!d)return null;const r=d.getBoundingClientRect(),n=document.querySelector('.sw-sno').getBoundingClientRect();return {t:d.textContent,a:d.ariaLabel,in:r.right<=innerWidth&&r.height>=36,one:Math.abs(r.top+r.height/2-n.top-n.height/2)<6}}"); ar = await pg.evaluate(arrows); await pg.screenshot(path=O + "whole_del.png")
        check("沒有揮桿的那一段：影片上緣就有「刪除」（刪這段影片）；只有一段時沒有 ‹ ›", t and t["t"] == "刪除" and t["a"] == "刪除這段影片" and t["in"] and t["one"] and ar == [False, False], (t, ar))
        await pg.locator(".sw-sdel").click(); q = await pg.locator(".sw-ldel").inner_text(); d = await pg.evaluate(DEL); await pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); check(f"按一次就問「刪除這段影片？」，確認後 {d['ms']} ms 消失、一段都不剩就回相機", "刪除這段影片？" in q and d["ms"] < 150 and d["left"] == [], (q, d))
        # 存檔中（LIB.add 還沒好）就點縮圖、進去馬上刪；影片庫一直沒回應也要馬上問
        await rec(pg, 5); id1 = await pg.evaluate("async()=>(await window.__swing.lib.list())[0].id"); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(5000); await pg.locator(".sw-rec").click()
        r = await pg.evaluate("async()=>{const S=window.__swing,t0=performance.now();while(!(S.libCur&&document.querySelector('.sw-tbar'))&&performance.now()-t0<30000){const b=document.querySelector('.sw-lthumb');if(b&&!b.hidden&&!S.libCur&&!document.querySelector('.sw-camrec'))b.click();await new Promise(r=>setTimeout(r,30))}return S.libCur}")
        check("存檔中就點縮圖：打開的是剛錄的那一段", r and r != id1, (r, id1)); ar = await pg.evaluate(arrows); check("從相機縮圖打開、有別段：馬上有 ‹（最新的一段沒有 ›）", ar == [True, False], ar); await pg.screenshot(path=O + "arrows.png")
        ms = await pg.evaluate("async()=>{const L=window.__swing.lib;window.__m=L.meta;L.meta=()=>new Promise(()=>{});const t0=performance.now();document.querySelector('.sw-sdel').click();const ok=!!document.querySelector('.sw-ldel .sw-lok');L.meta=window.__m;return ok?Math.round(performance.now()-t0):-1}"); check(f"影片庫沒有回應也馬上問（{ms} ms）", 0 <= ms < 200, ms)
        d = await pg.evaluate(DEL)
        for i in range(100):
            s = await pg.evaluate(ST)
            if s["cur"] == id1 and s["list"]: break
            await pg.wait_for_timeout(50)
        check(f"第一次按就刪掉（{d['ms']} ms），換到剩下的那一段", d["ms"] < 150 and d["left"] == [id1] and s["cur"] == id1, (d, s)); await back(pg)
        # 刪完馬上錄、又點開：還在背後找的時候 ‹ 就在；換過去看得到 ›
        await rec(pg, 5); r = await pg.evaluate(OPEN, ".sw-lthumb"); ar = await pg.evaluate(arrows); await pg.evaluate(OPEN, ".sw-step.prev"); ar2 = await pg.evaluate(arrows); check("整段、還在找的時候 ‹ 就在，換過去之後是 ›", ar == [True, False] and ar2 == [False, True], (ar, ar2)); await back(pg)
        # 影片庫一時讀不到（清單是舊的）：剛錄的那一段照樣有 ‹
        await pg.evaluate("()=>{const L=window.__swing.lib;window.__l=L.list;L.list=()=>new Promise((r,j)=>setTimeout(()=>j(new Error('讀不到')),3000))}"); await pg.evaluate("()=>window.__swing.lib.list=(f=>async()=>f())(window.__swing.lib.last)"); await pg.evaluate(OPEN, ".sw-lthumb"); await pg.evaluate("()=>{const L=window.__swing.lib;L.list=window.__l}"); ar = await pg.evaluate(arrows); check("手上的清單就夠畫 ‹ ›", ar == [True, False], ar)
        # 刪掉之後馬上按錄影（清檔還在跑）：存得好、刪掉的不回來；重開也不回來
        await pg.locator(".sw-sdel").click(); d = await pg.evaluate(DEL); await pg.locator(".sw-tbar .sw-nback").wait_for(timeout=10000); await back(pg); await pg.locator(".sw-rec").click(); await pg.wait_for_timeout(4500); await pg.locator(".sw-rec").click(); await pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=30000); await pg.wait_for_timeout(3000)
        await pg.reload(); await pg.wait_for_timeout(5000); L = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.id)"); f = await pg.evaluate(FILES); check("重開：剩兩段，刪掉的沒有回來、檔案也清了", len(L) == 2 and d["id"] not in L and sorted(f) == sorted(L), (L, f, d)); check("沒有程式錯誤", not pg.errs, pg.errs); await b.close()
    print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}")
    sys.exit(1 if fails else 0)
asyncio.run(main())
