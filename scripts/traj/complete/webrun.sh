#!/bin/bash
# webrun.sh <out dir> [extra args e.g. --cpu 4]
W=$1; shift; mkdir -p $W; A=/home/milai/mi_golf_task/data/swing/.acc; cd $(cd "$(dirname "$0")/../../.." && pwd)
run(){ SWING_PORT=8931 nice python3 tests/swing_traj.py $A/$1 --max 3 $EXTRA --json $W/$2.json > $W/$2.log 2>&1; }
EXTRA="$@"
run driver/day_course_behind_1080__swing_20261215_0821_z70.mp4 d0821 & run hybrid/day_range_behind_1080__swing_20261222_1643_z70.mp4 h1643 & wait
run iron/day_range_behind_1080__swing_20261223_1652_z70.mp4 i1652 & run chip/day_range_behind_1080__camera_20261214_1548_z70.mp4 c1548 & wait
run chip/indoor_home_behind_1080__swing_20261222_2004_z70.mp4 n2004 & run hybrid/day_course_behind_1080__swing_20261224_1728_z70.mp4 h1728 & wait
echo done > $W/_done
