"""軌跡的成績表（使用者 2026-12-15：以後都列這一張）。

    python3 scripts/traj/score.py <tests/swing_traj.py --json 輸出的資料夾> [--all] [--md] [--old]

只算現行測試集（data/swing/<球桿>/raw/ 裡還在的）。2026-12-16 起不是網頁 1080p 的影片都移到 data/swing/old/，
結果資料夾裡它們的舊結果略過；--old 才一起列進參考表。

每一類球桿：桿數／有畫出線／其中離譜／算對／比例。有畫出來、不離譜就算對。
**主表只算「網頁 1080p 錄的」**（使用者 2026-12-15 深夜：驗證只能用我們系統自己錄出來的水準；手機原生相機、別人傳來的影片
不會發生在我們的系統裡，只當參考）；其他來源另外列一張參考表（--all 才照球桿細分）。

來源照檔名分（之後影片搬進 data/swing/<球桿>/raw/web1080/ 這種資料夾時，改 source() 這一個函式就好）：
  網頁 1080p   檔名有 camera_日期_時間 或 swing_日期_時間，而且寫了 1080
  網頁 720p60  同上、沒寫 1080（2026-12-14 以前的預設，2026-12-15 拿掉了）
  iPhone 相機  IMG_xxxx
  其他         別人傳來的、舊的

空揮（noball）的「算對」＝沒有畫出線（2026-12-18 起；畫了就算離譜）。
離譜＝寫了距離（trust 不是 none）而且明顯不可能：切球超過 60 碼、鐵桿超過 180 碼、一號木不到 100 碼、鐵木桿不到 90 碼。
"""
import json, glob, os, re, sys, collections
SRC = ["網頁 1080p", "網頁 720p60", "iPhone 相機", "其他"]
CLUBS = ["室內切球", "練習場切球", "鐵桿", "一號木", "鐵木桿", "混合", "空揮"]
def source(n):
    if re.search(r"(camera|swing)_20\d{6}_\d{4}(\d{2})?b?(_z\d+)?$", n): return SRC[0] if "1080" in n else SRC[1]
    if "IMG_" in n and "7197" not in n: return SRC[2]
    return SRC[3]
def club(n):
    c = n.split("__")[0]
    if c == "chip": return "室內切球" if (("z70" in n and "range" not in n) or "indoor" in n) else "練習場切球"
    return {"iron": "鐵桿", "driver": "一號木", "hybrid": "鐵木桿", "mixed": "混合", "noball": "空揮"}.get(c, c)
def absurd(c, t):
    if t.get("trust") == "none": return False
    yd = t.get("yd") or 0
    return (c in ("室內切球", "練習場切球") and yd > 60) or (c == "鐵桿" and yd > 180) or (c == "一號木" and yd < 100) or (c == "鐵木桿" and yd < 90)
def current():
    """現行測試集（data/swing/<球桿>/raw/ 裡的）。2026-12-16 起不是網頁 1080p 的都移到 data/swing/old/，不再算進來（--old 才當參考列出）"""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "swing")
    return {c + "__" + os.path.splitext(f)[0] for c in os.listdir(root) if os.path.isdir(os.path.join(root, c, "raw")) for f in os.listdir(os.path.join(root, c, "raw"))}
def load(d):
    rows = []; cur = current(); old = "--old" in sys.argv
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        n = os.path.basename(f)[:-5]
        if n not in cur and not old: continue
        j = json.load(open(f))
        for i, s in enumerate(j.get("shots", [])):
            t = s.get("tj") or {}; c = club(n)
            rows.append({"file": n, "k": i + 1, "src": source(n), "club": c, "line": bool(t.get("done")), "bad": bool(t.get("done")) and absurd(c, t), "why": t.get("why"), "yd": t.get("yd"), "trust": t.get("trust"), "sec": ((t.get("tm") or {}).get("all") or 0) / 1000})
    return rows
def table(rows, key, order, md):
    out = []; tot = [0, 0, 0, 0]
    for g in order:
        R = [r for r in rows if r[key] == g]
        if not R: continue
        n, l, b = len(R), sum(r["line"] for r in R), sum(r["bad"] for r in R)
        ok = n - l if g == "空揮" else l - b  # 空揮（noball）：沒有球，畫出任何線都是錯的（2026-12-18 起「算對」＝沒有畫線）
        if g == "空揮": b = l
        tot = [tot[0] + n, tot[1] + l, tot[2] + b, tot[3] + ok]; out.append((g, n, l, b, ok))
    if len(out) > 1: out.append(("合計", *tot))
    if md: print("| | 桿數 | 有畫出線 | 其中離譜 | 算對 | 比例 |\n|---|---|---|---|---|---|")
    for g, n, l, b, ok in out:
        print(("| %s | %d | %d | %d | %d | %.0f%% |" if md else "%-8s 桿 %3d　線 %3d　離譜 %d　算對 %3d　%3.0f%%") % (g, n, l, b, ok, 100 * ok / n))
def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; md = "--md" in sys.argv; rows = load(a[0])
    main_ = [r for r in rows if r["src"] == SRC[0]]
    print("主表：%s（%d 段、%d 桿）" % (SRC[0], len({r["file"] for r in main_}), len(main_))); table(main_, "club", CLUBS, md)
    print("\n參考（不算驗收）：照來源"); table(rows, "src", SRC, md)
    if "--all" in sys.argv:
        for s in SRC[1:]:
            R = [r for r in rows if r["src"] == s]
            if R: print("\n參考：" + s); table(R, "club", CLUBS, md)
    bad = [r for r in rows if r["bad"]]
    if bad: print("\n離譜的：" + "；".join("%s 第 %d 桿 %s 碼（%s，%s）" % (r["file"][-28:], r["k"], r["yd"], r["trust"], r["src"]) for r in bad))
    why = collections.Counter((r["club"], r["why"]) for r in main_ if not r["line"])
    if why: print("主表沒有線的原因：" + "；".join("%s %s×%d" % (c, w, k) for (c, w), k in why.most_common()))
    sec = sorted(r["sec"] for r in main_ if r["sec"])
    if sec: print("主表每一桿算幾秒：中位 %.1f、最久 %.1f" % (sec[len(sec) // 2], sec[-1]))
if __name__ == "__main__": main()
