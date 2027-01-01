"""把 sim.py 存下的成績整理成報告用的表（印成 Markdown；沒有座標）。先跑 sim.py tune …、sim.py test …。"""
import math, os, pickle, statistics as st, sys
import numpy as np
import data as D, cases as C, fit, sim

R0 = pickle.load(open(os.path.join(D.TMP, "res_test.pkl"), "rb")); T0 = pickle.load(open(os.path.join(D.TMP, "res_tune.pkl"), "rb"))
A = [r for r in R0 if r["src"] == "app"]; W = [r for r in R0 if r["src"] == "watch"]; LB = {"naive": "直線平均分", "app": "桿弟現在的", "rule": "一條規則", "1d": "新的"}; NB = 2000
f0 = lambda t: f"{t[0]:.0f}（{t[1]:.0f}–{t[2]:.0f}）"; pc = lambda t: f"{t[0]:.0%}（{t[1]:.0%}–{t[2]:.0%}）"; sg = lambda p: "—" if not p else f"{p[0]:+.0f}（{p[1]:+.0f}～{p[2]:+.0f}）"


def main(R, title, scs="gabcdefz"):
    T = sim.table(R, ["naive", "app", "rule", "1d"], scs, NB); print(f"\n### {title}：{len({r['rid'] for r in R})} 場、{len({(r['rid'], r['key']) for r in R})} 洞、{len(R)} 題\n\n| 情境 | 題數 | 算法 | 誤差中位數（碼） | 75% | 90% | 10 碼內 | 20 碼內 | 30 碼內 | 分對段 | 平均每題差（和現在的比） |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for s in scs:
        for n in ("naive", "app", "rule", "1d"):
            t = T.get((s, n))
            if t: print(f"| {C.NAMES[s] if n == 'naive' else ''} | {t['n'] if n == 'naive' else ''} | {LB[n]} | {f0(t['med'])} | {f0(t['p75'])} | {f0(t['p90'])} | {t['in10'][0]:.0%} | {pc(t['in20'])} | {pc(t['in30'])} | {pc(t['gap'])} | {sg(sim.paired(R, n, 'app', s)) if n != 'app' else ''} |")


def byfield(R, title, field, vals, scs="gbdf"):
    print(f"\n### {title}\n\n| | 情境 | 題數 | 現在的：中位／90%／分對段 | 新的：中位／90%／分對段 | 平均每題差 |\n|---|---|---|---|---|---|")
    for v, lb in vals:
        X = [r for r in R if field(r) == v]
        if not X: continue
        T = sim.table(X, ["app", "1d"], scs, 300)
        for s in scs:
            a, b = T.get((s, "app")), T.get((s, "1d"))
            if a: print(f"| {lb} | {C.NAMES[s]} | {a['n']} | {a['med'][0]:.0f}／{a['p90'][0]:.0f}／{a['gap'][0]:.0%} | {b['med'][0]:.0f}／{b['p90'][0]:.0f}／{b['gap'][0]:.0%} | {sg(sim.paired(X, '1d', 'app', s))} |")


def ablation(names):
    print("\n### 拿掉一種線索（沒調過的 24 場合起來）\n\n| 拿掉 | 混合：中位 | 混合：75% | 混合：90% | 分對段 | 平均每題差（和新的比） | 中間漏一桿：90% | 最後一桿漏：90% |\n|---|---|---|---|---|---|---|---|"); T = sim.table(R0, list(names), "gbf", 500)
    for n, lb in names.items(): print(f"| {lb} | {T['g', n]['med'][0]:.0f} | {T['g', n]['p75'][0]:.0f} | {T['g', n]['p90'][0]:.0f} | {T['g', n]['gap'][0]:.0%} | {sg(sim.paired(R0, n, '1d', 'g')) if n != '1d' else ''} | {T['b', n]['p90'][0]:.0f} | {T['f', n]['p90'][0]:.0f} |")


def confidence(R, title):
    R = [r for r in R if r["sc"] in C.MIX]; cnt = {s: sum(r["sc"] == s for r in R) for s in C.MIX}; w = np.array([C.MIX[r["sc"]] / cnt[r["sc"]] for r in R]); w /= w.sum()
    p = np.array([r["m"]["1d"][0] for r in R]); ok = np.array([r["ok"]["1d"] for r in R]); r8 = np.array([max([y for y, e in zip(r["m"]["1d"][2], r["m"]["1d"][1]) if e != 9.0] or [0]) for r in R]); e = np.array([max(r["e"]["1d"]) for r in R])
    print(f"\n### 它自己說的把握準不準：{title}\n\n| 它說分對的機率 | 題數 | 它說的平均 | 真的分對 |\n|---|---|---|---|")
    for a, b in ((0, .5), (.5, .7), (.7, .85), (.85, .95), (.95, 1.01)):
        m = (p >= a) & (p < b); print(f"| {a:.0%}–{min(b, 1):.0%} | {m.sum()} | {p[m].mean():.0%} | {ok[m].mean():.0%} |")
    for th, rr in ((0, 999), (.8, 50), (.9, 50)):
        m = (p >= th) & (r8 <= rr); q = ~m; f = lambda m: f"佔 {w[m].sum():.0%}、分對段 {(w * ok)[m].sum() / w[m].sum():.0%}、最差那一點的誤差中位 {np.median(e[m]):.0f}、90% {np.percentile(e[m], 90):.0f}、超過 100 碼的 {(w * (e > 100))[m].sum() / w[m].sum():.0%}" if m.any() else "—"
        print(f"- 把握 ≥ {th:.0%} 而且圈 ≤ {rr} 碼就直接補：{f(m)}；其他的去問：{f(q)}")


def top2(R):
    for s in "bcdf":
        X = [r for r in R if r["sc"][0] == s]; print(s, len(X), "第一名對", f"{np.mean([r['ok']['1d'] for r in X]):.0%}", "前兩名裡有", f"{np.mean([r['al'] in [tuple(a) for a, _ in r['alts1'][:2]] for r in X]):.0%}")


def worst(R, k=10):
    print("\n### 最差的 10 題（不含一桿都沒記）\n\n| 來源 | 標準桿 | 幾 ON | 拿掉第幾桿 | 誤差 | 它說的把握 | 現在的算法 |\n|---|---|---|---|---|---|---|"); seen = set(); n = 0
    for r in sorted((r for r in R if r["sc"] in C.MIX), key=lambda r: -max(r["e"]["1d"])):
        if (r["rid"], r["key"]) in seen: continue
        seen.add((r["rid"], r["key"])); n += 1; print(f"| {r['src']} {r['rid']} {r['key'][0]}_{r['key'][1]} | {r['par']} | {r['on']} | {'、'.join(str(i + 1) for i in r['rm'])} | {max(r['e']['1d']):.0f} | {r['m']['1d'][0]:.0%} | {max(r['e']['app']):.0f} | 正確 {r['al']} 猜 {[a for a, _ in r['alts1'][:2]]}")
        if n >= k: break


def distort():
    """猜的位置拿去算球桿碼數會怎樣：漏一桿、而且段分對的題目，前一桿（球桿知道）的真距離和猜的距離比。"""
    HS = {(h["rid"], h["key"]): h for h in D.load()}; X = {}
    for r in R0:
        if r["sc"] not in ("b", "f") or len(r["rm"]) != 1 or not r["ok"]["1d"]: continue
        h = HS[r["rid"], r["key"]]; i = r["rm"][0]; s = h["S"][i - 1]; X.setdefault(s["c"], []).append((D.dist(s["p"], h["S"][i]["p"]), D.dist(s["p"], r["pts"]["1d"][0]), D.dist(s["p"], h["H"]["pin"])))
    print("\n### 猜的位置算出來的碼數（前一桿）\n\n| 球桿 | 桿數 | 真的：中位數 | 猜的：中位數 | 真的：標準差 | 猜的：標準差 | 真的打壞（不到七成） | 猜的打壞 | 相關 |\n|---|---|---|---|---|---|---|---|---|")
    for c, v in sorted(X.items(), key=lambda z: -len(z[1])):
        v = np.array([x for x in v if c == D.DRIVER or c in D.CHIP or x[2] > 1.2 * fit.REF.get(c, 999) * .9])
        if len(v) < 15: continue
        m = np.median(v[:, 0]); print(f"| {c} | {len(v)} | {m:.0f} | {np.median(v[:, 1]):.0f} | {v[:, 0].std():.0f} | {v[:, 1].std():.0f} | {(v[:, 0] < .7 * m).mean():.0%} | {(v[:, 1] < .7 * m).mean():.0%} | {np.corrcoef(v[:, 0], v[:, 1])[0, 1]:.2f} |")


if __name__ == "__main__":
    main(A, "手機桿弟的 8 場"); main(W, "手錶、沒調過的場次（2026-08 到 11）"); main(T0, "調整用的手錶場次（只供參考）", "g")
    byfield(A, "照標準桿分：手機", lambda r: r["par"], [(3, "Par 3"), (4, "Par 4"), (5, "Par 5")]); byfield(W, "照標準桿分：手錶", lambda r: r["par"], [(3, "Par 3"), (4, "Par 4"), (5, "Par 5")])
    byfield(W + T0, "手錶：推桿是真的記的、還是估的（全部手錶場次）", lambda r: r["ps"] == "estimated", [(False, "真的記的"), (True, "估的")], "gb")
    ablation({"1d": "（都有）", "rule": "（只用一條規則）", "1d_club": "球桿", "1d_default": "自己的碼數，改用預設", "1d_reach": "上不上得了果嶺", "1d_mishit": "打壞的可能", "1d_time": "（加上時間）", "1d_path": "路線（改成直線）", "1d_tee": "離發球台多遠、是不是一號木（改成固定 40 碼）", "new": "改用平面格子（加左右、水、樹）", "1d_gap": "（作弊：直接告訴它漏在哪一段）"})
    confidence(A, "手機"); confidence(W, "手錶"); top2(A); top2(W); worst(R0); distort()
