"""步驟 3：彙整資料庫 (data/processed/golf.db) → 一頁式報表 (reports/index.html)。

所有圖表都在同一頁，一張圖一個區塊。新增圖表：寫一個 section_xxx(con) 函式回傳
{id, title, note, kind, data, table}，加進 SECTIONS，並在頁面的 DRAW 物件加對應的繪圖函式。
用法：python3 src/build_report.py
"""
import datetime, json, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repo_guard
GUARD = repo_guard.Guard(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 從這裡開始記讀過哪些檔（要在載入其他模組之前）
from report.pages import *          # 各頁的區塊（report/ 底下的模組）
from report.swing import section_swing, SWING_ON
from report.twmap import basemap as tw_basemap, zones as tw_zones
from report.about import section_about, ABOUT_ON
from report.howto import section_howto
from report import pc as PCPAGE        # 電腦打開只有這一頁介紹（使用者 2026-12-25）
from report.about import section_bag
from report.caddie import bag_report
from report.coursedata import course_index, model_cad, mig_anchors, CADDIE_SRC   # 桿弟的球場改用球場簡圖（data/course_model/），caddie_src: "old" 照舊

# 頁面樣板：src/web/ 底下的片段照 ORDER 的順序接起來（HTML、CSS、各個繪圖程式）
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
_ORDER = open(os.path.join(WEB, "ORDER"), encoding="utf-8").read().split()
_read = lambda n: open(os.path.join(WEB, n), encoding="utf-8", newline="").read()
_OWN = {"swing.html": "swing/", "about.html": "about/", "howto.html": "howto/", "bag.html": "bag/", "caddie.html": "caddie/", "courses.html": "collect/"}                           # 只有那一頁用的片段放在自己的資料夾，其他頁不帶（issue #147：原本每一頁都多載入錄影頁的 24 萬字）
_SHARE = {"twmap/": {"caddie.html", "courses.html"}, "roundmap/": {"index.html"}, "first/": {"index.html", "data.html"}, "pc/": {"about.html"}}                              # 台灣地圖元件（選球場、成績的球場頁共用）：只有這兩頁帶
_ALSO = {"about.html": {"swing/diag.js", "swing/dbglog.js"}, "index.html": {"caddie/coursedata.js", "caddie/sched.js", "caddie/today.js"}}                                       # 設定頁的除錯模式卡片要讀錄影頁的除錯紀錄（使用者 2026-12-16）
_page = lambda fname: "".join(_read(n) for n in _ORDER if n in _ALSO.get(fname, ()) or (not any(n.startswith(d) for f, d in _OWN.items() if f != fname) and all(fname in v for d, v in _SHARE.items() if n.startswith(d))))
_page0 = _page
_page = lambda fname: _page0(fname).replace("__GPSPRE__", _read("gps_pre.js")).replace("__SMALLFIT__", _read("smallfit.js").strip()).replace("__PCGATE__", _read("pc/gate.js").strip())   # 全站預先定位＋重開回到桿弟：放在 <head> 自己一個 <script>，比幾 MB 的主程式早跑（2026-12-18）

def lack(root=None):
    """範例檔不在（架自己網站的人，src/new_user.py 清掉了原作者的）：把用到它的鍵收起來。檔都在就是空字串，網頁一個字都不變"""
    root = root or os.path.dirname(OUT); has = lambda f: os.path.exists(os.path.join(root, f)); s = ([] if has("author_data.json") else ['.rz-f[data-k="eg"]', ".ab-av"]) + ([] if has("demo/swing_demo.mp4") else [".sw-pdemo", ".card.demo"])
    return "<style>" + ",".join(s) + "{display:none!important}</style>" if s else ""

def main():
    PUB = LOCAL_ON and CADDIE_SRC == "model" and not PLAN_ON                                      # 公開網站：只用進版控的檔，不讀資料庫、不讀手錶的 GPS（data/raw/gps），在哪裡建都一樣（2026-12-22）
    con = None
    if not PUB:
        tmp = os.path.join(tempfile.mkdtemp(), "g.db"); shutil.copyfile(DB, tmp)     # 掛載資料夾上直接開 SQLite 會出錯
        con = sqlite3.connect(tmp)
    vf = os.path.join(os.path.dirname(WEB), "..", "VERSION"); ver = open(vf).read().strip() if os.path.exists(vf) else "?"   # 版號＝這個 PR 的編號
    if con:
        n, first, last = con.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM rounds").fetchone(); shots = con.execute("SELECT COUNT(*) FROM shots").fetchone()[0]
        meta = f"v{ver}・{n} 場（{first} 至 {last}）・{shots} 桿擊球紀錄・產生時間 {datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))):%Y-%m-%d %H:%M}"
    if LOCAL_ON: meta = f"v{ver}・產生時間 {datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))):%Y-%m-%d %H:%M}"   # 新版：網站上沒有任何人的場次，頁尾的場數由瀏覽器補上（這台裝置的）
    T0 = SITE_TITLE
    pages = [("index.html", T0, MAIN, None),
             ("data.html", T0, DATA, None),
             ("courses.html", T0, [section_collect], None),
             ("plan.html", T0, [section_plan], None),
             ("caddie.html", T0, [section_caddie], None)]
    tabs = [["index.html", "成績"], ["plan.html", "計劃"], ["caddie.html", "桿弟"]]   # 場次、數據、球場合成一個頁籤「成績」（使用者 2026-12-16），進去最上面一排切換
    RES = [["index.html", "場次"], ["data.html", "統計"], ["courses.html", "球場"]]
    RES_ON = {"index.html": "index.html", "data.html": "data.html", "courses.html": "courses.html"}
    if SWING_ON:                                                     # 揮桿頁手機、電腦都有（使用者 2026-12-08：只有之後開相機即時錄影的功能才限手機）
        pages.append(("swing.html", T0, [section_swing], None)); tabs.append(["swing.html", "影片"])   # 使用者 2026-12-16：裡面可以錄、選、看，叫「影片」
    pages.append(("about.html", T0, [section_about], None)); tabs.append(["about.html", "設定"])   # 關於一律有：最下面是「資料與備份」（使用者 2026-12-16）；自我介紹那一塊才看 data/about.json
    pages.append(("howto.html", T0, [section_howto], "about.html"))   # 「使用說明」：從設定頁最上面進來，頁籤亮「關於」；文字在 src/report/howto.py
    pages.append(("bag.html", T0, [section_bag], "about.html"))   # 「我的球袋」（使用者 2026-12-20）：從設定頁進來，頁籤亮「關於」；桿弟、統計頁分組讀它設的距離和分類
    if not PLAN_ON:                                                  # 訓練計劃是原作者個人的內容（PLAN_* 常數）；新使用者預設不產生這一頁
        pages = [p for p in pages if p[0] != "plan.html"]; tabs = [t for t in tabs if t[0] != "plan.html"]
    os.makedirs(os.path.dirname(OUT), exist_ok=True); skipped = []
    try:                                                                             # 桿弟的球場資料只算一次：桿弟頁用，「成績→我的」把手機上的桿弟紀錄轉成場次也要用（CC）
        CAD = public_caddie() if PUB else section_caddie(con); CC = None if PUB else my_course_table(CAD)
    except Exception as e: CAD = CC = None; skipped.append(f"caddie.html：section_caddie（{type(e).__name__}: {e}）")
    CMI = course_index(CAD["data"] if CAD and not LOCAL_ON else []) if CADDIE_SRC == "model" else None   # 公開網站：球場不照作者打過的排、不帶打過幾場
    if CMI is not None:                                                              # 「成績→我的」的分區要和桿弟頁（球場簡圖）一樣：第一 阿諾／帕瑪是同一座的兩個分區
        try: CC = my_course_table({"data": model_cad(CMI)})
        except Exception as e: skipped.append(f"caddie.html：my_course_table（{type(e).__name__}: {e}）")
    if LOCAL_ON and CAD and not PUB: CAD = public_caddie(CAD["data"])                # 測試用的舊桿弟頁：也不放作者每一桿的位置和各桿的樣本
    LK = lack(); put = lambda s: s.replace("</head>", LK + "</head>", 1) if LK else s
    for fname, title, sections, tab in pages:
        secs = []
        LOCALP = LOCAL_ON and fname in ("index.html", "data.html", "courses.html")   # 新版：這幾頁的圖全部在瀏覽器裡算（src/web/local_ui.js 照 REPORT.page 放進來）
        for f in ([] if LOCALP else sections):                                       # 資料很少時（新使用者只有幾場）有些統計算不出來：略過那一張圖，不要讓整個網站產生不出來
            if f is section_caddie:
                if CAD: secs.append(dict(CAD, data=[]) if CADDIE_SRC == "model" else CAD)   # 球場簡圖：球場由瀏覽器讀 .txt，頁面裡只放索引（REPORT.cm）
                continue
            try: secs.append(f(con))
            except Exception as e:
                skipped.append(f"{fname}：{getattr(f, '__name__', '區塊')}（{type(e).__name__}: {e}）")
        if not secs and not LOCALP: secs = [{"id": "empty", "title": "資料還不夠", "note": "", "kind": "empty", "data": [], "table": {"head": [], "rows": []}}]
        for x in secs: x["short"] = NAV_SHORT.get(x["id"], x["title"])          # 導覽列只放簡稱，不放說明
        report = {"abbr": ABBR, "clubs": {"driver": DRIVER, "fairway": FAIRWAY, "chip": CHIP_CLUB, "sand": SAND_CLUB}, "meta": meta, "ver": ver, "built": f"{datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))):%m/%d %H:%M}", "title": title, "success": SUCCESS, "recent_n": RECENT_N, "backup_days": int(CFG.get("backup_days", 7)), "sections": secs, "tabs": tabs, "tab": "index.html" if fname in RES_ON else tab, "sub": RES, "subon": RES_ON.get(fname), "page": fname, "geo": GEO if any(x["kind"] == "caddie" for x in secs) else {}, "photos": PHOTOS if any(x["kind"] == "caddie" for x in secs) else {}}
        if CC and any(x["kind"] in ("roundlist", "caddie", "bag", "about") for x in secs): report["cc"] = CC   # 設定頁的「我的球袋 N 支」、 「我的球袋」頁要用自己的紀錄算每支桿的平常距離，所以也帶
        report["bag"] = bag_report()                          # 預設球袋：每一頁都帶（統計頁的分組、桿弟、「我的球袋」都讀它）
        if (CFG.get("sendup") or {}).get("url"): report["send"] = CFG["sendup"]["url"]   # 「傳給作者」「回報問題」收件的網址（swing/send.js、notesend.js、scripts/sendup/）；每一頁都帶：沒送出去的回報重新載入時補送；沒設就沒有這個功能
        if fname == "swing.html" and CMI: report["pl"] = [[c["s"], [round(v, 3) for v in c["c"]] if c.get("c") else None, [[L["lb"], [x[0] for x in L["h"]]] for L in c["L"]]] for c in CMI]   # 影片的地點欄（swing/place.js）：球場、在哪裡、分區、有哪幾洞
        if fname in ("caddie.html", "courses.html"): report["tw"] = tw_basemap()           # 台灣地圖的底圖（縣市界，約 9 KB）：選球場和成績的球場頁
        if fname == "courses.html": report["cm"] = [{k: c[k] for k in ("s", "nm", "co", "tn", "z", "c")} for c in (CMI or course_index([]))]   # 球場收集：全台每一座的名稱、縣市、位置（分母）；不帶分區和洞
        if fname == "index.html" and CADDIE_SRC == "model" and CMI: report["cm"] = CMI   # 場次頁「開球」的球洞圖（RMAP 用 CD.toCaddie，照索引補這座球場的資料）
        if fname == "index.html": report["twz"] = tw_zones()           # 大卡片右邊的台灣剪影：四大區域合併的外圍（約 3 KB），球場的位置和區域在 cm
        if CADDIE_SRC == "model" and any(x["kind"] == "caddie" for x in secs): report.update(cm=CMI, geo={}, photos={}, mig=mig_anchors())   # 空拍圖不隨網站附帶：使用者在桿弟「下載空拍圖」才存到手機
        if LOCALP:
            report["local"] = 1; report["navshort"] = NAV_SHORT; TG = CFG.get("targets")
            if TG: report["targets"] = TG if isinstance(TG, dict) else {"score": PLAN_GOAL["score"], "putts": TARGET_ROUND_PUTTS, "three": PLAN_THREE, "blow": PLAN_BLOW, "over": 1.0}   # 個人目標（總桿、推桿、爆桿…）：data/config.json 的 targets，預設不開（使用者 2026-12-18：網站上不放作者個人的東西）
            if CC: report["cc"] = CC
        path = os.path.join(os.path.dirname(OUT), fname)
        open(path, "w", encoding="utf-8").write(put(_page(fname)).replace("__TITLE__", title).replace("__APPNAME__", APP_NAME).replace("__DATA__", json.dumps(report, ensure_ascii=False)))
        print("已產生", path, "|", len(sections), "個區塊")
    open(os.path.join(os.path.dirname(OUT), "pc.html"), "w", encoding="utf-8").write(put(PCPAGE.build(WEB, ver))); print("已產生 pc.html（電腦版）")
    open(os.path.join(os.path.dirname(OUT), "sw.js"), "w", encoding="utf-8").write(_read("sw.js"))   # 沒有網路也打得開（掛上它的是 offline.js）
    man = {"name": APP_NAME, "short_name": APP_NAME, "display": "standalone", "orientation": "portrait", "background_color": "#111111", "theme_color": "#111111",
           "icons": [{"src": "app/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "app/icon-512.png", "sizes": "512x512", "type": "image/png"}]}
    open(os.path.join(os.path.dirname(OUT), "manifest.webmanifest"), "w", encoding="utf-8").write(json.dumps(man, ensure_ascii=False, indent=1))   # 加入主畫面時的名稱（data/config.json 的 app_name）
    print(meta)
    if skipped: print("⚠️ 有 %d 個區塊因為資料不足或計算失敗而略過（場次多了之後通常會自己出現；原作者的資料不應該出現這一行）：\n  " % len(skipped) + "\n  ".join(skipped))
    if PUB and not repo_guard.report(GUARD): sys.exit(1)

if __name__ == "__main__":
    main()
