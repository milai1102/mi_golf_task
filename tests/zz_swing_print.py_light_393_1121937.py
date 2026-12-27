"""存檔卡片右上角的齒輪：「有軌跡」的影片上印什麼（使用者 2026-12-27）：python3 tests/swing_print.py [dark|light] [寬度]（約 3 分鐘，用 Chrome；影片用網站的範例影片）
先在專案根目錄開 http.server（SWING_PORT，預設 8765）。[--ref 埠] 另一份網頁（改之前的）當「預設全開和改之前一樣」的對照；截圖在 /tmp/swing_print_*
每一個開關各關一次，存真的檔，用 ffmpeg 抽一格和全開的比：關掉的那一塊變了、其他塊沒變；只有揮桿、原始檔案的檔不受影響；重新載入設定還在、壞掉當全開。"""
import asyncio, hashlib, json, os, re, subprocess, sys
import numpy as np
from playwright.async_api import async_playwright
A = sys.argv[1:]; TH = "dark" if "dark" in A else "light"; REF = A[A.index("--ref") + 1] if "--ref" in A else ""; W = next((int(a) for a in A if re.fullmatch(r"[23]\d\d", a)), 393); O = f"/tmp/swing_print_{TH}{W}_"; HERE = os.path.dirname(os.path.abspath(__file__)); fails = []; PORT = os.environ.get("SWING_PORT", "8765"); DEMO = os.path.join(HERE, "..", "reports", "demo", "swing_demo.mp4")
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"), flush=True)
    if not c: fails.append(n)
