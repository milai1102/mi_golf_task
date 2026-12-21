"""桿弟的球場資料改用「MI 球場簡圖」（data/course_model/<簡稱>.txt，格式在 docs/guide/course_model.md）。

這裡只產生一份很小的索引（全台每一座球場：簡稱、全名、別名、地區、中心、九洞分區、每一洞的標準桿和計分卡碼數、有沒有位置），
寫進桿弟頁的 REPORT.cm。球場本身的位置、輪廓由瀏覽器在選到那一座時讀 .txt（src/web/caddie/coursedata.js），讀過的存在手機裡。

舊的資料（Garmin／空拍建的 REPORT.geo、隨網站附帶的空拍照片）不再上網站；只有回歸測試用環境變數 MI_CADDIE_SRC=old 產生一份舊的桿弟頁來比（tests/coursedata_node.js）。
"""
import csv, hashlib, math, os
from .common import ROOT, CFG
from . import twmap
_ZH = {"Arnold": "阿諾", "Palmer": "帕瑪", "Mountain": "青山", "Lake": "綠水"}   # 和 caddie.js 的 AREA_ZH 一樣（一個字的東西南北中左右不放，搜尋會撈到一堆）

MODEL_DIR = os.path.join(ROOT, "data/course_model")
TW_CSV = os.path.join(ROOT, "scripts/course_model/tw_courses.csv")
CADDIE_SRC = os.environ.get("MI_CADDIE_SRC") or "model"   # 只給測試比新舊


def _head(text):
    """只讀索引要的：球場層級的行、hole 行、每一洞有沒有發球台／旗桿／frame／todo。"""
    M = {"course": "", "name": "", "region": "", "garmin": [], "nines": [], "tees": [], "center": None, "boundary": None, "holes": []}
    H = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"): continue
        f = [x.strip() for x in line.split("|")]
        w = f[0].split(); kind = w[0]
        if kind == "hole":
            at = dict(t.split("=", 1) for t in w[2:] if "=" in t)
            H = {"n": int(w[1]), "par": int(at.pop("par")) if "par" in at else None, "nine": at.pop("nine", ""), "at": at, "k": set(), "todo": []}
            M["holes"].append(H); continue
        if H is None:
            if kind in ("course", "name", "region"): M[kind] = f[0][len(kind):].strip()
            elif kind == "garmin": M["garmin"] += w[1:]
            elif kind == "tees": M["tees"] = w[1:]
            elif kind == "nine":
                at = dict(t.split("=", 1) for t in w[2:] if "=" in t); M["nines"].append({"label": w[1] if len(w) > 1 else "", "cid": at.get("cid", "")})
            elif kind in ("center", "boundary") and len(f) > 1:
                M[kind] = [[float(a) for a in t.split(",")] for t in f[1].split()]
            continue
        if kind in ("tee", "pin", "frame") and len(f) > 1 and f[1] and kind not in H:
            H[kind] = [[float(a) for a in t.split(",")] for t in f[1].split()]
            if kind == "frame": H["fat"] = dict(t.split("=", 1) for t in w[1:] if "=" in t)
        if kind == "pin" and len(f) > 1 and f[1]: M.setdefault("pins", []).append([float(a) for a in f[1].split()[0].split(",")])
        if kind == "todo": H["todo"].append(line[4:].strip())
        else: H["k"].add(kind)
        if kind == "tee" and "yd" not in H:
            for t in w[1:]:
                if t.startswith("yd=") and t[3:].isdigit(): H["yd"] = int(t[3:])
    return M


