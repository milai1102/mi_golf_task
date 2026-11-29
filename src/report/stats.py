"""統計圖表的區塊：球桿距離、推桿、切球、成敗序列、洞型、總桿趨勢、差點。每個 section_xxx(con) 回傳一張圖的資料。"""
from .common import *

def section_club_distance(con):
    roles = club_roles()
    recent = {r[0] for r in con.execute("SELECT round_id FROM rounds ORDER BY date DESC LIMIT 10")}
    rows = con.execute("""SELECT club, distance_yd, shot_type, round_id FROM shots
        WHERE shot_type != 'PUTT' AND distance_yd IS NOT NULL AND club NOT IN ('','Putter','已刪除球桿','未知球桿')""").fetchall()
    by, by_recent = {}, {}
    for club, yd, st, rid in rows:
        if rid in recent and not (roles.get(club, "full") in ("full", "practice") and st in ("CHIP", "RECOVERY")): by_recent.setdefault(club, []).append(yd)
        # 全揮桿的桿子排除 Garmin 標成切球／救球的擊球；切球桿、救球桿本來就是做這件事，全部計入
        if roles.get(club, "full") in ("full", "practice") and st in ("CHIP", "RECOVERY"): continue
        by.setdefault(club, []).append(yd)
    data, skipped = [], []
    for club, a in by.items():
        if len(a) < MIN_N: skipped.append(f"{club}（{len(a)} 桿）"); continue
        data.append({"club": club, "role": roles.get(club, "full"), "group": ROLE_LABEL[roles.get(club, "full")], "n": len(a), "pts": sorted(a), "p5": round(pct(a, .05)), "p95": round(pct(a, .95)), "p10": round(pct(a, .1)), "q1": round(pct(a, .25)), "med": round(pct(a, .5)),
                     "q3": round(pct(a, .75)), "p90": round(pct(a, .9)), "mean": round(statistics.mean(a)), "mode": kde_mode(a),
                     "min": min(a), "max": max(a)})
    data.sort(key=lambda d: (list(ROLE_LABEL).index(d["role"]), -d["med"]))
    total = sum(len(a) for a in by.values())          # 使用比例的分母：所有球桿的擊球（不含推桿）
    for d in data:
        d["share"] = round(100 * d["n"] / total)
        d["success"] = round(100 * sum(1 for v in d["pts"] if v >= SUCCESS * d["mode"]) / d["n"])   # 成功率：打到眾數的 90% 以上
        rc = by_recent.get(d["club"], []); total_recent = sum(len(a) for a in by_recent.values())
        d["share10"] = round(100 * len(rc) / total_recent)
        d["success10"] = round(100 * sum(1 for v in rc if v >= SUCCESS * d["mode"]) / len(rc)) if len(rc) >= MIN_N else None   # 近 10 場不到 10 桿不算
    note = "切球桿的成功率是另一種定義：每一洞第一次在離旗桿 60 碼內切球，只切一次就上果嶺的比例，不分球桿，整組共用一個數字（細節見第二頁「切球一次上果嶺的比例」）。" \
           "近 10 場的兩列只算最近 10 場，箭頭代表和全部場次相比升或降 3 個百分點以上；近 10 場不到 10 桿的球桿不算成功率。使用率＝該桿佔全部擊球的比例。成功率＝該桿打到眾數的 90% 以上的比例。粗體數字是眾數（最常打出的距離，由核密度估計的最高點求得），細線旁的小字是中位數。平均會被打壞的球拉低，所以不標在圖上。" \
           "色條每格 10 碼，顏色是球落在該距離的機率（以該桿最高的一格為紅）。色條只畫成功的範圍（眾數的 90% 以上，到第 95 百分位為止），彩色的點是成功的球，灰點是沒成功的球。" \
           "每洞最後一筆被記錄的擊球，Garmin 不知道落點，會當成打到旗桿，所以那一桿的距離其實是「擊球點到旗桿」的距離。" \
           "球桿用途依 data/club_roles.csv 分組：全揮桿的桿子排除切球與救球，切球桿與救球桿則全部計入，所以三組的距離不能互相比較。"
    if skipped: note += f" 樣本不足 {MIN_N} 桿未列入：{'、'.join(skipped)}。"
    cols = [("club", "球桿"), ("share", "使用率 %"), ("share10", "近 10 場使用率 %"), ("success", "成功率 %"), ("success10", "近 10 場成功率 %"), ("n", "桿數"), ("mode", "眾數"), ("p5", "5%"), ("q1", "25%"), ("med", "中位數"), ("q3", "75%"), ("p95", "95%"), ("mean", "平均")]
    # 切球桿打多遠是自己決定的，「打到眾數的 90%」沒有意義；改用不分球桿的「切球一次上果嶺」比例，整組共用一個數字
    past, rec = section_chip_once(con)["data"]["cols"]
    for d in data:
        if d["role"] == "chip":
            d["success"] = round(100 * (past["x"] + rec["x"]) / (past["n"] + rec["n"])); d["success10"] = round(rec["v"]); d["grouped"] = True
    table = {"head": [label for _, label in cols], "rows": [["—" if d[k] is None else d[k] for k, _ in cols] for d in data]}
    return {"id": "club-distance", "title": "各球桿擊球距離（碼）", "note": note, "kind": "box", "data": data, "table": table}

