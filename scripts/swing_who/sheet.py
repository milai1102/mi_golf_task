"""總表圖：每一桿站姿小圖照分出來的人排，錯的框紅、看不出來的放最下面框橘。用法：python sheet.py 影像資料夾 final.json 日期 輸出.png"""
import json, os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
d, fj, day, out = sys.argv[1:5]; F = json.load(open(fj))[day + "course"]; W, H, L, N = 92, 176, 118, 20
fn = lambda s: ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", s)
def tile(i, col=None):
    im = cv2.imread(f"{d}/{day}/{F['ids'][i]}_2.png"); s = min(W / im.shape[1], H / im.shape[0]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); t = Image.new("RGB", (W + 6, H + 26), "white"); t.paste(Image.fromarray(im[..., ::-1]), (3 + (W - im.shape[1]) // 2, 3)); g = ImageDraw.Draw(t)
    if col: g.rectangle([0, 0, W + 5, H + 5], outline=col, width=4)
    hm, n = F["ids"][i].split("_"); g.text((4, H + 6), f"{hm}-{n}", font=fn(13), fill="#333"); return t
rows = [(f"第 {k + 1} 位", f"{len(p['i'])} 桿", [(i, "#e11d1d" if F["who"][i] != p["own"] else None) for i in p["i"]]) for k, p in enumerate(F["people"])]
if F["unsure"]: rows.append(("看不出來", f"{len(F['unsure'])} 桿", [(i, "#f59e0b") for i in F["unsure"]]))
n = max(len(r[2]) for r in rows); im = Image.new("RGB", (L + n * (W + 8) + 10, 50 + len(rows) * (H + 34)), "white"); g = ImageDraw.Draw(im); bad = sum(1 for r in rows for q in r[2] if q[1] == "#e11d1d"); g.text((10, 10), f"{day[:4]}/{day[4:6]}/{day[6:]}　{len(F['ids'])} 桿分成 {len(F['people'])} 人，錯放 {bad} 桿，看不出來 {len(F['unsure'])} 桿", font=fn(22), fill="#111")
for y, (a, b, q) in enumerate(rows):
    Y = 50 + y * (H + 34); g.text((10, Y + 60), a, font=fn(21), fill="#111"); g.text((10, Y + 90), b, font=fn(20), fill="#15803d")
    for x, (i, c) in enumerate(q): im.paste(tile(i, c), (L + x * (W + 8), Y))
os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out); print(out, im.size)
