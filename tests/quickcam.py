# 上場記錄的手機版面（左下「錄影」、右下成績一小格）和「錄影」來回（使用者 2026-12-25，docs/2026-12/2026-12-25_桿弟錄影鍵與成績收合.md）
# 用法：CAD_BASE=http://127.0.0.1:埠 quickcam.py [align|layout|others|panel|tee|run|temp|past|over|cam …]（不寫＝全部；layout 約 4 分鐘、cam 約 1.5 分鐘）；截圖在 $MI_OUT（預設 /tmp/golf_tests/）quickcam_*.png
import re, asyncio, os, sys, json, datetime, time
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"; sys.path.insert(0, R0 + "tests"); import cadlib  # noqa
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; O = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(O, exist_ok=True); O += "quickcam_"; ok = []; WHAT = sys.argv[1:] or ["align", "layout", "others", "panel", "tee", "run", "temp", "past", "swap", "over", "spot", "moved", "cam"]
TD = datetime.date.today().isoformat()
def check(n, c, x=""):
    ok.append(bool(c))
    print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
rep = open(R0 + "reports/caddie.html", encoding="utf-8").read(); D = cadlib.fill(json.JSONDecoder().raw_decode(rep[rep.index("const REPORT = ") + 15:])[0]); DATA = next(x for x in D["sections"] if x.get("kind") == "caddie")["data"]
CI = lambda sh: next(i for i, c in enumerate(DATA) if c["short"] == sh)
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H["ll"]; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def along(H, f): return [H["tee"][i] + (H["pin"][i] - H["tee"][i]) * f for i in (0, 1)]
CK = [k for k, v in D["abbr"].items() if v in ("1W", "H", "6i", "8i")]
def state(sh, j, h, done=(), shots=0, score=None, nine=None, miss=()):
    """今天在 sh 第 j 區第 h 洞（洞號）；done＝[(j, 洞號)…] 已經記好的；shots＝這一洞打了幾桿；score＝(on, putts)"""
    C = DATA[CI(sh)]; L = C["layouts"][j]; t0 = 1000 * int(datetime.datetime.now().timestamp()) - 9000000; H = {}
    for i, (dj, dh) in enumerate(done):
        if (dj, dh) in miss: continue
        X = next(x for x in C["layouts"][dj]["holes"] if x["h"] == dh); on = X["par"] - 2 + [1, 0, 1, 2, 0, 1, 1, 3, 0][i % 9]
        H[f"{sh}|{dj}|{dh}"] = {"s": [{"p": [round(v) for v in X["tee"]], "c": "一號木桿", "l": "T", "t": t0 + i * 400000}], "pen": 0, "on": on, "putts": [2, 1, 2, 2, 3, 2][i % 6], "steps": 5, "st": t0 + i * 400000 + 200000, "ed": t0 + i * 400000 + 200000}
    X = next(x for x in L["holes"] if x["h"] == h)
    if shots or score:
        s = [{"p": [round(v) for v in along(X, k / max(1, shots) * .93)], "c": ([CK[0]] + CK[1:4] * 9)[k], "l": "T" if not k else "R", "t": t0 + 8000000 + k * 60000, "f": [*ll(X, along(X, k / max(1, shots) * .93)), 5] if X.get("ll") else None} for k in range(shots)]
        H[f"{sh}|{j}|{h}"] = {"s": s, "pen": 0, "putts": None, "on": None, "steps": None} if not score else {"s": s, "pen": 0, "on": score[0], "putts": score[1], "steps": 5, "st": t0 + 8900000, "ed": t0 + 8900000}
    n = next(i for i, x in enumerate(L["holes"]) if x["h"] == h); o = {"__cad_noask": "1", "mi-caddie-shots": json.dumps({"day": TD, "holes": H}), "mi-caddie-today": json.dumps({"d": TD, "c": sh, "s": {sh: {"t": t0, "li": j, "h": h}}}), "mi-caddie": json.dumps([CI(sh), j, sh, n, TD, L["cid"], h]), "mi-caddie-mode": json.dumps({"day": TD, "mode": "live", "d": TD, "man": True}), "mi-caddie-last": json.dumps({"day": TD, "at": "map", "t": 1000 * int(datetime.datetime.now().timestamp()), "v": D.get("ver", "")})}
    if nine: o["mi-caddie-nine"] = json.dumps({"day": TD, "d": TD, "sh": sh, "f": nine[0], "b": nine[1]})
    return o, X
# 每一顆鍵、框、字的位置：互相不能重疊、不能超出地圖、每一顆至少 44；看得到的路線、桿、旗子、落點圈不能在鍵下面
SEE = """()=>{const M=document.querySelector('.cad-map'),m=M.getBoundingClientRect(),vis=e=>e&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&!e.hidden,K=[],bad=[];
const add=(q,n)=>M.querySelectorAll(q).forEach(e=>{if(!vis(e))return;const r=e.getBoundingClientRect();if(r.width<2)return;K.push({n:n||q,t:(e.innerText||e.textContent||'').replace(/\\s+/g,' ').trim(),x:r.left,y:r.top,r:r.right,b:r.bottom,e})});
add(':scope>.cad-here','定位');add(':scope>.cad-ph','空拍');add('.cad-add','＋');add(':scope>.cad-finb','記錄成績');add(':scope>.hud.tl','離旗桿');add(':scope>.hud.br','建議框');const nk=K.length;add(':scope>.cad-tag','標籤');add('svg text.cad-seg','碼數');add('svg text.cad-pptxt','推');for(let i=K.length-1;i>=nk;i--)if(K[i].n==='碼數'&&((K[i].y+K[i].b)/2<m.top||(K[i].y+K[i].b)/2>m.bottom))K.splice(i,1);
for(let i=0;i<K.length;i++)for(let j=i+1;j<K.length;j++){const a=K[i],b=K[j];if(j>=nk&&i>=nk)continue;if(a.x<b.r-1&&a.r>b.x+1&&a.y<b.b-1&&a.b>b.y+1)bad.push(a.n+' '+a.t+' × '+b.n+' '+b.t)}
K.forEach((a,i)=>{if(a.x<m.left-1||a.r>m.right+1||a.y<m.top-1||a.b>m.bottom+1)bad.push('超出地圖 '+a.n+' '+a.t);if(i<nk&&a.e.tagName==='BUTTON'&&(a.r-a.x<44||a.b-a.y<44))bad.push('太小 '+a.n);if(i<nk&&a.n!=='建議框'&&(a.e.scrollWidth>a.e.clientWidth+1||a.e.scrollHeight>a.e.clientHeight+1))bad.push('字放不下 '+a.n+' '+a.t)});
const sv=M.querySelector(':scope>svg'),T=sv.getScreenCTM(),P=[],pt=(x,y,w)=>P.push([x*T.a+T.e,y*T.d+T.f,w]);sv.querySelectorAll('circle[data-i]').forEach(e=>pt(+e.getAttribute('cx'),+e.getAttribute('cy'),'第'+(+e.dataset.i+1)+'桿'));
sv.querySelectorAll('polyline.cad-plan,polyline.cad-trk').forEach(e=>{const q=e.getAttribute('points').trim().split(/\\s+/).map(z=>z.split(',').map(Number));for(let i=0;i<q.length-1;i++)for(let k=0;k<=8;k++)pt(q[i][0]+(q[i+1][0]-q[i][0])*k/8,q[i][1]+(q[i+1][1]-q[i][1])*k/8,'路線')});
sv.querySelectorAll('ellipse').forEach(e=>{const r=e.getBoundingClientRect();[[r.left,r.top+r.height/2],[r.right,r.top+r.height/2],[r.left+r.width/2,r.top],[r.left+r.width/2,r.bottom]].forEach(q=>P.push([q[0],q[1],'落點圈']))});
sv.querySelectorAll(':scope>polygon').forEach(e=>{const r=e.getBoundingClientRect();P.push([r.left,r.top,'旗子'],[r.right,r.bottom,'旗子'])});
const hid=new Set();P.forEach(q=>K.slice(0,nk).forEach(a=>{if(q[0]>a.x-1&&q[0]<a.r+1&&q[1]>a.y-1&&q[1]<a.b+1)hid.add(q[2]+'在'+a.n+'下面')}));const br=M.querySelector(':scope>.hud.br'),rs=br?[...br.querySelectorAll('.r i')].map(e=>e.textContent):[];
/* 地圖下面那一列（2026-12-26）：錄影｜前九桿數｜返回，不互相蓋到、在地圖下面、返回和別頁同一個位置 */ const lb=['.cad-lvb .cad-cam','.cad-lvb .cad-sc','body>.bksq'].map(q=>document.querySelector(q)).filter(vis).map(e=>({t:e.textContent,r:e.getBoundingClientRect(),o:e.scrollWidth>e.clientWidth+1}));if(document.querySelector('.cad-map.lv')){if(lb.length!==3)bad.push('下面那一列少了 '+lb.length);lb.forEach((a,i)=>{if(a.r.top<m.bottom-1||a.r.bottom>innerHeight||a.r.left<0||a.r.right>innerWidth||a.o)bad.push('下面那一列 '+a.t);if(a.r.height<(innerHeight<=700?64:80))bad.push('太矮 '+a.t);for(let j=i+1;j<lb.length;j++){const b=lb[j];if(a.r.right>b.r.left+1)bad.push(a.t+' × '+b.t)}});const bk=lb[2];if(bk&&(Math.round(innerWidth-bk.r.right)!==12||Math.round(innerHeight-bk.r.bottom)!==12||Math.round(bk.r.width)!==(innerHeight<=700?70:88)))bad.push('返回不在共用的位置')}const sc=document.querySelector('.cad-lvb .cad-sc'),ell=[...sv.querySelectorAll('ellipse')].length;return {bad,hid:[...hid],m:[Math.round(m.width),Math.round(m.height)],bottom:Math.round(innerHeight-m.bottom),sc:sc?sc.innerText.replace(/\\s+/g,' '):null,miss:!!(sc&&sc.classList.contains('miss')),keys:K.slice(0,nk).map(a=>a.n),rows:rs.join(''),ns:(()=>{const b=document.querySelector('.cad-ns');if(!vis(b))return null;const r=b.getBoundingClientRect(),q=[...b.children].map(e=>({t:e.textContent,w:e.getBoundingClientRect().width,n:e.querySelector('b')}));return {n:q.length,cur:b.querySelectorAll('.cur').length,h:r.height,ok:r.top>=m.bottom-1&&r.bottom<=document.querySelector('.cad-lvb').getBoundingClientRect().top+1&&r.left>=0&&r.right<=innerWidth,fs:Math.min(...q.filter(x=>x.n).map(x=>parseFloat(getComputedStyle(x.n).fontSize))),cut:q.filter(x=>x.n&&x.n.scrollWidth>x.n.clientWidth+1).length}})(),first:br&&br.firstElementChild?br.firstElementChild.innerText:'',hd:br&&br.querySelector('.hd')?br.querySelector('.hd').innerText:'',over:br?br.scrollHeight-br.clientHeight:0,card:!!(document.querySelector('.cad-foot .cad-card')||{}).offsetHeight,errs:[]}}"""
B9 = [(2, h) for h in range(1, 10)]; A9 = [(1, h) for h in range(1, 10)]
YM = [(0, h) for h in range(1, 19)]
P5 = next(x["h"] for x in DATA[CI("揚昇")]["layouts"][0]["holes"] if x["par"] == 5)
SCH = next(((c["short"], j, x["h"]) for c in DATA for j, L in enumerate(c["layouts"]) for x in L["holes"] if x.get("sch")), None)
# 名字, state 的參數, GPS（球洞上的幾成；None＝沒有定位；"far"＝不在此洞）, 預期那一小格
SC = [("一桿都沒記", dict(sh="南寶", j=2, h=1, nine=([2, 0], None)), 0, "前九桿數 –"),
      ("記一半", dict(sh="南寶", j=2, h=6, done=B9[:5], nine=([2, 0], None)), 0, "前九桿數 2"),
      ("漏記", dict(sh="南寶", j=2, h=6, done=B9[:5], miss=[(2, 3)], nine=([2, 0], None)), 0, "前九桿數 漏 1 洞"),
      ("後九", dict(sh="揚昇", j=0, h=14, done=YM[:13]), 0, "後九桿數 2"),
      ("Par5 八桿", dict(sh="揚昇", j=0, h=P5, done=YM[:P5 - 1], shots=8), .95, None),
      ("Par5 四桿還沒打", dict(sh="南寶", j=2, h=1, nine=([2, 0], None)), "far", None),
      ("有後前", dict(sh="南寶", j=2, h=4, done=B9[:3], shots=1, nine=([2, 0], None)), .68, None),
      ("打了兩桿", dict(sh="揚昇", j=0, h=P5, done=YM[:P5 - 1], shots=2), .5, None),
      ("沒定位", dict(sh="揚昇", j=0, h=3, done=YM[:2], shots=2), None, None),
      ("記完成績", dict(sh="南寶", j=2, h=5, done=B9[:4], shots=4, score=(4, 2), nine=([2, 0], None)), .95, "前九桿數 2"),
      ("八桿記完", dict(sh="揚昇", j=0, h=P5, done=YM[:P5 - 1], shots=8, score=(8, 2)), .95, None)]
