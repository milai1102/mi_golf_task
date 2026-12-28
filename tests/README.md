# 網頁的自動化測試

用 Playwright（Python，無頭 Chromium）打開產生出來的網頁，照使用者的操作走一遍，印出結果並存截圖。改了網頁之後要跑，**不要靠使用者測試**。

## 怎麼跑

```
pip install playwright && playwright install chromium     # 第一次
python3 src/update.py                                      # 先產生網站
python3 -m http.server 8765 &                              # 在專案根目錄開一個網頁伺服器（測試固定連 localhost:8765）；桿弟用球場簡圖（#359）之後一定要開：球場從 data/course_model 讀，file:// 讀不到
mkdir -p /tmp/golf_tests                                   # 截圖存在這裡
python3 tests/s10.py                                       # 跑單一個測試
```

每個測試會印出它檢查的狀態，最後一行通常是 `errs: []`（網頁沒有 JavaScript 錯誤）。有例外、`errs` 不是空的、或印出的狀態和預期不同，就是有問題。截圖要打開來看。

`cadlib.py` 是共用的小工具（例如 `club(pg, "H")`：按「新增一桿」再選球桿），不是測試。公開網站的桿弟頁沒有作者的球桿樣本（#360）：要用作者「依紀錄」測的，Python 這邊 `author_model(D)` 照原本的算法從資料庫算回模型，瀏覽器那邊 `await author(ctx)` 讓每一頁都在「看作者的高爾夫球資料」（`tests/authorview.py` 驗過兩邊一樣）。

## 改了什麼要跑哪些

