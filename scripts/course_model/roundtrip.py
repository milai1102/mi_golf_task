"""驗收：把 data/course_model/<簡稱>.txt 轉回桿弟現在用的資料（REPORT 的 holes：tee、pin、path、k、ll；REPORT.geo 的多邊形，像素），
和 reports/caddie.html 現在的比，列出差多少。目標：打過的球場轉回來幾乎一樣（只差經緯度取到小數第 6、7 位的捨入）。

另外用轉回來的發球台、旗桿、輪廓重算一次桿弟的瞄準線（src/report/caddie.py 的 caddie_route），看會不會因為捨入而變。

用法：python3 scripts/course_model/roundtrip.py [簡稱 …] [--route]
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CODE, OUT, report, px_of
import fmt
from build import frame_ll

KINDS = ("outline", "fairway", "green", "sand", "water", "tree")


def to_caddie(M):
    """新格式 → {(cid, 洞): {hole: {...}, geo: {...}}}，只轉原本就有的（補上的 fill 另外列）。"""
    cid_of = {n["label"]: n.get("cid") for n in M["nines"]}
    out = {}
    for H in M["holes"]:
        fr = fmt.one(H, "frame")
        if not fr: continue
        cid = cid_of.get(H["nine"]) or (M["garmin"][0] if M["garmin"] else "")
        ll = frame_ll(fr["coords"], int(fr["attrs"].get("size", 730)))
        P = lambda q: list(px_of(ll, q[0], q[1]))
        h = {"h": H["n"], "par": H["par"], "k": float(fr["attrs"]["k"]), "ll": ll}
        t, p, r = fmt.one(H, "tee"), fmt.one(H, "pin"), fmt.one(H, "route")
        if t: h["tee"] = P(t["coords"][0]); h["yd"] = int(t["attrs"]["yd"]) if t["attrs"].get("yd") not in (None, "None") else None
        if p: h["pin"] = P(p["coords"][0])
        if r: h["path"] = [P(q) for q in r["coords"]]
        geo, fill = {}, {}
        for k in KINDS:
            for it in fmt.items(H, k):
                (fill if it["attrs"].get("fill") else geo).setdefault(k, []).append([P(q) for q in it["coords"]])
        out[(cid, H["n"])] = {"hole": h, "geo": geo, "fill": fill}
    return out


def _d(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])


def compare(short, route=False):
    R = report(); sec = next(s for s in R["sections"] if s.get("kind") == "caddie")
    M = fmt.load(os.path.join(OUT, f"{short}.txt")); C = to_caddie(M)
    old = {(L["cid"], H["h"]): H for c in sec["data"] if c["short"] == short for L in c["layouts"] for H in L["holes"]}
    st = {"holes": 0, "missing": 0, "tee": 0, "pin": 0, "path": 0, "k": 0, "poly_n_diff": 0, "poly_max": 0, "fill": 0, "route_changed": 0, "route_max": 0, "yd_diff": 0}
    bad = []
    for key, H0 in old.items():
        if key not in C: st["missing"] += 1; bad.append(f"{key} 轉不回來"); continue
        st["holes"] += 1; n = C[key]; H1 = n["hole"]
        st["tee"] = max(st["tee"], _d(H0["tee"], H1["tee"])); st["pin"] = max(st["pin"], _d(H0["pin"], H1["pin"]))
        st["k"] = max(st["k"], abs(H0["k"] - H1["k"]))
        if H0.get("yd") != H1.get("yd"): st["yd_diff"] += 1
        if len(H0["path"]) != len(H1["path"]): bad.append(f"{key} 路線點數 {len(H0['path'])}→{len(H1['path'])}")
        else: st["path"] = max(st["path"], max(_d(a, b) for a, b in zip(H0["path"], H1["path"])))
        g0 = R["geo"].get(key[0], {}).get(str(key[1]), {})
        for k in KINDS:
            a = [p for p in g0.get(k) or [] if p and len(p) >= 3]; b = n["geo"].get(k, [])
            if len(a) != len(b): st["poly_n_diff"] += 1; bad.append(f"{key} {k} 個數 {len(a)}→{len(b)}"); continue
            for pa, pb in zip(a, b):
                if len(pa) != len(pb): bad.append(f"{key} {k} 點數不同"); continue
                st["poly_max"] = max(st["poly_max"], max(_d(u, v) for u, v in zip(pa, pb)))
        st["fill"] += sum(len(v) for v in n["fill"].values())
        if route:
            sys.path.insert(0, os.path.join(CODE, "src"))
            from report.caddie import caddie_route
            tee = [round(v) for v in H1["tee"]]; pin = [round(v) for v in H1["pin"]]
            g1 = {k: [[[round(x), round(y)] for x, y in p] for p in v] for k, v in n["geo"].items()}
            r1 = caddie_route(tee, pin, H1["k"], g1, H1["par"])
            if [list(map(round, p)) for p in r1] != H0["path"]:
                st["route_changed"] += 1
                if len(r1) == len(H0["path"]): st["route_max"] = max(st["route_max"], max(_d(a, b) for a, b in zip(r1, H0["path"])))
                else: st["route_max"] = max(st["route_max"], 999)
    return st, bad


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        R = report(); sec = next(s for s in R["sections"] if s.get("kind") == "caddie")
        args = list(dict.fromkeys(c["short"] for c in sec["data"]))
    print("| 球場 | 洞 | 轉不回來 | 發球台最大差(px) | 旗桿 | 路線 | k | 多邊形個數不同 | 多邊形頂點最大差(px) | 補上的多邊形 | 碼數不同 | 重算瞄準線不同 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    allbad = []
    for s in args:
        st, bad = compare(s, "--route" in sys.argv); allbad += [f"{s} {b}" for b in bad]
        print(f"| {s} | {st['holes']} | {st['missing']} | {st['tee']:.3f} | {st['pin']:.3f} | {st['path']:.3f} | {st['k']:.4f} | {st['poly_n_diff']} | {st['poly_max']:.3f} | {st['fill']} | {st['yd_diff']} | "
              + (f"{st['route_changed']}（最多差 {st['route_max']:.0f} px）" if "--route" in sys.argv else "沒算") + " |")
    if allbad: print("\n差異：\n" + "\n".join("- " + b for b in allbad[:200]))


if __name__ == "__main__":
    main()
