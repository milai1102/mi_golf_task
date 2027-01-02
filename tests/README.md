# 網頁的自動化測試

用 Playwright（Python，無頭 Chromium）打開產生出來的網頁，照使用者的操作走一遍，印出結果並存截圖；純計算的用 node 跑。**不要靠使用者測試。**

## 怎麼跑

```
pip install playwright && playwright install chromium     # 第一次
python3 src/build_report.py                                # 先產生網站（改了資料才跑 src/update.py）
python3 -m http.server 8765 &                              # 在專案根目錄開網頁伺服器：桿弟讀 data/course_model，file:// 讀不到
mkdir -p /tmp/golf_tests                                   # 截圖存在這裡
python3 tests/tabs.py light 393                            # 跑單一個測試
```

- **改了文件、畫面上的字、檔名，或加了一份紀錄**：`python3 scripts/docs_index.py && python3 tests/docs_check.py`（幾秒，不用瀏覽器）：檔名、連結都存在，舊名稱沒留著，規則檔沒長成流水帳，選人的數字三邊一樣。
- 只跑改到的那一塊，不用整組每次都跑。寬度看 360 和 393，淺色、深色都看。
- 每個測試印出它檢查的狀態；最後一行是「全部通過」、`errs: []` 或沒有 BAD／XX 才算過。截圖要打開來看。
- 大多數測試都收 `[light|dark] [寬度]`。伺服器的埠用環境變數指定，名字看檔頭：桿弟多半是 `CAD_BASE=http://127.0.0.1:埠` 或 `CAD_URL=…/reports/caddie.html`，影片是 `SWING_PORT=埠`，其他各有一個（下面表裡有寫的照寫）。
- 影片的測試：`.y4m` 是假相機用的（`ffmpeg -i 原檔.mp4 -pix_fmt yuv420p -r 30 x.y4m`）；iPhone 錄的 H.264 要用 Chrome。測試影片在 `data/swing/`，不進版控；檔頭寫「用網站的範例影片」的不用另外準備。
- 自動測試時有幾樣東西預設不作用，要真的走就設旗標：電腦轉到介紹頁 `localStorage.__pc = "1"`、小台手機等比縮小 `__fit = "1"`、第一次開相機的說明 `__setup = "1"`；不要桿弟的三張圖卡、直接照定位進地圖 `__cad_noask`。

`cadlib.py` 是共用的小工具，不是測試：`club(pg, "H")` 按「＋」再選球桿；`mode()` 讀現在是上場／規劃／補登／過去；`plan()`、`live()`、`pick()`、`edit()`、`at_home()` 換模式、選球場、按「修改」、看是不是在三張圖卡。公開網站沒有作者的球桿樣本，要測「依紀錄」用 `author_model(D)`（從資料庫算回模型）和 `author(ctx)`（每一頁都用作者的資料當範例）。

重構（改程式結構、不改功能）的驗收是輸出逐字相同：改之前先存一份 `reports/` 和 `data/processed/golf.db`，改完重建比對，只有「產生時間」可以不同。`archive/tests/` 是測舊版畫面的，不用跑。

## 全站

