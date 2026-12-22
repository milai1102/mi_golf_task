"""場次頁：每一場的卡片、計分卡與展開後的細節（明細、回顧、開球、桿弟）。"""
from .plan import *

_CM = None
def round_area(short, layouts, n):
    """標題要寫的分區名：一場只打一個分區、那一區本身是 18 洞、這座球場有兩個以上的分區（第一的阿諾／帕瑪），才寫；其他空白。
    一場跨兩個九洞分區的，每九洞的標籤已經寫區名（round_parts），不在這裡。（local.js 的 section_roundlist 同一套）"""
    global _CM
    if _CM is None:
        from .coursedata import course_index
        _CM = {x["s"]: x["L"] for x in course_index([])}
    L = _CM.get(short) or []; lab = layout_labels(layouts)
    if len(L) < 2 or " / " in layouts or len(lab) != 1: return ""
    from site_round import garmin_layouts
    lay = garmin_layouts(); suf = layouts.split("~", 1)[-1].strip()                 # 分區用 Garmin 的名稱（「~ Left」）或球場檔的名稱（「~ 左」）認，和網頁一樣（南一 左、右各 18 洞）
    return lab[0] if any((lay.get(x["cid"]) == layouts or x["lb"].replace("_", " ") == suf) and len(x["h"]) >= 18 for x in L) else ""

