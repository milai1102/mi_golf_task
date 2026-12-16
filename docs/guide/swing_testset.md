# 錄影（揮桿）測試集：放在哪裡、怎麼加影片、怎麼整組跑

這份是常駐文件，跟著程式更新。驗收標準在 `CLAUDE.md` 的「錄影」一節。

## 放在哪裡（都不進版控）

```
data/swing/
  <球桿>/raw/        原始錄影，測試集就是這些。**只放網頁錄的 1080p**（錄影頁錄的原檔、或「存檔 → 原始檔」）
  old/               2026-12-16 移出去的舊測試資料（見下面「移出去的舊資料」），不算驗收
  lowq/              更早畫質不夠的 720p・6 Mbps（2026-12-15 移出）
  truth/counts.json  標準答案：{"<球桿>/<檔名去掉副檔名>": {"n": 桿數, "drop": false}}
  truth/swings.json  有的影片另外記了每一桿的擊球秒數（hits）、練習揮（practice）
  .acc/<球桿>/    build_acc.sh 只換格式（H.264），解析度、格數照原檔（可以刪掉重建）
  eval/<版號>/       每次整組跑的結果（每段一個 <球桿>__<名稱>.json）
  rename_map.tsv     舊檔名 → 新檔名的對照
```

球桿資料夾：`driver`（一號木）、`hybrid`（鐵木桿、球道木）、`iron`（鐵桿；50 碼以上的 P、A、S 桿也放這裡）、`chip`（50 碼以內，含挖起桿短切）、`mixed`（一段裡好幾支桿）、`noball`（空揮、室內沒有球：揮桿要找得到，球一條線都不能畫）。

檔名：`光線_地點_拍法__原檔名`，例如 `day_range_behind_1080__camera_20261214_1510_z70.mp4`。`bad_` 開頭＝品質差，測「不判斷」和防呆。廣角錄的 `_z70` 一定要留（程式靠檔名知道是 0.7×）。

## 加一段新影片

使用者上傳時會講「哪一支桿、揮了幾次」（例如「鐵桿 3 次」「鐵木桿 4 次，有一次空揮」），答案以這句話為準：

0. 先確認是網頁錄的 1080p（`ffprobe` 看 1920×1080、H.264，檔名 `camera_`／`swing_` 加日期時間）。手機原生相機、別人傳的、720p 的不放進測試集，放 `data/swing/old/` 當參考就好。
1. 照球桿放進 `data/swing/<球桿>/raw/`，照上面的規則改檔名（`_z70` 保留）；存完比對 md5 和上傳的一樣。
2. `truth/counts.json` 加一筆 `{"n": 揮幾次, "drop": false}`（完整的空揮也算一桿；晃桿、試揮不算）。
3. `bash scripts/ball_model/build_acc.sh`，再只跑這一段：`eval_set.py … --only <名稱片段> --fast`。
4. 切出來的桿數和答案不一樣時，先把那幾秒的畫格印出來自己看（真的空揮？走動？漏切？），看不出來才挑一兩個時間點問使用者。

使用者沒講桿數時，一般練習一段約 1 分半、3 桿；有疑問就照第 4 步自己先看。

## 整組跑

第一次在新的機器上：

```
pip install playwright && python3 -m playwright install chromium   # Linux 可能還要 install-deps
ffmpeg -version                                                     # 要有 ffmpeg
```

每次：

```
bash scripts/ball_model/build_acc.sh                                # 只轉新加的
python3 scripts/ball_model/eval_set.py data/swing/.acc data/swing/eval/v<版號> --fast
python3 scripts/ball_model/acc_score.py data/swing/eval/v<版號> [data/swing/eval/<上一次>]
```

- `--fast`：進回看就停（第一階段只切揮桿）。要跑第二階段的找球：拿掉 `--fast`，加 `--cfg '{"stage2":true}'`。
- `--only 名稱片段`、`--dirs iron,hybrid`：只跑一部分。`--cpu 4`：模擬慢 4 倍的手機。
- 已經有結果的影片會跳過；要重跑就刪掉那個 json。
- 雲端 2 核一段 40–60 秒；整組 31 段約 25 分鐘。
- `acc_score.py` 最後一張表照球桿印「找到率」「切對率」，每一類都要 ≥ 90%；給兩次以上的結果會多一欄「每次一樣」。

## 改了找揮桿的算法時

PR 前整組跑一次，和上一次的結果比，報告照球桿寫找到率、切對率、哪幾段變好變壞。只影響某一類的先用 `--dirs` 跑那一類；只是對已經切好的結果多加一道判斷的，直接拿上一次的 json 離線重跑：`node scripts/ball_model/redetect.js data/swing/eval/<次> [門檻JSON] [-v]`（幾秒鐘；那一次要用 `--samples` 跑才有姿勢樣本）。

## 錄影前找人、圈球（stand.js）

改了 `src/web/swing/stand.js` 的找人或找球時：

```
/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_cache.py --jobs 12   # 每一桿站好那一格的快取（約 10 分鐘）
/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_person_sheet.py           # 人形小圖，逐張看
/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_eval.py                # 找球三種比例（框中／框中＋附近／離譜），每一類球桿；--orange 把答案的球染成橘色再測
/home/milai/anaconda3/envs/golf/bin/python scripts/ball_model/stand_ball_dump.py && node tests/stand_ball.js   # 網頁的 ballPick 和離線的 web_pick 逐張比對（要 132/132 一樣）
```

找球的答案 `data/swing/truth/stand_ball.json`（2026-12-14 逐張看站穩那一格和擊球後 1 秒標的，球桿蓋住、出畫面的標「?」不算）。框中＝離球 < 0.08 個站姿高度（準星圈圈得到），附近＝< 0.15，離譜＝> 0.25。

