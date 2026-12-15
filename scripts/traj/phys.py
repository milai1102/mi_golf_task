"""追到的點只是線索；畫出來的是物理曲線（使用者 2026-12-15）。
把每一桿追到的點（track.py 遠的小點、near.py 近的大球）套進飛行模型：初速、起飛角、左右方向（＋升力），
模擬整條飛行（重力＋阻力＋升力）到落地，投影回畫面。輸出每一桿的初速、起飛角、飛行距離和曲線。
相機：從後面拍、當作水平（地平線在畫面中間；算出來的相機高度不合理就用 1.1 公尺），焦距 0.79×畫面高（檔名 _z70 的 ×0.7），
球離相機多遠用站姿的高度估（站姿約 1.55 公尺）。
用法：python scripts/traj/phys.py 遠的track資料夾 近的track資料夾 輸出資料夾"""
import sys, os, json, math, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lib import *
G_ = 9.81; KD = 0.0045; KL0 = 0.003
def skyline(bg):
    """畫面裡的地平線：天空（亮、顏色淡，或偏藍）從上面往下到哪一列為止；樹會凸出來，所以取各欄裡偏低的（第 80 百分位）。找不到天空回傳 None"""
    H, W = bg.shape[:2]; k = 4; im = cv2.resize(bg, (W // k, H // k), interpolation=cv2.INTER_AREA); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); s_, v_ = hsv[..., 1].astype(int), hsv[..., 2].astype(int); b, g, r_ = [im[..., i].astype(int) for i in range(3)]
    sky = cv2.morphologyEx((((v_ > 120) & (s_ < 70)) | ((v_ > 110) & (b >= g) & (b > r_ + 8))).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); rows = []
    for x in range(sky.shape[1]):
        c = sky[:, x]; run = 0; y = 0
        while y < len(c) and (c[y] or run < 3): run = 0 if c[y] else run + 1; y += 1
        rows.append((y - run) * k)
    rows = np.array(rows, float); ok = (rows > 0.15 * H) & (rows < 0.8 * H)
    return float(np.percentile(rows[ok], 80)) if ok.sum() > 0.3 * len(rows) else None
def cam(r, dyh=0.0):
    """地平線（使用者 2026-12-15：線的落點畫在 50 碼的地方）：先用畫面裡看得到的地平線，沒有才當相機是水平的；算出來的相機高度要在 0.7–1.6 公尺（手持約 1.2–1.5），超過就把地平線挪到剛好"""
    H, W = r["shape"]; f = 0.79 * H * (0.7 if "_z70" in r["file"] else 1.0); pxm = r["g"]["h"] / 1.55; bx, by = r.get("tee") or r["ball"]; yh = r.get("sky") or H / 2.0; ch = min(1.6, max(0.7, (by - yh) / pxm)); yh = by - ch * pxm
    yh += dyh * H; ch = (by - yh) / pxm
    return dict(f=f, pxm=pxm, Z0=f / pxm, cx=W / 2.0, yh=yh, camH=ch, bx=bx, by=by, X0=(bx - W / 2.0) / pxm, W=W, H=H)
def sim(s, th, ph, kl, tmax, dt=0.01, ground=True, side=0.0):
    """回傳每 dt 一點的 (t, x, y, z)；落地（y<0）就停"""
    vx = s * math.cos(th) * math.sin(ph); vy = s * math.sin(th); vz = s * math.cos(th) * math.cos(ph); x = y = z = 0.0; out = [(0.0, 0.0, 0.0, 0.0)]; t = 0.0
    while t < tmax:
        for _ in range(2):
            h = dt / 2; v = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-9; hz = math.sqrt(vx * vx + vz * vz) + 1e-9
            """升力：垂直速度、在鉛直面內朝上"""
            lx, ly, lz = -vy * vx / hz / v, hz / v, -vy * vz / hz / v; ax = -KD * v * vx + kl * v * v * lx + side * vz / hz; ay = -G_ - KD * v * vy + kl * v * v * ly; az = -KD * v * vz + kl * v * v * lz - side * vx / hz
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
def shake(G, ts, yh):
    """手持的相機會晃、會跟著球抬（2026-12-15 量到 0.6 秒內 2–8 像素、2 秒 20 像素）：用地平線附近那一條（樹、遠方的地）和擊球前的畫面比，算每一格整張畫面移了多少"""
    H, W = G.shape[1:]; y0, y1 = int(max(0, yh - 0.22 * H)), int(min(H, yh + 0.12 * H)); i0 = int(np.argmin(np.abs(ts + 0.15))); ref = G[i0, y0:y1].astype(np.float32); win = cv2.createHanningWindow((ref.shape[1], ref.shape[0]), cv2.CV_32F); out = []
    for i in range(len(G)):
        (dx, dy), resp = cv2.phaseCorrelate(ref, G[i, y0:y1].astype(np.float32), win); out.append((dx, dy) if resp > 0.15 and math.hypot(dx, dy) < 0.05 * H else (np.nan, np.nan))
    out = np.array(out); k = np.isfinite(out[:, 0])
    if k.sum() < 0.5 * len(out): return np.zeros((len(G), 2))
    for c in range(2): out[:, c] = np.interp(np.arange(len(out)), np.nonzero(k)[0], out[k, c])
    return out
def moving(P, S):
    """停在同一個地方的點不是球（樹梢、電線上的亮點；2026-12-15 的 1058、0915 尾巴）：連續 4 點以上、0.1 秒以上幾乎沒動（每秒不到 12 像素）的整段拿掉"""
    keep = np.ones(len(P), bool); i = 0
    while i < len(P) - 3:
        j = i + 1
        while j < len(P) and np.hypot(P[j, 1] - P[i, 1], P[j, 2] - P[i, 2]) < max(1.5 * S, 12.0 * (P[j, 0] - P[i, 0])): j += 1
        if j - i >= 4 and P[j - 1, 0] - P[i, 0] >= 0.1: keep[i:j] = False; i = j
        else: i += 1
    return keep
def fit_phys(r, pts, tl, free_t, prior=None, wp=0.15):
    """pts: (t, x, y)；tl：出手的時間（near 量得到；遠的不準，free_t 時一起找）"""
    C = cam(r); P = np.array(pts)[:, :3]; P = P[moving(P, r.get("S", 1.0))] if free_t else P; S = r.get("S", 1.0); d0 = np.hypot(P[:, 1] - C["bx"], P[:, 2] - C["by"]); tol = np.maximum(3.0 * S, 0.012 * d0); long_ = (P[-1, 0] - P[0, 0]) > 0.8
    def model(x, tt):
        s, th, ph, kl, t0 = x[0], x[1], x[2], (x[4] if long_ else KL0), (x[3] if free_t else tl); Cc = cam(r, x[5]); T = sim(s, th, ph, kl, max(0.05, float(tt.max() - t0) + 0.03), ground=False, side=x[6]); u, v = proj(Cc, T); return np.interp(tt - t0, T[:, 0], u), np.interp(tt - t0, T[:, 0], v)
    def loss(x, Q=None):
        """穩健的誤差＋合理範圍的懲罰：相機的地平線可以上下挪一點（不知道相機有沒有水平），起飛角太低、球速太快都要付代價"""
        Q = P if Q is None else Q
        if not (1.5 < x[0] < 90 and 0.02 < x[1] < 1.25 and abs(x[2]) < 0.7 and abs(x[5]) < 0.2 and abs(x[6]) < 3.5) or (free_t and not -0.15 < x[3] < 0.1) or (long_ and not 0.001 <= x[4] <= 0.0055): return 1e9
        u, v = model(x, Q[:, 0]); tq = np.maximum(3.0 * S, 0.012 * np.hypot(Q[:, 1] - C["bx"], Q[:, 2] - C["by"])); rr = np.hypot(u - Q[:, 1], v - Q[:, 2]) / tq
        return float(np.log1p(rr * rr).mean()) + 0.1 * (x[6] / 1.5) ** 2 + 0.3 * (x[5] / (0.02 if r.get('sky') else 0.06)) ** 2 + (0.15 * ((x[4] - KL0) / 0.0012) ** 2 if long_ else 0.0) + 0.2 * max(0.0, (math.radians(8) - x[1]) / math.radians(4)) ** 2 + (0.2 * max(0.0, (x[0] - 72) / 8) ** 2 if prior is None else wp * (((x[0] - prior['s'][0]) / prior['s'][1]) ** 2 + ((math.degrees(x[1]) - prior['th'][0]) / prior['th'][1]) ** 2))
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
        vz = c_ * C["Z0"]; vx = (a_ + (C["bx"] - C["cx"]) * c_) / C["pxm"]; vy = -(b_ + (C["by"] - C["yh"]) * c_) / C["pxm"]; s_ = math.sqrt(vx * vx + vy * vy + vz * vz); inits.append([min(95, max(2, s_)), min(1.2, max(0.03, math.atan2(vy, math.hypot(vx, vz)))), max(-0.6, min(0.6, math.atan2(vx, vz))), t0, KL0, 0.0, 0.0])
    for x0 in inits:
        x, fv = nm(loss, x0, [x0[0] * 0.15, 0.08, 0.04, 0.01, 0.001, 0.02, 2.0], it=140)
        if best is None or fv < best[1]: best = (x, fv)
    if prior: inits.append([prior['s'][0], math.radians(prior['th'][0]), 0.0, tl, KL0, 0.0, 0.0])
    for s0 in (6, 12, 25, 45, 65):
        for th0 in (0.2, 0.45, 0.8):
            x0 = [s0, th0, 0.0, tl, KL0, 0.0, 0.0]; st = [s0 * 0.3, 0.15, 0.08, 0.03, 0.002, 0.03, 2.0]; x, fv = nm(loss, x0, st, it=160)
            if best is None or fv < best[1]: best = (x, fv)
    x, fv = nm(loss, best[0], [best[0][0] * 0.1, 0.05, 0.03, 0.01, 0.001, 0.01, 1.0], it=500)
    """尾巴被別的東西帶走的切掉：連三格離曲線太遠之後的都不要，再配一次"""
    u, v = model(x, P[:, 0]); rr = np.hypot(u - P[:, 1], v - P[:, 2]) / tol; ok = rr < 2.5; cut = len(P)
    for i in range(4, len(P) - 2):
        if not ok[i] and not ok[i + 1] and not ok[i + 2]: cut = i; break
    if cut < len(P) and cut >= 5:
        P2 = P[:cut]; x, fv = nm(lambda z: loss(z, P2), x, [x[0] * 0.1, 0.05, 0.03, 0.01, 0.001, 0.01, 1.0], it=500); u, v = model(x, P[:, 0]); rr = np.hypot(u - P[:, 1], v - P[:, 2]) / tol; ok = rr < 2.5; ok[cut:] = False
    """初速定得出來嗎（使用者 2026-12-15：點和點的變化應該推得出初速）：把初速固定在 0.75 倍、1.3 倍各重配一次，只看資料的誤差變大多少；幾乎沒變＝這幾個點定不出初速，數字是靠球桿常態給的"""
    def dl(z): u_, v_ = model(z, Pf[:, 0]); return float(np.log1p((np.hypot(u_ - Pf[:, 1], v_ - Pf[:, 2]) / np.maximum(3.0 * S, 0.012 * np.hypot(Pf[:, 1] - C["bx"], Pf[:, 2] - C["by"]))) ** 2).mean())
    Pf = P[:cut] if cut >= 5 else P; d0_ = dl(x); det = []
    for k_ in (0.75, 1.3):
        sk = float(x[0]) * k_; z, _ = nm(lambda z: loss(np.r_[sk, z], Pf) if 1.5 < sk < 90 else 1e9, list(x[1:]), [0.05, 0.03, 0.01, 0.001, 0.01, 1.0], it=300); det.append(dl(np.r_[sk, z]) - d0_)
    det = float(min(det))
    s, th, ph = float(x[0]), float(x[1]), float(x[2]); kl = float(x[4]) if long_ else KL0; t0 = float(x[3]) if free_t else tl; C = cam(r, x[5]); side = float(x[6]); T = sim(s, th, ph, kl, 12.0, side=side)
    """硬限制（使用者 2026-12-15）：飛行距離最多 250 碼；超過就把初速往下調到剛好"""
    while math.hypot(T[-1, 1], T[-1, 3]) > 250 / 1.09361 and s > 5: s *= 0.985; T = sim(s, th, ph, kl, 12.0, side=side)
    u, v = proj(C, T); carry = float(math.hypot(T[-1, 1], T[-1, 3])); nin = int(ok.sum()); tlast = float(P[ok][-1, 0] - t0) if nin else 0.0
    return dict(det=det, side=side, speed=s, elev=math.degrees(th), azim=math.degrees(ph), kl=kl, t0=t0, carry_m=carry, carry_yd=carry * 1.09361, apex_m=float(T[:, 2].max()), tflight=float(T[-1, 0]), nin=nin, npts=len(P), frac=nin / max(1, min(len(P), cut)), rms=float(np.sqrt((np.minimum(rr[ok], 9) ** 2).mean())) if nin else 9.0, tlast=tlast, curve=[[float(a), float(b), float(c)] for a, b, c in zip(T[:, 0], u, v)], inl=[bool(o) for o in ok], camH=C["camH"], Z0=C["Z0"], dyh=float(x[5]), yh=C["yh"])
def good(q): return q["nin"] >= 5 and q["frac"] >= 0.6 and 2 < q["speed"] < 88 and 3 < q["elev"] < 68 and abs(q["azim"]) < 30
def run(a):
    """近的大球（分數夠）和遠的小點都套物理模型，挑配得上、點多的"""
    f, far, near = a; base = far or near; o = dict(file=f, club=base["club"], ball=base["ball"], shape=base.get("shape"), method=None, found=False, grade="-"); best = None
    for how, r in (("near", near), ("far", far)):
        if not r or not r.get("found") or (how == "near" and r.get("w", 0) < 12): continue
        r = dict(r)
        try:
            G, ts, bg, m_ = load(os.path.join(CACHE, f)); r["sky"] = skyline(bg); r["prior"] = prior_of(rho_of(m_)) if m_.get("stand") and m_.get("ball") else None
            if how == "far":
                sh = shake(G, ts, r["sky"] or G.shape[1] / 2.0); tt = np.array([p[0] for p in r["pts"]]); sx, sy = np.interp(tt, ts, sh[:, 0]), np.interp(tt, ts, sh[:, 1]); r["pts"] = [[p[0], p[1] - a, p[2] - b] + list(p[3:]) for p, a, b in zip(r["pts"], sx, sy)]
            del G
        except Exception: r["sky"] = r.get("sky")
        if how == "far": r["pts"] = [p for p, k in zip(r["pts"], moving(np.array(r["pts"])[:, :3], r.get("S", 1.0))) if k]
        if len(r["pts"]) < 4: continue
        try:
            q = fit_phys(r, r["pts"], r["dep"] - (1 + r["dtf"]) * r["fd"], False) if how == "near" else fit_phys(r, r["pts"], -0.03, True, prior=r.get("prior"), wp=0.03)
        except Exception as ex:
            import traceback; traceback.print_exc(); o["why"] = repr(ex)[:80]; continue
        if best is None or (good(q), q["nin"]) > (good(best[2]), best[2]["nin"]): best = (how, r, q)
    if best is None: return o
    how, r, q = best; o.update(q); o["method"] = how; o["pts"] = [p[:3] for p in r["pts"]]; o["tee"] = r.get("tee") or r["ball"]; o["S"] = r.get("S", 1.0); o["g"] = r["g"]; o["sky"] = r.get("sky"); o["prior"] = r.get("prior"); o["found"] = bool(good(q))
    if o["found"]:
        """不出離譜的數字（使用者 2026-12-15：能不能給別人用，關鍵是會不會出現太離譜的錯；差一兩成沒關係）。
        typ＝這種站姿的球桿通常打多遠。trust："meas" 資料定得出初速；"prior" 定不出來、靠球桿常態（一定落在常態附近）；
        "none" 不給距離：長桿的站姿卻算出不到常態三成五（多半是追錯東西，也可能真的打頂，分不出來就不講）、
        線索少（只有出手、定不出初速）卻離常態很遠、或超過常態 1.35 倍"""
        o["trust"] = "meas" if q.get("det", 0) >= 0.05 else "prior"
        if r.get("prior") and r["prior"]["kind"] == "full":
            Tp = sim(r["prior"]["s"][0], math.radians(r["prior"]["th"][0]), 0.0, KL0, 12.0); typ = float(math.hypot(Tp[-1, 1], Tp[-1, 3])) * 1.09361; ra = q["carry_yd"] / typ; o["typ_yd"] = typ
            if (typ >= 170 and ra < 0.35) or ra > 1.35 or (ra < 0.6 and q.get("det", 0) < 0.3 and q["tlast"] < 0.8): o["trust"] = "none"
        P = np.array(o["pts"])[np.array(q["inl"])]; it = int(P[:, 2].argmin()); apex = it < len(P) - 3 and P[-1, 2] - P[it, 2] > 4 * o["S"]; o["grade"] = "A" if (apex or q["tlast"] >= 0.8) else "B"; o["seen"] = q["tlast"]
    return o
if __name__ == "__main__":
    from multiprocessing import Pool
    FAR = {r["file"]: r for r in json.load(open(os.path.join(sys.argv[1], "track.json")))}; NEAR = {r["file"]: r for r in json.load(open(os.path.join(sys.argv[2], "track.json")))} if sys.argv[2] != "-" else {}; out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    with Pool(8) as P: R = P.map(run, [(f, FAR.get(f), NEAR.get(f)) for f in sorted(set(FAR) | set(NEAR))])
    json.dump(R, open(os.path.join(out, "phys.json"), "w"), default=float)
    for r in R: print(r["club"], r["file"][6:-4][-30:], r.get("method"), r["grade"], "n %d/%d det %.2f" % (r.get("nin", 0), r.get("npts", 0), r.get("det", 0)), "v %.1f th %.1f az %.1f carry %.0fyd seen %.2f rms %.2f camH %.2f Z0 %.1f t0 %.2f dyh %.2f" % (r.get("speed", 0), r.get("elev", 0), r.get("azim", 0), r.get("carry_yd", 0), r.get("seen", 0), r.get("rms", 0), r.get("camH", 0), r.get("Z0", 0), r.get("t0", 0), r.get("dyh", 0)) if "speed" in r else r.get("why", ""))
