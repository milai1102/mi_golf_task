"""「第一下按在哪裡，才算開球忘了按」：用自己全部場次真的開球點、真的第二桿來定距離。
開球點：手機每一洞的第一桿（球位是發球台）、手錶標成開球的那一桿。第二桿：接在後面的那一桿。離最近的發球台＝這一洞球場檔裡全部顏色的發球台取最近的。
球場檔的發球台多半是用他自己的開球點做的，別人、別座不會這麼準，所以另外算「只用球場檔以外來源、或別場開球點」的距離（loo）。"""
import collections, csv, glob, json, os, sys
import numpy as np
import data as D, fill as F


def pts():
    """每一洞的（來源, 場, 洞, 標準桿, 第一桿位置, 第二桿位置, 第一桿打多遠, 定位誤差）。不挑洞：有罰桿、少桿的都算。"""
    CO = D.courses(); out = []
    for p in sorted(glob.glob(os.path.join(D.DATA, "raw/caddie/*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        for key, h in d["holes"].items():
            cid, n = key.rsplit("_", 1); H = CO.get((cid, int(n))); S = h.get("shots", [])
            if not H or H["nopos"] or not S: continue
            if S[0].get("ins") or S[0].get("est") or S[0].get("lie") not in (None, "T"): continue
            q = [D.to_yd(H, s["lat"], s["lon"]) if s.get("lat") is not None and not s.get("ins") else None for s in S[:2]] + [None]
            if q[0]: out.append(("app", d["date"], (cid, int(n)), H, q[0], q[1], S[0].get("acc"), S[1].get("lie") if len(S) > 1 else None))
    have = {o[1] for o in out}
    for date, fake, holes in D.watch_raw(CO, lambda x: x not in have):
        for r, key, S in holes:
            H = CO.get(key)
            if not H or H["nopos"] or not S or S[0]["ty"] != "TEE" or S[0]["l"] != "T" or not S[0]["lat"]: continue
            out.append(("watch", date, key, H, D.to_yd(H, *S[0]["lat"]), D.to_yd(H, *S[1]["lat"]) if len(S) > 1 and S[1]["lat"] else None, None, S[1]["l"] if len(S) > 1 else None))
    return out


if __name__ == "__main__":
    import tee_color; CC = tee_color.colors(); TS = D.tee_src(); X = pts(); by = collections.defaultdict(list)
    for o in X: by[o[2]].append(o)
    R = []
    for src, rid, key, H, a, b, acc, lie in X:
        T = [D.to_yd(H, *q) for _, _, q in CC.get(key, [])] or [H["tee"]]; ng = [D.to_yd(H, *q) for _, s, q in CC.get(key, []) if s != "gps"]; oth = [o[4] for o in by[key] if o[1] != rid]
        P = F.make_path([H["tee"]] + list(H["path"][1:-1]) + [H["pin"]]); near = lambda p, L: min(D.dist(p, t) for t in L) if L else None
        R.append(dict(src=src, rid=rid, key=key, par=H["par"], n=len(T), d1=near(a, T), d2=near(b, T) if b else None, s1=F.project(P, a), s2=F.project(P, b) if b else None, l1=near(a, ng), loo=near(a, oth), L=P["total"], acc=acc, leg=D.dist(a, b) if b else None, name=H["short"]))
    for src in ("app", "watch"):
        Y = [r for r in R if r["src"] == src]; d = np.array([r["d1"] for r in Y]); print("==", src, "場", len({r["rid"] for r in Y}), "開球", len(Y), "離最近發球台 50/90/95/99/最大", *np.percentile(d, [50, 90, 95, 99, 100]).round())
        for t in (40, 60, 80, 100, 110, 120, 130, 150): print("   門檻", t, "開球誤判", int((d > t).sum()), "／第二桿抓到（4、5 桿洞）", *(lambda z: (round(float(np.mean(z > t)), 3), len(z)))(np.array([r["d2"] for r in Y if r["d2"] is not None and r["par"] > 3])), "（3 桿洞）", *(lambda z: (round(float(np.mean(z > t)), 3), len(z)))(np.array([r["d2"] for r in Y if r["d2"] is not None and r["par"] == 3])))
    for k, lb in (("l1", "只用不是自己做的發球台"), ("loo", "只用別場的開球點")):
        d = np.array([r[k] for r in R if r[k] is not None]); print(lb, len(d), *np.percentile(d, [50, 90, 95, 99, 100]).round(), {t: int((d > t).sum()) for t in (60, 80, 100, 120, 150)})
    print("最遠的開球："); [print("  ", r["src"], r["rid"], r["name"], r["key"][1], "par", r["par"], "台", r["n"], "離", round(r["d1"]), "往前", round(r["s1"][0]), "偏", round(r["s1"][1]), "洞長", round(r["L"]), "下一桿離", r["d2"] and round(r["d2"])) for r in sorted(R, key=lambda r: -r["d1"])[:14]]
    if "l1" in sys.argv: [print("  L1", r["src"], r["rid"], r["name"], r["key"][1], "離", round(r["l1"]), "往前", round(r["s1"][0]), "台", r["n"]) for r in sorted([r for r in R if r["l1"]], key=lambda r: -r["l1"])[:25]]
