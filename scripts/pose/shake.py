"""姿勢研究：站姿那一格到頂點、擊球那一格，背景（人以外）平移了多少（手持的鏡頭晃動）。單位：畫面高。
    python scripts/pose/shake.py dense資料夾 輸出.json [第幾份/共幾份]"""
import sys, os, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import posekit as pk; from label_sheet import rawp, frame
SR = 30
part, parts = (map(int, sys.argv[3].split("/")) if len(sys.argv) > 3 else (0, 1)); out = {}
def bgshift(a, b, box):
    """a→b 背景的位移（像素，縮小後）：人的範圍塗掉，分成 4×6 塊各自找位移，取中位數"""
    H, W = a.shape; x0, x1, y0, y1 = box; res = []
    for gy in range(8):
        for gx in range(5):
            px, py = int((gx + 0.5) * W / 5), int((gy + 0.5) * H / 8); hw = 24
            if x0 - 10 < px < x1 + 10 and y0 - 10 < py < y1 + 10: continue
            if px - hw - SR < 0 or px + hw + SR >= W or py - hw - SR < 0 or py + hw + SR >= H: continue
            t = a[py - hw:py + hw, px - hw:px + hw]
            if t.std() < 6: continue
            r = cv2.matchTemplate(b[py - hw - SR:py + hw + SR, px - hw - SR:px + hw + SR], t, cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(r)
            if mv > 0.7: res.append((ml[0] - SR, ml[1] - SR))
    return (float(np.median([r[0] for r in res])), float(np.median([r[1] for r in res])), len(res)) if len(res) >= 3 else (np.nan, np.nan, len(res))
ONLY = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
for f in pk.files(sys.argv[1])[part::parts]:
    if ONLY and not any(o in f for o in ONLY): continue
    try: D = pk.load(f)
    except Exception: continue
    K = pk.refine(D); name = D["f"][:-4]; club, rest = name.split("__", 1); video = rest.rsplit("__", 1)[0]; cap = cv2.VideoCapture(rawp(club, video)); bx = np.load(f)["box"]; G = {}
    for nm, tt in (("addr", K["take"] - 0.3), ("top", K["top"]), ("hit", K["hit"])):
        fr = frame(cap, D["t"][pk.ix(D, tt)])
        if fr is not None: G[nm] = cv2.cvtColor(cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    if "addr" not in G: continue
    box = (bx[0] * 270, bx[1] * 270, bx[2] * 480, bx[3] * 480); o = {}
    for nm in ("top", "hit"):
        if nm in G: dx, dy, n = bgshift(G["addr"], G[nm], box); o[nm] = [dx / 480, dy / 480, n]
    out[name] = o; print(name, o, flush=True)
json.dump(out, open(sys.argv[2], "w"))
