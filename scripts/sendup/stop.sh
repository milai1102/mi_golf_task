#!/bin/bash
# 關掉「傳給作者」的收件（沒傳完的會刪掉，收好的留著）
F=$HOME/.cache/mi_sendup/pid; [ -f "$F" ] || { echo "本來就關著"; exit 0; }
P=$(cat "$F"); grep -qa sendup/server.py "/proc/$P/cmdline" 2>/dev/null && kill "$P"; rm -f "$F"; echo "關了"
