"""把瀏覽器實跑（tests/swing_traj.py --dbg --json 結果檔）每一桿的輸入倒成 node 可以重跑的畫格：<輸出>/<名稱>__<桿>/g.bin、bg.bin、meta.json（web: true）
用法：python scripts/traj/dump_web.py 結果檔.json 輸出資料夾 [--shots 2,3,5]
畫格用 ffmpeg 解同一個檔的亮度層（和網頁的做法一樣），時間照網頁記下來的；之後 node tests/traj_node.js 資料夾 就是照網頁同一套流程（SWING.traj.shot1／shot2）跑。"""
import sys, os, json, subprocess, numpy as np
a = sys.argv; J = json.load(open(a[1])); out = a[2]; only = [int(x) for x in a[a.index("--shots") + 1].split(",")] if "--shots" in a else None; f = J["file"]
LUT = np.clip(np.round((np.arange(256) - 16) * 255 / 219), 0, 255).astype(np.uint8)
for k, s in enumerate(J["shots"]):
    d = s.get("dbg")
    if not d or (only and k + 1 not in only): continue
    W, H, tabs = d["W"], d["H"], d["tabs"]; dt = float(np.median(np.diff(tabs))); t1 = d["hit0"] + 3.2; n = len(tabs) + max(0, int((t1 - tabs[-1]) / dt))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.4f" % (tabs[0] - dt * 0.4), "-i", f, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True).stdout
    fs = W * H * 3 // 2; n = len(raw) // fs; A = np.frombuffer(raw, np.uint8, n * fs).reshape(n, fs); G = LUT[A[:, :W * H]]
    name = os.path.basename(f)[:-4] + "__%d" % (k + 1); o = os.path.join(out, name); os.makedirs(o, exist_ok=True); G.tofile(os.path.join(o, "g.bin"))
    g0 = G[0].reshape(H, W); np.dstack([g0, g0, g0, np.full_like(g0, 255)]).tofile(os.path.join(o, "bg.bin"))
    tt = list(tabs) + [tabs[-1] + dt * (i + 1) for i in range(n - len(tabs))]
    m = dict(d, name=name, web=True, tabs=tt[:n], n1=len(tabs), ts=[t - d["hit0"] for t in tt[:n]], club=os.path.basename(os.path.dirname(f)), res=s.get("tj")); json.dump(m, open(os.path.join(o, "meta.json"), "w")); print(name, n, "frames", flush=True)
