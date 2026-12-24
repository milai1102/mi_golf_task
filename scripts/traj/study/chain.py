"""沒有線的那幾桿：球到底看不看得到？不靠模型，整塊畫面找「只有這一格才有的小點」（前後十幾格的中位數當背景、帶通、要是一小團），照時間上色畫出來；
球會是一串顏色照順序排的點。也自動串：相鄰幾格、速度連續的串成鏈，回報最長的鏈有幾點、多久（看得到球的客觀證據）。
用法：python chain.py <meta 資料夾> all.json <輸出資料夾> [--only 片段] [--all]（預設只做沒有線的）[--jobs 6]"""
import sys, os, json, subprocess, numpy as np, cv2
from multiprocessing import Pool
a = sys.argv; meta_dir, out = a[1], a[3]; only = a[a.index("--only") + 1] if "--only" in a else None; J = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 6; ALL = "--all" in a
def frames(d, m):
    W, H = m["W"], m["H"]; g = os.path.join(d, "g.bin")
    if os.path.exists(g): return np.fromfile(g, np.uint8).reshape(-1, H, W)
    raw = subprocess.run(["ffmpeg", "-v", "error"] + m["ff"], capture_output=True).stdout; fs = W * H * 3 // 2; n = len(raw) // fs
    return np.frombuffer(raw, np.uint8, n * fs).reshape(n, fs)[:, :W * H].reshape(n, H, W)
