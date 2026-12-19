"""場次與擊球座標：球場分區名稱、每一場的擊球路線（手錶與網站合併）、失誤判斷、「打過的球場」頁。"""
from .stats import *

# ---------- 擊球座標與球場輪廓（有 data/raw/gps/<計分卡編號>.txt 的場次才有） ----------
GEO = {}     # 球場代碼 → 每洞的向量輪廓（data/course_geo/*.json），整份報表共用一份

def _inside(pt, poly):
    x, y = pt; ins = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: ins = not ins
    return ins

def fairway_offset(s, e, meters, fairways):
    """沿著垂直於擊球方向的線掃過落點，找最近的一段球道：回傳 (球道寬度碼, 落點離球道中線幾碼；正值＝偏右)。"""
    L = ((e[0] - s[0]) ** 2 + (e[1] - s[1]) ** 2) ** 0.5
    if L < 5 or not fairways: return None
    ux, uy = (e[0] - s[0]) / L, (e[1] - s[1]) / L; nx, ny = uy, -ux; ypp = meters / L * 1.09361     # n 指向行進方向的左邊
    hit = [any(_inside((e[0] + nx * t, e[1] + ny * t), p) for p in fairways) for t in range(-120, 121)]
    best = None; t = 0
    while t < len(hit):
        if hit[t]:
            u = t
            while u + 1 < len(hit) and hit[u + 1]: u += 1
            lo, hi = t - 120, u - 120; d = 0 if lo <= 0 <= hi else min(abs(lo), abs(hi))
            if hi - lo >= 6 and (best is None or d < best[0]): best = (d, lo, hi)
            t = u
        t += 1
    if not best: return None
    _, lo, hi = best
    return round((hi - lo) * ypp), round((lo + hi) / 2 * ypp)

_LAYOUT_ZH = {"East": "東", "West": "西", "South": "南", "North": "北", "Center": "中", "Mountain": "青山", "Lake": "綠水", "Left": "左", "Right": "右", "Arnold": "阿諾", "Palmer": "帕瑪"}
_LAYOUT_OVERRIDE = None

def layout_labels(layout):
    """Garmin 的分區名稱 → 這張計分卡各九洞的區名（一張 18 洞的卡如果是 C/A 這種組合就回傳兩個）。可用 data/layout_names.csv（layout,label）覆寫，label 用 / 分隔前後九。"""
    global _LAYOUT_OVERRIDE
    if _LAYOUT_OVERRIDE is None:
        p = os.path.join(ROOT, "data/layout_names.csv")
        _LAYOUT_OVERRIDE = {r["layout"]: r["label"] for r in csv.DictReader(open(p, encoding="utf-8-sig"))} if os.path.exists(p) else {}
    if layout in _LAYOUT_OVERRIDE: return [x.strip() for x in _LAYOUT_OVERRIDE[layout].split("/") if x.strip()]
    if "~" not in layout: return []
    suf = layout.split("~", 1)[1].split("+")[0].strip()                 # 「South Left+… ~ North Right」只取前面
    out = []
    for part in suf.split("/"):
        w = part.split()
        if len(w) > 1 and w[-1] in ("Left", "Right"): w = w[:-1]         # 尾巴的 Left/Right 是果嶺或發球台的左右，不是區名
        out.append("".join(_LAYOUT_ZH.get(x, x) for x in w) if all(x in _LAYOUT_ZH for x in w) else " ".join(w))
    return out

def round_parts(fname):
    """這一場每一洞屬於哪一區（組合球場才有意義）。回傳 (每洞區名的 list, 組合名稱如「青山＋綠水」)；不是組合就回傳 (None, "")。"""
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data/rounds", fname), encoding="utf-8-sig")))
    seqs = {}
    for r in rows: seqs.setdefault(r["garmin_scorecard_id"] or "site:" + r["layout"], {})[int(r["seq"])] = r["layout"]   # 只有網站紀錄的場次沒有計分卡編號，依分區分組
    lab = {}
    for sid, d in seqs.items():
        L = layout_labels(next(iter(d.values()))); ss = sorted(d)
        for i, q in enumerate(ss): lab[q] = (L[1] if len(L) == 2 and len(ss) > 9 and i >= 9 else L[0]) if L else ""
    per = [lab[q] for q in sorted(lab)]; groups = [x for i, x in enumerate(per) if i == 0 or x != per[i - 1]]
    if len(groups) < 2 or not all(groups): return None, ""
    return per, "＋".join(groups)

