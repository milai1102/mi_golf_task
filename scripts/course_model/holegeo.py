"""一洞的形狀：從空拍（NLSC，只在伺服器上）補球洞範圍、球道、沙坑、水、果嶺（2026-12-19，docs/2026-12/2026-12-19_北部球場資料.md）。

新的桿弟球洞圖只畫「這一洞」：一座島（球洞範圍 outline）上面有球道、果嶺、發球台、沙坑、水，邊上種樹。
沒打過的球場只有發球台、旗桿（OSM、官網球道圖、看空拍點的），這裡沿著路線從空拍補其他的：

- 沙坑：很亮、不是綠色（LAB 的 a* 不偏綠）、夠寬（不是步道、浮水印的細字）、四周大部分是草。
- 水：暗、非常平滑、夠大夠寬、不是樹冠。
- 球道：路線兩側、不是樹冠的草地裡比較亮的那一類（每一洞自己用 Otsu 分亮暗），和路線連著、從離發球台一段距離開始。
- 果嶺：旗桿附近最平滑、比四周亮的一塊（找不到就留原本的）。
- 球洞範圍：路線兩側（三桿洞 38 公尺、其他 50 公尺）不是樹冠的草地＋果嶺、沙坑、水、球道，連著路線的那幾塊，
  再往外放 9 公尺讓邊上的樹落在島上，磨圓（高斯模糊後取一半），一洞一個沒有內圈的多邊形。

每一種都先在有答案的洞（Garmin 描的、實打的球場）量準確度（`python3 holegeo.py eval`），寫進 `_holegeo_eval.json`；
只有通過的種類 `apply()` 才會寫進檔（標 `aerial_auto low`）。Garmin、OSM、手畫的（manual／web／aerial）不動。
`apply()` 只做打過的球場的洞（有 `frame`）：沒打過的洞由 `complete.py` 補範圍、沙坑、水。打過的洞裡：
Garmin 描的範圍不動；空拍描的（揚昇、第一 帕瑪，原本一洞一百多塊碎片）換成一塊平滑的範圍；Garmin 沒描沙坑的洞才補沙坑。

用法：python3 scripts/course_model/holegeo.py eval [簡稱 …]        量準確度
      python3 scripts/course_model/holegeo.py show 簡稱 洞 輸出.jpg  畫一洞找到的東西（看空拍對照）
"""
import json, math, os, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, YD, dist_m
import fmt

EVAL_FP = os.path.join(OUT, "_holegeo_eval.json")
AUTO = ("aerial_auto",)


def route_of(H):
    t, p, r = fmt.one(H, "tee"), fmt.one(H, "pin"), fmt.one(H, "route")
    if r and len(r["coords"]) >= 2:
        line = [list(q) for q in r["coords"]]
        if t: line[0] = list(t["coords"][0])
        if p: line[-1] = list(p["coords"][0])
        return line
    if t and p: return [list(t["coords"][0]), list(p["coords"][0])]
    return None


