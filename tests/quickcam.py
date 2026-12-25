# 上場記錄的手機版面（左下「錄影」、右下成績一小格）和「錄影」來回（使用者 2026-12-25，docs/2026-12/2026-12-25_桿弟錄影鍵與成績收合.md）
# 用法：CAD_BASE=http://127.0.0.1:埠 quickcam.py [layout|others|panel|cam …]（不寫＝全部；layout 約 4 分鐘、cam 約 1.5 分鐘）；截圖在 $MI_OUT（預設 /tmp/golf_tests/）quickcam_*.png
import asyncio, os, sys, json, datetime
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"; sys.path.insert(0, R0 + "tests"); import cadlib  # noqa
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; O = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(O, exist_ok=True); O += "quickcam_"; ok = []; WHAT = sys.argv[1:] or ["layout", "others", "panel", "cam"]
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
add(':scope>.cad-here','定位');add(':scope>.cad-ph','空拍');add('.cad-add','＋');add(':scope>.cad-cam','錄影');add(':scope>.cad-finb','記錄成績');add(':scope>.cad-sc','成績');add(':scope>.hud.tl','離旗桿');add(':scope>.hud.br','建議框');const nk=K.length;add(':scope>.cad-tag','標籤');add('svg text.cad-seg','碼數');add('svg text.cad-pptxt','推');for(let i=K.length-1;i>=nk;i--)if(K[i].n==='碼數'&&((K[i].y+K[i].b)/2<m.top||(K[i].y+K[i].b)/2>m.bottom))K.splice(i,1);
for(let i=0;i<K.length;i++)for(let j=i+1;j<K.length;j++){const a=K[i],b=K[j];if(j>=nk&&i>=nk)continue;if(a.x<b.r-1&&a.r>b.x+1&&a.y<b.b-1&&a.b>b.y+1)bad.push(a.n+' '+a.t+' × '+b.n+' '+b.t)}
K.forEach((a,i)=>{if(a.x<m.left-1||a.r>m.right+1||a.y<m.top-1||a.b>m.bottom+1)bad.push('超出地圖 '+a.n+' '+a.t);if(i<nk&&a.e.tagName==='BUTTON'&&(a.r-a.x<44||a.b-a.y<44))bad.push('太小 '+a.n);if(i<nk&&a.n!=='建議框'&&(a.e.scrollWidth>a.e.clientWidth+1||a.e.scrollHeight>a.e.clientHeight+1))bad.push('字放不下 '+a.n+' '+a.t)});
const sv=M.querySelector(':scope>svg'),T=sv.getScreenCTM(),P=[],pt=(x,y,w)=>P.push([x*T.a+T.e,y*T.d+T.f,w]);sv.querySelectorAll('circle[data-i]').forEach(e=>pt(+e.getAttribute('cx'),+e.getAttribute('cy'),'第'+(+e.dataset.i+1)+'桿'));
sv.querySelectorAll('polyline.cad-plan,polyline.cad-trk').forEach(e=>{const q=e.getAttribute('points').trim().split(/\\s+/).map(z=>z.split(',').map(Number));for(let i=0;i<q.length-1;i++)for(let k=0;k<=8;k++)pt(q[i][0]+(q[i+1][0]-q[i][0])*k/8,q[i][1]+(q[i+1][1]-q[i][1])*k/8,'路線')});
sv.querySelectorAll('ellipse').forEach(e=>{const r=e.getBoundingClientRect();[[r.left,r.top+r.height/2],[r.right,r.top+r.height/2],[r.left+r.width/2,r.top],[r.left+r.width/2,r.bottom]].forEach(q=>P.push([q[0],q[1],'落點圈']))});
sv.querySelectorAll(':scope>polygon').forEach(e=>{const r=e.getBoundingClientRect();P.push([r.left,r.top,'旗子'],[r.right,r.bottom,'旗子'])});
const hid=new Set();P.forEach(q=>K.slice(0,nk).forEach(a=>{if(q[0]>a.x-1&&q[0]<a.r+1&&q[1]>a.y-1&&q[1]<a.b+1)hid.add(q[2]+'在'+a.n+'下面')}));const br=M.querySelector(':scope>.hud.br'),rs=br?[...br.querySelectorAll('.r i')].map(e=>e.textContent):[];
const sc=M.querySelector('.cad-sc'),ell=[...sv.querySelectorAll('ellipse')].length;return {bad,hid:[...hid],m:[Math.round(m.width),Math.round(m.height)],bottom:Math.round(innerHeight-m.bottom),sc:sc?sc.innerText.replace(/\\s+/g,' '):null,miss:!!(sc&&sc.classList.contains('miss')),keys:K.slice(0,nk).map(a=>a.n),rows:rs.join(''),hd:br&&br.querySelector('.hd')?br.querySelector('.hd').innerText:'',over:br?br.scrollHeight-br.clientHeight:0,card:!!(document.querySelector('.cad-foot .cad-card')||{}).offsetHeight,errs:[]}}"""
B9 = [(2, h) for h in range(1, 10)]; A9 = [(1, h) for h in range(1, 10)]
YM = [(0, h) for h in range(1, 19)]
P5 = next(x["h"] for x in DATA[CI("揚昇")]["layouts"][0]["holes"] if x["par"] == 5)
SCH = next(((c["short"], j, x["h"]) for c in DATA for j, L in enumerate(c["layouts"]) for x in L["holes"] if x.get("sch")), None)
# 名字, state 的參數, GPS（球洞上的幾成；None＝沒有定位；"far"＝不在此洞）, 預期那一小格
SC = [("一桿都沒記", dict(sh="南寶", j=2, h=1, nine=([2, 0], None)), 0, "前九 –"),
      ("記一半", dict(sh="南寶", j=2, h=6, done=B9[:5], nine=([2, 0], None)), 0, "前九 2"),
      ("漏記", dict(sh="南寶", j=2, h=6, done=B9[:5], miss=[(2, 3)], nine=([2, 0], None)), 0, "漏 1 洞"),
      ("後九", dict(sh="揚昇", j=0, h=14, done=YM[:13]), 0, "後九 2"),
      ("Par5 八桿", dict(sh="揚昇", j=0, h=P5, done=YM[:P5 - 1], shots=8), .95, None),
      ("Par5 四桿還沒打", dict(sh="南寶", j=2, h=1, nine=([2, 0], None)), "far", None),
      ("有後前", dict(sh="南寶", j=2, h=4, done=B9[:3], shots=1, nine=([2, 0], None)), .68, None),
      ("打了兩桿", dict(sh="揚昇", j=0, h=P5, done=YM[:P5 - 1], shots=2), .5, None),
      ("沒定位", dict(sh="揚昇", j=0, h=3, done=YM[:2], shots=2), None, None),
      ("記完成績", dict(sh="南寶", j=2, h=5, done=B9[:4], shots=4, score=(4, 2), nine=([2, 0], None)), .95, "前九 2"),
      ("八桿記完", dict(sh="揚昇", j=0, h=P5, done=YM[:P5 - 1], shots=8, score=(8, 2)), .95, None)]
if SCH: SC.append(("示意洞", dict(sh=SCH[0], j=SCH[1], h=SCH[2]), "nogeo", None))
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
                need = {"錄影", "成績", "空拍", "定位"} - ({"空拍"} if p == "nogeo" and 0 else set())
                if not need <= set(z["keys"]): v.append(("少了鍵", z["keys"]))
                if z["card"]: v.append("下面那一條還在")
                if z["bottom"] > 14: v.append(("地圖沒有到底", z["bottom"]))
                if want and want not in (z["sc"] or ""): v.append(("成績那一格", z["sc"]))
                if (nm == "漏記") != z["miss"]: v.append(("黃底", z["miss"]))
                if z["rows"] and z["rows"] != "①②③④⑤⑥⑦⑧⑨⑩"[:len(z["rows"])]: v.append(("不是由上往下", z["rows"]))
                if nm == "Par5 八桿" and not z["rows"].startswith("①②③④⑤⑥⑦⑧"): v.append(("八桿沒有全列", z["rows"]))
                pr[(w, h, th, nm)] = (v, z)
            except Exception as e: pr[(w, h, th, nm)] = ([str(e)[:200]], {})
            finally: await c.close()
    for w, h, th in sizes:
        await asyncio.gather(*[one(w, h, th, *s) for s in SC if not os.environ.get("QC_ONLY") or s[0] in os.environ["QC_ONLY"].split(",")])
        r = {k[3]: v for k, v in pr.items() if k[:3] == (w, h, th)}; f = {k: v[0] for k, v in r.items() if v[0]}; check(f"{w}×{h} {th}：{len(r)} 種狀況，鍵和字沒有重疊、路線沒有被蓋住", not f, "\n      " + "\n      ".join(f"{k}: {v}" for k, v in f.items()))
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
            good = k[1] and k[2] is None and k[3] is None and (k[1][:2] == [8, 60] and k[1][2] == k[0][2] if k[0] else k[1][:2] == [8, 8]); check(f"{w} {th} {nm}：空拍的位置對、沒有錄影、沒有重疊", good and bool(k[0]) == chip and not z["bad"] and not z["hid"] and "①②③④⑤⑥⑦⑧⑨⑩".startswith(z["rows"]), (k, z["bad"], z["hid"], z["rows"])); await c.close()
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
        s0 = (await g.locator(".cad-sc").inner_text()).replace("▴", " ▴").split(); check(f"{w} {th} 右下那一格：後九、現在幾桿", s0 == ["後九", str(sm(1)), "▴"], s0)
        await g.click(".cad-sc"); await g.wait_for_timeout(350); z = await g.evaluate(PANEL); await g.screenshot(path=f"{O}panel_{w}{th}.png")
        kls = lambda v: "d0" if v <= 0 else f"d{min(v, 3)}"; e0 = [fmt(dv[f"南寶|2|{n}"]) if n != 7 else "?" for n in range(1, 10)]; k0 = [kls(dv[f"南寶|2|{n}"]) if n != 7 else "miss" for n in range(1, 10)]
        check(f"{w} {th} 前九：B、洞號 1–9、每洞加幾、漏記的是「?」、幾桿", z and z["rows"][0] == {"t": "前九 B", "h": "1,2,3,4,5,6,7,8,9", "c": e0, "k": k0, "s": str(sm(2))}, (z, e0)); check(f"{w} {th} 後九：A、四洞、現在這一洞黃框、沒打的空格", z["rows"][1]["t"] == "後九 A" and z["rows"][1]["c"] == [fmt(dv[f"南寶|1|{n}"]) for n in range(1, 5)] + ["*", "", "", "", ""] and z["rows"][1]["k"][4:] == ["no"] * 5 and z["rows"][1]["s"] == str(sm(1)), z["rows"][1])
        check(f"{w} {th} 總桿＝兩邊加起來；沒有超出、截斷、太小", z["tot"] == str(sm(1) + sm(2)) and z["over"] <= 0 and not z["clip"] and not z["sm"] and len(z["rows"]) == 2, z)
        await g.click(".cad-sheet .scp .x"); await g.wait_for_timeout(200); a = await g.evaluate(PANEL); await g.click(".cad-sc"); await g.wait_for_timeout(200); await g.mouse.click(w / 2, 140); await g.wait_for_timeout(200); check(f"{w} {th} ✕、點外面都關", a is None and await g.evaluate(PANEL) is None)
        await g.click(".cad-sc"); await g.wait_for_timeout(200); await g.locator(".scp-n").nth(0).locator(".scp-g button").nth(6).click(); await g.wait_for_timeout(700); t = (await g.locator(".cad-hole").inner_text()).split(); s1 = (await g.locator(".cad-sc").inner_text()).replace("▴", " ▴").split(); check(f"{w} {th} 點漏記的那一格：關掉、到前九第 7 洞，正在這一洞就不算漏", await g.evaluate(PANEL) is None and t[1] == "7" and s1 == ["前九", str(sm(2)), "▴"], (t, s1)); await c.close()
    st, X = state("南寶", 2, 3, done=B9[:2], nine=([2, 0], None)); c = await ctx(b, 393, 852, "light", where(X, 0)); g = await openp(c, st, er); await g.click(".cad-sc"); await g.wait_for_timeout(300); z = await g.evaluate(PANEL); check("後九還沒選：只有前九", [r["t"] for r in z["rows"]] == ["前九 B"], z); await c.close()
    st, X = state("揚昇", 0, 12, done=YM[:11]); c = await ctx(b, 393, 852, "light", where(X, 0)); g = await openp(c, st, er); await g.click(".cad-sc"); await g.wait_for_timeout(300); z = await g.evaluate(PANEL); await g.screenshot(path=O + "panel_18.png"); check("18 洞的球場：前九 OUT、後九 IN，洞號 10–18", [r["t"] for r in z["rows"]] == ["前九 OUT", "後九 IN"] and z["rows"][1]["h"] == ",".join(map(str, range(10, 19))), z); await c.close()
    check("沒有 JS 錯誤", not er, er[:3])
# 錄影來回：桿弟 → 相機 → 錄一段 → 返回 → 同一洞；縮圖、暫存區繞一圈也回得來；影片庫那一段有球場和洞號，使用者寫的備註不混在一起；存出去的檔也有
CAM = ".sw-rec:not([disabled])"
async def cam(b):
    er = []; st, X = state("南寶", 2, 5, done=B9[:4], shots=2, nine=([2, 0], [1, 0])); c = await ctx(b, 393, 780, "light", where(X, .5), perm=["camera", "microphone"], accept_downloads=True)
    # iPhone 的樣子：動作感應器要點一下才准問
    await c.add_init_script("window.__ask=[];window.DeviceMotionEvent=window.DeviceMotionEvent||function(){};DeviceMotionEvent.requestPermission=()=>{const a=navigator.userActivation&&navigator.userActivation.isActive;__ask.push(!!a);return a?Promise.resolve('granted'):Promise.reject(new DOMException('no gesture','NotAllowedError'))}")
    g = await openp(c, dict(st, **{"__swing_delegate": "CPU"}), er); WH = "()=>({m:document.querySelector('.cad-mode').dataset.m,c:document.querySelector('.cad-course .cn b').textContent,h:document.querySelector('.cad-hole .hn b').textContent,seg:document.querySelector('.cad-seg').innerText.replace(/\\s+/g,' '),rows:document.querySelector('.cad-map .hud.br').innerText.replace(/\\s+/g,' '),rec:JSON.parse(localStorage['mi-caddie-shots']).holes,home:!!document.querySelector('.cad-home')})"
    # 剛按＋（面板按確認）就馬上去錄影：那一桿一定已經存好
    await g.click(".cad-add"); await g.wait_for_timeout(400); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(300); w0 = await g.evaluate(WH); n0 = len(w0["rec"]["南寶|2|5"]["s"]); check("按＋記了第 3 桿", n0 == 3, n0)
    async def go(): await g.click(".cad-cam"); await g.wait_for_url("**/swing.html#cam=*"); await g.locator(CAM).wait_for(timeout=20000)
    async def rec(ms):
        await g.locator(CAM).click(); await g.wait_for_timeout(ms); vis = await g.locator(".sw-cxl").is_visible(); await g.locator(".sw-rec").click(); await g.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=9000); return vis
    lib = lambda: g.evaluate("async()=>(await window.__swing.lib.list()).map(m=>({loc:m.loc,note:m.note||'',tag:m.tag||null,secs:m.secs,mem:!!m.mem}))")
    async def saved(n):
        for _ in range(60):
            if len(await lib()) >= n and not await g.locator(".sw-lthumb em.busy").count(): return
            await g.wait_for_timeout(300)
    async def back(nm):
        await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_url("**/caddie.html", timeout=20000); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2300); w = await g.evaluate(WH); check(f"{nm}：回到桿弟同一場同一洞，模式、前後九、每一桿都一樣", {k: w[k] for k in ("m", "c", "h", "seg", "rec", "home")} == {k: w0[k] for k in ("m", "c", "h", "seg", "rec", "home")}, (w, w0)); return w
    await go(); s = await g.evaluate("()=>({cam:document.querySelector('.sw-wrap').classList.contains('sw-camon'),home:!!document.querySelector('.sw-empty'),lp:JSON.parse(localStorage['mi-last-page']).p,ask:window.__ask})"); check("按「錄影」：直接是相機，不停在影片主畫面；App 被關掉再開會回桿弟", s["cam"] and not s["home"] and s["lp"] == "caddie.html", s); await g.wait_for_timeout(700); await g.screenshot(path=O + "cam1.png")
    vis = await rec(4500); check("錄影中沒有「返回」（不能跳走）", not vis); a = await g.evaluate("()=>window.__ask"); check("動作感應器：換頁時沒有點擊問不到，按錄影鍵那一下才問到；相機照樣能錄", a and a[-1] is True and (len(a) == 1 or a[0] is False), a)
    await saved(1); L = await lib(); check("影片庫那一段有球場和洞號、備註是空的", len(L) == 1 and L[0]["loc"] == "南寶 B 第 5 洞" and L[0]["note"] == "" and not L[0]["mem"], L)
    # 自己寫備註：兩個都在
    await g.locator(".sw-nmk").click(); await g.wait_for_timeout(300); t = await g.locator(".sw-lnote b").first.inner_text(); await g.fill(".sw-lnin", "三號木桿 大右曲"); await g.screenshot(path=O + "cam_note.png"); await g.locator(".sw-lok").click(); await g.wait_for_timeout(500); L = await lib(); check("自己寫的備註照寫的存，球場洞號另外留著；卡片標題看得到是哪一洞", "南寶 B 第 5 洞" in t and L[0]["note"].endswith("三號木桿 大右曲") and L[0]["loc"] == "南寶 B 第 5 洞" and L[0]["tag"]["club"] == "3W", (t, L))
    vis = await rec(4000); await saved(2); L = await lib(); check("留在相機錄第二段：也算這一洞，沒有沾到上一段的備註", len(L) == 2 and L[0]["loc"] == "南寶 B 第 5 洞" and L[0]["note"] == "", L)
    w = await back("錄兩段後按返回"); check("回來馬上有定位", "live" in (await g.locator(".cad-here").get_attribute("class")), await g.locator(".cad-here").get_attribute("class")); lp = await g.evaluate("()=>JSON.parse(localStorage['mi-last-page']).p"); check("回來之後「上次那一頁」是桿弟", lp == "caddie.html", lp)
    # 相機 → 縮圖的回看 → 暫存區 → 返回 → 相機 → 返回 → 桿弟
    await go(); await g.locator(".sw-lthumb").wait_for(timeout=8000); await g.wait_for_timeout(500); await g.locator(".sw-lthumb").click(); await g.locator(".sw-nback").wait_for(timeout=60000); await g.wait_for_timeout(500); await g.screenshot(path=O + "cam_review.png"); tx = await g.locator(".sw-snote").inner_text(); check("回看上緣沒寫備註時寫哪一洞", "南寶 B 第 5 洞" in tx.replace("\u200b", ""), tx)
    await g.locator(".sw-nall").click(); await g.locator(".sw-lcard").first.wait_for(); await g.wait_for_timeout(500); await g.screenshot(path=O + "cam_lib.png"); cs = [x.replace("\u200b", "") for x in await g.locator(".sw-lcard").all_inner_texts()]; check("暫存區的卡片：哪一洞、自己寫的備註都看得到", all("南寶 B 第 5 洞" in x for x in cs) and "三號木桿 大右曲" in cs[1], cs)
    await g.locator(".sw-lback").click(); await g.locator(CAM).wait_for(timeout=20000); check("暫存區返回：回到相機", "#cam=" in g.url); await back("縮圖、暫存區繞一圈再返回")
    # 剛按停止就返回：等存好才走
    await go(); await g.locator(CAM).click(); await g.wait_for_timeout(4000); await g.locator(".sw-rec").click(); await g.locator(".sw-camov .sw-cxl").wait_for(); await back("剛按停止就返回"); await go(); await saved(3); L = await lib(); check("那一段也存好了、也有洞號", len(L) == 3 and L[0]["loc"] == "南寶 B 第 5 洞" and L[0]["secs"] > 3, L)
    # 錄到一半網頁被關掉：救回來的那一段一樣有洞號
    await g.locator(CAM).click(); await g.wait_for_timeout(14000); await g.goto("about:blank"); await g.goto(B + "swing.html"); await g.locator(".sw-pcam").wait_for()
    for _ in range(80):
        if len(await lib()) >= 4: break
        await g.wait_for_timeout(300)
    L = await lib(); check("錄到一半跳掉：下次打開影片頁放進暫存區，一樣有洞號", len(L) == 4 and L[0]["loc"] == "南寶 B 第 5 洞", L); check("直接開影片頁：照舊是主畫面，沒有多的返回", await g.locator(".sw-empty").count() == 1 and not await g.locator(".sw-empty .bksq").count())
    # 存出去的檔：MIsw 有 loc 和 note，swing_meta.py 印得出來
    mi = await g.evaluate("async()=>{const L=await window.__swing.lib.list(),o=[];for(const m of L){const f=await window.__swing.lib.file(m.id);o.push([m.note||'',Array.from(new Uint8Array(await f.arrayBuffer())).length])}return o}"); check("每一段的檔都讀得到", all(x[1] > 20000 for x in mi), mi)
    await g.locator(".sw-plib").click(); await g.locator(".sw-lcard").nth(3).click(button="right"); await g.locator(".sw-lmodal").wait_for(); await g.wait_for_timeout(300); btn = g.locator(".sw-lmodal button", has_text="原始影片")
    async with g.expect_download(timeout=60000) as dl: await btn.click()
    f = O + "saved.mp4"; await (await dl.value).save_as(f); import subprocess; out = subprocess.run([sys.executable, R0 + "scripts/swing_meta.py", f, "--json"], capture_output=True, text=True).stdout; ok1 = "哪一洞： 南寶 B 第 5 洞" in out and "三號木桿 大右曲" in out; check("存出去的檔：scripts/swing_meta.py 印得出哪一洞和備註", ok1, out[:600])
    print("    ", out.split("\n")[1:4])
    # 直接從影片頁進相機：不帶洞號、返回照舊是主畫面
    await g.goto("about:blank"); await g.goto(B + "swing.html"); await g.locator(".sw-pcam").click(); await rec(4000); await saved(5); L = await lib(); check("直接從影片頁錄的：沒有洞號", len(L) == 5 and not L[0]["loc"], L[0]); await g.locator(".sw-camov .sw-cxl").click(); await g.wait_for_timeout(500); check("相機返回：影片主畫面", await g.locator(".sw-empty").count() == 1 and "swing.html" in g.url, g.url)
    # 相機開不了：停在影片主畫面寫原因，一樣回得到桿弟
    await g.goto(B + "caddie.html"); await g.wait_for_selector(".cad-cam"); await g.wait_for_timeout(1500); await c.add_init_script("navigator.mediaDevices.getUserMedia=()=>Promise.reject(new DOMException('x','NotAllowedError'))"); await g.click(".cad-cam"); await g.locator(".sw-empty .bksq").wait_for(timeout=15000); await g.screenshot(path=O + "cam_deny.png"); t = await g.locator(".sw-notice").inner_text(); await g.locator(".sw-empty .bksq").click(); await g.wait_for_url("**/caddie.html", timeout=15000); check("沒有相機權限：寫原因、有返回，按了回桿弟", "相機" in t, t)
    await c.set_offline(True); await g.wait_for_selector(".cad-cam"); await g.wait_for_timeout(1500); await g.click(".cad-cam"); await g.wait_for_timeout(600); check("沒有網路：留在桿弟、寫一句", "caddie.html" in g.url and "沒有網路" in (await g.locator(".cad-msg").inner_text()).replace("\u200b", ""), g.url); await c.close()
    check("沒有 JS 錯誤", not er, er[:4])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        for k in WHAT: print("—", k); await globals()[k](b)
        await b.close()
    print(f"{sum(ok)}/{len(ok)}"); sys.exit(0 if all(ok) else 1)
if __name__ == "__main__": asyncio.run(main())
