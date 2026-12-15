"""只給量測用的小伺服器：python3 range_server.py 埠 資料夾。和 http.server 一樣，多支援 Range（g.bin 很大，只抓其中 15 格）。只聽 127.0.0.1。"""
import http.server, os, sys
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        r = self.headers.get("Range")
        if not r: return super().do_GET()
        p = self.translate_path(self.path)
        try: size = os.path.getsize(p); a, b = r.split("=")[1].split("-"); a = int(a); b = min(size - 1, int(b) if b else size - 1)
        except Exception: return self.send_error(416)
        self.send_response(206); self.send_header("Content-Type", "application/octet-stream"); self.send_header("Content-Range", "bytes %d-%d/%d" % (a, b, size)); self.send_header("Content-Length", str(b - a + 1)); self.end_headers()
        with open(p, "rb") as f: f.seek(a); self.wfile.write(f.read(b - a + 1))
    def log_message(self, *a): pass
os.chdir(sys.argv[2]); http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
