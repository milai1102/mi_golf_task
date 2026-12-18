"""把手上所有來源合成「MI 球場簡圖格式」：data/course_model/<簡稱>.txt，旁邊一份 <簡稱>.report.md 寫每一項為什麼選這個來源。

優先順序（同一樣東西有好幾個來源時）：使用者實打 GPS ＞ Garmin 描的 ＞ OSM ＞ 空拍自動找 ＞ 推論。
- 打過的球場：桿弟現在用的資料（reports/caddie.html 的 REPORT：發球台＝實打 GPS 的開球點、旗桿＝Garmin、輪廓＝Garmin 描的向量
  或空拍＋OSM 描的）原樣換成經緯度；缺果嶺的洞再依序用 OSM、空拍自動找、推論補。
- 沒打過、OSM 有路線的球場：OSM golf=hole／pin／green／bunker／water／tee／fairway；缺的用空拍自動找、推論補；
  洞號、發球台、碼數看起來有問題的不猜，寫成 todo 要人確認。
- 其他球場：最低限度（OSM 球場範圍＋官網計分卡），見 web.py。每一座最後都併官網計分卡（_cards/）、看空拍點的位置（_place/）、做碼數檢查。
格式說明：docs/guide/course_model.md。輸出進版控（使用者 2026-12-17）；空拍圖、Garmin 原圖不散布。

用法：python3 scripts/course_model/build.py [played] [osm] [rest] [簡稱 …] [--no-aerial]（不給＝全部）
"""
import glob, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AER, DATA, OUT, YD, Local, area, centroid, dist_m, inside, ll_of, px_of, report, polyline_len
import fmt

NORTH = ("揮皇", "大溪", "美麗華", "北投國華", "東方", "臺灣", "新竹")       # 第②批
OSM_SRC = {"id": "osm", "text": "© OpenStreetMap contributors", "license": "ODbL 1.0（https://www.openstreetmap.org/copyright）；改作的資料庫要用同樣授權並標示出處"}
GARMIN_SRC = {"id": "garmin", "text": "自己重新描的球洞輪廓（參考 Garmin Connect 球洞圖）；旗桿是實打紀錄的座標", "license": ""}
GPS_SRC = {"id": "gps", "text": "使用者實打的 GPS（Garmin 手錶、桿弟網頁）", "license": "使用者自己的資料"}
AER_SRC = {"id": "aerial_auto", "text": "國土測繪中心正射影像（NLSC PHOTO2）自動辨識", "license": "只供本機推導，原圖不散布；公開前要問國土測繪中心"}
INF_SRC = {"id": "inferred", "text": "程式推論（直線路線、預設大小的果嶺…）", "license": ""}
SC_SRC = {"id": "scorecard", "text": "計分卡碼數（沿路線往回推發球台）", "license": ""}
WEB_SRC = {"id": "web", "text": "球場官網（或公開的球場介紹頁）的計分卡與球道圖：標準桿、各色發球台碼數、洞序", "license": "事實資料（洞數、標準桿、碼數）；不存官網的圖"}
AERIAL_SRC = {"id": "aerial", "text": "看空拍照片（國土測繪中心正射影像）手動點的發球台、旗桿位置", "license": "只存點出來的座標，空拍圖本身不散布"}
KNOWN = {("揮皇", "", 5): "使用者說這一洞 OSM 的發球台在樹林裡（2026-12-17），發球台要人確認",
         ("臺灣", "", 9): "第 9 洞是看空拍點的（OSM 標成第 9 洞的路線其實是第 7 洞，2026-12-17）：西半段和果嶺被雲遮住，要 Garmin 第 9 洞的球洞圖確認發球台和果嶺"}
ALL_SRC = (GPS_SRC, GARMIN_SRC, OSM_SRC, WEB_SRC, AERIAL_SRC, SC_SRC, AER_SRC, INF_SRC)
GREEN_NEAR_M = 40 * YD          # 和桿弟一樣：離旗桿 40 碼內的「果嶺」才是這一洞的果嶺


def frame_corners(ll, size=730):
    return [list(ll_of(ll, 0, 0)), list(ll_of(ll, size, 0)), list(ll_of(ll, 0, size))]


