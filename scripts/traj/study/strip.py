"""逐格放大條：照模型的線，每一格在「線說球應該在的位置」切一小塊放大（加 --eye eye.json 時，離線找到球的那幾格改成以那一點為中心、藍框；上排原畫面、下排和前後第 2 格的差），看那裡是不是真的有一顆球。
小塊正中間＝模型的位置；綠框＝這一格程式收了一個點（十字＝點的位置），沒有框＝這一格沒收到點。
用法：python strip.py <meta 資料夾> all.json <輸出資料夾> 名稱[,名稱] [--t0 0.1] [--t1 3.0] [--every 1]"""
import sys, os, json, subprocess, numpy as np, cv2
a = sys.argv; meta_dir, out = a[1], a[3]; res = {r["name"]: r for r in json.load(open(a[2]))}; names = a[4].split(","); os.makedirs(out, exist_ok=True)
T0 = float(a[a.index("--t0") + 1]) if "--t0" in a else 0.1; T1 = float(a[a.index("--t1") + 1]) if "--t1" in a else 3.0; EV = int(a[a.index("--every") + 1]) if "--every" in a else 1; R = 14; Z = 5; EYE = json.load(open(a[a.index("--eye") + 1])) if "--eye" in a else {}
def frames(d, m):
    W, H = m["W"], m["H"]; g = os.path.join(d, "g.bin")
    if os.path.exists(g): return np.fromfile(g, np.uint8).reshape(-1, H, W)
    raw = subprocess.run(["ffmpeg", "-v", "error"] + m["ff"], capture_output=True).stdout; fs = W * H * 3 // 2; n = len(raw) // fs
    return np.frombuffer(raw, np.uint8, n * fs).reshape(n, fs)[:, :W * H].reshape(n, H, W)
for name in names:
    r = res[name]; q = r.get("phys") or r.get("cand"); d = os.path.join(meta_dir, name); m = json.load(open(os.path.join(d, "meta.json"))); G = frames(d, m); n = min(len(G), len(m["ts"])); ts = np.array(m["ts"][:n]) - (r.get("shift") or 0); W, H = m["W"], m["H"]
    C = r.get("curve") or q.get("curve"); t0 = q["t0"] if "t0" in q else 0; pts = r.get("pts") or q.get("pts") or []; inl = q.get("inl") or []; shk = {k: v for k, v in (r.get("shk") or {}).get("m", [])} if r.get("shk") else {}; sc = (r.get("shk") or {}).get("c")
    def at(t):
        u = (t - t0) / 0.01; i = int(np.floor(u))
        if i < 0 or i >= len(C) - 1: return None
        w = u - i; return C[i][1] + (C[i + 1][1] - C[i][1]) * w, C[i][2] + (C[i + 1][2] - C[i][2]) * w
    tiles = []
    for k in range(2, n - 2, EV):
        t = ts[k]
        if t < T0 or t > T1: continue
        p = at(t)
        if p is None: continue
        x, y = p; ey = [u for u in (EYE.get(name) or {}).get('pts', []) if abs(u[0] + EYE[name]['t0abs'] - t) < 0.008]
        if ey: x, y = ey[0][1], ey[0][2]
        if k in shk and sc: dd = shk[k]; x, y = x + dd[0] - dd[2] * (y - sc[1]), y + dd[1] + dd[2] * (x - sc[0])
        xi, yi = int(round(x)), int(round(y))
        if xi < R or yi < R or xi >= W - R or yi >= H - R: continue
        raw = G[k][yi - R:yi + R + 1, xi - R:xi + R + 1]; f = G[k].astype(np.int16); d1 = f[yi - R:yi + R + 1, xi - R:xi + R + 1] - G[k - 2][yi - R:yi + R + 1, xi - R:xi + R + 1]; d2 = f[yi - R:yi + R + 1, xi - R:xi + R + 1] - G[k + 2][yi - R:yi + R + 1, xi - R:xi + R + 1]
        s = np.where(np.sign(d1) == np.sign(d2), np.minimum(np.abs(d1), np.abs(d2)), 0); df = np.clip(128 + np.sign(d1) * s * 6, 0, 255).astype(np.uint8)
        lo, hi = np.percentile(raw, 2), np.percentile(raw, 99.5); rw = np.clip((raw.astype(np.float32) - lo) / max(8, hi - lo) * 255, 0, 255).astype(np.uint8)
        t1_ = cv2.resize(cv2.cvtColor(rw, cv2.COLOR_GRAY2BGR), None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST); t2_ = cv2.resize(cv2.cvtColor(df, cv2.COLOR_GRAY2BGR), None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
        hit = [(pp, ok) for pp, ok in zip(pts, inl + [False] * len(pts)) if abs(pp[0] - t) < 0.008]
        for tl in (t1_, t2_):
            if hit:
                pp, ok = hit[0]; px, py = pp[1], pp[2]
                if k in shk and sc: dd = shk[k]; px, py = px + dd[0] - dd[2] * (py - sc[1]), py + dd[1] + dd[2] * (px - sc[0])
                cx, cy = int((px - xi + R + 0.5) * Z), int((py - yi + R + 0.5) * Z); col = (0, 255, 0) if ok else (0, 200, 255); cv2.rectangle(tl, (0, 0), (tl.shape[1] - 1, tl.shape[0] - 1), col, 2); cv2.line(tl, (cx - 12, cy), (cx - 5, cy), col, 1); cv2.line(tl, (cx + 5, cy), (cx + 12, cy), col, 1)
        if ey: cv2.rectangle(t1_, (2, 2), (t1_.shape[1] - 3, t1_.shape[0] - 3), (255, 160, 0), 1)
        cv2.putText(t1_, "%.2f" % (t - t0), (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA); tiles.append(np.vstack([t1_, t2_]))
    if not tiles: print(name, "沒有可以切的格"); continue
    per = 12; rows = [np.hstack(tiles[i:i + per] + [np.zeros_like(tiles[0])] * (per - len(tiles[i:i + per]))) for i in range(0, len(tiles), per)]; img = np.vstack(rows)
    qq = r.get("phys"); bar = np.zeros((26, img.shape[1], 3), np.uint8); cv2.putText(bar, name[-34:] + ("  %s %.0fyd v%.0f side%.0f n%d seen%.2f" % (qq.get("trust"), qq["carry_yd"], qq["speed"], np.degrees(qq.get("side") or 0), qq["nin"], qq.get("tlast") or 0) if qq else "  cand"), (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(out, name + ".png"), np.vstack([bar, img])); print(name, len(tiles), flush=True)
