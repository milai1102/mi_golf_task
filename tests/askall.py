# 每一個會詢問的地方都是同一種對話框（使用者 2026-12-24）：照總圖的編號一個一個真的走進去，核對標題、按鍵、顏色、大小、不超出畫面，按「取消」之後存的資料一個字都沒變；
# 要看著地圖回答的（拖一桿、補一桿、加一桿、拿掉落點、拿掉推桿的位置）是地圖上的小卡片：不蓋到那個點、不壓到建議框和返回。
# 用法：CAD_BASE=http://localhost:8765 askall.py [light|dark] [寬度]；截圖在 /tmp/golf_tests/askall_*
import asyncio, json, math, os, sys, datetime
from playwright.async_api import async_playwright
import cadlib as L
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; os.makedirs("/tmp/golf_tests", exist_ok=True); O = f"/tmp/golf_tests/askall_{TH}{W}_"; ok = []; seen = []
def check(n, c, x=""): ok.append(bool(c)); print("OK " if c else "BAD", n, "" if c else x, flush=True)
DAY = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"; rep = open(R0 + "reports/caddie.html", encoding="utf-8").read(); D = L.fill(json.JSONDecoder().raw_decode(rep[rep.index("const REPORT = ") + 15:])[0]); H1 = next(c for c in next(x for x in D["sections"] if x.get("kind") == "caddie")["data"] if c["short"] == "揚昇")["layouts"][0]["holes"][0]
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H["ll"]; x, y = p; det = a * e - b * d; return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
P = [ll(H1, [H1["tee"][i] + (H1["pin"][i] - H1["tee"][i]) * f for i in (0, 1)]) for f in (0, .45, .75, .93, .985)]
CARD = """()=>{const a=document.querySelectorAll('.ask-card');if(a.length!==1)return {n:a.length};const c=a[0],r=c.getBoundingClientRect(),z=t=>t.replace(/\\u200b/g,'').trim(),cs=e=>getComputedStyle(e),b=[...c.querySelectorAll('button')];return {n:1,t:z(c.querySelector('b').textContent),s:z((c.querySelector('small')||{textContent:''}).textContent),b:b.map(e=>z(e.textContent)),bg:b.map(e=>cs(e).backgroundColor),h:b.map(e=>e.getBoundingClientRect().height),mid:Math.abs((r.left+r.right)/2-innerWidth/2)<2&&Math.abs((r.top+r.bottom)/2-innerHeight/2)<3,in:r.left>=8&&r.right<=innerWidth-8&&r.top>=0&&r.bottom<=innerHeight,w:Math.round(r.width),cut:[...c.children].some(e=>e.scrollWidth>e.clientWidth+1),top:!!document.elementFromPoint((r.left+r.right)/2,r.top+20).closest('.ask-card')}}"""
MAPC = """()=>{const m=document.querySelector('.cad-msg.ask');if(!m)return null;const r=m.getBoundingClientRect(),b=[...m.querySelectorAll('button')],hit=s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).map(e=>e.getBoundingClientRect()).some(q=>q.right>r.left+1&&q.left<r.right-1&&q.bottom>r.top+1&&q.top<r.bottom-1);return {t:m.querySelector('span').textContent.replace(/\\u200b/g,''),b:b.map(e=>e.textContent.replace(/\\u200b/g,'')),bg:getComputedStyle(b[0]).backgroundColor,w:r.width,r:[r.left,r.top,r.right,r.bottom],hud:hit('.cad-map>.hud.br')||hit('body>.bksq')||hit('.cad-map .cad-add'),cut:b.some(e=>e.scrollWidth>e.clientWidth+1)}}"""
SNAP = "()=>{const o={};Object.keys(localStorage).filter(k=>/^mi-/.test(k)&&!/log|gps-last|last-page|-last$|swing|ptabs|persist|mi-use/.test(k)).sort().forEach(k=>o[k]=localStorage[k]);return JSON.stringify(o)}"
GREEN = "rgb(21, 128, 61)"; RED = "rgb(220, 38, 38)"
CI = "()=>[...document.querySelectorAll('.cad-map>svg circle[data-i]')].map(e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})"
HD = "()=>[...document.querySelectorAll('.cad-hd')].map(e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def ctx(geo, perm=True):
            c = await b.new_context(viewport={"width": W, "height": 760 if W < 900 else 860}, device_scale_factor=2 if W < 900 else 1, color_scheme=TH, timezone_id="Asia/Taipei", accept_downloads=True, **(dict(permissions=["geolocation"], geolocation={"latitude": geo[0], "longitude": geo[1], "accuracy": 5}) if perm else {})); g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("t=>{localStorage.clear();localStorage.__cad_pluspanel=1;localStorage['mi-theme']=t;localStorage['mi-theme-cad']=t}", TH); return c, g
        async def go(g, u, ms=2300): await g.goto("about:blank"); await g.goto(B + u); await g.wait_for_timeout(ms)
        async def tap(g, s, ms=500): await g.locator(s).first.click(); await g.wait_for_timeout(ms)
        async def ask(g, name, title, btns, red=False, sub=None, cancel=True, same=True):
            """name＝總圖的編號和名字。已經跳出來了：核對、截圖、按取消、資料沒變"""
            for i in range(20):
                a = await g.evaluate(CARD)
                if a["n"]: break
                await g.wait_for_timeout(100)
            await g.wait_for_timeout(300); a = await g.evaluate(CARD)   # 等進場動畫停
            good = a["n"] == 1 and (a["t"] == title if isinstance(title, str) else title(a["t"])) and a["b"] == btns and a["bg"][0] == (RED if red else GREEN) and (len(btns) == 1 or a["bg"][1] in ("rgba(0, 0, 0, 0)", "transparent")) and a["mid"] and a["in"] and a["w"] == min(320, W - 48) and not a["cut"] and a["top"] and all(h >= 44 for h in a["h"]) and (sub is None or sub in a["s"])
            check(f"{name}：「{a.get('t')}」{'／'.join(a.get('b') or [])}", good, a); seen.append(name); await g.screenshot(path=O + name.split(" ")[0] + ".png")
            if not cancel or not a["n"]: return
            s0 = await g.evaluate(SNAP); await g.mouse.click(6, 300); await g.wait_for_timeout(120); still = await g.locator(".ask-card").count(); await g.locator(".ask-card button").last.click(); await g.wait_for_timeout(400); s1 = await g.evaluate(SNAP); check(f"   {name}：點外面不關、取消之後資料沒變", still == 1 and (s0 == s1 or not same) and not await g.locator(".ask-card").count(), (still, [k for k in json.loads(s1) if json.loads(s0).get(k) != json.loads(s1)[k]]))
        async def mapask(g, name, title, btns, pt):
            for i in range(20):
                a = await g.evaluate(MAPC)
                if a: break
                await g.wait_for_timeout(100)
            await g.wait_for_timeout(300); a = await g.evaluate(MAPC); f = a and not (a["r"][0] < pt[0] < a["r"][2] and a["r"][1] < pt[1] < a["r"][3]); check(f"{name}（地圖上的小卡片）：「{(a or {}).get('t')}」{'／'.join((a or {}).get('b') or [])}，不蓋到那個點、不壓到建議框", bool(a) and a["t"] == title and a["b"] == btns and a["bg"] == GREEN and a["w"] <= 240 and f and not a["cut"] and (W >= 900 or not a["hud"]), (a, pt)); seen.append(name); await g.screenshot(path=O + name.split(" ")[0] + ".png")
            s0 = await g.evaluate(SNAP); await g.wait_for_timeout(3600); on = await g.evaluate(MAPC); check(f"   {name}：不會自己消失（4 秒後還在）", bool(on)); await g.locator(".cad-msg .askb:not(.ok)").click(); await g.wait_for_timeout(500); s1 = await g.evaluate(SNAP); check(f"   {name}：按「{btns[1]}」資料沒變", s0 == s1, [k for k in json.loads(s1) if json.loads(s0).get(k) != json.loads(s1)[k]])
        async def drag(g, q, dx, dy):
            await g.mouse.move(*q); await g.mouse.down(); await g.wait_for_timeout(600)
            for k in range(1, 9): await g.mouse.move(q[0] + dx * k / 8, q[1] + dy * k / 8); await g.wait_for_timeout(30)
            await g.mouse.up(); await g.wait_for_timeout(400); return [q[0] + dx, q[1] + dy]
        HOME = (25.0339, 121.5645)
        print("— 規劃"); c, g = await ctx(HOME); await g.evaluate("d=>{localStorage['mi-caddie-sched']=JSON.stringify([{c:'揚昇',d,t:1}])}", DAY(1)); await go(g, "caddie.html"); await tap(g, ".ch-view"); await tap(g, ".cad-sheet .lv-ls .md-crow", 1900)
        q = await drag(g, (await g.evaluate(HD))[0], 12, 60); await mapask(g, "24 拖落點", "第 1 桿改到這裡？", ["確認", "復原"], q)
        PT = "()=>{const v=document.querySelector('.cad-map>svg'),m=v.getScreenCTM(),q=document.querySelector('polyline.cad-plan').getAttribute('points').trim().split(/\\s+/).map(z=>z.split(',').map(Number)).map(([x,y])=>[x*m.a+m.e,y*m.d+m.f]);return q}"
        await g.wait_for_timeout(800); l = await g.evaluate(PT); a = await g.evaluate(HD); q = [(l[0][0] + a[0][0]) / 2 + 4, (l[0][1] + a[0][1]) / 2]; await g.mouse.click(*q); await mapask(g, "27 點路線", "在這裡加一桿？", ["加一桿", "取消"], q)
        await g.wait_for_timeout(800); await g.mouse.click(*q); await g.wait_for_timeout(700); await g.locator(".cad-msg .askb.ok").click(); await g.wait_for_timeout(1500); q = (await g.evaluate(HD))[0]; await g.mouse.click(*q); await mapask(g, "28 點落點", "拿掉第 1 桿的落點？", ["拿掉", "取消"], q)
        await g.wait_for_timeout(600); await tap(g, ".cad-add"); await ask(g, "26 回到建議", "回到系統的建議？", ["回到建議", "取消"])
        await tap(g, ".cad-here", 700); await g.locator(".rs-rml", has_text="行事曆").click(); await ask(g, "30 從行事曆拿掉", lambda t: t.startswith("從行事曆拿掉 揚昇"), ["拿掉", "取消"], True)
        await g.locator(".rs-rml", has_text="重置").click(); await ask(g, "30 重置規劃", "重置揚昇的規劃？", ["重置", "取消"], True, "1 洞"); await L.sheet_cxl(g)
        await tap(g, ".cad-hole"); await g.locator(".rs-rml", has_text="清掉").click(); await ask(g, "32 清掉一洞", "清掉第 1 洞的規劃？", ["清掉", "取消"], True);
        await g.evaluate("()=>{const x=document.querySelector('.cad-sheet .hd .x');x&&x.click()}"); await tap(g, ".cad-add"); await g.locator(".ask-ok").click(); await g.wait_for_timeout(500); check("26 按「回到建議」：真的清掉", json.loads(await g.evaluate("()=>localStorage['mi-caddie-view']"))["holes"] == {}); await c.close()
        print("— 過去"); c, g = await ctx(HOME); await g.evaluate("async()=>{localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}"); await go(g, "caddie.html#open=2026-12-18|揚昇", 3500)
        q = (await g.evaluate(CI))[1]; await g.mouse.move(*q); await g.mouse.down(); await g.wait_for_timeout(700); await g.mouse.up(); await ask(g, "36 修改這一場", "修改這一場？", ["修改", "取消"]); await g.mouse.move(*q); await g.mouse.down(); await g.wait_for_timeout(700); await g.mouse.up(); await g.locator(".ask-ok").click(); await g.wait_for_timeout(900)
        q = await drag(g, (await g.evaluate(CI))[1], 14, 22); await mapask(g, "38 拖一桿", "第 2 桿移到這裡？", ["確認", "復原"], q); await g.wait_for_timeout(900); z = await g.evaluate(CI); q = [(z[0][0] + z[1][0]) / 2, (z[0][1] + z[1][1]) / 2]; await g.mouse.click(*q); await mapask(g, "39 補一桿", "補第 2 桿？", ["補一桿", "取消"], q)
        await tap(g, ".cad-here"); await ask(g, "40 刪除這一場", "刪除 12/18 揚昇？", ["刪除", "取消"], True, "刪了就沒有了"); await tap(g, ".cad-card", 700); t = await g.inner_text(".cad-sheet .box"); check("41 成績明細：沒有清空、測試紀錄、複製紀錄", "104 桿" in t.replace("​", "") and not any(x in t for x in ("清空", "測試紀錄", "複製", "補記"))); await g.screenshot(path=O + "41.png"); await c.close()
        print("— 上場"); c, g = await ctx(P[0]); await go(g, "caddie.html", 3000); await tap(g, ".ch-live", 1800); check("1 在球場按上場記錄：直接進地圖", await g.locator(".cad-mode").get_attribute("data-m") == "live" and not await g.locator(".cad-sheet .box").count())
        for i in range(4):
            await c.set_geolocation({"latitude": P[i][0] + 1e-6, "longitude": P[i][1], "accuracy": 5}); await g.wait_for_timeout(2300); await tap(g, ".cad-add", 450); await L.sheet_ok(g); await g.wait_for_timeout(400)
        await c.set_geolocation({"latitude": P[4][0], "longitude": P[4][1], "accuracy": 5}); await g.wait_for_timeout(2300); await tap(g, ".cad-add"); ti = await g.inner_text(".cad-sheet .hd b"); await g.locator(".cad-sheet .lies button[data-l=G]").click(); on = await g.evaluate("()=>[...document.querySelectorAll('.cad-sheet .on')].map(e=>e.textContent)"); okb = await g.inner_text(".cad-sheet .finbar .ok"); check("10 果嶺：和平常記一桿同一張面板、球桿自動選推桿、按「確認」", on == ["果嶺", "正常", "推桿"] and okb == "確認" and "5" in ti, (on, okb, ti)); await g.screenshot(path=O + "10.png"); await L.sheet_ok(g); await g.wait_for_timeout(600)
        r = await g.evaluate("()=>JSON.parse(localStorage['mi-caddie-shots']).holes['揚昇|0|1']"); check("10 記好：還是 4 桿、有推桿的位置", len(r["s"]) == 4 and bool(r.get("pp")), r); y = await g.inner_text(".hud.br .r.done[data-n='4']" if W < 900 else "div.cad-plan .r.done[data-n='4']"); check("10 切上果嶺那一桿有真的碼數", any(ch.isdigit() for ch in y.split()[-1]) and "估" not in y, y)
        row4 = ".hud.br .r.done[data-n='4']:visible"; await tap(g, row4); check("11 修改這一桿：沒有小字說明", not await g.locator(".cad-sheet .hint").count()); await tap(g, ".hd .dl", 300); await ask(g, "12 刪一桿", "刪除第 4 桿？", ["刪除", "取消"], True); await L.sheet_cxl(g); await g.wait_for_timeout(300)
        q = await drag(g, (await g.evaluate(CI))[-1], -12, 18); await mapask(g, "13 拖一桿", "第 4 桿移到這裡？", ["確認", "復原"], q)
        bx = await g.evaluate("()=>{const e=document.querySelector('svg .cad-pp circle').getBoundingClientRect();return [e.x+e.width/2,e.y+e.height/2]}"); await g.wait_for_timeout(900); await g.mouse.click(*bx); await g.wait_for_timeout(800)
        if await g.locator(".cad-msg.ask").count(): await mapask(g, "Q 推桿的位置", "拿掉推桿的位置？", ["拿掉", "取消"], bx)
        else: await L.sheet_cxl(g)
        await tap(g, ".cad-nb.nx"); await ask(g, "14 沒記成績就換洞", "第 1 洞的成績還沒記", ["記成績", "先跳過"], cancel=False); await g.locator(".ask-ok").click(); await g.wait_for_timeout(500); t = await g.inner_text(".cad-sheet .box"); check("15 記錄成績：沒有「記推桿起點」", "記錄成績" in t.replace("​", "") and "推桿起點" not in t); await L.sheet_cxl(g); await g.wait_for_timeout(700); await tap(g, "body>.bksq"); await tap(g, ".ch-del", 300); await ask(g, "6 刪除今天", "刪除今天的揚昇？", ["刪除", "取消"], True, "刪了就沒有了")
        await g.evaluate("()=>__cadChange()"); await g.wait_for_timeout(800); n = [x.replace("​", "").split("\n") for x in await g.locator(".lv-ls .md-crow").all_inner_texts()]; check("5 換到哪一座：最近的一座（不是現在這一座）＋選球場＋新增球場", len(n) == 3 and n[0][0] != "揚昇" and "公里" in n[0][1] and n[1][0] == "選球場" and n[2][0] == "＋ 新增球場", n); await c.close()
        c, g = await ctx(HOME); await go(g, "caddie.html"); await tap(g, ".ch-live", 1200); n = [x.replace("​", "").split("\n") for x in await g.locator(".lv-ls .md-crow").all_inner_texts()]; check("2 今天打哪一座：最近的一座＋選球場＋新增球場", len(n) == 3 and "公里" in n[0][1] and n[1][0] == "選球場" and n[2][0] == "＋ 新增球場", n); await g.screenshot(path=O + "2.png"); await c.close()
        c, g = await ctx(HOME, False); await go(g, "caddie.html#live=揚昇", 3000); await ask(g, "18 沒有定位權限", "沒有定位權限", ["知道了"], sub="允許"); await c.close()
        print("— 成績、設定"); c, g = await ctx(HOME); await go(g, "index.html", 1200); await g.locator(".lfirst button", has_text="看範例").first.click(); await g.wait_for_timeout(2500); await g.locator("body>.bksq").click(); await g.wait_for_timeout(1500); check("範例：右下角「返回」就回到自己的（手機沒有「範例」鍵，2026-12-26）", not await g.evaluate("()=>AV.on()") and await g.locator("#ptabs").is_visible())
        await g.evaluate("()=>{localStorage['mi-caddie-ref']='{}'}"); await go(g, "about.html#backup", 900)
        async with g.expect_download() as dl: await g.locator(".bk-b.go").first.click()
        fp = O + "bk.json"; await (await dl.value).save_as(fp)
        async with g.expect_file_chooser() as fc: await g.locator(".bk-b", has_text="匯入備份").click()
        await (await fc.value).set_files(fp); await ask(g, "匯入備份", "放回這個備份？", ["放回來", "取消"], sub="匯出")
        await g.evaluate("()=>sessionStorage.setItem('mi-upd','1')"); await g.reload(); await g.wait_for_timeout(800); await ask(g, "更新後", lambda t: t.startswith("已更新到 v"), ["確定"], sub="這一版的日期"); await c.close()
        check("沒有 JS 錯誤", not er, er); await b.close()
asyncio.run(main()); print(f"看過 {len(seen)} 種詢問；" + ("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")); sys.exit(0 if all(ok) else 1)
