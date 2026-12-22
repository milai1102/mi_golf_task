"""course_model 共用：找資料夾、經緯度和公尺的換算、多邊形小工具。

資料夾：程式在 git worktree 裡跑時，沒進版控的資料（data/aerial_local、data/course_maps…）只在主要的工作副本裡，
所以 DATA 先看環境變數 MI_DATA_ROOT，再看這個 repo 自己有沒有 data/aerial_local，最後退回 git 主副本。
簡圖（data/course_model/）進版控，一律寫在這個 repo 自己裡面（MI_MODEL_OUT 可以改）。
"""
import json, math, os, subprocess

CODE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _data_root():
    if os.environ.get("MI_DATA_ROOT"): return os.environ["MI_DATA_ROOT"]
    if os.path.isdir(os.path.join(CODE, "data/aerial_local")): return CODE
    try:
        g = subprocess.run(["git", "-C", CODE, "rev-parse", "--git-common-dir"], capture_output=True, text=True).stdout.strip()
        main = os.path.dirname(os.path.abspath(os.path.join(CODE, g)))
        if os.path.isdir(os.path.join(main, "data")): return main
    except Exception: pass
    return CODE


DATA = _data_root()
OUT = os.environ.get("MI_MODEL_OUT") or os.path.join(CODE, "data/course_model")      # 簡圖本身進版控：寫在這個 repo 裡
TW_CSV = os.path.join(CODE, "data/tw_courses.csv")                                    # 球場清單（簡稱、全名、縣市、洞數、名稱對照）
AER = os.path.join(DATA, "data/aerial_local")
YD = 0.9144
MLAT = 110540.0


def mlon(lat): return 111320.0 * math.cos(math.radians(lat))


def report():
    """reports/caddie.html 裡的 REPORT（桿弟現在用的資料）。"""
    s = open(os.path.join(DATA, "reports/caddie.html"), encoding="utf-8").read()
    i = s.index("const REPORT = ") + len("const REPORT = ")
    return json.JSONDecoder().raw_decode(s[i:])[0]


class Local:
    """以某一點為原點的平面座標（公尺，x 朝東、y 朝北）。"""
    def __init__(self, lat0, lon0): self.lat0, self.lon0, self.kx = lat0, lon0, mlon(lat0)
    def xy(self, lat, lon): return ((lon - self.lon0) * self.kx, (lat - self.lat0) * MLAT)
    def ll(self, x, y): return (self.lat0 + y / MLAT, self.lon0 + x / self.kx)


def dist_m(a, b):
    return math.hypot((a[1] - b[1]) * mlon((a[0] + b[0]) / 2), (a[0] - b[0]) * MLAT)


def px_of(ll, lat, lon):
    """桿弟的仿射 ll=[lat0,lon0,a,b,c,d,e,f]：經緯度 → 球洞圖像素。"""
    return (ll[2] * (lon - ll[1]) + ll[3] * (lat - ll[0]) + ll[4], ll[5] * (lon - ll[1]) + ll[6] * (lat - ll[0]) + ll[7])


def ll_of(ll, x, y):
    """像素 → 經緯度（仿射的反函數）。"""
    a, b, c, d, e, f = ll[2:]
    det = a * e - b * d; x, y = x - c, y - f
    return (ll[0] + (-d * x + a * y) / det, ll[1] + (e * x - b * y) / det)


def inside(p, poly):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
    return c


def area(poly):
    return abs(sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))) / 2


def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def polyline_len(pts):
    return sum(dist_m(a, b) for a, b in zip(pts, pts[1:]))
