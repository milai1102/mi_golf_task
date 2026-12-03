"""沒打過的球場：把 Garmin 球洞圖描的向量輪廓「對位」到空拍照片上，得到每一洞的經緯度換算（取代自己看空拍猜發球台）。

為什麼：Garmin 的模擬場次只給旗桿（經緯度＋圖上像素），不記擊球座標，所以 Garmin 球洞圖沒辦法直接換成經緯度。
Garmin 的球洞圖是「發球台在下、旗桿在上」轉過的，比例尺每洞不同；旗桿是已知的對應點，剩下旋轉角和比例尺兩個未知數。
做法：把 Garmin 的輪廓（樹、球道、果嶺、水）疊到空拍照片的「樹／空地」遮罩上，找最吻合的角度和比例尺；
比例尺先用計分卡碼數估（打過的球場統計：發球台在輪廓下緣往上約 92 像素），角度全部 360 度都試；
再加一個路線的條件：這一洞的發球台（旗桿往回推計分卡碼數）要在上一洞果嶺 170 公尺內，否則扣分。
每洞留前三名，畫成對照圖給人看過再用（三桿洞容易錯）。

輸入：data/course_build/<cid>.json（holes: h, par, yd, pin；g＝這一洞用 Garmin 第幾洞的圖，沒有 g 的洞不動）
      data/course_maps/vectors/<cid>.json（Garmin 洞號的向量輪廓，Garmin 圖框；不進版控，只在 Mac 的副本裡，見 VEC）
      data/course_pins/garmin_sim_pins.json（旗桿的經緯度和圖上像素）、data/areas/<area>/photo_z18.jpg
用法：
  python3 scripts/garmin_register.py search 032568 [--sheet 資料夾]   找每洞的角度和比例尺，寫進 course_build 的 garmin_reg（每洞前三名，用第一名；pick 可以手動指定第幾名）
  python3 scripts/garmin_register.py apply 032568                    用 garmin_reg 產生 course_geo、course_preview、每洞照片（沒有 g 的洞照舊用空拍描的）
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def vectors(cid):
    """Garmin 球洞圖描的向量（依 GitHub issue #70，不放進公開的 repository）。雲端環境沒有這個檔時，從 Mac 的副本拿，或在內建瀏覽器用 garmin_course_geo.js 重描。"""
    f = os.path.join(ROOT, "data/course_maps/vectors", f"{cid}.json")
    if not os.path.exists(f): sys.exit(f"找不到 {f}：這個檔不進版控，請從 Mac 的副本複製過來，或重描（docs/2026-12/2026-12-03_Garmin向量移出版控.md）")
    return json.load(open(f))["holes"]
YD = 0.9144


def area_photo(B):
    A = os.path.join(ROOT, "data/areas", B["area"])
    meta = json.load(open(os.path.join(A, "photo_z18.json")))
    img = Image.open(os.path.join(A, "photo_z18.jpg")).convert("RGB")
    T = img.size[0] / meta["nx"]
    def ll2p(lat, lon):
        n = 2 ** meta["z"]; x = (lon + 180) / 360 * n; y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
        return np.array([(x - meta["ax"]) * T, (y - meta["ay"]) * T])
    def p2ll(x, y):
        n = 2 ** meta["z"]; X = x / T + meta["ax"]; Y = y / T + meta["ay"]
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n)))), X / n * 360 - 180
    lat0 = (p2ll(0, 0)[0] + p2ll(img.size[0], img.size[1])[0]) / 2
    mpp = 156543.03392 * math.cos(math.radians(lat0)) / 2 ** meta["z"] * (256 / T)
    return img, meta, ll2p, p2ll, mpp


def tree_mask(img):
    """空拍照片的「樹」遮罩：比附近暗而且有紋理；平滑的地方（球道、水池）不算樹。"""
    a = np.asarray(img).astype(np.float32); L = a.mean(2)
    tex = nd.uniform_filter(np.abs(L - nd.uniform_filter(L, 3)), 9); tex_n = tex / (nd.uniform_filter(tex, 201) + 1e-3)
    Ln = nd.uniform_filter(L, 7) - nd.uniform_filter(L, 201)
    tree = ((tex_n > 1.0) & (Ln < 4)) | (Ln < -14); tree = nd.binary_closing(nd.binary_opening(tree, iterations=2), iterations=1)
    tex15 = nd.uniform_filter(np.abs(L - nd.uniform_filter(L, 3)), 15); smooth = nd.binary_opening((tex15 < 2.0) & (nd.uniform_filter(L, 15) < 110), iterations=3)
    return nd.uniform_filter((tree & ~smooth).astype(np.float32), 5)


def mask(polys):
    im = Image.new("L", (730, 730), 0); d = ImageDraw.Draw(im)
    for p in polys:
        if len(p) >= 3: d.polygon([tuple(q) for q in p], fill=1)
    return np.asarray(im).astype(bool)


def pins_of(B):
    P = json.load(open(os.path.join(ROOT, "data/course_pins/garmin_sim_pins.json")))[str(B["garmin_sim"])]
    return {h[0]: (h[1] * 180 / 2 ** 31, h[2] * 180 / 2 ** 31, h[3], h[4]) for h in P["holes"]}