class Ctx:
    """一洞的空拍＋常用的遮罩。"""
    def __init__(self, H, margin=95):
        from aerial import Patch
        self.H = H; self.line = route_of(H)
        la = [q[0] for q in self.line]; lo = [q[1] for q in self.line]; c = ((min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2)
        self.P = P = Patch(c[0], c[1], max(dist_m(c, q) for q in self.line) + margin, 18)
        self.ok = True
        img = P.img; self.mpp = P.mpp
        self.valid = cv2.erode((img.max(axis=2) > 0).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
        self.lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
        self.hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float32)
        L = self.lab[..., 0]; m1 = cv2.blur(L, (5, 5)); m2 = cv2.blur(L * L, (5, 5)); self.tex = np.sqrt(np.maximum(m2 - m1 * m1, 0))
        from trees import canopy
        self.can = canopy(img, P.mpp) & self.valid
        a = self.lab[..., 1]; b = self.lab[..., 2]
        self.grass = (a < 124) & (self.hsv[..., 1] > 30) & self.valid                      # 綠的（a* 偏綠）
        self.pl = np.round(np.array([P.px(*q) for q in self.line])).astype(np.int32)
        self.L_m = sum(dist_m(a_, b_) for a_, b_ in zip(self.line, self.line[1:]))
        bd = self.band(50); self.ok = bool(P.ok or self.valid[bd].mean() > 0.9)          # 缺幾張圖磚（範圍外）沒關係，路線兩側要有圖
    def band(self, w_m, a_m=0.0, b_m=None):
        """路線 ±w 公尺的帶子（只取 a 到 b 公尺那一段）。"""
        m = np.zeros(self.valid.shape, np.uint8)
        pts = self.sub(a_m, b_m)
        if len(pts) >= 2: cv2.polylines(m, [np.round(np.array([self.P.px(*q) for q in pts])).astype(np.int32)], False, 1, max(1, int(2 * w_m / self.mpp)))
        for q in pts[:1] + pts[-1:]: cv2.circle(m, tuple(int(v) for v in self.P.px(*q)), int(w_m / self.mpp), 1, -1)
        return m.astype(bool)
    def sub(self, a_m, b_m):
        out = []; acc = 0.0; b_m = self.L_m if b_m is None else b_m
        for p, q in zip(self.line, self.line[1:]):
            L = dist_m(p, q); n = max(1, int(L / 3))
            for i in range(n + 1):
                d = acc + L * i / n
                if a_m <= d <= b_m: out.append([p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n])
            acc += L
        return out
    def disk(self, q, r_m):
        m = np.zeros(self.valid.shape, np.uint8); cv2.circle(m, tuple(int(v) for v in self.P.px(*q)), max(1, int(r_m / self.mpp)), 1, -1); return m.astype(bool)
    def rast(self, polys):
        m = np.zeros(self.valid.shape, np.uint8)
        for poly in polys:
            if len(poly) >= 3: cv2.fillPoly(m, [np.round(np.array([self.P.px(*q) for q in poly])).astype(np.int32)], 1)
        return m.astype(bool)
    def polys(self, mask, min_m2, eps_m=0.8, smooth=False):
        cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); out = []
        for c in cs:
            if cv2.contourArea(c) * self.mpp ** 2 < min_m2: continue
            c = cv2.approxPolyDP(c, eps_m / self.mpp, True)
            if len(c) >= 4: out.append([[round(v, 7) for v in self.P.ll(float(p[0][0]), float(p[0][1]))] for p in c])
        return out


def _blobs(mask, keep):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    ok = np.zeros(n, bool)
    for i in range(1, n): ok[i] = keep(i, lab, st)
    return ok[lab]


