"""golfersplaza 的球場頁 → 我們自己格式的 _place 草稿（發球台、轉折點、旗桿）。

原則（使用者 2026-12-20）：只取「事實」——每洞標準桿、碼數、洞線上的幾個點、各色發球台位置、
文字描述（改寫成 shape，不照抄）。他們的網頁、圖、球友描的球道／沙坑／水多邊形只存在
~/golf_private/course_ref/<編號>/（不進版控），repo 裡只放我們自己格式的檔。
抓網頁要節制：不登入、不繞過限制、每頁一次、間隔 4 秒以上。

用法：
  python3 scripts/course_model/gp_import.py list                    # 列出站上全部（台灣）球場 id 和名稱
  python3 scripts/course_model/gp_import.py fetch 57 [id …|all]     # 抓頁面存 ~/golf_private/course_ref/<id>/（已存在就跳過）
  python3 scripts/course_model/gp_import.py draft 57 簡稱 [--hole 12,13] # 解析，印碼數檢查，寫 _place/<簡稱>.gp.txt 草稿（只放指定的洞）
  python3 scripts/course_model/gp_import.py merge 57 簡稱            # 只補我們缺位置的洞，接在 _place/<簡稱>.txt 後面
  python3 scripts/course_model/gp_import.py info 57                  # 只印名稱、每洞 par／碼數／有沒有洞線／tips
"""
import json, math, os, re, sys, time, urllib.request

REF = os.path.expanduser("~/golf_private/course_ref")
BASE = "https://www.golfersplaza.com"
UA = "mi-golf-lab course-data check (personal, low rate)"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "course_model", "_place")
YD = 1.09361


def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


def course_ids():
    h = get("/courses")
    return sorted(set(int(x) for x in re.findall(r'href="/course/(\d+)"', h)))


# 站上球場編號 → 我們的簡稱（站上有、我們沒有的：30 東方之星）
SHORT = {1: "臺灣", 2: "揮皇", 3: "大屯", 4: "北投國華", 5: "八里", 6: "美麗華", 7: "林口", 8: "幸福", 9: "東華", 10: "黃金海岸",
         11: "濱海", 12: "翡翠", 13: "台北", 14: "統帥", 15: "第一", 16: "永漢", 17: "長庚", 18: "東方", 19: "楊梅", 20: "揚昇",
         21: "桃園", 22: "龍潭", 23: "大溪", 24: "新竹", 25: "再興", 26: "山溪地", 27: "立益", 28: "老爺關西", 29: "旭陽",
         31: "寶山", 32: "皇家", 33: "全國", 34: "台中國際", 35: "鴻禧太平", 36: "霧峰", 37: "豐原", 38: "清泉崗", 39: "彰化",
         40: "台豐", 41: "南峰", 42: "中興新村", 43: "松柏嶺", 44: "棕梠湖", 45: "嘉光", 46: "斑芝花", 47: "嘉南", 48: "台南",
         49: "南寶", 50: "南一", 51: "觀音山", 52: "信誼", 53: "大崗山", 54: "海軍", 55: "大衛營", 56: "山湖觀", 57: "礁溪", 58: "花蓮"}


def folder(cid):
    d = os.path.join(REF, str(cid))
    for alt in (d,):
        if os.path.isdir(alt):
            return alt
    return d


def fetch(cid):
    """礁溪第一次存在 course_ref/礁溪/，之後一律用編號資料夾。"""
    d = os.path.join(REF, str(cid))
    if os.path.exists(os.path.join(d, "index.html")):
        return d
    os.makedirs(d, exist_ok=True)
    h = get("/course/%d" % cid)
    open(os.path.join(d, "index.html"), "w").write(h)
    g = parse_G(h)
    json.dump(g, open(os.path.join(d, "G.json"), "w"), ensure_ascii=False)
    return d


def parse_G(h):
    i = h.find("var G = ")
    if i < 0:
        return None
    s = i + len("var G = ")
    dec = json.JSONDecoder()
    try:
        return dec.raw_decode(h[s:])[0]
    except Exception:
        return None


def load(cid):
    d = os.path.join(REF, str(cid))
    if cid == 57 and not os.path.exists(os.path.join(d, "index.html")):
        d = os.path.join(REF, "礁溪")
    h = open(os.path.join(d, "index.html")).read()
    t = re.search(r"<title>([^<｜|]*)", h)
    return (t.group(1).strip() if t else ""), parse_G(h) or [], h


