"""「傳給作者」的收件程式（scripts/sendup/server.py）：該收的收、不該收的當場刪掉。不用瀏覽器，約 20 秒。
    python3 tests/sendup_server.py [App 存出來的「只有揮桿」影片.mp4]     # 沒給影片就用 ffmpeg 做一段
檢查：別的網站、別的網址、GET 都不收；版號不對、檔名不對、太大在收影片之前就退；檔名對內容不對（隨便的 MP4、文字、少一桿、尾巴多東西）第一塊就刪；
假的影片內容收完刪；收好的一字不差；重送同一塊沒關係；一直被退的先擋；時間到自己關、沒有同意不收、影片留著、過期的除錯紀錄清掉；收件資料夾沒有留下半個檔。"""
import sys, os, re, json, base64, atexit, time, struct, shutil, tempfile, subprocess, http.client, glob
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); SV = os.path.join(R, "scripts", "sendup", "server.py"); OR = "https://me.github.io"; W = tempfile.mkdtemp(); fails = []
def check(n, c, x=""):
    print(("  OK  " if c else "  XX  ") + n + ("" if c else f"  → {x}")); fails.append(n) if not c else None
box = lambda t, d: struct.pack(">I4s", len(d) + 8, t) + d
def make(I, k="2桿", src=None, tail=b""):
    """ffmpeg 做的影片（ftyp、moov、mdat），moov 裡加 udta/MIsw；換過檔頭長度，stco 跟著挪"""
    if src is None:
        p = os.path.join(W, "a.mp4")
        if not os.path.exists(p): subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=14", "-c:v", "libx264", "-b:v", "6M", "-pix_fmt", "yuv420p", "-movflags", "+faststart", p], check=True)
        src = open(p, "rb").read()
    o, q = {}, 0
    while q + 8 <= len(src): s, t = struct.unpack(">I4s", src[q:q + 8]); o.setdefault(t, src[q:q + s]); q += s
    add = box(b"udta", box(b"MIsw", json.dumps(I).encode())) if I is not None else b""; mv = bytearray(box(b"moov", o[b"moov"][8:] + add)); old = src.index(b"mdat") - 4; new = len(o[b"ftyp"]) + len(mv); j = mv.index(b"stco"); n = struct.unpack(">I", mv[j + 8:j + 12])[0]
    for i in range(n): a = j + 12 + 4 * i; mv[a:a + 4] = struct.pack(">I", struct.unpack(">I", mv[a:a + 4])[0] - old + new)
    return bytes(o[b"ftyp"] + mv + o[b"mdat"]) + tail
