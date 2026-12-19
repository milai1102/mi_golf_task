# 切頁籤的速度（使用者 2026-12-19）：從一頁點頁籤到下一頁「看得到內容」花多久。
# 環境變數：TS_WAIT（停在前一頁幾毫秒再點，預設 2500；預先抓頁籤要等 8000 以上）、TS_MAXAGE（快取秒數，預設 600；縮短才測得到過期）、TS_NOPF=1（假裝省流量模式，不預先抓＝改版前的行為）
# 用法：TS_PORT=8793 python3 tests/tabspeed.py [cold|warm] [cpu倍數=4] [net=4g|none]
# cold＝瀏覽器快取是空的；warm＝每一頁都先開過一次（快取在 max-age 內）。網路 4g＝1.6 Mbps／150 ms（CDP 的 Slow 4G 偏慢，這裡取 Fast 4G 9 Mbps／170 ms）。
import asyncio, json, os, sys, http.server, threading, functools
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cadlib import author
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("TS_PORT", "8793")); MODE = sys.argv[1] if len(sys.argv) > 1 else "warm"; CPU = float(sys.argv[2]) if len(sys.argv) > 2 else 4; NET = sys.argv[3] if len(sys.argv) > 3 else "4g"
class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self): self.send_header("Cache-Control", "max-age=" + os.environ.get("TS_MAXAGE", "600")); super().end_headers()
    def log_message(self, *a): pass
def serve():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=R)); threading.Thread(target=s.serve_forever, daemon=True).start()
READY = {"index.html": ".rcard", "caddie.html": "#cadmap, .cad-top, svg", "swing.html": ".sw-entry, .sw-main, button", "about.html": ".card, section"}
INIT = """(()=>{const t0=+sessionStorage.getItem('ts-t0')||0;window.__ts={t0,seen:{}};
const sel=%s[location.pathname.split('/').pop()]||'body';
const chk=()=>{if(!window.__ts.seen.ready&&document.querySelector(sel)){window.__ts.seen.ready=performance.timeOrigin+performance.now()}};
new MutationObserver(chk).observe(document,{childList:true,subtree:true});document.addEventListener('DOMContentLoaded',()=>{window.__ts.seen.dcl=performance.timeOrigin+performance.now();chk()});
window.addEventListener('load',()=>{window.__ts.seen.load=performance.timeOrigin+performance.now();chk()});
window.addEventListener('pagehide',e=>{sessionStorage.setItem('ts-bf',e.persisted?'1':'0')});
window.addEventListener('pageshow',e=>{window.__ts.persisted=e.persisted})})()""" % json.dumps({"index.html": ".rcard", "caddie.html": "#cadmap,.cad-top,svg", "swing.html": ".sw-entry,.sw-main,button", "about.html": ".card,section"})
async def hop(pg, frm, to):
    await pg.goto(f"http://127.0.0.1:{PORT}/reports/{frm}"); await pg.wait_for_timeout(int(os.environ.get("TS_WAIT", "2500")))
    link = pg.locator(f"a[href='{to}'], a[href^='{to}#']").first
    await pg.evaluate("()=>sessionStorage.setItem('ts-t0',String(performance.timeOrigin+performance.now()))")
    await link.click(); await pg.wait_for_function("()=>window.__ts&&window.__ts.seen.ready", timeout=60000); await pg.wait_for_timeout(300)
    d = await pg.evaluate("()=>{const t=window.__ts,n=performance.getEntriesByType('navigation')[0];return {ready:t.seen.ready-t.t0,dcl:(t.seen.dcl||NaN)-t.t0,load:(t.seen.load||NaN)-t.t0,resp:performance.timeOrigin+n.responseEnd-t.t0,bytes:n.transferSize,dom:n.domInteractive}}")
    return {k: (round(v) if v == v else -1) for k, v in d.items()}
async def main():
    serve()
    async with async_playwright() as p:
        b = await p.chromium.launch(); res = []
        for frm, to in [("caddie.html", "index.html"), ("caddie.html", "swing.html"), ("index.html", "caddie.html"), ("swing.html", "index.html"), ("about.html", "index.html")]:
            ctx = await b.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=3, is_mobile=True, has_touch=True)
            await author(ctx); await ctx.add_init_script(INIT)
            if os.environ.get("TS_NOPF"): await ctx.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
            pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            if MODE == "warm":
                for u in ("index.html", "caddie.html", "swing.html", "about.html"):
                    await pg.goto(f"http://127.0.0.1:{PORT}/reports/{u}"); await pg.wait_for_timeout(2500)
            cdp = await ctx.new_cdp_session(pg)
            if CPU > 1: await cdp.send("Emulation.setCPUThrottlingRate", {"rate": CPU})
            if NET == "4g": await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 170, "downloadThroughput": 9e6 / 8, "uploadThroughput": 1e6 / 8})
            d = await hop(pg, frm, to); d["errs"] = errs; res.append((f"{frm}→{to}", d)); await ctx.close()
        print(MODE, "cpu", CPU, "net", NET)
        for n, d in res: print(f"{n:24s} ready {d['ready']:6d} ms  (resp {d['resp']}, dcl {d['dcl']}, load {d['load']}, bytes {d['bytes']}) {d['errs']}")
asyncio.run(main())
