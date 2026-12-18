"""把每一洞補完整（2026-12-19 北部球場）：桿弟的新球洞圖只畫這一洞（一座島），所以每一洞都要有球洞範圍、各色發球台、
附近的沙坑、水、球道、樹林。

1. OSM 的果嶺、沙坑、水、球道、樹林分給最近的那一洞（和 build.py 的 from_osm 同一套距離門檻）。看空拍點位置的洞（_place）
   原本只拿到發球台和旗桿，OSM 明明有畫的沙坑、水都沒用上；已經在檔裡的（同一個 OSM 形狀）不重複加。
   旗桿 6 公尺內有 OSM 果嶺就換掉推論的橢圓；雙果嶺（旗桿點在兩個果嶺中間）15 公尺內的都收。
2. 各色發球台：計分卡每一色的碼數，從旗桿沿路線往回量（`scorecard low`）；離原本的發球台 10 公尺內就把原本那一個標上顏色。
   路線比計分卡短超過 10% 的那一色不放（原本的發球台可能不是最後面那一組）。
3. 球洞範圍（outline，打得到的草地；島的外框）：空拍 z18 上「不是樹冠」的草地，限制在路線兩側 55 公尺（三桿洞 45）內、
   離這一洞的路線比離別洞近（兩洞中間沒有樹時不會連成一片）；建築、停車場（大塊灰色）不算；路線 ±10 公尺、發球台、果嶺、
   沙坑、水一定在裡面；閉合 10 公尺、打開 6 公尺、平滑，只留一塊、沒有內圈（樹林畫在上面）。沒有空拍就沿路線推一條帶子（inferred）。
   打過的洞（Garmin 描的範圍）不動。

這一步產生的東西備註都以「補完」開頭，重跑時先拿掉再重做（冪等）。
build.py 的 finish() 會叫 apply()；打過的球場（八里、林口、濱海…）不能重建（REPORT 已經沒有原始資料），直接跑：
    python3 scripts/course_model/complete.py <簡稱> …      （就地改 data/course_model/<簡稱>.txt，順便重找樹林、補密度）
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cv2
import fmt
from common import OUT, YD, Local, area, centroid, dist_m, inside, polyline_len

TAG = "補完"
MARK = "〔補完標色〕"          # 原本的發球台被標上顏色：重跑時先拿掉
W_FULL, W_PAR3 = 55.0, 45.0          # 路線兩側最多多寬算這一洞（公尺）


def _it(kind, coords, src, conf, note, words=None, attrs=None):
    return {"kind": kind, "coords": coords, "src": src, "conf": conf, "note": f"{TAG}：{note}", "words": words or [], "attrs": attrs or {}}


def strip(M):
    for H in M["holes"]:
        H["items"] = [it for it in H["items"] if not (it.get("note") or "").startswith(TAG)]
        for it in H["items"]:
            if it["kind"] == "tee" and MARK in (it.get("note") or ""): it["note"] = it["note"].replace(MARK, ""); it["words"] = []


def line_of(H):
    rt, t, p = fmt.one(H, "route"), fmt.one(H, "tee"), fmt.one(H, "pin")
    if rt and len(rt["coords"]) >= 2:
        L = [list(q) for q in rt["coords"]]
        if t and dist_m(t["coords"][0], L[0]) > 3 and dist_m(t["coords"][0], L[0]) < 60: L = [t["coords"][0]] + L[1:]
        return L
    if t and p: return [t["coords"][0], p["coords"][0]]
    return None


# ---------------------------------------------------------------- 1. OSM

def attach_osm(M, O, why=None):
    if not O: return 0
    from build import line_dist_m, poly_dist_m, _xy
    lines = {id(H): line_of(H) for H in M["holes"]}
    holes = [H for H in M["holes"] if lines[id(H)]]
    have = {(it["kind"], round(it["coords"][0][0], 5), round(it["coords"][0][1], 5)) for H in M["holes"] for it in H["items"] if it.get("coords")}
    sig = lambda k, pts: (k, round(pts[0][0], 5), round(pts[0][1], 5))
    n = 0
    # 果嶺：包住旗桿（6 公尺內）＝這一洞的果嶺；雙果嶺 15 公尺內
    for H in holes:
        if fmt.one(H, "frame"): continue
        p = fmt.one(H, "pin")
        if not p: continue
        pin = p["coords"][0]
        gs = sorted(((poly_dist_m(pin, g["pts"]), g) for g in O["green"]), key=lambda x: x[0])
        take = [g for d, g in gs if d < 6] or [g for d, g in gs if d < 15][:2]
        take = [g for g in take if sig("green", g["pts"]) not in have]
        if take:
            H["items"] = [it for it in H["items"] if not (it["kind"] == "green" and it.get("src") == "inferred")]
            for g in take: H["items"].append(_it("green", g["pts"], "osm", "mid", f"OSM {g['id']}")); have.add(sig("green", g["pts"])); n += 1
    for kind, src_k, lim, many in (("fairway", "fairway", 35, False), ("sand", "bunker", 45, False), ("water", "water", 50, True), ("tree", "wood", 40, True)):
        for g in O[src_k]:
            if sig(kind, g["pts"]) in have: continue
            if kind == "water" and area(_xy(g["pts"])) > 400000: continue
            c = centroid(g["pts"])
            ds = sorted(((min(line_dist_m(v, lines[id(H)]) for v in g["pts"] + [c]), H) for H in holes), key=lambda x: x[0])
            ds = [(d, H) for d, H in ds if d < lim]
            if not ds: continue
            # 已經屬於別洞（同一個形狀在檔裡）就不動；最近的那一洞是打過的（Garmin 描的）也不加
            for d, H in (ds if many else ds[:1]):
                if fmt.one(H, "frame"): continue
                H["items"].append(_it(kind, g["pts"], "osm", "mid", f"OSM {g['id']}")); n += 1
            have.add(sig(kind, g["pts"]))
    if why is not None and n: why.append(("", "", "OSM", f"補完：OSM 的形狀分給看空拍點的洞 {n} 個"))
    return n


# ---------------------------------------------------------------- 2. 各色發球台

def _back(line, d):
    """從旗桿（line 的最後一點）沿路線往回 d 公尺；超過起點就沿第一段往外延。"""
    lc = Local(*line[-1]); xy = [lc.xy(*q) for q in line][::-1]
    acc = 0.0
    for a, b in zip(xy, xy[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if acc + L >= d:
            t = (d - acc) / (L or 1); return list(lc.ll(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        acc += L
    a, b = xy[-2], xy[-1]; L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; e = d - acc
    return list(lc.ll(b[0] + (b[0] - a[0]) / L * e, b[1] + (b[1] - a[1]) / L * e))


def tee_colours(M):
    cols = M.get("tees") or []
    n = 0
    for H in M["holes"]:
        line = line_of(H); t0 = fmt.one(H, "tee")
        if not line or not t0 or not cols: continue
        if any(it["kind"] == "tee" and it.get("words") and it.get("src") in ("gps", "garmin", "web", "manual") for it in H["items"]): continue    # 已經有標顏色的發球台（實打、官網）：不動
        L = polyline_len(line); placed = []
        for c in cols:
            y = H["attrs"].get(c)
            if not y or not str(y).isdigit(): continue
            d = int(y) * YD
            if d > L * 1.10 or d < 40: continue
            q = _back(line, d)
            if any(dist_m(q, p) < 4 for p, _ in placed): continue
            placed.append((q, c))
            if dist_m(q, t0["coords"][0]) < 10 and not t0.get("words"):
                t0["words"] = [c]; t0["note"] = (t0.get("note") or "") + MARK; continue
            H["items"].append(_it("tee", [[round(q[0], 7), round(q[1], 7)]], "scorecard", "low", f"沿路線從旗桿往回量計分卡 {c} {y} 碼", words=[c], attrs={"yd": str(y)}))
            n += 1
    return n


# ---------------------------------------------------------------- 3. 球洞範圍

def _corridor_ll(line, w):
    import draw
    lc = Local(*line[0]); xy = [lc.xy(*q) for q in line]
    poly = draw.corridor(xy, w, -12, None, 0.0)
    return [[round(v, 7) for v in lc.ll(x, y)] for x, y in poly]


def _ext(xy, a=10.0, b=22.0):
    (x0, y0), (x1, y1) = xy[0], xy[1]; L = math.hypot(x1 - x0, y1 - y0) or 1
    s = (x0 - (x1 - x0) / L * a, y0 - (y1 - y0) / L * a)
    (x0, y0), (x1, y1) = xy[-2], xy[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1
    e = (x1 + (x1 - x0) / L * b, y1 + (y1 - y0) / L * b)
    return [s] + list(xy) + [e]


def outline_hole(M, H, lines):
    from aerial import Patch
    import trees
    line = lines[id(H)]
    par = H.get("par") or 4; W = W_PAR3 if par == 3 else W_FULL
    la = [q[0] for q in line]; lo = [q[1] for q in line]; c = ((min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2)
    P = Patch(c[0], c[1], max(dist_m(c, q) for q in line) + W + 30, 18)
    valid = (P.img.max(axis=2) > 0)
    if valid.mean() < 0.6: return None, "空拍缺圖"
    mpp = P.mpp; S = P.W
    px = lambda q: P.px(*q)
    own = np.round(np.array(_ext([px(q) for q in line], 10 / mpp, 22 / mpp))).astype(np.int32)
    img = np.ones((S, S), np.uint8); cv2.polylines(img, [own], False, 0, 1); d_own = cv2.distanceTransform(img, cv2.DIST_L2, 5) * mpp
    oth = np.ones((S, S), np.uint8); k = 0
    for H2 in M["holes"]:
        l2 = lines.get(id(H2))
        if H2 is H or not l2: continue
        q = np.round(np.array(_ext([px(v) for v in l2], 6 / mpp, 15 / mpp))).astype(np.int32)
        if (q[:, 0].max() < -S or q[:, 0].min() > 2 * S or q[:, 1].max() < -S or q[:, 1].min() > 2 * S): continue
        cv2.polylines(oth, [q], False, 0, 1); k += 1
    d_oth = cv2.distanceTransform(oth, cv2.DIST_L2, 5) * mpp if k else np.full((S, S), 1e9, np.float32)
    zone = (d_own <= W) & (d_own <= d_oth + 4)
    C = trees.canopy(P.img, mpp)
    hsv = cv2.cvtColor(P.img, cv2.COLOR_RGB2HSV)
    grey = (hsv[..., 1] < 32) & (hsv[..., 2] > 70)                                     # 建築、停車場、柏油（大塊的才算）
    kk = max(3, int(round(8 / mpp)) | 1)
    grey = cv2.morphologyEx(grey.astype(np.uint8), cv2.MORPH_OPEN, np.ones((kk, kk), np.uint8)).astype(bool)
    feat = np.zeros((S, S), np.uint8)
    for it in H["items"]:
        if it["kind"] in ("green", "sand", "water", "fairway", "teebox") and len(it.get("coords") or []) >= 3 and "far" not in it.get("attrs", {}):
            cv2.fillPoly(feat, [np.round(np.array([px(q) for q in it["coords"]])).astype(np.int32)], 1)
    feat = feat.astype(bool) & (d_own <= W + 15)
    core = np.zeros((S, S), np.uint8)
    rl = np.round(np.array([px(q) for q in line])).astype(np.int32)
    cv2.polylines(core, [rl], False, 1, max(1, int(2 * 10 / mpp)))
    cv2.circle(core, tuple(int(v) for v in rl[0]), int(12 / mpp), 1, -1); cv2.circle(core, tuple(int(v) for v in rl[-1]), int(16 / mpp), 1, -1)
    core = core.astype(bool)
    open_ = ((~C & ~grey & valid & zone) | feat | core).astype(np.uint8)
    kc = max(3, int(round(10 / mpp)) | 1); ko = max(3, int(round(6 / mpp)) | 1)
    open_ = cv2.morphologyEx(open_, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kc, kc)))
    open_ = cv2.morphologyEx(open_, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ko, ko)))
    open_ = (open_.astype(bool) & (zone | feat | core)) | core
    n, lab = cv2.connectedComponents(open_.astype(np.uint8))
    ids = set(np.unique(lab[core & (lab > 0)]))
    m = np.isin(lab, list(ids)).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(m); cv2.drawContours(m, cs, -1, 1, -1)                          # 補掉內圈
    sig = max(1.0, 3.0 / mpp)
    m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), sig) > 0.5).astype(np.uint8)
    m |= core.astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return None, "找不到"
    cmax = max(cs, key=cv2.contourArea)
    c2 = cv2.approxPolyDP(cmax, 1.2 / mpp, True)
    poly = [[round(v, 7) for v in P.ll(float(p[0][0]), float(p[0][1]))] for p in c2]
    if len(poly) < 4: return None, "太小"
    a_m2 = cv2.contourArea(cmax) * mpp * mpp
    return poly, f"空拍：路線兩側 {W:.0f} 公尺內不是樹冠的草地，{a_m2 / 10000:.1f} 公頃"


def outlines(M, why=None, use_aerial=True):
    lines = {id(H): line_of(H) for H in M["holes"]}
    n = 0
    for H in M["holes"]:
        if not lines[id(H)] or fmt.items(H, "outline"): continue                       # 打過的洞、空拍建的洞已經有範圍
        poly, msg = (None, "")
        if use_aerial:
            try: poly, msg = outline_hole(M, H, lines)
            except Exception as e: msg = f"出錯 {e}"
        if poly:
            it = _it("outline", poly, "aerial_auto", "low", msg)
        else:
            it = _it("outline", _corridor_ll(lines[id(H)], 30 if H.get("par") == 3 else 40), "inferred", "low", f"沿路線兩側的帶子（{msg or '沒有空拍'}）")
        i = next((j for j, x in enumerate(H["items"]) if x["kind"] in ("fairway", "green", "sand", "water", "tree")), len(H["items"]))
        H["items"].insert(i, it); n += 1
        if why is not None: why.append((H.get("nine", ""), H["n"], "範圍", it["note"]))
    return n


def fix_fairways(M, why=None):
    """球道分錯洞（OSM 的球道和隔壁洞的路線只差幾公尺，from_osm 照「任何一點最近」分）：照球道沿路線的覆蓋重分——
    球道的點有一半以上離這一洞的路線 35 公尺內才算這一洞的，不然搬到最符合的那一洞（沒有就拿掉）。打過的洞不動。"""
    from build import line_dist_m
    lines = {id(H): line_of(H) for H in M["holes"]}
    holes = [H for H in M["holes"] if lines[id(H)] and not fmt.one(H, "frame")]
    def fit(it, H): return sum(1 for v in it["coords"] if line_dist_m(v, lines[id(H)]) < 35) / max(1, len(it["coords"]))
    moved = 0
    for H in holes:
        for it in [x for x in H["items"] if x["kind"] == "fairway" and x.get("src") == "osm"]:
            f = fit(it, H)
            if f >= 0.5: continue
            best = max(holes, key=lambda G: fit(it, G)); H["items"].remove(it); moved += 1
            if best is not H and fit(it, best) >= 0.5: best["items"].append(dict(it, note=f"{TAG}：{it.get('note', '')}（原本分給 {H['nine']}{H['n']}，路線不在這裡）"))
    if why is not None and moved: why.append(("", "", "球道", f"補完：{moved} 塊 OSM 球道照路線重分"))
    return moved


def clip_fairways(M):
    """OSM 一塊球道跨兩洞（臺灣 10）：裁到這一洞的球洞範圍裡（點陣 0.5 公尺），裁掉一成以上才換。"""
    n = 0
    for H in M["holes"]:
        if fmt.one(H, "frame"): continue
        ol = [o for o in fmt.items(H, "outline") if len(o["coords"]) >= 3]
        if not ol: continue
        for it in [x for x in H["items"] if x["kind"] == "fairway" and len(x.get("coords") or []) >= 3]:
            lc = Local(*it["coords"][0]); r = 0.5
            fw = [lc.xy(*q) for q in it["coords"]]; os_ = [[lc.xy(*q) for q in o["coords"]] for o in ol]
            xs = [p[0] for p in fw]; ys = [p[1] for p in fw]; x0, y0 = min(xs) - 2, min(ys) - 2
            Wd, Ht = int((max(xs) - x0) / r) + 4, int((max(ys) - y0) / r) + 4
            if Wd * Ht > 6e6: continue
            P = lambda pts: np.round(np.array([((x - x0) / r, (y - y0) / r) for x, y in pts])).astype(np.int32)
            a = np.zeros((Ht, Wd), np.uint8); cv2.fillPoly(a, [P(fw)], 1)
            b = np.zeros((Ht, Wd), np.uint8)
            for o in os_: cv2.fillPoly(b, [P(o)], 1)
            for w in fmt.items(H, "water"):                                                  # 球道蓋在水上（OSM 臺灣 8）：水的地方挖掉
                if len(w.get("coords") or []) >= 3: cv2.fillPoly(b, [P([lc.xy(*q) for q in w["coords"]])], 0)
            c = a & b
            if c.sum() > 0.98 * a.sum(): continue
            import trees
            cs = trees.holefree(c, 150 / (r * r), 0.8 / r)                                    # 水在球道中間：切開，不能有內圈
            i = H["items"].index(it); H["items"].remove(it); n += 1
            for cc in cs:
                q = [[round(v, 7) for v in lc.ll(x * r + x0, y * r + y0)] for x, y in cc]
                H["items"].insert(i, dict(it, coords=q, note=f"{TAG}：{(it.get('note') or '').replace(TAG + '：', '')}（裁到這一洞的範圍）"))
    return n


def sand_mask(img, mpp, dv=28):
    """沙坑：比周圍 30 公尺的平均亮很多、不偏綠、不偏紅（紅色的球車道）的一小塊，四周是草，不細長。
    2024 年的空拍常常霧霧的，沙坑是淡黃不是白，所以用「比周圍亮」而不是固定的亮度（aerial.py 的 _sand_mask 只找得到很白的）。"""
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.int32); Hh, S, V = hsv[..., 0] * 2, hsv[..., 1], hsv[..., 2]
    r, g, b = [img[..., i].astype(np.float32) for i in range(3)]
    k = int(30 / mpp) | 1
    Vb = cv2.blur(V.astype(np.float32), (k, k))
    hue_ok = ((Hh >= 15) & (Hh <= 60)) | (S < 35)
    m = ((V - Vb > dv) & (r >= g - 4) & (r - b > 8) & (S < 120) & (V > 120) & hue_ok).astype(np.uint8)
    m |= ((V > 215) & (S < 45)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros(n, bool); grass = (Hh >= 40) & (Hh <= 160) & (S >= 20) & (V < 200)
    for i in range(1, n):
        w, h, a = st[i, 2], st[i, 3], st[i, 4]; am = a * mpp * mpp
        if am < 12 or am > 900 or max(w, h) * mpp > 55 or a < 0.3 * w * h: continue
        sub0 = (lab[st[i, 1]:st[i, 1] + h, st[i, 0]:st[i, 0] + w] == i).astype(np.uint8)
        cs, _ = cv2.findContours(sub0, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        (_, _), (rw, rh), _ = cv2.minAreaRect(max(cs, key=cv2.contourArea))
        if min(rw, rh) * mpp < 2.2 or max(rw, rh) / max(1e-6, min(rw, rh)) > 4.5: continue           # 細長的：球車道、路邊
        y0, x0 = max(0, st[i, 1] - 6), max(0, st[i, 0] - 6); y1, x1 = st[i, 1] + h + 6, st[i, 0] + w + 6
        sub = (lab[y0:y1, x0:x1] == i).astype(np.uint8); ring = (cv2.dilate(sub, np.ones((11, 11), np.uint8)) > 0) & (sub == 0)
        if ring.sum() and grass[y0:y1, x0:x1][ring].mean() < 0.6: continue
        keep[i] = True
    return keep[lab]


def hazards(M, why=None, kinds=("sand", "water")):
    """球洞範圍裡用空拍找沙坑、水（aerial_auto low），和原本的（OSM）重疊兩成以上的不加。打過的洞不動。"""
    from aerial import Patch, _water_mask
    n = 0
    for H in M["holes"]:
        if fmt.one(H, "frame"): continue
        need = list(kinds)
        ol = [o["coords"] for o in fmt.items(H, "outline") if len(o["coords"]) >= 3 and o.get("src") != "inferred"]
        if not need or not ol: continue
        pts = [q for o in ol for q in o]
        la = [q[0] for q in pts]; lo = [q[1] for q in pts]; c = ((min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2)
        P = Patch(c[0], c[1], max(dist_m(c, q) for q in pts) + 40, 18)
        if (P.img.max(axis=2) > 0).mean() < 0.6: continue
        om = np.zeros((P.W, P.W), np.uint8)
        for o in ol: cv2.fillPoly(om, [np.round(np.array([P.px(*q) for q in o])).astype(np.int32)], 1)
        om = cv2.erode(om, np.ones((5, 5), np.uint8)).astype(bool)
        gm = np.zeros((P.W, P.W), np.uint8)                                              # 果嶺上不會有沙坑、水
        for it in fmt.items(H, "green"):
            if len(it["coords"]) >= 3: cv2.fillPoly(gm, [np.round(np.array([P.px(*q) for q in it["coords"]])).astype(np.int32)], 1)
        for k in need:
            ex = np.zeros((P.W, P.W), np.uint8)                                           # 已經有的（OSM、Garmin）：重疊的不重複加
            for it in fmt.items(H, k):
                if len(it["coords"]) >= 3: cv2.fillPoly(ex, [np.round(np.array([P.px(*q) for q in it["coords"]])).astype(np.int32)], 1)
            ex = cv2.dilate(ex, np.ones((int(6 / P.mpp) | 1,) * 2, np.uint8)).astype(bool)
            m = (sand_mask(P.img, P.mpp) if k == "sand" else _water_mask(P.img, P.mpp)) & om & ~gm.astype(bool)
            n_, lab_ = cv2.connectedComponents(m.astype(np.uint8))
            for j in range(1, n_):
                b_ = lab_ == j
                if (b_ & ex).sum() > 0.2 * b_.sum(): m[b_] = False
            cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            for cc in cs:
                if cv2.contourArea(cc) * P.mpp ** 2 < (12 if k == "sand" else 300): continue
                if k == "water":                                                          # 樹影也會被當成水：要夠圓滿（凸包的六成以上）、不能太暗
                    hull = cv2.convexHull(cc); mk = np.zeros((P.W, P.W), np.uint8); cv2.drawContours(mk, [cc], -1, 1, -1)
                    if cv2.contourArea(cc) < 0.6 * cv2.contourArea(hull) or P.img[mk.astype(bool)].mean() < 45: continue
                    sat = np.median(cv2.cvtColor(P.img, cv2.COLOR_RGB2HSV)[..., 1][mk.astype(bool)])
                    (_, _), (rw, rh), _ = cv2.minAreaRect(cc); ar = cv2.contourArea(cc)
                    if ar > 0.88 * rw * rh or max(rw, rh) > 4.5 * max(min(rw, rh), 1): continue  # 方方正正的（屋頂、水塔、泳池，揮皇 11、17、18）、細長的（樹影、水溝，揮皇 1）不是水池
                    gy = cv2.cvtColor(P.img, cv2.COLOR_RGB2GRAY).astype(float); kk = int(12 / P.mpp) | 1
                    ring = cv2.dilate(mk, np.ones((kk, kk), np.uint8)).astype(bool) & ~cv2.dilate(mk, np.ones((5, 5), np.uint8)).astype(bool)
                    if np.percentile(gy[ring], 75) - gy[mk.astype(bool)].mean() < 15: continue  # 周圍一樣暗＝整片樹影（揮皇 1、2、5 的空拍很暗）；水池比旁邊的草亮處暗 27–35
                    if sat < 50 or (P.img[mk.astype(bool)].mean() < 60 and sat < 70): continue   # 灰的：雲、雲的影子（臺灣 1、7、9 飽和度 16–34）；又暗又灰：空拍拼接處暗的那一半（臺灣 4）。水池 74–84
                cc = cv2.approxPolyDP(cc, 0.6 / P.mpp, True)
                if len(cc) < 4: continue
                H["items"].append(_it(k, [[round(v, 7) for v in P.ll(float(p[0][0]), float(p[0][1]))] for p in cc], "aerial_auto", "low", "空拍自動找（球洞範圍裡；原本的資料沒有這一塊）"))
                n += 1
    if why is not None and n: why.append(("", "", "沙坑/水", f"補完：空拍在球洞範圍裡找到 {n} 個"))
    return n


def apply(M, O=None, why=None):
    """build.py 用（樹林之前）。"""
    strip(M)
    a = attach_osm(M, O, why)
    fix_fairways(M, why)
    b = tee_colours(M)
    have = os.path.isdir(os.path.join(__import__("common").AER, "tiles/nlsc/18"))
    c = outlines(M, why, use_aerial=have)
    if have: hazards(M, why)
    clip_fairways(M)
    return a, b, c


def main():
    from build import osm_load, _sources
    import trees
    for short in [a for a in sys.argv[1:] if not a.startswith("--")]:
        fp = os.path.join(OUT, f"{short}.txt"); M = fmt.load(fp)
        a, b, c = apply(M, osm_load(short))
        t = trees.apply(M)
        used = {s["id"] for s in M["sources"]} | {it["src"] for H in M["holes"] for it in H["items"] if it.get("src")}
        _sources(M, used)
        txt = fmt.dump(M); fmt.parse(txt); open(fp, "w", encoding="utf-8").write(txt)
        print(short, f"OSM {a}、各色發球台 {b}、範圍 {c}、樹林 {t}", flush=True)


if __name__ == "__main__":
    main()