if SCH: SC.append(("示意洞", dict(sh=SCH[0], j=SCH[1], h=SCH[2]), "nogeo", None))
NUMS = "①②③④⑤⑥⑦⑧⑨⑩"
def rowok(rows): return rows == NUMS[:len(rows)]   # 由上往下照號碼排，正在跑的那一桿也在自己的位置（2026-12-27）
async def ctx(b, w, h, th, pos, **k):
    c = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme=th, timezone_id="Asia/Taipei", **({"permissions": ["geolocation"] + k.pop("perm", []), "geolocation": {"latitude": pos[0], "longitude": pos[1], "accuracy": 5}} if pos else {"permissions": k.pop("perm", [])}), **k)
    await c.route("**/wmts*/**", lambda r: r.abort()); await c.route("**/PHOTO2/**", lambda r: r.abort()); return c
async def openp(c, st, er, th="light", wait=2300):
    g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); await g.evaluate("([o,t])=>{localStorage.clear();Object.keys(o).forEach(k=>localStorage.setItem(k,o[k]));localStorage['mi-theme-cad']=t}", [st, th]); await g.goto(B + "caddie.html"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(wait)
    if await g.locator(".ask-card button").count(): await g.locator(".ask-card button").first.click(); await g.wait_for_timeout(300)
    return g
def where(X, p):
    if p is None or p == "nogeo" or not X.get("ll"): return None
    q = ll(X, along(X, 0 if p == "far" else p)); return (q[0] + .02, q[1]) if p == "far" else q
async def layout(b):
    sizes = [(w, h, "light") for w in (320, 360, 393, 430) for h in (667, 740, 852)] + [(393, 852, "dark"), (360, 667, "dark")]; er = []; sem = asyncio.Semaphore(3); pr = {}
    if os.environ.get("QC_SIZE"): sizes = [(int(a), int(z), t) for a, z, t in (x.split("x") for x in os.environ["QC_SIZE"].split(","))]
    async def one(w, h, th, nm, kw, p, want):
        async with sem:
            st, X = state(**kw); c = await ctx(b, w, h, th, where(X, p))
            try:
                g = await openp(c, st, er, th); z = await g.evaluate(SEE); await g.screenshot(path=f"{O}{w}x{h}{'d' if th == 'dark' else ''}_{nm}.png"); v = []
                if z["bad"]: v.append(z["bad"])
                if z["hid"]: v.append(z["hid"])
                need = {"空拍", "定位"}
                if not need <= set(z["keys"]): v.append(("少了鍵", z["keys"]))
                if z["card"]: v.append("下面那一條還在")
                if z["bottom"] > 180: v.append(("地圖沒有到底", z["bottom"]))
                q = z["ns"]   # 下面那一列上面的九格（2026-12-27）：9 格、數字 22 px 以上、不截斷、現在這一洞框起來
                if not q or q["n"] != 9 or q["cur"] != 1 or not q["ok"] or q["fs"] < 22 or q["cut"] or q["h"] < 50: v.append(("九格", q))
                if nm not in ("記完成績", "八桿記完") and not z["first"].startswith("建議 "): v.append(("最上面不是「建議 N ON」", z["first"]))
                if want and want not in (z["sc"] or ""): v.append(("成績那一格", z["sc"]))
                if (nm == "漏記") != z["miss"]: v.append(("黃底", z["miss"]))
                if not rowok(z["rows"]): v.append(("不是由上往下", z["rows"]))
                if nm == "Par5 八桿" and len(z["rows"]) < 8: v.append(("八桿沒有全列", z["rows"]))
                pr[(w, h, th, nm)] = (v, z)
            except Exception as e: pr[(w, h, th, nm)] = ([str(e)[:200]], {})
            finally: await c.close()
    for w, h, th in sizes:
        await asyncio.gather(*[one(w, h, th, *s) for s in SC if not os.environ.get("QC_ONLY") or s[0] in os.environ["QC_ONLY"].split(",")])
        r = {k[3]: v for k, v in pr.items() if k[:3] == (w, h, th)}; f = {k: v[0] for k, v in r.items() if v[0]}; check(f"{w}×{h} {th}：{len(r)} 種狀況，鍵和字沒有重疊、路線沒有被蓋住", not f, "\n      " + "\n      ".join(f"{k}: {v}" for k, v in f.items()))
    check("沒有 JS 錯誤", not er, er[:3])
# 從圖卡按「上場」進地圖、重新載入、球場檔慢到：錄影、桿數、返回同一個高度，不碰到九格（使用者 2026-12-27：低了 9 px、返回疊到第 9 格）
async def align(b):
    er = []; X = DATA[CI("八里")]["layouts"][0]["holes"][0]; T = ll(X, X["tee"]); R4 = "()=>{const r=s=>{const e=document.querySelector(s);if(!e||!e.getClientRects().length)return null;const q=e.getBoundingClientRect();return [Math.round(q.top),Math.round(q.bottom)]};return {cam:r('.cad-lvb .cad-cam'),sc:r('.cad-lvb .cad-sc'),bk:r('body>.bksq'),ns:r('.cad-ns'),map:r('.cad-map'),h:innerHeight}}"
    good = lambda z: all(z[k] for k in ("cam", "sc", "bk", "ns")) and max(z[k][0] for k in ("cam", "sc", "bk")) - min(z[k][0] for k in ("cam", "sc", "bk")) <= 1 and z["ns"][1] <= z["bk"][0] and z["map"][1] <= z["ns"][0]
    for w, h in ((360, 740), (375, 812), (393, 793), (430, 873)):
        for how in ("從圖卡進", "一打開馬上按", "球場檔慢到"):
            c = await ctx(b, w, h, "light", T); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300]))
            if how == "球場檔慢到":
                async def late(r): await asyncio.sleep(3.5); await r.continue_()
                await c.route("**/course_model/**", late)
            await g.goto(B + "caddie.html"); await g.locator(".ch-live").wait_for(); await g.wait_for_timeout(200 if how != "從圖卡進" else 3500); await g.locator(".ch-live").click(); bad = []
            for t in (600, 1500, 3500):
                await g.wait_for_timeout(t)
                if await g.locator(".lv-ls .md-crow").count(): await g.locator(".lv-ls .md-crow").first.click(); await g.wait_for_timeout(600)
                z = await g.evaluate(R4)
                if not good(z): bad.append((t, z))
            await g.screenshot(path=f"{O}align_{w}_{how}.png"); await g.reload(); await g.wait_for_timeout(3000 if how != "球場檔慢到" else 6000); z = await g.evaluate(R4)
            if not good(z): bad.append(("重新載入", z))
            check(f"{w}×{h} {how}：錄影、桿數、返回同高、不碰到九格", not bad, bad); await c.close()
    check("沒有 JS 錯誤", not er, er[:3])
