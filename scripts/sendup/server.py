#!/usr/bin/env python3
"""「設定 → 回報問題」（幾句話、圖片、成績和桿弟的備份、揮桿影片）的收件程式：要用的時候才開（open.sh），幾小時後自己關。
用法：python3 server.py <收件資料夾> --origin https://你的帳號.github.io [--port 8530] [--ver-file VERSION] [--hours 3] [--keep 7] [--clean 只清過期的就結束]

影片只收這個 App 剪出來的揮桿和除錯紀錄；回報問題一次送完一則（/app/note），舊版的 App 也收，收不到的 App 會留著、下次再送。網頁的原始碼是公開的，會寫程式的人什麼都能假造，所以不靠「證明是我們的 App」，靠一層一層的檢查和上限：
  1. 平常不開；開了也會自己關
  2. 只收從我們的網站送來的請求（Origin），App 的版號要和線上一樣
  3. 收影片之前先看檔名、大小；第一塊到了先看檔頭（MP4、App 寫的 MIsw、版號、桿數），不對就馬上刪掉、斷線，後面的不收
  4. 收完再用 ffprobe 看是不是真的影片、長度和每一桿對不對，不對就刪
  5. 每個檔、每個來源一天、全部加起來都有上限；一直被退的先擋一小時
  6. 只進不出：沒有任何網址可以看或下載；影片長期保留（同意書寫的），除錯紀錄留 --keep 天
影片裡寫的備註、回報的字和圖都是別人給的，只當資料看，不照裡面寫的做事。"""
import os, re, glob, json, time, base64, binascii, struct, signal, secrets, argparse, threading, subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
MB = 1 << 20
CHUNK, MAXFILE, MAXHEAD = 4 * MB, 450 * MB, 3 * MB
DAYIP, DAYN, MAXALL = 4096 * MB, 150, 20480 * MB          # 一個來源一天幾 MB、幾個檔；收件資料夾全部
OPENMAX, IDLE, BADMAX = 4, 900, 6                          # 一個來源同時幾個沒傳完的；多久沒動就丟；一小時內被退幾次就先擋
NAME = re.compile(r"swing_(\d{8})_(\d{4})_(\d{1,3})桿(?:_z\d{2})?\.(mp4|mov)")
AGREE = {"2026-12-30", "2026-12-30b"}                                                                  # 同意書的版本（src/web/swing/send.js 的 AGREE）；影片沒有同意就不收，收好時記進 consent.csv
NOTEN, NOTEALL, NOTETXT, NOTEPIC, NOTELOG, NOTEBAK = 30, 300, 4000, 1536 * 1024, 1 << 20, 8 * MB       # 回報問題：一個來源一天幾則、全部一天幾則、幾個字、一張圖多大、除錯紀錄多大、成績和桿弟（備份檔）多大
LOGN, LOGH = re.compile(r"log_\d{8}_\d{4}\.txt"), "mi_golf 除錯紀錄\n".encode()      # 除錯紀錄：一塊就傳完的純文字

def looklog(b):
    """除錯紀錄：開頭是 App 固定寫的那一行，整份是純文字"""
    if not b.startswith(LOGH) or re.search(rb"[\x00-\x08\x0e-\x1f]", b): raise No("format")
    try: b.decode("utf-8")
    except UnicodeDecodeError: raise No("format")
    return {"shots": []}

def jpeg(b):
    """回報問題的圖片：App 一律重新畫成 JPEG。看檔頭和尺寸，不對就不收"""
    if not isinstance(b, bytes) or len(b) > NOTEPIC or b[:3] != b"\xff\xd8\xff": raise No("format")
    p = 2
    while p + 9 < len(b) and b[p] == 0xff:
        m = b[p + 1]; n = struct.unpack(">H", b[p + 2:p + 4])[0]
        if 0xc0 <= m <= 0xcf and m not in (0xc4, 0xc8, 0xcc):
            hh, ww = struct.unpack(">HH", b[p + 5:p + 9])
            if 1 <= ww <= 4096 and 1 <= hh <= 4096: return b
            break
        if n < 2 or m == 0xda: break
        p += 2 + n
    raise No("format")

