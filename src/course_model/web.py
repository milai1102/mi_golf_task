"""官網計分卡、手動點的位置、最低限度：讓每一座球場都有一個檔。

- 計分卡：data/course_model/_cards/<簡稱>.txt（從官網讀下來的文字，格式見下面 parse_card；不存官網的圖）。
- 手動點的位置：data/course_model/_place/<簡稱>.txt，一洞一行（點不出來的洞寫「A3 todo 缺什麼、要哪一張 Garmin 圖」）：
      A3 tee 24.88117,121.15700 pin 24.88387,121.15566 | aerial mid | 備註
  （A3＝九洞區 A 的第 3 洞，只有一區就寫 3）。轉彎的洞可以在中間加 `via 緯,經`（可以好幾個），碼數沿著折線量。看空拍點的來源寫 aerial、對官網球道圖點的寫 web。
- 最低限度：球場範圍（OSM leisure=golf_course 的外框，沒有就中心點）＋每一洞的標準桿、碼數（計分卡；連計分卡都沒有就只有洞數）。

自動檢查：有發球台和旗桿的洞，發球台到旗桿的路線長要在計分卡「最短那一色 −10%」到「最長那一色 +10%」之間，不然寫 todo。
"""
import math, os, re
from common import OUT, YD, Local, area, centroid, dist_m, polyline_len
import fmt

CARD_DIR = os.path.join(OUT, "_cards")
PLACE_DIR = os.path.join(OUT, "_place")
TOL = 0.10


def parse_card(text):
    """COURSE／URL／SOURCE_KIND／NINES／TEES／UNITS／HOLE <區或-> <洞> par=4 黑=410 …／MAP／MAPNOTE／NOTE。"""
    C = {"url": [], "kind": "", "nines": [], "tees": [], "holes": [], "map": "", "mapnote": "", "notes": [], "units": "yd", "name": ""}
    for raw in text.splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("#"): continue
        k, _, v = ln.partition(" "); v = v.strip()
        if k == "COURSE": C["name"] = v
        elif k == "URL": C["url"] += [u.strip() for u in v.split(",") if u.strip() and u.strip() != "-"]
        elif k == "SOURCE_KIND": C["kind"] = v
        elif k == "NINES": C["nines"] = [x.strip() for x in re.split(r"[,，、]", v) if x.strip() and x.strip() != "-"]
        elif k == "TEES": C["tees"] = [x.strip() for x in re.split(r"[,，、]", v) if x.strip() and x.strip() != "-"]
        elif k == "UNITS": C["units"] = "m" if v.lower().startswith("m") else "yd"
        elif k == "MAP": C["map"] = "" if v == "-" else v
        elif k == "MAPNOTE": C["mapnote"] = v
        elif k == "NOTE": C["notes"].append(v)
        elif k == "HOLE":
            t = v.split()
            if len(t) < 2 or not t[1].isdigit(): continue
            h = {"nine": "" if t[0] == "-" else t[0], "n": int(t[1]), "par": None, "yd": {}, "hcp": None}
            for x in t[2:]:
                if "=" not in x: continue
                a, b = x.split("=", 1); b = b.strip()
                if a == "par" and b.isdigit(): h["par"] = int(b)
                elif a == "hcp" and b.isdigit(): h["hcp"] = int(b)
                elif re.fullmatch(r"\d+", b): h["yd"][a] = int(b)
            if C["units"] == "m": h["yd"] = {a: round(b / YD) for a, b in h["yd"].items()}
            C["holes"].append(h)
    if not C["tees"]:
        seen = []
        for h in C["holes"]:
            for t in h["yd"]:
                if t not in seen: seen.append(t)
        C["tees"] = seen
    return C


def load_card(short):
    fp = os.path.join(CARD_DIR, f"{short}.txt")
    return parse_card(open(fp, encoding="utf-8").read()) if os.path.exists(fp) else None


