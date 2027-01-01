#!/bin/bash
# 打開「回報問題」的收件（說明在 server.py）：open.sh [幾小時，預設 3；always＝一直開著]。網址、網站在 data/config.json 的 sendup，通道（Cloudflare Tunnel）指到本機的 8530。關掉用 stop.sh
# 上限：記憶體 1.5 GB、CPU 兩顆、行程 96 個，超過只有收件的停，主機不受影響（systemd 使用者範圍；沒有 systemd 的電腦只剩 jail.py 自己的上限）
D=$(cd "$(dirname "$0")" && pwd); R=$(cd "$D/../.." && pwd); BOX=${SENDUP_BOX:-$HOME/golf_private/sendup}; PORT=${SENDUP_PORT:-8530}; RUN=$HOME/.cache/mi_sendup; mkdir -p "$BOX" "$RUN"; chmod 700 "$BOX" "$RUN"
[ -f "$RUN/pid" ] && kill -0 "$(cat "$RUN/pid")" 2>/dev/null && { echo "已經開著"; exit 0; }
ss -ltn | grep -q "127.0.0.1:$PORT " && { echo "$PORT 有別的程式在用（舊的上傳頁還開著？先關掉）"; exit 1; }
FROM=$(/usr/bin/python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sendup"]["origin"])' "$R/data/config.json") || exit 1
if [ "${1:-}" = always ]; then
  # 交給 systemd：當掉自己再開；--hours 24 讓它每天重新啟動一次（計數、紀錄檔的行數歸零）。上限和下面一樣，沒有 systemd 就不開
  U=$HOME/.config/systemd/user; mkdir -p "$U"; cat > "$U/mi-sendup.service" <<UNIT
[Unit]
Description=mi_golf_task 回報問題的收件（一直開著；每 24 小時自己重新啟動一次）
StartLimitIntervalSec=600
StartLimitBurst=10

[Service]
ExecStart=/usr/bin/python3 $D/server.py $BOX --origin $FROM --port $PORT --ver-file $R/VERSION --hours 24
Restart=always
RestartSec=5
MemoryMax=1500M
MemorySwapMax=0
CPUQuota=200%
TasksMax=96
OOMPolicy=continue
StandardOutput=append:$RUN/log
StandardError=append:$RUN/log

[Install]
WantedBy=default.target
UNIT
  systemctl --user daemon-reload && systemctl --user enable --now mi-sendup.service; sleep 3
  systemctl --user -q is-active mi-sendup.service && tail -1 "$RUN/log" | grep -q "關著" && { echo "開了，一直開著。收到的在 $BOX"; exit 0; }
  echo "沒有開起來"; tail -5 "$RUN/log"; exit 1
fi
LIM=(); systemd-run --user --scope -q /usr/bin/true 2>/dev/null && LIM=(systemd-run --user --scope -q -p MemoryMax=1500M -p MemorySwapMax=0 -p CPUQuota=200% -p TasksMax=96 -p OOMPolicy=continue)
[ ${#LIM[@]} = 0 ] && echo "沒有 systemd，記憶體上限只剩程式自己的"
nohup "${LIM[@]}" /usr/bin/python3 "$D/server.py" "$BOX" --origin "$FROM" --port "$PORT" --ver-file "$R/VERSION" --hours "${1:-3}" >> "$RUN/log" 2>&1 & echo $! > "$RUN/pid"
sleep 2; kill -0 "$(cat "$RUN/pid")" 2>/dev/null && tail -1 "$RUN/log" | grep -q "關著" && echo "開了，${1:-3} 小時後自己關。收到的在 $BOX" || { echo "沒有開起來"; tail -5 "$RUN/log"; exit 1; }