CHIP_BUCKETS = [(0, 20), (20, 30), (30, 40), (40, 60), (60, 80), (80, 100)]   # 切球前離旗桿（碼）
CHIP_ROWS = ["再 1 桿內進洞", "再 2 桿", "再 3 桿", "再 4 桿以上"]

def section_chip(con):
    roles = club_roles(); clubs = [c for c, r in roles.items() if r == "chip"]
    rows = con.execute(f"""SELECT s.to_pin_start_m, h.strokes - s.shot_no FROM shots s JOIN holes h USING(round_id, seq)
        WHERE s.shot_type != 'PUTT' AND s.to_pin_start_m IS NOT NULL AND s.club IN ({','.join('?' * len(clubs))})""", clubs).fetchall()
    cols = []
    for lo, hi in CHIP_BUCKETS:
        rem = [max(r, 0) for m, r in rows if lo <= m * 1.09361 < hi]
        cnt = [sum(1 for r in rem if r <= 1), rem.count(2), rem.count(3), sum(1 for r in rem if r >= 4)]
        mean = round(statistics.mean(rem), 2) if rem else None
        cols.append({"label": f"{lo}–{hi}" if lo else f"{hi} 內", "n": len(rem), "mean": mean,
                     "top": f"平均再 {mean:.1f} 桿" if rem else "", "sub": f"{len(rem)} 桿",
                     "p": [round(100 * c / len(rem), 1) if rem else 0 for c in cnt]})
    note = f"對象是切球桿（{'、'.join(clubs)}）在 100 碼內的每一次擊球。「再幾桿進洞」= 該洞總桿 − 這一桿是該洞第幾筆紀錄；" \
           "前面如果有沒被手錶記錄到的擊球，這個數字會偏高。每一欄的機率加總為 100%。"
    table = {"head": ["離旗桿（碼）", "桿數"] + CHIP_ROWS + ["平均再幾桿"],
             "rows": [[c["label"], c["n"]] + [f"{v}%" for v in c["p"]] + [c["mean"]] for c in cols]}
    return {"id": "chip", "title": "切球之後還要幾桿進洞", "note": note, "kind": "heat",
            "data": {"cols": cols, "rows": CHIP_ROWS, "xlabel": "切球前離旗桿（碼）"}, "table": table}

def section_putt_trend(con):
    rows = con.execute("""SELECT r.date, r.course, r.holes_played, r.has_putts, AVG(h.putts) * 18, SUM(h.putts IS NOT NULL)
        FROM rounds r JOIN holes h USING(round_id) WHERE r.category != 'short_course' GROUP BY r.round_id ORDER BY r.date""").fetchall()
    data = []
    for i, (date, course, holes, measured, p18, n) in enumerate(rows):
        last = [r[4] for r in rows[max(0, i - 4):i + 1]]
        data.append({"date": date, "course": course, "v": round(p18, 1), "measured": bool(measured), "holes": holes,
                     "avg": round(statistics.mean(last), 1) if len(last) >= 3 else None})
    note = "每場的推桿數換算成 18 洞（平均每洞推桿 × 18），不含中油短球場。空心點是估算值（總桿 − 記錄擊球 − 罰桿，限 1 到 3），" \
           "實心點是手錶實際輸入。估算值可能略為高估。折線是最近 5 場的移動平均。"
    table = {"head": ["日期", "球場", "洞數", "推桿／18 洞", "來源", "近 5 場平均"],
             "rows": [[d["date"], d["course"], d["holes"], d["v"], "實際" if d["measured"] else "估算", d["avg"] or ""] for d in data]}
    return {"id": "putt-trend", "title": "每場推桿數（換算 18 洞）", "note": note, "kind": "trend", "data": data, "table": table}

def section_putt_par(con):
    rows = con.execute("""SELECT MIN(h.par, 5), h.putts FROM holes h JOIN rounds r USING(round_id)
        WHERE r.category != 'short_course' AND h.putts IS NOT NULL""").fetchall()
    names = {3: "三桿洞", 4: "四桿洞", 5: "五桿洞"}
    cols = [putt_col(names[par], [p for q, p in rows if q == par]) for par in (3, 4, 5)]
    labels = PUTT_ROWS
    note = "不含中油短球場；六桿洞併入五桿洞。推桿數多數是估算值（見上一張圖的說明）。每一欄的機率加總為 100%。"
    table = putt_table("洞型", cols)
    return {"id": "putt-par", "title": "各洞型的推桿數", "note": note, "kind": "heat",
            "data": {"cols": cols, "rows": labels, "xlabel": ""}, "table": table}

PUTT_ROWS = ["1 推", "2 推", "3 推以上"]

def putt_col(label, a, sub_unit="洞"):
    cnt = [a.count(1), a.count(2), sum(1 for p in a if p >= 3)]; mean = round(statistics.mean(a), 2)
    return {"label": label, "n": len(a), "mean": mean, "top": f"平均 {mean:.2f} 推", "sub": f"{len(a)} {sub_unit}",
            "p": [round(100 * c / len(a), 1) for c in cnt]}

def putt_table(first, cols):
    return {"head": [first, "洞數"] + PUTT_ROWS + ["平均推桿"],
            "rows": [[c["label"], c["n"]] + [f"{v}%" for v in c["p"]] + [c["mean"]] for c in cols]}

