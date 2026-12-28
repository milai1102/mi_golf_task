"""球速量不準的那一桿不寫球速、起飛角（使用者 2026-12-27）：python3 tests/swing_nospeed.py [dark|light] [寬度]（約 2 分鐘，用 Chrome；影片用網站的範例影片）
先在專案根目錄開 http.server（SWING_PORT，預設 8765）。截圖在 /tmp/swing_nospeed_*。
第 1 桿量得到、第 2 桿 fl.nv：回看的資訊列、存出去的影片（畫布上的字）、片尾總表三個地方都要一樣——第 2 桿距離寫「約 160」、球速和起飛角寫「—」，單位也不寫；第 1 桿照舊。字不能截斷、換行。"""
import asyncio, os, re, subprocess, sys
from playwright.async_api import async_playwright
A = sys.argv[1:]; TH = "dark" if "dark" in A else "light"; W = next((int(a) for a in A if re.fullmatch(r"[23]\d\d", a)), 393); O = f"/tmp/swing_nospeed_{TH}{W}_"; HERE = os.path.dirname(os.path.abspath(__file__)); fails = []; PORT = os.environ.get("SWING_PORT", "8765"); DEMO = os.path.join(HERE, "..", "reports", "demo", "swing_demo.mp4")
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"), flush=True)
    if not c: fails.append(n)
HOOK = """(()=>{const C=HTMLCanvasElement.prototype.captureStream;HTMLCanvasElement.prototype.captureStream=function(f){window.__cv=this;return C.call(this,f)};window.__txt=[];const F=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(t){if(this.canvas===window.__cv)window.__txt.push(String(t));return F.apply(this,arguments)}})()"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, color_scheme=TH, has_touch=True, accept_downloads=True); pg = await ctx.new_page(); errs = []; dls = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("download", lambda d: dls.append(d)); await pg.add_init_script(HOOK)
        await pg.goto(f"http://127.0.0.1:{PORT}/reports/swing.html"); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t)}", TH); await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.set_input_files(".sw-impin", DEMO)
        for _ in range(600):
            await pg.wait_for_timeout(300); a = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>[m.chk,m.n])")
            if a and a[0][0] == 1: break
        await pg.evaluate("""async()=>{const L=window.__swing.lib,a=(await L.list())[0],M=await L.meta(a.id),S=(M.sw||M.det.D.swings.map(s=>({t0:s.t0,t1:s.t1,addr:s.keys.addr,top:s.keys.top,hit:s.keys.hit,fin:s.keys.fin,chip:s.chip,box:s.box})));const pts=h=>{const o=[];for(let i=0;i<=20;i++){const f=i/20;o.push({t:h+0.05+f*0.9,x:0.55+0.2*f,y:0.8-0.4*Math.sin(f*Math.PI),e:f>0.3?1:0,d:146*f})}return o};
          await L.patch(a.id,{alb:0,saved:0,note:'',tj:S.map((s,i)=>({hit:+s.hit.toFixed(3),ad:s.addr==null?null:+s.addr.toFixed(3),vr:SWING.TJV,msg:'',tj:{done:true,trust:i%2?'prior':'meas',nv:i%2?'常態':'',method:'far',v:56,th:12,yd:160,land:+(s.hit+0.95).toFixed(2)},ball:{tj:true,pts:pts(s.hit),src:'tj',gnd:null,q:{fl:{tg:1,carry:146.3,v:56.2,th:12.4,nv:i%2}}}}))})}""")
        await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(700); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-ibar").first.wait_for(state="attached"); await pg.wait_for_timeout(1500)
        BAR = "()=>{const b=document.querySelector('.sw-ibar'),c=[...b.querySelectorAll('.sw-bc')].filter(e=>e.getClientRects().length);return {vis:getComputedStyle(b).visibility,t:c.map(e=>e.innerText.replace(/\\s+/g,' ').trim()),cut:c.some(e=>[...e.querySelectorAll('b,small')].some(x=>x.scrollWidth>x.clientWidth+1)),lines:c.map(e=>e.querySelector('b').getBoundingClientRect().height),w:b.getBoundingClientRect().right}}"
        for k in (0, 1):
            await pg.evaluate("k=>{const L=[...document.querySelectorAll('.sw-list button')].filter(b=>/^\\d/.test(b.textContent.trim()));L[k].click()}", k); await pg.wait_for_timeout(700)
            await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');if(v.paused)document.querySelector('.sw-play,.sw-tplay,.sw-tbar button:nth-child(3)').click()}")
            await pg.wait_for_function("k=>{const s=window.__swing.items.filter(x=>!x.whole)[k].s,v=document.querySelector('.sw-stage video');return !document.querySelector('.sw-ibar').classList.contains('pre')&&v.currentTime>s.keys.hit+1.05}", arg=k, timeout=60000, polling=50); await pg.evaluate("()=>document.querySelector('.sw-stage video').pause()"); await pg.wait_for_timeout(300)
            r = await pg.evaluate(BAR); await pg.screenshot(path=O + f"bar{k + 1}.png"); t = [x.replace(" ", "") for x in r["t"]]
            check(f"回看第 {k + 1} 桿：" + ("距離寫「約」、球速和起飛角「—」" if k else "三個數字都有"), r["vis"] == "visible" and t[-3:] == (["飛行距離約160碼", "球速—", "起飛角—"] if k else ["飛行距離160碼", "球速56m/s", "起飛角12°"]), r)
            check("　沒有截斷、一行", not r["cut"] and len(set(round(x) for x in r["lines"])) == 1 and r["w"] <= W, r)
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(400); await pg.evaluate("()=>{window.__txt=[]}"); await pg.locator(".sw-lmodal [data-k=tj]").click()
        for _ in range(500):
            await pg.wait_for_timeout(200)
            if dls: break
            q = pg.locator(".sw-stage button", has_text="存入相簿")
            if await q.count() and await q.first.is_visible(): await q.first.click(); await pg.wait_for_timeout(1500)
        f = O + "out.mp4"; await dls[-1].save_as(f); T = await pg.evaluate("()=>window.__txt"); i = T.index("飛行距離（碼）"); hd = T[i - 1:i + 3]; rows = [T[i + 3 + 4 * j:i + 7 + 4 * j] for j in range(2)]
        check("片尾總表：第 2 桿「約 160、—、—」", rows == [["1", "160", "56", "12°"], ["2", "約 160", "—", "—"]], (hd, rows)); check("存出去的影片：第 2 桿也寫「約」", "約 160" in T[:i] and "56" in T[:i], T[:i][-20:])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.3", "-i", f, "-frames:v", "1", O + "table.png"]); check("沒有程式錯誤", not errs, errs); await b.close()
    print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); sys.exit(1 if fails else 0)
asyncio.run(main())
