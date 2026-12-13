/* 出手關卡（SWING.launchGate，src/web/swing/ball_late.js）的合成測試：不需要影片。
   用法：node tests/launch_gate.js */
const fs = require("fs"), R = __dirname + "/../", src = ["core.js", "ball.js"].map(n => fs.readFileSync(R + "src/web/swing/" + n, "utf8")).join(""), i0 = src.indexOf("const SWING"), j0 = src.indexOf("})();", i0), SWING = eval("(" + src.slice(src.indexOf("(() =>", i0), j0 + 4) + ")"); eval(fs.readFileSync(R + "src/web/swing/ball_late.js", "utf8"));
const W = 540, H = 960, hit = 1, fd = 1 / 60, T = { x: 300 / W, y: 760 / H };
let bad = 0; const check = (name, got, want) => { const ok = want ? got === "" : got !== ""; console.log((ok ? "✓ " : "✗ ") + name + "　" + (got || "過關")); if (!ok) bad++; };
const line = (n, x0, y0, dx, dy, slow, t0) => Array.from({ length: n }, (_, i) => { const k = (1 - Math.pow(slow, i + 1)) / (1 - slow); return [x0 + dx * k, y0 + dy * k, (t0 || hit) + (i + 1) * fd]; });
check("從球座往上、越走越慢的球", SWING.launchGate({ src: "tee", o: T, rw: line(12, 300, 760, -2, -28, 0.93) }, W, H, hit), true);
check("只看到出手三格（不能猜整條線）", SWING.launchGate({ src: "tee", o: T, rw: line(3, 300, 760, -2, -28, 0.93) }, W, H, hit), false);
check("往左橫掃的桿頭", SWING.launchGate({ src: "tee", o: T, rw: line(10, 300, 760, -30, -4, 0.95) }, W, H, hit), false);
check("離球座很遠的地方冒出來的點", SWING.launchGate({ src: "tee", o: T, rw: line(10, 300, 500, -2, -20, 0.93) }, W, H, hit), false);
check("來回亂跳的影子", SWING.launchGate({ src: "tee", o: T, rw: Array.from({ length: 10 }, (_, i) => [300 + (i % 2 ? 40 : -40), 700 - 10 * i, hit + (i + 1) * fd]) }, W, H, hit), false);
check("沒找到球座、只有六格", SWING.launchGate({ rw: line(6, 300, 760, -2, -28, 0.93) }, W, H, hit), false);
check("沒找到球座、一長串往上的球", SWING.launchGate({ rw: line(14, 300, 760, -2, -28, 0.95) }, W, H, hit), true);
check("擊球後很久才出現的點", SWING.launchGate({ src: "tee", o: T, rw: line(10, 300, 600, -2, -20, 0.93, hit + 0.5) }, W, H, hit), false);
check("什麼都沒找到", SWING.launchGate(null, W, H, hit), false);
process.exit(bad ? 1 : 0);
