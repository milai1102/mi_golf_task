"""追到的點只是線索；畫出來的是物理曲線（使用者 2026-12-15）。
把每一桿追到的點（track.py 遠的小點、near.py 近的大球）套進飛行模型：初速、起飛角、左右方向（＋升力），
模擬整條飛行（重力＋阻力＋升力）到落地，投影回畫面。輸出每一桿的初速、起飛角、飛行距離和曲線。
相機：從後面拍、當作水平（地平線在畫面中間；算出來的相機高度不合理就用 1.1 公尺），焦距 0.79×畫面高（檔名 _z70 的 ×0.7），
球離相機多遠用站姿的高度估（站姿約 1.55 公尺）。
用法：python scripts/traj/phys.py 遠的track資料夾 近的track資料夾 輸出資料夾"""
import sys, os, json, math, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
G_ = 9.81; KD = 0.0045; KL0 = 0.003
def cam(r, dyh=0.0):
    H, W = r["shape"]; f = 0.79 * H * (0.7 if "_z70" in r["file"] else 1.0); pxm = r["g"]["h"] / 1.55; bx, by = r.get("tee") or r["ball"]; yh = H / 2.0; ch = (by - yh) / pxm
    if not 0.6 <= ch <= 1.6: ch = 1.1; yh = by - ch * pxm
    yh += dyh * H; ch = (by - yh) / pxm
    return dict(f=f, pxm=pxm, Z0=f / pxm, cx=W / 2.0, yh=yh, camH=ch, bx=bx, by=by, X0=(bx - W / 2.0) / pxm, W=W, H=H)
def sim(s, th, ph, kl, tmax, dt=0.01, ground=True):
    """回傳每 dt 一點的 (t, x, y, z)；落地（y<0）就停"""
    vx = s * math.cos(th) * math.sin(ph); vy = s * math.sin(th); vz = s * math.cos(th) * math.cos(ph); x = y = z = 0.0; out = [(0.0, 0.0, 0.0, 0.0)]; t = 0.0
    while t < tmax:
        for _ in range(2):
            h = dt / 2; v = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-9; hz = math.sqrt(vx * vx + vz * vz) + 1e-9
            """升力：垂直速度、在鉛直面內朝上"""
            lx, ly, lz = -vy * vx / hz / v, hz / v, -vy * vz / hz / v; ax = -KD * v * vx + kl * v * v * lx; ay = -G_ - KD * v * vy + kl * v * v * ly; az = -KD * v * vz + kl * v * v * lz
            vx += ax * h; vy += ay * h; vz += az * h; x += vx * h; y += vy * h; z += vz * h
        t += dt; out.append((t, x, y, z))
        if ground and y < 0 and t > 0.05: break
    return np.array(out)
def proj(C, T):
    Z = C["Z0"] + T[:, 3]; return C["cx"] + C["f"] * (C["X0"] + T[:, 1]) / Z, C["yh"] - C["f"] * (T[:, 2] - C["camH"]) / Z
