"""揮桿頁：從手機選影片，找出每一次完整的揮桿，一桿一桿回看。全部在瀏覽器裡運算（src/web/swing.js），這裡只提供設定。"""
from .common import CFG

SWING_ON = bool(CFG.get("swing_page", True))          # data/config.json 的 swing_page：false 就不產生這一頁
SWING_MODEL = CFG.get("swing_model", "pose_landmarker_lite.task")   # reports/vendor/mediapipe/ 裡的姿勢模型；準度不夠可以換 pose_landmarker_full.task（比較慢）

def section_swing(con):
    return {"id": "swing", "title": "揮桿", "note": "", "kind": "swing", "data": {"model": SWING_MODEL, "cfg": CFG.get("swing_cfg", {})}, "table": {"head": [], "rows": []}}