| 改了 | 至少要跑 |
|---|---|
| 任何訊息、對話框、面板、提示的字（斷行：不准一行一個字、標點開頭、數字和單位分開、括號中間斷開） | `UI_BASE=http://127.0.0.1:埠/reports/ uitext.py light 360`、`… dark 393`、`… light 1280`；WebKit（iPhone 的引擎）`/usr/bin/python3 tests/uitext_wk.py 360` |
| 桿弟：記桿、補桿、修改一桿、拖圈 | `insert.py`、`r5.py`、`r6.py`、`states2.py`、`del.py`、`liesave.py` |
| 桿弟第一列（模式鍵、球場名、哪一座 18 洞、哪幾區）、地圖左上角那一格、四顆大鍵、上場／規劃／補登／過去各自的面板和清單 | `CAD_BASE=http://127.0.0.1:埠 caddiehome.py light 393`（四顆大鍵、今天的卡片、過去的比賽只能看、刪除先問，照情境從頭走一遍）、`CAD_BASE=http://127.0.0.1:埠 modebtn.py light`、`… dark`（模式鍵四種的字和寬度、球場名不能點、球場名後面的日期、地圖左上角那一格、320／360／393／1280 放得下；加 `all`＝全部球場都量）、`CAD_BASE=http://127.0.0.1:埠 nines.py light 360`、`… dark 393`（整場的情境，每個字母一個，約 10 分鐘，可以只跑 `J A S P`）、`modecourse.py`、`sheets.py`、`flow.py`、`sched.py`、`delround.py`；測試讀「現在是哪一種」一律用 `cadlib.mode()`，換模式、換球場用 `cadlib.plan()`（規劃）、`live()`（上場記錄）、`pick()`（選球場的畫面）、`edit()`（過去的比賽按「修改」）、`at_home()` |
| 桿弟：整整一場從頭走到尾（上場記錄 → 18 洞記桿、記成績 → 隔天的成績 → 備份），中間一直切去影片（真的錄一段）、成績、關於、別座的規劃，重新整理、App 被關掉、定位斷掉／偏掉／慢、刪桿、忘記成績、跳過一洞；每一步都和自己記的那一份逐桿比 | `CAD_BASE=http://127.0.0.1:埠 roundday.py [light\|dark] [寬度] [南寶\|揚昇\|第一\|長庚]`（一座約 7.5 分鐘，可以好幾座同時跑；`MI_HOLES=4` 只打前 4 洞）。已知沒過兩項寫在檔案開頭（v508）。改桿弟的入口、換洞、記桿、定位、今天的卡片、換頁要跑 |
| 站在水池邊按＋（定位落在圖上的水池裡）：不能自己把前一桿記成下水、多罰一桿 | `CAD_BASE=http://127.0.0.1:埠 waterlie.py`（預設 揚昇 南寶；約 40 秒） |
| 上場記錄的手機版面（左下「錄影」、右下成績一小格和打開的成績表、左上「空拍」、取景避開每一顆鍵）、「錄影」來回（桿弟 → 相機 → 錄 → 返回同一洞、影片庫記著哪一洞） | `CAD_BASE=http://127.0.0.1:埠 quickcam.py [align\|layout\|others\|panel\|tee\|run\|temp\|past\|over\|cam]`（layout 約 4–6 分鐘，其他各約 1–2 分鐘；`align` 從圖卡進、重新載入、球場檔慢到時錄影／桿數／返回同一個高度；`tee` 規劃從發球台開始、`run` 走路時地圖上的碼數、建議框不動、按＋才重排、`temp` 臨時果嶺、`past` 過去比賽的計分卡順序和離開再進來、`over` 打完一場之後；`QC_SIZE=393x852xlight`、`QC_ONLY=漏記,有後前` 只跑一部分） |
| 上場畫面（建議框、開打後只寫球桿、上果嶺寫自己的兩支切球桿、18 洞不用選 OUT／IN、從第 10 洞開打、九洞組合「前九 A」「後九 B」、兩座 18 洞混打、每一洞加幾那一條、舊的紀錄讀得到）：從頭到尾照一場球走，每個階段截圖 | `CAD_BASE=http://127.0.0.1:埠 liveui.py [light\|dark] [寬度] [fix\|steady\|w18\|w10\|nine\|g18\|bag\|old\|plan\|post]`（全部約 9 分鐘；`fix` 記錄成績記這一洞、連點兩下、桿數不合、權限路徑、斷線等 26 項；`steady` 每一洞逐步記 N ON 和列數、不先少再多；`MI_H` 高度） |
| 右下那張表的順序（由上往下：「建議 N ON」→ ① ② ③ → 還沒打的；記完成績最下面是總桿；過去 18 洞、上場邊走邊記、規劃、補登） | `CAD_BASE=http://127.0.0.1:埠 listup.py [light\|dark] [寬度]`（約 1 分鐘） |
| 規劃的落點可以拖：壓在落點附近才拖得動、放開要問、復原／換洞／重新整理回原狀、每一洞都拖、上場看到同一條 | `CAD_BASE=http://127.0.0.1:埠 plandrag.py [dark\|light] [寬度]`（約 1.5 分鐘） |
| 用手指拖落點、拖打過的桿（規劃、過去、上場；真的觸控事件、處理器放慢 4 倍：跟不跟手、頓不頓、第二根手指、系統中斷、拖到一半定位進來） | `CAD_BASE=http://127.0.0.1:埠 dragtouch.py [light\|dark] [寬度]`（約 2 分鐘） |
| 下場之後修正：過去的比賽壓住點先問要不要修改、壓住 0.3 秒才拖得動、放開問、確認才存 | `CAD_BASE=http://127.0.0.1:埠 pastdrag.py`（約 1 分鐘） |
| 桿弟：換洞、前九後九、設定球場 | `s10.py`、`combo.py`、`combo3.py`、`seg2.py`、`lay.py`、`r6b.py` |
| 桿弟：正式上場的即時互動（按＋立刻記、面板沒有 ✕、刪掉這一桿、走路時上一桿碼數與離旗桿即時變、藍點／紅點、定位燈、正式不估） | `playlive.py dark 393`、`playlive.py light 360` |
| 桿弟：漏了不擋只提示（沒記成績換洞、步數沒點、補一桿／修改一桿的確認取消、設成預設） | `confirm5.py dark 393`、`confirm5.py light 360` |
| 桿弟：圖錯了也要記得下來（人在圖框外、在別洞、離球場很遠、手機沒有 GPS：按＋照樣記、原始 GPS 一定存、記成績能完成、匯出匯入一桿不少） | `wrongmap.py dark 393`、`wrongmap.py light 360` |
| 桿弟：示意洞（沒有位置的洞退化成最簡單的洞：預覽 Par 3／4／5 都有建議、寫示意圖；正式模式假 GPS 走一洞：第一桿錨定、朝向、GPS 原值不變、重新整理後還在、燈號不是「不在此洞」；補登、預覽照樣記桿記成績） | `schemhole.py dark 393`、`schemhole.py light 360`（埠用 `MI_PORT`） |
| 桿弟：第一帕瑪 18 洞（洞號照計分卡、11、12、14 洞是示意洞（寫「示意圖」、照碼數給建議）、按＋照樣記、一路下一洞走完） | `palmer18.py dark 393`、`palmer18.py light 360` |
| 桿弟：揚昇 18 洞（洞號、Par、碼數照計分卡、發球台建議 1W、按＋照樣記、18 洞截圖） | `sunrise18.py dark 393`、`sunrise18.py light 360` |
| 桿弟：近期為重＋今天收縮（樣本權重、只有樣本夠的長桿有 k、打壞的不算、預覽不調、面板不多寫字） | `todayadj.py dark 393`、`todayadj.py light 360` |
| 桿弟：選桿看落點（放球的落點範圍不在沙坑、水裡；揚昇第 2 洞直接攻果嶺；4 個球場全部發球台） | `hazard.py dark 393`、`hazard.py light 360` |
| 揮桿頁：找揮桿的算法（合成曲線 8 種情況）、空白畫面、頁籤；給影片時實際跑一次：桿數、五個關鍵畫面、逐格、滾輪、慢動作、只播這一桿、換桿、存一桿、全部合成、白話建議（合成數字 7 種情況、影片上的線和結論、手機疊在影片上）、骨架（含存檔裡有骨架）、左右比較（含對時間）、存並排、加第二段影片跨影片比較、移除影片、改視窗寬度影片還在；選影片後的確認畫面 | `swing.py dark 393`（約 10 秒）、`swing.py dark 393 data/swing/<影片>.webm <桿數> [第二段.webm]`（一分鐘的影片約 8 分鐘；影片要先用 ffmpeg 轉成 webm，做法寫在檔案開頭） |
| 桿弟：修改面板開著時 GPS 一直進來也改得成（球桿、結果、取消還原）、發球台離圖上的幾十碼照樣建議一號木、不建議長桿打小半桿、果嶺上按＋預選切桿、成績面板和背景分得開 | `editgps.py dark 393`、`editgps.py light 360` |
| 桿弟：各桿距離的依據（我的紀錄／我設定的距離：沒有任何紀錄照樣有建議和落點圈、切換後建議跟著變、切回來一模一樣、存在 `mi-caddie-ref`；用一般球友的預設距離四個球場每一洞發球台不落沙坑水、不用長桿打小半桿） | `caddieref.py dark 393`、`caddieref.py light 360`、`hazard.py dark 393 set` |
| 我的球袋的「穩定度」「切球用」和它們對選桿的影響（不穩定的 1W 在窄的、有水的洞換桿，寬的洞照打；不拼；以前的練習中、救球桿建議不變） | `CAD_URL=http://127.0.0.1:埠/reports/caddie.html stable.py light 393`（約 40 秒）、`MB_URL=http://127.0.0.1:埠/reports/ mybag.py light 393` |
| 桿弟：選球場（搜尋、北中南東國外、縣市、點地圖出小卡再選這座、只記 GPS 寫「還沒有圖資」、最近用過／離你最近／使用中；成績球場頁同一張台灣圖、不載外部） | `picker.py light 393`、`picker.py dark 360` |
| 桿弟：使用者的選擇重新載入還在（球場、前後九、九洞組合、模式、照片、球桿距離；隔天、球場順序變了、同簡稱兩筆、localStorage 滿了） | `caddiepersist.py dark 393`、`caddiepersist.py light 360` |
| 桿弟的球場資料（球場簡圖，新版 #359）：打過的 452 洞轉回來和原本的位置一樣；桿弟頁的 Python 測試沒有球場資料時由 `tests/cadlib.py` 的 `fill()` 補（`src/course_model/caddie_dump.js`）；新舊建議逐洞比用 `MI_CADDIE_SRC=old` 建一份舊的 | `node tests/coursedata_node.js 舊的caddie.html` |
| 成績→我的（桿弟記的場次）：和 Python 逐洞一致、「我的｜範例」切換、桿弟記完每洞自動列進成績（沒有「儲存這一場」鍵）、同一場匯入的和桿弟的用新的那一份 | `python3 tests/myrounds_ref.py > /tmp/ref.json && node tests/myrounds_node.js /tmp/ref.json`、`node tests/penmove_node.js`（連續罰桿）、`MYR_URL=http://127.0.0.1:埠/reports/ myrounds.py dark 393`（360、1280、light 也跑） |
| 同一個 commit 在哪裡建網站都一樣（有、沒有私人檔各建一次逐字比、`reports/` 有沒有重建、讀到私人檔會失敗） | `python3 tests/build_same.py`（約 5 秒；`RAW_GPS=真的 data/raw/gps` 多比一次） |
| 開球上不上球道：網頁和 Python 逐球一樣、記下來的優先、沒有描過球道是沒有判斷、和手錶一致幾成；那一張圖在斷網、慢網路、存過的樣子 | `python3 tests/fairway_ref.py > /tmp/fw.json && node tests/fairway_node.js /tmp/fw.json`、`FW_URL=http://127.0.0.1:埠/reports/ fwpanel.py light 393`（dark 360、light 1280 也跑） |
| 設定 → 備份（匯出包了哪些鍵、清空再匯入一模一樣、桿弟場次合併、壞檔不動、定期提醒的時機、打完一場不問） | `BK_URL=http://127.0.0.1:PORT/reports backup.py dark 393`、`… light 360` |
| 設定頁（外觀的深淺色、姿勢和除錯模式的開關、關於作者、版本、有新版那一條、版面） | `SET_URL=http://127.0.0.1:PORT/reports/ setpage.py`；頁籤在最下面、進到裡面收起來：`TAB_URL=… tabs.py light 393`、`… dark 360` |
| 有新版自己問（只有「更新」；地圖上、今天那一場沒打完不跳；沒有網路不換頁） | `CAD_BASE=http://127.0.0.1:PORT newver.py`（約 1.5 分鐘） |
| 作者手機的備份檔彙整進來（`scripts/ingest_backup.py`：每一洞新的為準、衝突留伺服器的、dry-run 不寫、真的跑完問題：無＋兩份匯出；在 repo 的暫存複本裡跑） | `python3 tests/ingest_backup.py`（約 30 秒） |
| 桿弟：長草、樹林出發（樹林、離球道很遠的長草不用長桿硬幹、推回球道寫在右下、面板預選推回的桿、球道照舊、沒有紀錄時長草長桿打折） | `CAD_URL=http://127.0.0.1:埠/reports/caddie.html punch.py dark 393`、`… light 360` |
| 桿弟：定位停住、同一頁跑好幾份、兩個分頁（看門狗補位置重開 watch、舊定位按＋用單次定位、寬度改變重畫只剩一個 watch、兩個分頁各自記的都在、記成績自己補估計的桿、已經記壞的紀錄打開時修好） | `CAD_URL=http://127.0.0.1:埠/reports/caddie.html gpsfreeze.py light 393`、`… dark 360`（約 2 分鐘；有 `~/golf_private/` 的 12/18 資料就用真的點） |
| 桿弟：讀球場檔沒有回應（手機的存檔、網路各自卡住，切出去再回來，卡住時記的桿和果嶺、以前記歪的果嶺自己修好） | `CAD_URL=http://127.0.0.1:埠/reports/caddie.html courseload.py`（約 1 分鐘） |
| 打完一場：跳卡片「看成績／留在這裡」、不問備份、馬上排進打過的、照樣可以改、沒記滿的留在進行中 | `CAD_BASE=http://127.0.0.1:埠 roundend.py light 393`（約 1 分鐘） |
| 電腦版只有一頁介紹：每一頁都轉過去、QR 讀得回網址、手機和平板不受影響 | `CAD_BASE=http://127.0.0.1:埠 pcpage.py`（約 40 秒，要 OpenCV） |
| 手機一律直的（轉橫蓋住、不重畫、轉回來一樣；鍵盤、平板、電腦不蓋） | `CAD_BASE=http://127.0.0.1:埠 portrait.py`（約 1 分鐘） |
| 桿弟：一條路＋不等 GPS（成績、影片、關於頁有權限就預先定位、切背景停；桿弟用存著的位置先畫；＋不等定位：「定位中」→ 新定位填上／20 秒用最後一個；重開 App 回到上次那一頁；影片頁開相機時停；以前貼進來的按鍵點照樣讀得到） | `CAD_URL=http://127.0.0.1:埠/reports/caddie.html gpswait.py light 393`、`… dark 360`（約 1.5 分鐘） |
| 桿弟：果嶺前緣、後緣（遠的只寫旗桿、打得到果嶺改寫前後、越走越近、果嶺上不寫） | `greenfb.py dark 393`、`greenfb.py light 360` |
| 桿弟：整場重演（12/1 楊梅 18 洞真實 GPS 與球桿，照「打完按＋→坐車→走到球邊→記成績」做，最後匯出匯入逐洞比對，約 10 分鐘，先告訴使用者） | `fullround.py dark 393`、`fullround.py light 360` |
| 桿弟：一洞完整走一遍給人看（發球台按＋、選桿提示、坐球車往前距離跟著變、記成績提示下一步、取消），每一步截圖在 `/tmp/golf_tests/walk_*` | `walkthrough.py dark 393`、`walkthrough.py light 360` |
| 桿弟：情境與規劃（沒有正式／預覽／補登可選、規劃＝這座球場每一洞一份跟著球場不帶日期、換日期還在、記錄模式還沒打的洞照規劃畫＋打了第一桿收起、清掉一洞、從成績打開過去的一場、重開停在那一場、去規劃別的球場回到今天、舊預設路線搬進規劃） | `CAD_BASE=http://localhost:埠 plan.py light 393`、`plan.py dark 360`（印出 OK／BAD，最後一行要是「全部通過」） |
| 桿弟：上場最精簡的用法（手動換洞、發球台按＋、走路只動藍點、記成績自動補桿、拖圈） | `manualhole.py dark 393`、`manualhole.py light 360` |
| 桿弟：今天（記錄）／規劃自動切換、補記的日期、補記估位置、記錄不估 | `modes.py dark 393`、`modes.py light 360`（印出 OK／BAD，最後一行要是「全部通過」） |
| 桿弟：定位、鎖定 | `flow2.py`、`lock.py`、`manual.py`（定位全錯也要記得下成績） |
| 成績 → 場次明細「在桿弟看這一場」（14 天內／40 天前只在 mi-caddie-rounds／只在 mi-hist／看作者資料用預覽、從指定的洞開始／打開不改不蓋 ed／球場對不上） | `REO_URL=http://127.0.0.1:埠/reports/ reopen.py light 393`、`… dark 393`、`… light 360`、`… light 1280`（約 2 分鐘） |
| 桿弟：訊息、上方按鈕、版面 | `msgplace.py dark 393`、`msgplace.py light 360`（訊息不擋重點、點旁小字）、`msgx.py`、`tabs.py`、`tl.py`、`cs4.py`、`pc.py`（電腦版） |
| 桿弟：縮放、球洞圖 | `pinch.py`、`sweep2.py`（全部球洞跑一遍）、`ym.py`（楊梅 18 洞截圖） |
| 切頁籤預先抓（閒下來才抓另外幾個頁籤的 HTML、影片頁和省流量不抓）；量切頁籤的速度 | `PF_URL=http://127.0.0.1:埠/reports/ prefetch.py`；`TS_PORT=埠 tabspeed.py cold|warm 4 4g`（環境變數見檔頭） |
| 場次頁、回顧、開球 | `site_maps.py`、`states.py`、`roundmap.py`（開球散布圖）、`review.py`（回顧：失誤清單、多花的桿數、看作者資料用預覽打開桿弟） |
| 測試紀錄 | `logtop.py` |
| 整場回放（很久，先告訴使用者） | `synth.py 楊梅`（合成整場，約 5 分鐘）、`sim.py <Garmin 球場名關鍵字> <簡稱>`（用過去實際的座標回放，一場 2 到 7 分鐘） |

