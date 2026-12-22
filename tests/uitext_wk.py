"""tests/uitext.py 的 ①（每一個字串 × 每一種訊息容器）在 WebKit 引擎跑一次：iPhone 是 WebKit，斷行規則和 Chromium 不一樣（例如 word-break: keep-all 在 WebKit 只在空白換行）。
    [UI_BASE=http://127.0.0.1:埠/reports/] [UI_BWPORT=9004] /usr/bin/python3 tests/uitext_wk.py [寬度]
不用另外裝東西：用系統裡的 WebKitGTK 4.1（Ubuntu 桌面內建）＋ broadwayd（GTK 的虛擬螢幕）；沒有就寫「跳過」。"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitext import CHECK, BASE, strings
W = int(sys.argv[1]) if len(sys.argv) > 1 else 360
bw = subprocess.Popen(["broadwayd", "--address", "127.0.0.1", "--port", os.environ.get("UI_BWPORT", "8085"), ":9"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
os.environ.update(GDK_BACKEND="broadway", BROADWAY_DISPLAY=":9", WEBKIT_DISABLE_COMPOSITING_MODE="1", WEBKIT_DISABLE_DMABUF_RENDERER="1")
bad = 0; __import__("atexit").register(bw.terminate)
try:
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("WebKit2", "4.1")
    from gi.repository import Gtk, WebKit2, GLib
except Exception as e:
    print("跳過：這台電腦沒有 WebKitGTK（%s）" % e); bw.terminate(); sys.exit(0)
print("WebKitGTK %d.%d.%d" % (WebKit2.get_major_version(), WebKit2.get_minor_version(), WebKit2.get_micro_version()))
Gtk.Settings.get_default().set_property("gtk-xft-dpi", 96 * 1024)   # broadway 沒有 DPI，網頁的寬度會變成負的
win = Gtk.Window(); win.set_default_size(W, 760); v = WebKit2.WebView.new_with_context(WebKit2.WebContext.new_ephemeral()); v.set_size_request(W, 760); win.add(v); win.show_all()
S = json.dumps(list(strings()), ensure_ascii=False); todo = [("swing", "swing.html"), ("caddie", "caddie.html"), ("about", "about.html")]
def nxt():
    if not todo: Gtk.main_quit()
    else: v.load_uri(BASE + todo[0][1])
    return False
def got(x, r):
    global bad
    pg = todo.pop(0)[0]
    try:
        o = json.loads(x.evaluate_javascript_finish(r).to_string()); ok = not o["out"] and o["n"] > 0; print(("ok   " if ok else "FAIL ") + f"{pg}：{o['n']} 次、寬 {o['w']}", "" if ok else str(o["out"][:12])[:2500] + " 共 %d" % len(o["out"])); bad += not ok
    except Exception as e: print("FAIL", pg, e); bad += 1
    nxt()
def run(): v.evaluate_javascript(CHECK + ";(()=>{const r=UIT.sweep('%s',%s);r.w=innerWidth;return JSON.stringify(r)})()" % (todo[0][0], S), -1, None, None, None, got); return False
v.connect("load-changed", lambda x, e: GLib.timeout_add(3000, run) if e == WebKit2.LoadEvent.FINISHED else None)
def late():
    global bad
    print("FAIL 逾時"); bad += 1; Gtk.main_quit()
GLib.timeout_add_seconds(180, late); nxt()
try: Gtk.main()
finally: bw.terminate()
print("全部通過" if not bad else "沒過：%d 項" % bad); sys.exit(1 if bad else 0)
