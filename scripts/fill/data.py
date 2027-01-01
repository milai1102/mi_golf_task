"""漏記的桿猜位置：讀資料、挑出「每一桿都有記」的洞當標準答案。

- 兩種來源：手機桿弟（data/raw/caddie）和手錶（data/raw/gps＋data/rounds）。兩邊都有的場次只用手機那一份。
- 位置全部換成「這一洞的平面、單位碼」（球場檔的圖框 × 每像素幾碼），程式裡、輸出裡都沒有經緯度。
- 挑洞的規則在 app_holes()、watch_holes()，每一關擋掉幾洞記在 DROP。
"""
import collections, csv, glob, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DATA = os.environ.get("FILL_DATA", "/home/milai/mi_golf_task/data")       # 手錶的 GPS 只在伺服器的工作副本裡
os.makedirs(os.environ.get("FILL_TMP", "/tmp/fill"), exist_ok=True)
TMP = os.environ.get("FILL_TMP", "/tmp/fill")
K = 180 / 2 ** 31
DRIVER = "一號木桿"
CHIP = {"A杆", "54度", "60度"}
DROP = collections.Counter()


def courses():
    """全部球場，照桿弟同一套轉法（src/course_model/caddie_dump.js）：{(球場代碼, 洞號): {short, par, k, ll, tee, pin, path, geo}}，長度都換成碼。"""
    f = os.path.join(TMP, "dump.json")
    if not os.path.exists(f):
        open(f, "w").write(subprocess.run(["node", os.path.join(REPO, "src/course_model/caddie_dump.js")], capture_output=True, text=True, check=True).stdout)
    D = json.load(open(f)); out = {}
    for C in D["data"]:
        for L in C["layouts"]:
            for H in L["holes"]:
                k = H["k"]; g = D["geo"].get(L["cid"], {}).get(str(H["h"]), {})
                out[(L["cid"], H["h"])] = {"short": C["short"], "par": H["par"], "k": k, "ll": H["ll"], "tee": sc(H["tee"], k), "pin": sc(H["pin"], k),
                                           "path": [sc(q, k) for q in H["path"]], "nopos": bool(H.get("nopos") or H.get("sch")), "yd": H.get("yd"),
                                           "geo": {kk: [[sc(q, k) for q in pl] for pl in v] for kk, v in g.items()}}
    return out


def sc(q, k): return (q[0] * k, q[1] * k)


def to_yd(H, lat, lon):
    ll, k = H["ll"], H["k"]
    return ((ll[2] * (lon - ll[1]) + ll[3] * (lat - ll[0]) + ll[4]) * k, (ll[5] * (lon - ll[1]) + ll[6] * (lat - ll[0]) + ll[7]) * k)


def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])


def tee_src():
    """{(簡稱, 分區, 洞號): 第一個發球台的來源}。gps＝用作者自己的開球點做的，考開球那一題時不能直接用。"""
    sys.path.insert(0, os.path.join(REPO, "src/course_model")); import fmt
    out = {}
    for p in glob.glob(os.path.join(REPO, "data/course_model/*.txt")):
        M = fmt.parse(open(p, encoding="utf-8").read()); nines = {n["label"]: n.get("cid") for n in M["nines"]}
        for h in M["holes"]:
            t = next((i for i in h["items"] if i["kind"] == "tee"), None)
            cid = nines.get(h["nine"]) or (M["garmin"][0] if M["garmin"] and not M["nines"] else f"cm:{M['course']}:{h['nine'] or 0}")
            out[(cid, h["n"])] = t["src"] if t else None
    return out


