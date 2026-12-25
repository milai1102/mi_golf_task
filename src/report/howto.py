"""「使用說明」（reports/howto.html）：給一般球友的使用說明，一張卡片一個功能，左右滑。
文字只在這個檔改（使用者 2026-12-16）：每張卡片＝標題＋一句話＋三個短步驟＋一張手機截圖（2026-12-21 使用者：文字太多了；痛點、亮點、小提示都可以不寫）。
截圖在 reports/howto/（淺色 *.jpg、深色 *_d.jpg），畫面改了就跑 python3 scripts/howto_shots.py 重拍（檔名對得上 img）。
寫的每一句都要是現在的程式做得到的；關掉的功能（目標距離、1×／0.7× 切換）不寫。"""
import os
from .common import SITE_TITLE, ROOT, CFG

COVER = {
    "title": SITE_TITLE,
    "line": "記成績、幫你選桿、錄揮桿自動剪好。",
    "points": ["不用下載、不用註冊", "資料只在你的手機", "完全開源、免費"],
}

CARDS = [
    {"key": "swing", "tag": "影片", "img": "howto/swing.jpg",
     "head": "錄一整段，每一桿自動剪好",
     "solve": "按停止就切好每一桿；看得清楚的球畫出軌跡、估距離。",
     "steps": ["「開相機錄」，按錄影鍵", "點左下角縮圖看每一桿", "「檔案」→「揮桿＋軌跡」"],
     "tip": "用腳架架著錄，距離比較準；手拿著會晃，差得比較多。"},
    {"key": "caddie", "tag": "桿弟", "img": "howto/caddie.jpg",
     "head": "打完按「＋」，按確認就記好",
     "solve": "位置用 GPS 記，球桿先選好；照你的距離避開水和沙坑排路線。",
     "steps": ["點「桿弟」→「上場記錄」", "打完一桿按「＋」→「確認」", "一洞打完按「記錄成績」"]},
    {"key": "action", "tag": "動作按鈕", "img": "howto/action.jpg",
     "head": "長按一下，直接打開桿弟",
     "solve": "捷徑選「打開 URL」，網址填 webapp:// 加桿弟網址。",
     "steps": ["先把網站加入主畫面", "「捷徑」App 新增這個捷徑", "設定 →「動作按鈕」選它"],
     "tip": "iPhone 15 Pro 以後才有動作按鈕。"},
    {"key": "preview", "tag": "規劃", "img": "howto/preview.jpg",
     "head": "出發前，在家把整場走一遍",
     "solve": "照你自己的球桿距離，每一洞的路線都排好了；全台 58 座都有圖。",
     "steps": ["點「桿弟」→「規劃球場」", "按「下一洞」一洞一洞看", "不照建議？壓住落點拖走"]},
    {"key": "sched", "tag": "行事曆", "img": "howto/sched.jpg",
     "head": "排好日期，當天點一下就上場",
     "solve": "規劃時選哪一天去打，成績頁就出現「即將上場」。",
     "steps": ["「桿弟」→「規劃球場」選球場", "「選日期」點那一天 →「確認」", "到「成績」看「即將上場」"]},
    {"key": "fix", "tag": "補登", "img": "howto/fix.jpg",
     "head": "事後補登，任何一場都能改",
     "solve": "忘了記就補登那一天；以前的任何一場，打開按「修改」。",
     "steps": ["「桿弟」→「補登成績」選球場", "點打球那天，按「確認」", "選打哪兩區，一洞一洞記"]},
    {"key": "rounds", "tag": "成績", "img": "howto/rounds.jpg",
     "head": "點開一場，看這場壞在哪裡",
     "solve": "「回顧」列出打壞、切不上、三推、罰桿，和平常比。",
     "steps": ["「成績 → 場次」點一場", "看「回顧｜明細｜開球」", "點洞號，到桿弟看那一洞"],
     "tip": "還沒有成績？先按「用作者的資料當範例」。"},
    {"key": "stats", "tag": "統計", "img": "howto/stats.jpg",
     "head": "看自己的進步，收集全台球場",
     "solve": "每支桿打多遠、總桿趨勢、桿數丟在哪；還有球場制霸地圖。",
     "steps": ["到「成績」點「統計」", "點「球場」看地圖和徽章", "地圖上點一座球場"]},
    {"key": "clubs", "tag": "我的球袋", "img": "howto/clubs.jpg",
     "head": "沒有紀錄，也能馬上用",
     "solve": "內建一般球友的距離；改成你的碼數，建議就跟著你。",
     "steps": ["「關於」→「我的球袋」", "點一支桿，「−／＋」調碼數", "不用的桿關掉開關"]},
    {"key": "backup", "tag": "備份", "img": "howto/backup.jpg",
     "head": "資料在你手上，一鍵備份",
     "solve": "紀錄只存在這支手機；匯出一個檔，換手機再匯入。",
     "steps": ["「關於」→「資料與備份」", "按「匯出備份」存到檔案", "新手機按「匯入備份」"],
     "tip": "影片不在備份裡，要留的請存到相簿。"},
]

FAQ = [
    ["錄到一半網頁跳掉了？", "重新打開「影片」，那一段會自己放回暫存區。"],
    ["為什麼有一桿沒有軌跡？", "球被擋住、太暗或出畫面，看不清楚就不畫。"],
    ["記錯一桿怎麼改？", "點那一桿的圈改球桿，拖圈改位置。"],
    ["從第 10 洞開打？", "點右上角「OUT▾」改成 IN，後九自動變 OUT。"],
    ["前九打完才決定後九？", "後九要打哪一區，到時點右上角「後九？」選；隨時可以改。"],
    ["怎麼放到主畫面當 App？", "iPhone：Safari「分享 → 加入主畫面」。Android：Chrome 選單「加到主畫面」。"],
]

def section_howto(con):
    for c in CARDS:                                 # 深色模式用深色的截圖（howto_shots.py 另外拍 *_d.jpg；沒有就用淺色的）
        d = c["img"].replace(".jpg", "_d.jpg")
        if os.path.exists(os.path.join(ROOT, "reports", d)): c["img_d"] = d
    return {"id": "howto", "title": "使用說明", "note": "", "kind": "howto",
            "data": {"vids": sorted(CFG.get("intro_videos") or [], key=lambda v: v.get("group") != "使用說明"), "cover": COVER, "cards": CARDS, "faq": FAQ}, "table": {"head": [], "rows": []}}
