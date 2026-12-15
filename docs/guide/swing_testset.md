# 錄影（揮桿）測試集：放在哪裡、怎麼加影片、怎麼整組跑

這份是常駐文件，跟著程式更新。驗收標準在 `CLAUDE.md` 的「錄影」一節。

## 放在哪裡（都不進版控）

```
data/swing/
  <球桿>/raw/        原始錄影（手機原檔或錄影頁「存檔 → 原始檔」），測試集就是這些
  <球桿>/*.mp4       以前切好的片段，找球模型用（prep_set.sh 轉成 .t720/），第一階段驗收不用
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
- 雲端 2 核一段 40–60 秒；整組 52 段約 45 分鐘。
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

