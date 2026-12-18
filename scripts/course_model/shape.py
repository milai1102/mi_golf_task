"""形狀：網路上找到的「大概長什麼樣」，沒有經緯度（2026-12-19，docs/guide/course_model.md「shape 行」）。

輸入 `data/course_model/_shape/<簡稱>.txt`，一行一洞：
    <區或-> <洞> dogleg=R turn=230 water=L:180-220 sand=R:240-260,G:F | 來源 可信度 | 備註
`apply(M, short, why)` 把它變成那一洞的一行 `shape …`（先拿掉舊的，重跑結果一樣）。
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmt
from common import OUT

SHAPE_DIR = os.path.join(OUT, "_shape")
DOG = ("N", "L", "R", "LR", "RL")
SIDES = ("L", "R", "C", "X", "G", "GL", "GR", "GF", "GB")


def check(attrs):
    """屬性的檢查；回傳錯誤字串或空。"""
    d = attrs.get("dogleg")
    if d and d not in DOG: return f"dogleg={d}（N／L／R／LR／RL）"
    if "turn" in attrs and not re.fullmatch(r"\d+(,\d+)?", attrs["turn"]): return f"turn={attrs['turn']}"
    for k in ("water", "sand", "ob", "trees"):
        for part in attrs.get(k, "").split(","):
            if not part: continue
            m = re.fullmatch(r"([A-Z]+)(?::(\d+(?:-\d+)?|g))?", part)
            if not m or m.group(1) not in SIDES: return f"{k}={part}"
    return ""


def load(short):
    fp = os.path.join(SHAPE_DIR, f"{short}.txt")
    out = []
    if not os.path.exists(fp): return out
    for raw in open(fp, encoding="utf-8").read().splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("#"): continue
        f = [x.strip() for x in ln.split("|")]
        t = f[0].split()
        nine = "" if t[0] == "-" else t[0]
        at = dict(x.split("=", 1) for x in t[2:] if "=" in x)
        sc = (f[1].split() if len(f) > 1 else []) or ["web"]
        out.append({"nine": nine, "n": int(t[1]), "attrs": at, "src": sc[0], "conf": sc[1] if len(sc) > 1 else "mid", "note": f[2] if len(f) > 2 else ""})
    return out


def apply(M, short, why=None):
    rows = load(short)
    for H in M["holes"]: H["items"] = [x for x in H["items"] if x["kind"] != "shape"]
    if not rows: return False
    byk = {(H["nine"], H["n"]): H for H in M["holes"]}
    for r in rows:
        H = byk.get((r["nine"], r["n"]))
        if H is None:
            print(f"  {short}：_shape 的 {r['nine']}{r['n']} 檔裡沒有這一洞", file=sys.stderr); continue
        e = check(r["attrs"])
        if e: raise ValueError(f"{short} {r['nine']}{r['n']}：{e}")
        H["items"].append({"kind": "shape", "attrs": r["attrs"], "words": [], "coords": [], "src": r["src"], "conf": r["conf"], "note": r["note"]})
    return True


def main():
    """就地補：python3 shape.py [簡稱 …]（不給＝有 _shape 或 _cards 的全部）。只加計分卡缺的碼數／讓桿和 shape 行，不重建別的東西。"""
    import glob, web
    names = sys.argv[1:] or sorted({os.path.basename(p)[:-4] for d in (SHAPE_DIR, web.CARD_DIR) for p in glob.glob(os.path.join(d, "*.txt")) if ".draft" not in p})
    for short in names:
        fp = os.path.join(OUT, f"{short}.txt")
        if not os.path.exists(fp): continue
        M = fmt.load(fp); before = fmt.dump(M)
        card = web.load_card(short)
        if card and card["holes"]:
            M["notes"] = [t for t in M["notes"] if not t.startswith("計分卡")]
            web.apply_card(M, card, [], {s["id"] for s in M["sources"]}, add_missing=False)
            if not any(s["id"] == "web" for s in M["sources"]):
                M["sources"].append({"id": "web", "text": "球場官網（或公開的球場介紹頁）的計分卡與球道圖：標準桿、各色發球台碼數、洞序", "license": "事實資料（洞數、標準桿、碼數）；不存官網的圖"})
        apply(M, short)
        out = fmt.dump(M)
        if out != before: open(fp, "w", encoding="utf-8").write(out); print("寫", short)


if __name__ == "__main__": main()
