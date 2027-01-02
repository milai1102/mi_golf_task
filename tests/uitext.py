"""訊息、對話框的斷行（使用者 2026-12-22：「它會斷在很奇怪的地方，斷行要合理，不然就不要寫」）。
    [UI_BASE=http://127.0.0.1:埠/reports/] python3 tests/uitext.py [dark|light] [寬度] [--shots]     # 先在專案根目錄開 python3 -m http.server；約 1 分鐘，截圖在 /tmp/golf_tests/uitext_*
① 掃過 src/web 裡每一個中文字串（除錯紀錄、圖例、說明長文除外），逐一放進每一種訊息容器（暫存區小字條、對話框標題和小字、主畫面訊息、影片上的字、桿弟訊息框、問句、小提示、更新面板、備份訊息…）量每一行。
② 實際打開對話框、面板、訊息，量畫面上每一段超過一行的字。
③ 不准：一行只剩一個字（不算標點）、一行用「，。）」這類開頭、一行用「（「」結尾、數字和單位分開、短的（ ）「 」中間斷開。
WebKit（iPhone 的引擎）：python3 tests/uitext_wk.py（用系統的 WebKitGTK 跑同一份 ①，沒有就跳過）。"""
import asyncio, json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.join(HERE, "..", "src", "web")
A = [a for a in sys.argv[1:] if not a.startswith("--")]; TH = A[0] if A else "light"; W = int(A[1]) if len(A) > 1 else 360
BASE = os.environ.get("UI_BASE", "http://localhost:8765/reports/"); OUT = os.environ.get("UI_OUT", "/tmp/golf_tests/") ; bad = []

def literals(s):
    """JS 原始碼裡的字串（略過註解和正規式）：[(位置, 內容)]"""
    out = []; i = 0; prev = ""; n = len(s)
    while i < n:
        c = s[i]
        if s[i:i + 2] == "/*": i = s.find("*/", i + 2) + 2; continue
        if s[i:i + 2] == "//" and prev != ":":
            j = s.find("\n", i); i = n if j < 0 else j; continue
        if c in "\"'`":
            j = i + 1
            while j < n and s[j] != c: j += 2 if s[j] == "\\" else 1
            out.append((i, s[i + 1:j])); i = j + 1; prev = c; continue
        if c == "/" and (prev == "" or prev in "(,=:[!&|?{};+"):
            j = i + 1; cl = False
            while j < n and s[j] != "\n":
                if s[j] == "\\": j += 2; continue
                if s[j] == "[": cl = True
                elif s[j] == "]": cl = False
                elif s[j] == "/" and not cl: break
                j += 1
            i = j + 1; prev = "/"; continue
        if not c.isspace(): prev = c
        i += 1
    return out

SKIP = {"local.js", "plan.js", "charts.js", "boxh.js", "core.js", "howto/howto.js", "swing/core.js", "swing/hitchk.js", "swing/traj_wasm.js", "swing/ball.js", "swing/ball_late.js", "swing/ball_near.js"}   # 統計的說明長文、圖例、純計算（除錯紀錄用的字）
def strings():
    S = {}
    for f in open(os.path.join(WEB, "ORDER"), encoding="utf-8").read().split():
        if not f.endswith(".js") or f in SKIP: continue
        src = open(os.path.join(WEB, f), encoding="utf-8").read()
        for p, t in literals(src):
            if not re.search(r"[一-鿿]", t) or "<" in t: continue
            if re.search(r"(dlog|clog|crumb|MILOG\.\w+|M\.add)\([^;]{0,60}$", src[max(0, p - 70):p]): continue
            t = re.sub(r"\$\{[^{}]*(\{[^{}]*\}[^{}]*)*\}", "12", t).replace("\\n", "\n").replace('\\"', '"')
            if t[0] in "，。；：？！、）」": continue   # 接在別的字後面的半句
            if 6 <= len(re.sub(r"\s", "", t)) <= 45: S.setdefault(t, f)
    return S