def bad_shot(shots, k, med, roles, mode=None):
    """明細表裡要圈起來的失誤，回傳哪一類（使用者 2026-12-15，issue #240：失誤＝多花了一桿的事，分開算、不混成一個數字）：
    "pen" 罰桿（下水、OB）；"chip" 切不上（切球 A 杆、54 度之後還有下一桿）；"mis" 打壞——
    一號木：距離不到常態（中位數）的 70%；鐵桿、鐵木桿（其他全揮桿）：沒有打到正常的距離＝不到眾數的 90%（和「成功」同一個定義）。
    兩種都要同時不到擊球前離旗桿距離的同一個比例（本來就只差一點就到的不算）。三推另外從每洞的推桿數算。"""
    c, d, sr, wc, hz, pin = shots[k]
    if hz: return "pen"
    chip = lambda x: roles.get(x) == "chip" or x == SAND_CLUB
    if chip(c):
        return "chip" if k + 1 < len(shots) else 0                  # 切了之後還有下一桿（不是推桿）＝沒切上果嶺
    if d is None or roles.get(c) not in ("full", "recovery") and c != DRIVER: return 0
    room = pin * 1.09361 if pin else None
    if c == DRIVER:
        m, k_ = med.get(c), MISHIT_RATIO
    else:
        m, k_ = (mode or {}).get(c) or med.get(c), SUCCESS
    if not m: return 0
    return "mis" if d < k_ * m and (room is None or d < k_ * room) else 0

