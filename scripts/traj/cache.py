"""第二階段（軌跡）研究：把每一桿擊球前後的畫面存成快取（原解析度、灰階），之後反覆試演算法不用每次解碼。
data/swing/eval/traj_cache/<球桿>__<名稱>__<擊球秒>.npz：g（T×H×W uint8）、ts（每一格的秒，原檔時間）、bg（擊球前一格彩色）、meta
用法：python scripts/traj/cache.py [--only 片段] [--jobs 12]
"""
import json, os, sys
from multiprocessing import Pool
import cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../ball_model"))
from stand_ball_check import raw_path, SW
OUT = os.path.join(SW, "eval/traj_cache"); PRE, POST = 0.6, 4.0
def name_of(key, hit): return key.replace("/", "__") + "__%.2f" % hit
def swings():
    sw = json.load(open(os.path.join(SW, "truth/swings.json"))); sb = json.load(open(os.path.join(SW, "truth/stand_ball.json"))); out = []
    for k, v in sb.items():
        key, hit = k.split("@"); hit = float(hit); st = None
        cp = os.path.join(SW, "eval/stand_cache", name_of(key, hit) + ".npz")
        out.append(dict(key=key, hit=hit, club=v["club"], ball=v.get("ball") if isinstance(v.get("ball"), list) else None, t_addr=v.get("t_addr"), vis=sw.get(key, {}).get("ball"), stand=cp))
    return out
def run(s):
    p = raw_path(s["key"]); o = os.path.join(OUT, name_of(s["key"], s["hit"]) + ".npz")
    if os.path.exists(o): return o
    cap = cv2.VideoCapture(p); cap.set(cv2.CAP_PROP_POS_MSEC, max(0, (s["hit"] - PRE - 0.5) * 1000)); G = []; TS = []; bg = None
    while True:
        t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000; ok, fr = cap.read()
        if not ok or t > s["hit"] + POST: break
        if t < s["hit"] - PRE: continue
        if bg is None or t < s["hit"] - 0.15: bg = fr
        G.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)); TS.append(t)
    if len(G) < 10: return "FAIL " + s["key"]
    meta = dict(s); 
    try: meta["stand"] = json.loads(str(np.load(s["stand"], allow_pickle=True)["meta"]))
    except Exception: meta["stand"] = None
    np.savez(o, g=np.stack(G), ts=np.array(TS), bg=bg, meta=json.dumps(meta)); return o
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); S = swings(); a = sys.argv
    if "--only" in a: S = [s for s in S if a[a.index("--only") + 1] in s["key"]]
    with Pool(int(a[a.index("--jobs") + 1]) if "--jobs" in a else 10) as P:
        for r in P.imap_unordered(run, S): print(r, flush=True)
