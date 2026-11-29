# mi_golf_task — 工作規則

個人高爾夫數據系統。資料來源是 Garmin Fenix 8（Garmin Connect）和自己做的桿弟網頁。
目的：找到「接下來該練什麼」，並在場上給出選桿和路線的建議。
使用者是統計專家、高爾夫新手，用繁體中文溝通，距離用「碼」。

這份檔案只放**原則和現行規則**。每一次改版的來龍去脈、當時的數字和討論，都在 `docs/YYYY-MM/YYYY-MM-DD_主題.md`；要知道某個設計「為什麼這樣」時去那裡查。新的改版紀錄也寫在那裡，不要再把細節堆進這份檔案（見最後一節）。

## 核心原則

1. **核心資料是 `data/rounds/` 一場一個 CSV**（`日期_球場名.csv`）。資料庫和網站都從這裡彙整。
2. **資料單向流動，不可逆向修改**：`data/raw/` → `data/rounds/` → `data/processed/golf.db` → `reports/`。要修正資料一律改 `data/rounds/`（或下面說的修正檔），再重建；不直接改資料庫或網頁。
3. **衍生物可以隨時刪掉重建**：`data/processed/`、`reports/`。`reports/*.html` 要進版控，因為網站就是它。
4. **已存在的場次檔不覆寫**：`import_garmin.py` 只新增；同日同球場的新計分卡自動併入，既有的人工修正保留。
5. **兩個來源，分開存、重建時合併**：手錶（`data/raw/parts`、`data/raw/gps`）與桿弟網頁（`data/raw/caddie`）。兩邊都有就合併、互補；**只有一邊，就用那一邊把所有功能做完**（`src/merge_shots.py`）。
6. **每個數字都要有樣本數**，樣本太少不下結論。統計要嚴謹：比例附信賴區間、比較附檢定，沒有顯著就明講。

## 目錄

| 路徑 | 內容 |
|---|---|
| `src/` | 正式程式：資料流程（`update.py` 一次跑完）、資料庫、合併、匯入、開源用的設定與檢查 |
| `src/report/` | 產生網站的 Python 模組：`common` 共用 → `stats` 統計圖 → `rounds` 場次與座標 → `caddie` 桿弟引擎 → `plan` 訓練計劃 → `roundlist` 場次頁 → `pages` 每頁放什麼。入口是 `src/build_report.py` |
| `src/web/` | 網頁樣板的片段（HTML、CSS、各頁的繪圖程式），照 `ORDER` 的順序接成一頁 |
| `src/browser/` | 在瀏覽器裡執行的 Garmin 抓資料程式 |
| `scripts/` | 維護工具（空拍照片、球場輪廓、檢查圖）與 GitHub Actions 用的下載程式 |
| `tests/` | 網頁的自動化測試（Playwright），說明在 `tests/README.md` |
| `archive/` | 不再使用的實驗與舊測試，留著參考 |
| `data/` | 資料。可以手改的：`rounds/`、`config.json`、`club_roles.csv`、`raw/course_names.csv`、`course_ratings.csv`、`layout_names.csv`、`shot_fixes.csv`、`course_build/` |
| `reports/` | 產生出來的網站（GitHub Pages） |
| `docs/guide/` | 常駐文件，跟著程式更新：`SETUP.md`（新使用者）、`ai_caddie.md`（桿弟設計）、`requirements.md`（需求與定義）、`findings.md`（已確定的結論） |
| `docs/YYYY-MM/` | 開發紀錄，一個主題一個檔：`YYYY-MM-DD_主題.md` |

## 場次檔格式

一列＝一次被記錄的擊球；同一洞的洞資料在每一列重複；沒有擊球紀錄的洞留一列。距離一律公尺（Garmin 原始單位），資料庫與網站換算成碼（× 1.09361）。改洞資料時，該洞每一列都要改成一樣（`build_db.py` 會檢查）。

欄位：`date, course, layout, tee, seq`（這一場第幾洞）`, hole`（計分卡洞號）`, par, hole_strokes, putts, putts_source`（`garmin`／`manual`／`estimated`）`, penalties, fairway`（HIT／LEFT／RIGHT）`, hole_length_m, shot_no, club, shot_type, start_lie, end_lie, distance_m, to_pin_start_m, to_pin_end_m, garmin_scorecard_id`。
有桿弟紀錄的場次另有 `strokes_to_green`（幾桿上果嶺）、`first_putt_steps`（第一推步數）；只有網站紀錄的場次另有 `site_key, pin_lat, pin_lon`，計分卡編號空白。

## 清理與定義

