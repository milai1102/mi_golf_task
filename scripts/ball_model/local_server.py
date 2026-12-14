"""測試用的本機網頁伺服器：程式開始時在 repo 根目錄開 http://localhost:8765，結束時自己關掉。
不用另外在背景開 `python3 -m http.server`，跑完也不會留下沒人管的程式（使用者 2026-12-14）。
8765 已經有人開著（例如另一份網站）就直接用那一個，不另外開。

用法：
    from local_server import serve
    with serve():
        ...  # 用 http://localhost:8765/reports/swing.html
"""
import contextlib, functools, http.server, os, shutil, socket, threading

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PORT = 8765


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class _Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):  # 瀏覽器中途斷線（換影片、關頁）不印錯誤
        pass


@contextlib.contextmanager
def serve(port=PORT, root=ROOT):
    with socket.socket() as s:
        busy = s.connect_ex(("127.0.0.1", port)) == 0
    if busy:
        yield
        return
    srv = _Server(("127.0.0.1", port), functools.partial(_Quiet, directory=root))
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        yield
    finally:
        srv.shutdown()
        srv.server_close()


def browser_channel():
    """用哪一個瀏覽器：有裝 Google Chrome 就用它（Playwright 內建的開源 Chromium 不能播 H.264，測試集的影片會「打不開」）；
    環境變數 SWING_CHANNEL 可以指定（空字串＝內建的 Chromium）"""
    ch = os.environ.get("SWING_CHANNEL")
    if ch is not None:
        return ch or None
    return "chrome" if shutil.which("google-chrome") else None
