"""把一個「MI 球場簡圖格式」的文字檔畫成乾淨的球道簡圖（像紙本的球場導覽）。只讀那一個檔，不讀別的。

    python3 scripts/course_model/draw.py data/course_model/揚昇.txt 3          → 第 3 洞（PNG，存在同一個資料夾，或用 -o 指定）
    python3 scripts/course_model/draw.py data/course_model/揚昇.txt            → 整座球場總覽
    python3 scripts/course_model/draw.py data/course_model/南寶.txt A3 -o x.png  → 九洞分區 A 的第 3 洞
    python3 scripts/course_model/draw.py 檔.txt all -o 資料夾/                  → 總覽＋每一洞

缺的東西照預設畫：沒有路線＝發球台直線到旗桿；沒有球道＝沿路線推一條（四、五桿洞）；沒有果嶺＝以旗桿為中心的預設大小；
沒有發球台＝路線起點畫一個發球台；沒有球洞範圍（outline）＝沿路線兩側的長草帶，外面是樹林。
推論的、可信度低的東西畫虛線框，一眼看得出哪裡是猜的。
最低限度的檔（只有球場範圍 boundary 或中心 center，加上每一洞的標準桿和碼數）：總覽畫球場範圍、旁邊列計分卡；
沒有位置的那一洞畫一張示意圖（照計分卡的碼數拉一條直的球道，全部虛線，左下寫「位置未知・示意」）。
加 --me 緯度,經度 在總覽上畫一個藍點（球友現在的位置），看最低限度的檔在桿弟裡大概長什麼樣子。
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmt

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, PathPatch
from matplotlib.collections import PatchCollection
from matplotlib.path import Path
from matplotlib import font_manager

for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    if os.path.exists(f): font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = ["Noto Sans CJK TC", "Noto Sans CJK JP", "DejaVu Sans"]

YD = 0.9144
C = {"bg": "#2e5a33", "tree": "#24502a", "tree_hi": "#3d7040", "rough": "#7fb05a", "rough2": "#76a752", "fw": "#a6d46c", "fw2": "#9bcb62",
     "green": "#6fd06a", "fringe": "#8fcf6e", "sand": "#f2e2b0", "sand_e": "#cdb67a", "water": "#5aa9dc", "water_e": "#3a86bd",
     "tee": "#9fd77a", "route": "#ffffff", "pin": "#e53935", "text": "#ffffff", "ob": "#ffffff"}


# ---------------------------------------------------------------- 幾何

class Proj:
    """經緯度 → 平面（公尺），可以旋轉：把 up 方向轉到畫面上方。"""
    def __init__(self, lat0, lon0, ang=0.0):
        self.lat0, self.lon0 = lat0, lon0; self.kx = 111320.0 * math.cos(math.radians(lat0)); self.ky = 110540.0
        self.c, self.s = math.cos(ang), math.sin(ang)
    def __call__(self, p):
        x, y = (p[1] - self.lon0) * self.kx, (p[0] - self.lat0) * self.ky
        return (x * self.c - y * self.s, x * self.s + y * self.c)


def chaikin(pts, n=2, closed=True):
    """把折線磨圓，看起來像手畫的。"""
    for _ in range(n):
        out = []; m = len(pts)
        rng = range(m) if closed else range(m - 1)
        for i in rng:
            a, b = pts[i], pts[(i + 1) % m]
            out += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        if not closed: out = [pts[0]] + out + [pts[-1]]
        pts = out
    return pts


def corridor(line, w, a=0.0, b=None, wob=0.0):
    """沿著折線、寬 2w 的帶子（兩端圓頭），只取從 a 公尺到 b 公尺那一段。"""
    seg = []; acc = 0.0
    for p, q in zip(line, line[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1]); n = max(1, int(L / 4))
        for i in range(n):
            t = i / n; d = acc + t * L
            if d >= a and (b is None or d <= b): seg.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        acc += L
    if b is None or acc <= b: seg.append(line[-1])
    if len(seg) < 2: return []
    left, right = [], []
    for i, p in enumerate(seg):
        q0 = seg[max(0, i - 1)]; q1 = seg[min(len(seg) - 1, i + 1)]
        dx, dy = q1[0] - q0[0], q1[1] - q0[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
        d = 4.0 * i; tp = min(1.0, i / 6.0, (len(seg) - 1 - i) / 6.0); wo = wob * tp; wl = w * (1 + wo * math.sin(d / 37.0) + 0.6 * wo * math.sin(d / 13.0 + 1.3)); wr = w * (1 + wo * math.sin(d / 29.0 + 2.1) + 0.6 * wo * math.sin(d / 11.0))
        left.append((p[0] + nx * wl, p[1] + ny * wl)); right.append((p[0] - nx * wr, p[1] - ny * wr))
    def cap(p, d):
        ang = math.atan2(d[1], d[0]); return [(p[0] + w * math.cos(ang + math.pi / 2 - k * math.pi / 8), p[1] + w * math.sin(ang + math.pi / 2 - k * math.pi / 8)) for k in range(9)]
    e = seg[-1]; e0 = seg[-2]; s = seg[0]; s1 = seg[1]
    return left + cap(e, (e[0] - e0[0], e[1] - e0[1])) + right[::-1] + cap(s, (s[0] - s1[0], s[1] - s1[1]))


def ellipse(c, rx, ry, ang, n=24):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + rx * math.cos(2 * math.pi * i / n) * ca - ry * math.sin(2 * math.pi * i / n) * sa,
             c[1] + rx * math.cos(2 * math.pi * i / n) * sa + ry * math.sin(2 * math.pi * i / n) * ca) for i in range(n)]


def plen(line): return sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(line, line[1:]))


def at_dist(line, d):
    for p, q in zip(line, line[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if d <= L: t = d / (L or 1); return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        d -= L
    return line[-1]


# ---------------------------------------------------------------- 一洞要畫什麼（含預設）

def scene(H, P):
    """回傳這一洞每一層的平面座標，以及哪些是推論的（畫虛線框）。"""
    g = lambda k: fmt.items(H, k)
    xy = lambda it: [P(q) for q in it["coords"]]
    weak = lambda it: it.get("src") == "inferred" or it.get("conf") == "low"
    tee = fmt.one(H, "tee"); pin = fmt.one(H, "pin"); rt = fmt.one(H, "route")
    S = {"weak": [], "notes": []}
    if rt: route = xy(rt)
    elif tee and pin: route = [P(tee["coords"][0]), P(pin["coords"][0])]; S["notes"].append("路線＝直線")
    else: return None
    if tee: route = [P(tee["coords"][0])] + route[1:] if math.hypot(*(a - b for a, b in zip(P(tee["coords"][0]), route[0]))) < 60 else route
    pinp = P(pin["coords"][0]) if pin else route[-1]
    S["route"] = route; S["pin"] = pinp; S["tee"] = route[0]
    L = plen(route); par = H.get("par") or (3 if L < 230 else 4 if L < 430 else 5)
    S["par"] = par; S["len"] = L
    d = (route[-1][0] - route[-2][0], route[-1][1] - route[-2][1]); ang_end = math.atan2(d[1], d[0])
    # 果嶺：離旗桿 40 碼內的；沒有就預設
    greens = [it for it in g("green") if "far" not in it["attrs"]]
    if greens: S["green"] = [(xy(it), weak(it)) for it in greens]
    else: S["green"] = [(ellipse(pinp, 15, 12, ang_end), True)]; S["notes"].append("果嶺＝預設")
    # 發球台
    tb = g("teebox")
    d0 = (route[1][0] - route[0][0], route[1][1] - route[0][1]); a0 = math.atan2(d0[1], d0[0])
    if tb: S["teebox"] = [(xy(it), weak(it)) for it in tb]
    else:
        tees = g("tee") or [None]
        S["teebox"] = []
        for i, t in enumerate(tees):
            c = P(t["coords"][0]) if t else route[0]
            box = [(-9, -5), (9, -5), (9, 5), (-9, 5)]
            S["teebox"].append(([(c[0] + x * math.cos(a0) - y * math.sin(a0), c[1] + x * math.sin(a0) + y * math.cos(a0)) for x, y in box], not t))
    # 球道
    fw = g("fairway")
    if fw: S["fairway"] = [(xy(it), weak(it)) for it in fw]
    elif par >= 4:
        a = min(max(0.33 * L, 110 if par == 4 else 150), L - 60); b = L - 22
        S["fairway"] = [(corridor(route, 15, a, b, 0.12), True)] if b > a + 20 else []; S["notes"].append("球道＝沿路線推")
    else: S["fairway"] = []
    # 範圍（長草）
    ol = g("outline")
    if ol: S["outline"] = [(xy(it), weak(it)) for it in ol]
    else: S["outline"] = [(corridor(route, 30 if par == 3 else 40, -10, None, 0.18), True)]
    for k in ("sand", "water", "tree", "ob"): S[k] = [(xy(it), weak(it)) for it in g(k)]
    return S


# ---------------------------------------------------------------- 畫

def _poly(ax, pts, fc, ec="none", lw=0.8, z=1, smooth=True, dashed=False, alpha=1.0, hatch=None):
    if len(pts) < 3: return None
    q = chaikin(list(pts), 2) if smooth else pts
    p = MPoly(q, closed=True, fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha, joinstyle="round", ls=(0, (4, 3)) if dashed else "-", hatch=hatch)
    ax.add_patch(p); return p


def _trees(ax, clip, box, dens, rng, z, r=(2.5, 5.0)):
    """在 box 範圍裡撒樹冠（深綠圓＋亮一點的高光），可以裁在某個多邊形裡。"""
    x0, y0, x1, y1 = box; n = int((x1 - x0) * (y1 - y0) * dens)
    if n <= 0: return
    n = min(n, 9000)
    pts = [(rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(*r)) for _ in range(n)]
    sh = PatchCollection([Circle((x, y), rr) for x, y, rr in pts], fc=C["tree"], ec="#1b3d20", lw=0.3, zorder=z)
    hi = PatchCollection([Circle((x - rr * 0.3, y + rr * 0.3), rr * 0.45) for x, y, rr in pts], fc=C["tree_hi"], ec="none", zorder=z + 0.01, alpha=0.8)
    for pc in (sh, hi):
        if clip is not None: pc.set_clip_path(clip)
        ax.add_collection(pc)


def _stripes(ax, clip, box, z, w=9.0):
    x0, y0, x1, y1 = box; y = math.floor(y0 / w) * w; ps = []
    while y < y1:
        ps.append(MPoly([(x0, y), (x1, y), (x1, y + w / 2), (x0, y + w / 2)], closed=True)); y += w
    pc = PatchCollection(ps, fc=C["fw2"], ec="none", zorder=z, alpha=0.7)
    pc.set_clip_path(clip); ax.add_collection(pc)


def paint(ax, S, rng, box, z0=0.0, trees_bg=True):
    """畫一洞的所有層。box＝要畫樹林底的範圍。"""
    if trees_bg:
        _trees(ax, None, box, 0.035, rng, z0 + 0.5)
    for pts, wk in S["outline"]:
        p = _poly(ax, pts, C["rough"], z=z0 + 1, smooth=True)
        if p is not None: p.set_edgecolor("#5f9142"); p.set_linewidth(0.6)
    for pts, wk in S["tree"]:
        p = _poly(ax, pts, "none", z=z0 + 1.5)
        if p is not None:
            xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
            _trees(ax, p, (min(xs) - 5, min(ys) - 5, max(xs) + 5, max(ys) + 5), 0.06, rng, z0 + 1.5)
    for pts, wk in S["water"]:
        _poly(ax, pts, C["water"], C["water_e"], 1.2, z0 + 2, dashed=wk)
    for pts, wk in S["fairway"]:
        p = _poly(ax, pts, C["fw"], "#86b851", 0.8, z0 + 3, dashed=wk)
        if p is not None and not wk:
            xs = [q[0] for q in pts]; ys = [q[1] for q in pts]; _stripes(ax, p, (min(xs), min(ys), max(xs), max(ys)), z0 + 3.1)
    for pts, wk in S["teebox"]:
        _poly(ax, pts, C["tee"], "#ffffff", 1.0, z0 + 3.5, smooth=False, dashed=wk)
    for pts, wk in S["green"]:
        q = chaikin(list(pts), 2); cx = sum(p[0] for p in q) / len(q); cy = sum(p[1] for p in q) / len(q)
        fr = [(cx + (p[0] - cx) * 1.12 + (2 if p[0] > cx else -2), cy + (p[1] - cy) * 1.12 + (2 if p[1] > cy else -2)) for p in q]
        _poly(ax, fr, C["fringe"], z=z0 + 4, smooth=False)
        _poly(ax, q, C["green"], "#3f9e3c" if not wk else "#ffffff", 1.0, z0 + 4.1, smooth=False, dashed=wk)
    for pts, wk in S["sand"]:
        _poly(ax, pts, C["sand"], C["sand_e"], 1.0, z0 + 5, dashed=wk)
    for pts, wk in S["ob"]:
        ax.plot([p[0] for p in pts + pts[:1]], [p[1] for p in pts + pts[:1]], color="white", lw=1.2, ls=(0, (1, 2)), zorder=z0 + 5.5)


def _flag(ax, p, h, z):
    ax.plot([p[0], p[0]], [p[1], p[1] + h], color="#333333", lw=1.5, zorder=z, solid_capstyle="round")
    ax.add_patch(MPoly([(p[0], p[1] + h), (p[0] + h * 0.55, p[1] + h * 0.82), (p[0], p[1] + h * 0.64)], closed=True, fc=C["pin"], ec="#8e1b1b", lw=0.6, zorder=z))
    ax.add_patch(Circle(p, h * 0.08, fc="#ffffff", ec="#333", lw=0.6, zorder=z))


def has_geo(H): return bool(fmt.one(H, "pin") or fmt.one(H, "route"))


def schematic(M, H):
    """沒有位置的一洞：發球台在 (0,0) 附近、旗桿往北「代表碼數」，全部標推論，只用來畫示意圖。"""
    yd = fmt.main_yd(M, H) or {3: 160, 4: 370, 5: 520}.get(H.get("par") or 4, 370)
    c = (M.get("center") or {}).get("coords", [[24.0, 121.0]])[0]
    tee = [c[0], c[1]]; pin = [c[0] + yd * YD / 110540.0, c[1]]
    it = lambda k, q: {"kind": k, "coords": [q], "src": "inferred", "conf": "low", "attrs": {}, "words": [], "note": ""}
    H2 = dict(H, items=[it("tee", tee), it("pin", pin)] + [x for x in H["items"] if x["kind"] in fmt.TEXT])
    H2["attrs"] = dict(H.get("attrs", {})); H2["_schem"] = yd
    return H2


def draw_hole(M, H, out):
    if not has_geo(H): H = schematic(M, H)
    pin = fmt.one(H, "pin"); rt = fmt.one(H, "route"); tee = fmt.one(H, "tee")
    a = (tee or rt or pin)["coords"][0]; b = (pin["coords"][0] if pin else rt["coords"][-1])
    P0 = Proj(*a); u = P0(b); ang = math.pi / 2 - math.atan2(u[1], u[0])
    P = Proj(a[0], a[1], ang)
    S = scene(H, P)
    if S is None: print("  畫不出來：沒有發球台、旗桿或路線", H["nine"], H["n"]); return
    xs = [p[0] for p in S["route"]]; ys = [p[1] for p in S["route"]]
    for k in ("green", "fairway", "sand", "water", "teebox"):
        for pts, _ in S[k]:
            for p in pts:
                if -150 < p[0] < 150 and -60 < p[1] < S["len"] + 80: xs.append(p[0]); ys.append(p[1])
    x0, x1 = min(xs) - 55, max(xs) + 55; y0, y1 = min(ys) - 45, max(ys) + 60
    w = x1 - x0; h = y1 - y0
    if w < h * 0.5: c = (x0 + x1) / 2; x0, x1 = c - h * 0.25, c + h * 0.25; w = h * 0.5
    fig = plt.figure(figsize=(6, 6 * h / w), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(MPoly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], closed=True, fc=C["bg"], ec="none", zorder=0))
    rng = random.Random(H["n"] * 7 + len(H["nine"]))
    paint(ax, S, rng, (x0, y0, x1, y1))
    # 路線＋碼數
    r = S["route"]
    ax.plot([p[0] for p in r], [p[1] for p in r], color="white", lw=1.6, ls=(0, (5, 4)), zorder=8, alpha=0.95)
    acc = 0; last = -1e9
    for p, q in zip(r, r[1:-1]):
        acc += math.hypot(q[0] - p[0], q[1] - p[1])
        if S["len"] - acc < 45 or acc - last < 35: continue
        last = acc
        ax.add_patch(Circle(q, 3.2, fc="white", ec="#333", lw=0.6, zorder=9))
        ax.text(q[0] + 6, q[1], f"{acc / YD:.0f}", color="white", fontsize=8, va="center", zorder=9, fontweight="bold")
    for dd in (100, 150, 200):                                                       # 離果嶺 100／150／200 碼的記號
        if S["len"] > dd * YD + 30:
            q = at_dist(r[::-1], dd * YD)
            ax.plot([q[0] - 7, q[0] + 7], [q[1], q[1]], color={100: "#e53935", 150: "#ffffff", 200: "#1e88e5"}[dd], lw=2.2, zorder=8.5, solid_capstyle="round")
            ax.text(q[0] - 9, q[1], f"{dd}", color="white", fontsize=7, ha="right", va="center", zorder=8.5)
    _flag(ax, S["pin"], 9, 10)
    # 標題
    tee = fmt.one(H, "tee"); yd = fmt.main_yd(M, H) or (tee["attrs"].get("yd") if tee else None)
    yd = yd if yd not in (None, "", "None") else f"{S['len'] / YD:.0f}"
    if H.get("_schem"):
        S["notes"] = ["位置未知・示意（照計分卡碼數）" if fmt.main_yd(M, H) else "位置未知・示意（沒有計分卡）"]
        if not fmt.main_yd(M, H): yd = "?"
        if not H.get("par"): S["par"] = "?"
    lab = f"{H['nine']}{H['n']}" if H["nine"] and H["nine"] != "-" else str(H["n"])
    ax.add_patch(Circle((x0 + 20, y1 - 20), 14, fc="#ffffff", ec="#1b5e20", lw=2, zorder=20))
    ax.text(x0 + 20, y1 - 20, lab, ha="center", va="center", fontsize=12 if len(lab) < 3 else 9, fontweight="bold", color="#1b5e20", zorder=21)
    ax.text(x0 + 40, y1 - 14, f"PAR {S['par']}", fontsize=11, fontweight="bold", color="white", zorder=21, va="center")
    ax.text(x0 + 40, y1 - 27, f"{yd} 碼", fontsize=10, color="white", zorder=21, va="center")
    ax.text(x1 - 6, y0 + 6, M["course"], fontsize=8, color="#d7ead0", ha="right", va="bottom", zorder=21)
    if S["notes"] or fmt.items(H, "todo"):
        t = "・".join(S["notes"] + (["要人確認"] if fmt.items(H, "todo") else []))
        ax.text(x0 + 6, y0 + 6, t, fontsize=7, color="#fff59d", ha="left", va="bottom", zorder=21)
    fig.savefig(out, dpi=110, facecolor=C["bg"]); plt.close(fig)


def _boundary(M):
    b = M.get("boundary"); c = M.get("center")
    if b: return b["coords"]
    if c:                                                                   # 只有中心點：畫一個和洞數相當的圓（18 洞約半徑 550 公尺）
        n = max(9, len(M["holes"]) or 18); r = 550 * math.sqrt(n / 18); p = c["coords"][0]
        kx = 111320.0 * math.cos(math.radians(p[0]))
        return [[p[0] + r * math.sin(2 * math.pi * i / 40) / 110540.0, p[1] + r * math.cos(2 * math.pi * i / 40) / kx] for i in range(40)]
    return None


def draw_course(M, out, me=None):
    holes = [H for H in M["holes"] if has_geo(H)]
    allp = [q for H in holes for it in H["items"] if it.get("coords") and it["kind"] in ("tee", "pin", "route") for q in it["coords"]]
    bd = _boundary(M)
    if not allp and not bd: print("  畫不出總覽：沒有任何位置（連球場範圍、中心都沒有）"); return
    ref = allp or bd
    lat0 = sum(p[0] for p in ref) / len(ref); lon0 = sum(p[1] for p in ref) / len(ref)
    P = Proj(lat0, lon0)
    Ss = [(H, scene(H, P)) for H in holes]; Ss = [(H, S) for H, S in Ss if S]
    xs, ys = [], []
    for H, S in Ss:
        for pts, _ in S["outline"]: xs += [p[0] for p in pts]; ys += [p[1] for p in pts]
    bxy = [P(q) for q in bd] if bd else []
    if bd and (not Ss or M.get("boundary")): xs += [p[0] for p in bxy]; ys += [p[1] for p in bxy]
    minimal = not Ss
    if minimal and M["holes"]:                                              # 右邊留一欄放計分卡
        w0 = max(xs) - min(xs); xs.append(max(xs) + max(260, 0.55 * w0))
    x0, x1, y0, y1 = min(xs) - 60, max(xs) + 60, min(ys) - 60, max(ys) + 90
    w, h = x1 - x0, y1 - y0; W = 10
    fig = plt.figure(figsize=(W, W * h / w), dpi=130)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(MPoly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], closed=True, fc=C["bg"], ec="none", zorder=0))
    rng = random.Random(1)
    _trees(ax, None, (x0, y0, x1, y1), 0.004, rng, 0.5, r=(4, 9))
    if bxy:
        weak = minimal or (M.get("boundary") or M.get("center"))["src"] == "inferred" or not M.get("boundary")
        p = _poly(ax, bxy, C["rough2"] if minimal else "none", "#ffffff" if minimal else "#cfe8c0", 1.4 if minimal else 0.8, 0.8, smooth=False, dashed=weak or not minimal, alpha=0.9 if minimal else 0.7)
        if minimal and p is not None:
            bx = [q[0] for q in bxy]; by = [q[1] for q in bxy]
            _trees(ax, p, (min(bx), min(by), max(bx), max(by)), 0.0012, rng, 0.9, r=(5, 11))
    for i, (H, S) in enumerate(Ss): paint(ax, S, rng, None, z0=0, trees_bg=False)
    if minimal:
        c = P((M.get("center") or {"coords": [[lat0, lon0]]})["coords"][0])
        ax.add_patch(Circle(c, 9, fc="white", ec="#1b5e20", lw=1.5, zorder=11))
        bw = max(q[0] for q in bxy) - min(q[0] for q in bxy) if bxy else 600
        ax.text(c[0], c[1] - 18, "洞的位置還沒有", color="#fff59d", fontsize=9, ha="center", va="top", zorder=12)
        if M["holes"]: _card_table(ax, M, max(q[0] for q in bxy) + 40, y1 - 90, y0 + 40)
    if me:
        q = P(me); ax.add_patch(Circle(q, 14, fc="#1e88e5", ec="white", lw=2, zorder=30)); ax.add_patch(Circle(q, 40, fc="#1e88e5", ec="none", alpha=0.18, zorder=29))
    for H, S in Ss:
        r = S["route"]; ax.plot([p[0] for p in r], [p[1] for p in r], color="white", lw=0.9, ls=(0, (4, 3)), zorder=8, alpha=0.9)
        _flag(ax, S["pin"], 14, 10)
        nn = H["nine"] if H["nine"] != "-" else ""; nn = nn[:1] if len(nn) > 2 else nn
        lab = f"{nn}{H['n']}"
        rr = max(13, w / 95); fs = 7 * 1300 / max(1300, w) * (1 if len(lab) < 3 else 0.85)
        t = S["tee"]; ax.add_patch(Circle(t, rr, fc="white", ec="#1b5e20", lw=1.5, zorder=11))
        ax.text(t[0], t[1], lab, ha="center", va="center", fontsize=max(6.5, fs * rr / 13), fontweight="bold", color="#1b5e20", zorder=12)
    ax.text(x0 + 15, y1 - 15, f"{M['course']}  {M.get('name', '')}", fontsize=13, fontweight="bold", color="white", va="top", zorder=20)
    # 比例尺＋北
    ax.plot([x1 - 130, x1 - 30], [y0 + 25, y0 + 25], color="white", lw=2, zorder=20); ax.text(x1 - 80, y0 + 32, "100 公尺", color="white", fontsize=8, ha="center", zorder=20)
    ax.annotate("", xy=(x1 - 25, y1 - 15), xytext=(x1 - 25, y1 - 55), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.5), zorder=20)
    ax.text(x1 - 25, y1 - 62, "N", color="white", fontsize=9, ha="center", va="top", zorder=20)
    fig.savefig(out, dpi=130, facecolor=C["bg"]); plt.close(fig)


def _card_table(ax, M, x, ytop, ybot):
    """最低限度的總覽：右邊一欄列計分卡（洞、標準桿、代表碼數）。"""
    hs = M["holes"]; n = len(hs); dy = min(26, (ytop - ybot) / (n + 2))
    fs = max(6.5, min(10, dy * 0.38))
    if not any(H.get("par") for H in hs):
        ax.text(x, ytop, f"{n} 洞\n計分卡還沒有", color="white", fontsize=10, va="top", zorder=20, linespacing=1.6); return
    ax.text(x, ytop + dy, "洞   PAR   碼", color="white", fontsize=fs, fontweight="bold", va="center", zorder=20)
    tot_p = tot_y = 0
    for i, H in enumerate(hs):
        nn = H["nine"] if H["nine"] not in ("", "-") else ""; nn = nn[:1] if len(nn) > 2 else nn
        yd = fmt.main_yd(M, H); tot_p += H.get("par") or 0; tot_y += yd or 0
        ax.text(x, ytop - i * dy, f"{nn}{H['n']:<3}  {H.get('par') or '?'}    {yd or '—'}", color="white", fontsize=fs, va="center", zorder=20)
    ax.text(x, ytop - n * dy - dy * 0.3, f"計 {tot_p}  {tot_y or ''}", color="#fff59d", fontsize=fs, va="center", zorder=20, fontweight="bold")


def find(M, key):
    key = str(key)
    for H in M["holes"]:
        if f"{H['nine']}{H['n']}" == key or (str(H["n"]) == key and (not H["nine"] or H["nine"] == M["holes"][0]["nine"])): return H
    return None


def main():
    a = [x for x in sys.argv[1:]]
    out = None; me = None
    if "-o" in a: i = a.index("-o"); out = a[i + 1]; del a[i:i + 2]
    if "--me" in a: i = a.index("--me"); me = [float(v) for v in a[i + 1].split(",")]; del a[i:i + 2]
    path = a[0]; M = fmt.load(path); key = a[1] if len(a) > 1 else None
    base = os.path.splitext(path)[0]
    if key == "all":
        d = out or (base + "_png"); os.makedirs(d, exist_ok=True)
        draw_course(M, os.path.join(d, "00_overview.png"), me)
        for H in M["holes"]:
            draw_hole(M, H, os.path.join(d, f"{H['nine'] or ''}{H['n']:02d}.png"))
        print("畫好", d); return
    if key is None:
        o = out or base + "_overview.png"; draw_course(M, o, me); print(o); return
    H = find(M, key)
    if not H: raise SystemExit(f"找不到第 {key} 洞")
    o = out or f"{base}_{key}.png"; draw_hole(M, H, o); print(o)


if __name__ == "__main__":
    main()