CHECK = r"""
(() => { if (window.UIT) return;
  const CLOSE = "，。；：？！、・…）」』》％%→", OPEN = "（「『", han = c => /[㐀-鿿]/.test(c), UNIT = "桿段洞碼場座球秒分天公行個月日推步格項次";
  /* 每一行看得見的字：逐字用 Range 的框，照上下位置分行 */
  const lines = el => { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), L = []; let n, prev = null; const r = document.createRange();
    while ((n = w.nextNode())) { const s = n.data; for (let i = 0; i < s.length; i++) { const c = s[i]; if (c === "\n") { prev = null; if (L.length) L[L.length - 1].nl = 1; continue; } if (/\s/.test(c)) { if (L.length) L[L.length - 1].t += " "; continue; } r.setStart(n, i); r.setEnd(n, i + 1); const b = r.getClientRects()[0]; if (!b || !b.width) continue;
      if (prev && Math.abs((b.top + b.bottom) / 2 - prev.y) < prev.h * 0.6) { L[L.length - 1].t += c; } else { L.push({ t: c }); } prev = { y: (b.top + b.bottom) / 2, h: b.height }; } } return L.map(l => ({ t: l.t.trim(), nl: l.nl })).filter(l => l.t); };
  const vis = s => [...s].filter(c => !CLOSE.includes(c) && !OPEN.includes(c) && !/\s/.test(c)).length;
  const judge = (L, e) => { const why = [], cs = e ? getComputedStyle(e) : null, room = e ? Math.floor((Math.max(e.clientWidth, e.getBoundingClientRect().width) - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)) / parseFloat(cs.fontSize)) : 99; /* 一行放得下幾個字：比一行長的括號不得不斷 */ if (L.length < 2) return why; L.forEach((l, i) => { const t = l.t, p = i ? L[i - 1] : null, x = p && !p.nl;
      if (vis(t) < 2 && !(t.length > 2 && /[A-Za-z0-9]/.test(t))) why.push("只剩一個字：" + t); if (i && CLOSE.includes(t[0])) why.push("標點開頭：" + t); if (i < L.length - 1 && OPEN.includes(t.slice(-1))) why.push("括號結尾：" + t);
      if (x && /[0-9]$/.test(p.t) && UNIT.includes(t[0])) why.push("數字和單位分開：" + p.t.slice(-4) + "|" + t.slice(0, 3)); if (x && /第$/.test(p.t)) why.push("第|" + t.slice(0, 3)); });
    const full = L.map(l => l.t).join("\u0001"); const re = /[（「]([^（）「」]*)[）」]/g; let m; while ((m = re.exec(full))) if (m[1].includes("\u0001") && m[1].replace(/\s|\u0001/g, "").length + 2 <= Math.min(12, room - 1)) why.push("括號中間斷開：" + m[0].replace("\u0001", "|")); return why; };
  const BOX = [ /* [名稱, 頁, 建立] */
    ["對話框標題", "swing", (h, t) => { const mo = h("div", "sw-lmodal", document.querySelector(".sw-wrap")), c = MSG.box(h("div", "", mo)); return [mo, h("b", "", c, t)]; }],
    ["對話框小字", "swing", (h, t) => { const mo = h("div", "sw-lmodal", document.querySelector(".sw-wrap")), c = MSG.box(h("div", "", mo)); return [mo, h("small", "", c, t)]; }],
    ["小字條", "swing", (h, t) => { const e = MSG(h("div", "sw-ltoast", document.querySelector(".sw-wrap")), t); return [e, e]; }],
    ["主畫面訊息", "swing", (h, t) => { const o = h("div", "sw-empty", document.querySelector(".sw-wrap")), c = h("div", "sw-notice", h("div", "sw-aux", o)), p = MSG.box(h("p", "sw-err", c)); return [o, h("b", "", p, t)]; }],
    ["主畫面訊息說明", "swing", (h, t) => { const o = h("div", "sw-empty", document.querySelector(".sw-wrap")), c = h("div", "sw-notice", h("div", "sw-aux", o)), p = MSG.box(h("p", "sw-err", c)); return [o, h("span", "", p, t)]; }],
    ["影片上的字", "swing", (h, t) => { const s = h("div", "sw-stage", document.querySelector(".sw-wrap")); s.style.cssText = "position:relative;height:400px"; const o = MSG.box(h("div", "sw-ov done", s)), e = h("div", "sw-txt", o, t); h("button", "sw-save", o, "存入相簿"); h("button", "sw-cxl", o, "關閉"); return [s, e]; }],
    ["影片上的提示", "swing", (h, t) => { const s = h("div", "sw-stage", document.querySelector(".sw-wrap")); s.style.cssText = "position:relative;height:400px"; const e = MSG(h("p", "sw-msg", s), t); return [s, e]; }],
    ["相機上的字", "swing", (h, t) => { const s = h("div", "sw-camov", document.querySelector(".sw-wrap")), c = MSG.box(h("div", "sw-ctop", s)); return [s, h("div", "sw-txt", c, t)]; }],
    ["桿弟訊息", "caddie", (h, t) => { const m = document.querySelector(".cad-map"), e = MSG.box(h("span", "cad-msg lo", m)); e.style.setProperty("--msgR", "150px"); return [e, h("span", "", e, t)]; }],
    ["桿弟問句", "caddie", (h, t) => { const m = document.querySelector(".cad-map"), e = MSG.box(h("span", "cad-msg ask lo", m)), s = h("span", "", e, t); h("button", "cad-undo askb ok", e, "確認"); h("button", "cad-undo askb", e, "取消"); return [e, s]; }],
    ["桿弟小提示", "caddie", (h, t) => { const e = MSG(h("div", "cad-ctip", document.body), t); e.style.left = "106px"; e.style.top = "80px"; return [e, e]; }],
    ["桿弟面板", "caddie", (h, t) => { const s = h("div", "cad-sheet", document.body), b = h("div", "box", s), e = MSG(h("div", "hint", b), t); return [s, e]; }],
    ["對話框", "about", (h, t) => { const g = h("div", "ask-bg", document.body), b = MSG.box(h("div", "ask-card", g)); return [g, h("small", "", b, t)]; }],
    ["備份訊息", "about", (h, t) => { const g = h("div", "ab-stack sx-sub", document.querySelector(".chart")), b = h("div", "bk-box", g), e = MSG(h("div", "bk-msg", b), t); return [g, e]; }],
    ["提醒小卡", "about", (h, t) => { const b = h("div", "bk-nag", document.body), e = MSG(h("div", "bk-nt", b), t); return [b, e]; }]];
  window.UIT = { lines, judge, sweep: (page, S) => { const out = []; let n = 0; BOX.filter(b => b[1] === page).forEach(([nm, , mk]) => S.forEach(t => { const [root, e] = mk(h, t); n++; const L = lines(e); judge(L, e).forEach(w => out.push([nm, w, L.map(l => l.t).join("／")])); if (e.textContent !== t) out.push([nm, "字變了", e.textContent]); root.remove(); })); return { n, out }; },
    /* 畫面上看得到、超過一行的字：葉子元素（裡面只有字和 x-p、行內的粗體） */
    scan: sel => { const out = [], seen = []; document.querySelectorAll(sel).forEach(R => R.querySelectorAll("*").forEach(e => { if (/^(X-P|SCRIPT|STYLE|SVG|OPTION|SELECT)$/i.test(e.tagName) || e.closest("svg") || !e.offsetWidth) return; if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim() || n.nodeName === "X-P")) return; if ([...e.children].some(c => c.tagName !== "X-P")) return; const L = lines(e); if (/[一-鿿]/.test(e.textContent)) seen.push(L.map(l => l.t).join("／")); judge(L, e).forEach(w => out.push([e.className || e.tagName, w, L.map(l => l.t).join("／")])); })); return { out, seen }; } };
})();"""