- 排除模擬場次（`roundType = SIMULATION`）。同日同球場的多張卡合併成一場。
- 中油是短球場（標準桿 60），分類 `short_course`，不混入正規球場的趨勢與個人紀錄。場次分類：`full_18`、`nine`、`partial`、`short_course`。
- 沒有推桿紀錄的舊場次用 `總桿 − 記錄擊球 − 罰桿` 估算（1 到 3），標 `estimated`。**估算的推桿當成真正的數字**，不在回覆或網站上提醒「可能偏高」。之後的場次是實測值。
- 每洞最後一筆手錶擊球的落點被 Garmin 設成旗桿（`to_pin_end_m = 0`），只有 `> 0` 的落點可信。
- 成功＝打到該桿眾數的 90% 以上（`SUCCESS`）；打壞＝低於中位數的 70%（`MISHIT_RATIO`）；爆桿＝超出標準桿 3 桿以上。代表距離用**眾數**，不用平均。
- 比較「最近 10 場」和「過去」時，過去不含最近那 10 場。
- 下水／OB 標在造成罰桿的那一桿上，那一桿沒有距離，統計查詢要加 `distance_yd IS NOT NULL`。
- 兩邊球桿不一致時，列給使用者確認，確認後寫進 `data/shot_fixes.csv`。

## 指令

```
python3 src/update.py          # 一次跑完：匯入 → 網站紀錄場次 → 估算推桿 → 資料庫 → 網站
python3 src/build_report.py    # 只重建網站
python3 src/check_setup.py     # 檢查還缺什麼（開源用）
```

## 新增一場（使用者說「把新的一場彙整進來」）

1. 使用者要在 Claude 桌面版的內建瀏覽器登入 Garmin Connect。**密碼不可代填**，沒登入就請他自己登入。
2. 在 Garmin Connect 頁面用 `browser_repl` 執行 `src/browser/garmin_download.js` 的邏輯（只抓 `src/known_ids.py` 以外的計分卡、不下載檔案、回傳 JSON），寫成 `garmin_export_YYYYMMDD.json`，`python3 src/ingest_export.py <檔案>`（會驗校驗碼）。
3. 桿弟網頁的紀錄：使用者在成績明細按「複製紀錄」貼過來，存檔後 `python3 src/ingest_caddie.py <檔案>`。**含 GPS 軌跡的測試紀錄不進版控**，只存整理過的 `data/raw/caddie/`。
4. 新球場：`data/raw/course_names.csv` 補全名與簡稱。
5. `python3 src/update.py`，確認「問題：無」；有球桿不一致就問使用者。
6. 截圖檢查網站，開 PR，回報：總桿、推桿、記錄桿數、異常。

## 工作方式

- **正本在 GitHub**（`milai1102/mi_golf_task`），網站是 GitHub Pages（https://milai1102.github.io/mi_golf_task/ ，從 `main` 發佈）。Mac 上的資料夾只是副本，不直接改。每次工作前先 pull。
- **用 PR 工作**：一個問題一個 PR，相關的放一起；分支名用英文短詞；**使用者說 merge 才合併**（squash，之後刪分支）。使用者說「直接上」才推 main。累積 3 個以上 PR、放超過一天、或上場前，主動提醒 merge。「記下來」＝開 GitHub issue。
- 使用者常說「先記下來，等我說改再一起改」：照做，不要每一條都馬上動手。
- 這個環境的 `gh pr create/merge` 會被擋，改用 REST：`gh api repos/milai1102/mi_golf_task/pulls -f …`、`gh api -X PUT …/pulls/N/merge -f merge_method=squash`。
- **不要靠使用者測試**：改網頁一定要自己用無頭瀏覽器截圖看過，手機 360 與 393 寬、電腦 1280，深色與淺色都要看。版面不能截斷、重疊。
- **重構的驗收標準是輸出逐字相同**：改程式結構前先存一份網頁和資料庫，改完重建後比對，只有「產生時間」可以不同。
- 改了桿弟的定位、換洞、記桿、編輯邏輯，要跑 `tests/README.md` 列的測試；改了和球洞圖有關的算法，要用 `scripts/caddie_sheet.py` 把全部球洞畫出來逐張看過。
- 很長的測試（回放一場要好幾分鐘）先告訴使用者要跑多久。
- 想到的錯誤狀況與防呆自己先處理，不要等使用者一條一條指出來。

## 網站的原則

- **圖表是為了找到改進方向，不是為了畫圖。** 主畫面的每個元素都要回答「它讓使用者多知道什麼」。回答不了的移到「更多分析」或拿掉。不要做得跟 Garmin 一模一樣。
- **頁面上不寫說明文字**：圖裡只放數字和記號，定義寫在圖例，計算方式收在可展開的說明裡。
- 要讓數字有感覺就給參照點：用每洞為單位、畫目標線、過去和最近 10 場並排。趨勢圖一律加細虛線的趨勢線和淡色的 95% 信賴帶，未達顯著要註明。
- 使用者看重機率：分布用色條（越紅越常出現），不要只畫平均。
- 用球友的講法：Par、Bogey、Double；「3 ON 2 推」；「爆桿」。格子裡寫超出標準桿幾桿（列標題只在最左邊寫一次）。
- **一個問題用最少的元素回答**，不要在一張圖裡疊第二層資訊。推桿圖的教訓：使用者只想知道「一推、兩推、三推有沒有變」。
- **手機優先**：手機看的是同一份網頁（640px 以下切換）。上場用的畫面字要大、要少，大太陽下一眼看得懂；不重要的收起來。按鈕要好按。
- 深淺色都要能看；可以跟著系統或自己切換（`mi-theme`）。
- 頁籤：場次、數據、球場、計劃、桿弟（電腦黏在上方，手機固定在最上面）。

