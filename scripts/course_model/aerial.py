"""空拍自動找輪廓（只在伺服器上用 data/aerial_local/ 的 NLSC 圖磚，圖不散布）：果嶺、沙坑、水。

- 果嶺：以旗桿為種子（旗桿 6 公尺內最平滑、最綠的那一點），在 z19（約 0.27 m/px）長出「顏色接近、很平滑」的一塊，
  限制在種子 32 公尺內、斷開細的連接（果嶺邊和球道接著），面積 120–1600 m² 才收。
- 沙坑：z18（約 0.53 m/px）裡很亮、偏白或淡黃、不細長、四周是草的一小塊（和 build_aerial_course.py、add_white_bunkers.py 同一類條件）。
- 水：z18 裡平滑、偏暗或偏藍綠、一大塊（≥ 150 m²）、四周不是樹林。

eval：在有答案的洞（Garmin 描的向量、OSM）量準確度：python3 scripts/course_model/aerial.py eval [簡稱 …]
"""
import json, math, os, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AER, OUT, MLAT, mlon, dist_m, inside, area, centroid
import fmt

TILES = os.path.join(AER, "tiles/nlsc")
TOL_M = 6.0          # 物件比對的容許：Garmin 描的向量和空拍常常差幾公尺（Garmin 圖框對位的誤差）


def tile_xy(lat, lon, z):
    n = 2 ** z
    return (lon + 180) / 360 * n * 256, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n * 256


def xy_ll(px, py, z):
    n = 2 ** z * 256
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / n)))), px / n * 360 - 180


class Patch:
    """以某點為中心、半邊 half_m 公尺的空拍（z 層級），可以在像素和經緯度之間換。缺圖磚就是 None。"""
    def __init__(self, lat, lon, half_m, z):
        self.z = z; cx, cy = tile_xy(lat, lon, z)
        mpp = 156543.03392 * math.cos(math.radians(lat)) / 2 ** z; h = int(half_m / mpp)
        self.x0, self.y0 = int(cx) - h, int(cy) - h; self.mpp = mpp; W = 2 * h
        img = np.zeros((W, W, 3), np.uint8); miss = 0
        for ty in range(self.y0 // 256, (self.y0 + W) // 256 + 1):
            for tx in range(self.x0 // 256, (self.x0 + W) // 256 + 1):
                fp = os.path.join(TILES, str(z), str(tx), f"{ty}.jpg")
                t = cv2.imread(fp) if os.path.exists(fp) else None
                if t is None: miss += 1; continue
                ax, ay = tx * 256 - self.x0, ty * 256 - self.y0
                sx0, sy0 = max(0, -ax), max(0, -ay); dx0, dy0 = max(0, ax), max(0, ay)
                w = min(256 - sx0, W - dx0); hh = min(256 - sy0, W - dy0)
                if w > 0 and hh > 0: img[dy0:dy0 + hh, dx0:dx0 + w] = t[sy0:sy0 + hh, sx0:sx0 + w]
        self.ok = miss == 0; self.img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB); self.W = W
    def px(self, lat, lon): x, y = tile_xy(lat, lon, self.z); return x - self.x0, y - self.y0
    def ll(self, x, y): return list(xy_ll(x + self.x0, y + self.y0, self.z))


def _contour_ll(P, mask, eps_m=0.6):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return None
    c = max(cs, key=cv2.contourArea); c = cv2.approxPolyDP(c, eps_m / P.mpp, True)
    if len(c) < 4: return None
    return [[round(v, 7) for v in P.ll(float(p[0][0]), float(p[0][1]))] for p in c]


def find_green(pin, route=None, debug=False):
    P = Patch(pin[0], pin[1], 34, 19)
    if not P.ok: return None
    img = P.img; lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    g = lab[..., 0]; m1 = cv2.blur(g, (9, 9)); m2 = cv2.blur(g * g, (9, 9)); tex = np.sqrt(np.maximum(m2 - m1 * m1, 0))
    tex = cv2.blur(tex, (5, 5))
    r, gg, b = [img[..., i].astype(np.float32) for i in range(3)]
    greenish = (gg > r + 2) & (gg > b + 2)
    px, py = P.px(*pin); W = P.W
    yy, xx = np.mgrid[0:W, 0:W]; dpin = np.hypot(xx - px, yy - py) * P.mpp
    near = (dpin < 6) & greenish
    if near.sum() < 20: return None
    score = tex + (~greenish) * 99; score[~near] = 1e9
    sy, sx = np.unravel_index(np.argmin(cv2.blur(score, (7, 7))), score.shape)
    seed = lab[max(0, sy - 6):sy + 7, max(0, sx - 6):sx + 7].reshape(-1, 3); sm = np.median(seed, 0)
    dcol = np.sqrt(((lab[..., 0] - sm[0]) * 0.5) ** 2 + (lab[..., 1] - sm[1]) ** 2 + (lab[..., 2] - sm[2]) ** 2)
    tthr = max(3.2, float(np.percentile(tex[max(0, sy - 8):sy + 9, max(0, sx - 8):sx + 9], 90)) * 1.6)
    cand = (dcol < 11) & (tex < tthr) & greenish & (np.hypot(xx - sx, yy - sy) * P.mpp < 30)
    cand = cv2.medianBlur(cand.astype(np.uint8) * 255, 5) > 0
    k = max(3, int(round(2.2 / P.mpp)) | 1)
    op = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab_c = cv2.connectedComponents(op)
    sid = lab_c[sy, sx]
    if sid == 0:
        d = np.where(op > 0, np.hypot(xx - sx, yy - sy), 1e9); sy2, sx2 = np.unravel_index(np.argmin(d), d.shape)
        if d[sy2, sx2] * P.mpp > 4: return None
        sid = lab_c[sy2, sx2]
    m = (lab_c == sid).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 2 + 1, k * 2 + 1)))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(m); cv2.drawContours(m, cs, -1, 1, -1)              # 補洞（旗桿、人、球車的影子）
    a = m.sum() * P.mpp ** 2
    if debug: print("green area", a, "tthr", tthr)
    if not 120 <= a <= 1600: return None
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    if cv2.contourArea(c) / max(1, cv2.contourArea(cv2.convexHull(c))) < 0.72: return None        # 長了觸手（接到球道、車道）
    return _contour_ll(P, m)


