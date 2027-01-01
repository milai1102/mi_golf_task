"""漏記的桿猜位置：比較用的平面格子版（加左右偏、水、樹、果嶺），也放擬合用的一桿散布公式。結果和沿路線的 fill.py 一樣好，建議採用的是 fill.py。

想法
- 每一桿都是「從 a 打到 b」。打多遠看球桿的平常距離、離旗桿多遠（打得到就瞄旗桿，打不到就沿路線往前），
  前後左右會散開，一成多的球打壞。這叫一桿的機率 leg()。
- 漏記的桿塞在哪一段，就把那一段所有可能的落點（格子）都算一次：前一桿打到這裡的機率 × 從這裡打到下一桿的機率。
  全部加起來＝「這一段真的少了 c 桿」有多合理（evidence）；格子上的權重＝漏掉的那一桿可能在哪裡。
- 每一種分法（哪一段少幾桿）的合理程度相乘、比大小，挑最高的；位置取「平均離真正的答案最近」的那一點（幾何中位數）。
- 同時給：這樣分對的機率 p、每一點八成會在多大的圈裡 r80。

不讀球道圖也能跑（geo 給空的）；沒有球桿紀錄就用預設碼數。
"""
import json, math, os
import numpy as np

# 一桿的散布：mu 中心、s1 前後（比例）、s0 前後（碼）、pm 打壞的機率、l1／l0 左右。fit.py 用比較舊的手錶場次擬合，之後不再動
P0 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "params.json"))) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "params.json")) else {}
OPT = dict(time=True, club=True, terrain=True, mishit=True, lateral=True, near_tee=True, pp=True, path=True, step1=5.0, step2=9.0, point="gm")
REACH = 1.15                      # 旗桿在平常距離 ×1.15 以內＝瞄旗桿


# ---------- 路線 ----------
class Path:
    """發球台 → 轉折點 → 旗桿的折線，長度單位碼。"""
    def __init__(self, pts):
        self.p = np.array(pts, float); d = np.hypot(*(self.p[1:] - self.p[:-1]).T); self.cum = np.concatenate([[0], np.cumsum(d)]); self.total = self.cum[-1]

    def proj(self, X):
        """每個點投影到路線上：走到第幾碼。"""
        X = np.atleast_2d(X); best = np.full(len(X), 1e18); s = np.zeros(len(X))
        for i in range(len(self.p) - 1):
            a, v = self.p[i], self.p[i + 1] - self.p[i]; L2 = v @ v or 1.0
            t = np.clip((X - a) @ v / L2, 0, 1); d = ((X - a - t[:, None] * v) ** 2).sum(1); m = d < best
            best[m] = d[m]; s[m] = self.cum[i] + t[m] * math.sqrt(L2)
        return s, np.sqrt(best)

    def at(self, s):
        s = np.clip(s, 0, self.total); return np.stack([np.interp(s, self.cum, self.p[:, 0]), np.interp(s, self.cum, self.p[:, 1])], -1)


# ---------- 一桿的機率 ----------
def dens(f, w, a, q, mishit=True, lateral=True):
    """往目標方向走了 f 碼、偏了 w 碼的機率密度（每平方碼）；a＝想打的距離。好球是常態分布，打壞的平均散在 0 到 75% 之間。"""
    sg = np.sqrt((q["s1"] * a) ** 2 + q["s0"] ** 2); pm = q["pm"] if mishit else 0.0
    good = np.exp(-0.5 * ((f - q["mu"] * a) / sg) ** 2) / (sg * 2.5066)
    c = 0.75 * a; lg = lambda z: 1 / (1 + np.exp(-np.clip(z, -60, 60)))
    bad = lg(f / 4.0) * lg((c - f) / 4.0) / (c + 8.0)
    sl = np.sqrt((q["l1"] * np.maximum(f, 0.35 * a)) ** 2 + q["l0"] ** 2) if lateral else np.full_like(f, 25.0)
    side = 0.85 * np.exp(-0.5 * (w / sl) ** 2) / (sl * 2.5066) + 0.15 * np.exp(-0.5 * (w / (2.5 * sl)) ** 2) / (2.5 * sl * 2.5066)
    return ((1 - pm) * good + pm * bad) * side


def aim(A, D, pin, path):
    """每個起點往哪裡打：旗桿在平常距離 ×1.15 以內就瞄旗桿，不然沿路線往前一支桿。回傳（方向, 想打的距離, 瞄不瞄旗桿, 離旗桿）。"""
    to = pin - A; rem = np.hypot(to[:, 0], to[:, 1]); hit = rem <= REACH * D; v = to
    if path is not None and not hit.all(): v = np.where(hit[:, None], to, path.at(path.proj(A)[0] + D) - A)
    return v / np.maximum(np.hypot(v[:, 0], v[:, 1]), 1e-6)[:, None], np.where(hit, rem, D), hit, rem


