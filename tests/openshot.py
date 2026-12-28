# 上場中每次打開 App 都問「新增擊球點／取消」（使用者 2026-12-28，docs/2026-12/2026-12-28_打開就問新增一桿.md；src/web/openshot.js）
# 用法：CAD_BASE=http://127.0.0.1:埠 openshot.py [light|dark] [寬度]；截圖在 /tmp/golf_tests/openshot_*.png
import asyncio, json, os, sys
A = sys.argv[1:]; TH = "dark" if "dark" in A else "light"; W = next((int(x) for x in A if x.isdigit()), 393); sys.argv = sys.argv[:1]
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import quickcam as Q  # noqa
B = Q.B; O = f"/tmp/golf_tests/openshot_{TH}{W}_"; ok = []; CI = Q.CI
def check(n, c, x=""): ok.append((bool(c), n)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
VIS = "(()=>{let v='visible';const g=Object.getOwnPropertyDescriptor(Document.prototype,'visibilityState').get,f=()=>g.call(document)==='hidden'?'hidden':v;Object.defineProperty(document,'visibilityState',{get:f});Object.defineProperty(document,'hidden',{get:()=>f()!=='visible'});window.__vis=x=>{v=x;document.dispatchEvent(new Event('visibilitychange'))}})()"
OQ = "()=>{const e=document.querySelector('.oq');return e?{k:e.className,t:e.getAttribute('aria-label'),d:(x=>x?x.textContent:'')(e.querySelector('.ok b')),b:[...e.querySelectorAll('.go,button')].map(b=>b.textContent)}:null}"
SH = "()=>{const o=JSON.parse(localStorage['mi-caddie-shots']||'{}').holes||{};const r={};for(const k in o)r[k]=[(o[k].s||[]).length,!!o[k].pp,o[k].on,(o[k].s||[]).map(z=>z.c),!!(o[k].s||[]).find(z=>z.wf)];return r}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def new(st, gps, page="caddie.html", first=False, perm=True):
            c = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, color_scheme=TH, timezone_id="Asia/Taipei", geolocation={"latitude": gps[0], "longitude": gps[1], "accuracy": 4}, permissions=["geolocation"] if perm else []); await c.add_init_script(VIS)
            g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("([o,t])=>{localStorage.clear();for(const k in o)localStorage[k]=o[k];localStorage['mi-gps-ok']='1';localStorage['mi-theme-cad']=t}", [st, TH])
            if first: await g.evaluate("()=>sessionStorage.clear()")
            await g.goto(B + page); await g.wait_for_timeout(2200); return c, g
        async def reopen(g, ms=900): await g.evaluate("()=>__vis('hidden')"); await g.wait_for_timeout(300); await g.evaluate("()=>__vis('visible')"); await g.wait_for_timeout(ms); return await g.evaluate(OQ)
        async def nav(g, u): await g.evaluate("()=>__vis('hidden')"); await g.goto(B + u); await g.wait_for_timeout(1000)
        S = lambda **k: Q.state("礁溪", 0, k.pop("h", 5), **k); at = lambda X, f: Q.ll(X, Q.along(X, f)); Y = [(0, h) for h in range(1, 5)]
        o, X = S(done=Y, shots=1); c, g = await new(o, at(X, .5)); check("站內換頁、剛載入：不問", await g.evaluate(OQ) is None)
        r = await reopen(g); check("回到畫面：第 5 洞　新增擊球點／取消", r and r["t"] == "第 5 洞" and r["b"] == ["新增擊球點", "取消"], r); await g.screenshot(path=O + "ask.png")
        m = await g.evaluate("()=>{const q=s=>document.querySelector('.oq '+s).getBoundingClientRect(),g=q('.go'),n=q('.no'),s=q('.go span');return [g.left>=0&&g.right<=innerWidth,n.bottom<=innerHeight&&g.top>=0,g.height>=260&&g.width>=300,n.height>=70&&n.width>=180,n.top-g.bottom>=16,s.left>g.left+8&&s.right<g.right-8]}"); check("放得下、鍵夠大、兩顆隔開、字不超出", all(m), m)
        SWI = await g.evaluate("()=>{const i=document.querySelector('.oq .go input[type=checkbox][switch]'),d=i&&i.parentNode.getBoundingClientRect(),r=i&&i.getBoundingClientRect();return !!i&&Math.abs(r.width-d.width)<2&&Math.abs(r.height-d.height)<2&&document.elementFromPoint(d.left+20,d.top+20)===i&&document.elementFromPoint(d.right-20,d.bottom-20)===i}")
        n0 = await g.evaluate(SH); await g.locator(".oq .no").click(); check("取消：收起來、什麼都沒記", await g.evaluate(OQ) is None and await g.evaluate(SH) == n0)
        await reopen(g); await g.mouse.click(200, 12); await g.wait_for_timeout(300); check("點卡片外面：收起來、沒記", await g.evaluate(OQ) is None and await g.evaluate(SH) == n0); await g.evaluate("()=>document.querySelectorAll('.cad-msg button').forEach(b=>/取消/.test(b.textContent)&&b.click())")
        await reopen(g); await g.wait_for_timeout(14000); r = await g.evaluate(OQ); check("放著不動：一直在、沒按就沒記", r and await g.evaluate(SH) == n0, r)
        await g.locator(".oq .go").click(); await g.wait_for_timeout(500); r = await g.evaluate(OQ); s = await g.evaluate(SH); check("新增：馬上記第 2 桿、不開面板、寫「已新增擊球點」", r and (r["d"] in ("已新增擊球點", "定位中…")) and s["礁溪|0|5"][0] == 2 and await g.evaluate("()=>document.querySelector('.cad-sheet').hidden"), (r, s.get("礁溪|0|5"))); await g.screenshot(path=O + "done.png")
        check("按下去響一聲、鍵上面是系統的開關（iPhone 會震）", await g.evaluate("()=>window.__oqDing") == 1 and SWI)
        check("大勾那一下沒有任何鍵可以誤按", r["b"] == [], r); await g.mouse.click(196, 640); await g.wait_for_timeout(150); check("馬上再點一下不算：大勾還在、點也還在", await g.evaluate(OQ) is not None and (await g.evaluate(SH))["礁溪|0|5"][0] == 2)
        await g.wait_for_timeout(900); await g.mouse.click(196, 640); await g.wait_for_timeout(200); check("0.8 秒後點一下就收起來", await g.evaluate(OQ) is None); c1 = await g.evaluate("()=>window.__oqChime||0"); await reopen(g); check("再打開：跳出來也有一聲", await g.evaluate("()=>window.__oqChime") == c1 + 1); await g.locator(".oq .no").click()
        await g.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-shots']);o.holes['礁溪|0|5'].s.pop();localStorage['mi-caddie-shots']=JSON.stringify(o)}"); await g.evaluate("()=>__vis('hidden')"); await g.reload(); await g.wait_for_timeout(2500)
        await reopen(g); await g.locator(".oq .go").click(); await g.wait_for_timeout(600); q = at(X, .5001); await c.set_geolocation({"latitude": q[0], "longitude": q[1], "accuracy": 4}); await g.wait_for_timeout(6000); check("定位好了 5 秒自己收起來", await g.evaluate(OQ) is None)
        # 果嶺上也一樣按：記成績 2 ON → 第 3 點搬到推桿的位置
        q = Q.ll(X, X["pin"]); await c.set_geolocation({"latitude": q[0], "longitude": q[1], "accuracy": 3}); await g.wait_for_timeout(1500); r = await reopen(g, 1500); await g.locator(".oq .go").click(); await g.wait_for_timeout(700); s = await g.evaluate(SH); check("果嶺上按：先記成第 3 桿", s["礁溪|0|5"][0] == 3 and not s["礁溪|0|5"][1], s["礁溪|0|5"]); await reopen(g); await g.locator(".oq .go").click(); await g.wait_for_timeout(700)
        await g.locator(".cad-finb").click(); await g.wait_for_timeout(400); on = await g.evaluate("()=>document.querySelector('.cad-sheet .nums button.on').textContent"); check("記成績先選好 2 ON（果嶺那一點不算）", on == "2", on)
        for i, v in ((1, "2"), (2, "5")): await g.locator(".cad-sheet .nums").nth(i).get_by_text(v, exact=True).click(); await g.wait_for_timeout(120)
        await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(600); s = await g.evaluate(SH); pq = await g.evaluate("()=>(JSON.parse(localStorage['mi-caddie-shots']).holes['礁溪|0|5'].pq||[]).length"); check("完成：2 桿、果嶺第一點＝開始推桿、第二點＝推桿的點、2 ON", s["礁溪|0|5"][:3] == [2, True, 2] and pq == 1, (s["礁溪|0|5"], pq))
        # 記完成績：下一次問的是下一洞第 1 桿，按了自己換過去
        r = await reopen(g); check("這一洞記完：問第 6 洞", r and r["t"] == "第 6 洞" and r["b"][0] == "新增擊球點", r); await g.locator(".oq .go").click(); await g.wait_for_timeout(900); s = await g.evaluate(SH); h = await g.evaluate("()=>document.querySelector('.cad-hole').textContent.replace(/\\s/g,'')"); check("新增：換到第 6 洞、記第 1 桿、第 5 洞不動", s.get("礁溪|0|6", [0])[0] == 1 and s["礁溪|0|5"][0] == 2 and "第6洞" in h, (s, h))
        # 別頁：成績、影片、設定都問；按了到桿弟記好
        for pg in ("index.html", "swing.html", "about.html"):
            await nav(g, pg); a0 = await g.evaluate(OQ); r = await reopen(g); check(f"{pg}：換頁不問、回到畫面才問第 6 洞", a0 is None and r and r["b"][0] == "新增擊球點" and r["t"] == "第 6 洞", (a0, r)); await g.screenshot(path=O + pg[:5] + ".png"); pg == "about.html" or await g.locator(".oq .no").click()
        await g.locator(".oq .go").click(); await g.wait_for_url("**/caddie.html*"); await g.wait_for_timeout(2600); r = await g.evaluate(OQ); s = await g.evaluate(SH); check("別頁按新增：到桿弟、記好第 2 桿、只記一桿", s["礁溪|0|6"][0] == 2 and r and (r["d"] in ("已新增擊球點", "定位中…")), (r, s["礁溪|0|6"]))
        await g.evaluate("()=>__vis('hidden')"); await g.reload(); await g.wait_for_timeout(2500); r = await g.evaluate(OQ); s = await g.evaluate(SH); check("重新整理：不再記、不問", s["礁溪|0|6"][0] == 2 and r is None, (r, s["礁溪|0|6"])); await g.screenshot(path=O + "reload.png")
        await g.locator("body>.bksq").click(); await g.wait_for_timeout(500); r = await reopen(g, 2300); check("停在三張圖卡：照樣問第 6 洞", r and r["b"][0] == "新增擊球點", r); await g.locator(".oq .go").click(); await g.wait_for_timeout(3500); s = await g.evaluate(SH); check("三張圖卡按新增：回到第 6 洞記好", s["礁溪|0|6"][0] == 3, s["礁溪|0|6"])
        await c.close()
        # App 被關掉重開
        o, X = S(done=Y, shots=2); o["__mi_sa"] = "1"; o["mi-last-page"] = json.dumps({"p": "caddie.html", "t": 1}); o["mi-live-q"] = json.dumps({"d": Q.TD, "c": "礁溪", "h": 5, "n": 3, "ask": 0}); c, g = await new(o, at(X, .8), "index.html", first=True); r = await g.evaluate(OQ); check("App 重開（從成績跳回桿弟）：問第 3 桿", r and r["b"][0] == "新增擊球點" and "caddie" in g.url, (r, g.url)); await c.close()
        # 不看人在哪裡：在家按上場就能試
        o, X = S(done=Y, shots=1); c, g = await new(o, (25.03, 121.5)); r = await reopen(g, 1500); check("在家按上場試：照樣問", r and r["b"][0] == "新增擊球點", r); await g.locator(".oq .go").click(); await g.wait_for_timeout(700); check("在家新增：記得到", (await g.evaluate(SH))["礁溪|0|5"][0] == 2); await g.locator("body>.bksq").click(); await g.wait_for_timeout(400); await g.mouse.click(5, 5); await g.locator(".ch-del").first.click(); await g.locator(".ask-ok").click(); await g.wait_for_timeout(500); r = await reopen(g, 2500); check("刪掉這一場之後：不問", r is None, r); await c.close()
        o, X = S(done=[(0, h) for h in range(1, 18)], shots=2, score=(2, 2), h=18); c, g = await new(o, at(X, .9)); r = await reopen(g, 2500); check("18 洞都記完：不問", r is None, r); await c.close()
        o, X = S(done=Y, shots=1); c, g = await new({"mi-caddie": o["mi-caddie"], "__cad_noask": "1"}, (25.03, 121.5)); r = await reopen(g, 2500); check("沒有在上場：不問", r is None, r); await c.close()
        o, X = S(done=Y, shots=1); c, g = await new(o, at(X, .5), perm=False); r = await reopen(g, 2500); check("沒給定位權限：照樣問", r and r["b"][0] == "新增擊球點", r); await c.close()
        # 九洞組合：前九打完、後九還沒選
        B9 = [(2, h) for h in range(1, 9)]; o, X = Q.state("南寶", 2, 9, done=B9, shots=3, score=(3, 2), nine=([2, 0], None)); c, g = await new(o, at(X, .9)); r = await reopen(g); check("後九還沒選：問的是「選後九」", r and r["b"][0] == "選後九", r); n0 = await g.evaluate(SH); await g.locator(".oq .go").click(); await g.wait_for_timeout(500); check("打開選區的面板、還沒記", await g.evaluate("()=>!document.querySelector('.cad-sheet').hidden&&/後九/.test(document.querySelector('.cad-sheet').textContent)") and await g.evaluate(SH) == n0); await g.screenshot(path=O + "back9.png")
        await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(1200); r = await g.evaluate(OQ); check("選完接著問後九第 1 桿", r and r["b"][0] == "新增擊球點", r); await g.locator(".oq .go").click(); await g.wait_for_timeout(900); s = await g.evaluate(SH); check("記在後九第 1 洞", sum(v[0] == 1 and k not in n0 for k, v in s.items()) == 1, list(s.items())[-3:]); await c.close()
        # 「＋」照舊：開面板
        o, X = S(done=Y, shots=1); c, g = await new(o, at(X, .5)); await g.locator(".cad-add").click(); await g.wait_for_timeout(400); check("地圖上的「＋」照舊開面板", await g.evaluate("()=>!!document.querySelector('.cad-sheet .clubs3')")); await c.close()
        check("沒有程式錯誤", not er, er); await b.close(); bad = [n for x, n in ok if not x]; print(f"{len(ok)-len(bad)}/{len(ok)}", "全部通過" if not bad else bad)
asyncio.run(main())
