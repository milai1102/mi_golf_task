#!/bin/bash
# 建置 frameCands 核心的 WebAssembly，並把兩個 wasm（SIMD 版、純量版）以 base64 寫進 src/web/swing/traj_wasm.js。
#   npm i --no-save assemblyscript     # 0.27 以上；裝在哪裡都可以，ASC 指到 asc
#   ASC=node_modules/.bin/asc bash scripts/traj/speed/wasm/build.sh
# 改了 kern.ts 之後要重跑，再跑 node scripts/traj/speed/cmp.js js,prod 資料夾… 確認結果逐字相同。
set -e
cd "$(dirname "$0")"; ASC=${ASC:-npx asc}; T=$(mktemp -d)
$ASC kern.ts -o kern.wasm -O3 --enable simd --runtime stub --noAssert
sed '/^\/\/ ==== SIMD ====/,$d' kern.ts > "$T/kern_s.ts"
$ASC "$T/kern_s.ts" -o kern_s.wasm -O3 --runtime stub --noAssert
node -e '
const fs = require("fs"), f = "../../../../src/web/swing/traj_wasm.js"; let s = fs.readFileSync(f, "utf8");
for (const [k, w] of [["B64", "kern.wasm"], ["B64S", "kern_s.wasm"]]) { const re = new RegExp("const " + k + " = \"[A-Za-z0-9+/=]*\""); if (!re.test(s)) throw new Error("找不到 " + k); s = s.replace(re, "const " + k + " = \"" + fs.readFileSync(w).toString("base64") + "\""); }
fs.writeFileSync(f, s); console.log("kern.wasm", fs.statSync("kern.wasm").size, "kern_s.wasm", fs.statSync("kern_s.wasm").size);'
rm -rf "$T"
