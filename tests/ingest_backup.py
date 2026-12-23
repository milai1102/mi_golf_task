# scripts/ingest_backup.py（作者手機的備份檔 → data/raw/caddie → update.py → 重新匯出，2026-12-18）：在整份 repo 的暫存複本裡跑，絕不碰真的 data/。
# 備份檔從 data/raw/caddie 轉回手機的格式自己做（不用真的備份檔）：
# ① 內容一樣 → 「一樣」、什麼都不寫；② 手機上改過一洞（ed 比檔案新）→ 只換那一洞；③ 手機上有、這裡沒有的一天 → 新增；
# ④ 手機上沒改過（沒有 ed）、內容卻不一樣 → 衝突、留這裡的；⑤ 這裡的檔比手機上改的還新（之後又匯入更新的）→ 衝突、留這裡的；
# ⑥ 真的跑一次（暫存複本）：只改到該改的檔、update.py「問題：無」、兩份匯出都重新產生、印出總桿推桿記錄桿數。
# ⑦ 手機上只是「打開來看」的舊場次（這裡有場次檔、沒有桿弟紀錄）→ 不收，改過的洞列出來。
# 用法：python3 tests/ingest_backup.py（要先有 data/processed/golf.db、data/raw/gps、reports/*.html；約 30 秒）
import copy, json, os, re, subprocess, sys, tempfile
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
REP = json.loads(re.search(r"const REPORT = (\{.*?\});\n", open(R0 + "/reports/index.html", encoding="utf-8").read(), re.S).group(1)); CC = REP["cc"]

def to_phone(r):
    C = next(c for c in CC["courses"] if c["short"] == r["course_short"]); holes = {}
    for ck, v in r["holes"].items():
        cid, h = ck.split("_"); li = next(i for i, L in enumerate(C["layouts"]) if L["cid"] == cid); s = []
        for x in v["shots"]:
            o = {"c": x["club"], "t": x["t"], "p": [0, 0]}
            if x.get("lat") is not None: o["f"] = [x["lat"], x["lon"], x.get("acc"), 0]
            for a in ("est", "ins", "auto"):
                if x.get(a): o[a] = 1
            if x.get("lie"): o["l"] = x["lie"]
            if x.get("pen"): o["pen"] = x["pen"]
            s.append(o)
        for i, o in enumerate(s):
            if i + 1 < len(s) and s[i + 1].get("l") in ("W", "O1", "O2"): o["hz"] = s[i + 1].pop("l"); o["pen"] = s[i + 1].pop("pen", 1)
        holes[f"{r['course_short']}|{li}|{h}"] = {"on": v["on"], "putts": v["putts"], "s": s, **({"steps": v["steps"]} if v.get("steps") is not None else {}), **({"st": v["st"]} if v.get("st") else {})}
    return {"day": r["date"], "holes": holes}

rd = lambda n: json.load(open(f"{R0}/data/raw/caddie/{n}.json", encoding="utf-8"))
A, Bd = rd("2026-12-18_揚昇"), rd("2026-12-15_第一")
for v in A["holes"].values():                                             # 樣本裡在地圖上拖過的桿當成 GPS 記的（to_phone 只做 GPS 的格式；2026-12-23 起揚昇第 4 洞是使用者拖過的）
    v.pop("ed", None)
    for x in v["shots"]:
        x.pop("drag", None)
        if x.get("pos") == "map": x["pos"] = "gps"
P18, P15 = to_phone(A), to_phone(Bd)
k1, k2 = list(P15["holes"])[:2]
NOW = 1797700000000                                                     # 2026-12-19：比所有檔案的匯出時間晚
P15["holes"][k1]["putts"] = 1; P15["holes"][k1]["ed"] = NOW             # ② 改過、有 ed
P15["holes"][k2]["steps"] = 99                                          # ④ 不一樣、沒有 ed
P17 = copy.deepcopy(to_phone(Bd)); P17["day"] = "2026-12-17"            # ③ 新的一天
P20 = {"day": "2026-11-20", "holes": {"斑芝花|0|3": {"on": 4, "putts": 2, "ed": NOW, "s": [{"c": "一號木桿", "t": 1, "p": [0, 0]}, {"c": "A杆", "t": 2, "p": [0, 0]}]}, "斑芝花|0|1": {"on": 4, "putts": 1, "s": []}}}   # ⑦ 從成績打開來看的舊場次（這裡有場次檔、沒有桿弟紀錄）
BK = {"app": "mi-golf-backup", "fmt": 1, "ver": "test", "exported": "2026-12-19T01:00:00.000Z", "ua": "test",
      "keys": {"mi-caddie-shots": json.dumps({"day": "2026-12-19", "holes": {}}), "mi-caddie-days": json.dumps({"2026-12-18": P18, "2026-12-15": P15}),
               "mi-caddie-post": json.dumps({"2026-12-17": P17, "2026-11-20": P20}), "mi-caddie-view": json.dumps({"day": "2026-12-19", "holes": {"揚昇|0|1": {"on": 1, "putts": 1, "s": []}}})}}

