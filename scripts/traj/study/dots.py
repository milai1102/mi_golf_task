"""「只在那一格出現的小東西」的時間圖：每一格和前後第 2 格都不一樣的像素（球、桿頭、噴起來的草），顏色＝時間（藍 → 紅＝擊球後 0 → 2 秒）。
球是一串顏色慢慢變的點；雜點的顏色是亂的。用來看「沒有線的那一桿，球到底看不看得到」（2026-12-24 軌跡再研究）。
用法：python dots.py <meta 資料夾> <輸出資料夾> 名稱[,名稱…] [--res all.json（把線畫上去，細白線）] [--t1 2.0]"""
import sys, os, json, subprocess, numpy as np, cv2
a = sys.argv; meta_dir, out = a[1], a[2]; names = a[3].split(","); T1 = float(a[a.index("--t1") + 1]) if "--t1" in a else 2.0
res = {r["name"]: r for r in json.load(open(a[a.index("--res") + 1]))} if "--res" in a else {}; os.makedirs(out, exist_ok=True)
def frames(d, m):
    W, H = m["W"], m["H"]; g = os.path.join(d, "g.bin")
    if os.path.exists(g): return np.fromfile(g, np.uint8).reshape(-1, H, W)
    raw = subprocess.run(["ffmpeg", "-v", "error"] + m["ff"], capture_output=True).stdout; fs = W * H * 3 // 2; n = len(raw) // fs
    return np.frombuffer(raw, np.uint8, n * fs).reshape(n, fs)[:, :W * H].reshape(n, H, W)
for name in names:
    d = os.path.join(meta_dir, name); m = json.load(open(os.path.join(d, "meta.json"))); G = frames(d, m); n = min(len(G), len(m["ts"])); r = res.get(name) or {}; ts = np.array(m["ts"][:n]) - (r.get("shift") or 0); W, H = m["W"], m["H"]
    pre = G[max(0, int(np.argmin(np.abs(ts + 0.1))))]; img = cv2.cvtColor((pre * 0.45).astype(np.uint8), cv2.COLOR_GRAY2BGR); best = np.zeros((H, W), np.int16)
    for k in range(2, n - 2):
        t = ts[k]
        if t < 0.0 or t > T1: continue
        f = G[k].astype(np.int16); d1 = f - G[k - 2]; d2 = f - G[k + 2]; s = np.where(np.sign(d1) == np.sign(d2), np.minimum(np.abs(d1), np.abs(d2)), 0).astype(np.int16)
        s = cv2.GaussianBlur(s.astype(np.float32), (0, 0), 0.8).astype(np.int16); mk = (s > 5) & (s > best)
        # 大塊的（人、球桿）不要：開運算之後還在的就是大塊
        big = cv2.morphologyEx((s > 5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); big = cv2.dilate(big, np.ones((9, 9), np.uint8)) > 0; mk &= ~big
        hue = int(120 * (1 - min(1, t / T1))); col = cv2.cvtColor(np.uint8([[[hue, 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]; img[mk] = col; best[mk] = s[mk]
    gx, gy = m["guess"]; q = r.get("phys") or r.get("cand"); C = (r.get("curve") or (q or {}).get("curve") or []); C = [c for c in C if abs(c[1]) < 3 * W and abs(c[2]) < 3 * H]
    # 點放大成 3 像素才看得到
    col = img.reshape(-1, 3); isdot = (best > 0).astype(np.uint8); dl = cv2.dilate(isdot, np.ones((3, 3), np.uint8)); sat = cv2.dilate(img, np.ones((3, 3), np.uint8)); img = np.where((dl > 0)[..., None] & (isdot == 0)[..., None], sat, img)
    xs = [c[1] for c in C] + [gx]; ys = [c[2] for c in C] + [gy]; x0 = int(max(0, min(min(xs) - 90, gx - 260))); x1 = int(min(W, max(max(xs) + 90, gx + 260))); y0 = int(max(0, min(min(ys) - 90, gy - 0.55 * H))); y1 = int(min(H, gy + 40)); im = img[y0:y1, x0:x1].copy()
    k = 2 if (x1 - x0) <= 560 else 1.5 if (x1 - x0) <= 760 else 1; im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST); im2 = im.copy()
    if C:
        P = np.array([[(c[1] - x0) * k, (c[2] - y0) * k] for c in C], np.float32); cv2.polylines(im2, [np.round(P * 8).astype(np.int32)], False, (255, 255, 255), 1, cv2.LINE_AA, 3)
    for pp, ok in zip(r.get("pts") or (q or {}).get("pts") or [], (q or {}).get("inl") or []): cv2.circle(im2, (int((pp[1] - x0) * k), int((pp[2] - y0) * k)), 7, (255, 255, 255) if ok else (0, 0, 255), 1, cv2.LINE_AA)
    cv2.circle(im2, (int((gx - x0) * k), int((gy - y0) * k)), 14, (255, 255, 255), 1); im = np.hstack([im, np.zeros((im.shape[0], 4, 3), np.uint8), im2])
    qq = r.get("phys"); txt = name[-30:] + ("  %s %.0fyd n%d seen%.2f" % (qq.get("trust"), qq["carry_yd"], qq["nin"], qq.get("tlast") or 0) if qq else "  no line: " + str(r.get("bad") or r.get("odd") or (r.get("far") or {}).get("why") or ""))
    cv2.putText(im, txt, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA); cv2.imwrite(os.path.join(out, name + ".png"), im); print(name, flush=True)