APPROACH_BUCKETS = [(0, 20), (20, 40), (40, 70), (70, 110), (110, 150), (150, 999)]   # 上果嶺那一桿離旗桿（碼）

def section_putt_approach(con):
    rows = con.execute("""SELECT s.to_pin_start_m * 1.09361, h.putts FROM holes h JOIN rounds r USING(round_id)
        JOIN shots s ON s.round_id = h.round_id AND s.seq = h.seq
        WHERE r.category != 'short_course' AND h.putts IS NOT NULL AND s.end_lie = 'Green' AND s.shot_type != 'PUTT'
          AND s.to_pin_start_m IS NOT NULL
          AND s.shot_no = (SELECT MAX(shot_no) FROM shots x WHERE x.round_id = h.round_id AND x.seq = h.seq AND x.shot_type != 'PUTT')""").fetchall()
    cols = []
    for lo, hi in APPROACH_BUCKETS:
        a = [p for yd, p in rows if lo <= yd < hi]
        if a: cols.append(putt_col(f"{hi} 內" if lo == 0 else f"{lo} 以上" if hi == 999 else f"{lo}–{hi}", a))
    note = "只算最後一筆記錄擊球停在果嶺上的洞，以那一桿擊球前離旗桿的距離分組。不含中油短球場。推桿數多數是估算值。"
    return {"id": "putt-approach", "title": "上果嶺那一桿的距離與推桿數", "note": note, "kind": "heat",
            "data": {"cols": cols, "rows": PUTT_ROWS, "xlabel": "上果嶺那一桿離旗桿（碼）"}, "table": putt_table("離旗桿（碼）", cols)}

def section_putt_share(con):
    rows = con.execute("""SELECT r.date, r.course, r.holes_played, r.has_putts, 100.0 * SUM(h.putts) / SUM(h.strokes)
        FROM rounds r JOIN holes h USING(round_id) WHERE r.category != 'short_course' AND h.putts IS NOT NULL
        GROUP BY r.round_id ORDER BY r.date""").fetchall()
    data = []
    for i, (date, course, holes, measured, v) in enumerate(rows):
        last = [r[4] for r in rows[max(0, i - 4):i + 1]]
        data.append({"date": date, "course": course, "v": round(v, 1), "measured": bool(measured), "holes": holes,
                     "avg": round(statistics.mean(last), 1) if len(last) >= 3 else None})
    note = "每場的推桿數 ÷ 總桿（只算有推桿數的洞），不含中油短球場。空心點的推桿是估算值。折線是最近 5 場的移動平均。"
    table = {"head": ["日期", "球場", "洞數", "推桿佔比 %", "來源", "近 5 場平均"],
             "rows": [[d["date"], d["course"], d["holes"], d["v"], "實際" if d["measured"] else "估算", d["avg"] or ""] for d in data]}
    return {"id": "putt-share", "title": "推桿佔總桿的比例", "note": note, "kind": "trend", "data": data, "table": table,
            "opts": {"unit": "%", "step": 5}}

def section_putt_course(con):
    rows = con.execute("""SELECT r.course, h.putts FROM holes h JOIN rounds r USING(round_id)
        WHERE r.category != 'short_course' AND h.putts IS NOT NULL""").fetchall()
    by = {}
    for course, p in rows: by.setdefault(course, []).append(p)
    short = lambda n: n.replace("高爾夫鄉村俱樂部", "").replace("高爾夫俱樂部", "").replace("高爾夫球場", "").replace("國際", "")
    cols = sorted((putt_col(short(c), a) for c, a in by.items() if len(a) >= 36), key=lambda c: c["mean"])
    note = "只列打過 36 洞以上的球場，由平均推桿少到多排列。不含中油短球場。推桿數多數是估算值。"
    return {"id": "putt-course", "title": "各球場的推桿數", "note": note, "kind": "heat",
            "data": {"cols": cols, "rows": PUTT_ROWS, "xlabel": ""}, "table": putt_table("球場", cols)}

RECENT_N = 10   # 「最近」＝最近 10 場

