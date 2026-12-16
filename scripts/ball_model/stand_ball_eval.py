"""找球的方法打分數（答案：data/swing/truth/stand_ball.json，逐張看站穩那一格和擊球後 1 秒標的）。

三個比例（使用者 2026-12-14 晚上）：框中（離球 < 0.08 個站姿高度，準星圈圈得到）、框中＋附近（< 0.15）、離譜（> 0.25）。
用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_eval.py [--sheet 輸出資料夾]
"""
import glob, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import stand_ball_score as S

IN, NEAR, FAR = 0.08, 0.15, 0.25
# 雙手推球的位置（以腳為原點、站姿高度為單位；x 往雙手那一側為正）：用 119 桿的答案配的直線
PRIOR = dict(ax=(1.96, -1.32, -0.45), ay=(-0.47, 0.98, 0.49))


def prior(m):
    h, s = m["h"], m["side"]
    hx, hy = (m["hands"][0] - m["feet"][0]) * s / h, (m["hands"][1] - m["feet"][1]) / h
    dx = PRIOR["ax"][0] * hx + PRIOR["ax"][1] * hy + PRIOR["ax"][2]
    dy = PRIOR["ay"][0] * hx + PRIOR["ay"][1] * hy + PRIOR["ay"][2]
    return [m["feet"][0] + s * dx * h, m["feet"][1] + dy * h]


