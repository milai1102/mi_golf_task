"""把作者手機的備份檔（「關於 → 匯出備份」，app = mi-golf-backup）彙整進來（2026-12-18）。

作者的手機是正本：上場用桿弟記，打完在「關於 → 匯出備份」，從上傳頁傳到伺服器（~/golf_private/backups/）。這支程式：
1. 從備份檔裡拿出桿弟的正式／補登紀錄（mi-caddie-shots、mi-caddie-days、mi-caddie-post），和成績頁存的一份（mi-caddie-rounds：桿弟只留 14 天，
   這一份留得比較久），用 src/ingest_caddie.py 同一套轉成 data/raw/caddie/日期_簡稱.json（只留成績和每一桿，GPS 軌跡、測試紀錄不存）。
   預覽（mi-caddie-view）不匯入；mi-hist（匯入的歷史）本來就是從這裡匯出去的，只檢查有沒有這裡沒有的場次。
2. 和已經有的 data/raw/caddie 比，**每一洞新的為準**：手機上那一洞最後一次改的時間（ed，沒有就用記成績、按下去的時間）比已經有的檔的匯出時間晚才換；
   手機上沒有改過、內容卻不一樣（例如伺服器上人工修正過）就留原本的，列成「衝突」，不默默蓋掉（--prefer-phone 才用手機的）。
   手機上沒有的洞照留。data/rounds 的手錶場次、data/shot_fixes.csv 不動；改到的場次有 shot_fixes 的，列出來請人確認。
3. 跑 python3 src/update.py，確認「問題：無」，再重新匯出 scripts/export_personal.py（~/golf_private/）和 --public（reports/author_data.json）。
4. 印出新增／更新的場次：總桿、推桿、記錄桿數、異常。

備份檔有個人資料（每一桿的位置、整份設定），不要放進 repo、不要進版控；這支程式只讀它。

用法：python3 scripts/ingest_backup.py <備份檔.json> [--dry-run] [--prefer-phone] [--out 個人匯出的資料夾]
　　　--dry-run：只列出會新增、更新、衝突的場次，什麼都不寫、不跑 update.py。
"""
import contextlib, copy, csv, datetime, glob, io, json, os, sqlite3, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
RAW = os.path.join(ROOT, "data/raw/caddie")

def J(s):
    try: return json.loads(s) if isinstance(s, str) else s
    except ValueError: return None

