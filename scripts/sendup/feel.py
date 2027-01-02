#!/usr/bin/env python3
"""「用得順嗎？」的統計：python3 scripts/sendup/feel.py [收件資料夾，預設 ~/golf_private/sendup]
答案（*_feel.json）留著；使用步驟（*_log_feel.txt）一週後就刪，所以每次跑先把沒算過的加進 feel_steps.json：只有「做到這一步的有幾份」，沒有誰做了什麼。有新的回答就跑一次。
比例附 95% 信賴區間（Wilson）。只含願意按的人，不代表全部的使用者；同一個人每個功能 90 天才會再問一次（src/web/uselog.js 的 MIFEEL）。"""
import glob, json, math, os, re, sys
NAME = {"rounds": "成績", "caddie": "桿弟", "swing": "影片", "": "沒說哪裡", "other": "其他（看同一段時間的回報問題）", "wrong": "數字不對", "chart": "看不懂圖", "small": "字太小", "edit": "想改成績", "course": "找不到球場", "yards": "碼數不準", "record": "不好記桿", "lost": "不知道按哪裡", "miss": "沒抓到揮桿", "trace": "軌跡不準", "slow": "太慢、會卡", "save": "錄不了、存不了"}
LINE = re.compile(r"第 \d+ 天 \d\d:\d\d:\d\d ([^（×]{2,30}?)(?:（.*）)?(?: ×\d+)?")
PATH = {"桿弟": ["打開桿弟", "桿弟・上場", "桿弟・選球場", "桿弟・記一桿", "桿弟・記成績", "桿弟・打完一場"], "影片": ["打開影片", "影片・開相機", "影片・錄好一段", "影片・找到揮桿", "影片・看影片", "影片・存檔或分享"], "成績": ["打開成績", "成績・點開一場", "打開成績・統計"]}
# 「設定 → 喜歡哪個功能」（src/web/about/like.js 的 F、W）：{功能: (名稱, {原因})}
LIKE = {"cam": ("錄影剪揮桿", {"miss": "沒抓到揮桿", "slow": "太慢", "save": "存不出去", "how": "不會用"}), "trace": ("球的軌跡", {"wrong": "線不準", "none": "常常沒有線", "yd": "碼數不準", "slow": "太慢"}), "yards": ("離旗桿碼數", {"wrong": "碼數不準", "slow": "跳得慢", "sun": "太陽下看不清", "how": "看不懂"}), "club": ("球桿建議", {"wrong": "建議不合理", "mine": "不合我的距離", "many": "太複雜", "how": "看不懂"}),
        "shot": ("記每一桿", {"many": "步驟太多", "forget": "會忘記按", "miss": "常按錯", "how": "看不懂"}), "plan": ("賽前規劃", {"course": "找不到球場", "many": "步驟太多", "hard": "不好拖", "how": "看不懂"}), "score": ("成績和統計", {"wrong": "數字不對", "chart": "看不懂圖", "small": "字太小", "edit": "不好改"})}
BAD = re.compile(r"出錯|沒開|打不開|失敗|沒找到|找不到|沒存好|存不出去")

def steps(txt):
    """一份使用步驟做過哪幾步（不重複）"""
    m = re.search(r"==== 使用步驟\n(.*?)\n==== 使用步驟結束", txt, re.S)
    return {x.group(1) for x in map(LINE.fullmatch, m.group(1).split("\n")) if x} if m else set()

def wilson(k, n, z=1.96):
    if not n: return 0, 1
    p = k / n; d = 1 + z * z / n; c = (p + z * z / 2 / n) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return max(0, c - h), min(1, c + h)

