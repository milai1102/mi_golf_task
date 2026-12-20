"""「成績→我的」的對照答案：把 data/raw/caddie/ 的每一場當成「只有桿弟紀錄」的場次，用 Python 的正式流程
（site_round.py → build_db.py → section_roundlist）算一次，印出場次卡片要的資料（JSON）。
tests/myrounds_node.js 用同一份桿弟紀錄跑網頁的 src/web/myrounds.js，兩邊逐洞比對。

在暫存資料夾裡跑（data/rounds 只放這幾場），不動這份 repo 的資料。
用法：python3 tests/myrounds_ref.py > 輸出.json    （要先有 reports/caddie.html）
"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    T = tempfile.mkdtemp(prefix="myr_")
    shutil.copytree(os.path.join(ROOT, "src"), os.path.join(T, "src"), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(ROOT, "data"), os.path.join(T, "data"), ignore=shutil.ignore_patterns("swing", "processed", "rounds"))
    os.makedirs(os.path.join(T, "data/rounds")); os.makedirs(os.path.join(T, "reports"))
    shutil.copytree(os.path.join(ROOT, "scripts/course_model"), os.path.join(T, "scripts/course_model"), ignore=shutil.ignore_patterns("__pycache__"))   # 球場簡圖：ingest_caddie 用 caddie_dump.js 轉球場
    if os.path.exists(os.path.join(T, "data/shot_fixes.csv")): os.remove(os.path.join(T, "data/shot_fixes.csv"))   # 作者事後確認的球桿、下水（照場次檔名對）手機上沒有
    ex = os.environ.get("MYR_EXTRA")                       # 測試用：另外加進來的桿弟紀錄（例如有「開始推桿」的點）
    if ex:
        for f in os.listdir(ex):
            if f.endswith(".json"): shutil.copy(os.path.join(ex, f), os.path.join(T, "data/raw/caddie", f))
    shutil.copy(os.path.join(ROOT, "reports/caddie.html"), os.path.join(T, "reports/caddie.html"))
    q = dict(stdout=subprocess.DEVNULL, check=True)
    subprocess.run([sys.executable, "src/site_round.py"], cwd=T, **q)
    os.makedirs(os.path.join(T, "data/processed"))
    subprocess.run([sys.executable, "src/build_db.py"], cwd=T, **q)
    sys.path.insert(0, os.path.join(T, "src"))
    from report.roundlist import section_roundlist
    con = sqlite3.connect(os.path.join(T, "data/processed/golf.db"))
    out = section_roundlist(con)["data"]
    json.dump(out, sys.stdout, ensure_ascii=False)
    shutil.rmtree(T)

if __name__ == "__main__": main()
