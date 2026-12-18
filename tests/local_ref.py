"""新版「成績頁在瀏覽器裡算」的對照答案：用 Python 的正式流程（src/report/）對 data/processed/golf.db 算每一張圖，印成 JSON。
tests/local_node.js 讀 scripts/export_personal.py 匯出的檔、用 src/web/local*.js 算同樣的圖，兩邊逐數字比。

用法：python3 tests/local_ref.py > /tmp/ref.json
      python3 scripts/export_personal.py --out /tmp/hist.json
      node tests/local_node.js /tmp/ref.json /tmp/hist.json
"""
import contextlib, io, json, os, shutil, sqlite3, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

def main():
    from report import pages as P
    tmp = os.path.join(tempfile.mkdtemp(), "g.db"); shutil.copyfile(os.path.join(ROOT, "data/processed/golf.db"), tmp)
    con = sqlite3.connect(tmp); out = {}
    fs = list(P.MAIN) + list(P.DATA) + list(P.MORE) + [P.section_courses]
    with contextlib.redirect_stdout(io.StringIO()):
        for f in fs:
            try: sec = f(con)
            except Exception as e: out[getattr(f, "__name__", "?")] = {"error": f"{type(e).__name__}: {e}"}; continue
            out[sec["id"]] = sec
        m = P.caddie_model(con)
        out["_caddie_model"] = {k: m[k] for k in ("E", "bunker", "green", "clubs", "bag", "shots", "today", "half", "mishit")}
    json.dump(out, sys.stdout, ensure_ascii=False)

if __name__ == "__main__": main()