def search(cid, sheet=None):
    B = json.load(open(os.path.join(ROOT, "data/course_build", f"{cid}.json"), encoding="utf-8"))
    G = vectors(cid)
    img, meta, ll2p, p2ll, mpp = area_photo(B); pt = tree_mask(img); po = 1 - pt; Hh, Ww = pt.shape; pins = pins_of(B)
    byg = {H["g"]: H for H in B["holes"] if H.get("g")}; reg = {}
    for H in B["holes"]:
        g = H.get("g")
        if not g: continue
        geo = G[str(g)]; plat, plon, px0, py0 = pins[g]; ydm = H.get("gyd", H["yd"]) * YD
        out = mask(geo["outline"]); tr = mask(geo["tree"]); wa = mask(geo["water"]); fw = mask(geo["fairway"]) | mask(geo["green"])
        op = (nd.binary_erosion(out, iterations=10) & ~nd.binary_dilation(tr, iterations=4)) | wa
        def pts(mk, st=4):
            y, x = np.nonzero(mk[::st, ::st]); return (x * st - px0).astype(float), (y * st - py0).astype(float)
        sets = [(pts(op), po), (pts(nd.binary_erosion(tr, iterations=3)), pt), (pts(fw), po)]
        Bp = max(q[1] for p in geo["outline"] for q in p) - py0; s0 = ydm / (mpp * max(Bp - 92, 250))
        pp = ll2p(plat, plon); prevH = byg.get(g - 1) if H.get("prev", True) else None
        prev = ll2p(*pins[g - 1][:2]) if prevH else None; Lpx = ydm / mpp
        def sc(s, th):
            c, sn = math.cos(th), math.sin(th); v = 0
            for (X, Y), arr in sets:
                if len(X) == 0: v += 0.5; continue
                XX = (pp[0] + s * (c * X - sn * Y)).astype(int); YY = (pp[1] + s * (sn * X + c * Y)).astype(int)
                ok = (XX >= 0) & (XX < Ww) & (YY >= 0) & (YY < Hh)
                v += arr[YY[ok], XX[ok]].mean() if ok.mean() > 0.9 else 0
            if prev is not None:
                tee = (pp[0] - sn * Lpx, pp[1] + c * Lpx); v -= max(0, math.hypot(tee[0] - prev[0], tee[1] - prev[1]) * mpp - 170) / 250
            return v
        cands = sorted(((max((sc(s, th), s) for s in np.arange(s0 * 0.75, s0 * 1.26, s0 * 0.05)), th) for th in np.radians(np.arange(0, 360, 2.0))), key=lambda z: -z[0][0])
        top = []
        for (v, s), th in cands:
            if all(abs(((th - t[2] + math.pi) % (2 * math.pi)) - math.pi) > math.radians(20) for t in top): top.append((v, s, th))
            if len(top) == 3: break
        res = []
        for v0, s1, t1 in top:
            best = (v0, s1, t1)
            for s in np.arange(s1 * 0.96, s1 * 1.041, s1 * 0.01):
                for th in t1 + np.radians(np.arange(-2, 2.01, 0.5)):
                    v = sc(s, th)
                    if v > best[0]: best = (v, s, th)
            res.append([round(float(best[1]), 5), round(math.degrees(best[2]) % 360, 2), round(float(best[0]), 3)])
        old = (B.get("garmin_reg") or {}).get(str(H["h"]), {})
        reg[str(H["h"])] = {"c": res, "pick": old.get("pick", 0)}
        print(H["h"], "G", g, [(r[1], r[2]) for r in res])
    B["garmin_reg"] = reg
    json.dump(B, open(os.path.join(ROOT, "data/course_build", f"{cid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def apply(cid):
    """用 garmin_reg 選定的角度、比例尺：輪廓換成 Garmin 的（Garmin 圖框）、預覽寫入經緯度換算 ll、發球台、每洞照片。"""
    sys.path.insert(0, os.path.join(ROOT, "src")); from ingest_export import _area, _dp
    B = json.load(open(os.path.join(ROOT, "data/course_build", f"{cid}.json"), encoding="utf-8"))
    G = vectors(cid)
    img, meta, ll2p, p2ll, mpp = area_photo(B); pins = pins_of(B)
    geo = json.load(open(os.path.join(ROOT, "data/course_geo", f"{cid}.json")))
    pv = json.load(open(os.path.join(ROOT, "data/course_preview", f"{cid}.json"), encoding="utf-8"))
    pvh = {H["h"]: H for H in pv["holes"]}
    idx_p = os.path.join(ROOT, "data/photos/index.json"); idx = json.load(open(idx_p)); plan_p = os.path.join(ROOT, "data/photos/plan.json"); plan = json.load(open(plan_p, encoding="utf-8"))
    for H in B["holes"]:
        g = H.get("g"); r = (B.get("garmin_reg") or {}).get(str(H["h"]))
        if not g or not r: continue
        s, thd, _ = r["c"][r.get("pick", 0)]; th = math.radians(thd); c, sn = math.cos(th), math.sin(th)
        plat, plon, px0, py0 = pins[g]; pp = ll2p(plat, plon)
        to_ll = lambda gx, gy: p2ll(pp[0] + s * (c * (gx - px0) - sn * (gy - py0)), pp[1] + s * (sn * (gx - px0) + c * (gy - py0)))
        S = [(x, y) for x in range(0, 731, 146) for y in range(0, 731, 146)]
        A = np.array([[to_ll(x, y)[1] - plon, to_ll(x, y)[0] - plat] for x, y in S]); X = np.array([x - px0 for x, y in S]); Y = np.array([y - py0 for x, y in S])
        ab = np.linalg.lstsq(A, X, rcond=None)[0]; de = np.linalg.lstsq(A, Y, rcond=None)[0]
        ll = [plat, plon, round(float(ab[0]), 3), round(float(ab[1]), 3), px0, round(float(de[0]), 3), round(float(de[1]), 3), py0]
        k = s * mpp / YD                                                   # 每像素幾碼
        gg = json.loads(json.dumps(G[str(g)]))
        o = gg["outline"]; ybot = max(q[1] for p in o for q in p)
        ty = py0 + H["yd"] / k
        if ty > ybot - 18 and not H.get("tee_guess"): ty = ybot - 18             # 發球台在輪廓裡面（計分卡碼數比 Garmin 的圖長時，放在輪廓下緣）
        xs = [q[0] for p in o for q in p if abs(q[1] - ty) < 12]
        tx = (min(xs) + max(xs)) / 2 if xs and not H.get("tee_guess") else px0
        if H.get("tee_guess") and ty > ybot - 10:                             # 估的發球台在 Garmin 的圖外面：輪廓往下補一段長方形，畫面和路線才接得上
            w = 35; gg["outline"].append([[tx - w, ybot - 30], [tx + w, ybot - 30], [tx + w, ty + 30], [tx - w, ty + 30]])
        trees = []
        for p in gg.get("tree", []):
            if _area(p) < 260: continue
            mid = len(p) // 2; q = _dp(p[:mid + 1], 3.2) + _dp(p[mid:], 3.2)[1:]
            if len(q) >= 4: trees.append(q)
        gg["tree"] = trees
        geo["holes"][str(H["h"])] = gg
        tll = to_ll(tx, ty); H["tee"] = [round(tll[0], 7), round(tll[1], 7)]
        pvh[H["h"]] = {"h": H["h"], "par": H["par"], "yd": H["yd"], "pin": [plat, plon, px0, py0], "tee_px": [round(tx), round(ty)], "k": round(k, 4), "ll": ll,
                       **{x: 1 for x in ("unk", "tee_guess") if H.get(x)}}
        corners = [to_ll(x, y) for p in gg["outline"] for x, y in p]                 # 照片：蓋住整個輪廓的圖磚
        n = 2 ** meta["z"]; tx_ = [(lo + 180) / 360 * n for la, lo in corners]; ty_ = [(1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n for la, lo in corners]
        x0 = max(meta["ax"], int(min(tx_))); y0 = max(meta["ay"], int(min(ty_))); x1 = min(meta["ax"] + meta["nx"] - 1, int(max(tx_))); y1 = min(meta["ay"] + meta["ny"] - 1, int(max(ty_)))
        T = img.size[0] / meta["nx"]
        img.crop((int((x0 - meta["ax"]) * T), int((y0 - meta["ay"]) * T), int((x1 - meta["ax"] + 1) * T), int((y1 - meta["ay"] + 1) * T))).save(os.path.join(ROOT, "data/photos", f"{cid}_{H['h']}.jpg"), quality=85)
        e = {"ax": x0, "ay": y0, "nx": x1 - x0 + 1, "ny": y1 - y0 + 1, "src": meta.get("src", "nlsc"), "z": meta["z"]}
        idx[f"{cid}_{H['h']}"] = e; plan[f"{cid}_{H['h']}"] = dict(e, course=(plan.get(f"{cid}_1") or {}).get("course", ""))
        print(H["h"], "G", g, "角度", thd, "k", round(k, 3), "發球台", [round(tx), round(ty)], "輪廓下緣", round(ybot))
    pv["holes"] = [pvh[H["h"]] for H in B["holes"]]; pv["frame"] = "aerial"; pv["source"] = B["source"]
    json.dump(geo, open(os.path.join(ROOT, "data/course_geo", f"{cid}.json"), "w"), separators=(",", ":"))
    json.dump(pv, open(os.path.join(ROOT, "data/course_preview", f"{cid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(B, open(os.path.join(ROOT, "data/course_build", f"{cid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(idx, open(idx_p, "w"), indent=0, sort_keys=True); json.dump(plan, open(plan_p, "w", encoding="utf-8"), indent=0, sort_keys=True, ensure_ascii=False)


if __name__ == "__main__":
    cmd, cid = sys.argv[1], sys.argv[2]
    search(cid) if cmd == "search" else apply(cid)
