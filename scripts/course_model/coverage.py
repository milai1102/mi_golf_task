"""全台覆蓋率：tw_courses.csv 的每一座球場，現在的格式畫不畫得出來。

分三類（＋第三類裡分「有一部分」和「什麼都沒有」）：
  A 真實資料可畫：每一洞都有洞號、路線、旗桿，而且旗桿和路線不是推論的；果嶺七成五以上是真的（Garmin／OSM）
  B 可畫、部分推論：每一洞都在，但果嶺（或一部分旗桿）是推論的
  C 要人補：缺洞（OSM 沒畫、或只打過其中幾區）、洞號不明、或完全沒有路線
輸出 markdown 表到標準輸出；data/course_model/_coverage.json 留一份。

用法：python3 scripts/course_model/coverage.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT
import fmt
from build import tw_courses

REAL = ("gps", "garmin", "osm", "manual", "scorecard")


def judge(short, row, survey):
    fp = os.path.join(OUT, f"{short}.txt"); want = int(row["holes"])
    sv = survey.get(short, {})
    if not os.path.exists(fp):
        osm = "OSM 沒有這座" if not sv.get("osm") else f"OSM：路線 {sv.get('hole_routes', 0)}、旗桿 {sv.get('pins', 0)}、果嶺 {sv.get('greens', 0)}、沙坑 {sv.get('bunkers', 0)}"
        return "C", 0, want, "沒有路線" if not sv.get("hole_routes") else "OSM 路線不到一半", osm
    M = fmt.load(fp); hs = [H for H in M["holes"] if fmt.one(H, "pin")]
    have = len(hs); want = max(want, have)
    numbered = all(H["nine"] != "X" for H in hs)
    pin_real = sum(1 for H in hs if fmt.one(H, "pin")["src"] in REAL)
    rt_real = sum(1 for H in hs if fmt.one(H, "route") and fmt.one(H, "route")["src"] in REAL + ("inferred",))
    green_real = sum(1 for H in hs if any(g["src"] in REAL and not g["attrs"].get("far") for g in fmt.items(H, "green")))
    todos = sum(1 for H in hs if fmt.items(H, "todo"))
    src = ",".join(s["id"] for s in M["sources"])
    det = f"{have}/{want} 洞；旗桿真 {pin_real}、果嶺真 {green_real}；要確認 {todos} 洞；來源 {src}"
    if not numbered: return "C", have, want, "OSM 路線沒有洞號（程式暫排 X1…）", det
    if have < want: return "C", have, want, f"缺 {want - have} 洞", det
    if pin_real >= 0.9 * have and green_real >= 0.75 * have: return "A", have, want, "", det
    return "B", have, want, "果嶺" + ("、旗桿" if pin_real < 0.9 * have else "") + "部分推論", det


def main():
    rows = tw_courses()
    sp = os.path.join(OUT, "_osm", "survey.json"); survey = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    out = []; tot = {"A": 0, "B": 0, "C": 0}; holes = {"A": 0, "B": 0, "C": 0}; drawable_holes = 0; all_holes = 0
    for short, r in rows.items():
        k, have, want, why, det = judge(short, r, survey); tot[k] += 1; holes[k] += want; drawable_holes += have; all_holes += want
        out.append({"short": short, "county": r["county"], "played": bool(r["played"]), "class": k, "have": have, "want": want, "why": why, "detail": det})
    json.dump(out, open(os.path.join(OUT, "_coverage.json"), "w"), ensure_ascii=False, indent=1)
    name = {"A": "真實資料可畫", "B": "可畫、部分推論", "C": "要人補"}
    print("| 縣市 | 球場 | 打過 | 分類 | 可畫洞數 | 說明 | 明細 |\n|---|---|---|---|---|---|---|")
    for o in out:
        print(f"| {o['county']} | {o['short']} | {'✓' if o['played'] else ''} | {o['class']} {name[o['class']]} | {o['have']}/{o['want']} | {o['why']} | {o['detail']} |")
    print(f"\n全台 {len(out)} 座：A 真實資料可畫 {tot['A']} 座、B 可畫但部分推論 {tot['B']} 座、C 要人補 {tot['C']} 座"
          f"（C 裡面有一部分洞畫得出來的 {sum(1 for o in out if o['class'] == 'C' and o['have'])} 座）；洞數：現在畫得出來 {drawable_holes} / {all_holes} 洞。")


if __name__ == "__main__":
    main()