| 改了 | 跑 |
|---|---|
| 任何訊息、對話框、面板的字（斷行） | `UI_BASE=…/reports/ uitext.py light 360`、`… dark 393`；WebKit（iPhone 的引擎）`/usr/bin/python3 tests/uitext_wk.py 360` |
| 會詢問的地方（`ask.js`、`placeMsg`，桿弟、成績、設定） | `CAD_BASE=… askall.py`（約 1.5 分鐘）：每一種都真的走進去，核對標題、按鍵、顏色、不截斷，按「取消」後資料沒變。新的詢問要加進去。影片頁的在 `swing_cards.py` |
| 最下面的頁籤、返回、進到裡面收起來 | `TAB_URL=… tabs.py` |
| 左右滑換頁籤 | `TAB_URL=…/reports/ tabswipe.py light 393`、`… dark 360`（各約 2 分鐘；拉出來的樣子和真的那一頁逐點比） |
| 小台的手機整頁等比縮小 | `CAD_BASE=… smallfit.py`（375×667、360×640、320×568；大手機不縮） |
| 一律直的、轉橫蓋住 | `CAD_BASE=… portrait.py` |
| 有新版自己問 | `CAD_BASE=… newver.py` |
| 切頁籤預先抓、量速度 | `PF_URL=… prefetch.py`；`TS_PORT=埠 tabspeed.py cold\|warm 4 4g` |
| 電腦只有一頁介紹（QR 讀得回網址、手機和平板不受影響） | `CAD_BASE=… pcpage.py`（要 OpenCV） |
| 打球中打開 App 直接到桿弟 | `CAD_BASE=… golive.py`：每一頁、App 重開、三張圖卡、自己切走不拉回來、錄影和存檔中不換、打完和刪掉就不換 |
| 事後補一洞：先輸入成績再拉球、在圖上一點一點點 | `CAD_BASE=… tapfill.py`：「補登」和「在家按上場」各走一遍，照順序、跳著點、點了又取消、只點一半 |
| 網站的建置 | `build_same.py`（約 5 秒）：有、沒有私人檔各建一次逐字比，`reports/` 有沒有重建，讀到私人檔會失敗（`RAW_GPS=真的 data/raw/gps` 多比一次） |

## 成績、設定、資料

| 改了 | 跑 |
|---|---|
| 統計的算法（網頁和 Python 逐數字一樣） | `python3 tests/local_ref.py > /tmp/ref.json && python3 scripts/export_personal.py --out /tmp/hist.json && node tests/local_node.js /tmp/ref.json /tmp/hist.json` |
| 桿弟的紀錄變成成績 | `python3 tests/myrounds_ref.py > /tmp/ref.json && node tests/myrounds_node.js /tmp/ref.json`；連續罰桿 `node tests/penmove_node.js`；頁面 `MYR_URL=… myrounds.py`（沒有資料時、記完自動列進來、同一場每一洞用新的） |
| 場次的回顧、開球 | `review.py`、`RM_URL=… roundmap.py` |
| 開球上不上球道 | `python3 tests/fairway_ref.py > /tmp/fw.json && node tests/fairway_node.js /tmp/fw.json`；斷網、慢網路 `FW_URL=… fwpanel.py` |
| 從成績打開桿弟（「桿弟」鍵、點回顧的洞號） | `REO_URL=… reopen.py`（約 2 分鐘：14 天內、更早的、匯入的、看作者資料時、打開不改就不變）；`REO_URL=… allopen.py`：每一場都打得開、桿數和成績頁一樣 |
| 即將上場、打球行事曆 | `sched.py` |
| 球場收集 | `COL_URL=… collect.py` |
| 用作者的資料當範例 | `authorview.py`（自己的資料一個位元組都沒變） |
| 備份 | `BK_URL=…/reports backup.py`（包了哪些鍵、清空再匯入一樣、照場合併、壞檔不動、提醒的時機） |
| 設定頁（外觀、球速、姿勢（試用）、除錯模式、關於作者、分享給球友、資料來源、版本） | `SET_URL=… setpage.py` |
| 使用說明 | `howto.py`（自己開伺服器） |
| 我的球袋（拉桿、加桿、自己打號碼、切球用；舊的資料不變） | `MB_URL=… mybag.py` |
| 按「＋」選球桿的名單＝球袋裡的（自己打的 57°、2i 也在） | `CAD_BASE=… clubpick.py [light\|dark] [寬度]` |
| 作者手機的備份檔彙整進來（`scripts/ingest_backup.py`） | `ingest_backup.py`（在 repo 的暫存複本裡跑，約 30 秒） |

## 桿弟

