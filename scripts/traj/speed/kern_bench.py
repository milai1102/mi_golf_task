"""找候選點的核心在瀏覽器裡多快：python3 scripts/traj/speed/kern_bench.py 倒出來的一桿資料夾 [--cpu 4] [--port 8792] [--reps 7]
（資料夾＝scripts/traj/dump_web.py 的輸出，有 g.bin、meta.json）。自己開一個臨時的 http.server，跑完關掉。"""
import asyncio, json, os, sys, subprocess, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0, os.path.join(R, "scripts/ball_model"))
from local_server import browser_channel
from playwright.async_api import async_playwright
async def main():
    a = sys.argv; dd = os.path.abspath(a[1]); m = json.load(open(os.path.join(dd, "meta.json"))); port = int(a[a.index("--port") + 1]) if "--port" in a else 8792; d = tempfile.mkdtemp()
    for src, dst in ((os.path.join(R, "scripts/traj/speed/kern_bench.html"), "b.html"), (os.path.join(R, "src/web/swing/traj.js"), "traj.js"), (os.path.join(R, "scripts/traj/speed/wasm/kern.wasm"), "kern.wasm"), (os.path.join(dd, "g.bin"), "g.bin")): os.symlink(src, os.path.join(d, dst))
    srv = subprocess.Popen([sys.executable, os.path.join(R, "scripts/traj/speed/range_server.py"), str(port), d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(channel=browser_channel()); pg = await b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            if "--cpu" in a: cdp = await pg.context.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": float(a[a.index("--cpu") + 1])})
            first = max(0, next(i for i, t in enumerate(m["ts"]) if t > 0.15) - 7)
            await pg.goto("http://127.0.0.1:%d/b.html" % port); r = await pg.evaluate("o => bench(o)", dict(W=m["W"], H=m["H"], first=first, reps=int(a[a.index("--reps") + 1]) if "--reps" in a else 7)); await b.close()
            print("SIMD 支援", r.get("simd"))
            for k in ("main", "worker"): print("【%s】" % ("主執行緒" if k == "main" else "Worker"), json.dumps(r.get(k), ensure_ascii=False))
            if errs: print("errors", errs)
    finally:
        srv.terminate()
asyncio.run(main())
