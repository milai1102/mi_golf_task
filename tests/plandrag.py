# 規劃的落點可以拖（使用者 2026-12-23）：壓在落點附近才拖得動、壓別的地方是移動地圖；放開要先問，確認才存；「復原」、換洞、重新整理都回到原本；
# 確認後換洞再回來、重新整理都在；「回到建議」先問再清；到球場上場記錄看到的是自己拖的那一條。
# 用法：plandrag.py [dark|light] [寬度]（CAD_BASE 指定網站，預設 http://localhost:8765）
import asyncio, json, sys, os
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; O = f"/tmp/plandrag_{TH}{W}_"; ok = []
def check(n, c, x=""): ok.append(bool(c)); print("OK " if c else "BAD", n, "" if c else x, flush=True)
HD = "()=>[...document.querySelectorAll('.cad-hd')].map(e=>{const r=e.querySelector('circle:nth-of-type(2)').getBoundingClientRect();return [+e.dataset.h,r.x+r.width/2,r.y+r.height/2,r.width]})"
BR = "()=>[...document.querySelectorAll(innerWidth<900?'.cad-map>.hud.br .r':'div.cad-plan .r')].map(e=>e.innerText.replace(/\\s+/g,' ').trim())"
ST = "()=>JSON.parse(localStorage['mi-caddie-view']||'{\"holes\":{}}').holes"; MSGT = "()=>{const e=document.querySelector('.cad-msg');return e?e.innerText.replace(/\\s+/g,''):''}"; VB = "()=>document.querySelector('.cad-map>svg').getAttribute('viewBox')"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); c = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=TH, permissions=["geolocation"], geolocation={"latitude": 25.0339, "longitude": 121.5645}); g = await c.new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)))
        await g.goto(B + "about.html"); await g.evaluate("t=>{localStorage.clear();localStorage['mi-theme-cad']=t;localStorage['mi-caddie-hint']='1';localStorage['mi-caddie-sched']=JSON.stringify([{d:new Date(Date.now()+3*864e5).toLocaleDateString('sv'),c:'南寶'}])}", TH)
        async def openp():
            await g.goto(B + "caddie.html"); await g.wait_for_timeout(2200)
            if await g.locator(".cad-home").count(): await g.click(".ch-view"); await g.wait_for_timeout(500); await g.locator(".cad-sheet .lv-ls .md-crow").first.click(); await g.wait_for_timeout(1800)
        async def drag(x, y, dx, dy, hold=False, press=420):
            await g.mouse.move(x, y); await g.mouse.down(); await g.wait_for_timeout(press)
            for k in range(1, 9): await g.mouse.move(x + dx * k / 8, y + dy * k / 8); await g.wait_for_timeout(30)
            await g.wait_for_timeout(120)
            if not hold: await g.mouse.up(); await g.wait_for_timeout(350)
        await openp(); a = await g.evaluate(HD); r0 = await g.evaluate(BR); check("第 1 洞：每個落點一顆把手、至少 24 px", len(a) >= 1 and all(z[3] >= 24 for z in a), a); await g.screenshot(path=O + "0.png")
        _, x, y, _w = a[0]; v0 = await g.evaluate(VB)
        await drag(x - 95 if x > 150 else x + 95, y + 10, 30, 40); check("壓在別的地方：移動地圖、落點沒動、沒有存", await g.evaluate(VB) != v0 and await g.evaluate(ST) == {} and await g.evaluate(BR) == r0 and "改到這裡" not in await g.evaluate(MSGT), await g.evaluate(BR))
        await openp(); v0 = await g.evaluate(VB); await drag(x, y, 20, 60, press=40); check("碰到落點就滑（沒有壓住）：移動地圖、落點沒動、不問", await g.evaluate(VB) != v0 and await g.evaluate(BR) == r0 and "改到這裡" not in await g.evaluate(MSGT) and await g.evaluate(ST) == {}, await g.evaluate(BR))
        for nm, lx, ly in (("空白處", x + 70, y + 60), ("落點", x, y)):   # 使用者 2026-12-23：在南寶長按落點，那一點變成起點
            await openp(); await g.mouse.move(lx, ly); await g.mouse.down(); await g.wait_for_timeout(900); await g.mouse.up(); await g.wait_for_timeout(500); check(f"長按{nm}不動：起點還是發球台、右下和原本一樣、沒有存", await g.evaluate(BR) == r0 and await g.evaluate(ST) == {} and len(await g.evaluate(HD)) == len(a), await g.evaluate(BR))
        await openp(); await drag(x + 8, y - 6, 14, 90, True); t = await g.evaluate("()=>document.querySelector('.cad-hdt')&&document.querySelector('.cad-hdt').textContent"); await g.screenshot(path=O + "1drag.png")
        check("拖的時候：把手旁邊寫球桿、碼數、剩幾碼，右下跟著變", bool(t) and "剩" in t and await g.evaluate(BR) != r0, (t, await g.evaluate(BR))); check("拖的時候還沒存", await g.evaluate(ST) == {}); await g.mouse.up(); await g.wait_for_timeout(400)
        m = await g.evaluate(MSGT); check("放開先問「第 1 桿改到這裡？」＋確認／復原，還沒存", "第1桿改到這裡" in m and "確認" in m and "復原" in m and await g.evaluate(ST) == {}, m); await g.screenshot(path=O + "2ask.png")
        await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(400); z = await g.evaluate(HD); check("復原：落點回原位、右下和原本一樣", abs(z[0][1] - x) < 2 and abs(z[0][2] - y) < 2 and await g.evaluate(BR) == r0 and await g.evaluate(ST) == {}, z)
        await drag(x, y, 10, 80); await g.locator(".cad-nb.nx").click(); await g.wait_for_timeout(700); await g.locator(".cad-nb").first.click(); await g.wait_for_timeout(700); check("沒按確認就換洞：回來還是系統的建議、沒有存", await g.evaluate(BR) == r0 and await g.evaluate(ST) == {}, await g.evaluate(BR))
        await drag(x, y, 10, 80); await g.locator(".cad-msg .cad-planq").click(); await g.wait_for_timeout(500); s = await g.evaluate(ST); r1 = await g.evaluate(BR); key = list(s)[0] if s else ""
        check("確認：存進規劃（南寶第 1 洞）、每一桿有位置和球桿、第一桿在發球台", len(s) == 1 and key.startswith("南寶|") and len(s[key]["s"]) >= 2 and all(q["c"] and len(q["p"]) == 2 for q in s[key]["s"]) and s[key]["s"][0]["l"] == "T", s)
        check("右下寫「規劃」、桿數和以前不一樣", r1 != r0 and "規劃" in await g.evaluate("()=>document.querySelector(innerWidth<900?'.cad-map>.hud.br':'div.cad-plan').innerText"), r1); check("右上角出現「回到建議」", "回到建議" in await g.inner_text(".cad-add")); await g.screenshot(path=O + "3ok.png")
        ov = await g.evaluate("()=>{const q=[...document.querySelectorAll('.cad-map>.hud,.cad-map>.cad-gps .cad-add,body>.bksq,.cad-map .cad-here')].filter(e=>e.getClientRects().length).map(e=>[e.className,e.getBoundingClientRect()]);const o=[];q.forEach(([a,r],i)=>q.slice(i+1).forEach(([b,s])=>{if(r.right>s.left+1&&r.left<s.right-1&&r.bottom>s.top+1&&r.top<s.bottom-1)o.push(a+' × '+b)}));return o}"); check("按鍵、建議框沒有互相蓋到", ov == [], ov)
        await g.reload(); await g.wait_for_timeout(2300); check("重新整理：還是自己拖的", await g.evaluate(BR) == r1, await g.evaluate(BR)); a = await g.evaluate(HD)
        if len(a) > 1:
            f0 = a[0]; await drag(a[1][1], a[1][2], 6, 30); a2 = await g.evaluate(HD); check("拖第二個落點：第一個不動", abs(a2[0][1] - f0[1]) < 2 and abs(a2[0][2] - f0[2]) < 2 and "第2桿改到這裡" in await g.evaluate(MSGT), (f0, a2)); await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(300)
        # 點在兩點之間的路線上＝新增（先問）；輕點把手＝拿掉（先問）；點別的地方不動（使用者 2026-12-23：和上場同一套）
        PT = "()=>{const v=document.querySelector('.cad-map>svg'),m=v.getScreenCTM(),q=document.querySelector('polyline.cad-plan').getAttribute('points').trim().split(/\\s+/).map(z=>z.split(',').map(Number)).map(([x,y])=>[x*m.a+m.e,y*m.d+m.f]);return q}"
        L = await g.evaluate(PT); a = await g.evaluate(HD); s0 = await g.evaluate(ST); r = await g.evaluate(BR); mid = [(L[0][0] + a[0][1]) / 2, (L[0][1] + a[0][2]) / 2]
        await g.mouse.click(mid[0] - 75, mid[1]); await g.wait_for_timeout(800); check("點離路線很遠的地方：不問", await g.evaluate(MSGT) == "" and await g.evaluate(ST) == s0, await g.evaluate(MSGT))
        await g.mouse.click(mid[0] + 6, mid[1]); await g.wait_for_timeout(800); m = await g.evaluate(MSGT); check("點路線中間：問「在這裡加一桿？」、還沒存", "在這裡加一桿" in m and await g.evaluate(ST) == s0, m); await g.screenshot(path=O + "3add.png")
        await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(400); check("取消：一樣", await g.evaluate(ST) == s0 and await g.evaluate(BR) == r)
        await g.mouse.move(mid[0] + 6, mid[1]); await g.mouse.down(); await g.wait_for_timeout(700); check("長按路線中間：還沒放手就問要不要加", "在這裡加一桿" in await g.evaluate(MSGT), await g.evaluate(MSGT)); await g.mouse.up(); await g.wait_for_timeout(800); check("放手之後還是同一個問題", "在這裡加一桿" in await g.evaluate(MSGT), await g.evaluate(MSGT))
        await g.locator(".cad-msg .cad-undo.ok").click(); await g.wait_for_timeout(500); s1 = await g.evaluate(ST); b2 = await g.evaluate(HD); check("加一桿：多一個落點、其他落點的位置不變", len(s1[key]["s"]) == len(s0[key]["s"]) + 1 and len(b2) == len(a) + 1 and [z["p"] for z in s1[key]["s"]][2:] == [z["p"] for z in s0[key]["s"]][1:], (s0, s1)); await g.screenshot(path=O + "3added.png")
        await g.wait_for_timeout(900); await g.mouse.click(b2[0][1], b2[0][2]); await g.wait_for_timeout(800); m = await g.evaluate(MSGT); check("輕點把手：問要不要拿掉", "拿掉第1桿的落點" in m, m); await g.locator(".cad-msg .cad-undo.ok").click(); await g.wait_for_timeout(500); s2 = await g.evaluate(ST); check("拿掉：回到原本那幾點", [z["p"] for z in s2[key]["s"]] == [z["p"] for z in s0[key]["s"]] and await g.evaluate(BR) == r, (s2, await g.evaluate(BR), r)); await g.wait_for_timeout(900)
        # 很遠也拖不過最長那支桿；拖到果嶺上不會出錯
        a = await g.evaluate(HD); pin = await g.evaluate("()=>{const e=document.querySelector('.cad-map>svg>polygon').getBoundingClientRect();return [e.x,e.y+e.height]}"); await drag(a[0][1], a[0][2], pin[0] - a[0][1], pin[1] - a[0][2]); r = await g.evaluate(BR); y1 = int("".join(q for q in r[0].split(" ")[-1 if "%" not in r[0] else -2] if q.isdigit()) or 0); check("拖到旗桿那麼遠：第一桿不超過最長的桿、沒有錯誤", 0 < y1 <= 260 and not er, (r, er)); await g.screenshot(path=O + "4far.png"); await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(300)
        # 每一洞都拖一次：不出錯、一定問、復原回原狀
        bad = []; n = 0
        for i in range(18):
            await g.wait_for_timeout(350); a = await g.evaluate(HD); r = await g.evaluate(BR); s0 = await g.evaluate(ST)
            for q in a[:2]:
                n += 1; q = [z for z in await g.evaluate(HD) if z[0] == q[0]][0]; await drag(q[1], q[2], -12, 34); m = await g.evaluate(MSGT)
                if "改到這裡" not in m: bad.append((i, q, m)); continue
                await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(250)
                if await g.evaluate(BR) != r or await g.evaluate(ST) != s0: bad.append((i, "復原", r, await g.evaluate(BR)))
            nx = g.locator(".cad-nb.nx")
            if await nx.is_disabled(): break
            await nx.click()
        check(f"一洞一洞往下、共拖 {n} 次：都有問、復原都回原狀", n >= 9 and not bad, bad[:4])
        # 回到建議
        await openp(); await g.evaluate("()=>0")
        for _ in range(18):
            pv = g.locator(".cad-nb").first
            if await pv.is_disabled(): break
            await pv.click(); await g.wait_for_timeout(250)
        await g.wait_for_timeout(500); check("第 1 洞還是自己拖的", await g.evaluate(BR) == r1, await g.evaluate(BR)); await g.click(".cad-add"); await g.wait_for_timeout(300); check("「回到建議」先問", "回到系統的建議" in await g.evaluate(MSGT) and len(await g.evaluate(ST)) == 1); await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(300); check("取消：還在", len(await g.evaluate(ST)) == 1)
        # 上場記錄：第一桿之前看到自己拖的
        tee = await g.evaluate("()=>null"); keep = await g.evaluate("()=>localStorage['mi-caddie-view']")
        await g.click(".cad-mode"); await g.wait_for_timeout(500); await g.click(".ch-live"); await g.wait_for_timeout(900)
        if await g.locator(".cad-sheet .md-crow").count(): await g.locator(".cad-sheet .md-crow").first.click(); await g.wait_for_timeout(2000)
        md = await g.inner_text(".cad-mode .nm"); check("上場記錄：右下寫「規劃」、球桿和拖的一樣，沒有把手、有「＋」", md == "上場" and "規劃" in await g.evaluate("()=>document.querySelector(innerWidth<900?'.cad-map>.hud.br':'div.cad-plan').innerText") and [q.split(" ")[1] for q in await g.evaluate(BR)] == [q.split(" ")[1] for q in r1] and await g.locator(".cad-hd").count() == 0 and "桿" in await g.inner_text(".cad-add"), (md, await g.evaluate(BR), r1)); await g.screenshot(path=O + "5live.png")
        check("切到上場：規劃一個字都沒動", await g.evaluate("()=>localStorage['mi-caddie-view']") == keep)
        await openp(); await g.click(".cad-mode") if not await g.locator(".cad-home").count() else None; await g.wait_for_timeout(400); await g.click(".ch-view"); await g.wait_for_timeout(500); await g.locator(".cad-sheet .lv-ls .md-crow").first.click(); await g.wait_for_timeout(1500); await g.click(".cad-add"); await g.wait_for_timeout(300); await g.locator(".cad-msg .cad-undo.ok").click(); await g.wait_for_timeout(500); check("回到建議 → 確認：和一開始一樣、右上角不見", await g.evaluate(BR) == r0 and await g.evaluate(ST) == {} and not await g.locator(".cad-add").is_visible(), await g.evaluate(BR))
        check("沒有 JS 錯誤", er == [], er); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
