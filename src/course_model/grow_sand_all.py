"""全台沙坑描外側（2026-12-20，接 grow_sand.py）：不靠每洞的照片，直接用 data/aerial_local/<簡稱>/tiles/18 的圖磚拼一張整座球場的圖，
量沙色區塊（V>140、低飽和、不是草的色相），把 data/course_model/<簡稱>.txt 的 sand 行換成區塊的外側（再外擴 MARGIN 碼、不蓋果嶺）。
和 grow_sand.py 的差別：
  - 細長條濾除：區塊先做「開運算」（切掉窄於約 4 碼的連接，球車道、小徑黏在沙坑邊上的細條），新增的沙坑再要求
    最小外接矩形長寬比 <= 4、短邊 >= 4 碼、實心度 >= 0.7、四周是草、沒有屋頂色，而且在果嶺 40 碼內或路線 25 碼內；
  - 原本的沙坑和區塊重疊 >= 15% 才算碰到；一群碰到的區塊和沙坑併成一塊（不重複畫）；
  - 沒碰到區塊的舊沙坑照舊留著。
用法：
  python3 src/course_model/grow_sand_all.py measure 簡稱 [json輸出]      只量「我們的面積 / 空拍沙色區塊(含1像素唇)的面積」
  python3 src/course_model/grow_sand_all.py grow 簡稱 [--dry]             改寫 sand 行（不是冪等的，重跑前先 git checkout 那個檔）
"""
import json, math, os, re, sys
import numpy as np, cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AER = os.environ.get("AERIAL_LOCAL", "/home/milai/mi_golf_task/data/aerial_local")
Z = 18; MARGIN = 1.2; GROW = 10.0; MAXX = 6.0; MINNEW = 48.0; TOUCH = 0.15
LOCD = 30      # 比周圍（約 50 碼的中位數）亮多少才算沙：霧濛濛的空拍整片草都 V>140
OPEN_YD = 2.0   # 開運算的半徑（碼）：窄於約 4 碼的連接切掉
NEAR_GREEN = 40.0; NEAR_ROUTE = 25.0; MAX_ASPECT = 4.0; MIN_SIDE = 5.0; MIN_SOLID = 0.7


def mosaic(short):
    base = os.path.join(AER, short, "tiles", str(Z))
    xs = sorted(int(x) for x in os.listdir(base)); x0, x1 = xs[0], xs[-1]
    ys = [int(f[:-4]) for x in xs for f in os.listdir(os.path.join(base, str(x)))]; y0, y1 = min(ys), max(ys)
    W, H = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
    im = np.zeros((H, W, 3), np.uint8)
    for x in xs:
        for f in os.listdir(os.path.join(base, str(x))):
            y = int(f[:-4]); t = np.asarray(Image.open(os.path.join(base, str(x), f)).convert("RGB"))
            im[(y - y0) * 256:(y - y0) * 256 + 256, (x - x0) * 256:(x - x0) * 256 + 256] = t[:256, :256]
    return im, x0, y0


def parse(path):
    lines = open(path, encoding="utf-8").read().split("\n"); blocks = []; cur = None
    for i, l in enumerate(lines):
        if l.startswith("hole "):
            cur = {"hdr": i, "sand": [], "outline": [], "green": [], "route": [], "fairway": []}; blocks.append(cur)
        elif cur is not None:
            for k in ("sand", "outline", "green", "route", "fairway"):
                if re.match(k + r"\b[^|]*\|", l): cur[k].append(i)
    return lines, blocks


def pts_of(line):
    return [tuple(map(float, p.split(","))) for p in line.split("|")[1].split()]


