"""漏記的桿猜位置：建議採用的算法（沿路線一維）。只用一般的數字和清單，網頁用的是 src/web/caddie/fillmiss.js（同一套，沒有用時間），改了兩邊一起改。

做法
1. 每個記到的點投影到路線上，變成「離發球台走了幾碼 s、偏左右幾碼 w」。
2. 「從 a 打到 b」的機率：打得到旗桿就瞄旗桿、打不到就打平常距離；好球是鐘形、一兩成打壞（散在 0 到 75% 之間）；
   「這一桿上不上得了果嶺」看離旗桿多遠。
3. 每一段（第一筆之前、兩筆之間、最後一筆之後）少 0、1、2…桿各有多合理：把漏掉的落點在路線上每 4 碼試一個，機率全部加起來。
   手機有按下去的時間：隔太久的那一段比較像少了一桿。
4. 每一種分法把各段乘起來，挑最合理的；位置取機率的中位數（平均誤差最小），左右取前後兩點的連續變化。
5. 一起給：這樣分對的機率 p、每一點八成會落在多大的範圍 r80。p 低或 r80 大就問使用者，不要直接畫。
"""
import json, math, os

PRM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "params.json")))
OPT = dict(time=False, club=True, mishit=True, path=True, near_tee=True, reach=True, step=4.0, force=None)      # force：直接指定分法（使用者回答了漏在哪裡、或研究用）
REACH = 1.15                                                                       # 旗桿在平常距離 ×1.15 以內＝瞄旗桿


