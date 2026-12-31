"""AI 桿弟：攻略引擎的模型（還要幾桿的表、各桿分布）、瞄準線、經緯度換算、沒打過的球場、桿弟頁的資料。純計算，不用語言模型。"""
import json
from .rounds import *
from .rounds import _inside, course_geo

# ---------------------------------------------------------------- AI 桿弟：攻略引擎的資料（模擬器用）
CADDIE_BAG = CFG.get("bag", [])     # 一號木只在發球台、54 度只在沙坑（JS 端判斷）
CADDIE_EDGES = [0, 10, 20, 30, 40, 60, 80, 100, 125, 150, 175, 200, 250, 300, 350, 400, 450, 700]   # 離旗桿（碼）的分組
# 「我設定的距離」（使用者 2026-12-16：一般球友打開桿弟就能用、也能試「照目標打會怎樣」）：可以選的球桿、預設距離（碼）、預設帶不帶。
# config 的 caddie_ref 可覆寫：{"clubs": [[名稱, 簡寫, 預設碼數, 預設帶(1/0)], …], "big": 以前設不穩定的桿散開幾倍, "reach": 依設定時「拼」上果嶺最多比設定值遠幾成（預設 0.10）}
REF_CLUBS = [["一號木桿", "1W", 200, 1], ["三號木杆", "3W", 180, 0], ["四號木桿", "4W", 175, 0], ["五號木桿", "5W", 170, 0], ["七號木桿", "7W", 160, 0], ["九號木桿", "9W", 150, 0], ["鐵木桿", "H", 160, 1], ["3號鐵木桿", "3H", 170, 0], ["4號鐵木桿", "4H", 160, 0], ["5號鐵木桿", "5H", 150, 0], ["6號鐵木桿", "6H", 140, 0], ["7號鐵木桿", "7H", 130, 0], ["3鐵", "3i", 165, 0], ["4鐵", "4i", 155, 0], ["5鐵", "5i", 150, 0], ["6鐵", "6i", 140, 1], ["7鐵", "7i", 130, 1],
             ["8鐵", "8i", 120, 1], ["9鐵", "9i", 110, 1], ["P杆", "P", 100, 1], ["G杆", "G", 85, 0], ["A杆", "A", 85, 1], ["S杆", "S", 70, 0], ["L杆", "L", 55, 0], ["48度", "48°", 95, 0], ["50度", "50°", 85, 0], ["52度", "52°", 80, 0], ["54度", "54°", 70, 1], ["56度", "56°", 65, 0], ["58度", "58°", 60, 0], ["60度", "60°", 55, 0]]
def default_role(name):
    """「我的球袋」的「切球用」預設（2026-12-20、12-28）：A 桿、○○度的挖起桿＝chip，其他＝full。作者的 data/club_roles.csv 只當作者資料的預設，不是網站給所有人的預設。"""
    return "chip" if name == "A杆" or name.endswith("度") else "full"

def bag_report():
    """每一頁都帶的 REPORT.bag：預設球袋（桿名、簡稱、預設碼數、預設在不在袋子、切球用 chip／其他 full）、以前設不穩定的倍數、拼的比例。「我的球袋」頁和桿弟共用。種類（木桿、鐵桿…）從桿名看，不用帶。"""
    rc = CFG.get("caddie_ref", {}); out = []
    for z in rc.get("clubs", REF_CLUBS):
        z = list(z); out.append(z[:4] + [("chip" if z[4] == "chip" else "full") if len(z) > 4 else default_role(z[0])])
    return {"cat": out, "big": rc.get("big", 1.8), "reach": rc.get("reach", 0.10)}

RECENT_HALF = 10    # 近期為重的半衰期（打球日）；可用 config 的 caddie_recent_half 改，0＝不加權
# 球位（issue #291，2026-12-16 的歷史統計在 docs/2026-12/2026-12-16_長草樹林推回.md）；config 的 caddie_lie 可覆寫各鍵
CADDIE_LIE_DEF = {"rough_k": 0.94,     # 長草出發的長桿（1W、木桿、鐵木桿）借用別的球位的樣本時，距離打幾折（鐵木桿長草 193 球：距離中位數＝球道眾數的 0.94，95% 信賴 0.90–0.97）
                  "far": 15,           # 離最近的球道幾碼以上算「偏離球道」（鐵木桿：15 碼內打壞 18%，15 碼以上和樹林 31%）
                  "bad_long": 0.25,    # 偏離球道、樹林、前方被樹擋住時，長桿多算幾桿（鐵木桿：控制離旗桿距離後，從那裡之後比 15 碼內多 0.31 桿，95% 信賴 0.01–0.62；長草的樣本裡本來就混了四成這種球）
                  "punch_k": 0.8,      # 推回球道時鐵桿只打常態的幾成（假設：低球、收桿；樣本不夠）
                  "punch_miss": 0.3,   # 推回沒有回到球道（還在長草）的機率（假設；樹林出發的短鐵只有 8 球）
                  "min_d": 60,         # 離旗桿不到這個距離不做（切球的範圍）
                  "tie_max": 0.25}     # 推回比硬幹多幾桿以內算「差不多」、選推回（取兩邊標準誤合起來和這個數的小者）
CADDIE_LIE = {"TeeBox": "T", "Fairway": "F", "Rough": "R", "Unknown": "R", "Bunker": "B", "Waste": "B", "Green": "G"}