def _sand_mask(img, mpp):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.int32); H, S, V = hsv[..., 0] * 2, hsv[..., 1], hsv[..., 2]
    r, g, b = [img[..., i].astype(np.int32) for i in range(3)]
    m = (((V > 200) & (S < 50)) | ((r > 175) & (g > 160) & (b > 115) & (r - b > 18) & (S < 100))).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros(n, bool); grass = (H >= 35) & (H <= 150) & (S >= 18) & (V < 200)
    for i in range(1, n):
        w, h, a = st[i, 2], st[i, 3], st[i, 4]; am = a * mpp * mpp
        if am < 12 or am > 900 or max(w, h) * mpp > 50 or a < 0.35 * w * h: continue
        mk = (lab[st[i, 1]:st[i, 1] + h, st[i, 0]:st[i, 0] + w] == i).astype(np.uint8)
        y0, x0 = max(0, st[i, 1] - 5), max(0, st[i, 0] - 5); y1, x1 = st[i, 1] + h + 5, st[i, 0] + w + 5
        sub = (lab[y0:y1, x0:x1] == i).astype(np.uint8); ring = (cv2.dilate(sub, np.ones((9, 9), np.uint8)) > 0) & (sub == 0)
        if ring.sum() and grass[y0:y1, x0:x1][ring].mean() < 0.5: continue                       # 四周不是草：屋頂、停車場、車道
        vin = V[y0:y1, x0:x1][sub > 0].mean(); vring = V[y0:y1, x0:x1][ring].mean() if ring.sum() else 0
        if vin - vring < 35: continue                                                              # 不比四周亮很多：枯黃的球道、裸露的地
        keep[i] = True
    return keep[lab]


