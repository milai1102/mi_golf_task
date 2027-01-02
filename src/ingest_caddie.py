"""把桿弟頁匯出的測試紀錄（caddie_log_*.json）轉成網站來源的原始資料：data/raw/caddie/YYYY-MM-DD_簡稱.json。

只留每一洞的成績（ON、推桿、第一推步數）和每一桿（球桿、按下去的時間、位置、球位、罰桿）；
整天的 GPS 軌跡和操作紀錄不存（那份測試紀錄不進公開的 repository）。
已經有同一天同一球場的檔案時，會整份換成新的（網站上的紀錄是使用者自己改過的最新版）。
「補登」的日子（事後補記，沒有 GPS）也算正式成績，洞資料標 post: 1；擊球位置是圖上的位置，時間是輸入的時間。

用法：python3 src/ingest_caddie.py caddie_log_2026-11-26.json
（先跑過 build_report.py：要用 reports/caddie.html 的球場資料把「球場簡稱|分區|洞號」對回 Garmin 的球場代碼與洞號）
"""
import json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMP_GREEN = 40      # 開始推桿的位置離圖上的旗桿，比第一推的步數多出幾碼以上＝臨時果嶺（myrounds.js 同一個數字；2026-12-25 實測：平常差 12 碼內，臨時果嶺差 74、80）

def caddie_data():
    """桿弟頁的球場資料（sec.data）。桿弟用球場簡圖（REPORT.cm，2026-12-18）時頁面裡只有索引，
    照網頁同一套轉法（node src/course_model/caddie_dump.js）從 data/course_model 轉回來，球場、分區的順序和桿弟頁一樣。"""
    p = os.path.join(ROOT, "reports/caddie.html"); s = open(p, encoding="utf-8").read()
    R = json.loads(re.search(r"const REPORT = (\{.*?\});\n", s, re.S).group(1))
    sec = [x for x in R["sections"] if x.get("kind") == "caddie"][0]
    if not sec["data"] and R.get("cm"):
        import subprocess
        sec["data"] = json.loads(subprocess.run(["node", os.path.join(ROOT, "src/course_model/caddie_dump.js"), p], capture_output=True, text=True, check=True).stdout)["data"]
    return sec["data"]

def caddie_courses():
    out = {}
    for c in caddie_data(): out.setdefault(c["short"], c)                 # 同一個簡稱有兩筆（第一：打過的＋預覽的帕瑪）時和桿弟頁一樣取第一筆
    return out

def caddie_holes():
    """{(球場代碼, 洞號): (球場, 分區, 洞)}，所有球場（同一個簡稱的每一筆都算）。"""
    return {(L["cid"], x["h"]): (c, L, x) for c in caddie_data() for L in c["layouts"] for x in L["holes"]}

def px_to_ll(ll, x, y):
    """球洞圖像素 → 經緯度（H.ll 的反函數）。"""
    lat0, lon0, a, b, c, d, e, f = ll
    det = a * e - b * d
    dlon = ((x - c) * e - b * (y - f)) / det; dlat = (a * (y - f) - d * (x - c)) / det
    return lat0 + dlat, lon0 + dlon

def best_fix(s):
    """按下去前最新的一筆（f）和按下去之後另外要的一筆（g），取誤差小的。
    f 太舊（第 4 個數字＝那一筆是幾秒前的，超過 30 秒：連續定位停了，2026-12-18 揚昇第 5、6 洞）就不用 f，只用 g。"""
    f = s.get("f")
    if f and len(f) > 3 and (f[3] or 0) > 30 and s.get("g") and s["g"][0] is not None: f = None
    c = [v for v in (s.get("g"), f) if v and v[0] is not None]
    if not c: return None
    v = min(c, key=lambda v: v[2] if len(v) > 2 and v[2] is not None else 999)
    return v[0], v[1], v[2] if len(v) > 2 else None

def days_of(L):
    """測試紀錄（或備份檔轉過來的同一種格式）→ {日期: (那一天的每一洞, 補登的洞)}。同一天兩邊都有：同一洞以正式為主，補登只補正式沒有的洞。"""
    live = {}                                                            # 正式：當天＋之前保留下來的幾天
    for d in [L.get("day") or {}] + list((L.get("days") or {}).values()):
        if d.get("day") and d.get("holes") and d["day"] not in live: live[d["day"]] = d
    if (L.get("view") or {}).get("holes"): print(f"預覽的紀錄 {len(L['view']['holes'])} 洞：只給參考，不匯入")
    post = {}                                                            # 補登：事後補記的日子（以前「模擬」轉過來的不算）
    for k, d in (L.get("post") or {}).items():
        if d.get("from") == "sim":
            if d.get("holes"): print(f"略過 {k}：以前模擬的紀錄")
            continue
        if d.get("holes"): post[d.get("day") or k] = d
    out = {}
    for date in sorted(set(live) | set(post)):
        a, b = live.get(date, {}).get("holes", {}), post.get(date, {}).get("holes", {})
        holes = dict(a); pk = set()
        for k, v in b.items():
            if k not in holes: holes[k] = v; pk.add(k)
        out[date] = (holes, pk)
    return out

def main(path):
    L = json.load(open(path, encoding="utf-8"))
    D = days_of(L)
    if not D: sys.exit("這份紀錄裡沒有任何一天的成績")
    for date, (holes, pk) in D.items():
        one(L, {"day": date, "holes": holes}, pk)

