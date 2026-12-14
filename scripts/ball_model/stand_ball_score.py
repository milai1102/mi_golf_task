"""站位偵測＋腳前方的球：讀快取（stand_ball_cache.py）算答案、試找球的方法、打分數，幾秒鐘一輪。

答案（第三版）：真的球在站姿那一格、擊球前 0.2 秒都在原地，擊球後 0.5、1.0 秒都不見了。
  逐點算 V = min(站姿, 擊球前) − max(擊球後 0.5, 擊球後 1.0)（灰階），四格任何一格的人形範圍都不算；
  V 大的一塊、大小和形狀像一顆球（直徑約站姿高度 1.5–6%），最強的那一塊＝答案；第二強的也差不多強（> 0.6 倍）就算看不清楚，不打分數。
找球的方法（--method）：
  pred   身高比例推的位置附近最像球的白點
  near   雙手正下方、腳的高度附近最像球的白點（見 find_near）
打分數：找到的點離答案不到 0.04 個站姿高度（約一顆半球）＝對。

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_score.py [--method near] [--sheet 輸出資料夾] [--only 片段]
"""
import glob, json, os, sys
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from stand_ball_check import SW

CACHE = os.path.join(SW, "eval/stand_cache")
OK_ERR = 0.04


def load(f):
    z = np.load(f)
    d = {k: z[k] for k in z.files if k != "meta"}
    d["meta"] = json.loads(str(z["meta"]))
    return d


def comps(mask, dmin, dmax):
    n, lab, st, cen = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        d = (w + h) / 2
        if dmin <= d <= dmax and a >= 0.4 * w * h and max(w, h) <= 2.2 * min(w, h):
            out.append(dict(i=i, x=float(cen[i][0]), y=float(cen[i][1]), d=float(d), a=int(a), lab=lab))
    return out


