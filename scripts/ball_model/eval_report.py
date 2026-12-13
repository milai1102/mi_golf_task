"""把 eval_set.py 跑出來的結果排成一頁報告：每一桿一張小圖（擊球後一秒的畫面＋找到的軌跡），加上球速、仰角、距離。
用法：python3 scripts/ball_model/eval_report.py 結果資料夾 影片資料夾 [對照的結果資料夾]
輸出：結果資料夾/report.html 與 thumbs/。有對照資料夾時，每一桿標出和上一次比是變好、變壞還是一樣。
參考距離只用來看「合不合理」，不進網站的算法（不能用使用者自己的數字去調模型）。"""
import json, os, subprocess, sys, statistics, html
from PIL import Image, ImageDraw

REF = {"driver": (150, 230), "hybrid": (110, 180), "iron": (70, 160), "wedge": (40, 110), "chip": (5, 60), "mixed": (5, 230), "noball": (0, 0)}
NAME = {"driver": "1號木", "hybrid": "鐵木桿", "iron": "鐵桿", "wedge": "挖起桿", "chip": "切球", "mixed": "混合", "noball": "空揮（沒有球）"}


def load(d):
    o = {}
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            o[f[:-5]] = json.load(open(os.path.join(d, f)))
    return o


def shot_info(s):
    m = [q for q in s["pts"] if not q["e"]]
    fl = s.get("fl") if isinstance(s.get("fl"), dict) else None
    ok = bool(fl and fl.get("carry") and fl.get("tg") is not None)
    return {"drawn": len(s["pts"]) > 1, "meas": len(m), "src": s.get("src") or "", "down": s.get("down") or 0,
            "v": fl.get("v") if ok else None, "th": fl.get("th") if ok else None,
            "yd": round(fl["carry"] * 1.09361 / 5) * 5 if ok else None,
            "tmax": round(max(q["t"] for q in m) - s["hit"], 2) if m and s.get("hit") is not None else None}


def thumb(video, s, path, W=180):
    if os.path.exists(path) or s.get("hit") is None:
        return
    t = s["hit"] + 1.0
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={W}:-2", path], check=False)
    if not os.path.exists(path):
        return
    im = Image.open(path).convert("RGB")
    g = ImageDraw.Draw(im)
    w, h = im.size
    P = [(q["x"] * w, q["y"] * h, q["e"]) for q in s["pts"]]
    for a, b in zip(P, P[1:]):
        g.line([a[:2], b[:2]], fill=(255, 150, 0) if b[2] else (255, 40, 40), width=2)
    for x, y, e in P:
        if not e:
            g.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=(255, 255, 0))
    if s.get("o"):
        x, y = s["o"]["x"] * w, s["o"]["y"] * h
        g.ellipse([x - 3, y - 3, x + 3, y + 3], outline=(0, 255, 255), width=2)
    im.save(path, quality=80)


def main():
    res, vids = sys.argv[1], sys.argv[2]
    base = load(sys.argv[3]) if len(sys.argv) > 3 else {}
    R = load(res)
    os.makedirs(os.path.join(res, "thumbs"), exist_ok=True)
    rows, per = [], {}
    for k, d in R.items():
        club = d.get("club", k.split("__")[0])
        vp = os.path.join(vids, club, os.path.splitext(d["video"])[0] + ".mp4")
        bs = base.get(k, {}).get("swings", [])
        for i, s in enumerate(d["swings"]):
            I = shot_info(s)
            tp = os.path.join(res, "thumbs", f"{k}_{i + 1}.jpg")
            thumb(vp, s, tp)
            B = None
            for b in bs:
                if s.get("hit") is not None and b.get("hit") is not None and abs(b["hit"] - s["hit"]) < 0.5:
                    B = shot_info(b)
            lo, hi = REF.get(club, (0, 999))
            I["plaus"] = None if I["yd"] is None else lo <= I["yd"] <= hi
            if club == "noball" and I["drawn"]:  # 沒有球的影片畫出線就是錯
                I["plaus"] = False
            per.setdefault(club, []).append(I)
            rows.append((club, k, d["video"], i + 1, s.get("hit"), I, B, os.path.relpath(tp, res)))
    # 摘要
    sm = ["<table><tr><th>球桿</th><th>桿數</th><th>有畫線</th><th>有距離</th><th>距離中位數</th><th>不合理</th></tr>"]
    for club in ["driver", "hybrid", "iron", "wedge", "chip", "mixed", "noball"]:
        L = per.get(club)
        if not L:
            continue
        ys = [x["yd"] for x in L if x["yd"]]
        sm.append(f"<tr><td>{NAME[club]}</td><td>{len(L)}</td><td>{sum(x['drawn'] for x in L)}</td><td>{len(ys)}</td>"
                  f"<td>{statistics.median(ys) if ys else '—'}</td><td>{sum(1 for x in L if x['plaus'] is False)}</td></tr>")
    sm.append("</table>")
    cards = []
    for club, k, video, n, hit, I, B, tp in rows:
        num = f"{I['yd']} 碼・{I['v']} m/s・{I['th']}°" if I["yd"] else ("有線、沒有距離" if I["drawn"] else "沒有線")
        cls = "bad" if I["plaus"] is False else ("ok" if I["yd"] else ("mid" if I["drawn"] else "none"))
        cmp = ""
        if B is not None:
            a = (I["drawn"], I["yd"] is not None)
            b = (B["drawn"], B["yd"] is not None)
            cmp = "＝" if a == b and I["yd"] == B["yd"] else ("↑" if a > b else ("↓" if a < b else f"距離 {B['yd']}→{I['yd']}"))
        cards.append(f'<div class="c {cls}"><img src="{tp}"><b>{NAME.get(club, club)} {html.escape(video[:18])} #{n}</b>'
                     f'<span>{num}</span><small>{I["src"]}・量到 {I["meas"]} 點・追到 {I["tmax"]} 秒{("・↓" + str(I["down"])) if I["down"] else ""} {cmp}</small></div>')
    page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>揮桿測試集</title><style>body{{font-family:system-ui;margin:12px;background:#111;color:#eee}}table{{border-collapse:collapse;margin-bottom:14px}}
td,th{{border:1px solid #444;padding:3px 8px;text-align:center}}.g{{display:flex;flex-wrap:wrap;gap:8px}}.c{{width:180px;background:#222;border-radius:8px;overflow:hidden;font-size:12px;border:2px solid #333}}
.c img{{width:180px;display:block}}.c b,.c span,.c small{{display:block;padding:2px 6px}}.c span{{font-size:14px;font-weight:700}}.c small{{color:#aaa}}
.ok{{border-color:#2a7}}.mid{{border-color:#a82}}.none{{border-color:#555;opacity:.75}}.bad{{border-color:#d33}}</style>
<h2>揮桿測試集</h2><p>綠框＝有距離、在合理範圍；紅框＝有距離但不合理；橘框＝有線沒距離；灰框＝沒有線。紅線＝量到的，橘線＝算出來的，青色圈＝找到的球座。</p>
{''.join(sm)}<div class="g">{''.join(cards)}</div>"""
    open(os.path.join(res, "report.html"), "w").write(page)
    print(os.path.join(res, "report.html"), len(rows), "桿")


main()