def round_gps(fname):
    """讀一場的擊球座標；沒有就回傳 None。前九後九是兩張計分卡、兩個球場代碼，洞號會重複，所以每一洞都帶自己的球場代碼和這一場的第幾洞。"""
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data/rounds", fname), encoding="utf-8-sig")))
    seq_of = {(r["garmin_scorecard_id"], int(r["hole"])): int(r["seq"]) for r in rows}
    roles = club_roles(); holes = []; drive = []
    for sid in dict.fromkeys(r["garmin_scorecard_id"] for r in rows):
        p = os.path.join(ROOT, "data/raw/gps", f"{sid}.txt")
        if not os.path.exists(p): continue
        cur = None; cid = None
        for line in open(p, encoding="utf-8"):
            c = line.rstrip("\n").split("|")
            if c[0] == "C":
                cid = c[1]
                if cid not in GEO:
                    gp = os.path.join(ROOT, "data/course_geo", f"{cid}.json")
                    GEO[cid] = json.load(open(gp))["holes"] if os.path.exists(gp) else {}
            elif c[0].startswith("H"):
                n = int(c[0][1:]); seq = seq_of.get((sid, n)); pin = c[2].split(",")
                cur = None
                if seq is None: continue
                hc, hn = cid, n                                                  # 一張 18 洞的卡可能是兩區組合：後九其實是另一個球場代碼的第 1 到 9 洞，以地圖路徑為準
                mp = c[3].split("/") if len(c) > 3 and c[3] else []
                if len(mp) >= 2 and mp[0].startswith("gid") and mp[1].startswith("hole"): hc, hn = mp[0][3:], int(mp[1][4:])
                if hc not in GEO:
                    gp = os.path.join(ROOT, "data/course_geo", f"{hc}.json")
                    GEO[hc] = json.load(open(gp))["holes"] if os.path.exists(gp) else {}
                cur = {"n": seq, "h": hn, "cid": hc, "par": int(c[1]) if c[1] else None, "pin": [int(pin[2]), int(pin[3])] if len(pin) > 3 and pin[2] else None, "shots": []}; holes.append(cur)
            elif c[0] and cur is not None:
                s, e = c[4].split(","), c[5].split(",")
                if not s[2] or not e[2]: continue
                club = c[1]; cat = "d" if club == DRIVER else "c" if roles.get(club) == "chip" else "w" if (club in WOODS or "木" in club) else "i"
                sp, ep = (int(s[2]), int(s[3])), (int(e[2]), int(e[3])); yd = round(int(c[3]) * 1.09361)
                cur["shots"].append([club, cat, sp[0], sp[1], ep[0], ep[1], yd, e[4]])
                if cat == "d" and int(c[0]) == 1:                                   # 只算開球那一桿
                    fo = fairway_offset(sp, ep, int(c[3]), GEO.get(cur["cid"], {}).get(str(cur["h"]), {}).get("fairway", []))
                    drive.append({"hole": seq, "yd": yd, "width": fo[0] if fo else None, "off": fo[1] if fo else None, "fw": e[4] == "Fairway"})
    if holes and (rows[0]["date"], merge_shots.SHORT.get(rows[0]["course"], rows[0]["course"])) in merge_shots.caddie_files():
        M = merge_shots.merge_round(fname, rows); fit = _geofit()               # 這一場網站也有記：每一洞的擊球換成兩個來源合併後的版本
        for cur in holes:
            mg = M.get(cur["n"]); ll = fit.get((cur["cid"], cur["h"]))
            if not mg: continue
            def px(q, ll=ll):
                if not q or not ll: return None
                return (round(ll[2] * (q[1] - ll[1]) + ll[3] * (q[0] - ll[0]) + ll[4]), round(ll[5] * (q[1] - ll[1]) + ll[6] * (q[0] - ll[0]) + ll[7]))
            ms = mg["shots"]; pts = [x["sp"] or px(x["s"]) for x in ms]; pinp = tuple(cur["pin"]) if cur["pin"] else None; new = []
            for k, x in enumerate(ms):
                sp = pts[k]; ep = pts[k + 1] if k + 1 < len(ms) else (pinp or x["ep"])
                if not sp or not ep: continue
                club = x["club"]; cat = "d" if club == DRIVER else "c" if roles.get(club) == "chip" else "w" if (club in WOODS or "木" in club) else "i"
                el = x["elie"] if x["src"] != "site" and not (k + 1 < len(ms) and ms[k + 1]["src"] == "site") else ("Green" if k + 1 == len(ms) else "")
                new.append([club, cat, sp[0], sp[1], ep[0], ep[1], round(x["dist_m"] * 1.09361) if x["dist_m"] is not None else 0, el or "", x["src"], x.get("haz") or ""])
            cur["shots"] = new
    if not holes and rows and rows[0].get("site_key") and (rows[0]["date"], merge_shots.SHORT.get(rows[0]["course"], rows[0]["course"])) in merge_shots.caddie_files():
        M = merge_shots.merge_round(fname, rows); fit = _geofit()               # 只有網站紀錄：用網站每一桿的 GPS 畫揮桿圖與開球
        par_of = {int(r["seq"]): int(r["par"]) for r in rows if r.get("par")}
        for seq in sorted(M):
            hd = M[seq]["hole"]; cid, hn = hd.get("cid"), hd.get("h")
            if not cid or hn is None: continue
            ll = fit.get((cid, hn))
            if not ll: continue
            if cid not in GEO:
                gp = os.path.join(ROOT, "data/course_geo", f"{cid}.json")
                GEO[cid] = json.load(open(gp))["holes"] if os.path.exists(gp) else {}
            def px(q, ll=ll):
                if not q: return None
                return (round(ll[2] * (q[1] - ll[1]) + ll[3] * (q[0] - ll[0]) + ll[4]), round(ll[5] * (q[1] - ll[1]) + ll[6] * (q[0] - ll[0]) + ll[7]))
            pinp = px(hd.get("pin")); cur = {"n": seq, "h": hn, "cid": cid, "par": par_of.get(seq), "pin": list(pinp) if pinp else None, "shots": []}; holes.append(cur)
            ms = M[seq]["shots"]; pts = [x.get("sp") or px(x.get("s")) for x in ms]
            for k, x in enumerate(ms):
                sp = pts[k]; ep = pts[k + 1] if k + 1 < len(ms) else pinp
                if not sp or not ep: continue
                club = x["club"]; cat = "d" if club == DRIVER else "c" if roles.get(club) == "chip" else "w" if (club in WOODS or "木" in club) else "i"
                yd = round(x["dist_m"] * 1.09361) if x.get("dist_m") is not None else 0
                cur["shots"].append([club, cat, sp[0], sp[1], ep[0], ep[1], yd, "Green" if k + 1 == len(ms) else "", "site", x.get("haz") or ""])
                if cat == "d" and k == 0 and x.get("dist_m") and not x.get("haz"):
                    fo = fairway_offset(sp, ep, x["dist_m"], GEO.get(cid, {}).get(str(hn), {}).get("fairway", []))
                    drive.append({"hole": seq, "yd": yd, "width": fo[0] if fo else None, "off": fo[1] if fo else None, "fw": ms[1].get("lie") == "F" if len(ms) > 1 and ms[1].get("lie") else bool(fo and fo[0] and abs(fo[1]) <= fo[0] / 2)})
    holes.sort(key=lambda h: h["n"]); drive.sort(key=lambda d: d["hole"])
    return {"holes": holes, "drive": drive} if holes else None

