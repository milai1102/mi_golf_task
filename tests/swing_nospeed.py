"""影片上寫的數字（使用者 2026-12-27、12-31）：python3 tests/swing_nospeed.py [dark|light] [寬度]（約 4 分鐘，用 Chrome；影片用 tests/fixtures/swing_two.mp4）
先在專案根目錄開 http.server（SWING_PORT，預設 8765）。截圖在 /tmp/swing_nospeed_*。
① 平常：回看、存出去的影片、片尾總表都只有「約 N 碼」，沒有球速、起飛角；沒有洞號的寫「第 N 桿」。
② 有洞號：影片和總表寫球場、第幾洞，不寫第幾桿，同一洞的桿排在同一列。
③ 之前選過單位（mi-spd）也不寫；CFG.spd 打開（設定裡現在沒有）：第 1 桿量得到寫出來；第 2 桿 fl.nv 寫「—」，單位也不寫。字不能截斷、換行。"""
import asyncio, os, re, subprocess, sys
from playwright.async_api import async_playwright
A = sys.argv[1:]; TH = "dark" if "dark" in A else "light"; W = next((int(a) for a in A if re.fullmatch(r"[23]\d\d", a)), 393); O = f"/tmp/swing_nospeed_{TH}{W}_"; HERE = os.path.dirname(os.path.abspath(__file__)); fails = []; PORT = os.environ.get("SWING_PORT", "8765"); DEMO = os.path.join(HERE, "fixtures", "swing_two.mp4")
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"), flush=True)
    if not c: fails.append(n)
