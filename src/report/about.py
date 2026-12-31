"""設定頁（about.html）和裡面「關於作者」的自我介紹。內容在 data/about.json（沒有這個檔就沒有「關於作者」那一列；這一頁一律產生）；照片放 reports/about/。
email 不直接寫進網頁：反轉後再 base64，瀏覽器裡才解回來（擋最基本的爬蟲，about.js 的 abMail）。"""
import base64, json, os
from .common import ROOT

_F = os.path.join(ROOT, "data", "about.json")
ABOUT = json.load(open(_F, encoding="utf-8")) if os.path.exists(_F) else None
ABOUT_ON = bool(ABOUT)

def section_about(con):
    d = dict(ABOUT or {})
    m = d.pop("email", "")
    if m: d["m"] = base64.b64encode(m[::-1].encode("utf-8")).decode("ascii")
    return {"id": "about", "title": "設定", "note": "", "kind": "about", "data": d, "table": {"head": [], "rows": []}}

def section_bag(con):
    """「我的球袋」（bag.html）：每支桿在不在袋子裡、平常距離、從哪裡打到哪裡。內容全在瀏覽器裡畫（src/web/bag/bag.js），資料存在這台裝置的 mi-caddie-ref；預設值在 REPORT.bag。"""
    return {"id": "bag", "title": "我的球袋", "note": "", "kind": "bag", "data": {}, "table": {"head": [], "rows": []}}
