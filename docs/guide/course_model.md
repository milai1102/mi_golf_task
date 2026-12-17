# MI 球場簡圖格式（course model）

一座球場一個**文字檔**（`data/course_model/<簡稱>.txt`），一行寫一樣東西：發球台、旗桿、路線、果嶺、沙坑……。
座標一律是 WGS84 的「緯度,經度」，不用任何圖的像素。人用文字編輯器就看得懂、改得動；畫圖程式只要讀這一個檔，就能畫出一張球道簡圖。

為什麼不用 JSON：JSON 一個多邊形會被拆成幾十行括號，人很難一眼對上「這是第 3 洞的沙坑」；一行一樣東西的文字檔，搜尋「hole 3」就到那一洞，改一個旗桿就是改一行裡的兩個數字。讀寫都在 `scripts/course_model/fmt.py`，寫出去的檔一定讀得回來（`build.py` 每次寫完都再讀一次）。

## 一行的寫法

```
種類 [名稱] [屬性=值 …] | 座標 | 來源 可信度 | 備註
```

- 欄位用 `|` 隔開，後面的欄位可以省略。`#` 開頭是註解，空行不管。
- 座標是 `緯度,經度`，好幾個點用空白隔開。點用 7 位小數（約 1 公分），多邊形用 6 位（約 10 公分）。
- 多邊形不用把第一點重複寫在最後。
- 來源省略＝`manual`（人手打的），可信度省略＝依來源的預設（見下表）。

### 球場層級（寫在第一個 `hole` 之前）

| 行 | 意思 |
|---|---|
| `mi-course 1` | 格式版本 |
| `course 揚昇` | 簡稱（也是檔名） |
| `name 揚昇高爾夫鄉村俱樂部` | 全名 |
| `garmin 032556 …` | 對應的 Garmin 球場代碼（有的話；桿弟用它對回原本的資料） |
| `region 北台灣` | 地區 |
| `source osm \| © OpenStreetMap contributors \| ODbL 1.0 …` | 這個檔用到的來源與授權，一個來源一行 |
| `nine A cid=032541 holes=9` | 九洞分區（多區的球場）；`cid` 是那一區的 Garmin 代碼 |
| `note …` | 球場備註（例如「OSM 缺第 E8 洞」） |

### 每一洞

`hole 3 par=4 [nine=A]` 開始一洞，後面的行都屬於這一洞，直到下一個 `hole`。

| 種類 | 座標 | 說明 |
|---|---|---|
| `tee` | 1 點 | 發球台。名稱寫顏色（`tee 白 yd=339`），`yd` 是這個發球台的碼數。可以有好幾行（不同梯台） |
| `pin` | 1 點 | 旗桿（或果嶺中心） |
| `route` | 折線 | 路線：發球台 → 轉折點 → 旗桿 |
| `green` `fairway` `sand` `water` `tree` `outline` `ob` `teebox` | 多邊形 | 果嶺、球道、沙坑、水、樹林、球洞範圍（打得到的草地，外面是樹林或界外）、OB 線、發球台的範圍 |
| `todo 文字` | — | 要人確認的事（洞號、發球台、旗桿有問題），不猜 |
| `note 文字` | — | 這一洞的備註 |
| `frame size=730 k=0.7088 \| 左上 右上 左下` | 3 點 | **選用**：桿弟現在的球洞圖怎麼擺（圖的三個角的經緯度，`k` 是每像素幾碼）。只是為了讓現在的桿弟轉回來一模一樣；畫圖程式不需要 |

屬性：`fill=1`＝原本的來源沒有、程式補上的；`far=1`＝離旗桿 40 碼以外的「果嶺」（常常是發球台或別洞的果嶺，桿弟原本就只認旗桿旁邊的）。

### 來源與可信度

每一樣東西都帶來源，同一樣東西有好幾個來源時照這個順序取（前面的贏）：

| 來源 | 意思 | 預設可信度 |
|---|---|---|
| `gps` | 使用者實打的 GPS（手錶、桿弟網頁的擊球點）：發球台＝開球點的中位數 | high |
| `garmin` | Garmin 球洞圖自己描的向量、Garmin 的旗桿 | high |
| `manual` | 人手打、手改的 | high |
| `osm` | OpenStreetMap（`golf=hole／pin／green／bunker／tee／fairway`、`natural=water`） | mid |
| `scorecard` | 計分卡碼數（沿路線往回推發球台） | mid |
| `aerial_auto` | 空拍自動辨識 | low |
| `inferred` | 程式推論（直線路線、預設大小的果嶺…） | low |

可信度：`high`／`mid`／`low`。畫圖時 `low` 和 `inferred` 的東西畫虛線框，一眼看得出哪裡是猜的。

## 手打一洞的例子

`scripts/course_model/example.txt`：

```
# 手打的一洞：只有發球台、旗桿、一個沙坑、一個水池，其他讓畫圖程式自己推
mi-course 1
course 範例
name 手打的一洞

hole 1 par=4
tee 白 yd=360 | 24.88117,121.15700
pin | 24.88387,121.15566
sand | 24.88372,121.15582 24.88366,121.15594 24.88356,121.15591 24.88360,121.15579
water | 24.88220,121.15720 24.88262,121.15742 24.88275,121.15690 24.88232,121.15668 | manual mid | 左邊的池塘，大概的位置
```

`python3 scripts/course_model/draw.py scripts/course_model/example.txt 1` 畫出來：發球台在下、旗桿在上，路線是直線、球道沿路線推一條、果嶺是旗桿旁的預設大小（虛線框）、長草帶兩側是樹林，沙坑和水池照手打的位置。