def _isotonic(pts):
    """pts = [(x, y, w)] 依 x 排序；回傳 y 不遞減的加權擬合（pool adjacent violators）。"""
    blocks = [[y, w, 1] for _, y, w in pts]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][0] > blocks[i + 1][0] + 1e-9:
            a, b = blocks[i], blocks[i + 1]; w = a[1] + b[1]
            blocks[i:i + 2] = [[(a[0] * a[1] + b[0] * b[1]) / w, w, a[2] + b[2]]]; i = max(i - 1, 0)
        else: i += 1
    out = []
    for y, _, k in blocks: out += [y] * k
    return out

def caddie_model(con, before=None):
    """攻略引擎用的兩張表。before＝只用這一天之前的場次（回放測試用）。
    E[球位] = [(離旗桿碼, 平均還要幾桿)]：每一筆擊球「擊球前」的位置 → 那一洞從這一桿算起還用了幾桿（總桿 − 第幾筆 + 1）。
    clubs[球桿] = 每一筆擊球的 [擊球前離旗桿, 前進碼數, 擊球後離旗桿, 擊球後球位, 是否該洞最後一筆, 這一桿之後實際還用了幾桿, 擊球前球位]。"""
    q = """SELECT s.club, s.start_lie, s.end_lie, s.to_pin_start_m*1.09361, s.to_pin_end_m*1.09361, s.shot_no, h.strokes, h.shots_recorded, r.date
           FROM shots s JOIN holes h ON h.round_id=s.round_id AND h.seq=s.seq JOIN rounds r ON r.round_id=s.round_id
           WHERE r.category!='short_course' AND s.to_pin_start_m IS NOT NULL AND h.strokes IS NOT NULL"""
    rows = con.execute(q + (" AND r.date < ?" if before else ""), (before,) if before else ()).fetchall()
    cell = {}
    for club, sl, el, ds, de, no, st, rec, _ in rows:
        g = CADDIE_LIE.get(sl, "R")
        for i in range(len(CADDIE_EDGES) - 1):
            if CADDIE_EDGES[i] <= ds < CADDIE_EDGES[i + 1]: cell.setdefault((g, i), []).append((ds, st - no + 1))
    E = {}
    for g in "FRT":
        grp = [v for (gg, i), v in sorted(cell.items(), key=lambda kv: kv[0][1]) if gg == g and len(v) >= 5]
        pts = [(sum(d for d, _ in v) / len(v), sum(r for _, r in v) / len(v), len(v)) for v in grp]
        ses = [(sum((r - m) ** 2 for _, r in v) / (len(v) - 1)) ** 0.5 / len(v) ** 0.5 for v, (_, m, _) in zip(grp, pts)]      # 每一組平均的標準誤
        fit = _isotonic(pts); E[g] = [[round(x, 1), round(y, 2), n, round(se, 2)] for (x, _, n), y, se in zip(pts, fit, ses)]
    interp = lambda tab, d: tab[0][1] if d <= tab[0][0] else tab[-1][1] if d >= tab[-1][0] else next(a[1] + (b[1] - a[1]) * (d - a[0]) / (b[0] - a[0]) for a, b in zip(tab, tab[1:]) if a[0] <= d <= b[0])
    bun = [r - interp(E["R"], d) for (g, _), v in cell.items() if g == "B" for d, r in v]            # 沙坑樣本少：用「比長草多幾桿」一個數字
    bunker_extra = round(sum(bun) / len(bun), 2) if len(bun) >= 10 else 0.2
    putts = con.execute("SELECT AVG(putts) FROM holes h JOIN rounds r USING(round_id) WHERE r.category!='short_course' AND putts IS NOT NULL" + (" AND r.date < ?" if before else ""), (before,) if before else ()).fetchone()[0]
    days = sorted({r[8] for r in rows}); dix = {d: i for i, d in enumerate(days)}
    half = CFG.get("caddie_recent_half", RECENT_HALF)
    wt = lambda d: round(0.5 ** ((len(days) - 1 - dix[d]) / half), 4) if half else 1                # 近期為重：每往前 half 個打球日，權重減半
    clubs, byday = {}, {}
    for club, sl, el, ds, de, no, st, rec, day in rows:
        if club not in CADDIE_BAG: continue
        last = 1 if no == rec else 0
        if not last and not de: continue                                                              # 中間的擊球卻沒有落點，不能用
        end = 0 if last else de
        clubs.setdefault(club, []).append([round(ds), round(ds - end), round(end), "G" if last else CADDIE_LIE.get(el, "R"), last, st - no, CADDIE_LIE.get(sl, "R"), wt(day)])
        byday.setdefault(club, []).append(day)
    out = {}
    for club, v in clubs.items():
        med = _wq([(x[1], x[7]) for x in v], 0.5)
        full = [(x[1], x[7]) for x in v if x[0] >= med * 1.2] or [(x[1], x[7]) for x in v]            # 全揮桿：離旗桿夠遠、不必收力的那些球
        fmed = _wq(full, 0.5); good = [(a, w) for a, w in full if a >= fmed * MISHIT_RATIO] or full        # 好球：不含打壞（低於中位數 70%）
        out[club] = {"reach": round(_wq(full, 0.75)), "med": round(fmed), "fm": round(sum(a * w for a, w in good) / sum(w for _, w in good), 1), "n": len(v), "s": v}
    return {"E": E, "bunker": bunker_extra, "green": round(putts, 2), "clubs": out, "bag": [c for c in CADDIE_BAG if c in out], "shots": len(rows),
            "today": _today_k(clubs, byday, out), "half": half, "mishit": MISHIT_RATIO}

