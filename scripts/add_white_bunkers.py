"""補上空拍輪廓漏掉的白色沙坑（只加，不改其他層）。

build_aerial_course.py 認沙坑的條件有一條「紅比藍多 20 以上」（區分枯黃的草），很白的沙坑（例如揚昇第 17 洞球道中間那兩個，RGB 約 246,240,228）因此漏掉，
桿弟就不知道那裡有沙坑，落點圈會放在上面（使用者 2026-12-16）。這支程式用每一洞存好的空拍照片（data/photos/<cid>_<洞>.jpg，網頁上看到的就是這張），
找「很亮、幾乎沒有顏色」的一小塊（大小像沙坑、不細長、四周是草），在這一洞的輪廓（outline）裡面、而且還不在既有的沙坑裡，就加進 data/course_geo/<cid>.json 的 sand。
重跑 build_aerial_course.py 會覆寫整個輪廓（而且照片重新下載過，結果和現在的不一樣），所以不重跑，只補沙坑。

用法：python3 scripts/add_white_bunkers.py 032556 [--dry]　（補完用 build_report.py 重建，再逐洞看過）
"""
import json, math, os, sys
import numpy as np
import cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def inside(p, poly):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
    return c


def main():
    cid = sys.argv[1]; dry = "--dry" in sys.argv
    gp = os.path.join(ROOT, "data/course_geo", f"{cid}.json"); G = json.load(open(gp))
    PV = {str(h["h"]): h for h in json.load(open(os.path.join(ROOT, "data/course_preview", f"{cid}.json"), encoding="utf-8"))["holes"]}
    PH = json.load(open(os.path.join(ROOT, "data/photos/index.json")))
    tot = 0
    for hn, geo in G["holes"].items():
        P = PH.get(f"{cid}_{hn}"); H = PV.get(hn); fp = os.path.join(ROOT, "data/photos", f"{cid}_{hn}.jpg")
        if not P or not H or not os.path.exists(fp): continue
        img = np.asarray(Image.open(fp).convert("RGB")); Hh, W = img.shape[:2]; n = 2 ** P["z"]; g = H["ll"]; k = H["k"]
        def to_frame(u, v):                                          # 照片像素 → 經緯度 → 這一洞的圖框
            tx = P["ax"] + u / W * P["nx"]; ty = P["ay"] + v / Hh * P["ny"]
            lon = tx / n * 360 - 180; lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty / n))))
            dx, dy = lon - g[1], lat - g[0]; return [g[2] * dx + g[3] * dy + g[4], g[5] * dx + g[6] * dy + g[7]]
        a, b = to_frame(0, 0), to_frame(1, 0); ypp = math.hypot(b[0] - a[0], b[1] - a[1]) * k          # 照片一個像素幾碼
        hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV); V, Sat = hsv[..., 2].astype(int), hsv[..., 1].astype(int)
        m = ((V > 205) & (Sat < 45)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        outl = geo.get("outline") or []; sand = geo.setdefault("sand", []); add = []
        for c in cs:
            area = cv2.contourArea(c) * ypp * ypp; x, y, w, h = cv2.boundingRect(c)
            if area < 15 or max(w, h) * ypp > 45 or cv2.contourArea(c) < 0.4 * w * h: continue          # 太小、太長（車道）、太細
            mk = np.zeros(m.shape, np.uint8); cv2.drawContours(mk, [c], -1, 1, -1); ring = (cv2.dilate(mk, np.ones((11, 11), np.uint8)) > 0) & (mk == 0)
            Hu = hsv[..., 0].astype(int) * 2
            if ring.sum() and ((Hu >= 35) & (Hu <= 150) & (Sat >= 18) & (V < 200))[ring].mean() < 0.5: continue        # 四周不是草（會館、屋頂、停車場）：草的色相 35–150°
            c = cv2.approxPolyDP(c, 1.2, True)
            if len(c) < 3: continue
            poly = [[round(v, 1) for v in to_frame(float(p[0][0]), float(p[0][1]))] for p in c]
            cx = sum(q[0] for q in poly) / len(poly); cy = sum(q[1] for q in poly) / len(poly)
            if not any(inside((cx, cy), o) for o in outl if len(o) > 2): continue                       # 不在這一洞的輪廓裡（房子、別洞）
            if any(inside((cx, cy), s) for s in sand if len(s) > 2): continue                          # 已經有了
            add.append([[round(q[0]), round(q[1])] for q in poly])
        if add: print(hn, "補", len(add), "個沙坑", [round(cv2.contourArea(np.array(a, np.float32)) * k * k) for a in add], "平方碼")
        tot += len(add); sand += add
    print("總共補", tot, "個")
    if not dry: json.dump(G, open(gp, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
