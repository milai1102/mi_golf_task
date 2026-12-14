"""站位偵測＋腳前方的球：把每一桿的站姿那一格裁成小圖、拼成總覽（一頁 24 桿），給人逐張看對不對。
讀 data/swing/eval/stand_ball.json（stand_ball_check.py 的結果），從原始影片取站姿那一格（原解析度）。
小圖以推的位置為中心、邊長 1.1 個站姿高度；標記：白圈＝身高比例推的、藍線＝找到的桿身（點＝桿頭）、橘圈＝找到的球、紅圈＝自動答案（站著不動、擊球後不見）、綠點＝兩腳中間。
每張左上角寫編號，對照表寫在 sheets/index.tsv。

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_sheet.py [輸出資料夾]
"""
import json, os, sys
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from stand_ball_check import raw_path, frame_at, SW

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SW, "eval/stand_ball_sheets")
CELL, COLS, ROWS = 260, 6, 4


def cell(r):
    p = raw_path(r["key"])
    if not p or "pred" not in r:
        return None
    cap = cv2.VideoCapture(p)
    fr = frame_at(cap, cap.get(cv2.CAP_PROP_FPS) or 30, r["t_addr"])
    cap.release()
    if fr is None:
        return None
    H, W = fr.shape[:2]
    side = 1.1 * r["h"] * H
    cx, cy = r["pred"][0] * W, r["pred"][1] * H
    x0, y0 = int(cx - side / 2), int(cy - side * 0.6)
    pad = int(side) + 4
    big = cv2.copyMakeBorder(fr, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(40, 40, 40))
    crop = big[y0 + pad:y0 + pad + int(side), x0 + pad:x0 + pad + int(side)]
    k = CELL / crop.shape[0]
    im = cv2.resize(crop, (CELL, CELL))
    to = lambda q: (int((q[0] * W - x0) * k), int((q[1] * H - y0) * k))
    db = max(4, int(r["h"] * H * 0.029 * k))
    cv2.circle(im, to(r["feet"]), 4, (124, 255, 155), -1)
    cv2.circle(im, to(r["pred"]), db * 3, (255, 255, 255), 2)
    if r.get("club_end"):
        cv2.line(im, to(r["hands"]), to(r["club_end"]), (255, 120, 0), 1)
        cv2.circle(im, to(r["club_end"]), 3, (255, 120, 0), -1)
    if r.get("found"):
        cv2.circle(im, to(r["found"]), int(db * 1.4), (0, 170, 255), 2)
    if r.get("truth"):
        cv2.circle(im, to(r["truth"]), int(db * 2.1), (0, 0, 255), 1)
    return im


if __name__ == "__main__":
    R = [r for r in json.load(open(os.path.join(SW, "eval/stand_ball.json"))) if "pred" in r]
    R.sort(key=lambda r: (r["club"], r["key"], r["hit"]))
    os.makedirs(OUT, exist_ok=True)
    idx = open(os.path.join(OUT, "index.tsv"), "w")
    idx.write("no\tclub\tkey\thit\tfound\ttruth\n")
    per = COLS * ROWS
    for pg in range(0, len(R), per):
        sheet = np.full((ROWS * (CELL + 4), COLS * (CELL + 4), 3), 25, np.uint8)
        for i, r in enumerate(R[pg:pg + per]):
            no = pg + i + 1
            im = cell(r)
            if im is None:
                continue
            y, x = (i // COLS) * (CELL + 4), (i % COLS) * (CELL + 4)
            sheet[y:y + CELL, x:x + CELL] = im
            t = f"{no} {r['club']}"
            cv2.putText(sheet, t, (x + 5, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
            cv2.putText(sheet, t, (x + 5, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            idx.write(f"{no}\t{r['club']}\t{r['key']}\t{r['hit']}\t{r.get('found')}\t{r.get('truth')}\n")
        cv2.imwrite(os.path.join(OUT, f"sheet_{pg // per + 1:02d}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    idx.close()
    print(OUT, (len(R) + per - 1) // per, "頁")
