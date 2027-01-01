"""補的開球放哪裡：球場檔預設的發球台、照今天其他洞站的顏色、照今天其他洞「比預設往前幾碼」的中位數，哪一種最近。
預設的發球台如果是用自己的開球點做的，換成別場的；沒有別場的，用球場檔其他來源的第一個（沒有就不考）。「只用前面的洞」＝打球當下知道的。"""
import collections, statistics as st
import numpy as np
import data as D, fill as F, tee_miss, tee_color

X = tee_miss.pts(); CC = tee_color.colors(); TS = D.tee_src(); by = collections.defaultdict(list); rd = collections.defaultdict(list)
for o in X: by[o[2]].append(o)
for o in X:
    if o[1] == "2026-11-28" and o[2][1] == 3 and o[0] == "app" and min(D.dist(o[4], t) for t in [o[3]["tee"]]) > 100: continue      # 開球真的忘了、到第二桿才補按的那一洞
    H = o[3]; L = [(w, s, D.to_yd(H, *q)) for w, s, q in CC.get(o[2], [])]; oth = [x[4] for x in by[o[2]] if x[1] != o[1]]; T0 = None
    if TS.get(o[2]) != "gps": T0 = H["tee"]
    elif oth: T0 = tuple(st.median(q[i] for q in oth) for i in (0, 1))
    else: T0 = next((q for w, s, q in L if s != "gps"), None)
    if not T0: continue
    P = F.make_path([T0] + list(H["path"][1:-1]) + [H["pin"]]); rd[o[0], o[1]].append(dict(H=H, p=o[4], T0=T0, P=P, s=F.project(P, o[4])[0], L=[(w, q) for w, s, q in L if s != "gps"] + [("預設", T0)], own=TS.get(o[2]) == "gps" and bool(oth)))


def err(r, O, how):
    if how == "預設" or len(O) < 3: return D.dist(r["p"], r["T0"])
    if how == "往前": m = st.median(x["s"] for x in O); m = m if abs(m) >= 8 else 0; return D.dist(r["p"], F.point(r["P"], max(-30, min(80, m)), 0))
    d = collections.defaultdict(list); [d[w].append(D.dist(x["p"], q)) for x in O for w, q in x["L"]]; c = [(st.median(d[w]) + (0 if w == "預設" else 5), q) for w, q in r["L"] if len(d[w]) >= 3]; return D.dist(r["p"], min(c, key=lambda z: z[0])[1]) if c else D.dist(r["p"], r["T0"])


if __name__ == "__main__":
    for src in ("app", "watch"):
        for live in (False, True):
            R = {h: [] for h in ("預設", "顏色", "往前")}; U = {h: [] for h in R}
            for (s, rid), Z in rd.items():
                if s != src: continue
                for i, r in enumerate(Z):
                    O = Z[:i] if live else Z[:i] + Z[i + 1:]
                    for h in R: e = err(r, O, h); R[h].append(e); (U[h].append(e) if not r["own"] else None)
            print(src, "只用前面的洞" if live else "用今天其他洞", {h: (len(v), *np.percentile(v, [50, 75, 90]).round()) for h, v in R.items()}, "｜沒有自己開球點的洞", {h: (len(v), *np.percentile(v, [50, 75, 90]).round()) for h, v in U.items() if v})
    for (s, rid), Z in sorted(rd.items()):
        if s == "app" or any(not r["own"] for r in Z): print(s, rid, Z[0]["H"]["short"], len(Z), {h: round(st.median(err(r, Z[:i] + Z[i + 1:], h) for i, r in enumerate(Z))) for h in ("預設", "顏色", "往前")})
