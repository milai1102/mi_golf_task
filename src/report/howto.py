"""「使用說明」（reports/howto.html）：給一般球友的使用說明，一頁由上往下：一支影片 → 一場球分五步（點了原地展開）→ 常見問題 → 其他影片。
文字只在這個檔改（使用者 2026-12-16）：每一步＝標題＋三個短步驟＋一張截圖（2026-12-21 使用者：文字太多了）。
只有五步，照一場球的先後（使用者 2026-12-26：必須是真的有用到的東西，不是列了一堆很安全的列上去）；偶爾才用到的放常見問題，不要再加步。
截圖在 reports/howto/（淺色 *.jpg、深色 *_d.jpg），畫面改了就跑 python3 scripts/howto_shots.py 重拍（檔名對得上 img）；錄揮桿那一張是「手機怎麼架」的示意圖（python3 scripts/setup_svg.py 畫的，影片頁第一次開相機也用）。
寫的每一句都要是現在的程式做得到的。"""
import os
from .common import SITE_TITLE, ROOT, CFG

COVER = {"title": SITE_TITLE, "line": "記成績、幫你選桿、錄揮桿自動剪好。", "points": ["不用下載、不用註冊", "資料只在你的手機", "完全開源、免費"]}   # 電腦版介紹頁（pc.py）用

STEPS = [
    {"key": "clubs", "tag": "第一次", "img": "howto/clubs.jpg", "head": "放到主畫面，設好球桿",
     "steps": ["Safari 按「分享」→「加入主畫面」", "「關於」→「我的球袋」", "點一支桿，調成你的碼數"],
     "tip": "Android 用 Chrome 選單的「加到主畫面」。"},
    {"key": "preview", "tag": "出發前", "img": "howto/preview.jpg", "head": "在家先把球場走一遍",
     "steps": ["「桿弟」→「規劃球場」", "按「下一洞」，看每一洞怎麼打", "想換打法，壓住落點拖走"]},
    {"key": "caddie", "tag": "上場", "img": "howto/caddie.jpg", "head": "打完一桿，按一下「＋」",
     "steps": ["「桿弟」→「上場記錄」", "打完按「＋」，球桿對了就「確認」", "一洞打完按「記錄成績」"]},
    {"key": "swing", "tag": "錄揮桿", "img": "howto/setup.svg", "head": "錄一整段，自動剪好每一桿",
     "steps": ["照圖用腳架架好", "桿弟左下角「錄影」，直接開相機", "錄完點縮圖看，「檔案」存到相簿"],
     "tip": "手拿會晃，算出來的距離不準。"},
    {"key": "rounds", "tag": "打完後", "img": "howto/rounds.jpg", "head": "看這一場壞在哪裡",
     "steps": ["「成績」點那一場", "看打壞、切不上、三推、罰桿", "點洞號，看那一洞怎麼打的"]},
]

FAQ = [
    ["記錯一桿怎麼改？", "點那一桿的圈改球桿，拖圈改位置。"],
    ["忘了記，事後能補嗎？", "「桿弟」→「補登成績」，選球場和那一天。"],
    ["前九打完才決定後九？", "到時點右上角的「？」選，隨時可以改。"],
    ["遇到臨時果嶺？", "上果嶺按「＋」選「果嶺」，記成績時填第一推幾步，旗桿會自己換到當天的位置。"],
    ["為什麼有一桿沒有軌跡？", "球被擋住、太暗或出畫面，看不清楚就不畫。"],
    ["錄到一半網頁跳掉了？", "重新打開「影片」，那一段會自己放回暫存區。"],
    ["換手機，資料怎麼帶走？", "「關於」→「匯出備份」，新手機按「匯入備份」。影片不在備份裡，要留的先存到相簿。"],
    ["不開 App，長按就打開桿弟？", "iPhone 15 Pro 以後的「動作按鈕」：在「捷徑」新增「打開 URL」，網址填 webapp:// 加桿弟的網址，再到「設定」→「動作按鈕」選它。"],
]

def section_howto(con):
    for c in STEPS:                                 # 深色模式用深色的截圖（howto_shots.py 另外拍 *_d.jpg；沒有就用淺色的）
        d = c["img"].replace(".jpg", "_d.jpg")
        if os.path.exists(os.path.join(ROOT, "reports", d)): c["img_d"] = d
    return {"id": "howto", "title": "使用說明", "note": "", "kind": "howto",
            "data": {"vids": sorted(CFG.get("intro_videos") or [], key=lambda v: v.get("group") != "使用說明"), "steps": STEPS, "faq": FAQ}, "table": {"head": [], "rows": []}}
