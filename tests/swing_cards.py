"""影片頁減法（2026-12-24）：主畫面三顆、範例影片滿版、從相簿加進暫存區、同一種白卡片（直接列存哪一種、右上角刪除）、存哪一種、姿勢分析收在「關於 → 實驗室」。
    python3 tests/swing_cards.py 影片A_z70.mp4 影片B.mov [沒有人的影片.mp4] [dark|light] [寬度]     # 影片 A 兩桿以上；先在專案根目錄開 http.server（SWING_PORT，預設 8765）。約 2 分鐘
截圖在 SHOT_DIR（預設 /tmp/swing_cards_<主題><寬>）。iPhone 錄的 H.264 要 Chrome 才解得開。"""
import asyncio, os, re, sys
from playwright.async_api import async_playwright
V = [a for a in sys.argv[1:] if re.search(r"\.(mp4|mov)$", a, re.I)]; TH = "dark" if "dark" in sys.argv else "light"; W = next((int(a) for a in sys.argv[1:] if a.isdigit()), 393)
O = os.environ.get("SHOT_DIR", f"/tmp/swing_cards_{TH}{W}"); os.makedirs(O, exist_ok=True); fails = []; H = 740 if W < 700 else 800
BASE = "http://localhost:%s/reports/" % os.environ.get("SWING_PORT", "8765")
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}"), flush=True)
    if not c: fails.append(n)