| 改了 | 跑 |
|---|---|
| 三張圖卡「上場｜規劃｜補登」、「回球場」、過去的比賽只能看、刪除先問 | `CAD_BASE=… caddiehome.py`（照情境從頭走一遍）、`modecourse.py`、`sheets.py`、`flow.py`；刪一場 `DEL_URL=… delround.py` |
| 第一列（模式兩個字、球場名和日期）、地圖左上角那一格 | `CAD_BASE=… modebtn.py`（加 `all`＝全部球場都量） |
| 前九後九、哪一座 18 洞、從第 10 洞開打 | `CAD_BASE=… nines.py`（約 10 分鐘，每個情境一個字母，可以只跑 `J A S P`） |
| 上場的手機版面和「錄影」來回 | `CAD_BASE=… quickcam.py [align\|layout\|others\|panel\|tee\|run\|temp\|past\|over\|swap\|cam]`（layout 約 4–6 分鐘；`tee` 規劃從發球台開始、`run` 走路時的碼數、`temp` 臨時果嶺、`past`／`over` 打完之後、`cam` 錄影來回） |
| 按「＋」預選的球位（沒畫球道的洞） | `node tests/nearfw_node.js`（約 5 秒） |
| 錄影標哪一洞（`camhole.js`） | `node tests/camhole_node.js`（真的打球位置 7 場）、`quickcam.py spot`（按「錄影」帶過去的地點）、`quickcam.py moved`（相機開著走遠） |
| 上場的建議框、上果嶺用自己的切球桿、每一洞加幾那一條 | `CAD_BASE=… liveui.py [fix\|steady\|w18\|w10\|nine\|g18\|bag\|old\|plan\|post]`（全部約 9 分鐘；`steady`＝N ON 不能先少再多）；順序 `CAD_BASE=… listup.py` |
| 整整一場從頭走到尾（中間切去別頁、重新整理、App 被關掉、定位斷掉） | `CAD_BASE=… roundday.py light 393 [南寶\|揚昇\|第一\|長庚]`（一座約 7.5 分鐘；`MI_HOLES=4` 只打前 4 洞；已知沒過的寫在檔頭）。改入口、換洞、記桿、定位、換頁要跑 |
| 打完一場：「看成績／留在這裡」 | `CAD_BASE=… roundend.py` |
| 開球忘了按，第一下就補（`teemiss.js`、`teeAuto`） | `node tests/teemiss_node.js [data 資料夾]`（真的開球點一次都不能誤判；給伺服器的 `data` 多考手錶 37 場，約 3 秒）；`CAD_BASE=… teemiss.py [light\|dark] [寬度]`（約 1 分鐘） |
| 記完成績，漏的桿補在哪裡（`fillmiss.js`、`genMissing`、`syncEst`） | `node tests/fillmiss_node.js`（和 `scripts/fill/fill.py` 逐題比，約 3 秒）；`CAD_BASE=… fillmiss.py [light\|dark] [寬度]`（約 2 分鐘）；真的差幾碼 `scripts/fill/check_page.py`（伺服器才有手錶的資料，約 1 分鐘） |
| 記一桿、改一桿、罰桿、面板的「確認／取消」 | `playlive.py`、`confirm5.py`、`insert.py`、`del.py`、`liesave.py`、`editgps.py`（面板開著時定位一直進來）、`waterlie.py`（站在水池邊不能自己多罰一桿） |
| 自己新增的球場（國外、沒有地圖）、Par・碼數・形狀、示意圖、離線打開 | `CAD_BASE=… worldcourse.py [light\|dark] [寬度]`（約 7 分鐘，`MI_HOLES=6` 第一場只打 6 洞）：假定位在蘇格蘭、紐西蘭、夏威夷、換日線旁走整場，隔天再來、換手機匯入、改名、飛航模式 |
| 上場的「＋」按一下就記好、復原、果嶺上按的那一下、補球桿三選一、記成績的數字 | `CAD_BASE=… oneplus.py [light\|dark] [寬度]`（約 2.5 分鐘）；**漏按的每一種組合**（只按開球和果嶺、發球台忘了、原地打兩桿…）補得合不合理 `node tests/misspress_node.js [幾輪]`（144 個真球場的球洞，約 1 分鐘）。上面那幾支測的是原本的面板（補登、「其他」還在用），用 `__cad_pluspanel` 打開 |
| 「果嶺」（開始推桿的位置） | `puttpt.py`；轉成場次檔 `puttpt_ingest.py` |
| 失誤的那一桿紅色 | `MI_URL=… badred.py` |
| 手動換洞、最精簡的用法 | `manualhole.py`；上場、規劃、補登的切換和位置估不估 `modes.py` |
| 規劃 | `CAD_BASE=… plandrag.py`（拖落點、放開要問、復原、上場看到同一條）；`CAD_BASE=… plan.py`（一座一份、換日期還在、清掉、舊的路線搬進來） |
| 用手指拖（規劃、過去、上場） | `CAD_BASE=… dragtouch.py`（真的觸控、處理器放慢 4 倍）；過去的比賽和補登 `CAD_BASE=… pastdrag.py` |
| 定位 | `CAD_URL=… gpsfreeze.py`（停住、兩個分頁，約 2 分鐘）、`CAD_URL=… gpswait.py`（預先定位、＋不等定位、重開回到上次那一頁）、`permhint.py`（權限只問一次、被拒絕才提示） |
| 圖錯了、沒有位置也記得下來 | `wrongmap.py`、`schemhole.py`（示意洞）、`palmer18.py`（第一 帕瑪，11、12、14 洞是示意洞）、`sunrise18.py`；讀球場檔沒有回應 `CAD_URL=… courseload.py` |
| 選桿和路線 | `hazard.py`（落點不在沙坑、水；加 `set`＝依設定的距離）、`caddieref.py`（依設定／依紀錄）、`CAD_URL=… stable.py`（從哪裡打到哪裡）、`CAD_URL=… punch.py`（樹林、長草推回球道）、`todayadj.py`（今天的狀況）、`arcs.py`（距離弧線）、`greenfb.py`（果嶺前後緣） |
| 選球場 | `picker.py`、`CAD_URL=… twlist.py`（名單跟著地圖範圍）、`twpinch.py`（兩指縮放）、`twtap.py`（放大後點得到） |
| 使用者的選擇重新載入還在 | `caddiepersist.py` |
| 空拍 | `aerial.py`（按了當場下載）、`aerflash.py`（切換不閃） |
| 球場資料的讀法 | `node tests/coursedata_node.js 舊的caddie.html`（舊的用 `MI_CADDIE_SRC=old` 建）；舊紀錄搬到阿諾／帕瑪 `mig_first.py`；換過圖框的舊紀錄 `reframe.py 紀錄檔` |
| 訊息不擋重點 | `msgplace.py` |
| 整場重演（很久，先說要跑多久） | `fullround.py`（真實的楊梅 18 洞，約 10 分鐘）、`walkthrough.py`（一洞，每一步截圖）、`synth.py 楊梅`（合成，約 5 分鐘）、`sim.py <Garmin 球場名關鍵字> <簡稱>`（要 `data/raw/gps`，2–7 分鐘） |

