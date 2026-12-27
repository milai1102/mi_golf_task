"""重新壓縮＋印字的原型在無頭 Chrome 裡跑一次：python3 scripts/swing_who/reenc_run.py 輸出.mp4 'JSON' [--mbps 16] [--scale 1] [--port 9481] [--webkit]
JSON＝[{"file": 原檔, "t0": 秒, "t1": 秒, "text": ["八里 第 5 洞", "2026/12/27 08:17"]}, …]。輸出邊編邊寫進瀏覽器的 OPFS（Worker＋createSyncAccessHandle），做完再拿出來檢查。"""
import json, os, re, sys, threading, http.server, time
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
rd = lambda p: open(os.path.join(ROOT, p), encoding="utf8").read()
clip = rd("src/web/swing/clip.js").replace("track = head => {", 'SWING.mp4Tracks = head => { const top = tree(head, 0, head.length), moov = top.find(n => n.t === "moov"), mvhd = kid(moov, "mvhd"), MV = R(mvhd.raw), mts = mvhd.raw[0] === 1 ? MV.u32(20) : MV.u32(12); return moov.kids.filter(k => k.t === "trak").map(t => { const S = samples(t); return S && { S, stsd: kid(kid(kid(kid(t, "mdia"), "minf"), "stbl"), "stsd").raw, pres: i => (S.dts[i] + S.cto[i] - S.mt) / S.ts + (S.emptyMv || 0) / mts }; }).filter(Boolean); };\n    track = head => {', 1)
dec = rd("src/web/swing/decode.js"); codec = dec[dec.index("const codecOf"):dec.index("const poseFrame")]
WK = """onmessage = async e => { const m = e.data; try { if (m.op === "open") { const d = await navigator.storage.getDirectory(), f = await d.getFileHandle(m.name, { create: true }); self.h = await f.createSyncAccessHandle(); self.h.truncate(0); } else if (m.op === "w") { self.h.write(new Uint8Array(m.b), { at: m.at }); } else { self.h.flush(); self.h.close(); } postMessage({ id: m.id }); } catch (x) { postMessage({ id: m.id, err: String(x) }); } };"""
PAGE = """<!doctype html><meta charset=utf8><input type=file id=f multiple><script>const SWING = {}; (() => { %s })(); %s
%s
const moov = async f => { let p = 0; for (;;) { const b = new DataView(await f.slice(p, p + 16).arrayBuffer()); if (b.byteLength < 8) return null; let s = b.getUint32(0); const t = String.fromCharCode(b.getUint8(4), b.getUint8(5), b.getUint8(6), b.getUint8(7)); if (s === 1) s = b.getUint32(8) * 4294967296 + b.getUint32(12); if (t === "moov") return new Uint8Array(await f.slice(p, p + s).arrayBuffer()); p += s; } };
const OP = new Map(), open = async f => { if (OP.has(f)) return OP.get(f); const h = await moov(f), T = SWING.mp4Track(h), S = T.S; T.conf = { codec: codecOf(T.cfg), description: T.cfg.raw, optimizeForLatency: true }; T.P = Array.from({ length: S.N }, (_, i) => T.pres(i)); T.ord = T.P.map((_, i) => i).sort((a, b) => T.P[a] - T.P[b]); const au = SWING.mp4Tracks(h).find(x => x.S.type === "soun"); OP.set(f, { T, au }); return OP.get(f); };
const go = async (parts, opt) => { const w = new Worker(URL.createObjectURL(new Blob([`%s`]))), wait = new Map(); let id = 0, busy = 0, mx = 0; w.onmessage = e => { const r = wait.get(e.data.id); wait.delete(e.data.id); e.data.err ? r[1](new Error(e.data.err)) : r[0](); }; const call = (m, tr) => new Promise((a, b) => { m.id = ++id; wait.set(id, [a, b]); w.postMessage(m, tr || []); });
  await call({ op: "open", name: "out.mp4" }); const sink = { write: async (b, at) => { const c = b.byteOffset === 0 && b.byteLength === b.buffer.byteLength ? b : b.slice(); await call({ op: "w", b: c.buffer, at }, [c.buffer]); } };
  const F = [...document.getElementById("f").files]; const r = await REENC.run(parts.map(p => ({ ...p, file: F.find(f => f.name === p.name) })), { sink, mbps: opt.mbps, scale: opt.scale, open }); await call({ op: "close" }); if (r.ok) { const d = await navigator.storage.getDirectory(), f = await (await d.getFileHandle("out.mp4")).getFile(); window.OUT = f; r.size = f.size; } return r; };
</script>""" % (clip, codec, rd("scripts/swing_who/reenc.js"), WK.replace("\\", "\\\\"))
if __name__ == "__main__":
    out, parts = sys.argv[1], json.loads(sys.argv[2]); port = int(arg("--port", 9481))
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self): b = PAGE.encode(); self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b)
        def do_POST(self):
            n = int(self.headers["Content-Length"]); f = open(out, "wb")
            while n: b = self.rfile.read(min(n, 1 << 20)); f.write(b); n -= len(b)
            f.close(); self.send_response(200); self.end_headers()
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.webkit.launch() if "--webkit" in sys.argv else p.chromium.launch(channel="chrome", args=["--enable-precise-memory-info"])
        pg = b.new_page(); pg.on("console", lambda m: print("[頁]", m.text[:300])); pg.on("pageerror", lambda e: print("[錯]", str(e)[:300])); pg.goto("http://127.0.0.1:%d/" % port); fs = sorted({q["file"] for q in parts}); pg.set_input_files("#f", fs)
        print("支援", pg.evaluate("async () => ({ enc: 'VideoEncoder' in self, dec: 'VideoDecoder' in self, aenc: 'AudioEncoder' in self, pick: 'VideoEncoder' in self ? await REENC.pick(1080, 1920, 16e6, 30) : null })"))
        for q in parts: q["name"] = os.path.basename(q["file"])
        peak = [0]; stop = [False]
        def rss():   # 自己開的瀏覽器裡，網頁程序（renderer）的記憶體高點
            import subprocess
            while not stop[0]:
                T = [l.split(None, 3) for l in subprocess.run(["ps", "-eo", "pid,ppid,rss,args"], capture_output=True, text=True).stdout.splitlines()[1:]]; kids, mine = {}, {os.getpid()}
                for q in T: kids.setdefault(int(q[1]), []).append(q)
                st = [os.getpid()]
                while st:
                    for q in kids.get(st.pop(), []): st.append(int(q[0])); peak[0] = max(peak[0], int(q[2])) if "--type=renderer" in q[3] else peak[0]
                if base[0] is None: base[0] = peak[0]
                time.sleep(0.3)
        base = [None]; threading.Thread(target=rss, daemon=True).start(); time.sleep(0.8)
        r = pg.evaluate("([p, o]) => go(p, o)", [parts, dict(mbps=float(arg("--mbps", 16)), scale=float(arg("--scale", 1)))]); print(json.dumps(r, ensure_ascii=False))
        if r.get("ok"): pg.evaluate("() => fetch('/out', { method: 'POST', body: OUT }).then(r => r.status)"); print("寫出", out, os.path.getsize(out), "MB/秒", round(os.path.getsize(out) / 1e6 / r["secs"], 2), "倍速", round(r["secs"] / (r["total"] / 1000), 2))
        stop[0] = True; print("網頁程序記憶體：開始", (base[0] or 0) // 1024, "MB、高點", peak[0] // 1024, "MB"); b.close()
    srv.shutdown()