def frames(f, fps=5): r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={fps},scale=360:640,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; return np.frombuffer(r, np.uint8).reshape(-1, 640, 360).astype(int)
# 不看影片一格一格的時間差：畫的字直接從畫布抓（recClips 的 onCanvas 不在外面），所以攔 MediaRecorder 之前的那張畫布：每一桿最後一格存成圖
HOOK = """(()=>{const C=HTMLCanvasElement.prototype.captureStream;HTMLCanvasElement.prototype.captureStream=function(f){window.__cv=this;return C.call(this,f)};window.__txt=[];const F=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(t){if(this.canvas===window.__cv)window.__txt.push(String(t));return F.apply(this,arguments)};window.__red=0;const L=CanvasRenderingContext2D.prototype.fill;CanvasRenderingContext2D.prototype.fill=function(){if(this.canvas===window.__cv)window.__red++;return L.apply(this,arguments)}})()"""
async def main():
    async with async_playwright() as p:
        async def start(port):
            b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, color_scheme=TH, has_touch=True, accept_downloads=True); pg = await ctx.new_page(); pg.errs = []; pg.dls = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)[:300])); pg.on("download", lambda d: pg.dls.append(d)); await pg.add_init_script(HOOK)
            await pg.goto(f"http://127.0.0.1:{port}/reports/swing.html"); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t)}", TH); await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.set_input_files(".sw-impin", DEMO)
            for _ in range(600):
                await pg.wait_for_timeout(300); a = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>[m.chk,m.n])")
                if a and a[0][0] == 1: break
            # 只留兩桿、每一桿自己給一條軌跡（有數字、紅線明顯），洞號和日期
            await pg.evaluate("""async()=>{const L=window.__swing.lib,a=(await L.list())[0],M=await L.meta(a.id),S=(M.sw||M.det.D.swings.map(s=>({t0:s.t0,t1:s.t1,addr:s.keys.addr,top:s.keys.top,hit:s.keys.hit,fin:s.keys.fin,chip:s.chip,box:s.box}))).slice(0,2);S.forEach((s,i)=>{s.t1=Math.min(s.t1,s.hit+1.6);if(S[i+1])s.t1=Math.min(s.t1,S[i+1].t0)});const pts=h=>{const o=[];for(let i=0;i<=20;i++){const f=i/20;o.push({t:h+0.05+f*0.9,x:0.55+0.2*f,y:0.8-0.4*Math.sin(f*Math.PI),e:f>0.3?1:0,d:90*f})}return o};
              await L.patch(a.id,{n:2,sw:S,alb:0,saved:0,loc:'南寶 B 第 5 洞・開球區',note:'',secs:M.secs,tj:S.map(s=>({hit:+s.hit.toFixed(3),ad:s.addr==null?null:+s.addr.toFixed(3),vr:SWING.TJV,msg:'',tj:{done:true,trust:'meas',method:'far',v:40,th:22,yd:100,land:+(s.hit+0.95).toFixed(2)},ball:{tj:true,pts:pts(s.hit),src:'tj',gnd:null,q:{fl:{tg:1,carry:91.4,v:40,th:22}}}}))})}"""); await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(700); return b, pg
        async def card(pg): await pg.locator(".sw-lcard").first.click(button="right"); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(350)
        async def save(pg, k):   # 存一次，回傳 (檔, 畫過的字, 幾次填色)
            n = len(pg.dls); await pg.evaluate("()=>{window.__txt=[];window.__red=0}"); await pg.locator(f".sw-lsvq [data-k={k}]").click()
            for _ in range(500):
                await pg.wait_for_timeout(200)
                if len(pg.dls) > n and not await pg.locator(".sw-lsvp").count(): break
            f = O + f"{len(pg.dls)}_{k}.mp4"; await pg.dls[-1].save_as(f); await pg.wait_for_timeout(600); return f, set(await pg.evaluate("()=>window.__txt")), await pg.evaluate("()=>window.__red"), await pg.evaluate("()=>(window.__swing.lastLibTj||{})")
        ALL = {"num": "飛行距離", "loc": "南寶 B 第 5 洞", "when": re.compile(r"^\d{4}/\d{2}/\d{2} \d\d:\d\d$"), "tbl": "飛行距離（碼）"}; has = lambda T, v: any((v.match(t) if hasattr(v, "match") else t == v) for t in T)
        b, pg = await start(PORT); await card(pg); g = await pg.evaluate("()=>{const q=s=>document.querySelector('.sw-lsvq '+s).getBoundingClientRect(),a=q('.vs-gear'),c=q('div'),t=document.createRange();t.selectNodeContents(document.querySelector('.sw-lsvq .vs-hd'));const r=t.getBoundingClientRect();return {w:a.width,h:a.height,right:Math.round(c.right-a.right),ov:r.right>a.left,l:document.querySelector('.vs-gear').ariaLabel}}"); check("齒輪：右上角 44 px 的圓，不壓到標題", g["w"] == 44 and g["h"] == 44 and g["right"] < 20 and not g["ov"] and g["l"] == "印在影片上", g); await pg.screenshot(path=O + "card.png")
        await pg.locator(".vs-gear").click(); await pg.wait_for_timeout(250); r = await pg.evaluate("()=>{const c=document.querySelector('.sw-lsvq>div'),v=e=>e.getClientRects().length>0;return {n:document.querySelectorAll('.sw-lmodal').length,t:[...c.querySelectorAll('b')].filter(v).map(e=>e.textContent),rows:[...c.querySelectorAll('.vs-prow')].map(e=>[e.innerText.replace(/\\u200b/g,'').trim(),e.getAttribute('aria-checked')]),btn:[...c.querySelectorAll('button')].filter(v).map(e=>e.innerText.replace(/\\u200b/g,'').trim()).pop(),fs:parseFloat(getComputedStyle(c.querySelector('.vs-prow')).fontSize),in:c.getBoundingClientRect().bottom<=innerHeight,cut:[...c.querySelectorAll('.vs-prow')].some(e=>e.scrollWidth>e.clientWidth+1)}}"); await pg.screenshot(path=O + "set.png")
        check("按了在同一張卡片裡換一頁：「印在影片上」、五個開關全開、最下面「完成」", r["n"] == 1 and r["t"] == ["印在影片上"] and r["rows"] == [[x, "true"] for x in ("軌跡線", "距離、球速、起飛角", "球場、第幾洞", "日期時間", "最後的總表")] and r["btn"] == "完成" and r["fs"] >= 20 and r["in"] and not r["cut"], r); await pg.locator(".vs-pset .sw-lok").click(); await pg.wait_for_timeout(150); check("「完成」回到存檔卡片", await pg.locator(".vs-row").first.is_visible() and not await pg.locator(".vs-prow").first.is_visible())
        f0, T0, R0, I0 = await save(pg, "tj"); check("預設全開：軌跡線、數字、洞號、日期、總表都有", all(has(T0, v) for v in ALL.values()) and I0["ball"] > 0 and I0["num"] > 0 and I0["tbl"] > 2, (sorted(T0)[:20], I0))
        if REF:
            b2, p2 = await start(REF); await card(p2); f1, T1, R1, I1 = await save(p2, "tj"); check("預設全開：畫的字和改之前完全一樣，總表一樣長", T1 == T0 and abs(I1["tbl"] - I0["tbl"]) < 0.3, (T0 ^ T1, I0["tbl"], I1["tbl"])); X, Y = frames(f0)[-3], frames(f1)[-3]; d = np.abs(X - Y).max(); check("最後一格（總表）和改之前逐點相同（壓縮誤差內）", d < 40, int(d)); await b2.close()
        A0 = frames(f0); keep = {}
        for k in ("line", "num", "loc", "when", "tbl"):
            await card(pg); await pg.locator(".vs-gear").click(); await pg.locator(f".vs-prow[data-k={k}]").click()
            if k == "num": await pg.wait_for_timeout(250); await pg.screenshot(path=O + "set_off.png")
            await pg.locator(".vs-pset .sw-lok").click(); f, T, R, I = await save(pg, "tj"); keep[k] = f; off = {x: not has(T, v) for x, v in ALL.items()}; off["line"] = I["ball"] == 0
            if k == "tbl": ok = off["tbl"] and I["tbl"] == 0
            else: ok = off[k]
            check(f"關掉「{k}」：只有那一塊不見", ok and not any(v for x, v in off.items() if x != k), (off, I.get("tbl")))
            F = frames(f)
            if k in ("loc", "when", "num"): bx = {"num": (slice(10, 110), slice(10, 350)), "loc": (slice(575, 607), slice(15, 200)), "when": (slice(604, 628), slice(15, 200))}[k]; m = min(len(F), len(A0)) - 1; q = [np.abs(F[i][bx] - A0[i][bx]).mean() for i in range(int(m * 0.35), int(m * 0.5))]; check(f"關掉「{k}」：影片那一塊的像素真的變了", max(q) > 4, [round(x, 1) for x in q])
            await card(pg); await pg.locator(".vs-gear").click(); await pg.locator(f".vs-prow[data-k={k}]").click(); await pg.locator(".vs-pset .sw-lok").click(); await pg.locator(".sw-lmodal .sw-lno").click(); await pg.locator(".sw-lsel").click()
        # 全關、重新載入、只有揮桿／原始檔案不受影響
        await card(pg); fc0, _, r0, _ = await save(pg, "cut"); await card(pg); await pg.locator(".vs-gear").click()
        for k in ("line", "num", "loc", "when", "tbl"): await pg.locator(f".vs-prow[data-k={k}]").click()
        await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(600); await card(pg); await pg.locator(".vs-gear").click(); r = await pg.evaluate("()=>[...document.querySelectorAll('.vs-prow')].map(e=>e.getAttribute('aria-checked'))"); check("重新載入：設定還在", r == ["false"] * 5, r); await pg.locator(".vs-pset .sw-lok").click()
        f, T, R, I = await save(pg, "tj"); check("全關：一個字都不印、沒有線、沒有總表", not T and I["ball"] == 0 and I["tbl"] == 0, (T, I)); await card(pg); fc1, _, r1, _ = await save(pg, "cut")
        vh = lambda f: hashlib.md5(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-c", "copy", "-map", "0:v", "-f", "h264", "-"], capture_output=True).stdout).hexdigest(); check("「只有揮桿」：什麼都不印、不重新壓縮，設定怎麼改都一樣", r0 == 0 and r1 == 0 and vh(fc0) == vh(fc1))
        await pg.evaluate("()=>localStorage.setItem('mi-save-print','{壞掉')"); await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(600); await card(pg); await pg.locator(".vs-gear").click(); r = await pg.evaluate("()=>[...document.querySelectorAll('.vs-prow')].map(e=>e.getAttribute('aria-checked'))"); check("讀壞了：當全開", r == ["true"] * 5, r); await pg.locator(".vs-pset .sw-lok").click(); await pg.locator(".sw-lmodal .sw-lno").click(); await pg.locator(".sw-lsel").click()
        await pg.evaluate("async()=>{const L=window.__swing.lib,a=(await L.list())[0];window.__k=await L.meta(a.id);await L.patch(a.id,{n:0,sw:[]})}"); await pg.locator(".sw-lback").click(); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(600); await card(pg); check("只有「原始檔案」一列：沒有齒輪", not await pg.locator(".vs-gear").count() and await pg.locator(".vs-row").count() == 1); await pg.locator(".sw-lmodal .sw-lno").click(); await pg.locator(".sw-lsel").click(); await pg.evaluate("()=>window.__swing.lib.patch(window.__k.id,{n:2,sw:window.__k.sw})")
        await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-rsave").wait_for(); await pg.wait_for_timeout(1500); await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); check("從回看打開的存檔卡片也有齒輪", await pg.locator(".vs-gear").count() == 1); await pg.screenshot(path=O + "review.png"); check("沒有程式錯誤", not pg.errs, pg.errs); await b.close()
    print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); sys.exit(1 if fails else 0)
asyncio.run(main())
