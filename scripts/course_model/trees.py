"""樹林：從空拍（NLSC，只在伺服器上）找樹冠，寫回球場簡圖（2026-12-18 第二輪，docs/2026-12/2026-12-18_球洞圖第二輪.md）。

使用者回報揚昇第 4、8 洞「中間全是樹林，擊球線穿過樹林」。原因：空拍自動描的樹林（build_aerial_course.py）用
cv2.findContours(RETR_EXTERNAL) 只取外框，樹林裡被包住的球道、長草（洞）整個不見，一塊「樹林」蓋住整張圖；
球洞範圍（outline）又只描到和發球台—旗桿相連的那一小塊。這裡改成：

- 樹冠：z18 空拍上「細紋理」（3×3 的亮度標準差，草地 1–2、樹冠 5–8，用 Garmin 描的樹林量過）＋不太亮、有顏色（排除路、建築）。
- 寫成多邊形時**不能有洞**（格式一行一個多邊形、沒有內圈）：有內圈的就沿內圈中心切一刀，切到沒有內圈為止。
- `aerial_auto` 的洞（揚昇、第一 Palmer）：樹林整個換成新找的；球洞範圍換成圖框裡「不是樹冠」的草地（相鄰的球道也算長草，畫起來不會變成一片黑）。
  果嶺、球道、沙坑、水不動。
- 每一塊樹林（任何來源：Garmin、OSM、空拍）寫 `dens=0–1`（多密）：樹冠細的覆蓋率換算，畫圖程式只讀這個欄位；沒有空拍的不寫，畫圖用預設。

用法：python3 scripts/course_model/trees.py [簡稱 …] [--check 輸出資料夾]   （不給簡稱＝所有有空拍的球場）
build.py 每次建檔最後也會叫 apply()。
"""
import math, os, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AER, OUT
import fmt

TH_SD, V_MAX, S_MIN = 3.6, 125, 28        # 樹冠：細紋理門檻、不太亮、有顏色（灰色的路、屋頂不算）
MIN_TREE_M2, EPS_M = 80.0, 1.6            # 樹林最小面積、多邊形簡化（公尺）
DENS_DEF = None                            # 沒有空拍：不寫 dens（畫圖程式用預設）


def _have_tiles():
    return os.path.isdir(os.path.join(AER, "tiles/nlsc/18"))