def _card(M, H):
    """計分卡上的碼數：白梯 → 中間那一色 → 發球台那一行的 yd（和 fmt.main_yd 一樣）。"""
    c = {t: int(H["at"][t]) for t in M["tees"] if str(H["at"].get(t, "")).isdigit()}
    if c:
        if "白" in c: return c["白"]
        ts = [t for t in M["tees"] if t in c]; return c[ts[len(ts) // 2]]
    return H.get("yd")


def course_index(cad_courses):
    """REPORT.cm：[{s 簡稱, nm 全名, rg 地區, al 別名, co 縣市, tn 鄉鎮, z 四大區域（北部、中部、南部、東部、國外）, c 中心, bb 範圍（最小緯度, 經度, 最大緯度, 經度）, g Garmin 代碼, n 打過幾場, last 最後一次, hs 檔案指紋, sz 位元組, L 分區}]。
    分區 L：[{lb 名稱, cid, h: [[洞號, 標準桿, 碼數, 位置]]}]，位置 2＝有發球台和旗桿（給建議）、1＝圖未確認（只記 GPS）、0＝沒有位置（最低限度）。
    順序：打過的照現在桿弟的順序（最近打的在前），其他照地區、簡稱。"""
    played = {}
    for c in cad_courses or []:
        if c.get("n") and c["short"] not in played: played[c["short"]] = (len(played), c.get("n", 0), c.get("last", ""))
    al = {}
    if os.path.exists(TW_CSV):
        for r in csv.DictReader(open(TW_CSV, encoding="utf-8")):
            al[r["short"]] = [x for x in [r.get("county", ""), r.get("town", "")] + (r.get("match") or "").split("|") if x]
    out = []
    for fn in sorted(os.listdir(MODEL_DIR)):
        if not fn.endswith(".txt") or fn.startswith("_"): continue
        raw = open(os.path.join(MODEL_DIR, fn), "rb").read(); M = _head(raw.decode("utf-8")); s = M["course"] or fn[:-4]
        labs = [n["label"] for n in M["nines"]] or [""]
        L = [{"lb": lb, "cid": next((n["cid"] for n in M["nines"] if n["label"] == lb), "") or (M["garmin"][0] if not M["nines"] and M["garmin"] else ""), "h": []} for lb in labs]
        for H in M["holes"]:
            j = labs.index(H["nine"]) if H["nine"] in labs else 0
            pos = 0 if not ("tee" in H and "pin" in H) else 1 if any("圖未確認" in t for t in H["todo"]) else 2
            L[j]["h"].append([H["n"], H["par"] or 4, _card(M, H) or 0, pos])
        for x in L:
            if not x["cid"]: x["cid"] = f"cm:{s}:{x['lb'] or 0}"                # 沒有 Garmin 代碼的分區：自己編一個（只當 REPORT.geo 的鍵，存在 mi-caddie 裡）
        c = M["center"][0] if M["center"] else None
        if not c and M["boundary"]: b = M["boundary"]; c = [sum(p[0] for p in b) / len(b), sum(p[1] for p in b) / len(b)]
        if not c and M.get("pins"): b = M["pins"]; c = [sum(p[0] for p in b) / len(b), sum(p[1] for p in b) / len(b)]     # 沒有範圍（例如中油）：用旗桿的平均
        b = M["boundary"] or M.get("pins") or ([c] if c else None)
        bb = [round(min(p[0] for p in b), 6), round(min(p[1] for p in b), 6), round(max(p[0] for p in b), 6), round(max(p[1] for p in b), 6)] if b else None
        pl = played.get(s)
        co, tn = (al.get(s, []) + ["", ""])[:2]
        if co and co not in twmap.ZH.values(): co, tn = "", co                       # 第一格不是縣市（缺縣市的列）：當成鄉鎮
        if not co and c and 21.5 < c[0] < 26.5 and 118 < c[1] < 122.5: co = twmap.county_of(c[0], c[1])    # 沒寫縣市就用縣市界判斷
        zl = [_ZH[x["lb"]] for x in L if len(L) > 1 and x["lb"] in _ZH]           # 分區的中文名也搜得到（使用者 2026-12-21：搜「帕瑪」要找到第一）
        out.append({"s": s, "nm": M["name"], "rg": M["region"], "al": al.get(s, []) + [z for z in zl if z not in al.get(s, [])], "co": co, "tn": tn, "z": twmap.zone_of(co) or "國外", "c": [round(c[0], 5), round(c[1], 5)] if c else None, "bb": bb,
                    "g": M["garmin"], "n": pl[1] if pl else 0, "last": pl[2] if pl else "", "hs": hashlib.sha1(raw).hexdigest()[:10], "sz": len(raw), "L": L, "_o": pl[0] if pl else 999})
    out.sort(key=lambda x: (x["_o"], x["rg"], x["s"]))
    for x in out: x.pop("_o")
    return out


# ---------------------------------------------------------------- 「成績→我的」用的球場表（REPORT.cc），分區順序和桿弟頁一樣
MLAT, YD = 110540.0, 0.9144
def _mlon(lat): return 111320.0 * math.cos(math.radians(lat))
def _frame_ll(cs, size):
    (la0, lo0), (la1, lo1), (la2, lo2) = cs[:3]; u = (lo1 - lo0, la1 - la0); v = (lo2 - lo0, la2 - la0); det = u[0] * v[1] - u[1] * v[0]
    return [la0, lo0, size * v[1] / det, -size * v[0] / det, 0, -size * u[1] / det, size * u[0] / det, 0]
def _aim_ll(tee, pin, k):
    kx = _mlon(pin[0]); ex = (pin[1] - tee[1]) * kx; ny = (pin[0] - tee[0]) * MLAT; L = math.hypot(ex, ny) or 1; ux, uy = ex / L, ny / L; s = 1 / (k * YD)
    return [pin[0], pin[1], s * kx * uy, -s * MLAT * ux, 365, -s * kx * ux, -s * MLAT * uy, 110]
def _px(ll, lat, lon): return (ll[2] * (lon - ll[1]) + ll[3] * (lat - ll[0]) + ll[4], ll[5] * (lon - ll[1]) + ll[6] * (lat - ll[0]) + ll[7])
def _dist_m(a, b): return math.hypot((a[1] - b[1]) * _mlon((a[0] + b[0]) / 2), (a[0] - b[0]) * MLAT)

def model_cad(index):
    """和瀏覽器（coursedata.js 的 toCaddie）同一套：每座球場的分區、每一洞的 h、par、tee、pin（像素）、k、ll、pll。
    沒有位置的洞只有 h、par、yd（給 my_course_table：洞長照計分卡、沒有旗桿）。有位置的洞也帶 yd（發球台那一行的 yd → 計分卡，和 coursedata.js 一樣）：
    洞長照計分卡（site_round.hole_len_m，#369），「成績→我的」和 Python 的場次才會一樣。"""
    out = []
    for x in index:
        M = _head(open(os.path.join(MODEL_DIR, x["s"] + ".txt"), encoding="utf-8").read()); labs = [n["label"] for n in M["nines"]] or [""]
        Ls = [{"cid": L["cid"], "label": L["lb"].replace("_", " "), "holes": []} for L in x["L"]]
        for H in M["holes"]:
            j = labs.index(H["nine"]) if H["nine"] in labs else 0
            if "tee" in H and "pin" in H:
                t, p = H["tee"][0], H["pin"][0]
                if "frame" in H: ll = _frame_ll(H["frame"], int(H["fat"].get("size", 730))); k = float(H["fat"]["k"])
                else: k = round(max(0.3, _dist_m(t, p) / YD / 540), 4); ll = _aim_ll(t, p, k)
                Ls[j]["holes"].append({"h": H["n"], "par": H["par"] or 4, "yd": H.get("yd") or _card(M, H), "k": k, "ll": ll, "pll": p, "tee": [round(v) for v in _px(ll, *t)], "pin": [round(v) for v in _px(ll, *p)]})
            else: Ls[j]["holes"].append({"h": H["n"], "par": H["par"] or 4, "yd": _card(M, H) or H.get("yd")})
        Ls = [L for L in Ls if L["holes"]]
        if Ls: out.append({"short": x["s"], "name": x["nm"], "layouts": Ls})
    return out

MIG_COURSES = ("第一",)   # 舊版桿弟把兩個分區放在同一個鍵（簡稱|0|洞）的球場：第一 阿諾／帕瑪原本是兩筆「第一」、「第一（新）」，手機上的紀錄都存成 第一|0|洞

def mig_anchors():
    """手機上舊紀錄搬到正確分區用的：{簡稱: [分區 0 的 [[洞, 發球台緯度, 經度, 旗桿緯度, 經度], …], 分區 1 的 …]}（caddie.js 的 migSplit）。"""
    out = {}
    for short in MIG_COURSES:
        f = os.path.join(MODEL_DIR, short + ".txt")
        if not os.path.exists(f): continue
        M = _head(open(f, encoding="utf-8").read()); labs = [n["label"] for n in M["nines"]]
        if len(labs) < 2: continue
        L = [[] for _ in labs]
        for H in M["holes"]:
            if "tee" in H and "pin" in H and H["nine"] in labs:
                t, p = H["tee"][0], H["pin"][0]; L[labs.index(H["nine"])].append([H["n"], round(t[0], 6), round(t[1], 6), round(p[0], 6), round(p[1], 6)])
        out[short] = L
    return out