def section_club_recent(con):
    roles = club_roles()
    recent = {r[0] for r in con.execute("SELECT round_id FROM rounds ORDER BY date DESC LIMIT ?", (RECENT_N,))}
    rows = con.execute("""SELECT club, distance_yd, shot_type, round_id FROM shots
        WHERE shot_type != 'PUTT' AND distance_yd IS NOT NULL AND club NOT IN ('','Putter','已刪除球桿','未知球桿')""").fetchall()
    by = {}
    for club, yd, st, rid in rows:
        if roles.get(club, "full") in ("full", "practice") and st in ("CHIP", "RECOVERY"): continue
        by.setdefault(club, ([], []))[rid in recent].append(yd)
    data = []
    tot_old, tot_new = sum(len(o) for o, _ in by.values()), sum(len(n) for _, n in by.values())   # 各時期全部擊球，使用率的分母
    for club, (old, new) in by.items():
        if len(old) < 30 or len(new) < 30: continue      # 樣本太少的球桿色條零散、眾數亂跳，不畫
        ref = kde_mode(old + new)                       # 成功率的門檻：全部資料的眾數，兩個時期用同一把尺
        side = lambda a: {"pts": sorted(a), "n": len(a), "p10": round(pct(a, .05)), "p90": round(pct(a, .95)), "mode": kde_mode(a),   # 比較圖的色條範圍：第 5 到第 95 百分位
                          "success": round(100 * sum(1 for v in a if v >= SUCCESS * ref) / len(a))}
        role = roles.get(club, "full")
        data.append({"club": club, "role": role, "group": ROLE_LABEL[role], "ref": ref, "old": side(old), "new": side(new)})
        data[-1]["old"]["share"] = round(100 * len(old) / tot_old); data[-1]["new"]["share"] = round(100 * len(new) / tot_new)
    data.sort(key=lambda d: (list(ROLE_LABEL).index(d["role"]), -d["ref"]))
    note = f"每支桿左邊窄的是過去（最近 {RECENT_N} 場之前）、右邊寬的是最近 {RECENT_N} 場。色條涵蓋 90% 的球，數字是眾數。" \
           "兩個時期都至少要有 30 桿才列入。"
    table = {"head": ["球桿", "過去桿數", "近期桿數", "過去使用率 %", "近期使用率 %", "過去眾數", "近期眾數", "過去成功率 %", "近期成功率 %"],
             "rows": [[d["club"], d["old"]["n"], d["new"]["n"], d["old"]["share"], d["new"]["share"], d["old"]["mode"], d["new"]["mode"],
                       d["old"]["success"], d["new"]["success"]] for d in data]}
    return {"id": "club-recent", "title": f"各球桿：最近 {RECENT_N} 場與過去比較（碼）", "note": note, "kind": "compare", "data": data, "table": table}

SEQ_GOOD, SEQ_BAD = 0.9, 0.5   # 依前後擊球判斷：前進量 ÷ 目標 ≥ 0.9 成功，< 0.5 失敗
SEQ_ROWS = ["成功", "普通", "失敗"]

def classified_shots(con):
    """用擊球序列判斷每一桿全揮桿的結果。
    目標 = min(該桿眾數, 擊球前離旗桿的距離)；前進量 = 擊球前離旗桿 − 擊球後離旗桿（看下一桿從哪裡打）。
    該洞最後一筆記錄擊球之後只剩推桿，視為打上果嶺＝成功。回傳 [(round_id, seq, shot_no, club, 結果 0/1/2)]。"""
    roles = club_roles()
    rows = con.execute("""SELECT s.round_id, s.seq, s.shot_no, s.club, s.shot_type, s.distance_yd, s.to_pin_start_m, s.to_pin_end_m,
            s.shot_no = (SELECT MAX(shot_no) FROM shots x WHERE x.round_id = s.round_id AND x.seq = s.seq AND x.shot_type != 'PUTT')
        FROM shots s JOIN rounds r USING(round_id) WHERE r.category != 'short_course' ORDER BY s.round_id, s.seq, s.shot_no""").fetchall()
    full = [r for r in rows if roles.get(r[3]) == "full" and r[4] not in ("CHIP", "RECOVERY", "PUTT") and r[5] is not None and r[6] is not None and r[7] is not None]
    by = {}
    for r in full: by.setdefault(r[3], []).append(r[5])
    mode = {c: kde_mode(a) for c, a in by.items() if len(a) >= MIN_N}
    out = []
    for rid, seq, no, club, st, yd, start, end, last in full:
        if club not in mode: continue
        target = min(mode[club], start * 1.09361)
        if target < 40: continue                                   # 太近的不算全揮桿
        ratio = 1.0 if (last and end == 0) else (start - end) * 1.09361 / target
        out.append((rid, seq, no, club, 0 if ratio >= SEQ_GOOD else 1 if ratio >= SEQ_BAD else 2))
    return out

def seq_col(label, a, sub=None):
    return {"label": label, "n": len(a), "top": "", "sub": sub or f"{len(a)} 桿", "p": [round(100 * a.count(k) / len(a), 1) for k in (0, 1, 2)]}

SEQ_NOTE = "判斷方式：看下一桿從哪裡打，算出這一桿朝旗桿前進了多少，再除以目標（該桿的眾數距離，離旗桿比較近時取離旗桿的距離）。" \
           f"達到 {int(SEQ_GOOD * 100)}% 以上算成功，不到 {int(SEQ_BAD * 100)}% 算失敗；一洞最後一筆記錄擊球之後只剩推桿，視為成功。" \
           "只算全揮桿球桿，不含中油短球場。"

def section_seq_club(con):
    by = {}
    for rid, seq, no, club, res in classified_shots(con): by.setdefault(club, []).append(res)
    cols = sorted((seq_col(c, a) for c, a in by.items() if len(a) >= 20), key=lambda c: -c["n"])
    table = {"head": ["球桿", "桿數"] + [r + " %" for r in SEQ_ROWS], "rows": [[c["label"], c["n"]] + c["p"] for c in cols]}
    return {"id": "seq-club", "title": "各球桿的成功與失敗（由前後擊球判斷）", "note": SEQ_NOTE, "kind": "heat",
            "data": {"cols": cols, "rows": SEQ_ROWS, "xlabel": ""}, "table": table}

