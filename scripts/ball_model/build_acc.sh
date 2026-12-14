#!/bin/bash
# 第一階段驗收用的測試集：把 data/swing/<球桿>/raw/ 的原始錄影轉成 720p H.264（headless Chromium 解不了 iPhone 的 HEVC；原檔不動）。
# 用法（repo 根目錄）：bash scripts/ball_model/build_acc.sh            → data/swing/.acc720/<球桿>/<名稱>.mp4
#   名稱＝原檔名去掉副檔名，和 data/swing/truth/counts.json 的「球桿/名稱」對得上。已經轉好的跳過；檔名結尾「 2」的（Finder 複製的重複檔）跳過。
# 接著：python3 -m http.server 8765 &   python3 scripts/ball_model/eval_set.py data/swing/.acc720 data/swing/eval/<版號> --fast
#       python3 scripts/ball_model/acc_score.py data/swing/eval/<版號>
cd "$(dirname "$0")/../.." || exit 1
S=data/swing; O=$S/.acc720; n=0
for f in $S/*/raw/*.[mM][oOpP][vV4]; do
  [ -e "$f" ] || continue
  case "$f" in *" 2."*) continue;; esac
  c=$(basename "$(dirname "$(dirname "$f")")"); b=$(basename "$f"); o="$O/$c/${b%.*}.mp4"
  [ -s "$o" ] && continue
  mkdir -p "$O/$c"
  ffmpeg -nostdin -loglevel error -y -i "$f" -vf "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'" -vsync passthrough \
    -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$o.tmp.mp4" && mv "$o.tmp.mp4" "$o" && n=$((n+1)) && echo "ok $o"
done
echo "轉好 $n 段；測試集在 $O"
