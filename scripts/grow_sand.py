"""揚昇沙坑畫得比空拍小：add_white_bunkers／holegeo 只抓「很亮」的核心（V>205），陰影邊、沙色偏暗的那圈都漏掉，量到多邊形平均只有空拍沙坑的 57%。
這支程式用每一洞的空拍照片（data/photos/<cid>_<洞>.jpg），把每個既有沙坑多邊形往外長到「像沙的像素」（V>150、飽和度低、不是草的色相），
但只准長在原多邊形往外 GROW 碼以內，所以不會漏到球道、車道、房子。只改 data/course_model/<簡稱>.txt 的 sand 行。
用法：python3 scripts/grow_sand.py 揚昇 032556 [--dry]
"""
import json, math, os, re, sys
import numpy as np, cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GROW = 3.0


def main():
    short, cid = sys.argv[1], sys.argv[2]; dry = "--dry" in sys.argv
    PH = json.load(open(os.path.join(ROOT, "data/photos/index.json")))
    path = os.path.join(ROOT, "data/course_model", short + ".txt"); lines = open(path, encoding="utf-8").read().split("\n")
    cur = 0; imgs = {}; out = []; ra = []
    for l in lines:
        m = re.match(r"hole (\d+)", l)
        if m: cur = int(m.group(1))
        if not l.startswith("sand |") or f"{cid}_{cur}" not in PH: out.append(l); continue
        k = f"{cid}_{cur}"; P = PH[k]
        if k not in imgs:
            im = np.asarray(Image.open(os.path.join(ROOT, "data/photos", k + ".jpg")).convert("RGB")); hsv = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
            V, S, Hu = hsv[..., 2].astype(int), hsv[..., 1].astype(int), hsv[..., 0].astype(int) * 2
            mk = ((V > 150) & (S < 90) & ~((Hu >= 60) & (Hu <= 170) & (S > 35))).astype(np.uint8)
            mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            imgs[k] = (mk, im.shape[1], im.shape[0])
        mk, W, H = imgs[k]; n = 2 ** P["z"]; fields = l.split("|"); pts = [tuple(map(float, p.split(","))) for p in fields[1].split()]
        def px(la, lo):
            tx = (lo + 180) / 360 * n; ty = (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n
            return ((tx - P["ax"]) / P["nx"] * W, (ty - P["ay"]) / P["ny"] * H)
        def ll(u, v):
            tx = P["ax"] + u / W * P["nx"]; ty = P["ay"] + v / H * P["ny"]
            return (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty / n)))), tx / n * 360 - 180)
        pp = np.array([px(*p) for p in pts], np.float32)
        a, b = ll(0, 0), ll(1, 0); ypp = math.hypot((b[1] - a[1]) * 111320 * math.cos(math.radians(a[0])), (b[0] - a[0]) * 110574) * 1.0936
        r = max(2, int(round(GROW / ypp)))
        old = np.zeros(mk.shape, np.uint8); cv2.fillPoly(old, [np.round(pp).astype(np.int32)], 1)
        near = cv2.dilate(old, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
        cand = (mk & near) | old; cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        cs, _ = cv2.findContours(cand, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cx, cy = pp.mean(0)
        best = None
        for c in cs:
            if cv2.pointPolygonTest(c, (float(cx), float(cy)), False) >= 0 or any(cv2.pointPolygonTest(c, (float(q[0]), float(q[1])), False) >= 0 for q in pp): best = c if best is None or cv2.contourArea(c) > cv2.contourArea(best) else best
        if best is None: out.append(l); continue
        na = cv2.contourArea(best); oa = cv2.contourArea(pp)
        if na < oa or na > 4 * oa + 50: out.append(l); continue
        c = cv2.approxPolyDP(best, 1.0, True)
        if len(c) < 3: out.append(l); continue
        ra.append(na / max(oa, 1)); newp = " ".join("%.6f,%.6f" % ll(float(q[0][0]), float(q[0][1])) for q in c)
        out.append("|".join([fields[0], " " + newp + " "] + fields[2:]))
    print("長大的沙坑", len(ra), "面積比中位數", round(float(np.median(ra)), 2) if ra else 0)
    if not dry: open(path, "w", encoding="utf-8").write("\n".join(out))


main()
