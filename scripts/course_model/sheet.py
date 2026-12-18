"""檢查圖：一座球場每一洞「簡圖（draw.py）｜空拍＋疊上檔裡的東西」並排，拼成一張（只在伺服器上看，圖不散布、不進版控）。

    python3 scripts/course_model/sheet.py <簡稱> [-o 輸出.png] [--holes A1,A2] [--cols 6]

空拍那一格和簡圖同一個方向（發球台在下、旗桿在上），疊的顏色：路線白、發球台白點（有顏色名的寫第一個字）、旗桿紅、
果嶺亮綠、球道黃綠、沙坑黃、水青、球洞範圍（outline）洋紅、樹林深綠細線；可信度低（low／inferred）的畫虛線感（細）。
"""
import math, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cv2
import fmt
from common import OUT
import draw

COL = {"outline": (255, 0, 255), "fairway": (190, 255, 60), "green": (0, 255, 0), "sand": (255, 230, 0), "water": (0, 220, 255),
       "tree": (0, 110, 0), "teebox": (255, 255, 255)}
TILES = None


def _tile_xy(lat, lon, z):
    n = 2 ** z * 256
    return (lon + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n


def _tile(z, tx, ty, cache):
    k = (z, tx, ty)
    if k not in cache:
        from aerial import TILES as T
        fp = os.path.join(T, str(z), str(tx), f"{ty}.jpg")
        im = cv2.imread(fp) if os.path.exists(fp) else None
        cache[k] = im
    return cache[k]


def aerial_view(P, box, W, z=18):
    """box＝(x0,y0,x1,y1) 旋轉後的公尺；輸出 W 寬的 RGB。"""
    x0, y0, x1, y1 = box; Hh = int(round(W * (y1 - y0) / (x1 - x0)))
    u = x0 + (np.arange(W) + 0.5) / W * (x1 - x0); v = y1 - (np.arange(Hh) + 0.5) / Hh * (y1 - y0)
    U, V = np.meshgrid(u, v)
    x = U * P.c + V * P.s; y = -U * P.s + V * P.c
    lat = P.lat0 + y / P.ky; lon = P.lon0 + x / P.kx
    gx, gy = _tile_xy(lat, lon, z)
    tx0, ty0 = int(gx.min() // 256), int(gy.min() // 256); tx1, ty1 = int(gx.max() // 256), int(gy.max() // 256)
    big = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8); cache = {}
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            t = _tile(z, tx, ty, cache)
            if t is not None: big[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = t
    mx = (gx - tx0 * 256).astype(np.float32); my = (gy - ty0 * 256).astype(np.float32)
    img = cv2.remap(big, mx, my, cv2.INTER_LINEAR)
    return img, (lambda q: (int(round((q[0] - x0) / (x1 - x0) * W)), int(round((y1 - q[1]) / (y1 - y0) * Hh))))


def hole_box(H, P):
    pts = []
    for it in H["items"]:
        if it["kind"] in ("tee", "pin", "route", "green", "fairway", "sand", "water", "outline") and it.get("coords"):
            if it["kind"] == "green" and "far" in it.get("attrs", {}): continue
            pts += [P(q) for q in it["coords"]]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    L = max(ys) - min(ys)
    xs = [x for x in xs if abs(x) < 250]; ys = [y for y in ys if -120 < y < L + 150] or ys
    x0, x1 = min(xs) - 40, max(xs) + 40; y0, y1 = min(ys) - 35, max(ys) + 45
    w, h = x1 - x0, y1 - y0
    if w < h * 0.55: c = (x0 + x1) / 2; x0, x1 = c - h * 0.275, c + h * 0.275
    return x0, y0, x1, y1


def overlay(img, H, P, f):
    th = max(1, img.shape[1] // 260)
    for k in ("tree", "outline", "water", "fairway", "sand", "green", "teebox"):
        for it in fmt.items(H, k):
            if len(it.get("coords") or []) < 3 or ("far" in it.get("attrs", {})): continue
            q = np.array([f(P(c)) for c in it["coords"]], np.int32)
            weak = it.get("src") in ("inferred",) or it.get("conf") == "low"
            cv2.polylines(img, [q], True, COL[k][::-1], th if (weak or k == "tree") else th + 1, cv2.LINE_AA)
    rt = fmt.one(H, "route"); tee = fmt.one(H, "tee"); pin = fmt.one(H, "pin")
    line = rt["coords"] if rt else ([tee["coords"][0], pin["coords"][0]] if tee and pin else [])
    if len(line) >= 2:
        cv2.polylines(img, [np.array([f(P(c)) for c in line], np.int32)], False, (255, 255, 255), th, cv2.LINE_AA)
    for t in fmt.items(H, "tee"):
        c = f(P(t["coords"][0])); cv2.circle(img, c, 3 * th, (255, 255, 255), -1); cv2.circle(img, c, 3 * th, (0, 0, 0), 1)
    if pin: cv2.circle(img, f(P(pin["coords"][0])), 3 * th + 1, (40, 40, 255), -1)


def panel(M, H, W=300):
    if not draw.has_geo(H): return None, None
    tee = fmt.one(H, "tee"); rt = fmt.one(H, "route"); pin = fmt.one(H, "pin")
    a = (tee or rt or pin)["coords"][0]; b = pin["coords"][0] if pin else rt["coords"][-1]
    P0 = draw.Proj(*a); u = P0(b); ang = math.pi / 2 - math.atan2(u[1], u[0]); P = draw.Proj(a[0], a[1], ang)
    box = hole_box(H, P)
    img, f = aerial_view(P, box, W)
    img = np.ascontiguousarray(img)
    overlay(img, H, P, f)
    fd, tmp = tempfile.mkstemp(suffix=".png"); os.close(fd)
    try:
        draw.draw_hole(M, H, tmp); d = cv2.imread(tmp)
    finally:
        os.unlink(tmp)
    if d is not None: d = cv2.resize(d, (W, int(round(d.shape[0] * W / d.shape[1]))), interpolation=cv2.INTER_AREA)
    return d, img


def label(H):
    return f"{H['nine']}{H['n']}" if H["nine"] and H["nine"] != "-" else str(H["n"])


def sheet(short, out, keys=None, cols=6, W=260):
    M = fmt.load(os.path.join(OUT, f"{short}.txt"))
    cells = []
    for H in M["holes"]:
        if keys and label(H) not in keys: continue
        d, a = panel(M, H, W)
        if d is None:
            d = np.full((W, W, 3), 60, np.uint8); a = d.copy()
            cv2.putText(d, "no position", (10, W // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        h = max(d.shape[0], a.shape[0]); hh = min(h, int(W * 2.6))
        c = np.full((hh + 26, 2 * W + 6, 3), 30, np.uint8)
        c[26:26 + min(hh, d.shape[0]), :W] = d[:hh]; c[26:26 + min(hh, a.shape[0]), W + 6:] = a[:hh]
        ok = len(fmt.items(H, "todo")) == 0
        from place_tool import NINE
        lab = f"{NINE.get(H['nine'], H['nine'])}{H['n']}  par{H.get('par')}  {fmt.main_yd(M, H) or '?'}y" + ("" if ok else f"  todo{len(fmt.items(H, 'todo'))}")
        cv2.putText(c, lab, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255) if ok else (80, 200, 255), 2)
        cells.append(c)
    if not cells: return None
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    cw = 2 * W + 6; rh = [max(c.shape[0] for c in r) for r in rows]
    S = np.full((sum(rh) + 8 * len(rows), cols * (cw + 8), 3), 15, np.uint8); y = 0
    for r, h in zip(rows, rh):
        for i, c in enumerate(r): S[y:y + c.shape[0], i * (cw + 8):i * (cw + 8) + cw] = c
        y += h + 8
    cv2.imwrite(out, S, [cv2.IMWRITE_PNG_COMPRESSION, 6] if out.endswith(".png") else [cv2.IMWRITE_JPEG_QUALITY, 85])
    return out


if __name__ == "__main__":
    a = sys.argv[1:]; out = None; keys = None; cols = 6
    if "-o" in a: i = a.index("-o"); out = a[i + 1]; del a[i:i + 2]
    if "--holes" in a: i = a.index("--holes"); keys = set(a[i + 1].split(",")); del a[i:i + 2]
    if "--cols" in a: i = a.index("--cols"); cols = int(a[i + 1]); del a[i:i + 2]
    short = a[0]
    print(sheet(short, out or f"/tmp/{short}_sheet.png", keys, cols))
