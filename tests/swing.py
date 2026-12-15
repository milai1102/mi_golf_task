# 揮桿頁：選影片 → 找出每一次完整的揮桿 → 回看（關鍵畫面、慢動作、逐格、滾輪細調）→ 存檔
# 用法：swing.py [dark|light] [寬度] [影片檔 預期桿數 [第二段影片]]
#   不給影片：只測「找揮桿」的算法（用合成的雙手高度曲線）和空白畫面。
#   給影片（Playwright 的 Chromium 不能播 iPhone 的 HEVC，先轉檔：ffmpeg -i IMG.mov -vf scale=540:-2 -an -c:v libvpx-vp9 -b:v 1800k -r 30 out.webm）：
#   整個流程實際跑一次。測試影片放 data/swing/（不進版控）。截圖在 /tmp/golf_tests/swing_*
import asyncio, json, math, sys, os
from playwright.async_api import async_playwright
SCH = sys.argv[1] if len(sys.argv) > 1 else "dark"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
VID = sys.argv[3] if len(sys.argv) > 3 else None; WANT = int(sys.argv[4]) if len(sys.argv) > 4 else None; VID2 = sys.argv[5] if len(sys.argv) > 5 else None
os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/swing_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)

def series(parts, hz=30):
    """parts: [(秒數, 起點高度, 終點高度)]，回傳 [{t,h,x}]；加一點固定的抖動，像真的骨架"""
    out, t = [], 0.0
    for dur, a, b in parts:
        n = max(1, round(dur * hz))
        for i in range(n):
            f = i / n; f = f * f * (3 - 2 * f)
            out.append({"t": round(t, 3), "h": a + (b - a) * f + 0.01 * math.sin(t * 37), "x": 0.3 * (a + (b - a) * f) + 0.01 * math.cos(t * 29)}); t += 1 / hz
    return out