def truth(d):
    m = d["meta"]
    g = {k: cv2.cvtColor(d[k], cv2.COLOR_BGR2GRAY).astype(np.float32) for k in ("addr", "pre", "post1", "post2")}
    V = np.minimum(g["addr"], g["pre"]) - np.maximum(g["post1"], g["post2"])
    person = np.zeros(V.shape, bool)
    for k in ("m_addr", "m_pre", "m_post1", "m_post2"):
        person |= d[k].astype(np.float32) > 0.3
    db = m["h"] * 0.029
    person = cv2.dilate(person.astype(np.uint8), np.ones((max(3, int(db)), max(3, int(db))), np.uint8)) > 0
    on = (V > 30) & ~person
    on = cv2.morphologyEx(on.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    cs = comps(on, db * 0.5, db * 2.2)
    ga = g["addr"]
    kk = max(5, int(db * 4) | 1)
    bga = cv2.blur(ga, (kk, kk))
    keep = []
    for c in cs:
        sel = c["lab"] == c["i"]
        c["s"] = float(V[sel].sum())
        # 站姿那一格裡要像一顆白球：夠亮、比周圍亮（影子移走的地方不會比周圍亮）
        bright, lift = float(ga[sel].mean()), float((ga[sel] - bga[sel]).mean())
        del c["lab"]
        if bright > 110 and lift > 12:
            keep.append(c)
    cs = keep
    cs.sort(key=lambda c: -c["s"])
    if not cs:
        return None, "沒有"
    if len(cs) > 1 and cs[1]["s"] > 0.6 * cs[0]["s"]:
        return None, "兩個以上"
    return cs[0], "有"


def white_blobs(img, person, db):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = max(5, int(db * 4) | 1)
    bg = cv2.blur(g, (k, k))
    on = (g - bg > 20) & (g > 120) & ~person
    cs = comps(on, db * 0.4, db * 2.5)
    for c in cs:
        c["bright"] = float(g[c["lab"] == c["i"]].mean())
        del c["lab"]
    return cs


def find(d, method):
    m = d["meta"]
    db = m["h"] * 0.029
    person = cv2.dilate((d["m_addr"].astype(np.float32) > 0.3).astype(np.uint8), np.ones((max(3, int(db)), max(3, int(db))), np.uint8)) > 0
    cs = white_blobs(d["addr"], person, db)
    loc = lambda q: (q[0] - m["x0"], q[1] - m["y0"])
    if not cs:
        if method == "pred":
            px, py = loc(m["pred"])
            return dict(x=px, y=py), cs
        return None, cs
    if method == "pred":  # 和網頁 stand.js 同一套：推的位置 0.2 個站姿高度內最近的白點，沒有就用推的位置
        px, py = loc(m["pred"])
        c = min(cs, key=lambda c: np.hypot(c["x"] - px, c["y"] - py))
        return (c if np.hypot(c["x"] - px, c["y"] - py) < 0.2 * m["h"] else dict(x=px, y=py)), cs
    if method == "near":
        hx, hy = loc(m["hands"])
        fx, fy = loc(m["feet"])
        side = m["side"]
        # 球在手的外側、腳的高度附近：離手的水平距離 0–0.7 個身高（往球那一側），高度在腳上方 0.25 個身高以內、腳下方 0.08 以內
        def ok(c):
            dx = (c["x"] - hx) * side
            return -0.05 * m["h"] <= dx <= 0.7 * m["h"] and fy - 0.25 * m["h"] <= c["y"] <= fy + 0.08 * m["h"]
        cc = [c for c in cs if ok(c)] or cs
        # 最靠近「手往下到腳的高度」那一點
        tx, ty = hx + side * 0.12 * m["h"], fy - 0.06 * m["h"]
        return min(cc, key=lambda c: np.hypot(c["x"] - tx, (c["y"] - ty) * 1.5)), cs
    if method == "club":
        e = club_end(d, person)
        if e is None:
            return None, cs
        d["meta"]["end"] = e
        return min(cs, key=lambda c: np.hypot(c["x"] - e[0], c["y"] - e[1])), cs
    raise ValueError(method)


def club_end(d, person):
    """從雙手往下找桿身（人形範圍裡的點不算），桿身末端＝桿頭；末端要在腳的高度附近"""
    m = d["meta"]
    g = cv2.GaussianBlur(cv2.cvtColor(d["addr"], cv2.COLOR_BGR2GRAY), (3, 3), 0).astype(np.float32)
    Hh, Ww = g.shape
    hx, hy = m["hands"][0] - m["x0"], m["hands"][1] - m["y0"]
    fy = m["feet"][1] - m["y0"]
    side, h = m["side"], m["h"]
    k = max(2.0, 0.006 * h)
    def at(x, y):
        xi, yi = int(round(x)), int(round(y))
        return (g[yi, xi], person[yi, xi]) if 0 <= xi < Ww and 0 <= yi < Hh else (np.nan, True)
    def con(th, t):
        dx, dy = side * np.sin(th), np.cos(th)
        x, y = hx + dx * t, hy + dy * t
        c, pm = at(x, y)
        if pm:
            return None
        a1, _ = at(x + dy * k, y - dx * k)
        a2, _ = at(x - dy * k, y + dx * k)
        v = c - (a1 + a2) / 2
        return abs(v) if not np.isnan(v) else None
    best = (None, -1, 0)
    for deg in np.arange(-20, 80, 1.0):
        th = np.radians(deg)
        Lt = (fy - hy) / max(0.2, np.cos(th))
        vals = [con(th, t) for t in np.arange(0.1 * Lt, 1.0 * Lt, max(1.0, Lt / 150))]
        vals = [v for v in vals if v is not None]
        if len(vals) < 15:
            continue
        sc = float(np.percentile(vals, 40))
        if sc > best[1]:
            best = (th, sc, Lt)
    th, sc, Lt = best
    if th is None:
        return None
    dx, dy = side * np.sin(th), np.cos(th)
    thr = max(5.0, 0.45 * sc)
    end, miss = None, 0
    for t in np.arange(0.3 * Lt, 1.35 * Lt, 1.0):
        y = hy + dy * t
        if y > fy + 0.12 * h:
            break
        v = con(th, t)
        if v is not None and v >= thr:
            end, miss = t, 0
        else:
            miss += 1
            if miss > max(4, int(0.012 * h)):
                break
    if end is None:
        return None
    return [hx + dx * end, hy + dy * end]


if __name__ == "__main__":
    method = sys.argv[sys.argv.index("--method") + 1] if "--method" in sys.argv else "near"
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    rows = []
    for f in sorted(glob.glob(os.path.join(CACHE, "*.npz"))):
        if only and only not in f:
            continue
        d = load(f)
        m = d["meta"]
        t, tw = truth(d)
        b, cs = find(d, method)
        r = dict(file=os.path.basename(f), club=m["club"], key=m["key"], hit=m["hit"], truth=tw, n=len(cs))
        if t:
            r["t"] = [t["x"], t["y"]]
        if b:
            r["b"] = [b["x"], b["y"]]
        if m.get("end"):
            r["e"] = m["end"]
        if t and b:
            r["err"] = float(np.hypot(b["x"] - t["x"], b["y"] - t["y"]) / m["h"])
        rows.append(r)
    idx = json.load(open(os.path.join(CACHE, "index.json")))
    nostance = [x for x in idx if x.get("why")]
    print(f"方法 {method}；對＝離答案 < {OK_ERR} 個站姿高度")
    print(f"{'球桿':8}{'揮桿':>5}{'站姿':>5}{'有答案':>7}{'對':>5}{'對的比例':>9}   答案看不清楚")
    for c in sorted(set(r["club"] for r in rows)) + ["全部"]:
        R = [r for r in rows if c == "全部" or r["club"] == c]
        ns = sum(1 for x in nostance if c == "全部" or x.get("club", x["key"].split("/")[0]) == c)
        T = [r for r in R if "err" in r or r["truth"] == "有"]
        ok = sum(1 for r in T if r.get("err", 9) < OK_ERR)
        tw = {}
        for r in R:
            if r["truth"] != "有":
                tw[r["truth"]] = tw.get(r["truth"], 0) + 1
        print(f"{c:8}{len(R) + ns:>5}{len(R):>5}{len(T):>7}{ok:>5}{(ok / len(T) * 100 if T else float('nan')):>8.0f}%   {tw}")
    json.dump(rows, open(os.path.join(SW, f"eval/stand_score_{method}.json"), "w"), ensure_ascii=False, indent=0)
    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]
        os.makedirs(out, exist_ok=True)
        CELL, COLS = 240, 6
        R = sorted(rows, key=lambda r: (r["club"], r["key"], r["hit"]))
        for pg in range(0, len(R), 24):
            sheet = np.full((4 * (CELL + 4), COLS * (CELL + 4), 3), 25, np.uint8)
            for i, r in enumerate(R[pg:pg + 24]):
                d = load(os.path.join(CACHE, r["file"]))
                im = d["addr"].copy()
                k = CELL / im.shape[0]
                im = cv2.resize(im, (CELL, CELL))
                db = max(4, int(d["meta"]["h"] * 0.029 * k))
                if "t" in r:
                    cv2.circle(im, (int(r["t"][0] * k), int(r["t"][1] * k)), db * 2, (0, 0, 255), 2)
                if "e" in r:
                    cv2.circle(im, (int(r["e"][0] * k), int(r["e"][1] * k)), 3, (255, 120, 0), -1)
                if "b" in r:
                    cv2.circle(im, (int(r["b"][0] * k), int(r["b"][1] * k)), int(db * 1.2), (0, 170, 255), 2)
                y, x = (i // COLS) * (CELL + 4), (i % COLS) * (CELL + 4)
                sheet[y:y + CELL, x:x + CELL] = im
                lab = f"{pg + i + 1} {r['club']} {'OK' if r.get('err', 9) < OK_ERR else ('?' if r['truth'] != '有' else 'X')}"
                cv2.putText(sheet, lab, (x + 4, y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 4)
                cv2.putText(sheet, lab, (x + 4, y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
            cv2.imwrite(os.path.join(out, f"sheet_{pg // 24 + 1:02d}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
