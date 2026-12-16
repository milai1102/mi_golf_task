"""關於頁：網站作者的自我介紹。內容在 data/about.json（沒有這個檔就只有最下面的「資料與備份」卡片；這一頁一律產生）；照片放 reports/about/。
email 不直接寫進網頁：反轉後再 base64，瀏覽器裡才解回來（擋最基本的爬蟲，about.js 的 unmail）。"""
import base64, json, os
from .common import ROOT

_F = os.path.join(ROOT, "data", "about.json")
ABOUT = json.load(open(_F, encoding="utf-8")) if os.path.exists(_F) else None
ABOUT_ON = bool(ABOUT)

def section_about(con):
    d = dict(ABOUT or {})
    m = d.pop("email", "")
    if m: d["m"] = base64.b64encode(m[::-1].encode("utf-8")).decode("ascii")
    return {"id": "about", "title": "關於", "note": "", "kind": "about", "data": d, "table": {"head": [], "rows": []}}
