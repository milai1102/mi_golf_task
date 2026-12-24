"""離線的「球在哪裡」：沿著一條線（基準版的模型）往後一格一格找那附近的小點，門檻放得比網頁低很多、每一格拿前後十幾格的中位數當背景（離線才做得起）。
用來當「線準不準」的答案：模型只看了前面的點，後面球真的出現在哪裡？（2026-12-24 軌跡再研究）
輸出 <輸出>.json：{ 名稱: { tlast: 程式追到幾秒, pts: [[t（相對離開）, x, y, z（明顯程度）], …], shaky: 手持 } }；座標是沒有晃動時的（和 all.json 的 pts 同一種）。
用法：python eyeball.py <meta 資料夾> all.json 輸出.json [--only 片段] [--jobs 6]"""
import sys, os, json, subprocess, numpy as np, cv2
from multiprocessing import Pool
a = sys.argv; meta_dir = a[1]; only = a[a.index("--only") + 1] if "--only" in a else None; J = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 6; RW = 12
def frames(d, m):
    W, H = m["W"], m["H"]; g = os.path.join(d, "g.bin")
    if os.path.exists(g): return np.fromfile(g, np.uint8).reshape(-1, H, W)
    raw = subprocess.run(["ffmpeg", "-v", "error"] + m["ff"], capture_output=True).stdout; fs = W * H * 3 // 2; n = len(raw) // fs
    return np.frombuffer(raw, np.uint8, n * fs).reshape(n, fs)[:, :W * H].reshape(n, H, W)