def section_seq_chain(con):
    shots = classified_shots(con); prev = {(r, q, n): res for r, q, n, c, res in shots}
    groups = {"上一桿成功": [], "上一桿普通": [], "上一桿失敗": []}; first = []
    for rid, seq, no, club, res in shots:
        p = prev.get((rid, seq, no - 1))
        (first if p is None else groups[["上一桿成功", "上一桿普通", "上一桿失敗"][p]]).append(res)
    cols = [seq_col("該洞第一桿", first)] + [seq_col(k, a) for k, a in groups.items() if a]
    table = {"head": ["情況", "桿數"] + [r + " %" for r in SEQ_ROWS], "rows": [[c["label"], c["n"]] + c["p"] for c in cols]}
    return {"id": "seq-chain", "title": "上一桿的結果會不會影響這一桿", "note": SEQ_NOTE + " 每一欄是「這一桿」的結果分布。", "kind": "heat",
            "data": {"cols": cols, "rows": SEQ_ROWS, "xlabel": ""}, "table": table}

def section_seq_cost(con):
    fails = {}
    for rid, seq, no, club, res in classified_shots(con): fails[(rid, seq)] = fails.get((rid, seq), 0) + (res == 2)
    over = {(r, q): o for r, q, o in con.execute("SELECT round_id, seq, over_par FROM holes")}
    groups = {"沒有失敗": [], "失敗 1 次": [], "失敗 2 次以上": []}
    for key, k in fails.items(): groups[list(groups)[min(k, 2)]].append(over[key])
    cols = [score_col(name, a) for name, a in groups.items() if a]
    return {"id": "seq-cost", "title": "一洞裡全揮桿失敗幾次與該洞成績", "note": SEQ_NOTE, "kind": "heat",
            "data": {"cols": cols, "rows": SCORE_ROWS, "xlabel": ""}, "table": score_table("該洞全揮桿失敗次數", cols)}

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

CHIP_SWITCH = "2026-08-28"   # 使用者從這一場起把切球從 54 度換成 A 桿（54 度之後只在沙坑用）
CHIP_OK = 2                  # 切球成功：切完再 2 桿內進洞

def section_chip_switch(con):
    rows = con.execute("""SELECT s.club, r.date, s.start_lie, s.to_pin_start_m * 1.09361, h.strokes - s.shot_no
        FROM shots s JOIN holes h USING(round_id, seq) JOIN rounds r USING(round_id)
        WHERE s.shot_type != 'PUTT' AND s.to_pin_start_m IS NOT NULL AND s.club IN ('54度', 'A杆')""").fetchall()
    eras = [("54 度（換桿前）", lambda c, d: c == "54度" and d < CHIP_SWITCH), ("A 桿（換桿後）", lambda c, d: c == "A杆" and d >= CHIP_SWITCH)]
    buckets = [(f"{hi} 內" if lo == 0 else f"{lo}–{hi}", (lambda lo, hi: lambda lie, yd: lie != "Bunker" and lo <= yd < hi)(lo, hi))
               for lo, hi in [(0, 30), (30, 40), (40, 60), (60, 100)]]
    cols = []
    for label, inb in buckets:
        cells = [[max(rem, 0) for c, d, lie, yd, rem in rows if era(c, d) and inb(lie, yd)] for _, era in eras]
        p = [round(100 * sum(1 for v in a if v <= CHIP_OK) / len(a), 1) if a else 0 for a in cells]
        diff = p[1] - p[0]
        cols.append({"label": label, "n": sum(len(a) for a in cells), "ns": [len(a) for a in cells], "p": p,
                     "mean": [round(statistics.mean(a), 2) if a else None for a in cells],
                     "top": (f"A 桿 {'+' if diff >= 0 else ''}{diff:.0f} 個百分點" if all(cells) else ""), "sub": " / ".join(f"{len(a)} 桿" for a in cells)})
    note = f"切球成功的定義：切完再 {CHIP_OK} 桿內進洞。換桿日是 {CHIP_SWITCH}：上面一列是那天之前的 54 度，下面一列是那天之後的 A 桿。" \
           "不含從沙坑打的球。每欄下方是兩列各自的桿數。兩個時期相隔數月，整體球技的進步也會反映在差距裡。"
    table = {"head": ["離旗桿（碼）", "54 度桿數", "A 桿桿數", "54 度成功率 %", "A 桿成功率 %", "54 度平均再幾桿", "A 桿平均再幾桿"],
             "rows": [[c["label"]] + c["ns"] + c["p"] + c["mean"] for c in cols]}
    return {"id": "chip-switch", "title": "切球成功率：54 度換成 A 桿前後", "note": note, "kind": "heat",
            "data": {"cols": cols, "rows": [e[0] for e in eras], "xlabel": "切球前離旗桿（碼）"}, "table": table}

MISHIT_RATIO = 0.7   # 打壞：距離低於該桿中位數的 70%

def full_swing_shots(con):
    """全揮桿球桿的擊球（排除切球、救球、推桿），附上是否打壞。"""
    roles = club_roles()
    rows = con.execute("""SELECT r.round_id, r.date, r.course, s.club, s.distance_yd FROM shots s JOIN rounds r USING(round_id)
        WHERE s.shot_type NOT IN ('CHIP','RECOVERY','PUTT') AND s.distance_yd IS NOT NULL ORDER BY r.date""").fetchall()
    rows = [r for r in rows if roles.get(r[3]) == "full"]
    by = {}
    for r in rows: by.setdefault(r[3], []).append(r[4])
    med = {c: statistics.median(a) for c, a in by.items()}
    return [r + (r[4] < MISHIT_RATIO * med[r[3]],) for r in rows]