重構（改程式結構、不改功能）時，另外要比對網頁輸出：改之前先存一份 `reports/` 和 `data/processed/golf.db`，改完重建後逐字比對，只有「產生時間」可以不同。

`archive/tests/` 是測舊版畫面的測試（按鈕已經拿掉或改過），不用再跑。

## 權限只問一次（`tests/permhint.py`）

`[SWING_PORT=埠] python3 tests/permhint.py [dark|light] [寬度]`（約 1 分鐘）：影片頁開相機、回主畫面來回三次只要一次 getUserMedia（除錯紀錄「相機權限」寫沿用）、關掉之後才再要；相機被拒絕、桿弟定位被拒絕時那一行「設定 → App → Safari → 網站設定 → … → 允許」。改相機的開關、權限、定位錯誤處理要跑。

## 每一個會詢問的地方（`tests/askall.py`）

`CAD_BASE=… python3 tests/askall.py [light|dark] [寬度]`（約 1.5 分鐘）：桿弟、成績、關於每一個會問的地方都真的走進去（21 種，編號照 2026-12-24 的桿弟總圖），核對標題、按鍵、顏色、置中、不截斷，點外面不關，按「取消」之後存的資料一個字都沒變；地圖上的小卡片另外看不蓋到那個點、不壓到建議框、不會自己消失。新增或改了詢問、改 `ask.js`、`placeMsg` 要跑，新的詢問要加進去。影片頁的在 `swing_cards.py`。

