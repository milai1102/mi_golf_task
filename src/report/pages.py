"""每一頁放哪些區塊、導覽列的簡稱、空拍照片索引。"""
from .roundlist import *

# 主頁：6 個區塊
MAIN = [section_roundlist]                                      # 場次：最近打得怎麼樣（卡片）
DATA = [section_club_distance,                                  # 數據：每支桿可以期待什麼？（使用者指定排第一）
        section_score_trend, section_handicap,                  # 我有沒有進步？
        section_score_pair,                                     # 桿數丟在哪裡？
        section_putt_count]                                     # 推桿：一推、兩推、三推各幾洞（切球併入球桿距離圖）
# 第二頁：重複、結論已確定、或樣本太少的圖
MORE = [section_putt_holes, section_club_recent, stacked(section_seq_cost), with_trend(section_mishit_trend, " 個百分點"), section_mishit_club, section_seq_club, section_seq_chain, section_chip, section_chip_once,
        section_score_par,
        make_length_section(3, "三桿洞", [(0, 120), (120, 150), (150, 180), (180, 999)]),
        make_length_section(4, "四桿洞", [(0, 300), (300, 330), (330, 360), (360, 400), (400, 999)]),
        make_length_section(5, "五桿洞", [(0, 430), (430, 470), (470, 510), (510, 999)]),
        section_blowup, plain_trend(section_putt_trend, " 推"), plain_trend(section_putt_share, " 個百分點"),
        section_putt_par, section_putt_approach, section_putt_course]


NAV_SHORT = {"rounds": "場次總表", "score-trend": "總桿", "handicap": "差點", "club-distance": "擊球距離", "score-par": "洞型", "putt-count": "推桿", "courses": "打過的球場", "plan": "訓練計劃", "caddie": "桿弟",
             "putt-holes": "每月推桿", "club-recent": "球桿比較", "seq-cost": "失誤代價", "mishit-trend": "打壞比例", "mishit-club": "各桿打壞", "seq-club": "各桿成敗", "seq-chain": "連續失誤",
             "chip": "切球", "chip-once": "切一次上果嶺", "score-par-dist": "洞型分布", "length-par3": "三桿洞洞長", "length-par4": "四桿洞洞長", "length-par5": "五桿洞洞長", "blowup": "爆桿",
             "putt-trend": "推桿趨勢", "putt-share": "推桿佔比", "putt-par": "洞型推桿", "putt-approach": "上果嶺距離", "putt-course": "球場推桿"}

_pp = __import__("pathlib").Path(ROOT) / "data" / "photos" / "index.json"
PHOTOS = json.loads(_pp.read_text()) if _pp and _pp.exists() else {}