with tempfile.TemporaryDirectory() as T:
    W = T + "/repo"
    subprocess.run(["rsync", "-a", "--exclude", ".git", "--exclude", "data/swing", "--exclude", "data/aerial_local", R0 + "/", W + "/"], check=True)
    json.dump(A, open(W + "/data/raw/caddie/2026-12-18_揚昇.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bk = T + "/backup.json"; json.dump(BK, open(bk, "w", encoding="utf-8"), ensure_ascii=False)
    run = lambda *a: subprocess.run([sys.executable, W + "/scripts/ingest_backup.py", bk] + list(a), capture_output=True, text=True)
    snap = lambda: {p: open(os.path.join(dp, p), "rb").read() for dp, _, fs in os.walk(W + "/data") for p in fs}
    s0 = snap(); r = run("--dry-run"); o = r.stdout; print(o)
    check("dry-run：什麼都沒寫", snap() == s0)
    check("① 內容一樣：揚昇「一樣」", "一樣　2026-12-18_揚昇" in o, o)
    check("② 改過的一洞：第一 12/15「更新」、換 1 洞", "更新　2026-12-15_第一" in o and "換了 1 洞" in o, o)
    check("③ 新的一天：「新增」", "新增　2026-12-17_第一" in o, o)
    check("④ 沒有 ed、內容不一樣：衝突 1 洞、留這裡的", "衝突 1 洞" in o, o)
    check("⑦ 只是打開來看的舊場次：不收，改過的洞列出來", "不收　2026-11-20_斑芝花" in o and "改過 1 洞" in o and "新增　2026-11-20" not in o, o)
    check("預覽不匯入", "揚昇|0|1" not in o and "2026-12-19" not in o.split("備份檔")[1].split("\n", 1)[1], o)
    # ⑤ 這裡的檔比手機上改的還新
    f15 = W + "/data/raw/caddie/2026-12-15_第一.json"; E = json.load(open(f15, encoding="utf-8")); E0 = copy.deepcopy(E)
    E["exported"] = "2026-12-20T00:00:00.000Z"; json.dump(E, open(f15, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    o = run("--dry-run").stdout
    check("⑤ 這裡的比手機上改的新：12/15 衝突 2 洞、不更新", "衝突　2026-12-15_第一" in o and "衝突 2 洞" in o, o)
    json.dump(E0, open(f15, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # ⑥ 真的跑（暫存複本）
    r = run("--out", T + "/exp"); o = r.stdout + r.stderr; print(o[-1500:])
    s1 = snap(); ch = sorted(p for p in s1 if s0.get(p) != s1[p])
    check("⑥ 只改到該改的：12/15、12/17 的桿弟檔和場次檔", sorted(ch) == sorted(["2026-12-15_第一.json", "2026-12-17_第一.json", "2026-12-15_福爾摩莎第一高爾夫球場.csv", "2026-12-17_福爾摩莎第一高爾夫球場.csv", "golf.db"]), ch)
    N = json.load(open(f15, encoding="utf-8")); ck1 = next(iter(Bd["holes"]))
    check("⑥ 12/15 只換那一洞（推桿 1、帶 ed），衝突的那一洞留原本的", N["holes"][ck1]["putts"] == 1 and N["holes"][ck1]["ed"] == NOW and N["holes"][list(Bd["holes"])[1]] == Bd["holes"][list(Bd["holes"])[1]], N["holes"][ck1])
    check("⑥ update.py 問題：無、兩份匯出、印出總桿", "問題：無" in o and o.count("匯出：") == 2 and os.path.exists(W + "/reports/author_data.json") and os.listdir(T + "/exp") and "總桿" in o.split("新增／更新的場次")[-1], o[-800:])
    r2 = run("--dry-run"); check("⑥ 再跑一次：沒有要改的", "會改 0 場" in r2.stdout, r2.stdout)
print("全部通過" if all(ok) else f"失敗 {ok.count(False)} 項"); sys.exit(0 if all(ok) else 1)
