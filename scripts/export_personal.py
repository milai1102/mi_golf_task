"""把原作者的完整歷史（data/processed/golf.db ＋ 場次頁、球場頁要的座標）匯出成一個檔，在手機或電腦的「關於 → 匯入備份」放進去（新版，2026-12-18）。

新版的網站不放任何人的成績：成績頁、桿弟的「依紀錄」全部從這台裝置上的資料算（src/web/local*.js）。
這個檔就是「裝置上的資料」的來源之一（另一個是桿弟記的場次），內容是資料庫的三張表照原樣（每一場一筆，
round_id 不帶，手機上照檔名重新編），加上每一場的擊球座標（round_gps）、分區（round_parts）、
有沒有桿弟紀錄、球場頁要的旗桿座標，以及桿弟的左右偏差（要球洞路線才算得出來，手機上還不算）。

檔案有個人資料（日期、球場、每一桿的位置）：預設寫到 ~/golf_private/，不在 repo 裡、不進版控。
之後每打完一場、跑完 update.py，再匯出一次、再匯入一次：同一場（日期＋球場）以新的檔為準，手機上有、檔案沒有的不刪。

用法：python3 scripts/export_personal.py [--out 資料夾或檔名]
　　　python3 scripts/export_personal.py --public　→ reports/author_data.json（網站上「看作者的高爾夫球資料」讀的檔，同一種格式，要進版控；
　　　每一場的擊球位置和原本網站場次頁畫的一樣，整天的 GPS 軌跡、桿弟的測試紀錄不在裡面）。每新增一場、跑完 update.py 就重新產生一次。
"""
import contextlib, datetime, io, json, os, shutil, sqlite3, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

RCOLS = ["file", "date", "course", "layouts", "category", "holes_played", "strokes", "par", "over_par", "shots_recorded", "has_putts",
         "rating", "slope", "rating_approx", "adj_strokes", "differential", "course_short"]
HCOLS = ["seq", "hole", "layout", "par", "strokes", "over_par", "putts", "putts_source", "unrecorded", "penalties", "fairway", "length_m", "length_yd",
         "shots_recorded", "strokes_to_green", "first_putt_steps"]
SCOLS = ["seq", "shot_no", "club", "shot_type", "start_lie", "end_lie", "distance_m", "distance_yd", "to_pin_start_m", "to_pin_end_m", "source", "watch_club", "hazard"]

def build(db):
    from report.pages import round_gps, round_parts, layout_labels, merge_shots, section_caddie, CFG, SITE_TITLE
    import csv
    tmp = os.path.join(tempfile.mkdtemp(), "g.db"); shutil.copyfile(db, tmp)
    con = sqlite3.connect(tmp)
    rounds = []
    for row in con.execute("SELECT round_id, " + ", ".join(RCOLS) + " FROM rounds ORDER BY file"):
        rid, r = row[0], list(row[1:]); fname, date, short = r[0], r[1], r[-1]
        H = [list(x) for x in con.execute("SELECT " + ", ".join(HCOLS) + " FROM holes WHERE round_id=? ORDER BY seq", (rid,))]
        S = [list(x) for x in con.execute("SELECT " + ", ".join(SCOLS) + " FROM shots WHERE round_id=? ORDER BY seq, shot_no", (rid,))]
        parts, combo = round_parts(fname)
        # 球場頁（section_courses）另外要的：每個球場代碼的分區名稱、旗桿的經緯度
        lay = {x["garmin_scorecard_id"]: x["layout"] for x in csv.DictReader(open(os.path.join(ROOT, "data/rounds", fname), encoding="utf-8-sig"))}
        cl, pins = {}, []
        for sid, ly in lay.items():
            p = os.path.join(ROOT, "data/raw/gps", f"{sid}.txt")
            if not os.path.exists(p): continue
            cl[open(p, encoding="utf-8").readline().split("|")[1]] = "／".join(layout_labels(ly))
            for line in open(p, encoding="utf-8"):
                if line.startswith("H"):
                    q = line.split("|")[2].split(",")
                    if q[0]: pins.append([int(q[0]) * 180 / 2 ** 31, int(q[1]) * 180 / 2 ** 31])
        if not pins:
            for x in csv.DictReader(open(os.path.join(ROOT, "data/rounds", fname), encoding="utf-8-sig")):
                try: pins.append([float(x["pin_lat"]), float(x["pin_lon"])])
                except (KeyError, TypeError, ValueError): pass
        x = {"gps": round_gps(fname), "parts": parts, "combo": combo, "site": (date, short) in merge_shots.caddie_files(), "cl": cl, "pins": pins}
        rounds.append({"key": date + "|" + short, "r": r, "h": H, "s": S, "x": x})
    with contextlib.redirect_stdout(io.StringIO()): cad = section_caddie(con)["model"]
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    return {"app": "mi-golf-history", "fmt": 1, "site": SITE_TITLE, "exported": now.isoformat(timespec="seconds"),
            "cols": {"r": RCOLS, "h": HCOLS, "s": SCOLS}, "rounds": rounds,
            "cad": {k: cad[k] for k in ("lat", "latr", "cov", "covr")}}, now

def main(argv):
    out = os.path.expanduser("~/golf_private")
    if "--out" in argv: out = os.path.expanduser(argv[argv.index("--out") + 1])
    pub = "--public" in argv                                             # 網站上公開的「看作者的高爾夫球資料」（reports/author_data.json，使用者 2026-12-18）
    if pub: out = os.path.join(ROOT, "reports", "author_data.json")
    db = os.path.join(ROOT, "data/processed/golf.db")
    if not os.path.exists(db): sys.exit("找不到 data/processed/golf.db：先跑 python3 src/update.py")
    o, now = build(db)
    path = out if out.endswith(".json") else os.path.join(out, f"mi_golf_history_{now:%Y%m%d}.json")
    rp = os.path.realpath(path)
    if not pub and rp.startswith(os.path.realpath(ROOT) + os.sep) and not rp.startswith(os.path.realpath(os.path.join(ROOT, "data/export")) + os.sep):
        sys.exit("這個檔有個人資料，不要寫進 repo（要放 repo 裡只能放 data/export/，那裡不進版控）")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    txt = json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    open(path, "w", encoding="utf-8").write(txt)
    ds = [r["r"][1] for r in o["rounds"]]
    print(f"已匯出 {len(o['rounds'])} 場（{min(ds)} 至 {max(ds)}）、{sum(len(r['s']) for r in o['rounds'])} 桿，{len(txt) / 1e6:.2f} MB")
    print(path)

if __name__ == "__main__":
    main(sys.argv[1:])