# 空拍下載中：圖磚慢慢來，等到三成多
import base64; PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
async def slow(r): await asyncio.sleep(.12); await r.fulfill(status=200, content_type="image/png", body=PNG)
async def dling(g): await g.click(".cad-ph"); await g.wait_for_function("()=>+(/(\\d+)%/.exec(document.querySelector('.cad-ph').textContent)||[0,0])[1]>=30", timeout=60000)
# 規劃、補登、過去比賽：照舊沒有錄影和那一小格；「空拍」在左上那一格正下方、一樣寬；沒有那一格就在最上面
async def others(b):
    er = []; dn = (datetime.date.today() + datetime.timedelta(days=9)).isoformat()
    for w, h, th in ((320, 667, "light"), (360, 667, "dark"), (393, 852, "light")):
        for nm, hs, chip in (("規劃有日期", f"#plan={dn}|揚昇", True), ("規劃沒日期", "#plan=|南寶", False), ("補登", f"#open={(datetime.date.today() - datetime.timedelta(days=2)).isoformat()}|揚昇|||add", False), ("過去", "#open=2026-12-18|揚昇", False)):
            c = await ctx(b, w, h, th, (25.03, 121.5)); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html")
            await g.evaluate("async([t,c,d])=>{localStorage.clear();localStorage['mi-theme-cad']=t;if(c)localStorage['mi-caddie-sched']=JSON.stringify([{c:'揚昇',d,t:1}]);localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}", [th, chip, dn]); await g.goto(B + "caddie.html" + hs); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2300)
            if nm == "過去": await g.locator(".cad-nb.nx").click(); await g.wait_for_timeout(700); await g.locator(".cad-nb.nx").click(); await g.wait_for_timeout(700)
            z = await g.evaluate(SEE); k = await g.evaluate("()=>{const q=s=>{const e=document.querySelector('.cad-map>'+s);if(!e||e.hidden||!e.getClientRects().length)return null;const r=e.getBoundingClientRect(),m=document.querySelector('.cad-map').getBoundingClientRect();return [r.left-m.left,r.top-m.top,r.width,r.height].map(Math.round)};return [q('.cad-here'),q('.cad-ph'),q('.cad-cam'),q('.cad-sc')]}"); await g.screenshot(path=f"{O}{nm}_{w}{th}.png")
            if nm in ("補登", "過去"): cd = await g.evaluate("()=>{const b=document.querySelector('body>.bksq').getBoundingClientRect(),c=document.querySelector('.cad-foot .cad-card'),hit=e=>{const r=e.getBoundingClientRect();return r.width&&r.right>b.left&&r.left<b.right&&r.bottom>b.top&&r.top<b.bottom};return {hid:[...c.querySelectorAll('.c,.rnl b,.rnl i,.fsum b,.fsum i,.tt b'),...document.querySelectorAll('.cad-tot b,.cad-tot small,.cad-pst>.cad-add span')].filter(e=>e.textContent.trim()&&hit(e)).map(e=>e.textContent),n:c.querySelectorAll('.c').length,map:document.querySelector('.cad-map').offsetHeight}}"); check(f"{w} {nm}：返回鍵沒有蓋住計分卡任何一洞和合計", not cd["hid"] and cd["n"] >= 9, cd)
            good = k[1] and k[2] is None and k[3] is None and (k[1][:2] == [8, 60] and k[1][2] == k[0][2] if k[0] else k[1][:2] == [8, 8]); check(f"{w} {th} {nm}：空拍的位置對、沒有錄影、沒有重疊", good and bool(k[0]) == chip and not z["bad"] and not z["hid"] and rowok(z["rows"]), (k, z["bad"], z["hid"], z["rows"])); await c.close()
    for w, h in ((320, 667), (393, 852)):
        st, X = state("南寶", 2, 6, done=B9[:5], nine=([2, 0], None)); c = await ctx(b, w, h, "light", where(X, 0)); await c.unroute("**/PHOTO2/**"); await c.route("**/PHOTO2/**", slow); g = await openp(c, st, er); await dling(g); z = await g.evaluate(SEE); t = await g.locator(".cad-ph").inner_text(); await g.screenshot(path=f"{O}下載中_{w}.png"); check(f"{w} 空拍下載中：「{t.replace(chr(10), ' ')}」放得下、不擋別的", not z["bad"] and "下載中" in t, (t, z["bad"])); await c.close()
    check("沒有 JS 錯誤", not er, er[:3])
# 成績表：點那一小格打開，每個九洞一段（標題、洞號、這一洞自己加幾、幾桿）、總桿；顏色；點一格換洞；✕ 和點外面都關
PANEL = """()=>{const b=document.querySelector('.cad-sheet .scp');if(!b)return null;return {rows:[...b.querySelectorAll('.scp-n')].map(s=>({t:s.querySelector('.scp-h').innerText.replace(/✕/,'').replace(/\\s+/g,' ').trim(),h:[...s.querySelectorAll('u')].map(e=>e.textContent).join(','),c:[...s.querySelectorAll('.scp-g button')].map(e=>e.querySelector('span').textContent+(e.classList.contains('cur')?'*':'')),k:[...s.querySelectorAll('.scp-g button')].map(e=>e.className.split(' ')[0]),s:s.querySelector('.scp-s').textContent})),tot:b.querySelector('.scp-t').textContent,over:b.scrollWidth-b.clientWidth,clip:[...b.querySelectorAll('.scp-g span,.scp-s')].filter(e=>e.scrollWidth>e.clientWidth+1).length,sm:[...b.querySelectorAll('button')].filter(e=>e.getBoundingClientRect().height<44).length}}"""
async def panel(b):
    er = []
    for w, h, th in ((393, 852, "light"), (320, 667, "light"), (393, 852, "dark"), (430, 740, "light")):
        kw = dict(sh="南寶", j=1, h=5, done=B9 + A9[:4], miss=[(2, 7)], nine=([2, 0], [1, 0])); st, X = state(**kw); H = json.loads(st["mi-caddie-shots"])["holes"]; C = DATA[CI("南寶")]; c = await ctx(b, w, h, th, where(X, 0)); g = await openp(c, st, er, th)
        par = {k: next(x["par"] for x in C["layouts"][int(k.split("|")[1])]["holes"] if x["h"] == int(k.split("|")[2])) for k in H}; dv = {k: r["on"] + r["putts"] - par[k] for k, r in H.items()}; fmt = lambda v: "0" if not v else f"+{v}" if v > 0 else f"−{-v}"; sm = lambda j: sum(r["on"] + r["putts"] for k, r in H.items() if k.split("|")[1] == str(j))
        s0 = (await g.locator(".cad-sc").inner_text()).replace("▴", " ▴").split(); check(f"{w} {th} 右下那一格：後九、現在幾桿", s0 == ["後九桿數", str(sm(1))], s0)
        await g.click(".cad-sc"); await g.wait_for_timeout(350); z = await g.evaluate(PANEL); await g.screenshot(path=f"{O}panel_{w}{th}.png")
        kls = lambda v: "d0" if v <= 0 else f"d{min(v, 3)}"; e0 = [fmt(dv[f"南寶|2|{n}"]) if n != 7 else "?" for n in range(1, 10)]; k0 = [kls(dv[f"南寶|2|{n}"]) if n != 7 else "miss" for n in range(1, 10)]
        check(f"{w} {th} 前九：B、洞號 1–9、每洞加幾、漏記的是「?」、幾桿", z and z["rows"][0] == {"t": "前九 B", "h": "1,2,3,4,5,6,7,8,9", "c": e0, "k": k0, "s": str(sm(2))}, (z, e0)); check(f"{w} {th} 後九：A、四洞、現在這一洞黃框、沒打的空格", z["rows"][1]["t"] == "後九 A" and z["rows"][1]["c"] == [fmt(dv[f"南寶|1|{n}"]) for n in range(1, 5)] + ["*", "", "", "", ""] and z["rows"][1]["k"][4:] == ["no"] * 5 and z["rows"][1]["s"] == str(sm(1)), z["rows"][1])
        check(f"{w} {th} 總桿＝兩邊加起來；沒有超出、截斷、太小", z["tot"] == str(sm(1) + sm(2)) and z["over"] <= 0 and not z["clip"] and not z["sm"] and len(z["rows"]) == 2, z)
        await g.click(".cad-sheet .scp .x"); await g.wait_for_timeout(200); a = await g.evaluate(PANEL); await g.click(".cad-sc"); await g.wait_for_timeout(200); await g.mouse.click(w / 2, 140); await g.wait_for_timeout(200); check(f"{w} {th} ✕、點外面都關", a is None and await g.evaluate(PANEL) is None)
        await g.click(".cad-sc"); await g.wait_for_timeout(200); await g.locator(".scp-n").nth(0).locator(".scp-g button").nth(6).click(); await g.wait_for_timeout(700); t = (await g.locator(".cad-hole").inner_text()).split(); s1 = (await g.locator(".cad-sc").inner_text()).replace("▴", " ▴").split(); check(f"{w} {th} 點漏記的那一格：關掉、到前九第 7 洞，正在這一洞就不算漏", await g.evaluate(PANEL) is None and t[0] == "B" and t[2] == "7" and s1 == ["前九桿數", str(sm(2))], (t, s1)); await c.close()
    st, X = state("南寶", 2, 3, done=B9[:2], nine=([2, 0], None)); c = await ctx(b, 393, 852, "light", where(X, 0)); g = await openp(c, st, er); await g.click(".cad-sc"); await g.wait_for_timeout(300); z = await g.evaluate(PANEL); check("後九還沒選：只有前九", [r["t"] for r in z["rows"]] == ["前九 B"], z); await c.close()
    st, X = state("揚昇", 0, 12, done=YM[:11]); c = await ctx(b, 393, 852, "light", where(X, 0)); g = await openp(c, st, er); await g.click(".cad-sc"); await g.wait_for_timeout(300); z = await g.evaluate(PANEL); await g.screenshot(path=O + "panel_18.png"); check("18 洞的球場：1–9 洞、10–18 洞（不寫 OUT／IN，2026-12-27）", [r["t"] for r in z["rows"]] == ["1–9 洞", "10–18 洞"] and z["rows"][1]["h"] == ",".join(map(str, range(10, 19))), z); await c.close()
    check("沒有 JS 錯誤", not er, er[:3])