## AI 桿弟（`reports/caddie.html`）

設計細節在 `docs/guide/ai_caddie.md`。現行的大原則：

- **建議由純計算的攻略引擎產生**（各桿的距離與左右分布 × 球洞輪廓 × 「幾碼、什麼球位、還要幾桿」的表），不用語言模型選桿；可以用歷史資料回測。
- **記錄不能影響打球**：想記就記，唯一一定要正確的是「幾 ON 幾推」；漏記的桿事後補（系統先補估計的桿，畫虛線圈），任何修改都不能卡住畫面或鎖住一洞。
- 規劃只在按「新增一桿」或「定位」時重算；走路、坐車只動藍點。左上角的建議是從發球台算的這一洞規劃，球移動不變。
- 按「新增一桿」時一定記下 GPS 原始座標（除錯用）。點圈＝修改那一桿，拖圈＝改位置，點空白＝問要不要補一桿。
- 使用者自己選的洞為主（鎖定）；按「定位」才回到自動換洞。
- 正式／模擬兩種模式；模擬的資料不跨日、不匯出。球場在「設定球場」選前九、後九（九洞一區選區名，18 洞選 1–9／10–18）。
- **訊息不能擋住使用者正在看的東西**：圖上看得出結果的動作（新增一桿、拖圈改位置、在面板裡改球桿或球位）不跳訊息，只在那個點旁邊冒出小字（`tagAt()`，約 2 秒淡掉）；圖上看不出來的（定位、換洞、自動補桿、刪除）和要使用者回答的（「在這裡補一桿？」）才用訊息框，`placeMsg()` 在幾個位置裡挑蓋到最少重點（點的位置、球、旗桿、每一桿）的那一個。訊息框字大、只有一顆大的 ✕，照意思斷行，不放和 ✕ 重複的按鈕。設計的問題自己決定，不要反問使用者。
- 測試紀錄（`mi-caddie-log`）**沒有清除功能**，使用者說要才做。
- 沒打過的球場：請使用者在 Garmin 開一場模擬取得旗桿，再用空拍照片自己描（`scripts/build_aerial_course.py`），不依賴 Garmin 的圖資。

## 訓練計劃（`reports/plan.html`）

- 文字在 `src/report/plan.py` 的 `PLAN_*` 常數，數字由資料算出。
- **減法原則**：只留最重要的幾件，達標再換下一件。**先執行再調整**：定案後不主動提出修改，到檢討點（年底、明年第一季結束）才用最近 10 場的數據重訂。
- 教練的立場：依數據公正地講，看法和使用者不同時照數據講。

## 開源與資安

- 整個專案公開。其他人的 AI 從 `AGENTS.md` → `docs/guide/SETUP.md` 接手，把資料換成自己的；之後照 `docs/guide/CUSTOMIZE.md` 改成自己想要的樣子。新增個人化的東西時，盡量做成 `data/config.json` 的欄位（預設值＝原作者現在的行為），並更新這兩份文件。
- `src/new_user.py` 清掉的是「原作者個人的資料」，保留「可以共用的球場資料」；新增資料夾時要決定它屬於哪一種，並更新 `new_user.py`。
- **`src/new_user.py` 在原作者的正本上絕對不要執行**（會清掉資料）。
- 密碼、金鑰、token、使用者 email 不進版控；金鑰只放伺服器的 `.env`。前端網頁永遠不放金鑰。
- Garmin 的球洞地圖圖檔不進公開的 repository；網站用自己描的向量輪廓和公開的空拍照片。
- 含 GPS 軌跡的測試紀錄不進版控。

## 寫網頁程式的注意事項

- `src/web/*.js` 很多是一行寫到底，**行內不要用 `//` 註解**，後面的程式會整段被註解掉。
- 新元件的 class 不要和既有的撞名（`.sub`、`.m` 都是用過的全域樣式）。新 CSS 加在 `src/web/style.css` 的 `/*r4end*/` 之前。
- 用字串取代改程式時，要確認那一段在檔案裡唯一。

## 開發紀錄怎麼寫

- 每次改版的討論、使用者的原話、當時的數據，寫在 `docs/YYYY-MM/YYYY-MM-DD_主題.md`（同一天同一主題寫在同一個檔）。
- 這份 `CLAUDE.md` 只在**原則或現行規則改變**時更新，而且是改寫現有的條文，不是往後面追加。
- `docs/guide/` 的常駐文件跟著程式一起更新。
