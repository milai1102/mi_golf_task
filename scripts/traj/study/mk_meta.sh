#!/bin/bash
# 把瀏覽器整組跑的結果（tests/swing_traj.py --dbg --json）倒成離線可以重跑的 meta（--lite：不存畫格）：mk_meta.sh <瀏覽器結果的資料夾> <meta 資料夾>
cd "$(dirname "$0")/../../.."
for j in $1/*.json; do b=$(basename $j .json); n=${b#*__}; ls -d $2/${n}__1 >/dev/null 2>&1 && continue; grep -q '"dbg": {' $j || continue; /home/milai/anaconda3/envs/golf/bin/python scripts/traj/dump_web.py $j $2 --lite >/dev/null; done
ls $2 | wc -l
