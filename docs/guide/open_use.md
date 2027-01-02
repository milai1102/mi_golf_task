# 讓一般球友用自己的資料

第一批使用者是**一般球友**：不會寫程式、只會打開網址。這份寫現在怎麼做、為什麼，和還沒做的。現行規則在 [rules_site.md](rules_site.md) 第 10 節；當時怎麼決定的在 `docs/2026-12/` 的 `2026-12-16_桿弟紀錄進成績.md`、`2026-12-16_備份.md`、`2026-12-18_資料搬出公開網站.md`；2026-12-16 的第一版設計在這個檔的 git 歷史。

可行性標明來源：**【查到】** 有公開資料（來源在最後）、**【驗證過】** 在這個專案實際試過、**【推測】** 還沒有證據。

## 1. 現在做到的

| 球友要的 | 怎麼做 |
|---|---|
| 不用註冊、不用架站 | 大家用同一個 GitHub Pages 網站；網頁裡沒有任何人的成績，也沒有金鑰 |
| 桿弟照自己的距離 | 「設定 → 我的球袋」設每支桿的距離、穩定度、切球用哪幾支；沒設就用一般球友的預設；記到夠多（三支桿各 10 桿以上、3 場以上）而且沒改過球袋，就用自己紀錄的距離 |
| 看自己的成績 | 用桿弟記的每一場自動進「成績」，每一洞都記好就馬上列進來，沒記滿的隔天列進來 |
| 錄揮桿 | 全部在手機上算，不用任何資料 |
| 換手機 | 「設定 → 備份」匯出一個檔、在新手機匯入；影片要自己先存到相簿 |
| 還沒有成績時 | 三張圖卡「看範例｜記一場｜錄揮桿」；「看範例」讀作者公開的那一份，按「返回」回到自己的 |
| 給朋友用 | 「設定 → 分享給球友」的 QR code |

原則：

1. **資料只留在球友自己的手機**，不經過任何伺服器。
2. **來源的順序：自己設定的 ＞ 自己的紀錄 ＞ 系統預設。** 切換只換讀的來源，不刪資料；不用「恢復預設」這種聽起來會清資料的字。
3. **不用手錶。** 想匯入手錶資料的人，走「用 AI 助理架自己的網站」那條路（`AGENTS.md`）。

## 2. 怎麼算的

- 成績頁和桿弟的「依紀錄」都在瀏覽器裡算（`src/web/local.js`、`local_ui.js`、`local_geo.js`），從 Python 逐行翻譯，用作者的資料逐數字比（`tests/local_node.js`）【驗證過】。沒有用 Pyodide：不用下載十幾 MB 的環境。
- 桿弟的紀錄轉成場次：`src/web/myrounds.js`，和 `src/` 的 `ingest_caddie`、`site_round`、`merge_shots`、`build_db` 同一套定義（`tests/myrounds_node.js`）【驗證過】。
- 樣本少的時候：引擎先用一般球友的估計值（`src/report/caddie.py` 的 `GENERIC`），自己的場次到 10 場才換成自己的「還要幾桿」；統計的圖不夠場次就不出現。

## 3. 作者自己的資料：手機是正本

- 作者上場用桿弟記，打完「設定 → 備份 → 匯出備份」傳到伺服器，`python3 scripts/ingest_backup.py <備份檔> --dry-run` 看會改什麼，再拿掉 `--dry-run`：轉成 `data/raw/caddie/` → `src/update.py` → 重新匯出 `scripts/export_personal.py`（作者再匯入手機）和 `--public`（網站上「看範例」讀的 `reports/author_data.json`）。步驟在 `CLAUDE.md`「新增一場」。
- **每一洞各自取新的**，兩個地方都一樣：
  - 伺服器：手機上那一洞改的時間（`ed`，沒有就用記錄的時間）比伺服器的檔新才換；手機上沒改過、內容卻不一樣（伺服器上人工修正過）列成衝突、留伺服器的。
  - 手機的成績頁（`local.js` 的 `allRounds`、`mergeRound`）：桿弟那一洞有 `ed` 而且晚於匯入檔的匯出時間，才用桿弟那一洞。
- `ed` 是桿弟每次寫入時，那一洞的內容真的變了才蓋；只是打開、換洞不會蓋。

## 4. 資料會不會被手機清掉

- **Safari 7 天沒互動會清掉網站的資料** 【查到】；加到主畫面的網頁 App 不在這條規則裡 【查到】。所以使用說明第一步就是「加入主畫面」。
- 每一頁打開都要求 `navigator.storage.persist()`，結果記在 `mi-persist`；瀏覽器會不會答應沒有保證 【查到】。
- iPhone 上的 Chrome 照不照 7 天的規則，沒有查到明確說法 【推測：可能不照】。
- **一定要有備份檔**：格式 `{app: "mi-golf-backup", fmt: 1, site, ver, exported, reason, ua, keys}`，包 localStorage 全部 `mi-*` 鍵，排除 `MIBK.SKIP`；以後格式改了 `fmt` 加一，舊的要能讀。超過 7 天沒備份而且有新場次會提醒。影片、除錯紀錄不包（太大）。
- 匯出：iPhone 上【驗證過】（作者 2026-12-25、12-27 匯出的檔）。匯入：這兩份真的備份檔放進清空的 App，43、44 場的每一洞、每一桿、球袋、設定都回得來；再匯入一次不會變多、匯入舊的不會蓋掉新的【驗證過，2026-12-29，用電腦的 Chrome】。**只剩 iPhone 上從「檔案」選不選得到 `.json`【還沒驗證】**。
- 桿弟自己只留 14 天的紀錄，成績那一份（`mi-caddie-rounds`）不自己清；更早的場次從成績打開會放回桿弟、照樣能改（`src/web/caddie/reopen.js`）。

