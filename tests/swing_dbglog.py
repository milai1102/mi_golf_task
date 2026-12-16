"""除錯紀錄留一整天的測試（使用者 2026-12-16）：python3 tests/swing_dbglog.py [影片.mp4]
要先在 repo 根目錄開 python3 -m http.server 8765。影片預設用 data/swing/.acc/chip/ 的第一段。
① 除錯模式關著：不記、IndexedDB 不增加、沒有「複製紀錄」、存出去的檔案沒有 MIlg ② 打開：寫一行分隔、之後照記
③ 寫一萬多行不卡、重新整理後還在、超過上限和過期的會清 ④ 「複製紀錄」拿到完整內容、旁邊寫幾行 ⑤ 存出去的檔案有 MIlg、讀得回來
⑥ 網址帶 #up=：開著會把全部紀錄 POST 到 /log?k=、內容完整，然後導到上傳頁；關著不送、照樣導過去；接收端掛掉也導過去；不是 https（本機除外）不送不導"""
import asyncio, glob, json, os, sys, threading, urllib.parse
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
            await pg.set_input_files(".sw-wrap input[type=file]", vid); await pg.locator(".sw-cf .sw-save").click(); await pg.locator(".sw-acts button", has_text="存檔").wait_for(timeout=180000)
        async def save():
            await pg.locator(".sw-acts button", has_text="存檔").click(); await pg.wait_for_timeout(300); await pg.locator(".sw-menu button", has_text="原始檔").click(); await pg.wait_for_function("()=>window.__swing.lastCutFile", timeout=30000)
            return await pg.evaluate("async()=>{const f=window.__swing.lastCutFile,u=new Uint8Array(await f.arrayBuffer());return {log:SWING.mp4Log(u),info:!!SWING.mp4Info(u),size:f.size}}")
        # ① 關著（預設是開的，使用者 2026-12-16；關掉＝存 "0"）
        ABOUT = URL.split('?')[0].replace('swing.html', 'about.html')
        await pg.goto(URL); await pg.evaluate("()=>{localStorage.setItem('mi-swing-debug','0');return new Promise(r=>{const q=indexedDB.deleteDatabase('mi-swing-log');q.onsuccess=q.onerror=q.onblocked=()=>r()})}"); await pg.goto('about:blank'); await pg.goto(URL); await pg.wait_for_timeout(600); await openvid(); r = await save(); n0 = await pg.evaluate(IDBN); st = await pg.evaluate("()=>({n:MILOG.count(),on:MILOG.on(),dbg:window.__swing.dbg.length})")
        check("關著：不記（0 行）、IndexedDB 是空的", st["n"] == 0 and not st["on"] and n0 == 0, (st, n0)); check("關著：存出去的檔案沒有 MIlg、MIsw 照舊", r["log"] is None and r["info"], r)
        await pg.goto(URL + "?a=1"); await pg.wait_for_timeout(500); check("關著：主畫面沒有「複製紀錄」", await pg.evaluate("()=>{const k=document.querySelector('.sw-dcard .sw-dkc');return !k||k.hidden}"))
        # ② 打開
        await pg.goto(ABOUT); await pg.wait_for_timeout(500); await pg.locator(".ab-sw").click(); await pg.wait_for_timeout(200); st = await pg.evaluate("()=>({lines:MILOG.lines(),btn:document.querySelector('.ab-cp').textContent,vis:!document.querySelector('.ab-cp').hidden})"); await pg.goto(URL); await pg.wait_for_timeout(500)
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
        await pg.goto(ABOUT); await pg.wait_for_timeout(800); await pg.locator(".ab-cp").click(); await pg.wait_for_timeout(400); clip = await pg.evaluate("()=>navigator.clipboard.readText()"); st = await pg.evaluate("()=>({n:MILOG.count(),btn:document.querySelector('.ab-cp').textContent})"); await pg.goto(URL); await pg.wait_for_timeout(500)
        check("複製得到完整內容（%d 字、%d 行），含之前幾次打開的" % (len(clip), clip.count("\n")), clip.count("\n") >= st["n"] - 2 and clip.count(" ====") >= 2 and "abcdefghijklmnopqrstuvwxyz" in clip and "站位偵測" in clip and "已複製" in st["btn"], (clip.count("\n"), clip.count(" ===="), "站位偵測" in clip, "abcdefghijklmnopqrstuvwxyz" in clip, st))
        # ⑤ 存檔帶紀錄
        await openvid(); r = await save(); check("開著：存出去的檔案有 MIlg（%d 字）、有這次打開的分隔和開影片之後的紀錄、MIsw 照舊" % len(r["log"] or ""), bool(r["log"]) and "====" in r["log"] and "解碼掃描" in r["log"] and "很舊" not in r["log"] and r["info"] and len(r["log"].encode()) <= 200000, str(r)[:300])
        # ⑥ #up=
        up = "http://127.0.0.1:%d/u?k=tok123" % port; tot = await pg.evaluate("async()=>{MILOG.add('存檔','MARK-xyz');await MILOG.flush();return MILOG.count()}")
        await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote(up, safe="")); await pg.wait_for_url("**/u?k=tok123", timeout=15000)
        check("開著：POST 到同一個來源的 /log?k=token、內容是全部紀錄", len(GOT) == 1 and GOT[0][0] == "/log?k=tok123" and GOT[0][1].count("\n") >= 9700 and "站位偵測" in GOT[0][1] and "MARK-xyz" in GOT[0][1] and "abcdefghij" in GOT[0][1], (len(GOT), GOT[0][0] if GOT else None, GOT[0][1].count("\n") if GOT else 0, tot)); check("送完導到上傳頁", "upload page" in await pg.content())
        await pg.goto(URL); await pg.wait_for_timeout(500); st = await pg.evaluate("async()=>{await MILOG.ready();return {h:location.hash,sent:MILOG.lines().filter(s=>/送出紀錄/.test(s)).pop()}}"); check("送出的結果記了一行", st["sent"] and '"ok":true' in st["sent"], st)
        await pg.evaluate("()=>localStorage.setItem('mi-swing-debug','0')"); GOT.clear(); await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote(up, safe="")); await pg.wait_for_url("**/u?k=tok123", timeout=15000); check("關著：不送、照樣導到上傳頁", len(GOT) == 0, GOT[:1])
        await pg.goto(URL); await pg.evaluate("()=>localStorage.setItem('mi-swing-debug','1')"); srv.shutdown(); srv.server_close(); await pg.goto("about:blank"); await pg.goto(URL + "#up=" + urllib.parse.quote(up, safe="")); 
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