def section_roundlist(con):
    tags = {"short_course": "小九洞", "partial": "未完成", "nine": "9 洞"}; out = []
    CLUBS = CFG.get("full_clubs", [])      # 「各桿距離」只列全揮桿的球桿
    order = [r[0] for r in con.execute("SELECT round_id FROM rounds WHERE category != 'short_course' ORDER BY date")]
    dist = {}
    for rid_, club_, yd_ in con.execute("SELECT round_id, club, distance_yd FROM shots WHERE distance_yd IS NOT NULL AND shot_type != 'PUTT'"): dist.setdefault((rid_, club_), []).append(yd_)
    def med(rids, club):
        d = sorted(x for r_ in rids for x in dist.get((r_, club), []))
        return [round(d[(len(d) - 1) // 2]), len(d)] if d else None
    def club_table(rid):
        prev = order[:order.index(rid)] if rid in order else order
        return [[c, med([rid], c), med(prev[-RECENT_N:], c), med(prev, c)] for c in CLUBS if med([rid], c)]
    roles = club_roles(); _dd = {}                                   # 每支桿的常態距離（中位數），明細表判斷打壞用
    for c_, d_ in con.execute("SELECT s.club, s.distance_yd FROM shots s JOIN rounds r USING(round_id) WHERE r.category != 'short_course' AND s.distance_yd > 0 AND s.shot_type != 'PUTT'"): _dd.setdefault(c_, []).append(d_)
    MED = {c_: sorted(v)[len(v) // 2] for c_, v in _dd.items() if len(v) >= 15}
    MODE = {c_: kde_mode(v) for c_, v in _dd.items() if len(v) >= 15}   # 鐵桿、鐵木桿「正常的距離」＝眾數
    for rid, date, course, cat, n, strokes, over, diff, short, fname, lays in con.execute("SELECT round_id, date, course, category, holes_played, strokes, over_par, differential, course_short, file, layouts FROM rounds ORDER BY date DESC"):
        holes = []
        for seq, hole, par, st, putts, src, yd, pen, on, unrec in con.execute("SELECT seq, hole, par, strokes, putts, putts_source, length_yd, penalties, strokes_to_green, unrecorded FROM holes WHERE round_id=? ORDER BY seq", (rid,)):
            shots = con.execute("SELECT club, distance_yd, source, watch_club, hazard, to_pin_start_m FROM shots WHERE round_id=? AND seq=? AND shot_type != 'PUTT' ORDER BY shot_no", (rid, seq)).fetchall()
            miss = unrec or 0
            holes.append([hole, par, yd, [[c or "?", d, sr if sr == "site" else "", wc or "", hz or "", bad_shot(shots, k, MED, roles, MODE)] for k, (c, d, sr, wc, hz, _) in enumerate(shots)], putts, src == "estimated", st, pen or 0, on, miss])
        pv = [h[4] for h in holes if h[4] is not None]
        out.append({"date": date, "course": course, "short": short, "area": round_area(short, lays or "", n), "tag": tags.get(cat, ""), "cat": {"full_18": "full", "short_course": "short"}.get(cat, "partial"), "n": n, "strokes": strokes, "over": over, "hcp": diff,
                    "putts": sum(pv) if pv else None, "est": any(h[5] for h in holes), "holes": holes, "len": {seq: round(yd) for seq, yd in con.execute("SELECT seq, length_yd FROM holes WHERE round_id=? AND length_yd>0", (rid,))}, "clubs": club_table(rid), "gps": round_gps(fname), "site": (date, short) in merge_shots.caddie_files(), "parts": round_parts(fname)[0], "combo": round_parts(fname)[1]})
    note = "由新到舊排列，預設只列完整打完 18 洞的場次，上方按鈕可加入未打完與短球場的場次。每張卡片的柱子是每一洞超出標準桿幾桿（Par 是一小段綠色、Birdie 是往下的藍色），下面的紅點是三推以上的洞；綠色的數字代表達到目標（總桿 %d、推桿 %d、三推 %d 洞、爆桿 %d 洞以下）。點任一場看計分卡與細節。" % (PLAN_GOAL["score"], TARGET_ROUND_PUTTS, PLAN_THREE, PLAN_BLOW) + \
           "擊球欄是被手錶記錄到的擊球，依序為球桿與距離（碼）。沒有手錶紀錄的洞，推桿數由「總桿 − 記錄擊球 − 罰桿」推算。"
    return {"id": "rounds", "title": "場次", "note": note, "kind": "roundlist", "data": out, "targets": {"score": PLAN_GOAL["score"], "putts": TARGET_ROUND_PUTTS, "three": PLAN_THREE, "blow": PLAN_BLOW}, "table": {"head": [], "rows": []}}

def my_course_table(cad):
    """「成績→我的」在手機上把桿弟的紀錄轉成場次卡片要用的球場資料（src/web/myrounds.js）。
    和 site_round.py 同一套定義：標準桿、洞長（公尺→碼）、旗桿經緯度、分區名稱；球場順序和桿弟頁一樣（桿弟的「簡稱|第幾個分區|洞號」照這個順序對回球場代碼）。"""
    from site_round import garmin_layouts, layout_name, hole_pin, hole_len_m
    names = {r.get("short") or r["name_zh"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data/raw/course_names.csv"), encoding="utf-8"))}
    lay = garmin_layouts(); out = []
    for c in cad["data"]:
        nm = names.get(c["short"]); Ls = []
        for L in c["layouts"]:
            hs = []
            for H in L["holes"]:
                m = hole_len_m(H) or (round(H["yd"] / 1.09361) if H.get("yd") else None); pin = hole_pin(H)      # 球場簡圖沒有位置的洞：洞長照計分卡、沒有旗桿
                hs.append([H["h"], H.get("par"), m, round(m * 1.09361) if m else None, list(pin) if pin else None, H.get("ll")])                # 第 5 格：這一洞的圖框（經緯度 → 像素），擊球路線、匯入的場次都用它換算
            ln = layout_name(L["cid"], L, nm, lay) if nm else ""
            Ls.append({"cid": L["cid"], "label": L.get("label") or "", "pl": layout_labels(ln) if nm else [], "holes": hs, "lname": ln})
        out.append({"short": c["short"], "name": nm["name_zh"] if nm else c.get("name") or c["short"], "layouts": Ls})
    # 新版（2026-12-18）在瀏覽器裡算成績頁和桿弟的「依紀錄」：差點要球場難度（src/ratings.py，和 build_db.py 同一份），桿弟的模型要球袋、距離分組、球位對照
    from ratings import load as load_ratings
    RT, MAN, LC = load_ratings(); used = {L["lname"] for c in out for L in c["layouts"]}
    rate = {"cards": {ln: list(RT[i]) for ln, i in LC.items() if ln in used}, "manual": {k: list(v) for k, v in MAN.items()}}
    return {"courses": out, "short_courses": CFG.get("short_courses", []), "roles": club_roles(), "driver": DRIVER, "sand": SAND_CLUB,
            "full": CFG.get("full_clubs", []), "recent": RECENT_N, "mishit": MISHIT_RATIO, "success": SUCCESS,
            "fairway": FAIRWAY, "woods": sorted(WOODS), "rate": rate,
            "cad": {"bag": CADDIE_BAG, "edges": CADDIE_EDGES, "lie": CADDIE_LIE, "half": CFG.get("caddie_recent_half", RECENT_HALF), "full": CFG.get("full_clubs", [])}}
