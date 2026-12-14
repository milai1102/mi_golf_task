"""找人的驗收：每一桿起桿前站好的那一格，畫出網頁會畫的人形輪廓（stand.js 同一套：分割遮罩每一列取最左、最右），拼成總覽。
沒找到站姿的那幾桿，取擊球前 1.5 秒那一格，標「沒找到」，看原因。

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_person_sheet.py [輸出資料夾]
"""
import json, os, sys
import cv2
import numpy as np
import mediapipe as mp

sys.path.insert(0, os.path.dirname(__file__))
from stand_ball_check import raw_path, frame_at, SW, MODEL

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SW, "eval/stand_person_sheets")
CW, CH, COLS = 180, 320, 8


def outline(m, box):
    """和 stand.js 的 outline() 同一套（座標是畫面比例）"""
    mh, mw = m.shape
    bw = box[1] - box[0]
    xa, xb = max(0, int((box[0] - bw * 0.25) * mw)), min(mw - 1, int((box[1] + bw * 0.25) * mw))
    ya, yb = max(0, int((box[2] - 0.03) * mh)), min(mh - 1, int((box[3] + 0.02) * mh))
    st = max(1, round((yb - ya) / 48))
    L, R = [], []
    for y in range(ya, yb + 1, st):
        xs = np.where(m[y, xa:xb + 1] > 0.5)[0]
        if len(xs) >= 2:
            L.append((xa + xs[0], y))
            R.append((xa + xs[-1] + 1, y))
    return L + R[::-1] if len(L) >= 6 else None


if __name__ == "__main__":
    idx = json.load(open(os.path.join(SW, "eval/stand_cache/index.json")))
    S = json.load(open(os.path.join(SW, "truth/swings.json")))
    idx.sort(key=lambda r: (r["key"].split("/")[0], r["key"], r["hit"]))
    opt = mp.tasks.vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=MODEL),
                                                running_mode=mp.tasks.vision.RunningMode.IMAGE, output_segmentation_masks=True)
    os.makedirs(OUT, exist_ok=True)
    cells, caps = [], {}
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as lm:
        for i, r in enumerate(idx):
            key = r["key"]
            if key not in caps:
                caps = {key: cv2.VideoCapture(raw_path(key))}
            cap = caps[key]
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            t = r.get("t_addr", r["hit"] - 1.5)
            fr = frame_at(cap, fps, t)
            if fr is None:
                continue
            H, W = fr.shape[:2]
            res = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
            im = fr.copy()
            ok = "why" not in r
            if res.pose_landmarks and res.segmentation_masks:
                L = res.pose_landmarks[0]
                ids = [j for j in range(33) if L[j].visibility > 0.3]
                xs, ys = [L[j].x for j in ids], [L[j].y for j in ids]
                fy = max(L[j].y for j in range(27, 33))
                top = min(ys)
                box = [min(xs), max(xs), top - (fy - top) * 0.07, fy]
                m = res.segmentation_masks[0].numpy_view()[..., 0]
                ol = outline(m, box)
                if ol:
                    pts = np.array([(x * W / m.shape[1], y * H / m.shape[0]) for x, y in ol], np.int32)
                    cv2.polylines(im, [pts], True, (0, 0, 0), max(6, W // 120))
                    cv2.polylines(im, [pts], True, (155, 255, 124) if ok else (0, 200, 255), max(3, W // 240))
            k = min(CW / W, CH / H)
            im = cv2.resize(im, (int(W * k), int(H * k)))
            c = np.full((CH, CW, 3), 25, np.uint8)
            c[:im.shape[0], :im.shape[1]] = im
            lab = f"{i + 1} {key.split('/')[0]}{'' if ok else ' NO'}"
            cv2.putText(c, lab, (3, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
            cv2.putText(c, lab, (3, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255) if ok else (0, 0, 255), 1)
            cells.append(c)
    per = COLS * 3
    for pg in range(0, len(cells), per):
        part = cells[pg:pg + per]
        part += [np.full((CH, CW, 3), 25, np.uint8)] * (per - len(part))
        rows = [np.hstack(part[j:j + COLS]) for j in range(0, per, COLS)]
        cv2.imwrite(os.path.join(OUT, f"sheet_{pg // per + 1:02d}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(OUT, len(cells))