def reach(rem, D, r):
    """從離旗桿 rem 碼、用平常打 D 碼的桿，這一桿就上果嶺的機率（之後是推桿）。"""
    return 1 / (1 + np.exp(np.clip(r[0] + r[1] * rem + r[2] * np.maximum(0, rem / D - 0.95), -30, 30)))


def leg(A, B, D, pin, path, prm, kind, mishit=True, lateral=True):
    """從每個 A 打到每個 B、而且還沒上果嶺的機率密度。D：這支桿的平常距離；kind：打不到旗桿時用哪一組散布（full 知道球桿、unk 不知道、tee 開球）。回傳 len(A)×len(B)。"""
    A = np.atleast_2d(A).astype(float); B = np.atleast_2d(B).astype(float); u, a, hit, rem = aim(A, D, pin, path)
    dx = B[None, :, 0] - A[:, None, 0]; dy = B[None, :, 1] - A[:, None, 1]
    f = dx * u[:, None, 0] + dy * u[:, None, 1]; w = dx * u[:, None, 1] - dy * u[:, None, 0]; out = np.empty_like(f)
    for m, k in ((hit, "near"), (~hit, kind)):
        if m.any(): out[m] = dens(f[m], w[m], a[m][:, None], prm[k], mishit, lateral)
    return out * (1 - reach(rem, D, prm["reach"]))[:, None] + 1e-12


# ---------- 地形 ----------
def inside(X, poly):
    """點在不在多邊形裡（射線法），一次算全部的點。"""
    x, y = X[:, 0], X[:, 1]; ins = np.zeros(len(X), bool); j = len(poly) - 1
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[j]; j = i
        if y1 == y2: continue
        ins ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return ins


def terrain(X, geo, pin):
    """球停在那裡的合理程度：水裡幾乎不會（撿起來罰桿另外算）、果嶺上那一桿就是推桿、範圍外和樹林少一點。"""
    w = np.ones(len(X))
    if geo.get("outline"):
        o = np.zeros(len(X), bool)
        for p in geo["outline"]: o |= inside(X, p)
        w[~o] *= 0.35
    for k, v in (("tree", 0.6), ("water", 0.03), ("green", 0.1)):
        m = np.zeros(len(X), bool)
        for p in geo.get(k, []): m |= inside(X, p)
        w[m] *= v
    w[np.hypot(*(X - pin).T) < 6] *= 0.1
    return w


# ---------- 一段裡少了 c 桿 ----------
def segment(a, Da, kinda, b, c, ctx):
    """a 到 b 之間少了 c 桿。Da：a 那一桿的平常距離（None＝不知道球桿）；b＝None 表示最後一段（打完就上果嶺）。
    回傳 (evidence 的對數, [每一桿的 (格子, 權重)])。"""
    prm, pin, o = ctx["prm"], ctx["pin"], ctx["opt"]; path = ctx["path"] if o["path"] else None; DU = ctx["Dlong"]
    L = lambda A, B, D, kd: leg(A, B, D, pin, path, prm, kd, o["mishit"], o["lateral"]); a = np.array(a, float); Da0 = Da or DU
    if c == 0: return math.log(L(a, b, Da0, kinda)[0, 0] if b is not None else float(reach(math.dist(a, pin), Da0, prm["reach"])) + 1e-9), []
    bp = pin if b is None else np.array(b, float)
    s0, s1 = (ctx["P"].proj(q)[0][0] for q in (a, bp)); mid = ctx["P"].at(np.linspace(min(s0, s1), max(s0, s1), 9)); Q = np.vstack([a, bp, mid])
    lo, hi = Q.min(0) - 35, Q.max(0) + 35; st = o["step2"] if c > 1 else o["step1"]
    st = max(st, math.sqrt(np.prod(hi - lo) / (900 if c > 1 else 5000)))
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], st), np.arange(lo[1], hi[1], st)); G = np.stack([gx.ravel(), gy.ravel()], -1)
    G = G[np.min(((G[:, None] - Q[None]) ** 2).sum(-1), 1) < max(55, abs(s1 - s0) / 8 + 40) ** 2]
    W = (terrain(G, ctx["geo"], pin) if o["terrain"] else np.ones(len(G))) * st * st
    F = [L(a, G, Da0, kinda)[0] * W]; M = L(G, G, DU, "unk") * W[None] if c > 1 else None
    end = L(G, bp, DU, "unk")[:, 0] if b is not None else reach(np.hypot(*(pin - G).T), DU, prm["reach"])
    for _ in range(c - 1): F.append(F[-1] @ M)
    R = [end]
    for _ in range(c - 1): R.insert(0, M @ R[0])
    return math.log(max(float((F[-1] * end).sum()), 1e-300)), [(G, F[i] * R[i] / max(float((F[i] * R[i]).sum()), 1e-300)) for i in range(c)]