## 5. 還沒做：匯入 Garmin 的歷史（暫緩）

- **官方的高爾夫 API 一般人拿不到** 【查到】：Garmin 的 Golf API（有每一洞的桿數、推桿、上球道）只開放給審核過的**企業**開發者；個人的 API 只有活動和健康資料，沒有高爾夫。
- **帳號資料匯出（Export Your Data）** 【查到，細節未驗證】：Garmin Connect 可以申請匯出整個帳號的資料，論壇說是一個很大的 zip、最長要等 48 小時。**裡面有沒有高爾夫計分卡、有沒有每一桿的座標，查不到明確答案**。要用作者自己的帳號申請一次、打開來看才知道。
- **我們現在的做法**（`src/browser/garmin_download.js`）【驗證過】：在電腦上登入 Garmin Connect 網站，在那個頁面裡執行程式，呼叫網站自己用的介面（`/golf-api/gcs-golfcommunity/api/v2/...`）抓計分卡和每一桿的座標。**一般球友在 iPhone 上做不到**（手機瀏覽器不能在別的網站上執行程式）；而且這是 Garmin 網站內部用的介面，不是公開的，隨時可能改（論壇有人說 2024 年某個非官方的介面失效過）。
- **可能的路**（都還沒驗證）：
  1. **帳號資料匯出的 zip**：如果裡面有高爾夫資料，這是最正當的路。球友在 Garmin 網站按「匯出」，收到 email 下載 zip，在我們的網站選這個 zip。缺點：要等、檔案大、要在手機上處理 zip（瀏覽器可以解 zip，但幾百 MB 的檔案在手機上要試）。【推測】
  2. **書籤小程式（bookmarklet）**：在電腦的瀏覽器登入 Garmin Connect，按一個書籤，把計分卡下載成一個檔案，再把檔案傳到手機、在我們網站選它。社群有人這樣做。缺點：要電腦、步驟多、靠非公開介面。【查到有人做，我們沒試】
- **要做之前先驗證**：用作者的帳號申請一次 Export Your Data，看 zip 裡有沒有高爾夫計分卡和擊球座標、格式長什麼樣。這一步決定要不要做、怎麼做。

## 6. 隱私

- 球友的資料不離開他的手機，除非他按了「用得順嗎？」的答案（只有答案和使用步驟，rules_site.md 第 8 節），或自己在「回報問題」送出（rules_site.md 第 8 節；影片要看過同意書才傳，當訓練資料長期保存、不公開；成績和桿弟平常關著、打開先問）。除錯紀錄只有技術資訊，不自動送出；也可以自己複製、寄出。存出去的影片檔裡會帶一份除錯紀錄（可以在「設定 → 除錯模式」關掉）和印在影片上的球場、日期。
- 作者公開的那一份（`reports/author_data.json`）有日期、球場、每一桿的位置；整天的 GPS 軌跡、手錶的原始 GPS 不在裡面，也不進版控。

## 來源

- Garmin 論壇：[Feature Request: Export for Golf Rounds and shot details](https://forums.garmin.com/apps-software/mobile-apps-web/f/garmin-golf-ios/426654/feature-request-export-for-golf-rounds-and-shot-details-vs-full-data-management-dump)、[export golf scorecards](https://forums.garmin.com/apps-software/mobile-apps-web/f/garmin-connect-web/128000/export-golf-scorecards)、[is it ever going to be possible to export the golf scorecard data](https://forums.garmin.com/apps-software/mobile-apps-web/f/garmin-connect-web/371350/is-it-ever-going-to-be-possible-to-export-the-golf-scorecard-data-can-an-api-be-made-available-to-export-only)
- 社群的書籤做法：[gsingers/garmin_golf](https://github.com/gsingers/garmin_golf/blob/main/README.md)
- Garmin 開發者：[Golf API](https://developer.garmin.com/golf-api/overview/)、[Connect Developer Program](https://developer.garmin.com/gc-developer-program/overview)、[Personal FAQ](https://developer.garmin.com/gc-developer-program/personal/personal-faq/)、[Is there any way to get access to golf history?](https://forums.garmin.com/developer/connect-iq/f/discussion/163991/is-there-any-way-to-get-access-to-golf-history/893453)
- WebKit 儲存政策：[Updates to Storage Policy](https://webkit.org/?p=14403)、[Safari iOS PWA Data Persistence Beyond 7 Days](https://developer.apple.com/forums/thread/710157)、[WebKit Bug 209501](https://bugs.webkit.org/show_bug.cgi?id=209501)、[The Register 2020](https://www.theregister.com/2020/03/26/apple_relax_were_not_totally/)