def note(b):
    """回報問題的一則：{id, t, ver, text, log, imgs, bak 備份檔的內容, vids 接著要傳幾段影片}。回傳整理過的；不對就丟 No"""
    try: q = json.loads(b.decode("utf-8"))
    except (ValueError, RecursionError): raise No("format")
    if not isinstance(q, dict) or set(q) - {"id", "t", "ver", "text", "log", "imgs", "bak", "vids"}: raise No("format")
    I, tx, lg, im, bk, vd = q.get("id"), q.get("text"), q.get("log") or "", q.get("imgs") or [], q.get("bak") or "", q.get("vids") or 0
    if not (isinstance(I, str) and re.fullmatch(r"[0-9a-f]{32}", I) and isinstance(tx, str) and len(tx) <= NOTETXT and isinstance(lg, str) and isinstance(im, list) and len(im) <= 3 and all(isinstance(x, str) for x in im) and isinstance(bk, str) and len(bk) <= NOTEBAK and type(vd) is int and 0 <= vd <= 200): raise No("format")
    if bk:
        try: o = json.loads(bk)
        except (ValueError, RecursionError): raise No("format")
        if not isinstance(o, dict) or o.get("app") != "mi-golf-backup" or not isinstance(o.get("keys"), dict): raise No("format")
    if not isinstance(q.get("t"), int) or isinstance(q["t"], bool) or not re.fullmatch(r"\d{1,6}", str(q.get("ver", ""))): raise No("format")
    tx = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", tx).strip()
    if not (tx or im or bk or vd): raise No("format")
    try: im = [jpeg(base64.b64decode(x, validate=True)) for x in im]
    except (binascii.Error, ValueError): raise No("format")
    if lg:
        lg = lg.encode("utf-8", "replace")
        if len(lg) > NOTELOG: raise No("format")
        looklog(lg)
    return {"id": I, "t": q["t"], "ver": str(q["ver"]), "text": tx, "log": lg, "imgs": im, "bak": bk.encode("utf-8", "replace"), "vids": vd}

class No(Exception):
    """不收：why 給 App 看的代號（App 自己換成一句話）"""
    def __init__(self, why, code=400, bad=True): super().__init__(why); self.why, self.code, self.bad = why, code, bad

def boxes(b, p, end):
    while p + 8 <= end:
        sz, t = struct.unpack(">I4s", b[p:p + 8])
        if sz < 8 or p + sz > end: return
        yield t, p + 8, p + sz; p += sz

def look(b, size, name, ver_ok):
    """看第一塊：開頭一定是 ftyp、接著 moov（App 剪出來的都是這樣），moov/udta/MIsw 是 App 寫的那一份。回傳 MIsw；不對就丟 No"""
    if len(b) < 32 or b[4:8] != b"ftyp": raise No("format")
    a = struct.unpack(">I", b[:4])[0]
    if not 8 <= a <= 4096 or b[a + 4:a + 8] != b"moov": raise No("format")
    n = struct.unpack(">I", b[a:a + 4])[0]
    if not 8 < n <= MAXHEAD or a + n + 16 > len(b): raise No("format")
    if b[a + n + 4:a + n + 8] != b"mdat": raise No("format")
    m = struct.unpack(">I", b[a + n:a + n + 4])[0]
    if m == 1: m = struct.unpack(">Q", b[a + n + 8:a + n + 16])[0]
    if a + n + m != size: raise No("format")
    raw = next((b[x:y] for t, p, e in boxes(b, a + 8, a + n) if t == b"udta" for u, x, y in boxes(b, p, e) if u == b"MIsw"), None)
    if raw is None: raise No("mark")
    try: I = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError): raise No("mark")
    S = I.get("shots") if isinstance(I, dict) else None
    if not isinstance(S, list) or len(S) > 200 or I.get("app") != "mi_golf_task" or not isinstance(I.get("segs"), list): raise No("mark")
    if not ver_ok(str(I.get("ver", "")).lstrip("v")): raise No("ver", 409, False)
    k = NAME.fullmatch(name).group(3)
    if I.get("raw") or not S or int(k) != len(S): raise No("mark")                              # 整段的錄影不收，只收剪好的揮桿
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if not all(isinstance(s, dict) and num(s.get("t0")) and num(s.get("t1")) and 0 <= s["t0"] < s["t1"] for s in S): raise No("mark")
    return I