驗收：找人每一類 ≥ 95%（使用者 2026-12-14）；找球報三種比例，重點是「框中＋附近」高、「離譜」接近 0（使用者：旁邊一堆球認錯沒人怪）。測試用的瀏覽器要能播 H.264：有 Google Chrome 會自動用它。

## 畫質不夠的舊影片（`data/swing/lowq/`）

2026-12-15 使用者：舊的 720p 影片（網頁錄影還是 6 Mbps 的時候錄的，球被壓縮抹掉）不要再拿來判斷。這 14 段（一號木 7、鐵木桿 2、鐵桿 3、室內切球 1、空揮 1，共 36 桿）搬到 `data/swing/lowq/<球桿>/`，轉好的檔在 `.acc_lowq/`，答案在 `truth/lowq.json`，快取在 `eval/*_lowq/`。之後新影片一律 1080p・30 Mbps（或 720p・15 Mbps 以上）。


## 相機高度的答案（`data/swing/truth/cam.json`）

使用者口述的相機高度，照錄影日期（檔名裡的 YYYYMMDD）：`{"by_date": {"20261215": {"camH": 1.6, "how": "hand"}, "20261216": {"camH": 1.2, "how": "tripod"}}}`。用途：之後驗證「程式自己估的相機高度」（身高、焦距、傾角 `MIsw.tilt`）準不準。12-14 以前的影片沒有答案，不填；之後使用者講了哪一天怎麼拍就補一筆。

## 軌跡的成績表：只有「網頁 1080p」算驗收（`scripts/traj/score.py`）

使用者 2026-12-15 深夜：「所有的測試資料都要統一到 1080p 這種錄影的水準來測試，其他的只能當參考、不能拿來做驗證。拿手機原生相機拍的影片來追蹤，那個不會發生在我們的系統裡。」

```
bash 整組跑（每一段：python3 tests/swing_traj.py 影片 輸出資料夾 --json 結果.json [--dbg]）
python3 scripts/traj/score.py <結果的資料夾> [--all] [--md]
```

- **主表**只算「網頁 1080p」：檔名有 `camera_日期_時間` 或 `swing_日期_時間`、而且寫了 `1080` 的。每一類球桿「桿數／有畫出線／其中離譜／算對／比例」，有畫出來、不離譜就算對；向使用者報告就貼這一張。
- **參考表**（不算驗收）：網頁 720p60（2026-12-14 以前的預設，已經拿掉）、iPhone 相機（`IMG_xxxx`）、其他（別人傳來的）。改算法時看它有沒有大幅變差當警訊，但不拿來決定做不做。
- 2026-12-16 起測試集只剩網頁 1080p，找揮桿的驗收也一樣只用它；`score.py` 只算 `data/swing/<球桿>/raw/` 裡還在的影片，`--old` 才把移出去的舊結果一起列進參考表。

### 還缺哪些 1080p 的影片（2026-12-15）

現在網頁 1080p 只有 31 段、53 桿：一號木 29、鐵桿 11、鐵木桿 9、練習場切球 4；室內切球、空揮、混合一桿都沒有。要補（都用錄影頁錄，一段裡同一支桿打幾球）：

1. **切球**：練習場 10、30、50 碼各 10 球以上（最好知道實際落點：對著距離牌打，告訴我是哪一塊牌）；室內短切 10 球以上。
2. **鐵桿全揮**：7 鐵、9 鐵、挖起桿各 10 球以上；打位沒有屋頂的球場或練習場最好（有屋頂的球一下就飛出畫面上緣）。
3. **鐵木桿**：再 10 球。
4. **空揮**：每種桿子各 3–5 次（確認不會畫出線）。
5. **手拿著拍和腳架各幾段同樣的球**：比相機高度的影響。

## 移出去的舊資料（`data/swing/old/`，2026-12-16）

使用者 2026-12-16：「有些測試資料已經不合時宜了，全部移到一個目錄夾裡面去，暫時也不刪掉，一段時間之後再刪掉。」

- **移出去的**：不是網頁 1080p 的原始錄影 21 段、99 桿——網頁 720p60（2026-12-14 以前的預設）6 段、iPhone 原生相機 9 段、其他來源（別人傳的、螢幕錄影）6 段；每一段都用 `ffprobe` 確認過解析度，不是只看檔名。另外以前切好的片段（`<球桿>/*.mp4`，舊的找球模型用）113 段也一起移過去。
- **放法**：照原本的 `<球桿>/raw/`、`<球桿>/` 結構放在 `data/swing/old/` 底下，檔名不變；`.acc` 裡對應的轉檔在 `old/.acc/`。對照表 `old/MOVED.tsv`（原路徑、新路徑、來源類別、解析度、每秒格數、種類、移出日期）。
- **答案**：`counts.json`、`swings.json`、`stand_ball.json`、`traj_eye*.json` 裡這些影片的條目拆到 `old/truth/` 同名的檔；拆之前的整份備份在 `old/truth_backup_20261216/`。`cam.json`（照日期）、`lowq.json` 不動。
- **什麼時候刪**：使用者說可以才刪（他說「一段時間之後」）。要放回來：照 `MOVED.tsv` 把檔案 `mv` 回原路徑、把 `old/truth/` 的條目併回去。
- **現行測試集**（2026-12-16）：31 段、53 桿——一號木 20 段 29 桿、鐵桿 6 段 11 桿、鐵木桿 4 段 9 桿、練習場切球 1 段 4 桿；室內切球、混合、空揮目前沒有，等補錄。
