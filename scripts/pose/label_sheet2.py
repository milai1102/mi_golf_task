"""姿勢研究：人工判斷用的第二組小圖（和 label_sheet.py 同一批揮桿，讀它的 index.json）。
  T??.jpg  站姿｜擊球 兩格。兩格都畫站姿時的臀線（直線，遮罩算的臀部最後面）和頭頂線（橫線）：看擊球時臀部有沒有離開線、頭有沒有升降
  O??.jpg  上桿（手到一半高）｜下桿前三格。每一格都畫上桿時手走過的路（藍線，lite 關節）：看下桿的手在線的外面（靠球）還是裡面
    python scripts/pose/label_sheet2.py dense資料夾 seg資料夾 label資料夾"""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import posekit as pk; from label_sheet import rawp, frame
DN, SG, OUT = sys.argv[1:4]; idx = json.load(open(OUT + "/index.json"))
for d in idx:
    n, name = d["n"], d["name"]; D = pk.load(f"{DN}/{name}.npz"); K = pk.refine(D); club, rest = name.split("__", 1); video = rest.rsplit("__", 1)[0]; cap = cv2.VideoCapture(rawp(club, video)); t, P = D["t"], D["P"]
    Z = dict(np.load(f"{SG}/{name}.npz")); m = pk.seg_measure(D, Z, K); S, H, W, tor = pk.series(D)
    ia, ifn = pk.ix(D, K["take"] - 0.3), pk.ix(D, K["fin"]); X = P[ia:ifn + 1].reshape(-1, 2); X = X[np.isfinite(X).all(1)]; x0, y0 = X.min(0); x1, y1 = X.max(0); hh = y1 - y0; cx = (x0 + x1) / 2; half = max((x1 - x0) / 2 + 0.2 * hh, 0.42 * hh)
    def crop(fr, sc):
        Hh, Ww = fr.shape[:2]; a, b, c, e = int(max(0, cx - half) * Hh), int(min(Ww / Hh, cx + half) * Hh), int(max(0, y0 - 0.2 * hh) * Hh), int(min(1, y1 + 0.1 * hh) * Hh); s = sc / (e - c); return cv2.resize(fr[c:e, a:b], (int((b - a) * s), sc), interpolation=cv2.INTER_AREA), a, c, s, Hh
    def tag(c, s):
        cv2.rectangle(c, (0, 0), (12 + 14 * len(s), 28), (0, 0, 0), -1); cv2.putText(c, s, (3, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    if m and "bx_hit" in m:
        tiles = []
        for nm in ("addr", "hit"):
            i = int(Z[nm][0, 3]); c, a, b, s, Hh = crop(frame(cap, t[i]), 760); bx = int((m["butt0"] * Hh - a) * s); hy = int((m["htop0"] * Hh - b) * s); cv2.line(c, (bx, 0), (bx, c.shape[0]), (0, 255, 255), 1); cv2.line(c, (0, hy), (c.shape[1], hy), (0, 255, 255), 1)
            if nm == "addr" and m["line"]:
                aa, bb = m["line"]; ya, yb = S[i, 1], H[i, 1]; p = lambda y: (int(((aa * y + bb) * Hh - a) * s), int((y * Hh - b) * s)); cv2.line(c, p(ya - 0.1 * (yb - ya)), p(yb), (255, 0, 255), 1)
            tag(c, nm); tiles.append(c)
        cv2.imwrite(f"{OUT}/T{n:02d}.jpg", np.hstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 88]); d["seg"] = {k: (float(v) if isinstance(v, (int, float, np.floating)) else None) for k, v in m.items() if k != "line"}
    if not d["chip"]:
        i0, it, ih = pk.ix(D, K["take"]), pk.ix(D, K["top"]), pk.ix(D, K["hit"]); hy_ = W[:, 1]; lvl = hy_[i0] + 0.55 * (hy_[it] - hy_[i0]); ib = next((i for i in range(i0, it + 1) if hy_[i] <= lvl), it); ds = [i for i in range(it + 1, ih + 1) if hy_[i] >= hy_[it] + 0.2 * (hy_[i0] - hy_[it]) and hy_[i] <= hy_[i0] - 0.15 * (hy_[i0] - hy_[it])][:3]; tiles = []
        for lab, i in [("back", ib)] + [(f"down{k + 1}", i) for k, i in enumerate(ds)]:
            c, a, b, s, Hh = crop(frame(cap, t[i]), 640); pts = np.array([((W[q, 0] * Hh - a) * s, (W[q, 1] * Hh - b) * s) for q in range(i0, it + 1)], np.int32); cv2.polylines(c, [pts], False, (255, 128, 0), 1, cv2.LINE_AA); tag(c, lab); tiles.append(c)
        im = np.hstack(tiles); cv2.imwrite(f"{OUT}/O{n:02d}.jpg", im if im.shape[1] <= 1990 else cv2.resize(im, (1990, int(im.shape[0] * 1990 / im.shape[1]))), [cv2.IMWRITE_JPEG_QUALITY, 88])
json.dump(idx, open(OUT + "/index.json", "w"), indent=0); print("ok")
