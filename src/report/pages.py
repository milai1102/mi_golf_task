"""每一頁放哪些區塊、導覽列的簡稱、空拍照片索引。"""
from .roundlist import *

MAIN = [section_roundlist]                                      # 場次：最近打得怎麼樣（卡片）
# 數據：只留三張（使用者 2026-12-19：以前做的表格和圖多是自己參考的，全部砍掉，只留比較重要的；差點、推桿、「更多分析」整頁拿掉）
DATA = [section_club_distance,                                  # 每支桿可以期待什麼？（使用者指定排第一）
        section_score_trend,                                    # 我有沒有進步？
        section_hcp_trend,                                      # 扣掉球場難易之後，有沒有進步？
        section_score_pair]                                     # 桿數丟在哪裡？


NAV_SHORT = {"rounds": "場次總表", "score-trend": "總桿", "hcp-trend": "差點", "club-distance": "擊球距離", "score-par": "洞型", "courses": "打過的球場", "plan": "訓練計劃", "caddie": "桿弟"}

_pp = __import__("pathlib").Path(ROOT) / "data" / "photos" / "index.json"
PHOTOS = json.loads(_pp.read_text()) if _pp and _pp.exists() else {}
