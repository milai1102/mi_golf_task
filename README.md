# MI 高球實驗室（mi_golf_task）

**給高爾夫初學球友的開源網頁 App**：記成績、上場當桿弟、錄揮桿自動剪片畫軌跡。打開網址就能用，不用下載、不用註冊，資料只存在自己的手機。

網站：<https://milai1102.github.io/mi_golf_task/>（iPhone、Android 都能用，加到主畫面就像一個 App）

這也是一個 **AI Coding 的教學專案**：作者不是全職工程師，從 2026-11-16 開始用 Claude Code 一個人開發，五週 460 個版本，每一版都有自動化測試、無頭瀏覽器截圖檢查，並實際上場使用。開發方法見最後的「怎麼開發的」。

## 為什麼做（初學球友的痛點）

1. **想回顧過去的比賽，只有制式的成績表格**，看不出這一場壞在哪裡。
2. **手錶記錄難用**：畫面小、記錯了回家很難改、上果嶺前最後一桿常常沒記到。
3. **沒打過的球場**，站上發球台才知道哪裡有水；沒有 App 告訴你「這一洞你該怎麼打」。
4. **幫球友錄影、自己在練習場錄**，一段 2 分鐘到好幾分鐘，有用的只有揮桿那幾秒，回家還要手動剪、截圖。

## 四個功能

| 頁籤 | 做什麼 | 別的 App 沒有的 |
|---|---|---|
| **成績** | 場次（標準記號計分卡，點開有「回顧｜明細｜開球」）、統計、球場 | 回顧＝這一場的失誤和平常比；統計每支桿實際打多遠和穩定度、總桿趨勢；全台球場制霸地圖；「即將上場」行事曆 |
| **桿弟** | 上場記錄、上場前規劃、補登一場、過去的比賽 | 打完按「＋」其他都選好；照自己的球桿距離避開水和沙坑排路線（建議幾 ON）；在家先把整場走一遍並排日期；全台 58 座球場（另有越南 3 座）都有球洞圖 |
| **影片** | 開相機錄，或從相簿加影片，自動切出每一桿 | 錄完每一桿就剪好；慢動作；球的軌跡、預測飛行距離、球速、起飛角；看不清楚就不畫 |
| **關於** | 使用說明、我的球袋、資料與備份、關於作者 | 「用作者的資料當範例」：一鍵看一整季真實資料會變成什麼樣子，自己的資料不受影響 |

另外：iPhone 的**動作按鈕**設一個捷徑（`webapp://` 加桿弟網址），鎖著螢幕長按就進桿弟、按「＋」，不打斷打球。

## 原則

- **資料只在自己的手機**：靜態網頁、沒有後台、不上傳、不用帳號；「設定」一鍵匯出／匯入備份。影片也只在手機上分析。
- **除錯紀錄也留在手機**：不會自動送出（開著除錯模式時，存出去的影片檔裡會帶一份）；要回報問題時，由使用者自己複製、寄給開發者。
- **記錄不能影響打球**：唯一一定要記對的是「幾 ON 幾推」，其他想記才記、隨時能改、事後補得回來。
- **不給錯的數字**：量不準的不說、看不清楚的寫「沒有判斷」；統計附樣本數和信賴區間。
- **不只對作者那一台手機有效**：相機、錄影這類和裝置有關的功能，程式自己驗證結果，不對就退回一定能用的做法。
- **完全開源**：揮桿切片、球的軌跡這些以前要付費的功能，程式碼全部公開。

## 不做什麼

- 不做社群、排行、分享成績的平台。
- 桿弟的建議由純計算的攻略引擎產生（可以用歷史資料回測），不用語言模型聊天。
- 影片不當教練、不打分數；量不準的（桿頭速度、桿面角度、揮桿平面）不下結論；不接感測器。影片估出來的距離只顯示在影片上，不混進成績統計。
- 不公開 Garmin 的球場地圖圖檔和從它描出的原始向量；網站的球場圖用自己畫的插畫、公開的空拍照片和公開資料。

## 怎麼開發的（AI Coding）

- **口述需求、先看設計圖**：作者用語音描述需求；大的畫面改動先請 AI 畫兩三個方案，選定了才動工。
- **`CLAUDE.md` 是工作規則**：原則和現行規則都寫在這裡，AI 每次都照它做；每次改版的來龍去脈寫在 `docs/YYYY-MM/` 的開發紀錄（180 篇以上）。
- **一個問題一個 PR，版號＝PR 編號**：手機畫面最下面的「v460」就是第 460 個 PR。
- **AI 自己驗收**：改網頁一定用無頭瀏覽器截圖看過手機 360、393 寬與電腦 1280、深淺色；`tests/` 有 100 多個 Playwright／node 測試。
- **主對話當主管、子代理當工程師**：主對話和作者討論、拆工作，派給子代理在各自的 git worktree、分支上做完並測試，回來再由主對話審過截圖和測試才合併；同時可以有五、六個子代理在跑，主對話不卡、也省 token。
- **另一個 AI 當審查委員**：定期審 commit、開成 GitHub issue，每天開工先看。

