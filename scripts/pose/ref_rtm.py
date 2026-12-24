"""姿勢研究：用另一個比較大的姿勢模型（RTMPose，離線、不上手機）在每一桿的幾個關鍵格再算一次，當「第二個人的意見」和 MediaPipe 比。
    venv/bin/python scripts/pose/ref_rtm.py dense資料夾 輸出.json [第幾份/共幾份]"""
import sys, os, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import posekit as pk; from label_sheet import frame
from rtmlib import BodyWithFeet
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def rawp(club, video):
    d = f"{R}/data/swing/{club}/raw"; m = [x for x in os.listdir(d) if x.lower() == video.lower()]; return f"{d}/{m[0]}" if m else None
part, parts = (map(int, sys.argv[3].split("/")) if len(sys.argv) > 3 else (0, 1)); M = BodyWithFeet(mode="performance", to_openpose=False, backend="onnxruntime", device="cpu"); out = {}
for f in pk.files(sys.argv[1])[part::parts]:
    try: D = pk.load(f)
    except Exception: continue
    K = pk.refine(D); name = D["f"][:-4]; club, rest = name.split("__", 1); video = rest.rsplit("__", 1)[0]; src = None
    for ext in (".mp4", ".mov"):
        src = src or rawp(club, video + ext)
    if not src: continue
    cap = cv2.VideoCapture(src); o = {}
    for nm, tt in (("addr", K["take"] - 0.3), ("addr2", K["take"] - 0.2), ("top", K["top"]), ("mid", (K["top"] + K["hit"]) / 2), ("hit", K["hit"]), ("fin", K["fin"])):
        i = pk.ix(D, tt); fr = frame(cap, D["t"][i])
        if fr is None: continue
        kp, sc = M(fr)
        if len(kp) == 0: continue
        H, W = fr.shape[:2]; c = (D["P"][i, [11, 12, 23, 24]].mean(0) * [H, H]); j = int(np.argmin([np.hypot(*(k[[5, 6, 11, 12]].mean(0) - c)) for k in kp])); o[nm] = dict(i=i, t=float(D["t"][i]), kp=np.round(kp[j] / H, 4).tolist(), sc=np.round(sc[j], 2).tolist())
    out[name] = o; print(name, len(o), flush=True)
    if len(out) % 10 == 0: json.dump(out, open(sys.argv[2], "w"))
json.dump(out, open(sys.argv[2], "w"))
