"""網頁用的 src/web/caddie/fillmiss.js 和 fill.py 逐題比（真的球洞、真的打球位置），並量 JavaScript 一題幾毫秒。題目檔放在暫存資料夾，不進版控。"""
import json, os, subprocess
import data as D, sim, cases as C, fill as F

Q = []
for h, sc, rm, cl, tm, _ in sim.jobs("test", []):
    q = C.question(h, rm); q.pop("geo"); z = F.fill(q, cl); Q.append([q, cl, z["alloc"], z["p"], [x["p"] for x in z["pts"]]])
f = os.path.join(D.TMP, "js_q.json"); json.dump(Q, open(f, "w"))
print(subprocess.run(["node", os.path.join(D.REPO, "tests/fillmiss_node.js"), f], capture_output=True, text=True).stdout)
