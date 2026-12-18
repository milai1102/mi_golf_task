"""球場難度 (Course Rating) 與坡度 (Slope)：build_db.py 算差點用；新版的網頁在瀏覽器裡算差點也要同一份（report/roundlist.py 的 my_course_table 寫進 REPORT.cc）。

RATING：Garmin 原始資料裡每張計分卡的 (總桿, 難度, 坡度)，用 garmin_scorecard_id 對回每一場。
MANUAL：手動補的難度與坡度（Garmin 沒給的球場）：data/course_ratings.csv，欄位 file,rating,slope。
LAYOUT_CARD：分區名稱 → 打過那一區的計分卡（只有網站紀錄的場次沒有計分卡，借同一區過去的難度與坡度）。
"""
import csv, glob, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load():
    RATING = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/raw/parts/rounds_*.txt"))):
        for row in open(f, encoding="utf-8").read().strip().split(";"):
            c = row.split("|")
            if len(c) > 11: RATING[c[1]] = (int(c[7] or 0), float(c[10]) if c[10] else None, float(c[11]) if c[11] else None)
    MANUAL = {}
    mp = os.path.join(ROOT, "data/course_ratings.csv")
    if os.path.exists(mp):
        for r in csv.DictReader(open(mp, encoding="utf-8-sig")): MANUAL[r["file"]] = (float(r["rating"]), float(r["slope"]))
    LAYOUT_CARD = {}
    for _f in sorted(glob.glob(os.path.join(ROOT, "data/rounds", "*.csv"))):
        _seen = {}
        for _r in csv.DictReader(open(_f, encoding="utf-8-sig")):
            if _r.get("garmin_scorecard_id"): _seen.setdefault(_r["garmin_scorecard_id"], set()).add(_r["layout"])
        for _i, _ls in _seen.items():
            if len(_ls) == 1 and _i in RATING and RATING[_i][1]: LAYOUT_CARD[next(iter(_ls))] = _i
    return RATING, MANUAL, LAYOUT_CARD
