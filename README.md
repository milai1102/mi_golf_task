# MI 高爾夫數據（mi_golf_task）

從 Garmin 手錶的高爾夫紀錄找出「**接下來該練什麼**」，並在球場上建議每一洞怎麼打。
網站：<https://milai1102.github.io/mi_golf_task/>

## 解決什麼問題

業餘球友打完一場，手上只有總桿和 Garmin App 的單場數字。真正想知道的是：**我接下來該練什麼？** 哪一支桿不穩、桿數丟在哪裡、推桿有沒有進步。市面上沒有軟體能跨場次、用統計的方式回答這個問題。這個專案把每一場整理成可以互相比較的數據，用圖表回答它，再把同一份數據帶到球場上，當成桿弟。

## 給誰用

- 原作者自己：統計背景、剛開始打高爾夫，用數據訂練習計劃。
- 有 Garmin 手錶的業餘球友：把資料換成自己的就能用（見下一節）。

## 怎樣算成功

- 主畫面的每一張圖都能回答「接下來該練什麼」，看完就知道下次練習要練哪一項。
- 成績真的進步：每場推桿 40 以下、2026 年底前打出一場 95 以下、2027 年第一季 90。
- 上場記錄不影響打球：每一洞的「幾 ON 幾推」一定記得下來，漏記的擊球事後補得回來。
- 別人的 AI 讀完文件，就能把專案換成他自己的資料。

## 不做什麼

- 不做多人社群、排行或分享成績的平台：一個人一個網站。
- 只接 Garmin 和自己的桿弟網頁，不支援其他品牌的手錶或 App。
- 不分析揮桿動作（影片、感測器、姿勢），只看結果：距離、方向、桿數。
- 桿弟只給選桿和路線，由純計算產生；不用語言模型聊天，也不做即時語音。
- 不架後台伺服器：網站是靜態網頁，上場的紀錄只存在自己的手機，匯出後才進資料。
- 不公開 Garmin 的球場地圖圖檔；球場圖用自己描的輪廓和公開的空拍照片。
- 不讓記錄變成負擔：不要求每一桿都記、不用在對的時間按對的按鈕（Garmin 就是這樣難用）。只有「幾 ON 幾推」一定要記，其他想記才記、隨時能改、事後補得回來。

AI 桿弟是實驗功能，範圍是「上場時的選桿與路線建議，加上記錄工具」。做到「記錄完全不影響打球、建議可以用歷史資料回測」就不再加新功能，之後只修問題。

## 想用你自己的資料？

這是開源專案，歡迎拿去用。下載下來的專案裡是原作者的資料；換成你自己的，**交給你的 AI 助理做就好**（Claude Code、Claude 桌面版，或其他能執行指令、能操作瀏覽器的 AI）。

1. 把這個專案 Fork／下載到你的電腦，用 AI 助理打開這個資料夾。
2. 對它說：**「讀 AGENTS.md 和 docs/guide/SETUP.md，幫我把這個專案換成我自己的 Garmin 資料。」**
3. 它會做這些事，你只需要在瀏覽器**自己登入 Garmin Connect**，並確認它猜的球桿設定：

| | AI 做的事 | 指令或程式 |
|---|---|---|
| 1 | 檢查環境、隨時確認做到哪裡 | `python3 src/check_setup.py` |
| 2 | 清掉原作者的資料 | `python3 src/new_user.py --yes` |
| 3 | 在你登入的 Garmin Connect 分頁抓你的計分卡、每一桿的座標 | 在頁面執行 `src/browser/garmin_download.js` |
| 4 | 放進專案、猜球桿設定、產生網站 | `python3 src/ingest_export.py <檔案>`、`python3 src/update.py` |
| 5 | 你打過、專案裡還沒有的球場：描出球洞輪廓 | 在頁面執行 `src/browser/garmin_course_download.js` |
| 6 | （你想用手機看才做）放上你自己的 GitHub Pages | `git push` |

之後每打完一場，對它說「把新的一場更新進來」，它會重做第 3、4 步。
想改網站的樣子（標題、目標、要哪些圖），直接用口語告訴它；它會照 [docs/guide/CUSTOMIZE.md](docs/guide/CUSTOMIZE.md) 改。

完整的操作手冊（給 AI 看的，每一步都有「怎麼確認成功」和出錯時怎麼辦）：**[docs/guide/SETUP.md](docs/guide/SETUP.md)**。

需要：Python 3.9 以上與 numpy（`pip install -r requirements.txt`）、Garmin Connect 帳號（手錶有記錄高爾夫計分卡）。
注意：放上 GitHub Pages 之後，任何人有網址都看得到你的成績和打球的球場。

## 目錄說明

| 目錄 | 用途 |
|---|---|
| `data/raw/` | 原始資料（Garmin、桿弟網頁），只新增、不修改。 |
| `data/rounds/` | **核心資料**：每場一個 CSV（`日期_球場名.csv`）。修正資料都改這裡。 |
| `data/processed/` | 由 rounds 彙整出的 SQLite 資料庫，可隨時重建。 |
| `src/` | 正式程式：匯入、合併、資料庫、產生網站（`src/report/` 是各頁的計算，`src/web/` 是網頁樣板）。 |
| `scripts/` | 維護工具：空拍照片、球場輪廓、檢查圖。 |
| `tests/` | 網頁的自動化測試。 |
| `reports/` | 產生出來的網站。 |
| `docs/guide/` | 常駐文件：新使用者手冊、桿弟設計、需求與定義、已確定的結論。 |
| `docs/YYYY-MM/` | 開發紀錄，一個主題一個檔（`YYYY-MM-DD_主題.md`）。 |
| `archive/` | 不再使用的實驗與舊測試。 |

## 流程

`data/raw` → `data/rounds`（核心）→ `data/processed/golf.db` → `reports`

完整工作規則見 `CLAUDE.md`，文件索引見 [docs/README.md](docs/README.md)。

**桿弟怎麼用**（預覽／正式／補登三種模式、三個情境）：[docs/guide/使用說明.md](docs/guide/使用說明.md)

## AI 桿弟

依歷史紀錄建議每一洞怎麼打的實驗功能。設計文件：[docs/guide/ai_caddie.md](docs/guide/ai_caddie.md)；模擬器：<https://milai1102.github.io/mi_golf_task/reports/caddie.html>。