def hm(a, b):
    k = 111320.0
    return math.hypot((b[0] - a[0]) * k, (b[1] - a[1]) * k * math.cos(math.radians(a[0])))


def plen(pts):
    return sum(hm(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def simplify(pts, tol=8.0):
    """留下離起終點直線 tol 公尺以上的轉折點（遞迴挑最遠的）。"""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    best, bi = 0, -1
    L = hm(a, b) or 1
    for i in range(1, len(pts) - 1):
        p = pts[i]
        ax, ay = 0, 0
        bx = (b[1] - a[1]) * 111320 * math.cos(math.radians(a[0])); by = (b[0] - a[0]) * 111320
        px = (p[1] - a[1]) * 111320 * math.cos(math.radians(a[0])); py = (p[0] - a[0]) * 111320
        d = abs(bx * py - by * px) / L
        if d > best:
            best, bi = d, i
    if best < tol:
        return [a, b]
    return simplify(pts[:bi + 1], tol)[:-1] + simplify(pts[bi:], tol)


def holes(G):
    out = []
    for nine in G:
        for h in nine["holes"]:
            out.append((nine["name"], h))
    return out


def info(cid):
    title, G, _ = load(cid)
    print(cid, title)
    for nine, h in holes(G):
        geo = h.get("geo") or {}
        l = geo.get("l") or []
        n = plen(l) if len(l) > 1 else 0
        print("  %s %-4s par %s %4s碼  洞線 %s點 %4.0f碼  tips %s" % (nine, h["key"], h["par"], h["yards"], len(l), n * YD, len(h.get("tips") or [])))


def draft(cid, short, only=None):
    title, G, _ = load(cid)
    lines = ["# %s：golfersplaza 洞線（%s）取出的發球台、轉折點、旗桿；還沒疊空拍確認" % (short, title)]
    for nine, h in holes(G):
        no = keymap(short, h["key"])
        if only and str(no) not in only:
            continue
        geo = h.get("geo") or {}
        l = geo.get("l") or []
        if len(l) < 2:
            print("  %s: 沒有洞線，跳過" % no)
            continue
        pts = simplify([tuple(p) for p in l])
        d = plen(l) * YD
        off = (d / h["yards"] - 1) * 100 if h.get("yards") else 0
        flag = "  <-- 差超過 20%%" % () if abs(off) > 20 else ""
        print("  %s par%s 卡 %s 洞線 %.0f 碼 (%+.0f%%)%s" % (no, h["par"], h["yards"], d, off, flag))
        s = "%s tee %.7f,%.7f" % (no, *pts[0])
        for p in pts[1:-1]:
            s += " via %.7f,%.7f" % p
        s += " pin %.7f,%.7f | web mid | 路線起終點和轉折點取自公開的球場地圖（球友標的洞線）；還沒疊空拍確認" % pts[-1]
        lines.append(s)
    p = os.path.join(OUT, short + ".gp.txt")
    open(p, "w").write("\n".join(lines) + "\n")
    print("寫入", p)


AER = os.path.join("/home/milai/mi_golf_task", "data/aerial_local/tiles/nlsc")
TILE_URL = "https://wmts.nlsc.gov.tw/wmts/PHOTO2/default/GoogleMapsCompatible/{z}/{y}/{x}"


def _tile(lat, lon, z):
    n = 2 ** z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def tiles(cid, margin_m=120):
    """本機空拍圖磚（國土測繪中心 NLSC，不進版控）：洞線範圍外加 margin，z18 全部、z19 只抓果嶺附近。慢慢抓。"""
    title, G, _ = load(cid)
    pts = [tuple(p) for _, h in holes(G) for p in ((h.get("geo") or {}).get("l") or [])]
    ends = [tuple(((h.get("geo") or {}).get("l") or [None])[-1]) for _, h in holes(G) if (h.get("geo") or {}).get("l")]
    dlat = margin_m / 110540.0
    want = set()
    la0, la1 = min(p[0] for p in pts) - dlat, max(p[0] for p in pts) + dlat
    dlon = margin_m / (111320.0 * math.cos(math.radians(la0)))
    lo0, lo1 = min(p[1] for p in pts) - dlon, max(p[1] for p in pts) + dlon
    x0, y1 = _tile(la0, lo0, 18); x1, y0 = _tile(la1, lo1, 18)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            want.add((18, x, y))
    for la, lo in ends:
        gx0, gy1 = _tile(la - 45 / 110540, lo - 45 / 100000, 19); gx1, gy0 = _tile(la + 45 / 110540, lo + 45 / 100000, 19)
        for x in range(gx0, gx1 + 1):
            for y in range(gy0, gy1 + 1):
                want.add((19, x, y))
    todo = [t for t in sorted(want) if not os.path.exists(os.path.join(AER, str(t[0]), str(t[1]), "%d.jpg" % t[2]))]
    print(cid, title, "圖磚", len(want), "要抓", len(todo))
    for z, x, y in todo:
        d = os.path.join(AER, str(z), str(x)); os.makedirs(d, exist_ok=True)
        try:
            req = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={"User-Agent": "golf-map-research/1.0"})
            open(os.path.join(d, "%d.jpg" % y), "wb").write(urllib.request.urlopen(req, timeout=30).read())
        except Exception as e:
            print("  失敗", z, x, y, e)
        time.sleep(0.35)


def have_pos(short):
    """我們現在已經有位置的洞（_place 有 tee＋pin，或球場檔的洞有 pin）→ {洞標籤}。"""
    have = set()
    fp = os.path.join(OUT, short + ".txt")
    if os.path.exists(fp):
        for ln in open(fp, encoding="utf-8"):
            m = re.match(r"^(\S*?)(\d+) .*\btee .*\bpin ", ln)
            if m:
                have.add(m.group(1) + m.group(2))
    cm = os.path.join(OUT, "..", short + ".txt")
    if os.path.exists(cm):
        nine = None
        for blk in re.split(r"\n(?=hole )", open(cm, encoding="utf-8").read())[1:]:
            m = re.match(r"hole (\S+) par=\d(?: nine=(\S+))?", blk)
            if m and re.search(r"^pin \|", blk, re.M) and "todo 位置" not in blk:
                have.add((m.group(2) or "") + m.group(1))
    return have


def ours(short):
    """球場檔 data/course_model/<簡稱>.txt → {洞標籤: {par, yd:{色:碼}, tee:[lat,lon], pin:[lat,lon], src}}"""
    out = {}
    fp = os.path.join(OUT, "..", short + ".txt")
    for blk in re.split(r"\n(?=hole )", open(fp, encoding="utf-8").read())[1:]:
        m = re.match(r"hole (\S+) par=(\d)(?: nine=(\S+))?(.*)", blk.split("\n")[0])
        if not m:
            continue
        d = {"par": int(m[2]), "yd": {k: int(v) for k, v in re.findall(r"(\S+)=(\d+)", m[4]) if k != "hcp"}}
        for ln in blk.splitlines()[1:]:
            f = ln.split("|")
            c = re.search(r"(-?\d+\.\d+),(-?\d+\.\d+)", f[1]) if len(f) > 1 else None
            if ln.startswith("tee ") and c and "tee" not in d:
                d["tee"] = [float(c[1]), float(c[2])]; d["tsrc"] = (f[2].strip() if len(f) > 2 else "")
            elif ln.startswith("pin") and c:
                d["pin"] = [float(c[1]), float(c[2])]; d["psrc"] = (f[2].strip() if len(f) > 2 else "")
        out[(m[3] or "") + m[1]] = d
    return out


def cmp(cid, short, quiet=False):
    """站上和我們的球場檔逐洞比：par、碼數、發球台／旗桿位置差幾公尺。回傳每洞一個 dict。"""
    title, G, _ = load(cid)
    O = ours(short)
    rows = []
    for nine, h in holes(G):
        k = h["key"]; o = O.get(k); l = (h.get("geo") or {}).get("l") or []
        r = {"key": k, "par": h["par"], "yd": h["yards"], "o": o}
        if o is None:
            r["note"] = "我們沒有這一洞"
        else:
            r["opar"] = o["par"]; r["oyd"] = o["yd"]
            if o.get("pin") and len(l) > 1:
                r["dpin"] = hm(o["pin"], l[-1]); r["dtee"] = hm(o["tee"], l[0]) if o.get("tee") else None
                r["psrc"] = o.get("psrc", "")
        rows.append(r)
    for k in O:
        if k not in [h["key"] for _, h in holes(G)]:
            rows.append({"key": k, "note": "站上沒有這一洞"})
    if not quiet:
        for r in rows:
            print(" ", r["key"], {x: (round(v) if isinstance(v, float) else v) for x, v in r.items() if x not in ("key", "o")})
    return rows


def keymap(short, key):
    """站上洞標籤 → 我們的洞標籤（第一：阿諾前 n → Arnold n、阿諾後 n → Arnold 9+n、帕瑪同理）。"""
    if short == "第一":
        m = re.match(r"(阿諾|帕瑪)(前|後)(\d+)$", key)
        if m:
            return ("Arnold" if m[1] == "阿諾" else "Palmer") + str(int(m[3]) + (9 if m[2] == "後" else 0))
    pre = {"濱海": "右", "南一": "右", "大衛營": "右", "海軍": "X", "大崗山": "Hole_19"}
    if short in pre:
        return pre[short] + key
    if short == "彰化":
        m = re.match(r"([AB])(\d+)$", key)
        return str(int(m[2]) + (9 if m[1] == "B" else 0))
    return key


def cmpall(out=None):
    """全台比對：每座一段，par／碼數／位置有出入的洞列出來（給人和 PR 看）。回傳 {簡稱: rows}。"""
    res = {}
    for cid in sorted(SHORT):
        short = SHORT[cid]
        try:
            title, G, _ = load(cid)
        except Exception:
            continue
        O = ours(short)
        rows = []
        for nine, h in holes(G):
            k = keymap(short, h["key"]); o = O.get(k); l = (h.get("geo") or {}).get("l") or []
            r = {"key": k, "sk": h["key"], "par": h["par"], "yd": h["yards"], "sitelen": plen(l) * YD if len(l) > 1 else None}
            if o is None:
                r["miss"] = True
            else:
                r["opar"] = o["par"]; r["oyd"] = o["yd"]; r["opin"] = o.get("psrc", ""); r["otee"] = o.get("tsrc", "")
                if o.get("pin") and len(l) > 1:
                    r["dpin"] = hm(o["pin"], l[-1]); r["dtee"] = hm(o["tee"], l[0]) if o.get("tee") else None
                else:
                    r["nopos"] = True
            rows.append(r)
        res[short] = rows
    return res


def merge(cid, short, replace=None):
    """只補我們缺位置的洞：把草稿的行接在 _place/<簡稱>.txt 後面。replace＝要用站上的洞線取代的洞（逗號分隔，或 all）。"""
    title, G, _ = load(cid)
    have = have_pos(short)
    allk = [keymap(short, h["key"]) for _, h in holes(G)]
    rep = allk if replace == "all" else (replace.split(",") if replace else [])
    fp0 = os.path.join(OUT, short + ".txt")
    if rep and os.path.exists(fp0):                 # 要取代的洞：從 _place 拿掉舊的行，改用站上的
        kept = []
        for ln in open(fp0, encoding="utf-8").read().splitlines():
            m = re.match(r"^(\S*?\d+) ", ln)
            if m and m.group(1) in rep and not ln.startswith("#"):
                continue
            kept.append(ln)
        open(fp0, "w", encoding="utf-8").write("\n".join(kept) + "\n")
    miss = [k for k in allk if k not in have or k in rep]
    print(short, "缺位置的洞：", miss)
    if not miss:
        return
    fp = os.path.join(OUT, short + ".txt")
    old = open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""
    keep = []
    for ln in old.splitlines():
        m = re.match(r"^(\S+) todo ", ln)
        if m and m.group(1) in [x for x in miss] + [x for x in miss]:
            continue                                  # 這一洞補上位置了，舊的「還沒有位置」備註拿掉
        keep.append(ln)
    old = "\n".join(keep) + ("\n" if keep else "")
    draft(cid, short, miss)
    new = open(os.path.join(OUT, short + ".gp.txt"), encoding="utf-8").read()
    os.remove(os.path.join(OUT, short + ".gp.txt"))
    open(fp, "w", encoding="utf-8").write(old + ("\n" if old and not old.endswith("\n") else "") + new)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "list":
        for i in course_ids():
            print(i)
    elif a[0] == "fetch":
        ids = course_ids() if "all" in a[1:] else [int(x) for x in a[1:]]
        for i in ids:
            new = not os.path.exists(os.path.join(REF, str(i), "index.html"))
            try:
                fetch(i)
                print(i, "ok" if new else "已有")
            except Exception as e:
                print(i, "失敗", e)
            if new:
                time.sleep(4)
    elif a[0] == "info":
        info(int(a[1]))
    elif a[0] == "tiles":
        for i in a[1:]:
            tiles(int(i))
    elif a[0] == "cmp":
        cmp(int(a[1]), a[2])
    elif a[0] == "merge":
        merge(int(a[1]), a[2], a[a.index("--replace") + 1] if "--replace" in a else None)
    elif a[0] == "draft":
        only = None
        if "--hole" in a:
            only = a[a.index("--hole") + 1].split(",")
        draft(int(a[1]), a[2], only)
