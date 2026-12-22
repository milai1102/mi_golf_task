"""「成績→我的」的對照答案：把 data/raw/caddie/ 的每一場當成「只有桿弟紀錄」的場次，用 Python 的正式流程
（site_round.py → build_db.py → section_roundlist）算一次，印出場次卡片要的資料（JSON）。
tests/myrounds_node.js 用同一份桿弟紀錄跑網頁的 src/web/myrounds.js，兩邊逐洞比對。

在暫存資料夾裡跑（data/rounds 只放這幾場），不動這份 repo 的資料。
擊球路線的像素座標：每一洞的圖框（經緯度 → 像素）用網頁自己帶的那一份（reports/index.html 的 REPORT.cc），兩邊才是同一張圖。
原本 Python 從 data/raw/gps 重算圖框，網站在沒有這個資料夾的副本（git worktree）建的話圖框不同，像素對不起來、其他全部一樣，
就看不出真的不一致。圖框本身對不對由 myrounds_node.js 另外檢查（和桿弟頁從球場檔轉出來的一樣、像素長度和碼數對得起來）。
用法：python3 tests/myrounds_ref.py > 輸出.json    （要先有 reports/caddie.html、reports/index.html）
"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def page_frames():
    """網頁用的圖框：{(球場代碼, 洞號): ll}，和 src/web/myrounds.js 取的那一個一樣（有第 7 格用第 7 格，沒有用第 6 格）。"""
    h = open(os.path.join(ROOT, "reports/index.html"), encoding="utf-8").read(); cc = json.JSONDecoder().raw_decode(h[h.index("const REPORT = ") + 15:])[0]["cc"]
    return {(L["cid"], H[0]): (H[6] if len(H) > 6 else H[5]) for c in cc["courses"] for L in c["layouts"] for H in L["holes"] if len(H) > 5 and H[5]}

def main():
    T = tempfile.mkdtemp(prefix="myr_")
    shutil.copytree(os.path.join(ROOT, "src"), os.path.join(T, "src"), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(ROOT, "data"), os.path.join(T, "data"), ignore=shutil.ignore_patterns("swing", "processed", "rounds"))
    os.makedirs(os.path.join(T, "data/rounds")); os.makedirs(os.path.join(T, "reports"))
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
    from report import rounds
    rounds._GEOFIT = page_frames()
    con = sqlite3.connect(os.path.join(T, "data/processed/golf.db"))
    out = section_roundlist(con)["data"]
    rid = {(d, s): i for i, d, s in con.execute("SELECT round_id, date, course_short FROM rounds")}
    for R in out:                                          # 資料庫的洞、每一桿（球桿、類型、起點和落點的球位、距離、離旗桿、罰桿）：卡片上沒有全部的欄位，球位、距離要從這裡比
        i = rid[(R["date"], R["short"])]; R["db"] = {t: [list(r)[1:] for r in con.execute(f"SELECT * FROM {q} WHERE round_id = ? ORDER BY {o}", (i,))] for t, q, o in (("h", "holes", "seq"), ("s", "shots", "seq, shot_no"))}
    json.dump(out, sys.stdout, ensure_ascii=False)
    shutil.rmtree(T)

if __name__ == "__main__": main()