## 錄影頁的流程（`tests/swing_flow.py`）

`python3 tests/swing_note.py 影片.y4m [dark|light] [寬度]`（約 1.5 分鐘）：備註——相機畫面上沒有「備註」、回看上緣打開的卡片由上到下球桿、次數、三行高的描述、唸一句自動認球桿和次數、暫存區和回看看得到、存出去的 `MIsw` 有 `note`／`club`／`cnt`。句子怎麼認：`node tests/note_node.js`。

`python3 tests/swing_cards.py 影片A_z70.mp4 影片B.mov [沒有人的.mp4] [dark|light] [寬度]`（約 2 分鐘，用 Chrome）：主畫面三顆、範例影片滿版、「＋ 相簿」一次加好幾支（進度、重複、壞檔、重新載入）、長按選起來、選取時的「刪除｜存檔（N 段）」、同一種白卡片、存哪一種、只存第 N 桿、刪一桿和復原、備註、「關於 → 實驗室」。改暫存區、對話框、回看的存刪要跑。（`tests/swing.py` 給影片時的介面檢查是舊版面的，2026-12-15 之後沒有跟著改，只看它的算法部分。）

`python3 tests/swing_flow.py 影片.y4m [dark|light] [寬度]`（約 4 分鐘）：錄完留在相機、自動存進影片庫、左下角縮圖、暫停時「繼續錄影／結束」、連錄不重新要相機、瀏覽頁面（卡片、選取、刪除、3 天自動清）、**返回的每一條路**（縮圖 → 回看 → 相機；從相機進清單 → 回看 → 清單 → 相機；主畫面 → 清單 → 回看 → 清單 → 主畫面）、錄影中重新載入（錄影保險自己放進影片庫，有縮圖、幾桿，回看是「返回」）。改相機、影片庫、回看的返回要跑。

