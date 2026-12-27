"""瀏覽器裡分出來的（tests/swing_who.py --ids）和標準答案、離線的逐桿比：python3 cmpweb.py 結果.json 日期 影像資料夾 答案.json [離線 final.json]"""
import json, sys, datetime
R, day, d, ans = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3], json.load(open(sys.argv[4]))["swings"]
X = json.load(open(f"{d}/{day}/index.json")); lab = []
for cid, hit in R["ids"]:
    hm = datetime.datetime.fromtimestamp(cid / 1000).strftime("%H%M"); c = [r for r in X if abs(int(r["clip"][:2]) * 60 + int(r["clip"][2:4]) - int(hm[:2]) * 60 - int(hm[2:])) <= 1 and abs(r["hit"] - hit) < 0.6]
    lab.append(min(c, key=lambda r: abs(r["hit"] - hit))["id"] if c else f"離線沒有 {hm} {hit:.1f}秒")
g = {}; [g.__setitem__(i, k) for k, p in enumerate(R["people"]) for i in p["i"]]; bad = 0
for k, p in enumerate(R["people"]):
    w = [ans.get(lab[i], "?") for i in p["i"]]; own = max(set(w), key=w.count); bad += sum(x != own for x in w); print(f"  第 {k + 1} 位 {len(w)} 桿＝{own}", "" if all(x == own for x in w) else [lab[i] + x for i, x in zip(p["i"], w) if x != own])
no = sum("離線" in x for x in lab); print(f"  {len(lab)} 桿，錯放 {bad}，看不出來 {[lab[i] + ans.get(lab[i], '?') for i in R['unsure']]}，對不到離線的 {no}")
