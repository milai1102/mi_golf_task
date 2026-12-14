"""把每一桿網頁 findBall 會看到的裁切存下來，給 tests/stand_ball.js 逐張比對網頁的 ballPick 和離線的 web_pick 是不是同一個答案。
輸出 data/swing/eval/stand_ball_crops/（不進版控）：每桿一個 .rgba、.pm 和 index.json。"""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import stand_ball_score as S
import stand_ball_eval as E

OUT = os.path.join(S.SW, "eval/stand_ball_crops")
os.makedirs(OUT, exist_ok=True)
idx = []
for i, f in enumerate(sorted(glob.glob(os.path.join(S.CACHE, "*.npz")))):
    d = S.load(f)
    c0 = E.web_crop(d, E.WEB)
    if c0 is None:
        continue
    cr, pm, (px, py), Hk, _ = c0
    rgba = np.dstack([cr[..., ::-1], np.full(cr.shape[:2], 255, np.uint8)])
    rgba.tofile(os.path.join(OUT, f"{i}.rgba")); pm.astype(np.uint8).tofile(os.path.join(OUT, f"{i}.pm"))
    x, y, w = E.web_pick(d, E.WEB, ret_xy=True)
    idx.append(dict(i=i, w=cr.shape[1], h=cr.shape[0], pX=px, pY=py, Hk=Hk, py=[x, y, w]))
json.dump(dict(P=E.WEB, items=idx), open(os.path.join(OUT, "index.json"), "w"))
print(len(idx))
