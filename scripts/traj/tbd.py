"""第三版：先有合理的軌跡，再去畫面上找線索（使用者 2026-12-15：畫質不好，不可能一點一點追出整條；要的是合理的近似軌跡）。
1. 站姿（球離腳多遠）→ 這種站姿通常的初速、起飛角（phys.prior_of）
2. 在先驗附近撒一族物理軌跡（初速 × 起飛角 × 左右 × 出手時間 × 地平線），每一條投影到畫面，數有幾格的候選點落在線上
   （track-before-detect：不先決定哪一點是球，整條一起比）；和時間打亂的候選點比（虛無分布）
3. 最好的那一條附近的候選點當線索，連同先驗一起配物理模型（phys.fit_phys）；近的大球（near.py）、追到的小點（track.py）也一起比
每一桿都畫到落地。用法：python scripts/traj/tbd.py 遠的track資料夾 近的track資料夾 輸出資料夾"""
import sys, os, json, math, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *; import phys as PH
CAND = os.path.join(SW, "eval/traj_cand")
def cands(f, S):
    z = np.load(os.path.join(CAND, os.path.basename(f)), allow_pickle=True); C = z["cand"]; C = C[(C[:, 4] >= 3.5) & (C[:, 0] > 0.0) & (C[:, 0] < 1.3)]
    """同一個位置在很多格都出現的是背景的雜訊"""
    key = (np.round(C[:, 1] / (4 * S)).astype(np.int64) << 20) + np.round(C[:, 2] / (4 * S)).astype(np.int64); u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); return C[cnt[inv] <= 3]
def family(pr, free_t=True):
    out = []
    for s in np.linspace(pr["s"][0] - 1.5 * pr["s"][1], pr["s"][0] + 1.5 * pr["s"][1], 7):
        if s < 3: continue
        for th in np.linspace(max(4, pr["th"][0] - 1.6 * pr["th"][1]), pr["th"][0] + 1.6 * pr["th"][1], 7):
            for ph in np.linspace(-12, 12, 9): out.append((float(s), math.radians(th), math.radians(ph)))
    return out
def score(traj_uv, tt, C, fr, S, bx, by):
    """traj_uv：每一格時間的預測位置；回傳對上的候選點索引（一格一個）"""
    hit = []
    for k, t in enumerate(tt):
        ii = fr.get(k)
        if ii is None: continue
        d = np.hypot(C[ii, 1] - traj_uv[k, 0], C[ii, 2] - traj_uv[k, 1]); j = int(d.argmin()); tol = max(4.0 * S, 0.02 * math.hypot(traj_uv[k, 0] - bx, traj_uv[k, 1] - by))
        if d[j] < tol: hit.append(ii[j])
    return hit
def search(r0, m, C, pr, S, rng=None):
    ts_all = np.unique(C[:, 0]); 
    if len(ts_all) < 4: return None
    Cc = C.copy()
    if rng is not None:
        """虛無分布：每一格的候選點換到別的時間"""
        perm = rng.permutation(len(ts_all)); mp = dict(zip(ts_all, ts_all[perm])); Cc[:, 0] = [mp[t] for t in C[:, 0]]
    tt = ts_all; idx = {t: k for k, t in enumerate(tt)}; fr = {}
    for i, t in enumerate(Cc[:, 0]): fr.setdefault(idx[t], []).append(i)
    fr = {k: np.array(v) for k, v in fr.items()}; best = None; bx, by = m["ball"]
    for dyh in (-0.05, 0.0, 0.05):
        cam = PH.cam(r0, dyh)
        for (s, th, ph) in family(pr):
            T = PH.sim(s, th, ph, PH.KL0, 1.35, dt=0.01, ground=False); u, v = PH.proj(cam, T)
            for t0 in (-0.06, -0.03, 0.0, 0.03):
                uv = np.stack([np.interp(tt - t0, T[:, 0], u), np.interp(tt - t0, T[:, 0], v)], 1); h = score(uv, tt, Cc, fr, S, bx, by)
                """要連續：最長一串（中間最多斷兩格）"""
                if len(h) < 3: continue
                ks = sorted(idx[Cc[i, 0]] for i in h); run = cur = 1
                for a, b in zip(ks, ks[1:]):
                    cur = cur + 1 if b - a <= 3 else 1; run = max(run, cur)
                if best is None or run > best[0]: best = (run, h, (s, th, ph, t0, dyh))
    return best
