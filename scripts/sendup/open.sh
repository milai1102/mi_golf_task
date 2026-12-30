#!/bin/bash
# 打開「傳給作者」的收件（說明在 server.py）：open.sh [幾小時，預設 3]。網址、網站在 data/config.json 的 sendup，通道（Cloudflare Tunnel）指到本機的 8530。關掉用 stop.sh
D=$(cd "$(dirname "$0")" && pwd); R=$(cd "$D/../.." && pwd); BOX=${SENDUP_BOX:-$HOME/golf_private/sendup}; PORT=${SENDUP_PORT:-8530}; RUN=$HOME/.cache/mi_sendup; mkdir -p "$BOX" "$RUN"; chmod 700 "$BOX" "$RUN"
[ -f "$RUN/pid" ] && kill -0 "$(cat "$RUN/pid")" 2>/dev/null && { echo "已經開著"; exit 0; }
ss -ltn | grep -q "127.0.0.1:$PORT " && { echo "$PORT 有別的程式在用（舊的上傳頁還開著？先關掉）"; exit 1; }
FROM=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sendup"]["origin"])' "$R/data/config.json") || exit 1
nohup python3 "$D/server.py" "$BOX" --origin "$FROM" --port "$PORT" --ver-file "$R/VERSION" --hours "${1:-3}" >> "$RUN/log" 2>&1 & echo $! > "$RUN/pid"
sleep 1; kill -0 "$(cat "$RUN/pid")" 2>/dev/null && echo "開了，${1:-3} 小時後自己關。收到的在 $BOX" || { echo "沒有開起來"; tail -5 "$RUN/log"; exit 1; }