# ---------- 路線：發球台 → 轉折點 → 旗桿 ----------
def make_path(pts):
    cum = [0.0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return {"p": pts, "cum": cum, "total": cum[-1]}


def project(P, q):
    """回傳（走了幾碼 s, 偏幾碼 w：正的在左手邊）。超過頭尾的照頭尾那一段延長。"""
    best = None; n = len(P["p"]) - 1
    for i in range(n):
        ax, ay = P["p"][i]; bx, by = P["p"][i + 1]; L = P["cum"][i + 1] - P["cum"][i] or 1.0; ux, uy = (bx - ax) / L, (by - ay) / L
        t = (q[0] - ax) * ux + (q[1] - ay) * uy; c = min(max(t, -40.0 if i == 0 else 0.0), L + 40.0 if i == n - 1 else L)
        d = math.hypot(q[0] - ax - c * ux, q[1] - ay - c * uy); w = (q[0] - ax) * uy - (q[1] - ay) * ux
        if best is None or d < best[0]: best = (d, P["cum"][i] + c, math.copysign(d, w))
    return best[1], best[2]


def point(P, s, w):
    n = len(P["p"]) - 1; i = 0
    while i < n - 1 and s > P["cum"][i + 1]: i += 1
    ax, ay = P["p"][i]; bx, by = P["p"][i + 1]; L = P["cum"][i + 1] - P["cum"][i] or 1.0; ux, uy = (bx - ax) / L, (by - ay) / L; t = s - P["cum"][i]
    return (ax + t * ux + w * uy, ay + t * uy - w * ux)


# ---------- 一桿的機率 ----------
def lg(z): return 1 / (1 + math.exp(-max(-60.0, min(60.0, z))))


def reach(rem, D, r):
    """離旗桿 rem 碼、用平常打 D 碼的桿，這一桿就上果嶺的機率。"""
    return lg(-(r[0] + r[1] * rem + r[2] * max(0.0, rem / D - 0.95)))


def leg(f, rem, D, kind, o):
    """從離旗桿 rem 碼的地方打了 f 碼、而且還沒上果嶺的機率密度（每碼）。"""
    q = PRM["near"] if rem <= REACH * D else PRM[kind]; a = max(5.0, min(rem, D) if rem <= REACH * D else D); sg = math.sqrt((q["s1"] * a) ** 2 + q["s0"] ** 2); pm = max(q["pm"], 0.03) if o["mishit"] else 0.0; c = 0.75 * a
    good = math.exp(-0.5 * ((f - q["mu"] * a) / sg) ** 2) / (sg * 2.5066); bad = lg(f / 4) * lg((c - f) / 4) / (c + 8)
    return ((1 - pm) * good + pm * bad) * ((1 - reach(rem, D, PRM["reach"])) if o["reach"] else 1.0) + 1e-9


def segment(a, Da, kind, b, c, total, Dl, o):
    """從 s＝a 到 s＝b 之間少了 c 桿（b＝None：最後一段，打完就上果嶺）。回傳（合理程度的對數, 每一桿在格子上的機率, 格子）。"""
    rem = lambda s: max(3.0, total - s); fin = lambda s, D: reach(rem(s), D, PRM["reach"]) if o["reach"] else (1.0 if rem(s) < REACH * D else 0.02)
    if c == 0: return math.log(leg(b - a, rem(a), Da, kind, o) if b is not None else fin(a, Da) + 1e-9), [], []
    e = total if b is None else b; h = o["step"]; lo, hi = min(a, e) - 12, max(a, e) + 12; n = int((hi - lo) / h) + 1; G = [lo + i * h for i in range(n)]
    F = [[leg(g - a, rem(a), Da, kind, o) * h for g in G]]
    M = [[leg(y - x, rem(x), Dl, "unk", o) * h for y in G] for x in G] if c > 1 else None
    for _ in range(c - 1): p = F[-1]; F.append([sum(p[i] * M[i][j] for i in range(n)) for j in range(n)])
    R = [[leg(b - g, rem(g), Dl, "unk", o) if b is not None else fin(g, Dl) for g in G]]
    for _ in range(c - 1): p = R[0]; R.insert(0, [sum(M[i][j] * p[j] for j in range(n)) for i in range(n)])
    W = [[x * y for x, y in zip(f, r)] for f, r in zip(F, R)]; Z = sum(W[-1])
    return math.log(max(Z, 1e-300)), [[x / (sum(w) or 1e-300) for x in w] for w in W], G


def quant(G, w, q):
    c = 0.0
    for g, x in zip(G, w):
        c += x
        if c >= q: return g + (G[1] - G[0]) * (0.5 - (c - q) / x if x else 0)
    return G[-1]


def splits(n, k):
    if k == 1: return [(n,)]
    return [(i,) + r for i in range(n + 1) for r in splits(n - i, k - 1)]


def fill(hole, clubs, opt=None):
    """hole：{tee, pin, path, par, on, pen, ppt（推桿開始的時間，可以沒有）, time（走路時間三個數，可以沒有）, shots: [{p, c, t}]}，已經記的那幾桿照順序。
    clubs：{桿名: 平常碼數, long: 球道上最常用的長桿, drive: 開球, driver: 一號木的桿名}。
    回傳 {alloc: 每一段補幾桿（第 0 段＝第一筆之前）, p: 分對的機率, pts: [{seg, p, r50, r80}]}；不用補回傳 None。"""
    o = dict(OPT, **(opt or {})); S = hole["shots"]; n = hole["on"] - len(S) - hole.get("pen", 0)
    if n <= 0: return None
    tee, pin = hole["tee"], hole["pin"]; P = make_path([tee] + (list(hole["path"][1:-1]) if o["path"] else []) + [pin]); tot = P["total"]; X = [project(P, s["p"]) for s in S]; m = len(S); Dl = clubs["long"]
    D = lambda s: clubs.get(s["c"]) if o["club"] else None
    Dt = clubs["long"] if hole["par"] == 3 and tot < REACH * clubs["long"] else clubs["drive"]
    T = [s.get("t") for s in S] + [hole.get("ppt")] if o["time"] and hole.get("time") else None; tab = {}
    for g in range(m + 1):
        b = X[g][0] if g < m else None
        for c in range(n + 1):
            if g == 0:                                                             # 第一筆之前：少的第一桿就是開球，放發球台
                if m:
                    d = min(math.hypot(S[0]["p"][0] - t[0], S[0]["p"][1] - t[1]) for t in list(hole.get("tees") or []) + [tee]); far = d > 40; drv = S[0]["c"] == clubs["driver"] and o["club"]
                    zt = math.log(0.9 * math.exp(-0.5 * (d / 11) ** 2) / 11 + 0.1 * math.exp(-0.5 * (d / 40) ** 2) / 40 + 1e-9) + (math.log(0.97 if drv else 0.3) if o["club"] else 0) - (60 if d > 80 else 0)      # 離每個發球台 80 碼以上不可能是開球
                else: far = True; zt = -60.0
                if c == 0: z = zt; W, G = [], []
                else:
                    z, W, G = segment(0.0, Dt, "tee", b, c - 1, tot, Dl, o); z += (math.log(0.01 if drv else 0.7) if m and o["club"] else 0); W = [None] + W
                if not o["near_tee"]: z = 0.0 if (c > 0) == far else -200.0
            else:
                s = S[g - 1]; Ds = D(s); z, W, G = (math.log(1 / 150), [], []) if s.get("hz") and not c else segment(X[g - 1][0], Ds or Dl, "full" if Ds else "unk", b, c, tot, Dl, o)      # 罰桿之後的球是放的，多遠沒有意義
                if T and T[g - 1] and T[g] and T[g] - T[g - 1] > 8:
                    e = S[g]["p"] if g < m else pin; mu = math.log(hole["time"][0] * (c + 1) + hole["time"][1] * math.hypot(s["p"][0] - e[0], s["p"][1] - e[1])); z += -0.5 * ((math.log(T[g] - T[g - 1]) - mu) / hole["time"][2]) ** 2
            tab[g, c] = (z, W, G)
    al = sorted(((sum(tab[g, c][0] for g, c in enumerate(a)), a) for a in ([tuple(o["force"])] if o["force"] else splits(n, m + 1))), key=lambda z: -z[0]); w = [math.exp(z - al[0][0]) for z, _ in al]; tw = sum(w); out = []
    for g, c in enumerate(al[0][1]):
        z, W, G = tab[g, c]; a = X[g - 1] if g else (0.0, 0.0); b = X[g] if g < m else (tot, 0.0)
        for i, q in enumerate(W):
            if q is None: out.append({"seg": g, "p": tuple(tee), "r50": 9.0, "r80": 16.0, "tee": 1}); continue
            s = quant(G, q, 0.5); f = min(1.0, max(0.0, (s - a[0]) / ((b[0] - a[0]) or 1.0))); lat = (a[1] + (b[1] - a[1]) * f)
            dev = sorted(zip((abs(g_ - s) for g_ in G), q)); cu = 0.0; r = []
            for d_, x in dev:
                cu += x
                while len(r) < 2 and cu >= (0.5, 0.8)[len(r)]: r.append(d_)
            out.append({"seg": g, "p": point(P, s, lat), "r50": math.hypot(r[0], 15), "r80": math.hypot(r[1], 16), "tee": 0})
    return {"alloc": al[0][1], "p": w[0] / tw, "pts": out, "alts": [(a, x / tw) for (z, a), x in zip(al[:4], w)]}