早期的截圖小腳本和用手錶 GPS 重播的舊測試（22 支，2026-11 底到 12 月初，找的畫面早就改掉）在 2026-12-29 搬到 `archive/tests/`：不用跑、也不用修。

## 影片：流程和畫面

| 改了 | 跑 |
|---|---|
| 相機、錄完自動存、暫停、返回的每一條路 | `swing_flow.py 影片.y4m`（約 4 分鐘；縮圖 → 看影片 → 相機、主畫面 → 清單 → 看影片、錄影中重新載入） |
| 主畫面、暫存區、「＋ 相簿」、選取、刪除、存檔卡片（有軌跡｜只有揮桿｜原始檔案）、姿勢（試用）的開關 | `swing_cards.py 影片A_z70.mp4 影片B.mov [沒有人的.mp4]`（約 2 分鐘） |
| 點進去馬上看得到、刪除馬上消失 | `swing_open.py 影片.y4m`（約 4 分鐘）、`swing_libdel.py 影片.y4m` |
| 暫存區存檔（一段、好幾段接成一支）、看影片上緣的時間、「全段」 | `swing_libsave.py 影片.y4m`；真的 iPhone 長影片用 `--real tests/fixtures/libtj_1221.json` |
| 影片不能默默少一桿 | `swing_keepall.py`（約 4 分鐘，用範例影片）、`node tests/shotfix_node.js` |
| 印在影片上（存檔卡片的齒輪） | `swing_print.py [--ref 改之前那一份的埠]`（約 3 分鐘，用範例影片） |
| 球速看不準寫「—」、距離寫「約」 | `swing_nospeed.py`（看影片、存出去的影片、最後的總表三個地方一樣） |
| 火球軌跡的畫法（`trace.js`） | `swing_trace.py`（幾秒） |
| 滑刻度：慢滑一格一格、滑快快轉；「全段」不自己播；球速 | `swing_wheel.py [影片]` |
| 換上一段、下一段的「‹」「›」 | `swing_stepnav.py 影片.y4m` |
| 影片的地點欄 | `swing_place.py [dark\|light] [寬度]`（約 40 秒） |
| 備註 | `swing_note.py 影片.y4m`；唸一句怎麼認 `node tests/note_node.js` |
| 選人（實驗） | `node tests/who_node.js`（分人的純計算）；`swing_who.py 影片A_z70.mp4 影片B_z70.mp4 … [--prof 資料夾] [--ids 結果.json]`，結果用 `scripts/swing_who/cmpweb.py` 和標準答案比 |
| 畫面大小跑掉、頁籤不見 | `VIEW_URL=http://127.0.0.1:埠/reports/ python3 tests/viewfix.py`（約 4 分鐘） |
| 收件程式的籠子（假裝被攻破，看拿得到什麼） | `/usr/bin/python3 tests/sendup_jail.py`（約 20 秒，Linux x86_64） |
| 回報問題 | `NOTE_URL=… note.py`（真的開一支收件程式、送一次；沒開、補送、換版本，約 40 秒）；收件那一端在 `sendup_server.py` |
| 用了幾次之後問「用得順嗎？」、使用步驟、統計（`uselog.js`、`scripts/sendup/feel.py`） | `FEEL_URL=… feel.py`（真的開一支收件程式，約 3 分鐘）；改了 `clog`、`dlog` 的名字要回頭看 `uselog.js` 的 `CAD`、`SW` |
| 設定裡的「喜歡哪個功能」（`about/like.js`） | `LIKE_URL=… like.py`（真的開一支收件程式，約 40 秒） |
| 回報問題裡的影片 | `sendup_server.py [App 剪出來的影片.mp4]`（收件程式：該收的收、不該收的當場刪；不用瀏覽器，20 秒）；`SWING_PORT=埠 sendup.py 影片1.mp4 影片2.mp4 [light|dark] [寬度]`（App 這一端，真的傳一次，要用 Chrome，1 分鐘） |
| 姿勢（試用） | `node tests/pose_node.js` |
| 除錯紀錄 | `node tests/dbglog_node.js [影片.mp4]`、`swing_dbglog.py [影片.mp4]` |

