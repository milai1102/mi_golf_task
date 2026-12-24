"""把離線算出來的線疊在「擊球後會動的小點」的合成圖上，自己用眼睛看線有沒有穿過球（2026-12-24 軌跡再研究）。
用法：python overlay.py <meta 資料夾（dump_web.py 倒的，可以 --lite）> <traj_node.js --json 的結果> <輸出資料夾> [--only 名稱片段] [--alt 另一份結果（畫成藍線）]
左：合成圖（每個像素取擊球後各格「比擊球前亮多少」的最大值，球會變成一串亮點）不畫線；右：同一張疊上紅線（模型）、綠點（收進來的點）、黃點（沒收的點）。
"""
import sys, os, json, subprocess, numpy as np, cv2
a = sys.argv; meta_dir, res, out = a[1], a[2], a[3]; only = a[a.index("--only") + 1] if "--only" in a else None
alt = {r["name"]: r for r in json.load(open(a[a.index("--alt") + 1]))} if "--alt" in a else {}
os.makedirs(out, exist_ok=True)
def frames(d, m):
    W, H = m["W"], m["H"]; g = os.path.join(d, "g.bin")
    if os.path.exists(g): A = np.fromfile(g, np.uint8); return A.reshape(-1, H, W)
    raw = subprocess.run(["ffmpeg", "-v", "error"] + m["ff"], capture_output=True).stdout; fs = W * H * 3 // 2; n = len(raw) // fs
    return np.frombuffer(raw, np.uint8, n * fs).reshape(n, fs)[:, :W * H].reshape(n, H, W)
def one(r):
    d = os.path.join(meta_dir, r["name"]); m = json.load(open(os.path.join(d, "meta.json"))); G = frames(d, m); n = min(len(G), len(m["ts"])); ts = np.array(m["ts"][:n]) - r.get("shift", 0); G = G[:n]
    pre = np.median(G[(ts > -0.45) & (ts < -0.1)][-7:], axis=0) if ((ts > -0.45) & (ts < -0.1)).sum() >= 3 else G[0].astype(np.float32)
    post = G[ts > 0.02].astype(np.int16); 
    if not len(post): return
    df = np.abs(post - pre.astype(np.int16)[None]); srt = np.partition(df, -3, axis=0); hi = srt[-1].astype(np.int16); h3 = srt[-3].astype(np.int16)
    # 球在每個像素只出現一兩格：最大的很高、第三高的不高（人、球桿、晃動的樹會留很多格）
    one_ = np.clip(hi - 2 * h3, 0, 255); one_[hi < 14] = 0
    base = cv2.cvtColor((pre * 0.5).astype(np.uint8), cv2.COLOR_GRAY2BGR); mix = base.copy(); mk = one_ > 8; v = np.clip(110 + one_.astype(np.int32) * 3, 0, 255).astype(np.uint8); mix[mk] = np.stack([v, v, v], -1)[mk]
    cur = r.get("curve") or []; pts = (r.get("pts") or []); inl = (r.get("phys") or {}).get("inl") or []
    xs = [c[1] for c in cur] + [p[1] for p in pts] + [r["ball"][0]]; ys = [c[2] for c in cur] + [p[2] for p in pts] + [r["ball"][1]]
    W, H = m["W"], m["H"]; x0 = int(max(0, min(xs) - 120)); x1 = int(min(W, max(xs) + 120)); y0 = int(max(0, min(ys) - 120)); y1 = int(min(H, max(ys) + 80))
    if x1 - x0 < 500: c = (x0 + x1) // 2; x0 = max(0, c - 250); x1 = min(W, c + 250)
    L = mix[y0:y1, x0:x1].copy(); R = L.copy(); k = 2 if (y1 - y0) < 900 else 1
    L = cv2.resize(L, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR); R = cv2.resize(R, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR)
    P = lambda x, y: (int(round((x - x0) * k * 8)), int(round((y - y0) * k * 8)))
    def line(C, col):
        for i in range(1, len(C)):
            if abs(C[i][1]) < 1e5 and abs(C[i - 1][1]) < 1e5: cv2.line(R, P(C[i - 1][1], C[i - 1][2]), P(C[i][1], C[i][2]), col, 1, cv2.LINE_AA, 3)
    ar = alt.get(r["name"])
    if ar and ar.get("curve"): line(ar["curve"], (255, 160, 0))
    line(cur, (0, 0, 255))
    for i, p in enumerate(pts):
        ok = i < len(inl) and inl[i]; cv2.circle(R, P(p[1], p[2]), 5 * 8, (0, 255, 0) if ok else (0, 255, 255), 1, cv2.LINE_AA, 3)
    q = r.get("phys"); txt = ("%s %s v%.0f th%.0f az%.0f side%.0f %.0fyd n%d seen%.2f" % (q["method"], q.get("trust"), q["speed"], q["elev"], q["azim"], np.degrees(q.get("side") or 0), q["carry_yd"], q["nin"], q.get("tlast") or 0)) if q else "no line " + str((r.get("far") or {}).get("why") or r.get("odd") or "")
    img = np.hstack([L, np.zeros((L.shape[0], 6, 3), np.uint8), R]); bar = np.zeros((44, img.shape[1], 3), np.uint8); cv2.putText(bar, r["name"][-34:] + "  " + txt, (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(os.path.join(out, r["name"] + ".jpg"), np.vstack([bar, img]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(r["name"], flush=True)
for r in json.load(open(res)):
    if only and only not in r["name"]: continue
    try: one(r)
    except Exception as e: print("ERR", r["name"], e)