def _water_mask(img, mpp):
    """水面：非常平滑（紋理中位數 < 2.5）、藍比紅多、藍和綠差不多（草地是綠遠大於藍），一大塊。"""
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32); L = lab[..., 0]
    m1 = cv2.blur(L, (7, 7)); m2 = cv2.blur(L * L, (7, 7)); tex = cv2.medianBlur(np.sqrt(np.maximum(m2 - m1 * m1, 0)).astype(np.float32), 5)
    sm = cv2.blur(img.astype(np.float32), (5, 5)); r, g, b = sm[..., 0], sm[..., 1], sm[..., 2]
    m = ((tex < 2.5) & (b - r >= 8) & (b >= g - 6) & (L > 25)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    n, labc, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        w, h, a = st[i, 2], st[i, 3], st[i, 4]
        if a * mpp * mpp < 150 or a < 0.25 * w * h: continue
        keep[i] = True
    return keep[labc]


def hole_patch(H, z=18):
    pts = [q for it in H["items"] if it.get("coords") and it["kind"] in ("tee", "pin", "route") for q in it["coords"]]
    if not pts: return None
    la = [p[0] for p in pts]; lo = [p[1] for p in pts]
    c = ((min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2)
    half = max(dist_m(c, p) for p in pts) + 60
    P = Patch(c[0], c[1], half, z)
    return P if P.ok else None


def _corridor_mask(P, route, w_m):
    m = np.zeros((P.W, P.W), np.uint8)
    q = np.array([P.px(*p) for p in route], np.int32)
    cv2.polylines(m, [q], False, 1, int(2 * w_m / P.mpp)); return m.astype(bool)


def find_hazards(H, kinds=("sand", "water")):
    """回傳 {sand: [poly…], water: [poly…]}（只在路線兩側 55 公尺內）。"""
    rt = fmt.one(H, "route")
    if not rt: return {}
    P = hole_patch(H)
    if P is None: return {}
    cor = _corridor_mask(P, rt["coords"], 55); out = {}
    for k in kinds:
        m = (_sand_mask if k == "sand" else _water_mask)(P.img, P.mpp) & cor
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); polys = []
        for c in cs:
            if cv2.contourArea(c) * P.mpp ** 2 < (12 if k == "sand" else 150): continue
            c = cv2.approxPolyDP(c, 0.6 / P.mpp, True)
            if len(c) >= 4: polys.append([[round(v, 7) for v in P.ll(float(p[0][0]), float(p[0][1]))] for p in c])
        out[k] = polys
    return out, P


class Finder:
    """build.py 用：green(pin, route) 找果嶺；tee_check(pt) 看發球台是不是在樹林裡；fill_hazards 補沙坑和水。"""
    def __init__(self, use_hazards=None):
        self.use_hazards = use_hazards if use_hazards is not None else _accepted()
        fp = os.path.join(OUT, "_aerial_eval.json")
        self.green_ok = bool(json.load(open(fp)).get("green_ok")) if os.path.exists(fp) else False
    def green(self, pin, route=None): return find_green(pin, route)
    def tee_check(self, pt):
        P = Patch(pt[0], pt[1], 14, 18)
        if not P.ok: return None
        lab = cv2.cvtColor(P.img, cv2.COLOR_RGB2LAB).astype(np.float32); L = lab[..., 0]
        m1 = cv2.blur(L, (5, 5)); m2 = cv2.blur(L * L, (5, 5)); tex = np.sqrt(np.maximum(m2 - m1 * m1, 0))
        c = P.W // 2; r = max(2, int(6 / P.mpp)); sub_t = tex[c - r:c + r, c - r:c + r]; sub_l = L[c - r:c + r, c - r:c + r]
        if float(np.median(sub_t)) > 9 and float(np.median(sub_l)) < 110: return f"在空拍上看起來是樹林（粗糙、暗；紋理 {np.median(sub_t):.0f}、亮度 {np.median(sub_l):.0f}）"
        return None
    def fill_hazards(self, M, why, osm, kinds=None):
        """這一洞沒有任何沙坑（或水）的，用空拍自動找補上（只有驗收過的種類才補）。"""
        kinds = [k for k in (kinds or self.use_hazards) if k in self.use_hazards]
        if not kinds: return
        for H in M["holes"]:
            need = [k for k in kinds if not fmt.items(H, k)]
            if not need: continue
            r = find_hazards(H, need)
            if not r: continue
            got, _ = r
            for k, polys in got.items():
                for p in polys:
                    H["items"].append({"kind": k, "coords": p, "src": "aerial_auto", "conf": "low", "note": "補：空拍自動找", "words": [], "attrs": {"fill": 1}})
                if polys:
                    why.append((H["nine"], H["n"], k, f"原本沒有 → 空拍自動找 {len(polys)} 個"))
                    if not any(s["id"] == "aerial_auto" for s in M["sources"]):
                        import build; M["sources"].append(build.AER_SRC)


def _accepted():
    fp = os.path.join(OUT, "_aerial_eval.json")
    if not os.path.exists(fp): return []
    return json.load(open(fp)).get("accept", [])


# ---------------------------------------------------------------- 準確度

def _rast(polys, P):
    m = np.zeros((P.W, P.W), np.uint8)
    for p in polys: cv2.fillPoly(m, [np.round(np.array([P.px(*q) for q in p])).astype(np.int32)], 1)
    return m.astype(bool)


def evaluate(shorts):
    res = {"green": [], "sand": [], "water": []}
    for s in shorts:
        fp = os.path.join(OUT, f"{s}.txt")
        if not os.path.exists(fp) or not os.path.isdir(os.path.join(AER, s)): continue
        M = fmt.load(fp)
        import build; O = build.osm_load(s)
        for H in M["holes"]:
            pin = fmt.one(H, "pin")
            if not pin: continue
            p = pin["coords"][0]
            near = lambda poly: inside(p, poly) or min(dist_m(p, v) for v in poly) < 12
            gar = [g["coords"] for g in fmt.items(H, "green") if g["src"] == "garmin" and not g["attrs"].get("far") and near(g["coords"])]
            osm = [g["pts"] for g in (O["green"] if O else []) if near(g["pts"])]
            if gar or osm:
                det = find_green(p); Pp = Patch(p[0], p[1], 34, 19)
                rec = {"course": s, "hole": f"{H['nine']}{H['n']}", "found": det is not None}
                def cmp(x, y):
                    a, b = _rast([x], Pp), _rast([y], Pp); best = 0.0; st = max(1, int(1 / Pp.mpp))
                    for dy in range(-int(TOL_M / Pp.mpp), int(TOL_M / Pp.mpp) + 1, st):          # 容許整塊平移 6 公尺內（對位誤差）後的最佳 IoU
                        for dx in range(-int(TOL_M / Pp.mpp), int(TOL_M / Pp.mpp) + 1, st):
                            bb = np.roll(np.roll(b, dy, 0), dx, 1); best = max(best, float((a & bb).sum() / max(1, (a | bb).sum())))
                    return float((a & b).sum() / max(1, (a | b).sum())), dist_m(centroid(x), centroid(y)), best
                if det and gar: rec["aer_gar"] = cmp(det, gar[0])
                if det and osm: rec["aer_osm"] = cmp(det, osm[0])
                if gar and osm: rec["gar_osm"] = cmp(gar[0], osm[0])
                rt = fmt.one(H, "route"); ell = build.infer_green(p, rt["coords"][-2] if rt else [p[0] - 0.001, p[1]])
                if gar: rec["ell_gar"] = cmp(ell, gar[0])                                   # 對照組：預設大小的橢圓
                if osm: rec["ell_osm"] = cmp(ell, osm[0])
                rec["has"] = [k for k, v in (("garmin", gar), ("osm", osm)) if v]
                res["green"].append(rec)
            srcs = {it["src"] for it in H["items"] if it["kind"] in ("sand", "water", "outline")}
            if "garmin" not in srcs: continue                       # 沙坑、水只拿 Garmin 描的當答案（整洞都描過）
            r = find_hazards(H)
            if not r: continue
            got, P = r; rt = fmt.one(H, "route"); cor = _corridor_mask(P, rt["coords"], 55)
            for k in ("sand", "water"):
                gt = [g["coords"] for g in fmt.items(H, k) if g["src"] == "garmin"]
                A = _rast(gt, P) & cor; B = _rast(got.get(k, []), P) & cor
                # 物件層級：答案的每一塊有沒有被找到（重疊 ≥ 20%），找到的每一塊是不是真的（和答案重疊 ≥ 20%）
                def objs(m):
                    n, l = cv2.connectedComponents(m.astype(np.uint8)); return [l == i for i in range(1, n) if (l == i).sum() * P.mpp ** 2 >= (12 if k == "sand" else 150)]
                ta, da = objs(A), objs(B)
                kk = int(2 * TOL_M / P.mpp) | 1; ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kk, kk))
                Ad = cv2.dilate(A.astype(np.uint8), ker) > 0; Bd = cv2.dilate(B.astype(np.uint8), ker) > 0
                hit = sum(1 for o in ta if (o & Bd).any()); ok = sum(1 for o in da if (o & Ad).any())
                res[k].append({"course": s, "hole": f"{H['nine']}{H['n']}", "truth": len(ta), "found": hit, "det": len(da), "true_det": ok,
                               "inter": int((A & B).sum()), "union": int((A | B).sum())})
    return res


