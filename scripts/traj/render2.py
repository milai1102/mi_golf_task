"""畫物理曲線：紅線＝飛行模型算出來的整條軌跡（球座 → 落地或出畫面），黃點＝影片裡追到的球（線索）。
標題：球桿、片段、初速 m/s、起飛角、飛行距離（碼；前面有 ~ ＝這幾個點定不出初速，數字是靠球桿常態給的）。每一類球桿一張總表。
用法：python scripts/traj/render2.py phys.json所在資料夾 輸出資料夾"""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
D, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
def group(r): return ("chip_indoor" if ("z70" in r["file"] or "1222" in r["file"]) else "chip_outdoor") if r["club"] == "chip" else r["club"]
def one(r):
    f = r["file"]; z = np.load(os.path.join(CACHE, f), allow_pickle=True); im = z["bg"].copy(); H, W = im.shape[:2]; S = max(H, W) / 1280.0; bx, by = r.get("tee") or r["ball"]; cv2.circle(im, (int(bx), int(by)), int(9 * S), (255, 255, 255), max(1, int(2 * S)))
    if r.get("found"):
        C = np.array(r["curve"]); keep = (C[:, 1] > -0.2 * W) & (C[:, 1] < 1.2 * W) & (C[:, 2] > -0.3 * H) & (C[:, 2] < 1.2 * H); n = int(np.argmin(keep)) if not keep.all() else len(C); C = C[:max(2, n)]; path = C[:, 1:3].astype(np.int32)
        cv2.polylines(im, [path], False, (0, 0, 0), int(7 * S), cv2.LINE_AA); cv2.polylines(im, [path], False, (40, 40, 255), int(4 * S), cv2.LINE_AA)
        for (t, x, y), ok in zip(r["pts"], r["inl"]):
            if ok: cv2.circle(im, (int(x), int(y)), max(2, int(2.5 * S)), (0, 255, 255), -1, cv2.LINE_AA)
        if n == len(r["curve"]): cv2.circle(im, tuple(path[-1]), int(7 * S), (40, 40, 255), -1, cv2.LINE_AA)
    k = 640 / max(H, W); im = cv2.resize(im, (int(W * k), int(H * k))); tr = r.get("trust", "meas"); txt = (("%s -- (no number)" % r["grade"]) if tr == "none" else "%s %.0fm/s %.0fdeg %s%.0fyd" % (r["grade"], r["speed"], r["elev"], "~" if tr == "prior" else "", r["carry_yd"])) if r.get("found") else "--"
    cv2.rectangle(im, (0, 0), (im.shape[1], 34), (0, 0, 0), -1); cv2.putText(im, f[:-4][-24:], (3, 13), 0, 0.4, (255, 255, 255), 1, cv2.LINE_AA); cv2.putText(im, txt, (3, 29), 0, 0.48, (0, 255, 255), 1, cv2.LINE_AA); cv2.imwrite(os.path.join(OUT, f[:-4] + ".jpg"), im, [1, 86]); return f
if __name__ == "__main__":
    from multiprocessing import Pool
    R = sorted(json.load(open(os.path.join(D, "phys.json"))), key=lambda r: r["file"])
    with Pool(8) as P: P.map(one, R)
    for g in sorted(set(group(r) for r in R)):
        ims = [cv2.imread(os.path.join(OUT, r["file"][:-4] + ".jpg")) for r in R if group(r) == g]; cell = (360, 640); tiles = []
        for i in ims:
            h, w = i.shape[:2]; k = min(cell[0] / w, cell[1] / h); j = cv2.resize(i, (int(w * k), int(h * k))); t = np.zeros((cell[1], cell[0], 3), np.uint8); t[:j.shape[0], :j.shape[1]] = j; tiles.append(t)
        n = 6; tiles += [np.zeros_like(tiles[0])] * ((n - len(tiles) % n) % n); cv2.imwrite(os.path.join(OUT, "_sheet_%s.jpg" % g), np.vstack([np.hstack(tiles[i:i + n]) for i in range(0, len(tiles), n)]), [1, 80])
    print("ok")