class Ctx:
    def __init__(self, short):
        self.short = short
        self.im, self.x0, self.y0 = mosaic(short); self.H, self.W = self.im.shape[:2]; self.n = 2 ** Z
        hsv = cv2.cvtColor(self.im, cv2.COLOR_RGB2HSV); V, S, Hu = hsv[..., 2].astype(np.int16), hsv[..., 1].astype(np.int16), hsv[..., 0].astype(np.int16) * 2
        small = cv2.resize(hsv[..., 2], (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA); loc = cv2.resize(cv2.medianBlur(small, 21), (self.W, self.H)).astype(np.int16)
        mk = ((V > np.maximum(140, loc + LOCD)) & (S < 100) & ~((Hu >= 60) & (Hu <= 170) & (S > 35))).astype(np.uint8)
        mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); self.mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        self.sat = S; self.hue = Hu
        self.grass = ((Hu >= 20) & (Hu <= 170) & (S >= 12) & (V < 205)); self.roof = (((Hu < 25) | (Hu > 340)) & (S > 100) & (V > 120)).astype(np.uint8)
        self.nl, self.lab, self.stats, _ = cv2.connectedComponentsWithStats(self.mk)
        self.lat0 = self.ll(self.W / 2, self.H / 2)[0]
        self.ypp = 156543.03392 * math.cos(math.radians(self.lat0)) / 2 ** Z * 1.0936; self.sq = self.ypp ** 2

    def px(self, la, lo):
        tx = (lo + 180) / 360 * self.n; ty = (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * self.n
        return ((tx - self.x0) * 256, (ty - self.y0) * 256)

    def ll(self, u, v):
        tx = self.x0 + u / 256; ty = self.y0 + v / 256
        return (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty / self.n)))), tx / self.n * 360 - 180)

    def poly(self, line):
        return np.array([self.px(*p) for p in pts_of(line)], np.float32)

    def valid(self, c):
        x, y, w, h, a = self.stats[c]; ar = a * self.sq
        if ar < 15 or ar > 1500: return False
        return not (max(w, h) * self.ypp > 60 or ar / (w * h * self.sq) < 0.35)


def old_overlaps(ctx, pp):
    """舊沙坑 pp(像素多邊形) 碰到的有效區塊 {編號: 重疊像素}；回傳 (box, mask, {c: n})"""
    x, y, w, h = cv2.boundingRect(np.round(pp).astype(np.int32)); pad = 2
    x0, y0 = max(0, x - pad), max(0, y - pad); x1, y1 = min(ctx.W, x + w + pad + 1), min(ctx.H, y + h + pad + 1)
    m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [np.round(pp - [x0, y0]).astype(np.int32)], 1)
    ids = ctx.lab[y0:y1, x0:x1][m > 0]; ids = ids[ids > 0]
    cnt = np.bincount(ids) if len(ids) else []
    return (x0, y0, x1, y1), m, {int(c): int(k) for c, k in enumerate(cnt) if k and ctx.valid(c)}