# 換到下一洞、人還在上一洞果嶺：規劃從發球台開始；到了發球台附近才用真的位置；按＋照樣記手機當下的位置
PL = "()=>{const q=document.querySelector('.cad-map polyline.cad-plan');const e=document.querySelector('.cad-map>.hud.tl b');return {p:q?q.getAttribute('points').split(' ')[0].split(',').map(Number):null,all:q?q.getAttribute('points'):'',steps:(window.__cadDec||{steps:[]}).steps.map(z=>z.club+z.adv).join(' '),chip:document.querySelector('.cad-here').innerText.trim(),tl:e?e.innerText.replace(/\\D/g,''):'',re:!!document.querySelector('.cad-map .rplan'),arcs:[...document.querySelectorAll('.cad-map polyline.cad-arc')].map(e=>e.getAttribute('points')).join('|').slice(0,200),ell:[...document.querySelectorAll('.cad-map>svg ellipse')].map(e=>e.getAttribute('cx')).join()}}"
def dy(X, a, b): return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5 * X["k"]
async def at(c, g, q, ms=1500): await c.set_geolocation({"latitude": q[0], "longitude": q[1], "accuracy": 4}); await g.wait_for_timeout(ms)
async def tee(b):
    er = []; L = DATA[CI("南寶")]["layouts"][2]["holes"]; H4, H5 = L[3], L[4]; st, _ = state("南寶", 2, 4, done=B9[:4], nine=([2, 0], None)); green = ll(H4, H4["pin"]); c = await ctx(b, 393, 852, "light", green); g = await openp(c, st, er)
    await g.locator(".cad-nb.nx").click(); await g.wait_for_timeout(500); z0 = await g.evaluate(PL); await at(c, g, (green[0] + 2e-5, green[1]), 2500); await at(c, g, (green[0] - 4e-5, green[1] + 3e-5), 2500); z = await g.evaluate(PL); await g.screenshot(path=O + "tee_green4.png")
    check("站在第 4 洞果嶺按下一洞：第 5 洞的規劃從發球台開始，定位一直進來也不動", z["p"] and dy(H5, z["p"], H5["tee"]) < 3 and z["steps"] == z0["steps"] and z["all"] == z0["all"], (z, H5["tee"])); check("左上寫「不在此洞」、離旗桿的大字不出現", "不在此洞" in z["chip"] and not z["tl"] and not z["re"], z)
    # 這時候按＋（忘了記、或圖錯了）：照樣存手機當下的位置
    now = (green[0] - 4e-5, green[1] + 3e-5); await g.click(".cad-add"); await g.wait_for_timeout(400); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(900); s = await g.evaluate("()=>JSON.parse(localStorage['mi-caddie-shots']).holes['南寶|2|5'].s"); near = lambda a, q: ((a[0] - q[0]) ** 2 + (a[1] - q[1]) ** 2) ** .5 * 111000 < 3
    check("按＋：記的是手機當下的 GPS，不是發球台", len(s) == 1 and near(s[0]["f"], now) and dy(H5, s[0]["p"], H5["tee"]) > 20, s); await c.close()
    # 走到發球台附近（白、藍、紅任何一個 40 碼內）才用真的位置；沒記桿、人在這一洞球道上：規劃照發球台、寫離旗桿（「重新規劃」2026-12-27 拿掉）
    st, _ = state("南寶", 2, 5, done=B9[:4], nine=([2, 0], None)); q0 = ll(H5, along(H5, .03)); c = await ctx(b, 393, 852, "light", q0); g = await openp(c, st, er); z = await g.evaluate(PL); check("人在發球台附近：從真的位置開始", dy(H5, z["p"], along(H5, .03)) < 5 and "定位" in z["chip"], z)
    await at(c, g, ll(H5, along(H5, .62)), 2600); z = await g.evaluate(PL); tl = int(z["tl"] or 0); real = dy(H5, along(H5, .62), H5["pin"]); await g.screenshot(path=O + "tee_fw.png"); check("沒記桿、走到球道上：規劃還是從發球台，離旗桿照人的位置，沒有「重新規劃」", dy(H5, z["p"], H5["tee"]) < 3 and abs(tl - real) < 25 and not z["re"], (z, real))
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()
# 打完一桿往前走：地圖上的碼數每次定位都變，建議框裡那一桿碼數空著、一個字都不動；不會自己重新規劃（移動、停下、切到背景、看別洞、重新載入都一樣；使用者 2026-12-27）
RUN = "()=>{const b=document.querySelector('.cad-map>.hud.br'),r=b.querySelector('.r.run'),s=document.querySelector('.cad-map text.cad-seg.live');return r?{c:r.querySelector('b').textContent,y:(r.querySelector('span')||{textContent:''}).textContent,an:getComputedStyle(r.querySelector('span')).animationName,col:getComputedStyle(r.querySelector('span')).color,first:b.querySelector('.r')===r&&b.firstElementChild.innerText.startsWith('建議 '),box:b.innerText,bw:b.offsetWidth,seg:s?+s.textContent.split(' ')[0]:null}:null}"
async def run(b):
    er = []; H = DATA[CI("揚昇")]["layouts"][0]["holes"][0]; st, _ = state("揚昇", 0, 1); c = await ctx(b, 393, 852, "light", ll(H, H["tee"])); g = await openp(c, st, er); await g.click(".cad-add"); await g.wait_for_timeout(400); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(700)
    h0 = await g.evaluate(RUN); p0 = await g.evaluate(PL); check("剛打完、還沒走：① 1W 從 0 開始、黃色慢慢閃，上面還是「建議 N ON」", h0 and h0["c"] == "1W" and h0["y"] == "0" and h0["an"] == "ryp" and h0["col"] == "rgb(255, 210, 63)" and h0["first"] and "…" not in h0["box"] and not p0["re"], (h0, p0)); await g.screenshot(path=O + "run0.png")
    got = []; yy = []; ws = set(); same = True
    for i, f in enumerate([.004, .012, .02, .05, .1, .2, .3, .303, .306, .309, .45, .5]):
        await at(c, g, ll(H, along(H, f)), 1300); x = await g.evaluate(RUN); got.append((x["seg"], round(dy(H, along(H, f), H["tee"])))); ws.add((re.sub(r"(1W\s*)\d+", r"\1", x["box"]), x["bw"])); yy.append((x["y"], x["seg"])); same = same and {k: v for k, v in (await g.evaluate(PL)).items() if k in ("p", "steps", "ell")} == {k: p0[k] for k in ("p", "steps", "ell")}
        if i == 6: await g.screenshot(path=O + "run1.png")
    check("地圖上的碼數每一次定位都變（走 1 碼也變），和真的距離差 1 碼內", all((n is None and d < 12) or (n is not None and abs(n - d) <= 1) for n, d in got) and got[-1][0], got); check("建議框裡 ① 的碼數和地圖上一樣（不到 4 碼寫 0），其他字不動、框的寬度不變", len(ws) == 1 and all(y == str(n) if n is not None else abs(int(y or -99) - (0 if d < 4 else d)) <= 1 for (y, n), (_, d) in zip(yy, got)), (ws, yy)); check("走路時規劃不自己變：黃線起點、每一桿、落點圈都一樣", same)
    keep = {k: p0[k] for k in ("p", "steps", "ell")}; pick = lambda q: {k: q[k] for k in keep}
    await g.evaluate("()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"); await g.wait_for_timeout(500); await g.evaluate("()=>{delete document.visibilityState;document.dispatchEvent(new Event('visibilitychange'))}"); await g.wait_for_timeout(1500); check("切到背景再回來：規劃一樣", pick(await g.evaluate(PL)) == keep, await g.evaluate(PL))
    await g.locator(".cad-here").click(); await g.wait_for_timeout(1500); check("按「定位」：規劃一樣", pick(await g.evaluate(PL)) == keep, await g.evaluate(PL))
    await g.locator(".cad-nb.nx").click(); await g.wait_for_timeout(500)
    if await g.locator(".ask-no").count(): await g.locator(".ask-no").click(); await g.wait_for_timeout(500)
    await g.locator(".cad-nb.pv").click(); await g.wait_for_timeout(1500); check("看下一洞再回來：規劃一樣", pick(await g.evaluate(PL)) == keep, await g.evaluate(PL)); await g.reload(); await g.wait_for_timeout(3000); x = await g.evaluate(RUN); check("重新載入：規劃一樣、地圖上的碼數接著算", pick(await g.evaluate(PL)) == keep and x and x["seg"] and abs(x["seg"] - got[-1][1]) <= 1, (await g.evaluate(PL), x))
    await g.click(".cad-add"); await g.wait_for_timeout(400); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(900); q = await g.evaluate(PL); x = await g.evaluate(RUN); y1 = await g.locator(".hud.br .r.done[data-n='1'] span").inner_text(); check("按下一次＋：第一桿的碼數寫進來、從新的位置重排、② 從 0 開始", dy(H, q["p"], along(H, .5)) < 5 and pick(q) != keep and abs(int(y1) - got[-1][1]) <= 1 and x and x["y"] == "0", (q, y1, x)); await g.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-shots']);o.holes['揚昇|0|1'].s.pop();localStorage['mi-caddie-shots']=JSON.stringify(o)}"); await g.reload(); await g.wait_for_timeout(2500)
    # 記果嶺：那一桿固定下來，回到清單
    await at(c, g, ll(H, H["pin"])); await g.click(".cad-add"); await g.wait_for_timeout(400); await g.locator(".cad-sheet .lies button[data-l=G]").click(); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(900); t1 = await g.locator(".hud.br .r.done[data-n='1']").inner_text(); await at(c, g, ll(H, along(H, 1.06))); t2 = await g.locator(".hud.br .r.done[data-n='1']").inner_text(); full = dy(H, H["pin"], H["tee"]); check("記了「果嶺」：這一桿固定下來、再走也不變", await g.evaluate(RUN) is None and t1 == t2 and abs(int(t1.split()[-1]) - full) <= 1, (t1, t2, full)); check("沒有 JS 錯誤", not er, er[:3]); await c.close()
