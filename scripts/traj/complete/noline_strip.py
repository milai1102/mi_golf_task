"""Swings without a line: the dot-chain path (fl_truth, found without the app) drawn on the frame before impact + 10 enlarged frames along it (picture / difference to the median of 4 neighbours).
usage: python noline_strip.py <meta> <all.json> <truth.json> <out dir> names.txt"""
import sys, os, json, numpy as np, cv2
sys.argv, a = sys.argv[:1], sys.argv; import importlib.util
sp = importlib.util.spec_from_file_location("ev", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ev.py")); ev = importlib.util.module_from_spec(sp); sp.loader.exec_module(ev)
META, RES, TRF, OUT = a[1:5]; os.makedirs(OUT, exist_ok=True); RESD = {r["name"]: r for r in json.load(open(RES))}; TR = json.load(open(TRF)); HW, SC = 40, 3
for i, n in enumerate([x for x in open(a[5]).read().replace("\n", ",").split(",") if x]):
    r = RESD[n]; t = TR.get(n); m = json.load(open(os.path.join(META, n, "meta.json"))); s = ev.Sw(r, m, 4.0); bx, by = r.get("ball") or m["guess"]; h = max(m["h"], 300); k0 = int(np.argmin(np.abs(s.ts + .1)))
    x0, x1, y0, y1 = int(max(0, bx - 1.3 * h)), int(min(s.W, bx + 1.3 * h)), int(max(0, by - 2.2 * h)), int(min(s.H, by + .1 * h)); ov = cv2.cvtColor((s.G[k0][y0:y1, x0:x1] * .6).astype(np.uint8), cv2.COLOR_GRAY2BGR); cv2.circle(ov, (int(bx - x0), int(by - y0)), 8, (255, 255, 255), 1)
    if t:
        for tt, x, y in zip(t["t"], t["x"], t["y"]): cv2.circle(ov, (int(x - x0), int(y - y0)), 3, (0, int(255 * min(1, tt / 2)), 255 - int(255 * min(1, tt / 2))), -1)
    sc = 492 / ov.shape[0]; ov = cv2.resize(ov, (int(ov.shape[1] * sc), 492)); tiles = [ov]
    if t:
        for j in np.linspace(0, len(t["t"]) - 1, min(10, len(t["t"]))).astype(int):
            k = t["k"][j]; cx, cy = int(round(t["x"][j])), int(round(t["y"][j])); P = s.patch(k, cx, cy, HW); d = P - ev.med4(*[s.patch(q, cx, cy, HW) for q in (max(0, k - 5), max(0, k - 2), min(s.n - 1, k + 2), min(s.n - 1, k + 5))]); lo, hi = np.percentile(P, 1), np.percentile(P, 99)
            A = np.clip((P - lo) / max(8, hi - lo) * 255, 0, 255).astype(np.uint8); B = np.clip(128 + d * 5, 0, 255).astype(np.uint8); T = np.vstack([cv2.cvtColor(cv2.resize(v, None, fx=SC, fy=SC, interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR) for v in (A, B)]); c = HW * SC + 1
            for yy in (c, c + T.shape[0] // 2): cv2.line(T, (c - 16, yy), (c - 7, yy), (0, 255, 255), 1); cv2.line(T, (c + 7, yy), (c + 16, yy), (0, 255, 255), 1)
            cv2.putText(T, "%.2fs z%.0f" % (t["t"][j], t["z"][j]), (3, 12), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 255, 255), 1); T = cv2.copyMakeBorder(T, 0, 492 - T.shape[0], 0, 0, cv2.BORDER_CONSTANT); tiles.append(T)
    img = np.hstack(tiles); img = cv2.copyMakeBorder(img, 20, 0, 0, 0, cv2.BORDER_CONSTANT); cv2.putText(img, "%d %s %s  chain: %s" % (i + 1, r.get("club"), n.split("__", 1)[-1], ("%d pts %.2f-%.2f s" % (t["n"], t["start"], t["end"])) if t else "none"), (4, 15), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1)
    cv2.imwrite(os.path.join(OUT, "%02d.jpg" % (i + 1)), img[:, :2600], [cv2.IMWRITE_JPEG_QUALITY, 85]); print(i + 1, n, img.shape, flush=True)
