#!/bin/bash
# 測試集：把 data/swing/<球桿>/raw/ 的原始錄影整理成無頭 Chromium 讀得了的 MP4（原檔不動）。
# **忠於原檔**（2026-12-16，docs/2026-12/2026-12-16_軌跡加速研究.md）：原檔本來就是 H.264 的（網頁錄的都是）只重新封裝、不重新壓縮（-c copy：每一格的位元組、關鍵格的位置和手機上一模一樣）；
#   只有 HEVC 的（iPhone 原生相機）才轉成 H.264，關鍵格 30 格一個（原檔約 1 秒一個；原本沒設，8.3 秒才一個，算一桿要多解兩百多格，結果也和原檔不同）。
# 解析度、每秒格數、每一格的時間全部照原檔（使用者 2026-12-14：手機錄 1080p 就用 1080p 做所有的事，不可縮小）。
# 用法（repo 根目錄）：bash scripts/ball_model/build_acc.sh            → data/swing/.acc/<球桿>/<名稱>.mp4
#   名稱＝原檔名去掉副檔名，和 data/swing/truth/counts.json 的「球桿/名稱」對得上。已經轉好的跳過；檔名結尾「 2」的（Finder 複製的重複檔）跳過。
#   要全部重做：先把 data/swing/.acc 改名或刪掉。
# 接著：python3 scripts/ball_model/eval_set.py data/swing/.acc data/swing/eval/<版號> --fast
#       python3 scripts/ball_model/acc_score.py data/swing/eval/<版號>
cd "$(dirname "$0")/../.." || exit 1
S=data/swing; O=$S/.acc; n=0
for f in $S/*/raw/*.[mM][oOpP][vV4]; do
  [ -e "$f" ] || continue
  case "$f" in *" 2."*) continue;; esac
  c=$(basename "$(dirname "$(dirname "$f")")"); b=$(basename "$f"); o="$O/$c/${b%.*}.mp4"
  [ -s "$o" ] && continue
  mkdir -p "$O/$c"
  vc=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$f" | head -1 | tr -cd "a-z0-9")
  ac=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$f" | head -1 | tr -cd "a-z0-9")
  if [ "$ac" = aac ]; then A="-map 0:a:0 -c:a copy"; elif [ -n "$ac" ]; then A="-map 0:a:0 -c:a aac -b:a 128k"; else A=""; fi
  if [ "$vc" = h264 ]; then how=copy; V="-c:v copy"; else how=x264; V="-vsync passthrough -c:v libx264 -preset slow -crf 14 -g 30 -pix_fmt yuv420p"; fi
  ffmpeg -nostdin -loglevel error -y -i "$f" -map 0:v:0 $V $A -movflags +faststart "$o.tmp.mp4" && mv "$o.tmp.mp4" "$o" && n=$((n+1)) && echo "ok $how $o"
done
echo "轉好 $n 段；測試集在 $O"
