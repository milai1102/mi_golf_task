"""重做 docs/README.md 下半部的開發紀錄目錄：docs/YYYY-MM/ 每一份一行，照月份、日期排。新增一份紀錄之後跑：python3 scripts/docs_index.py"""
import glob, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(R, "docs/README.md")
s = open(P, encoding="utf-8").read(); head = s[:s.index("### 20")].rstrip() + "\n"
old = dict(re.findall(r"- \d{4}-\d\d-\d\d　\[([^\]]+)\]\(([^)]+)\)", s)); old = {v: k for k, v in old.items()}      # 以前寫的標題照留
for m in sorted({os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(R, "docs/20??-??/*.md"))}):
    head += f"\n### {m}\n\n"
    for f in sorted(glob.glob(os.path.join(R, "docs", m, "*.md"))):
        b = os.path.basename(f)[:-3]; k = f"{m}/{b}.md"; d, t = b[:10], b[11:]; head += f"- {d}　[{old.get(k, t.replace('_', '：'))}]({k})\n"
open(P, "w", encoding="utf-8").write(head); print("docs/README.md：", head.count("\n- 20"), "份")
