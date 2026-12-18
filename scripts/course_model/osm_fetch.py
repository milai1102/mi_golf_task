"""向 OpenStreetMap Overpass 要每座球場範圍內的高爾夫圖徵（含幾何），存在 data/course_model/_osm/<簡稱>.json。

範圍用 data/aerial_local/<簡稱>/info.json 的 bbox_swne。已經有的檔不重抓（--force 才重抓）。
禮貌：一次一座、每座之間等 6 秒、失敗退避重試；User-Agent 是通用名稱，不帶個人資料。
資料是 © OpenStreetMap contributors，ODbL 1.0。

用法：python3 scripts/course_model/osm_fetch.py 楊梅 揮皇 …（不給就抓 aerial_local 裡 played＋north 有 OSM 路線的）
"""
import json, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AER, OUT

URL = os.environ.get("OVERPASS_URL", "https://overpass-api.de/api/interpreter")      # 主站忙（502）時可以換公開的鏡像站
UA = "golf-map-research/1.0"


def query(bb):
    s, w, n, e = bb; b = f"({s},{w},{n},{e})"
    return (f'[out:json][timeout:90];(nwr["golf"]{b};nwr["natural"="water"]{b};way["water"]{b};'
            f'nwr["leisure"="golf_course"]{b};way["natural"="wood"]{b};way["landuse"="forest"]{b};);out geom;')


def fetch(short, force=False):
    os.makedirs(os.path.join(OUT, "_osm"), exist_ok=True)
    fp = os.path.join(OUT, "_osm", f"{short}.json")
    if os.path.exists(fp) and not force: return "cached"
    info = json.load(open(os.path.join(AER, short, "info.json"), encoding="utf-8"))
    data = urllib.parse.urlencode({"data": query(info["bbox_swne"])}).encode()
    for wait in (10, 30, 60, 0):
        try:
            req = urllib.request.Request(URL, data=data, headers={"User-Agent": UA})
            body = urllib.request.urlopen(req, timeout=120).read()
            d = json.loads(body); d["_fetched"] = time.strftime("%Y-%m-%d %H:%M"); d["_bbox_swne"] = info["bbox_swne"]
            json.dump(d, open(fp, "w"), ensure_ascii=False)
            return f"{len(d.get('elements', []))} elements"
        except Exception as ex:
            if not wait: return f"fail {ex}"
            print("  retry", short, ex, flush=True); time.sleep(wait)


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names:
        idx = json.load(open(os.path.join(AER, "index.json"), encoding="utf-8"))
        names = [k for k, v in idx.items() if v["kind"] == "played" or k in ("揮皇", "大溪", "美麗華", "北投國華", "東方", "臺灣", "新竹")]
    for i, n in enumerate(names):
        r = fetch(n, "--force" in sys.argv); print(n, r, flush=True)
        if r != "cached" and i < len(names) - 1: time.sleep(6)


if __name__ == "__main__":
    main()
