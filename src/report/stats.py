"""統計圖表的區塊：球桿距離、總桿趨勢、各洞型丟的桿數（統計頁只留這三張，使用者 2026-12-19）。每個 section_xxx(con) 回傳一張圖的資料。"""
from .common import *

RECENT_N = 10   # 「最近」＝最近 10 場
MISHIT_RATIO = 0.7   # 打壞：距離低於該桿中位數的 70%
TARGET_OVER = 1.0    # 每洞超出標準桿的目標：+1（18 洞都 +1 就是總桿 90）
TARGET_ROUND_PUTTS = 40   # 現階段目標：每場推桿 40 以下（使用者 2026-11-15 訂）

def section_club_distance(con):
    role = lambda c, R=club_roles(): R.get(c, "full")
    recent = {r[0] for r in con.execute("SELECT round_id FROM rounds ORDER BY date DESC LIMIT 10")}
    rows = con.execute("""SELECT club, distance_yd, shot_type, round_id FROM shots
        WHERE shot_type != 'PUTT' AND distance_yd IS NOT NULL AND club NOT IN ('','Putter','已刪除球桿','未知球桿')""").fetchall()
    by, by_recent = {}, {}
    for club, yd, st, rid in rows:
        # 切球用的桿本來就是做這件事，全部計入；其他的桿排除 Garmin 標成切球／救球的擊球
        if role(club) != "chip" and st in ("CHIP", "RECOVERY"): continue
        if rid in recent: by_recent.setdefault(club, []).append(yd)
        by.setdefault(club, []).append(yd)
    data, skipped = [], []
    for club, a in by.items():
        if len(a) < MIN_N: skipped.append(f"{club}（{len(a)} 桿）"); continue
        data.append({"club": club, "role": role(club), "type": club_type(club), "group": TYPE_LABEL[club_type(club)], "n": len(a), "pts": sorted(a), "p5": round(pct(a, .05)), "p95": round(pct(a, .95)), "p10": round(pct(a, .1)), "q1": round(pct(a, .25)), "med": round(pct(a, .5)),
                     "q3": round(pct(a, .75)), "p90": round(pct(a, .9)), "mean": round(statistics.mean(a)), "mode": kde_mode(a),
                     "min": min(a), "max": max(a)})
    data.sort(key=lambda d: (list(TYPE_LABEL).index(d["type"]), -d["med"]))
    total = sum(len(a) for a in by.values())          # 使用比例的分母：所有球桿的擊球（不含推桿）
    for d in data:
        d["share"] = round(100 * d["n"] / total)
        d["success"] = round(100 * sum(1 for v in d["pts"] if v >= SUCCESS * d["mode"]) / d["n"])   # 成功率：打到眾數的 90% 以上
        rc = by_recent.get(d["club"], []); total_recent = sum(len(a) for a in by_recent.values())
        d["share10"] = round(100 * len(rc) / total_recent)
        d["success10"] = round(100 * sum(1 for v in rc if v >= SUCCESS * d["mode"]) / len(rc)) if len(rc) >= MIN_N else None   # 近 10 場不到 10 桿不算
    note = "切球用的桿（「我的球袋」設的）成功率是另一種定義：每一洞第一次在離旗桿 60 碼內切球，只切一次就上果嶺的比例，不分球桿，共用一個數字（切上果嶺）。" \
           "近 10 場的兩列只算最近 10 場，箭頭代表和全部場次相比升或降 3 個百分點以上；近 10 場不到 10 桿的球桿不算成功率。使用率＝該桿佔全部擊球的比例。成功率＝該桿打到眾數的 90% 以上的比例。粗體數字是眾數（最常打出的距離，由核密度估計的最高點求得），細線旁的小字是中位數。平均會被打壞的球拉低，所以不標在圖上。" \
           "色條每格 10 碼，顏色是球落在該距離的機率（以該桿最高的一格為紅）。色條只畫成功的範圍（眾數的 90% 以上，到第 95 百分位為止），彩色的點是成功的球，灰點是沒成功的球。" \
           "每洞最後一筆被記錄的擊球，Garmin 不知道落點，會當成打到旗桿，所以那一桿的距離其實是「擊球點到旗桿」的距離。" \
           "照種類分成木桿、鐵木桿、鐵桿、挖起桿。切球用的桿全部計入，其他的桿排除切球與救球，所以兩種的距離不能互相比較。"
    if skipped: note += f" 樣本不足 {MIN_N} 桿未列入：{'、'.join(skipped)}。"
    cols = [("club", "球桿"), ("share", "使用率 %"), ("share10", "近 10 場使用率 %"), ("success", "成功率 %"), ("success10", "近 10 場成功率 %"), ("n", "桿數"), ("mode", "眾數"), ("p5", "5%"), ("q1", "25%"), ("med", "中位數"), ("q3", "75%"), ("p95", "95%"), ("mean", "平均")]
    # 切球用的桿打多遠是自己決定的，「打到眾數的 90%」沒有意義；改用不分球桿的「切球一次上果嶺」比例，共用一個數字
    past, rec = section_chip_once(con)["data"]["cols"]
    for d in data:
        if d["role"] == "chip":
            d["success"] = round(100 * (past["x"] + rec["x"]) / (past["n"] + rec["n"])); d["success10"] = round(rec["v"]); d["grouped"] = True
    table = {"head": [label for _, label in cols], "rows": [["—" if d[k] is None else d[k] for k, _ in cols] for d in data]}
    return {"id": "club-distance", "title": "各球桿擊球距離（碼）", "note": note, "kind": "box", "data": data, "table": table}

