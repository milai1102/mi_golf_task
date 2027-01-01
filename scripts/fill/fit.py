"""從「比較舊的手錶場次」擬合 fill.py 的參數：一桿的散布、走路時間。python3 fit.py 印出來，存成 params.json（只有統計數字，沒有位置）。"""
import json, math, os, statistics as st
import numpy as np
from scipy.optimize import minimize
import data as D, fill2d as F

REF = {"一號木桿": 200, "三號木杆": 180, "鐵木桿": 160, "6鐵": 140, "7鐵": 130, "8鐵": 120, "9鐵": 110, "P杆": 100, "A杆": 85, "54度": 70, "60度": 55}      # 沒有紀錄時的預設碼數（src/report/caddie.py 的 REF_CLUBS）
TUNE_END = "2026-08-01"                                                            # 這天以前的手錶場次用來調整，之後的只拿來考


def legs(HS):
    """每一桿：(場, 球桿, 起點, 落點, 離旗桿, 是不是最後一桿, 洞)。"""
    for h in HS:
        P = [s["p"] for s in h["S"]]
        for i, s in enumerate(h["S"]):
            last = i + 1 == len(P); yield h, i, s["c"], P[i], (P[i + 1] if not last else h["pp"] or h["H"]["pin"]), D.dist(P[i], h["H"]["pin"]), last and not h["pp"]


def clubs_of(HS, k=5):
    """每支桿的平常碼數：全揮（離旗桿還有平常的 1.2 倍以上）的中位數，樣本少就往預設靠（當成多 k 球）。切球桿很少全揮，多半就是預設。"""
    by = {}
    for h, i, c, a, b, rem, last in legs(HS):
        if c in REF and not last and rem > 1.2 * REF[c] * 0.9: by.setdefault(c, []).append(D.dist(a, b))
    out = {c: (len(by.get(c, [])) * st.median(by[c]) + k * r) / (len(by[c]) + k) if by.get(c) else r for c, r in REF.items()}
    far = {}                                                                     # 球道上、離旗桿 180 碼以上最常用的桿
    for h, i, c, a, b, rem, last in legs(HS):
        if i and rem > 180 and c in REF and c != D.DRIVER: far[c] = far.get(c, 0) + 1
    L = max(far, key=far.get) if far else "鐵木桿"
    out.update(long=out[L], drive=out[D.DRIVER], driver=D.DRIVER); return out


def fit_time(HS):
    """兩次按下去之間隔幾秒：每一桿固定 a 秒＋每走一碼 b 秒，對數誤差 s。"""
    X = []
    for h in HS:
        S = h["S"]
        for p, q in zip(S, S[1:]):
            if p["t"] and q["t"] and 10 < q["t"] - p["t"] < 1500: X.append((D.dist(p["p"], q["p"]), q["t"] - p["t"]))
    if len(X) < 30: return None
    X = np.array(X); y = np.log(X[:, 1]); f = lambda v: np.abs(np.log(np.exp(v[0]) + np.exp(v[1]) * X[:, 0]) - y).sum()
    r = minimize(f, [math.log(40), math.log(1.2)], method="Nelder-Mead"); e = np.log(np.exp(r.x[0]) + np.exp(r.x[1]) * X[:, 0]) - y
    return float(np.exp(r.x[0])), float(np.exp(r.x[1])), float(1.4826 * np.median(np.abs(e)))


def fit_legs(HS, CL):
    """四組散布，各自最大概似；再加「這一桿就上果嶺」的機率。CL[場]＝那一場以外的球桿碼數。"""
    grp = {"full": [], "near": [], "unk": [], "tee": []}; rc = []
    for h, i, c, a, b, rem, last in legs(HS):
        cl = CL[h["rid"]]; d = cl.get(c); a = np.array([a]); pin = np.array(h["H"]["pin"]); P = F.Path([h["tee"]] + list(h["H"]["path"][1:-1]) + [h["H"]["pin"]])
        fin = i + 1 == len(h["S"])
        if i: rc.append((rem, d or cl["long"], fin)); rc.append((rem, cl["long"], fin))
        elif h["par"] == 3: rc.append((rem, d or cl["long"], fin))
        if fin: continue                                                            # 上果嶺的那一桿不算散布（手錶把落點設成旗桿）
        def row(D_):
            u, am, _, _ = F.aim(a, D_, pin, P); v = np.array(b) - a[0]; return float(v @ u[0]), float(v[0] * u[0][1] - v[1] * u[0][0]), float(am[0])
        if i == 0:
            if h["par"] > 3: grp["tee"].append(row(cl["drive"]))
            continue
        if d: grp["near" if rem <= F.REACH * d else "full"].append(row(d))
        grp["near" if rem <= F.REACH * cl["long"] else "unk"].append(row(cl["long"]))
    out = {}; lg = lambda z: 1 / (1 + math.exp(-z))
    for k, R in grp.items():
        R = np.array(R); fx = k != "near"                                        # 樣本都在同一個距離的三組：固定的碼數（6、4）分不出來，只擬合比例
        dec = lambda x: dict(mu=float(x[0]), s1=float(math.exp(x[1])), pm=lg(x[2]), l1=float(math.exp(x[3])), s0=6.0 if fx else float(math.exp(x[4])), l0=4.0 if fx else float(math.exp(x[5])))
        nll = lambda x: -np.log(F.dens(R[:, 0], R[:, 1], R[:, 2], dec(x)) + 1e-12).sum()
        r = minimize(nll, [0.95, math.log(0.15), -1.7, math.log(0.1), math.log(6), math.log(4)][:4 if fx else 6], method="Nelder-Mead", options=dict(maxiter=4000)); out[k] = {a: round(v, 4) for a, v in dec(r.x).items()}
        print(k, len(R), out[k], "nll", round(r.fun, 1), flush=True)
    X = np.array(rc, float); g = lambda x: -np.log(np.where(X[:, 2] > 0, F.reach(X[:, 0], X[:, 1], x), 1 - F.reach(X[:, 0], X[:, 1], x)) + 1e-9).sum()
    out["reach"] = [round(float(v), 4) for v in minimize(g, [-1.5, 0.02, 5], method="Nelder-Mead").x]; print("上果嶺的機率", out["reach"], [(d, round(float(F.reach(np.array(d), 132, out["reach"])), 2)) for d in (10, 30, 60, 100, 130, 160, 200)])
    return out


if __name__ == "__main__":
    HS = [h for h in D.load() if h["src"] == "watch" and h["rid"] < TUNE_END]; R = sorted({h["rid"] for h in HS})
    print("調整用", len(R), "場", len(HS), "洞")
    CL = {r: clubs_of([h for h in HS if h["rid"] != r]) for r in R}; print({k: v if isinstance(v, str) else round(v) for k, v in clubs_of(HS).items()})
    out = fit_legs(HS, CL); out["time"] = fit_time(HS); print("時間", out["time"])
    json.dump(out, open(os.path.join(D.HERE, "params.json"), "w"), ensure_ascii=False, indent=1)