`python3 tests/swing_mem.py rec 影片.y4m 秒數 [--norec] [--cfg JSON] [--pause 錄,停] [--max 秒] [--disk] [--gpu]`（量手機的情況一定要加 `--gpu`：沒有顯示卡時網頁從相機取格就固定多約 500 MB，2026-12-18）／`python3 tests/swing_mem.py stop 分段的錄影.mp4`：錄影中、停止到存好、之後各段的記憶體最高（Chromium 每個程序的 USS），用法和做測試檔的方法在檔案開頭。改停止、存檔、錄影中計算要跑，前後比過（`--pause` 每錄幾秒暫停幾秒，`SWING_PAGE` 指定另一份頁面比改版前後）。

`python3 tests/swing_libfix.py 分段的錄影.mp4`（約 1 分鐘）：照 iPhone 的壞法做一份錯位的原始錄影塞回影片庫，重新載入後 `LIB.file()` 要撿回來修好、正常的不動。`node tests/mp4sane_node.js 影片…`：檔案內容對不對得上檔頭（`SWING.mp4Sane`）。改影片庫存讀、錄影保險、剪接要跑。

`python3 tests/swing_recfile.py [影片.y4m]`（約 2 分鐘）：錄影直接寫進 OPFS 的檔（`recstore.js`）：影片庫記檔名不另存、讀回來對、連錄兩段各一個檔、刪一段檔跟著刪、錄影中重新載入用同一個檔救回來、`swing_cfg.recFile: false` 照舊。改錄影保險、影片庫的存讀刪要跑。量記憶體用 `swing_mem.py … --disk`（不加是無痕，IndexedDB、OPFS 都算在瀏覽器程序的記憶體）。

`python3 tests/swing_recfail.py 影片.y4m [編號,…]`（約 5 分鐘）：儲存空間出問題時錄影不能默默不見（`docs/2026-12/2026-12-22_錄影到一半跳掉.md`）：沒有 OPFS、寫不進去、錄到一半空間滿、寫檔的把手斷一次、IndexedDB 打不開／沒有回應／錄到一半斷線、只剩檔案的錄影自己回來、按返回不會弄丟、空間快滿先刪存過的、刪掉的不會回來、停了馬上又錄。`THEME`、`VW` 換深淺和寬度，`SHOT` 存截圖。

`python3 tests/swing_hold.py 影片.y4m [log|lib|rec|opfs]`（約 3 分鐘）：另一頁（換頁後被凍起來的）佔住資料庫或錄影檔時，照樣錄得到、關於頁不是 0 行、那一頁關掉之後都回來。

`python3 tests/swing_soak.py 影片.y4m [段數] [每段秒數] [間隔] --gpu`（8 段約 4 分鐘）：打開時有一段要救，馬上連錄很多段：錄影中沒有別的東西在跑、每一段都讀得到、記憶體不跟著段數一直變大。

## 點進去馬上看得到、刪除馬上消失（`tests/swing_open.py`）

`python3 tests/swing_open.py 影片.y4m [dark|light] [寬度]`（約 4 分鐘，用 Chrome、CPU 放慢 4 倍；影片每 13 秒內要有一次完整的揮桿）：沒有揮桿的錄影、背後還在找揮桿時點開／播放／返回／換段／刪除、剛錄完和存檔中就刪、檔案刪不掉、刪到一半網頁被關掉、刪完馬上錄、從相機縮圖打開的「‹」「›」。改 `open.js`、`lib.js` 的刪除要跑。

## 刪除影片（`tests/swing_libdel.py`）

