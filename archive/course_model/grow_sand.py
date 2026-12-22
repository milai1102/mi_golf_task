"""空拍上的沙坑畫得比真的小、有的整個沒畫（揚昇，2026-12-20）：add_white_bunkers／holegeo 只抓很亮的核心（V>205），陰影邊、沙色偏暗的漏掉，
一個沙坑常被拆成碎片，偏暗的整個不見。這支程式用每一洞的空拍照片（data/photos/<cid>_<洞>.jpg）重新量 sand 行：
  像沙的像素（V>140、低飽和、不是草的色相）連成一塊 → 中心在這一洞 outline 裡、四周是草、附近沒有屋頂色、不是細長（車道）→
  有原本的沙坑多邊形的，換成這一塊（只准長在原本往外 10 碼內、不超過 6 倍面積，碎片併成一塊）；沒有的、而且 ≥ 48 平方碼（約 40 平方公尺），新增。
原本沒碰到任何一塊的沙坑照舊留著。只改 data/course_model/<簡稱>.txt 的 sand 行，重跑要先 git checkout 那個檔（不是冪等的）。
最後再整塊往外加 MARGIN 碼（量到的是沙色的核心，唇和草邊不能打、看起來也算沙坑），而且不蓋到果嶺。
用法：python3 archive/course_model/grow_sand.py 揚昇 032556 [--dry]
"""
import json, math, os, re, sys
import numpy as np, cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); GROW, MAXX, MINNEW = 10.0, 6.0, 48.0
MARGIN = 1.2   # 沙坑看到的邊緣（唇、草邊）不能打：量到的沙色區塊再往外加這麼多碼（2026-12-20 使用者：描外側、再多一些）


def main():
    short, cid = sys.argv[1], sys.argv[2]; dry = "--dry" in sys.argv
    PH = json.load(open(os.path.join(ROOT, "data/photos/index.json")))
    path = os.path.join(ROOT, "data/course_model", short + ".txt"); lines = open(path, encoding="utf-8").read().split("\n")
    blocks = {}; cur = 0
    for i, l in enumerate(lines):
        m = re.match(r"hole (\d+)", l)
        if m: cur = int(m.group(1))
        b = blocks.setdefault(cur, {"sand": [], "outline": [], "green": []})
        for key in ("sand", "outline", "green"):
            if l.startswith(key + " |"): b[key].append(i)
    new_lines = {}; stats = [0, 0, 0]
    for hn, b in blocks.items():
        k = f"{cid}_{hn}"
        if hn == 0 or k not in PH or not b["outline"]: continue
        P = PH[k]; im = np.asarray(Image.open(os.path.join(ROOT, "data/photos", k + ".jpg")).convert("RGB")); H, W = im.shape[:2]; n = 2 ** P["z"]
        hsv = cv2.cvtColor(im, cv2.COLOR_RGB2HSV); V, S, Hu = hsv[..., 2].astype(int), hsv[..., 1].astype(int), hsv[..., 0].astype(int) * 2
        mk = ((V > 140) & (S < 100) & ~((Hu >= 60) & (Hu <= 170) & (S > 35))).astype(np.uint8)
        mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        grass = ((Hu >= 20) & (Hu <= 170) & (S >= 12) & (V < 205)); roof = (((Hu < 25) | (Hu > 340)) & (S > 100) & (V > 120)).astype(np.uint8)
        def px(la, lo):
            tx = (lo + 180) / 360 * n; ty = (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n
            return ((tx - P["ax"]) / P["nx"] * W, (ty - P["ay"]) / P["ny"] * H)
        def ll(u, v):
            tx = P["ax"] + u / W * P["nx"]; ty = P["ay"] + v / H * P["ny"]
            return (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty / n)))), tx / n * 360 - 180)
        a0, b0 = ll(0, 0), ll(1, 0); ypp = math.hypot((b0[1] - a0[1]) * 111320 * math.cos(math.radians(a0[0])), (b0[0] - a0[0]) * 110574) * 1.0936; sq = ypp * ypp
        outs = []
        for i in b["outline"]:
            pts = [tuple(map(float, p.split(","))) for p in lines[i].split("|")[1].split()]; outs.append(np.array([px(*p) for p in pts], np.float32))
        old = []
        for i in b["sand"]:
            pts = [tuple(map(float, p.split(","))) for p in lines[i].split("|")[1].split()]; old.append((i, np.array([px(*p) for p in pts], np.float32)))
        gmask = np.zeros(mk.shape, np.uint8)
        for i in b["green"]:
            pts = [tuple(map(float, p.split(","))) for p in lines[i].split("|")[1].split()]; cv2.fillPoly(gmask, [np.round(np.array([px(*p) for p in pts], np.float32)).astype(np.int32)], 1)
        mr = max(1, int(round(MARGIN / ypp))); mker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * mr + 1, 2 * mr + 1))
        omask = [np.zeros(mk.shape, np.uint8) for _ in old]
        for (i, pp), m in zip(old, omask): cv2.fillPoly(m, [np.round(pp).astype(np.int32)], 1)
        nl, lab = cv2.connectedComponents(mk); used = set(); add = []
        r = max(2, int(round(GROW / ypp)))
        for c in range(1, nl):
            comp = (lab == c).astype(np.uint8); ar = comp.sum() * sq
            if ar < 15 or ar > 1500: continue
            x, y, w, h = cv2.boundingRect(comp)
            if max(w, h) * ypp > 60 or ar / (w * h * sq) < 0.35: continue
            ys, xs = np.nonzero(comp); cx, cy = float(xs.mean()), float(ys.mean())
            if not any(cv2.pointPolygonTest(o, (cx, cy), False) >= 0 for o in outs): continue
            ring = (cv2.dilate(comp, np.ones((13, 13), np.uint8)) > 0) & (comp == 0)
            if ring.sum() and (grass[ring].mean() < 0.45 or roof[ring].mean() > 0.04): continue
            touch = [j for j, m in enumerate(omask) if (m & comp).any()]
            if touch:
                u = np.zeros(mk.shape, np.uint8)
                for j in touch: u |= omask[j]
                limit = cv2.dilate(u, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
                g = comp & limit
                if g.sum() > MAXX * u.sum(): g = comp & cv2.dilate(u, np.ones((5, 5), np.uint8))
                g |= u; used.update(touch); stats[0] += 1
            else:
                if ar < MINNEW: continue
                g = comp; stats[1] += 1
            g = cv2.dilate(g, mker) & (1 - gmask)
            cs, _ = cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not cs: continue
            ct = max(cs, key=cv2.contourArea); ct = cv2.approxPolyDP(ct, 1.0, True)
            if len(ct) < 3: continue
            add.append(" ".join("%.6f,%.6f" % ll(float(q[0][0]), float(q[0][1])) for q in ct))
        keep = [lines[i] for j, (i, _) in enumerate(old) if j not in used]; stats[2] += len(keep)
        src = " | aerial_auto low"
        sandl = keep + ["sand | " + p + src for p in add]
        first = b["sand"][0] if b["sand"] else b["outline"][-1] + 1
        if not sandl: continue
        for i in b["sand"]: new_lines[i] = None
        new_lines[first] = "\n".join(sandl)
        if not b["sand"] and sandl: new_lines[first] = "\n".join(sandl) + "\n" + lines[first]
    out = []
    for i, l in enumerate(lines):
        if i in new_lines:
            if new_lines[i] is not None: out.append(new_lines[i])
        else: out.append(l)
    print("換成長大的", stats[0], "新增", stats[1], "沒碰到而留著", stats[2])
    if not dry: open(path, "w", encoding="utf-8").write("\n".join(out))


main()
