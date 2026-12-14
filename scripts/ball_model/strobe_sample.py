"""頻閃圖的樣本（issue #226）：一桿的關鍵動作疊在同一張圖上，先做幾種畫法給使用者挑。

每一桿：擊球前 2.2 秒到後 1.6 秒每一格跑姿勢模型（含人形遮罩），找關鍵動作——
站姿（起桿前雙手最後不動的一格）、起桿（雙手離開站姿 0.05 個身高）、上桿中段、頂點（擊球前雙手最高）、下桿中段、擊球、送桿、收桿（擊球後雙手最高）。
背景只用站姿那一格；其他格只取「人形遮罩」和「雙手附近、和站姿那一格不同的像素」（球桿；範圍是以雙手為圓心 0.62 個身高）。

畫法：
  A 殘影：每一格的人＋桿疊上去，越後面越清楚
  B 只疊手臂和球桿：站姿那一格完整，其他格只疊肩膀以下、髖部以上的手臂和球桿，越後面越清楚
  C 外框：背景調暗，每一格畫人＋桿的外框，顏色從藍到紅

用法：/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/strobe_sample.py 輸出資料夾 key@擊球秒 ...
"""
import os, sys
import cv2
import numpy as np
import mediapipe as mp

sys.path.insert(0, os.path.dirname(__file__))
from stand_ball_check import raw_path, SW, MODEL


