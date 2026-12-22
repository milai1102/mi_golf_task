/* 「不需要的不要算」：純 JS 就能做、結果逐位元相同的改法。每一條是 [檔名, 原本的字串（在檔案裡唯一）, 換成的字串]。
   量測時只在記憶體裡套用（fc_wasm.js 的 use(variant, { patches: [...] })）；要寫進正式的檔案：node archive/traj_speed/apply.js 名稱…（等主線決定再做）。
   為什麼結果不變：這幾處加總的都是整數（或 0.5 的倍數），怎麼排順序都一樣；另一處是同一個數重複算了 9 次，改成算一次記起來。 */
const RUNS = "const __runs = (R, pred) => { const o = []; for (let dy = -R; dy <= R; dy++) { let s = null; for (let dx = -R; dx <= R + 1; dx++) { const on = dx <= R && pred(Math.hypot(dx, dy)); if (on && s == null) s = dx; if (!on && s != null) { o.push(dy, s, dx); s = null; } } } return o; };";
module.exports = {
  /* 近的大球 blobs：模糊的每一列重複算了 9 次（每個點各算一次它上下 9 列的橫向加權和），記起來只算一次 */
  nearmemo: [
    ["traj_near.js", "bl = new Float32Array(n), lab = new Uint8Array(n), stk = new Int32Array(n);", "bl = new Float32Array(n), lab = new Uint8Array(n), stk = new Int32Array(n), rsv = new Float64Array(n), rst = new Int32Array(n); let rid = 0;"],
    ["traj_near.js", "const L = [], todo = []; for (const p of hot)", "rid++; const L = [], todo = []; for (const p of hot)"],
    ["traj_near.js", "const yo = r101(y + ky, hh) * w; let rs = 0; for (let kx = -4; kx <= 4; kx++) rs += K10[kx + 4] * d[yo + r101(x + kx, w)]; s += K10[ky + 4] * rs; }", "const yo = r101(y + ky, hh) * w, c = yo + x; let rs; if (rst[c] === rid) rs = rsv[c]; else { rs = 0; for (let kx = -4; kx <= 4; kx++) rs += K10[kx + 4] * d[yo + r101(x + kx, w)]; rsv[c] = rs; rst[c] = rid; } s += K10[ky + 4] * rs; }"],
  ],
  /* 球座上的球 tee：每個位置、每一格都把圓和外圈的一千多個點重新加一次；改成每一格先做每列的累加，圓和外圈拆成一列一列的線段相減 */
  tee: [
    ["traj_near.js", "for (let dy = -2 * r; dy <= 2 * r; dy += 2) for (let dx = -2 * r; dx <= 2 * r; dx += 2) {", RUNS + " const innR = __runs(R3, rr => rr <= 0.7 * r), outR = __runs(R3, rr => rr > 1.6 * r && rr < 3 * r), wx0 = Math.max(0, Math.trunc(bx) - 5 * r), wx1 = Math.min(W, Math.trunc(bx) + 5 * r + 1), wy0 = Math.max(0, Math.trunc(by) - 5 * r), wy1 = Math.min(H, Math.trunc(by) + 5 * r + 1), ww = wx1 - wx0 + 1, wh = wy1 - wy0; if (ww < 2 || wh < 1) return null;\n    const PS = G.map(g => { const P = new Int32Array(ww * wh); for (let y = 0; y < wh; y++) { let s = 0; const o = (y + wy0) * W + wx0, q = y * ww; for (let x = 0; x < ww - 1; x++) { s += g[o + x]; P[q + x + 1] = s; } } return P; }), RS = (P, x0, y0, R) => { let s = 0; for (let k = 0; k < R.length; k += 3) { const q = (y0 + R[k] - wy0) * ww + x0 - wx0; s += P[q + R[k + 2]] - P[q + R[k + 1]]; } return s; };\n    for (let dy = -2 * r; dy <= 2 * r; dy += 2) for (let dx = -2 * r; dx <= 2 * r; dx += 2) {"],
    ["traj_near.js", "for (let i = 0; i < G.length; i++) { const g = G[i]; let a = 0, b = 0; for (const o of inn) a += g[p0 + o]; for (const o of out) b += g[p0 + o]; c[i] = a / inn.length - b / out.length; }", "for (let i = 0; i < G.length; i++) c[i] = RS(PS[i], x0, y0, innR) / inn.length - RS(PS[i], x0, y0, outR) / out.length;"],
  ],
  /* teeFind 找位置：同樣的圓減外圈，改成每列累加（D 是 0.5 的倍數，double 加起來是精確的） */
  teefind: [
    ["traj_near.js", "let best = null; for (let y = M; y < hh - M; y++) for (let x = M; x < w - M; x++) {", RUNS + " const innR = __runs(M, rr => rr <= 0.8 * rb), outR = __runs(M, rr => rr > 1.6 * rb && rr < 3 * rb), w1 = w + 1, PD = new Float64Array(w1 * hh); for (let y = 0; y < hh; y++) { let s = 0; for (let x = 0; x < w; x++) { s += D[y * w + x]; PD[y * w1 + x + 1] = s; } } const RS = (x, y, R) => { let s = 0; for (let k = 0; k < R.length; k += 3) { const q = (y + R[k]) * w1 + x; s += PD[q + R[k + 2]] - PD[q + R[k + 1]]; } return s; };\n    let best = null; for (let y = M; y < hh - M; y++) for (let x = M; x < w - M; x++) {"],
    ["traj_near.js", "let a = 0, b = 0; for (const o of inn) a += D[p + o]; for (const o of out) b += D[p + o]; const c = a / inn.length - b / out.length, sc =", "const c = RS(x, y, innR) / inn.length - RS(x, y, outR) / out.length, sc ="],
  ],
  /* 切球會用不同的「之後」時間找四次球座：位置一樣時 tee() 的結果一樣，記起來 */
  teememo: [
    ["traj_near.js", "const q = tee(G, ts, W, H, x, y, Math.floor(rb));", "const __k = [x, y, Math.floor(rb), G.length, ts[0]].join(), __m = G.__tee || (Object.defineProperty(G, \"__tee\", { value: new Map(), enumerable: false }), G.__tee); if (!__m.has(__k)) __m.set(__k, tee(G, ts, W, H, x, y, Math.floor(rb))); const q = __m.get(__k) && Object.assign({}, __m.get(__k));"],
  ],
};