def spot(G, w, how="gm"):
    """一朵機率雲 → 一個點（離真正答案的平均距離最小）和兩個圈：五成、八成會落在裡面的半徑。"""
    if how == "mode": x = G[np.argmax(w)].copy()
    else:
        x = (G * w[:, None]).sum(0)
        if how == "gm":
            for _ in range(12):
                d = np.maximum(np.hypot(*(G - x).T), 2.0); v = w / d; x = (G * v[:, None]).sum(0) / v.sum()
    d = np.hypot(*(G - x).T); i = np.argsort(d); cw = np.cumsum(w[i]); r = lambda q: float(d[i][min(len(i) - 1, np.searchsorted(cw, q))])
    return x, r(0.5), r(0.8)


def compositions(n, k):
    if k == 1: yield (n,); return
    for i in range(n + 1):
        for r in compositions(n - i, k - 1): yield (i,) + r


def fill(hole, clubs, prm, opt=None):
    """hole：{tee, pin, path, geo, par, on, pen, pp（推桿開始的點，可以沒有）, ppt, steps, shots: [{p, c, t}]}，照順序、已經記的那幾桿。
    clubs：{桿名: 平常碼數}，另外 "long"＝球道上最常用的長桿、"drive"＝開球。
    回傳 {"alloc": 每一段補幾桿（第 0 段＝第一筆之前）, "p": 這樣分的機率, "pts": [{seg, p, r50, r80}]}；不用補回傳 None。"""
    o = dict(OPT, **(opt or {})); S = hole["shots"]; n = hole["on"] - len(S) - hole.get("pen", 0)
    if n <= 0: return None
    tee, pin = np.array(hole["tee"], float), np.array(hole["pin"], float); P = Path([tee] + [np.array(q, float) for q in hole["path"][1:-1]] + [pin])
    ctx = dict(prm=prm, pin=pin, P=P, path=P, geo=hole["geo"], opt=o, Dlong=clubs["long"])
    par3 = hole["par"] == 3; Dtee = clubs["long"] if par3 and np.hypot(*(pin - tee)) < REACH * clubs["long"] else clubs["drive"]
    D = lambda s: clubs.get(s["c"]) if o["club"] else None
    ends = [s["p"] for s in S] + [None]; m = len(S); tab = {}
    if o["time"] and hole.get("time"):
        ta, tb, ts = hole["time"]; T = [s.get("t") for s in S] + [hole.get("ppt") if o["pp"] else None]
    else: T = None
    for g in range(m + 1):
        b = ends[g]
        for c in range(n + 1):
            if g == 0 and not o["near_tee"]:                                # 比較用：照現在的規則，離發球台 40 碼以上＝開球沒記
                far = not m or math.dist(S[0]["p"], tee) > 40
                z, pts = segment(tee, Dtee, "tee", b, c - 1, ctx) if c else (0.0, []); tab[g, c] = (z if (c > 0) == far else z - 200, [(tee[None], np.ones(1))] + pts if c else [])
            elif g == 0:                                                   # 第一筆之前：少了的第一桿就是開球，位置＝發球台
                if c == 0:
                    if not m: tab[g, c] = (-60.0, []); continue
                    d = math.dist(S[0]["p"], tee); s0 = 11.0; z = math.log(0.9 * math.exp(-0.5 * (d / s0) ** 2) / (6.2832 * s0 * s0) + 0.1 * math.exp(-0.5 * (d / 40) ** 2) / (6.2832 * 1600) + 1e-12)
                    if o["club"]: z += math.log(0.97 if S[0]["c"] == clubs["driver"] else 0.3)                       # 一號木幾乎只在發球台用
                    tab[g, c] = (z, [])
                else:
                    z, pts = segment(tee, Dtee, "tee", b, c - 1, ctx)
                    if o["club"] and m: z += math.log(0.01 if S[0]["c"] == clubs["driver"] else 0.7)
                    tab[g, c] = (z, [(tee[None], np.ones(1))] + pts)
            else:
                s = S[g - 1]; z, pts = segment(s["p"], D(s), "full" if D(s) else "unk", b, c, ctx)
                if T and T[g - 1] and T[g] and T[g] - T[g - 1] > 8:
                    mu = math.log(ta * (c + 1) + tb * math.dist(s["p"], pin if b is None else b)); z += -0.5 * ((math.log(T[g] - T[g - 1]) - mu) / ts) ** 2
                tab[g, c] = (z, pts)
    al = [(sum(tab[g, c][0] for g, c in enumerate(a)), a) for a in compositions(n, m + 1)]
    al.sort(key=lambda z: -z[0]); w = np.exp(np.array([z[0] for z in al]) - al[0][0]); w /= w.sum()
    out = []
    for g, c in enumerate(al[0][1]):
        for i, (G, q) in enumerate(tab[g, c][1]):
            x, r5, r8 = spot(G, q, o["point"])
            out.append({"seg": g, "p": (float(x[0]), float(x[1])), "r50": r5, "r80": r8, "tee": int(g == 0 and i == 0)})
    return {"alloc": al[0][1], "p": float(w[0]), "pts": out, "alts": [(a, float(v)) for (z, a), v in zip(al[:4], w[:4])], "ptee": float(sum(v for (z, a), v in zip(al, w) if a[0] > 0))}
