"""全台的 OSM 高爾夫圖徵：分四區各查一次 Overpass（含幾何），再照球場外框切成每座一份 data/course_model/_osm/<簡稱>.json，
並寫一張盤點表 data/course_model/_osm/survey.json（每座有幾條有洞號的路線、旗桿、果嶺…）。

球場清單：scripts/course_model/tw_courses.csv（維基百科〈台灣高爾夫球場列表〉營業中 57 座，2026-11-16 版）；
OSM 的 leisure=golf_course 用名稱對（csv 的 match 欄，正規表示式）。
禮貌：一共四次查詢、每次之間等 15 秒、失敗退避重試；通用 User-Agent，不帶個人資料。
資料 © OpenStreetMap contributors，ODbL 1.0。

用法：python3 scripts/course_model/osm_region.py [--refetch]
"""
import csv, json, math, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT

URL = os.environ.get("OVERPASS_URL", "https://overpass-api.de/api/interpreter")      # 主站忙（502）時可以換公開的鏡像站
UA = "golf-map-research/1.0"
REGIONS = {"north": (24.40, 120.80, 25.35, 122.05), "central": (23.40, 120.10, 24.40, 121.40),
           "south": (21.85, 120.00, 23.40, 120.95), "east": (22.70, 121.20, 24.40, 121.75)}
HERE = os.path.dirname(os.path.abspath(__file__))
WAITS = [int(x) for x in os.environ.get("OVERPASS_WAITS", "30,60,120,0").split(",")]      # 失敗後每次等幾秒（最後一個 0＝放棄）


def q(bb):
    b = "(%s,%s,%s,%s)" % bb
    return (f'[out:json][timeout:240];(way["leisure"="golf_course"]{b};relation["leisure"="golf_course"]{b};)->.gc;'
            f'.gc map_to_area->.a;(nwr["golf"](area.a);way["natural"="water"](area.a);relation["natural"="water"](area.a);'
            f'way["water"](area.a);way["landuse"="forest"](area.a);way["natural"="wood"](area.a););out geom;.gc out geom;')


def fetch_region(name, bb, force):
    fp = os.path.join(OUT, "_osm", f"region_{name}.json")
    if os.path.exists(fp) and not force: return json.load(open(fp, encoding="utf-8")), False
    data = urllib.parse.urlencode({"data": q(bb)}).encode()
    for wait in WAITS:
        try:
            body = urllib.request.urlopen(urllib.request.Request(URL, data=data, headers={"User-Agent": UA}), timeout=300).read()
            d = json.loads(body); d["_fetched"] = time.strftime("%Y-%m-%d %H:%M")
            json.dump(d, open(fp, "w"), ensure_ascii=False); return d, True
        except Exception as ex:
            if not wait: raise
            print("  retry", name, ex, flush=True); time.sleep(wait)


def bounds(e):
    if "bounds" in e: b = e["bounds"]; return (b["minlat"], b["minlon"], b["maxlat"], b["maxlon"])
    if "lat" in e: return (e["lat"], e["lon"], e["lat"], e["lon"])
    pts = [p for p in e.get("geometry") or [] if p] + [p for m in e.get("members", []) for p in (m.get("geometry") or []) if p]
    if not pts: return None
    return (min(p["lat"] for p in pts), min(p["lon"] for p in pts), max(p["lat"] for p in pts), max(p["lon"] for p in pts))


def main():
    os.makedirs(os.path.join(OUT, "_osm"), exist_ok=True)
    force = "--refetch" in sys.argv
    E = {}
    missing = []
    for i, (n, bb) in enumerate(REGIONS.items()):
        try: d, net = fetch_region(n, bb, force)
        except Exception as ex:
            print(n, "抓不到（Overpass 忙），這一區先跳過：", ex, flush=True); missing.append(n); continue
        print(n, len(d["elements"]), "elements", flush=True)
        for e in d["elements"]: E[(e["type"], e["id"])] = e
        if net and i < len(REGIONS) - 1: time.sleep(15)
    E = list(E.values())
    gcs = [e for e in E if (e.get("tags") or {}).get("leisure") == "golf_course"]
    rows = list(csv.DictReader(open(os.path.join(HERE, "tw_courses.csv"), encoding="utf-8")))
    survey = {}
    for r in rows:
        rx = re.compile(r["match"])
        mine = [g for g in gcs if rx.search((g.get("tags") or {}).get("name", "") + " " + (g.get("tags") or {}).get("name:zh", "") + " " + (g.get("tags") or {}).get("name:en", ""))
                and "練習" not in (g.get("tags") or {}).get("name", "")]
        if not mine: survey[r["short"]] = {"osm": None, "region_missing": missing}; continue
        bs = [bounds(g) for g in mine]; bs = [b for b in bs if b]
        if bs and (max(b[2] for b in bs) - min(b[0] for b in bs) > 0.06 or max(b[3] for b in bs) - min(b[1] for b in bs) > 0.06):
            big = max(bs, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])); c = ((big[0] + big[2]) / 2, (big[1] + big[3]) / 2)     # 同名的好幾處：取最大的那一塊和它旁邊的
            keep = [(g, b) for g, b in zip(mine, bs) if abs((b[0] + b[2]) / 2 - c[0]) < 0.02 and abs((b[1] + b[3]) / 2 - c[1]) < 0.02]
            mine = [g for g, _ in keep]; bs = [b for _, b in keep]
        s, w, n_, e_ = min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)
        pad = 0.0006; box = (s - pad, w - pad, n_ + pad, e_ + pad)
        if (box[2] - box[0]) > 0.06 or (box[3] - box[1]) > 0.06:
            survey[r["short"]] = {"osm": [f"{g['type']}/{g['id']}" for g in mine], "warn": "名稱對到好幾個相隔很遠的範圍，沒有切"}; continue
        sel = []
        for e in E:
            b = bounds(e)
            if not b: continue
            cy, cx = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if box[0] <= cy <= box[2] and box[1] <= cx <= box[3]: sel.append(e)
        json.dump({"elements": sel, "_bbox_swne": list(box), "_from": "osm_region.py"}, open(os.path.join(OUT, "_osm", f"{r['short']}.json"), "w"), ensure_ascii=False)
        tg = lambda e: (e.get("tags") or {})
        refs = {tg(e).get("ref") for e in sel if tg(e).get("golf") == "hole" and tg(e).get("ref")}
        cnt = lambda k: sum(1 for e in sel if tg(e).get("golf") == k)
        survey[r["short"]] = {"osm": [f"{g['type']}/{g['id']}" for g in mine], "names": sorted({tg(g).get("name", "") for g in mine}), "bbox": list(box),
                              "holes_nominal": int(r["holes"]), "hole_routes": cnt("hole"), "hole_refs": len(refs), "pins": cnt("pin"), "greens": cnt("green"),
                              "bunkers": cnt("bunker"), "tees": cnt("tee"), "fairways": cnt("fairway"),
                              "water": sum(1 for e in sel if tg(e).get("golf") in ("water_hazard", "lateral_water_hazard") or tg(e).get("natural") == "water")}
    json.dump(survey, open(os.path.join(OUT, "_osm", "survey.json"), "w"), ensure_ascii=False, indent=1)
    for k, v in survey.items(): print(k, {kk: vv for kk, vv in v.items() if kk not in ("bbox", "osm")})


if __name__ == "__main__":
    main()