def one(L, day, post_keys=()):
    date = day.get("day"); holes = day.get("holes", {}); cids = L.get("cids") or {}
    C = caddie_courses(); AH = caddie_holes(); out = {}
    for key, v in holes.items():
        short, li, h = key.split("|")
        if key in cids and cids[key]: ck = cids[key]
        else:
            Lay = C[short]["layouts"][int(li)]; ck = f"{Lay['cid']}_{h}"
        cid, hn = ck.split("_")
        Hx = (AH.get((cid, int(hn))) or (None, None, None))[2]
        shots = []
        raw = [dict(x) for x in v.get("s", []) if isinstance(x, dict)]
        # 新版把下水／OB 記在打出去的那一桿（hz）；存檔照舊記在下一桿的球位（W／O1／O2）。先決定哪幾桿要移、各幾桿，再一次移：連續兩桿都罰時一邊移一邊蓋會少算一次（2026-12-27；myrounds.js 同一套）
        mv = [(s.get("pen") or {"W": 1, "O1": 1, "O2": 2}.get(s["hz"], 1)) if s.get("hz") and i + 1 < len(raw) and raw[i + 1].get("l") not in ("W", "O1", "O2") else 0 for i, s in enumerate(raw)]
        for i, n in enumerate(mv):
            if n: raw[i].pop("pen", None)
        for i, n in enumerate(mv):
            if n: raw[i + 1]["l"] = raw[i]["hz"]; raw[i + 1]["pen"] = (raw[i + 1].get("pen") or 0) + n
        for s in raw:
            fx = best_fix(s); src = "gps"; drag = None
            if s.get("mv") and fx and Hx and Hx.get("ll") and s.get("p"):     # 使用者在圖上自己拖過（認為 GPS 不對）：另存拖到的位置（drag），合併時用它；GPS 照留，用來和手錶對桿。圖框換過就不能用
                if s.get("fr") == ":".join(str(math.floor(v + 0.5)) for v in Hx["ll"][2:]):
                    la, lo = px_to_ll(Hx["ll"], *s["p"]); drag = [round(la, 6), round(lo, 6)]
                else: print(f"  {key} 第 {len(shots) + 1} 桿：拖過，但圖框換過了，照 GPS")
            if not fx and Hx and Hx.get("ll") and s.get("p"):        # 在圖上點的（補一桿）只有圖上位置
                la, lo = px_to_ll(Hx["ll"], *s["p"]); fx = (la, lo, None); src = "map"
            shots.append({k: val for k, val in {"club": s.get("c"), "t": s.get("t") or None, "lat": round(fx[0], 6) if fx else None, "lon": round(fx[1], 6) if fx else None,
                          "acc": fx[2] if fx else None, "pos": src if fx else None, "lie": s.get("l"), "pen": s.get("pen") or None,
                          "drag": drag, "ins": 1 if s.get("ins") else None, "auto": 1 if s.get("auto") else None, "est": 1 if s.get("est") else None}.items() if val is not None})
        pp = None                                                      # 開始推桿的點（不是一桿；上果嶺那一桿的落點）
        if isinstance(v.get("pp"), dict) and v["pp"].get("p"):
            q = v["pp"]; fx = best_fix(q); src = "gps"
            if not fx and Hx and Hx.get("ll"): la, lo = px_to_ll(Hx["ll"], *q["p"]); fx = (la, lo, None); src = "map"
            if fx: pp = {k: val for k, val in {"lat": round(fx[0], 6), "lon": round(fx[1], 6), "pos": src, "t": q.get("t") or None, "est": 1 if q.get("est") else None}.items() if val is not None}
        tp = None                                                      # 臨時果嶺（使用者 2026-12-25）：站在果嶺上記了位置、第一推沒幾步，離圖上的旗桿卻遠得多＝這一天的旗桿不在圖上的位置，就用開始推桿的位置；只算這一場，球場檔不動
        if pp and pp["pos"] == "gps" and v.get("steps") is not None and Hx:
            from site_round import hole_pin; from merge_shots import dist_m
            pin = hole_pin(Hx)
            if pin and dist_m((pp["lat"], pp["lon"]), pin) * 1.09361 - float(v["steps"]) > TEMP_GREEN: tp = {"lat": pp["lat"], "lon": pp["lon"]}
        out[ck] = {k: val for k, val in {"on": v.get("on"), "putts": v.get("putts"), "steps": v.get("steps"), "pen": v.get("pen") or None, "st": v.get("st"), "post": 1 if key in post_keys else None, "ed": v.get("ed"), "pp": pp, "tp": tp, "shots": shots}.items() if val is not None}
    short = next(iter(holes)).split("|")[0]
    dst = os.path.join(os.environ.get("MI_CADDIE_OUT") or os.path.join(ROOT, "data/raw/caddie"), f"{date}_{short}.json")   # 測試把 MI_CADDIE_OUT 設成暫存資料夾，絕不碰真的 data/raw/caddie（2026-12-18）
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump({"date": date, "course_short": short, "source": "mi-caddie", "exported": L.get("exported"), "holes": out},
              open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"寫入 {os.path.relpath(dst, ROOT)}：{len(out)} 洞、{sum(len(v.get('shots', [])) for v in out.values())} 桿")
    return dst

if __name__ == "__main__":
    for p in sys.argv[1:]: main(p)