def clip(key, hit, a=2.2, b=1.6, maxh=960):
    cap = cv2.VideoCapture(raw_path(key)); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0, hit - a) * 1000)
    opt = mp.tasks.vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=MODEL),
                                                running_mode=mp.tasks.vision.RunningMode.IMAGE, output_segmentation_masks=True)
    out = []
    with mp.tasks.vision.PoseLandmarker.create_from_options(opt) as lm:
        while True:
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            ok, fr = cap.read()
            if not ok or t > hit + b:
                break
            if fr.shape[0] > maxh:
                k = maxh / fr.shape[0]; fr = cv2.resize(fr, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
            if not r.pose_landmarks:
                out.append((t, fr, None, None)); continue
            L = r.pose_landmarks[0]; H, W = fr.shape[:2]
            P = np.array([[p.x * W, p.y * H] for p in L])
            m = r.segmentation_masks[0].numpy_view()[..., 0].copy() if r.segmentation_masks else None
            out.append((t, fr, P, m))
    return out


def keys_of(seq, hit):
    ok = [s for s in seq if s[2] is not None]
    T = np.array([s[0] for s in ok]); hy = np.array([(s[2][15, 1] + s[2][16, 1]) / 2 for s in ok]); hx = np.array([(s[2][15, 0] + s[2][16, 0]) / 2 for s in ok])
    fy = np.array([max(s[2][27:33, 1]) for s in ok]); top_y = np.array([min(s[2][[0, 2, 5, 7, 8], 1]) for s in ok]); hh = np.median(fy - top_y) * 1.07
    near = lambda t: int(np.argmin(abs(T - t)))
    ih = near(hit)
    pre = np.where((T > hit - 1.6) & (T < hit - 0.05))[0]; itop = pre[np.argmin(hy[pre])]
    post = np.where((T > hit + 0.05) & (T < hit + 1.6))[0]; ifin = post[np.argmin(hy[post])]
    # 站姿：頂點之前，雙手離開頂點前那段最低處 0.05 個身高以內的最後一格往回找到雙手穩定
    i0 = pre[0] if len(pre) else 0
    base = np.where(T < T[itop])[0]
    ia = base[0]
    for i in base[::-1]:
        if np.hypot(hx[i] - hx[base[0]], hy[i] - hy[base[0]]) < 0.04 * hh and abs(hy[i] - max(hy[base])) < 0.05 * hh:
            ia = i; break
    lowy = hy[ia]
    itk = next((i for i in range(ia, itop) if np.hypot(hx[i] - hx[ia], hy[i] - hy[ia]) > 0.08 * hh), (ia + itop) // 2)
    imb = near((T[itk] + T[itop]) / 2); imd = near((T[itop] + T[ih]) * 0.5); ift = near((T[ih] + T[ifin]) / 2)
    # 下桿：照雙手的位置取——頂點之後，雙手下到頂點和站姿一半高度的第一格（下桿越來越快，照時間取會太靠近頂點）
    imd = next((i for i in range(itop, ih) if hy[i] >= (hy[itop] + hy[ia]) / 2), imd)
    # 只疊 4 格（使用者 2026-12-14：不需要每一張都疊上去，太多會很亂）：頂點、下桿、擊球、收桿；站姿當背景
    K = [("站姿", ia), ("頂點", itop), ("下桿", imd), ("擊球", ih), ("收桿", ifin)]
    return ok, K, hh


def layer(s, base, hh, part="all"):
    """這一格要疊上去的範圍：all＝人＋桿；arms＝手臂＋桿；club＝只有桿"""
    t, fr, P, m = s; H, W = fr.shape[:2]
    pm = (m > 0.5).astype(np.uint8) if m is not None else np.zeros((H, W), np.uint8)
    hand = ((P[15] + P[16]) / 2).astype(int)
    zone = np.zeros((H, W), np.uint8); cv2.circle(zone, tuple(hand), int(0.62 * hh), 1, -1)
    diff = (np.abs(fr.astype(np.int16) - base.astype(np.int16)).max(-1) > 40).astype(np.uint8)
    diff = cv2.morphologyEx(diff, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    club = diff & zone & (1 - cv2.dilate(pm, np.ones((3, 3), np.uint8)))
    n, lab = cv2.connectedComponents(cv2.dilate(club | pm, np.ones((5, 5), np.uint8)))
    hl = lab[min(H - 1, max(0, hand[1])), min(W - 1, max(0, hand[0]))]
    club = club & (lab == hl) if hl else club * 0
    # 球桿是細的：粗的色塊（身體動到、遮罩沒蓋到的衣服、影子）去掉
    k = max(3, int(0.03 * hh)) | 1
    club = club & (1 - cv2.dilate(cv2.morphologyEx(club, cv2.MORPH_OPEN, np.ones((k, k), np.uint8)), np.ones((5, 5), np.uint8)))
    if part == "club":
        msk = club
    elif part == "arms":
        arm = np.zeros((H, W), np.uint8)
        for a, b in ((11, 13), (13, 15), (12, 14), (14, 16), (15, 16)):
            cv2.line(arm, tuple(P[a].astype(int)), tuple(P[b].astype(int)), 1, max(5, int(0.07 * hh)))
        msk = (arm & pm) | club
    else:
        msk = pm | club
    return cv2.GaussianBlur(msk.astype(np.float32), (3, 3), 0), hand


def crop_box(ok, K, hh):
    xs, ys = [], []
    for _, i in K:
        P = ok[i][2]; hand = (P[15] + P[16]) / 2
        xs += [P[:, 0].min(), P[:, 0].max(), hand[0] - 0.55 * hh, hand[0] + 0.55 * hh]; ys += [P[:, 1].min() - 0.1 * hh, P[:, 1].max(), hand[1] - 0.6 * hh]
    H, W = ok[0][1].shape[:2]
    x0, x1, y0, y1 = max(0, min(xs) - 0.05 * hh), min(W, max(xs) + 0.05 * hh), max(0, min(ys)), min(H, max(ys) + 0.06 * hh)
    return int(x0), int(x1), int(y0), int(y1)


def render(ok, K, hh, style):
    return frames(ok, K, hh, style)[-1]


def frames(ok, K, hh, style):
    """動畫：站姿 → 疊上第 1 格 → 第 2 格 …，回傳每一步的圖（最後一張＝完整的頻閃圖）"""
    out = [render_n(ok, K[:1], hh, style)]
    for j in range(2, len(K) + 1):
        out.append(render_n(ok, K[:j], hh, style, n=len(K)))
    return out


def render_n(ok, K, hh, style, n=None, KK=None):
    base = ok[K[0][1]][1].copy(); n = n or len(K)
    img = (base * 0.45).astype(np.float32) if style == "C" else base.astype(np.float32)
    part = {"A": "all", "B": "arms", "C": "all", "D": "club"}[style]
    trail = []
    for j, (name, i) in enumerate(K[1:], 1):
        a, hand = layer(ok[i], base, hh, part); trail.append(hand)
        col = cv2.applyColorMap(np.uint8([[int(255 * j / (n - 1))]]), cv2.COLORMAP_JET)[0, 0].astype(np.float32)
        if style == "C":
            im8 = img.astype(np.uint8); cs, _ = cv2.findContours((a > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(im8, cs, -1, col.tolist(), max(2, int(hh * 0.006)), cv2.LINE_AA); img = im8.astype(np.float32)
        elif style == "D":
            al = 0.9 * a[..., None]; img = img * (1 - al) + col * al
        else:
            al = (0.45 + 0.5 * j / (n - 1)) * a[..., None]
            img = img * (1 - al) + ok[i][1].astype(np.float32) * al
    img = np.clip(img, 0, 255).astype(np.uint8)
    if style == "D":
        for j in range(1, len(trail)):
            cv2.line(img, tuple(trail[j - 1]), tuple(trail[j]), (255, 255, 255), max(2, int(hh * 0.005)), cv2.LINE_AA)
    x0, x1, y0, y1 = CROP
    img = img[y0:y1, x0:x1]
    return cv2.resize(img, (int(img.shape[1] * 700 / img.shape[0]), 700))


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for arg in sys.argv[2:]:
        key, hit = arg.rsplit("@", 1); hit = float(hit)
        seq = clip(key, hit); ok, K, hh = keys_of(seq, hit)
        CROP = crop_box(ok, K, hh)
        print(key, hit, [(n, round(ok[i][0] - hit, 2)) for n, i in K])
        name = key.replace("/", "__") + "@%.2f" % hit
        for st in "AB":
            fs = frames(ok, K, hh, st)
            cv2.imwrite(os.path.join(out, f"{name}_{st}.jpg"), fs[-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
            for j, im in enumerate(fs):
                cv2.imwrite(os.path.join(out, f"{name}_{st}_{j}.png"), im)
