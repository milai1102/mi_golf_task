"""姿勢研究：站姿、頂點、下桿中段、擊球四格的人形遮罩（MediaPipe 的分割），存每一列人的最左、最右邊（背的線、臀部最後面的點用）。
    python scripts/pose/seg_edge.py dense資料夾 輸出資料夾 [第幾份/共幾份]"""
import sys, os, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import posekit as pk; from label_sheet import rawp, frame
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); part, parts = (map(int, sys.argv[3].split("/")) if len(sys.argv) > 3 else (0, 1))
M = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=f"{R}/reports/vendor/mediapipe/pose_landmarker_lite.task"), running_mode=vision.RunningMode.IMAGE, num_poses=1, output_segmentation_masks=True))
for f in pk.files(sys.argv[1])[part::parts]:
    o = f"{OUT}/{os.path.basename(f)}"
    if os.path.exists(o): continue
    try: D = pk.load(f)
    except Exception: continue
    K = pk.refine(D); name = D["f"][:-4]; club, rest = name.split("__", 1); video = rest.rsplit("__", 1)[0]; cap = cv2.VideoCapture(rawp(club, video)); bx = np.load(f)["box"]; res = {}
    for nm, tt in (("addr", K["take"] - 0.3), ("top", K["top"]), ("mid", (K["top"] + K["hit"]) / 2), ("hit", K["hit"])):
        i = pk.ix(D, tt); fr = frame(cap, D["t"][i])
        if fr is None: continue
        vh, vw = fr.shape[:2]; mx, my = (bx[1] - bx[0]) * 0.12, (bx[3] - bx[2]) * 0.06; x0, x1, y0, y1 = int(max(0, bx[0] - mx) * vw), int(min(1, bx[1] + mx) * vw), int(max(0, bx[2] - my) * vh), int(min(1, bx[3] + my) * vh); sw, sh = max(8, x1 - x0), max(8, y1 - y0)
        kk = min(2, 480 / max(sw, sh)); im = cv2.resize(fr[y0:y0 + sh, x0:x0 + sw], (max(2, round(sw * kk)), max(2, round(sh * kk))), interpolation=cv2.INTER_AREA if kk < 1 else cv2.INTER_LINEAR)
        r = M.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im[:, :, ::-1])))
        if not r.segmentation_masks: continue
        m = r.segmentation_masks[0].numpy_view() > 0.5; n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); 
        if n < 2: continue
        m = lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); ys = np.where(m.any(1))[0]; E = np.full((m.shape[0], 2), np.nan)
        for y in ys: xs = np.where(m[y])[0]; E[y] = [xs[0], xs[-1]]
        yy = (y0 + (np.arange(m.shape[0]) + 0.5) / kk) / vh; res[nm] = np.column_stack([yy, (x0 + E[:, 0] / kk) / vh, (x0 + (E[:, 1] + 1) / kk) / vh, np.full(len(yy), i)])
    np.savez_compressed(o, **res); print(os.path.basename(o), list(res), flush=True)