HOOK = """(()=>{const C=HTMLCanvasElement.prototype.captureStream;HTMLCanvasElement.prototype.captureStream=function(f){window.__cv=this;return C.call(this,f)};window.__txt=[];const F=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(t){if(this.canvas===window.__cv)window.__txt.push(String(t));return F.apply(this,arguments)}})()"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, color_scheme=TH, has_touch=True, accept_downloads=True); pg = await ctx.new_page(); errs = []; dls = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("download", lambda d: dls.append(d)); await pg.add_init_script(HOOK)
        await pg.goto(f"http://127.0.0.1:{PORT}/reports/swing.html"); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t);localStorage.setItem('mi-spd','mph')}", TH); await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.set_input_files(".sw-impin", DEMO)
        for _ in range(600):
            await pg.wait_for_timeout(300); a = await pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>[m.chk,m.n])")
            if a and a[0][0] == 1: break
        await pg.evaluate("""async()=>{const L=window.__swing.lib,a=(await L.list())[0],M=await L.meta(a.id),S=(M.sw||M.det.D.swings.map(s=>({t0:s.t0,t1:s.t1,addr:s.keys.addr,top:s.keys.top,hit:s.keys.hit,fin:s.keys.fin,chip:s.chip,box:s.box})));const pts=h=>{const o=[];for(let i=0;i<=20;i++){const f=i/20;o.push({t:h+0.05+f*0.9,x:0.55+0.2*f,y:0.8-0.4*Math.sin(f*Math.PI),e:f>0.3?1:0,d:146*f})}return o};
          await L.patch(a.id,{alb:0,saved:0,note:'',tj:S.map((s,i)=>({hit:+s.hit.toFixed(3),ad:s.addr==null?null:+s.addr.toFixed(3),vr:SWING.TJV,msg:'',tj:{done:true,trust:i%2?'prior':'meas',nv:i%2?'常態':'',method:'far',v:56,th:12,yd:160,land:+(s.hit+0.95).toFixed(2)},ball:{tj:true,pts:pts(s.hit),src:'tj',gnd:null,q:{fl:{tg:1,carry:146.3,v:56.2,th:12.4,nv:i%2}}}}))})}""")
        await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(700); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-ibar").first.wait_for(state="attached"); await pg.wait_for_timeout(1500)
        BAR = "()=>{const b=document.querySelector('.sw-ibar'),c=[...b.querySelectorAll('.sw-bc')].filter(e=>e.getClientRects().length);return {vis:getComputedStyle(b).visibility,t:c.map(e=>e.innerText.replace(/\\s+/g,' ').trim()),cut:c.some(e=>[...e.querySelectorAll('b,small')].some(x=>x.scrollWidth>x.clientWidth+1)),lines:c.map(e=>e.querySelector('b').getBoundingClientRect().height),w:b.getBoundingClientRect().right}}"
        async def rev(k, tag):
            await pg.evaluate("k=>{const L=[...document.querySelectorAll('.sw-list button')].filter(b=>/^\\d/.test(b.textContent.trim()));L[k].click()}", k); await pg.wait_for_timeout(700)
            await pg.evaluate("()=>{const v=document.querySelector('.sw-stage video');if(v.paused)document.querySelector('.sw-play,.sw-tplay,.sw-tbar button:nth-child(3)').click()}")
            await pg.wait_for_function("k=>{const s=window.__swing.items.filter(x=>!x.whole)[k].s,v=document.querySelector('.sw-stage video');return !document.querySelector('.sw-ibar').classList.contains('pre')&&v.currentTime>s.keys.hit+1.05}", arg=k, timeout=60000, polling=50); await pg.evaluate("()=>document.querySelector('.sw-stage video').pause()"); await pg.wait_for_timeout(300)
            r = await pg.evaluate(BAR); await pg.screenshot(path=O + f"{tag}{k + 1}.png"); r["t"] = [x.replace(" ", "") for x in r["t"]]; check("　沒有截斷、一行", not r["cut"] and len(set(round(x) for x in r["lines"])) == 1 and r["w"] <= W, r); return r
        async def again(): await pg.reload(); await pg.wait_for_timeout(600); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(700); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-ibar").first.wait_for(state="attached"); await pg.wait_for_timeout(1500)
        async def save(tag):
            n = len(dls); await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(400); await pg.evaluate("()=>{window.__txt=[]}"); await pg.locator(".sw-lmodal [data-k=tj]").click()
            for _ in range(500):
                await pg.wait_for_timeout(200)
                if len(dls) > n: break
                q = pg.locator(".sw-stage button", has_text="存入相簿")
                if await q.count() and await q.first.is_visible(): await q.first.click(); await pg.wait_for_timeout(1500)
            f = O + tag + ".mp4"; await dls[-1].save_as(f); T = await pg.evaluate("()=>window.__txt"); i = T.index("約（碼）"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.3", "-i", f, "-frames:v", "1", O + tag + "_table.png"]); j = T.index("相機影像估算", i); return T[:i], T[i + 1:j]
        BAD = re.compile("球速|起飛角|m/s|mph|°")
        for k in (0, 1): r = await rev(k, "bar"); check(f"① 回看第 {k + 1} 桿：只有「約 160 碼」", r["vis"] == "visible" and r["t"] == ["約160碼"], r)
        V, R = await save("plain"); check("① 影片上：約、160、碼、第 1 桿，沒有球速和起飛角", {"約", "160", "碼", "第 1 桿", "第 2 桿"} <= set(V) and not any(BAD.search(t) for t in V + R), sorted(set(V))[:30]); check("① 總表：第幾桿、碼數", R[:4] == ["第 1 桿", "160", "第 2 桿", "160"], R)
        await pg.evaluate("async()=>{const L=window.__swing.lib,a=(await L.list())[0];await L.patch(a.id,{loc:'南寶 B 第 5 洞・開球區',saved:0})}"); await again(); V, R = await save("hole"); check("② 影片上：南寶 B 第 5 洞，不寫第幾桿", "南寶 B 第 5 洞" in V and "南寶 B" in V and not any(re.search(r"第 \d+ 桿", t) for t in V + R), sorted(set(V))[:30]); check("② 總表：同一洞的桿在同一列（四桿一列）", R[0] == "第 5 洞" and R[1:4] == ["160", "・", "160"] and R.count("第 5 洞") == 1, R)
        await pg.evaluate("async()=>{const L=window.__swing.lib,a=(await L.list())[0];await L.patch(a.id,{loc:'礁溪',saved:0})}"); await again(); V, R = await save("course"); check("② 只知道球場：影片上只有「礁溪」，總表上面寫礁溪、一桿一列", "礁溪" in V and not any("洞" in t for t in V + R) and R[0] == "第 1 桿", (sorted(set(V))[:30], R))
        await pg.evaluate("async()=>{const L=window.__swing.lib,a=(await L.list())[0];await L.patch(a.id,{loc:'礁溪 第 15 洞・剩 64 碼',saved:0})}"); await again(); V, R = await save("old"); check("② 以前錄的、不在發球台旁邊：不寫洞號，只寫「礁溪」", "礁溪" in V and not any("洞" in t for t in V + R), sorted(set(V))[:30])
        await pg.evaluate("async()=>{localStorage.setItem('mi-spd','m/s');localStorage.setItem('__swing_cfg',JSON.stringify({spd:true}));const L=window.__swing.lib,a=(await L.list())[0];await L.patch(a.id,{loc:null,saved:0})}"); await again()
        for k in (0, 1): r = await rev(k, "spd"); check(f"③ 打開球速，回看第 {k + 1} 桿", r["t"] == (["飛行距離約160碼", "球速—", "起飛角—"] if k else ["飛行距離約160碼", "球速56m/s", "起飛角12°"]), r)
        V, R = await save("speed"); check("③ 影片上有球速和起飛角", "球速 56 m/s　起飛角 12°" in V and "球速 —　起飛角 —" in V, sorted(set(V))[:30]); check("③ 總表：第 2 桿「160、—、—」", R[:8] == ["第 1 桿", "160", "56", "12°", "第 2 桿", "160", "—", "—"], R)
        check("沒有程式錯誤", not errs, errs); await b.close()
    print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); sys.exit(1 if fails else 0)
asyncio.run(main())
