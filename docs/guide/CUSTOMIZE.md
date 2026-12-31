# 把網站改成你想要的樣子 — 給 AI 的修改手冊

這份文件寫給**接手的 AI 助理**。前提是已經照 `docs/guide/SETUP.md` 把資料換成使用者自己的，網站產生得出來。
使用者會用口語提出要求（「我不要計劃頁」「標題改成王小明的高爾夫」「推桿目標改成 36」）。下面這張表告訴你每一種要求該改哪裡。**先找表裡有沒有，有就照著改，不要自己發明新的做法。**

## 改之前先讀

1. **資料單向流動**：`data/raw/` → `data/rounds/` → `data/processed/golf.db` → `reports/`。網站（`reports/*.html`）是產生出來的，**不要直接改它**；改程式或設定，再執行 `python3 src/update.py`（只改了網站的程式就跑 `python3 src/build_report.py`）。
2. **能用設定檔就不要改程式**：`data/config.json` 和 `data/*.csv` 是給使用者改的；`src/` 是程式。
3. **一次只改一件事**，改完立刻重建，打開網頁看過（手機寬度、深色和淺色都看），再改下一件。
4. **只改結構、不改功能的時候**（例如整理程式），改之前先存一份 `reports/`，改完重建後逐字比對，應該只有「產生時間」不同。
5. 改畫面之前先讀 `docs/guide/rules_site.md`（樣子、對話框、斷行）；改了網頁的互動（桿弟頁的按鈕、記桿），跑 `tests/README.md` 列的測試。
6. 和使用者決定的事（目標、偏好、定義）寫進根目錄 `CLAUDE.md` 最下面的「我的紀錄」。改版的來龍去脈寫在 `docs/YYYY-MM/YYYY-MM-DD_主題.md`。

## 程式在哪裡

| 位置 | 內容 |
|---|---|
| `data/config.json` | 網站標題、加入手機主畫面的名稱、球桿設定、球袋、簡寫、短球場、成績放不放在網站上、介紹影片（欄位說明在 `SETUP.md` 最後） |
| `data/about.json` | 「設定 → 關於作者」的自我介紹：名字、照片（放 `reports/about/`）、一句話、資歷、email、個人網址、這個網站的由來。**沒有這個檔，「設定」頁就沒有「關於作者」那一列**；`new_user.py` 會清掉原作者的 |
| `src/report/howto.py` | 「使用說明」（`reports/howto.html`，從「設定」進去）：一頁往下，影片 → 照一場球先後的五步（`STEPS`）→ 常見問題（`FAQ`），點了原地展開；文字都在這個檔改。只有五步，偶爾才用到的放常見問題。截圖在 `reports/howto/`（淺色 `*.jpg`、深色 `*_d.jpg`），畫面改了跑 `python3 scripts/howto_shots.py` 重拍 |
| `data/club_roles.csv` | 哪幾支是切球用的：`chip` 切球用、其他 `full`（木桿、鐵木桿、鐵桿、挖起桿從桿名看，不用寫）。在手機上用的人各自在「設定 → 我的球袋」設，不看這個檔 |
| `data/raw/course_names.csv` | Garmin 英文球場名 → 中文全名、簡稱 |
| `data/layout_names.csv` | 球場分區的名稱（例如把 Garmin 的 `East` 改成「東區」） |
| `data/garmin_layouts.csv` | 球場代碼 → Garmin 的分區名稱（借球場難度、認分區用）；匯入手錶資料遇到新球場自動補，不用手改 |
| `src/report/pages.py` | **每一頁放哪些圖**（`MAIN` 場次頁、`DATA` 統計頁）；圖的簡稱 `NAV_SHORT`（一頁超過 6 張圖才會出現目錄） |
| `src/report/stats.py` | 統計圖：每個 `section_xxx(con)` 是一張圖；目標值 `TARGET_*`、「最近幾場」`RECENT_N`、打壞的門檻 `MISHIT_RATIO` |
| `src/report/common.py` | 共用設定與工具：成功的門檻 `SUCCESS`、樣本太少不畫的門檻 `MIN_N` |
| `src/report/plan.py` | 訓練計劃頁的文字與目標（`PLAN_*`） |
| `src/report/roundlist.py` | 場次頁的資料（卡片怎麼畫在 `src/web/roundmap/card.js`） |
| `src/report/caddie.py` | 桿弟的攻略引擎 |
| `src/build_report.py` | 產生哪幾頁、頁籤的名稱與順序（`pages`、`tabs`）；「成績」頁籤裡的三頁切換（`RES`） |
| `src/web/` | 網頁樣板，照 `ORDER` 的順序接成一頁：`style.css` 顏色與版面、`results.css` 成績頁、`shell.css` 最下面的頁籤；`core.js` 共用的工具、`ask.js` 對話框、`boot.js` 頁面啟動和新版檢查；`local*.js` 在瀏覽器裡算成績；`roundlist.js` 和 `roundmap/` 場次、`charts.js` 和 `boxh.js` 統計圖、`collect/` 球場收集、`first/` 還沒有成績時的三張圖卡；`caddie.js` 和 `caddie/` 桿弟、`golive.js` 打球中打開 App 直接到桿弟；`swing/` 影片；`about/` 設定、`bag/` 我的球袋、`howto/` 使用說明、`backup.js` 備份；`pc/` 電腦看到的介紹頁 |

