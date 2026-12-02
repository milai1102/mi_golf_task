"""一次性修正（2026-12-02）：從第 10 洞開打的場次，場次檔的 seq（這一場第幾洞）改成打球的順序。
Garmin 計分卡照洞號 1→18 排，import_garmin.py 以前照抄，所以從第 10 洞開打的場次 seq 是錯的（場次卡先列 1–9）。
做法：判斷方式和 import_garmin.play_order() 一樣；整份場次檔照新的順序重排、重新編 seq，data/shot_fixes.csv 裡這份檔案的 seq 一起換。
用法：python3 scripts/reseq_start10.py [--dry]
"""
import csv, glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from import_garmin import play_order, ROOT
dry = "--dry" in sys.argv
FX = os.path.join(ROOT, "data/shot_fixes.csv")
fixes = list(csv.DictReader(open(FX, encoding="utf-8"))); fhead = list(fixes[0].keys()) if fixes else None
for path in sorted(glob.glob(os.path.join(ROOT, "data/rounds/*.csv"))):
    raw = list(csv.reader(open(path, encoding="utf-8-sig"))); head, body = raw[0], raw[1:]
    c = {k: i for i, k in enumerate(head)}
    cards = []
    for r in body:
        if r[c["garmin_scorecard_id"]] not in cards: cards.append(r[c["garmin_scorecard_id"]])
    new, mp, seq = [], {}, 0
    for sid in cards:
        rs = [r for r in body if r[c["garmin_scorecard_id"]] == sid]
        order = play_order(int(sid), [int(r[c["hole"]]) for r in rs]) if sid else None
        if order: rs.sort(key=lambda r: (order.index(int(r[c["hole"]])), int(r[c["shot_no"]] or 0)))
        last = None
        for r in rs:
            if r[c["seq"]] != last or last is None:
                if (r[c["seq"]], r[c["hole"]]) != last: seq += 1
                last = (r[c["seq"]], r[c["hole"]]); mp[int(r[c["seq"]])] = seq
            r = r[:]; r[c["seq"]] = str(seq); new.append(r)
    if all(int(k) == v for k, v in mp.items()): continue
    name = os.path.basename(path)
    print(name, "：", " ".join(f"{k}→{v}" for k, v in sorted(mp.items()) if k != v))
    if dry: continue
    with open(path, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(head); w.writerows(new)
    for fx in fixes:
        if fx["file"] == name: fx["seq"] = str(mp[int(fx["seq"])])
if not dry and fhead:
    with open(FX, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, fhead); w.writeheader(); w.writerows(fixes)