def run(a):
    f, far, near = a; z = np.load(f, allow_pickle=True); m = json.loads(str(z["meta"])); b = os.path.basename(f); H, W = z["g"].shape[1:]; S = max(H, W) / 1280.0; rho = PH.rho_of(m); pr = PH.prior_of(rho)
    r0 = dict(file=b, shape=[H, W], ball=m["ball"], g=dict(h=m["stand"]["h"], pxm=m["stand"]["h"] / 1.55), S=S); o = dict(file=b, club=m["club"], ball=m["ball"], shape=[H, W], rho=rho, prior=pr, found=False, grade="-", method=None); cs = []
    if near and near.get("found") and near.get("w", 0) >= 12: cs.append(("near", near, near["pts"], near["dep"] - (1 + near["dtf"]) * near["fd"], False))
    if far and far.get("found"): cs.append(("far", far, far["pts"], -0.03, True))
    try:
        C = cands(f, S); bst = search(r0, m, C, pr, S); o["tbd"] = bst[0] if bst else 0
        if bst:
            nul = max([(search(r0, m, C, pr, S, np.random.RandomState(k)) or (0,))[0] for k in range(3)]); o["null"] = nul
            if bst[0] >= max(5, nul + 3) and abs(math.degrees(bst[2][2])) < 11.5: cs.append(("tbd", r0, [[float(C[i, 0]), float(C[i, 1]), float(C[i, 2])] for i in sorted(bst[1], key=lambda i: C[i, 0])], bst[2][3], True))
    except Exception as ex:
        import traceback; traceback.print_exc(); o["why"] = repr(ex)[:80]
    best = None
    for how, r, pts, tl, ft in cs:
        try: q = PH.fit_phys(dict(r0, tee=r.get("tee")), pts, tl, ft, prior=pr)
        except Exception as ex:
            import traceback; traceback.print_exc(); continue
        g = q["nin"] >= (4 if how == "tbd" else 5) and q["frac"] >= 0.6 and 3 < q["elev"] < 68 and abs(q["azim"]) < 25
        """順序：近的大球 → 追到的小點 → 先驗搜尋；前面的配得上就不看後面的"""
        if best is None or (g and not best[3]): best = (how, pts, q, g, r.get("tee"))
    if best:
        how, pts, q, g, tee = best; o.update(q); o["method"] = how; o["pts"] = [p[:3] for p in pts]; o["tee"] = tee or m["ball"]; o["S"] = S; o["g"] = r0["g"]; o["found"] = bool(g)
        if g:
            P = np.array(o["pts"])[np.array(q["inl"])]; it = int(P[:, 2].argmin()); apex = it < len(P) - 3 and P[-1, 2] - P[it, 2] > 4 * S; o["grade"] = "A" if (apex or q["tlast"] >= 0.8) else "B"; o["seen"] = q["tlast"]
    return o
if __name__ == "__main__":
    from multiprocessing import Pool
    FAR = {r["file"]: r for r in json.load(open(os.path.join(sys.argv[1], "track.json")))}; NEAR = {r["file"]: r for r in json.load(open(os.path.join(sys.argv[2], "track.json")))}; out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    F = [f for f in files() if os.path.basename(f) in FAR or os.path.basename(f) in NEAR]
    with Pool(15) as P: R = P.map(run, [(f, FAR.get(os.path.basename(f)), NEAR.get(os.path.basename(f))) for f in F], chunksize=1)
    json.dump(R, open(os.path.join(out, "phys.json"), "w"), default=float)
    for r in R: print(r["club"], r["file"][6:-4][-28:], "rho %.2f" % r["rho"], r.get("method"), r["grade"], "tbd %s/%s" % (r.get("tbd"), r.get("null")), ("n %d/%d v %.0f th %.0f az %.0f carry %.0fyd seen %.2f" % (r["nin"], r["npts"], r["speed"], r["elev"], r["azim"], r["carry_yd"], r.get("seen", 0))) if "speed" in r else r.get("why", ""))
