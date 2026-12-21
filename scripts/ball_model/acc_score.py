"""第一階段驗收：切到的揮桿桿數和標準答案比（使用者 2026-12-13 22:28 定的條件）。
用法：python3 scripts/ball_model/acc_score.py data/swing/eval/<次> [data/swing/eval/<另一次> …]
標準答案在 data/swing/truth/counts.json（使用者填的，每段幾桿，drop＝抽掉）。
寫出每段：答案、切到幾桿、花幾秒；最後照球桿分類寫兩個數字（使用者 2026-12-14 14:32–14:34，兩個都要 ≥ 90%，每一類都要看）：
找到率＝Σmin(切到, 答案)/Σ答案（漏切，比較嚴重），切對率＝Σmin(切到, 答案)/Σ切到（假切，使用者可以刪）。
給兩次以上的結果時，多一欄「每次一樣」：每一段各次的桿數一樣、擊球時間差都在 0.1 秒內。
**空揮不算一桿**（使用者 2026-12-18：空揮不切才算對）：counts.json 的 n 只算打到球的；data/swing/truth/swings.json 記了空揮時間（practice）的影片，
切到的擊球時間離空揮 1 秒內（而且比離 hits 裡真的擊球還近）的那一桿算假切（不拿來抵答案），所以「切了空揮、漏了真的那一桿」不會被當成對。"""
import collections, json, os, sys

T = json.load(open("data/swing/truth/counts.json"))
SW = json.load(open("data/swing/truth/swings.json"))
PR = {k: v.get("practice") or [] for k, v in SW.items()}
HT = {k: v.get("hits") or [] for k, v in SW.items()}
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
by = collections.defaultdict(lambda: [0, 0, 0])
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
    # 切到空揮：離空揮 1 秒內、而且比離任何一個真的擊球還近（2026-12-21：切球先空揮 0.5 秒再打，切到真的那一下不能算成空揮）
    near = lambda t, L: min((abs(t - p) for p in L), default=9)
    pz = sum(1 for s in (j0 or {}).get("swings", []) if near(s["hit"], PR.get(k, [])) <= 1.0 and near(s["hit"], PR.get(k, [])) < near(s["hit"], HT.get(k, [])))
    ok0 = min(c0 - pz, n)
    if pz: row += f"  （切到空揮 {pz}）"
    tot += n; hit += ok0; over += c0 - ok0
    b = by[k.split("/")[0]]; b[0] += n; b[1] += ok0; b[2] += c0
    if len(runs) > 1:
        ok = all(h is not None and len(h) == len(hits[0]) and all(abs(a - b) <= 0.1 for a, b in zip(h, hits[0])) for h in hits)
        row += "   是" if ok else "   否"
        if not ok:
            same_bad.append(k)
    print(row)
pct = lambda a, b: a / b if b else 1.0
print(f'\n{"球桿":<8}{"答案":>5}{"找到":>5}{"找到率":>8}{"切出":>6}{"假切":>5}{"切對率":>8}')
for c in sorted(by):
    n, m, cut = by[c]
    bad = "" if pct(m, n) >= 0.9 and pct(m, cut) >= 0.9 else "  ← 未達 90%"
    print(f"{c:<8}{n:>5}{m:>5}{pct(m, n):>8.1%}{cut:>6}{cut - m:>5}{pct(m, cut):>8.1%}{bad}")
allc = sum(v[2] for v in by.values())
print(f"{'全部':<8}{tot:>5}{hit:>5}{pct(hit, tot):>8.1%}{allc:>6}{allc - hit:>5}{pct(hit, allc):>8.1%}")
print("目標：每一類找到率、切對率都 ≥ 90%")
if len(runs) > 1:
    print(f"每次一樣：{len(T) - sum(1 for v in T.values() if v['drop']) - len(same_bad)} 段一樣，{len(same_bad)} 段不一樣")