def iso_ms(s):
    """ISO 時間 → 毫秒；讀不懂是 0。"""
    if not s: return 0
    try: return int(datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError: return 0

def hole_time(v):
    """這一洞最後一次改的時間（和網頁 myrounds.js 的 edOf 一樣）：ed、記成績的 st、每一桿按下去的 t 取最晚。"""
    m = max(int(v.get("ed") or 0), int(v.get("st") or 0))
    for s in v.get("shots") or v.get("s") or []:
        if isinstance(s, dict): m = max(m, int(s.get("t") or 0))
    return m

def core(v):
    """比內容用：不比 ed（改的時間本身）。"""
    return {k: x for k, x in v.items() if k != "ed"}

def scored(v): return v.get("on") is not None and v.get("putts") is not None

def read_backup(path):
    B = json.load(open(path, encoding="utf-8"))
    if B.get("app") != "mi-golf-backup" or not isinstance(B.get("keys"), dict):
        sys.exit("這不是網站「關於 → 匯出備份」的備份檔（app 不是 mi-golf-backup）")
    return B

def phone_rounds(B, tmp):
    """備份檔 → {檔名: data/raw/caddie 的格式}，寫在暫存資料夾裡轉（ingest_caddie.one 照 MI_CADDIE_OUT 寫）。"""
    import ingest_caddie as IC
    K = B["keys"]; out = {}
    L = {"day": J(K.get("mi-caddie-shots")) or {}, "days": J(K.get("mi-caddie-days")) or {}, "post": J(K.get("mi-caddie-post")) or {},
         "view": J(K.get("mi-caddie-view")) or {}, "exported": B.get("exported")}
    known = set(IC.caddie_courses()); mine = {}   # 他自己新增的球場（國外，沒有圖）：這裡沒有那座的資料，留在手機和備份檔裡，不收
    os.environ["MI_CADDIE_OUT"] = tmp
    with contextlib.redirect_stdout(io.StringIO()) as log:
        for date, (holes, pk) in IC.days_of(L).items():
            by = {}
            for k, v in holes.items(): by.setdefault(k.split("|")[0], {})[k] = v          # 一天打兩個球場：分開存
            for short, hs in by.items():
                if not any(scored(v) for v in hs.values()): continue
                if short not in known: mine[f"{date} {short}"] = len(hs); continue
                dst = IC.one(L, {"day": date, "holes": hs}, pk)
                out[os.path.basename(dst)] = json.load(open(dst, encoding="utf-8"))
    os.environ.pop("MI_CADDIE_OUT", None)
    for line in log.getvalue().splitlines():
        if not line.startswith("寫入"): print("  " + line)
    # 成績頁存的一份（桿弟過了 14 天就清掉，這一份還在）：桿弟還有的日子以桿弟為準
    for key, r in (J(K.get("mi-caddie-rounds")) or {}).items():
        if not isinstance(r, dict) or not r.get("holes"): continue
        fn = f"{r['date']}_{r['course_short']}.json"
        if fn in out: continue
        if r["course_short"] not in known: mine[f"{r['date']} {r['course_short']}"] = len(r["holes"]); continue
        holes = {ck: {k: x for k, x in v.items() if x is not None} for ck, v in r["holes"].items()}
        if not any(scored(v) for v in holes.values()): continue
        out[fn] = {"date": r["date"], "course_short": r["course_short"], "source": "mi-caddie", "exported": B.get("exported"), "holes": holes}
    for k, n in sorted(mine.items()): print(f"  不收　{k}：自己新增的球場（{n} 洞），沒有圖資，成績留在手機")
    return out

def merge(fn, P, prefer_phone):
    """手機的一場 P 和已經有的檔合併，每一洞新的為準。回傳 (合併後, 狀態, 換掉的洞, 衝突的洞)。"""
    path = os.path.join(RAW, fn)
    if not os.path.exists(path): return P, "new", sorted(P["holes"]), []
    E = json.load(open(path, encoding="utf-8")); te = iso_ms(E.get("exported"))
    te = max([te] + [hole_time(v) for v in E["holes"].values()])                       # 舊的檔沒有匯出時間：用裡面最晚的時間
    M = copy.deepcopy(E); took, conf = [], []
    for ck, v in P["holes"].items():
        e = E["holes"].get(ck)
        if e is None: M["holes"][ck] = v; took.append(ck); continue
        if core(e) == core(v):
            if v.get("ed") and v.get("ed") != e.get("ed"): M["holes"][ck]["ed"] = v["ed"]
            continue
        if hole_time(v) > te or prefer_phone: M["holes"][ck] = v; took.append(ck)
        else: conf.append(ck)
    if not took and M == E: return E, ("conflict" if conf else "same"), took, conf
    M["exported"] = max(E.get("exported") or "", P.get("exported") or "") if took else E.get("exported")
    return M, "update", took, conf

def drop_reopened(P):
    """這裡已經有場次檔、卻沒有桿弟紀錄的場次：手機上那一份是「從成績打開來看」時轉出來的副本（reopen.js），沒有球位、推桿變成像實際記的，
    整場收進來會蓋掉原本比較完整的（2026-12-23）。所以不收；手機上改過的洞（ed）列出來，球桿的修正寫進 data/shot_fixes.csv。"""
    for fn in sorted(P):
        if os.path.exists(os.path.join(RAW, fn)): continue
        date, short = fn[:-5].split("_", 1); fname, _ = fixes_for(date, short)
        if not os.path.exists(os.path.join(ROOT, "data/rounds", fname)): continue
        ed = {k: v for k, v in P[fn]["holes"].items() if v.get("ed")}; del P[fn]
        print(f"  不收　{fn[:-5]}：手機上只是打開看過的副本" + (f"，改過 {len(ed)} 洞（球桿寫進 data/shot_fixes.csv）：" if ed else ""))
        for k, v in ed.items(): print(f"    {k}：{v.get('on')} ON {v.get('putts')} 推、" + "、".join(x.get("club") or "—" for x in v.get("shots") or []))

def summ(r):
    hs = [v for v in r["holes"].values() if scored(v)]
    return len(hs), sum(v["on"] + v["putts"] for v in hs), sum(v["putts"] for v in hs), sum(len(v.get("shots", [])) for v in hs)

def fixes_for(date, short):
    """shot_fixes.csv 裡這一場的修正（檔名是日期_球場全名.csv）。"""
    names = {r.get("short") or r["name_zh"]: r["name_zh"] for r in csv.DictReader(open(os.path.join(ROOT, "data/raw/course_names.csv"), encoding="utf-8"))}
    fname = f"{date}_{names.get(short, short).replace(' ', '_').replace('&', 'and')}.csv"
    p = os.path.join(ROOT, "data/shot_fixes.csv")
    rows = [r for r in csv.DictReader(open(p, encoding="utf-8-sig"))] if os.path.exists(p) else []
    return fname, [r for r in rows if r["file"] == fname]

def check_hist(B):
    """手機上匯入的歷史（mi-hist）應該都是這裡匯出去的：有這裡沒有的場次就列出來。"""
    H = J(B["keys"].get("mi-hist"))
    if not H or not H.get("rounds"): return []
    have = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, "data/rounds", "*.csv"))}
    return sorted(k for k, R in H["rounds"].items() if R and R.get("r") and R["r"][0][:-4] not in have)

