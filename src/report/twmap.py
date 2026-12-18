"""選球場和「打過的球場」共用的台灣底圖：自己畫的縣市界（Natural Earth 1:10m 一級行政區，公有領域，data/geo/ne_tw_admin1.geojson，不含金門、連江），
投影成公里的平面座標（北朝上），寫進網頁的 REPORT.tw（只有用到地圖的頁：桿弟、成績的球場）。離線可用，不載入任何外部圖磚。
也給球場索引（coursedata.course_index）算每座球場的縣市、四大區域（國發會：北部＝北北基桃竹宜、中部＝苗中彰投雲、南部＝嘉南高屏澎、東部＝花東）。"""
import json, os
from .common import ROOT

GEOJSON = os.path.join(ROOT, "data/geo/ne_tw_admin1.geojson")
LON0, LAT0, KX, KY = 119.25, 25.45, 101.9, 110.57          # 等距投影，單位＝公里（x 向東、y 向南；緯度 23.7° 的 cos）
ZH = {"Taipei City": "台北市", "New Taipei City": "新北市", "Keelung City": "基隆市", "Taoyuan": "桃園市", "Hsinchu": "新竹縣", "Hsinchu City": "新竹市",
      "Miaoli": "苗栗縣", "Taichung City": "台中市", "Changhua": "彰化縣", "Nantou": "南投縣", "Yunlin": "雲林縣", "Chiayi": "嘉義縣", "Chiayi City": "嘉義市",
      "Tainan City": "台南市", "Kaohsiung City": "高雄市", "Pingtung": "屏東縣", "Penghu": "澎湖縣", "Yilan": "宜蘭縣", "Hualien": "花蓮縣", "Taitung": "台東縣"}
REG = {"北部": ["台北市", "新北市", "基隆市", "桃園市", "新竹市", "新竹縣", "宜蘭縣"], "中部": ["苗栗縣", "台中市", "彰化縣", "南投縣", "雲林縣"],
       "南部": ["嘉義市", "嘉義縣", "台南市", "高雄市", "屏東縣", "澎湖縣"], "東部": ["花蓮縣", "台東縣"]}
_C = None


def xy(lat, lon): return round((lon - LON0) * KX, 1), round((LAT0 - lat) * KY, 1)
def _inside(pt, ring):
    x, y = pt; c = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def _load():
    global _C
    if _C: return _C
    G = json.load(open(GEOJSON, encoding="utf-8")); out = []
    for f in G["features"]:
        nm = ZH[f["properties"]["name"]]; g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        d, rings, best = [], [], None
        for P in polys:
            for k, ring in enumerate(P):
                pts = [xy(p[1], p[0]) for p in ring]
                if k == 0: rings.append(ring)
                d.append("M" + "L".join(f"{a:g},{b:g}" for a, b in pts[:-1]) + "Z")
            o = P[0]; area = abs(sum(o[i][0] * o[i - 1][1] - o[i - 1][0] * o[i][1] for i in range(len(o)))) / 2
            if not best or area > best[0]: best = (area, o)
        o = best[1]; c = xy(sum(p[1] for p in o) / len(o), sum(p[0] for p in o) / len(o))
        out.append({"n": nm, "d": "".join(d), "c": list(c), "rg": next(r for r, v in REG.items() if nm in v), "_r": rings})
    _C = out; return out


def basemap():
    """REPORT.tw：{c: [{n 縣市, d SVG 路徑, c 標籤位置, rg 四大區域}], reg: {區域: [縣市]}}"""
    return {"c": [{k: v for k, v in c.items() if k != "_r"} for c in _load()], "reg": REG}


def county_of(lat, lon):
    for c in _load():
        if any(_inside((lon, lat), r) for r in c["_r"]): return c["n"]
    return ""


def zone_of(county):
    return next((r for r, v in REG.items() if county in v), "")