def load_place(short):
    """{(區, 洞): {"tee": [lat,lon], "pin": [lat,lon], "src": "aerial", "conf": "mid", "note": ""}}"""
    fp = os.path.join(PLACE_DIR, f"{short}.txt"); out = {}
    if not os.path.exists(fp): return out
    for raw in open(fp, encoding="utf-8"):
        ln = raw.split("#")[0].strip()
        if not ln: continue
        f = [x.strip() for x in ln.split("|")]; t = f[0].split()
        m = re.match(r"^(.*?)(\d+)$", t[0]); key = (m.group(1), int(m.group(2)))
        if len(t) > 1 and t[1] == "todo":                      # 「A3 todo 文字」：這一洞還點不出來，寫清楚缺什麼、要哪一張圖
            out.setdefault(key, {"via": []}).setdefault("todo", []).append(ln.split("todo", 1)[1].strip()); continue
        d = out.get(key) or {"via": []}
        for i in range(1, len(t) - 1, 2):
            if t[i] in ("tee", "pin"): a, b = t[i + 1].split(","); d[t[i]] = [float(a), float(b)]
            elif t[i] == "via": a, b = t[i + 1].split(","); d["via"].append([float(a), float(b)])
        sc = (f[1].split() if len(f) > 1 else []) or ["aerial"]
        d["src"] = sc[0]; d["conf"] = sc[1] if len(sc) > 1 else fmt.DEF_CONF.get(sc[0], "mid"); d["note"] = f[2] if len(f) > 2 else ""
        out[key] = d
    return out


# ---------------------------------------------------------------- 球場範圍

def _dp(pts, eps):
    """Douglas–Peucker（公尺）。"""
    if len(pts) < 3: return pts
    lc = Local(*pts[0]); xy = [lc.xy(*p) for p in pts]
    def rec(i, j):
        ax, ay = xy[i]; bx, by = xy[j]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1e-9
        k, dm = i, 0
        for t in range(i + 1, j):
            d = abs(dy * (xy[t][0] - ax) - dx * (xy[t][1] - ay)) / L
            if d > dm: k, dm = t, d
        return rec(i, k)[:-1] + rec(k, j) if dm > eps else [i, j]
    return [pts[i] for i in rec(0, len(pts) - 1)]


def boundary(O):
    """OSM leisure=golf_course 最大的那一塊外框（簡化到 8 公尺）。"""
    cs = [r for r in (O or {}).get("course", []) if len(r["pts"]) >= 4]
    if not cs: return None
    lc = lambda r: area([Local(*r["pts"][0]).xy(*p) for p in r["pts"]])
    r = max(cs, key=lc); pts = r["pts"][:-1] if r["pts"][0] == r["pts"][-1] else r["pts"]
    k = max(range(len(pts)), key=lambda i: dist_m(pts[0], pts[i]))          # 閉合的環：從最遠的那一點切成兩段各自簡化
    return _dp(pts[:k + 1], 8.0)[:-1] + _dp(pts[k:] + [pts[0]], 8.0)[:-1], r["id"]