def db_summary(keys):
    """update.py 之後從資料庫讀：每一場的總桿、推桿、記錄桿數、球桿不一致的桿數。"""
    con = sqlite3.connect(os.path.join(ROOT, "data/processed/golf.db")); out = {}
    for date, short in keys:
        r = con.execute("SELECT round_id, file, strokes, holes_played, shots_recorded FROM rounds WHERE date=? AND course_short=?", (date, short)).fetchone()
        if not r: out[(date, short)] = None; continue
        putts = con.execute("SELECT SUM(putts) FROM holes WHERE round_id=?", (r[0],)).fetchone()[0]
        bad = con.execute("SELECT seq, shot_no, club, watch_club FROM shots WHERE round_id=? AND watch_club IS NOT NULL", (r[0],)).fetchall()
        out[(date, short)] = {"file": r[1], "strokes": r[2], "holes": r[3], "shots": r[4], "putts": putts, "conflicts": bad}
    return out

def main(argv):
    if not argv or argv[0].startswith("-"): sys.exit(__doc__)
    dry, prefer = "--dry-run" in argv, "--prefer-phone" in argv
    pout = os.path.expanduser(argv[argv.index("--out") + 1]) if "--out" in argv else None
    src = os.path.realpath(argv[0])
    if src.startswith(os.path.realpath(ROOT) + os.sep) and not src.startswith(os.path.realpath(os.path.join(ROOT, "data/export")) + os.sep):
        print("提醒：備份檔有個人資料，不要放在 repo 裡（要放只能放 data/export/，那裡不進版控）")
    B = read_backup(argv[0])
    print(f"備份檔：{os.path.basename(argv[0])}（{B.get('exported')}，{B.get('ver') or '?'}，{B.get('ua') or ''}）")
    with tempfile.TemporaryDirectory() as tmp: P = phone_rounds(B, tmp)
    drop_reopened(P)
    if not P: print("備份檔裡沒有任何一場桿弟記的正式／補登成績")
    plan = []
    for fn in sorted(P):
        M, st, took, conf = merge(fn, P[fn], prefer)
        plan.append((fn, M, st, took, conf))
    miss = check_hist(B)
    tag = {"new": "新增", "update": "更新", "same": "一樣", "conflict": "衝突"}
    for fn, M, st, took, conf in plan:
        n, tot, pt, ns = summ(M)
        extra = f"，換了 {len(took)} 洞" if st == "update" else ""
        print(f"  {tag[st]}　{fn[:-5]}：{n} 洞、總桿 {tot}、推桿 {pt}、記錄 {ns} 桿{extra}")
        if conf: print(f"    衝突 {len(conf)} 洞（手機上沒有改過、內容和這裡不一樣，留這裡的；要用手機的加 --prefer-phone）：{', '.join(conf)}")
    if miss: print(f"  手機上匯入的歷史有這裡沒有的場次（不匯入，請確認）：{', '.join(miss)}")
    ch = [x for x in plan if x[2] in ("new", "update")]
    for fn, M, st, took, conf in ch:
        fname, fx = fixes_for(M["date"], M["course_short"])
        if fx and st == "update": print(f"  {fname} 有 {len(fx)} 筆 shot_fixes.csv 的修正（照樣套用），換過的洞請確認還對：" + "、".join(f"第 {r['seq']} 洞第 {r['shot']} 桿" for r in fx))
    if dry:
        print(f"（--dry-run：沒有寫任何檔）會改 {len(ch)} 場、衝突 {sum(1 for x in plan if x[4])} 場"); return len(ch)
    if not ch:
        print("沒有新的或改過的場次，不用重建。"); return 0
    rounds0 = {p: open(p, "rb").read() for p in glob.glob(os.path.join(ROOT, "data/rounds", "*.csv"))}
    os.makedirs(RAW, exist_ok=True)
    for fn, M, st, took, conf in ch:
        json.dump(M, open(os.path.join(RAW, fn), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"寫入 data/raw/caddie/{fn}")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "src/update.py")], capture_output=True, text=True)
    out = r.stdout + r.stderr
    prob = [l for l in out.splitlines() if l.startswith("問題：")]
    if r.returncode or not prob or prob[-1].strip() != "問題： 無":
        print(out[-3000:]); sys.exit("update.py 沒有成功或有問題（上面是最後的輸出），沒有重新匯出")
    print("update.py：問題：無")
    changed = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "data/rounds", "*.csv")) if rounds0.get(p) != open(p, "rb").read())
    if changed: print("data/rounds 改到的場次檔：" + "、".join(changed))
    for args in ([] if pout is None else ["--out", pout], ["--public"]):
        e = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/export_personal.py")] + args, capture_output=True, text=True)
        if e.returncode: print(e.stdout + e.stderr); sys.exit("export_personal.py 失敗")
        print("匯出：" + e.stdout.strip().replace("\n", "　"))
    S = db_summary([(M["date"], M["course_short"]) for _, M, _, _, _ in ch])
    print("\n新增／更新的場次：")
    for fn, M, st, took, conf in ch:
        s = S[(M["date"], M["course_short"])]
        if not s: print(f"  {tag[st]}　{fn[:-5]}：資料庫裡沒有（洞還沒記完？）"); continue
        ab = []
        if conf: ab.append(f"衝突 {len(conf)} 洞留伺服器的")
        if s["conflicts"]: ab.append("球桿兩邊不一致 " + "、".join(f"第 {q[0]} 洞第 {q[1]} 桿（網站 {q[2]}、手錶 {q[3]}）" for q in s["conflicts"]))
        print(f"  {tag[st]}　{s['file'][:-4]}：{s['holes']} 洞、總桿 {s['strokes']}、推桿 {s['putts']}、記錄 {s['shots']} 桿；異常：{'；'.join(ab) or '無'}")
    return len(ch)

if __name__ == "__main__":
    main(sys.argv[1:])
