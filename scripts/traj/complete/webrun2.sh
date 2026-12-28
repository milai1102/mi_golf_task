#!/bin/bash
# one heavy chip clip (grass, thousands of candidates), new and old way: webrun2.sh <out dir>
W=$1; mkdir -p $W; A=/home/milai/mi_golf_task/data/swing/.acc; cd $(cd "$(dirname "$0")/../../.." && pwd); f=$(ls $A/*/*swing_20261221_1403_z70.mp4 | head -1)
SWING_PORT=8931 nice python3 tests/swing_traj.py $f --json $W/new.json > $W/new.log 2>&1 &
SWING_PORT=8931 nice python3 tests/swing_traj.py $f --cfg '{"tjNearFast":false,"tjFastCand":false}' --json $W/old.json > $W/old.log 2>&1 & wait; echo done > $W/_done