CHIP_MAX_YD = 60   # 「切球」：離旗桿 60 碼內、不在果嶺也不在沙坑的擊球

def wilson(x, n, z=1.96):
    """比例的 95% 信賴區間（Wilson），回傳百分比 (下限, 上限)。"""
    p = x / n; den = 1 + z * z / n; ctr = (p + z * z / (2 * n)) / den
    hw = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / den
    return round(100 * (ctr - hw)), round(100 * (ctr + hw))

def section_chip_once(con):
    import math
    recent = {r[0] for r in con.execute("SELECT round_id FROM rounds ORDER BY date DESC LIMIT ?", (RECENT_N,))}
    rows = con.execute("""SELECT s.round_id, s.seq, s.shot_no, s.end_lie, h.strokes, COALESCE(h.penalties, 0),
            (SELECT MAX(shot_no) FROM shots x WHERE x.round_id = s.round_id AND x.seq = s.seq AND x.shot_type != 'PUTT')
        FROM shots s JOIN holes h USING(round_id, seq) JOIN rounds r USING(round_id)
        WHERE r.category != 'short_course' AND s.shot_type != 'PUTT' AND s.start_lie NOT IN ('Green', 'Bunker')
          AND s.to_pin_start_m * 1.09361 <= ? ORDER BY s.round_id, s.seq, s.shot_no""", (CHIP_MAX_YD,)).fetchall()
    holes = {}
    for rid, seq, no, end_lie, strokes, pen, last in rows: holes.setdefault((rid, seq), []).append((no, end_lie, strokes - no - pen, last))
    res = {False: [], True: []}
    for (rid, seq), chips in holes.items():
        no, end_lie, after, last = chips[0]
        # 0 = 一次上果嶺：這一洞只切一次，而且落點在果嶺；1 = 手錶記到第二次切球；2 = 其他（落點不在果嶺）
        res[rid in recent].append(1 if len(chips) > 1 else 0 if (no == last and end_lie == "Green") else 2)
    cols = []
    for key, label in ((False, "過去"), (True, f"最近 {RECENT_N} 場")):
        a = res[key]; x = a.count(0); lo, hi = wilson(x, len(a))
        cols.append({"label": label, "n": len(a), "x": x, "top": f"95% 信賴區間 {lo}–{hi}%", "sub": f"{len(a)} 洞",
                     "p": [round(100 * a.count(k) / len(a), 1) for k in (0, 1, 2)]})
    (n1, x1), (n2, x2) = [(c["n"], c["x"]) for c in cols]; pp = (x1 + x2) / (n1 + n2)
    z = (x2 / n2 - x1 / n1) / math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)); pv = math.erfc(abs(z) / math.sqrt(2))
    labels = ["一次上果嶺", "切了兩次以上", "其他"]
    note = f"對象：每一洞第一次在離旗桿 {CHIP_MAX_YD} 碼內、不在果嶺也不在沙坑的擊球，不分球桿。不含中油短球場。" \
           "「一次上果嶺」＝這一洞只記錄到這一次切球，而且落點在果嶺。「其他」是落點不在果嶺。" \
           "限制：手錶沒偵測到的第二次切球看不出來，所以這個比例會偏高。" \
           f"兩個時期「一次上果嶺」比例的差異：雙比例 z 檢定 z = {z:.2f}，p = {pv:.2f}（p 小於 0.05 才算統計上顯著）。過去不包含最近 {RECENT_N} 場。"
    table = {"head": ["時期", "洞數"] + labels + ["一次上果嶺的 95% 信賴區間"],
             "rows": [[c["label"], c["n"]] + [f"{v}%" for v in c["p"]] + [c["top"].replace("95% 信賴區間 ", "")] for c in cols]}
    for c in cols: c["v"] = c["p"][0]; c["lo"], c["hi"] = wilson(c["x"], c["n"])
    verdict = f"{cols[0]['p'][0]:.0f}% → {cols[1]['p'][0]:.0f}%" + ("（差異達統計顯著）" if pv < 0.05 else f"（差異未達統計顯著，p = {pv:.2f}）")
    return {"id": "chip-once", "title": "切球一次上果嶺的比例", "note": note, "kind": "rate",
            "data": {"cols": cols, "verdict": verdict}, "table": table}

