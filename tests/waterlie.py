# 站在水池邊按＋（定位落在圖上的水池裡）：不能自己把前一桿記成下水（2026-12-23，整場模擬 roundday.py 抓到的）。
# 每一座球場挑一個有水的洞：第 1 桿發球台、第 2 桿的定位放在水池輪廓裡，按＋、確認（或還沒按確認就被關掉）、重新整理：前一桿沒有「結果」、沒有罰桿，這一桿的球位是長草
# 用法：CAD_BASE=http://127.0.0.1:埠 python3 tests/waterlie.py [球場…]（預設 揚昇 南寶）
import asyncio, os, sys
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; CS = sys.argv[1:] or ["揚昇", "南寶"]; ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
def ins(p, P):
    c = False; k = len(P) - 1
    for i in range(len(P)):
        if (P[i][0] > p[0]) != (P[k][0] > p[0]) and p[1] < (P[k][1] - P[i][1]) * (p[0] - P[i][0]) / (P[k][0] - P[i][0]) + P[i][1]: c = not c
        k = i
    return c
def waters(sh):
    """球場檔裡每一洞的水池：[(第幾個分區, 洞號, 水池裡的一點, 發球台)]，離發球台、旗桿都 60 公尺以上"""
    out = []; lay = 0; n1 = 0; h = None; tee = pin = None; W = []; M = lambda a, b: (((a[0] - b[0]) * 111320) ** 2 + ((a[1] - b[1]) * 101000) ** 2) ** .5; pt = lambda t: tuple(float(v) for v in t.split(","))
    def flush():
        for P in W:
            q = (sum(a[0] for a in P) / len(P), sum(a[1] for a in P) / len(P))
            if h and tee and pin and ins(q, P) and M(q, tee) > 60 and M(q, pin) > 60 and M(q, tee) < 420: out.append((lay, h, q, tee)); return
    for L in open(f"{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/data/course_model/{sh}.txt", encoding="utf-8"):
        t = L.split()
        if not t: continue
        if t[0] in ("layout", "area", "hole"):
            flush(); W = []; tee = pin = None; nine = next((x[5:] for x in t if x.startswith("nine=")), ""); n1 += t[0] == "hole" and t[1] == "1"; h = int(t[1]) if t[0] == "hole" and (nine in ("", "A") and (nine or n1 == 1)) else None   # 一打開就走得到的那一區
        elif t[0] == "water": W.append([pt(v) for v in L.split("|")[1].split()])
        elif t[0] in ("tee", "pin") : 
            v = [x for x in L.replace("|", " ").split() if "," in x and x[0].isdigit()]
            if v and t[0] == "tee" and not tee: tee = pt(v[0])
            if v and t[0] == "pin": pin = pt(v[0])
    flush(); return out
MOCK = """window.__p=null;const mk=()=>({coords:{latitude:__p[0],longitude:__p[1],accuracy:4,altitude:null,heading:null,speed:null},timestamp:Date.now()}),G={getCurrentPosition:(a,b)=>setTimeout(()=>__p?a(mk()):b&&b({code:3}),40),watchPosition:a=>{const t=setInterval(()=>__p&&a(mk()),400);return t},clearWatch:t=>clearInterval(t)};Object.defineProperty(navigator,'geolocation',{value:G,configurable:true});try{const s=sessionStorage.getItem('__p');if(s)__p=JSON.parse(s)}catch(e){}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        for sh in CS:
            c = await b.new_context(viewport={"width": 393, "height": 800}, timezone_id="Asia/Taipei", permissions=["geolocation"]); g = await c.new_page(); g.set_default_timeout(8000); g.on("pageerror", lambda e: er.append(str(e))); await g.add_init_script(MOCK)
            at = lambda q: g.evaluate("q=>{window.__p=q;sessionStorage.setItem('__p',JSON.stringify(q))}", q)
            await g.goto(B + "caddie.html"); await g.wait_for_timeout(1200); L = [{"j": a, "h": b_, "q": list(q), "tee": list(t)} for a, b_, q, t in waters(sh)]
            if not L: print("—", sh, "沒有合用的水池"); await c.close(); continue
            for w, conf in [(w, k) for w in L[:2] for k in (1, 0)]:   # conf＝0：＋的面板還沒按確認就被關掉（鎖螢幕、切走）
                await g.goto("about:blank"); await g.goto(B + "caddie.html"); await g.evaluate("()=>{localStorage.clear()}"); await at(w["tee"]); await g.goto("about:blank"); await g.goto(B + "caddie.html#live=" + sh); await g.wait_for_timeout(2500)
                for _ in range(20):   # 走到那一洞
                    n = await g.evaluate("()=>document.querySelector('.cad-hn,.cad-hole,[class*=hno]')?1:0"); t = await g.evaluate("()=>document.body.innerText.replace(/\\s+/g,'')")
                    if f"第{w['h']}洞" in t: break
                    nb = g.locator(".cad-nb.nx").first
                    if not await nb.is_enabled(): break
                    await nb.click(); await g.wait_for_timeout(250)
                    if await g.locator(".cad-msg .askb:not(.ok)").count(): await g.locator(".cad-msg .askb:not(.ok)").first.click(); await g.wait_for_timeout(200)
                await at(w["tee"]); await g.wait_for_timeout(900); await g.click(".cad-add"); await g.wait_for_timeout(300); await g.click(".cad-sheet .finbar .ok"); await g.wait_for_timeout(500)
                await at(w["q"]); await g.wait_for_timeout(1500); await g.click(".cad-add"); await g.wait_for_timeout(300)
                if conf: await g.click(".cad-sheet .finbar .ok")
                await g.wait_for_timeout(900)
                rd = lambda: g.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-shots']).holes;return Object.entries(o).filter(([k,v])=>v.s&&v.s.length).map(([k,v])=>[k,v.pen||0,v.s.map(z=>[z.l||'',z.hz||'',z.pen||0])])}")
                r1 = await rd(); await g.goto("about:blank"); await g.goto(B + "caddie.html"); await g.wait_for_timeout(2000); r2 = await rd(); S = r2[0][2] if r2 else []
                check(f"{sh} {r2[0][0] if r2 else '?'}：站在水池裡按＋{'、確認' if conf else '、沒按確認就被關掉'}：前一桿沒有變成下水", len(S) == 2 and not S[0][1] and not S[0][2] and S[1][0] in ("R", "F"), (r1, r2))
            await c.close()
        check("沒有 JS 錯誤", not er, er[:3]); await b.close(); print("全部通過" if all(ok) else f"沒過 {ok.count(False)} 項"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