def section_mishit_trend(con):
    by = {}
    for rid, date, course, club, yd, bad in full_swing_shots(con): by.setdefault((date, course), []).append(bad)
    rows = [(d, c, 100 * sum(a) / len(a), len(a)) for (d, c), a in sorted(by.items()) if len(a) >= 10]
    data = []
    for i, (date, course, v, n) in enumerate(rows):
        last = [r[2] for r in rows[max(0, i - 4):i + 1]]
        data.append({"date": date, "course": course, "v": round(v, 1), "measured": True, "extra": f"{n} 桿",
                     "avg": round(statistics.mean(last), 1) if len(last) >= 3 else None})
    note = f"打壞的定義：全揮桿球桿的擊球距離低於該桿整體中位數的 {int(MISHIT_RATIO * 100)}%。每場至少 10 桿全揮桿才列入。折線是最近 5 場的移動平均。"
    table = {"head": ["日期", "球場", "全揮桿桿數", "打壞率 %", "近 5 場平均"], "rows": [[d["date"], d["course"], d["extra"], d["v"], d["avg"] or ""] for d in data]}
    return {"id": "mishit-trend", "title": "每場的打壞率", "note": note, "kind": "trend", "data": data, "table": table,
            "opts": {"unit": "%", "step": 5, "plain": True}}

def section_mishit_club(con):
    groups = {DRIVER: "一號木桿", FAIRWAY: "鐵木桿"}; rows_lbl = ["一號木桿", "鐵木桿", "7 鐵到 P 桿"]
    quarter = lambda d: f"{d[:4]} Q{(int(d[5:7]) - 1) // 3 + 1}"
    by = {}
    for rid, date, course, club, yd, bad in full_swing_shots(con):
        by.setdefault(quarter(date), {}).setdefault(groups.get(club, "7 鐵到 P 桿"), []).append(bad)
    cols = []
    for q in sorted(by):
        allb = [b for a in by[q].values() for b in a]
        cols.append({"label": q, "n": len(allb), "top": f"整體 {100 * sum(allb) / len(allb):.0f}%", "sub": f"{len(allb)} 桿",
                     "p": [round(100 * sum(by[q][g]) / len(by[q][g]), 1) if by[q].get(g) else 0 for g in rows_lbl],
                     "ns": [len(by[q].get(g, [])) for g in rows_lbl]})
    note = f"每格是該季該球桿的打壞率（距離低於該桿中位數的 {int(MISHIT_RATIO * 100)}%）。樣本數見數字表；一格少於 20 桿時不要下結論。"
    table = {"head": ["季", "桿數"] + [f"{g} 打壞率（桿數）" for g in rows_lbl],
             "rows": [[c["label"], c["n"]] + [f"{v}%（{n}）" for v, n in zip(c["p"], c["ns"])] for c in cols]}
    return {"id": "mishit-club", "title": "各球桿的打壞率（按季）", "note": note, "kind": "heat",
            "data": {"cols": cols, "rows": rows_lbl, "xlabel": ""}, "table": table}

SCORE_ROWS = ["Par 以內", "Bogey", "Double", "Triple 以上（爆桿）"]

def score_col(label, a):
    cnt = [sum(1 for v in a if v <= 0), a.count(1), a.count(2), sum(1 for v in a if v >= 3)]; mean = statistics.mean(a)
    return {"label": label, "n": len(a), "mean": round(mean, 2), "top": f"平均 +{mean:.2f}", "sub": f"{len(a)} 洞",
            "p": [round(100 * c / len(a), 1) for c in cnt]}

def score_table(first, cols):
    return {"head": [first, "洞數"] + SCORE_ROWS + ["平均超出標準桿"],
            "rows": [[c["label"], c["n"]] + [f"{v}%" for v in c["p"]] + [c["mean"]] for c in cols]}

def section_score_par(con):
    rows = con.execute("""SELECT MIN(h.par, 5), h.over_par FROM holes h JOIN rounds r USING(round_id) WHERE r.category != 'short_course'""").fetchall()
    cols = [score_col(name, [v for q, v in rows if q == par]) for par, name in ((3, "三桿洞"), (4, "四桿洞"), (5, "五桿洞"))]
    return {"id": "score-par-dist", "title": "各洞型的成績分布", "note": "不含中油短球場；六桿洞併入五桿洞。每一欄的機率加總為 100%。", "kind": "heat",
            "data": {"cols": cols, "rows": SCORE_ROWS, "xlabel": ""}, "table": score_table("洞型", cols)}

def make_length_section(par, name, buckets):
    def section(con):
        rows = con.execute("""SELECT h.length_yd, h.over_par FROM holes h JOIN rounds r USING(round_id)
            WHERE r.category != 'short_course' AND h.par = ? AND h.length_yd IS NOT NULL""", (par,)).fetchall()
        cols = []
        for lo, hi in buckets:
            a = [v for yd, v in rows if lo <= yd < hi]
            if a: cols.append(score_col(f"{hi} 以下" if lo == 0 else f"{lo} 以上" if hi == 999 else f"{lo}–{hi}", a))
        note = "洞長是開球點到旗桿的直線距離（由手錶紀錄推算），沒有開球紀錄的洞不列入。不含中油短球場。"
        return {"id": f"length-par{par}", "title": f"{name}：洞長與成績", "note": note, "kind": "heat",
                "data": {"cols": cols, "rows": SCORE_ROWS, "xlabel": "洞長（碼）"}, "table": score_table("洞長（碼）", cols)}
    return section