def minimal(short, row, O, card):
    from build import OSM_SRC, WEB_SRC, INF_SRC, item, todo
    M = {"version": "1", "course": short, "name": row.get("name", short), "garmin": [], "region": row.get("county", ""), "sources": [], "nines": [], "notes": [], "tees": [], "holes": []}
    why = []; used = set()
    b = boundary(O)
    if b:
        pts, oid = b
        M["boundary"] = item("boundary", pts, "osm", note=f"OSM leisure=golf_course {oid}")
        M["center"] = item("center", [list(centroid(pts))], "osm", note="球場範圍的中心")
        used.add("osm"); why.append(("", "", "範圍", f"OSM {oid}"))
    M["notes"].append("最低限度：只有球場範圍和計分卡，洞的位置還沒有（桿弟只能畫範圍和你的位置，不給選桿建議）")
    if card: apply_card(M, card, why, used, add_missing=True)
    else:
        n = int(row.get("holes") or 18)
        for i in range(n):
            nine, k = ("", i + 1) if n <= 18 else ("ABCDEFGH"[i // 9], i % 9 + 1)
            M["holes"].append({"n": k, "par": None, "nine": nine, "attrs": {}, "items": [todo("位置、標準桿、碼數都還沒有（找不到計分卡）")]})
        if n > 18: M["nines"] = [{"label": x, "holes": 9} for x in "ABCDEFGH"[: n // 9]]
        M["notes"].append(f"找不到計分卡：只知道有 {n} 洞（維基百科）")
    from build import _sources
    _sources(M, used)
    return M, why


# ---------------------------------------------------------------- 計分卡併進來

def _nine_map(M, card):
    """計分卡的區名 → 檔裡的區名。名字一樣就對上；不一樣但區數一樣就照順序對（寫備註）。"""
    cn = card["nines"] or sorted({h["nine"] for h in card["holes"]})
    mine = [n["label"] for n in M["nines"]] or sorted({H["nine"] for H in M["holes"]})
    if not cn or cn == [""]: return {"": mine[0] if len(mine) == 1 else ""}
    if all(c in mine for c in cn): return {c: c for c in cn}
    if not M["holes"]: return {c: c for c in cn}
    if len(mine) == len(cn) and all(m not in ("", "X") for m in mine):
        M["notes"].append("計分卡的區名和檔裡的區名不同，照順序對：" + "、".join(f"{c}＝{m}" for c, m in zip(cn, mine)))
        return dict(zip(cn, mine))
    return {c: c for c in cn}


def apply_card(M, card, why, used, add_missing=True):
    from build import todo
    used.add("web")
    cn = card["nines"]
    if len(cn) >= 2 and M["holes"] and all(H["nine"] == "" for H in M["holes"]) and max(H["n"] for H in M["holes"]) <= 9 * len(cn):
        # 檔裡是連號 1–18（OSM 常這樣標），計分卡分區：照官網的區序切（1–9 第一區、10–18 第二區…）
        for H in M["holes"]: H["nine"] = cn[(H["n"] - 1) // 9]; H["n"] = (H["n"] - 1) % 9 + 1
        M["notes"].append("檔裡原本是連號，照計分卡的區序切成 " + "、".join(f"{c}（{9 * i + 1}–{9 * i + 9}）" for i, c in enumerate(cn)))
    M["tees"] = [t for t in card["tees"]]
    nm = _nine_map(M, card)
    if card["nines"] and not M["nines"]:
        M["nines"] = [{"label": nm.get(c, c), "holes": sum(1 for h in card["holes"] if h["nine"] == c)} for c in card["nines"]]
    for c in card["nines"]:
        if M["nines"] and not any(n["label"] == nm.get(c, c) for n in M["nines"]):
            M["nines"].append({"label": nm.get(c, c), "holes": sum(1 for h in card["holes"] if h["nine"] == c)})
        for n in M["nines"]:
            if n["label"] == nm.get(c, c) and n["label"] != c: n["name"] = c
    byk = {(H["nine"], H["n"]): H for H in M["holes"]}
    for h in card["holes"]:
        key = (nm.get(h["nine"], h["nine"]), h["n"]); H = byk.get(key)
        if H is None and not add_missing: continue
        if H is None:
            H = {"n": h["n"], "par": h["par"], "nine": key[0], "attrs": {}, "items": [todo("位置還沒有（只有計分卡）")]}
            M["holes"].append(H); byk[key] = H; why.append((key[0], h["n"], "全部", "只有計分卡"))
        if h["par"]:
            H["items"] = [x for x in H["items"] if not (x["kind"] == "todo" and x["note"].startswith("OSM 沒有標準桿"))]   # 計分卡有標準桿就不用猜
            if H.get("par") and H["par"] != h["par"]:
                H["items"].append(todo(f"標準桿：檔裡 {H['par']}、官網計分卡 {h['par']}，用計分卡的，要人確認"))
            H["par"] = h["par"]
        for t, y in h["yd"].items(): H["attrs"][t] = str(y)
        if h["hcp"]: H["attrs"]["hcp"] = str(h["hcp"])
    order = {nm.get(c, c): i for i, c in enumerate(card["nines"])}
    M["holes"].sort(key=lambda H: (order.get(H["nine"], 99), H["nine"], H["n"]))
    urls = "、".join(card["url"][:3])
    M["notes"].append(f"計分卡：{urls or '（沒有網址）'}" + (f"（{card['kind']}）" if card["kind"] else ""))
    for t in card["notes"]: M["notes"].append(f"計分卡備註：{t}")


def apply_place(M, place, why, used):
    from build import item, infer_green
    byk = {(H["nine"], H["n"]): H for H in M["holes"]}
    for (nine, n), d in place.items():
        H = byk.get((nine, n))
        if H is None: continue
        for t in d.get("todo", []):
            H["items"] = [x for x in H["items"] if not (x["kind"] == "todo" and x["note"].startswith("位置還沒有"))]
            if not any(x["kind"] == "todo" and x["note"] == t for x in H["items"]): H["items"].append({"kind": "todo", "note": t, "words": [], "attrs": {}})
        if "tee" not in d or "pin" not in d: continue
        H["items"] = [x for x in H["items"] if not (x["kind"] == "todo" and x["note"].startswith("位置還沒有"))]
        keep_pin = next((x for x in fmt.items(H, "pin") if x.get("src") in ("gps", "garmin")), None)       # 實打、Garmin 的旗桿不換
        if any(x.get("src") == "gps" for x in fmt.items(H, "tee")): continue                                   # 實打的發球台不換
        if keep_pin:                                             # 打過的球場從檔重做（build.py from_file）：只換發球台、路線，重跑結果一樣
            d = dict(d, pin=keep_pin["coords"][0])
            H["items"] = [x for x in H["items"] if x["kind"] not in ("tee", "route")]
        elif fmt.one(H, "pin"):                                  # 原本（OSM）就有位置、但被確認是錯的（臺灣 9 其實是第 7 洞的路線）：手點的整洞換掉
            H["items"] = [x for x in H["items"] if x["kind"] in ("todo", "info") and not x["note"].startswith(("OSM 標成第", "路線長", "OSM 路線"))]
            why.append((nine, n, "全部", "原本的位置是錯的，換成手點的"))
        pts = [d["tee"]] + d.get("via", []) + [d["pin"]]
        yd = round(polyline_len(pts) / YD)
        H["items"].append(item("tee", [d["tee"]], d["src"], d["conf"], note=d["note"] or "看空拍點的", attrs={"yd": yd}))
        if not keep_pin: H["items"].append(item("pin", [d["pin"]], d["src"], d["conf"], note="果嶺中心"))
        if d.get("via"): H["items"].append(item("route", pts, d["src"], d["conf"], note="轉彎的洞：發球台 → 轉折點 → 旗桿"))
        if not fmt.items(H, "green"): H["items"].append(item("green", infer_green(d["pin"], d["tee"]), "inferred", note="以旗桿為中心的預設大小（28×24 公尺）"))
        used.update({d["src"], "inferred"}); why.append((nine, n, "發球台/旗桿", d["src"]))


def yard_check(M):
    """有發球台＋旗桿的洞：路線長 vs 計分卡（任一色）±10%。回傳不合的 [(洞, 路線碼, 計分卡)]。"""
    bad = []
    for H in M["holes"]:
        tee = fmt.one(H, "tee"); pin = fmt.one(H, "pin"); rt = fmt.one(H, "route"); c = fmt.card_yd(M, H)
        if not (tee and pin and c) or H["nine"] == "X": continue          # X＝洞號是程式暫排的，計分卡對不上是正常的
        L = (polyline_len(rt["coords"]) if rt else dist_m(tee["coords"][0], pin["coords"][0])) / YD
        if not rt: L *= 1.0
        ok = (1 - TOL) * min(c.values()) <= L <= (1 + TOL) * max(c.values())      # 不知道是哪一色發球台：落在最短 −10% 到最長 +10% 之間
        H["items"] = [x for x in H["items"] if not (x["kind"] == "todo" and x["note"].startswith("碼數檢查"))]
        if not ok:
            lo, hi = min(c.values()), max(c.values())
            from build import todo
            H["items"].append(todo(f"碼數檢查：發球台到旗桿 {L:.0f} 碼，計分卡 {lo}–{hi} 碼（差超過 10%），發球台或旗桿要人確認"))
            bad.append((f"{H['nine']}{H['n']}", round(L), f"{lo}–{hi}"))
    return bad