def sand(C, zone):
    L, a, b = C.lab[..., 0], C.lab[..., 1], C.lab[..., 2]
    Lb = cv2.blur(L, (3, 3)); ab = cv2.blur(a, (3, 3))
    m = (Lb > 168) & (ab > 123) & (cv2.blur(b, (3, 3)) > 128) & C.valid & zone
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    dt = cv2.distanceTransform(m, cv2.DIST_L2, 3) * C.mpp
    S_ = C.hsv[..., 1]
    bad = ((S_ < 22) & (L < 200) & (L > 60)) | (a > 140) | (L < 45)                   # 灰的路、屋頂、紅屋頂、建築的影子
    def keep(i, lab, st):
        x, y, w, h, A = st[i]; am = A * C.mpp ** 2
        if am < 10 or am > 1800: return False
        sub = lab[y:y + h, x:x + w] == i
        if dt[y:y + h, x:x + w][sub].max() < 1.6: return False                       # 步道、浮水印的字：太細
        if A < 0.25 * w * h: return False
        Lm, am_, bm, Sm = (float(np.median(v[y:y + h, x:x + w][sub])) for v in (L, a, b, S_))
        white = Lm >= 190 and am_ >= 128 and bm >= 138 and Sm >= 30            # 白沙（Garmin 描的沙坑量過：中位數 L 209、a 131、b 145）
        tan = Lm >= 168 and am_ >= 131 and bm >= 134 and Sm >= 35              # 黃褐色的沙（龍潭）：比較暗，但明顯不偏綠
        if not (white or tan): return False                                     # 暗的、偏綠的：枯草、裸土；偏藍、沒顏色：白屋頂、水泥
        cs, _ = cv2.findContours(sub.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        rw, rh = cv2.minAreaRect(max(cs, key=cv2.contourArea))[1]
        if A > 0.92 * max(1.0, rw * rh): return False                                 # 方方正正的：屋頂
        y0, x0 = max(0, y - 6), max(0, x - 6); S = (lab[y0:y + h + 6, x0:x + w + 6] == i).astype(np.uint8)
        ring = (cv2.dilate(S, np.ones((11, 11), np.uint8)) > 0) & (S == 0)
        if not ring.any() or bad[y0:y + h + 6, x0:x + w + 6][ring].mean() > 0.3: return False   # 四周不是草：屋頂、路、停車場
        return True
    return _blobs(m, keep)


def water(C, zone):
    L, a = C.lab[..., 0], C.lab[..., 1]
    tex = cv2.medianBlur(C.tex.astype(np.float32), 5)
    sm = cv2.blur(C.P.img.astype(np.float32), (5, 5)); r, g, bb = sm[..., 0], sm[..., 1], sm[..., 2]
    m = (tex < 1.2) & (cv2.blur(L, (7, 7)) < 116) & (bb >= g - 30) & ~C.can & C.valid & zone
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    dt = cv2.distanceTransform(m, cv2.DIST_L2, 3) * C.mpp
    def keep(i, lab, st):
        x, y, w, h, A = st[i]; am = A * C.mpp ** 2
        if am < 350 or A < 0.25 * w * h: return False
        sub = lab[y:y + h, x:x + w] == i
        if dt[y:y + h, x:x + w][sub].max() < 6.0: return False
        k1, k2 = int(8 / C.mpp), int(20 / C.mpp); y0, x0 = max(0, y - k2), max(0, x - k2); y1, x1 = y + h + k2, x + w + k2
        S = (lab[y0:y1, x0:x1] == i).astype(np.uint8)
        ring = (cv2.dilate(S, np.ones((2 * k2 + 1,) * 2, np.uint8)) > 0) & ~(cv2.dilate(S, np.ones((2 * k1 + 1,) * 2, np.uint8)) > 0) & ~C.can[y0:y1, x0:x1] & ~m[y0:y1, x0:x1].astype(bool)
        if not ring.any(): return False
        return float(np.median(L[y0:y1, x0:x1][ring])) - float(np.median(L[y:y + h, x:x + w][sub])) >= 7     # 水比 8–20 公尺外的草暗；陰影裡、深色的球道一樣亮（揚昇 3 洞）
    return _blobs(m, keep)


def smooth_mask(m, sigma_m, mpp):
    s = max(1.0, sigma_m / mpp)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s) > 0.5


def fairway(C, green_m, hz_m):
    if C.L_m < 200: return np.zeros(C.valid.shape, bool)
    a0 = max(0.3 * C.L_m, 90.0); b0 = C.L_m - 12
    cor = C.band(32, a0, b0)
    open_ = cor & ~C.can & C.grass & ~green_m & ~hz_m
    if open_.sum() < 200: return np.zeros(C.valid.shape, bool)
    L = cv2.GaussianBlur(C.lab[..., 0], (0, 0), max(1.0, 2.0 / C.mpp)); tx = cv2.GaussianBlur(C.tex, (0, 0), max(1.0, 2.0 / C.mpp))
    v = L[open_].astype(np.uint8).reshape(-1, 1)
    th, _ = cv2.threshold(v, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    fw = open_ & (L > th) & (tx < np.percentile(tx[open_], 70))
    fw = smooth_mask(fw, 3.0, C.mpp)
    fw = cv2.morphologyEx(fw.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(6 / C.mpp) | 1,) * 2)).astype(bool)
    core = C.band(8, a0, b0)
    n, lab = cv2.connectedComponents(fw.astype(np.uint8))
    keep = [i for i in range(1, n) if (core & (lab == i)).sum() * C.mpp ** 2 > 60 and (lab == i).sum() * C.mpp ** 2 > 400]
    out = np.isin(lab, keep) & ~green_m & ~hz_m
    return smooth_mask(out, 2.0, C.mpp)


