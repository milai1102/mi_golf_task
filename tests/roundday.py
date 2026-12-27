# 整整一場從頭走到尾（2026-12-23，v508）：到球場 → 上場記錄 → 18 洞一桿一桿按＋、記成績、下一洞，中間一直在桿弟和影片、成績、關於之間切來切去、
#   重新整理、App 被關掉再開 → 最後一洞 → 今天的卡片 → 隔天打過的清單 → 匯出備份。
# 自己另外記一份「輸入了什麼」（MODEL），每一步之後都和 localStorage 的 mi-caddie-shots 逐桿比：桿不能少、不能多、不能跑到別洞／別天／別的球場，球桿、成績、GPS 都不能變。
# 假的定位和手機一樣一直送（每秒一筆、有抖動）：位置、狀態放在 localStorage 的 __geo，換頁、重開 App 都接得上；時間也是假的（__toff：07:30 開打、走路時時間走得快，一場約四個多小時）。
# 南寶（三個九洞）：行事曆排了今天、事先規劃過，從成績頁「今天 上場 ›」進來；停車場預設 A 區，記了兩桿才改成 C 搬過去；後九自己點「？」選 B。
# 已知沒過的一項（v508，2026-12-23）：前九跳過一洞，隔天的計分卡把後九第一洞算進前九（roundlist.js 每 9 洞切一列、不看是哪一區），總桿是對的。
#   （「還沒定位就按＋、馬上切去影片」2026-12-25 修好：別頁等到的定位替它記著，gps_pre.js 的 mi-gps-got）
# 用法：CAD_BASE=http://127.0.0.1:埠 python3 tests/roundday.py [light|dark] [寬度] [球場簡稱]（預設 light 393 南寶；揚昇、第一、長庚 也可以），約 8 分鐘；截圖 MI_OUT，預設 /tmp/golf_tests/
import asyncio, json, math, os, sys, time
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cadlib
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
BASE = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"
TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; CS = sys.argv[3] if len(sys.argv) > 3 else "南寶"
ONLY = int(os.environ.get("MI_HOLES", "18"))   # 只打前幾洞（除錯用）
OUTD = os.environ.get("MI_OUT", "/tmp/golf_tests/"); os.makedirs(OUTD, exist_ok=True); O = f"{OUTD}roundday_{TH}{W}_{CS}_"
ok = []; bad = []; WHERE = "開始"
def check(name, cond, extra="", quiet=False):
    ok.append(bool(cond))
    if not cond: bad.append(f"[{WHERE}] {name}")
    if not cond or not quiet: print(("OK  " if cond else "BAD ") + f"[{WHERE}] {name}", "" if cond else extra, flush=True)
    return bool(cond)

# ---- 球場 ----
rep = open(R0 + "reports/caddie.html", encoding="utf-8").read(); D = cadlib.fill(json.JSONDecoder().raw_decode(rep[rep.index("const REPORT = ") + 15:])[0])
SEC = [x for x in D["sections"] if x.get("kind") == "caddie"][0]["data"]
crs = lambda s: next(c for c in SEC if c["short"] == s)
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H["ll"]; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def along(H, f):   # 沿著路線走到第 f 成
    P = H.get("path") or [H["tee"], H["pin"]]; seg = [math.dist(P[i], P[i + 1]) for i in range(len(P) - 1)]; L = sum(seg) * f
    for i, s in enumerate(seg):
        if L <= s or i == len(seg) - 1:
            t = min(1, L / s if s else 0); return [P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t]
        L -= s
def m_(a, b): return math.hypot((a[0] - b[0]) * 111200, (a[1] - b[1]) * 111200 * math.cos(math.radians(a[0])))
def off_m(q, dn, de): return q[0] + dn / 111200, q[1] + de / (111200 * math.cos(math.radians(q[0])))

def diff(a, b, at=""):   # 兩份 JSON 第一個不一樣的地方
    if type(a) != type(b): return f"{at}：{str(a)[:60]} → {str(b)[:60]}"
    if isinstance(a, dict): return next((d for k in {**a, **b} for d in [f"{at}/{k}：{'多了' if k not in a else '少了'} {str((b if k not in a else a)[k])[:60]}" if (k in a) != (k in b) else diff(a[k], b[k], f"{at}/{k}")] if d), "")
    if isinstance(a, list): return f"{at}：{len(a)} 個 → {len(b)} 個" if len(a) != len(b) else next((d for i, (x, y) in enumerate(zip(a, b)) for d in [diff(x, y, f"{at}[{i}]")] if d), "")
    return "" if a == b else f"{at}：{a} → {b}"

# ---- 假的時間和定位（每一頁都有，狀態在 localStorage，換頁、重開都接得上） ----
FAKE = r"""(() => { if (window.__fk) return; window.__fk = 1; const R = Date, LS = k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, J = k => { try { return JSON.parse(LS(k) || 'null'); } catch (e) { return null; } };
  /* __toff＝{ b: 加多少毫秒, x: 走路這一段另外再加多少, t0: 真的時間, d: 走多久（真的毫秒）} */
  const pr = o => o && o.d ? Math.max(0, Math.min(1, (R.now() - o.t0) / o.d)) : 1, off = () => { const o = J('__toff'); return o ? o.b + (o.x || 0) * pr(o) : 0; };
  class D extends R { constructor(...a) { if (a.length) super(...a); else super(Math.round(R.now() + off())); } static now() { return Math.round(R.now() + off()); } } window.Date = D; window.__RealDate = R;
  /* __geo＝{ a, b: 從哪走到哪, t0, d, mode: ok|none, from: 真的時間到了才開始有定位, acc } */
  let n = 0; const S = window.__geo = { made: 0, cleared: 0, sent: 0, last: 0 };
  const mk = () => { const g = J('__geo'); if (!g || g.mode !== 'ok' || (g.from && R.now() < g.from)) return null; const k = pr(g), jx = Math.sin((R.now() / 1000) * 1.7) * 2.5, jy = Math.cos((R.now() / 1000) * 2.3) * 2.5; S.sent++;
    return { coords: { latitude: g.a[0] + (g.b[0] - g.a[0]) * k + jy / 111200, longitude: g.a[1] + (g.b[1] - g.a[1]) * k + jx / 100800, accuracy: g.acc || 5, altitude: 120, speed: null, heading: null, altitudeAccuracy: null }, timestamp: D.now() }; };
  const TO = { code: 3, message: 'timeout' }, ws = {}; let id = 0;
  const geo = { watchPosition(f, er, o) { const w = ++id; S.made++; let q = R.now(); const tick = () => { const g = mk(); if (g) { q = R.now(); f(g); } else if (er && R.now() - q > ((o && o.timeout) || 1e9)) { q = R.now(); er(TO); } }; ws[w] = [setInterval(tick, 1000), setTimeout(tick, 250)]; return w; },
    clearWatch(w) { if (ws[w]) { clearInterval(ws[w][0]); clearTimeout(ws[w][1]); delete ws[w]; S.cleared++; } },
    getCurrentPosition(f, er, o) { const q = R.now(), t = () => { const g = mk(); if (g) f(g); else if (R.now() - q > ((o && o.timeout) || 1e9)) er && er(TO); else setTimeout(t, 200); }; setTimeout(t, 150); } };
  Object.defineProperty(navigator, 'geolocation', { value: geo, configurable: true }); })();"""