`python3 tests/swing_libdel.py 影片.y4m [dark|light] [寬度]`（約 1.5 分鐘）：瀏覽頁長按卡片（按多久都一樣）、右鍵選起來、多選、返回先離開選取、回看工具列的「刪除」、刪掉還在背景算軌跡的那一段。改 `lib.js` 的瀏覽頁、回看最下面那一排要跑。

`python3 tests/swing_libsave.py 影片.y4m [dark|light] [寬度]`（約 1.5 分鐘）：暫存區選取 → 存檔（原始檔案／全部桿，一段一段或合成一個檔、模擬手機的分享選單）、長按 → 存檔、回看上緣的錄影時間、「全段」（刻度上的時間、最下緣的進度條）、備註、存大檔先騰記憶體（`saveBigMB` 設極小）（影片庫、卡片、`MIsw.note`、除錯紀錄不寫內容）。改暫存區的存檔、回看上緣、揮桿清單要跑。

## 選人（`tests/who_node.js`、`tests/swing_who.py`）

`node tests/who_node.js`（1 秒）：分人的純計算，假的人和光線：光線會變、中途換上衣、只有一個人、五個人、找不到人的那一桿。

`python3 tests/swing_who.py 影片A_z70.mp4 影片B_z70.mp4 … [light|dark] [寬度] [--prof 資料夾] [--ids 結果.json] [--nosave]`（用 Chrome；第一次加影片一段約一分鐘，`--prof` 留著瀏覽器資料夾下次不用再加）：從「＋ 相簿」走到存出一支。`--ids` 的結果用 `scripts/swing_who/cmpweb.py` 和標準答案逐桿比。

`python3 tests/swing_keepall.py [dark|light] [寬度] [only=123]`（約 4 分鐘，用 Chrome，影片用網站的範例影片）和 `node tests/shotfix_node.js`（不到 1 秒）：影片不能默默少一桿——舊檔最後一桿的結尾是 null 也存得到、「已存」只標真的放進去的、刪掉的一桿重開不復活、漏掉的姿勢補回來、空間不夠不錄、長按時清單重畫。改 `clip.js` 的剪接、`lib.js` 的存檔／刪除／檢查一段、錄影的空間要跑。

`CAD_BASE=… python3 tests/openshot.py [light|dark] [寬度]`（約 1.5 分鐘）：上場中每次打開都問「新增擊球點／取消」——每一頁、App 重開、三張圖卡、記完成績換下一洞、後九還沒選、果嶺上多按的對到推桿、沒按就不記。改 `openshot.js`、`caddie.js` 的 `plusAdd`／`oqAt`／記成績要跑。

`python3 tests/swing_wheel.py [影片]`（約 1 分鐘，用 Chrome）：回看的滾輪慢滑一格一格、快滑快轉（全段、一桿、往回），點「全段」不自己播，球速單位照設定。改 `review.js` 的滾輪要跑。

`python3 tests/swing_trace.py`（幾秒）：軌跡的畫法——剛飛出去線和火球都清楚、快落下時前面的尾巴不見、沒有影子線、落地後只剩白圈。改 `trace.js` 要跑。

`python3 tests/swing_nospeed.py [dark|light] [寬度]`（約 2 分鐘，用 Chrome，影片用網站的範例影片）：球速量不準的那一桿——回看的資訊列、存出去的影片、片尾總表三個地方都寫「約 160」「—」「—」，字不截斷。

`python3 tests/swing_print.py [dark|light] [寬度] [--ref 改之前那一份的埠]`（約 3 分鐘，用 Chrome，影片用網站的範例影片）：存檔卡片的齒輪「印在影片上」——每個開關各關一次、真的存一次檔，只有那一塊不見；預設全開和改之前一樣；「只有揮桿」不受影響；重新載入設定還在、讀壞當全開。改 `export.js`、`ui_base.js` 的 `numPaint`／`whenPaint` 要跑。

`node tests/clip_join.js 輸出.mp4 原檔A t0-t1[,…] 原檔B t0-t1 …`（幾秒）：`SWING.mp4Join` 把幾段剪好的檔接成一個：每個封包都在原檔裡、解得開、影像聲音長度對得上、MIsw 讀得回來；格式不同回「格式不同」。改 `clip.js` 的剪接、接檔要跑。

`node tests/pose_node.js`（1 秒）：實驗室的「姿勢」（`pose.js`）純計算的部分，用合成資料：鏡頭位移、人形的邊、雙手的路徑、挑哪一件事講。

`python3 tests/swing_stepnav.py 影片.y4m [dark|light] [寬度] [選影片用的短 mp4]`（約 3 分鐘，用 Chrome）：回看的「‹」「›」換影片（上一段／下一段，停在第 1 桿；最早、最新那一段收起來；播放中按一下就換）、返回在揮桿清單那一排的最右邊、開「姿勢」時小卡不壓到別的鍵、選影片進來的沒有 ‹ ›。改回看的導覽要跑。

## 相機傾角（`tests/swing_tilt.py`）

`python3 tests/swing_tilt.py 影片.y4m`（約 1.5 分鐘）：用假的 `devicemotion` 事件驗證 `tilt.js`：純計算（直式、俯仰、正負號相反的瀏覽器、橫式、歪斜、不合理的值）和整條流程（假相機錄 6 秒，傾角有沒有寫進影片庫和檔案的 `MIsw.tilt`；拒絕權限、亂數值時不寫而且錄影照常；暫停過的錄影每一段各自的仰角、不混到暫停時放低的）；舊的檔（每秒一筆、只有整段一個、在相簿剪過）怎麼讀。改 `tilt.js`、開相機的點按、存檔的中繼資料要跑。