ADDR, TOP, FIN = 0.0, 1.25, 1.2
full = lambda: [(2.0, ADDR, ADDR), (0.9, ADDR, TOP), (0.3, TOP, -0.05), (0.45, -0.05, FIN), (1.2, FIN, FIN), (1.0, FIN, ADDR)]
CASES = [
    ("一次完整的揮桿", full(), 1),
    ("連續三次完整的揮桿（每次都先站好）", full() * 3, 3),
    ("只有晃桿（手沒有舉過腰）", [(2, 0, 0)] + [(0.4, 0, 0.3), (0.4, 0.3, 0)] * 5 + [(2, 0, 0)], 0),
    ("半揮桿／劈起桿（手只到胸口，送桿有停住）：算一桿", [(2, 0, 0), (0.7, 0, 0.6), (0.3, 0.6, 0), (0.4, 0, 0.6), (1, 0.6, 0.6), (1, 0.6, 0)], 1),
    ("切球（手只到腰，送桿有停住）：算一桿", [(2, 0, 0), (0.5, 0, 0.4), (0.25, 0.4, -0.05), (0.3, -0.05, 0.45), (1, 0.45, 0.45), (1, 0.45, 0), (1, 0, 0)], 1),
    ("連續三次切球", ([(2, 0, 0), (0.5, 0, 0.4), (0.25, 0.4, -0.05), (0.3, -0.05, 0.45), (1, 0.45, 0.45), (1, 0.45, 0)]) * 3 + [(1, 0, 0)], 3),
    ("沒有站好、連續來回揮的練習", [(0.3, 0.2, 1.2), (0.35, 1.2, 0), (0.4, 0, 1.2), (0.5, 1.2, 0)] * 4, 0),
    ("舉手伸展（沒有揮下來）", [(2, 0, 0), (1.0, 0, 1.4), (2.0, 1.4, 1.4), (1.5, 1.4, 0), (2, 0, 0)], 0),
    ("上桿到頂點就放下來（沒有收桿）", [(2, 0, 0), (0.9, 0, 1.25), (1.5, 1.25, 0), (2, 0, 0)], 0),
    ("先晃桿再打一桿，接著一次半揮桿（送桿沒停住，不算）", [(1, 0, 0)] + [(0.3, 0, 0.25), (0.3, 0.25, 0)] * 2 + full() + [(2, 0, 0), (0.7, 0, 0.55), (0.3, 0.55, 0), (0.4, 0, 0.5), (0.3, 0.5, 0), (1, 0, 0)], 1),
]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        ctx = await b.new_context(viewport={"width": W, "height": 740}, device_scale_factor=2, color_scheme=SCH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto("http://localhost:8765/reports/swing.html"); await pg.wait_for_timeout(400)
        check("空白畫面有「選影片」「開相機錄」「瀏覽影片」和不上傳的說明", await pg.locator(".sw-pick.need").count() == 2 and await pg.locator(".sw-pcam").count() == 1 and "不會上傳" in await pg.locator(".sw-note").text_content())
        dz = await pg.evaluate("()=>{const n=document.querySelector('.sw-start .sw-note'),c=document.querySelector('.sw-dcard'),r=c&&c.getBoundingClientRect();return {note:!!n,card:!!c,fit:!!r&&r.left>=0&&r.right<=innerWidth,ver:c?c.querySelector('.sw-ver').textContent:'',copy:(()=>{const k=document.querySelector('.sw-dcard .sw-dkc');return k&&!k.hidden?'link':getComputedStyle(document.querySelector('.sw-dcard .sw-dbg')).display})(),tests:document.querySelectorAll('.sw-dcard .sw-ctest,.sw-dcard .sw-camq').length===0,files:window.__swing.dbgFiles().length}}")
        check("不上傳的說明在兩顆大按鍵下面；最下面是「除錯模式」卡片（寫版本），預設關、關著只有一排、標題列裡有「複製紀錄」小字（使用者 2026-12-12 18:48、2026-12-14 02:30）、沒有相機測試和畫質切換（2026-12-15 拿掉）、沒有多的檔", dz["note"] and dz["card"] and dz["fit"] and dz["ver"].startswith("v") and dz["copy"] != "none" and dz["tests"] and dz["files"] == 0, str(dz))
        await pg.locator(".sw-dsw").click(); dz = await pg.evaluate("()=>({on:localStorage.getItem('mi-swing-debug'),copy:(()=>{const k=document.querySelector('.sw-dcard .sw-dkc');return k&&!k.hidden?'link':'none'})(),f:window.__swing.dbgFiles().map(x=>x.name+':'+x.type)})")
        check("打開除錯模式：記在這台裝置、「複製紀錄」還在標題列、存檔不帶除錯紀錄檔（使用者 2026-12-14 02:00：用複製就好）", dz["on"] == "1" and dz["copy"] != "none" and len(dz["f"]) == 0, str(dz))
        await pg.locator(".sw-dsw").click(); check("再按一次關掉", await pg.evaluate("()=>localStorage.getItem('mi-swing-debug')") is None)
        tabs = await pg.evaluate("()=>[...document.querySelectorAll('#ptabs a')].map(a=>a.textContent)")
        check("頁籤有「錄影」", "錄影" in tabs, tabs)
        fit = await pg.evaluate("()=>{const n=document.getElementById('ptabs');return n.scrollWidth<=n.clientWidth+1 && [...n.children].every(a=>a.scrollWidth<=a.clientWidth+1)}")
        check("頁籤沒有被截斷", fit)
        await pg.screenshot(path=O + "empty.png")
        # 球的軌跡（純計算）：靜止背景上一顆往上飛、越來越慢的小亮點 → 找得到而且是平滑的線；沒有球、橫著跑的車、人佔滿畫面 → 不畫
        bt = await pg.evaluate("""()=>{const W=160,H=284,N=W*H,bg=new Uint8Array(N);for(let p=0;p<N;p++)bg[p]=90+((p*7919)%23);
          const mk=(fn)=>{const F=[],ts=[];for(let i=0;i<40;i++){const g=bg.slice();const q=fn(i);if(q){const x=Math.round(q[0]),y=Math.round(q[1]);for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++){const xx=x+a,yy=y+b;if(xx>=0&&yy>=0&&xx<W&&yy<H)g[yy*W+xx]=250;}}F.push(g);ts.push(i/30);}return [F,ts];};
          const box=[0.05,0.4,0.2,0.75],run=(fn,bx)=>{const [F,ts]=mk(fn);return SWING.ballTrack(F,W,H,ts,0.2,bx||box);};
          const up=i=>i<6?null:[100+(i-6)*0.8,200-190*(1-Math.exp(-(i-6)/9))],r=run(up);let dev=0;if(r){const P=r.pts.filter(q=>!q.e);for(let k=1;k<P.length-1;k++){const ax=P[k].x-P[k-1].x,ay=P[k].y-P[k-1].y,bx2=P[k+1].x-P[k].x,by2=P[k+1].y-P[k].y,c=(ax*bx2+ay*by2)/((Math.hypot(ax,ay)*Math.hypot(bx2,by2))||1);dev=Math.max(dev,Math.acos(Math.min(1,c))*180/Math.PI);}}
          const bad=fn=>{const z=run(fn);return z?(z.pts.length?'畫了':z.bad):'沒找到';};
          const arc=i=>i<6?null:[100+(i-6)*1.2,205-12*(i-6)+0.3*(i-6)*(i-6)],ra=run(arc),E=ra?ra.pts.filter(q=>q.e):[];
          return {land:{down:ra&&ra.down,est:E.length,endY:E.length?E[E.length-1].y:null,mono:E.every((q,k)=>k==0||q.y>=E[k-1].y-1e-6),t:E.every((q,k)=>k==0||q.t>E[k-1].t)},upOnlyEst:r?r.pts.filter(q=>q.e).length:-1,found:!!r&&r.pts.length>0,q:r&&r.q,flat:bad(i=>i<6?null:[70+(i-6)*2.6,205-(i-6)*0.8]),bendUp:bad(i=>i<6?null:[70+(i-6)*2.2,205-0.22*(i-6)*(i-6)]),zig:bad(i=>i<6?null:[100+(i-6)*0.8+((i%4)<2?3:-3),200-190*(1-Math.exp(-(i-6)/9))]),n:r&&r.n,o:r&&r.o,dev,none:run(()=>null),car:run(i=>[20+i*3,120]),close:run(up,[0,1,0.02,0.98])};}""")
        check("球的軌跡：往上飛的小亮點找得到，起點延伸到地面", bt["found"] and bt["n"] >= 8 and bt["o"] is not None, bt)
        check("球的軌跡是平滑的線（量到的那一段，相鄰兩段方向差 3° 以內）", bt["found"] and bt["dev"] < 3, bt["dev"])
        check("不合理的軌跡不畫：很平的、往上彎的、歪歪扭扭的（使用者 2026-12-08：不是拋物線就不要）", all(bt[k] != "畫了" for k in ("flat", "bendUp", "zig")), (bt["flat"], bt["bendUp"], bt["zig"], bt["q"]))
        sd = await pg.evaluate("()=>{const B=s=>{const u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i)&255;return u;};const mv=new Uint8Array(40);mv.set(B('mvhd'),4);const sec=Math.round(Date.UTC(2026,10,30,2,15,0)/1000)+2082844800;mv[12]=(sec>>>24)&255;mv[13]=(sec>>>16)&255;mv[14]=(sec>>>8)&255;mv[15]=sec&255;return {apple:SWING.shotDate(B('xxxxcom.apple.quicktime.creationdate\\x00data\\x00\\x002026-12-08T17:30:12+0800')),mvhd:SWING.shotDate(mv),none:SWING.shotDate(new Uint8Array(40)),want:[Date.UTC(2026,11,8,9,30,12),Date.UTC(2026,10,30,2,15,0)]}}")
        check("拍攝時間：讀 iPhone 寫的時間（含時區）、沒有就讀 mvhd、都沒有就不寫（使用者 2026-12-09：存出去的影片左下角打上日期時間）", sd["apple"] == sd["want"][0] and sd["mvhd"] == sd["want"][1] and sd["none"] is None, sd)
        check("看得到往下掉的球：線接著算到落地（算的那一段一路往下、時間往後）（只看到往上的改用球飛行模型，配不好就不補，見實拍測試）", bt["land"]["down"] >= 5 and bt["land"]["est"] > 0 and bt["land"]["mono"] and bt["land"]["t"], (bt["land"], bt["upOnlyEst"]))
        check("沒有球、橫著跑的東西、人佔滿畫面：不畫", bt["none"] is None and bt["car"] is None and bt["close"] is None, (bt["none"], bt["car"], bt["close"]))
        for name, parts, want in CASES:
            r = await pg.evaluate("([s])=>{const D=SWING.detect(s, s[s.length-1].t+0.5);return {n:D.swings.length,k:D.swings.map(x=>x.keys),t:D.swings.map(x=>[x.t0,x.t1]),rej:D.rejected}}", [series(parts)])
            check(f"合成曲線：{name} → {want} 桿", r["n"] == want, r)
            if want == 1 and name.startswith("一次"):
                k = r["k"][0]; check("　關鍵時間點的順序：站姿 < 起桿 < 頂點 < 擊球 < 收桿", k["addr"] < k["take"] < k["top"] < k["hit"] < k["fin"], k)
                check("　頂點、擊球的時間誤差在 0.1 秒內（實際 2.9、3.2 秒）", abs(k["top"] - 2.9) < 0.1 and abs(k["hit"] - 3.2) < 0.1, k)
                check("　片段以擊球為準：擊球前 1.8 秒開始，擊球後全揮留到 5 秒、切球 2.5 秒（影片不夠長就到結尾）", abs(k["hit"] - r["t"][0][0] - 1.8) < 0.15 and 1.4 < r["t"][0][1] - k["hit"] < 5.15, (r["t"], k))
        # 白話建議：只有「有出處的範圍」才下結論
        A = lambda m, st=None, bm=None: pg.evaluate("([m,st,bm])=>{const a=SWING.advise(m,st||{},bm,'B1',null);return {it:a.items.map(x=>[x.lv,x.key,x.t]),cmp:a.cmp,own:a.own,say:SWING.adviceText(a)}}", [m, st, bm])
        base = {"spine": 40, "shW": 0.1, "topHands": 0.5, "rise": 2, "knee": 20, "headHit": 0.05}
        r = await A(base); check("建議：前傾 40°、雙手過肩、沒有起身 → 三項都是 ✓", [x[0] for x in r["it"]] == ["ok"] * 3, r)
        r = await A({**base, "spine": 14}, {"spine": {"mean": 15, "n": 6, "min": 13, "max": 19, "sd": 2}}); check("建議：前傾 14° →「站姿偏直」排第一，講出自己的角度和一般選手的範圍", r["it"][0][:2] == ["warn", "addr"] and "14 度" in r["say"] and "35 到 45 度" in r["say"] and "6 桿" in r["say"], r)
        r = await A({**base, "spine": 56}); check("建議：前傾 56° →「站姿偏彎」", r["it"][0][2] == "站姿偏彎", r)
        r = await A({**base, "topHands": -0.1}); check("建議：頂點雙手沒有過肩 →「上桿偏短」", r["it"][0][:3] == ["warn", "top", "上桿偏短"], r)
        r = await A({**base, "rise": 13}); check("建議：擊球時上身挺起 13° →「擊球時起身」", r["it"][0][:3] == ["warn", "hit", "擊球時起身"], r)
        r = await A({**base, "trailElbow": 112, "trailSide": "r"}); check("建議：頂點後手肘彎 112° →「頂點後手肘折太多」，講出職業選手的範圍", r["it"][0][:3] == ["warn", "top", "頂點後手肘折太多"] and "55 到 85 度" in r["say"], r)
        r = await A({**base, "trailElbow": 92}); check("建議：後手肘 92° 只說偏多一點，不當成警告", not any(x[0] == "warn" for x in r["it"]) and any(x[0] == "info" for x in r["it"]), r)
        r = await A({**base, "trailElbow": 106}, {"trailElbow": {"mean": 90, "n": 6, "min": 78, "max": 106, "sd": 10}}); check("建議：後手肘看這段影片的平均（平均 90°，單一桿 106° 不警告）", not any(x[0] == "warn" for x in r["it"]), r)
        r = await A({**base, "trailElbow": 143}, {"trailElbow": {"mean": 140, "n": 7, "min": 110, "max": 157, "sd": 14}}); check("建議：後手肘量到 143°、這段平均 140°（超過合理範圍，多半是斜角拍的）→ 不說（使用者 2026-12-09）", not any("手肘" in x[2] for x in r["it"]), r)
        r = await A({**base, "trailElbow": 118}, {"trailElbow": {"mean": 112, "n": 5, "min": 104, "max": 120, "sd": 6}}); check("建議：後手肘平均 112°（合理範圍內、超過 100°）→ 照樣提醒折太多", any(x[0] == "warn" and "手肘" in x[2] for x in r["it"]), r)
        r = await A({**base, "finHands": 0.4}); check("建議：收桿雙手高過鼻子 0.4 身 →「收桿雙手太高」", r["it"][0][:3] == ["warn", "fin", "收桿雙手太高"], r)
        r = await A({**base, "finHands": 0.15}); check("建議：收桿雙手在頭旁邊 → ✓", [x[0] for x in r["it"]] == ["ok"] * 4, r)
        r = await A({**base, "trailElbow": 120}, {"trailElbow": {"mean": 112, "n": 5, "min": 61, "max": 159, "sd": 40}}); check("建議：這段影片的後手肘每一桿差太多（61–159°）→ 寫「量不準，不判斷」，不警告", not any(x[0] == "warn" for x in r["it"]) and any("量不準" in x[2] for x in r["it"]), r)
        r = await A({"spine": 30, "shW": 0.1, "miss": ["頂點的手肘", "收桿的手"]}); check("建議：關節看不清楚的項目不量，寫出哪幾項沒有量", any("看不清楚" in x[2] for x in r["it"]) and not any(x[0] == "warn" for x in r["it"]), r)
        r = await A({**base, "spine": 3, "shW": 0.9}); check("建議：正面拍的影片不判斷前傾和起身", [x[0] for x in r["it"]] == ["info", "ok"], r)
        r = await A({**base, "spine": 30}, None, {**base, "spine": 40, "topHands": 0.2}); check("建議：和右邊那一桿比，只列差得夠多的項目", r["cmp"] == ["站姿較直 10°", "頂點雙手較高 0.30 身"], r)
        if VID:
            await pg.evaluate("()=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('__swing_autobg','1')}"); await pg.reload(); await pg.wait_for_timeout(300)
            await pg.set_input_files(".sw-wrap input[type=file]", VID); await pg.locator(".sw-cf .sw-save").wait_for(timeout=20000); await pg.screenshot(path=O + "confirm.png")
            check("選完影片先問要不要分析（開始分析／重選／取消），還沒開始掃描", await pg.locator(".sw-cf button").count() == 3 and not await pg.locator(".sw-bar").count())
            await pg.locator(".sw-cf .sw-save").click(); await pg.wait_for_timeout(1500)
            await pg.screenshot(path=O + "scan.png")
            for i in range(400):
                await pg.wait_for_timeout(1000)
                if await pg.evaluate("()=>(window.__swing.items.length>0 && !document.querySelector('.sw-ov')) || !!document.querySelector('.sw-empty .sw-err')"): break
            prog = await pg.evaluate("()=>({busy:!!(window.__swing.bgBusy&&window.__swing.bgBusy()),n:window.__swing.items.length,lt:document.querySelectorAll('.sw-list .sw-lt').length,red:document.querySelectorAll('.sw-lt span.run').length,line:(document.querySelector('.sw-bgl')||{}).textContent||'',lineOn:!!document.querySelector('.sw-bgl')&&getComputedStyle(document.querySelector('.sw-bgl')).display!=='none',save:document.querySelectorAll('.sw-acts button')[3].classList.contains('wait'),cmp:document.querySelectorAll('.sw-acts button')[0].classList.contains('wait')})")
            await pg.screenshot(path=O + "progress.png")
            if prog["n"] and prog["busy"]:
                check("掃完就先給看：背景還在分析時已經進回看畫面，每一桿有兩顆燈、上面寫「分析中」，存檔和比較先擋住（使用者 2026-12-09）", prog["lt"] == prog["n"] and prog["lineOn"] and prog["line"].startswith("分析中") and prog["save"] and prog["cmp"], prog)
                await pg.locator(".sw-acts button").nth(3).click(); await pg.wait_for_timeout(300); check("分析還沒做完按存檔：不開存檔的對話框，只提醒", await pg.locator(".sw-menu").count() == 0 and "分析完" in (await pg.locator(".sw-msg").text_content() or ""))
            for i in range(600):
                if not await pg.evaluate("()=>!!(window.__swing.bgBusy&&window.__swing.bgBusy())"): break
                await pg.wait_for_timeout(1000)
            if prog["n"] and prog["busy"]:
                fin = await pg.evaluate("()=>({lt:[...document.querySelectorAll('.sw-list .sw-lt')].filter(e=>getComputedStyle(e).display!=='none').length,lineOn:!!document.querySelector('.sw-bgl')&&getComputedStyle(document.querySelector('.sw-bgl')).display!=='none',save:document.querySelectorAll('.sw-acts button')[3].classList.contains('wait'),st:window.__swing.items.filter(x=>!x.whole).map(x=>x.s.st)})")
                check("背景分析全部做完：燈號和「分析中」收起來，存檔、比較可以按，每一桿都做完", not fin["lt"] and not fin["lineOn"] and not fin["save"] and all(x["mov"] == 2 and x["ball"] == 2 for x in fin["st"]), fin)
            S = await pg.evaluate("()=>{const S=window.__swing;return {n:S.swings.length,whole:S.whole,sw:S.swings,fd:S.fd,frame:S.frame,ms:S.scanMs,samples:S.samples.length}}")
            print("　掃描", S["samples"], "格，", S["ms"], "ms；取景：", S["frame"])
            if WANT is not None: check(f"影片：找到 {WANT} 桿", S["n"] == WANT and not S["whole"], [x["keys"] for x in S["sw"]])
            check("每一桿的五個時間點順序正確", all(x["keys"]["addr"] <= x["keys"]["take"] < x["keys"]["top"] < x["keys"]["hit"] < x["keys"]["fin"] <= x["t1"] for x in S["sw"]), S["sw"])
            lens = [round(x["t1"] - x["t0"], 1) for x in S["sw"]]; print("　每一桿片段長度（秒）：", lens); check("每一桿的片段長度差不多（以擊球為準取固定長度：全揮 6.8 秒、切球 4.3 秒上下）", all(3.5 <= l <= 7.5 for l in lens) or S["n"] == 1, lens)
            check("清單的數量和找到的桿數一樣", await pg.locator(".sw-list button").count() == S["n"])
            cur = lambda: pg.evaluate("()=>window.__swing.video.currentTime")
            await pg.wait_for_timeout(600); await pg.screenshot(path=O + "player.png")
            box = await pg.evaluate("()=>{const p=document.querySelector('.sw-panel').getBoundingClientRect(),s=document.querySelector('.sw-stage').getBoundingClientRect();return {bottom:p.bottom,top:s.top,vh:innerHeight,over:[...document.querySelectorAll('.sw-panel button,.sw-stage button')].filter(b=>b.offsetParent&&b.scrollWidth>b.clientWidth+1).map(b=>b.textContent)}}")
            check("影片和所有按鈕在一個畫面內（不用捲動）", box["bottom"] <= box["vh"] + 1, box); check("按鈕的字沒有被截斷", not box["over"], box["over"])
            an0 = await pg.evaluate("()=>({on:document.querySelectorAll('.sw-acts button')[2].classList.contains('on'),keys:getComputedStyle(document.querySelector('.sw-keys')).display})"); check("一進來分析先關著（使用者 2026-12-10 12:26）：分析鍵沒亮、關鍵畫面鍵不出現", not an0["on"] and an0["keys"] == "none", an0)
            await pg.locator(".sw-acts button").nth(2).click(); await pg.wait_for_timeout(300)
            K = S["sw"][0]["keys"]; fd = S["fd"]
            for i, k in enumerate(["addr", "take", "top", "hit", "fin"]):
                await pg.locator(".sw-keys button").nth(i).click(); await pg.wait_for_timeout(350)
                t = await cur(); check(f"按關鍵畫面「{['站姿','起桿','頂點','擊球','收桿'][i]}」跳到 {K[k]:.2f} 秒並停住", abs(t - K[k]) < fd + 0.02 and await pg.evaluate("()=>window.__swing.video.paused"), t)
            await pg.locator(".sw-keys button").nth(3).click(); await pg.wait_for_timeout(300); t0 = await cur(); await pg.screenshot(path=O + "hit.png")
            await pg.keyboard.press("ArrowRight"); await pg.wait_for_timeout(300); t1 = await cur(); check("鍵盤 → 前進一格", abs((t1 - t0) - fd) < 0.012, (t0, t1, fd))
            await pg.keyboard.press("ArrowLeft"); await pg.wait_for_timeout(200); await pg.keyboard.press("ArrowLeft"); await pg.wait_for_timeout(300); t2 = await cur(); check("鍵盤 ← 後退一格", abs((t1 - t2) - 2 * fd) < 0.015, (t1, t2))
            check("沒有「一格」按鈕了，那一列只有播放和速度", await pg.locator(".sw-ctl button").count() == 2)
            jb = await pg.locator(".sw-jog").bounding_box(); x0, y0 = jb["x"] + jb["width"] / 2, jb["y"] + jb["height"] / 2
            await pg.mouse.move(x0, y0); await pg.mouse.down()
            for k in range(6): await pg.mouse.move(x0 - 5 * (k + 1), y0); await pg.wait_for_timeout(40)
            await pg.wait_for_timeout(150); await pg.mouse.up(); await pg.wait_for_timeout(400); t3 = await cur()
            check("滾輪往左拖 30 像素＝前進 5 格（一格 6 像素）", abs((t3 - t2) - 5 * fd) < 0.02, (t2, t3, fd))
            await pg.evaluate("()=>{const S=window.__swing,s=S.items[S.k].s;S.video.currentTime=(s.t0+s.t1)/2}"); await pg.wait_for_timeout(400)
            await pg.mouse.move(x0, y0); await pg.mouse.down()
            for k in range(5): await pg.mouse.move(x0 + 12 * (k + 1), y0); await pg.wait_for_timeout(16)
            tf0 = await pg.evaluate("()=>window.__swing.dragT"); await pg.mouse.up(); await pg.wait_for_timeout(1200); tf1 = await cur()
            check("用力一撥放開：照慣性再滑一段（像 iPhone 相簿）", tf0 is not None and tf1 < tf0 - 2 * fd, (tf0, tf1)); await pg.keyboard.press("ArrowLeft"); await pg.wait_for_timeout(300); t2 = await cur()
            ng = await pg.evaluate("()=>window.__swing.nudges||0"); check("一般的瀏覽器跳畫面時不需要「播一下再停」的補救（iPhone 畫面不更新時才會用到）", ng <= 1, ng)
            tl = await pg.evaluate("()=>document.querySelector('.sw-tlab').textContent"); check("拖的時候顯示離擊球幾秒（使用者 2026-12-10 12:26）", "擊球" in tl, tl)
            await pg.locator(".sw-ctl .sw-rt").click(); await pg.wait_for_timeout(150); rm = await pg.evaluate("()=>[...document.querySelectorAll('.sw-rtm button')].map(b=>b.textContent)"); check("點倍率展開三個選項（使用者 2026-12-10 12:19）", rm == ["1×", "0.5×", "0.25×"], rm); await pg.screenshot(path=O + "rate.png")
            await pg.locator(".sw-rtm button").nth(1).click(); r1 = await pg.locator(".sw-ctl .sw-rt").text_content(); check("選 0.5× 之後選單收起", r1 == "0.5×" and not await pg.locator(".sw-rtm").count(), r1)
            await pg.locator(".sw-ctl .sw-play").click(); await pg.wait_for_timeout(1200); pr = await pg.evaluate("()=>[window.__swing.video.paused, window.__swing.video.playbackRate]"); check("播放中，速度 0.5×", pr == [False, 0.5], pr)
            end = S["sw"][0]["t1"]
            for i in range(60):
                await pg.wait_for_timeout(500)
                if await pg.evaluate("()=>window.__swing.video.paused"): break
            t4 = await cur(); check("播到這一桿的結尾自己停，不會播到空檔", abs(t4 - end) < 0.15, (t4, end))
            await pg.locator(".sw-ctl .sw-rt").click(); await pg.locator(".sw-rtm button").nth(0).click()
            if S["n"] > 1:
                check("沒有「◀ ▶」了，清單左右滑、直接點", await pg.locator(".sw-row .sw-nav").count() == 0); await pg.locator(".sw-list button").nth(1).click(); await pg.wait_for_timeout(700); k = await pg.evaluate("()=>window.__swing.k"); t5 = await cur()
                check("點清單的第 2 桿：換過去並從它的開頭播", k == 1 and S["sw"][1]["t0"] - 0.05 <= t5 < S["sw"][1]["t1"], (k, t5))
                await pg.locator(".sw-ctl .sw-play").click()
            async def export(n):
                await pg.locator(".sw-acts button").nth(3).click(); await pg.wait_for_timeout(200); mb = await pg.evaluate("()=>{const m=document.querySelector('.sw-menu.sw-modal');if(!m)return null;const r=m.getBoundingClientRect(),bs=[...m.querySelectorAll('button')].map(b=>b.getBoundingClientRect());return {full:r.width>=innerWidth-1&&r.height>=innerHeight-1,inside:bs.every(b=>b.top>=0&&b.bottom<=innerHeight&&b.left>=0&&b.right<=innerWidth),title:m.querySelector('b').textContent,play:(()=>{const p=document.querySelector('.sw-play').getBoundingClientRect(),x=Math.min(innerWidth-2,Math.max(1,p.left+p.width/2)),y=Math.min(innerHeight-2,Math.max(1,p.top+p.height/2)),e=document.elementFromPoint(x,y);return !!e&&e.closest('.sw-modal')!==null})()}}"); (check("存檔跳出獨立的對話框（蓋住整個畫面，播放鍵按不到），問要存哪些", bool(mb) and mb["full"] and mb["inside"] and mb["play"] and "要存哪些" in mb["title"], mb), await pg.screenshot(path=O + "savemenu.png")) if n == 0 else None; await pg.locator(".sw-menu .sw-mrow button").nth(n).click()
                inkmax = 0; lock = None
                for i in range(400):
                    await pg.wait_for_timeout(500)
                    if await pg.locator(".sw-save").count(): await pg.locator(".sw-save").first.scroll_into_view_if_needed(); await pg.screenshot(path=O + "exported.png"); break
                    if lock is None and i >= 1:
                        lock = await pg.evaluate("()=>{const w=document.querySelector('.sw-wrap'),pe=e=>e?getComputedStyle(e).pointerEvents:'?',cx=document.querySelector('.sw-ov .sw-cxl');const outside=[...document.querySelectorAll('.sw-wrap button')].filter(b=>!b.closest('.sw-ov')&&b.getBoundingClientRect().width>0).filter(b=>{const r=b.getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return getComputedStyle(b).visibility!=='hidden'&&pe(b)!=='none'&&(e===b||b.contains(e))}).map(b=>b.textContent);return {busy:w.classList.contains('sw-busy'),outside,cx:cx?[getComputedStyle(cx).visibility,pe(cx)]:null}}")
                        await pg.screenshot(path=O + "exporting.png")
                        t_before = await pg.evaluate("()=>document.querySelector('.sw-ov .sw-txt').textContent"); await pg.mouse.click(60, (await pg.locator(".sw-acts").bounding_box())["y"] + 10); await pg.keyboard.press("Space"); await pg.wait_for_timeout(150)
                        lock["still"] = await pg.locator(".sw-ov .sw-bar").count() == 1 and await pg.locator(".sw-menu").count() == 0
                    inkmax = max(inkmax, await pg.evaluate("()=>{const c=document.querySelectorAll('.sw-in canvas')[2];if(!c||!c.width)return 0;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=16)if(d[i]>0)n++;return n}"))
                if n == 0: check("製作影片時，除了「取消」其他都不能按（使用者 2026-12-09：會誤按）", bool(lock) and lock["busy"] and not lock["outside"] and lock["cx"] == ["visible", "auto"] and lock["still"], lock)
                ex = await pg.evaluate("()=>window.__swing.lastExport"); check("製作影片時，畫面上也看得到紅線（和存出去的一樣）", not (ex and ex.get("ball", 0) > 0 and not ex["two"]) or inkmax > 0, (inkmax, ex)) if n == 0 else None; await pg.screenshot(path=O + "saved.png"); await pg.locator(".sw-ov .sw-cxl").click(); await pg.wait_for_timeout(500); return ex
            async def save_last(tag):
                nm = await pg.evaluate("()=>window.__swing.lastFile.name"); b64 = await pg.evaluate("async()=>{const b=await window.__swing.lastFile.arrayBuffer();let s='';const u=new Uint8Array(b);for(let i=0;i<u.length;i+=0x8000)s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));return btoa(s)}")
                import base64; path = O + tag + "." + nm.split(".")[-1]; open(path, "wb").write(base64.b64decode(b64)); return path
            ftx = await pg.evaluate("()=>{const f=document.querySelector('.sw-foot');return f?f.textContent:''}"); check("最下面不寫「共 N 桿」和「取景可以」（沒有要提醒的就不顯示）", "共" not in ftx and "✓" not in ftx, ftx)
            await pg.locator(".sw-ctl .sw-play").click(); await pg.wait_for_timeout(500); mu = await pg.evaluate("()=>[window.__swing.rate, window.__swing.video.muted]"); await pg.locator(".sw-ctl .sw-play").click(); await pg.wait_for_timeout(200); check("1× 播放有聲音（沒有靜音）", mu == [1, False], mu)
            zm = await pg.evaluate("()=>{const b=document.querySelector('.sw-zm'),i=document.querySelector('.sw-in').getBoundingClientRect(),p=document.querySelector('.sw-pane').getBoundingClientRect(),S=window.__swing,bx=S.items[S.k].s.box;return {btn:b&&b.textContent,personH:(bx[3]-bx[2])*i.height/p.height,z:i.height/p.height}}")
            check("單獨看一桿：照人的範圍放大（人約佔畫面高度三分之一，使用者 2026-12-10 12:28；影片裡人本來就大時退到整個畫面），右上角「看全景」可以切回整個畫面", zm["btn"] == "看全景" and (zm["personH"] >= 0.25 or zm["z"] > 0.99), zm); await pg.screenshot(path=O + "zoom.png")
            await pg.locator(".sw-zm").click(); await pg.wait_for_timeout(300); z2 = await pg.evaluate("()=>document.querySelector('.sw-in').getBoundingClientRect().height/document.querySelector('.sw-pane').getBoundingClientRect().height"); check("按「看全景」回到整個畫面", z2 <= 1.01 and await pg.locator(".sw-zm").text_content() == "放大到人", z2); await pg.screenshot(path=O + "nozoom.png"); await pg.locator(".sw-zm").click(); await pg.wait_for_timeout(300)
            ex = await export(0); EXP = await save_last("exp"); check("存檔照人的範圍裁成直式 9:16（720×1280）", ex and ex.get("crop") and ex["w"] == 720 and ex["h"] == 1280, ex); check("存檔 →「存這一桿」做出一個影片檔", ex and ex["size"] > 20000 and ex["segs"] == 1 and not ex["two"], ex); dn = await pg.locator(".sw-ov .sw-txt").text_content() if False else ""; check("存出去的影片右下角標了第幾桿", ex and ex.get("num", 0) > 0, ex); ha = await pg.evaluate("()=>window.__swing.video.webkitAudioDecodedByteCount>0"); check("原來的影片有聲音時，存出去的也有聲音（沒有聲音的影片就沒有）", ex and ex.get("audio", 0) == (1 if ha else 0), (ha, ex))
            if 1 < S["n"] <= 8:
                ex2 = await export(1); check(f"存檔 →「全部 {S['n']} 桿合成一段」做出一個檔", ex2 and ex2["segs"] == S["n"] and ex2["size"] > ex["size"] * 1.5, ex2)
            # 分析：白話建議；手機疊在影片上，電腦在右邊一欄
            await pg.locator(".sw-keys button").nth(0).click(); await pg.wait_for_timeout(500)
            tip = await pg.locator(".sw-tip").first.text_content(); check("停在站姿：影片上直接寫前傾幾度和一般選手的範圍", "前傾" in tip and "一般選手" in tip, tip)
            ink = await pg.evaluate("()=>{const c=document.querySelectorAll('.sw-in canvas')[1];const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>0)n++;return n}"); check("停在站姿：人身上畫出量到的線和參考範圍", ink > 200, ink)
            await pg.screenshot(path=O + "advice.png")
            if W < 900:
                lay2 = await pg.evaluate("()=>{const s=document.querySelector('.sw-stage').getBoundingClientRect(),k=document.querySelector('.sw-keys').getBoundingClientRect(),b=[...document.querySelectorAll('.sw-keys button:not(.rd)')].map(x=>x.textContent);return {left:k.right<s.left+s.width/2,b,hud:document.querySelectorAll('.sw-hud').length}}")
                check("手機：五顆關鍵畫面鍵和「詳細」一起直排在影片左邊，影片上沒有另外的提醒文字", lay2["left"] and lay2["b"][-1] == "詳細" and len(lay2["b"]) == 6 and lay2["hud"] == 0, lay2)
                more_y = (await pg.locator(".sw-keys .more").bounding_box())["y"]; await pg.locator(".sw-keys .more").click(); await pg.wait_for_timeout(300); SEL = ".sw-full"
            else: SEL = ".sw-sheet"; await pg.locator(".sw-sheet details").first.evaluate("d=>d.open=true")
            rows = await pg.evaluate("(s)=>[...document.querySelectorAll(s+' tr')].map(r=>[...r.children].map(c=>c.textContent))", SEL)
            check("「分析」的數字表列出這一桿的節奏、站姿前傾等，旁邊有這段的平均和桿數", len(rows) >= 6 and any("節奏" in r[0] for r in rows) and (S["n"] < 2 or any("桿）" in r[-1] for r in rows[1:])), rows)
            adv = await pg.evaluate("(s)=>[...document.querySelectorAll(s+' .sw-ai')].map(b=>b.textContent)", SEL); check("「分析」有白話的建議（至少三項）", len(adv) >= 3, adv); print("　建議：", adv); print("　數字表：", rows[1:])
            await pg.screenshot(path=O + "numbers.png", full_page=True)
            std = await pg.evaluate("(s)=>[...document.querySelectorAll(s+' .sw-std tr')].length", SEL); check("說明裡有「職業選手／業餘」的標準範圍表", std >= 8, std)
            if W < 900:
                check("手機：詳細內容疊在影片範圍裡，頁面沒有變長", await pg.evaluate("()=>{const a=document.querySelector('.sw-acts').getBoundingClientRect();return a.bottom+scrollY<=innerHeight&&document.documentElement.scrollHeight<=innerHeight+111}"))
                mv = await pg.evaluate("()=>{const b=document.querySelector('.sw-keys button.more'),r=document.querySelector('.sw-keys button.rd');return {t:b.textContent,y:b.getBoundingClientRect().top,rd:r&&getComputedStyle(r).display!=='none'?r.getBoundingClientRect().top-b.getBoundingClientRect().bottom:-1}}")
                check("「詳細」原地變成「收起」，「唸出來」在它正下方（使用者 2026-12-10 11:01）", mv["t"] == "收起" and abs(mv["y"] - more_y) < 2 and 0 <= mv["rd"] < 20, (mv, more_y))
                await pg.locator(".sw-keys button.more").click(); await pg.wait_for_timeout(300); check("按「收起」就關掉詳細", await pg.locator(".sw-full").count() == 0)
            for kk, nm in ((2, "頂點"), (4, "收桿")):
                await pg.locator(".sw-keys button").nth(kk).click(); await pg.wait_for_timeout(600); tp = await pg.locator(".sw-tip").first.text_content()
                check(f"停在{nm}：影片上有結論", len(tp) > 3, tp); await pg.screenshot(path=O + f"advice{kk}.png")
            lay = await pg.evaluate("()=>{const j=document.querySelector('.sw-jog').getBoundingClientRect(),s=document.querySelector('.sw-stage').getBoundingClientRect(),p=document.querySelector('.sw-ctl .sw-play').getBoundingClientRect(),r=document.querySelector('.sw-ctl .sw-rt').getBoundingClientRect();return {in:j.top>=s.top&&j.bottom<=s.bottom+1&&p.bottom<=s.bottom+1&&p.right<=j.left&&r.left>=j.right&&Math.abs(p.width-p.height)<2,rd:document.querySelectorAll('.sw-rd').length,dot:getComputedStyle(document.querySelector('.sw-keys button'),'::after').content}}")
            check("影片最下面疊一列：圓形播放鍵（左下）＋滾輪＋倍率，上面沒有秒數；按鍵上沒有圓點（使用者 2026-12-10 11:16）", lay["in"] and lay["rd"] == 0 and lay["dot"] in ("none", "normal"), lay)
            await pg.locator(".sw-keys button").nth(0).click(); await pg.wait_for_timeout(300); await pg.locator(".sw-ctl .sw-play").click(); seen = 0
            for i in range(25):
                await pg.wait_for_timeout(120); seen += await pg.locator(".sw-keys button.on").count()
            await pg.wait_for_timeout(300)
            if not await pg.evaluate("()=>window.__swing.video.paused"): await pg.locator(".sw-ctl .sw-play").click()
            check("播放中關鍵畫面鍵不會跟著亮", seen == 0, seen)
            await pg.locator(".sw-acts button").nth(2).click(); await pg.wait_for_timeout(300); check("關掉「分析」：五顆關鍵畫面鍵和「詳細」都不出現", not await pg.locator(".sw-keys").is_visible()); await pg.screenshot(path=O + "plain.png")
            await pg.locator(".sw-acts button").nth(2).click(); await pg.wait_for_timeout(300)
            # 骨架
            await pg.locator(".sw-keys button").nth(2).click(); await pg.wait_for_timeout(500)
            await pg.locator(".sw-acts button").nth(1).click()
            for i in range(40):
                await pg.wait_for_timeout(500)
                ink = await pg.evaluate("()=>{const c=document.querySelector('.sw-in canvas');if(!c||!c.width)return 0;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>0)n++;return n}")
                if ink > 200: break
            check("「骨架」在影片上畫出骨架", ink > 200, ink); await pg.screenshot(path=O + "skeleton.png")
            exs = await export(0); EXPS = await save_last("exps"); check("開著骨架存檔：骨架有畫進影片的每一格", exs and exs.get("skel", 0) >= 10, exs)
            # 比較
            if S["n"] > 2:
                await pg.locator(".sw-acts button").nth(0).click(); await pg.wait_for_timeout(200); mt = await pg.locator(".sw-menu b").first.text_content(); check("「比較」先問和哪一段影片比", "哪一段" in mt and await pg.locator(".sw-menu .sw-vbtn").count() >= 1, mt); await pg.screenshot(path=O + "cmpmenu.png"); await pg.locator(".sw-menu .sw-vbtn").nth(0).click(); await pg.wait_for_timeout(300); await pg.locator(".sw-list button").nth(2).click(); await pg.wait_for_timeout(2500)
                n2 = await pg.locator(".sw-pane").count(); check("「比較」再點第 3 桿 → 左右兩格", n2 == 2, n2)
                await pg.locator(".sw-keys button").nth(2).click(); await pg.wait_for_timeout(1200)
                tb = await pg.evaluate("()=>{const S=window.__swing,vs=[...document.querySelectorAll('.sw-in video')];return [vs[0].currentTime,vs[1].currentTime,S.items[S.k].s.keys.top,S.items[S.cmp].s.keys.top]}")
                check("比較時按「頂點」，兩邊各自停在自己的頂點", abs(tb[0] - tb[2]) < 0.06 and abs(tb[1] - tb[3]) < 0.06, tb)
                await pg.wait_for_timeout(1500); await pg.screenshot(path=O + "compare.png")
                await pg.locator(".sw-ctl .sw-play").click(); await pg.wait_for_timeout(1500)
                pb = await pg.evaluate("()=>{const S=window.__swing,vs=[...document.querySelectorAll('.sw-in video')];return [vs[0].paused,vs[1].paused,vs[0].currentTime,vs[1].currentTime,SWING.mapT(S.items[S.k].s,S.items[S.cmp].s,vs[0].currentTime)]}")
                check("比較時播放，兩邊一起動而且照階段對齊（差 0.3 秒內）", pb[0] is False and pb[1] is False and abs(pb[3] - pb[4]) < 0.3, pb)
                await pg.locator(".sw-ctl .sw-play").click(); await pg.wait_for_timeout(300)
                ex3 = await export(1); check("存檔 →「存左右並排」做出並排的影片", ex3 and ex3["two"] and ex3["w"] > ex3["h"] * 0.6 and ex3["size"] > 20000, ex3)
                box = await pg.evaluate("()=>{const p=document.querySelector('.sw-panel').getBoundingClientRect();return [p.bottom, innerHeight, document.documentElement.scrollWidth, innerWidth]}")
                check("比較畫面沒有超出螢幕寬度", box[2] <= box[3] + 1, box)
                await pg.locator(".sw-acts button").nth(0).click(); await pg.wait_for_timeout(800); check("再按「比較」回到一格", await pg.locator(".sw-pane").count() == 1)
            if S["n"] >= 3:
                n0 = await pg.locator(".sw-list button").count(); await pg.locator(".sw-list button").nth(1).click(); await pg.wait_for_timeout(500); lab0 = await pg.evaluate("()=>[...document.querySelectorAll('.sw-list button b')].map(b=>b.textContent)")
                d = pg.locator(".sw-stage .sw-delv"); check("「刪除揮桿」在影片上，下面那一列只剩五顆", await d.count() == 1 and await pg.locator(".sw-acts button").count() == 5); await d.click(); await pg.wait_for_timeout(200); q = await pg.locator(".sw-dq .sw-txt").text_content() if await pg.locator(".sw-dq").count() else ""; check("按「刪除揮桿」先問「確定要刪除…這個揮桿片段嗎？」，還沒刪", "確定要刪除" in q and "揮桿片段" in q and await pg.locator(".sw-list button").count() == n0, q); await pg.screenshot(path=O + "del1.png")
                await pg.locator(".sw-dq .sw-cxl").click(); await pg.wait_for_timeout(200); check("按「取消」：不刪", await pg.locator(".sw-list button").count() == n0 and not await pg.locator(".sw-dq").count()); await d.click(); await pg.wait_for_timeout(200)
                await pg.locator(".sw-dq .sw-dyes").click(); await pg.wait_for_timeout(800); lab1 = await pg.evaluate("()=>[...document.querySelectorAll('.sw-list button b')].map(b=>b.textContent)"); ft = await pg.locator(".sw-foot span").first.text_content()
                check("刪掉第 2 桿：清單少一桿、其他桿的編號不變、自動跳到下一桿，下面寫刪了幾桿", lab1 == lab0[:1] + lab0[2:] and f"共 {n0 - 1} 桿" in ft and "刪了 1 桿" in ft and await pg.evaluate("()=>window.__swing.items[window.__swing.k].n") == 3, (lab1, ft)); await pg.screenshot(path=O + "del2.png")
                await pg.locator(".sw-acts button").nth(3).click(); await pg.wait_for_timeout(200); mt = await pg.evaluate("()=>[...document.querySelectorAll('.sw-menu .sw-mrow button')].map(b=>b.textContent)"); check("存檔的「全部」只算剩下的桿", any(f"全部 {n0 - 1} 桿" == x for x in mt), mt); await pg.locator(".sw-menu .cx").click()
                await pg.locator(".sw-foot .sw-undo").click(); await pg.wait_for_timeout(800); lab2 = await pg.evaluate("()=>[...document.querySelectorAll('.sw-list button b')].map(b=>b.textContent)"); check("「復原」把刪掉的那一桿放回原來的位置", lab2 == lab0 and await pg.evaluate("()=>window.__swing.items[window.__swing.k].n") == 2, lab2)
                await pg.locator(".sw-list button").nth(0).click(); await pg.wait_for_timeout(500)
            if VID2:
                await pg.locator(".sw-acts button").nth(0).click(); await pg.wait_for_timeout(200); rowok = await pg.evaluate("()=>{const b=[...document.querySelectorAll('.sw-menu.cmpm button')];return b.length>=3&&new Set(b.map(x=>Math.round(x.getBoundingClientRect().top))).size===1&&b.every(x=>x.scrollWidth<=x.clientWidth+1)}"); check("比較的選單是一列（這一段／選影片／取消），字沒有被截斷", rowok); await pg.locator(".sw-menu button", has_text="選影片").click(); await pg.wait_for_timeout(200)
                await pg.set_input_files(".sw-wrap input[type=file]", VID); await pg.wait_for_timeout(2500)
                rj = await pg.evaluate("()=>({msg:(document.querySelector('.sw-msg')||{}).textContent||'',cf:document.querySelectorAll('.sw-cf').length,n:window.__swing.vids.length})"); check("比較用的影片超過 8 秒：當下就不收、不分析，寫出原因", "太長" in rj["msg"] and rj["cf"] == 0 and rj["n"] == 1, rj); await pg.screenshot(path=O + "toolong.png")
                await pg.locator(".sw-acts button").nth(0).click(); await pg.wait_for_timeout(200); await pg.locator(".sw-menu button", has_text="選影片").click(); await pg.wait_for_timeout(200)
                await pg.set_input_files(".sw-wrap input[type=file]", EXP); await pg.locator(".sw-cf .sw-save").click(); await pg.wait_for_timeout(2000)
                for i in range(300):
                    await pg.wait_for_timeout(1000)
                    if await pg.evaluate("()=>window.__swing.vids.length>1 && !document.querySelector('.sw-ov')"): break
                bk = await pg.evaluate("()=>{const S=window.__swing,b=S.items.filter(x=>x.v.tag==='B');return {n:b.length,dur:S.vids[1]&&S.vids[1].dur,k:b[0]&&b[0].s.keys}}"); print("　存出去的一桿再選進來：", bk)
                check("從這裡存出去的一桿（約 5.3 秒）選進來比較：找得到那一桿，擊球在 1.8 秒附近", bk["n"] == 1 and bk["dur"] <= 8.05 and abs(bk["k"]["hit"] - 1.8) < 0.4, bk)
                labs = await pg.evaluate("()=>[...document.querySelectorAll('.sw-list button b')].map(b=>b.textContent)")
                check("加第二段影片：清單變成 A1…、B1…", labs[0] == "A1" and labs[-1].startswith("B"), labs)
                await pg.wait_for_timeout(2500); check("從「比較」加另一段影片：分析完直接左右並排（左邊是原來那一桿）", await pg.locator(".sw-pane").count() == 2 and await pg.evaluate("()=>window.__swing.items[window.__swing.k].v.tag") == "A")
                await pg.locator(".sw-keys button").nth(3).click(); await pg.wait_for_timeout(2000); await pg.screenshot(path=O + "compare2.png")
                check("不同影片的兩桿也能左右比較", await pg.locator(".sw-pane").count() == 2)
                check("比較中，「比較」那顆變成「結束比較」", await pg.locator(".sw-acts button").nth(0).text_content() == "結束比較")
                await pg.locator(".sw-acts button").nth(0).click(); await pg.wait_for_timeout(800); check("按「結束比較」回到一格", await pg.locator(".sw-pane").count() == 1 and await pg.locator(".sw-acts button").nth(0).text_content() == "比較")
                await pg.locator(".sw-acts button").nth(0).click(); await pg.wait_for_timeout(200); await pg.locator(".sw-menu button", has_text="選影片").click(); await pg.set_input_files(".sw-wrap input[type=file]", EXPS); await pg.locator(".sw-cf .sw-save").click()
                for i in range(300):
                    await pg.wait_for_timeout(1000)
                    if await pg.evaluate("()=>!document.querySelector('.sw-ov') && !!document.querySelector('.sw-keys')"): break
                bk2 = await pg.evaluate("()=>{const S=window.__swing,b=S.items.filter(x=>x.v.tag==='B');return {n:b.length,k:b[0]&&b[0].s.keys}}"); check("開著骨架存出去的檔選進來也找得到那一桿", bk2["n"] == 1, bk2); print("　　骨架檔的擊球時間（應該 2.5）：", bk2["k"] and bk2["k"]["hit"], "← 畫了骨架的檔時間點會偏，已知限制（issue #93）")
                check("比較時再選一段影片：取代原來那一段比較用的影片，不會越加越多", await pg.evaluate("()=>window.__swing.vids.length") == 2, await pg.evaluate("()=>window.__swing.vids.map(v=>v.tag)"))
                await pg.locator(".sw-acts button").nth(0).click(); await pg.wait_for_timeout(600)
                check("最右邊那顆鍵是「主畫面」", await pg.locator(".sw-acts button").nth(4).text_content() == "主畫面"); await pg.locator(".sw-acts button").nth(4).click(); await pg.wait_for_timeout(400)
                hm = await pg.evaluate("()=>({back:!!document.querySelector('.sw-hback'),pick:!!document.querySelector('.sw-pick.need'),cam:!!document.querySelector('.sw-pcam'),stage:getComputedStyle(document.querySelector('.sw-stage')).display})"); check("「主畫面」：回到選影片／開相機錄，多一顆「回到剛才的影片」", hm == {"back": True, "pick": True, "cam": True, "stage": "none"}, hm); await pg.screenshot(path=O + "home.png")
                await pg.locator(".sw-hback").click(); await pg.wait_for_timeout(700); check("「回到剛才的影片」：原來那幾桿都還在", await pg.evaluate("()=>window.__swing.items.length") >= 1 and await pg.locator(".sw-list button").count() >= 1 and not await pg.locator(".sw-empty").count())
                await pg.locator(".sw-acts button").nth(4).click(); await pg.wait_for_timeout(300); await pg.set_input_files(".sw-wrap input[type=file]", VID2); await pg.wait_for_timeout(1200); old0 = await pg.evaluate("()=>({v:window.__swing.vids.length,i:window.__swing.items.length})"); check("從主畫面選了新的影片：還沒分析完，舊影片就已經整個放掉了", old0 == {"v": 0, "i": 0}, old0); await pg.locator(".sw-cf .sw-save").click()
                for i in range(300):
                    await pg.wait_for_timeout(1000)
                    if await pg.evaluate("()=>!document.querySelector('.sw-ov') && !!document.querySelector('.sw-keys')"): break
                labs = await pg.evaluate("()=>[...document.querySelectorAll('.sw-list button b')].map(b=>b.textContent)"); check("在主畫面選新的影片：分析完整個換成新的那一段", await pg.evaluate("()=>window.__swing.vids.length") == 1 and len(labs) >= 1 and not labs[0].startswith("A"), labs)
                S["n"] = len(labs)
                await pg.set_viewport_size({"width": W + 60, "height": 740}); await pg.wait_for_timeout(600); check("視窗寬度改變，載入的影片還在", await pg.locator(".sw-list button").count() == S["n"])
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
