"""除錯紀錄留一整天的測試（使用者 2026-12-16）：python3 tests/swing_dbglog.py [影片.mp4]
要先在 repo 根目錄開 python3 -m http.server 8765。影片預設用 data/swing/.acc/chip/ 的第一段。
① 除錯模式關著：不記、IndexedDB 不增加、沒有「複製紀錄」、存出去的檔案沒有 MIlg ② 打開：寫一行分隔、之後照記
③ 寫一萬多行不卡、重新整理後還在、超過上限和過期的會清 ④ 「複製紀錄」拿到完整內容、下面一行「貼到 email 寄給開發者」＋「寄信」（mailto 不帶紀錄；沒有作者 email 的網站沒有） ⑤ 存出去的檔案有 MIlg、讀得回來
⑥ 網址帶 #up=：先問「把除錯紀錄送出去？」、寫出送到哪裡；按「不送」什麼都不送、留在這一頁；按「送出」才把全部紀錄 POST 到 /log?k=、內容完整，然後導到上傳頁；接收端掛掉也導過去；除錯模式關著不問不送；不是 https（本機除外）不問不送"""
import asyncio, glob, json, os, re, sys, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../scripts/ball_model"))
from local_server import browser_channel
from playwright.async_api import async_playwright
URL = ("http://localhost:%s/reports/swing.html" % __import__("os").environ.get("SWING_PORT", "8765")); GOT = []; bad = []
def check(m, c, x=""):
    print(("ok   " if c else "FAIL ") + m + ("" if c else "  " + str(x)[:300]))
    if not c: bad.append(m)
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _cors(self): self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "content-type")
    def do_OPTIONS(self): self.send_response(204); self._cors(); self.end_headers()
    def do_POST(self):
        n = int(self.headers.get("content-length") or 0); GOT.append((self.path, self.rfile.read(n).decode("utf-8"))); self.send_response(200); self._cors(); self.end_headers(); self.wfile.write(b"ok")
    def do_GET(self): self.send_response(200); self.send_header("content-type", "text/html"); self.end_headers(); self.wfile.write(b"<title>upload</title>upload page")