`node tests/tiltimg_node.js`（幾秒，合成）：從背景的移動補回仰角（`tiltimg.js`），搬、轉、換人站都量得回來；`node tests/tiltimg_node.js 影片 仰角中位數/標準差 0.7 擊球秒,…` 看一段真的影片每一桿補出幾度。

## 錄影中先算軌跡（`tests/swing_trajrec.py`）

`python3 tests/swing_trajrec.py 影片.y4m 錄幾秒 至少幾桿 [--cpu 4] [--off] [--in]`（2026-12-18 起錄影中不算、停止後才算，`--in` 測原本錄影中就算的 `tjRecIn`）：假相機播一段 1080p 的實拍（`ffmpeg -ss 10 -t 32 -i 原檔.mp4 -pix_fmt yuv420p -r 30 x.y4m`，約 3 GB），錄完按停止。印出停止那一刻已經算好幾桿、每桿幾毫秒、錄影每秒錄到幾格（除錯紀錄「錄影中先算軌跡」），進回看每一桿按「軌跡」到出現幾毫秒，再清掉從整個檔重算一次比對（球速、距離要一樣）。`--off` 關掉錄影中先算當對照。這台機器的假相機是軟體壓縮，`--cpu 4` 時錄影本身就掉到每秒十幾格，只能看「掉格時有沒有自己停下來」。

## 揮桿頁：開相機錄（`tests/swing_cam.py`）

用 Chromium 的假相機測「開相機 → 錄 → 停 → 同一套分析」。不帶參數用內建假畫面（沒有人，應該不收）；帶一個 `.y4m` 和桿數，拿實拍當相機畫面。真的手機相機給幾格、記憶體夠不夠，這個測試測不到。

- `node tests/ball_late.js`：追球（`ball_late.js`）的合成測試，不需要影片：三種球配回來的球速、仰角要對；沒有球、球只看得到 0.15 秒都不能畫。約 7 秒。
- `node tests/ball_node.js [名稱…]`：離線把 `data/swing/` 的影片餵給找球和追球（要有 `data/swing/ball_model/tracks_*.json`，資料不進版控）。只是近似，驗收以瀏覽器的 `scripts/ball_model/dump_tracks.py` 為準。

- `python3 tests/swing_lens.py`：錄影頁的鏡頭選擇和相機自檢。用假的相機模擬九種手機（沒有變焦、中文／英文／認不得的鏡頭名稱、開相機時就能帶變焦、變焦後畫面被縮小、方向對不上、設變焦出錯），檢查挑到的鏡頭、球的位置、失敗時有沒有退回一般鏡頭。約 1 分鐘。改相機、鏡頭的程式要跑。

## 軌跡（`tests/traj_node.js`、`tests/swing_traj.py`）

