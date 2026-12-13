"""第一階段驗收：切到的揮桿桿數和標準答案比（使用者 2026-12-13 22:28 定的條件）。
用法：python3 scripts/ball_model/acc_score.py data/swing/eval/<次> [data/swing/eval/<另一次> …]
標準答案在 data/swing/truth/counts.json（使用者填的，每段幾桿，drop＝抽掉）。
寫出每段：答案、切到幾桿、少幾桿、多幾桿、花幾秒；最後一行是「切到的比例」＝Σmin(切到, 答案)/Σ答案（目標 ≥ 90%）。
給兩次以上的結果時，多一欄「每次一樣」：每一段各次的桿數一樣、擊球時間差都在 0.1 秒內。"""
import json, os, sys

T = json.load(open("data/swing/truth/counts.json"))
runs = sys.argv[1:]
R = []
for d in runs:
    m = {}
    for f in os.listdir(d):
        if f.endswith(".json"):
            j = json.load(open(os.path.join(d, f)))
            m[j["club"] + "/" + os.path.splitext(j["video"])[0]] = j
    R.append(m)
tot = hit = over = 0
same_bad = []
print(f'{"影片":<58}{"答案":>4}' + "".join(f'{"切到":>5}{"秒":>5}' for _ in runs) + ("  一樣" if len(runs) > 1 else ""))
for k, v in T.items():
    if v["drop"]:
        continue
    n = v["n"]
    row = f"{k[:58]:<58}{n:>4}"
    hits = []
    for m in R:
        j = m.get(k)
        c = len(j["swings"]) if j else -1
        hits.append(sorted(s["hit"] for s in j["swings"]) if j else None)
        row += f"{c:>5}{(j or {}).get('sec', 0):>5}"
    j0 = R[0].get(k)
    c0 = len(j0["swings"]) if j0 else 0
    tot += n; hit += min(c0, n); over += max(c0 - n, 0)
    if len(runs) > 1:
        ok = all(h is not None and len(h) == len(hits[0]) and all(abs(a - b) <= 0.1 for a, b in zip(h, hits[0])) for h in hits)
        row += "   是" if ok else "   否"
        if not ok:
            same_bad.append(k)
    print(row)
print(f"\n切到 {hit}/{tot} = {hit / tot:.1%}（目標 ≥ 90%），多切 {over} 桿")
if len(runs) > 1:
    print(f"每次一樣：{len(T) - sum(1 for v in T.values() if v['drop']) - len(same_bad)} 段一樣，{len(same_bad)} 段不一樣")
