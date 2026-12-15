"""場次頁：每一場的卡片、計分卡與展開後的細節（明細、距離、開球、揮桿圖）。"""
from .plan import *
from .rounds import _geofit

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
    for rid, date, course, cat, n, strokes, over, diff, short, fname in con.execute("SELECT round_id, date, course, category, holes_played, strokes, over_par, differential, course_short, file FROM rounds ORDER BY date DESC"):
        holes = []
        for seq, hole, par, st, putts, src, yd, pen, on, unrec in con.execute("SELECT seq, hole, par, strokes, putts, putts_source, length_yd, penalties, strokes_to_green, unrecorded FROM holes WHERE round_id=? ORDER BY seq", (rid,)):
            shots = con.execute("SELECT club, distance_yd, source, watch_club, hazard, to_pin_start_m FROM shots WHERE round_id=? AND seq=? AND shot_type != 'PUTT' ORDER BY shot_no", (rid, seq)).fetchall()
            miss = unrec or 0
            holes.append([hole, par, yd, [[c or "?", d, sr if sr == "site" else "", wc or "", hz or "", bad_shot(shots, k, MED, roles, MODE)] for k, (c, d, sr, wc, hz, _) in enumerate(shots)], putts, src == "estimated", st, pen or 0, on, miss])
        pv = [h[4] for h in holes if h[4] is not None]
        out.append({"date": date, "course": course, "short": short, "tag": tags.get(cat, ""), "cat": {"full_18": "full", "short_course": "short"}.get(cat, "partial"), "n": n, "strokes": strokes, "over": over, "hcp": diff,
                    "putts": sum(pv) if pv else None, "est": any(h[5] for h in holes), "holes": holes, "len": {seq: round(yd) for seq, yd in con.execute("SELECT seq, length_yd FROM holes WHERE round_id=? AND length_yd>0", (rid,))}, "clubs": club_table(rid), "gps": round_gps(fname), "site": (date, short) in merge_shots.caddie_files(), "parts": round_parts(fname)[0], "combo": round_parts(fname)[1]})
    note = "由新到舊排列，預設只列完整打完 18 洞的場次，上方按鈕可加入未打完與短球場的場次。每張卡片的柱子是每一洞超出標準桿幾桿（Par 是一小段綠色、Birdie 是往下的藍色），下面的紅點是三推以上的洞；綠色的數字代表達到目標（總桿 %d、推桿 %d、三推 %d 洞、爆桿 %d 洞以下）。點任一場看計分卡與細節。" % (PLAN_GOAL["score"], TARGET_ROUND_PUTTS, PLAN_THREE, PLAN_BLOW) + \
           "擊球欄是被手錶記錄到的擊球，依序為球桿與距離（碼）。沒有手錶紀錄的洞，推桿數由「總桿 − 記錄擊球 − 罰桿」推算。"
    return {"id": "rounds", "title": "場次", "note": note, "kind": "roundlist", "data": out, "targets": {"score": PLAN_GOAL["score"], "putts": TARGET_ROUND_PUTTS, "three": PLAN_THREE, "blow": PLAN_BLOW}, "table": {"head": [], "rows": []}}