## 缺的東西怎麼畫（推論的預設）

畫圖程式（`draw.py`）和合併程式（`build.py`）用同一套預設，缺什麼補什麼，桿弟在任何狀況下都畫得出來：

| 缺 | 預設 |
|---|---|
| 路線 | 發球台直線到旗桿 |
| 發球台 | 路線的起點，畫一個 18×10 公尺的發球台 |
| 果嶺 | 以旗桿為中心、長軸沿打球方向的橢圓 28×24 公尺（`build.py` 寫進檔裡標 `inferred`） |
| 球道（四、五桿洞） | 沿路線寬 30 公尺的帶子，從全長 1/3（至少 110 公尺；五桿洞 150）到果嶺前 22 公尺 |
| 球洞範圍 | 沿路線兩側各 40 公尺（三桿洞 30）的長草帶，外面是樹林 |
| 標準桿 | 照路線長推（< 230 公尺 3、< 430 公尺 4、其他 5），`build.py` 會寫一行 `todo` |

## 工具

| 程式 | 做什麼 |
|---|---|
| `scripts/course_model/build.py [played] [osm] [簡稱 …]` | 合併所有來源 → `data/course_model/<簡稱>.txt`＋`<簡稱>.report.md`（每一洞每一樣用了哪個來源、為什麼、缺什麼、要人確認什麼） |
| `scripts/course_model/draw.py 檔.txt [洞\|all] [-o 輸出]` | 畫簡圖（只讀那一個檔）：給洞號畫一洞（多區的寫 `A3`），不給畫總覽，`all` 全部畫 |
| `scripts/course_model/roundtrip.py [簡稱 …] [--route]` | 驗收：新格式轉回桿弟現在的資料（REPORT 的 holes、geo），和 `reports/caddie.html` 比；`--route` 用轉回來的輪廓重算桿弟的瞄準線 |
| `scripts/course_model/aerial.py eval [簡稱 …]` | 空拍自動找果嶺、沙坑、水的準確度（拿 Garmin 描的、OSM 當答案），結果寫 `data/course_model/_aerial_eval.json`，通過的種類 `build.py` 才拿去補 |
| `scripts/course_model/osm_region.py` | 全台分四區各查一次 Overpass，切成每座一份 `_osm/<簡稱>.json`＋盤點表 `_osm/survey.json`（球場清單 `tw_courses.csv`） |
| `scripts/course_model/osm_fetch.py 簡稱 …` | 單一球場向 Overpass 要（範圍用 `data/aerial_local/<簡稱>/info.json`） |

資料夾：程式在 git worktree 裡跑時，沒進版控的資料只在主要的工作副本裡，`common.py` 會自己找（或設 `MI_DATA_ROOT`）。

## 合併規則（`build.py`）

1. **打過的球場**：桿弟現在用的資料原樣換成經緯度（每一洞的「經緯度 ↔ 像素」仿射：`caddie_geofit()` 從實打的擊球點算的，沒有的用 `data/course_preview` 的）：
   - 發球台：實打開球點的中位數（`gps`）；開球紀錄不像開球、照輪廓估的標 `inferred`；用空拍建的球場（揚昇、第一 Palmer）是沿 OSM 路線往回推計分卡碼數（`scorecard`）。
   - 旗桿：Garmin（`garmin`）。路線：桿弟從輪廓算的瞄準線（`inferred`，可信度 mid）。
   - 輪廓：Garmin 描的向量（`garmin`）；揚昇、第一 Palmer 是空拍＋OSM 描的（`aerial_auto`）。
   - 旗桿 15 公尺內沒有果嶺的洞：OSM `golf=green` ＞ 空拍自動找（驗收通過才用）＞ 推論的橢圓，標 `fill=1`。
2. **沒打過、OSM 有路線的球場**：`golf=hole` 的洞號（`ref`，`C7` → 九洞區 C 第 7 洞）、`par`；旗桿＝路線終點 40 公尺內的 `golf=pin`（沒有就用路線終點，`inferred`）；發球台＝路線起點（附近有 `golf=tee` 可信度 mid，沒有 low）；碼數＝沿路線的長度；果嶺＝包住旗桿的 `golf=green`，沒有就推論；球道、沙坑分給最近的一洞，水、樹林可以分給好幾洞；OSM 整座都沒畫沙坑（或水）而且空拍那一種驗收通過，才用空拍補。
3. **OSM 的路線全部沒有洞號**（例如海軍）：照「上一洞終點 → 下一洞起點最近」串起來暫時編成 `X1`、`X2`…，每一洞都寫 todo。
4. **不猜，寫 `todo`**：同一個洞號有好幾條路線、路線畫反、沒有標準桿、路線長和標準桿不合、發球台落在 OSM 的樹林裡、旗桿不在 OSM 的果嶺上、使用者回報過的（`build.py` 的 `KNOWN`）；球場層級寫缺哪幾洞、有幾支旗桿沒對到路線。

## 授權與公開

- `data/course_model/` 目前**不進版控**（`.git/info/exclude`）：打過的球場含 Garmin 描的形狀（不公開），沒打過的含 OSM 衍生資料（公開的話整個檔要標 ODbL 1.0、`© OpenStreetMap contributors`）。空拍（NLSC）只拿來在伺服器上推導形狀，原圖不散布。
- 每個檔的 `source` 行列出它用到的來源與授權；要公開哪些，等使用者決定。
