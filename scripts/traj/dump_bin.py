"""（meta 的 guess＝網頁從站姿推的球位、alt＝網頁錄影前找到的球；加 --auto 測試時不用答案的球位，讓程式自己找）
把快取的一桿倒成 node 讀得到的檔（tests/traj_node.js 用）：<輸出>/<名稱>/g.bin（T×H×W 灰階）、bg.bin（RGBA）、meta.json
用法：python scripts/traj/dump_bin.py 輸出資料夾 [--only 片段] [--post 秒]"""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
a = sys.argv; out = a[1]; only = a[a.index("--only") + 1] if "--only" in a else None; post = float(a[a.index("--post") + 1]) if "--post" in a else 9
try: SB = {(r["key"], round(r["hit"], 2)): r for r in json.load(open(os.path.join(SW, "eval/stand_ball.json"))) if "pred" in r}
except Exception: SB = {}
for f in files(only):
    G, ts, bg, m = load(f); n = os.path.basename(f)[:-4]; d = os.path.join(out, n); os.makedirs(d, exist_ok=True); k = ts <= post; G = G[k]; ts = ts[k]
    G.tofile(os.path.join(d, "g.bin")); cv2.cvtColor(bg, cv2.COLOR_BGR2RGBA).tofile(os.path.join(d, "bg.bin"))
    try: pose = json.load(open(os.path.join(SW, "eval/traj_pose", n + ".json")))
    except Exception: pose = []
    st = m.get("stand") or {}; sb = SB.get((m["key"], round(m["hit"], 2))) or {}; H_, W_ = G.shape[1:]; gz = lambda v: [v[0] * W_, v[1] * H_] if v else None
    json.dump(dict(name=n, W=int(G.shape[2]), H=int(G.shape[1]), ts=[float(t) for t in ts], ball=m["ball"], club=m["club"], h=st.get("h"), feet=st.get("feet"), hands=st.get("hands"), zoom=0.7 if "_z70" in n else 1, guess=gz(sb.get("pred")), alt=gz(sb.get("found")), pose=pose), open(os.path.join(d, "meta.json"), "w")); print(n, G.shape, flush=True)