# 臨時果嶺：12-25 南寶 B 區第 1、3 洞（開始推桿的位置離圖上的旗桿 80 碼）
FL = "()=>{const M=document.querySelector('.cad-map>svg'),L=M.querySelector(':scope>line'),p=[+L.getAttribute('x1'),+L.getAttribute('y1')],t=M.querySelector('.cad-pptxt'),q=M.querySelector('polyline.cad-trk').getAttribute('points').trim().split(' ').map(z=>z.split(',').map(Number));return {flag:p,txt:t?t.textContent:'',pp:!!M.querySelector('.cad-pp'),end:q[q.length-1],last:[...document.querySelectorAll('.cad-map>.hud.br .r.done[data-n]')].map(e=>e.innerText.replace(/\\s+/g,' ')).pop()}}"
async def temp(b):
    er = []; R = json.load(open(R0 + "data/raw/caddie/2026-12-25_南寶.json", encoding="utf-8")); C = DATA[CI("南寶")]; day = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    for src in ("桿弟記的", "匯入的歷史"):
        c = await ctx(b, 393, 852, "light", (25.03, 121.5)); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html")
        if src == "桿弟記的": R2 = dict(R, date=day); await g.evaluate("([k,r])=>{localStorage.clear();localStorage['mi-caddie-rounds']=JSON.stringify({[k]:r})}", [day + "|南寶", R2]); d = day
        else: await g.evaluate("async()=>{localStorage.clear();localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}"); d = "2026-12-25"
        for h in (1, 2, 3):
            X = C["layouts"][2]["holes"][h - 1]; v = R["holes"][f"032542_{h}"]; await g.goto("about:blank"); await g.goto(B + f"caddie.html#open={d}|南寶||"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(1800)
            for _ in range(h - 1): await g.locator(".cad-nb.nx").click(); await g.wait_for_timeout(500)
            z = await g.evaluate(FL); q = v["pp"]; lat0, lon0, a, bb, cc, dd, e, f = X["ll"]; P = [a * (q["lon"] - lon0) + bb * (q["lat"] - lat0) + cc, dd * (q["lon"] - lon0) + e * (q["lat"] - lat0) + f]; away = dy(X, P, X["pin"]); await g.screenshot(path=O + f"temp{h}_{'a' if src[0] == '桿' else 'b'}.png")
            if h == 2: check(f"{src} 第 2 洞：平常的果嶺，旗桿在圖上的位置", dy(X, z["flag"], X["pin"]) < 8, (z, away))
            else: check(f"{src} 第 {h} 洞：旗桿在開始推桿的位置（離圖上 {away:.0f} 碼）、線量到那裡、不寫「推 {away:.0f} 碼」", away > 60 and dy(X, z["end"], P) < 4 and dy(X, z["flag"], P) < 12 and str(round(away)) + " 碼" not in z["txt"] and (z["txt"] == f"推 {v['steps']} 步" if src[0] == "桿" else True) and not z["pp"], (z, P, away))
        if src[0] != "桿": m = await g.locator(".cad-mode").get_attribute("data-m"); check("匯入的歷史、就是今天那一場：也是過去的比賽、只能看", m == "past" and "修改" in await g.locator(".cad-add").inner_text(), m)
        await c.close()
    check("沒有 JS 錯誤", not er, er[:3])
# 過去比賽的計分卡照打的順序（12-25 南寶先 B 後 A）；離開桿弟再進來是四顆大鍵，同一頁重新載入才留著
async def past(b):
    er = []; R = json.load(open(R0 + "data/raw/caddie/2026-12-25_南寶.json", encoding="utf-8")); day = (datetime.date.today() - datetime.timedelta(days=1)).isoformat(); LB = "()=>[...document.querySelectorAll('.cad-foot .cad-card.big .rsc9 .tt')].map(e=>(e.querySelector('u').textContent+' '+e.querySelector('b').textContent).trim())"
    for w, th in ((360, "light"), (393, "dark")):
        for src in ("桿弟記的", "匯入的歷史", "匯入的歷史，沒有每一桿"):
            c = await ctx(b, w, 760, th, (25.03, 121.5)); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html"); d = day if src == "桿弟記的" else "2026-12-25"
            if src == "桿弟記的": await g.evaluate("([k,r,t])=>{localStorage.clear();localStorage['mi-theme-cad']=t;localStorage['mi-caddie-rounds']=JSON.stringify({[k]:r})}", [day + "|南寶", dict(R, date=day), th])
            else: await g.evaluate("async([n,t])=>{localStorage.clear();localStorage['mi-theme-cad']=t;const H=LOCAL.fromFile(await (await fetch('author_data.json')).json());if(n)Object.values(H.rounds).forEach(r=>{r.s=[];if(r.x)r.x.gps=null});localStorage['mi-hist']=JSON.stringify(H)}", ["沒有" in src, th])
            await g.goto("about:blank"); await g.goto(B + "index.html"); await g.wait_for_timeout(900); await g.locator(".rcard", has_text="南寶").first.click(); await g.wait_for_timeout(500); order = await g.evaluate("()=>[...document.querySelectorAll('.rcard.on .rz-f9 span')].map(e=>e.firstChild.textContent.trim())"); await g.locator(".rcard.on .rgo").click(); await g.wait_for_timeout(3000); z = await g.evaluate(LB)
            check(f"{w} {src}：計分卡先 B 再 A，和成績頁一樣，九洞合計寫在每一列最後", order == ["B", "A"] and [x.split()[0] for x in z] == ["B", "A"] and [x.split()[1] for x in z] == ["47", "50"], (order, z)); await g.screenshot(path=O + f"past_{w}{th}.png") if src == "桿弟記的" else None
            if src != "桿弟記的": await c.close(); continue
            M2 = "()=>({home:!!document.querySelector('.cad-home'),m:document.querySelector('.cad-mode').dataset.m,h:document.querySelector('.cad-hole .hn b').textContent})"; await g.locator(".cad-nb.nx").click(); await g.wait_for_timeout(500); await g.reload(); await g.wait_for_timeout(2800); q = await g.evaluate(M2); check(f"{w} 同一頁重新載入：還在那一場那一洞", not q["home"] and q["m"] == "past" and q["h"] == "2", q)
            await g.evaluate("()=>location.replace(location.pathname+'?r='+Date.now())"); await g.wait_for_timeout(3000); q = await g.evaluate(M2); check(f"{w} 按版號鍵重新載入：還在那一場", not q["home"] and q["m"] == "past", q)
            await g.goto(B + "about.html"); await g.wait_for_timeout(900); await g.locator("#ptabs a", has_text="桿弟").click(); await g.wait_for_timeout(2800); q = await g.evaluate(M2); check(f"{w} 離開再點桿弟：四顆大鍵", q["home"], q); await g.reload(); await g.wait_for_timeout(2500); q = await g.evaluate(M2); check(f"{w} 四顆大鍵重新載入：還是四顆大鍵", q["home"], q); await c.close()
    check("沒有 JS 錯誤", not er, er[:3])
# 同一頁裡換來換去（不重新載入）：看完過去的比賽 → 返回 → 上場／規劃／補登，下面不能留著那一場的總桿和「修改成績」（使用者 2026-12-26：八里前一晚模擬上場看到 97）
async def swap(b):
    er = []; S = "()=>({pst:!!document.querySelector('.cad-pst'),tot:[...document.querySelectorAll('.cad-tot b')].map(e=>e.textContent),big:!!document.querySelector('.cad-card.big'),add:document.querySelector('.cad-pst .cad-add')?'下面':'地圖',map:document.querySelector('.cad-map').offsetHeight,sh:document.documentElement.scrollHeight-innerHeight,m:document.querySelector('.cad-mode').dataset.m})"
    for w, th in ((393, "dark"), (360, "light")):
        c = await ctx(b, w, 793, th, (25.03, 121.5)); g = await c.new_page(); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(B + "about.html")
        await g.evaluate("async t=>{localStorage.clear();localStorage['mi-theme-cad']=t;localStorage['mi-caddie-sched']=JSON.stringify([{c:'長庚',d:null,t:1}]);localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}", th)
        base = {}
        for first in (False, True):
            await g.goto("about:blank"); await g.goto(B + "caddie.html#live=長庚"); await g.wait_for_timeout(3500); z = await g.evaluate(S)
            if not first: base["live"] = z["map"]; check(f"{w} 直接上場：下面沒有過去那一場的東西", z["m"] == "live" and not z["pst"] and not z["big"] and z["add"] == "地圖", z); continue
            for day, cs in (("2026-12-25", "南寶"), ("2026-11-20", "斑芝花")):
                await g.goto("about:blank"); await g.goto(B + f"caddie.html#open={day}|{cs}"); await g.wait_for_timeout(3500); z = await g.evaluate(S)
                check(f"{w} 看 {cs}：下面是那一場的總桿", z["pst"] and len(z["tot"]) == 1 and z["m"] == "past", z)
                await g.locator("body>.bksq").click(); await g.wait_for_timeout(900); await g.locator(".ch-live").click(); await g.wait_for_timeout(2500); z = await g.evaluate(S); await g.screenshot(path=O + f"swap_{w}{th}.png")
                check(f"{w} 看完 {cs} 返回、再上場（沒有重新載入）：總桿和修改成績都不見，「＋」回到地圖，地圖和直接上場一樣高", z["m"] == "live" and not z["pst"] and not z["big"] and z["add"] == "地圖" and abs(z["map"] - base["live"]) <= 2 and z["sh"] <= 1, (z, base))
                await g.goto("about:blank"); await g.goto(B + f"caddie.html#open={day}|{cs}"); await g.wait_for_timeout(3500); await g.locator("body>.bksq").click(); await g.wait_for_timeout(900); await g.locator(".ch-view").click(); await g.wait_for_timeout(900); await g.locator(".cad-sheet button:visible", has_text="長庚").first.click(); await g.wait_for_timeout(2500); z = await g.evaluate(S); await g.screenshot(path=O + f"swap_view_{w}{th}.png"); check(f"{w} 看完 {cs} 返回、再規劃長庚：也沒有留著", z["m"] == "view" and not z["pst"] and not z["big"], z)
        await c.close()
    check("換來換去沒有 JS 錯誤", not er, er)

# 打完一場之後：再打開桿弟＝四顆大鍵；那一場在過去比賽最上面、只能看、按修改才能改；同一座再按上場先問；紀錄一筆都不少
async def over(b):
    er = []; st, X = state("南寶", 1, 9, done=B9 + A9[:8], shots=3, nine=([2, 0], [1, 0])); c = await ctx(b, 393, 852, "light", where(X, .9)); g = await openp(c, st, er); H0 = "()=>JSON.parse(localStorage['mi-caddie-shots']).holes"; M = "()=>({home:!!document.querySelector('.cad-home'),m:document.querySelector('.cad-mode').dataset.m,add:(e=>e&&e.getClientRects().length?e.innerText.replace(/\\s+/g,''):'')(document.querySelector('.cad-add')),cam:!!document.querySelector('.cad-cam'),fin:(e=>!!(e&&e.getClientRects().length))(document.querySelector('.cad-finb')),h:document.querySelector('.cad-hole .hn b').textContent})"
    await g.goto(B + "index.html"); await g.wait_for_timeout(700); await g.goto(B + "caddie.html"); await g.wait_for_timeout(2500); z = await g.evaluate(M); check("還差一洞：離開再回來，還在上場那一洞", not z["home"] and z["m"] == "live" and z["h"] == "9", z)
    await g.click(".cad-finb"); await g.wait_for_timeout(400)
    for i, v in ((0, 3), (1, 2), (2, 4)):
        x = g.locator(".cad-sheet .nums").nth(i).get_by_text(str(v), exact=True).first
        if "on" not in (await x.get_attribute("class") or "").split(): await x.click(); await g.wait_for_timeout(150)
    await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(500); r0 = await g.evaluate(H0); check("18 洞都記好：跳「打完了」", "打完了" in (await g.locator(".ask-card").inner_text()).replace("\u200b", "") and len(r0) == 18); await g.click(".ask-no"); await g.wait_for_timeout(400); z = await g.evaluate(M); check("留在這裡：還是上場、可以改成績", z["m"] == "live" and "改成績" in z["add"], z)
    await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*"); await g.locator(".sw-camov .sw-cxl").wait_for(timeout=20000); await g.wait_for_timeout(500); await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_url("**/caddie.html"); await g.wait_for_timeout(2500); z = await g.evaluate(M); check("從相機返回：還是那一洞，不跳走", not z["home"] and z["m"] == "live" and z["h"] == "9", z)
    await g.goto(B + "index.html"); await g.wait_for_timeout(700); await g.locator("#ptabs a", has_text="桿弟").click(); await g.wait_for_timeout(2500); z = await g.evaluate(M); t = (await g.locator(".cad-home").inner_text()).replace("\u200b", "") if z["home"] else ""; await g.screenshot(path=O + "over_home.png"); check("離開再打開桿弟：四顆大鍵，上場記錄不寫「回到」，下面沒有那一場的「換球場／刪除」", z["home"] and "回到" not in t and "今天 南寶" not in t, (z, t))
    await g.click(".ch-live"); await g.wait_for_timeout(1500); t = (await g.locator(".ask-card").inner_text()).replace("\u200b", "") if await g.locator(".ask-card").count() else ""; await g.screenshot(path=O + "over_ask.png"); check("同一座再按「上場記錄」：先問", "今天的南寶打完了" in t and "看這一場" in t and "選別座" in t, t)
    await g.click(".ask-ok"); await g.wait_for_timeout(3200); z = await g.evaluate(M); await g.screenshot(path=O + "over_view.png"); check("看這一場：過去的比賽，只能看（右上「修改」、沒有錄影、沒有記錄成績）", not z["home"] and z["m"] == "past" and z["add"] == "✎修改成績" and not z["cam"] and not z["fin"], z)
    await g.click(".hud.br .r.done >> nth=0"); await g.wait_for_timeout(400); check("點一桿：先問要不要修改", "修改這一場" in (await g.locator(".ask-card").inner_text()).replace("\u200b", "")); await g.click(".ask-no"); await g.click(".cad-add"); await g.wait_for_timeout(500); check("按「修改成績」：直接打開這一洞的成績", await g.locator(".cad-sheet .nums").count() > 0); await g.locator(".cad-sheet .finbar .cxl").click(); await g.wait_for_timeout(400); z = await g.evaluate(M); check("取消之後可以改成績或改桿，沒有＋", "第" not in z["add"], z)
    await g.locator(".cad-nb.nx").click() if await g.locator(".cad-nb.nx").is_enabled() else None; await g.wait_for_timeout(400); await g.get_by_text("改成績").first.click(); await g.wait_for_timeout(500); x = g.locator(".cad-sheet .nums").nth(1).get_by_text("3", exact=True).first; await x.click(); await g.wait_for_timeout(200); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(600); r1 = await g.evaluate(H0); df = [k for k in r1 if r1[k] != r0.get(k)]; check("改一洞的推桿：存在今天那一份、其他洞一個字都沒動、不再跳「打完了」", len(r1) == 18 and len(df) == 1 and r1[df[0]]["putts"] == 3 and not await g.locator(".ask-card").count(), (df, len(r1)))
    await g.goto(B + "index.html"); await g.wait_for_timeout(900); await g.locator(".rcard").first.click(); await g.wait_for_timeout(500); await g.locator(".rcard.on .rgo").click(); await g.wait_for_timeout(3000); z = await g.evaluate(M); check("從成績「桿弟 ›」打開：一樣先只能看", z["m"] == "past" and z["add"] == "✎修改成績", z)
    # 同一天去打別座：新的一場，原本的一筆都不少
    H1 = DATA[CI("揚昇")]["layouts"][0]["holes"][0]; await c.set_geolocation(dict(zip(("latitude", "longitude"), ll(H1, H1["tee"])), accuracy=5)); await g.goto("about:blank"); await g.goto(B + "caddie.html"); await g.wait_for_timeout(2500)
    if not (await g.evaluate(M))["home"]: await g.click("body>.bksq"); await g.wait_for_timeout(400)
    await g.click(".ch-live"); await g.wait_for_timeout(2000); z = await g.evaluate(M); check("到別座按「上場記錄」：直接上場", not z["home"] and z["m"] == "live" and "揚昇" in await g.locator(".cad-course").inner_text(), z); await g.click(".cad-add"); await g.wait_for_timeout(400); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(500); r2 = await g.evaluate(H0); check("新的一場照樣記；南寶 18 洞一筆都不少", all(r2.get(k) == r1[k] for k in r1) and len([k for k in r2 if k.startswith("揚昇")]) == 1, len(r2))
    await g.goto(B + "index.html"); await g.wait_for_timeout(900); check("成績：揚昇進行中、南寶在打過的", "揚昇" in await g.locator(".td-card").first.inner_text() and "南寶" in await g.locator(".rcard").first.inner_text()); check("沒有 JS 錯誤", not er, er[:3]); await c.close()
# 錄影來回：桿弟 → 相機 → 錄一段 → 返回 → 同一洞；縮圖、暫存區繞一圈也回得來；影片庫那一段有球場和洞號，使用者寫的備註不混在一起；存出去的檔也有
CAM = ".sw-rec:not([disabled])"
LOC = lambda s: s == "南寶 B 第 5 洞・開球區"
async def cam(b):
    er = []; st, X = state("南寶", 2, 5, done=B9[:4], shots=2, nine=([2, 0], [1, 0])); c = await ctx(b, 393, 780, "light", where(X, 0), perm=["camera", "microphone"], accept_downloads=True)
    # iPhone 的樣子：動作感應器要點一下才准問（__ask 記在哪一頁、有沒有點按；__ans＝使用者怎麼回答；__at＝回答的時候在哪一頁）
    await c.add_init_script("window.DeviceMotionEvent=window.DeviceMotionEvent||function(){};DeviceMotionEvent.requestPermission=()=>{const a=!!(navigator.userActivation&&navigator.userActivation.isActive),L=JSON.parse(sessionStorage.__ask||'[]');L.push([location.pathname.split('/').pop(),a]);sessionStorage.__ask=JSON.stringify(L);const w=sessionStorage.__ans||'granted';return !a?Promise.reject(new DOMException('no gesture','NotAllowedError')):w==='none'?new Promise(()=>{}):w==='throw'?Promise.reject(new Error('x')):new Promise(r=>setTimeout(()=>{sessionStorage.__at=location.pathname.split('/').pop();r(w)},600))}")
    g = await openp(c, dict(st, **{"__swing_delegate": "CPU"}), er); WH = "()=>({m:document.querySelector('.cad-mode').dataset.m,c:document.querySelector('.cad-course .cn b').textContent,h:document.querySelector('.cad-hole .hn b').textContent,seg:document.querySelector('.cad-seg').innerText.replace(/\\s+/g,' '),rows:document.querySelector('.cad-map .hud.br').innerText.replace(/\\s+/g,' '),rec:JSON.parse(localStorage['mi-caddie-shots']).holes,home:!!document.querySelector('.cad-home')})"
    # 剛按＋（面板按確認）就馬上去錄影：那一桿一定已經存好
    await g.click(".cad-add"); await g.wait_for_timeout(400); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(300); w0 = await g.evaluate(WH); n0 = len(w0["rec"]["南寶|2|5"]["s"]); check("按＋記了第 3 桿", n0 == 3, n0)
    async def go(): await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*"); await g.locator(CAM).wait_for(timeout=20000)
    async def rec(ms, pause=False):
        await g.locator(CAM).click(); await g.wait_for_timeout(ms)
        if pause: await g.locator(".sw-pz").click(); await g.wait_for_timeout(900); await g.locator(".sw-camov .sw-rec").click(); await g.wait_for_timeout(ms)   # 暫停一次：每一段的開始（cuts，v544）和哪一洞要一起留著
        vis = await g.locator(".sw-cxl").is_visible(); await g.locator(".sw-rec").click(); await g.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=9000); return vis
    lib = lambda: g.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({loc:m.loc,note:m.note||'',tag:m.tag||null,secs:m.secs,mem:!!m.mem,alb:!!m.alb,cuts:(m.cuts||[]).length}))")
    async def saved(n):
        for _ in range(60):
            if len(await lib()) >= n and not await g.locator(".sw-lthumb em.busy").count(): return
            await g.wait_for_timeout(300)
    async def back(nm):
        await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_url("**/caddie.html", timeout=20000); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2300); w = await g.evaluate(WH); check(f"{nm}：回到桿弟同一場同一洞，模式、前後九、每一桿都一樣", {k: w[k] for k in ("m", "c", "h", "seg", "rec", "home")} == {k: w0[k] for k in ("m", "c", "h", "seg", "rec", "home")}, (w, w0)); return w
    await go(); s = await g.evaluate("()=>({cam:document.querySelector('.sw-wrap').classList.contains('sw-camon'),home:!!document.querySelector('.sw-empty'),lp:JSON.parse(localStorage['mi-last-page']).p})"); check("按「錄影」：直接是相機，不停在影片主畫面；App 被關掉再開會回桿弟", s["cam"] and not s["home"] and s["lp"] == "caddie.html", s); await g.wait_for_timeout(700); await g.screenshot(path=O + "cam1.png")
    vis = await rec(3500, True); check("錄影中沒有「返回」（不能跳走）", not vis); ASK = "()=>({ask:JSON.parse(sessionStorage.__ask||'[]'),v:sessionStorage['mi-tilt-ask']||'',at:sessionStorage.__at||'',log:JSON.stringify((window.__swing||{}).dbg||[])})"; a = await g.evaluate(ASK); check("動作感應器：在桿弟按「錄影」那一下就問、回答了才換頁；換頁之後、按錄影鍵都不再問", a["ask"] == [["caddie.html", True]] and a["v"] == "granted" and a["at"] == "caddie.html" and "在桿弟問過" in a["log"], a);
    await saved(1); await g.reload(); await g.locator(CAM).wait_for(timeout=20000); await g.wait_for_timeout(900); a = await g.evaluate(ASK); check("錄影頁重新載入：不問", len(a["ask"]) == 1, a["ask"])
    await saved(1); L = await lib(); check("影片庫那一段有球場和洞號、備註是空的", len(L) == 1 and LOC(L[0]["loc"]) and L[0]["note"] == "" and not L[0]["mem"], L)
    # 看那一段、自己寫備註（相機畫面上沒有「備註」），再回到相機：兩個都在
    check("相機畫面上沒有「備註」", "備註" not in await g.locator(".sw-stage").inner_text()); await g.locator(".sw-lthumb").click(); await g.locator(".sw-nback").wait_for(timeout=60000); await g.wait_for_timeout(500); await g.locator(".sw-snote").click(); await g.wait_for_timeout(300); t = await g.input_value(".sw-lnin"); cb = await g.locator(".sw-lnc button.on:not(.auto)").count(); pr = await g.locator(".pl-row span").inner_text(); check("地點自己一欄、已經填好；備註框是空的；球桿、次數沒有被洞號帶偏", pr.replace("\u200b", "") == "南寶 B 第 5 洞" and t == "" and cb == 0, (pr, t, cb)); await g.screenshot(path=O + "cam_note0.png"); await g.locator(".sw-lnin").click(position={"x": 30, "y": 15}); await g.wait_for_timeout(150); await g.keyboard.type("三號木桿 大右曲"); v = await g.input_value(".sw-lnin"); check("寫了只有寫的字", v == "三號木桿 大右曲", v); await g.screenshot(path=O + "cam_note.png"); await g.locator(".sw-lok").click(); await g.wait_for_timeout(500); await g.locator(".sw-nback").click(); await g.locator(CAM).wait_for(timeout=30000); await g.wait_for_timeout(800); L = await lib(); check("自己寫的備註照寫的存，球場洞號另外留著；回看上緣兩個都看得到", L[0]["note"].endswith("三號木桿 大右曲") and LOC(L[0]["loc"]) and L[0]["tag"]["club"] == "3W", (t, L))
    vis = await rec(4000); await saved(2); L = await lib(); check("留在相機錄第二段：也算這一洞，沒有沾到上一段的備註", len(L) == 2 and LOC(L[0]["loc"]) and L[0]["note"] == "", L)
    w = await back("錄兩段後按返回"); a = await g.evaluate("()=>JSON.parse(localStorage['mi-caddie-log']||'[]').filter(x=>x.ev==='tilt').map(x=>x.r)"); check("桿弟的除錯紀錄有問的結果", a == ["granted"], a); check("回來馬上有定位", "live" in (await g.locator(".cad-here").get_attribute("class")), await g.locator(".cad-here").get_attribute("class")); lp = await g.evaluate("()=>JSON.parse(localStorage['mi-last-page']).p"); check("回來之後「上次那一頁」是桿弟", lp == "caddie.html", lp)
    # 相機 → 縮圖的回看 → 暫存區 → 返回 → 相機 → 返回 → 桿弟
    await go(); a = await g.evaluate(ASK); check("返回桿弟再按「錄影」（換了一洞也一樣）：不問", len(a["ask"]) == 1, a["ask"]); await g.locator(".sw-lthumb").wait_for(timeout=8000); await g.wait_for_timeout(500); await g.locator(".sw-lthumb").click(); await g.locator(".sw-nback").wait_for(timeout=60000); await g.wait_for_timeout(500); await g.screenshot(path=O + "cam_review.png"); tx = await g.locator(".sw-snote").inner_text(); check("回看上緣沒寫備註時寫哪一洞", "南寶 B 第 5 洞" in tx.replace("\u200b", ""), tx)
    await g.evaluate("()=>{const S=window.__swing;S.vids.forEach(v=>{if(v.bg)v.bg.x=true});S.replaceAll=true;S.libShow('cam')}"); await g.locator(".sw-lcard").first.wait_for(); await g.wait_for_timeout(500); await g.screenshot(path=O + "cam_lib.png"); cs = [x.replace("\u200b", "") for x in await g.locator(".sw-lcard").all_inner_texts()]; check("暫存區的卡片：哪一洞、自己寫的備註都看得到", all("南寶 B 第 5 洞" in x for x in cs) and "三號木桿 大右曲" in cs[1], cs)
    await g.locator(".sw-lback").click(); await g.locator(CAM).wait_for(timeout=20000); check("暫存區返回：回到相機", "#cam=" in g.url); await back("縮圖、暫存區繞一圈再返回")
    # 剛按停止就返回：等存好才走
    await go(); await g.locator(CAM).click(); await g.wait_for_timeout(4000); await g.locator(".sw-rec").click(); await g.locator(".sw-camov .sw-cxl").wait_for(); await back("剛按停止就返回"); await go(); await saved(3); L = await lib(); check("那一段也存好了、也有洞號", len(L) == 3 and LOC(L[0]["loc"]) and L[0]["secs"] > 3, L)
    # 定位停了 8 秒才按＋（正在等新的定位）就馬上去錄影，錄了 21 秒：那一桿的位置是站的地方，不是舊的定位
    await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_url("**/caddie.html"); await g.wait_for_timeout(2500); old = where(X, 0); new = where(X, .72); await g.evaluate("()=>{const p=navigator.geolocation;p.watchPosition=()=>1;p.getCurrentPosition=()=>{}}"); await g.evaluate("()=>window.dispatchEvent(new Event('focus'))"); await g.wait_for_timeout(8500); await c.set_geolocation({"latitude": new[0], "longitude": new[1], "accuracy": 5})
    await g.click(".cad-add"); await g.wait_for_timeout(300); await g.locator(".cad-sheet .finbar .ok").click(); wf = await g.evaluate("()=>JSON.parse(localStorage['mi-caddie-shots']).holes['南寶|2|5'].s.slice(-1)[0].wf"); await go(); await rec(21500); await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_url("**/caddie.html"); await g.wait_for_timeout(3000); z = await g.evaluate("()=>JSON.parse(localStorage['mi-caddie-shots']).holes['南寶|2|5'].s"); q = z[-1]; far = ((q["f"][0] - new[0]) ** 2 + (q["f"][1] - new[1]) ** 2) ** .5 * 111000; check("還在等定位就去錄影：回來那一桿的位置是按的時候站的地方", wf == 1 and len(z) == 4 and far < 5 and not q.get("gfb") and not q.get("wf") and dy(X, q["p"], along(X, .72)) < 5, (wf, q, far)); await go(); await saved(4)
    # 錄到一半網頁被關掉：救回來的那一段一樣有洞號
    await g.locator(CAM).click(); await g.wait_for_timeout(14000); await g.goto("about:blank"); await g.goto(B + "swing.html"); await g.locator(".sw-pcam").wait_for()
    for _ in range(80):
        if len(await lib()) >= 5: break
        await g.wait_for_timeout(300)
    L = await lib(); check("錄到一半跳掉：下次打開影片頁放進暫存區，一樣有地點（那時人在球道上：只有球場）", len(L) == 5 and L[0]["loc"] == "南寶", L); check("直接開影片頁：照舊是主畫面，沒有多的返回", await g.locator(".sw-empty").count() == 1 and not await g.locator(".sw-empty .bksq").count())
    # 存出去的檔：MIsw 有 loc 和 note，swing_meta.py 印得出來
    mi = await g.evaluate("async()=>{const L=await window.__swing.lib.list(),o=[];for(const m of L){const f=await window.__swing.lib.file(m.id);o.push([m.note||'',Array.from(new Uint8Array(await f.arrayBuffer())).length])}return o}"); check("每一段的檔都讀得到", all(x[1] > 20000 for x in mi), mi)
    await g.locator(".sw-plib").click(); await g.locator(".sw-lcard").nth(4).click(button="right"); await g.locator(".sw-lact").click(); await g.locator(".sw-lmodal").wait_for(); await g.wait_for_timeout(300); btn = g.locator(".sw-lsvq [data-k=raw]")
    async with g.expect_download(timeout=60000) as dl: await btn.click()
    f = O + "saved.mp4"; await (await dl.value).save_as(f); import subprocess; out = subprocess.run([sys.executable, R0 + "scripts/swing_meta.py", f, "--json"], capture_output=True, text=True).stdout; ok1 = "哪一洞： 南寶 B 第 5 洞" in out and "三號木桿 大右曲" in out; check("存出去的檔：scripts/swing_meta.py 印得出哪一洞和備註", ok1, out[:600])
    print("    ", out.split("\n")[1:4])
    mi = json.loads(out[out.index("MIsw:") + 5:]); check("存出去的檔：哪一洞、備註、暫停的位置（cuts）、球桿都在", LOC(mi["loc"]) and mi["note"].endswith("三號木桿 大右曲") and mi["club"] == "3W" and len(mi.get("cuts") or []) == 2, {k: mi.get(k) for k in ("loc", "note", "club", "cuts", "tilt")})
    await g.wait_for_timeout(600); n1 = len(await lib())
    async with g.expect_file_chooser() as fc: await g.locator(".sw-ladd").click()
    await (await fc.value).set_files(f); await saved(n1 + 1)
    for _ in range(60):
        L = await lib()
        if len(L) > n1 and any(x["note"].endswith("大右曲") and x["alb"] for x in L): break
        await g.wait_for_timeout(300)
    im = next((x for x in L if x["alb"]), None); check("從相簿加回來：哪一洞、備註、球桿、暫停的位置都還在", im and LOC(im["loc"]) and im["note"].endswith("三號木桿 大右曲") and im["tag"]["club"] == "3W" and im["cuts"] == 2, im)
    # 直接從影片頁進相機：不帶洞號、返回照舊是主畫面
    await g.goto("about:blank"); await g.goto(B + "swing.html"); await g.locator(".sw-pcam").click(); await rec(4000); await saved(7); L = await lib(); check("直接從影片頁錄的：沒有洞號", len(L) == 7 and not L[0]["loc"], L[0]); await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_timeout(500); check("相機返回：影片主畫面", await g.locator(".sw-empty").count() == 1 and "swing.html" in g.url, g.url)
    # 動作感應器：拒絕、沒有回應、出錯都照樣換頁、照樣能錄、不再問
    for ans, v, n in (("denied", "denied", 1), ("none", "timeout", 1), ("throw", "", 2)):
        await g.goto(B + "caddie.html"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(1800)
        if await g.locator(".ch-live").count(): await g.locator(".ch-live").click(); await g.wait_for_timeout(1500)
        await g.evaluate("a=>{delete sessionStorage['mi-tilt-ask'];sessionStorage.__ask='[]';sessionStorage.__ans=a}", ans); t0 = time.time(); await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*", timeout=15000); dt = time.time() - t0; await g.locator(CAM).wait_for(timeout=20000); k = len(await lib()); await rec(3500); await saved(k + 1); a = await g.evaluate(ASK); L = await lib()
        await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_url("**/caddie.html", timeout=20000); await g.wait_for_timeout(2300); await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*", timeout=15000); await g.locator(CAM).wait_for(timeout=20000); a2 = await g.evaluate(ASK)
        check(f"動作感應器 {ans}：照樣換頁（{dt:.1f} 秒）、照樣能錄，再按一次{'不再問' if n == 1 else '（沒有得到回答）再問一次'}", dt < 10 and len(L) == k + 1 and a["ask"] == [["caddie.html", True]] and a["v"] == v and len(a2["ask"]) == n, (dt, a["ask"], a["v"], a2["ask"]))
    await g.goto(B + "caddie.html"); await g.wait_for_timeout(1800)
    # 相機開不了：停在影片主畫面寫原因，一樣回得到桿弟
    await g.goto(B + "caddie.html"); await g.wait_for_selector(".cad-cam"); await g.wait_for_timeout(1500); await c.add_init_script("navigator.mediaDevices.getUserMedia=()=>Promise.reject(new DOMException('x','NotAllowedError'))"); await g.click(".cad-cam"); await g.locator(".sw-empty .bksq").wait_for(timeout=15000); await g.screenshot(path=O + "cam_deny.png"); t = await g.locator(".sw-notice").inner_text(); await g.locator(".sw-empty .bksq").click(); await g.wait_for_url("**/caddie.html", timeout=15000); check("沒有相機權限：寫原因、有返回，按了回桿弟", "相機" in t, t)
    await c.set_offline(True); await g.wait_for_selector(".cad-cam"); await g.wait_for_timeout(1500); await g.click(".cad-cam"); await g.wait_for_timeout(600); check("沒有網路：留在桿弟、寫一句", "caddie.html" in g.url and "沒有網路" in (await g.locator(".cad-msg").inner_text()).replace("\u200b", ""), g.url); await c.close()
    check("沒有 JS 錯誤", not er, er[:4])
async def spot(b):   # 按「錄影」帶過去的地點：站在發球台旁邊才寫第幾洞，只看得出在球場就只寫球場，不在球場、沒有定位不寫（使用者 2026-12-31）
    import urllib.parse as U
    for nm, p, shots, want in [("站在發球台", 0, 0, "南寶|B|5|開球區"), ("記完第一桿還在發球台", 0, 1, "南寶|B|5|開球區"), ("球道中間", .5, 2, "南寶"), ("離球場兩公里、還沒記桿", "far", 0, "-"), ("沒有定位、還沒記桿", None, 0, "-"), ("沒有定位、記了兩桿", None, 2, "-"), ("很遠、記了兩桿", "far", 2, "-")]:
        er = []; st, X = state("南寶", 2, 5, done=B9[:4], shots=shots, nine=([2, 0], [1, 0])); c = await ctx(b, 393, 780, "light", where(X, p), perm=["camera", "microphone"]); g = await openp(c, st, er); await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*"); q = U.unquote(g.url.split("#cam=")[1]); at = await g.evaluate("sessionStorage.getItem('mi-cam-at')"); check(f"{nm}：{want}", q == want and bool(at) == (want != "-") and not er, (q, at, er)); await c.close()
    # 忘了切到下一洞就錄（使用者 2026-12-30）：桿弟停在 B5，人在別洞 → 影片標人在的那一洞；桿弟自己不動
    for nm, (j, h), p, score, want in [("記好了、站在下一洞的發球台", (2, 6), 0, (3, 2), ["B", "6", "開球區"]), ("忘了記、站在下一洞的發球台", (2, 6), 0, None, ["B", "6", "開球區"]), ("記好了、走到下一洞的球道", (2, 6), .5, (3, 2), ["南寶"]), ("忘了切兩洞", (2, 7), 0, (3, 2), ["B", "7", "開球區"]), ("還在這一洞的果嶺邊", (2, 5), .97, None, ["南寶"]), ("打完第 9 洞、站在後九第 1 洞", (1, 1), 0, (3, 2), ["A", "1", "開球區"]), ("打完第 9 洞、後九還沒選、站在 C 第 1 洞", (0, 1), 0, (3, 2), ["C", "1", "開球區"])]:
        er = []; last = j != 2; st, X = state("南寶", 2, 9 if last else 5, done=B9[:8] if last else B9[:4], shots=3, score=score); st["mi-caddie-nine"] = json.dumps({"day": TD, "d": TD, "sh": "南寶", "f": "2:0", "b": None if j == 0 else "1:0"}); Y = next(x for x in DATA[CI("南寶")]["layouts"][j]["holes"] if x["h"] == h); c = await ctx(b, 393, 780, "light", where(Y, p), perm=["camera", "microphone"]); g = await openp(c, st, er); h0 = await g.evaluate("JSON.parse(localStorage['mi-caddie'])"); await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*"); q = U.unquote(g.url.split("#cam=")[1]).split("|"); h1 = await g.evaluate("JSON.parse(localStorage['mi-caddie'])")
        check(f"{nm}：影片標 {' '.join(want)}，桿弟還停在原本那一洞", q == (want if len(want) == 1 else ["南寶"] + want) and h0 == h1 and not er, (q, h0, h1, er)); await c.close()
async def moved(b):   # 相機一直開著、走到別的地方才錄：離進相機的地方遠了只寫球場，離開球場不寫，走回來照樣寫第幾洞（使用者 2026-12-31）
    er = []; st, X = state("南寶", 2, 5, done=B9[:4], nine=([2, 0], [1, 0])); p0 = where(X, 0); c = await ctx(b, 393, 780, "light", p0, perm=["camera", "microphone"]); g = await openp(c, dict(st, **{"__swing_delegate": "CPU"}), er); await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*"); await g.locator(CAM).wait_for(timeout=20000)
    LS = "async()=>(await window.__swing.lib.list()).map(m=>m.loc)"
    async def one(nm, d, want):
        n = len(await g.evaluate(LS))
        if d is not None: await c.set_geolocation({"latitude": p0[0] + d / 111200, "longitude": p0[1], "accuracy": 5})
        await g.locator(CAM).click(); await g.wait_for_timeout(3800); await g.locator(".sw-rec").click(); L = []
        for _ in range(60):
            L = await g.evaluate(LS)
            if len(L) > n and L[0] == want: break
            await g.wait_for_timeout(300)
        await g.wait_for_timeout(900); L = await g.evaluate(LS); check(f"{nm}：{want or '不寫'}", len(L) == n + 1 and L[0] == want, L)
    T5 = "南寶 B 第 5 洞・開球區"; await one("站在發球台", 0, T5); await one("旁邊走 30 公尺", 30, T5); await one("走到 120 公尺外", 120, "南寶"); await one("走回來", 5, T5)
    await g.evaluate("()=>{navigator.geolocation.getCurrentPosition=(a,b)=>b({code:2});}"); await one("問不到位置、剛進來", None, T5); await g.evaluate("()=>{const a=JSON.parse(sessionStorage['mi-cam-at']);a[2]-=1500000;sessionStorage['mi-cam-at']=JSON.stringify(a)}"); await one("問不到位置、進來 25 分鐘了", None, "南寶"); await g.evaluate("()=>{delete navigator.geolocation.getCurrentPosition}"); await one("離開球場 3 公里", 3000, None); await g.evaluate("()=>{navigator.geolocation.getCurrentPosition=(a,b)=>b({code:2});}"); await one("離開之後問不到位置：不會變回第幾洞", None, None); ps = await g.evaluate("async()=>(await window.__swing.lib.list()).map(m=>m.pos||null)"); check("每一段記了大約的位置（三位小數），只在清單裡", len(ps) >= 7 and all(p and all(round(v, 3) == v for v in p) for p in ps), ps); by = await g.evaluate("async()=>{const L=window.__swing.lib,a=(await L.list()).pop(),f=await L.file(a.id),t=new TextDecoder('latin1').decode(await f.arrayBuffer());const i=t.indexOf('MIsw');return t.slice(i,i+4000)}"); check("影片檔裡沒有位置", "MIsw" in by and str(ps[-1][0]) not in by and '"pos"' not in by, by[:300])
    lg = await g.evaluate("()=>JSON.stringify((window.__swing||{}).dbg||[])"); check("除錯紀錄沒有座標", str(p0[0])[:6] not in lg and "南寶" not in lg, ""); # 沒開桿弟、直接從影片頁錄：不寫地點，只留線索；沒給過定位權限的不問、不記
    for gps in (1, 0):
        await g.evaluate("()=>{delete navigator.geolocation.getCurrentPosition}"); await c.set_geolocation({"latitude": p0[0], "longitude": p0[1], "accuracy": 5}); await g.evaluate("k=>{sessionStorage.removeItem('mi-cam-at');if(k)localStorage['mi-gps-ok']='1';else{localStorage.removeItem('mi-gps-ok');localStorage.removeItem('mi-gps-last')}}", gps)
        if not gps: await c.clear_permissions(); await c.grant_permissions(["camera", "microphone"])
        await g.goto("about:blank"); await g.goto(B + "swing.html"); await g.locator(".sw-pcam").click(); await g.locator(CAM).wait_for(timeout=20000); await one("從影片頁直接錄" + ("" if gps else "、沒給過定位"), None, None); ps = await g.evaluate("async()=>(await window.__swing.lib.list())[0].pos||null"); check("　" + ("記了大約的位置" if gps else "沒有記位置"), bool(ps) == bool(gps), ps)
    check("沒有 JS 錯誤", not er, er[:3]); await c.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        for k in WHAT: print("—", k); await globals()[k](b)
        await b.close()
    print(f"{sum(ok)}/{len(ok)}"); sys.exit(0 if all(ok) else 1)
if __name__ == "__main__": asyncio.run(main())