CARD = """()=>{const m=document.querySelector('.sw-lmodal');if(!m)return null;const c=m.firstElementChild,r=c.getBoundingClientRect(),v=e=>getComputedStyle(e).display!=='none';return {n:document.querySelectorAll('.sw-lmodal').length,t:(c.querySelector('b')||{}).textContent,s:[...c.querySelectorAll('small')].filter(e=>v(e)&&!e.closest('.vs-nm')).map(e=>e.textContent).join(''),b:[...c.querySelectorAll('button:not(.vs-gear)')].filter(v).map(e=>e.matches('.vs-row')?e.querySelector('.vs-nm b').textContent:e.textContent||e.getAttribute('aria-label')),sub:[...c.querySelectorAll('.vs-nm small')].map(e=>e.textContent),img:c.querySelectorAll('img').length,in:r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight,cut:[...c.querySelectorAll('button,b')].some(e=>e.scrollWidth>e.clientWidth+1),bg:getComputedStyle(c).backgroundColor}}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2, color_scheme=TH, accept_downloads=True)
        pg = await ctx.new_page(); errs = []; dls = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("download", lambda d: dls.append(d))
        sh = lambda n: pg.screenshot(path=f"{O}/{n}.png"); card = lambda: pg.evaluate(CARD); L = lambda: pg.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({id:m.id,n:m.n,secs:m.secs,alb:m.alb||0,saved:m.saved,zoom:m.zoom,opfs:m.opfs||'',note:m.note||'',chk:m.chk}))")
        btn = lambda t: (pg.locator(".sw-ldel .sw-lok").first if t == "刪除" else pg.locator(".sw-lmodal button", has_text=re.compile("^" + t)).first).click(); ls = lambda: pg.evaluate("async()=>{const d=await(await navigator.storage.getDirectory()).getDirectoryHandle('rec',{create:true}),o=[];for await(const[n]of d.entries())o.push(n);return o}")
        await pg.goto(BASE + "swing.html"); await pg.evaluate("t=>{localStorage.setItem('__swing_delegate','CPU');localStorage.setItem('mi-theme',t)}", TH); await pg.reload(); await pg.wait_for_timeout(900)
        t = await pg.evaluate("()=>[...document.querySelectorAll('.sw-start button b')].map(e=>e.textContent)"); dm = await pg.evaluate("()=>{const a=document.querySelector('.sw-pdemo').getBoundingClientRect();return {h:a.height,w:a.width,in:a.top>=document.querySelector('.sw-plib').getBoundingClientRect().bottom&&a.right<=innerWidth,t:document.querySelector('.sw-pdemo').textContent}}"); check("主畫面兩張大卡：錄影、暫存區；下面小卡「看範例影片」", t == ["錄影", "暫存區"] and dm["in"] and 80 <= dm["h"] <= 130 and dm["w"] < 200 and dm["t"] == "看範例影片", (t, dm)); await sh("A1_home")
        # 範例影片滿版
        await pg.locator(".sw-pdemo").click(); await pg.wait_for_timeout(1500)
        d = await pg.evaluate("()=>{const x=document.querySelector('.sw-demo'),r=x.getBoundingClientRect(),v=x.querySelector('video'),q=v.getBoundingClientRect(),k=x.querySelector('.sw-dbk').getBoundingClientRect(),top=document.elementFromPoint(20,20);return {full:r.left===0&&r.top===0&&r.right===innerWidth&&Math.abs(r.bottom-innerHeight)<1,txt:x.innerText.trim(),play:!v.paused,w:q.width*1,over:k.top<q.bottom-0.5,in:k.bottom<=innerHeight&&k.right<=innerWidth,cover:!!top.closest('.sw-demo')}}")
        check("範例影片：蓋滿整個螢幕、自己播、只有「返回」、不蓋到影片", d["full"] and d["cover"] and d["txt"].replace("\n", "") == "‹返回" and d["play"] and not d["over"] and d["in"], d); await sh("A2_demo"); await pg.locator(".sw-dbk").click(); await pg.wait_for_timeout(300)
        check("範例影片返回：回主畫面", await pg.locator(".sw-pcam").is_visible() and not await pg.locator(".sw-demo").count())
        # 空的暫存區
        await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(700)
        hd = "()=>{const q=s=>document.querySelector(s),r=s=>q(s).getBoundingClientRect(),a=r('.sw-ladd'),s=r('.sw-lsel'),t=r('.sw-lhd>b');return {a:q('.sw-ladd').textContent,row:Math.abs((a.top+a.bottom)-(s.top+s.bottom))<2,gap:[t.left-a.right,s.left-t.right],in:a.left>=0&&s.right<=innerWidth}}"
        h0 = await pg.evaluate(hd); check("暫存區：左「＋ 相簿」、右「選取」同一排", h0["a"] == "＋ 相簿" and h0["row"] and min(h0["gap"]) >= 0 and h0["in"], h0); await sh("D0_empty")
        # 從相簿加入（一次好幾支，有一支壞的）
        await pg.locator(".sw-ladd").click(); bad = os.path.join(O, "bad.mp4"); open(bad, "w").write("x" * 2000); await pg.set_input_files(".sw-impin", V + [bad]); seen = set(); shot = 0
        for i in range(600):
            s = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lcard small')].map(e=>e.textContent)"); [seen.add(re.sub(r"\d+", "N", x)) for x in s]
            if not shot and any("找揮桿" in x and not x.endswith(" 0%") for x in s): shot = 1; await sh("D1_import")
            a = await L()
            if len(a) == len(V) and all(m["chk"] == 1 for m in a): break
            await pg.wait_for_timeout(100)
        await pg.wait_for_timeout(900); a = await L(); fs = await ls()
        check("加進來：%d 支都在、標 alb、算已存、檔在 alb_、找好揮桿" % len(V), len(a) == len(V) and all(m["alb"] and m["saved"] and m["opfs"].startswith("alb_") and m["opfs"] in fs for m in a), (a, fs)); check("進度寫過「找揮桿 N%」", "找揮桿 N%" in seen, seen); check("檔名 _z70 的倍率 0.7", any(abs(m["zoom"] - 0.7) < 0.01 for m in a), a); print("   ", [(m["n"], m["secs"]) for m in a])
        # 剪過的影片（檔案前面留著一小段、用編輯清單跳過）：加進來之後第一格在 0 秒、長度包含那一小段；不然揮桿的時間和畫面會差半秒（2026-12-24）
        p0 = await pg.evaluate("async()=>{const o=[];for(const m of await window.__swing.lib.list()){const f=await window.__swing.lib.file(m.id),L=[];let p=0;while(p<f.size){const h=new DataView(await f.slice(p,p+16).arrayBuffer());let n=h.getUint32(0);if(n===1)n=Number(h.getBigUint64(8));if(h.getUint32(4)===0x6d6f6f76){const u=new Uint8Array(await f.slice(p,p+n).arrayBuffer()),d=new DataView(u.buffer);for(let i=0;i+30<u.length;i++)if(u[i]===101&&u[i+1]===108&&u[i+2]===115&&u[i+3]===116&&d.getUint32(i+4)===0&&d.getUint32(i+8)<5)L.push(d.getInt32(i+16));break}p+=n||f.size}const g=await new Promise(r=>{const v=document.createElement('video');v.onloadedmetadata=()=>r(v.duration);v.onerror=()=>r(0);v.src=URL.createObjectURL(f)});o.push({mt:L,secs:m.secs,dur:g})}return o}")
        check("剪過的影片：找揮桿用的長度和播放的檔一樣長（同一把尺）", all(abs(x["secs"] - x["dur"]) < 0.06 for x in p0), p0)
        em = await pg.evaluate("()=>[...document.querySelectorAll('.sw-lcard em')].map(e=>e.textContent)"); check("卡片左上標「相簿」", em == ["相簿"] * len(V), em)
        h1 = await pg.evaluate(hd); check("標題有段數大小時也不重疊", min(h1["gap"]) >= 0 and h1["in"], h1); await sh("D1_list")
        await pg.set_input_files(".sw-impin", V[:1]); await pg.wait_for_timeout(1500); check("同一支再加：不重複，寫「已經在暫存區」", len(await L()) == len(V), await L())
        # 重新載入還在，用得到的檔不會被清掉
        for _ in range(90):  # 長的一段在忙的機器上要一分多鐘才找完揮桿、做好縮圖
            if all(m["chk"] for m in await L()): break
            await pg.wait_for_timeout(2000)
        await pg.reload(); await pg.wait_for_timeout(900); sm = await pg.evaluate("()=>{const b=document.querySelector('.sw-plib');return [b.getAttribute('aria-label'),!b.textContent.includes('沒存'),b.querySelectorAll('.vh-st img').length]}"); check("主畫面：最近的縮圖；相簿的不算還沒存", sm[0] == f"暫存區，{len(V)} 段" and sm[1] and sm[2] == min(3, len(V)), sm); await pg.locator(".sw-plib").click(); await pg.locator(".sw-lcard").first.wait_for(); await pg.wait_for_timeout(800); fs = await ls(); check("重新載入：檔還在", all(m["opfs"] in fs for m in await L()), fs)
        # 長按 → 卡片
        two = max(await L(), key=lambda m: m["n"] or 0); cd = pg.locator(f'.sw-lcard[data-id="{two["id"]}"]'); await cd.click(button="right"); await pg.wait_for_timeout(250)
        check("長按（右鍵）：選起這一段，不跳卡片，最下面「刪除｜存檔（1 段）｜返回」", not await pg.locator(".sw-lmodal").count() and "on" in await cd.get_attribute("class") and [await x.inner_text() for x in await pg.locator(".sw-lbar button").all()][:2] == ["刪除", "存檔（1 段）"]); await sh("D6_sel1"); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(350); c = await card()
        check("存檔：一張卡片「日期 時間・N 桿」三列有軌跡／只有揮桿／原始檔案，沒有刪除和備註，圖是縮圖", c and c["n"] == 1 and re.fullmatch(r"\d+/\d+ \d\d:\d\d・%d 桿" % two["n"], c["t"]) and c["b"] == ["有軌跡", "只有揮桿", "原始檔案", "取消"] and c["img"] == 7 and not c["sub"] and c["in"] and not c["cut"] and not c["s"], c); await sh("D6_card"); await btn("取消")
        await pg.locator(".sw-ldl").click(); await pg.wait_for_timeout(300); c = await card(); check("刪除先問：「刪除這段影片？」；相簿來的不提醒沒存", c["t"] == "刪除這段影片？" and c["b"] == ["刪除", "取消"] and not c["s"], c); await sh("D7_del_alb"); await btn("取消"); check("取消：都還在、還在選取", len(await L()) == len(V) and await pg.locator(".sw-lact").is_visible()); await pg.locator(".sw-lsel").click()
        await pg.evaluate("async id=>{await window.__swing.lib.patch(id,{alb:0,saved:0})}", two["id"]); await pg.evaluate("()=>window.__swing.libFin()"); await pg.wait_for_timeout(700); await cd.click(button="right"); await pg.locator(".sw-ldl").click(); await pg.wait_for_timeout(300); c = await card(); check("自己錄的還沒存：多一行「還沒存，刪了就沒有了」", c["s"] == "還沒存，刪了就沒有了", c); await sh("D7_del"); await btn("取消"); await pg.locator(".sw-lsel").click()
        # 選好幾段
        await pg.wait_for_timeout(1300); await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(150); check("選取：還沒選時「刪除」「存檔」變淡、「＋ 相簿」收起來", await pg.locator(".sw-lact").is_disabled() and await pg.locator(".sw-ldl").is_disabled() and not await pg.locator(".sw-ladd").is_visible())
        for x in await pg.locator(".sw-lcard").all(): await x.click(); await pg.wait_for_timeout(60)
        n = await pg.evaluate("()=>{const a=document.querySelector('.sw-lact'),r=a.getBoundingClientRect(),k=document.querySelector('.sw-lback').getBoundingClientRect();return {t:a.textContent,ov:r.right>k.left,cut:a.scrollWidth>a.clientWidth+1,in:r.left>=0,del:(r=>[Math.round(r.left),Math.round(r.width),Math.round(r.height)])(document.querySelector('.sw-ldl').getBoundingClientRect()),h:document.querySelector('.sw-lhd>b').innerText.trim()}}"); check("選好：「存檔（%d 段）」、標題「已選 %d 段」，不壓到返回" % (len(V), len(V)), n["t"] == f"存檔（{len(V)} 段）" and n["h"] == f"已選 {len(V)} 段" and not n["ov"] and not n["cut"] and n["in"], n); dpos = n["del"]; await sh("D2_select")
        tot = sum(m["n"] or 0 for m in await L()); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(350); c = await card(); check("好幾段：同一張卡片「已選 N 段（N 桿）」", c["t"] == f"已選 {len(V)} 段（{tot} 桿）" and [t for t in c["b"] if t != "選人"] == ["有軌跡", "只有揮桿", "取消"] and c["img"] >= 2, c); await sh("D2_card")
        c = await card(); check("好幾段：寫「存成一支影片」，只有兩種", c["s"] == "存成一支影片" and c["in"], c); await sh("D3_many")
        await btn("只有揮桿"); [await pg.wait_for_timeout(200) for i in range(150) if not dls]; check("只有揮桿：下載一個檔", len(dls) == 1, [d.suggested_filename for d in dls]); await pg.wait_for_timeout(1500)
        if dls: f = f"{O}/cut.mp4"; await dls[0].save_as(f); check("存出來的檔有內容", os.path.getsize(f) > 1e6, os.path.getsize(f))
        # 回看：軌跡而已；檔案 → 同一張卡片
        await pg.evaluate("async id=>{await window.__swing.lib.patch(id,{saved:0})}", two["id"])
        await cd.click(); await pg.locator(".sw-tgl").wait_for(timeout=120000); await pg.wait_for_timeout(1200)
        ac = "()=>[...document.querySelectorAll('.sw-tgl button')].filter(b=>getComputedStyle(b).display!=='none').map(b=>b.textContent)"; x = await pg.evaluate(ac); check("回看右邊只有「軌跡」", x == ["軌跡"], x)
        for i in range(240):
            if await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).every(x=>x.s.tj)"): break
            await pg.wait_for_timeout(500)
        await pg.locator(".sw-list button").nth(1).click(); await pg.wait_for_timeout(600); await pg.evaluate("()=>{const S=window.__swing,v=document.querySelector('.sw-stage video');v.pause();v.currentTime=S.items[S.k].s.keys.hit+1.2}"); await pg.wait_for_timeout(1100); await sh("C1_review")
        await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(350); c = await card(); check("回看「存檔」：同一張卡片、沒有刪除", c and "刪除" not in c["b"] and c["b"][-1] == "取消" and c["t"].endswith(f"・{two['n']} 桿"), c); await sh("C5_file")
        c = await card(); check("回看存檔：多一條「全部 N 桿｜第 2 桿」，先選全部", await pg.locator(".vs-seg .on").inner_text() == f"全部 {two['n']} 桿" and c["b"] == [f"全部 {two['n']} 桿", "第 2 桿", "有軌跡", "只有揮桿", "原始檔案", "取消"] and c["sub"] == [f"全部 {two['n']} 桿"] * 2 + ["整段"] and c["in"], c); await sh("C5_save")
        dls.clear(); await btn("第 2 桿"); c = await card(); check("選「第 2 桿」：卡片還在、換過去，名稱下面跟著寫第 2 桿、原始檔案還是整段", await pg.locator(".vs-seg .on").inner_text() == "第 2 桿" and c["sub"] == ["第 2 桿", "第 2 桿", "整段"], c); q = await pg.evaluate("()=>[...document.querySelectorAll('.vs-seg button,.vs-seg>div')].map(e=>getComputedStyle(e).backgroundColor)"); check("選幾桿的切換不用綠色（綠色只給存檔）", "rgb(21, 128, 61)" not in q, q); await sh("C5_one"); await btn("有軌跡"); await pg.wait_for_timeout(3000); await sh("C6_making"); [await pg.wait_for_timeout(300) for i in range(150) if not dls]; e = await pg.evaluate("()=>window.__swing.lastExport"); check("只存第 2 桿：一桿、有軌跡", len(dls) == 1 and e and e["segs"] == 1 and e["ball"] > 5, (len(dls), e)); m = [q for q in await L() if q["id"] == two["id"]][0]; check("只存一桿不算存過整段", not m["saved"], m); await pg.locator(".sw-ov .sw-cxl").last.click(); await pg.wait_for_timeout(500)
        await pg.locator(".sw-lwhole").click(); await pg.wait_for_timeout(700); await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); c = await card(); check("全段時：沒有「第 N 桿」", c["b"] == ["有軌跡", "只有揮桿", "原始檔案", "取消"], c); q = await pg.evaluate("()=>[...document.querySelectorAll('.vs-go')].map(e=>getComputedStyle(e).backgroundColor)"); check("有軌跡、只有揮桿是綠色「存檔」，原始檔案弱一點", len(q) == 3 and q[0] == q[1] == "rgb(21, 128, 61)" and q[2] != q[0], q)
        dls.clear(); await btn("有軌跡"); [await pg.wait_for_timeout(300) for i in range(250) if not dls]; e = await pg.evaluate("()=>window.__swing.lastExport"); check("全段按「有軌跡」：全部桿、有軌跡、直式", len(dls) == 1 and e["segs"] == two["n"] and e["ball"] > 5 and [e["w"], e["h"]] == [720, 1280], (len(dls), e)); m = [q for q in await L() if q["id"] == two["id"]][0]; check("存了全部：標「已存」", bool(m["saved"]), m); await pg.locator(".sw-ov .sw-cxl").last.click(); await pg.wait_for_timeout(500)
        # 刪一桿
        await pg.locator(".sw-list button").nth(0).click(); await pg.wait_for_timeout(700); await pg.locator(".sw-del").click(); await pg.wait_for_timeout(300); c = await card(); check("回看的「刪除」和暫存區的同一個位置、同一個大小", (lambda r: [round(r["x"]), round(r["width"]), round(r["height"])])(await pg.locator(".sw-del").bounding_box()) == dpos, (await pg.locator(".sw-del").bounding_box(), dpos)); check("「刪除」：一張卡片問「要刪除什麼？」，第 1 桿／整段影片（N 桿）", c and c["n"] == 1 and c["t"] == "要刪除什麼？" and len(c["b"]) == 3 and c["b"][0] == "第 1 桿" and c["b"][1].startswith(f"整段影片（{two['n']} 桿）") and c["b"][2] == "取消" and c["in"] and not c["cut"], c); await sh("C7_delshot"); await btn("第 1 桿"); await pg.wait_for_timeout(900); ft = await pg.locator(".sw-foot").inner_text(); check("刪完：「已刪 1 桿 復原」", re.sub(r"\s", "", ft) == "已刪1桿復原" and not await pg.locator(".sw-lmodal").count(), ft); await sh("C8_undo"); await pg.locator(".sw-undo").click(); await pg.wait_for_timeout(500); check("復原：回來了", await pg.locator(".sw-list button").count() == two["n"])
        # 備註
        await pg.locator(".sw-snote").click(); await pg.wait_for_timeout(300); check("備註的例子", await pg.locator(".sw-lnin").get_attribute("placeholder") == "唸一句：7 鐵兩次 大右曲"); await pg.locator(".sw-lnin").fill("小明 一號木"); await sh("C9_note"); await btn("確認"); await pg.wait_for_timeout(500); await pg.locator(".sw-nback").click(); await pg.locator(".sw-lcard").first.wait_for(); await pg.wait_for_timeout(700); check("備註印在暫存區的卡片", "小明 一號木" in await cd.inner_text()); await sh("D1_note")
        # 刪好幾段
        await pg.locator(".sw-lsel").click(); others = [m for m in await L() if m["id"] != two["id"]]
        for m in others: await pg.locator(f'.sw-lcard[data-id="{m["id"]}"]').click()
        await pg.locator(".sw-ldl").click(); await pg.wait_for_timeout(300); c = await card(); check("刪好幾段：先問", c["t"] == ("刪除這段影片？" if len(others) == 1 else f"刪除 {len(others)} 段影片？"), c); await sh("D5_delmany"); await btn("刪除"); await pg.wait_for_timeout(1000); fs = await ls(); check("刪掉了、檔也刪了、離開選取", len(await L()) == 1 and all(m["opfs"] not in fs for m in others) and await pg.locator(".sw-ladd").is_visible(), (await L(), await ls()))
        await cd.click(); await pg.locator(".sw-tgl").wait_for(timeout=60000); await pg.wait_for_timeout(500); await pg.locator(".sw-del").click(); await pg.wait_for_timeout(300); await btn("整段影片"); await pg.wait_for_timeout(1200); check("回看刪整段（按一次就好）：回到暫存區、空的", len(await L()) == 0 and await pg.locator(".sw-lnone").is_visible())
        # 實驗室
        await pg.goto(BASE + "about.html"); await pg.wait_for_timeout(700); sw = pg.locator(".ab-lab .ab-sw"); check("設定：姿勢（試用）預設關、在除錯模式上面", await sw.get_attribute("aria-checked") == "false" and await pg.evaluate("()=>document.querySelector('.ab-lab').nextElementSibling.classList.contains('ab-dbg')")); await sw.scroll_into_view_if_needed(); await sh("F1_lab"); await sw.click(); check("打開", await sw.get_attribute("aria-checked") == "true" and await pg.evaluate("()=>localStorage.getItem('mi-lab-pose')") == "1"); await sh("F1_lab_on")
        await pg.goto(BASE + "swing.html"); await pg.wait_for_timeout(700); await pg.locator(".sw-plib").click(); await pg.set_input_files(".sw-impin", V[:1]); await pg.locator(".sw-lcard:not(.sw-limp)").wait_for(timeout=60000)
        for i in range(400):
            if (await L())[0]["chk"] == 1: break
            await pg.wait_for_timeout(200)
        await pg.wait_for_timeout(700); await pg.locator(".sw-lcard").first.click(); await pg.locator(".sw-tgl").wait_for(timeout=120000); await pg.wait_for_timeout(700); x = await pg.evaluate(ac); check("實驗室開著：軌跡、姿勢", x == ["軌跡", "姿勢"], x)
        for i in range(240):
            if await pg.evaluate("()=>window.__swing.items.filter(x=>!x.whole).every(x=>x.s.tj)"): break
            await pg.wait_for_timeout(500)
        # 姿勢（2026-12-24）：一顆開關，左下一張小卡、影片上兩條線；小卡不蓋到右邊的鍵和滾輪，關掉就都不見
        await pg.locator(".sw-tgl button", has_text="姿勢").click(); await pg.wait_for_timeout(300); check("姿勢：先寫分析中", "分析中" in await pg.locator(".sw-po").inner_text(), await pg.locator(".sw-po").inner_text())
        for i in range(600):
            if await pg.evaluate("()=>{const S=window.__swing;return !!S.items[S.k].s.po}"): break
            await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(900); q = await pg.evaluate("()=>{const S=window.__swing,o=S.items[S.k].s.po,c=document.querySelector('.sw-po'),r=c.getBoundingClientRect(),h=[...document.querySelectorAll('.sw-tgl button,.sw-jog,.sw-shotbar,.sw-ibar')].filter(e=>getComputedStyle(e).display!=='none'&&e.offsetParent).map(e=>e.getBoundingClientRect()),cv=document.querySelector('.sw-in canvas:nth-of-type(3)');let ink=0;if(cv){const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;for(let i=3;i<d.length;i+=4)ink+=d[i]>0}return {t:c.innerText,ok:o.ok,why:o.why||'',ee:o.ee,up:o.up,ott:o.ott,hit:h.filter(b=>!(b.right<=r.left||b.left>=r.right||b.bottom<=r.top||b.top>=r.bottom)).length,in:r.left>=0&&r.right<=innerWidth,ink,paused:document.querySelector('.sw-stage video').paused,dt:Math.abs(document.querySelector('.sw-stage video').currentTime-S.items[S.k].s.keys.hit)}}")
        check("姿勢：算得出來", q["ok"] and q["ee"] is not None and abs(q["ee"]) < 0.3, q); check("姿勢：小卡有一句結論、不蓋到別的鍵", len(q["t"].strip()) >= 4 and q["hit"] == 0 and q["in"], q); check("姿勢：影片上畫了站姿的線", q["ink"] > 200, q["ink"]); check("姿勢：停在擊球那一格", q["paused"] and q["dt"] < 0.08, q); await sh("F2_pose")
        await pg.locator(".sw-list button").last.click(); await pg.wait_for_timeout(1200); check("姿勢：換一桿照樣開著", await pg.evaluate("()=>getComputedStyle(document.querySelector('.sw-po')).display!=='none'&&document.querySelector('.sw-tgl button.on')!=null"))
        await pg.locator(".sw-tgl button", has_text="姿勢").click(); await pg.wait_for_timeout(500); q = await pg.evaluate("()=>{const c=document.querySelector('.sw-po'),cv=document.querySelector('.sw-in canvas:nth-of-type(3)');let ink=0;const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;for(let i=3;i<d.length;i+=4)ink+=d[i]>0;return {card:getComputedStyle(c).display,ink}}"); check("姿勢：關掉小卡和線都不見", q["card"] == "none" and q["ink"] == 0, q)
        x = await pg.evaluate("()=>[...document.querySelectorAll('.sw-keys button')].filter(b=>b.offsetParent).length"); check("姿勢：左邊沒有那一排關鍵畫面鍵", x == 0, x)
        await pg.evaluate("async()=>{for(const m of await window.__swing.lib.list())await window.__swing.lib.del(m.id);localStorage.removeItem('mi-lab-pose')}"); check("沒有 JS 錯誤", not errs, errs); await b.close()
    print("全部通過" if not fails else f"{len(fails)} 項沒過：{fails}")
asyncio.run(main())
