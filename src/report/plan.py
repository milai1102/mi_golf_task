"""訓練計劃頁：目標與計劃的文字（PLAN_* 常數）和達成狀況。"""
from .caddie import *

# ---- 訓練計劃（第四個頁籤）：目標與計劃的文字在這裡改，數字由資料算出 ----
PLAN_START = "2026-11-16"          # 計劃定案的日期，這一天之後的場次才算「計劃開始後」
PLAN_GOAL = {"score": 95, "by": "2026 年底前", "next": "明年第一季 90"}
PLAN_THREE = 7                     # 每場三推幾洞以下
PLAN_BLOW = 1                      # 每場爆桿幾洞以下（推桿的門檻用 TARGET_ROUND_PUTTS）
PLAN_BAG = [["鐵木桿", "120 碼以上"], ["6鐵", "長草、斜坡"], ["8鐵", "100 到 120"], ["P杆", "80 到 100"], ["A杆", "80 以內"]]   # 選桿表：球桿、用在哪個距離（使用者決定，減法原則）
PLAN_TRAIN = [["長推", "三推 7 洞以下", "下場前在練習果嶺推 8 到 15 步"],          # 標題、目標、怎麼練（都要短）
              ["鐵木桿", "打壞 10% 以下", "練習場模擬球洞，重心放這一支"],
              ["80 碼內", "一次上果嶺 85%", "隔天練切球，多練 50 到 80 碼"],
              ["一號木", "150 碼以下每場 1 球", "瞄左、固定右曲，不追距離"]]
PLAN_RULE = ["選桿用常態距離", "一號木瞄左，身體留在後面", "80 碼內先求上果嶺", "長推先求停在洞邊"]   # 上場要注意的事，一句一件
PLAN_LATER = ["一號木 200 碼", "鐵木桿（球道上）140", "6 鐵（長草）100 碼以上算成功", "7 鐵 130、8 鐵 120、9 鐵 110、P 杆 100", "都以場上的常態為準"]   # 長期計劃：短期目標達成後才做

def section_plan(con):
    rounds = con.execute("SELECT round_id, date, course_short, strokes FROM rounds WHERE category='full_18' ORDER BY date DESC").fetchall()
    def stat(rid):
        putts, three, blow = con.execute("SELECT SUM(putts), SUM(putts>=3), SUM(over_par>=3) FROM holes WHERE round_id=?", (rid,)).fetchone()
        return putts, three or 0, blow or 0
    rows = [{"date": d, "short": sh, "strokes": st, "putts": stat(rid)[0], "three": stat(rid)[1], "blow": stat(rid)[2], "after": d > PLAN_START} for rid, d, sh, st in rounds]
    base = [r for r in rows if not r["after"]][:RECENT_N]; after = [r for r in rows if r["after"]]
    avg = lambda k, rs: round(sum(r[k] for r in rs if r[k] is not None) / max(1, sum(r[k] is not None for r in rs)), 1)
    ids = [rid for rid, d, sh, st in rounds if d <= PLAN_START][:RECENT_N]; q = ",".join("?" * len(ids))
    med_all = lambda club: sorted(x[0] for x in con.execute("SELECT distance_yd FROM shots WHERE club=? AND to_pin_end_m>0 AND distance_yd IS NOT NULL", (club,)))
    bag = []
    for club, use in PLAN_BAG:
        d = med_all(club)
        bag.append({"club": club, "use": use, "chip": club == CHIP_CLUB, "n": len(d), "med": d[(len(d) - 1) // 2] if d else None, "good": d[int((len(d) - 1) * .75)] if d else None})
    hy = [x[0] for x in con.execute(f"SELECT distance_yd FROM shots WHERE club=? AND distance_yd IS NOT NULL AND round_id IN ({q})", [FAIRWAY] + ids)]
    hmed = next(b["med"] for b in bag if b["club"] == FAIRWAY)
    facts = {"three": avg("three", base), "hy_n": round(len(hy) / max(1, len(ids)), 1), "hy_bad": round(100 * sum(x < MISHIT_RATIO * hmed for x in hy) / max(1, len(hy)))}
    dr = con.execute(f"SELECT s.distance_yd, h.fairway FROM shots s JOIN holes h USING(round_id, seq) WHERE s.club=? AND s.shot_no=1 AND s.distance_yd IS NOT NULL AND s.round_id IN ({q})", [DRIVER] + ids).fetchall()
    dd = sorted(x[0] for x in dr); pct = lambda k, n: round(100 * k / max(1, n))
    ch = con.execute(f"""SELECT s.to_pin_start_m*1.09361, s.end_lie, s.to_pin_end_m,
        (SELECT COUNT(*) FROM shots t WHERE t.round_id=s.round_id AND t.seq=s.seq AND t.shot_type!='PUTT' AND t.shot_no>s.shot_no)
        FROM shots s WHERE s.shot_type!='PUTT' AND s.to_pin_start_m>0 AND s.to_pin_start_m*1.09361<=80 AND s.round_id IN ({q})
        AND NOT EXISTS(SELECT 1 FROM shots p WHERE p.round_id=s.round_id AND p.seq=s.seq AND p.shot_no<s.shot_no AND p.shot_type!='PUTT' AND p.to_pin_start_m>0 AND p.to_pin_start_m*1.09361<=80)""", ids).fetchall()
    on = lambda rs: sum(1 for d, lie, end, later in rs if later == 0 and (lie == "Green" or end == 0)); far = [r for r in ch if r[0] > 50]
    fl = [f"三推 {facts['three']} 洞", f"打壞 {facts['hy_bad']}%（每場 {facts['hy_n']} 次）", f"一次上果嶺 {pct(on(ch), len(ch))}%（每場 {round(len(ch) / max(1, len(ids)), 1)} 次）",
          f"150 碼以下每場 {round(sum(x < 150 for x in dd) / max(1, len(ids)), 1)} 球"]
    data = {"factlist": fl, "goal": PLAN_GOAL, "check": {"putts": TARGET_ROUND_PUTTS, "blow": PLAN_BLOW}, "start": PLAN_START, "base": {"n": len(base), "strokes": avg("strokes", base), "best": min(r["strokes"] for r in base), "putts": avg("putts", base), "blow": avg("blow", base)},
            "after": after, "recent": base[:5], "train": PLAN_TRAIN, "rule": PLAN_RULE, "later": PLAN_LATER, "bag": bag, "facts": facts, "total": len(rows)}
    note = (f"目標與計劃在 {PLAN_START} 定案，文字寫在 build_report.py 的 PLAN_* 常數。現況是定案前最近 {len(base)} 場完整 18 洞的平均。"
            f"爆桿＝超出標準桿 3 桿以上的洞。常態距離是該桿全部場次的中位數、打得好是第 75 百分位（不含每洞最後一筆被設成旗桿的擊球）。"
            f"鐵木桿打壞＝距離低於中位數的 {int(MISHIT_RATIO * 100)}%。"
            f"80 碼內一次上果嶺＝每洞第一次在 80 碼內的擊球，之後沒有再記錄到其他擊球、而且落點在果嶺（手錶漏記第二次切球時會偏高）。一號木只算每洞第一桿，偏右是 Garmin 的開球判定。")
    return {"id": "plan", "title": "訓練計劃", "note": note, "kind": "plan", "data": data, "table": {"head": [], "rows": []}}