def section_blowup(con):
    rows = con.execute("""SELECT h.over_par >= 3, h.strokes, COALESCE(h.putts, 0), COALESCE(h.penalties, 0), COALESCE(h.unrecorded, 0),
        (SELECT COUNT(*) FROM shots s WHERE s.round_id = h.round_id AND s.seq = h.seq AND s.shot_type = 'TEE'),
        (SELECT COUNT(*) FROM shots s WHERE s.round_id = h.round_id AND s.seq = h.seq AND s.shot_type IN ('APPROACH','LAYUP','UNKNOWN')),
        (SELECT COUNT(*) FROM shots s WHERE s.round_id = h.round_id AND s.seq = h.seq AND s.shot_type = 'CHIP'),
        (SELECT COUNT(*) FROM shots s WHERE s.round_id = h.round_id AND s.seq = h.seq AND s.shot_type = 'RECOVERY')
        FROM holes h JOIN rounds r USING(round_id) WHERE r.category != 'short_course' AND h.putts IS NOT NULL""").fetchall()
    labels = ["開球", "長桿", "切球", "救球", "罰桿", "推桿", "手錶漏記的擊球"]
    def col(name, sel):
        a = [r for r in rows if bool(r[0]) == sel]
        vals = [statistics.mean(r[i] for r in a) for i in (5, 6, 7, 8, 3, 2, 4)]
        return {"label": name, "n": len(a), "top": f"平均 {statistics.mean(r[1] for r in a):.1f} 桿", "sub": f"{len(a)} 洞", "p": [round(v, 2) for v in vals]}
    cols = [col("一般的洞（+2 以內）", False), col("爆桿的洞（+3 以上）", True)]
    cols.append({"label": "爆桿洞多打的桿數", "n": 1, "top": "", "sub": "", "p": [max(round(b - a, 2), 0) for a, b in zip(cols[0]["p"], cols[1]["p"])]})
    note = "每格是平均每洞打了幾桿。長桿包含進攻果嶺與過渡的擊球。推桿多數是估算值（上限 3），超出的部分會算在「手錶漏記的擊球」。不含中油短球場。"
    table = {"head": ["類別"] + [c["label"] for c in cols], "rows": [[l] + [c["p"][i] for c in cols] for i, l in enumerate(labels)]}
    return {"id": "blowup", "title": "爆桿的洞多打在哪裡", "note": note, "kind": "heat",
            "data": {"cols": cols, "rows": labels, "xlabel": "", "unit": ""}, "table": table}


def handicap_index(diffs):
    """世界差點系統 (WHS)：取最近 20 場的差點微分，場數不足時照官方對照表取最好的幾場平均。"""
    d = sorted(diffs[-20:]); n = len(d)
    if n < 3: return None
    k, adj = {3: (1, -2.0), 4: (1, -1.0), 5: (1, 0), 6: (2, -1.0)}.get(n) or ((2 if n <= 8 else 3 if n <= 11 else 4 if n <= 14 else 5 if n <= 16 else 6 if n <= 18 else 7 if n == 19 else 8), 0)
    return round(sum(d[:k]) / k + adj, 1)

def section_handicap(con):
    rows = con.execute("SELECT date, course, strokes, differential, rating, slope, rating_approx FROM rounds WHERE category = 'full_18' AND differential IS NOT NULL ORDER BY date").fetchall()
    data, diffs = [], []
    for date, course, strokes, diff, rating, slope, approx in rows:
        diffs.append(diff)
        data.append({"date": date, "course": course, "v": diff, "measured": True, "extra": f"{strokes} 桿", "avg": handicap_index(diffs)})
    now = data[-1]["avg"]
    note = "每一個點是那一場的差點微分：(總桿 − 球場難度) × 113 ÷ 坡度，數字越低代表打得越好，而且已經把球場的難易算進去，不同球場可以互相比較。" \
           "折線是差點指數：最近 20 場裡最好的 8 場取平均（場數不足時照世界差點系統的對照表）。球場難度與坡度來自 Garmin。" \
           "近似的地方：每洞最多算到標準桿 +4（正式規則是淨 Double Bogey）；前九後九分開記的球場把兩個半場的難度相加；Long Bien 缺一個半場的難度，用另一個半場的兩倍代替。"
    table = {"head": ["日期", "球場", "總桿", "球場難度", "坡度", "本場差點", "差點指數"],
             "rows": [[d["date"], d["course"], r[2], round(r[4], 1), round(r[5]), d["v"], d["avg"] or ""] for d, r in zip(data, rows)]}
    return {"id": "handicap", "title": f"差點：目前 {now}", "note": note, "kind": "trend", "data": data, "table": table,
            "opts": {"unit": "", "step": 5, "plain": True, "line": "差點指數", "dot": "每一場的差點"}}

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

TARGET_OVER = 1.0    # 每洞超出標準桿的目標：+1（18 洞都 +1 就是總桿 90）
TARGET_PUTTS = 2.0   # 每洞推桿的目標：2 推以下（長期）
TARGET_ROUND_PUTTS = 40   # 現階段目標：每場推桿 40 以下（使用者 2026-11-15 訂）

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

