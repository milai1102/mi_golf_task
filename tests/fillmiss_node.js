/* 漏記的桿補在哪裡：網頁的 src/web/caddie/fillmiss.js 和研究用的 scripts/fill/fill.py 是不是同一個答案，加上一定要對的幾種情形。
   用法：node tests/fillmiss_node.js（自己造的球洞，約 3 秒）；後面加題目檔（scripts/fill/check_js.py 用真的打球位置造的，不進版控）就比那一份。 */
const fs = require("fs"), path = require("path"), cp = require("child_process"), R = path.join(__dirname, ".."), FM = require(path.join(R, "src/web/caddie/fillmiss.js")), ok = [];
const check = (n, c, x) => { ok.push(!!c); console.log((c ? "OK  " : "BAD ") + n, c || x === undefined ? "" : JSON.stringify(x)); }, hyp = Math.hypot;
const CL = { 一號木桿: 180, 鐵木桿: 132, "8鐵": 99, A杆: 77, long: 132, drive: 180, driver: "一號木桿" };
/* 自己造的洞：直的、左彎、右彎，三、四、五桿；固定的亂數 */
let sd = 7; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647, hole = (par, L, b) => ({ tee: [0, 0], tees: [[0, 0], [3, -25]], pin: b ? [b * 0.5 * L, -0.75 * L] : [0, -L], path: b ? [[0, 0], [0, -0.55 * L], [b * 0.5 * L, -0.75 * L]] : [[0, 0], [0, -L]], par });
const play = H => { const P = H.path, S = []; let at = H.tee.slice(), n = 0; while (n < 8) { const d = hyp(H.pin[0] - at[0], H.pin[1] - at[1]), c = !n && H.par > 3 ? "一號木桿" : d > 110 ? "鐵木桿" : d > 85 ? "8鐵" : "A杆"; S.push({ p: at.map(v => +v.toFixed(2)), c }); n++; if (d < 20 || (n > 1 && d < CL[c] * 1.1 && rnd() < 0.5)) break; const r = Math.min(d, CL[c]) * (rnd() < 0.15 ? 0.4 : 0.85 + 0.25 * rnd()), t = P.length > 2 && at[1] > P[1][1] + 30 ? P[1] : H.pin, D = hyp(t[0] - at[0], t[1] - at[1]) || 1, w = (rnd() - 0.5) * 40; at = [at[0] + (t[0] - at[0]) / D * r - (t[1] - at[1]) / D * w, at[1] + (t[1] - at[1]) / D * r + (t[0] - at[0]) / D * w]; } return S; };
let Q = []; const file = process.argv[2];
if (file) Q = JSON.parse(fs.readFileSync(file)); else {
  for (let i = 0; i < 90; i++) { const par = 3 + i % 3, H = hole(par, [150, 370, 500][i % 3] + Math.round(rnd() * 40), [0, 1, -1][Math.floor(i / 3) % 3]), S = play(H), on = S.length; if (on < 2) continue; for (let t = 0; t < 4; t++) { const keep = S.filter(() => rnd() > 0.4); if (keep.length === on || on - keep.length > 6) continue; if (t === 3 && keep.length > 1) keep[0] = Object.assign({ hz: "W" }, keep[0]); Q.push([Object.assign({ on, pen: 0, shots: keep }, H), CL]); } }
  const py = "import json,sys; sys.path.insert(0, sys.argv[1]); import fill\nfor q, c in json.load(sys.stdin):\n    z = fill.fill(q, c); print(json.dumps([z['alloc'], z['p'], [x['p'] for x in z['pts']]]))";
  const o = cp.execFileSync("python3", ["-c", py, path.join(R, "scripts/fill")], { input: JSON.stringify(Q), maxBuffer: 1e8 }).toString().trim().split("\n").map(l => JSON.parse(l)); Q = Q.map((q, i) => [...q, ...o[i]]); }
