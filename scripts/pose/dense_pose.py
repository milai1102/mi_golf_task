"""姿勢研究：每一桿從擊球前 2.6 秒到後 2.2 秒，每一格都用單張模式算骨架（網頁用的 lite 和比較準的 full 各一次），存成 npz。
裁切和網頁的 shrinkBox 一樣（照人的範圍裁、放大到 480）。
    python scripts/pose/dense_pose.py keys.json 輸出資料夾 [第幾份/共幾份]"""
import sys, os, json, glob, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def rawp(club, video):
    d = f"{R}/data/swing/{club}/raw"; m = [x for x in os.listdir(d) if x.lower() == video.lower()]; return f"{d}/{m[0] if m else video}"
K = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
part, parts = (map(int, sys.argv[3].split("/")) if len(sys.argv) > 3 else (0, 1))
EV = os.environ.get("EVAL", R + "/data/swing/eval/v511_full")
def mk(name): return vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=f"{R}/reports/vendor/mediapipe/pose_landmarker_{name}.task"), running_mode=vision.RunningMode.IMAGE, num_poses=1))
M = {"lite": mk("lite"), "full": mk("full")}
def bbox(samples, k):
    ta, tb = k["addr"] - 0.2, k["fin"] + 0.8; Z = [z for z in samples if z and ta <= z["t"] <= tb]
    if len(Z) < 3: return None
    g = lambda key, d: [z[key] if z.get(key) is not None and z[key] == z[key] else d for z in Z]
    y0, y1, x0, x1 = min(g("yt", 1)), max(g("yb", 0)), min(g("xl", 1)), max(g("xr", 0)); hh = y1 - y0; mx = max(0.06, (x1 - x0) * 0.35)
    return [max(0, x0 - mx), min(1, x1 + mx), max(0, y0 - hh * 0.2), min(1, y1 + hh * 0.08)]
byv = {}
for s in K:
    if s["kept"]: byv.setdefault((s["club"], s["video"]), []).append(s)
vids = [v for v in sorted(byv) if os.environ.get("ONLY", "") in v[1]][part::parts]
for club, video in vids:
    src = rawp(club, video); ev = json.load(open(f"{EV}/{club}__{os.path.splitext(video)[0]}.json")); cap = cv2.VideoCapture(src)
    for s in byv[(club, video)]:
        o = f"{OUT}/{club}__{os.path.splitext(video)[0]}__{s['k']}.npz"
        if os.path.exists(o): continue
        k = s["keys"]; bx = bbox(ev["samples"], k) or [0, 1, 0, 1]; cap.set(cv2.CAP_PROP_POS_MSEC, max(0, k["hit"] - 2.6) * 1000); T = []; L = {n: [] for n in M}
        while True:
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000; ok, fr = cap.read()
            if not ok or t > k["hit"] + 2.2: break
            vh, vw = fr.shape[:2]; mx, my = (bx[1] - bx[0]) * 0.12, (bx[3] - bx[2]) * 0.06
            x0, x1, y0, y1 = int(max(0, bx[0] - mx) * vw), int(min(1, bx[1] + mx) * vw), int(max(0, bx[2] - my) * vh), int(min(1, bx[3] + my) * vh); sw, sh = max(8, x1 - x0), max(8, y1 - y0)
            if bx[3] - bx[2] > 0.72: x0, y0, sw, sh = 0, 0, vw, vh
            kk = min(2, 480 / max(sw, sh)); im = cv2.resize(fr[y0:y0 + sh, x0:x0 + sw], (max(2, round(sw * kk)), max(2, round(sh * kk))), interpolation=cv2.INTER_AREA if kk < 1 else cv2.INTER_LINEAR)
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im[:, :, ::-1])); T.append(t)
            for n, m in M.items():
                r = m.detect(img); a = np.full((33, 4), np.nan, np.float32)
                if r.pose_landmarks:
                    for i, p in enumerate(r.pose_landmarks[0]): a[i] = [(x0 + p.x * sw) / vw, (y0 + p.y * sh) / vh, p.z, p.visibility if p.visibility is not None else 1]
                L[n].append(a)
        if len(T) < 60: print('SKIP', o, len(T), flush=True); continue
        np.savez_compressed(o, t=np.array(T), lite=np.array(L["lite"]), full=np.array(L["full"]), box=np.array(bx), wh=np.array([vw, vh]), keys=np.array([k[q] for q in ("addr", "take", "top", "hit", "fin")]), chip=s["chip"])
        print(os.path.basename(o), len(T), flush=True)