def _wq(pairs, f):
    """加權分位數：pairs = [(值, 權重)]。"""
    pairs = sorted(pairs); tot = sum(w for _, w in pairs); acc = 0
    for v, w in pairs:
        acc += w
        if acc >= f * tot: return v
    return pairs[-1][0]

def _today_k(clubs, byday, out):
    """當天收縮的 k＝同一天桿與桿的變異 ÷ 不同天之間的變異（單因子隨機效果），只用好球（全揮、不含打壞）。
    只算長桿（config 的 full_clubs），而且要有 10 天以上、每天至少 2 桿好球；不夠的桿不做今天的調整（樣本少的桿本來就不該靠它預測）。k 限制在 3～30。"""
    res = {}
    for c in CFG.get("full_clubs", []):
        if c not in out: continue
        g = {}
        for x, d in zip(clubs[c], byday[c]):
            if x[0] >= out[c]["med"] * 1.2 and not x[4] and x[1] >= out[c]["med"] * MISHIT_RATIO: g.setdefault(d, []).append(x[1])
        G = [v for v in g.values() if len(v) >= 2]
        if len(G) < 10: continue
        sw = sum(sum((a - sum(v) / len(v)) ** 2 for a in v) for v in G) / sum(len(v) - 1 for v in G)
        ms = [sum(v) / len(v) for v in G]; mm = sum(ms) / len(ms); nb = sum(len(v) for v in G) / len(G)
        tau = sum((m - mm) ** 2 for m in ms) / (len(ms) - 1) - sw / nb
        res[c] = [round(min(30, max(3, sw / tau)) if tau > 0 else 30, 1), len(G), round(sw ** 0.5, 1), round(max(tau, 0) ** 0.5, 1)]
    print("當天收縮 k [k, 天數, 同一天SD, 不同天SD]:", res)
    return res

def caddie_geofit():
    """每一洞「經緯度 → 球洞圖像素」的仿射轉換，用 data/raw/gps 裡每一桿的起點、落點和旗桿（同時有經緯度和像素座標）做最小平方法。
    回傳 {(球場代碼, 洞號): [lat0, lon0, a, b, c, d, e, f]}：x = a·Δlon + b·Δlat + c，y = d·Δlon + e·Δlat + f（Δ 是減掉 lat0、lon0 之後的度數）。"""
    import glob
    import numpy as np
    pts = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "data/raw/gps", "*.txt"))):
        cid = None; key = None
        for line in open(path, encoding="utf-8"):
            c = line.rstrip("\n").split("|")
            if c[0] == "C": cid = c[1]
            elif c[0].startswith("H"):
                hc, hn = cid, int(c[0][1:]); mp = c[3].split("/") if len(c) > 3 and c[3] else []
                if len(mp) >= 2 and mp[0].startswith("gid") and mp[1].startswith("hole"): hc, hn = mp[0][3:], int(mp[1][4:])
                key = (hc, hn); q = c[2].split(",")
                if len(q) > 3 and q[0] and q[2]: pts.setdefault(key, []).append((int(q[0]), int(q[1]), int(q[2]), int(q[3])))
            elif c[0] and key:
                for part in (c[4], c[5]):
                    q = part.split(",")
                    if len(q) > 3 and q[0] and q[2]: pts.setdefault(key, []).append((int(q[0]), int(q[1]), int(q[2]), int(q[3])))
    out = {}; K = 180 / 2 ** 31
    for key, v in pts.items():
        v = list(set(v))
        if len(v) < 2: continue
        lat = np.array([p[0] * K for p in v]); lon = np.array([p[1] * K for p in v]); lat0, lon0 = float(lat.mean()), float(lon.mean())
        X = np.array([p[2] for p in v], float); Y = np.array([p[3] for p in v], float)
        if len(v) >= 4:
            A = np.column_stack([lon - lon0, lat - lat0, np.ones(len(v))])
            cx, *_ = np.linalg.lstsq(A, X, rcond=None); cy, *_ = np.linalg.lstsq(A, Y, rcond=None)
            err = float(np.max(np.hypot(A @ cx - X, A @ cy - Y)))
            if err <= 12:
                out[key] = [round(lat0, 7), round(lon0, 7)] + [round(float(x), 3) for x in list(cx) + list(cy)]; continue
        # 點太少或共線：改用相似轉換（只有旋轉、縮放、平移，地圖本來就是正射的），兩個點就夠
        me, mn = 111320.0 * np.cos(np.radians(lat0)), 110540.0
        w = me * (lon - lon0) + 1j * mn * (lat - lat0); z = X - 1j * Y
        if np.ptp(np.abs(w - w.mean())) == 0 and np.abs(w - w.mean()).max() < 20: continue   # 點都擠在一起，算不出方向
        M = np.column_stack([w, np.ones(len(v))]); (a, b), *_ = np.linalg.lstsq(M, z, rcond=None)
        err = float(np.max(np.abs(M @ np.array([a, b]) - z)))
        if err > 15 or not (0.5 < abs(a) < 5): continue
        cx = [a.real * me, -a.imag * mn, b.real]; cy = [-a.imag * me, -a.real * mn, -b.imag]
        out[key] = [round(lat0, 7), round(lon0, 7)] + [round(float(x), 3) for x in cx + cy]
    return out

