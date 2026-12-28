#!/bin/bash
# whole set offline, one node per swing: run_set.sh <meta dir> <out dir> [name fragment]   env: JOBS (default 4), TJ_NOSTACK, EXTRA (other env as "A=1 B=2")
SRC=$(cd "$(dirname "$0")/../../.." && pwd); META=$(realpath $1); OUT=$(realpath -m $2); ONLY=${3:-}; mkdir -p "$OUT"; cd /home/milai/mi_golf_task
one(){ n=$1; [ -s "$OUT/$n.json" ] && return; env TJ_SRC=$SRC/src/web/swing $EXTRA nice -n 10 /usr/bin/time -f "cpu %U" node $SRC/tests/traj_node.js $META/$n --json "$OUT/$n.json" > "$OUT/$n.log" 2>&1; }
export -f one; export OUT SRC META EXTRA
ls $META | grep -- "$ONLY" | xargs -P ${JOBS:-4} -I{} bash -c 'one {}'
python3 - "$OUT" <<'P'
import json,glob,sys,os
o=sys.argv[1]; A=[]
for f in sorted(glob.glob(os.path.join(o,"*__*.json"))):
    try: A+=json.load(open(f))
    except Exception as e: print("bad", f, e)
json.dump(A,open(os.path.join(o,"all.json"),"w")); print(len(A),"swings ->",os.path.join(o,"all.json"))
P
