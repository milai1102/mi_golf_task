"""把瀏覽器實跑（tests/swing_traj.py --dbg --json 結果檔）每一桿的輸入倒成 node 可以重跑的畫格：<輸出>/<名稱>__<桿>/g.bin、bg.bin、meta.json（web: true）
用法：python scripts/traj/dump_web.py 結果檔.json 輸出資料夾 [--shots 2,3,5] [--lite]
--lite：不存 g.bin（一桿兩百多 MB），只在 meta.json 記怎麼解（ff），tests/traj_node.js 跑的時候才用 ffmpeg 解同樣的畫格（整組 290 桿只要 2 GB）
畫格用 ffmpeg 解同一個檔的亮度層（和網頁的做法一樣），時間照網頁記下來的；（-fps_mode passthrough：不加的話 ffmpeg 會補重複的格，畫格和時間差到兩三格）之後 node tests/traj_node.js 資料夾 就是照網頁同一套流程（SWING.traj.shot1／shot2）跑。"""
import sys, os, json, subprocess, numpy as np
a = sys.argv; LITE = "--lite" in a; J = json.load(open(a[1])); out = a[2]; only = [int(x) for x in a[a.index("--shots") + 1].split(",")] if "--shots" in a else None; f = J["file"]
# 手機錄的是全範圍（pc）的亮度，網頁直接用；轉成有限範圍再放大會差 1，門檻邊上的那幾桿結果就不一樣（2026-12-22）
FULL = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_range", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip().startswith("pc")
LUT = np.arange(256).astype(np.uint8) if FULL else np.clip(np.round((np.arange(256) - 16) * 255 / 219), 0, 255).astype(np.uint8)
for k, s in enumerate(J["shots"]):
    d = s.get("dbg")
    if not d or (only and k + 1 not in only): continue
    W, H, tabs = d["W"], d["H"], d["tabs"]; dt = float(np.median(np.diff(tabs))); t1 = d["hit0"] + 3.2; n = len(tabs) + max(0, int((t1 - tabs[-1]) / dt))
    ff = ["-ss", "%.4f" % (tabs[0] - dt * 0.4), "-i", f, "-frames:v", str(n), "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuvj420p" if FULL else "yuv420p", "-"]
    name = os.path.basename(f)[:-4] + "__%d" % (k + 1); o = os.path.join(out, name); os.makedirs(o, exist_ok=True)
    if LITE: pass  # 實際解得出幾格由 traj_node.js 解的時候決定（不夠就把 ts 截短）
    else:
        raw = subprocess.run(["ffmpeg", "-v", "error"] + ff, capture_output=True).stdout
        fs = W * H * 3 // 2; n = len(raw) // fs; A = np.frombuffer(raw, np.uint8, n * fs).reshape(n, fs); G = LUT[A[:, :W * H]]; G.tofile(os.path.join(o, "g.bin"))
    # 找地平線用的那一格要彩色的（天空、草地都看顏色；2026-12-22 以前這裡存灰階，離線的地平線和網頁不一樣）：網頁用第一格轉好方向的畫布，通常就是第一格，站姿比較早就是站姿那一格
    tb = min(tabs[0], d["aT"] - 0.25) if d.get("aT") else tabs[0]
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", "%.4f" % max(0, tb - dt * 0.4), "-i", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", os.path.join(o, "bg.bin")])
    tt = list(tabs) + [tabs[-1] + dt * (i + 1) for i in range(n - len(tabs))]
    m = dict(d, name=name, web=True, ff=ff if LITE else None, full=FULL, tabs=tt[:n], n1=len(tabs), ts=[t - d["hit0"] for t in tt[:n]], club=os.path.basename(os.path.dirname(f)), res=s.get("tj")); json.dump(m, open(os.path.join(o, "meta.json"), "w")); print(name, n, "frames", flush=True)