info = lambda n=2, **k: dict({"v": 1, "segs": [], "app": "mi_golf_task", "ver": "v900", "raw": False, "shots": [{"n": i + 1, "t0": i * 6, "t1": i * 6 + 5} for i in range(n)]}, **k)
class Srv:
    port = 18530; agree = "2026-12-30"
    def __init__(s, hours=1, keep=7, box_=None):
        Srv.port += 1; s.p = Srv.port; s.box = box_ or tempfile.mkdtemp(dir=W); s.v = os.path.join(W, "V"); open(s.v, "w").write("900"); os.utime(s.v, (time.time() - 9999,) * 2)
        s.x = subprocess.Popen(["/usr/bin/python3", SV, s.box, "--origin", OR, "--port", str(s.p), "--ver-file", s.v, "--hours", str(hours), "--keep", str(keep)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        atexit.register(s.x.kill)
        for _ in range(50):
            try: s.req("hi", ip="0"); break
            except OSError: time.sleep(0.1)
    def req(s, op, body=b"", ip="1", m="POST", org=OR, ver="900", **h):
        c = http.client.HTTPConnection("127.0.0.1", s.p, timeout=40); H = {"CF-Connecting-IP": ip, "X-MI-Ver": ver, **({"Origin": org} if org else {}), **{"X-MI-" + k: str(v) for k, v in h.items()}}
        c.request(m, op if op.startswith("/") else "/app/" + op, body, H); r = c.getresponse(); b = r.read(); c.close()
        try: return r.status, json.loads(b), r
        except ValueError: return r.status, {}, r
    def up(s, name, d, ip="1", **k):
        c, o, _ = s.req("start", json.dumps({"name": name, "size": len(d), "agree": s.agree}), ip, **k)
        if c != 200: return "start:" + o.get("why", "?")
        for i in range((len(d) + o["chunk"] - 1) // o["chunk"]):
            c, q, _ = s.req("chunk", d[i * o["chunk"]:(i + 1) * o["chunk"]], ip, Id=o["id"], I=i, **k)
            if c != 200: return "chunk%d:" % i + q.get("why", "?")
        c, q, _ = s.req("done", b"", ip, Id=o["id"], **k); return "ok" if c == 200 else "done:" + q.get("why", "?")
    def files(s): return [f for f in glob.glob(s.box + "/**", recursive=True) if os.path.isfile(f) and not f.endswith("consent.csv")]
    def end(s): s.x.terminate(); s.x.wait(10)
S = Srv(); N = "swing_20261230_1709_2桿_z70.mp4"; G = make(info()); LOG = "mi_golf 除錯紀錄\n2026-12-30 v900\n---\n好\n".encode()
check("開著：問一聲就回", S.req("hi")[0] == 200)
check("別的網站、沒有來源、GET、別的網址：都是 404，也不給跨網站的許可", all(x[0] == 404 and not x[2].getheader("Access-Control-Allow-Origin") for x in (S.req("hi", org="https://evil.github.io"), S.req("hi", org=None))) and S.req("hi", m="GET")[0] == 404 and S.req("/")[0] == 404 and S.req("/app/../x")[0] == 404)
check("版號不一樣：說要更新", S.req("hi", ver="899")[1].get("why") == "ver" and S.req("hi", ver="")[1].get("why") == "ver")
for i, (t, nm) in enumerate([("亂取的檔名", "IMG_1234.mov"), ("路徑", "../swing_20261230_1709_2桿.mp4"), ("別種檔", "swing_20261230_1709_2桿.html"), ("執行檔接在後面", N + ".sh"), ("整段的錄影", "swing_20261230_1709_原始_z70.mp4")]): check("收之前就退：" + t, S.up(nm, G, ip="n%d" % i) == "start:format", S.up(nm, G, ip="n%d" % i))
check("收之前就退：太大", S.req("start", json.dumps({"name": N, "size": 700 << 20, "agree": Srv.agree}), "big")[1].get("why") == "big")
S.agree = None; r = S.up(N, G, ip="ag"); S.agree = "1999"; r2 = S.up(N, G, ip="ag"); S.agree = Srv.agree; check("沒有同意、同意的不是現在這一版：不收", r == r2 == "start:ver", (r, r2))
check("收之前就退：大小亂寫", all(S.req("start", b, "sz%d" % i)[1].get("why") == "format" for i, b in enumerate([b"x", b"[]", json.dumps({"name": N, "size": "9"}), json.dumps({"name": 3, "size": 99999}), json.dumps({"name": N, "size": -1})])))
bad = [("一般的 MP4（沒有 App 的記號）", N, make(None), "mark"), ("不是影片", N, b"hello" * 20000, "format"), ("檔名寫 3 桿、裡面 2 桿", "swing_20261230_1709_3桿.mp4", G, "mark"), ("別的 App 的記號", N, make(info(app="x")), "mark"), ("尾巴接了別的東西", N, make(info(), tail=b"PK" * 5000), "format"), ("檔名說剪好、裡面是整段的錄影", N, make(info(raw=True)), "mark"), ("裡面的版號不一樣", N, make(info(ver="v1")), "ver"), ("時間亂寫", N, make(info(shots=[{"t0": 5, "t1": 1}, {"t0": "a", "t1": 2}])), "mark")]
for i, (t, nm, d, w) in enumerate(bad): r = S.up(nm, d, ip="b%d" % i); check("第一塊就退、刪掉：" + t, r == "chunk0:" + w and not S.files(), (r, S.files()))
junk = bytearray(G); a = junk.index(b"mdat") + 4; junk[a:] = os.urandom(len(junk) - a); junk2 = make(info(3, shots=[{"t0": 0, "t1": 5}, {"t0": 50, "t1": 55}]))
r = S.up(N, bytes(junk), ip="v0"); check("收完再看：檔頭對、畫面是亂碼，刪掉", r == "done:video" and not S.files(), (r, S.files()))
r = S.up(N, junk2, ip="v1"); check("收完再看：每一桿的時間超出影片，刪掉", r == "done:video" and not S.files(), (r, S.files()))
check("紀錄：不是我們的文字、夾了二進位，刪掉", S.up("log_20261230_1700.txt", b"#!/bin/sh\n" * 20, ip="l1") == "chunk0:format" and S.up("log_20261230_1700.txt", LOG + b"\0\1", ip="l2") == "chunk0:format" and not S.files(), S.files())
r = S.up(N, G, ip="ok"); f = S.files(); check("真的 App 影片（%.1f MB）：收好，一字不差、只有自己看得到" % (len(G) / 1e6), r == "ok" and len(f) == 1 and open(f[0], "rb").read() == G and os.stat(f[0]).st_mode & 0o77 == 0, (r, f))
check("除錯紀錄：收好", S.up("log_20261230_1700.txt", LOG, ip="ok") == "ok" and len(S.files()) == 2)
if len(sys.argv) > 1:
    d = open(sys.argv[1], "rb").read(); i = d.index(b"MIsw"); I = json.loads(d[i + 4:i - 4 + struct.unpack(">I", d[i - 4:i])[0]]); open(S.v, "w").write(I["ver"][1:]); os.utime(S.v, (time.time() - 9999,) * 2)
    r = S.up("swing_20261229_1709_%d桿_z70.mp4" % len(I["shots"]), d, ip="real", ver=I["ver"][1:]); check("手機真的剪出來的影片（%.0f MB）：收好" % (len(d) / 1e6), r == "ok", r); open(S.v, "w").write("900"); os.utime(S.v, (time.time() - 9999,) * 2)
n0 = len(S.files()); c, o, _ = S.req("start", json.dumps({"name": N, "size": len(G), "agree": Srv.agree}), "re"); C = o["chunk"]; h = {"Id": o["id"]}
a = [S.req("chunk", G[:C], "re", I=0, **h)[0], S.req("chunk", G[:C], "re", I=0, **h)[1].get("next")]; x = S.req("chunk", G[C:2 * C], "other", I=1, **h)[1].get("why"); [S.req("chunk", G[i * C:(i + 1) * C], "re", I=i, **h) for i in range(1, (len(G) + C - 1) // C)]; b = S.req("done", b"", "re", **h)[0]; b2 = S.req("done", b"", "re", **h)[0]
check("斷線重送同一塊：不會重複；別人拿到編號也接不上", a == [200, 1] and x == "gone" and b == b2 == 200 and len(S.files()) == n0 + 1, (a, x, b))
S.req("start", json.dumps({"name": N, "size": len(G), "agree": Srv.agree}), "st"); S.req("start", json.dumps({"name": N, "size": len(G), "agree": Srv.agree}), "st"); check("同一段重傳：上次傳到一半的刪掉", len(glob.glob(S.box + "/.in/*.part")) == 1)
r = [S.up("x.mp4", G, ip="spam") for _ in range(8)]; check("一直被退：先擋一小時，別人不受影響", r[5] == "start:format" and r[7] == "start:block" and S.req("hi", ip="ok")[0] == 200, r)
c, o, _ = S.req("start", json.dumps({"name": N, "size": len(G), "agree": Srv.agree}), "kill"); S.end(); k = S.files(); check("關掉：傳到一半的刪掉、收好的留著", not [p for p in k if p.endswith(".part")] and len(k) == n0 + 1, k)
for p in k: os.utime(p, (time.time() - 8 * 86400,) * 2)
keepme = os.path.join(S.box, "別的.txt"); open(keepme, "w").write("x"); os.utime(keepme, (1, 1)); subprocess.run(["/usr/bin/python3", SV, S.box, "--clean", "--keep", "7"], check=True, stdout=subprocess.DEVNULL); L = S.files(); check("過 7 天：影片留著、除錯紀錄清掉、不是它收的不動", keepme in L and not [p for p in L if "_log_" in p] and len([p for p in L if p.endswith(".mp4")]) == len([p for p in k if p.endswith(".mp4")]), L); cs = open(os.path.join(S.box, "consent.csv"), encoding="utf-8").read().splitlines(); check("每一段都記了照哪一版同意的", len(cs) == len([p for p in k if p.endswith(".mp4")]) and all(",2026-12-30," in x for x in cs), cs)
import io; from PIL import Image
S3 = Srv(); b_ = io.BytesIO(); Image.new("RGB", (800, 1600), (9, 99, 9)).save(b_, "JPEG"); JP = b_.getvalue(); E = lambda x: base64.b64encode(x).decode(); NT = lambda **k: json.dumps(dict({"id": "a" * 32, "t": 1, "ver": "880", "text": "第 7 洞\n怪怪的", "log": LOG.decode(), "imgs": [E(JP)]}, **k)); why = lambda b, ip: S3.req("note", b, ip, ver="880")[1].get("why")
r = S3.req("note", NT(), "n", ver="880")[0]; f = sorted(S3.files()); q = json.load(open([x for x in f if x.endswith("_note.json")][0])); check("回報問題：舊版的 App 也收，字、圖一樣，只有自己看得到", r == 200 and len(f) == 3 and q["text"] == "第 7 洞\n怪怪的" and open([x for x in f if x.endswith(".jpg")][0], "rb").read() == JP and all(os.stat(x).st_mode & 0o77 == 0 for x in f), (r, f))
S3.end(); S3 = Srv(box_=S3.box); check("回報問題：同一則再送一次、收件重開過，都不會多一份", S3.req("note", NT(), "n", ver="880")[0] == 200 and len(S3.files()) == 3)
for i, (t, b) in enumerate([("不是 JSON", b"hello"), ("沒有字也沒有圖", NT(text=" ", imgs=[])), ("太長", NT(text="字" * 5000)), ("四張圖", NT(imgs=[E(JP)] * 4)), ("圖不是 JPEG", NT(imgs=[E(b"<script>" * 99)])), ("JPEG 只有開頭", NT(imgs=[E(b"\xff\xd8\xff\xe0")])), ("編號夾了路徑", NT(id="../" * 10 + "aa")), ("多了別的欄位", NT(path="/etc")), ("紀錄不是我們的", NT(log="#!/bin/sh"))]): r = why(b, "x%d" % i); check("回報問題不收：" + t, r == "format" and len(S3.files()) == 3, r)
BK = json.dumps({"app": "mi-golf-backup", "keys": {"mi-hist": "{}"}}); r = S3.req("note", NT(id="c" * 32, text="", imgs=[], log="", bak=BK, vids=2), "n", ver="880")[0]; f = [x for x in S3.files() if "_backup.json" in x]; check("回報問題：只附成績和桿弟也收，一字不差；記著接下來有幾段影片", r == 200 and len(f) == 1 and open(f[0]).read() == BK and json.load(open(f[0].replace("backup.json", "note.json")))["vids"] == 2, (r, f)); k3 = len(S3.files())
for i, (t, b) in enumerate([("不是備份檔", NT(bak="{}")), ("備份檔不是 JSON", NT(bak="<html>")), ("備份檔太大", NT(bak=json.dumps({"app": "mi-golf-backup", "keys": {"a": "x" * (9 << 20)}}))), ("影片幾段亂寫", NT(vids="9")), ("什麼都沒有", NT(text="", imgs=[], vids=0))]): r = why(b, "y%d" % i); check("回報問題不收：" + t, r == "format" and len(S3.files()) == k3, r)
check("回報問題：別的網站 404", S3.req("note", NT(), "e", org="https://evil.github.io")[0] == 404)
r = [S3.req("note", NT(id=("%08x" % (i + 1)) * 4, imgs=[], log=""), "many", ver="880")[1].get("why") for i in range(31)]; check("回報問題：一個來源一天 30 則", r[29] is None and r[30] == "today", r[28:]); check("回報問題：影片那幾個口還是要同一版", S3.req("hi", ver="880")[1].get("why") == "ver"); S3.end()
# 使用者 2026-12-31：同時只收幾個人、一週就刪、收好的馬上搬出格子
S4 = Srv(); st = lambda ip: S4.req("start", json.dumps({"name": N, "size": len(G), "agree": Srv.agree}), ip); r = [st("p%d" % i)[1] for i in range(5)]; check("同時傳影片的最多 3 個人，第 4 個請他等一下；自己再傳一次不算新的人", [x.get("why") for x in r] == [None, None, None, "many", "many"] and st("p1")[0] == 200, r)
check("回報問題不用排", S4.req("note", NT(id="d" * 32), "p9", ver="880")[0] == 200); check("收好的不留在格子裡，只剩沒傳完的", all(x.endswith(".part") for x in os.listdir(S4.box + "/.in")), os.listdir(S4.box + "/.in")); S4.end(); check("關掉：格子清空", os.listdir(S4.box + "/.in") == [])
v = os.path.join(S4.box, "20200101"); os.makedirs(v); [open(os.path.join(v, x), "w").close() for x in ("010101_aaaaaaaa_note.json", "010101_aaaaaaaa_note_1.jpg", "010101_aaaaaaaa_backup.json", "010101_aaaaaaaa_log_note.txt", "010101_bbbbbbbb_" + N, "我自己放的.json")]
[os.utime(p, (time.time() - d * 86400,) * 2) for p, d in [(os.path.join(v, x), 6.9) for x in os.listdir(v)]]; cl = lambda: (subprocess.run(["/usr/bin/python3", SV, S4.box, "--clean"], check=True, stdout=subprocess.DEVNULL), sorted(os.listdir(v)))[1]; r0 = len(cl()); [os.utime(os.path.join(v, x), (time.time() - 7.1 * 86400,) * 2) for x in os.listdir(v)]; r1 = cl(); check("字、圖、成績和桿弟、除錯紀錄滿一週就刪；影片和不是它收的不動", r0 == 6 and r1 == ["010101_bbbbbbbb_" + N, "我自己放的.json"], (r0, r1))
S2 = Srv(hours=0.0008); t0 = time.time()
try: S2.x.wait(20)
except subprocess.TimeoutExpired: pass
check("時間到：自己關掉", S2.x.poll() is not None, time.time() - t0); S2.end()
shutil.rmtree(W); print("全部通過" if not fails else "BAD %d：%s" % (len(fails), fails)); sys.exit(bool(fails))