IDBN = "()=>new Promise(r=>{const q=indexedDB.open('mi-swing-log',1);q.onupgradeneeded=()=>q.result.createObjectStore('l',{keyPath:'k'});q.onsuccess=()=>{const c=q.result.transaction('l').objectStore('l').count();c.onsuccess=()=>r(c.result)};q.onerror=()=>r(-1)})"
async def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/swing/.acc/chip/*.mp4"))[0]
    srv = HTTPServer(("127.0.0.1", 0), H); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=browser_channel(), args=["--autoplay-policy=no-user-gesture-required"]); ctx = await b.new_context(viewport={"width": 393, "height": 760}, accept_downloads=True); await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        async def openvid():
            await pg.set_input_files(".sw-wrap input[type=file]", vid); await pg.locator(".sw-cf .sw-save").click(); await pg.locator(".sw-rsave").wait_for(timeout=180000)
        async def save():
            await pg.locator(".sw-rsave").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-lsvq [data-k=raw]").click(); await pg.wait_for_function("()=>window.__swing.lastCutFile", timeout=30000)
            return await pg.evaluate("async()=>{const f=window.__swing.lastCutFile,u=new Uint8Array(await f.arrayBuffer());return {log:SWING.mp4Log(u),info:!!SWING.mp4Info(u),size:f.size}}")
        # ① 關著（預設是開的，使用者 2026-12-16；關掉＝存 "0"）
        ABOUT = URL.split('?')[0].replace('swing.html', 'about.html')
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.setItem('mi-swing-debug','0');return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-log');q.onsuccess=q.onerror=q.onblocked=()=>r()})}"); await pg.goto('about:blank'); await pg.goto(URL); await pg.wait_for_timeout(600); await openvid(); r = await save(); n0 = await pg.evaluate(IDBN); st = await pg.evaluate("()=>({n:MILOG.count(),on:MILOG.on(),dbg:window.__swing.dbg.length})")
        check("關著：不記（0 行）、IndexedDB 是空的", st["n"] == 0 and not st["on"] and n0 == 0, (st, n0)); check("關著：存出去的檔案沒有 MIlg、MIsw 照舊", r["log"] is None and r["info"], r)
        await pg.goto(URL + "?a=1"); await pg.wait_for_timeout(500); check("關著：主畫面沒有「複製紀錄」", await pg.evaluate("()=>{const k=document.querySelector('.sw-dcard .sw-dkc');return !k||k.hidden}"))
        # ② 打開
        await pg.goto(ABOUT); await pg.wait_for_timeout(500); await pg.locator(".ab-dbg:not(.ab-lab) .ab-sw").click(); await pg.wait_for_timeout(200); st = await pg.evaluate("()=>({lines:MILOG.lines(),btn:document.querySelector('.ab-cp').textContent,vis:document.querySelector('.ab-cp').offsetHeight>0})"); await pg.goto(URL); await pg.wait_for_timeout(500)
        check("打開：寫一行分隔（時間、版本、瀏覽器）、出現「複製・N 行」", len(st["lines"]) == 1 and "====" in st["lines"][0] and " v" in st["lines"][0] and "Mozilla" in st["lines"][0] and st["vis"] and "1 行" in st["btn"], st)
        # ③ 一萬多行、重新整理
        ms = await pg.evaluate("()=>{const t=performance.now();for(let i=0;i<12000;i++)MILOG.add('軌跡',{i,v:'abcdefghijklmnopqrstuvwxyz'});MILOG.add('站位偵測',{last:1});return performance.now()-t}"); await pg.evaluate("()=>MILOG.flush()"); n1 = await pg.evaluate(IDBN)
        check("寫 12000 行不卡（%d ms）、記憶體留 10000 行" % ms, ms < 1500 and await pg.evaluate("()=>MILOG.count()") == 10000, ms); check("批次寫進 IndexedDB", n1 >= 10000, n1)
        await pg.reload(); await pg.wait_for_timeout(800); st = await pg.evaluate("async()=>{await MILOG.ready();const L=MILOG.lines();return {n:L.length,last:L.filter(s=>/站位偵測/.test(s)).length,seps:L.filter(s=>/ ====/.test(s)).length,tail:L[L.length-1]}}"); n2 = await pg.evaluate(IDBN)
        check("重新整理後還在，而且多一行這次打開的分隔", st["n"] >= 9700 and st["last"] == 1 and st["seps"] >= 1, st); check("資料庫裡不超過上限", n2 <= 10000, n2)
        # 過期的會清：塞一筆 4 天前的
        await pg.evaluate("()=>new Promise(r=>{const q=indexedDB.open('mi-swing-log',1);q.onsuccess=()=>{const tx=q.result.transaction('l','readwrite');tx.objectStore('l').put({k:(Date.now()-4*864e5)*1000,s:'00:00:00.0 很舊的一行'});tx.oncomplete=()=>r()}})")
        await pg.reload(); await pg.wait_for_timeout(800); old = await pg.evaluate("async()=>{await MILOG.ready();return MILOG.lines().filter(s=>/很舊的一行/.test(s)).length}"); await pg.wait_for_timeout(300); n3 = await pg.evaluate("()=>new Promise(r=>{const q=indexedDB.open('mi-swing-log',1);q.onsuccess=()=>{const c=q.result.transaction('l').objectStore('l').get(IDBKeyRange.upperBound((Date.now()-3.5*864e5)*1000));c.onsuccess=()=>r(c.result?1:0)}})")
        check("超過 3 天的自動清掉", old == 0 and n3 == 0, (old, n3))
        # ④ 複製
        await pg.goto(ABOUT + "#author"); await pg.wait_for_timeout(600); check("設定 → 關於作者：email 那一列寫「意見、問題寄給我」", "意見、問題寄給我" in await pg.evaluate("()=>[...document.querySelectorAll('.ab-link')].map(a=>a.textContent).join('|')"))
        await pg.goto("about:blank"); await pg.goto(ABOUT); await pg.wait_for_timeout(800); OPEN = ".ab-dbg:not(.ab-lab) .sx-row b"; check("設定：除錯模式平常收著，點這一列展開", not await pg.locator("button.ab-cp").is_visible()); await pg.click(OPEN); MU = "()=>{const v=e=>!!e&&!e.hidden&&e.offsetWidth>0,m=document.querySelector('.ab-ml'),k=document.querySelector('.ab-dn.ok'),bx=document.querySelector('.ab-dbg').getBoundingClientRect();return {ml:v(m),href:(m&&m.getAttribute('href'))||'',line:v(k)?k.textContent:'',note:[...document.querySelectorAll('.ab-dbg .ab-dn:not(.ok)')].filter(v).map(e=>e.textContent).join(''),map:[...document.querySelectorAll('.ab-map')].map(e=>e.textContent+(e.querySelector('a')||{}).href).join(''),link:[...document.querySelectorAll('.ab-link')].map(a=>a.textContent).join('|'),in:!v(m)||(m.getBoundingClientRect().right<=bx.right&&m.getBoundingClientRect().left>=bx.left),sc:document.scrollingElement.scrollWidth-innerWidth}}"
        m0 = await pg.evaluate(MU); check("設定：除錯那一塊寫「紀錄不會自動送出」；複製前沒有「寄信」", "紀錄不會自動送出" in m0["note"] and not m0["ml"] and not m0["line"], m0); await pg.screenshot(path="/tmp/golf_tests/dbg_about0.png", full_page=True)
        await pg.locator("button.ab-cp").click(); await pg.wait_for_timeout(400); m1 = await pg.evaluate(MU); href = urllib.parse.unquote(m1["href"]); await pg.locator(".ab-dbg:not(.ab-lab)").scroll_into_view_if_needed(); await pg.screenshot(path="/tmp/golf_tests/dbg_about1.png")
        check("複製之後：「已複製，貼到 email 寄給開發者」＋「寄信」；mailto 有版號、沒有紀錄內容", m1["ml"] and m1["line"] == "已複製，貼到 email 寄給開發者" and href.startswith("mailto:") and "@" in href and " v" in href and "除錯紀錄" in href and href.split("body=")[1].strip() == "" and len(m1["href"]) < 400 and "Mozilla" not in href and m1["in"] and m1["sc"] <= 0, m1)
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reports", "about.html"), encoding="utf-8").read(); check("網頁原始碼裡沒有明文的 email", href[7:].split("?")[0] not in src, "")
        for nm, fn in (("about.json 沒有 email", lambda s: re.sub(r'"m": ?"[A-Za-z0-9+/=]+"', '"m_": ""', s, 1)), ("沒有 about.json", lambda s: re.sub(r'("kind": ?"about", ?"data": ?)\{.*?\}(, ?"table")', r'\1{}\2', s, 1, re.S))):
            body = fn(src); check(nm + "：測試用的頁面改到了", body != src); p2 = await ctx.new_page(); p2.on("pageerror", lambda e: errs.append(str(e)[:300])); await p2.route("**/about.html*", lambda rt, _rq=None, b=body: rt.fulfill(body=b, content_type="text/html; charset=utf-8")); await p2.goto(ABOUT); await p2.wait_for_timeout(700); who = await p2.locator(".sx-who").count(); await p2.click(OPEN); await p2.locator("button.ab-cp").click(); await p2.wait_for_timeout(300); m2 = await p2.evaluate(MU); await p2.screenshot(path="/tmp/golf_tests/dbg_about_%s.png" % ("nomail" if "email" in nm else "nojson"), full_page=True)
            check(nm + "：沒有 email 連結、沒有「寄信」、只寫「已複製」、版面不超出", "寄給我" not in m2["link"] and not m2["ml"] and not m2["href"] and m2["line"] == "已複製" and "@" not in (await p2.locator("#main").inner_text()) and m2["sc"] <= 0, m2); 
            if who: await p2.click(".sx-who"); await p2.wait_for_timeout(200); lk = await p2.locator(".ab-links").inner_text(); check(nm + "：關於作者沒有 email", "寄給我" not in lk and "@" not in lk, lk)
            else: check(nm + "：沒有「關於作者」那一列", "沒有 about.json" == nm)
            await p2.close()
        clip = await pg.evaluate("()=>navigator.clipboard.readText()"); st = await pg.evaluate("()=>({n:MILOG.count(),btn:document.querySelector('.ab-dn.ok').textContent})"); await pg.goto(URL); await pg.wait_for_timeout(500)
        check("複製得到完整內容（%d 字、%d 行），含之前幾次打開的" % (len(clip), clip.count("\n")), clip.count("\n") >= st["n"] - 2 and clip.count(" ====") >= 2 and "abcdefghijklmnopqrstuvwxyz" in clip and "站位偵測" in clip and "已複製" in st["btn"], (clip.count("\n"), clip.count(" ===="), "站位偵測" in clip, "abcdefghijklmnopqrstuvwxyz" in clip, st))
        # ⑤ 存檔帶紀錄
        await openvid(); r = await save(); check("開著：存出去的檔案有 MIlg（%d 字）、有這次打開的分隔和開影片之後的紀錄、MIsw 照舊" % len(r["log"] or ""), bool(r["log"]) and "====" in r["log"] and "解碼掃描" in r["log"] and "很舊" not in r["log"] and r["info"] and len(r["log"].encode()) <= 200000, str(r)[:300])
        # ⑥ #up=
        up = "http://127.0.0.1:%d/u?k=tok123" % port; tot = await pg.evaluate("async()=>{MILOG.add('存檔','MARK-xyz');await MILOG.flush();return MILOG.count()}")
        await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote(up, safe="")); await pg.locator(".ask-card").wait_for(timeout=8000); q = await pg.locator(".ask-card").inner_text(); await pg.wait_for_timeout(1200); check("先問、寫出送到哪裡，還沒按之前不送", "把除錯紀錄送出去？" in q and "127.0.0.1:%d" % port in q and not GOT, (q, len(GOT)))
        await pg.locator(".ask-no").click(); await pg.wait_for_timeout(1200); check("不送：什麼都沒送、留在這一頁", not GOT and pg.url.startswith(URL), (len(GOT), pg.url))
        await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote(up, safe="")); await pg.locator(".ask-ok").click(); await pg.wait_for_url("**/u?k=tok123", timeout=15000)
        check("開著：POST 到同一個來源的 /log?k=token、內容是全部紀錄", len(GOT) == 1 and GOT[0][0] == "/log?k=tok123" and GOT[0][1].count("\n") >= 9700 and "站位偵測" in GOT[0][1] and "MARK-xyz" in GOT[0][1] and "abcdefghij" in GOT[0][1], (len(GOT), GOT[0][0] if GOT else None, GOT[0][1].count("\n") if GOT else 0, tot)); check("送完導到上傳頁", "upload page" in await pg.content())
        await pg.goto(URL); await pg.wait_for_timeout(500); st = await pg.evaluate("async()=>{await MILOG.ready();return {h:location.hash,sent:MILOG.lines().filter(s=>/送出紀錄/.test(s)).pop()}}"); check("送出的結果記了一行", st["sent"] and '"ok":true' in st["sent"], st)
        await pg.evaluate("()=>localStorage.setItem('mi-swing-debug','0')"); GOT.clear(); await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote(up, safe="")); await pg.wait_for_timeout(1500); check("關著：不問、不送、留在這一頁", len(GOT) == 0 and not await pg.locator(".ask-card").count() and pg.url.startswith(URL), (GOT[:1], pg.url))
        await pg.goto(URL); await pg.evaluate("()=>localStorage.setItem('mi-swing-debug','1')"); srv.shutdown(); srv.server_close(); await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote(up, safe="")); await pg.locator(".ask-ok").click()
        gone = False
        for _ in range(60):
            await asyncio.sleep(0.25)
            if "chrome-error" in pg.url or ":%d/" % port in pg.url: gone = True; break
        await asyncio.sleep(0.5)
        check("接收端掛掉也導過去", gone, pg.url)
        await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote("http://example.com/u?k=x", safe="")); await pg.wait_for_timeout(1500); check("不是 https（本機除外）：不送、不導，網址的 # 拿掉", pg.url.startswith(URL) and "#" not in pg.url, pg.url)
        check("沒有程式錯誤", not errs, errs); await b.close()
    print("全部通過" if not bad else "沒過：%d 項" % len(bad)); sys.exit(1 if bad else 0)
asyncio.run(main())
