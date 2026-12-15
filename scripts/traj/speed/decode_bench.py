"""解碼那一段的量測：python3 scripts/traj/speed/decode_bench.py 影片.mp4 擊球秒數 [--cpu 4] [--port 8791]
自己開一個只給這次用的 http.server（放 decode_bench.html、clip.js 和影片的連結），跑完關掉。影片要是 H.264（headless Chromium 解不了 HEVC）。"""
import asyncio, json, os, sys, subprocess, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0, os.path.join(R, "scripts/ball_model"))
from local_server import browser_channel
from playwright.async_api import async_playwright
async def main():
    a = sys.argv; f = os.path.abspath(a[1]); hit = float(a[2]); port = int(a[a.index("--port") + 1]) if "--port" in a else 8791; d = tempfile.mkdtemp()
    for src, dst in ((os.path.join(R, "scripts/traj/speed/decode_bench.html"), "b.html"), (os.path.join(R, "src/web/swing/clip.js"), "clip.js"), (f, "v.mp4")): os.symlink(src, os.path.join(d, dst))
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(channel=browser_channel()); pg = await b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            if "--cpu" in a: cdp = await pg.context.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": float(a[a.index("--cpu") + 1])})
            await pg.goto("http://127.0.0.1:%d/b.html" % port); r = await pg.evaluate("([h]) => bench('v.mp4', h, {})", [hit]); await b.close()
            for k in ("main", "worker"):
                x = r.get(k) or {}; print("【%s】" % ("主執行緒" if k == "main" else "Worker"), "離前一個關鍵格 %s 格" % x.get("keyGap") if "rows" in x else x)
                for row in x.get("rows", []): print("  ", json.dumps(row, ensure_ascii=False))
            if errs: print("errors", errs)
    finally:
        srv.terminate()
asyncio.run(main())