def green(C, pin):
    """旗桿附近最平滑、偏亮的一塊（z18）。"""
    px, py = C.P.px(*pin); W = C.valid.shape[0]
    yy, xx = np.ogrid[:W, :W]; d = np.hypot(xx - px, yy - py) * C.mpp
    near = (d < 30) & C.valid & ~C.can
    L = cv2.GaussianBlur(C.lab[..., 0], (0, 0), 1.2); tx = cv2.GaussianBlur(C.tex, (0, 0), 1.5)
    seed = (d < 5) & near
    if seed.sum() < 10: return None
    Ls = float(np.median(L[seed])); ts = float(np.median(tx[seed]))
    a = C.lab[..., 1]; as_ = float(np.median(a[seed]))
    m = near & (np.abs(L - Ls) < 9) & (tx < max(2.5, ts * 1.8)) & (np.abs(a - as_) < 5)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(3 / C.mpp) | 1,) * 2))
    n, lab = cv2.connectedComponents(m)
    i = lab[int(py), int(px)] if 0 <= int(py) < W and 0 <= int(px) < W else 0
    if i == 0:
        cand = [(np.hypot(*np.subtract(np.argwhere(lab == k).mean(0)[::-1], (px, py))), k) for k in range(1, n) if ((lab == k) & (d < 6)).any()]
        if not cand: return None
        i = min(cand)[1]
    g = smooth_mask(lab == i, 1.5, C.mpp)
    am = g.sum() * C.mpp ** 2
    if not 200 <= am <= 1500: return None
    return g


def outline(C, keep_m):
    w = 38 if (C.H.get("par") == 3 or C.L_m < 210) else 50
    zone = C.band(w) | C.disk(C.line[-1], w + 8)
    open_ = ((~C.can & C.grass) | keep_m) & zone
    open_ = cv2.morphologyEx(open_.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
    core = C.band(6) | C.disk(C.line[-1], 12) | C.disk(C.line[0], 8)
    n, lab = cv2.connectedComponents((open_ | core).astype(np.uint8))
    ids = set(np.unique(lab[core])) - {0}
    m = np.isin(lab, list(ids)) | core | keep_m
    m = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(18 / C.mpp) | 1,) * 2)).astype(bool) & (zone | C.band(w + 12))
    m = smooth_mask(m, 7.0, C.mpp)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n < 2: return None
    i = lab[int(C.pl[-1][1]), int(C.pl[-1][0])] or 1 + int(np.argmax(st[1:, 4]))
    m = lab == i
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea); c = cv2.approxPolyDP(c, 1.5 / C.mpp, True)
    return [[round(v, 7) for v in C.P.ll(float(p[0][0]), float(p[0][1]))] for p in c]


# ---------------------------------------------------------------- 準確度

def _objs(m):
    n, lab = cv2.connectedComponents(m.astype(np.uint8)); return n - 1, lab


def _match(det, tru, tol_px):
    """物件層級：找到的有幾個碰到答案（容許 tol）、答案有幾個被找到。"""
    dk = cv2.dilate(tru.astype(np.uint8), np.ones((2 * tol_px + 1,) * 2, np.uint8)).astype(bool)
    tk = cv2.dilate(det.astype(np.uint8), np.ones((2 * tol_px + 1,) * 2, np.uint8)).astype(bool)
    nd, ld = _objs(det); nt, lt = _objs(tru)
    tp_d = sum(1 for i in range(1, nd + 1) if (dk & (ld == i)).any()); tp_t = sum(1 for i in range(1, nt + 1) if (tk & (lt == i)).any())
    return nd, tp_d, nt, tp_t


def _iou(a, b):
    u = (a | b).sum(); return float((a & b).sum() / u) if u else None


def _iou_shift(a, b, r):
    best = _iou(a, b) or 0
    for dy in range(-r, r + 1, 2):
        for dx in range(-r, r + 1, 2):
            best = max(best, _iou(np.roll(np.roll(a, dy, 0), dx, 1), b) or 0)
    return best