def blobs(d, thr=18, gmin=110):
    m = d["meta"]; h = m["h"]; db = h * 0.029
    g = cv2.cvtColor(d["addr"], cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = max(5, int(db * 4) | 1)
    person = cv2.dilate((d["m_addr"].astype(np.float32) > 0.3).astype(np.uint8), np.ones((max(3, int(db * 0.6)),) * 2, np.uint8)) > 0
    on = (g - cv2.blur(g, (k, k)) > thr) & (g > gmin) & ~person
    cs = S.comps(on, db * 0.45, db * 1.8)
    out = []
    for c in cs:
        sel = c["lab"] == c["i"]
        out.append(dict(x=c["x"] + m["x0"], y=c["y"] + m["y0"], d=c["d"], a=c["a"], g=float(g[sel].mean())))
    return out


def dog_blobs(d):
    """多種大小的亮小圓點（球的半徑約站姿高度的 1%–1.8%）：中心比周圍一圈亮多少"""
    m = d["meta"]; h = m["h"]
    g = cv2.cvtColor(d["addr"], cv2.COLOR_BGR2GRAY).astype(np.float32)
    sat = cv2.cvtColor(d["addr"], cv2.COLOR_BGR2HSV)[..., 1].astype(np.float32)
    person = cv2.dilate((d["m_addr"].astype(np.float32) > 0.3).astype(np.uint8), np.ones((max(3, int(h * 0.01)),) * 2, np.uint8)) > 0
    out = []
    for r in (0.009 * h, 0.012 * h, 0.016 * h):
        r = max(1.5, r)
        c = cv2.GaussianBlur(g, (0, 0), r * 0.6)
        ring = cv2.GaussianBlur(g, (0, 0), r * 2.0)
        v = c - ring
        mx = cv2.dilate(v, np.ones((int(r * 3) | 1,) * 2, np.uint8))
        sc = cv2.GaussianBlur(sat, (0, 0), r * 0.6)
        ys, xs = np.where((v == mx) & (v > 10) & ~person & (c > 90))
        for y, x in zip(ys, xs):
            out.append(dict(x=float(x) + m["x0"], y=float(y) + m["y0"], v=float(v[y, x]), r=r, g=float(c[y, x]), s=float(sc[y, x])))
    return out


LAB = {"lab": (0.1, 0.2, 40, 0.1), "lab2": (0.12, 0.22, 40, 0.08), "lab3": (0.1, 0.2, 30, 0.1), "lab4": (0.12, 0.22, 50, 0.1)}
DOG = {"dog": (0.07, 0.15, 0, 0.15), "dogw": (0.07, 0.15, 110, 0.1), "dogw2": (0.1, 0.2, 110, 0.1), "dogw3": (0.12, 0.22, 110, 0.08), "dogw4": (0.1, 0.2, 90, 0.08)}


def lab_blobs(d):
    """不看顏色的小圓點：中心和周圍一圈的 Lab 色差（白球、橘球都算；使用者 2026-12-14：高雄練習場有橘色的球），中心要比周圍亮"""
    m = d["meta"]; h = m["h"]
    lab = cv2.cvtColor(d["addr"], cv2.COLOR_BGR2LAB).astype(np.float32)
    lab[..., 0] *= 100 / 255; lab[..., 1:] -= 128
    person = cv2.dilate((d["m_addr"].astype(np.float32) > 0.3).astype(np.uint8), np.ones((max(3, int(h * 0.01)),) * 2, np.uint8)) > 0
    out = []
    for r in (0.009 * h, 0.012 * h, 0.016 * h):
        r = max(1.5, r)
        c = cv2.GaussianBlur(lab, (0, 0), r * 0.6); ring = cv2.GaussianBlur(lab, (0, 0), r * 2.0)
        dl = c[..., 0] - ring[..., 0]
        v = np.sqrt(((c - ring) ** 2).sum(-1)) * (dl > 3)
        mx = cv2.dilate(v, np.ones((int(r * 3) | 1,) * 2, np.uint8))
        ys, xs = np.where((v == mx) & (v > 6) & ~person)
        for y, x in zip(ys, xs):
            out.append(dict(x=float(x) + m["x0"], y=float(y) + m["y0"], v=float(v[y, x]), r=r))
    return out


def rgb2lab(im):
    """和網頁 stand.js 同一個公式（sRGB → XYZ D65 → Lab）"""
    c = im[..., ::-1].astype(np.float32) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    X = (c[..., 0] * 0.4124 + c[..., 1] * 0.3576 + c[..., 2] * 0.1805) / 0.95047
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    Z = (c[..., 0] * 0.0193 + c[..., 1] * 0.1192 + c[..., 2] * 0.9505) / 1.08883
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    fx, fy, fz = f(X), f(Y), f(Z)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def web_crop(d, P):
    """網頁 findBall 的裁切：推的位置附近 rmax 個站姿高度、縮到球約 12 像素；回傳 (圖, 人的遮罩, 推的位置, 站姿高度, 換回原圖的函式)"""
    m = d["meta"]; h = m["h"]; p = prior(m)
    k = min(1.0, 12 / (0.029 * h)); R = P["rmax"] * h
    xa, ya = int(max(0, p[0] - R - m["x0"])), int(max(0, p[1] - R - m["y0"]))
    im = d["addr"]; xb, yb = int(min(im.shape[1], p[0] + R - m["x0"])), int(min(im.shape[0], p[1] + R - m["y0"]))
    if xb - xa < 8 or yb - ya < 8:
        return None
    cr = cv2.resize(im[ya:yb, xa:xb], None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    pm = cv2.resize(d["m_addr"].astype(np.float32)[ya:yb, xa:xb], (cr.shape[1], cr.shape[0])) > 0.3
    back = lambda x, y: [x / k + xa + m["x0"], y / k + ya + m["y0"]]
    return cr, pm, ((p[0] - m["x0"] - xa) * k, (p[1] - m["y0"] - ya) * k), h * k, back


def web_pick(d, P=None, ret_xy=False):
    """網頁 stand.js ballPick 的離線版（逐步一樣，tests/stand_ball.js 逐張比對）：三種大小各算「中心方框平均」和「外圈方框平均」的 Lab 色差（中心要比外圈亮），
    iso：和 8 個方向的旁邊都要有色差（圓的才算）；乘上離推的位置近不近，取最高的那一點；不夠明顯就用推的"""
    P = P or WEB
    m = d["meta"]; p = prior(m)
    c0 = web_crop(d, P)
    if c0 is None:
        return p
    cr, pm, (px, py), Hk, back = c0
    mk = cv2.dilate(pm.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    L = rgb2lab(cr); H, W = L.shape[:2]
    yy, xx = np.mgrid[:H, :W]
    dd = np.hypot(xx - px, yy - py) / Hk
    wpos = np.exp(-0.5 * (dd / P["sig"]) ** 2) * (dd < P["rmax"]) * ~mk
    best = np.zeros((H, W), np.float32)
    for r in (3.7, 5.0, 6.6):
        a, b = max(1, round(0.6 * r)), round(2 * r)
        c = cv2.blur(L, (2 * a + 1, 2 * a + 1), borderType=cv2.BORDER_REPLICATE); o = cv2.blur(L, (2 * b + 1, 2 * b + 1), borderType=cv2.BORDER_REPLICATE)
        v = np.sqrt(((c - o) ** 2).sum(-1)) * (c[..., 0] - o[..., 0] > 3)
        if P.get("iso"):
            # 圓的才算：中心和 8 個方向、離 2r 的旁邊都要有色差（桿身、桿頭邊、墊子邊順著線的方向顏色一樣），取最小的
            pad = np.pad(c, ((b, b), (b, b), (0, 0)), mode="edge")
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                f = 1.414 if dx and dy else 1
                ox, oy = round(dx * b / f), round(dy * b / f)
                sd = pad[b + oy:b + oy + H, b + ox:b + ox + W]
                v = np.minimum(v, np.sqrt(((c - sd) ** 2).sum(-1)) * (c[..., 0] - sd[..., 0] > 0))
        if P.get("cpen"):
            # 白的優先：顏色越鮮豔打越多折（橘色的球座、球桿的握把；橘色的球附近沒有白點時照樣選得到）
            v = v * (1 - P["cpen"] * np.minimum(1, np.hypot(c[..., 1], c[..., 2]) / 40))
        best = np.maximum(best, np.minimum(v, P["vmax"]) / P["vmax"])
    w = best * wpos
    i = int(np.argmax(w)); y, x = divmod(i, W)
    if ret_xy:
        return x, y, float(w[y, x])
    if w[y, x] < P["wmin"]:
        return p
    return back(x, y)


WEBV = {"web_a": {}, "web_b": dict(sig=0.12, rmax=0.22, wmin=0.08), "web_c": dict(vmax=30), "web_d": dict(vmax=50), "web_e": dict(sig=0.08, rmax=0.18), "iso_a": dict(sig=0.08, rmax=0.18, iso=1, vmax=25), "iso_b": dict(sig=0.08, rmax=0.18, iso=1, vmax=15, wmin=0.15), "iso_c": dict(sig=0.12, rmax=0.26, iso=1, vmax=20), "iso_d": dict(sig=0.15, rmax=0.3, iso=1, vmax=20, wmin=0.2), "iso_c3": dict(sig=0.08, rmax=0.18, iso=1, vmax=25, cpen=0.3), "iso_c5": dict(sig=0.08, rmax=0.18, iso=1, vmax=25, cpen=0.5), "iso_c7": dict(sig=0.08, rmax=0.18, iso=1, vmax=25, cpen=0.7), "iso_e": dict(sig=0.1, rmax=0.22, iso=1, vmax=20)}
WEB = dict(sig=0.08, rmax=0.18, vmax=25, wmin=0.1, iso=1, cpen=0.5)  # 網頁用的（iso_c5）


def method(d, name):
    m = d["meta"]; h = m["h"]
    if name == "web":  # 網頁 v229：身高比例推（0.52）、0.2 個身高內最近的白點
        p = m["pred"]
        R = 0.2
    elif name.startswith("dog"):
        p = prior(m)
        cs = dog_blobs(d)
        sig, rmax, sm, wmin = DOG.get(name, DOG["dog"])
        best, bw = None, 0
        for c in cs:
            dd = np.hypot(c["x"] - p[0], c["y"] - p[1]) / h
            if dd > rmax:
                continue
            white = max(0.0, 1 - c["s"] / sm) if sm else 1.0
            w = min(c["v"], 60) / 60 * white * np.exp(-0.5 * (dd / sig) ** 2)
            if w > bw:
                best, bw = [c["x"], c["y"]], w
        return best if best and bw > wmin else p
    elif name.startswith(("web_", "iso_")):
        return web_pick(d, dict(WEB, **WEBV[name]))
    elif name.startswith("lab"):
        p = prior(m)
        sig, rmax, vmax, wmin = LAB[name]
        best, bw = None, 0
        for c in lab_blobs(d):
            dd = np.hypot(c["x"] - p[0], c["y"] - p[1]) / h
            if dd > rmax:
                continue
            w = min(c["v"], vmax) / vmax * np.exp(-0.5 * (dd / sig) ** 2)
            if w > bw:
                best, bw = [c["x"], c["y"]], w
        return best if best and bw > wmin else p
    else:
        p = prior(m)
        R = {"prior": 0, "snap10": 0.10, "snap15": 0.15, "snap20": 0.2}[name]
    if R == 0:
        return p
    cs = blobs(d)
    best = None
    for c in cs:
        dd = np.hypot(c["x"] - p[0], c["y"] - p[1]) / h
        if dd < R and (best is None or dd < best[0]):
            best = (dd, [c["x"], c["y"]])
    return best[1] if best else p


ORANGE = "--orange" in sys.argv


def orange(d, b):
    """把答案的那顆球染成橘色（練習場的橘球，沒有實拍影片時先這樣測）：球附近比周圍亮的像素換成同亮度的橘色"""
    d = dict(d); m = d["meta"]; im = d["addr"].copy(); h = m["h"]
    x, y = int(b[0] - m["x0"]), int(b[1] - m["y0"]); R = max(3, int(0.022 * h))
    a = im[max(0, y - R):y + R + 1, max(0, x - R):x + R + 1].astype(np.float32)
    g = a.mean(-1); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    cy, cx = y - max(0, y - R), x - max(0, x - R)
    sel = (g > np.median(g) + 15) & (np.hypot(yy - cy, xx - cx) <= R)
    o = np.array([30, 140, 255], np.float32)
    a[sel] = (g[sel, None] / 255.0) * o * 1.1
    im[max(0, y - R):y + R + 1, max(0, x - R):x + R + 1] = np.clip(a, 0, 255).astype(np.uint8)
    d["addr"] = im
    return d


if __name__ == "__main__":
    T = json.load(open(os.path.join(S.SW, "truth/stand_ball.json")))
    files = {}
    for f in glob.glob(os.path.join(S.CACHE, "*.npz")):
        d = S.load(f); m = d["meta"]
        files["%s@%.2f" % (m["key"], m["hit"])] = f
    meths = [a for a in sys.argv[1:] if not a.startswith("--")] or ["web", "prior", "snap10", "snap15", "snap20"]
    res = {k: [] for k in meths}
    for key, v in T.items():
        if not v["ball"] or key not in files:
            continue
        d = S.load(files[key]); m = d["meta"]
        if ORANGE:
            d = orange(d, v["ball"])
        for k in meths:
            p = method(d, k)
            res[k].append((v["club"], np.hypot(p[0] - v["ball"][0], p[1] - v["ball"][1]) / m["h"], key, p))
    clubs = ["chip", "driver", "hybrid", "iron", "mixed"]
    for k in meths:
        print(f"\n方法 {k}")
        print("%-8s %4s %8s %10s %8s" % ("球桿", "桿數", "框中", "框中+附近", "離譜"))
        for c in clubs + ["全部"]:
            e = np.array([r[1] for r in res[k] if c == "全部" or r[0] == c])
            if not len(e):
                continue
            print("%-8s %4d %7.0f%% %9.0f%% %7.0f%%" % (c, len(e), 100 * (e < IN).mean(), 100 * (e < NEAR).mean(), 100 * (e > FAR).mean()))
    json.dump({k: [(r[0], float(r[1]), r[2], [float(x) for x in r[3]]) for r in v] for k, v in res.items()}, open("/tmp/claude-1000/s/615759254435/scratchpad/eval_res.json", "w"))
