"""分人的離線原型，第一步：每一桿站姿前後幾格，照人的範圍裁一塊、算骨架＋人形遮罩（和網頁 pose.js 的 shot() 同一種裁法、同一個姿勢模型）。
網頁裡這一步是 decodeEach ＋ PoseLandmarker（單張模式、開遮罩）；這裡用 Python 的 mediapipe（CPU）代替，因為伺服器上的無頭瀏覽器沒有 GPU 可以輸出遮罩。
輸出（不進版控，影像是真的人）：<out>/<日期>/<HHMM>_<第幾桿>_<k>.png（RGB 裁圖，看圖用）、.rgba、.mask（給 node 讀）＋ index.json（骨架、站姿高度…）
用法：python scripts/swing_who/extract.py 輸出資料夾 日期[,日期…] [--jobs 3] [--res data/swing/eval/v557_full]"""
import glob, json, os, re, sys
from multiprocessing import Pool
import cv2, numpy as np, mediapipe as mp
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
MODEL = os.path.join(ROOT, "reports/vendor/mediapipe/pose_landmarker_%s.task" % arg("--model", "full"))
RES = arg("--res", os.path.join(ROOT, "data/swing/eval/v557_full"))
OFF = [-0.3, -0.15, 0.0]   # 站姿那一格和前面兩格


def box_of(samples, t):
    z = [s for s in samples if s and abs(s["t"] - t) < 0.5 and s.get("ft") and s.get("tp") is not None]
    if not z:
        return None
    s = min(z, key=lambda s: abs(s["t"] - t))
    y0, y1 = s["tp"], s["ft"][1]
    h = y1 - y0
    xs = [s["xl"], s["xr"], s["ft"][0], s["wd"][0], s["cx"]]
    return [min(xs), max(xs), y0 - 0.16 * h, y1 + 0.08 * h, h]


def run(job):
    f, day, out = job
    j = json.load(open(f)); hm = os.path.basename(f).split("swing_" + day + "_")[-1].split("camera_" + day + "_")[-1].split("_")[0].split(".")[0]
    v = j["file"]; cap = cv2.VideoCapture(v); fps = cap.get(5) or 30; rows = []
    opt = mp.tasks.vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=MODEL), running_mode=mp.tasks.vision.RunningMode.IMAGE, output_segmentation_masks=True)
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as lmk:
        for i, S in enumerate(sorted(j["shots"], key=lambda s: s["hit"])):
            ad = (S.get("keys") or {}).get("addr", S["hit"] - 0.8); b = box_of(j["samples"], ad); fr_ = []
            for k, dt in enumerate(OFF):
                cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(round((ad + dt) * fps)))); ok, im = cap.read()
                if not ok or b is None:
                    continue
                H, W = im.shape[:2]; hp = b[4] * H; pad = 0.2 * hp
                x0, x1, y0, y1 = int(max(0, b[0] * W - pad)), int(min(W, b[1] * W + pad)), int(max(0, b[2] * H)), int(min(H, b[3] * H))
                c = im[y0:y1, x0:x1]; s = min(2, 480 / max(c.shape[:2])); c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
                L = None
                if "--full" in sys.argv:   # 和網頁 hitchk.js 的 person() 一樣：整張縮到 480 找人，人太小（不到 12%）或找不到才裁出來再找
                    z = 480 / max(H, W); q = cv2.resize(im, None, fx=z, fy=z, interpolation=cv2.INTER_AREA); r = lmk.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(q, cv2.COLOR_BGR2RGB)))
                    if r.pose_landmarks:
                        L = r.pose_landmarks[0]; ys = [p.y for p in L]
                        if max(ys) - min(ys) < 0.12: L = None
                        else:
                            for p in L: p.x = (p.x * W - x0) / (x1 - x0); p.y = (p.y * H - y0) / (y1 - y0)
                if L is None:
                    r = lmk.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(c, cv2.COLOR_BGR2RGB)))
                    if not r.pose_landmarks:
                        continue
                    L = r.pose_landmarks[0]
                m = r.segmentation_masks[0].numpy_view(); m = m[..., 0] if m.ndim == 3 else m
                n = "%s_%d_%d" % (hm, i + 1, k); cv2.imwrite("%s/%s/%s.png" % (out, day, n), c); cv2.cvtColor(c, cv2.COLOR_BGR2RGBA).tofile("%s/%s/%s.rgba" % (out, day, n)); cv2.resize((np.clip(m, 0, 1) * 255).astype(np.uint8), (c.shape[1], c.shape[0])).tofile("%s/%s/%s.mask" % (out, day, n))
                fr_.append(dict(f=n, w=c.shape[1], h=c.shape[0], s=s, lm=[[round(p.x, 4), round(p.y, 4), round(p.visibility, 3)] for p in L]))
            cu = [c["t"] for c in (j["meta"].get("cuts") or [])]
            rows.append(dict(id="%s_%d" % (hm, i + 1), clip=hm, n=i + 1, hit=S["hit"], addr=ad, chip=S.get("chip"), seg=max(0, sum(1 for c in cu if c <= S["hit"]) - 1) if cu else None, zoom=j["meta"].get("zoom"), when=j["meta"].get("id"), loc=j["meta"].get("loc"), place=re.search(r"_(course|range|home|room)_", os.path.basename(v)).group(1), H=H if b else None, box=b, fr=fr_, club=os.path.basename(f).split("__")[0], video=os.path.basename(v)))
    return rows


if __name__ == "__main__":
    out = sys.argv[1]
    for day in sys.argv[2].split(","):
        os.makedirs(os.path.join(out, day), exist_ok=True)
        fs = sorted(glob.glob("%s/*_%s*.json" % (RES, day)))
        with Pool(int(arg("--jobs", 3))) as p:
            rows = [r for q in p.map(run, [(f, day, out) for f in fs], chunksize=1) for r in q]
        rows.sort(key=lambda r: (r["clip"], r["n"])); json.dump(rows, open("%s/%s/index.json" % (out, day), "w"))
        print(day, len(fs), "段", len(rows), "桿", sum(len(r["fr"]) for r in rows), "格")