SEE = """()=>{const vis=e=>e&&e.getClientRects().length&&!e.hidden,t=s=>{const e=document.querySelector(s);return vis(e)?e.innerText.replace(/\\s+/g,''):''};let sel=null,td=null;try{sel=JSON.parse(localStorage['mi-caddie']);td=JSON.parse(localStorage['mi-caddie-today']||'null')}catch(e){}
  return {home:!!document.querySelector('.cad-home'),mode:t('.cad-mode').replace('▾',''),course:t('.cad-course'),hole:t('.cad-hole .hn b'),add:t('.cad-add'),fin:t('.cad-finb'),gps:t('.cad-here'),msg:t('.ask-card')||t('.cad-msg'),sheet:!!document.querySelector('.cad-sheet:not([hidden]) .box'),seg:[...document.querySelectorAll('.cad-seg button')].filter(b=>b.offsetParent).map(b=>{const t=b.querySelector('.nm').textContent.replace('▾','');return (b.classList.contains('on')?'*':'')+(t==='選一區'?'？':t)+'▾'}),sel,td}}"""

class Round:
    def __init__(self, b): self.b = b; self.pg = None; self.er = []; self.M = {}; self.D0 = None; self.size = []; self.j = 0; self.hi = 0; self.li = 0; self.other = {}; self.taps = 0
    # ---- 頁面 ----
    async def start(self):
        self.ctx = await self.b.new_context(viewport={"width": W, "height": 780}, device_scale_factor=2, color_scheme=TH, timezone_id="Asia/Taipei", permissions=["geolocation", "camera", "microphone"], accept_downloads=True)
        await self.ctx.add_init_script(FAKE); await self.newpage()
    async def newpage(self):
        self.pg = await self.ctx.new_page(); self.pg.set_default_timeout(9000)
        self.pg.on("pageerror", lambda e: self.er.append(f"[{WHERE}] {str(e)[:300]}"))
        self.pg.on("console", lambda m: self.er.append(f"[{WHERE}] console {m.text[:250]}") if m.type == "error" and "Failed to load resource" not in m.text and "TensorFlow" not in m.text else None)
    async def wait(self, ms): await self.pg.wait_for_timeout(ms)
    async def see(self): return await self.pg.evaluate(SEE)
    async def shot(self, n): await self.pg.screenshot(path=O + n + ".png")
    # ---- 定位和時間 ----
    async def walk(self, to, mins=2.0, ms=1200, settle=1300, acc=5):
        """走到 to（真的時間 ms 毫秒、假的時間 mins 分鐘），停下來等到新的定位"""
        frm = getattr(self, "at", to); self.at = to; self.truth = to
        await self.pg.evaluate("""([a,b,ms,x,acc])=>{const R=window.__RealDate,t=R.now(),o=JSON.parse(localStorage.__toff),g=JSON.parse(localStorage.__geo);o.b+=(o.x||0);o.x=x;o.t0=t;o.d=ms;localStorage.__toff=JSON.stringify(o);localStorage.__geo=JSON.stringify(Object.assign(g,{a,b,t0:t,d:ms,acc}))}""", [list(frm), list(to), ms, mins * 60000, acc])
        await self.wait(ms + settle)
    async def geo(self, **k): await self.pg.evaluate("k=>{const g=JSON.parse(localStorage.__geo);if(k.delay!=null){k.from=window.__RealDate.now()+k.delay;delete k.delay}localStorage.__geo=JSON.stringify(Object.assign(g,k))}", k)
    async def skip(self, mins): await self.pg.evaluate("x=>{const o=JSON.parse(localStorage.__toff);o.b+=x;localStorage.__toff=JSON.stringify(o)}", mins * 60000)
    # ---- 核對：存著的紀錄＝自己記的那一份 ----
    def key(self, j=None, h=None): H = self.holes[self.n]; return f"{CS}|{self.li if j is None else j}|{H['h'] if h is None else h}"
    async def store(self): return await self.pg.evaluate("()=>JSON.parse(localStorage['mi-caddie-shots']||'null')")
    async def verify(self, why, screen=True):
        o = await self.store() or {"day": None, "holes": {}}; H = o["holes"]; prob = []
        if self.M and o["day"] != self.D0: prob.append(f"日期 {o['day']} 不是 {self.D0}")
        has = lambda r: r and (r.get("s") or r.get("putts") is not None or r.get("on") is not None or r.get("pp"))
        for k in H:
            if k not in self.M and has(H[k]): prob.append(f"多了 {k}：{len(H[k].get('s') or [])} 桿 on={H[k].get('on')} putts={H[k].get('putts')}")
        for k, m in self.M.items():
            r = H.get(k) or {}; s = r.get("s") or []; ts = [z.get("t") for z in s]; want = [z["t"] for z in m["s"]]
            if ts != want: prob.append(f"{k} 的桿不一樣：少 {[t for t in want if t not in ts]} 多 {[t for t in ts if t not in want]}（應該 {len(want)} 桿、現在 {len(ts)} 桿）")
            if len(set(ts)) != len(ts): prob.append(f"{k} 有重複的桿")
            for f in ("on", "putts", "steps"):
                if r.get(f) != m.get(f): prob.append(f"{k} 的 {f}：{r.get(f)}，應該 {m.get(f)}")
            for i, z in enumerate(m["s"]):
                x = next((q for q in s if q.get("t") == z["t"]), None)
                if not x: continue
                if x.get("c") != z["c"]: prob.append(f"{k} 第 {i + 1} 桿球桿 {x.get('c')}，應該 {z['c']}")
                if (x.get("hz") or "") != z.get("hz", ""): prob.append(f"{k} 第 {i + 1} 桿結果 {x.get('hz')}，應該 {z.get('hz')}")
                if z["k"] == "est": continue
                g = x.get("g") or x.get("f"); snap = [x.get("p"), x.get("f"), x.get("g")]
                if z["k"] == "gps":
                    if not g: prob.append(f"{k} 第 {i + 1} 桿沒有 GPS")
                    elif m_(g, z["ll"]) > 15: prob.append(f"{k} 第 {i + 1} 桿的 GPS 離站的地方 {m_(g, z['ll']):.0f} 公尺")
                if z.get("snap") and z["snap"] != snap and not z.get("pend"): prob.append(f"{k} 第 {i + 1} 桿的位置變了 {z['snap']} → {snap}")
                if x.get("wf"): z["pend"] = 1
                else: z["snap"] = snap; z.pop("pend", None)
        ot = await self.pg.evaluate("()=>[localStorage['mi-caddie-days']||'',localStorage['mi-caddie-post']||'{}'].map(t=>{try{return JSON.stringify(JSON.parse(t||'{}'))}catch(e){return t}})")
        if self.plan0:   # 這座球場事先排好的規劃一直都在、沒被改（桿弟會補圖框 fr、照圖框重算，不算改）
            V = await self.pg.evaluate("()=>(JSON.parse(localStorage['mi-caddie-view']||'{}').holes)||{}"); f = lambda r: [[z["c"], z["t"]] for z in (r or {}).get("s", [])]; b = [k for k in self.plan0 if f(V.get(k)) != f(self.plan0[k])]
            if b: prob.append(f"規劃變了 {b}")
        if self.other.get("dp") is not None and ot != self.other["dp"]: prob.append("過去的紀錄變了：" + "；".join(diff(json.loads(self.other["dp"][i] or "{}"), json.loads(ot[i] or "{}")) for i in (0, 1)))
        self.other["dp"] = ot
        check(f"{why}：紀錄和輸入的一樣（{len(self.M)} 洞 {sum(len(m['s']) for m in self.M.values())} 桿）", not prob, prob[:6], quiet=True)
        if prob:   # 壞了一次就照現在的重新對，免得後面每一步都再報一次
            for k, m in self.M.items():
                r = H.get(k) or {}; m["on"], m["putts"], m["steps"] = r.get("on"), r.get("putts"), r.get("steps"); m["s"] = [dict(next((q for q in m["s"] if q["t"] == z["t"]), {"k": "est", "ll": None}), t=z["t"], c=z.get("c"), **({"hz": z["hz"]} if z.get("hz") else {})) for z in r.get("s") or []]
        if screen and await self.pg.locator(".cad-map").count(): await self.screen(why)
    async def screen(self, why):
        s = await self.see(); m = self.M.get(self.key(), {}); n = len(m.get("s", [])); td = (s["td"] or {}).get("s", {}).get(CS, {}) if s["td"] else {}
        want = "✎改成績" if m.get("putts") is not None else f"＋第{n + 1}桿"
        good = not s["home"] and s["mode"] == "上場" and s["course"].startswith(CS) and s["hole"] == str(self.holes[self.n]["h"]) and s["sel"] and s["sel"][1] == self.li and s["add"] == want and str(td.get("h")) == s["hole"] and td.get("li") == self.li
        check(f"{why}：畫面是 {CS} 上場、第 {self.holes[self.n]['h']} 洞、「{want}」", good, {**s, "n": n}, quiet=True)
    # ---- 打一桿、記成績、換洞 ----
    async def settle(self, k=None):   # 等按＋另外要的那一次定位也寫進去
        k = k or self.key()
        for _ in range(12):
            z = await self.pg.evaluate("k=>{const o=JSON.parse(localStorage['mi-caddie-shots']||'{}'),r=(o.holes||{})[k],s=r&&r.s;return s&&s.length?!!s[s.length-1].g:true}", k)
            if z: return
            await self.wait(150)
    async def plus(self, kind="gps", confirm=True, club=None, hz=None, ll_=None, lie=None):
        """按＋（面板開著就先回傳那一桿）；confirm 按確認"""
        k = self.key(); n0 = len(self.M.get(k, {}).get("s", [])); await self.pg.click(".cad-add"); await self.wait(200); self.taps += 1
        r = ((await self.store() or {}).get("holes") or {}).get(k) or {}; s = r.get("s") or []
        if not check(f"按＋：馬上存了第 {n0 + 1} 桿", len(s) == n0 + 1, (len(s), await self.see()), quiet=True): return None
        z = {"t": s[-1]["t"], "c": s[-1]["c"], "k": kind, "ll": ll_ or self.truth}; self.M.setdefault(k, {"s": []})["s"].append(z)
        if confirm:
            if lie: await self.pg.locator(f'.cad-sheet .lies button[data-l="{lie}"]').click()
            if club: await self.pg.locator(f'.cad-sheet .clubs3 button[data-c="{club}"]').click(); z["c"] = await self.pg.evaluate("c=>document.querySelector(`.cad-sheet .clubs3 button[data-c='${c}']`).dataset.k", club)
            if hz: await self.pg.locator(f'.cad-sheet .lies.p2 button[data-l="{hz}"]').click(); z["hz"] = hz
            await self.pg.click(".cad-sheet .finbar .ok"); await self.wait(120)
            if kind == "gps": await self.settle(k)
        return z
    async def pickscore(self, on, putts, steps):
        nb = self.pg.locator(".cad-sheet .nums")
        for i, v in ((0, on), (1, putts), (2, steps)):
            if v is None or (i == 2 and not putts): continue
            b = nb.nth(i).locator(f'button:text-is("{v}")')
            if i == 0 and "on" in (await b.get_attribute("class") or "").split() and (await self.store())["holes"].get(self.key(), {}).get("on") is not None: continue
            await b.click(); await self.wait(60)
    async def score(self, on, putts, steps, est=0, tap=".cad-finb", finish=True):
        k = self.key(); await self.pg.click(tap); await self.wait(300)
        await self.pickscore(on, putts, steps); m = self.M.setdefault(k, {"s": []})
        await self.pg.locator(".cad-sheet .finbar .ok").click(); await self.wait(350); m.update(on=on, putts=putts, steps=steps if putts else None)
        if est:   # 少記的桿：系統補估計的（虛線圈），原本的桿一支都不能動
            s = (await self.store())["holes"][k]["s"]; new = [z for z in s if z["t"] not in [q["t"] for q in m["s"]]]
            check(f"幾 ON 比記的桿多 {est}：補上 {est} 桿估計的", len(new) == est and all(z.get("est") for z in new), new)
            old = {q["t"]: q for q in m["s"]}; m["s"] = [old.get(z["t"]) or {"t": z["t"], "c": z["c"], "k": "est", "ll": None} for z in s]
        if (await self.see())["msg"].startswith("備份今天的紀錄"): self.other["bk"] = self.n; await self.pg.locator(".ask-no").click()
    async def nxt(self, ask=None):
        await self.pg.locator(".cad-nb.nx").first.click(); await self.wait(350); s = await self.see()
        if ask:
            check("沒記成績就按下一洞：先問", "成績還沒記" in s["msg"], s); await self.shot(f"h{self.n + 1}_ask"); await self.pg.locator(".ask-card button", has_text=ask).click(); await self.wait(400)
        else: check("按下一洞：沒有多問", "成績還沒記" not in s["msg"], s, quiet=True)
        self.n += 1; self.li = self.lis[self.n]
    # ---- 離開桿弟再回來 ----
    async def tab(self, href):   # 地圖、相機、回看沒有頁籤（2026-12-26）：先到設定頁再點
        if not await self.pg.locator("#ptabs").is_visible(): await self.pg.goto(BASE + "about.html"); await self.wait(500)
        await self.pg.locator(f'#ptabs a[href^="{href}"]').first.click(); await self.pg.wait_for_url(f"**/{href}*"); await self.wait(700)
    async def back_tab(self): await self.tab("caddie.html"); await self.pg.wait_for_selector(".cad-add"); await self.wait(1300)
    async def swing(self): await self.tab("swing.html"); await self.wait(300); await self.verify("在影片頁", False); await self.back_tab()
    async def about(self): await self.tab("about.html"); await self.verify("在關於頁", False); await self.back_tab()
    async def reload(self): await self.pg.reload(); await self.pg.wait_for_selector(".cad-add"); await self.wait(1300)
    async def kill(self, how="same", away=0):
        """App 被 iPhone 關掉再開（同一個 context 新的一頁、sessionStorage 空的）。how＝same：從起始頁開、程式自己回到上次那一頁；card：從成績頁點今天的卡片"""
        await self.pg.close(run_before_unload=False); await self.newpage()
        if how == "card":
            await self.pg.goto(BASE + "index.html?r=1"); await self.wait(1200 + away); await self.card()
        else:
            await self.pg.goto(BASE + "index.html"); await self.pg.wait_for_url("**/caddie.html"); await self.pg.wait_for_selector(".cad-add"); await self.wait(1300 + away)
    async def card(self):
        t = await self.pg.locator(".td-card").first.inner_text(); nh = len([1 for m in self.M.values() if m.get("putts") is not None or m["s"]])
        check(f"成績頁今天的卡片：進行中、{CS}、記了 {nh} 洞", "進行中" in t and CS in t and (f"記了 {nh} 洞" in t if nh else "還沒記" in t) and f"第 {self.holes[self.n]['h']} 洞" in t and await self.pg.locator(".td-card").count() == 1, t, quiet=True)
        await self.pg.locator(".td-card").first.click(); await self.pg.wait_for_url("**/caddie.html*"); await self.pg.wait_for_selector(".cad-add"); await self.wait(1500)
    async def old_round(self):   # 成績 → 舊的一場 → 桿弟 › → 看一洞 → 返回 → 今天的卡片
        await self.tab("index.html"); await self.pg.locator(".rcard", has_text=self.OLD).first.click(); await self.wait(600); await self.pg.locator(".rcard.on .rgo").first.click(); await self.pg.wait_for_url("**/caddie.html*"); await self.wait(1800); s = await self.see()
        check(f"看之前的 {self.OLD}：過去、只能看", s["mode"] == "過去" and s["course"].startswith(self.OLD) and s["add"].startswith("✎修改"), s); await self.shot("old"); await self.pg.locator(".cad-nb.nx").first.click(); await self.wait(400); await self.verify("看過去的一場", False)
        await self.pg.locator(".bksq").first.click(); await self.pg.wait_for_url("**/index.html*"); await self.wait(1000); await self.card()
    async def other_plan(self):   # 上場中去看別座的規劃、在那裡拖一次落點、按確認，再回上場
        await cadlib.plan(self.pg, self.OLD); await self.wait(500); s = await self.see(); check(f"去看 {self.OLD} 的規劃", s["mode"] == "規劃" and s["course"].startswith(self.OLD), s); check("別座的規劃：沒有「＋」", not await self.pg.locator(".cad-add").is_visible()); q = await self.pg.evaluate("()=>{const r=document.querySelector('.cad-hd').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}"); await self.pg.mouse.move(*q); await self.pg.mouse.down(); await self.wait(450); await self.pg.mouse.move(q[0] + 4, q[1] + 20, steps=4); await self.pg.mouse.move(q[0] + 6, q[1] + 46, steps=6); await self.wait(150); await self.pg.mouse.up(); await self.wait(400); await self.pg.click(".cad-msg .cad-planq"); await self.wait(400); await self.shot("plan")
        v = [k for k in await self.pg.evaluate("()=>Object.keys((JSON.parse(localStorage['mi-caddie-view']||'{}').holes)||{})") if k not in self.plan0]; check("拖的那一洞在規劃裡，不在今天的紀錄", len(v) == 1 and v[0].startswith(self.OLD), v); await self.verify("在別座的規劃拖落點", False)
        await self.swing2(); s = await self.see(); check("規劃中去影片再回來：停在規劃", s["mode"] == "規劃" and s["course"].startswith(self.OLD), s)
        await self.pg.click("body>.bksq"); await self.wait(350); await self.shot("menu"); t = await self.pg.locator(".cad-home .ch-live").inner_text(); check("第一張圖卡寫回球場、哪一座、這一洞", "回球場" in t and CS in t and f"第 {self.holes[self.n]['h']} 洞" in t, t); await self.pg.click(".cad-home .ch-live"); await self.wait(1500)
    async def swing2(self): await self.tab("swing.html"); await self.tab("caddie.html"); await self.wait(1200)
    async def record(self, secs=4):   # 真的開相機錄一段（假的鏡頭）
        await self.tab("swing.html"); await self.pg.locator(".sw-pcam").click(); await self.pg.locator(".sw-rec:not([disabled])").wait_for(timeout=20000); await self.wait(500); await self.pg.locator(".sw-rec").click(); await self.wait(secs * 1000); await self.shot("cam"); await self.pg.locator(".sw-rec").click(); await self.pg.locator(".sw-rec:not(.on):not([disabled])").wait_for(timeout=15000); await self.wait(1500)
        await self.pg.locator(".sw-camov .sw-cxl").click(); await self.wait(600); await self.verify("錄了一段影片", False); await self.back_tab()
    # ---- 一場 ----
    def fr(self, H): return {3: [0, .9], 4: [0, .55, .93], 5: [0, .42, .74, .95]}.get(H["par"], [0, .5, .93])
    async def play(self):
        global WHERE
        C = crs(CS); L = C["layouts"]
        # 哪兩區：18 洞的 1–18 一路走（2026-12-27 起沒有 OUT／IN 的鍵）；三個九洞的前九站在第一區的發球台、後九自己點「選一區」
        if CS == "第一": j = next(i for i, x in enumerate(L) if x["label"] == "Palmer"); parts = [(j, 0), (j, 9)]
        elif len(L[0]["holes"]) == 18: parts = [(0, 0), (0, 9)]
        elif CS == "南寶": q = {x["label"]: i for i, x in enumerate(L)}; parts = [(q["C"], 0), (q["B"], 0)]   # 前九 C、後九 B；停車場按上場時預設第一區 A
        else: parts = [(1, 0), (2, 0)]
        self.holes = []; self.lis = []
        for jj, a in parts: self.holes += L[jj]["holes"][a:a + 9]; self.lis += [jj] * 9
        self.n = 0; self.li = self.lis[0]; self.OLD = "揚昇" if CS != "揚昇" else "礁溪"; nine = len(L) > 1 and len(L[0]["holes"]) == 9
        await self.start(); pg = self.pg; await pg.goto(BASE + "about.html")
        self.sched = CS == "南寶"   # 行事曆排了今天、規劃過幾洞、從成績頁「今天 上場 ›」進來，在停車場
        H0 = self.holes[0]; P0 = ll(H0, H0["tee"]); self.at = off_m(P0, -8, 5)
        if self.sched:   # 停車場：球場裡離每一區第一洞的發球台最遠的球道中間
            st = [ll(x["holes"][0], x["holes"][0]["tee"]) for x in L]; self.at = max((ll(h, along(h, .5)) for x in L for h in x["holes"] if h.get("ll") and not h.get("nopos")), key=lambda z: min(m_(z, t) for t in st))
        # 07:30 開打；五天前有一場（編出來的）；加到主畫面的 App
        await pg.evaluate("""([g,dk])=>{localStorage.clear();const R=window.__RealDate,d=new R(),s=new R(d.getFullYear(),d.getMonth(),d.getDate(),7,30).getTime();localStorage.__toff=JSON.stringify({b:s-R.now(),x:0,t0:0,d:0});localStorage.__geo=JSON.stringify({a:g,b:g,t0:0,d:0,mode:'ok',acc:6});localStorage.__mi_sa='1';localStorage.__swing_delegate='CPU';if(dk)localStorage['mi-theme-cad']='dark'}""", [list(self.at), TH == "dark"])
        self.D0 = await pg.evaluate("()=>new Date().toLocaleDateString('sv')"); Co = crs(self.OLD); holes = {}; day5 = await pg.evaluate("()=>{const d=new Date();d.setDate(d.getDate()-5);return d.toLocaleDateString('sv')}"); T5 = await pg.evaluate("()=>Date.now()-5*86400000")
        for i, H in enumerate(Co["layouts"][0]["holes"]):
            s = []
            for q, f in enumerate(self.fr(H)): p = along(H, f); g = ll(H, p); s.append({"p": [round(p[0]), round(p[1])], "c": ["一號木桿", "7鐵", "P杆", "A杆"][q], "t": round(T5 + i * 840000 + q * 150000), "f": [round(g[0], 6), round(g[1], 6), 5, 1], "fr": ":".join(str(math.floor(v + .5)) for v in H["ll"][2:]), **({"l": "T"} if not q else {})})
            holes[f"{self.OLD}|0|{H['h']}"] = {"s": s, "pen": 0, "on": len(s), "putts": 2, "steps": 5, "st": round(T5 + i * 840000 + 600000)}
        await pg.evaluate("([d,h])=>localStorage.setItem('mi-caddie-days',JSON.stringify({[d]:{day:d,holes:h}}))", [day5, holes]); self.day5 = day5; self.plan0 = {}
        if self.sched:
            for x in (0, 1, 2):
                for H in L[x]["holes"][:4]: self.plan0[f"{CS}|{x}|{H['h']}"] = {"s": [{"p": [round(v) for v in along(H, f)], "c": c, "t": round(T5) + H["h"] * 10 + q} for q, (f, c) in enumerate(((0, "一號木桿"), (.6, "7鐵")))], "pen": 0, "putts": None, "on": None, "steps": None}
            await pg.evaluate("([d,c,h])=>{localStorage.setItem('mi-caddie-sched',JSON.stringify([{c,d,t:Date.now()-864e5}]));localStorage.setItem('mi-caddie-view',JSON.stringify({day:d,holes:h}))}", [self.D0, CS, self.plan0])
        WHERE = "到球場"; await pg.goto(BASE + "caddie.html"); await pg.wait_for_selector(".cad-home"); await self.wait(1500); await self.shot("start"); self.size.append(await self.ls())
        
        if self.sched:
            self.li = next(i for i, x in enumerate(L) if x["label"] == "A"); self.lis[0] = self.li; self.real0 = parts[0][0]; await self.tab("index.html"); t = await pg.locator(".rs-card").first.inner_text(); check("成績頁最上面：今天排的南寶、「上場」", "今天" in t and CS in t and "上場" in t, t); await self.shot("sched"); await pg.locator(".rs-card").first.click(); await pg.wait_for_url("**/caddie.html*"); await self.wait(2500)
        else: await pg.click(".cad-home .ch-live"); await self.wait(2500)
        if await pg.locator(".cad-sheet .lv-ls").count(): check("在球場按上場記錄：直接進地圖", False, await pg.locator(".cad-sheet .lv-ls").inner_text()); await pg.locator(".cad-sheet .lv-ls .md-crow").first.click(); await self.wait(1500)
        await self.verify("上場記錄"); await self.shot("live"); s = await self.see(); check("第一列的前九後九", (s["seg"] == []) if CS == "第一" or not nine else (s["seg"][0].startswith("*") and s["seg"][1] == "？▾"), s["seg"]); self.segf = s["seg"]
        for n in range(ONLY):
            H = self.holes[n]; WHERE = f"第 {n + 1} 個洞（{H['h']}）"; P = [ll(H, along(H, f)) for f in self.fr(H)]; pin = ll(H, H["pin"]); fn = getattr(self, f"h{n + 1}", None) if n or not self.sched else self.h1wrong; t0 = time.time()
            await self.walk(ll(H, H["tee"]), 4 if n else 1)
            await (fn(H, P, pin) if fn else self.std(H, P, pin)); self.size.append(await self.ls()); print(f"    第 {n + 1} 個洞 {time.time() - t0:.0f} 秒，localStorage {self.size[-1][0] / 1024:.0f} KB", flush=True)
        if ONLY >= 18: await self.finish()
        check("沒有程式錯誤", not self.er, self.er[:5]); self.report()
    async def ls(self): return await self.pg.evaluate("()=>{const o={};let n=0;for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(!k.startsWith('mi-'))continue;const z=(k.length+localStorage[k].length)*2;o[k]=z;n+=z}return [n,o]}")
    async def std(self, H, P, pin, mid=None, putts=2, steps=4, nxt=True, first=None):
        """平常的一洞：每一桿走過去、按＋、確認；mid(i) 第 i 桿之後做什麼（切去別的頁面）"""
        for i, q in enumerate(P):
            if i: await self.walk(q, 2.5)
            await self.plus(); await self.verify(f"第 {i + 1} 桿")
            if mid: await mid(i); await self.verify(f"第 {i + 1} 桿之後切走再回來")
        await self.walk(pin, 2); await self.green(); await self.score(self.on(), putts, steps); await self.verify("記成績"); await self.shot(f"h{self.n + 1}")
        if nxt and self.n < 17: await self.go_next()
    async def green(self):
        """走到果嶺上：按＋ → 果嶺（球桿自動選推桿）→ 確認：不算一桿，記下位置，切上來那一桿有真的距離（2026-12-24）"""
        k = self.key(); n0 = len((await self.store())["holes"][k]["s"]); await self.pg.locator(".cad-add").click(); await self.wait(350); await self.pg.locator(".cad-sheet .lies button[data-l=G]").click(); await self.wait(150)
        c = await self.pg.locator(".cad-sheet .clubs3 button.on").all_inner_texts(); await self.pg.locator(".cad-sheet .finbar .ok").click(); await self.wait(500); r = (await self.store())["holes"][k]; pp = r.get("pp") or {}
        check("果嶺：球桿自動選推桿、不算一桿、記下位置（GPS）", c == ["推桿"] and len(r["s"]) == n0 and bool(pp.get("p")) and bool(pp.get("f") or pp.get("g") or pp.get("gfb")), (c, n0, len(r["s"]), pp)); await self.verify("果嶺之後")
    def on(self): return len(self.M[self.key()]["s"]) + sum({"W": 1, "O1": 1, "O2": 2}[z["hz"]] for z in self.M[self.key()]["s"] if z.get("hz"))
    async def go_next(self): await self.nxt(); await self.verify("下一洞")
    # 1：第一桿之後開相機錄一段；第二桿之後重新整理
    async def h1(self, H, P, pin):
        async def mid(i):
            if i == 0: await self.record()
            elif i == 1: await self.reload()
        await self.std(H, P, pin, mid)
    # 1（南寶）：從行事曆進來、停車場預設 A，實際打 C：記了兩桿才發現、點 A▾ 改 C、搬過去
    async def h1wrong(self, H, P, pin):
        await self.verify("走到 C 的發球台、畫面還是 A"); await self.plus(); await self.verify("第 1 桿"); await self.record(); await self.verify("錄一段影片再回來"); await self.walk(P[1], 2.5); await self.plus(); await self.verify("第 2 桿"); await self.reload(); await self.verify("重新整理")
        k0 = self.key(); r0 = (await self.store())["holes"][k0]; await self.pg.locator(".cad-seg button").first.click(); await self.wait(400); t = await self.pg.inner_text(".cad-sheet:not([hidden]) .hd b"); await self.pg.locator(".cad-sheet .nine-g button", has_text="C").click(); await self.pg.click(".cad-sheet .finbar .ok"); await self.wait(500); q = (await self.pg.inner_text(".ask-card b")).replace("\u200b", "").replace("\n", ""); check("A▾ → C：問要不要搬", t == "前九打哪一區？" and q == "記過的 1 洞搬到 C？", (t, q)); await self.shot("move"); await self.pg.click(".ask-ok"); await self.wait(900)
        self.li = self.lis[0] = self.real0; m = self.M.pop(k0); self.M[self.key()] = m; r1 = (await self.store())["holes"].get(self.key()) or {"s": []}; f = lambda r: [[z.get(x) for x in ("t", "c", "f", "g", "l")] for z in r["s"]]; check("搬過去：時間、球桿、GPS 原值一個都沒變", f(r0) == f(r1), (f(r0), f(r1)))
        for z in m["s"]: z["snap"] = None
        await self.verify("搬到 C 第 1 洞"); await self.shot("moved"); await self.swing(); await self.verify("搬完切走再回來")
        for i, q in enumerate(P[2:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 3} 桿")
        await self.walk(pin, 2); await self.score(self.on(), 2, 4); await self.verify("記成績"); await self.shot("h1"); await self.go_next()
    # 2：每一桿之後都去影片再回來
    async def h2(self, H, P, pin): await self.std(H, P, pin, lambda i: self.swing(), putts=1, steps=2)
    # 3：第一桿之後 App 被關掉再開；忘了記成績就按下一洞 → 先跳過 → 回上一洞補
    async def h3(self, H, P, pin):
        for i, q in enumerate(P):
            if i: await self.walk(q, 2.5)
            await self.plus(); await self.verify(f"第 {i + 1} 桿")
            if i == 0: await self.kill(); await self.verify("App 被關掉再開")
        await self.nxt("先跳過"); await self.verify("先跳過、到下一洞"); s = await self.see(); check("上一洞沒記：這一洞的鍵還是「記錄成績」，不變成補記上一洞（2026-12-27）", "記錄成績" in s["fin"] and "補記" not in s["fin"], s)
        await self.pg.locator(".cad-nb:not(.nx)").first.click(); await self.wait(400); self.n -= 1; self.li = self.lis[self.n]; await self.verify("回上一洞"); await self.score(self.on(), 3, 8); await self.verify("補記成績"); await self.go_next()
    # 4：打到一半從成績看之前的一場，再從今天的卡片回來
    async def h4(self, H, P, pin):
        async def mid(i):
            if i == 0: await self.old_round()
            elif i == 1: await self.swing()
        await self.std(H, P, pin, mid)
    # 5：整洞跳過（前九少一洞：隔天的計分卡前九、後九要分對）
    async def h5(self, H, P, pin): await self.walk(pin, 8); await self.go_next()
    # 6：＋之後取消；自己選球桿；之後再改球桿
    async def h6(self, H, P, pin):
        await self.plus(club="H"); await self.verify("第 1 桿自己選球桿"); await self.walk(P[1], 2.5); await self.plus(confirm=False); await self.pg.click(".cad-sheet .finbar .cxl"); await self.wait(400); self.M[self.key()]["s"].pop(); await self.verify("按＋又取消"); await self.reload(); await self.verify("取消之後重新整理")
        for i, q in enumerate(P[1:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 2} 桿")
        await self.pg.locator(".hud.br .r.done[data-n='1']").click(); await self.wait(300); self.M[self.key()]["s"][0]["c"] = await self.pg.evaluate("()=>document.querySelector('.cad-sheet .clubs3 button[data-c=\"1W\"]').dataset.k"); await self.pg.locator('.cad-sheet .clubs3 button[data-c="1W"]').click(); await self.wait(150); await self.pg.click(".cad-sheet .finbar .ok"); await self.wait(300); await self.verify("改第 1 桿的球桿")
        await self.walk(pin, 2); await self.score(self.on(), 2, 3); await self.verify("記成績"); await self.go_next()
    # 7：打到一半去看別座的規劃
    async def h7(self, H, P, pin):
        async def mid(i):
            if i == 0: await self.other_plan()
        await self.std(H, P, pin, mid)
    # 8：一分鐘沒有定位（走到第 2 桿的路上斷的）：照記；定位回來之後位置不能把別的桿帶走
    async def h8(self, H, P, pin):
        await self.plus(); await self.verify("第 1 桿"); old = self.truth; await self.geo(mode="none"); await self.walk(P[1], 2.5, settle=9000); z = await self.plus("nofix"); await self.shot("nofix"); await self.verify("沒有定位照記")
        await self.wait(50000); await self.verify("一分鐘沒有定位"); r = (await self.store())["holes"][self.key()]["s"][1]; print("    沒有定位記的那一桿：", {k: r.get(k) for k in ("p", "f", "g", "wf", "gfb")}); check("沒有定位的那一桿：20 秒後標成用舊的位置（gfb），不留在「定位中」", r.get("gfb") and not r.get("wf"), r); z["snap"] = None
        await self.geo(mode="ok"); await self.wait(3000); await self.verify("定位回來")
        for i, q in enumerate(P[2:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 3} 桿")
        await self.walk(pin, 2); await self.score(self.on(), 2, 3); await self.verify("記成績"); await self.go_next()
    # 9：去關於再回來；前九打完，後九還沒選就自己選
    async def h9(self, H, P, pin):
        async def mid(i):
            if i == 0: await self.about()
            elif i == 1: await self.swing()
        await self.std(H, P, pin, mid, nxt=False)
        s = await self.see()
        if "？▾" in s["seg"]:
            await self.pg.locator(".cad-nb.nx").first.click(); await self.wait(400); await self.verify("後九還沒選按下一洞：留在原地"); H2 = self.holes[9]; await self.walk(ll(H2, H2["tee"]), 6); await self.verify("走到後九的發球台"); await self.pg.locator(".cad-seg button.q").click(); await self.wait(400); t = await self.pg.inner_text(".cad-sheet:not([hidden]) .hd b"); on = await self.pg.locator(".cad-sheet .nine-g button.on").all_inner_texts(); want = crs(CS)["layouts"][self.lis[9]]["label"]
            check("後九打哪一區？預選人站的那一區", t == "後九打哪一區？" and on == [want], (t, on, want)); await self.shot("back9"); await self.pg.locator(".cad-sheet .nine-g button", has_text=want).click(); await self.pg.locator(".cad-sheet .finbar .ok").click(); await self.wait(600); await self.verify("選好後九（還沒換洞或已經到後九第一洞）", False); s = await self.see()
            if s["hole"] == str(H["h"]) and s["sel"][1] == self.lis[8]: await self.nxt()
            else: self.n += 1; self.li = self.lis[self.n]
            await self.verify("到後九第 1 洞")
        else: await self.go_next()
    # 10：App 重開、定位慢（4 秒才第一筆），還沒定位就按＋
    async def h10(self, H, P, pin):
        await self.pg.evaluate("()=>localStorage.removeItem('mi-gps-last')"); await self.geo(delay=5500); await self.pg.close(); await self.newpage(); await self.pg.goto(BASE + "index.html?r=2"); await self.pg.evaluate("()=>localStorage.setItem('mi-last-page',JSON.stringify({p:'caddie.html',t:Date.now()}))"); await self.pg.close(); await self.newpage(); await self.pg.goto(BASE + "index.html"); await self.pg.wait_for_url("**/caddie.html"); await self.pg.wait_for_selector(".cad-add"); await self.wait(300)
        await self.plus(); r = (await self.store())["holes"][self.key()]["s"][0]; print("    還沒定位就按＋：", {k: r.get(k) for k in ("p", "f", "g", "wf", "gfb")}); await self.wait(6000); await self.settle(); await self.verify("第一筆定位進來：位置補上"); r = (await self.store())["holes"][self.key()]["s"][0]; check("不留在「定位中」", not r.get("wf") and not r.get("gfb") and r.get("g"), r)
        for i, q in enumerate(P[1:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 2} 桿"); await self.kill("card") if i == 0 else None; await self.verify("App 重開、從成績的卡片回來")
        await self.walk(pin, 2); await self.score(self.on(), 1, 2); await self.verify("記成績"); await self.go_next()
    # 11：多按一次＋記到、刪掉（先問）
    async def h11(self, H, P, pin):
        await self.plus(); await self.walk(P[1], 2.5); await self.plus(); await self.verify("第 2 桿"); await self.walk(off_m(P[1], 14, 10), .5); await self.plus(); await self.verify("多按的第 3 桿")
        await self.pg.locator(".hud.br .r.done[data-n='3']").click(); await self.wait(300); await self.pg.locator(".hd .dl").click(); await self.wait(200); t = await self.pg.locator(".ask-card").inner_text(); check("刪一桿先問", "刪除第 3 桿？" in t.replace("\n", ""), t); await self.verify("還沒確認刪", False); await self.shot("del")
        await self.pg.locator(".ask-ok.del").click(); await self.wait(400); self.M[self.key()]["s"].pop(2); await self.verify("刪掉第 3 桿"); await self.swing(); await self.verify("刪掉之後切走再回來")
        for i, q in enumerate(P[2:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 3} 桿")
        await self.walk(pin, 2); await self.score(self.on(), 2, 6); await self.verify("記成績"); await self.go_next()
    # 12：第 2 桿定位偏了 80 公尺（照手機給的記，別的桿不能動）
    async def h12(self, H, P, pin):
        await self.plus(); await self.verify("第 1 桿")
        if len(P) > 2: q = off_m(P[1], 55, 58); await self.walk(q, 2.5, acc=28); await self.plus(ll_=q); await self.verify("偏 80 公尺照記"); await self.shot("off80"); await self.walk(P[1], .3); await self.verify("定位跳回來"); P = P[:1] + P[2:]
        for i, q in enumerate(P[1:]): await self.walk(q, 2.5); await self.plus(); await self.verify("下一桿")
        await self.walk(pin, 2); await self.score(self.on(), 2, 3); await self.verify("記成績"); await self.go_next()
    # 13：＋的面板開著、記成績記到一半，App 被關掉
    async def h13(self, H, P, pin):
        await self.plus(confirm=False); await self.settle(); await self.kill(); await self.verify("＋的面板開著時 App 被關掉：那一桿還在")
        for i, q in enumerate(P[1:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 2} 桿")
        await self.walk(pin, 2); await self.pg.click(".cad-finb"); await self.wait(300); on = self.on(); await self.pg.locator(".cad-sheet .nums").nth(0).locator(f'button:text-is("{on}")').click(); await self.wait(100); r = (await self.store())["holes"][self.key()]; self.M[self.key()]["on"] = r.get("on"); await self.kill(); await self.verify("記成績記到一半 App 被關掉"); await self.shot("halfscore")
        await self.score(on, 2, 4); await self.verify("接著記完成績"); await self.go_next()
    # 14：還沒定位就按＋、馬上切去影片（那一頁才有定位），30 秒後回來
    async def h14(self, H, P, pin):
        await self.plus(); await self.verify("第 1 桿"); await self.geo(mode="none"); await self.walk(P[1], 2.5, settle=7000); z = await self.plus(); await self.tab("swing.html"); await self.geo(mode="ok"); await self.wait(30000); await self.back_tab(); await self.wait(2500)
        r = (await self.store())["holes"][self.key()]["s"][1]; g = r.get("g") or r.get("f"); d = m_(g, z["ll"]) if g else None; print("    還沒定位就切去影片的那一桿：", {k: r.get(k) for k in ("p", "f", "g", "wf", "gfb")}, "離站的地方", d and round(d), "公尺"); check("還沒定位就按＋、馬上切去影片錄 30 秒：回來那一桿的位置是站的地方", d is not None and d < 20, (d and round(d), r)); z["k"] = "nofix"; z["snap"] = None; await self.verify("還沒定位就切去影片再回來"); await self.shot("wfswing")
        for i, q in enumerate(P[2:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 3} 桿")
        await self.walk(pin, 2); await self.score(self.on(), 2, 3); await self.verify("記成績"); await self.go_next()
    # 15：少按一次＋，記成績照實際的幾 ON：補一桿估計的
    async def h15(self, H, P, pin):
        await self.plus(); await self.verify("第 1 桿"); await self.walk(P[-1], 5); await self.plus(); await self.verify("最後一桿"); await self.walk(pin, 2); await self.score(3, 2, 5, est=1); await self.verify("少按一桿、幾 ON 照實際的"); await self.shot("est"); await self.go_next()
    # 16：用「上一頁」手勢回到桿弟（瀏覽器把舊的那一頁凍起來再拿出來）
    async def h16(self, H, P, pin): await self.std(H, P, pin, self.bf)
    async def bf(self, i):
        if i: return
        await self.pg.goto(BASE + "swing.html"); await self.wait(800); await self.pg.go_back(); await self.pg.wait_for_selector(".cad-add"); await self.wait(1500); self.other["bf"] = await self.pg.evaluate("()=>(performance.getEntriesByType('navigation')[0]||{}).type")
    # 17：手機鎖螢幕五分鐘再打開（切到背景、定位停掉）
    async def h17(self, H, P, pin):
        async def mid(i):
            if i: return
            V = "v=>{Object.defineProperty(document,'visibilityState',{value:v,configurable:true});Object.defineProperty(document,'hidden',{value:v==='hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"
            await self.pg.evaluate(V, "hidden"); await self.wait(300); await self.skip(5); await self.pg.evaluate(V, "visible"); await self.wait(1500)
        await self.std(H, P, pin, mid)
    # 18：第一桿 OB；最後一洞記完
    async def h18(self, H, P, pin):
        await self.plus(hz="O1"); await self.verify("第 1 桿 OB"); await self.walk(off_m(P[0], 8, 6), .5); await self.plus(); await self.verify("重打"); await self.swing(); await self.verify("OB 之後切走再回來")
        for i, q in enumerate(P[1:]): await self.walk(q, 2.5); await self.plus(); await self.verify(f"第 {i + 3} 桿")
        await self.walk(pin, 2); await self.score(self.on(), 2, 6); await self.verify("記成績"); await self.wait(2800); s = await self.see(); full = len([1 for m in self.M.values() if m.get("putts") is not None]) == 18; check(f"最後一洞記完：{'18 洞都記了，跳「打完了」' if full else '中間跳過一洞，不跳「打完了」'}，不問備份（2026-12-25）", ("打完了" in s["msg"]) == full and "備份" not in s["msg"], s); await self.shot("last")
        if await self.pg.locator(".ask-no").count(): await self.pg.locator(".ask-no").click()
        await self.verify("整場打完")
    async def finish(self):
        global WHERE
        pg = self.pg; WHERE = "打完"; done = {k: m for k, m in self.M.items() if m.get("putts") is not None}; par = {f"{CS}|{self.lis[i]}|{H['h']}": H["par"] for i, H in enumerate(self.holes)}
        tot = sum(m["on"] + m["putts"] for m in done.values()); pt = sum(m["putts"] for m in done.values()); ov = tot - sum(par[k] for k in done); ns = sum(len(m["s"]) for m in done.values())
        await self.tab("index.html"); await self.wait(1200); t = await pg.locator(".td-card").inner_text(); check(f"今天的卡片：記了 {len(done)} 洞、+{ov}", f"記了 {len(done)} 洞" in t and f"+{ov}" in t, t); await self.shot("card"); check("今天只有一張卡片（即將上場的不重複）", await pg.locator(".td-card").count() == 1 and not await pg.locator(".rz-up, .rs-sec:not(.td-sec)").filter(has_text=CS).count())
        await self.verify("成績頁", False); snap = await self.store(); self.size.append(await self.ls()); self.other["log"] = await pg.evaluate("()=>{const a=JSON.parse(localStorage['mi-caddie-log']||'[]'),o={};a.forEach(e=>{const z=o[e.ev]=o[e.ev]||[0,0];z[0]++;z[1]+=JSON.stringify(e).length});return a.length+' 筆，平均 '+Math.round(localStorage['mi-caddie-log'].length/a.length)+' 字；最多的：'+Object.entries(o).sort((x,y)=>y[1][1]-x[1][1]).slice(0,6).map(([k,v])=>k+' '+v[0]+' 筆×'+Math.round(v[1]/v[0])).join('、')}")
        WHERE = "隔天"; await self.skip(24 * 60); await pg.close(); await self.newpage(); pg = self.pg; await pg.goto(BASE + "index.html?r=3"); await self.wait(2500); cs = await pg.locator(".rcard", has_text=CS).all_inner_texts()
        check("隔天：沒有今天的卡片、打過的有一張這一場、沒有留在即將上場", await pg.locator(".td-card").count() == 0 and await pg.locator(".rs-card").count() == 0 and len(cs) == 1, cs); await self.shot("nextday"); await self.tab("caddie.html"); s = await self.see(); check("隔天點桿弟：四顆大鍵", s["home"], s); await self.shot("nextday_cad"); await self.tab("index.html")
        o = await pg.evaluate("([d,s])=>{MYR.sync();const D=JSON.parse(localStorage['mi-caddie-days']||'{}')[d]||null,A=JSON.parse(localStorage['mi-caddie-rounds']||'{}'),R=A[d+'|'+s],x=R&&MYR.rowsOf(REPORT.cc,R);return {D,keys:Object.keys(A),sh:JSON.parse(localStorage['mi-caddie-shots']||'null'),R,row:x&&x.r,h:x&&x.h,s:x&&x.s}}", [self.D0, CS])
        check("隔天：每一洞、每一桿原封不動收進那一天", o["D"] and o["D"]["holes"] == snap["holes"], (o["D"] and len(o["D"]["holes"]), len(snap["holes"]))); check("隔天：今天的紀錄是空的", o["sh"] and not o["sh"]["holes"], o["sh"] and list(o["sh"]["holes"])[:3]); check("場次只有兩場（這一場、五天前那一場）", sorted(o["keys"]) == sorted([f"{self.D0}|{CS}", f"{self.day5}|{self.OLD}"]), o["keys"])
        r = o["row"] or []; check(f"成績頁的總桿 {tot}、{len(done)} 洞、+{ov}", len(r) > 8 and r[5] == len(done) and r[6] == tot and r[8] == ov, r[:16]); hr = o["h"] or []
        check(f"推桿 {pt}、記的桿數 {ns}", sum(x[6] or 0 for x in hr) == pt and len([x for x in o["s"] or [] if x[3] != "PUTT"]) == ns, (sum(x[6] or 0 for x in hr), len([x for x in o["s"] or [] if x[3] != "PUTT"])))
        nine = [sum(m["on"] + m["putts"] for i in range(q, q + 9) for m in [done.get(f"{CS}|{self.lis[i]}|{self.holes[i]['h']}")] if m) for q in (0, 9)]; await pg.locator(".rcard", has_text=CS).first.click(); await self.wait(500); await pg.locator(".rseg button:has-text('明細')").click(); await self.wait(300); tt = await pg.evaluate("()=>[...document.querySelectorAll('.rinl .rt tr.nine')].map(r=>[...r.cells].map(c=>c.textContent.trim()).filter(Boolean).pop())"); check(f"明細的前九 {nine[0]}、後九 {nine[1]}（中間跳過一洞也要分對）", tt == [str(x) for x in nine], tt)
        check("計分卡上有總桿", cs and str(tot) in cs[0], (tot, cs)); await self.wait(300); await self.shot("nextday_open")
        await pg.goto(BASE + "about.html#backup"); await self.wait(600)
        async with pg.expect_download(timeout=9000) as dl: await pg.locator("button", has_text="匯出備份").first.click()
        B = json.load(open(await (await dl.value).path(), encoding="utf-8")); K = B.get("keys", {}); Dy = json.loads(K.get("mi-caddie-days") or "{}").get(self.D0) or {}; Rd = json.loads(K.get("mi-caddie-rounds") or "{}")
        check("備份檔裡有這一場（每一洞、每一桿一樣）", Dy.get("holes") == snap["holes"] and f"{self.D0}|{CS}" in Rd and len(Rd[f"{self.D0}|{CS}"]["holes"]) == len(snap["holes"]), (list(K), len(Dy.get("holes") or {}))); it = await pg.evaluate("t=>{const r=MIBK.check?MIBK.check(t):null;return r&&(r.err||r.items)}", json.dumps(B)); print("    備份檔的內容：", it, f"{len(json.dumps(B)) / 1024:.0f} KB")
    def report(self):
        a, b = self.size[0], self.size[-1]; L = self.other.get("log"); print("測試紀錄：", L); print(f"localStorage（mi-*，UTF-16）：開打 {a[0] / 1024:.0f} KB → 打完 {b[0] / 1024:.0f} KB；最大的幾個：", {k: f"{v / 1024:.0f} KB" for k, v in sorted(b[1].items(), key=lambda z: -z[1])[:7]})
async def main():
    async with async_playwright() as p:
        args = ["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
        b = await p.chromium.launch(args=args, ignore_default_args=["--disable-back-forward-cache"]); r = Round(b); t0 = time.time()
        try: await r.play()
        except Exception as e:
            check("測試走到這裡斷了", False, str(e)[:900])
            try: await r.shot("crash"); print("    畫面：", await r.see())
            except Exception: pass
            print("    程式錯誤：", r.er[:5])
        await b.close(); print(f"{TH} {W} {CS}：{len(ok)} 項，過 {sum(ok)}、沒過 {len(ok) - sum(ok)}，{time.time() - t0:.0f} 秒")
if __name__ == "__main__":
    asyncio.run(main()); print("全部通過" if all(ok) else "沒過的：\n  " + "\n  ".join(bad)); sys.exit(0 if all(ok) else 1)
