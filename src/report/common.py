"""報表共用：路徑、個人設定、統計小工具、球桿用途。其他 report 模組都從這裡開始。"""

import csv, datetime, glob, json, os, shutil, sqlite3, statistics, tempfile
import math, sys, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # src/
import merge_shots   # 手錶與網站兩個來源的擊球合併

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 專案根目錄
DB, OUT = os.path.join(ROOT, "data/processed/golf.db"), os.path.join(ROOT, "reports/index.html")
# 個人設定（球桿名稱、球袋、簡寫、短球場、要不要訓練計劃頁）：data/config.json。新使用者用 src/setup_config.py 從自己的資料產生，見 docs/guide/SETUP.md
CFG = json.load(open(os.path.join(ROOT, "data/config.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "data/config.json")) else {}
_C = CFG.get("clubs", {})
DRIVER, FAIRWAY, CHIP_CLUB, SAND_CLUB = _C.get("driver", "Driver"), _C.get("fairway", ""), _C.get("chip", ""), _C.get("sand", "")
WOODS = set(CFG.get("woods", [])); ABBR = CFG.get("abbr", {}); SITE_TITLE = CFG.get("site_title", "高爾夫數據"); APP_NAME = CFG.get("app_name", SITE_TITLE); PLAN_ON = bool(CFG.get("plan", False))
LOCAL_ON = bool(CFG.get("local_data", False))   # 新版（2026-12-18）：網站不放任何人的成績，成績頁、桿弟的「依紀錄」都用這台裝置上的資料在瀏覽器裡算（src/web/local*.js）
MIN_N = 10        # 樣本少於此數的球桿不畫
SUCCESS = 0.9     # 成功：打到該桿眾數的 90% 以上（整頁統一用 90%，色條也涵蓋 90% 的球）

def t_pvalue(t, df):
    """t 分布的雙尾 p 值（數值積分，不依賴 scipy）。"""
    import math
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    a, n = abs(t), 4000; hstep = 80 / n
    area = sum((1 if i in (0, n) else 4 if i % 2 else 2) * f(a + i * hstep) for i in range(n + 1)) * hstep / 3
    return min(1.0, 2 * area)

def add_trend(sec, unit):
    """替趨勢圖加上線性迴歸的趨勢線：對場次順序迴歸，回報每 10 場的變化與是否顯著。"""
    ys = [d["v"] for d in sec["data"]]; n = len(ys); xs = list(range(n))
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs); b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx; a = my - b * mx
    sse = sum((y - a - b * x) ** 2 for x, y in zip(xs, ys)); se = (sse / (n - 2) / sxx) ** 0.5
    pv = t_pvalue(b / se, n - 2) if se else 0.0
    lo_t, hi_t = 0.0, 20.0                                    # 用二分法找 95% 的 t 臨界值
    for _ in range(40):
        mid = (lo_t + hi_t) / 2
        if t_pvalue(mid, n - 2) > 0.05: lo_t = mid
        else: hi_t = mid
    s_res = (sse / (n - 2)) ** 0.5
    band = [[round(a + b * x - hi_t * s_res * (1 / n + (x - mx) ** 2 / sxx) ** 0.5, 2),
             round(a + b * x + hi_t * s_res * (1 / n + (x - mx) ** 2 / sxx) ** 0.5, 2)] for x in xs]   # 迴歸線的 95% 信賴帶
    sec.setdefault("opts", {})["trend"] = {"y0": round(a, 2), "y1": round(a + b * (n - 1), 2), "per10": round(b * 10, 1), "sig": pv < 0.05,
                                           "unit": unit, "band": band}
    sec["note"] += f" 橫軸依場次順序等距排列。趨勢線是對場次順序做線性迴歸：每 10 場 {b * 10:+.1f}{unit}，p = {pv:.3f}；p 小於 0.05 才算統計上顯著。趨勢線畫成虛線，淡色帶狀是迴歸線的 95% 信賴帶。"
    return sec

def pct(a, p):
    a = sorted(a); i = (len(a) - 1) * p; lo = int(i); hi = min(lo + 1, len(a) - 1)
    return a[lo] + (a[hi] - a[lo]) * (i - lo)

TYPE_LABEL = {"wood": "木桿", "hybrid": "鐵木桿", "iron": "鐵桿", "wedge": "挖起桿"}   # 球桿的種類（使用者 2026-12-28：用一般的分法，不用自己的全揮桿、救球桿、練習中），順序即圖上的順序

def club_type(name):
    """桿名 → 種類（和 src/web/bagcore.js 的 typeOf 同一套）。看不出來的當挖起桿（P、A、S、幾度）。"""
    if re.search(r"鐵木|hybrid", name, re.I): return "hybrid"
    if re.search(r"木|wood|driver", name, re.I): return "wood"
    return "iron" if re.search(r"鐵|iron", name, re.I) else "wedge"

def club_roles():
    """data/club_roles.csv：哪幾支是切球用的（chip），其他是 full。以前的 recovery、practice 讀成 full（2026-12-28）。"""
    path = os.path.join(ROOT, "data/club_roles.csv")
    return {r["club"]: "chip" if r["role"] == "chip" else "full" for r in csv.DictReader(open(path, encoding="utf-8-sig"))} if os.path.exists(path) else {}

def kde_mode(a):
    """眾數：用高斯核密度估計找出分布的最高點（最常打出的距離），比 10 碼一格的直方圖精細。"""
    import math
    n = len(a); sd = statistics.pstdev(a); iqr = pct(a, .75) - pct(a, .25)
    h = max(0.9 * min(sd, iqr / 1.34 if iqr else sd) * n ** -0.2, 3)
    best, peak = None, -1
    for x in range(int(min(a)), int(max(a)) + 1):
        d = sum(math.exp(-0.5 * ((x - v) / h) ** 2) for v in a)
        if d > peak: best, peak = x, d
    return best
