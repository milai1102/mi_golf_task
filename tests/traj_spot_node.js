/* 沿曲線再往後追用的「這一格的球」（TJ.spot，2026-12-24，docs/2026-12/2026-12-24_軌跡再研究.md）：node tests/traj_spot_node.js。純計算、合成畫面，不到 1 秒：
   雜訊裡的一小團要找得到、位置差半個像素以內；沒有球、只有這一格才有的一條線、一大片變亮、一直都在那裡不動的亮點，都不能當成球 */
const fs = require("fs"), path = require("path"); global.SWING = {};
["traj.js", "traj_phys.js"].forEach(f => eval(fs.readFileSync(path.join(__dirname, "../src/web/swing", f), "utf8")));
const TJ = SWING.traj, W = 160, H = 160, N = 21, K = 10; let bad = 0; const ck = (n, ok, x) => { console.log(ok ? "OK " : "XX ", n, x === undefined ? "" : JSON.stringify(x)); if (!ok) bad++; };
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, gs = () => (rnd() + rnd() + rnd() + rnd() - 2) * 1.7;
const mk = draw => { const G = []; for (let k = 0; k < N; k++) { const g = new Uint8Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let v = 90 + 30 * Math.sin(x / 9) * Math.cos(y / 13) + 2 * gs(); v += draw(k, x, y); g[y * W + x] = Math.max(0, Math.min(255, Math.round(v))); } G.push(g); } return G; };
const near = []; for (let g = 2; g <= 9; g++) near.push(-g, g);
const blob = (x, y, cx, cy, a, s) => a * Math.exp(-((x - cx) * (x - cx) + (y - cy) * (y - cy)) / (2 * s * s));
{ const G = mk((k, x, y) => blob(x, y, 60 + 2.5 * k, 110 - 3 * k, 28, 1.2)), cx = 60 + 2.5 * K, cy = 110 - 3 * K, e = TJ.spot(G, W, H, K, cx + 3, cy - 2, 8, near, 1, 4.5); ck("亮的小球：找得到、差半個像素以內", !!e && Math.hypot(e[0] - cx, e[1] - cy) < 0.5, e && e.map(v => +v.toFixed(2))); }
{ const G = mk((k, x, y) => -blob(x, y, 60 + 2.5 * k, 110 - 3 * k, 28, 1.2)), cx = 60 + 2.5 * K, cy = 110 - 3 * K, e = TJ.spot(G, W, H, K, cx - 2, cy + 3, 8, near, 1, 4.5); ck("暗的小球（背光）也找得到", !!e && Math.hypot(e[0] - cx, e[1] - cy) < 0.5, e && e.map(v => +v.toFixed(2))); }
{ const G = mk(() => 0), e = TJ.spot(G, W, H, K, 80, 80, 8, near, 1, 4.5); ck("只有雜訊：沒有", !e, e); }
{ const G = mk((k, x, y) => k === K && Math.abs(y - 80 - 0.3 * (x - 80)) < 1.2 ? 30 : 0), e = TJ.spot(G, W, H, K, 80, 80, 8, near, 1, 4.5); ck("只有這一格才有的一條線（桿身、電線）：不算", !e, e); }
{ const G = mk((k, x, y) => k === K && Math.hypot(x - 80, y - 80) < 14 ? 30 : 0), e = TJ.spot(G, W, H, K, 80, 80, 8, near, 1, 4.5); ck("一大片變亮（樹在搖、雲）：不算", !e, e); }
{ const G = mk((k, x, y) => blob(x, y, 80, 80, 40, 1.2)), e = TJ.spot(G, W, H, K, 80, 80, 8, near, 1, 4.5); ck("一直都在那裡的亮點（地上別的球、燈）：不算", !e, e); }
{ const G = mk((k, x, y) => blob(x, y, 60 + 2.5 * k, 110 - 3 * k, 28, 1.2)), a = TJ.spot(G, W, H, K, 87, 78, 8, near, 1, 4.5), b = TJ.spot(G, W, H, K, 87, 78, 8, near, 1, 4.5); ck("同樣的輸入每次一樣", !!a && !!b && a[0] === b[0] && a[1] === b[1] && a[2] === b[2]); }
{ const G = mk((k, x, y) => blob(x, y, 60 + 2.5 * k, 110 - 3 * k, 28, 1.2)), e = TJ.spot(G, W, H, K, 5, 5, 8, near, 1, 4.5); ck("貼著畫面邊：不算、不出錯", !e); }
console.log(bad ? "有問題 " + bad : "全部通過"); process.exit(bad ? 1 : 0);
