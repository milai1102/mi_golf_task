#!/bin/bash
# 整組離線重跑軌跡（2026-12-24 軌跡再研究）：run_set.sh <meta 資料夾> <輸出資料夾> [程式的資料夾，預設 src/web/swing] [名稱片段]
# 每一桿一個 node（tests/traj_node.js --json），8 個平行、nice 15；已經有結果的跳過。最後合成 <輸出>/all.json
cd "$(dirname "$0")/../../.."
META=$1; OUT=$2; SRC=${3:-src/web/swing}; ONLY=${4:-}
mkdir -p "$OUT"
one(){ d=$1; n=$(basename $d); [ -s "$OUT/$n.json" ] && return; TJ_SRC=$SRC nice -n 15 node tests/traj_node.js $d --json "$OUT/$n.json" > "$OUT/$n.log" 2>&1; }
export -f one; export OUT SRC
ls -d $META/*${ONLY}*/ | xargs -P ${JOBS:-8} -I{} bash -c 'one {}'
python3 - "$OUT" <<'P'
import json,glob,sys,os
o=sys.argv[1]; A=[]
for f in sorted(glob.glob(os.path.join(o,"*__*.json"))):
    try: A+=json.load(open(f))
    except Exception as e: print("壞的", f, e)
json.dump(A,open(os.path.join(o,"all.json"),"w")); print(len(A),"桿 →",os.path.join(o,"all.json"))
P