def evaluate(shorts):
    res = {"sand": [], "water": [], "fairway": [], "green": []}
    for short in shorts:
        M = fmt.load(os.path.join(OUT, f"{short}.txt"))
        for H in M["holes"]:
            if not any(it.get("src") == "garmin" and it["kind"] in ("fairway", "sand", "outline") for it in H["items"]): continue
            if not route_of(H): continue
            C = Ctx(H)
            if not C.ok: continue
            zone = C.band(45) | C.disk(C.line[-1], 40)
            ga = lambda k: C.rast([it["coords"] for it in fmt.items(H, k) if it.get("src") == "garmin" and "far" not in it["attrs"]]) & zone
            tol = int(6 / C.mpp)
            ts, tw = ga("sand"), ga("water")
            n_, lw = cv2.connectedComponents(tw.astype(np.uint8))                     # 水只量 350 m² 以上的（找的就是池塘；細的小溪不找）
            tw = np.isin(lw, [i for i in range(1, n_) if (lw == i).sum() * C.mpp ** 2 >= 350])
            ds, dw = sand(C, zone), water(C, zone)
            res["sand"].append((short, f"{H['nine']}{H['n']}") + _match(ds, ts, tol))
            res["water"].append((short, f"{H['nine']}{H['n']}") + _match(dw, tw, tol))
            gm = C.rast([it["coords"] for it in fmt.items(H, "green") if "far" not in it["attrs"]])
            tf = ga("fairway")
            if tf.sum() * C.mpp ** 2 > 800:
                df = fairway(C, gm, ds | dw | ts | tw)
                res["fairway"].append((short, f"{H['nine']}{H['n']}", _iou(df, tf), _iou_shift(df, tf, tol)))
            pin = fmt.one(H, "pin")["coords"][0]
            tg = C.rast([it["coords"] for it in fmt.items(H, "green") if it.get("src") == "garmin" and "far" not in it["attrs"]]) & C.disk(pin, 40)
            if tg.sum():
                dg = green(C, pin)
                from build import infer_green
                el = C.rast([infer_green(pin, C.line[-2])])
                res["green"].append((short, f"{H['nine']}{H['n']}", None if dg is None else _iou_shift(dg, tg, tol), _iou_shift(el, tg, tol)))
        print(short, "done", flush=True)
    S = {}
    for k in ("sand", "water"):
        nd = sum(r[2] for r in res[k]); tpd = sum(r[3] for r in res[k]); nt = sum(r[4] for r in res[k]); tpt = sum(r[5] for r in res[k])
        S[k] = {"holes": len(res[k]), "det": nd, "precision": round(tpd / nd, 3) if nd else None, "truth": nt, "recall": round(tpt / nt, 3) if nt else None}
    f = [r[3] for r in res["fairway"] if r[3] is not None]
    S["fairway"] = {"holes": len(f), "iou_shift_median": round(float(np.median(f)), 3) if f else None, "ge05": round(float(np.mean([x >= 0.5 for x in f])), 3) if f else None}
    g = [r for r in res["green"]]
    gf = [r[2] for r in g if r[2] is not None]; ge = [r[3] for r in g]
    S["green"] = {"holes": len(g), "found": len(gf), "iou_shift_median_found": round(float(np.median(gf)), 3) if gf else None,
                  "ellipse_median": round(float(np.median(ge)), 3) if ge else None,
                  "ellipse_median_same": round(float(np.median([r[3] for r in g if r[2] is not None])), 3) if gf else None}
    return S, res


def accepted():
    if not os.path.exists(EVAL_FP): return set()
    return set(json.load(open(EVAL_FP)).get("accept", []))


def main():
    a = sys.argv[1:]
    if a and a[0] == "eval":
        shorts = a[1:] or ["永漢", "長庚", "楊梅", "桃園", "南寶", "林口"]
        S, res = evaluate(shorts)
        print(json.dumps(S, ensure_ascii=False, indent=1))
        old = json.load(open(EVAL_FP)) if os.path.exists(EVAL_FP) else {}
        acc = []
        if S["sand"]["precision"] and S["sand"]["precision"] >= 0.8 and S["sand"]["recall"] >= 0.5: acc.append("sand")
        if S["water"]["precision"] and S["water"]["precision"] >= 0.8 and S["water"]["recall"] >= 0.5: acc.append("water")      # 寧可少畫；答案只算 350 m² 以上的水
        if S["fairway"]["iou_shift_median"] and S["fairway"]["iou_shift_median"] >= 0.5: acc.append("fairway")
        if S["green"]["iou_shift_median_found"] and S["green"]["iou_shift_median_found"] > S["green"]["ellipse_median_same"] + 0.05: acc.append("green")
        acc.append("outline")
        json.dump({"courses": shorts, "summary": S, "accept": acc, "rule": "沙坑：準確 ≥ 0.8、找到 ≥ 0.5；水：準確 ≥ 0.8、找到 ≥ 0.5（答案只算 350 m² 以上的水；寧可少畫）；球道：對位後 IoU 中位數 ≥ 0.5；果嶺：比預設橢圓高 0.05 以上；範圍：沒有答案可以比（Garmin 的是大橢圓），看圖驗收"},
                  open(EVAL_FP, "w"), ensure_ascii=False, indent=1)
        print("accept", acc)


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- 寫進檔