`swing.py`（不給影片）測找揮桿的算法；給影片時的畫面檢查是舊版面的，只看算法部分。

## 影片：錄影和檔案

| 改了 | 跑 |
|---|---|
| 開相機錄 → 停 → 分析 | `swing_cam.py [影片.y4m 桿數]` |
| 邊錄邊算姿勢 | `swing_live.py 影片.y4m 秒數 桿數 [--cpu 4] [--empty]`；和檔案對時 `swing_lag.py 影片.mp4` |
| 錄影寫進檔案、救回來 | `swing_recfile.py [影片.y4m]`、`swing_recfail.py 影片.y4m [編號,…]`（每一種存不了的狀況，約 5 分鐘）、`swing_hold.py 影片.y4m`（另一頁佔住資料庫） |
| 連錄很多段、背景工作讓開 | `swing_soak.py 影片.y4m [段數] [秒數] [間隔] --gpu`、`swing_interrupt.py 影片.y4m`（算軌跡時按下錄影） |
| 麥克風 | `swing_mic.py`（沿用的麥克風錄不到時自己重來） |
| 鏡頭選擇、相機自檢 | `swing_lens.py`（模擬九種手機） |
| 手機的仰角 | `swing_tilt.py 影片.y4m`、`node tests/tiltimg_node.js`（從背景補回仰角） |
| 記憶體 | `swing_mem.py rec 影片.y4m 秒數 …`、`swing_mem.py stop 分段的錄影.mp4`（用法在檔頭；量手機的情況一定要加 `--gpu`）；合成大檔 `swing_joindisk.py` |
| 影片庫的檔修復、讀檔失敗 | `swing_libfix.py 分段的錄影.mp4`、`node tests/mp4sane_node.js 影片…`、`swing_ioretry.py 影片.mp4 桿數` |
| 剪接、接檔、重排（不能重新壓縮） | `node tests/clip_cut.js 原檔 輸出 t0-t1,…`、`node tests/clip_join.js 輸出 原檔A t0-t1 原檔B t0-t1 …`、`node tests/swing_defrag.js 分段的錄影.mp4`、`node tests/avpause_node.js`（暫停後的聲音）、`node tests/swing_mp4audio.js 影片.mov 開始秒 結束秒` |

