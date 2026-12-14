"""疊加法（真正的 track-before-detect）：不先取候選點。每一條假設的物理軌跡，把它經過的每一格位置上
「這一格和前後幾格的差」（除以那個位置平常的起伏）加起來；球在單格裡低於門檻，沿著對的軌跡加 40 格會浮出來。
分數和同一族其他軌跡比（中位數、MAD）。用法：python scripts/traj/stack.py 輸出資料夾 [--only 片段]"""
import sys, os, json, math, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *; import phys as PH
def run(f):
    G, ts, bg, m = load(f); b = os.path.basename(f); H, W = G.shape[1:]; S = max(H, W) / 1280.0; o = dict(file=b, club=m["club"])
    try:
        rho = PH.rho_of(m); pr = PH.prior_of(rho); r0 = dict(file=b, shape=[H, W], ball=m["ball"], g=dict(h=m["stand"]["h"], pxm=m["stand"]["h"] / 1.55)); bx, by = m["ball"]
        K = [i for i in range(len(ts)) if 0.03 <= ts[i] <= 0.9]; y1 = int(min(H, by + 10)); R = np.stack([resid(G, i, 2, 2)[:y1].astype(np.float32) for i in K]); sd = R.std(0) + 1.5 * 1.0; Z = R / sd[None]; k3 = np.ones((3, 3), np.uint8)
        """人和球桿那一側整個不看（第四輪：不遮的話疊到的是送桿的手和球桿）：肩、臀、手、腳最靠球的那一點再往球那邊 0.08 個站姿高度"""
        st = m["stand"]; hh = st["h"]; px = np.array([np.array(st[k]).reshape(-1, 2)[:, 0] for k in ("hands", "feet", "sh", "hip")]).ravel(); left = np.median(px) < bx; edge = (px.max() + 0.08 * hh) if left else (px.min() - 0.08 * hh)
        if left: Z[:, :, :int(max(0, edge))] = 0
        else: Z[:, :, int(min(W, edge)):] = 0
        o["edge"] = float(edge); o["left"] = bool(left)
        ZP = np.stack([cv2.dilate(z, k3) for z in Z]); ZN = np.stack([cv2.dilate(-z, k3) for z in Z]); tt = ts[K]; n = len(K); kk = np.arange(n); sc = []; par = []
        for dyh in (-0.05, 0.0, 0.05):
            cam = PH.cam(r0, dyh)
            for s in np.linspace(max(4, pr["s"][0] - 1.5 * pr["s"][1]), pr["s"][0] + 1.5 * pr["s"][1], 7):
                for th in np.linspace(max(4, pr["th"][0] - 1.6 * pr["th"][1]), pr["th"][0] + 1.6 * pr["th"][1], 8):
                    for ph in np.linspace(-10, 10, 11):
                        T = PH.sim(float(s), math.radians(th), math.radians(ph), PH.KL0, 1.0, dt=0.01, ground=False); u, v = PH.proj(cam, T)
                        for t0 in (-0.05, -0.025, 0.0, 0.025):
                            x = np.interp(tt - t0, T[:, 0], u); y = np.interp(tt - t0, T[:, 0], v); ok = ((x > edge) if left else (x < edge)) & (x >= 0) & (x < W) & (y >= 0) & (y < y1) & (np.hypot(x - bx, y - by) > 25 * S) & (tt - t0 > 0.01)
                            if ok.sum() < 6: continue
                            xi = x[ok].astype(int); yi = y[ok].astype(int); ki = kk[ok]; a = float(ZP[ki, yi, xi].sum()); c = float(ZN[ki, yi, xi].sum()); sc.append(max(a, c) / math.sqrt(ok.sum())); par.append((float(s), float(th), float(ph), t0, dyh, int(ok.sum()), 1 if a >= c else -1))
        sc = np.array(sc); med = np.median(sc); mad = 1.4826 * np.median(np.abs(sc - med)) + 1e-6; i = int(sc.argmax()); o.update(rho=rho, sig=float((sc[i] - med) / mad), best=par[i], n=len(sc))
        """最好那一條在 0.3 秒的畫面位置（拿來和已經確定的結果比）"""
        s, th, ph, t0, dyh = par[i][:5]; cam = PH.cam(r0, dyh); T = PH.sim(s, math.radians(th), math.radians(ph), PH.KL0, 0.6, ground=False); u, v = PH.proj(cam, T); o["p03"] = [float(np.interp(0.3, T[:, 0], u)), float(np.interp(0.3, T[:, 0], v))]; o["H"] = H
    except Exception as ex:
        import traceback; traceback.print_exc(); o["why"] = repr(ex)[:80]
    return o
if __name__ == "__main__":
    from multiprocessing import Pool
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); a = sys.argv; only = a[a.index("--only") + 1] if "--only" in a else None
    F = [f for f in files(only) if json.loads(str(np.load(f, allow_pickle=True)["meta"]))["ball"]]
    with Pool(8) as P: R = P.map(run, F, chunksize=1)
    json.dump(R, open(os.path.join(out, "stack.json"), "w"))
    V = {r["file"]: r for r in json.load(open(os.path.join(SW, "eval/traj_v3/phys.json")))}
    E = json.load(open(os.path.join(SW, 'truth/traj_eye_v3.json'))); agree = []
    for r in R:
        v = V.get(r["file"], {}); d = None
        if v.get("found") and "p03" in r:
            C = np.array(v["curve"]); t = C[:, 0]; d = math.hypot(np.interp(0.3, t, C[:, 1]) - r["p03"][0], np.interp(0.3, t, C[:, 2]) - r["p03"][1]) / r["H"]
        if d is not None and E.get(r["file"][:-4], {}).get("eye") == "ok" and r["club"] != "chip" and v.get("method") == "far": agree.append((d, r.get("sig", 0)))
        print(r["club"], r["file"][6:-4][-26:], "sig %.1f" % r.get("sig", 0), "v3", v.get("method"), v.get("grade"), "d03 %s" % ("-" if d is None else "%.3f" % d), r.get("best", r.get("why")))
    A = np.array(agree); print("VALID n", len(A), "d03<0.04:", int((A[:, 0] < 0.04).sum()), "d03<0.08:", int((A[:, 0] < 0.08).sum()), "median d03 %.3f" % np.median(A[:, 0]), "sig of agree", np.round(np.sort(A[A[:, 0] < 0.04, 1]), 1), "sig of disagree", np.round(np.sort(A[A[:, 0] >= 0.08, 1]), 1))
