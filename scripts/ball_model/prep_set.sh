#!/bin/bash
# 測試影片轉成 720p H.264（headless Chromium 解不了 iPhone 的 HEVC；原檔不動）。
# 用法：bash scripts/ball_model/prep_set.sh data/swing   → 結果在 data/swing/.t720/<club>/名稱.mp4
# 已經轉好的跳過；檔名結尾是「 2」的（Finder 複製出來的重複檔）跳過。
cd "$1" || exit 1
for f in */*.[mM][oOpP][vV4]; do
  case "$f" in *" 2."*) continue;; esac
  d=".t720/${f%/*}"; mkdir -p "$d"; b="${f##*/}"; o="$d/${b%.*}.mp4"
  [ -s "$o" ] && continue
  ffmpeg -nostdin -loglevel error -y -i "$f" -vf "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'" -vsync passthrough \
    -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$o.tmp.mp4" && mv "$o.tmp.mp4" "$o" && echo "ok $o"
done
echo ALLDONE
