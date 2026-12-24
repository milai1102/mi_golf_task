"""Streak picture per swing from a fl_scan .npz: every pixel's strongest one-frame-only response, colour = time after impact (blue 0 -> red T1), on the dimmed frame before impact,
cropped around the ball position (x +-1.5 h, y from 2.3 h above to 0.1 h below). usage: python streak.py <all.json> <scan dir> <out dir> names.txt [--t1 2.5] [--grid 3]"""
import sys, os, json, numpy as np, cv2
a = sys.argv; RES = {r["name"]: r for r in json.load(open(a[1]))}; SC, OUT = a[2], a[3]; T1 = float(a[a.index("--t1") + 1]) if "--t1" in a else 2.5; GR = int(a[a.index("--grid") + 1]) if "--grid" in a else 3; os.makedirs(OUT, exist_ok=True)
names = [n for n in open(a[4]).read().replace("\n", ",").split(",") if n]; tiles = []
for n in names:
    f = os.path.join(SC, n + ".npz")
    if not os.path.exists(f): print("no scan", n); continue
    Z = np.load(f); r = RES[n]; ts = Z["ts"]; best = Z["best"].astype(np.float32); bt = Z["bt"]; bg = Z["bg"]; H, W = bg.shape; bx, by = r["ball"]; h = max(r["h"], 300)
    img = cv2.cvtColor((bg * .45).astype(np.uint8), cv2.COLOR_GRAY2BGR); t = ts[bt]; ok = (best > 4.2) & (t <= T1) & (t > 0.02); hue = (120 - 120 * np.clip(t / T1, 0, 1)).astype(np.uint8); hsv = np.stack([hue, np.full_like(hue, 255), np.clip(120 + best * 12, 0, 255).astype(np.uint8)], -1); col = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    ok2 = cv2.dilate(ok.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0; Y1 = best.shape[0]; sub = img[:Y1]; cd = cv2.dilate(col * ok[..., None].astype(np.uint8), np.ones((2, 2), np.uint8)); sub[ok2] = cd[ok2]
    cv2.circle(img, (int(bx), int(by)), 9, (255, 255, 255), 1)
    x0, x1, y0, y1 = int(max(0, bx - 1.5 * h)), int(min(W, bx + 1.5 * h)), int(max(0, by - 2.3 * h)), int(min(H, by + .1 * h)); c = img[y0:y1, x0:x1]; s = 620 / c.shape[0]; c = cv2.resize(c, (int(c.shape[1] * s), 620), interpolation=cv2.INTER_AREA); c = cv2.copyMakeBorder(c, 22, 0, 0, max(0, 600 - c.shape[1]), cv2.BORDER_CONSTANT)[:, :600]
    cv2.putText(c, "%d %s %s" % (len(tiles) + 1, r.get("club"), n.split("swing_")[-1].split("camera_")[-1].replace("_z70", "").replace("2026", "")), (4, 16), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1); tiles.append(c)
for i in range(0, len(tiles), GR): cv2.imwrite(os.path.join(OUT, "s%02d.jpg" % (i // GR)), np.hstack(tiles[i:i + GR]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(len(tiles))