def app_holes(CO, TS):
    """手機桿弟的洞。留下：幾 ON＝記到的桿數、沒有罰桿、每一桿都是當下的 GPS 或自己拖過的位置（不是事後在圖上補的）。"""
    out = []
    for p in sorted(glob.glob(os.path.join(DATA, "raw/caddie/*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        for key, h in d["holes"].items():
            DROP["app 全部"] += 1
            cid, n = key.rsplit("_", 1); n = int(n); H = CO.get((cid, n)); S = h.get("shots", [])
            pen = sum(s.get("pen") or 0 for s in S) + (h.get("pen") or 0)
            if pen: DROP["app 有罰桿"] += 1; continue
            if h.get("on") is None or h["on"] != len(S): DROP["app 桿數對不上幾 ON"] += 1; continue
            if any(s.get("ins") or s.get("est") or s.get("lat") is None or (s.get("pos") != "gps" and not s.get("drag")) for s in S): DROP["app 有事後補的桿"] += 1; continue
            if not H or H["nopos"]: DROP["app 球場檔沒有位置"] += 1; continue
            q = lambda s: to_yd(H, *(s["drag"] if s.get("drag") else (s["lat"], s["lon"])))
            pp = h.get("pp")
            out.append({"rid": d["date"], "src": "app", "key": (cid, n), "par": H["par"], "H": H, "tee_src": TS.get((cid, n)), "on": h["on"], "putts": h.get("putts"), "steps": h.get("steps"),
                        "pp": to_yd(H, pp["lat"], pp["lon"]) if pp else None, "ppt": pp["t"] / 1000 if pp and pp.get("t") else None,
                        "S": [{"p": q(s), "c": s["club"], "t": s["t"] / 1000, "l": s.get("lie")} for s in S]})
    return out


def watch_raw(CO, rounds=None):
    """手錶的每一洞（還沒挑）：[(日期, 來源列, 球場檔的洞, 擊球)]。"""
    sys.path.insert(0, os.path.join(REPO, "src")); import merge_shots as ms
    ms.ROOT = os.path.dirname(DATA)
    for p in sorted(glob.glob(os.path.join(DATA, "rounds/*.csv"))):
        rows = list(csv.DictReader(open(p, encoding="utf-8-sig"))); date = rows[0]["date"]
        if rounds is not None and not rounds(date): continue
        gps = {}
        for sid in dict.fromkeys(r["garmin_scorecard_id"] for r in rows):
            if sid:
                for (cid, h, n_), v in ms.garmin_gps(sid).items(): gps[(sid, n_)] = (cid, h, v)
        by = {}
        for r in rows: by.setdefault(int(r["seq"]), []).append(r)
        holes = []
        for seq, rs in sorted(by.items()):
            g = gps.get((rs[0]["garmin_scorecard_id"], int(rs[0]["hole"])))
            if not g: continue
            rr = {int(r["shot_no"]): r for r in rs if r["shot_no"]}
            S = [{"c": rr[s["no"]]["club"], "ty": rr[s["no"]]["shot_type"], "lat": s["s"], "e": s["e"], "t": s["t"], "l": {"TeeBox": "T", "Fairway": "F", "Rough": "R", "Bunker": "B"}.get(rr[s["no"]]["start_lie"])}
                 for s in g[2]["shots"] if s["no"] in rr and rr[s["no"]]["shot_type"] != "PUTT"]
            holes.append((rs[0], (g[0], g[1]), S))
        gaps = sorted(b["t"] - a["t"] for _, _, S in holes for a, b in zip(S, S[1:]) if a["t"] and b["t"])
        fake = bool(gaps) and gaps[len(gaps) // 2] < 10                       # 整場的時間是補的（一桿差一秒）：時間不能用
        yield date, fake, holes


def watch_holes(CO, TS, skip):
    """手錶的洞。留下：總桿−推桿＝記到的桿數（沒有罰桿）、推桿 1–2（推桿多半是估的：漏記一桿會變成多一推，所以 3 推的不用）、
    第一桿是發球台、每一桿接得上（這一桿的落點就是下一桿的起點）、落在這一洞的範圍。"""
    out = []
    for date, fake, holes in watch_raw(CO, lambda d: d not in skip):
        for r, key, S in holes:
            DROP["手錶 全部"] += 1
            H = CO.get(key)
            if not H or H["nopos"]: DROP["手錶 球場檔沒有位置"] += 1; continue
            if not r["hole_strokes"] or not r["putts"] or not S: DROP["手錶 沒有桿數或推桿"] += 1; continue
            on = int(r["hole_strokes"]) - int(r["putts"])
            if int(r["penalties"] or 0): DROP["手錶 有罰桿"] += 1; continue
            if on != len(S): DROP["手錶 桿數對不上"] += 1; continue
            if r["putts_source"] == "estimated" and int(r["putts"]) > 2: DROP["手錶 推桿是估的、3 推"] += 1; continue
            if any(s["lat"] is None for s in S): DROP["手錶 缺位置"] += 1; continue
            P = [to_yd(H, *s["lat"]) for s in S]; E = [to_yd(H, *s["e"]) if s["e"] else None for s in S]
            if S[0]["ty"] != "TEE" or dist(P[0], H["tee"]) > 120: DROP["手錶 第一桿不在發球台"] += 1; continue
            if any(E[i] is None or dist(E[i], P[i + 1]) > 25 for i in range(len(P) - 1)): DROP["手錶 前後兩桿接不上"] += 1; continue
            if any(dist(a, b) > 300 for a, b in zip(P, P[1:] + [H["pin"]])): DROP["手錶 一桿超過 300 碼"] += 1; continue
            out.append({"rid": date, "src": "watch", "key": key, "par": int(r["par"]), "H": H, "tee_src": TS.get(key), "on": on, "putts": int(r["putts"]), "ps": r["putts_source"], "steps": None, "pp": None, "ppt": None,
                        "S": [{"p": q, "c": s["c"], "t": None if fake else s["t"], "l": s["l"]} for q, s in zip(P, S)]})
    return out


def label_noise(CO):
    """手錶那一套挑法有多少洞其實漏了一桿：用有真正推桿數、手錶也有戴的場次，假裝推桿是估的再挑一次。回傳 (挑中的, 其中錯的)。"""
    sys.path.insert(0, os.path.join(REPO, "src"))
    n = bad = 0; det = []
    for date, fake, holes in watch_raw(CO, lambda d: d in ("2026-11-20", "2026-11-26", "2026-11-28", "2026-12-01")):
        for r, key, S in holes:
            st, pu = int(r["hole_strokes"] or 0), r["putts"]
            if not st or pu == "" or not S: continue
            est = st - len(S) - int(r["penalties"] or 0)
            if 1 <= est <= 2:
                n += 1; b = est != int(pu) or int(r["penalties"] or 0) > 0; bad += b; det.append((date, est - int(pu)))
    return n, bad, collections.Counter(x[1] for x in det)


def loo_tee(holes, CO, TS):
    """每一洞考試時用的發球台。球場檔的發球台如果是用作者自己的開球點做的（gps），換成「別場」開球點的中位數；沒有別場就標 tee_ok＝False（開球那一題不考這一洞）。"""
    by = {}
    for h in holes: by.setdefault(h["key"], []).append((h["rid"], h["S"][0]["p"]))
    for h in holes:
        h["tee"] = h["H"]["tee"]; h["tee_ok"] = True
        if h["tee_src"] == "gps":
            o = [q for r, q in by[h["key"]] if r != h["rid"]]
            if o:
                xs, ys = sorted(q[0] for q in o), sorted(q[1] for q in o); m = len(o) // 2
                h["tee"] = ((xs[m] + xs[~m]) / 2, (ys[m] + ys[~m]) / 2)
            else: h["tee_ok"] = False


def load():
    CO, TS = courses(), tee_src()
    A = app_holes(CO, TS); W = watch_holes(CO, TS, {os.path.basename(p)[:10] for p in glob.glob(os.path.join(DATA, "raw/caddie/*.json"))})
    HS = W + A; loo_tee(HS, CO, TS)
    return HS


if __name__ == "__main__":
    HS = load(); CO = courses()
    for k, v in DROP.items(): print(k, v)
    for s in ("watch", "app"):
        X = [h for h in HS if h["src"] == s]; print(s, "洞", len(X), "場", len({h["rid"] for h in X}), "桿", sum(h["on"] for h in X), "發球台可考", sum(h["tee_ok"] for h in X), "有時間", sum(h["S"][0]["t"] is not None for h in X), "par", collections.Counter(h["par"] for h in X), "on", sorted(collections.Counter(h["on"] for h in X).items()))
        print("  推桿", collections.Counter((h.get("ps"), h["putts"]) for h in X)); print("  發球台來源", collections.Counter(h["tee_src"] for h in X))
        d = sorted(dist(h["S"][0]["p"], h["tee"]) for h in X if h["tee_ok"]); print("  開球點離發球台", [round(d[int(len(d) * q)]) for q in (.1, .25, .5, .75, .9, .95)])
    print("標準答案裡混進錯的比例", label_noise(CO))