def canopy(img, mpp, fine=False):
    """樹冠的遮罩。fine＝不做平滑（量密度用：樹和樹之間的空隙看得到）。"""
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float32)
    m1 = cv2.blur(g, (3, 3)); m2 = cv2.blur(g * g, (3, 3)); sd3 = np.sqrt(np.maximum(m2 - m1 * m1, 0))
    k = 3 if fine else max(3, int(round(3.5 / mpp)) | 1)
    valid = img.max(axis=2) > 0
    if not valid.any(): return np.zeros(valid.shape, bool)
    p50 = float(np.percentile(cv2.blur(sd3, (7, 7))[valid], 50))
    th = min(TH_SD, max(2.0, 0.8 * p50))                 # 霧霧的、對比低的空拍（南部 2023）紋理小：門檻跟著這一塊的中位數降
    t = (cv2.blur(sd3, (k, k)) > th) & (cv2.blur(hsv[..., 2], (k, k)) < V_MAX) & (cv2.blur(hsv[..., 1], (k, k)) > S_MIN)
    if fine: return t
    t = cv2.morphologyEx(t.astype(np.uint8), cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    t = cv2.morphologyEx(t, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    return t.astype(bool)


def holefree(mask, min_px, eps_px, fill_px=0):
    """遮罩 → 沒有內圈的多邊形（像素）：有內圈的那一塊沿內圈的中心橫的切斷（2 像素寬，約 1 公尺），變成上下兩塊，重複到沒有內圈。
    不用「切一條縫連到外面」：縫的兩邊簡化之後會交叉，畫布照 nonzero 填的時候洞又被填回去。"""
    m = mask.astype(np.uint8).copy()
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)          # 樹林裡的小空地（比一個果嶺小）當樹林：不值得切開
    if hier is not None:
        for i, h in enumerate(hier[0]):
            if h[3] >= 0 and cv2.contourArea(cs[i]) < fill_px: cv2.drawContours(m, cs, i, 1, -1)
    for _ in range(400):
        cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if hier is None: return []
        holes = [i for i, h in enumerate(hier[0]) if h[3] >= 0]
        if not holes: break
        for i in holes:
            par = cs[hier[0][i][3]]; x, y, w, h = cv2.boundingRect(par)
            hx, hy, hw, hh = cv2.boundingRect(cs[i]); cy = hy + hh // 2
            m[cy:cy + 2, x:x + w] = 0
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cs:
        if cv2.contourArea(c) < min_px: continue
        c = cv2.approxPolyDP(c, eps_px, True)
        if len(c) >= 3: out.append([(float(p[0][0]), float(p[0][1])) for p in c])
    return out


class Area:
    """一洞的圖框範圍的空拍（z18）。"""
    def __init__(self, corners):
        from aerial import Patch
        tl, tr, bl = corners; br = (tr[0] + bl[0] - tl[0], tr[1] + bl[1] - tl[1])
        self.quad = [tl, tr, br, bl]
        c = (sum(p[0] for p in self.quad) / 4, sum(p[1] for p in self.quad) / 4)
        from common import dist_m
        half = max(dist_m(c, p) for p in self.quad) + 5
        self.P = Patch(c[0], c[1], half, 18)
    def mask(self, polys):
        m = np.zeros((self.P.W, self.P.W), np.uint8)
        for poly in polys: cv2.fillPoly(m, [np.round(np.array([self.P.px(*q) for q in poly])).astype(np.int32)], 1)
        return m.astype(bool)


def _patch_of_hole(H):
    from aerial import Patch
    from common import dist_m
    pts = [q for it in H["items"] if it.get("coords") and it["kind"] in ("tee", "pin", "route", "tree") for q in it["coords"]]
    if not pts: return None
    la = [p[0] for p in pts]; lo = [p[1] for p in pts]; c = ((min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2)
    P = Patch(c[0], c[1], min(900, max(dist_m(c, p) for p in pts) + 20), 18)
    return P if P.ok else None


def density(P, poly, fine):
    """這一塊樹林有多密（0–1）：裡面細的樹冠覆蓋率，0.35 以下當 0.2、0.9 以上當 1。"""
    m = np.zeros(fine.shape, np.uint8)
    cv2.fillPoly(m, [np.round(np.array([P.px(*q) for q in poly])).astype(np.int32)], 1)
    n = m.sum()
    if n < 20: return None
    f = float(fine[m.astype(bool)].mean())
    return round(min(1.0, max(0.2, (f - 0.35) / 0.55 * 0.8 + 0.2)), 1)


def redo_aerial_hole(H, why=None):
    """空拍自動描的洞：樹林、球洞範圍重找。回傳 True＝改了。"""
    fr = fmt.one(H, "frame")
    if not fr or not any(it["kind"] in ("tree", "outline") and it.get("src") == "aerial_auto" for it in H["items"]): return False
    A = Area(fr["coords"][:3]); P = A.P
    valid = cv2.erode((P.img.max(axis=2) > 0).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)   # 缺圖磚的地方（球場範圍外）不知道：不算樹也不算草
    if valid.mean() < 0.3: return False
    C = canopy(P.img, P.mpp) & valid
    quad = A.mask([A.quad]) & valid
    keep = A.mask([it["coords"] for it in H["items"] if it["kind"] in ("water", "sand", "green") and it.get("coords") and len(it["coords"]) >= 3])
    fw = A.mask([it["coords"] for it in H["items"] if it["kind"] == "fairway" and it.get("coords") and len(it["coords"]) >= 3])
    tree = C & quad & ~keep & ~cv2.erode(fw.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    px2 = P.mpp * P.mpp
    tpolys = holefree(tree, MIN_TREE_M2 / px2, EPS_M / P.mpp, 400 / px2)
    # 球洞範圍：圖框裡不是樹冠的草地（連成一大塊的），補上樹林裡的小空隙，外框（沒有內圈：樹林畫在上面）
    open_ = (quad & ~C) | keep | fw
    open_ = cv2.morphologyEx(open_.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(open_)
    big = np.zeros(open_.shape, bool)
    for i in range(1, n):
        if st[i, 4] * px2 >= 400: big |= lab == i
    big = cv2.morphologyEx(big.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    ocs, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    opolys = []
    for c in ocs:
        if cv2.contourArea(c) * px2 < 400: continue
        c = cv2.approxPolyDP(c, 1.5 / P.mpp, True)
        if len(c) >= 3: opolys.append([(float(p[0][0]), float(p[0][1])) for p in c])
    ll = lambda poly: [[round(v, 7) for v in P.ll(x, y)] for x, y in poly]
    fine = canopy(P.img, P.mpp, fine=True)
    new = []
    for poly in opolys: new.append({"kind": "outline", "coords": ll(poly), "src": "aerial_auto", "conf": "low", "note": "空拍：圖框裡不是樹冠的草地", "words": [], "attrs": {}})
    for poly in tpolys:
        q = ll(poly); d = density(P, q, fine)
        new.append({"kind": "tree", "coords": q, "src": "aerial_auto", "conf": "low", "note": "", "words": [], "attrs": ({"dens": d} if d is not None else {})})
    rest = [it for it in H["items"] if not (it["kind"] in ("tree", "outline") and it.get("src") == "aerial_auto")]
    # 原本的順序：frame tee pin route outline fairway green sand water tree → 範圍放在路線後面、樹林放最後
    i = next((j for j, it in enumerate(rest) if it["kind"] in ("fairway", "green", "sand", "water", "tree")), len(rest))
    H["items"] = rest[:i] + [x for x in new if x["kind"] == "outline"] + rest[i:] + [x for x in new if x["kind"] == "tree"]
    if why is not None: why.append((H.get("nine", ""), H["n"], "樹林", f"空拍重找：樹林 {len(tpolys)} 塊、範圍 {len(opolys)} 塊"))
    return True


def add_route_trees(H, why=None):
    """沒打過、輪廓是推的洞（沒有 frame、沒有 outline）：路線兩側 75 公尺（三桿洞 55）內的樹冠寫成樹林（aerial_auto low）。
    路線 ±10 公尺、球道、果嶺、沙坑、水不放樹（路線是 OSM 的球道中心線，樹冠找錯了也不會擋在打的線上）。"""
    if fmt.one(H, "frame") or any(not (o.get("note") or "").startswith("補完") for o in fmt.items(H, "outline")): return False   # complete.py 補的範圍不算（照樣找樹林）
    t, p, r = fmt.one(H, "tee"), fmt.one(H, "pin"), fmt.one(H, "route")
    if not t or not p: return False
    line = r["coords"] if r and len(r["coords"]) >= 2 else [t["coords"][0], p["coords"][0]]
    from aerial import Patch
    from common import dist_m
    la = [q[0] for q in line]; lo = [q[1] for q in line]; c = ((min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2)
    w = 55 if H.get("par") == 3 else 75
    P = Patch(c[0], c[1], max(dist_m(c, q) for q in line) + w + 10, 18)
    valid = cv2.erode((P.img.max(axis=2) > 0).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    if valid.mean() < 0.3: return False
    pl = np.round(np.array([P.px(*q) for q in line])).astype(np.int32)
    zone = np.zeros(valid.shape, np.uint8); cv2.polylines(zone, [pl], False, 1, int(2 * w / P.mpp)); cv2.circle(zone, tuple(int(v) for v in pl[-1]), int(25 / P.mpp), 1, -1)
    core = np.zeros(valid.shape, np.uint8); cv2.polylines(core, [pl], False, 1, int(2 * 10 / P.mpp))
    keep = np.zeros(valid.shape, np.uint8)
    for it in H["items"]:
        if it["kind"] in ("fairway", "green", "sand", "water") and it.get("coords") and len(it["coords"]) >= 3:
            cv2.fillPoly(keep, [np.round(np.array([P.px(*q) for q in it["coords"]])).astype(np.int32)], 1)
    tree = canopy(P.img, P.mpp) & valid & zone.astype(bool) & ~core.astype(bool) & ~keep.astype(bool)
    px2 = P.mpp * P.mpp
    polys = holefree(tree, MIN_TREE_M2 / px2, EPS_M / P.mpp, 400 / px2)
    fine = canopy(P.img, P.mpp, fine=True)
    H["items"] = [it for it in H["items"] if not (it["kind"] == "tree" and it.get("src") == "aerial_auto")]
    for poly in polys:
        q = [[round(v, 7) for v in P.ll(x, y)] for x, y in poly]; d = density(P, q, fine)
        H["items"].append({"kind": "tree", "coords": q, "src": "aerial_auto", "conf": "low", "note": "", "words": [], "attrs": ({"dens": d} if d is not None else {})})
    if why is not None: why.append((H.get("nine", ""), H["n"], "樹林", f"空拍：路線兩側的樹冠 {len(polys)} 塊"))
    return bool(polys)


def add_density(H):
    """別的來源（Garmin、OSM）的樹林：補 dens（已經有就不動）。"""
    todo = [it for it in H["items"] if it["kind"] == "tree" and it.get("coords") and len(it["coords"]) >= 3 and "dens" not in it.get("attrs", {})]
    if not todo: return 0
    P = _patch_of_hole(H)
    if P is None: return 0
    fine = canopy(P.img, P.mpp, fine=True); n = 0
    for it in todo:
        d = density(P, it["coords"], fine)
        if d is not None: it.setdefault("attrs", {})["dens"] = d; n += 1
    return n


def apply(M, why=None):
    """build.py 用：有空拍才做。回傳 (重找的洞數, 補密度的塊數)。"""
    if not _have_tiles(): return 0, 0
    a = b = 0
    for H in M["holes"]:
        try:
            if redo_aerial_hole(H, why) or add_route_trees(H, why): a += 1
            b += add_density(H)
        except Exception as e:                       # 缺圖磚、奇怪的多邊形：這一洞照舊
            print("trees: skip", M.get("course"), H.get("nine", ""), H["n"], e, file=sys.stderr)
    return a, b


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        import glob
        args = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(OUT, "*.txt")) if os.path.isdir(os.path.join(AER, os.path.basename(p)[:-4])))
    for short in args:
        fp = os.path.join(OUT, f"{short}.txt")
        if not os.path.exists(fp): continue
        M = fmt.load(fp); a, b = apply(M)
        if a and not any(x["id"] == "aerial_auto" for x in M.get("sources", [])):
            M.setdefault("sources", []).append({"id": "aerial_auto", "text": "國土測繪中心正射影像（NLSC PHOTO2）自動辨識", "license": "只供本機推導，原圖不散布；公開前要問國土測繪中心"})
        if a or b:
            txt = fmt.dump(M); fmt.parse(txt); open(fp, "w", encoding="utf-8").write(txt)
        print(short, "重找", a, "洞，補密度", b, "塊", flush=True)


if __name__ == "__main__":
    main()
