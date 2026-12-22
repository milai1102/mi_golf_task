"""全台覆蓋率：data/tw_courses.csv 的每一座球場，現在的檔有多少真的資料。

三類：
  真實：每一洞都有洞號、發球台、旗桿，而且都不是推論的（gps／garmin／osm／web／aerial／manual／scorecard）
  部分：可信度低（low）的洞超過三成、有一部分洞有位置（其他只有計分卡或什麼都沒有）、洞號不明、或旗桿有一成以上是推論的
  最低限度：沒有任何一洞的位置，只有球場範圍（＋計分卡）
另外列：有沒有計分卡、碼數檢查不合幾洞、要人確認幾洞。
輸出 markdown 表到標準輸出；data/course_model/_coverage.json 留一份。

用法：python3 src/course_model/coverage.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT
import fmt
from build import tw_courses

REAL = ("gps", "garmin", "osm", "manual", "scorecard", "web", "aerial")
NAME = {"real": "真實", "part": "部分", "min": "最低限度", "none": "沒有檔"}


def judge(short, row):
    fp = os.path.join(OUT, f"{short}.txt"); want = int(row["holes"])
    if not os.path.exists(fp): return {"class": "none", "have": 0, "want": want, "card": False, "bad": 0, "todo": 0, "src": ""}
    M = fmt.load(fp)
    pos = [H for H in M["holes"] if fmt.one(H, "pin") and fmt.one(H, "tee")]
    have = len(pos); want = max(want, len([H for H in M["holes"] if H["nine"] != "X"]) if M["holes"] else want)
    numbered = all(H["nine"] != "X" for H in pos)
    real = sum(1 for H in pos if fmt.one(H, "pin")["src"] in REAL and fmt.one(H, "tee")["src"] in REAL + ("inferred",))
    card = bool(M.get("tees")) or any(fmt.card_yd(M, H) for H in M["holes"])
    bad = sum(1 for H in M["holes"] for t in fmt.items(H, "todo") if t["note"].startswith("碼數檢查"))
    todo = sum(1 for H in M["holes"] if fmt.items(H, "todo"))
    low = sum(1 for H in pos if any(fmt.one(H, k)["src"] in ("aerial", "web") and fmt.one(H, k)["conf"] == "low" for k in ("pin", "tee")))   # 人點的、自己標低可信（洞序或位置是推的）
    if not have: k = "min"
    elif have >= want and numbered and real >= 0.9 * have and low <= 0.3 * have: k = "real"
    else: k = "part"
    src = ",".join(s["id"] for s in M["sources"])
    return {"class": k, "have": have, "want": want, "card": card, "bad": bad, "todo": todo, "src": src, "pin_real": real, "low": low}


def main():
    rows = tw_courses(); out = []; tot = {k: 0 for k in NAME}; hv = wt = 0
    for short, r in rows.items():
        j = judge(short, r); j.update(short=short, county=r["county"], played=bool(r["played"])); out.append(j)
        tot[j["class"]] += 1; hv += j["have"]; wt += j["want"]
    json.dump(out, open(os.path.join(OUT, "_coverage.json"), "w"), ensure_ascii=False, indent=1)
    print("| 縣市 | 球場 | 打過 | 分類 | 有位置的洞 | 計分卡 | 碼數不合 | 低可信 | 要人確認的洞 | 來源 |\n|---|---|---|---|---|---|---|---|---|---|")
    for o in out:
        print(f"| {o['county']} | {o['short']} | {'✓' if o['played'] else ''} | {NAME[o['class']]} | {o['have']}/{o['want']} | {'✓' if o['card'] else ''} | {o['bad'] or ''} | {o.get('low') or ''} | {o['todo'] or ''} | {o['src']} |")
    print(f"\n全台 {len(out)} 座：真實 {tot['real']}、部分 {tot['part']}、最低限度 {tot['min']}、沒有檔 {tot['none']}；"
          f"有計分卡 {sum(o['card'] for o in out)} 座；有位置的洞 {hv} / {wt}。")


if __name__ == "__main__":
    main()
