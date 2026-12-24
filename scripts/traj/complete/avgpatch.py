"""Evidence picture for faint points: the difference patches of every frame in [t0, t1], centred on the fitted curve, averaged (a ball that is on the curve adds up to a dot in the middle; anything else smears out).
Left: every 3rd single frame. Right: the average on the curve, and the same average 44 px to the side (nothing should be there). usage: python avgpatch.py <meta> <all.json> <out.jpg> <name> <t0> <t1>"""
import sys, os, json, numpy as np, cv2
sys.argv, a = sys.argv[:1], sys.argv; import importlib.util
sp = importlib.util.spec_from_file_location("ev", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ev.py")); ev = importlib.util.module_from_spec(sp); sp.loader.exec_module(ev)
r = [x for x in json.load(open(a[2])) if x["name"] == a[4]][0]; m = json.load(open(os.path.join(a[1], a[4], "meta.json"))); t0, t1 = float(a[5]), float(a[6]); s = ev.Sw(r, m, t1 + .6); q = r["phys"]; C = np.array(r["curve"]); HW = 20
TT0 = q["t0"]
def at(t): return [float(np.interp(np.clip((t - TT0) / .01, 0, len(C) - 1), np.arange(len(C)), C[:, c])) for c in (1, 2)]
acc = {0: [], 44: [], -44: []}; singles = []
for k in range(len(s.ts)):
    t = s.ts[k]
    if not (t0 <= t <= t1) or k + 5 >= s.n or k < 5: continue
    for off in acc:
        x, y = at(t); x += off; cx, cy = int(round(x)), int(round(y)); P = s.patch(k, cx, cy, HW); d = P - ev.med4(*[s.patch(j, cx, cy, HW) for j in (k - 5, k - 2, k + 2, k + 5)]); acc[off].append(d)
    singles.append(acc[0][-1])
big = lambda d, g: cv2.resize(np.clip(128 + d * g, 0, 255).astype(np.uint8), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST)
n = len(acc[0]); row1 = np.hstack([big(d, 6) for d in singles[::max(1, len(singles) // 8)][:8]]); mean = {k: np.mean(v, 0) for k, v in acc.items()}; row2 = np.hstack([big(mean[0], 20), big(mean[44], 20), big(mean[-44], 20)]); row2 = cv2.copyMakeBorder(row2, 0, 0, 0, row1.shape[1] - row2.shape[1], cv2.BORDER_CONSTANT)
img = np.vstack([row1, row2]); cv2.putText(img, "%s  %.2f-%.2f s  %d frames: single frames (top), average on the curve | 44 px right | 44 px left (bottom)" % (a[4].split("swing_")[-1], t0, t1, n), (4, 14), cv2.FONT_HERSHEY_SIMPLEX, .45, (255,), 1)
c = mean[0][HW - 2:HW + 3, HW - 2:HW + 3]; sv = np.concatenate([mean[44].ravel(), mean[-44].ravel()]); sd = 1.4826 * np.median(np.abs(sv - np.median(sv))) + 1e-6; pk = c.flat[np.argmax(np.abs(c))]; print("%s frames %d centre peak %.2f  side sd %.2f  ratio %.1f" % (a[4][-26:], n, pk, sd, abs(pk) / sd)); cv2.imwrite(a[3], img)