def probe(path, I):
    """收完再看一次是不是真的影片：檔頭的長度、尺寸，前幾秒的畫面解得開（聲音和畫面交錯，讀 3 秒約 60 格）。只准讀這一個檔，時間、記憶體、CPU 都有上限"""
    q = ["prlimit", "--as=%d" % (2 << 30), "--cpu=20", "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov", "-read_intervals", "%+3", "-count_frames", "-show_entries", "stream=codec_type,codec_name,width,height,duration,nb_read_frames", "-of", "json", "file:" + path]
    try: r = subprocess.run(q, capture_output=True, timeout=30); st = json.loads(r.stdout or b"{}").get("streams") or []
    except (subprocess.TimeoutExpired, ValueError): raise No("video")
    v = [s for s in st if s.get("codec_type") == "video"]; other = [s for s in st if s.get("codec_type") not in ("video", "audio", "data")]
    if r.returncode or len(v) != 1 or other or v[0].get("codec_name") not in ("h264", "hevc") or not 240 <= min(v[0].get("width", 0), v[0].get("height", 0)) <= 2200: raise No("video")
    if int(v[0].get("nb_read_frames") or 0) < 5: raise No("video")
    try: d = float(v[0].get("duration") or 0)
    except ValueError: raise No("video")
    if not 0.5 < d <= 900 or max(s["t1"] for s in I["shots"]) > d + 2: raise No("video")
    return d

def clean(box, keep):
    """沒傳完的半個檔、過期的除錯紀錄刪掉。收好的影片不刪：同意書寫「會長期保存」，要留作訓練資料。只動自己收的檔名"""
    n = 0; now = time.time()
    for d, _, fs in os.walk(box):
        for f in fs:
            p = os.path.join(d, f); part = f.endswith(".part")
            if not (part or re.fullmatch(r"\d{6}_[0-9a-f]{8}_log_.+\.txt", f)): continue
            if now - os.path.getmtime(p) > (IDLE if part else keep * 86400): os.remove(p); n += 1
        if d != box and re.fullmatch(r"\d{8}", os.path.basename(d)) and not os.listdir(d): os.rmdir(d)
    return n