def area_m2(poly):
    c = poly[0]; kx = mlon(c[0]); return area([((q[1] - c[1]) * kx, (q[0] - c[0]) * MLAT) for q in poly])


def summarize(res):
    G = res["green"]
    out = {"green": {"holes": len(G), "found": sum(1 for g in G if g["found"])}}
    for pair in ("aer_gar", "aer_osm", "gar_osm", "ell_gar", "ell_osm"):
        v = [g[pair] for g in G if pair in g]
        if not v: continue
        iou = sorted(x[0] for x in v); cd = sorted(x[1] for x in v); ios = sorted(x[2] for x in v)
        out["green"][pair] = {"n": len(v), "iou_median": round(iou[len(iou) // 2], 3), "iou_p25": round(iou[len(iou) // 4], 3),
                              "iou_ge05": round(sum(1 for x in iou if x >= 0.5) / len(iou), 3), "center_median_m": round(cd[len(cd) // 2], 1), "center_p90_m": round(cd[int(len(cd) * 0.9)], 1),
                              "iou_shift_median": round(ios[len(ios) // 2], 3), "iou_shift_ge05": round(sum(1 for x in ios if x >= 0.5) / len(ios), 3)}
    for k in ("sand", "water"):
        R = res[k]; t = sum(r["truth"] for r in R); h = sum(r["found"] for r in R); d = sum(r["det"] for r in R); ok = sum(r["true_det"] for r in R)
        out[k] = {"holes": len(R), "truth_objs": t, "recall": round(h / max(1, t), 3), "det_objs": d, "precision": round(ok / max(1, d), 3),
                  "pixel_iou": round(sum(r["inter"] for r in R) / max(1, sum(r["union"] for r in R)), 3)}
    return out


def main():
    a = sys.argv[1:]
    if a and a[0] == "eval":
        shorts = a[1:] or [os.path.basename(p)[:-4] for p in sorted(os.listdir(OUT)) if p.endswith(".txt")]
        shorts = [s.replace(".txt", "") for s in shorts]
        res = evaluate(shorts); S = summarize(res)
        print(json.dumps(S, ensure_ascii=False, indent=1))
        acc = []
        g = S["green"]
        ref = [g[k]["iou_shift_median"] for k in ("aer_gar", "aer_osm") if k in g]
        if ref and min(ref) >= 0.6 and g["found"] >= 0.6 * g["holes"]: acc.append("green")
        for k in ("sand", "water"):
            if S[k]["precision"] >= 0.6 and S[k]["recall"] >= 0.4: acc.append(k)          # 答案（Garmin 描的）本身有對位誤差、也沒描到隔壁洞的沙坑，門檻放在 0.6／0.4
        json.dump({"summary": S, "accept": [k for k in acc if k != "green"], "green_ok": "green" in acc, "detail": res},
                  open(os.path.join(OUT, "_aerial_eval.json"), "w"), ensure_ascii=False, indent=1)
        print("通過、可以拿去補的：", acc)


if __name__ == "__main__":
    main()
