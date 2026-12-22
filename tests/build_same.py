"""同一個 commit 在哪裡建網站都一樣（2026-12-22：data/raw/gps 只在一份工作副本裡，git worktree 建的網站少了 30 座球場的輪廓、一半的球場難度，沒人發現）。
在暫存資料夾建兩次（只複製進版控的和還沒加的檔，不動這份 repo）：
  A：完全沒有私人檔、沒有資料庫。
  B：放進私人檔——亂編的 data/raw/gps（真的球場代碼、假的分區名稱和座標）、壞掉的資料庫、球洞圖；RAW_GPS=資料夾 或這份 repo 有 data/raw/gps 時，再放真的進去建第三次。
每一頁除了產生時間要逐字相同；repo 裡的 reports/ 也要和現在的程式建出來的一樣（改了程式沒重建會被抓到）。另外確認檢查本身有用：故意讀 data/raw/gps 時 build_report.py 要失敗、講出是哪個檔。
用法：python3 tests/build_same.py    （約 5 秒）
"""
import glob, os, re, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
git = lambda cwd, *a: subprocess.run(["git", "-C", cwd, *a], capture_output=True, text=True, check=True).stdout

def copy(name):
    T = os.path.join(TMP, name)
    for f in git(ROOT, "ls-files", "-z", "-co", "--exclude-standard").split("\0"):
        if not f or not os.path.isfile(os.path.join(ROOT, f)) or f.startswith(("docs/", "archive/", "reports/vendor/", "data/areas/")) or re.fullmatch(r"reports/[^/]+\.html", f): continue      # 舊的網頁不帶：每一頁都要是這次建的
        os.makedirs(os.path.dirname(os.path.join(T, f)), exist_ok=True); shutil.copyfile(os.path.join(ROOT, f), os.path.join(T, f))
    git(T, "init", "-q"); git(T, "add", "-A"); return T

def build(T, seed):
    r = subprocess.run([sys.executable, "src/build_report.py"], cwd=T, capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=str(seed))); return r.returncode, r.stdout + r.stderr

def pages(d):
    out = {}
    for p in sorted(glob.glob(os.path.join(d, "reports", "*.html"))) + [os.path.join(d, "reports/manifest.webmanifest")]:
        s = open(p, encoding="utf-8").read(); s = re.sub(r"產生時間 \d{4}-\d\d-\d\d \d\d:\d\d", "產生時間", s); out[os.path.basename(p)] = re.sub(r'"built": "[^"]*"', '"built": ""', s)
    return out

def same(a, b):
    bad = [n for n in sorted(set(a) | set(b)) if a.get(n) != b.get(n)]; why = []
    for n in bad:
        x, y = a.get(n, ""), b.get(n, ""); i = next((k for k, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y))); why.append(f"{n}：{len(x)}／{len(y)} 字，第一個不同「{x[max(0, i - 60):i + 60]}」／「{y[max(0, i - 60):i + 60]}」")
    return not bad, "\n   ".join(why)

def private(T, real=None):
    g = os.path.join(T, "data/raw/gps"); os.makedirs(g)
    for i, cid in enumerate(("032524", "032501", "032570", "032472", "999999")):
        open(os.path.join(g, f"{i + 1}.txt"), "w", encoding="utf-8").write(f"C|{cid}|Fake Club ~ Nowhere {i}|{i}|2020-01-01T00:00:00\n" + "".join(f"H{h}|4|{300000000 + h},{1440000000 + h * 9},{300 + h},{100 + h}|gid{cid}/hole{h:02d}/x|\n1|一號木桿|T|200|{300001000 + h},{1440001000},{350},{600}|{300000500},{1440000500},{340},{300},Fairway|1577836800000\n" for h in range(1, 19)))
    if real:
        for p in glob.glob(os.path.join(real, "*.txt")): shutil.copy(p, g)
    for f in ("data/processed/golf.db", "data/course_maps/vectors/032501.json", "data/aerial_local/x.json", "data/export/x.json"):
        os.makedirs(os.path.dirname(os.path.join(T, f)), exist_ok=True); open(os.path.join(T, f), "w").write("not what you think")

TMP = tempfile.mkdtemp(prefix="same_")
try:
    A = copy("A"); rc, log = build(A, 1); PA = pages(A); check("沒有私人檔、沒有資料庫也建得出來", rc == 0 and len(PA) >= 8, log[-600:]); check("沒有略過任何一塊", "略過" not in log, log[-600:])
    B = copy("B"); private(B); rc, log = build(B, 2); check("有私人檔也建得出來、檢查通過（沒有讀它們）", rc == 0 and "❌" not in log, log[-600:]); s, w = same(PA, pages(B)); check("有沒有（亂編的）私人檔，每一頁逐字相同", s, w)
    real = os.environ.get("RAW_GPS") or os.path.join(ROOT, "data/raw/gps")
    if glob.glob(os.path.join(real, "*.txt")): R = copy("R"); private(R, real); rc, log = build(R, 3); s, w = same(PA, pages(R)); check(f"真的 data/raw/gps（{len(glob.glob(os.path.join(real, '*.txt')))} 個檔）放進去，每一頁逐字相同", rc == 0 and s, w or log[-600:])
    else: print("（這份副本沒有 data/raw/gps：只用亂編的比；要用真的，RAW_GPS=資料夾）")
    s, w = same(PA, pages(ROOT)); check("repo 裡的 reports/ 就是現在的程式建出來的（不一樣就重建：python3 src/build_report.py）", s, w)
    p = os.path.join(B, "src/report/roundlist.py"); t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(t.replace("def my_course_table(cad):", "def my_course_table(cad):\n    [open(x).readline() for x in glob.glob(os.path.join(ROOT, 'data/raw/gps', '*.txt'))]", 1))
    rc, log = build(B, 2); check("故意讀 data/raw/gps：build_report.py 失敗，講出是哪個檔", rc != 0 and "data/raw/gps/1.txt" in log, (rc, log[-400:]))
    open(os.path.join(A, "data/course_model/測試.txt"), "w", encoding="utf-8").write(open(os.path.join(A, "data/course_model/中油.txt"), encoding="utf-8").read().replace("course 中油", "course 測試"))
    rc, log = build(A, 1); check("新的球場檔還沒 git add：提醒、不擋", rc == 0 and "還沒加進 git" in log and "測試.txt" in log, (rc, log[-400:]))
    geo = [n for n, t in PA.items() if re.search(r'"geo": \{"', t)]; check("沒有一頁帶 REPORT.geo（從 Garmin 描的輪廓）", not geo, geo)
finally: shutil.rmtree(TMP, ignore_errors=True)
print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