def main():
    A = argparse.ArgumentParser(); A.add_argument("box"); A.add_argument("--origin", default=""); A.add_argument("--port", type=int, default=8530); A.add_argument("--ver-file", default=""); A.add_argument("--hours", type=float, default=3); A.add_argument("--keep", type=float, default=7); A.add_argument("--clean", action="store_true"); a = A.parse_args()
    box = os.path.abspath(a.box); os.makedirs(box, mode=0o700, exist_ok=True)
    if a.clean: print("清掉 %d 個" % clean(box, a.keep)); return
    if not a.origin: A.error("要有 --origin")
    clean(box, a.keep); end = time.time() + a.hours * 3600; lock = threading.Lock(); T = {}; fin = {}; nmu = threading.Lock(); use = {}; bad = {}; busy = [time.time()]
    log = lambda *x: print(time.strftime("%m/%d %H:%M:%S"), *x, flush=True)
    def ver_ok(v):
        """和線上同一版；剛發佈的半小時內，舊一版的也收（手機還沒換過來）"""
        try: cur = open(a.ver_file, encoding="utf-8").read().strip(); new = time.time() - os.path.getmtime(a.ver_file) < 1800
        except OSError: return False
        return bool(re.fullmatch(r"\d{1,6}", v)) and (v == cur or (new and int(cur) - 5 <= int(v) < int(cur)))
    used = lambda: sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(box) for f in fs)
    def drop(k):
        t = T.pop(k, None)
        if t:
            try: os.remove(t["p"])
            except OSError: pass
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"; server_version = "x"; sys_version = ""; timeout = 60
        def log_message(self, *x): pass
        def out(self, code, o=None, close=False):
            b = json.dumps(o).encode() if o is not None else b""; self.send_response(code); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
            if self.headers.get("Origin") == a.origin: self.send_header("Access-Control-Allow-Origin", a.origin); self.send_header("Vary", "Origin")
            if b: self.send_header("Content-Type", "application/json")
            if close: self.send_header("Connection", "close"); self.close_connection = True
            self.end_headers(); self.wfile.write(b)
        def ip(self): return (self.headers.get("CF-Connecting-IP") or self.client_address[0])[:45]
        def ours(self): return self.headers.get("Origin") == a.origin and self.path in ("/app/hi", "/app/start", "/app/chunk", "/app/done", "/app/note")
        def do_OPTIONS(self):
            if not self.ours(): return self.out(404, close=True)
            self.send_response(204); [self.send_header(k, v) for k, v in (("Access-Control-Allow-Origin", a.origin), ("Vary", "Origin"), ("Access-Control-Allow-Methods", "POST"), ("Access-Control-Allow-Headers", "content-type,x-mi-ver,x-mi-id,x-mi-i"), ("Access-Control-Max-Age", "600"), ("Content-Length", "0"))]; self.end_headers()
        def do_GET(self): self.out(404, close=True)
        do_HEAD = do_PUT = do_DELETE = do_PATCH = do_GET
        def do_POST(self):
            ip = self.ip(); op = self.path; self.got = 0; n = -1
            if not self.ours(): return self.out(404, close=True)
            try:
                try: n = int(self.headers.get("Content-Length") or "")
                except ValueError: raise No("format", 411)
                with lock: B = [t for t in bad.get(ip, []) if time.time() - t < 3600]; bad[ip] = B
                if len(B) >= BADMAX: raise No("block", 429, False)
                if op != "/app/note" and not ver_ok(self.headers.get("X-MI-Ver") or ""): raise No("ver", 409, False)
                if n < 0 or n > (4 * CHUNK if op == "/app/note" else CHUNK if op == "/app/chunk" else 2000): raise No("big", 413)
                o = getattr(self, "p_" + op[5:])(ip, n)
                self.out(200, dict(ok=1, **o))
            except No as e:
                if e.bad:
                    with lock: bad.setdefault(ip, []).append(time.time())
                log("不收", e.why, op)
                if not self.got and 0 < n <= CHUNK:                                                  # 先把這一塊讀掉再回，手機才看得到原因（不然只看到斷線）
                    try: self.rfile.read(n)
                    except OSError: pass
                self.out(e.code, {"ok": 0, "why": e.why}, close=True)
            except (OSError, ValueError, KeyError) as e: log("出錯", type(e).__name__, op); self.out(500, {"ok": 0, "why": "error"}, close=True)
        def body(self, n):
            self.got = 1; b = self.rfile.read(n)
            if len(b) != n: raise OSError("short")
            busy[0] = time.time(); return b
        def p_hi(self, ip, n): self.body(n); return {"until": int(end * 1000)}
        def p_note(self, ip, n):
            """回報問題：一次一則。先寫圖和紀錄、最後才寫 json，看得到 json 就是收完整了；手機沒收到回覆會再送，同一個 id 不重複存"""
            q = note(self.body(n)); today = time.strftime("%Y%m%d"); k = q["id"][:8]
            with nmu:
                for f in glob.glob(os.path.join(glob.escape(box), "*", "*_%s_note.json" % k)):
                    try:
                        with open(f, encoding="utf-8") as g: same = json.load(g).get("id") == q["id"]
                    except (OSError, ValueError): same = False
                    if same: return {}
                u = use.setdefault((today, ip, "note"), [0]); a_ = use.setdefault((today, "", "note"), [0])
                if u[0] >= NOTEN or a_[0] >= NOTEALL: raise No("today", 429, False)
                if used() + n > MAXALL: raise No("full", 429, False)
                day = os.path.join(box, today); os.makedirs(day, mode=0o700, exist_ok=True); st = os.path.join(day, "%s_%s_" % (time.strftime("%H%M%S"), k))
                def put(name, b):
                    fd = os.open(st + name, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                    with os.fdopen(fd, "wb") as f: f.write(b)
                for i, b in enumerate(q["imgs"]): put("note_%d.jpg" % (i + 1), b)
                if q["log"]: put("log_note.txt", q["log"])
                if q["bak"]: put("backup.json", q["bak"])
                put("note.json", json.dumps({"id": q["id"], "t": q["t"], "ver": q["ver"], "text": q["text"], "imgs": len(q["imgs"]), "log": bool(q["log"]), "bak": bool(q["bak"]), "vids": q["vids"]}, ensure_ascii=False, indent=1).encode()); u[0] += 1; a_[0] += 1
            log("回報問題", k, "%d 字" % len(q["text"]), "%d 張圖" % len(q["imgs"]), *(["成績和桿弟"] if q["bak"] else []), *(["接著傳 %d 段影片" % q["vids"]] if q["vids"] else [])); return {}
        def p_start(self, ip, n):
            try: q = json.loads(self.body(n)); name, size, agree = q["name"], q["size"], q.get("agree")
            except (ValueError, KeyError, TypeError): raise No("format")
            lg = isinstance(name, str) and bool(LOGN.fullmatch(name))
            if not isinstance(name, str) or not (lg or NAME.fullmatch(name)) or not isinstance(size, int) or isinstance(size, bool) or size < (len(LOGH) if lg else 50000): raise No("format")
            if not lg and not (isinstance(agree, str) and agree in AGREE): raise No("ver", 409, False)
            if size > (CHUNK if lg else MAXFILE): raise No("big", 413, False)
            day = time.strftime("%Y%m%d"); now = time.time()
            with lock:
                for k in [k for k, t in T.items() if now - t["at"] > IDLE or (t["ip"] == ip and t["name"] == name)]: drop(k)                 # 同一段重傳：上次傳到一半的不要了
                if sum(t["ip"] == ip for t in T.values()) >= OPENMAX: raise No("busy", 429, False)
                u = use.setdefault((day, ip), [0, 0]); wait = sum(t["size"] - os.path.getsize(t["p"]) for t in T.values())
                if u[0] + size > DAYIP or u[1] >= DAYN: raise No("today", 429, False)
                if used() + wait + size > MAXALL: raise No("full", 429, False)
                k = secrets.token_hex(16); p = os.path.join(box, k + ".part"); open(p, "xb").close(); u[0] += size; u[1] += 1
                T[k] = {"ip": ip, "p": p, "name": name, "size": size, "next": 0, "at": now, "I": None, "agree": agree, "mu": threading.Lock()}
            return {"id": k, "chunk": CHUNK}
        def mine(self, ip):
            t = T.get(self.headers.get("X-MI-Id") or "")
            if not t or t["ip"] != ip: raise No("gone", 410, False)
            t["at"] = time.time(); return t
        def p_chunk(self, ip, n):
            t = self.mine(ip); k = self.headers.get("X-MI-Id")
            try: i = int(self.headers.get("X-MI-I") or "")
            except ValueError: raise No("format")
            if not t["mu"].acquire(timeout=30): raise No("busy", 429, False)
            try:
                if i < t["next"]: self.body(n); return {"next": t["next"]}                      # 手機沒收到回覆、又送一次同一塊
                if i > t["next"] or n != min(CHUNK, t["size"] - i * CHUNK) or n <= 0: raise No("format")
                b = self.body(n)
                if i == 0: t["I"] = looklog(b) if t["name"].endswith(".txt") else look(b, t["size"], t["name"], ver_ok)
                with open(t["p"], "ab") as f: f.write(b)
                t["next"] += 1; return {"next": t["next"]}
            except No: drop(k); raise
            except OSError:
                try:
                    with open(t["p"], "ab") as f: f.truncate(t["next"] * CHUNK)
                except OSError: pass
                raise
            finally: t["mu"].release()
        def p_done(self, ip, n):
            self.body(n); k = self.headers.get("X-MI-Id")
            if fin.get(k) == ip: return {}                                                               # 已經收好、只是手機沒收到回覆
            t = self.mine(ip)
            if not t["I"] or os.path.getsize(t["p"]) != t["size"]: drop(k); raise No("format")
            try: d = 0 if t["name"].endswith(".txt") else probe(t["p"], t["I"])
            except No: drop(k); raise
            day = os.path.join(box, time.strftime("%Y%m%d")); os.makedirs(day, mode=0o700, exist_ok=True); nm = "%s_%s_%s" % (time.strftime("%H%M%S"), k[:8], t["name"])
            os.chmod(t["p"], 0o600); os.replace(t["p"], os.path.join(day, nm)); fin[k] = ip; T.pop(k, None)
            if t["I"]["shots"]:
                with lock, open(os.path.join(box, "consent.csv"), "a", encoding="utf-8") as f: f.write("%s,%s,%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), t["agree"], nm))
            log("收好", nm, "%.1f MB" % (t["size"] / MB), "%d 桿" % len(t["I"]["shots"]), "%.0f 秒" % d); return {}
    class S(ThreadingHTTPServer): daemon_threads = True; block_on_close = False
    s = S(("127.0.0.1", a.port), H)
    def watch():
        while True:
            time.sleep(min(30, max(0.2, a.hours * 900))); now = time.time()
            with lock:
                for k in [k for k, t in T.items() if now - t["at"] > IDLE]: drop(k)
            if now > end and now - busy[0] > min(120, a.hours * 3600): log("時間到，自己關掉"); s.shutdown(); return
    threading.Thread(target=watch, daemon=True).start(); log("開了", "到", time.strftime("%H:%M", time.localtime(end)))
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try: s.serve_forever()
    except KeyboardInterrupt: log("關掉")
    with lock:
        for k in list(T): drop(k)

if __name__ == "__main__": main()
