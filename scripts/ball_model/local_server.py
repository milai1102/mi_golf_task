"""測試用的本機網頁伺服器：程式開始時在 repo 根目錄開 http://localhost:8765，結束時自己關掉。
不用另外在背景開 `python3 -m http.server`，跑完也不會留下沒人管的程式（使用者 2026-12-14）。
8765 已經有人開著、而且是同一份程式就直接用；是別的版本就停下來。環境變數 SWING_PORT 可以換埠。

用法：
    from local_server import serve
    with serve():
        ...  # 用 http://localhost:8765/reports/swing.html
"""
import contextlib, functools, http.server, os, shutil, socket, sys, threading, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PORT = int(os.environ.get("SWING_PORT", "8765"))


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
        # 已經開著的那一個不一定是這一份（2026-12-23：在 worktree 裡跑整組，用到的是主要那一份的舊程式，結果 113 段「完全一樣」）：影片頁不一樣就停下來
        try: same = urllib.request.urlopen(f"http://127.0.0.1:{port}/reports/swing.html", timeout=10).read() == open(os.path.join(root, "reports/swing.html"), "rb").read()
        except OSError: same = False
        if not same: sys.exit(f"{port} 開著的網站不是這一份程式（{root}）：設環境變數 SWING_PORT 換一個沒人用的埠再跑")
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