def section_putt_count(con):
    """推桿：18 洞裡一推、兩推、三推以上各幾洞，過去對最近 10 場。只講這三個數字。"""
    recent = {r[0] for r in con.execute("SELECT round_id FROM rounds ORDER BY date DESC LIMIT ?", (RECENT_N,))}
    rows = con.execute("""SELECT h.round_id, h.putts FROM holes h JOIN rounds r USING(round_id)
        WHERE r.category != 'short_course' AND h.putts IS NOT NULL""").fetchall()
    old = [p for rid, p in rows if rid not in recent]; new = [p for rid, p in rows if rid in recent]
    groups, trows = [], []
    for name, test in (("一推", lambda p: p == 1), ("兩推", lambda p: p == 2), ("三推以上", lambda p: p >= 3)):
        vo, vn = 18 * sum(map(test, old)) / len(old), 18 * sum(map(test, new)) / len(new)
        groups.append({"label": name, "old": round(vo, 1), "new": round(vn, 1)}); trows.append([name, round(vo, 1), round(vn, 1)])
    ao, an = statistics.mean(old), statistics.mean(new)
    note = f"把每一洞依推桿數分成一推、兩推、三推以上，換算成 18 洞裡各有幾洞。淡色是過去，實色是最近 {RECENT_N} 場，過去不包含最近 {RECENT_N} 場。" \
           f"不含中油短球場。沒有手錶紀錄的洞，推桿數由「總桿 − 記錄擊球 − 罰桿」推算，上限 3 推。每洞平均推桿：過去 {ao:.2f}，最近 {RECENT_N} 場 {an:.2f}。"
    table = {"head": ["", "過去（洞）", f"最近 {RECENT_N} 場（洞）"], "rows": trows + [["每洞平均推桿", round(ao, 2), round(an, 2)]]}
    return {"id": "putt-count", "title": "推桿：18 洞裡一推、兩推、三推各幾洞", "note": note, "kind": "pair",
            "data": {"groups": groups, "mode": "holes", "step": 3, "unit": " 洞", "foot": [],
                     "legendNote": f"每場推桿：{ao * 18:.1f} → {an * 18:.1f}（目標 {TARGET_ROUND_PUTTS} 以下）"}, "table": table}

def section_putt_holes(con):
    rows = con.execute("""SELECT r.round_id, r.date, r.course, SUM(h.putts = 1), SUM(h.putts = 2), SUM(h.putts >= 3), COUNT(h.putts), AVG(h.putts)
        FROM rounds r JOIN holes h USING(round_id) WHERE r.category != 'short_course' AND h.putts IS NOT NULL
        GROUP BY r.round_id HAVING COUNT(h.putts) >= 9 ORDER BY r.date""").fetchall()
    rounds = [{"date": d, "course": c, "c": [round(18 * a / n, 1), round(18 * b / n, 1), round(18 * e / n, 1)], "avg": round(avg, 2), "v": 18 * e / n}
              for rid, d, c, a, b, e, n, avg in rows]
    tmp = add_trend({"data": rounds, "note": ""}, " 洞"); trend = tmp["opts"]["trend"]
    recent = {r[0] for r in con.execute("SELECT round_id FROM rounds ORDER BY date DESC LIMIT ?", (RECENT_N,))}
    rec = con.execute(f"""SELECT AVG(h.putts) FROM holes h JOIN rounds r USING(round_id)
        WHERE r.category != 'short_course' AND h.putts IS NOT NULL AND h.round_id IN ({','.join(str(i) for i in recent)})""").fetchone()[0]
    for r in rounds: del r["v"]
    bym = {}
    for rid, d, c, a, b, e, n, avg in rows:
        k = bym.setdefault(d[:7], [0, 0, 0, 0, 0, 0.0]); k[0] += a; k[1] += b; k[2] += e; k[3] += n; k[4] += 1; k[5] += avg * n
    months = [{"label": f"{int(ym[:4])}/{int(ym[5:])}", "rounds": k[4], "c": [round(18 * k[j] / k[3], 1) for j in range(3)], "avg": round(k[5] / k[3], 2)}
              for ym, k in sorted(bym.items())]
    note = "每個月三根柱子：把該月所有洞依推桿數分成一推、兩推、三推以上，換算成 18 洞裡有幾洞。不含中油短球場。" \
           "沒有手錶紀錄的洞，推桿數由「總桿 − 記錄擊球 − 罰桿」推算，上限 3 推。" + tmp["note"]
    table = {"head": ["月份", "場數", "一推（洞）", "兩推（洞）", "三推以上（洞）", "每洞平均"],
             "rows": [[mm["label"], mm["rounds"]] + mm["c"] + [mm["avg"]] for mm in months]}
    return {"id": "putt-holes", "title": "每月的推桿：18 洞裡幾洞一推、兩推、三推", "note": note, "kind": "putts",
            "data": {"months": months, "trend": trend, "recent": round(rec, 2), "target": TARGET_PUTTS}, "table": table}

def stacked(section):
    """把熱力圖區塊改成堆疊直方圖（各欄加總為 100% 的分布）。"""
    def wrapped(con):
        sec = section(con); sec["kind"] = "stack"; return sec
    return wrapped

def with_trend(section, unit):
    return lambda con: add_trend(section(con), unit)


def plain_trend(section, unit):
    def wrapped(con):
        sec = add_trend(section(con), unit); sec["opts"]["plain"] = True; return sec    # 估算的推桿當成明確數字，不區分
    return wrapped
