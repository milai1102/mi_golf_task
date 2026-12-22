"""看空拍點發球台、旗桿的小工具（只在伺服器上用 data/aerial_local/ 的圖磚；圖只輸出到暫存資料夾，不散布）。

    python3 place_tool.py tiles <簡稱> <輸出資料夾>        把球場切成約 500 公尺見方的幾塊（每塊 1000 px，約 0.5 m/px），
                                                           每 100 px 畫格線、標像素座標，OSM 的果嶺（綠框）、發球台（白框）、旗桿（紅點）疊上去；
                                                           每塊旁邊一個 .json 記這塊的地理位置
    python3 place_tool.py ll <塊.json> x,y [x,y …]         這一塊的像素座標 → 緯度,經度
    python3 place_tool.py show <簡稱> <輸出.png>           把 data/course_model/_place/<簡稱>.txt 點的發球台→旗桿畫在整座球場上（白線、洞號），
                                                           印出每一洞的直線碼數和計分卡的比較
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from aerial import Patch
from common import OUT, YD, dist_m
import web
from build import osm_load, tw_courses

FONT = cv2.FONT_HERSHEY_SIMPLEX
NINE = {"東": "E", "西": "W", "南": "S", "北": "N", "中": "C"}                # cv2 寫不出中文：圖上的區名換成英文字母


def bbox(short):
    O = osm_load(short); b = web.boundary(O) if O else None
    if b: pts = b[0]
    else:
        S = json.load(open(os.path.join(OUT, "_osm", "survey.json"), encoding="utf-8")).get(short, {})
        s, w, n, e = S["bbox"]; pts = [[s, w], [n, e]]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def _overlay(P, img, O, scale):
    def poly(pts, col, th=2):
        q = np.array([[(P.px(*p)[0]) * scale, (P.px(*p)[1]) * scale] for p in pts], np.int32)
        cv2.polylines(img, [q], True, col, th)
    for g in O.get("green", []): poly(g["pts"], (0, 255, 0))
    for g in O.get("tee", []): poly(g["pts"], (255, 255, 255))
    for q in O.get("pin", []):
        x, y = P.px(*q["at"]); cv2.circle(img, (int(x * scale), int(y * scale)), 5, (255, 0, 0), -1)
    for h in O.get("hole", []):
        q = np.array([[P.px(*p)[0] * scale, P.px(*p)[1] * scale] for p in h["pts"]], np.int32); cv2.polylines(img, [q], False, (255, 255, 0), 1)
        r = h["tags"].get("ref")
        if r: x, y = P.px(*h["pts"][0]); cv2.putText(img, r, (int(x * scale), int(y * scale)), FONT, 0.6, (255, 255, 0), 2)


def tiles(short, outdir, size_m=500, px=1000):
    os.makedirs(outdir, exist_ok=True)
    s, w, n, e = bbox(short); lat0 = (s + n) / 2
    H = (n - s) * 110540 + 80; W = (e - w) * 111320 * math.cos(math.radians(lat0)) + 80
    ny = max(1, math.ceil(H / size_m)); nx = max(1, math.ceil(W / size_m))
    O = osm_load(short) or {}; out = []
    for j in range(ny):
        for i in range(nx):
            clat = n + 40 / 110540 - (j + 0.5) * (n - s + 80 / 110540) / ny
            clon = w - 40 / (111320 * math.cos(math.radians(lat0))) + (i + 0.5) * (e - w + 80 / (111320 * math.cos(math.radians(lat0)))) / nx
            half = max(H / ny, W / nx) / 2 + 30
            P = Patch(clat, clon, half, 18)
            sc = px / P.W; img = cv2.resize(P.img, (px, px), interpolation=cv2.INTER_AREA)
            _overlay(P, img, O, sc)
            for k in range(100, px, 100):
                cv2.line(img, (k, 0), (k, px), (255, 255, 0), 1); cv2.line(img, (0, k), (px, k), (255, 255, 0), 1)
                cv2.putText(img, str(k), (k + 2, 16), FONT, 0.45, (255, 255, 0), 1); cv2.putText(img, str(k), (2, k - 3), FONT, 0.45, (255, 255, 0), 1)
            name = f"{short}_{j}{i}"
            cv2.imwrite(os.path.join(outdir, name + ".jpg"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
            json.dump({"z": 18, "x0": P.x0, "y0": P.y0, "W": P.W, "px": px, "m_per_px": P.mpp / sc}, open(os.path.join(outdir, name + ".json"), "w"))
            out.append(name)
    print(f"{short}：{ny}×{nx} 塊，每塊約 {max(H / ny, W / nx):.0f} 公尺見方 →", ", ".join(out))


def to_ll(meta, x, y):
    from aerial import xy_ll
    m = json.load(open(meta)); sc = m["px"] / m["W"]
    return xy_ll(x / sc + m["x0"], y / sc + m["y0"], m["z"])


def show(short, out):
    place = web.load_place(short); card = web.load_card(short)
    s, w, n, e = bbox(short); lat0, lon0 = (s + n) / 2, (w + e) / 2
    half = max((n - s) * 110540, (e - w) * 111320 * math.cos(math.radians(lat0))) / 2 + 60
    P = Patch(lat0, lon0, half, 18); px = 1400; sc = px / P.W
    img = cv2.resize(P.img, (px, px), interpolation=cv2.INTER_AREA)
    cy = {(h["nine"], h["n"]): h for h in (card or {}).get("holes", [])}
    nm = {}
    for (nine, k), d in sorted(place.items()):
        if "tee" not in d or "pin" not in d: continue
        a = P.px(*d["tee"]); b = P.px(*d["pin"])
        A = (int(a[0] * sc), int(a[1] * sc)); B = (int(b[0] * sc), int(b[1] * sc))
        Q = [A] + [(int(P.px(*v)[0] * sc), int(P.px(*v)[1] * sc)) for v in d.get("via", [])] + [B]
        for u, w in zip(Q, Q[1:]): cv2.line(img, u, w, (255, 255, 255), 2)
        cv2.circle(img, A, 6, (255, 255, 255), -1); cv2.circle(img, B, 6, (255, 40, 40), -1)
        cv2.putText(img, f"{NINE.get(nine, nine)}{k}", (A[0] + 6, A[1] + 6), FONT, 0.7, (0, 0, 0), 4); cv2.putText(img, f"{NINE.get(nine, nine)}{k}", (A[0] + 6, A[1] + 6), FONT, 0.7, (255, 255, 0), 2)
        from common import polyline_len
        L = polyline_len([d["tee"]] + d.get("via", []) + [d["pin"]]) / YD
        c = next((h for kk, h in cy.items() if kk[1] == k and (kk[0] == nine or not kk[0] or not nine)), None)
        ys = c["yd"] if c else {}
        ok = (0.9 * min(ys.values()) <= L <= 1.1 * max(ys.values())) if ys else None
        print(f"{nine}{k:>2}  直線 {L:4.0f} 碼  計分卡 {min(ys.values()) if ys else '-'}–{max(ys.values()) if ys else '-'}  {'OK' if ok else '不合' if ok is False else ''}")
    cv2.imwrite(out, cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "tiles": tiles(a[1], a[2])
    elif a[0] == "ll":
        for t in a[2:]:
            x, y = (float(v) for v in t.split(",")); la, lo = to_ll(a[1], x, y); print(f"{la:.7f},{lo:.7f}")
    elif a[0] == "show": show(a[1], a[2])
