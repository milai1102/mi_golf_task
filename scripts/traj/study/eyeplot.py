"""線、程式追到的點、離線另外找到的球畫在一起（只畫幾何，不畫影像）：看後段球真的往哪裡去。
用法：python eyeplot.py all.json eye.json 輸出.png 名稱片段[,…] [--alt 另一份 all.json]"""
import sys, json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
a = sys.argv; R = {r["name"]: r for r in json.load(open(a[1]))}; E = json.load(open(a[2])); keys = a[4].split(","); ALT = {r["name"]: r for r in json.load(open(a[a.index("--alt") + 1]))} if "--alt" in a else {}
N = [n for k in keys for n in R if k in n and R[n].get("phys") and n in E]; c = min(4, len(N)); rows = (len(N) + c - 1) // c; fig, ax = plt.subplots(rows, c, figsize=(5 * c, 5.6 * rows), squeeze=False)
for i, n in enumerate(N):
    r = R[n]; q = r["phys"]; e = E[n]; x = ax[i // c][i % c]; C = np.array(r["curve"]); P = np.array([p for p, ok in zip(r["pts"], q["inl"]) if ok]); Q = np.array(e["pts"]) if e.get("pts") else np.zeros((0, 4))
    x.plot(C[:, 1], C[:, 2], "r-", lw=1, label="line"); 
    if n in ALT and ALT[n].get("curve"): C2 = np.array(ALT[n]["curve"]); x.plot(C2[:, 1], C2[:, 2], "b-", lw=1, label="alt")
    if len(Q): s = x.scatter(Q[:, 1], Q[:, 2], c=Q[:, 0], s=14, cmap="viridis", label="offline ball")
    x.plot(P[:, 1], P[:, 2], "k+", ms=5, label="tracked"); pts = np.vstack([P[:, 1:3]] + ([Q[:, 1:3]] if len(Q) else [])); m = 60
    x.set_xlim(pts[:, 0].min() - m, pts[:, 0].max() + m); x.set_ylim(pts[:, 1].max() + m, pts[:, 1].min() - m); x.set_aspect("equal"); x.set_title("%s %s\n%.0f yd %s seen %.2f / ball to %.2f s" % (r.get("club"), n[-22:], q["carry_yd"], q.get("trust"), q.get("tlast") or 0, Q[-1, 0] if len(Q) else 0), fontsize=9)
    if i == 0: x.legend(fontsize=7)
plt.tight_layout(); plt.savefig(a[3], dpi=70)
