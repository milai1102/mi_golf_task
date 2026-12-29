"""新使用者第一步：把原作者（milai1102）的個人資料清掉，換成空白的起點。只需要執行一次。

用法：python3 src/new_user.py --yes
會做的事：
  1. 刪除原作者的資料：data/raw/parts、data/raw/gps、data/raw/caddie（桿弟網頁的紀錄）、data/rounds、data/processed、
     data/config.json、data/about.json（設定頁的自我介紹）與 reports/about/（照片）、reports/author_data.json（成績範例）、reports/demo/ 的影片和影片封面、data/club_roles.csv、data/course_ratings.csv、data/shot_fixes.csv、reports/*.html、data/swing（揮桿影片，本來就不進版控）
     reports/demo/ 的 rec*.webp、save_*.webp（畫面上的小圖，原作者的揮桿去背）會留著，刪了畫面破圖：請換成你自己的，檔名不變
  2. 保留可以共用的球場資料：data/course_geo（球洞輪廓）、data/course_preview 與 data/course_build（還沒打過的球場）、
     data/course_model 與 data/tw_courses.csv（全台球場的球洞圖資料、球場清單）、
     data/photos 與 data/areas（公開的空拍照片）、reports/vendor（姿勢辨識程式庫）、reports/howto（「使用說明」的截圖；換成自己的畫面跑 scripts/howto_shots.py）、data/raw/course_names.csv（球場中文名）、data/layout_names.csv、data/garmin_layouts.csv（球場代碼 → Garmin 分區名稱）、全部程式
  3. 把原作者的工作紀錄 CLAUDE.md 搬到 docs/original_author_CLAUDE.md，換上給新使用者的簡短版（docs/templates/CLAUDE.new_user.md）
  4. 建立標記檔 data/.my_data，之後再執行會拒絕（避免誤刪你自己的資料）
做完之後照 docs/guide/SETUP.md 第 3 步繼續。
"""
import glob, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)

def main(argv):
    if os.path.exists(J("data/.my_data")):
        sys.exit("已經初始化過了（data/.my_data 存在），沒有刪除任何東西。這個資料夾裡是你自己的資料。")
    if "--yes" not in argv:
        sys.exit(__doc__ + "\n沒有執行：確定要清掉原作者的資料，請加上 --yes。")
    if not os.path.exists(J("docs/templates/CLAUDE.new_user.md")): sys.exit("錯誤：找不到 docs/templates/CLAUDE.new_user.md，專案不完整，請重新下載。沒有刪除任何東西。")
    removed = 0
    for pat in ("data/raw/parts/*", "data/raw/gps/*", "data/raw/caddie/*", "data/rounds/*", "data/swing/*", "reports/*.html", "reports/demo/*.mp4", "reports/demo/*.jpg", "*.png"):
        for p in glob.glob(J(pat)):
            if os.path.isfile(p): os.remove(p); removed += 1
    for p in ("data/config.json", "data/about.json", "data/club_roles.csv", "data/course_ratings.csv", "data/shot_fixes.csv", "reports/author_data.json"):
        if os.path.exists(J(p)): os.remove(J(p)); removed += 1
    shutil.rmtree(J("data/processed"), ignore_errors=True)
    shutil.rmtree(J("reports/about"), ignore_errors=True)
    for d in ("data/raw/parts", "data/raw/gps", "data/raw/caddie", "data/rounds", "reports"):
        os.makedirs(J(d), exist_ok=True); open(J(d, ".gitkeep"), "w").close()
    if os.path.exists(J("CLAUDE.md")) and not os.path.exists(J("docs/original_author_CLAUDE.md")):
        shutil.move(J("CLAUDE.md"), J("docs/original_author_CLAUDE.md"))
    shutil.copyfile(J("docs/templates/CLAUDE.new_user.md"), J("CLAUDE.md"))
    open(J("reports/index.html"), "w", encoding="utf-8").write("<!doctype html><meta charset='utf-8'><p>還沒有資料。請照 docs/guide/SETUP.md 匯入你的 Garmin 資料。</p>")
    open(J("data/.my_data"), "w", encoding="utf-8").write("這個資料夾已經初始化成新使用者的資料（src/new_user.py）。\n")
    print(f"完成：刪除 {removed} 個原作者的檔案；CLAUDE.md 已換成新使用者版本（原本的在 docs/original_author_CLAUDE.md）。")
    print("還留著、請換成你自己的：reports/demo/ 的 rec*.webp、save_*.webp（畫面上的小圖，是原作者的揮桿）。")
    print("下一步：docs/guide/SETUP.md 第 3 步（下載你的 Garmin 資料）。隨時可以執行 python3 src/check_setup.py 看進度。")

if __name__ == "__main__":
    main(sys.argv[1:])