def one(r):
    try:
        q = r.get("phys"); name = r["name"]
        if not q or not r.get("curve"): return name, None
        d = os.path.join(meta_dir, name); m = json.load(open(os.path.join(d, "meta.json"))); G = frames(d, m); n = min(len(G), len(m["ts"])); ts = np.array(m["ts"][:n]) - (r.get("shift") or 0); W, H = m["W"], m["H"]; C = r["curve"]; t0 = q["t0"]
        shk = {k: v for k, v in (r.get("shk") or {}).get("m", [])} if r.get("shk") else {}; sc = (r.get("shk") or {}).get("c")
        def at(t):
            u = (t - t0) / 0.01; i = int(np.floor(u))
            if i < 0 or i >= len(C) - 1: return None
            w = u - i; return C[i][1] + (C[i + 1][1] - C[i][1]) * w, C[i][2] + (C[i + 1][2] - C[i][2]) * w
        out = []; M = RW + 8; off = np.zeros(2); voff = np.zeros(2); tprev = None; miss = 0; hist = []
        for k in range(n):
            t = ts[k]
            if t - t0 < 0.08: continue
            p = at(t)
            if p is None: break
            # 找的中心＝線的位置＋最近幾個找到的點離線多遠（慢慢變）：球離開線也跟得上；連續 0.35 秒找不到就回到線上
            if tprev is not None and len(hist) >= 2: o = off + voff * (t - tprev)
            else: o = off
            if miss > 10: o = np.zeros(2); hist = []
            x, y = p[0] + o[0], p[1] + o[1]; dd = shk.get(k)
            if dd and sc: x, y = x + dd[0] - dd[2] * (y - sc[1]), y + dd[1] + dd[2] * (x - sc[0])
            xi, yi = int(round(x)), int(round(y))
            if xi < M or yi < M or xi >= W - M or yi >= H - M: miss += 1; continue
            if shk: nb = [j for j in (k - 3, k - 2, k + 2, k + 3) if 0 <= j < n]
            else: nb = [j for j in range(k - 9, k + 10) if 0 <= j < n and abs(j - k) >= 2]
            ref = np.median(np.stack([G[j][yi - M:yi + M + 1, xi - M:xi + M + 1] for j in nb]).astype(np.float32), axis=0); df = G[k][yi - M:yi + M + 1, xi - M:xi + M + 1].astype(np.float32) - ref
            b = cv2.GaussianBlur(df, (0, 0), 1.0) - cv2.GaussianBlur(df, (0, 0), 3.0); sd = 1.4826 * np.median(np.abs(b - np.median(b))) + 0.35; z = np.abs(b) / sd; yy, xx = np.mgrid[-M:M + 1, -M:M + 1]; rr = xx * xx + yy * yy; R1 = 6 + min(6, miss); z[rr > R1 * R1] = 0
            j = int(np.argmax(z)); by, bx = divmod(j, 2 * M + 1); zz = float(z[by, bx])
            if zz < 4.5: miss += 1; continue
            # 形狀：一小團才是球；一條線（纜線、球桿、網子的邊）、一大片不是
            ab = np.abs(b); pk = ab[by, bx]; sub = ab[by - 5:by + 6, bx - 5:bx + 6] > 0.5 * pk; ys_, xs_ = np.nonzero(sub); ring = ab[(rr >= 0) & (((xx - (bx - M)) ** 2 + (yy - (by - M)) ** 2) >= 49) & (((xx - (bx - M)) ** 2 + (yy - (by - M)) ** 2) <= 100)]
            el = 1.0
            if len(xs_) >= 5: cv = np.cov(np.vstack([xs_, ys_])) + 0.08 * np.eye(2); ev = np.linalg.eigvalsh(cv); el = float(np.sqrt(ev[1] / max(1e-9, ev[0])))
            if len(xs_) > 22 or el > 3.2 or (len(ring) and np.percentile(ring, 97) > 0.6 * pk): miss += 1; continue
            w = np.abs(b[by - 2:by + 3, bx - 2:bx + 3]); w = np.maximum(w - 0.3 * w.max(), 0); gy, gx = np.mgrid[-2:3, -2:3]; cx = bx + (w * gx).sum() / max(1e-6, w.sum()); cy = by + (w * gy).sum() / max(1e-6, w.sum())
            px, py = xi - M + cx, yi - M + cy
            if dd and sc: px, py = px - dd[0] + dd[2] * (py - sc[1]), py - dd[1] - dd[2] * (px - sc[0])
            cur = np.array([px - p[0], py - p[1]])
            # 跳太遠的（比上一個找到的偏移差 3 像素＋每秒 25 像素以上）當成雜訊，不拿來帶路
            if hist and np.hypot(*(cur - (hist[-1][1] + voff * (t - hist[-1][0])))) > 3 + 25 * (t - hist[-1][0]): miss += 1; out.append([float(t - t0), float(px), float(py), zz, float(cur[0]), float(cur[1]), 0]); continue
            hist.append((t, cur)); hist = hist[-6:]; miss = 0; tprev = t; off = np.mean([h[1] for h in hist[-3:]], axis=0)
            if len(hist) >= 4 and hist[-1][0] - hist[0][0] > 0.08: voff = (np.mean([h[1] for h in hist[-2:]], axis=0) - np.mean([h[1] for h in hist[:2]], axis=0)) / (np.mean([h[0] for h in hist[-2:]]) - np.mean([h[0] for h in hist[:2]]))
            out.append([float(t - t0), float(px), float(py), zz, float(cur[0]), float(cur[1]), 1])
        keep = []; out = [o for o in out if o[6]]
        for i, o in enumerate(out):
            nb = [u for u in out[max(0, i - 3):i + 4] if u is not o and abs(u[0] - o[0]) < 0.14]
            if sum(1 for u in nb if np.hypot(u[4] - o[4], u[5] - o[5]) < 2.0 + 12 * abs(u[0] - o[0])) >= 2: keep.append(o)
        # 最後面一小串（不到 4 點、和前面隔 0.3 秒以上）不要
        while keep:
            j = len(keep) - 1
            while j > 0 and keep[j][0] - keep[j - 1][0] < 0.3: j -= 1
            if j > 0 and len(keep) - j < 4: keep = keep[:j]
            else: break
        return name, dict(t0abs=t0, tlast=q.get("tlast"), shaky=bool(shk), pts=[[round(v, 3) for v in o[:4]] for o in keep], nraw=len(out))
    except Exception as e:
        return r["name"], dict(err=str(e))
if __name__ == "__main__":
    A = [r for r in json.load(open(a[2])) if not only or only in r["name"]]
    with Pool(J) as p: R = dict(p.imap_unordered(one, A, chunksize=1))
    R = {k: v for k, v in R.items() if v}; json.dump(R, open(a[3], "w")); ok = [v for v in R.values() if v.get("pts")]
    print(len(R), "桿；看得到球比程式追到的久 0.2 秒以上的", sum(1 for v in ok if v["pts"][-1][0] > (v["tlast"] or 0) + 0.2), "桿")
