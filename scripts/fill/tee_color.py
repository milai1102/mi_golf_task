"""開球點：除了球場檔預設的發球台，用「今天其他洞站的是哪一種發球台」來選，會不會比較近。
每一洞的發球台清單照顏色（球場檔）；看今天其他洞的第一桿平均離哪一種顏色最近，這一洞就用那一種。只有各色發球台、不是用自己開球點做的球場才有差。"""
import glob, os, statistics as st, sys
import data as D
sys.path.insert(0, os.path.join(D.REPO, "src/course_model")); import fmt


def colors():
    out = {}
    for p in glob.glob(os.path.join(D.REPO, "data/course_model/*.txt")):
        M = fmt.parse(open(p, encoding="utf-8").read()); nn = {n["label"]: n.get("cid") for n in M["nines"]}
        for h in M["holes"]:
            cid = nn.get(h["nine"]) or (M["garmin"][0] if M["garmin"] and not M["nines"] else f"cm:{M['course']}:{h['nine'] or 0}")
            out[(cid, h["n"])] = [(" ".join(i["words"]) or "?", i["src"], i["coords"][0]) for i in h["items"] if i["kind"] == "tee"]
    return out


if __name__ == "__main__":
    HS = D.load(); CC = colors(); by = {}
    for h in HS: h["cc"] = [(w, s, D.to_yd(h["H"], *q)) for w, s, q in CC.get(h["key"], [])]; by.setdefault((h["src"], h["rid"]), []).append(h)
    for (src, rid), X in by.items():
        if not any(h["tee_src"] != "gps" for h in X): continue
        e0, e1, e2 = [], [], []
        for h in X:
            p = h["S"][0]["p"]; d = {}
            for o in X:
                if o is not h:
                    for w, s, q in o["cc"]: d.setdefault(w, []).append(D.dist(o["S"][0]["p"], q))
            c = [(st.median(d[w]), q) for w, s, q in h["cc"] if len(d.get(w, [])) >= 3]
            e0.append(D.dist(p, h["H"]["tee"])); e1.append(D.dist(p, min(c)[1]) if c else e0[-1]); e2.append(min(D.dist(p, q) for _, _, q in h["cc"]))
        print(src, rid, "洞", len(X), "現在的發球台：中位", round(st.median(e0)), "｜照今天的顏色", round(st.median(e1)), "｜事後挑最近的（上限）", round(st.median(e2)), {h["tee_src"] for h in X}, "有時標", [ (w, round(st.median(v))) for w, v in d.items()])
    A = [h for h in HS if h["src"] == "app"]
    for r in sorted({h["rid"] for h in A}): X = [h for h in A if h["rid"] == r and h["tee_ok"]]; print(r, len(X), "開球點誤差中位", round(st.median(D.dist(h["S"][0]["p"], h["tee"]) for h in X)) if X else "（不能考）")