def measure(ctx, lines, blocks):
    """每一群（沙坑多邊形和它們碰到的區塊併成一群）：多邊形面積合計 / 區塊（外擴 1 像素）面積合計。"""
    polys = []; par = {}
    def f(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for bi, b in enumerate(blocks):
        for i in b["sand"]:
            pp = ctx.poly(lines[i]); area = cv2.contourArea(pp) * ctx.sq
            _, m, ov = old_overlaps(ctx, pp); tot = max(m.sum(), 1)
            good = [c for c, k in ov.items() if k >= TOUCH * tot]
            polys.append({"hole": bi, "line": i, "area": area, "comps": good, "cover": sum(ov.values()) / tot})
            f(("p", len(polys) - 1))
            for c in good: par[f(("p", len(polys) - 1))] = f(("c", c))
    grp = {}
    for k, p in enumerate(polys): grp.setdefault(f(("p", k)), []).append(k)
    out = []
    for r, ks in grp.items():
        comps = sorted({c for k in ks for c in polys[k]["comps"]}); area = sum(polys[k]["area"] for k in ks)
        if not comps: out.append({"hole": polys[ks[0]]["hole"], "n": len(ks), "area": area, "ratio": None, "cover": polys[ks[0]]["cover"]}); continue
        ua = 0
        for c in comps:
            x, y, w, h, a = ctx.stats[c]; X0, Y0 = max(0, x - 2), max(0, y - 2)
            sub = (ctx.lab[Y0:y + h + 2, X0:x + w + 2] == c).astype(np.uint8); ua += cv2.dilate(sub, np.ones((3, 3), np.uint8)).sum() * ctx.sq
        out.append({"hole": polys[ks[0]]["hole"], "n": len(ks), "area": area, "ratio": area / ua, "cover": min(1, polys[ks[0]]["cover"])})
    return out


def dist_maps(ctx, lines, blocks):
    gm = np.zeros((ctx.H, ctx.W), np.uint8); rm = np.zeros((ctx.H, ctx.W), np.uint8)
    for b in blocks:
        for i in b["green"]: cv2.fillPoly(gm, [np.round(ctx.poly(lines[i])).astype(np.int32)], 1)
        for i in b["route"]: cv2.polylines(rm, [np.round(ctx.poly(lines[i])).astype(np.int32)], False, 1, 1)
    dg = cv2.distanceTransform(1 - gm, cv2.DIST_L2, 3) * ctx.ypp; dr = cv2.distanceTransform(1 - rm, cv2.DIST_L2, 3) * ctx.ypp
    return gm, dg, dr


def grow(ctx, lines, blocks, allow_new=True):
    gm, dg, dr = dist_maps(ctx, lines, blocks)
    mr = max(1, int(round(MARGIN / ctx.ypp))); mker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * mr + 1, 2 * mr + 1))
    orr = max(1, int(round(OPEN_YD / ctx.ypp))); oker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * orr + 1, 2 * orr + 1))
    gr = max(2, int(round(GROW / ctx.ypp))); gker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * gr + 1, 2 * gr + 1))
    olds = []   # (hole, line, pp)
    for bi, b in enumerate(blocks):
        for i in b["sand"]: olds.append((bi, i, ctx.poly(lines[i])))
    edges = []; touched_comp = set()
    for j, (bi, i, pp) in enumerate(olds):
        _, m, ov = old_overlaps(ctx, pp); tot = m.sum()
        for c, k in ov.items():
            if k >= TOUCH * tot: edges.append((j, c)); touched_comp.add(c)
    # 群組（併查集）
    par = {}
    def f(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for j, c in edges: par[f(("o", j))] = f(("c", c))
    groups = {}
    for node in list(par):
        groups.setdefault(f(node), []).append(node)
    new_poly = []   # (hole, [ll points], kind)
    used_old = set(); stat = {"grown": 0, "new": 0, "kept": 0, "rej": {}}
    def rej(k): stat["rej"][k] = stat["rej"].get(k, 0) + 1
    for root, nodes in groups.items():
        oj = [n[1] for n in nodes if n[0] == "o"]; cc = [n[1] for n in nodes if n[0] == "c"]
        if not oj or not cc: continue
        allpp = [olds[j][2] for j in oj]
        bx = [cv2.boundingRect(np.round(p).astype(np.int32)) for p in allpp] + [tuple(ctx.stats[c][:4]) for c in cc]
        X0 = max(0, min(b[0] for b in bx) - 40); Y0 = max(0, min(b[1] for b in bx) - 40)
        X1 = min(ctx.W, max(b[0] + b[2] for b in bx) + 40); Y1 = min(ctx.H, max(b[1] + b[3] for b in bx) + 40)
        comp = np.isin(ctx.lab[Y0:Y1, X0:X1], cc).astype(np.uint8)
        u = np.zeros_like(comp)
        for p in allpp: cv2.fillPoly(u, [np.round(p - [X0, Y0]).astype(np.int32)], 1)
        limit = cv2.dilate(u, gker); g = comp & limit
        if g.sum() > MAXX * u.sum(): g = comp & cv2.dilate(u, np.ones((5, 5), np.uint8))
        g = cv2.morphologyEx(g, cv2.MORPH_OPEN, oker) | u
        # 外擴後再扣果嶺
        gg = cv2.dilate(g, mker) & (1 - gm[Y0:Y1, X0:X1])
        cs2, _ = cv2.findContours(gg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); res = []
        for ct in cs2:
            if cv2.contourArea(ct) * ctx.sq < 8: continue
            ct = cv2.approxPolyDP(ct, 1.0, True)
            if len(ct) >= 3: res.append([ctx.ll(float(q[0][0]) + X0, float(q[0][1]) + Y0) for q in ct])
        if not res: continue
        h0 = olds[oj[0]][0]
        for r in res: new_poly.append((h0, r, "grown"))
        used_old.update(oj); stat["grown"] += len(res)
    # 新增：要和這座球場「確定是沙坑」的區塊（碰到舊沙坑的）一樣亮、色相像沙（泥土、屋頂、球車道比較暗或偏黃綠）
    hsv_v = ctx.im.max(axis=2); tv = [hsv_v[ctx.lab == c].mean() for c in list(touched_comp)[:300]]
    ref_v = float(np.median(tv)) if tv else 999
    om = np.zeros((ctx.H, ctx.W), np.uint8)
    for _, _, pp in olds: cv2.fillPoly(om, [np.round(pp).astype(np.int32)], 1)
    do = cv2.distanceTransform(1 - om, cv2.DIST_L2, 3) * ctx.ypp
    # 新增
    outs = []
    for bi, b in enumerate(blocks):
        outs.append([ctx.poly(lines[i]) for i in b["outline"]])
    for c in range(1, ctx.nl):
        if not allow_new: break
        if c in touched_comp or not ctx.valid(c): continue
        x, y, w, h, a = ctx.stats[c]; pd = 12
        X0, Y0, X1, Y1 = max(0, x - pd), max(0, y - pd), min(ctx.W, x + w + pd), min(ctx.H, y + h + pd)
        comp = (ctx.lab[Y0:Y1, X0:X1] == c).astype(np.uint8)
        ys, xs = np.nonzero(comp); cx, cy = float(xs.mean()) + X0, float(ys.mean()) + Y0
        hs = [bi for bi, os_ in enumerate(outs) if any(cv2.pointPolygonTest(o, (cx, cy), False) >= 0 for o in os_)]
        if not hs: continue
        ring = (cv2.dilate(comp, np.ones((13, 13), np.uint8)) > 0) & (comp == 0)
        if ring.sum() and (ctx.grass[Y0:Y1, X0:X1][ring].mean() < 0.65 or ctx.roof[Y0:Y1, X0:X1][ring].mean() > 0.04): rej("四周不是草/屋頂"); continue
        if ctx.hue[Y0:Y1, X0:X1][comp > 0].mean() > 40: rej('色相偏黃綠'); continue
        if do[Y0:Y1, X0:X1][comp > 0].min() < 6: rej('貼著舊沙坑'); continue
        if hsv_v[Y0:Y1, X0:X1][comp > 0].mean() < 0.97 * ref_v: rej('比真的沙坑暗（泥土）'); continue
        if ctx.sat[Y0:Y1, X0:X1][comp > 0].mean() < 22: rej('太白（雲、屋頂）'); continue
        co = cv2.morphologyEx(comp, cv2.MORPH_OPEN, oker)
        n2, l2, st2, _ = cv2.connectedComponentsWithStats(co)
        for k in range(1, n2):
            part = (l2 == k).astype(np.uint8); ar = part.sum() * ctx.sq
            if ar < MINNEW: rej("太小"); continue
            ct = max(cv2.findContours(part, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], key=cv2.contourArea)
            (_, _), (rw, rh), _ = cv2.minAreaRect(ct); lo, hi = sorted((rw * ctx.ypp, rh * ctx.ypp))
            if lo < MIN_SIDE or hi / max(lo, 1e-6) > MAX_ASPECT: rej("細長"); continue
            hull = cv2.contourArea(cv2.convexHull(ct)); 
            if cv2.contourArea(ct) / max(hull, 1) < MIN_SOLID: rej("不夠實心"); continue
            pys, pxs = np.nonzero(part); gy, gx = pys + Y0, pxs + X0
            if not (dg[gy, gx].min() <= NEAR_GREEN or dr[gy, gx].min() <= NEAR_ROUTE): rej("離果嶺、路線太遠"); continue
            gg = cv2.dilate(part, mker) & (1 - gm[Y0:Y1, X0:X1])
            cs2, _ = cv2.findContours(gg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not cs2: continue
            ct = cv2.approxPolyDP(max(cs2, key=cv2.contourArea), 1.0, True)
            if len(ct) < 3: continue
            new_poly.append((hs[0], [ctx.ll(float(q[0][0]) + X0, float(q[0][1]) + Y0) for q in ct], "new")); stat["new"] += 1
    thin = 0
    for j, (bi, i, pp) in enumerate(olds):
        if j in used_old or 'garmin high' in lines[i] or cv2.contourArea(pp) * ctx.sq > 150: continue
        (_, _), (rw, rh), _ = cv2.minAreaRect(pp); lo, hi = sorted((rw * ctx.ypp, rh * ctx.ypp))
        if lo < 3.0 and hi / max(lo, 1e-6) > 4: used_old.add(j); thin += 1
    stat["thin_dropped"] = thin
    stat["kept"] = len(olds) - len(used_old)
    return new_poly, used_old, olds, stat


def write_back(lines, blocks, new_poly, used_old, olds):
    drop = {olds[j][1] for j in used_old}
    add = {}
    for hole, pts, kind in new_poly:
        add.setdefault(hole, []).append("sand | " + " ".join("%.6f,%.6f" % p for p in pts) + " | aerial_auto low")
    ins = {}
    for hole, ls in add.items():
        b = blocks[hole]
        pos = b["sand"][0] if b["sand"] else (max(b["outline"] + b["green"] + [b["hdr"]]) + 1)
        ins[pos] = ls
    out = []
    for i, l in enumerate(lines):
        if i in ins: out.extend(ins[i])
        if i in drop: continue
        out.append(l)
    return out


def summ(r):
    v = sorted(x["ratio"] for x in r if x["ratio"] is not None)
    if not v: return {"n": len(r), "m": 0}
    q = lambda p: v[min(len(v) - 1, int(p * len(v)))]
    return {"n": len(r), "m": len(v), "med": round(q(.5), 2), "q1": round(q(.25), 2), "q3": round(q(.75), 2)}


if __name__ == "__main__":
    mode, short = sys.argv[1], sys.argv[2]
    path = os.path.join(ROOT, "data/course_model", short + ".txt")
    ctx = Ctx(short); lines, blocks = parse(path)
    if mode == "measure":
        r = measure(ctx, lines, blocks); s = summ(r); print(short, s)
        if len(sys.argv) > 3: json.dump({"summary": s, "polys": r}, open(sys.argv[3], "w"))
    else:
        before = summ(measure(ctx, lines, blocks))
        sl = [l for l in lines if l.startswith('sand')]; gf = sum('garmin high' in l for l in sl) / max(len(sl), 1)
        new_poly, used, olds, stat = grow(ctx, lines, blocks, allow_new=(gf < 0.5 or '--force-new' in sys.argv) and '--no-new' not in sys.argv); stat['garmin_frac'] = round(gf, 2)
        out = write_back(lines, blocks, new_poly, used, olds)
        if "--dry" not in sys.argv: open(path, "w", encoding="utf-8").write("\n".join(out))
        l2, b2 = parse(path) if "--dry" not in sys.argv else (out, None)
        res = {"short": short, "before": before, "stat": stat}
        if b2 is not None: res["after"] = summ(measure(ctx, l2, b2))
        print(json.dumps(res, ensure_ascii=False))
