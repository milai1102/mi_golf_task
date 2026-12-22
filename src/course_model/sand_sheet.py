"""沙坑對照圖：每洞一格，空拍上舊輪廓（紅）、新輪廓（黃，原本就有的）、新增的（青）、果嶺（白細線）。
用法：python3 src/course_model/sand_sheet.py 簡稱 舊檔 輸出前綴 [--plain]"""
import sys, os
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grow_sand_all as g

short, oldp, outp = sys.argv[1:4]; plain = "--plain" in sys.argv
ctx = g.Ctx(short); L1, B1 = g.parse(oldp); L2, B2 = g.parse(os.path.join(g.ROOT, "data/course_model", short + ".txt"))
CW, CH, COLS, ROWS = 600, 560, 3, 2
from PIL import Image, ImageDraw, ImageFont
FONT = ImageFont.truetype(next(f for f in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"] if os.path.exists(f)), 14)
def label(cell, t):
    im = Image.fromarray(cell); ImageDraw.Draw(im).text((3, 1), t, font=FONT, fill=(255, 255, 255)); return np.asarray(im).copy()
cells = []
for bi, (b1, b2) in enumerate(zip(B1, B2)):
    old = [ctx.poly(L1[i]) for i in b1["sand"]]; new = [ctx.poly(L2[i]) for i in b2["sand"]]
    if not old and not new: continue
    allp = [ctx.poly(L1[i]) for k in ("outline", "green") for i in b1[k]] + old + new
    pts = np.vstack(allp); x0, y0 = np.maximum(pts.min(0) - 20, 0).astype(int); x1, y1 = np.minimum(pts.max(0) + 20, [ctx.W, ctx.H]).astype(int)
    im = ctx.im[y0:y1, x0:x1].copy(); h, w = im.shape[:2]; sc = min(CW / w, CH / h, 3.0)
    im = cv2.resize(im, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_CUBIC); base = im.copy()
    tr = lambda p: np.round((p - [x0, y0]) * sc).astype(np.int32)
    oldm = np.zeros(ctx.mk.shape, np.uint8) if False else None
    for p in old: cv2.polylines(im, [tr(p)], True, (255, 40, 40), 1, cv2.LINE_AA)
    for i in b1["green"]: cv2.polylines(im, [tr(ctx.poly(L1[i]))], True, (255, 255, 255), 1, cv2.LINE_AA)
    for p in new:
        isnew = True
        for q in old:
            m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [np.round(p - [x0, y0]).astype(np.int32)], 1)
            m2 = np.zeros_like(m); cv2.fillPoly(m2, [np.round(q - [x0, y0]).astype(np.int32)], 1)
            if (m & m2).any(): isnew = False; break
        cv2.polylines(im, [tr(p)], True, (255, 230, 0) if not isnew else (0, 255, 255), 1, cv2.LINE_AA)
    cell = np.zeros((CH + 18, CW * (2 if plain else 1), 3), np.uint8)
    cell[18:18 + im.shape[0], :im.shape[1]] = im
    if plain: cell[18:18 + im.shape[0], CW:CW + im.shape[1]] = base
    hd = L1[b1["hdr"]].split(); lab = "%s #%d" % (short, bi + 1) + (" " + [t for t in hd if t.startswith("nine=")][0] if any(t.startswith("nine=") for t in hd) else "") + " h" + hd[1]
    cell = label(cell, lab)
    cells.append(cell)
per = COLS * ROWS; os.makedirs(os.path.dirname(outp), exist_ok=True)
for k in range(0, len(cells), per):
    ch = cells[k:k + per]; cw = ch[0].shape[1]; sheet = np.zeros((ROWS * (CH + 18), COLS * cw, 3), np.uint8)
    for j, c in enumerate(ch): r, cc = divmod(j, COLS); sheet[r * (CH + 18):(r + 1) * (CH + 18), cc * cw:cc * cw + c.shape[1]] = c
    cv2.imwrite("%s_%d.jpg" % (outp, k // per + 1), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
print(short, len(cells), "cells", (len(cells) + per - 1) // per, "sheets")
