"""考試：把每一題丟給每一種算法，存下誤差。

python3 sim.py tune                 用來調整的場次（2026-08-01 以前的手錶），可以一直跑
python3 sim.py test                 沒調過的手錶場次（8–11 月）＋手機的 8 場；調好之後才跑
球桿碼數：tune 用「別場」；test 只用「那一天以前」的場次（和真的用起來一樣）。
走路時間：手錶的用 tune 擬合；手機的時間是按下去的時間，和手錶的不一樣，用「其他幾場手機」擬合（不含正在考的那一場）。
"""
import json, math, os, pickle, sys
for k_ in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(k_, "1")      # 六個行程各用一核
from multiprocessing import Pool
import numpy as np
import data as D, cases as C, fit, baseline as B, fill2d as F, fill as F1

V = {  # 名稱 → fill() 的選項（和預設不一樣的）；每一列拿掉一種線索
    "new": {}, "no_time": dict(time=False), "no_club": dict(club=False), "no_terrain": dict(terrain=False), "no_mishit": dict(mishit=False), "no_lateral": dict(lateral=False), "no_path": dict(path=False), "no_tee": dict(near_tee=False), "gap_only": dict(point="mode")}
V1 = {"1d": {}, "1d_time": dict(time=False), "1d_club": dict(club=False), "1d_mishit": dict(mishit=False), "1d_path": dict(path=False), "1d_tee": dict(near_tee=False), "1d_reach": dict(reach=False), "1d_default": {}, "1d_s8": dict(step=8.0), "1d_gap": {}}
PRM = F.P0


def run(a):
    h, sc, rm, cl, tm, vs = a; q = C.question(h, rm, tm); ans, al = C.answer(h, rm); r = dict(rid=h["rid"], src=h["src"], key=h["key"], par=h["par"], on=h["on"], sc=sc, rm=rm, al=al, ps=h.get("ps"), e={}, ok={}, pts={})
    def put(n, pts, a2): r["e"][n] = [math.dist(x, y) for x, y in zip(ans, pts)]; r["ok"][n] = tuple(a2) == al; r["pts"][n] = pts
    pts, a2 = B.app(q); put("app", pts, a2); pts, a2 = B.naive(q); put("naive", pts, a2); pts, a2 = B.rule(q, cl); put("rule", pts, a2)
    for v in vs:
        if v.startswith("1d"): z = F1.fill(q, fit.clubs_of([]) if v == "1d_default" else cl, dict(V1[v], force=al) if v == "1d_gap" else V1[v]); put(v, [x["p"] for x in z["pts"]], z["alloc"]); r.setdefault("m", {})[v] = (z["p"], [x["r50"] for x in z["pts"]], [x["r80"] for x in z["pts"]]); r["alts1"] = z["alts"] if v == "1d" else r.get("alts1"); continue
        cv = cl if v != "default_clubs" else fit.clubs_of([]); o = V.get(v, {}); z = F.fill(q, cv, PRM, o); put(v, [x["p"] for x in z["pts"]], z["alloc"])
        if v == "new": r.update(p=z["p"], r50=[x["r50"] for x in z["pts"]], r80=[x["r80"] for x in z["pts"]], alts=z["alts"])
    return r


def jobs(which, vs, app_time=None):
    HS = D.load(); tune = lambda h: h["src"] == "watch" and h["rid"] < fit.TUNE_END; out = []; Q = [h for h in HS if tune(h) == (which == "tune")]
    for rid in sorted({h["rid"] for h in Q}):
        past = [h for h in HS if (h["rid"] < rid if which == "test" else h["rid"] != rid and tune(h))]; cl = fit.clubs_of(past); mine = [h for h in Q if h["rid"] == rid]
        tm = PRM["time"] if mine[0]["src"] == "watch" else fit.fit_time([h for h in HS if h["src"] == "app" and h["rid"] != rid])
        for h in mine: out += [(h, sc, rm, cl, tm, vs) for sc, rm in C.cases(h, cl)]
    return out