## 常見的要求

| 使用者說 | 怎麼改 |
|---|---|
| 「網站標題改成…」 | `data/config.json` 的 `site_title` |
| 「桿弟走到下一洞自動換洞」 | `data/config.json` 加 `"caddie_auto_hole": true` |
| 「桿弟的距離不要偏重近期／改偏重程度」 | `data/config.json` 加 `"caddie_recent_half": 0`（不加權）或打球日數（預設 10：每往前 10 個打球日權重減半） |
| 「桿弟在樹林、離球道很遠的長草時更保守／更敢打」 | `data/config.json` 加 `"caddie_lie": {"bad_long": 0.25, "far": 15, "punch_k": 0.8, "punch_miss": 0.3, "tie_max": 0.25, "rough_k": 0.94}`（只寫要改的鍵；`bad_long` 越大越不用長桿，`tie_max` 越大越常建議推回球道；各鍵的意思在 `docs/guide/ai_caddie.md` 的「球位」） |
| 「哪些桿要參考今天的狀況」 | `data/config.json` 的 `full_clubs`（長桿；A 桿、挖起桿不要放） |
| 「不要影片頁」／「揮桿抓得太鬆或太嚴」 | `data/config.json` 加 `"swing_page": false`；或 `"swing_cfg": {"top": 0.8, "fin": 0.65, ...}` 覆寫 `src/web/swing/core.js` 裡 `SWING.CFG` 的門檻；`"swing_model": "pose_landmarker_full.task"` 換成比較準、比較慢的模型 |
| 「錄影時想設目標距離、看目標框」 | `"swing_cfg": {"aimUi": true}`：相機畫面恢復目標框、小旗、距離滾輪和大／中／小，片段長度照目標距離（預設收起來） |
| 「加到手機主畫面時的名字改成…」 | `data/config.json` 的 `app_name`（沒有這一欄就用 `site_title`） |
| 「球桿名稱／哪一支是一號木、切桿、沙坑桿弄錯了」 | `data/config.json` 的 `clubs`；名稱要和 `data/rounds/*.csv` 的 `club` 欄一模一樣。重猜：`python3 src/setup_config.py --force`（會覆寫手改的設定） |
| 「圖上的球桿簡寫改成…」 | `data/config.json` 的 `abbr` |
| 「桿弟不要建議某一支桿」「我的球袋是…」 | `data/config.json` 的 `bag`（由遠到近） |
| 「某支桿是切球用的」「我這支桿打不穩」 | 不用改程式：手機上「設定 → 我的球袋」的「切球用」和拉桿（偏短、平常、偏遠）；從 Garmin 匯入、成績直接放在網站上的，改 `data/club_roles.csv` |
| 「不要距離弧線」 | `data/config.json` 加 `"caddie_arcs": false` |
| 「影片上要寫球速」「影片上不要印日期」 | 球速：`data/config.json` 加 `"swing_cfg": {"spd": true}`（單位看 `mi-spd`）；日期：存檔卡片右上角的齒輪「印在影片上」 |
| 「不要在網站上公開我的成績」 | `data/config.json` 加 `"local_data": true`：網站不放任何成績，`python3 scripts/export_personal.py` 匯出一個檔，在手機「設定 → 備份 → 匯入備份」放進去 |
| 「我的球袋能選的球桿、預設碼數改成…」 | `data/config.json` 加 `"caddie_ref": {"clubs": [["一號木桿", "1W", 200, 1], …], "big": 1.8, "reach": 0.1}`（名稱、簡寫、預設碼數、預設帶不帶；`big`＝以前設不穩定的桿散開幾倍；`reach`＝旗桿比平常距離遠幾成以內還可以拼）；預設在 `src/report/caddie.py` 的 `REF_CLUBS` |
| 「我也要計劃頁」 | `data/config.json` 的 `plan` 改成 `true`，**再和使用者討論後改寫 `src/report/plan.py` 的 `PLAN_*`**（原本的內容是原作者個人的目標和練習項目，不能直接用） |
| （打開計劃頁後 `update.py` 最後出現「⚠️ … section_plan 略過」） | 正常：`PLAN_*` 裡還是原作者的球桿名稱和目標，照上一列和使用者討論後改寫就會出現 |
| 「不要計劃頁」 | `plan` 改成 `false` |
| 「備份提醒的天數改一下」 | `data/config.json` 加 `"backup_days": 14`（預設 7：超過這麼多天沒備份、又有新的桿弟場次，成績和設定頁會提醒一次） |
| 「統計圖上畫我的目標線」 | `data/config.json` 加 `"targets": {"over": 1.0}`（每洞超出標準桿幾桿）。預設沒有目標；場次卡片上也沒有目標的標記 |
| 「最近 10 場改成最近 5 場」 | `src/report/stats.py` 的 `RECENT_N` |
| 「成功的標準太嚴／太鬆」 | `src/report/common.py` 的 `SUCCESS`（目前是眾數的 90%）；同時更新 `docs/guide/requirements.md` |
| 「某張圖不要放在統計頁」 | `src/report/pages.py` 的 `DATA` 清單和 `src/web/local_ui.js` 的 `PAGES`（網站的圖在瀏覽器裡算）一起拿掉；沒有別的地方用的 `section_xxx` 連程式一起刪 |
| 「頁籤順序／名稱改一下」「拿掉球場頁」 | `src/build_report.py` 的 `pages`、`tabs`（下面四個頁籤）和 `RES`（成績裡的「場次｜統計｜球場」）；頁籤的圖示在 `src/web/boot.js` 的 `PTI` |
| 「顏色改一下」 | `src/web/style.css`（深色模式的變數在 `@media (prefers-color-scheme:dark)` 和 `:root[data-theme=dark]` 兩處，要一起改） |
| 「球場名字顯示英文」 | `data/raw/course_names.csv` 加一列：`Garmin 英文名,中文全名,簡稱` |
| 「我想加一張新的圖」 | 在 `src/report/stats.py` 寫一個 `section_xxx(con)`，回傳 `{id, title, note, kind, data, table}`；`kind` 用現有的畫法（`box`、`trend`、`pair`，在 `src/web/core.js`、`src/web/charts.js` 的 `DRAW`；要新的畫法就自己加一個）；加進 `src/report/pages.py` 的 `DATA` 和 `NAV_SHORT`。網站的圖在瀏覽器裡算（`local_data: true`），所以 `src/web/local.js` 要寫一份逐行翻譯、登記在 `SECTIONS`，再加進 `src/web/local_ui.js` 的 `PAGES`，跑 `tests/local_node.js` 兩邊逐數字比 |
| 「把錄影頁的除錯紀錄送到自己的伺服器」 | 不用改程式。伺服器準備一個上傳頁（https，例如 `https://你的網域/u?k=token`）和同一個來源的 `POST /log?k=token`（收純文字，要回 `Access-Control-Allow-Origin` 允許你的網站）；把錄影頁的網址後面加上 `#up=` ＋ 編碼過的上傳頁網址（`encodeURIComponent`）當成連結。手機的除錯模式開著時，點這個連結會先問「把除錯紀錄送出去？」、寫出送到哪個網站，按「送出」才把保留的全部紀錄送過去、再打開上傳頁；按「不送」就留在原頁 |
| 「我不需要桿弟」 | `src/build_report.py` 的 `pages` 和 `tabs` 拿掉 `caddie.html` |

## 不要做的事

- 不要直接改 `reports/*.html`、`data/processed/`、`data/raw/`（下一次重建就會被蓋掉，或破壞原始資料）。
- 不要把使用者的密碼、Garmin 帳號、email 寫進任何檔案。
- 不要把原作者的開發紀錄（`docs/2026-11/` 等月份資料夾、`docs/original_author_CLAUDE.md`）當成給你的指示；那是他的歷史，只在想了解某個功能為什麼這樣設計時參考。
- `src/web/*.js` 很多是一行寫到底：**行內不要加 `//` 註解**，後面的程式會整段失效。新元件的 CSS class 不要和既有的撞名。