let bad = 0, mx = 0; const T = []; Q.slice(0, 200).forEach(([q, cl]) => FM.fill(q, cl));
Q.forEach(([q, cl, al, p, pts]) => { const t = process.hrtime.bigint(), z = FM.fill(q, cl); T.push([Number(process.hrtime.bigint() - t) / 1e6, q.on - q.shots.length]); const d = Math.max(Math.abs(z.p - p), ...z.pts.map((x, i) => hyp(x.p[0] - pts[i][0], x.p[1] - pts[i][1]))); mx = Math.max(mx, d); if (JSON.stringify(z.alloc) !== JSON.stringify(al) || d > 1e-6) bad++; });
check(`${Q.length} 題和 Python 一樣（最大差 ${mx.toExponential(1)}）`, Q.length > 100 && !bad, bad);
const qt = (a, f) => a.sort((x, y) => x - y)[Math.floor((a.length - 1) * f)]; console.log("    少幾桿：中位／最久毫秒　" + [1, 2, 3, 4, 5, 6].map(n => { const a = T.filter(t => t[1] === n).map(t => t[0]); return a.length ? `${n}：${qt(a, .5).toFixed(2)}／${qt(a, 1).toFixed(1)}` : ""; }).filter(Boolean).join("　"));
/* 一定要對的 */
const H4 = hole(4, 380, 0), F = (on, shots, o) => FM.fill(Object.assign({ on, pen: 0, shots }, H4, o), CL), at = (y, c, hz) => ({ p: [0, -y], c, hz });
let z = F(3, [at(180, "鐵木桿"), at(315, "A杆")]); check("第一下按在第二桿：開球補在發球台、其他不動", z.pts.length === 1 && z.pts[0].tee && hyp(...z.pts[0].p) < 1e-9 && !z.pts[0].low, z);
z = F(4, [at(180, "鐵木桿"), at(315, "A杆")]); check("開球和另一桿都漏：開球在發球台，另一桿另外補", z.pts.length === 2 && z.pts[0].tee && !z.pts[1].tee, z);
z = F(3, [at(0, "一號木桿"), at(315, "A杆")]); check("中間漏一桿：補在兩桿中間", z.pts[0].seg === 1 && -z.pts[0].p[1] > 130 && -z.pts[0].p[1] < 230 && !z.pts[0].low, z);
z = F(3, [at(0, "一號木桿"), at(180, "鐵木桿")]); check("最後一桿漏：補在第二桿後面、果嶺前", z.pts[0].seg === 2 && -z.pts[0].p[1] > 250 && -z.pts[0].p[1] < 380, z);
z = F(5, [at(0, "一號木桿"), at(180, "鐵木桿"), at(310, "A杆"), at(355, "A杆")]); check("果嶺邊漏一下：還是有答案，但標成沒把握", z.pts.length === 1 && z.pts[0].low, z);
z = F(3, [at(0, "一號木桿", "W"), at(150, "鐵木桿")]); check("下水的下一桿：不會因為比平常短就亂補在水前面", z.pts[0].seg === 2, z);
z = F(3, [{ p: [3, 25], c: "鐵木桿" }, at(200, "鐵木桿")], { tee: [0, 0], tees: [[0, 0], [3, 25]] }); check("站在別的顏色的發球台：不多補開球", z.pts.every(x => !x.tee), z);
z = F(3, []); check("一桿都沒記：開球加兩桿，照順序往旗桿", z.pts.length === 3 && z.pts[0].tee && -z.pts[1].p[1] > 100 && -z.pts[2].p[1] > -z.pts[1].p[1], z);
check("不用補：null", F(2, [at(0, "一號木桿"), at(180, "鐵木桿")]) === null); let th = 0; try { F(12, [at(0, "一號木桿")]); } catch (e) { th = 1; } check("少太多桿：丟出錯誤，改用最簡單的", th);
{ const p = FM.plain({ on: 12, pen: 0, shots: [at(0, "一號木桿")], tee: [0, 0], tees: [], pin: [0, -380], path: H4.path, par: 4 }); check("最簡單的：補得滿", p.pts.length === 11 && p.pts.every(x => isFinite(x.p[0]) && isFinite(x.p[1])), p); const q = FM.plain({ on: 4, pen: 0, nopos: true, shots: [{ p: [10, 10], c: "A杆" }, { p: [60, 10], c: "A杆" }], tee: [300, 300], tees: [], pin: [300, 295], path: [], par: 4 }); check("沒有位置的洞：補在記到的兩桿中間，不跑到假的發球台", q.pts.length === 2 && q.pts.every(x => x.p[0] > 10 && x.p[0] < 60 && x.p[1] === 10), q); const e = FM.plain({ on: 3, pen: 0, nopos: true, shots: [], tee: [300, 300], tees: [], pin: [300, 295], path: [], par: 4 }); check("沒有位置、也沒記任何一桿：也補得滿", e.pts.length === 3, e); }
console.log(ok.every(Boolean) ? "全部通過" : "有失敗"); process.exit(ok.every(Boolean) ? 0 : 1);