- `node tests/traj_indoor_node.js`：室內切球的合成測試，不用影片、約 1 秒（2026-12-22）：有手機仰角時天花板、草皮墊的邊不影響地平線；球離開的那一格不被起桿時移走的桿頭騙；球碰到牆彈回來之後的點不用。
- `node tests/avpause_node.js`：暫停再繼續的錄影，重排時丟掉聲音多出來的無聲封包（`ball.js` 的 `SWING.pauseGaps`、`defragPlan`，2026-12-25），合成、不到 1 秒；給一個分段的錄影就印出丟了哪幾個封包、寫出重排後的檔。改重排要跑，另外要確認沒有暫停的檔逐位元不變。
- `node tests/firstswing_node.js`：先揮兩下再打、上桿短的全揮桿、剛按錄影就打、暫停過的錄影一段一段找、擊球聲（2026-12-25），約 1 秒：姿勢用球場 7 段開頭的數字（`fixtures/compact_1225.json`，沒有影像），聲音和取捨用合成的。改了 `core.js` 的找揮桿、`hitchk.js` 的 `SWING.sndLevel`／`SWING.hitPost` 要跑。
- `node tests/traj_land_node.js`：地平線和落點（`TJ.turf`、`TJ.gap`、`TJ.land`）的合成測試，不用影片、約 2 秒（2026-12-25）：平的球道地平線用球道盡頭、落點不動；高台三桿洞落點挪到果嶺、多幾碼；被近處的草擋住、在樹影裡的不挪。
- `node tests/traj_steady_node.js`：手持、被震到的畫格先扶正，合成測試、不用影片、約 2 秒（2026-12-24）：沒動的一個位元都不碰；動了的搬回原位；震動的腳架認得出來；第二段的畫格接著用同一個基準。改了 `traj_phys.js` 的 `TJ.shake`、`TJ.unshake`、`TJ.steadyAll` 要跑。
- `node tests/traj_curve_node.js`：彎的球的合成測試，不用影片、約 3 秒（2026-12-23）：左右曲的側旋、初速配得回來；直球和只看到幾格的不能憑雜訊長出側旋；人在畫面中間轉身不能當成鏡頭在動、真的晃（移動＋轉）要量得到；球的直徑量得準。改了 `traj_phys.js` 要跑。
- `node tests/traj_spot_node.js`：「沿曲線再往後追」找球的那一步（`TJ.spot`）的合成測試，不用影片、不到 1 秒（2026-12-24）：亮的、暗的小球找得到、差半個像素以內；只有雜訊、只有這一格才有的一條線、一大片變亮、一直都在的亮點、貼著畫面邊都不算；同樣的輸入每次一樣。整段的效果要用 `scripts/traj/study/run_set.sh` 整組跑、`cmp.py` 逐桿比。
- `node tests/traj_wedge_node.js`：短切被當成鐵桿的合成測試，不用影片、約 3 秒（2026-12-24）：鐵桿的站姿、只看到 0.6 秒的 50 碼小揮不能寫成一百多碼，全揮的鐵桿照樣配得回來，資料定不出初速就不寫距離；曲線飛出「球附近那一塊」會加寬、座標跟著改。改了初速的常態、`fitPhys`、`TJ.widen` 要跑；真的影片用 `node scripts/traj/study/early.js all.json`（只重配、幾秒鐘）看「只看前 0.6 秒猜得準不準」。
- `node tests/traj_stack_node.js`：「沿線疊加」（`TJ.stackWin`）的合成測試，不用影片、幾秒（2026-12-25）：一格只有 2.5 倍雜訊的亮球、暗球找得到，離真的位置 2 像素以內；球旁邊有慢慢移動的球桿也找得到；只有雜訊、只有球桿、一直都在的亮點、一大片變亮都不收。
- `node tests/traj_seek_node.js`：「先猜整條線再看畫面」（`traj_seek.js`）的合成測試，不用影片、約 10 秒（2026-12-25）：只比背景暗五階、前面被人擋住、中間漏幾格的球找得到，線離球 2 像素以內；同樣的畫面沒有球、只有會閃的樹枝和走動的人就沒有線。
- `node tests/traj_long_node.js`：打很遠的一號木（2026-12-25），合成、約 10 秒：初速 72–80 m/s 看得到 1 秒以上就要寫碼數、差一成以內；只看到 0.3 秒的不能標「量到的」；只看到一下子又超過常態 1.35 倍的照舊不寫。
- `node tests/traj_speed_node.js`：球速、起飛角可不可信（2026-12-27），合成、約 2 秒：飛行模型對公開的 TrackMan 平均、焦距全站同一個、物理限制（低平的一號木、300 碼的要留著，不可能的組合不寫）、球速什麼時候不寫、樹梢不是球。
- `node tests/traj_low_node.js`：打頂、貼著地飛的低球（2026-12-27），合成、不到 1 秒：上旋的球每一格都配得上、不寫碼數；平常倒旋的低球不能被當成上旋
- `python3 tests/swing_lag.py 有揮桿的影片.mp4`：錄影中的姿勢和檔案對時（2026-12-27），約 1 分鐘：把姿勢的時間往後挪 0.045 秒，要量得出來、擊球時間回到檔案的、第二次不再挪
- `node tests/traj_level_node.js`：相機仰著、歪著拍（`TJ.levelOf`）的合成測試，約 1 秒（2026-12-25）：仰 8° 的切球配得回初速和起飛角；歪 5° 的直球不會長出側旋；全揮桿、沒有歪的一個數字都不動。
- `node tests/traj_again_node.js`：先追到噴起來的草皮時，拿掉再找旁邊的球（`TJ.again`），約 1 秒（2026-12-25）。
- `node tests/traj_launch_node.js`：「出手的那幾格」（`traj_launch.js`）的合成測試，不用影片、約 5 秒：淡淡的拖影只露出 5 格要找得到、方向差 1° 以內；只有會動的身體和球桿時不能找到東西。
- `node tests/traj_node.js 資料夾… [--auto] [--json 檔]`：純計算的 `SWING.traj`（`src/web/swing/traj*.js`）對 `scripts/traj/dump_bin.py` 倒出來的一桿（原解析度灰階畫格）跑，印每一步花多久、追到幾點、初速、起飛角、距離；`--auto` 不給答案的球位，讓程式自己找。改了算法、拿掉或加上任何一步，都要整組跑過、和上一次比。
- `python3 tests/swing_traj.py 影片.mp4 [截圖資料夾] [--max N] [--cpu N] [--json 檔]`：在瀏覽器開一段影片、每一桿按「軌跡」，印結果和每一步的時間、截圖（要先開 `python3 -m http.server 8765`；影片用 `data/swing/.acc/` 轉好的）。一段 1–3 分鐘。

- WebAssembly（`traj_wasm.js`）：`node scripts/traj/wasm/cmp.js prodj,prod,prodw 倒出來的資料夾/*/` 比 JS／SIMD／純量三種逐桿結果（最後一行「結果不同 0 桿」才算過）；`tests/swing_traj.py` 的 `fc` 欄寫用了哪一種，`--nowk` 測頁面上算的那條路。改 `kern.ts` 後跑 `scripts/traj/wasm/build.sh` 重建、寫回 `traj_wasm.js`。

## 除錯紀錄留一整天（`tests/dbglog_node.js`、`tests/swing_dbglog.py`）

`node tests/dbglog_node.js [影片.mp4]`：限頻、上限、`since()`（寫進影片檔的那一段）、除錯模式關著不記；給了影片再測 `mp4Cut` 帶紀錄 → `mp4Log` 讀回一致、沒有紀錄不寫 `MIlg`、再剪一次接在後面、影像聲音的範圍不變。
`python3 tests/swing_dbglog.py [影片.mp4]`（約 1 分鐘，自己開一個假的接收端）：關著不記、不寫進檔案；開著寫一萬多行不卡、重新整理還在、過期的會清、複製得到全部、存出去的檔案有 `MIlg`；`#up=` 開著會送且內容完整、關著不送、接收端掛掉也導過去、不是 https 不送。
- `smallfit.py`：小台的手機（375×667、360×640、320×568）整頁等比縮小、每一頁沒有左右捲動、看過去的比賽不用滑；大手機不縮。自動測試要設 `localStorage.__fit = "1"` 才會縮。
