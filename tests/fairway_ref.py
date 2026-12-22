"""「開球上不上球道」的對照答案：照球場檔（data/course_model）的球道，用 Python 另外算一次（不共用網頁的程式），tests/fairway_node.js 拿來和 src/web/roundmap/roundmap.js 的 onFairway 逐球比。
題目：reports/author_data.json 每一場 Par 4、5 的一號木開球（起點、落點是球洞圖的像素），把記下來的 fw 拿掉、全部當成沒記。
定義：落在沙坑、水裡＝不是；落在描過的球道裡＝是（從 Garmin 球洞圖描的邊上放寬 5 碼）；沒有描過球道（沒畫、空拍自動找的、照預設推的）＝ null 沒有判斷；沒有下一桿、沒有距離＝ null。
用法：python3 tests/fairway_ref.py > 輸出.json    （不用資料庫、不用 data/raw/gps）
"""
import json, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src"))
from course_model import fmt
from report.coursedata import course_index, model_cad, MODEL_DIR

TOL = {"garmin": 5, "osm": 0, "manual": 0, "web": 0, "aerial": 0, "gps": 0}
IDX = course_index([]); CAD = {c["short"]: c for c in model_cad(IDX)}; SRC = {}

def polys(short, cid, h):
    """這一洞的圖框、每像素幾碼、{種類: [(來源, 像素多邊形)]}。沒有位置的洞回傳 None。"""
    if short not in SRC: SRC[short] = fmt.parse(open(os.path.join(MODEL_DIR, short + ".txt"), encoding="utf-8").read())
    M = SRC[short]; labs = [n["label"] for n in M["nines"]] or [""]; j = next((i for i, L in enumerate(CAD[short]["layouts"]) if L["cid"] == cid), None)
    if j is None: return None
    H = next((x for x in CAD[short]["layouts"][j]["holes"] if x["h"] == h and x.get("ll")), None); lab = CAD[short]["layouts"][j]["label"]
    Hm = next((x for x in M["holes"] if x["n"] == h and (len(labs) < 2 or x["nine"].replace("_", " ") == lab)), None)
    if not H or not Hm or any(it["kind"] == "todo" and "圖未確認" in it["note"] for it in Hm["items"]): return None
    ll = H["ll"]; px = lambda q: (math.floor(ll[2] * (q[1] - ll[1]) + ll[3] * (q[0] - ll[0]) + ll[4] + .5), math.floor(ll[5] * (q[1] - ll[1]) + ll[6] * (q[0] - ll[0]) + ll[7] + .5))
    out = {}
    for it in Hm["items"]:
        if it["kind"] in ("fairway", "sand", "water") and len(it["coords"]) >= 3: out.setdefault(it["kind"], []).append((it["src"], [px(q) for q in it["coords"]]))
    return H["k"], out

def winding(p, poly):
    """在不在多邊形裡：有號的交叉數（另外寫的，不是抄網頁那一段）。"""
    w = 0
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        s = (x2 - x1) * (p[1] - y1) - (p[0] - x1) * (y2 - y1)
        if y1 <= p[1] < y2 and s > 0: w += 1
        elif y2 <= p[1] < y1 and s < 0: w -= 1
    return w % 2 != 0

def edge(p, poly):
    best = 1e9
    for a, b in zip(poly, poly[1:] + poly[:1]):
        v = complex(b[0] - a[0], b[1] - a[1]); u = complex(p[0] - a[0], p[1] - a[1]); t = 0 if v == 0 else min(1, max(0, (u * v.conjugate()).real / abs(v) ** 2)); best = min(best, abs(u - t * v))
    return best

def judge(short, cid, h, p):
    G = polys(short, cid, h)
    if not G: return None
    k, g = G; F = [(s, q) for s, q in g.get("fairway", []) if s in TOL]
    if not F: return None
    if any(winding(p, q) for kd in ("sand", "water") for _, q in g.get(kd, [])): return False
    return any(winding(p, q) or edge(p, q) * k <= TOL[s] for s, q in F)

def main():
    out = []
    for r in json.load(open(os.path.join(ROOT, "reports/author_data.json"), encoding="utf-8"))["rounds"]:
        short = r["key"].split("|")[1]; g = r["x"]["gps"]; rec = {d["hole"]: d["fw"] for d in (g or {}).get("drive", [])}
        for c in (g or {}).get("holes", []):
            if not c["shots"] or c["shots"][0][1] != "d" or not (c["par"] or 0) >= 4: continue
            s = c["shots"][0]; real = len(c["shots"]) > 1 and s[6] > 0
            out.append({"key": r["key"], "n": c["n"], "fw": judge(short, c["cid"], c["h"], (s[4], s[5])) if real else None, "rec": rec.get(c["n"]), "garmin": s[7] != "" and (len(s) < 9 or s[8] != "site"), "short": short, "cid": c["cid"], "h": c["h"]})
    json.dump(out, sys.stdout, ensure_ascii=False)

if __name__ == "__main__": main()