## 影片：找揮桿、球、軌跡（純計算，多半不用影片、幾秒鐘）

- 找揮桿：`node tests/firstswing_node.js`（先揮兩下再打、暫停過的一段一段找、擊球聲）、`node tests/hitchk_node.js`（有沒有打到球）。真的影片整組跑照 `docs/guide/swing_testset.md`。
- 錄影前找球：`node tests/stand_ball.js`（和離線版逐張比，要先跑 `scripts/ball_model/stand_ball_dump.py`）。
- 軌跡還在算就換桿、回看上面和左下角的版面：`SWING_PORT=埠 python3 tests/swing_tjswitch.py`（約 1 分鐘）
- 軌跡整組：`node tests/traj_node.js 資料夾… [--auto]`（對 `scripts/traj/dump_bin.py` 倒出來的畫格）、`swing_traj.py 影片.mp4 [截圖資料夾] [--max N] [--cpu N] [--json 檔]`（瀏覽器裡每一步的時間）、`swing_trajrec.py 影片.y4m 秒數 桿數 [--in]`（停止後先算好）。**改了算法、加上或拿掉任何一步都要整組比過。**
- 軌跡的合成測試，改到哪一塊跑哪一個：

| 檔案（`node tests/…`） | 測什麼 |
|---|---|
| `traj_speed_node.js` | 飛行模型對公開的平均、物理限制、什麼時候不寫球速 |
| `traj_curve_node.js` | 左右曲、鏡頭晃動、球的大小 |
| `traj_steady_node.js` | 手持的畫格先扶正 |
| `traj_pile_node.js` | 手持拍、球座旁邊有一堆球；球的拖影不當成球桿；剪好的檔再放進來不多一桿 |
| `traj_level_node.js` | 相機仰著、歪著拍 |
| `traj_land_node.js` | 地平線和落點 |
| `traj_spot_node.js`、`traj_stack_node.js` | 沿曲線往後一格一格找、沿線疊加 |
| `traj_seek_node.js` | 先猜整條線再看畫面 |
| `traj_launch_node.js` | 只看得到出手那幾格 |
| `traj_wide_node.js` | 打得很偏的球、飛起來的球座、太晚才看到的（飛機） |
| `traj_few_node.js` | 架在球座上、只露出兩三格就飛到身體後面的球；哪一格離開球座；隔壁的球不接；`hid` 的左右（約 2 分鐘） |
| `traj_wedge_node.js` | 短切被當成鐵桿 |
| `traj_long_node.js` | 打很遠的一號木 |
| `traj_low_node.js` | 打頂、貼著地飛的 |
| `traj_again_node.js` | 先追到草皮時拿掉再找 |
| `traj_indoor_node.js` | 室內切球 |
| `traj_fast_node.js` | 算快的寫法要和原本逐字相同 |

- WebAssembly（`traj_wasm.js`）：`node scripts/traj/wasm/cmp.js prodj,prod,prodw 倒出來的資料夾/*/`，最後一行「結果不同 0 桿」才算過；改 `kern.ts` 後跑 `scripts/traj/wasm/build.sh`。
- 第二階段的找球（現在關著，`stage2`）：`node tests/ball_node.js`、`node tests/ball_late.js`、`node tests/ball_near.js 影片 擊球秒數,…`、`node tests/launch_gate.js`。