def caddie_path(tee, pin, k, fairways):
    """球道的中線：發球台 → 球道每 40 碼的中心點 → 旗桿（和頁面上 JS 的 pathOf 同一個算法）。回傳折線的點。"""
    L = ((pin[0] - tee[0]) ** 2 + (pin[1] - tee[1]) ** 2) ** 0.5 or 1
    ux, uy = (pin[0] - tee[0]) / L, (pin[1] - tee[1]) / L; bins = {}
    for poly in fairways or []:
        xs = [q[0] for q in poly]; ys = [q[1] for q in poly]
        for x in range(min(xs), max(xs) + 1, 5):
            for y in range(min(ys), max(ys) + 1, 5):
                dx, dy = x - tee[0], y - tee[1]; t = (dx * ux + dy * uy) * k; lat = (dx * uy - dy * ux) * k
                if t < 70 or t > L * k - 40 or abs(lat) > 70 or not _inside((x, y), poly): continue
                bins.setdefault(int(t // 40), []).append((lat, x, y))
    mid = []; prev = 0.0                       # 同一段有兩條分開的球道（隔壁洞、雙球道）時，從旗桿往回挑連得上的那一條，不取兩條的平均
    for bi in sorted(bins, reverse=True):
        v = sorted(bins[bi]); groups = [[v[0]]]
        for q in v[1:]:
            if q[0] - groups[-1][-1][0] > 12: groups.append([])
            groups[-1].append(q)
        groups = [g for g in groups if len(g) >= 6]
        if not groups: continue
        g = min(groups, key=lambda g: abs(sum(q[0] for q in g) / len(g) - prev)); prev = sum(q[0] for q in g) / len(g)
        mid.append((sum(q[1] for q in g) / len(g), sum(q[2] for q in g) / len(g)))
    mid.reverse()
    pts = [tuple(tee)] + mid + [tuple(pin)]
    if sum(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for a, b in zip(pts, pts[1:])) > L * 1.12: pts = [tuple(tee), tuple(pin)]
    return pts

ROUTE_STEP = 5                                # 找瞄準線用的格子大小（像素）
ROUTE_COST = {"out": 6.0, "rough": 2.0, "tree": 4.5, "sand": 2.5, "water": 6.0, "green": 1.1, "fairway": 1.0}      # 每走一碼的代價：球道最便宜，樹和水最貴
_ROUTE_CACHE = None

def _mask(polys, X, Y):
    """格點是否落在任一多邊形裡（numpy 的射線法）。"""
    import numpy as np
    m = np.zeros(X.shape, bool)
    for poly in polys or []:
        if len(poly) < 3: continue
        ins = np.zeros(X.shape, bool)
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[i - 1]
            if y1 == y2: continue
            ins ^= ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
        m |= ins
    return m

def caddie_route(tee, pin, k, geo, par=4):
    """瞄準線：從發球台到旗桿「代價最低」的路線（球道便宜、長草普通、樹和水很貴），再拉直成幾段折線。
    三桿洞、沒有球道輪廓、或算出來長得不合理時用直線。結果依輸入做快取（data/processed/caddie_route.json）。"""
    import numpy as np, heapq, hashlib
    global _ROUTE_CACHE
    straight = [[round(tee[0]), round(tee[1])], [round(pin[0]), round(pin[1])]]
    if (par or 4) <= 3 or not geo or not geo.get("fairway"): return straight
    cpath = os.path.join(ROOT, "data/processed/caddie_route.json")
    if _ROUTE_CACHE is None:
        try: _ROUTE_CACHE = json.load(open(cpath))
        except Exception: _ROUTE_CACHE = {}
    key = hashlib.md5(json.dumps([tee, list(pin)[:2], k, geo, ROUTE_STEP, ROUTE_COST, 6], sort_keys=True).encode()).hexdigest()
    if key in _ROUTE_CACHE: return _ROUTE_CACHE[key]
    g = ROUTE_STEP
    allp = [q for kk in geo for poly in geo[kk] for q in (poly if poly and isinstance(poly[0], (list, tuple)) else [])] + [tee, list(pin)[:2]]
    x0 = int(min(q[0] for q in allp)) - 2 * g; y0 = int(min(q[1] for q in allp)) - 2 * g
    nx = int((max(q[0] for q in allp) - x0) // g) + 3; ny = int((max(q[1] for q in allp) - y0) // g) + 3
    X, Y = np.meshgrid(x0 + np.arange(nx) * g, y0 + np.arange(ny) * g)
    out = geo.get("outline") or []
    out = [out] if out and not isinstance(out[0][0], (list, tuple)) else out
    C = np.full(X.shape, ROUTE_COST["out"])
    C[_mask(out, X, Y)] = ROUTE_COST["rough"]
    C[_mask(geo.get("tree"), X, Y)] = ROUTE_COST["tree"]
    fw = _mask(geo.get("fairway"), X, Y); er = fw.copy(); C[fw] = ROUTE_COST["fairway"] + 0.3
    for n in range(3):                                                                              # 球道越靠中間越便宜，路線才不會貼著邊走
        e2 = er.copy(); e2[1:] &= er[:-1]; e2[:-1] &= er[1:]; e2[:, 1:] &= er[:, :-1]; e2[:, :-1] &= er[:, 1:]; er = e2
        C[er] = ROUTE_COST["fairway"] + 0.2 - 0.1 * n
    C[_mask([q for q in geo.get("green") or [] if q and min(math.hypot(v[0] - pin[0], v[1] - pin[1]) for v in q) * k < 40], X, Y)] = ROUTE_COST["green"]      # 只認旗桿旁邊的果嶺；輪廓裡其他的「果嶺」常常是發球台或辨識錯的區塊
    C[_mask(geo.get("sand"), X, Y)] = ROUTE_COST["sand"]
    wm = _mask(geo.get("water"), X, Y); C[wm] = ROUTE_COST["water"]
    dt = np.hypot(X - tee[0], Y - tee[1]) * k; dp = np.hypot(X - pin[0], Y - pin[1]) * k
    C[dt < 110] = np.minimum(C[dt < 110], 1.4); C[(dt < 110) & wm] = 3.0                              # 但水例外：繞得開就繞，繞不開（正前方的水）才直接越過                                                       # 開球會飛過發球台前面那一段，那裡是什麼地形不重要
    C[dp < 15] = 1.0
    node = lambda pt: (min(ny - 1, max(0, int(round((pt[1] - y0) / g)))), min(nx - 1, max(0, int(round((pt[0] - x0) / g)))))
    a, b = node(tee), node(pin); INF = 1e18
    D = np.full(X.shape, INF); D[a] = 0; prev = {}; pq = [(0.0, a)]
    Cl = C.tolist(); Dl = D.tolist()
    nb = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
    while pq:
        d, (i, j) = heapq.heappop(pq)
        if (i, j) == b: break
        if d > Dl[i][j]: continue
        ci = Cl[i][j]
        for di, dj, w in nb:
            u, v = i + di, j + dj
            if 0 <= u < ny and 0 <= v < nx:
                nd = d + w * (ci + Cl[u][v]) / 2
                if nd < Dl[u][v]: Dl[u][v] = nd; prev[(u, v)] = (i, j); heapq.heappush(pq, (nd, (u, v)))
    cells = [b]
    while cells[-1] != a and cells[-1] in prev: cells.append(prev[cells[-1]])
    cells.reverse()
    pts = [tuple(tee)] + [(x0 + j * g, y0 + i * g) for i, j in cells[1:-1]] + [tuple(list(pin)[:2])]
    def seg(p, q):                                                                                   # 直線段的代價（每格取樣）
        L = math.hypot(q[0] - p[0], q[1] - p[1]); n = max(1, int(L / (g / 2))); tot = 0
        for t in range(n):
            f = (t + 0.5) / n; i, j = node((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)); tot += Cl[i][j]
        return tot / n * L / g
    cum = [0.0]
    for p, q in zip(pts, pts[1:]): cum.append(cum[-1] + seg(p, q))
    res = [pts[0]]; i = 0
    while i < len(pts) - 1:                                                                          # 拉直：能用一條直線取代、代價又沒有變貴的就取代
        j = len(pts) - 1
        while j > i + 1 and seg(pts[i], pts[j]) > (cum[j] - cum[i]) * 1.012 + 0.3: j -= 1
        res.append(pts[j]); i = j
    L0 = math.hypot(pin[0] - tee[0], pin[1] - tee[1]) or 1
    Lp = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(res, res[1:]))
    r = straight if Lp > L0 * 1.45 else [[round(p[0]), round(p[1])] for p in res]
    _ROUTE_CACHE[key] = r
    try:
        os.makedirs(os.path.dirname(cpath), exist_ok=True); json.dump(_ROUTE_CACHE, open(cpath, "w"))
    except Exception: pass
    return r

COVER_IN, COVER_OUT = 0.3, 0.9                # 桿弟圖落點範圍：內圈、外圈各涵蓋多少比例的球


def _path_offset(pt, pts, k):
    """點到折線的距離（碼）；正值＝在行進方向的右邊。"""
    best = None
    for a, b in zip(pts, pts[1:]):
        vx, vy = b[0] - a[0], b[1] - a[1]; n2 = vx * vx + vy * vy or 1
        t = max(0, min(1, ((pt[0] - a[0]) * vx + (pt[1] - a[1]) * vy) / n2)); dx, dy = pt[0] - a[0] - t * vx, pt[1] - a[1] - t * vy
        d = (dx * dx + dy * dy) ** 0.5 * k
        if best is None or d < abs(best): best = d if vx * dy - vy * dx >= 0 else -d
    return best

PREVIEW_PIN_TOP = 58      # Garmin 的球洞圖：旗桿離輪廓上緣約 58 碼（打過的 380 洞：中位數 58，一半的洞在 54 到 63 之間），用來估沒打過的球場每像素幾碼
PREVIEW_TEE_BOTTOM = 65   # 發球台離輪廓下緣約 65 碼（一半的洞在 52 到 83 之間）

def preview_courses():
    """還沒打過的球場（data/course_preview/*.json）：只有 Garmin 的球洞輪廓和旗桿座標，沒有擊球紀錄。比例尺和發球台位置是估的。"""
    names = {r["garmin_name"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data/raw/course_names.csv"), encoding="utf-8"))}
    out = []
    for fp in sorted(glob.glob(os.path.join(ROOT, "data/course_preview/*.json"))):
        pv = json.load(open(fp, encoding="utf-8")); cid = pv["cid"]
        course_geo(cid)
        holes = []
        for H in pv["holes"]:
            if pv.get("frame") == "aerial":                                      # 自己用空拍描的球場：圖框、比例尺、經緯度轉換都已經算好
                holes.append({"h": H["h"], "par": H["par"], "plays": [], "yd": H["yd"], "k": H["k"], "pin": H["pin"][2:4], "tee": H["tee_px"],
                              "pll": H["pin"][:2], "ll": H["ll"], "aerial": 1, **{x: 1 for x in ("unk", "tee_guess") if H.get(x)}}); continue
            g = GEO[cid].get(str(H["h"]), {}); o = (g.get("outline") or [[]])[0]
            if not o: continue
            lat, lon, px, py = H["pin"]; y0 = min(q[1] for q in o); y1 = max(q[1] for q in o)
            k = min(1.1, max(0.3, PREVIEW_PIN_TOP / max(20, py - y0)))
            ty = y1 - PREVIEW_TEE_BOTTOM / k; xs = [q[0] for q in o if abs(q[1] - ty) < 25] or [px]
            tee = [round((min(xs) + max(xs)) / 2), round(ty)]
            yd = round(k * ((tee[0] - px) ** 2 + (tee[1] - py) ** 2) ** 0.5)
            if H.get("yd"):                                                      # 有計分卡上的碼數：沿「旗桿→發球台」方向移動發球台，讓洞長等於計分卡
                f = H["yd"] / max(1, yd); tee = [round(px + (tee[0] - px) * f), round(py + (tee[1] - py) * f)]; yd = H["yd"]
            holes.append({"h": H["h"], "par": H["par"], "plays": [], "yd": yd, "k": round(k, 4), "pin": [px, py], "tee": tee, "pll": [lat, lon]})
        if not holes: continue
        nm = names.get(pv["garmin_name"], {})
        same = next((c for c in out if c["garmin"] == pv["garmin_name"]), None)          # 同一個球場的不同分區（第一 Arnold／Palmer）併成一個球場
        if same:
            same["layouts"].append({"cid": cid, "label": pv.get("label", ""), "holes": holes}); continue
        out.append({"short": nm.get("short") or pv["garmin_name"], "name": nm.get("name_zh") or pv["garmin_name"], "n": 0, "last": "", "preview": 1, "garmin": pv["garmin_name"],
                    "layouts": [{"cid": cid, "label": pv.get("label", ""), "holes": holes}],
                    "ll": [round(sum(h["pll"][0] for h in holes) / len(holes), 5), round(sum(h["pll"][1] for h in holes) / len(holes), 5)], "region": ""})
    return out

def section_caddie(con):
    """AI 桿弟的模擬器：在球洞圖上點一個位置，依歷史紀錄建議球桿與距離。"""
    courses = section_courses(con)["data"]; fit = caddie_geofit(); lateral = {}
    for c in courses:
        for L in c["layouts"]:
            keep = []; course_geo(L["cid"])
            for H in L["holes"]:
                if (L["cid"], H["h"]) in fit: H["ll"] = fit[(L["cid"], H["h"])]
                ks, tees, pin = [], [], None
                for p in H["plays"]:
                    if p["pin"]: pin = p["pin"]
                    for i, sh in enumerate(p["shots"]):
                        px = ((sh[4] - sh[2]) ** 2 + (sh[5] - sh[3]) ** 2) ** 0.5
                        if px > 15 and sh[6] > 20: ks.append(sh[6] / px)
                        if i == 0: tees.append((sh[2], sh[3]))
                if not ks or not pin or not tees: continue
                far = [((t[0] - pin[0]) ** 2 + (t[1] - pin[1]) ** 2) ** 0.5 for t in tees]; fm = sorted(far)[len(far) // 2]; kk = sorted(ks)[len(ks) // 2]      # 第一筆紀錄不一定是開球：只取離旗桿距離和中位數差不多的那一群
                tees = [t for t, f in zip(tees, far) if fm - 30 / kk <= f <= fm + 40 / kk]
                ks.sort(); tx = sorted(t[0] for t in tees); ty = sorted(t[1] for t in tees)
                H["k"] = round(ks[len(ks) // 2], 4); H["pin"] = pin; H["tee"] = [tx[len(tx) // 2], ty[len(ty) // 2]]
                o = (GEO.get(L["cid"], {}).get(str(H["h"]), {}).get("outline") or [[]])[0]; ydm = H.get("yd") or 0
                if o:                                                                               # 發球台的檢查：落在球洞輪廓外面、或離旗桿比 Garmin 的洞長短很多（第一筆紀錄不是開球），就改用輪廓估
                    tl = H["k"] * math.hypot(H["tee"][0] - pin[0], H["tee"][1] - pin[1])
                    off = not (min(q[0] for q in o) - 15 <= H["tee"][0] <= max(q[0] for q in o) + 15 and min(q[1] for q in o) - 15 <= H["tee"][1] <= max(q[1] for q in o) + 15)
                    if off or (ydm and tl < 0.72 * ydm) or ((max(q[1] for q in o) - H["tee"][1]) * H["k"] > 160 and tl < {3: 80, 4: 220, 5: 380}.get(H.get("par") or 4, 220)):
                        ty = max(q[1] for q in o) - PREVIEW_TEE_BOTTOM / H["k"]; xs = [q[0] for q in o if abs(q[1] - ty) < 25] or [pin[0]]
                        tee = [round((min(xs) + max(xs)) / 2), round(ty)]; tl2 = H["k"] * math.hypot(tee[0] - pin[0], tee[1] - pin[1])
                        if ydm and tl2 > 1: f = min(1.15, max(0.85, ydm / tl2)); tee = [round(pin[0] + (tee[0] - pin[0]) * f), round(pin[1] + (tee[1] - pin[1]) * f)]
                        print("  發球台改用輪廓估計:", c["short"], L.get("label") or "", H["h"], H["tee"], "→", tee, "原本", round(tl), "碼，Garmin", ydm); H["tee"] = tee; H["tee_est"] = 1
                keep.append(H)
                path = H["path"] = caddie_route(H["tee"], pin, H["k"], GEO.get(L["cid"], {}).get(str(H["h"]), {}), H.get("par"))
                for p in H["plays"]:
                    for sh in p["shots"][:-1]:                                                      # 每洞最後一筆的落點被設成旗桿，不能用
                        if sh[0] in CADDIE_BAG and abs(_path_offset((sh[2], sh[3]), path, H["k"])) <= 15 and sh[6] >= 40:      # 從中線附近打出去的球，落點偏離中線幾碼
                            lateral.setdefault(sh[0], []).append((_path_offset((sh[4], sh[5]), path, H["k"]), sh[6]))
            L["holes"] = keep
        c["layouts"] = [L for L in c["layouts"] if L["holes"]]
    courses = [c for c in courses if c["layouts"]]
    have = {L["cid"] for c in courses for L in c["layouts"]}
    for c in preview_courses():
        c["layouts"] = [L for L in c["layouts"] if L["cid"] not in have]
        if c["layouts"]: courses.append(c)
    for c in courses:
        for L in c["layouts"]:
            for H in L["holes"]:
                if "path" not in H: H["path"] = caddie_route(H["tee"], H["pin"], H["k"], GEO.get(L["cid"], {}).get(str(H["h"]), {}), H.get("par"))
    m = caddie_model(con)
    q = lambda v, f: v[min(len(v) - 1, int(len(v) * f))]
    pool = sorted(o / y for v in lateral.values() for o, y in v)                                    # 樣本少的球桿：用全部球桿「偏離 ÷ 距離」的比例
    m["lat"] = {c: [round(q(sorted(o for o, _ in v), 0.1)), round(q(sorted(o for o, _ in v), 0.5)), round(q(sorted(o for o, _ in v), 0.9)), len(v)] for c, v in lateral.items() if len(v) >= 20}
    m["latr"] = [round(q(pool, 0.1), 3), round(q(pool, 0.5), 3), round(q(pool, 0.9), 3)] if pool else [-0.15, 0, 0.15]
    print("左右偏差（碼，右為正）[十分位, 中位數, 九十分位, 球數]:", m["lat"], "比例:", m["latr"])
    def _rad(v):                                                                                    # 每一球落在「十分位到九十分位」橢圓的幾倍半徑上
        os_, ys = sorted(o for o, _ in v), sorted(y for _, y in v)
        oa, ob, ya, yb = q(os_, 0.1), q(os_, 0.9), q(ys, 0.1), q(ys, 0.9)
        return sorted(math.hypot((o - (oa + ob) / 2) / max(1, (ob - oa) / 2), (y - (ya + yb) / 2) / max(1, (yb - ya) / 2)) for o, y in v)
    rad = {c: _rad(v) for c, v in lateral.items() if len(v) >= 20}
    allr = sorted(r for v in rad.values() for r in v)
    cov = lambda v: [round(q(v, COVER_IN), 2), round(q(v, COVER_OUT), 2)]
    m["cov"] = {c: cov(v) for c, v in rad.items() if len(v) >= 40}                                  # 落點橢圓的倍率：[內圈, 外圈]
    m["covr"] = cov(allr) if allr else [0.66, 1.67]
    m["covp"] = [COVER_IN, COVER_OUT]
    print("落點範圍倍率 [內圈 %d%%, 外圈 %d%%]:" % (COVER_IN * 100, COVER_OUT * 100), m["cov"], "全部:", m["covr"], "（原本的橢圓涵蓋 %.0f%%）" % (100 * sum(1 for r in allr if r <= 1) / max(1, len(allr))))
    note = ("在圖上點一下，當成球現在的位置。系統算出離旗桿幾碼、判斷球位，再用你的歷史紀錄估計「用每一支桿，預期還要幾桿進洞」，建議數字最小的那一支。"
            "做法：①「還要幾桿」的表：你每一筆擊球之前的位置（離旗桿幾碼、什麼球位）→ 那一洞從這一桿起實際又用了幾桿，分組取平均並修成不遞減。"
            "② 每支桿的結果直接取你用這支桿打過的球：離旗桿在這支桿打得到的範圍內，取起點距離相近（±25%）的那些球實際的結果；超出範圍就取全揮桿的前進距離，算出落點再查表。"
            "瞄準線：沿著球道走（球道每 40 碼取一個中心點，從發球台連到旗桿），狗腿洞的距離是沿著球道量的。沿球道的長度比直線多出 12% 以上時，當成輪廓辨識有誤，改用直線。球離這條線超過 30 碼時也改成直接指向旗桿。"
            "每一桿下面的兩行是分支：「打得好」＝這支桿十球裡第九遠的距離、下一桿假設在球道；「打不好」＝十球裡第二短的距離、下一桿假設在長草；各自寫出剩幾碼、接哪一支、照常態還要幾桿。"
            "黃色區域是每一桿的落點範圍，不是一個點：前後是這支桿十球有八球的距離，左右是從球道中線附近打出去的球、落點偏離中線的十球有八球範圍（所以你的右曲會讓整個區域偏右）；黃色圓點是最常見的落點。左右的樣本不到 20 球的球桿，用全部球桿「偏離 ÷ 距離」的比例估計。"
            "路線：從球的位置開始，每一桿選預期桿數最低的球桿（和第二名的差距在誤差內、而第二名的球數多三倍以上時，選球數多的那一支），照它的常態距離前進，下一桿假設在球道，直到上果嶺，再加兩推。「打得好可上果嶺」＝這支桿十球裡最遠的那一球到得了。「你從這裡平均幾桿」是第一桿的預期桿數，通常比常態路線多，因為會有打壞的球。"
            "③ 預期桿數＝1＋這些結果的平均，± 是標準誤（含查表那張表本身的誤差）。兩支桿的差距小於誤差時不能說哪一支比較好。"
            f"資料：正規球場 {m['shots']} 筆擊球；沙坑樣本少，用「比長草多 {m['bunker']} 桿」估計；果嶺上平均 {m['green']} 推。"
            "「我在這裡，怎麼打？」用手機的定位找出你在哪個球場、哪一洞、圖上的哪個位置（每一洞的經緯度和圖上座標的對應，是用你歷次擊球的座標算出來的），再唸出同一句話；位置只在你的瀏覽器裡計算，不會傳到任何地方。限制：沒有考慮風、高低差、障礙物的罰桿，也沒有考慮左右偏差；旗桿位置是你上次打的那天的。球場輪廓是依 Garmin 地圖重新描的示意圖，球位判斷可能有誤，可以手動改。")
    return _caddie_sec(courses, m, note)

# 公開網站上桿弟「還要幾桿」的內建表（2026-12-18 晚上，使用者：網站上不放作者個人的東西）：不是任何人的紀錄，
# 是一般球友（一場約 100 桿）的估計值——形狀參考 Mark Broadie《Every Shot Counts》的業餘基準（離旗桿越遠越多、長草比球道多 0.15–0.3 桿），
# 整體調到約 100 桿的水準。自己的場次夠多（local_ui.js 的 MIN_E）就換成自己的。格式和 caddie_model 的 E 一樣：[離旗桿碼, 還要幾桿, 樣本數, 標準誤]；
# 樣本數寫 0（不是量的）、標準誤一律 0.12（和有紀錄時差不多，選桿的「差距在誤差內」才有意義）。
_GF = [(10, 2.7), (20, 2.9), (30, 3.05), (50, 3.3), (75, 3.55), (100, 3.75), (125, 3.95), (150, 4.15), (175, 4.35), (200, 4.55), (250, 4.95), (300, 5.3), (350, 5.65), (400, 6.0)]
GENERIC_E = {"F": [[d, y, 0, 0.12] for d, y in _GF],
             "R": [[d, round(y + (0.15 if d <= 50 else 0.2 if d <= 150 else 0.25), 2), 0, 0.12] for d, y in _GF],
             "T": [[d, y, 0, 0.12] for d, y in [(100, 3.6), (150, 3.95), (200, 4.4), (250, 4.8), (300, 5.0), (350, 5.3), (400, 5.65), (450, 6.0), (500, 6.3), (550, 6.6)]]}
GENERIC = {"E": GENERIC_E, "bunker": 0.3, "green": 2.1, "latr": [-0.15, 0, 0.15], "covr": [0.66, 1.67]}   # 沙坑比長草多 0.3 桿、果嶺上平均 2.1 推（一場約 38 推）、左右偏差和落點範圍用程式原本沒有資料時的預設

def public_caddie(courses=()):
    """公開網站的桿弟頁（2026-12-18）：不放任何人的打球紀錄，也不讀資料庫和手錶的 GPS（同一個 commit 在哪裡建都一樣，2026-12-22）。
    攻略引擎的表（「幾碼、什麼球位、還要幾桿」、沙坑、果嶺推桿、左右偏差和落點範圍的比例）是一般球友的估計值（GENERIC），各桿的樣本、球袋、今天的收縮、各桿的左右偏差是空的：
    沒有自己紀錄的人用「我設定的距離」，有紀錄的人由瀏覽器從這台裝置上的資料算（src/web/local_ui.js）。
    courses 平常是空的（球場由瀏覽器讀 data/course_model）；測試用的舊桿弟頁（MI_CADDIE_SRC=old）才放球場，拿掉每一洞歷次的擊球（plays）、打過幾場和最後一次的日期。"""
    for c in courses:
        c["n"] = 0; c["last"] = ""
        for L in c["layouts"]:
            for H in L["holes"]: H.pop("plays", None)
    G = json.loads(json.dumps(GENERIC))
    m = {"E": G["E"], "bunker": G["bunker"], "green": G["green"], "clubs": {}, "bag": [], "shots": 0, "today": {}, "half": CFG.get("caddie_recent_half", RECENT_HALF), "mishit": MISHIT_RATIO,
         "lat": {}, "latr": G["latr"], "cov": {}, "covr": G["covr"], "covp": [COVER_IN, COVER_OUT]}
    return _caddie_sec(list(courses), m, "")

def _caddie_sec(courses, m, note):
    m["lie"] = dict(CADDIE_LIE_DEF, **CFG.get("caddie_lie", {}))
    m["ref"] = bag_report()   # 球桿的分類、距離、在不在袋子裡：使用者自己在「我的球袋」設（mi-caddie-ref），這裡只給預設
    return {"id": "caddie", "title": "AI 桿弟（模擬器）", "note": note, "kind": "caddie", "data": courses, "model": m, "auto_hole": bool(CFG.get("caddie_auto_hole", False)), "arcs": bool(CFG.get("caddie_arcs", True)), "tilt": (CFG.get("swing_cfg") or {}).get("tilt") is not False, "table": {"head": [], "rows": []}}
