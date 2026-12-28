"""文件和程式對不對得上（業師 #568：新舊規則混在一起、數字兩邊不一樣）。幾秒，不用瀏覽器：python3 tests/docs_check.py
改了畫面上的字、檔名、規則，或新增一份 docs/ 紀錄之後跑。① CLAUDE.md 不能又長回去 ② 文件裡的連結、檔名都存在 ③ 已經改掉的舊名稱不在現行文件裡 ④ 每一份紀錄都在目錄、每一支測試都在 tests/README.md ⑤ 選人的成績 README、介紹影片素材、紀錄三邊一樣"""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R); bad = []
rd = lambda p: open(p, encoding="utf-8").read()
def check(n, x): print(("OK  " if not x else "BAD ") + n, "" if not x else x[:12]); x and bad.append(n)
LIVE = ["CLAUDE.md", "README.md", "AGENTS.md", "tests/README.md", "docs/README.md"] + sorted(glob.glob("docs/guide/*.md")); T = {p: rd(p) for p in LIVE}
n = len(T["CLAUDE.md"]); check(f"CLAUDE.md {n} 字，不超過 20000（細節寫進 docs/guide/rules_*.md）", [n] if n > 20000 else [])
check("連結的檔都在", [f"{p} → {m}" for p, s in T.items() for m in re.findall(r"\]\((?!https?:|mailto:|#)([^)#\s]+)", s) if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), m)))])
PRIV = ("data/swing", "data/raw", "data/processed", "data/course_maps", "data/aerial", "data/course_geo", "data/.my_data")
miss = []
for p, s in T.items():
    for m in re.findall(r"`((?:src|tests|scripts|docs|archive)/[^`\s*<>{}…]+?\.(?:py|js|md|css|sh|csv|json|html|ts))`", s):
        if m == "docs/original_author_CLAUDE.md": continue   # 新使用者那一份才有（src/new_user.py 產生）
        if "YYYY" in m or m.startswith(PRIV) or os.path.exists(m): continue
        miss.append(f"{p}：{m}")
    if p.startswith("docs/guide/rules"):
        for m in re.findall(r"`(20\d\d-\d\d-\d\d_[^`]+\.md)`", s):
            if not glob.glob("docs/20??-??/" + glob.escape(m)): miss.append(f"{p}：{m}")
check("寫到的程式、測試、紀錄都存在", miss)
OLD = ["實驗室」", "關於頁", "範圍大", "救球桿", "看作者的高爾夫球資料", "依設定｜依紀錄"]
check("改掉的舊名稱不在現行文件", [f"{p}：{w}" for p, s in T.items() if p != "docs/README.md" for w in OLD if w in s])
check("規則檔不寫流水帳（日期、使用者原話）", [f"{p}：{len(m)} 處" for p, s in T.items() if "/rules_" in p for m in [re.findall(r"使用者 20\d\d-|原本.{0,30}改成", s)] if len(m) > 2])
check("每一份開發紀錄都在 docs/README.md（python3 scripts/docs_index.py）", [f for f in glob.glob("docs/20??-??/*.md") if f[5:] not in T["docs/README.md"]])
check("每一支測試都在 tests/README.md", [f for f in sorted(os.listdir("tests")) if re.search(r"\.(py|js)$", f) and f not in T["tests/README.md"]])
w = rd("docs/2026-12/2026-12-27_選人輸出.md"); a = re.search(r"\*\*合計\*\* \| \*\*(\d+)\*\* \| \*\*(\d+)\*\* \| \*\*(\d+)\*\* \| \*\*(\d+)\*\*", w).groups()
check(f"選人的成績三邊一樣（{a[0]} 桿、對 {a[1]}、看不出來 {a[3]}）", [p for p in ("README.md", "docs/guide/介紹影片素材.md") if not (f"共 {a[0]} 桿：{a[1]} 桿分對" in T[p] and f"{a[3]} 桿看不出來" in T[p])])
print("全部通過" if not bad else f"{len(bad)} 項沒過"); sys.exit(bool(bad))