def section_score_trend(con):
    rows = con.execute("SELECT date, course, strokes, over_par FROM rounds WHERE category = 'full_18' ORDER BY date").fetchall()
    data = []
    for i, (date, course, strokes, over) in enumerate(rows):
        last = [r[2] for r in rows[max(0, i - 4):i + 1]]
        data.append({"date": date, "course": course, "v": strokes, "measured": True, "extra": f"+{over}",
                     "avg": round(statistics.mean(last), 1) if len(last) >= 3 else None})
    table = {"head": ["日期", "球場", "總桿", "超出標準桿", "近 5 場平均"], "rows": [[d["date"], d["course"], d["v"], d["extra"], d["avg"] or ""] for d in data]}
    sec = {"id": "score-trend", "title": "總桿的變化", "note": "只列完整打完 18 洞的場次，不含中油短球場與未打完的場次。折線是最近 5 場的移動平均。",
           "kind": "trend", "data": data, "table": table, "opts": {"unit": " 桿", "step": 5, "plain": True}}
    return add_trend(sec, " 桿")

HCP_TABLE = {3: (1, 2), 4: (1, 1), 5: (1, 0), 6: (2, 1), 7: (2, 0), 8: (2, 0), 9: (3, 0), 10: (3, 0), 11: (3, 0), 12: (4, 0), 13: (4, 0), 14: (4, 0),
             15: (5, 0), 16: (5, 0), 17: (6, 0), 18: (6, 0), 19: (7, 0), 20: (8, 0)}      # 世界差點系統規則 5.2a：有幾場 → 取最好的幾場、再減多少

def handicap_index(diffs):
    """參考差點：照順序的每一場差點微分 → 最近 20 場最好的 8 場平均（不到 20 場照對照表，不到 3 場沒有）。不做上限、特別好成績的調整。"""
    v = diffs[-20:]
    if len(v) < 3: return None
    k, minus = HCP_TABLE[len(v)]
    return round(statistics.mean(sorted(v)[:k]) - minus, 1)