## 想用你自己的資料？

**一般球友**：什麼都不用裝，打開網址就能用。用桿弟記的每一場會自動出現在「成績」；先到「設定 → 我的球袋」設好每支桿的距離，桿弟就照你的距離建議（設計在 [docs/guide/open_use.md](docs/guide/open_use.md)）。

**會寫程式（或會用 AI 助理）、想要完整功能、自己的網站**：這是開源專案，歡迎拿去用。下載下來的專案裡是原作者的資料；換成你自己的，**交給你的 AI 助理做就好**（Claude Code、Claude 桌面版，或其他能執行指令、能操作瀏覽器的 AI）。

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
| `data/course_model/` | 球洞圖的資料：每座球場一個文字檔，桿弟直接讀（格式與授權見 [docs/guide/course_model.md](docs/guide/course_model.md)）；球場清單是 `data/tw_courses.csv`。 |
| `src/` | 正式程式：匯入、合併、資料庫、產生網站（`src/report/` 是各頁的計算，`src/web/` 是網頁樣板）、球場資料（`src/course_model/`）。 |
| `scripts/` | 維護工具：備份檔彙整、空拍照片、檢查圖、截圖、揮桿影片的測試與軌跡研究。 |
| `tests/` | 網頁的自動化測試。 |
| `reports/` | 產生出來的網站。 |
| `docs/guide/` | 常駐文件：新使用者手冊、桿弟設計、需求與定義、已確定的結論。 |
| `docs/YYYY-MM/` | 開發紀錄，一個主題一個檔（`YYYY-MM-DD_主題.md`）。 |
| `archive/` | 不再使用的實驗、量測與舊測試。 |

## 流程

成績：`data/raw` → `data/rounds`（核心）→ `data/processed/golf.db` → `reports`

球場：`src/course_model` → `data/course_model` → 桿弟

完整工作規則見 `CLAUDE.md`，文件索引見 [docs/README.md](docs/README.md)。

**桿弟怎麼用**（上場記錄、上場前規劃、補登一場、過去的比賽）：[docs/guide/使用說明.md](docs/guide/使用說明.md)

## AI 桿弟

依自己的球桿距離和球洞輪廓，建議每一洞怎麼打。設計文件：[docs/guide/ai_caddie.md](docs/guide/ai_caddie.md)；網頁：<https://milai1102.github.io/mi_golf_task/reports/caddie.html>。

## 授權

程式碼和文件採 **MIT 授權**（[LICENSE](LICENSE)）：可以自由使用、修改、再散布，也可以商用，只要保留著作權聲明。

作者自己的打球紀錄（`data/rounds/`、`data/raw/`、`reports/author_data.json`）也開放，用同樣的條件。

下面這些不在 MIT 範圍內，照它們原本的授權：

| 內容 | 授權 |
|---|---|
| 球場資料裡來自 OpenStreetMap 的部分（`data/course_model/`，檔案裡有 `source osm` 那一行；`_osm/` 是原始資料） | [ODbL 1.0](https://www.openstreetmap.org/copyright)：要標示「© OpenStreetMap contributors」，改作的資料庫要用同樣的授權。細節在 [docs/guide/course_model.md](docs/guide/course_model.md) 的「授權與公開」 |
| 空拍照片（`data/photos/`、`data/areas/`） | 內政部國土測繪中心正射影像，照該中心的規定使用並標示來源 |
| 姿勢辨識程式庫和模型（`reports/vendor/mediapipe/`） | Apache-2.0，見該資料夾的 [LICENSE](reports/vendor/mediapipe/LICENSE) |
| 樹的小圖（`reports/vendor/trees/tree_cc0.png`） | CC0 1.0，見該資料夾的 [LICENSE.md](reports/vendor/trees/LICENSE.md) |
| 台灣縣市界（`data/geo/ne_tw_admin1.geojson`） | Natural Earth，公有領域 |
| 作者的照片和揮桿影片（`reports/about/`、`reports/demo/`） | 保留權利；架自己的網站時請換成你自己的 |

## 圖資來源

球場資料部分取自 OpenStreetMap（© OpenStreetMap contributors，[ODbL 1.0](https://www.openstreetmap.org/copyright)）；空拍影像與由空拍推導的形狀：內政部國土測繪中心正射影像。其他參考維基百科和網路資料。