def one(r):
    try:
        name = r["name"]; d = os.path.join(meta_dir, name); m = json.load(open(os.path.join(d, "meta.json"))); G = frames(d, m); n = min(len(G), len(m["ts"])); ts = np.array(m["ts"][:n]) - (r.get("shift") or 0); W, H = m["W"], m["H"]; bx, by = r["ball"]; h = r["h"]
        x0, x1 = int(max(0, bx - 1.1 * h)), int(min(W, bx + 1.1 * h)); y0, y1 = int(max(0, by - 3.2 * h)), int(min(H, by + 0.15 * h)); D = []
        for k in range(n):
            t = ts[k]
            if t < 0.0 or t > 3.0: continue
            nb = [j for j in range(k - 9, k + 10) if 0 <= j < n and abs(j - k) >= 2]
            if len(nb) < 8: continue
            ref = np.median(np.stack([G[j][y0:y1, x0:x1] for j in nb]).astype(np.float32), axis=0); df = G[k][y0:y1, x0:x1].astype(np.float32) - ref
            b = cv2.GaussianBlur(df, (0, 0), 1.0) - cv2.GaussianBlur(df, (0, 0), 3.0); ab = np.abs(b); sd = cv2.GaussianBlur(ab, (0, 0), 12) * 1.25 + 0.35; z = ab / sd
            mx = cv2.dilate(z, np.ones((7, 7), np.uint8)); ys, xs = np.nonzero((z >= mx) & (z >= 5.0))
            for yy, xx in zip(ys, xs):
                if yy < 6 or xx < 6 or yy >= ab.shape[0] - 6 or xx >= ab.shape[1] - 6: continue
                pk = ab[yy, xx]; sub = ab[yy - 5:yy + 6, xx - 5:xx + 6] > 0.5 * pk; py_, px_ = np.nonzero(sub)
                if len(px_) > 22: continue
                el = 1.0
                if len(px_) >= 5: ev = np.linalg.eigvalsh(np.cov(np.vstack([px_, py_])) + 0.08 * np.eye(2)); el = float(np.sqrt(ev[1] / max(1e-9, ev[0])))
                if el > 3.5: continue
                D.append((float(t), x0 + float(xx), y0 + float(yy), float(z[yy, xx]), k))
        # 串鏈：往後 1–3 格、位移 0.4–60 像素、和上一步的速度差不多（方向差 35° 內、長度 0.5–1.6 倍）
        byk = {}
        for i, p in enumerate(D): byk.setdefault(p[4], []).append(i)
        best = {}; L = [1] * len(D); prev = [-1] * len(D); vel = [None] * len(D)
        for i in sorted(range(len(D)), key=lambda i: D[i][4]):
            p = D[i]
            for dk in (1, 2, 3):
                for j in byk.get(p[4] + dk, []):
                    q = D[j]; vx, vy = (q[1] - p[1]) / dk, (q[2] - p[2]) / dk; sp = np.hypot(vx, vy)
                    if sp < 0.4 or sp > 60: continue
                    if vel[i] is not None:
                        ux, uy = vel[i]; su = np.hypot(ux, uy)
                        if np.hypot(vx - ux, vy - uy) > 1.5 + 0.35 * su: continue
                    if L[i] + 1 > L[j]: L[j] = L[i] + 1; prev[j] = i; vel[j] = (vx, vy)
        ch = []
        if D:
            used = set()
            for j in sorted(range(len(D)), key=lambda j: -L[j]):
                if L[j] < 6 or j in used: continue
                c = []; i = j
                while i >= 0 and i not in used: c.append(i); used.add(i); i = prev[i]
                if len(c) >= 6:
                    c = c[::-1]; P = np.array([D[i][:3] for i in c]); span = np.hypot(P[-1, 1] - P[0, 1], P[-1, 2] - P[0, 2])
                    if span > 0.08 * h: ch.append(dict(n=len(c), t0=float(P[0, 0]), t1=float(P[-1, 0]), span=float(span / h), up=float((P[0, 2] - P[-1, 2]) / h), pts=P.round(2).tolist()))
        ch.sort(key=lambda c: -c["n"]); ch = ch[:4]
        # 圖
        sc = 900 / (y1 - y0); img = cv2.resize(np.max(G[[k for k in range(n) if 0 <= ts[k] <= 0.1][:1] or [0]][:, y0:y1, x0:x1], axis=0), None, fx=sc, fy=sc); img = cv2.cvtColor((img * 0.45).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for t, x, y, zz, k in D:
            col = cv2.applyColorMap(np.uint8([[int(min(255, t / 2.5 * 255))]]), cv2.COLORMAP_TURBO)[0, 0].tolist(); cv2.circle(img, (int((x - x0) * sc), int((y - y0) * sc)), 1, col, -1)
        for c in ch[:2]:
            P = np.array(c["pts"]); cv2.polylines(img, [np.int32((P[:, 1:3] - [x0, y0]) * sc)], False, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.circle(img, (int((bx - x0) * sc), int((by - y0) * sc)), 6, (0, 255, 0), 1); q = r.get("phys")
        txt = "%s %s %s" % (r.get("club"), name[-22:], ("%.0fyd %s" % (q["carry_yd"], q.get("trust")) if q else "no line: " + str((r.get("cand") or {}).get("why") or r.get("why") or "")))
        cv2.putText(img, txt, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        for i, c in enumerate(ch[:3]): cv2.putText(img, "chain %d: n%d t%.2f-%.2f span%.2fh up%.2f" % (i + 1, c["n"], c["t0"], c["t1"], c["span"], c["up"]), (4, 34 + 16 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (200, 255, 200), 1, cv2.LINE_AA)
        cv2.imwrite(os.path.join(out, name + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 82])
        return name, dict(club=r.get("club"), line=bool(q), nd=len(D), chains=ch, box=[x0, y0, x1, y1])
    except Exception as e:
        return r["name"], dict(err=repr(e))
if __name__ == "__main__":
    os.makedirs(out, exist_ok=True); A = [r for r in json.load(open(a[2])) if (ALL or not r.get("phys")) and (not only or only in r["name"])]
    with Pool(J) as p: R = dict(p.imap_unordered(one, A, chunksize=1))
    json.dump(R, open(os.path.join(out, "chains.json"), "w"))
    for k, v in sorted(R.items()): print(k[-34:], v.get("err") or (v["club"], "點", v["nd"], [(c["n"], round(c["t0"], 2), round(c["t1"], 2), round(c["up"], 2)) for c in v["chains"][:3]]))