def nm(fun, x0, step, it=260):
    """Nelder–Mead（這個環境沒有 scipy）"""
    n = len(x0); S = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[i] * step[i] for i in range(n)]; F = [fun(s) for s in S]
    for _ in range(it):
        o = np.argsort(F); S = [S[i] for i in o]; F = [F[i] for i in o]; c = np.mean(S[:-1], axis=0); xr = c + (c - S[-1]); fr = fun(xr)
        if fr < F[0]:
            xe = c + 2 * (c - S[-1]); fe = fun(xe); S[-1], F[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < F[-2]: S[-1], F[-1] = xr, fr
        else:
            xc = c + 0.5 * (S[-1] - c); fc = fun(xc)
            if fc < F[-1]: S[-1], F[-1] = xc, fc
            else:
                S = [S[0]] + [S[0] + 0.5 * (s - S[0]) for s in S[1:]]; F = [F[0]] + [fun(s) for s in S[1:]]
        if abs(F[-1] - F[0]) < 1e-7: break
    i = int(np.argmin(F)); return S[i], F[i]
def rho_of(m):
    """球離兩腳中間多遠 ÷ 站姿高度：球桿越長站得越遠（切球 0.33、鐵桿 0.42、鐵木桿 0.49、一號木 0.61；2026-12-15 的 119 桿）"""
    st = m["stand"]; fx = float(np.mean(np.array(st["feet"]).reshape(-1, 2)[:, 0])); return abs(m["ball"][0] - fx) / st["h"]
def prior_of(rho):
    """站姿 → 合理的初速、起飛角（平均、標準差）。不是量到的，是「這種站姿通常打多遠」"""
    if rho < 0.37: return dict(s=(11.0, 6.0), th=(22.0, 14.0), kind="chip")
    xs = [0.37, 0.42, 0.49, 0.61, 0.70]; return dict(s=(float(np.interp(rho, xs, [38, 46, 54, 62, 64])), 6.0), th=(float(np.interp(rho, xs, [26, 20, 15, 12, 12])), 4.5), kind="full")
def fit_phys(r, pts, tl, free_t, prior=None, wp=0.15):
    """pts: (t, x, y)；tl：出手的時間（near 量得到；遠的不準，free_t 時一起找）"""
    C = cam(r); P = np.array(pts)[:, :3]; S = r.get("S", 1.0); d0 = np.hypot(P[:, 1] - C["bx"], P[:, 2] - C["by"]); tol = np.maximum(3.0 * S, 0.012 * d0); long_ = (P[-1, 0] - P[0, 0]) > 0.8
    def model(x, tt):
        s, th, ph, kl, t0 = x[0], x[1], x[2], (x[4] if long_ else KL0), (x[3] if free_t else tl); Cc = cam(r, x[5]); T = sim(s, th, ph, kl, max(0.05, float(tt.max() - t0) + 0.03), ground=False); u, v = proj(Cc, T); return np.interp(tt - t0, T[:, 0], u), np.interp(tt - t0, T[:, 0], v)
    def loss(x, Q=None):
        """穩健的誤差＋合理範圍的懲罰：相機的地平線可以上下挪一點（不知道相機有沒有水平），起飛角太低、球速太快都要付代價"""
        Q = P if Q is None else Q
        if not (1.5 < x[0] < 90 and 0.02 < x[1] < 1.25 and abs(x[2]) < 0.7 and abs(x[5]) < 0.2) or (free_t and not -0.15 < x[3] < 0.1) or (long_ and not 0 <= x[4] <= 0.008): return 1e9
        u, v = model(x, Q[:, 0]); tq = np.maximum(3.0 * S, 0.012 * np.hypot(Q[:, 1] - C["bx"], Q[:, 2] - C["by"])); rr = np.hypot(u - Q[:, 1], v - Q[:, 2]) / tq
        return float(np.log1p(rr * rr).mean()) + 0.3 * (x[5] / 0.06) ** 2 + 0.2 * max(0.0, (math.radians(8) - x[1]) / math.radians(4)) ** 2 + (0.2 * max(0.0, (x[0] - 72) / 8) ** 2 if prior is None else wp * (((x[0] - prior['s'][0]) / prior['s'][1]) ** 2 + ((math.degrees(x[1]) - prior['th'][0]) / prior['th'][1]) ** 2))
    """點多的時候讓資料說話，先驗只在線索少的時候拉住"""
    wp = wp if len(P) < 12 else wp * (12.0 / len(P)) ** 2
    best = None; inits = []
    """先用線性的式子估一個起點：U(1+ct)=at、Y(1+ct)=bt+et²（e＝重力，已知），換成初速、仰角、方向"""
    e = 0.5 * G_ * C["pxm"]; Q = P[P[:, 0] <= P[0, 0] + 0.5]
    for t0 in (np.arange(-0.12, 0.07, 0.01) if free_t else [tl]):
        t = Q[:, 0] - t0
        if t.min() <= 0.004: continue
        U = Q[:, 1] - C["bx"]; Y = Q[:, 2] - C["by"]; A = np.zeros((2 * len(Q), 3)); y = np.zeros(2 * len(Q)); A[0::2, 0] = -t; A[0::2, 2] = U * t; y[0::2] = -U; A[1::2, 1] = -t; A[1::2, 2] = Y * t; y[1::2] = e * t * t - Y; sol, res = np.linalg.lstsq(A, y, rcond=None)[:2]; a_, b_, c_ = sol
        if c_ <= 0.02: continue
        vz = c_ * C["Z0"]; vx = (a_ + (C["bx"] - C["cx"]) * c_) / C["pxm"]; vy = -(b_ + (C["by"] - C["yh"]) * c_) / C["pxm"]; s_ = math.sqrt(vx * vx + vy * vy + vz * vz); inits.append([min(95, max(2, s_)), min(1.2, max(0.03, math.atan2(vy, math.hypot(vx, vz)))), max(-0.6, min(0.6, math.atan2(vx, vz))), t0, KL0, 0.0])
    for x0 in inits:
        x, fv = nm(loss, x0, [x0[0] * 0.15, 0.08, 0.04, 0.01, 0.001, 0.02], it=100)
        if best is None or fv < best[1]: best = (x, fv)
    if prior: inits.append([prior['s'][0], math.radians(prior['th'][0]), 0.0, tl, KL0, 0.0])
    for s0 in (6, 12, 25, 45, 65):
        for th0 in (0.2, 0.45, 0.8):
            x0 = [s0, th0, 0.0, tl, KL0, 0.0]; st = [s0 * 0.3, 0.15, 0.08, 0.03, 0.002, 0.03]; x, fv = nm(loss, x0, st, it=120)
            if best is None or fv < best[1]: best = (x, fv)
    x, fv = nm(loss, best[0], [best[0][0] * 0.1, 0.05, 0.03, 0.01, 0.001, 0.01], it=400)
    """尾巴被別的東西帶走的切掉：連三格離曲線太遠之後的都不要，再配一次"""
    u, v = model(x, P[:, 0]); rr = np.hypot(u - P[:, 1], v - P[:, 2]) / tol; ok = rr < 2.5; cut = len(P)
    for i in range(4, len(P) - 2):
        if not ok[i] and not ok[i + 1] and not ok[i + 2]: cut = i; break
    if cut < len(P) and cut >= 5:
        P2 = P[:cut]; x, fv = nm(lambda z: loss(z, P2), x, [x[0] * 0.1, 0.05, 0.03, 0.01, 0.001, 0.01], it=400); u, v = model(x, P[:, 0]); rr = np.hypot(u - P[:, 1], v - P[:, 2]) / tol; ok = rr < 2.5; ok[cut:] = False
    s, th, ph = float(x[0]), float(x[1]), float(x[2]); kl = float(x[4]) if long_ else KL0; t0 = float(x[3]) if free_t else tl; C = cam(r, x[5]); T = sim(s, th, ph, kl, 12.0)
    """硬限制（使用者 2026-12-15）：飛行距離最多 250 碼；超過就把初速往下調到剛好"""
    while math.hypot(T[-1, 1], T[-1, 3]) > 250 / 1.09361 and s > 5: s *= 0.985; T = sim(s, th, ph, kl, 12.0)
    u, v = proj(C, T); carry = float(math.hypot(T[-1, 1], T[-1, 3])); nin = int(ok.sum()); tlast = float(P[ok][-1, 0] - t0) if nin else 0.0
    return dict(speed=s, elev=math.degrees(th), azim=math.degrees(ph), kl=kl, t0=t0, carry_m=carry, carry_yd=carry * 1.09361, apex_m=float(T[:, 2].max()), tflight=float(T[-1, 0]), nin=nin, npts=len(P), frac=nin / max(1, min(len(P), cut)), rms=float(np.sqrt((np.minimum(rr[ok], 9) ** 2).mean())) if nin else 9.0, tlast=tlast, curve=[[float(a), float(b), float(c)] for a, b, c in zip(T[:, 0], u, v)], inl=[bool(o) for o in ok], camH=C["camH"], Z0=C["Z0"], dyh=float(x[5]), yh=C["yh"])
def good(q): return q["nin"] >= 5 and q["frac"] >= 0.6 and 2 < q["speed"] < 88 and 3 < q["elev"] < 68 and abs(q["azim"]) < 30
def run(a):
    """近的大球（分數夠）和遠的小點都套物理模型，挑配得上、點多的"""
    f, far, near = a; base = far or near; o = dict(file=f, club=base["club"], ball=base["ball"], shape=base.get("shape"), method=None, found=False, grade="-"); best = None
    for how, r in (("near", near), ("far", far)):
        if not r or not r.get("found") or (how == "near" and r.get("w", 0) < 12): continue
        try:
            q = fit_phys(r, r["pts"], r["dep"] - (1 + r["dtf"]) * r["fd"], False) if how == "near" else fit_phys(r, r["pts"], -0.03, True)
        except Exception as ex:
            import traceback; traceback.print_exc(); o["why"] = repr(ex)[:80]; continue
        if best is None or (good(q), q["nin"]) > (good(best[2]), best[2]["nin"]): best = (how, r, q)
    if best is None: return o
    how, r, q = best; o.update(q); o["method"] = how; o["pts"] = [p[:3] for p in r["pts"]]; o["tee"] = r.get("tee") or r["ball"]; o["S"] = r.get("S", 1.0); o["g"] = r["g"]; o["found"] = bool(good(q))
    if o["found"]:
        P = np.array(o["pts"])[np.array(q["inl"])]; it = int(P[:, 2].argmin()); apex = it < len(P) - 3 and P[-1, 2] - P[it, 2] > 4 * o["S"]; o["grade"] = "A" if (apex or q["tlast"] >= 0.8) else "B"; o["seen"] = q["tlast"]
    return o
if __name__ == "__main__":
    from multiprocessing import Pool
    FAR = {r["file"]: r for r in json.load(open(os.path.join(sys.argv[1], "track.json")))}; NEAR = {r["file"]: r for r in json.load(open(os.path.join(sys.argv[2], "track.json")))} if sys.argv[2] != "-" else {}; out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    with Pool(14) as P: R = P.map(run, [(f, FAR.get(f), NEAR.get(f)) for f in sorted(set(FAR) | set(NEAR))])
    json.dump(R, open(os.path.join(out, "phys.json"), "w"), default=float)
    for r in R: print(r["club"], r["file"][6:-4][-30:], r.get("method"), r["grade"], "n %d/%d" % (r.get("nin", 0), r.get("npts", 0)), "v %.1f th %.1f az %.1f carry %.0fyd seen %.2f rms %.2f camH %.2f Z0 %.1f t0 %.2f dyh %.2f" % (r.get("speed", 0), r.get("elev", 0), r.get("azim", 0), r.get("carry_yd", 0), r.get("seen", 0), r.get("rms", 0), r.get("camH", 0), r.get("Z0", 0), r.get("t0", 0), r.get("dyh", 0)) if "speed" in r else r.get("why", ""))
