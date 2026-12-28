#!/bin/bash
# steadiness: the same swings under small disturbances, old (TJ_NOSTACK=1 = v527 behaviour) and new. steady.sh <names.txt> <out dir>   env JOBS
SRC=$(cd "$(dirname "$0")/../../.." && pwd); E=/home/milai/mi_golf_task/data/swing/eval/f528_complete; NAMES=$(realpath $1); OUT=$(realpath -m $2); mkdir -p $OUT; cd /home/milai/mi_golf_task
run(){ n=$1; tag=$2; shift 2; d=$OUT/$tag; mkdir -p $d; [ -s $d/$n.json ] && return; env TJ_SRC=$SRC/src/web/swing "$@" nice -n 10 node $SRC/tests/traj_node.js $E/meta340/$n --json $d/$n.json > $d/$n.log 2>&1; }
export -f run; export SRC E OUT
for ver in new old; do V=""; [ $ver = old ] && V="TJ_NOSTACK=1"
  for c in "base" "drop TJ_DROP=3" "guess TJ_GUESS=8,5" "roll TJ_ROLL=7,-5" "reenc TJ_REENC=12M"; do set -- $c; tag=$1; shift
    cat $NAMES | xargs -P ${JOBS:-4} -I{} bash -c "run {} ${tag}_$ver X=1 $V $*"
  done; done