_GEOFIT = None
def _geofit():
    global _GEOFIT
    if _GEOFIT is None:
        from .caddie import caddie_geofit   # caddie 模組建立在本模組之上，這裡才載入，避免互相引用
        _GEOFIT = caddie_geofit()
        for fp in glob.glob(os.path.join(ROOT, "data/course_preview/*.json")):   # 沒打過、用空拍自己描的球場：預覽檔裡已經有經緯度換算
            pv = json.load(open(fp, encoding="utf-8"))
            for H in pv.get("holes", []):
                if H.get("ll") and (pv["cid"], H["h"]) not in _GEOFIT: _GEOFIT[(pv["cid"], H["h"])] = H["ll"]
    return _GEOFIT

def section_courses(con):
    """球場紀錄：每個球場、每一洞把歷次打過的路線疊在一起，下場前或打完檢討用。"""
    courses = {}      # 簡稱 → {name, layouts: {cid: {label, holes: {洞號: {par, plays: [...]}}}}}
    for rid, date, course, short, fname in con.execute("SELECT round_id, date, course, course_short, file FROM rounds ORDER BY date"):
        g = round_gps(fname)
        if not g: continue
        hrow = {seq: (par, st, putts, yd) for seq, par, st, putts, yd in con.execute("SELECT seq, par, strokes, putts, length_yd FROM holes WHERE round_id=?", (rid,))}
        layout = {r["garmin_scorecard_id"]: r["layout"] for r in csv.DictReader(open(os.path.join(ROOT, "data/rounds", fname), encoding="utf-8-sig"))}
        cid_layout = {}
        for sid, lay in layout.items():
            p = os.path.join(ROOT, "data/raw/gps", f"{sid}.txt")
            if os.path.exists(p): cid_layout[open(p, encoding="utf-8").readline().split("|")[1]] = "／".join(layout_labels(lay))
        per = round_parts(fname)[0]
        pins = []
        for sid in layout:
            gp = os.path.join(ROOT, "data/raw/gps", f"{sid}.txt")
            if os.path.exists(gp):
                for line in open(gp, encoding="utf-8"):
                    if line.startswith("H"):
                        q = line.split("|")[2].split(",")
                        if q[0]: pins.append((int(q[0]) * 180 / 2 ** 31, int(q[1]) * 180 / 2 ** 31))      # Garmin 的 semicircle → 度
        if not pins:      # 只有桿弟記的場次（沒有手錶的 GPS）：用場次檔的旗桿座標放到地圖上（2026-12-16：第一沒有點，地圖整個沒畫出來）
            for r in csv.DictReader(open(os.path.join(ROOT, "data/rounds", fname), encoding="utf-8-sig")):
                try: pins.append((float(r["pin_lat"]), float(r["pin_lon"])))
                except (KeyError, TypeError, ValueError): pass
        c = courses.setdefault(short, {"name": course, "pins": [], "short": short, "layouts": {}, "last": date, "rounds": set()})
        c["last"] = date; c["rounds"].add(rid); c["pins"] += pins
        for H in g["holes"]:
            par, st, putts, yd = hrow.get(H["n"], (H["par"], None, None, None))
            L = c["layouts"].setdefault(H["cid"], {"cid": H["cid"], "label": (per[H["n"] - 1] if per and H["n"] <= len(per) else "") or cid_layout.get(H["cid"], ""), "holes": {}})
            hh = L["holes"].setdefault(H["h"], {"h": H["h"], "par": par, "plays": [], "yds": []})
            if yd: hh["yds"].append(yd)
            hh["plays"].append({"date": date, "st": st, "putts": putts, "pin": H["pin"], "shots": H["shots"]})
    out = []
    for c in courses.values():
        for L in c["layouts"].values():
            for hh in L["holes"].values():
                y = sorted(hh.pop("yds")); hh["yd"] = round(y[len(y) // 2]) if y else None      # 洞長：歷次開球點到旗桿的中位數
    for c in sorted(courses.values(), key=lambda c: c["last"], reverse=True):
        lays = [{"cid": L["cid"], "label": L["label"], "holes": [L["holes"][k] for k in sorted(L["holes"])]} for L in c["layouts"].values()]
        ll = [round(sum(p[0] for p in c["pins"]) / len(c["pins"]), 4), round(sum(p[1] for p in c["pins"]) / len(c["pins"]), 4)] if c["pins"] else None
        tw = bool(ll) and 21.5 < ll[0] < 25.6 and 119 < ll[1] < 122.5
        out.append({"short": c["short"], "name": c["name"], "n": len(c["rounds"]), "last": c["last"], "layouts": lays, "ll": ll, "region": ("北台灣" if ll[0] > 24.5 else "中台灣" if ll[0] > 23.6 else "南台灣") if tw else ("越南河內" if 20 < ll[0] < 22 and 105 < ll[1] < 106.6 else "越南" if 8 < ll[0] < 23.5 and 102 < ll[1] < 110 else "國外") if ll else "其他"})
    note = "每一洞把歷次的擊球路線疊在同一張圖上，最近一次最清楚，越早的越淡。紅＝一號木、橘＝鐵木桿、藍＝鐵桿、細白線＝切球桿。球場輪廓是依 Garmin 地圖重新描的示意圖。"
    return {"id": "courses", "title": "打過的球場", "note": note, "kind": "courses", "data": out, "table": {"head": [], "rows": []}}


def section_collect(con):
    """成績→球場（球場收集）：每座打過的球場打過幾場、第一次、最近一次、最好的總桿（同類場次比：18 洞 > 短球場 > 九洞）。
    分母（全台有幾座球場）由網頁用 REPORT.cm 算；網站在瀏覽器裡算時照 src/web/local_geo.js 的 section_collect，兩邊同一個定義。"""
    by = {}
    for short, course, date, st, cat in con.execute("SELECT course_short, course, date, strokes, category FROM rounds ORDER BY date, round_id"):
        if short: by.setdefault(short, {"short": short, "name": course, "rs": []})["rs"].append((date, st, cat))
    out = []
    for c in by.values():
        ds = sorted(r[0] for r in c["rs"]); cat = next((k for k in ("full_18", "short_course", "nine") if any(r[2] == k for r in c["rs"])), None)
        ss = [r[1] for r in c["rs"] if r[2] == cat and r[1] is not None] if cat else []
        out.append({"short": c["short"], "name": c["name"], "n": len(c["rs"]), "first": ds[0], "last": ds[-1], "best": min(ss) if ss else None})
    return {"id": "courses", "title": "", "note": "", "kind": "courses", "data": out, "table": {"head": [], "rows": []}}