# ---------- 成績 ----------
def table(R, names, scs="abcdefgz", nb=1000, seed=1):
    """{(情境, 算法): {med, p75, p90, in10, in20, in30, gap, n…}}，95% 區間用「整場重抽」算。"""
    rng = np.random.default_rng(seed); out = {}; rids = sorted({r["rid"] for r in R}); pick = rng.integers(0, len(rids), (nb, len(rids))); mult = np.stack([np.bincount(p, minlength=len(rids)) for p in pick]); ix = {x: i for i, x in enumerate(rids)}
    cnt = {s: sum(r["sc"] == s for r in R) for s in C.MIX}
    for s in scs:
        X = [(r, C.MIX[r["sc"]] / cnt[r["sc"]] if s == "g" else 1.0) for r in R if (s == "g" and r["sc"] in C.MIX) or r["sc"][0] == s]
        if not X: continue
        g = np.array([ix[r["rid"]] for r, _ in X for _ in r["rm"]]); w = np.array([v for r, v in X for _ in r["rm"]]); gc = np.array([ix[r["rid"]] for r, _ in X]); wc = np.array([v for _, v in X])
        for n in names:
            e = np.array([x for r, _ in X for x in r["e"][n]]); ok = np.array([float(r["ok"][n]) for r, _ in X]); i = np.argsort(e); es, ws, gs = e[i], w[i], g[i]
            def qs(ww): c = np.cumsum(ww); return [es[min(len(es) - 1, np.searchsorted(c, f * c[-1]))] for f in (.5, .75, .9)] + [float((ww * (es <= t)).sum() / c[-1]) for t in (10, 20, 30)]
            base = qs(ws) + [float((wc * ok).sum() / wc.sum())]
            bs = np.array([qs(ws * m[gs]) + [float((wc * m[gc] * ok).sum() / max((wc * m[gc]).sum(), 1e-9))] for m in mult if (m[gs] > 0).any()]); lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
            out[s, n] = dict(zip(("med", "p75", "p90", "in10", "in20", "in30", "gap"), zip(base, lo, hi))); out[s, n].update(n=len(X), pts=len(e), rounds=len(set(gc)))
    return out


def paired(R, a, b, sc, nb=2000, seed=2):
    """同一題兩種算法的誤差差（a−b，負的＝a 比較近）：平均差和 95% 區間（整場重抽）、a 比較近的題數比例。"""
    cnt = {s: sum(r["sc"] == s for r in R) for s in C.MIX}; X = [(r["rid"], np.mean(r["e"][a]) - np.mean(r["e"][b]), C.MIX[r["sc"]] / cnt[r["sc"]] if sc == "g" else 1.0) for r in R if (sc == "g" and r["sc"] in C.MIX) or r["sc"][0] == sc]
    if not X: return None
    rng = np.random.default_rng(seed); rids = sorted({x[0] for x in X}); S = np.array([[sum(x[1] * x[2] for x in X if x[0] == r), sum(x[2] for x in X if x[0] == r)] for r in rids]); i = rng.integers(0, len(rids), (nb, len(rids))); b_ = S[i].sum(1); v = b_[:, 0] / b_[:, 1]
    nz = [x for x in X if abs(x[1]) > 1]; return float(S[:, 0].sum() / S[:, 1].sum()), *map(float, np.percentile(v, [2.5, 97.5])), sum(x[1] < 0 for x in nz), len(nz)


def show(R, names, scs="abcdefgz"):
    T = table(R, names, scs, 300)
    for s in scs:
        for n in names:
            t = T.get((s, n))
            if t: print(f"{s} {n:12s} 題{t['n']:5d} 中位 {t['med'][0]:5.1f} [{t['med'][1]:.0f}–{t['med'][2]:.0f}] 75% {t['p75'][0]:5.1f} 90% {t['p90'][0]:5.1f} ≤10 {t['in10'][0]:.0%} ≤20 {t['in20'][0]:.0%} ≤30 {t['in30'][0]:.0%} 分對段 {t['gap'][0]:.0%}")


if __name__ == "__main__":
    which = sys.argv[1]; vs = sys.argv[2].split(",") if len(sys.argv) > 2 else ["new"]; J = jobs(which, vs)
    with Pool(6) as p: R = p.map(run, J, chunksize=8)
    pickle.dump(R, open(os.path.join(D.TMP, f"res_{which}.pkl"), "wb")); names = ["naive", "app", "rule"] + vs
    for s in sorted({r["src"] for r in R}):
        X = [r for r in R if r["src"] == s]; print("==", which, s, "場", len({r["rid"] for r in X}), "題", len(X)); show(X, names)