def tally(box, F):
    """把還沒算過的使用步驟加進去"""
    p = os.path.join(box, "feel_steps.json"); T = {"n": 0, "steps": {}, "done": []}
    if os.path.exists(p): T = json.load(open(p, encoding="utf-8"))
    for f, o in F:
        k = os.path.basename(f)[:15]; g = f.replace("_feel.json", "_log_feel.txt")
        if k in T["done"] or not os.path.exists(g): continue
        T["n"] += 1; T["done"].append(k)
        for s in steps(open(g, encoding="utf-8", errors="replace").read()): T["steps"][s] = T["steps"].get(s, 0) + 1
    with open(p + ".t", "w", encoding="utf-8") as h: json.dump(T, h, ensure_ascii=False, indent=1)
    os.replace(p + ".t", p); return T

def like(box):
    """喜歡哪個功能：一份一份列出來。人少的時候票數差一兩票不代表什麼，先看原因和寫的字（字在同一個編號的 *_note.json，一週後刪）"""
    F = sorted(glob.glob(os.path.join(box, "2*", "*_like.json")))
    if not F: return
    A = [json.load(open(f, encoding="utf-8")) for f in F]; nm = lambda c: LIKE[c][0] if c in LIKE else "沒選"; cnt = lambda k: sorted(((sum(o[k] == c for o in A), c) for c in LIKE), reverse=True)
    print("\n喜歡哪個功能：%d 份（第一次填的 %d 份）" % (len(A), sum(not o["nth"] for o in A)))
    print("  最喜歡：" + "、".join("%s %d" % (nm(c), n) for n, c in cnt("a") if n) + "；說不上來 %d" % sum(not o["a"] for o in A)); print("  最想改：" + "、".join("%s %d" % (nm(c), n) for n, c in cnt("b") if n) + "；都不用改 %d" % sum(not o["b"] for o in A))
    for f, o in zip(F, A):
        t = f.replace("_like.json", "_note.json"); tx = json.load(open(t, encoding="utf-8"))["text"] if os.path.exists(t) else ""; W = LIKE.get(o["b"], ("", {}))[1]
        print("    %s v%s　最喜歡 %s　最想改 %s%s%s" % (o["day"], o["ver"], nm(o["a"]), nm(o["b"]), "（" + "、".join(W.get(k, "其他") for k in o["k"]) + "）" if o["k"] else "", "　「" + tx + "」" if tx else ""))

def main():
    box = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/golf_private/sendup")
    F = [(f, json.load(open(f, encoding="utf-8"))) for f in sorted(glob.glob(os.path.join(box, "2*", "*_feel.json")))]; T = tally(box, F); A = [o for _, o in F]; print("收到 %d 個回答" % len(A)); like(box)
    def row(t, k, m): lo, hi = wilson(k, m); print("  %s\t%d／%d\t%.0f%%（%.0f–%.0f%%）" % (t, k, m, 100 * k / m, 100 * lo, 100 * hi))
    for q in ("caddie", "swing", "rounds"):
        S = [o for o in A if o["q"] == q]
        if not S: continue
        print("\n" + NAME[q]); row("很順", sum(o["ok"] for o in S), len(S)); N = [o for o in S if not o["ok"]]; C = {}
        for v in sorted({o["ver"] for o in S}, key=int): W = [o for o in S if o["ver"] == v]; print("    v%s 很順 %d／%d" % (v, sum(o["ok"] for o in W), len(W)))
        for o in N: C[o["k"]] = C.get(o["k"], 0) + 1
        for k, v in sorted(C.items(), key=lambda x: -x[1]): row("不順：" + NAME.get(k, k), v, len(N))
    if not T["n"]: return
    print("\n做到哪一步（%d 份使用步驟，每份是那支手機最近 14 天）" % T["n"])
    for t, L in PATH.items(): print("  " + t + "：" + " → ".join("%s %d" % (re.sub("^打開.*・", "", x).split("・")[-1], T["steps"].get(x, 0)) for x in L))
    B = sorted(((v, k) for k, v in T["steps"].items() if BAD.search(k)), reverse=True)
    if B: print("  碰到問題的：" + "、".join("%s %d 份" % (k, v) for v, k in B))

if __name__ == "__main__": main()