def section_hcp_trend(con):
    rows = con.execute("SELECT date, course, strokes, differential FROM rounds WHERE category = 'full_18' AND differential IS NOT NULL ORDER BY date").fetchall()
    data = [{"date": d, "course": c, "v": v, "measured": True, "extra": f"{st} 桿", "avg": handicap_index([r[3] for r in rows[:i + 1]])} for i, (d, c, st, v) in enumerate(rows)]
    table = {"head": ["日期", "球場", "總桿", "這一場", "參考差點"], "rows": [[r[0], r[1], r[2], r[3], d["avg"] or ""] for r, d in zip(rows, data)]}
    sec = {"id": "hcp-trend", "title": "參考差點的變化", "note": "只列知道球場難度的完整 18 洞。每一場的數字＝（總桿 − 球場難度）× 113 ÷ 坡度，每洞最多算到標準桿 +4：球場越難，同樣的總桿數字越小。折線是參考差點，照世界差點系統：最近 20 場裡最好的 8 場平均，不到 20 場照官方對照表。這是自己算的，不是協會發的正式差點。",
           "kind": "trend", "data": data, "table": table, "opts": {"unit": "", "step": 5, "plain": True, "line": "參考差點", "lead": f"現在 {data[-1]['avg']}，越小越好（{len(data)} 場）"}}
    return add_trend(sec, "")

def section_score_pair(con):
    recent = {r[0] for r in con.execute("SELECT round_id FROM rounds ORDER BY date DESC LIMIT ?", (RECENT_N,))}
    rows = con.execute("""SELECT h.round_id, MIN(h.par, 5), h.over_par FROM holes h JOIN rounds r USING(round_id) WHERE r.category != 'short_course'""").fetchall()
    n_full = con.execute("SELECT COUNT(*) FROM rounds WHERE category = 'full_18'").fetchone()[0]
    per_round = {par: c / n_full for par, c in con.execute("""SELECT MIN(h.par, 5), COUNT(*) FROM holes h JOIN rounds r USING(round_id)
        WHERE r.category = 'full_18' GROUP BY 1""")}                      # 一場平均有幾個這種洞
    groups, trows = [], []
    for par, name in ((3, "三桿洞"), (4, "四桿洞"), (5, "五桿洞")):
        old = [o for rid, p, o in rows if p == par and rid not in recent]; new = [o for rid, p, o in rows if p == par and rid in recent]
        mo, mn, k = statistics.mean(old), statistics.mean(new), per_round[par]
        groups.append({"label": name, "old": round(mo, 2), "new": round(mn, 2), "foot": [f"{k:.0f} 洞", f"{mo * k:.1f} → {mn * k:.1f} 桿"]})
        trows.append([name, len(old), len(new), round(mo, 2), round(mn, 2), round(k, 1), round(mo * k, 1), round(mn * k, 1)])
    note = f"柱子是每洞平均超出標準桿幾桿：淡色是過去，實色是最近 {RECENT_N} 場，過去不包含最近 {RECENT_N} 場。不含中油短球場；六桿洞併入五桿洞。" \
           "目標線：每洞都打 Bogey 就是總桿 90。每場合計＝每洞平均 × 一場平均有幾個這種洞。"
    table = {"head": ["洞型", "過去洞數", "近期洞數", "過去每洞", "近期每洞", "每場幾洞", "過去每場合計", "近期每場合計"], "rows": trows}
    return {"id": "score-par", "title": "各洞型每洞平均超出標準桿幾桿", "note": note, "kind": "pair",
            "data": {"groups": groups, "mode": "over", "step": 0.5, "target": TARGET_OVER, "targetLabel": "目標：每洞 Bogey（等於總桿 90）",
                     "foot": [["每場有", 38], ["每場合計丟", 55]]}, "table": table}