TAG = "空拍自動（holegeo）"
CURATED = ("gps", "garmin", "osm", "manual", "web", "aerial")


def _it(kind, coords, note):
    return {"kind": kind, "coords": coords, "src": "aerial_auto", "conf": "low", "note": note, "words": [], "attrs": {}}


def apply_hole(H, acc):
    """這一洞補範圍、沙坑、水（只補通過驗收的種類，見 _holegeo_eval.json）。回傳改了哪些種類。"""
    if not fmt.one(H, "frame") or not route_of(H): return []      # 沒打過的洞由 complete.py 補（同一件事，不重複）；這裡只補打過的球場的洞
    H["items"] = [it for it in H["items"] if not (it.get("src") == "aerial_auto" and TAG in (it.get("note") or ""))]
    C = Ctx(H)
    if not C.ok: return []
    zone = C.band(45) | C.disk(C.line[-1], 40)
    done = []
    poly_of = lambda k: [it["coords"] for it in fmt.items(H, k) if len(it.get("coords") or []) >= 3 and "far" not in it.get("attrs", {})]
    gm = C.rast(poly_of("green"))
    if "sand" in acc and not any(it.get("src") in CURATED for it in fmt.items(H, "sand")):
        have = C.rast(poly_of("sand"))
        m = sand(C, zone)
        n, lab = cv2.connectedComponents(m.astype(np.uint8))
        m = np.isin(lab, [i for i in range(1, n) if not ((lab == i) & have).any() and ((lab == i) & gm).sum() < 0.5 * (lab == i).sum()]) & ~gm    # 推論的果嶺橢圓常常蓋到旁邊的沙坑：切掉重疊的部分就好
        for p in C.polys(m, 10, 0.6): H["items"].append(_it("sand", p, TAG + "：亮、不偏綠、四周是草")); done.append("sand")
    if "water" in acc:
        have = C.rast(poly_of("water"))
        m = water(C, zone)
        n, lab = cv2.connectedComponents(m.astype(np.uint8))
        fwm = C.rast(poly_of("fairway") + poly_of("green"))
        m = np.isin(lab, [i for i in range(1, n) if ((lab == i) & have).sum() < 0.2 * (lab == i).sum() and ((lab == i) & fwm).sum() < 0.3 * (lab == i).sum()]) & ~have      # 球道、果嶺上不會有水
        for p in C.polys(m, 350, 1.0): H["items"].append(_it("water", p, TAG + "：暗、非常平滑、一大塊")); done.append("water")
    if "outline" in acc and not any(it.get("src") != "aerial_auto" for it in fmt.items(H, "outline")):
        keep = C.rast(poly_of("green") + poly_of("sand") + poly_of("water") + poly_of("fairway") + poly_of("teebox")) & (C.band(60) | C.disk(C.line[-1], 50))
        o = outline(C, keep)
        if o:
            H["items"] = [it for it in H["items"] if not (it["kind"] == "outline" and it.get("src") == "aerial_auto")]
            i = next((j for j, it in enumerate(H["items"]) if it["kind"] in ("fairway", "green", "sand", "water", "tree")), len(H["items"]))
            H["items"].insert(i, _it("outline", o, TAG + "：路線兩側不是樹冠的草地＋果嶺、沙坑、水，往外放 9 公尺、磨圓"))
            done.append("outline")
    return sorted(set(done))


def apply(M, why=None):
    """build.py 用：有空拍才做。回傳改了幾洞。"""
    from trees import _have_tiles
    if not _have_tiles(): return 0
    acc = accepted(); n = 0
    for H in M["holes"]:
        try:
            d = apply_hole(H, acc)
        except Exception as e:
            print("holegeo: skip", M.get("course"), H.get("nine", ""), H["n"], e, file=sys.stderr); continue
        if d:
            n += 1
            if why is not None: why.append((H.get("nine", ""), H["n"], "空拍補", "、".join(d)))
    return n
