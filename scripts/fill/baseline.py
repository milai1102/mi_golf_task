"""比較的對象：app() 照抄桿弟現在補漏記的算法（src/web/caddie.js 的 genMissing，check_app.py 拿網頁本身的程式核對過）；naive() 是前後兩點連直線、平均分。"""
import json, math, os
import numpy as np
from fill2d import Path

HERE = os.path.dirname(os.path.abspath(__file__))
_T = None
def table():
    """桿弟自己的選桿：剩 0–700 碼時建議哪一支的平常距離（route(…)[0]）、每支桿的平常距離。check_app.py 從網頁倒出來。"""
    global _T
    if _T is None: _T = json.load(open(os.path.join(HERE, "app_clubs.json"), encoding="utf-8"))
    return _T


def jsround(x): return math.floor(x + 0.5)


def app_path(q):
    return Path([q["tee"]] + [tuple(z) for z in q["path"][1:-1]] + [q["pin"]])


def app(q, k=None):
    """回傳補上的點（照順序）和分法。k＝每像素幾碼（網頁的位置取整數像素）；不給就不取整數。"""
    S = [s["p"] for s in q["shots"]]; C = [s["c"] for s in q["shots"]]; T = table(); miss = q["on"] - len(S) - q["pen"]
    if miss <= 0: return [], tuple([0] * (len(S) + 1))
    rd = (lambda p: (jsround(p[0] / k) * k, jsround(p[1] / k) * k)) if k else (lambda p: (float(p[0]), float(p[1])))
    P = app_path(q); end = P.total; sof = lambda p: float(P.proj(p)[0][0]); med = lambda c: T["med"].get(c, 110)
    cat = lambda rem: T["med"][T["chip"]] if rem <= 60 else T["route"][min(700, max(1, jsround(rem)))]
    left = miss; tee = 0
    if not S or math.dist(S[0], q["tee"]) > 40: tee = 1; left -= 1; S = [rd(q["tee"])] + S; C = [T["driver"] if q["par"] >= 4 else T["fairway"]] + C
    a = [max(0.0, min(end, sof(p))) for p in S]; segs = [[a[i], max(a[i], a[i + 1]) if i + 1 < len(a) else max(a[i], end - 8), 0] for i in range(len(a))]
    for _ in range(left):
        bi, bv = len(segs) - 1, -1
        for i, g in enumerate(segs):
            v = (g[1] - g[0]) / (g[2] + 1)
            if v > bv + 1e-6: bv, bi = v, i
        segs[bi][2] += 1
    out = [S[0]] if tee else []; al = []
    for i, (s0, s1, n) in enumerate(segs):
        if n:
            L = s1 - s0; sp = [s0 + L * (j + 1) / (n + 1) for j in range(n)]; w = [med(C[i])] + [cat(end - x) for x in sp]; cum = 0
            for j in range(n): cum += w[j]; out.append(rd(P.at(s0 + L * cum / sum(w))))
        al.append(n)
    if tee: al = [1 + al[0]] + al[1:]
    else: al = [0] + al
    return [(float(p[0]), float(p[1])) for p in out], tuple(al)


def naive(q):
    """最單純：第一筆離發球台 40 碼以上＝開球沒記，放發球台；其他的每次塞進「平均每桿最長」的那一段，直線上平均分。"""
    K = [s["p"] for s in q["shots"]]; miss = q["on"] - len(K) - q["pen"]; tee = 0
    if not K or math.dist(K[0], q["tee"]) > 40: tee = 1; miss -= 1; K = [q["tee"]] + K
    K = K + [q["pin"]]; n = [0] * (len(K) - 1)
    for _ in range(miss): i = max(range(len(n)), key=lambda i: math.dist(K[i], K[i + 1]) / (n[i] + 1)); n[i] += 1
    out = [tuple(q["tee"])] if tee else []
    for i, c in enumerate(n):
        for j in range(1, c + 1): f = j / (c + 1); out.append(tuple(K[i][d] + (K[i + 1][d] - K[i][d]) * f for d in (0, 1)))
    return out, tuple([1 + n[0]] + n[1:] if tee else [0] + n)


def rule(q, cl):
    """一條規則就好的版本：漏的桿塞進「比平常多出最多碼」的那一段（那一段的長度－前一桿的平常碼數－已經塞進去的），位置照各桿的平常碼數分。拿來看新的算法多花的計算值不值得。"""
    S = [s["p"] for s in q["shots"]]; miss = q["on"] - len(S) - q["pen"]; DD = [cl.get(s["c"], cl["long"]) for s in q["shots"]]; tee = 0
    if not S or math.dist(S[0], q["tee"]) > 40: tee = 1; miss -= 1; S = [q["tee"]] + S; DD = [cl["drive"] if q["par"] > 3 else cl["long"]] + DD
    P = app_path(q); a = [float(P.proj(p)[0][0]) for p in S] + [P.total]; n = [0] * len(S); usual = lambda i, k: DD[i] if k == 0 else min(cl["long"], max(20, a[-1] - a[i] - DD[i] - (k - 1) * cl["long"]))
    for _ in range(miss): i = max(range(len(n)), key=lambda i: a[i + 1] - a[i] - sum(usual(i, k) for k in range(n[i] + 1))); n[i] += 1
    out = [tuple(q["tee"])] if tee else []
    for i, c in enumerate(n):
        w = [usual(i, k) for k in range(c + 1)]
        for j in range(c): out.append(tuple(map(float, P.at(a[i] + (a[i + 1] - a[i]) * sum(w[:j + 1]) / sum(w)))))
    return out, tuple([1 + n[0]] + n[1:] if tee else [0] + n)
