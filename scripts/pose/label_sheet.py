"""姿勢研究：人工看關鍵畫面、看關節用的小圖。每一桿兩張：
  K??.jpg  上排＝校正後的頂點前後各 4 格，下排＝校正後的擊球前後各 4 格（格子上寫相對第幾格），不畫骨架
  J??.jpg  站姿、頂點、下桿中段、擊球、收桿 五格，畫上 lite（黃）和 full（青）的關節
    python scripts/pose/label_sheet.py dense資料夾 輸出資料夾 每類幾桿 [seed]"""
import sys, os, json, random, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import posekit as pk
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def rawp(club, video):
    d = f"{R}/data/swing/{club}/raw"; m = [x for x in os.listdir(d) if os.path.splitext(x)[0].lower() == os.path.splitext(video)[0].lower()]; return f"{d}/{m[0]}" if m else None
def frame(cap, t):
    """要哪一格就拿到哪一格：OpenCV 跳格會早一兩格，所以跳到前面一點、往後一格一格讀到那個時間"""
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t - 0.2) * 1000)
    for _ in range(40):
        rep = cap.get(cv2.CAP_PROP_POS_MSEC); ok, f = cap.read()
        if not ok: return None
        if rep >= t * 1000 - 8: return f
    return None
BONES = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24), (23, 25), (25, 27), (24, 26), (26, 28), (27, 31), (28, 32)]
if __name__ == "__main__":
    FS = pk.files(sys.argv[1]); OUT = sys.argv[2]; EXC = [l.strip() for l in open(os.environ["EXCLUDE"]) if l.strip()] if os.environ.get("EXCLUDE") else [];   N = int(sys.argv[3]); random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 7); os.makedirs(OUT, exist_ok=True); pick = []
    for club in ("driver", "hybrid", "iron", "chip"):
        A = [f for f in FS if os.path.basename(f).startswith(club + "__") and not any(x in f for x in EXC)]; random.shuffle(A); seen = set()
        for f in A:
            v = os.path.basename(f).rsplit("__", 1)[0]
            if v in seen: continue
            seen.add(v); pick.append(f)
            if len(seen) >= N: break
    idx = []
    for n, f in enumerate(pick):
        D = pk.load(f); Df = pk.load(f, "full"); K = pk.refine(D); name = D["f"][:-4]; club, rest = name.split("__", 1); video = rest.rsplit("__", 1)[0]; cap = cv2.VideoCapture(rawp(club, video)); t = D["t"]; P = D["P"]
        ia, ifn = pk.ix(D, K["take"] - 0.3), pk.ix(D, K["fin"]); X = P[ia:ifn + 1].reshape(-1, 2); X = X[np.isfinite(X).all(1)]; x0, y0 = X.min(0); x1, y1 = X.max(0); hh = y1 - y0; cx = (x0 + x1) / 2; half = max((x1 - x0) / 2 + 0.25 * hh, 0.45 * hh)
        def crop(fr):
            H, W = fr.shape[:2]; a, b, c, d = int(max(0, cx - half) * H), int(min(W / H, cx + half) * H), int(max(0, y0 - 0.22 * hh) * H), int(min(1, y1 + 0.12 * hh) * H); return fr[c:d, a:b], a, c
        rows = []
        for nm in ("top", "hit"):
            i0 = pk.ix(D, K[nm]); tiles = []
            for d in range(-4, 5):
                i = i0 + d
                if i < 0 or i >= len(t): continue
                fr = frame(cap, t[i]); c, _, _ = crop(fr); s = 400 / c.shape[0]; c = cv2.resize(c, (int(c.shape[1] * s), 400), interpolation=cv2.INTER_AREA); cv2.rectangle(c, (0, 0), (60, 28), (0, 0, 0), -1); cv2.putText(c, f"{nm[0]}{d:+d}", (3, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255) if d == 0 else (255, 255, 255), 2); tiles.append(c)
            rows.append(np.hstack(tiles))
        w = max(r.shape[1] for r in rows); im = np.vstack([np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows])
        if im.shape[1] > 1990: im = cv2.resize(im, (1990, int(im.shape[0] * 1990 / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f"{OUT}/K{n:02d}.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 82]); tiles = []
        for nm, tt in (("addr", K["take"] - 0.3), ("top", K["top"]), ("mid", (K["top"] + K["hit"]) / 2), ("hit", K["hit"]), ("fin", K["fin"])):
            i = pk.ix(D, tt); fr = frame(cap, t[i]); H = fr.shape[0]; c, a, b = crop(fr); c = c.copy(); s = 620 / c.shape[0]; c = cv2.resize(c, (int(c.shape[1] * s), 620), interpolation=cv2.INTER_AREA)
            for DD, col in ((Df, (255, 255, 0)), (D, (0, 255, 255))):
                Q = (DD["P"][i] * H - [a, b]) * s
                if not np.isfinite(Q).all(): continue
                for p, q in BONES: cv2.line(c, tuple(Q[p].astype(int)), tuple(Q[q].astype(int)), col, 1, cv2.LINE_AA)
                for j in (0, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28): cv2.circle(c, tuple(Q[j].astype(int)), 4, col, -1 if DD is D else 1, cv2.LINE_AA)
            cv2.rectangle(c, (0, 0), (70, 28), (0, 0, 0), -1); cv2.putText(c, nm, (3, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2); tiles.append(c)
        im = np.hstack(tiles)
        if im.shape[1] > 1990: im = cv2.resize(im, (1990, int(im.shape[0] * 1990 / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f"{OUT}/J{n:02d}.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 85])
        idx.append(dict(n=n, name=name, club=club, chip=D["chip"], K={k: float(v) for k, v in K.items() if k != "fine"}, fine=bool(K["fine"]), K0={k: float(v) for k, v in D["keys"].items()}, fd=float(np.median(np.diff(t)))))
    json.dump(idx, open(f"{OUT}/index.json", "w"), indent=0); print(len(idx))