def ck(name, cond, x=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  " + str(x)[:1500]))
    if not cond: bad.append(name)

async def main():
    from playwright.async_api import async_playwright
    os.makedirs(OUT, exist_ok=True); O = f"{OUT}uitext_{TH}{W}_"; S = strings(); L = list(S)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": W, "height": 760 if W < 700 else 800}, device_scale_factor=2 if W < 700 else 1, color_scheme=TH, accept_downloads=True, has_touch=W < 700)
        errs = []; pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:300])); await ctx.add_init_script("try{" + f"localStorage.setItem('mi-theme','{TH}');localStorage.setItem('mi-theme-cad','{TH}');localStorage.setItem('__cad_noask','1')" + "}catch(e){}")
        async def go(u, ms=900): await pg.goto("about:blank"); await pg.goto(BASE + u); await pg.wait_for_timeout(ms); await pg.evaluate(CHECK)
        async def see(name, sel, shot=True):
            r = await pg.evaluate("s=>UIT.scan(s)", sel); ck(f"{name}（{len(r['seen'])} 段字）", len(r["seen"]) > 0 and not r["out"], r["out"] or "沒有字")
            if shot: await pg.screenshot(path=O + re.sub(r"\W", "", name) + ".png")
            return r["seen"]
        # ① 每一個字串 × 每一種容器
        for page, u in (("swing", "swing.html"), ("caddie", "caddie.html"), ("about", "about.html")):
            await go(u, 2500 if page == "caddie" else 900); r = await pg.evaluate("([p,s])=>UIT.sweep(p,s)", [page, L]); ck(f"{page}：{len(L)} 個字串 × 容器＝{r['n']} 次，沒有不該斷的地方", not r["out"], [x for x in r["out"]][:12] + [len(r["out"])])
        # ② 影片
        await go("swing.html"); await see("影片主畫面", ".sw-empty")
        await pg.evaluate("""async()=>{await new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-lib');q.onsuccess=q.onerror=q.onblocked=()=>r()});const mk=async(ago,n,note)=>{const f=new File([new Uint8Array(9e6)],'a.mp4',{type:'video/mp4'}),t=Date.now()-ago*6e4;await window.__swing.lib.add({file:f,when:t,secs:65,live:null,cuts:[]});await window.__swing.lib.patch(t,{n,note,sw:[]});};}""")
        await go("swing.html"); await pg.locator(".sw-plib").click(); await pg.wait_for_timeout(600); await see("暫存區空的", ".sw-lib")
        await pg.evaluate("""async()=>{for(const [ago,n,note] of [[3,5,'木桿兩次'],[40,4,''],[90,0,'']]){const f=new File([new Uint8Array(6e6)],'a.mp4',{type:'video/mp4'}),t=Date.now()-ago*6e4;await window.__swing.lib.add({file:f,when:t,secs:65,live:null,cuts:[]});await window.__swing.lib.patch(t,{n,note})}}""")
        await go("swing.html"); await see("影片主畫面有影片", ".sw-empty"); await pg.locator(".sw-plib").click(); await pg.locator(".sw-lcard").first.wait_for(); await pg.wait_for_timeout(500); await see("暫存區", ".sw-lib")
        await pg.locator(".sw-lcard").first.click(button="right"); await pg.wait_for_timeout(300); await see("長按一段", ".sw-lib"); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(200); await see("存一段", ".sw-lmodal"); await pg.locator(".sw-lmodal .sw-lno").click(); await pg.locator(".sw-ldl").click(); await pg.wait_for_timeout(200); await see("刪除這段影片", ".sw-lmodal"); await pg.locator(".sw-ldel .sw-lno").click(); await pg.locator(".sw-lsel").click()
        await pg.locator(".sw-lsel").click(); await pg.wait_for_timeout(200)
        await pg.locator(".sw-lcard").nth(0).click(); await pg.locator(".sw-lcard").nth(1).click(); await see("選好兩段", ".sw-lib"); await pg.locator(".sw-lact").click(); await pg.wait_for_timeout(300); await see("已選兩段", ".sw-lmodal"); await pg.locator(".sw-lmodal .sw-lno").click(); await pg.locator(".sw-ldl").click(); await pg.wait_for_timeout(200); await see("刪除兩段", ".sw-lmodal"); await pg.locator(".sw-ldel .sw-lno").click()
        await pg.evaluate("()=>{const n=document.createElement('div');document.querySelector('.sw-lib').__t=1}")
        # 主畫面的錯誤訊息（照原始碼裡的字）
        for i, m in enumerate(["沒有相機的權限。手機設定 → App → Safari → 網站設定 → 相機／麥克風 → 允許", "相機被關掉了。關掉這個分頁再開一次", "這段太長。先存出一桿再來比", "分析失敗。請再選一次", "這個瀏覽器不能錄影。請從相簿加影片", "辨識程式載入失敗。確認網路再試"]):
            await pg.evaluate("m=>window.__swing.empty(m)", m); await pg.wait_for_timeout(120); await see(f"主畫面訊息{i + 1}", ".sw-notice", i in (0, 3))
        # ② 桿弟
        await pg.evaluate("()=>localStorage.removeItem('mi-swing-lib')"); await pg.evaluate("()=>localStorage.setItem('__cad_planadd','1')"); await go("caddie.html", 3000); await pg.evaluate("()=>{localStorage.setItem('mi-caddie-log','[]')}")
        # 四顆大鍵、每一顆打開的面板、今天那一列和刪除的問句（2026-12-23）
        async def noask():
            if await pg.locator(".ask-ok").count(): await see("沒有定位權限", ".ask-bg"); await pg.click(".ask-ok")
        await noask(); G = __import__("cadlib"); cxl = ".cad-sheet .finbar .cxl"
        if not await G.at_home(pg): await pg.locator("body>.bksq").click(); await pg.wait_for_timeout(300)
        await see("桿弟四顆大鍵", ".cad-home"); await pg.click(".cad-home .ch-live"); await pg.wait_for_timeout(500); await see("桿弟今天打哪一座", ".cad-sheet"); await pg.click(cxl)
        await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(300); await see("桿弟補登哪一場", ".cad-sheet"); await pg.click(cxl); await pg.wait_for_timeout(100)
        await G.live(pg, "第一"); await noask(); await pg.locator("body>.bksq").click(); await pg.wait_for_timeout(300); await see("桿弟四顆大鍵有今天", ".cad-home"); await pg.click(".cad-home .ch-del"); await pg.wait_for_timeout(200); await see("桿弟刪除今天", ".ask-bg"); await pg.click(".ask-ok"); await pg.wait_for_timeout(300)
        await G.plan(pg, "揚昇", ok=False); await see("桿弟規劃球場", ".cad-sheet"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500); ck("規劃沒排日期：地圖左上角那一格不出現", not await pg.locator(".cad-here").is_visible())
        await pg.locator(".cad-add").click(); await pg.wait_for_timeout(500); await see("桿弟按加號的面板", ".cad-sheet"); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        box = await pg.locator(".cad-map svg").first.bounding_box(); await pg.mouse.click(box["x"] + box["width"] * 0.42, box["y"] + box["height"] * 0.55); await pg.wait_for_timeout(700); ck("桿弟問句出現", await pg.locator(".cad-msg.ask, .cad-msg .askb").count() > 0); await see("桿弟在這裡補一桿", ".cad-map")
        await pg.locator(".cad-msg .askb:not(.ok)").first.click(); await pg.wait_for_timeout(300); await pg.locator(".cad-hole").click(); await pg.wait_for_timeout(300); await see("桿弟選哪一洞", ".cad-sheet"); await pg.locator(".cad-sheet .rs-rml").click(); await pg.wait_for_timeout(200); await see("桿弟清掉一洞的規劃", ".ask-bg"); await pg.locator(".ask-no").click(); await pg.locator(".cad-sheet .hd .x").click()
        # 上場記錄才有「記錄成績」（規劃沒有，使用者 2026-12-22）
        await pg.locator("body>.bksq").click(); await pg.wait_for_timeout(300); await pg.click(".cad-home .ch-view"); await pg.wait_for_timeout(300); await see("桿弟規劃哪一座", ".cad-sheet"); await pg.click(cxl); await G.live(pg, "揚昇"); await pg.locator(".cad-finb").click(); await pg.wait_for_timeout(300); await see("桿弟記成績", ".cad-sheet"); await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(200)
        # 刪一桿的問句（桿的面板）、過去的比賽刪除整場
        await pg.evaluate("localStorage.__cad_pluspanel=1"); await G.club(pg); await pg.locator(".hud.br .r.done[data-n='1']").click(); await pg.wait_for_timeout(300); await pg.click(".hd .dl"); await pg.wait_for_timeout(200); await see("桿弟刪一桿", ".ask-bg"); await pg.click(".ask-no"); await pg.click(cxl)
        await pg.evaluate("()=>{const p=v=>String(v).padStart(2,'0'),d=new Date();d.setDate(d.getDate()-1);const y=d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate());localStorage.setItem('mi-caddie-days',JSON.stringify({[y]:{day:y,holes:{'楊梅|0|1':{s:[],on:3,putts:2,steps:3,pen:0}}}}));window.__y=y}"); y = await pg.evaluate("()=>window.__y"); await go("caddie.html#open=" + y + "|楊梅", 3000)
        await G.edit(pg); await pg.click(".cad-here"); await pg.wait_for_timeout(300); await see("桿弟刪除一場", ".ask-bg"); await pg.click(".ask-no"); await go("caddie.html#open=2020-01-01|沒有這座", 2500); await see("桿弟找不到球場", ".cad-home")
        await pg.evaluate("()=>['mi-caddie-days','mi-caddie-rounds','mi-caddie-shots','mi-caddie-today'].forEach(k=>localStorage.removeItem(k))")
        # ② 成績、關於、球袋
        await go("index.html", 1200); await see("成績一場都沒有", "#main"); await go("bag.html"); await see("我的球袋", "#main")
        await go("about.html"); await see("設定", ".ab-stack"); await go("about.html#author"); await see("關於作者", ".ab-stack"); await go("about.html#backup"); await see("備份", ".ab-stack")
        for nm, txt in (("不是備份檔", "abc"), ("空的備份檔", json.dumps({"app": "mi-golf", "keys": {}, "fmt": 1})), ("比較新的備份", json.dumps({"app": "mi-golf", "keys": {"mi-x": "1"}, "fmt": 99}))):
            await pg.locator(".bk-box input[type=file]").set_input_files({"name": "x.json", "mimeType": "application/json", "buffer": txt.encode()}); await pg.wait_for_timeout(250); await see("備份" + nm, ".bk-box", nm == "不是備份檔")
        await pg.evaluate("()=>{sessionStorage.setItem('mi-upd','1')}"); await pg.reload(); await pg.wait_for_timeout(700); await pg.evaluate(CHECK); await see("已更新到", ".ask-bg")
        ck("沒有程式錯誤", not errs, errs); await b.close()
    print("全部通過" if not bad else "沒過：%d 項" % len(bad)); sys.exit(1 if bad else 0)
if __name__ == "__main__": asyncio.run(main())
