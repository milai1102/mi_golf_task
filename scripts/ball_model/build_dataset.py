"""把影片＋球的位置（tracks_*.json）切成訓練用的小塊。
每一筆：連續三格（前、這一格、後）以球附近為中心的 64×64 灰階小塊，加上球在小塊裡的位置（沒有球的是負樣本）。
用法：python3 scripts/ball_model/build_dataset.py   → data/swing/ball_model/ds_<影片>.npz"""
import json, glob, os, subprocess, sys
import numpy as np
D = os.path.join(os.path.dirname(__file__), "..", "..", "data", "swing", "ball_model"); P = 64; W0 = 540
VID = {"raw_night": "/tmp/bt7/raw.mp4"}
def frames(path, t0, dur):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,avg_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(pr[0]), int(pr[1]); a, b = pr[2].split("/"); fps = float(a) / float(b); H0 = int(round(h * W0 / w / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0):.3f}", "-i", path, "-t", f"{dur:.3f}", "-vf", f"scale={W0}:{H0},format=gray", "-vsync", "0", "-f", "rawvideo", "-"], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, H0, W0); return F, fps, H0
def crop(F, i, cx, cy):
    x0 = int(np.clip(cx - P // 2, 0, F.shape[2] - P)); y0 = int(np.clip(cy - P // 2, 0, F.shape[1] - P)); return F[i - 1:i + 2, y0:y0 + P, x0:x0 + P].copy(), x0, y0
rng = np.random.default_rng(0)
for tj in sorted(glob.glob(os.path.join(D, "tracks_*.json"))):
    name = os.path.basename(tj)[7:-5]; d = json.load(open(tj)); path = VID.get(name) or os.path.join(D, "..", d["video"])
    X, Y, M = [], [], []
    for si, s in enumerate(d["swings"]):
        if s["hit"] is None: continue
        t0 = s["hit"] - 0.4; F, fps, H0 = frames(path, t0, 3.2)
        if len(F) < 5: continue
        meas = [q for q in s["pts"] if not q["e"]]; used = {}
        # 找球算法給的時間和 ffmpeg 抽出來的格子會差一兩格（影片的時間戳、取樣時間的差別）：
        # 每一桿試 −4…+4 格，挑「標的位置上，這一格和前後格差最多」的那個位移；再把每一點吸到附近 5 px 內差最大的地方（真的球）
        Fi = F.astype(np.int16)
        def energy(i, x, y, r=3):
            if not (1 <= i < len(F) - 1): return 0.0
            x, y = int(round(x)), int(round(y)); y0, y1, x0, x1 = max(0, y - r), min(H0, y + r + 1), max(0, x - r), min(W0, x + r + 1)
            if y1 <= y0 or x1 <= x0: return 0.0
            d = np.minimum(np.abs(Fi[i, y0:y1, x0:x1] - Fi[i - 1, y0:y1, x0:x1]), np.abs(Fi[i, y0:y1, x0:x1] - Fi[i + 1, y0:y1, x0:x1])); return float(d.max())
        base = [(int(round((q["t"] - t0) * fps)), q["x"] * W0, q["y"] * H0) for q in meas]
        if not base: sh = 0
        else: sh = max(range(-4, 5), key=lambda k: sum(energy(i + k, x, y) for i, x, y in base))
        for i, x, y in base:
            i += sh
            if not (1 <= i < len(F) - 1): continue
            xi, yi = int(round(x)), int(round(y)); y0, y1, x0, x1 = max(0, yi - 5), min(H0, yi + 6), max(0, xi - 5), min(W0, xi + 6)
            d = np.minimum(np.abs(Fi[i, y0:y1, x0:x1] - Fi[i - 1, y0:y1, x0:x1]), np.abs(Fi[i, y0:y1, x0:x1] - Fi[i + 1, y0:y1, x0:x1])).astype(np.float32)
            if d.size == 0 or d.max() < 12: continue                     # 這一格在那附近看不到球：不當正樣本（也不當負樣本）
            bx_ = s["box"] or [2, 2, 2, 2]
            if bx_[0] * W0 <= x <= bx_[1] * W0 and bx_[2] * H0 <= y <= bx_[3] * H0: continue      # 在人的範圍裡：身體在動，分不出是不是球，不標
            edge = np.concatenate([d[0], d[-1], d[:, 0], d[:, -1]])
            if (d >= d.max() * 0.5).sum() > 24 or edge.mean() > d.max() * 0.25: continue         # 動的是一大片（身體、鏡頭晃），不是一顆小球
            w = np.clip(d - d.max() * 0.5, 0, None); yy, xx = np.mgrid[y0:y1, x0:x1]; used[i] = (float((w * xx).sum() / w.sum()), float((w * yy).sum() / w.sum()))
        print("  ", name, si, "位移", sh, "格，留下", len(used), "/", len(base))
        box = s["box"] or [0, 1, 0, 1]
        for i, (bx, by) in used.items():
            for k in range(3):                                           # 同一顆球，小塊的位置隨機挪
                c, x0, y0 = crop(F, i, bx + rng.integers(-22, 23), by + rng.integers(-22, 23)); X.append(c); Y.append([bx - x0, by - y0]); M.append([si, i, 1])
        for i in range(1, len(F) - 1, 2):                                # 負樣本：沒有球的地方（人身上、桿頭附近的也要，才學得會不要認錯）
            for k in range(2):
                cx = rng.uniform(box[0], box[1]) * W0 + rng.normal(0, 60) if k == 0 else rng.uniform(0, W0); cy = rng.uniform(box[2], box[3]) * H0 if k == 0 else rng.uniform(0, H0)
                if i in used and abs(cx - used[i][0]) < P and abs(cy - used[i][1]) < P: continue
                c, x0, y0 = crop(F, i, cx, cy); X.append(c); Y.append([-1, -1]); M.append([si, i, 0])
    if X:
        np.savez_compressed(os.path.join(D, f"ds_{name}.npz"), X=np.array(X), Y=np.array(Y, np.float32), M=np.array(M)); print(name, "正", int(sum(m[2] for m in M)), "負", int(sum(1 - m[2] for m in M)))