def frame_ll(corners, size=730):
    """三個角（左上、右上、左下）的經緯度 → 桿弟的仿射 ll。"""
    (la0, lo0), (la1, lo1), (la2, lo2) = corners
    # x = a·Δlon + b·Δlat + c，y = d·Δlon + e·Δlat + f；左上 (0,0)、右上 (size,0)、左下 (0,size)
    u = (lo1 - lo0, la1 - la0); v = (lo2 - lo0, la2 - la0); det = u[0] * v[1] - u[1] * v[0]
    a, b = size * v[1] / det, -size * v[0] / det          # x 方向：u→size、v→0
    d, e = -size * u[1] / det, size * u[0] / det          # y 方向：u→0、v→size
    return [la0, lo0, a, b, 0.0, d, e, 0.0]


def item(kind, coords, src, conf=None, note="", words=None, attrs=None):
    return {"kind": kind, "coords": coords, "src": src, "conf": conf or fmt.DEF_CONF[src], "note": note, "words": words or [], "attrs": attrs or {}}


def todo(text): return {"kind": "todo", "note": text, "words": [], "attrs": {}}


# ---------------------------------------------------------------- OSM

def osm_load(short):
    fp = os.path.join(OUT, "_osm", f"{short}.json")
    if not os.path.exists(fp): return None
    E = json.load(open(fp, encoding="utf-8"))["elements"]
    O = {"hole": [], "pin": [], "green": [], "bunker": [], "water": [], "tee": [], "fairway": [], "wood": [], "course": []}
    for e in E:
        t = e.get("tags") or {}; g = t.get("golf")
        if e["type"] == "node":
            if g == "pin": O["pin"].append({"id": e["id"], "at": [e["lat"], e["lon"]], "tags": t})
            continue
        geoms = []
        if e["type"] == "way" and e.get("geometry"): geoms = [[[p["lat"], p["lon"]] for p in e["geometry"] if p]]
        elif e["type"] == "relation":
            geoms = [[[p["lat"], p["lon"]] for p in m["geometry"] if p] for m in e.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        for gm in geoms:
            if len(gm) < 2: continue
            rec = {"id": f"{e['type']}/{e['id']}", "pts": gm, "tags": t}
            if g == "hole": O["hole"].append(rec)
            elif g == "green": O["green"].append(rec)
            elif g == "bunker": O["bunker"].append(rec)
            elif g in ("water_hazard", "lateral_water_hazard") or t.get("natural") == "water" or t.get("water"): O["water"].append(rec)
            elif g == "tee": O["tee"].append(rec)
            elif g == "fairway": O["fairway"].append(rec)
            elif t.get("natural") == "wood" or t.get("landuse") == "forest": O["wood"].append(rec)
            elif t.get("leisure") == "golf_course": O["course"].append(rec)
    for k in ("green", "bunker", "water", "tee", "fairway", "wood"):          # 多邊形要閉合、去掉最後重複的點
        O[k] = [dict(r, pts=r["pts"][:-1] if r["pts"][0] == r["pts"][-1] else r["pts"]) for r in O[k] if len(r["pts"]) >= 4]
    return O


def seg_dist_m(p, a, b):
    lc = Local(*p); ax, ay = lc.xy(*a); bx, by = lc.xy(*b)
    vx, vy = bx - ax, by - ay; n2 = vx * vx + vy * vy or 1e-9
    t = max(0, min(1, -(ax * vx + ay * vy) / n2)); return math.hypot(ax + t * vx, ay + t * vy)


def line_dist_m(p, pts): return min(seg_dist_m(p, a, b) for a, b in zip(pts, pts[1:])) if len(pts) > 1 else dist_m(p, pts[0])


def poly_dist_m(p, poly):
    if inside(p, poly): return 0.0
    return min(seg_dist_m(p, a, b) for a, b in zip(poly, poly[1:] + poly[:1]))


# ---------------------------------------------------------------- 推論

def infer_green(pin, toward, rx=14.0, ry=12.0, n=16):
    """以旗桿為中心、長軸沿著打球方向的橢圓（常見果嶺約 28×24 公尺）。toward＝打過來的方向上的前一點。"""
    lc = Local(*pin); tx, ty = lc.xy(*toward); L = math.hypot(tx, ty) or 1; ux, uy = -tx / L, -ty / L
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n; x, y = rx * math.cos(a), ry * math.sin(a)
        out.append(list(lc.ll(ux * x - uy * y, uy * x + ux * y)))
    return out


# ---------------------------------------------------------------- 打過的球場（REPORT）

def _label(L, pv):
    lab = (L.get("label") or (pv.get(L["cid"]) or {}).get("label") or "").replace(" ", "_")
    return lab


def played(only=None, use_aerial=True):
    R = report(); sec = next(s for s in R["sections"] if s.get("kind") == "caddie"); GEO = R["geo"]
    pv = {}
    for fp in glob.glob(os.path.join(DATA, "data/course_preview/*.json")):
        p = json.load(open(fp, encoding="utf-8")); pv[p["cid"]] = p
    pvll = {(c, H["h"]): H["ll"] for c, p in pv.items() for H in p["holes"] if H.get("ll")}
    build = {}
    for fp in glob.glob(os.path.join(DATA, "data/course_build/*.json")):
        b = json.load(open(fp, encoding="utf-8")); build[b["cid"]] = b
    names = {}
    for c in sec["data"]:
        names.setdefault(c["short"], []).append(c)
    out = {}
    for short, cs in names.items():
        if only and short not in only: continue
        M = {"version": "1", "course": short, "name": cs[0]["name"], "garmin": [], "region": cs[0].get("region", ""), "sources": [], "nines": [], "notes": [], "holes": []}
        used = set(); why = []
        lays = [(c, L) for c in cs for L in c["layouts"]]
        labels = [_label(L, pv) for _, L in lays]
        for i, (c, L) in enumerate(lays):
            lab = labels[i] or (L["cid"] if len(lays) > 1 else "")
            M["garmin"].append(L["cid"])
            if len(lays) > 1 or lab: M["nines"].append({"label": lab, "cid": L["cid"], "holes": len(L["holes"])})
            geo = GEO.get(L["cid"], {}); aerial_built = c.get("preview") and L["cid"] in build
            for H in L["holes"]:
                ll = H.get("ll") or pvll.get((L["cid"], H["h"]))
                Hm = {"n": H["h"], "par": H.get("par"), "nine": lab if len(lays) > 1 or lab else "", "attrs": {}, "items": []}
                M["holes"].append(Hm); I = Hm["items"]
                if not ll:
                    I.append(todo("沒有經緯度換算（球洞圖和經緯度對不起來），這一洞只能留空")); why.append((lab, H["h"], "全部", "沒有經緯度換算")); continue
                P = lambda q: list(ll_of(ll, q[0], q[1]))
                I.append({"kind": "frame", "coords": frame_corners(ll), "words": [], "attrs": {"size": 730, "k": H["k"]}})
                # 發球台
                if H.get("aerial"):
                    B = next((x for x in build.get(L["cid"], {}).get("holes", []) if x["h"] == H["h"]), None)
                    tsrc, tnote = "scorecard", "沿 OSM 路線往回推計分卡碼數"
                    I.append(item("tee", [P(H["tee"])], "scorecard", note=tnote, attrs={"yd": H.get("yd")}))
                    used.add("scorecard"); used.add("osm")
                    if H.get("tee_guess"): I.append(todo("發球台是猜的"))
                elif H.get("tee_est"):
                    I.append(item("tee", [P(H["tee"])], "inferred", note="開球紀錄不像開球（離旗桿太近或在輪廓外），照輪廓下緣估", attrs={"yd": H.get("yd")})); used.add("inferred")
                    tsrc = "inferred"
                else:
                    I.append(item("tee", [P(H["tee"])], "gps", note=f"實打開球點的中位數（{sum(1 for p in H['plays'])} 場）", attrs={"yd": H.get("yd")})); used.add("gps"); tsrc = "gps"
                # 旗桿
                psrc = "garmin"
                I.append(item("pin", [P(H["pin"])], psrc, note="Garmin 的旗桿（實打紀錄裡最後一次）" if not H.get("aerial") else "Garmin 模擬場次的旗桿")); used.add("garmin")
                if H.get("unk"): I.append(todo("這一洞的位置還沒確認（圖未確認・只記 GPS）"))
                # 路線
                I.append(item("route", [P(q) for q in H["path"]], "inferred", "mid", note="桿弟的瞄準線（從輪廓算的最便宜路線）"))
                # 輪廓
                g = geo.get(str(H["h"]), {}); gsrc = "aerial_auto" if aerial_built else "garmin"
                if aerial_built: used.add("aerial_auto")
                pin_ll = P(H["pin"])
                for kind in ("outline", "fairway", "green", "sand", "water", "tree"):
                    for poly in g.get(kind) or []:
                        if not poly or len(poly) < 3: continue
                        q = [P(v) for v in poly]
                        conf, note, at = None, "", {}
                        if kind == "green" and min(dist_m(pin_ll, v) for v in q) >= GREEN_NEAR_M:
                            conf, note, at = "low", "離旗桿遠，可能是發球台或別洞的果嶺", {"far": 1}
                        I.append(item(kind, q, gsrc, conf, note, attrs=at))
                why.append((lab, H["h"], "tee/pin/輪廓", f"發球台 {tsrc}、旗桿 {psrc}、輪廓 {gsrc}"))
        M["sources"] = [s for s in ALL_SRC if s["id"] in used]
        out[short] = (M, why)
    return out


# ---------------------------------------------------------------- 補洞：缺果嶺的洞

def fill_greens(M, why, osm, aer):
    """這一洞旗桿附近沒有果嶺：OSM ＞ 空拍自動找 ＞ 推論（以旗桿為中心的橢圓）。"""
    srcs = {s["id"] for s in M["sources"]}
    for H in M["holes"]:
        pin = fmt.one(H, "pin"); rt = fmt.one(H, "route"); tee = fmt.one(H, "tee")
        if not pin: continue
        p = pin["coords"][0]
        if any(poly_dist_m(p, g["coords"]) < 15 for g in fmt.items(H, "green") if "far" not in g["attrs"]):
            continue
        lab = f"{H['nine']}{H['n']}"
        got = None
        if osm:
            c = [g for g in osm["green"] if poly_dist_m(p, g["pts"]) < 6]
            if c:
                got = item("green", min(c, key=lambda g: poly_dist_m(p, g["pts"]))["pts"], "osm", note="補：原本這一洞沒有果嶺，用 OSM golf=green", attrs={"fill": 1})
        if not got and aer:
            g = aer(p, rt["coords"] if rt else None)
            if g: got = item("green", g, "aerial_auto", note="補：空拍自動找（以旗桿為種子長出來的平滑區塊）", attrs={"fill": 1})
        if not got:
            prev = rt["coords"][-2] if rt and len(rt["coords"]) > 1 else tee["coords"][0] if tee else [p[0] - 0.001, p[1]]
            got = item("green", infer_green(p, prev), "inferred", note="補：以旗桿為中心的預設大小（28×24 公尺）", attrs={"fill": 1})
        H["items"].append(got); srcs.add(got["src"]); why.append((H["nine"], H["n"], "果嶺", f"原本沒有 → {got['src']}"))
    _sources(M, srcs)


def _sources(M, ids):
    have = {s["id"] for s in M["sources"]}
    for s in ALL_SRC:
        if s["id"] in ids and s["id"] not in have: M["sources"].append(s)


# ---------------------------------------------------------------- 沒打過：OSM

PAR_RANGE = {3: (80, 250), 4: (240, 500), 5: (420, 640)}      # 碼


def _ref(ref):
    """OSM 的 ref → (九洞區, 洞號)：'C7' → ('C', 7)，'12' → ('', 12)。"""
    import re
    m = re.match(r"^\s*([A-Za-z一-鿿]*)\s*-?\s*(\d+)\s*$", ref or "")
    return (m.group(1).upper(), int(m.group(2))) if m else None


def tw_courses():
    import csv
    return {r["short"]: r for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tw_courses.csv"), encoding="utf-8"))}


def from_osm(short, aer=None):
    """只用 OSM（＋可以的話空拍自動找）建一座球場。aer＝aerial.Finder 或 None。"""
    O = osm_load(short)
    if O is None: raise SystemExit(f"{short}：沒有 OSM 快照，先跑 osm_region.py")
    row = tw_courses().get(short, {})
    M = {"version": "1", "course": short, "name": row.get("name", short), "garmin": [], "region": row.get("county", ""), "sources": [], "nines": [], "notes": [], "holes": []}
    aer_green = aer.green if aer and aer.green_ok else None
    used = {"osm"}; why = []
    byref = {}; noref = []
    for h in O["hole"]:
        r = _ref(h["tags"].get("ref"))
        if r: byref.setdefault(r, []).append(h)
        else: noref.append(h)
    if noref and len(noref) >= len(byref):
        # OSM 的路線都沒有洞號：照「上一洞的終點 → 下一洞的起點最近」串起來，暫時編成 X1、X2…，每一洞都寫 todo，不當真
        left = list(noref); ends = lambda h: (h["pts"][0], h["pts"][-1])
        start = max(left, key=lambda h: min((dist_m(h["pts"][0], g["pts"][-1]) for g in left if g is not h), default=0))
        chain = [start]; left.remove(start)
        while left:
            nx = min(left, key=lambda g: dist_m(chain[-1]["pts"][-1], g["pts"][0])); chain.append(nx); left.remove(nx)
        for i, h in enumerate(chain): byref[("X", i + 1)] = [h]
        M["notes"].append(f"OSM 的 {len(noref)} 條路線都沒有洞號：暫時照路線首尾相接的順序編成 X1–X{len(noref)}，洞號要人確認")
    else:
        for h in noref: M["notes"].append(f"OSM 有一條沒有洞號的路線 {h['id']}，沒有用")
    nines = sorted({r[0] for r in byref})
    for n in nines:
        hs = sorted(r[1] for r in byref if r[0] == n)
        if n or len(nines) > 1: M["nines"].append({"label": n or "-", "holes": len(hs)})
    # 每一洞
    for (nine, hn) in sorted(byref, key=lambda r: (r[0], r[1])):
        cand = byref[(nine, hn)]
        Hm = {"n": hn, "par": None, "nine": nine, "attrs": {}, "items": []}; M["holes"].append(Hm); I = Hm["items"]
        if nine == "X": I.append(todo("OSM 沒有洞號，這個號碼是程式照路線順序排的"))
        if (short, nine, hn) in KNOWN: I.append(todo(KNOWN[(short, nine, hn)]))
        if len(cand) > 1:
            I.append(todo(f"OSM 有 {len(cand)} 條同一個洞號的路線（{', '.join(c['id'] for c in cand)}），先用最長的那條，要人確認"))
        h = max(cand, key=lambda c: polyline_len(c["pts"]))
        pts = h["pts"]; t = h["tags"]
        # 路線方向：最後一點應該靠旗桿；有旗桿在起點附近就反過來
        pins = O["pin"]
        d0 = min((dist_m(pts[0], q["at"]) for q in pins), default=1e9); d1 = min((dist_m(pts[-1], q["at"]) for q in pins), default=1e9)
        if d0 < d1 and d0 < 30: pts = pts[::-1]; I.append(todo("OSM 路線畫反了（起點在旗桿旁），已經倒過來"))
        par = t.get("par")
        L_yd = polyline_len(pts) / YD
        if par and par.isdigit(): Hm["par"] = int(par)
        else:
            Hm["par"] = 3 if L_yd < 250 else 4 if L_yd < 470 else 5
            I.append(todo(f"OSM 沒有標準桿，照路線長 {L_yd:.0f} 碼推成 {Hm['par']}，要人確認")); used.add("inferred")
        lo, hi = PAR_RANGE.get(Hm["par"], (0, 9e9))
        if not lo <= L_yd <= hi: I.append(todo(f"路線長 {L_yd:.0f} 碼，和標準桿 {Hm['par']} 不合（一般 {lo}–{hi} 碼）：洞號、發球台或路線可能有問題"))
        # 旗桿
        pc = [q for q in pins if dist_m(pts[-1], q["at"]) < 40]
        if pc:
            pin = min(pc, key=lambda q: dist_m(pts[-1], q["at"]))["at"]; I.append(item("pin", [pin], "osm", note="OSM golf=pin"))
            pts = pts[:-1] + [pin] if dist_m(pts[-1], pin) > 0.5 else pts
        else:
            pin = pts[-1]; I.append(item("pin", [pin], "inferred", note="OSM 沒有旗桿，用路線的終點")); used.add("inferred")
        # 發球台
        tee = pts[0]
        tb = [g for g in O["tee"] if poly_dist_m(tee, g["pts"]) < 25]
        tee_note = "OSM 路線的起點"
        if any(inside(tee, w["pts"]) for w in O["wood"]): I.append(todo("OSM 路線的起點（發球台）在 OSM 的樹林裡，要人確認發球台在哪裡"))
        I.append(item("tee", [tee], "osm", "mid" if tb else "low", note=tee_note + ("，旁邊有 OSM golf=tee" if tb else "，附近沒有 OSM 發球台"),
                      attrs={"yd": round(L_yd)}))
        for g in tb: I.append(item("teebox", g["pts"], "osm"))
        I.append(item("route", pts, "osm", note=f"OSM golf=hole {h['id']}，沿路線 {L_yd:.0f} 碼"))
        # 果嶺
        gc = [g for g in O["green"] if poly_dist_m(pin, g["pts"]) < 6]
        if not gc and any(poly_dist_m(pin, g["pts"]) < 30 for g in O["green"]):
            I.append(todo("旗桿不在 OSM 的果嶺上（附近 30 公尺內有果嶺）：旗桿或果嶺要人確認"))
        if gc:
            I.append(item("green", min(gc, key=lambda g: poly_dist_m(pin, g["pts"]))["pts"], "osm", note="OSM golf=green"))
        elif aer_green and (g := aer_green(pin, pts)):
            I.append(item("green", g, "aerial_auto", note="空拍自動找（以旗桿為種子）")); used.add("aerial_auto")
        else:
            I.append(item("green", infer_green(pin, pts[-2]), "inferred", note="以旗桿為中心的預設大小（28×24 公尺）")); used.add("inferred")
        why.append((nine, hn, "果嶺", I[-1]["src"]))
        Hm["_pts"] = pts
    # 球道、沙坑、水、樹林：分給最近的那一洞（球道、沙坑一洞；水可以好幾洞）
    holes = [H for H in M["holes"] if "_pts" in H]
    def near(poly, lim):
        c = centroid(poly); ds = [(min(line_dist_m(v, H["_pts"]) for v in poly + [c]), H) for H in holes]
        return [H for d, H in sorted(ds, key=lambda x: x[0]) if d < lim]
    for kind, src_k, lim, many in (("fairway", "fairway", 35, False), ("sand", "bunker", 45, False), ("water", "water", 50, True), ("tree", "wood", 40, True)):
        for g in O[src_k]:
            if kind == "water" and area(_xy(g["pts"])) > 400000: continue                         # 水庫、大湖：不是這座球場的障礙
            hs = near(g["pts"], lim)
            for H in (hs if many else hs[:1]):
                H["items"].append(item(kind, g["pts"], "osm", note=f"OSM {g['id']}"))
    for H in holes:
        if not fmt.items(H, "fairway") and H["par"] and H["par"] >= 4: H["items"].append({"kind": "info", "note": "OSM 沒有球道輪廓（畫圖時沿路線推一條）", "words": [], "attrs": {}})
        del H["_pts"]
    # 缺的洞、沒對到路線的旗桿
    want = int(row.get("holes") or 0); have = len(M["holes"])
    if want and have < want: M["notes"].append(f"球場有 {want} 洞，OSM 只有 {have} 條有洞號的路線：缺的洞要人補（洞號、發球台、旗桿）")
    if want and have > want: M["notes"].append(f"球場只有 {want} 洞，OSM 有 {have} 條路線：可能有重複或分區標錯，要人確認")
    used_pins = {tuple(fmt.one(H, "pin")["coords"][0]) for H in M["holes"] if fmt.one(H, "pin")}
    loose = [q for q in O["pin"] if tuple(q["at"]) not in used_pins]
    if loose: M["notes"].append(f"OSM 有 {len(loose)} 支旗桿沒有對到任何路線（可能就是缺的那幾洞）")
    unref = [h for h in O["hole"] if not _ref(h["tags"].get("ref"))]
    # 空拍補沙坑、水：只在 OSM 整座都沒畫這一種的時候（有畫就相信 OSM），而且這一種驗收過
    if aer:
        for kind, ok in (("sand", not O["bunker"]), ("water", not O["water"])):
            if ok and kind in aer.use_hazards: aer.fill_hazards(M, why, None, kinds=(kind,))
    _sources(M, used)
    return M, why


def _xy(poly):
    lc = Local(*poly[0]); return [lc.xy(*p) for p in poly]


# ---------------------------------------------------------------- 報告

def write(short, M, why, extra=""):
    os.makedirs(OUT, exist_ok=True)
    txt = fmt.dump(M)
    fmt.parse(txt)                                     # 寫出去的一定讀得回來
    open(os.path.join(OUT, f"{short}.txt"), "w", encoding="utf-8").write(txt)
    rows = completeness(M)
    L = [f"# {short} {M['name']}", "", f"來源：{', '.join(s['id'] for s in M['sources'])}", "",
         "| 洞 | par | 碼 | 發球台 | 旗桿 | 路線 | 果嶺 | 球道 | 沙坑 | 水 | 樹林 | 要人確認 |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows: L.append("| " + " | ".join(str(x) for x in r) + " |")
    if M["notes"]: L += ["", "## 球場備註", ""] + [f"- {t}" for t in M["notes"]]
    L += ["", "## 每一項怎麼選的", ""] + [f"- {n}{h} {k}：{w}" for n, h, k, w in why]
    if extra: L += ["", extra]
    open(os.path.join(OUT, f"{short}.report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    return rows


def completeness(M):
    rows = []
    for H in M["holes"]:
        def s(kind):
            v = fmt.items(H, kind)
            if not v: return "—"
            srcs = sorted({x["src"] for x in v}); return "/".join(srcs) + (f"×{len(v)}" if len(v) > 1 and kind in ("sand", "water", "tree", "fairway") else "")
        tee = fmt.one(H, "tee")
        rows.append([f"{H['nine']}{H['n']}", H["par"] or "?", tee["attrs"].get("yd", "") if tee else "", s("tee"), s("pin"), s("route"), s("green"), s("fairway"), s("sand"), s("water"), s("tree"),
                     "；".join(t["note"] for t in fmt.items(H, "todo"))])
    return rows


def osm_buildable(min_frac=0.5):
    """OSM 盤點表裡，有洞號的路線至少是球場洞數一半的（沒打過的）球場。"""
    fp = os.path.join(OUT, "_osm", "survey.json")
    if not os.path.exists(fp): return list(NORTH)
    S = json.load(open(fp, encoding="utf-8")); rows = tw_courses()
    return [k for k, v in S.items() if v.get("hole_routes") and v["hole_routes"] >= min_frac * v["holes_nominal"] and not rows.get(k, {}).get("played")]


def finish(short, M, why):
    """每一座最後都做：官網計分卡、手動點的位置、碼數檢查、OSM 用在哪裡的備註。"""
    import web
    used = {s["id"] for s in M["sources"]}
    card = web.load_card(short)
    if card and not M.get("_minimal"): web.apply_card(M, card, why, used, add_missing=True)
    place = web.load_place(short)
    if place:
        web.apply_place(M, place, why, used)
        if any(fmt.one(H, "pin") for H in M["holes"]):
            M["notes"] = [t for t in M["notes"] if not t.startswith("最低限度")]
    import shape                                           # 形狀（狗腿、水、沙坑在哪一側）：網路上找到的、沒有座標（_shape/<簡稱>.txt）
    if shape.apply(M, short, why): used.add("web")
    bad = web.yard_check(M) if M.get("tees") else []
    M.pop("_minimal", None)
    if not M.get("boundary"):
        b = web.boundary(osm_load(short))
        if b: M["boundary"] = item("boundary", b[0], "osm", note=f"OSM leisure=golf_course {b[1]}"); used.add("osm")
    import complete                                        # 補完：OSM 的形狀分給看空拍點的洞、各色發球台、球洞範圍（complete.py）
    complete.apply(M, osm_load(short), why)
    import trees                                           # 樹林：空拍重找（空拍自動描的洞、沒打過的洞）、每一塊的密度（docs/guide/course_model.md「樹林」）
    if trees.apply(M, why)[0]: used.add("aerial_auto")
    import holegeo                                         # 球洞範圍、沙坑、水：空拍補（通過驗收的種類，docs/2026-12/2026-12-19_北部球場資料.md）
    if holegeo.apply(M, why): used.add("aerial_auto")
    _sources(M, used)
    M["sources"].sort(key=lambda s: [x["id"] for x in ALL_SRC].index(s["id"]))
    osm_note(M)
    return bad


def osm_note(M):
    """用到 OSM 的檔：寫一行哪些東西是 OSM 來的（ODbL 要標示出處）。"""
    M["notes"] = [t for t in M["notes"] if not t.startswith("OSM 用在")]
    names = {"tee": "發球台", "pin": "旗桿", "route": "路線", "green": "果嶺", "fairway": "球道", "sand": "沙坑", "water": "水", "tree": "樹林", "teebox": "發球台範圍"}
    cnt = {}
    for H in M["holes"]:
        for it in H["items"]:
            if it.get("src") == "osm": cnt[it["kind"]] = cnt.get(it["kind"], 0) + 1
    parts = [f"{names.get(k, k)} {v}" for k, v in cnt.items()]
    if M.get("boundary") and M["boundary"]["src"] == "osm": parts.append("球場範圍")
    if parts: M["notes"].insert(0, "OSM 用在：" + "、".join(parts) + "（© OpenStreetMap contributors，ODbL）")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    aer = None
    if "--no-aerial" not in sys.argv:
        import aerial
        aer = aerial.Finder()
    R = report(); sec = next(s for s in R["sections"] if s.get("kind") == "caddie"); played_names = {c["short"] for c in sec["data"]}
    if not args: args = ["played", "osm", "rest"]
    rows = tw_courses()
    pl = [a for a in args if a in played_names] + (sorted(played_names) if "played" in args else [])
    os_ = [a for a in args if a not in played_names and a not in ("played", "osm", "rest") and os.path.exists(os.path.join(OUT, "_osm", f"{a}.json")) and a in osm_buildable()] + (osm_buildable() if "osm" in args else [])
    done = set(); bads = {}
    # 打過的球場：桿弟改讀球場簡圖之後 REPORT 裡沒有原本的資料（2026-12-18），改從檔本身重做（計分卡、碼數檢查、樹林、空拍補），
    # 實打的發球台、Garmin 的旗桿和輪廓不動
    played_rows = {k for k, r in rows.items() if r.get("played")}
    from_file = [a for a in args if a in played_rows and a not in played_names] + (sorted(played_rows - played_names) if "played" in args else [])
    played_names = played_names | played_rows
    def out(short, M, why):
        bads[short] = finish(short, M, why); write(short, M, why); done.add(short)
        print("寫好", short, len(M["holes"]), "洞", ("碼數不合 " + str(len(bads[short]))) if bads[short] else "", flush=True)
    if pl:
        for short, (M, why) in played(set(pl)).items():
            fill_greens(M, why, osm_load(short), aer.green if aer and aer.green_ok else None)
            out(short, M, why)
    for short in dict.fromkeys(from_file):
        fp = os.path.join(OUT, f"{short}.txt")
        if not os.path.exists(fp): continue
        M = fmt.load(fp); M["notes"] = [t for t in M["notes"] if not t.startswith("計分卡")]
        for H in M["holes"]: H["items"] = [x for x in H["items"] if not (x["kind"] == "todo" and x["note"].startswith(("標準桿：", "碼數檢查")))]
        out(short, M, [("", "", "全部", "打過的球場：從檔本身重做（實打發球台、Garmin 旗桿與輪廓不動）")])
    for short in dict.fromkeys(os_):
        M, why = from_osm(short, aer); out(short, M, why)
    import web
    skip = done | played_names | set(os_) | set(osm_buildable())             # 打過的、OSM 建得起來的不會被最低限度蓋掉
    rest = [a for a in args if a in rows and a not in skip] + ([k for k in rows if k not in skip] if "rest" in args else [])
    for short in dict.fromkeys(rest):
        M, why = web.minimal(short, rows[short], osm_load(short), web.load_card(short)); M["_minimal"] = 1
        out(short, M, why)
    fp = os.path.join(OUT, "_yard_check.json")
    old = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {}
    old.update(bads); json.dump({k: v for k, v in old.items() if v}, open(fp, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
