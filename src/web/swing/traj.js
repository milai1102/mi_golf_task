/* 軌跡（第二階段，2026-12-15）：離線研究 scripts/traj/ 的 detect.py → fit.py → track.py 搬到網頁，純計算，可以用 node 測（tests/traj_node.js）。
   輸入：擊球前後的灰階畫格（原解析度）、每一格相對擊球的秒數、球的位置、站姿高度、骨架。
   做法：每一格找「只有這一格才出現在那裡」的小點 → 從球的位置出發，用投影後的拋物線串成一條 → 回原始畫面沿著線往後追、往前補。
   和離線版不同的地方（為了快，結果對過）：候選點只找到擊球後 1.2 秒（之後靠沿線追）；擊球前的背景只算一次；亂數不同。 */
/* 包成一個函式放進 SWING.tjMods：網頁把這幾段的原始碼丟進 Worker 執行（算的時候畫面不會停住），node 測試照舊直接執行 */
(SWING.tjMods = SWING.tjMods || []).push(function () {
  /* TJ.FOC：焦距＝畫面高的幾倍（1× 鏡頭；廣角 0.7× 再乘 0.7），全站換算距離、地平線都用這一個。原本 0.79 是猜的；2026-12-27 用手拿著錄的影片，手機仰角差幾度、遠處的背景就移幾個像素，量出 0.7× 是 0.497（約 955／1920），
     和 26 mm 的主鏡頭一樣（26÷36＝0.722，×0.7＝0.506）。0.79 大了一成：球往遠處的速度就多算一成（docs/2026-12/2026-12-27_球速與物理限制.md）。1× 沒有另外量 */
  const TJ = SWING.traj = { FOC: 0.71 }, E1MAX = 0.08, E2MAX = 0.05, DMIN = 14, Z0F = 3.5, ZC = 5.0, RING = 0.55;
  const rng = seed => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const r101 = (i, n) => { if (n === 1) return 0; while (i < 0 || i >= n) i = i < 0 ? -i : 2 * n - 2 - i; return i; };
  const gker = s => { const k = (Math.round(s * 8 + 1)) | 1, h = k >> 1, a = new Float32Array(k); let sum = 0; for (let i = 0; i < k; i++) { a[i] = Math.exp(-(i - h) * (i - h) / (2 * s * s)); sum += a[i]; } for (let i = 0; i < k; i++) a[i] /= sum; return a; };
  const K08 = gker(0.8);
  /* 分開做的高斯模糊（邊界鏡射），src、dst 都是 Float32Array */
  const blur = (src, W, H, ker) => {
    const h = ker.length >> 1, tmp = new Float32Array(W * H), dst = new Float32Array(W * H);
    for (let y = 0; y < H; y++) { const o = y * W; for (let x = 0; x < W; x++) { let s = 0; if (x >= h && x < W - h) for (let k = -h; k <= h; k++) s += ker[k + h] * src[o + x + k]; else for (let k = -h; k <= h; k++) s += ker[k + h] * src[o + r101(x + k, W)]; tmp[o + x] = s; } }
    for (let y = 0; y < H; y++) { const o = y * W, inn = y >= h && y < H - h; for (let x = 0; x < W; x++) { let s = 0; if (inn) for (let k = -h; k <= h; k++) s += ker[k + h] * tmp[o + k * W + x]; else for (let k = -h; k <= h; k++) s += ker[k + h] * tmp[r101(y + k, H) * W + x]; dst[o + x] = s; } }
    return dst;
  };
  const dilate = (src, W, H, k) => {
    const h = k >> 1, tmp = new Float32Array(W * H), dst = new Float32Array(W * H);
    for (let y = 0; y < H; y++) { const o = y * W; for (let x = 0; x < W; x++) { let m = -1e9; const a = Math.max(0, x - h), b = Math.min(W - 1, x + h); for (let q = a; q <= b; q++) if (src[o + q] > m) m = src[o + q]; tmp[o + x] = m; } }
    for (let y = 0; y < H; y++) { const a = Math.max(0, y - h), b = Math.min(H - 1, y + h); for (let x = 0; x < W; x++) { let m = -1e9; for (let q = a; q <= b; q++) if (tmp[q * W + x] > m) m = tmp[q * W + x]; dst[y * W + x] = m; } }
    return dst;
  };
  const medSmall = (v, n) => { for (let i = 1; i < n; i++) { const x = v[i]; let j = i - 1; while (j >= 0 && v[j] > x) { v[j + 1] = v[j]; j--; } v[j + 1] = x; } return n & 1 ? v[n >> 1] : (v[(n >> 1) - 1] + v[n >> 1]) / 2; };
  const medArr = a => { const b = Float32Array.from(a).sort(), n = b.length; return n ? (n & 1 ? b[n >> 1] : (b[(n >> 1) - 1] + b[n >> 1]) / 2) : 0; };
  /* 擊球前的背景（每個點的中位數）和平常的抖動（和背景差的第 80 百分位，模糊後取附近最大） */
  TJ.background = (G, idx, W, y1) => {
    const n = idx.length, pre = new Int16Array(W * y1), N0 = new Float32Array(W * y1), v = new Float32Array(n), d = new Float32Array(n), q = Math.floor(0.8 * (n - 1)), F = idx.map(i => G[i]);
    for (let p = 0, e = W * y1; p < e; p++) {
      let lo = 255, hi = 0; for (let k = 0; k < n; k++) { const x = F[k][p]; v[k] = x; if (x < lo) lo = x; if (x > hi) hi = x; }
      if (hi - lo <= 1) { let c = 0; for (let k = 0; k < n; k++) if (v[k] === hi) c++; const m = hi === lo ? hi : (c * 2 > n ? hi : c * 2 === n ? lo : lo); pre[p] = m; let c1 = 0; for (let k = 0; k < n; k++) if (v[k] !== m) c1++; N0[p] = (n - c1) > q ? 0 : 1; continue; }
      const m = Math.trunc(medSmall(v, n)); pre[p] = m; for (let k = 0; k < n; k++) d[k] = Math.abs(v[k] - m); medSmall(d, n); N0[p] = d[q];
    }
    return { pre, N: dilate(blur(N0, W, y1, gker(2)), W, y1, 7) };
  };
  const med4 = (a, b, c, d) => { let lo = a, hi = a; if (b < lo) lo = b; if (b > hi) hi = b; if (c < lo) lo = c; if (c > hi) hi = c; if (d < lo) lo = d; if (d > hi) hi = d; return (a + b + c + d - lo - hi) >> 1; };
  const refsOf = (G, i, gaps) => { const o = []; gaps.forEach(g => { const j = i + g; if (j >= 0 && j < G.length && G[j]) o.push(G[j]); }); return o; };
  const medRef = (R, p, tmp) => { const n = R.length; if (n === 4) return med4(R[0][p], R[1][p], R[2][p], R[3][p]); if (!n) return 0; for (let k = 0; k < n; k++) tmp[k] = R[k][p]; return Math.trunc(medSmall(tmp, n)); };
  /* 一格的候選點。pre：背景；回傳 [cx, cy, 面積, z, 長, 寬, 正負, 對比, E1, E2, 離「變了一大塊」的地方多遠] */
  const WS = {};
  TJ.frameCands = (G, i, pre, N, W, y1, H, ball, K, S0) => {
    const n = W * y1; if (WS.n !== n || WS.gen !== (TJ.fc ? TJ.fc.gen : 0)) { WS.n = n; WS.dvF = WS.l1 = WS.l2 = WS.l3 = WS.b1 = WS.tb = WS.p2 = WS.cA = WS.cB = WS.cC = null; WS.r2f = new Uint8Array(n); WS.dv = new Float32Array(n); WS.ds = new Uint8Array(n); WS.zb = new Float32Array(n); WS.zm = new Uint8Array(n); WS.lab = new Int32Array(n); WS.mv = new Uint8Array(n); WS.ch = new Uint8Array(n); WS.sat = new Int32Array((W + 1) * (y1 + 1)); WS.sat2 = new Int32Array((W + 1) * (y1 + 1)); WS.stk = new Int32Array(n); WS.sgv = new Int8Array(n); /* 有 WebAssembly 的核心（traj_wasm.js）就把這幾個工作陣列開在它的記憶體上；要不到就照舊 */ if (TJ.fc) TJ.fc.alloc(WS, n, W, y1); WS.gen = TJ.fc ? TJ.fc.gen : 0; }
    const { ds, zb, zm, lab, mv, ch, sat, sat2, stk, sgv } = WS, f = G[i], R2 = refsOf(G, i, [-3, -2, 2, 3]), R3 = refsOf(G, i, [-7, -6, 6, 7]), tmp = new Float32Array(4), bx = ball[0], by = ball[1];
    const S = S0 || (W < y1 ? Math.max(y1, W) / 1280 : W / 720), W1 = W + 1; zm.fill(0); mv.fill(0);
    const full = R2.length === 4 && R3.length === 4, a2 = R2[0], b2 = R2[1], c2 = R2[2], d2 = R2[3], a3 = R3[0], b3 = R3[1], c3 = R3[2], d3 = R3[3], mvL = WS.l1 || (WS.l1 = new Int32Array(n)), chL = WS.l2 || (WS.l2 = new Int32Array(n)), zl = WS.l3 || (WS.l3 = new Int32Array(n)), tb = WS.tb && WS.tb.length === n ? WS.tb : (WS.tb = new Float32Array(n));
    let nMv = 0, nCh = 0, nZ = 0; for (let x = 0; x <= W; x++) sat[x] = 0;
    /* 差分＋模糊＋門檻：有 WebAssembly 就用它算（結果逐位元相同）。每換一種大小的第一格兩種都算、比指紋，不同就關掉（TJ.fc 變成 null，下一格重開陣列） */
    /* 前後參考格不齊的那幾格（一段的頭尾）差分會有小數：WebAssembly 那邊的 dv 是整數，這幾格另外用一個小數的 */
    const dv = full || !(WS.dv instanceof Int16Array) ? WS.dv : (WS.dvF || (WS.dvF = new Float32Array(n)));
    let wC = full && TJ.fc ? TJ.fc.kern(WS, f, pre, N, a2, b2, c2, d2, a3, b3, c3, d3, W, y1, H, bx, by, K08) : null, wH = null; const wF = TJ.fc;
    if (wC && wF.chk) { wH = wF.sum(WS, wC[0], wC[1], wC[2]); wC = null; zm.fill(0); mv.fill(0); }
    if (wC) { nMv = wC[0]; nCh = wC[1]; nZ = wC[2]; } else {
    if (full) for (let y = 0; y < y1; y++) {
      const o = y * W, so = (y + 1) * W1 + 1, sp = y * W1 + 1; let run = 0; sat[so - 1] = 0;
      for (let x = 0; x < W; x++) {
        const p = o + x, v = f[p], r1 = v - pre[p]; let a = a2[p], b = b2[p], c = c2[p], e = d2[p], lo = a < b ? a : b, hi = a < b ? b : a, l2 = c < e ? c : e, h2 = c < e ? e : c; if (l2 < lo) lo = l2; if (h2 > hi) hi = h2;
        const r2 = v - ((a + b + c + e - lo - hi) >> 1); let d;
        if (r2 > 10 || r2 < -10) { run++; if (r2 > 14 || r2 < -14) { mv[p] = 1; mvL[nMv++] = p; } }
        sat[so + x] = sat[sp + x] + run;
        if (r1 > 18 || r1 < -18) chL[nCh++] = p;
        if (r1 >= 0 && r2 >= r1) { d = r1; sgv[p] = 1; } else if (r1 <= 0 && r2 <= r1) { d = -r1; sgv[p] = r1 === 0 ? 1 : -1; }
        else { a = a3[p]; b = b3[p]; c = c3[p]; e = d3[p]; lo = a < b ? a : b; hi = a < b ? b : a; l2 = c < e ? c : e; h2 = c < e ? e : c; if (l2 < lo) lo = l2; if (h2 > hi) hi = h2; const r3 = v - ((a + b + c + e - lo - hi) >> 1), mx = r2 > r3 ? r2 : r3, mn = r2 < r3 ? r2 : r3, pos = r1 < mx ? r1 : mx, neg = -r1 < -mn ? -r1 : -mn; sgv[p] = pos >= neg ? 1 : -1; d = pos > neg ? pos : neg; }
        dv[p] = d;
      }
    } else for (let y = 0; y < y1; y++) {
      const o = y * W; let run = 0; sat[(y + 1) * W1] = 0;
      for (let x = 0; x < W; x++) {
        const p = o + x, v = f[p], r1 = v - pre[p], r2 = v - medRef(R2, p, tmp), r3 = v - medRef(R3, p, tmp), mx = r2 > r3 ? r2 : r3, mn = r2 < r3 ? r2 : r3, pos = r1 < mx ? r1 : mx, neg = -r1 < -mn ? -r1 : -mn;
        if (r2 > 10 || r2 < -10) { run++; if (r2 > 14 || r2 < -14) { mv[p] = 1; mvL[nMv++] = p; } }
        sat[(y + 1) * W1 + x + 1] = sat[y * W1 + x + 1] + run; if (r1 > 18 || r1 < -18) chL[nCh++] = p; sgv[p] = pos >= neg ? 1 : -1; dv[p] = pos > neg ? pos : neg;
      }
    }
    /* 模糊（σ 0.8，7 點，邊界鏡射）→ 過門檻、在球上方扇形裡的點 */
    const k0 = K08[3], k1_ = K08[2], k2_ = K08[1], k3 = K08[0];
    for (let y = 0; y < y1; y++) { const o = y * W; for (let x = 3; x < W - 3; x++) { const p = o + x; tb[p] = k0 * dv[p] + k1_ * (dv[p - 1] + dv[p + 1]) + k2_ * (dv[p - 2] + dv[p + 2]) + k3 * (dv[p - 3] + dv[p + 3]); } for (const x of [0, 1, 2, W - 3, W - 2, W - 1]) { let s_ = 0; for (let k = -3; k <= 3; k++) s_ += K08[k + 3] * dv[o + r101(x + k, W)]; tb[o + x] = s_; } }
    for (let y = 0; y < y1; y++) {
      const o = y * W, inn = y >= 3 && y < y1 - 3, hw = (by - y) + 0.06 * H, okY = y < by + 0.004 * H, W2 = 2 * W, W3 = 3 * W;
      for (let x = 0; x < W; x++) { const p = o + x; let s_; if (inn) s_ = k0 * tb[p] + k1_ * (tb[p - W] + tb[p + W]) + k2_ * (tb[p - W2] + tb[p + W2]) + k3 * (tb[p - W3] + tb[p + W3]); else { s_ = 0; for (let k = -3; k <= 3; k++) s_ += K08[k + 3] * tb[r101(y + k, y1) * W + x]; } zb[p] = s_; if (s_ > 3.75 && okY && s_ > 3.75 + 3.75 * N[p] && Math.abs(x - bx) < hw) { zm[p] = 2; zl[nZ++] = p; } }
    }
    } if (wH !== null && TJ.fc === wF) wF.same(wH === wF.sum(WS, nMv, nCh, nZ));
    /* 連在一起的一團（8 方向） */
    const comps = (mask, list, nL, val) => {
      const out = [];
      for (let li = 0; li < nL; li++) { const p0 = list[li];
        if (mask[p0] !== val) continue; let sp = 0; stk[sp++] = p0; mask[p0] = val + 1; const c = { a: 0, x0: W, y0: y1, x1: 0, y1: 0, sx: 0, sy: 0, px: [] };
        while (sp) { const p = stk[--sp], y = (p / W) | 0, x = p - y * W; c.a++; c.sx += x; c.sy += y; c.px.push(p); if (x < c.x0) c.x0 = x; if (x > c.x1) c.x1 = x; if (y < c.y0) c.y0 = y; if (y > c.y1) c.y1 = y;
          for (let dy = -1; dy <= 1; dy++) { const yy = y + dy; if (yy < 0 || yy >= y1) continue; for (let dx = -1; dx <= 1; dx++) { const xx = x + dx; if (xx < 0 || xx >= W) continue; const q = yy * W + xx; if (mask[q] === val) { mask[q] = val + 1; stk[sp++] = q; } } } }
        out.push(c);
      }
      return out;
    };
    const zc = comps(zm, zl, nZ, 2); if (!zc.length) return [];
    /* 動了一大塊的地方（人、球桿）：候選點落在它附近不要 */
    const bigC = comps(mv, mvL, nMv, 1).filter(c => c.a > 350 * S * S), kd = (Math.floor(13 * S) | 1) >> 1; let hasBig = bigC.length > 0;
    /* 原本每一格把整塊加總一次（八十幾萬點）再查；候選點只有幾十到幾百個，直接看它周圍那一小塊有沒有大塊的點，結果一樣（2026-12-25）；swing_cfg.tjFastCand: false 回到原本的寫法 */ const slow = !!TJ.slowBig, bigM = WS.bm && WS.bm.length === n ? WS.bm : (WS.bm = new Uint8Array(n)), bigL = hasBig && !slow ? [] : null; if (bigL) for (const c of bigC) for (const p of c.px) { bigM[p] = 1; bigL.push(p); }
    if (hasBig && slow) { lab.fill(0); for (const c of bigC) for (const p of c.px) lab[p] = 1; for (let x = 0; x <= W; x++) sat2[x] = 0; for (let y = 0; y < y1; y++) { let run = 0; sat2[(y + 1) * W1] = 0; for (let x = 0; x < W; x++) { run += lab[y * W + x]; sat2[(y + 1) * W1 + x + 1] = sat2[y * W1 + x + 1] + run; } } }
    const nearBig = (ix, iy) => { const xa = Math.max(0, ix - kd), xb = Math.min(W - 1, ix + kd), ya = Math.max(0, iy - kd), yb = Math.min(y1 - 1, iy + kd); for (let y = ya; y <= yb; y++) { const o = y * W; for (let x = xa; x <= xb; x++) if (bigM[o + x]) return true; } return false; };
    const boxSum = (T, x0, y0, x1, y1_) => { x0 = Math.max(0, x0); y0 = Math.max(0, y0); x1 = Math.min(W - 1, x1); y1_ = Math.min(y1 - 1, y1_); return T[(y1_ + 1) * W1 + x1 + 1] - T[y0 * W1 + x1 + 1] - T[(y1_ + 1) * W1 + x0] + T[y0 * W1 + x0]; };
    const boxMean = (x, y, k) => { const h = k >> 1; if (x - h >= 0 && y - h >= 0 && x + h < W && y + h < y1) return boxSum(sat, x - h, y - h, x + h, y + h) / (k * k); let s = 0; for (let yy = y - h; yy <= y + h; yy++) { const ry = r101(yy, y1); for (let xx = x - h; xx <= x + h; xx++) { const rx = r101(xx, W); s += boxSum(sat, rx, ry, rx, ry); } } return s / (k * k); };
    /* 和擊球前比變了一大塊的地方（人換了位置）：先把碎片接起來（5×5 閉合），夠大的才算 */
    let big1 = null;
    if (nCh > 500 * S * S * 0.3) {
      /* 離線版是 5×5 閉合再找大塊；這裡用 4 像素的格子把碎片接起來（結果對過），快很多 */
      const gw = (W >> 2) + 1, gh = (y1 >> 2) + 1, cnt = WS.g1 && WS.g1.length === gw * gh ? WS.g1 : (WS.g1 = new Uint16Array(gw * gh)), gl = WS.g2 && WS.g2.length === gw * gh ? WS.g2 : (WS.g2 = new Int32Array(gw * gh)); cnt.fill(0); let ng = 0;
      for (let i = 0; i < nCh; i++) { const p = chL[i], y = (p / W) | 0, q = (y >> 2) * gw + ((p - y * W) >> 2); if (!cnt[q]++) gl[ng++] = q; }
      const seen = WS.g3 && WS.g3.length === gw * gh ? WS.g3 : (WS.g3 = new Uint8Array(gw * gh)); seen.fill(0); big1 = WS.b1 && WS.b1.length === gw * gh ? WS.b1 : (WS.b1 = new Uint8Array(gw * gh)); let any = false; big1.fill(0);
      for (let i = 0; i < ng; i++) { const q0 = gl[i]; if (seen[q0]) continue; let sp = 0, tot = 0; const mem = []; stk[sp++] = q0; seen[q0] = 1; while (sp) { const q = stk[--sp], gy = (q / gw) | 0, gx = q - gy * gw; tot += cnt[q]; mem.push(q); for (let dy = -1; dy <= 1; dy++) { const yy = gy + dy; if (yy < 0 || yy >= gh) continue; for (let dx = -1; dx <= 1; dx++) { const xx = gx + dx; if (xx < 0 || xx >= gw) continue; const r = yy * gw + xx; if (cnt[r] && !seen[r]) { seen[r] = 1; stk[sp++] = r; } } } } if (tot > 500 * S * S) { any = true; for (const q of mem) big1[q] = 1; } }
      if (!any) big1 = null; WS.gw = gw; WS.gh = gh;
    }
    const distBig = (x, y) => { if (!big1) return 1e6; const gw = WS.gw, gh = WS.gh, R = Math.ceil((DMIN * S + 4) / 4), gx = x >> 2, gy = y >> 2; let best = 1e12; for (let yy = Math.max(0, gy - R); yy <= Math.min(gh - 1, gy + R); yy++) for (let xx = Math.max(0, gx - R); xx <= Math.min(gw - 1, gx + R); xx++) if (big1[yy * gw + xx]) { const ddx = Math.max(0, Math.abs(xx * 4 + 1.5 - x) - 1.5), ddy = Math.max(0, Math.abs(yy * 4 + 1.5 - y) - 1.5), d = ddx * ddx + ddy * ddy; if (d < best) best = d; } return best > 1e11 ? 1e6 : Math.sqrt(best); };
    const k1 = Math.floor(41 * S) | 1, k2 = Math.floor(101 * S) | 1, out = [];
    for (const c of zc) {
      const w = c.x1 - c.x0 + 1, h = c.y1 - c.y0 + 1; if (c.a < 2 || c.a > 300 * S * S || Math.max(w, h) > 70 * S) continue;
      const cx = c.sx / c.a, cy = c.sy / c.a, ix = cx | 0, iy = cy | 0; if (hasBig && (slow ? boxSum(sat2, ix - kd, iy - kd, ix + kd, iy + kd) > 0 : nearBig(ix, iy))) continue;
      let zmx = -1e9, dmx = -1e9; for (const p of c.px) { const z = zb[p] / (1.5 + 1.5 * N[p]); if (z > zmx) zmx = z; if (zb[p] > dmx) dmx = zb[p]; }
      out.push([cx, cy, c.a, zmx, Math.max(w, h), Math.min(w, h), sgv[iy * W + ix], dmx, boxMean(ix, iy, k1), boxMean(ix, iy, k2), distBig(ix, iy) / S]);
    }
    if (bigL) for (let i = 0; i < bigL.length; i++) bigM[bigL[i]] = 0;
    out.sort((p, q) => q[3] - p[3]); return out.slice(0, K || 150);
  };
  /* 候選點可以分段找（先找擊球後 0.45 秒，不夠再往後）。每列 t、x、y、面積、z、長、寬、正負、0、對比、E1、E2、D1。
     離線版另外有「擊球前就會閃的地方不要」那一步，拿掉之後 63 桿的結果一樣（2026-12-15），所以不做 */
  const preIdx = (ts, G) => { let pi = []; ts.forEach((t, i) => { if (t < -0.25 && G[i]) pi.push(i); }); if (pi.length < 4) pi = ts.map((t, i) => i).filter(i => G[i]).slice(0, 6); return pi.slice(-14).filter((v, i, A) => A.length < 10 || i % 2 === A.length % 2); };
  TJ.detectInit = (G, ts, W, H, ball, y1, S0) => { const pi = preIdx(ts, G), bg = TJ.background(G, pi, W, y1); return { cand: [], pre: bg.pre, N: bg.N, y1, next: 0, S0, H }; };
  TJ.detectMore = (D, G, ts, W, ball, T1) => { let i = D.next; for (; i < G.length; i++) { if (!G[i]) continue; if (ts[i] > T1) break; if (ts[i] < -0.02) continue; TJ.frameCands(G, i, D.pre, D.N, W, D.y1, D.H, ball, 150, D.S0).forEach(c => D.cand.push([ts[i], c[0], c[1], c[2], c[3], c[4], c[5], c[6], 0, c[7], c[8], c[9], c[10]])); } D.next = i; return D; };
  TJ.detect = (G, ts, W, H, ball, o) => TJ.detectMore(TJ.detectInit(G, ts, W, H, ball, Math.floor(Math.min(H, ball[1] + 0.02 * H))), G, ts, W, ball, (o && o.T1) || 1.2);
  /* ── 串成一條（fit.py）：相對起點 U、Y（往下為正）  U(1+cτ)=aτ  Y(1+cτ)=bτ+et²  τ=ln(1+κt)/κ ── */
  const tau = (t, k) => k > 1e-6 ? Math.log1p(k * t) / k : t;
  const pred = (p, t0) => { const t = Math.max(t0 - p[5], 0), ta = tau(t, p[4]), den = 1 + p[2] * ta; return [p[0] * ta / den, (p[1] * ta + p[3] * t * t) / den]; };
  TJ.predict = pred;
  const solveN = (A, b, n) => { /* 高斯消去（A 是 n×n、列主元） */
    const M = A.map((r, i) => r.concat([b[i]])); for (let c = 0; c < n; c++) { let pv = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[pv][c])) pv = r; if (Math.abs(M[pv][c]) < 1e-300) return null; const t = M[c]; M[c] = M[pv]; M[pv] = t; for (let r = c + 1; r < n; r++) { const f = M[r][c] / M[c][c]; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; } }
    const x = new Array(n); for (let r = n - 1; r >= 0; r--) { let s = M[r][n]; for (let k = r + 1; k < n; k++) s -= M[r][k] * x[k]; x[r] = s / M[r][r]; } return x.every(isFinite) ? x : null;
  };
  const lstsq = (rows, y, n, ridge) => { const A = Array.from({ length: n }, () => new Array(n).fill(0)), b = new Array(n).fill(0); for (let i = 0; i < rows.length; i++) { const r = rows[i]; for (let p = 0; p < n; p++) { b[p] += r[p] * y[i]; for (let q = 0; q < n; q++) A[p][q] += r[p] * r[q]; } } for (let p = 0; p < n; p++) A[p][p] += ridge || 0; return solveN(A, b, n); };
  TJ.lstsq = lstsq; TJ.solveN = solveN;
  const solve = (pts, kap, dt) => { const rows = [], y = []; for (const q of pts) { const t = Math.max(q[0] - dt, 1e-4), ta = tau(t, kap); rows.push([ta, 0, -q[1] * ta, 0]); y.push(q[1]); rows.push([0, ta, -q[2] * ta, t * t]); y.push(q[2]); } const s = lstsq(rows, y, 4, 1e-12); return s && [s[0], s[1], s[2], s[3]]; };
  const solve2 = (p1, p2, dt, ef) => {
    const go = kap => { const t1 = Math.max(p1[0] - dt, 1e-4), t2 = Math.max(p2[0] - dt, 1e-4), a1 = tau(t1, kap), a2 = tau(t2, kap); return lstsq([[a1, 0, -p1[1] * a1], [a2, 0, -p2[1] * a2], [0, a1, -p1[2] * a1], [0, a2, -p2[2] * a2]], [p1[1], p2[1], p1[2] - ef * t1 * t1, p2[2] - ef * t2 * t2], 3, 1e-9); };
    let s = go(0); if (!s) return null; const kap = 0.0047 * Math.min(80, Math.max(0, s[2])) * Z0F; s = go(kap); return s && [s[0], s[1], s[2], ef, kap, dt];
  };
  const plausible = (p, g) => p[2] > 0.3 && p[2] < 45 && p[3] >= 0.05 * g.e0 && p[3] <= 1.6 * g.e0 && p[1] < -0.2 * g.h && Math.abs(p[0]) < Math.abs(p[1]);
  const SEG = [[11, 12, 1.0], [11, 23, 1.3], [12, 24, 1.3], [23, 24, 1.3], [11, 24, 1.3], [12, 23, 1.3], [11, 13, 0.7], [13, 15, 0.7], [12, 14, 0.7], [14, 16, 0.7], [23, 25, 1.0], [25, 27, 0.8], [24, 26, 1.0], [26, 28, 0.8], [27, 31, 0.7], [28, 32, 0.7], [0, 0, 1.3], [15, 16, 0.8]];
  /* 候選點是不是在人身上：骨架每一段當成一條粗線，用時間最近的前後兩個骨架 */
  const onBody = (c, pose, g) => {
    const out = new Uint8Array(c.length); if (!pose || !pose.length) return out; const R = 0.075;
    pose.forEach((q, qi) => {
      const lo = qi === 0 ? -9 : pose[qi - 1].t, hi = qi === pose.length - 1 ? 9 : pose[qi + 1].t, L = q.lm;
      for (let i = 0; i < c.length; i++) { if (out[i] || c[i][0] < lo || c[i][0] > hi) continue; const x = c[i][1], y = c[i][2];
        for (const [a, b, k] of SEG) { if (!L[a] || !L[b] || L[a][2] < 0.3 || L[b][2] < 0.3) continue; const dx = L[b][0] - L[a][0], dy = L[b][1] - L[a][1], tt = Math.min(1, Math.max(0, ((x - L[a][0]) * dx + (y - L[a][1]) * dy) / Math.max(dx * dx + dy * dy, 1e-6))); if (Math.hypot(x - L[a][0] - tt * dx, y - L[a][1] - tt * dy) < R * k * g.h) { out[i] = 1; break; } } }
    });
    return out;
  };
  const prepC = (c, ball, g, S, pose) => {
    const bx = ball[0], by = ball[1]; /* 2026-12-16：很明顯（z 夠大）、自己四周很乾淨（E1 小、離大塊變動遠）的點，就算大範圍裡有東西在動（收桿的球桿從上面掃過）也留著：挖起桿、鐵桿的球在最高點附近就是這種 */ c = c.filter(r => r[8] === 0 && ((r[10] < E1MAX && r[11] < E2MAX && r[12] > DMIN) || (r[4] >= 15 && r[10] < 0.03 && r[11] < 0.15 && r[12] > 3 * DMIN)) && Math.hypot(r[1] - bx, r[2] - by) > 0.04 * g.h); const ob = onBody(c, pose, g); c = c.filter((r, i) => !ob[i]);
    const fts = Array.from(new Set(c.map(r => r[0]))).filter(t => t > 0).sort((a, b) => a - b); let out = fts.map(t => { let x = c.filter(r => r[0] === t); x = x.filter(r => { let nb = 0; for (const q of x) if (Math.hypot(q[1] - r[1], q[2] - r[2]) < 28 * S) nb++; return nb - 1 < 3; }); return x.slice().sort((p, q) => q[4] - p[4]).slice(0, 40); });
    /* 同一個位置隔開來出現三次以上＝固定在閃的東西 */
    const key = r => Math.round(r[1] / (3 * S)) * 100000 + Math.round(r[2] / (3 * S)), byK = new Map(); out.forEach(x => x.forEach(r => { const k = key(r); if (!byK.has(k)) byK.set(k, []); byK.get(k).push(r[0]); }));
    const bad = new Set(); byK.forEach((tt, k) => { if (tt.length < 3) return; tt.sort((a, b) => a - b); let n = 0; for (let i = 1; i < tt.length; i++) if (tt[i] - tt[i - 1] > 0.25) n++; if (n >= 2) bad.add(k); }); out = out.map(x => x.filter(r => !bad.has(key(r))));
    /* 每個候選點的證據強度：那個位置平常每格會冒出幾個候選點。空的天空上的一點很有份量，雜點堆裡的一點幾乎不算 */
    const all = [].concat(...out); if (all.length) {
      const cell = 8 * S; let mx = 0, my = 0; all.forEach(r => { mx = Math.max(mx, Math.floor(r[1] / cell)); my = Math.max(my, Math.floor(r[2] / cell)); }); const gx = mx + 3, gy = my + 3, Hh = new Float32Array(gx * gy); all.forEach(r => { Hh[(Math.floor(r[2] / cell) + 1) * gx + Math.floor(r[1] / cell) + 1]++; });
      const nf = Math.max(out.length, 1), own = 1 / nf / 9, lam = (qx, qy) => { let s = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) s += Hh[r101(qy + dy, gy) * gx + r101(qx + dx, gx)]; return s / 9 / nf; };
      out = out.map(x => x.map(r => r.concat([Math.min(5, Math.max(0, Math.log(0.7 / (Math.max(lam(Math.floor(r[1] / cell) + 1, Math.floor(r[2] / cell) + 1) - own, 0) + 0.004))))])));
    }
    return { fts, C: out };
  };
  const polyfitW = (t, y, w, deg) => { const rows = t.map((v, i) => deg === 2 ? [w[i] * v * v, w[i] * v, w[i]] : [w[i] * v, w[i]]), s = lstsq(rows, y.map((v, i) => v * w[i]), deg + 1, 0); return s || (deg === 2 ? [0, 0, y[y.length - 1]] : [0, y[y.length - 1]]); };
  const polyval = (p, x) => p.reduce((s, c) => s * x + c, 0);
  TJ._prepC = prepC; TJ._onBody = onBody;
  TJ.fit = (cand, ts, W, H, ball, hStand, pose, o) => {
    o = o || {}; const h = hStand || 0.36 * H, pxm = h / 1.55, g = { h, pxm, e0: 4.9 * pxm }, bx = ball[0], by = ball[1], S = Math.max(H, W) / 1280, df = []; for (let i = 1; i < ts.length; i++) df.push(ts[i] - ts[i - 1]); const fd = medArr(df), rand = rng(o.seed || 1);
    const { fts, C } = prepC(cand, ball, g, S, pose), fail = why => ({ ok: false, why, g, n: 0 }); let tot = 0; C.forEach(x => tot += x.length); if (!C.length || tot < 6) return fail("沒有候選點");
    const F = fts.length, WC = 13, A = []; C.forEach((x, k) => x.forEach((r, j) => A.push([fts[k], r[1] - bx, r[2] - by, r[4], k, r[WC], j])));
    const ang = A.map(a => Math.atan2(a[1], -a[2])), rad = A.map(a => Math.hypot(a[1], a[2])), wz = A.map(a => Math.pow(Math.min(a[3], 10), 1.5) * (0.2 + a[5])), cum = []; let acc = 0; wz.forEach(w => { acc += w; cum.push(acc); });
    const pick = (cu, tot_) => { const r = rand() * tot_; let lo = 0, hi = cu.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (cu[m] > r) hi = m; else lo = m + 1; } return lo; };
    const pairs = new Map(), nh = o.nh || 5000;
    for (let q = 0; q < nh; q++) { const i = pick(cum, acc), ok = [], cu = []; let s = 0; for (let j = 0; j < A.length; j++) if (Math.abs(ang[j] - ang[i]) < 0.21 && A[j][0] > A[i][0] + 1.5 * fd && rad[j] > rad[i] * 1.03 && A[j][0] < A[i][0] + 1.0) { ok.push(j); s += wz[j]; cu.push(s); } if (ok.length) { const j = ok[pick(cu, s)]; pairs.set(i * 100000 + j, [i, j]); } }
    if (!pairs.size) return fail("串不起來");
    let P = []; for (const dt of [-fd, 0, fd]) for (const ef of [0.2, 0.5, 0.9]) pairs.forEach(([i, j]) => { const s = solve2(A[i], A[j], dt, ef * g.e0); if (s && s.every(isFinite) && plausible(s, g)) P.push(s); });
    if (!P.length) return fail("沒有合理的線");
    /* 每個假設、每一格：離預測最近的候選點在容許內、而且預測的球那一格還在動才算 */
    const score = (p, tolk) => { const mk = new Uint8Array(F), ar = new Int32Array(F); let n = 0, sc = 0; for (let k = 0; k < F; k++) { const x = C[k]; if (!x.length) continue; const [u, y] = pred(p, fts[k]); let dm = 1e18, j = 0; for (let q = 0; q < x.length; q++) { const dx = x[q][1] - bx - u, dy = x[q][2] - by - y, d = dx * dx + dy * dy; if (d < dm) { dm = d; j = q; } } ar[k] = j; const tol = 1.5 * S + tolk * Math.hypot(u, y); if (dm <= tol * tol && fts[k] > p[5] + 0.5 * fd) { const [u2, y2] = pred(p, fts[k] + fd); if (Math.hypot(u2 - u, y2 - y) >= 0.3) { mk[k] = 1; n++; sc += x[j][WC]; } } } return { mk, ar, n, sc }; };
    const sc0 = P.map((p, i) => [score(p, 0.008).sc, i]).sort((a, b) => b[0] - a[0]).slice(0, 40);
    const dense = (mk, ar) => { let best = 0, cur = 0, s0 = 0, seg = [0, -1]; for (let i = 0; i < F; i++) { if (cur <= 0) { cur = 0; s0 = i; } cur += (mk[i] ? C[i][ar[i]][WC] : -2) * (fd * 60); if (cur > best) { best = cur; seg = [s0, i]; } } return [best, seg]; };
    let best = null;
    for (const [, oi] of sc0) {
      let p = P[oi], cur = score(p, 0.008);
      for (let it = 0; it < 5; it++) {
        if (cur.n < 5) break; const pts = []; for (let k = 0; k < F; k++) if (cur.mk[k]) pts.push([fts[k], C[k][cur.ar[k]][1] - bx, C[k][cur.ar[k]][2] - by]);
        let bj = null; for (const kap of [0, 0.1, 0.25, 0.5, 0.9, 1.5]) { const s = solve(pts, kap, p[5]); if (!s) continue; const q = [s[0], s[1], s[2], s[3], kap, p[5]]; if (!plausible(q, g)) continue; const r = score(q, 0.008 * (it < 2 ? 1 : 1.5)); if (!bj || r.n > bj[1].n) bj = [q, r]; }
        if (!bj) break; if (bj[1].n < cur.n && it >= 2) break; p = bj[0]; cur = bj[1];
      }
      const ks = []; for (let k = 0; k < F; k++) if (cur.mk[k]) ks.push(k);
      if (ks.length >= 3) { const a = C[ks[0]][cur.ar[ks[0]]], b = C[ks[ks.length - 1]][cur.ar[ks[ks.length - 1]]], ext = Math.hypot(b[1] - a[1], b[2] - a[2]) / g.h; let [val, seg] = dense(cur.mk, cur.ar); if (ext < 0.03) val = 0; if (!best || val > best.val) { const mk2 = cur.mk.slice(); for (let k = 0; k < F; k++) if (k < seg[0] || k > seg[1]) mk2[k] = 0; best = { p, mk: mk2, ar: cur.ar.slice(), val, ext }; } }
    }
    if (!best) return fail("串不起來"); const { p, mk, ar, val, ext } = best, ks = []; for (let k = 0; k < F; k++) if (mk[k]) ks.push(k); if (ks.length < 3) return fail("串不起來");
    /* 順著往後追：最後幾點配一條二次曲線往後預測，附近有候選點就收，連續漏太多格就停 */
    let grown = 0, miss = 0, k = ks[ks.length - 1] + 1; const XY = q => [C[q][ar[q]][1] - bx, C[q][ar[q]][2] - by];
    while (k < F && miss <= Math.max(4, Math.floor(0.12 / fd)) && ks.length >= 5) {
      const kk = ks.slice(-8), tl = fts[kk[kk.length - 1]], tt = kk.map(q => fts[q] - tl), deg = kk.length >= 6 ? 2 : 1, w = kk.map((q, i) => 0.5 + 0.5 * i / (kk.length - 1)), px = polyfitW(tt, kk.map(q => XY(q)[0]), w, deg), py = polyfitW(tt, kk.map(q => XY(q)[1]), w, deg), dt = fts[k] - tl, xp = polyval(px, dt), yp = polyval(py, dt), sp = Math.hypot(px[px.length - 2], py[py.length - 2]) * fd;
      let dm = 1e18, j = -1; C[k].forEach((r, q) => { const d = Math.hypot(r[1] - bx - xp, r[2] - by - yp); if (d < dm) { dm = d; j = q; } });
      if (j >= 0 && dm <= Math.max(2.5 * S, 0.6 * sp) * (1 + 0.5 * miss)) { ks.push(k); ar[k] = j; mk[k] = 1; grown++; miss = 0; } else miss++; k++;
    }
    const pts = ks.map(q => [fts[q], C[q][ar[q]][1], C[q][ar[q]][2]]), sgz = ks.map(q => [C[q][ar[q]][7], C[q][ar[q]][4], C[q][ar[q]][3], C[q][ar[q]][WC]]);
    return { ok: true, n: ks.length, p, pts, sgz, g, fd, S, ext, val, grown, t0: pts[0][0], t1: pts[pts.length - 1][0], shape: [H, W] };
  };
  /* ── 回原始畫面沿線找（track.py）：第 k 格在 (x,y) 附近 R 像素內，只有這一格才有的亮（暗）點 ── */
  const pct = (arr, q) => { const b = Float32Array.from(arr).sort(), n = b.length; if (!n) return 0; const r = q / 100 * (n - 1), lo = Math.floor(r), hi = Math.min(n - 1, lo + 1); return b[lo] + (b[hi] - b[lo]) * (r - lo); };
  const patch1 = (G, pre, W, H, k, x, y, R, sgn, db) => {
    const r0 = Math.max(5, 0.8 * db + 2), B = Math.floor(R + r0 + 8), x0 = Math.floor(Math.max(0, x - B)), x1 = Math.floor(Math.min(W, x + B + 1)), y0 = Math.floor(Math.max(0, y - B)), y1 = Math.floor(Math.min(H, y + B + 1)), w = x1 - x0, h = y1 - y0; if (w < 8 || h < 8) return null;
    const f = G[k], RR = [2, 6, 14, 28].map(g => refsOf(G, k, [-g - 1, -g, g, g + 1])), tmp = new Float32Array(4), d0 = new Float32Array(w * h);
    for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) { const p = (yy + y0) * W + xx + x0, v = f[p]; let mx = -1e9; for (let q = 0; q < 4; q++) { if (!RR[q].length) { if (0 > mx) mx = sgn * v; continue; } const r = sgn * (v - medRef(RR[q], p, tmp)); if (r > mx) mx = r; } const r1 = sgn * (v - pre[p]); d0[yy * w + xx] = r1 < mx ? r1 : mx; }
    const d = blur(d0, w, h, K08), R2 = R * R; let pk = -1e18, pj = -1, any = false;
    for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) { const dx = xx + x0 - x, dy = yy + y0 - y; if (dx * dx + dy * dy <= R2) { any = true; if (d[yy * w + xx] > pk) { pk = d[yy * w + xx]; pj = yy * w + xx; } } }
    if (!any) return null; const med = medArr(d), dev = new Float32Array(d.length); for (let i = 0; i < d.length; i++) dev[i] = Math.abs(d[i] - med); const noise = 1.4826 * medArr(dev) + 0.6, py = (pj / w) | 0, px = pj - py * w;
    const hw = Math.floor(Math.max(3, 0.6 * db)), a0 = Math.max(0, py - hw), a1 = Math.min(h, py + hw + 1), b0 = Math.max(0, px - hw), b1 = Math.min(w, px + hw + 1); let sw = 0, sx = 0, sy = 0;
    for (let yy = a0; yy < a1; yy++) for (let xx = b0; xx < b1; xx++) { const v = Math.max(0, d[yy * w + xx] - 0.5 * pk); sw += v; sx += v * xx; sy += v * yy; }
    if (sw <= 0) return null; const cy = sy / sw + y0, cx = sx / sw + x0; let big = 999; if (pk > 0) { big = 0; for (let i = 0; i < d.length; i++) if (d[i] > 0.5 * pk) big++; }
    const ring = []; for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) { const rr = Math.hypot(xx + x0 - cx, yy + y0 - cy); if (rr >= r0 && rr <= r0 + 3) ring.push(d[yy * w + xx]); }
    const ratio = pk > 0 && ring.length ? pct(ring, 97) / pk : 9; let elong = 1, xs = [], ys = [];
    for (let yy = a0; yy < a1; yy++) for (let xx = b0; xx < b1; xx++) if (d[yy * w + xx] > 0.5 * pk) { xs.push(xx - b0); ys.push(yy - a0); }
    if (xs.length >= 6) { const n = xs.length, mx = xs.reduce((s, v) => s + v, 0) / n, my = ys.reduce((s, v) => s + v, 0) / n; let cxx = 0, cyy = 0, cxy = 0; for (let i = 0; i < n; i++) { cxx += (xs[i] - mx) * (xs[i] - mx); cyy += (ys[i] - my) * (ys[i] - my); cxy += (xs[i] - mx) * (ys[i] - my); } cxx = cxx / (n - 1) + 0.08; cyy = cyy / (n - 1) + 0.08; cxy /= n - 1; const tr = cxx + cyy, dd = Math.sqrt(Math.max(0, (cxx - cyy) * (cxx - cyy) / 4 + cxy * cxy)); elong = Math.sqrt((tr / 2 + dd) / Math.max(1e-9, tr / 2 - dd)); }
    return [cx, cy, pk / noise, pk, big, ratio, elong];
  };
  /* ── 沿曲線再往後追用的「這一格的球」（2026-12-24，docs/2026-12/2026-12-24_軌跡再研究.md）：(x,y) 附近 R 像素內，只有這一格才有的一小團 ──
     背景＝前後最近十幾格（near＝離這一格幾格）每個像素的中位數；差值做帶通（小模糊減大模糊：樹在搖、雲在飄的一大片會被減掉）；雜訊＝這一塊的中位絕對差；
     要夠明顯（zMin 倍雜訊）、是一小團（不是一條線、一大片）、四周一圈乾淨。回傳 [x, y, 幾倍雜訊]，沒有就 null。s＝畫面大小的倍數（1080×1920＝1） */
  const SPK = {}, spotKer = s => SPK[s] || (SPK[s] = [gker(Math.max(0.6, s)), gker(3 * s)]);
  TJ.spot = (G, W, H, k, x, y, R, near, s, zMin) => {
    const M = Math.ceil(R + 8 * s), xi = Math.round(x), yi = Math.round(y); if (xi < M || yi < M || xi >= W - M || yi >= H - M) return null; const refs = refsOf(G, k, near), nr = refs.length; if (nr < 4) return null;
    const w = 2 * M + 1, d0 = new Float32Array(w * w), tmp = new Float32Array(nr), f = G[k]; for (let yy = 0; yy < w; yy++) for (let xx = 0; xx < w; xx++) { const p = (yi - M + yy) * W + xi - M + xx; for (let q = 0; q < nr; q++) tmp[q] = refs[q][p]; d0[yy * w + xx] = f[p] - medSmall(tmp, nr); }
    const ks = spotKer(s), a = blur(d0, w, w, ks[0]), b = blur(d0, w, w, ks[1]), d = new Float32Array(w * w); for (let i = 0; i < d.length; i++) d[i] = Math.abs(a[i] - b[i]);
    /* 雜訊：帶通之後（還沒取絕對值）的中位絕對差 */ const sg = new Float32Array(w * w); for (let i = 0; i < sg.length; i++) sg[i] = a[i] - b[i]; const m0 = medArr(sg); for (let i = 0; i < sg.length; i++) sg[i] = Math.abs(sg[i] - m0); const sd = 1.4826 * medArr(sg) + 0.35;
    let pk = 0, px = -1, py = -1; const R2 = R * R; for (let yy = 0; yy < w; yy++) for (let xx = 0; xx < w; xx++) { const dx = xx - M, dy = yy - M; if (dx * dx + dy * dy <= R2 && d[yy * w + xx] > pk) { pk = d[yy * w + xx]; px = xx; py = yy; } } if (px < 0 || pk < zMin * sd) return null;
    /* 形狀：超過一半高的像素有幾個、拉得多長 */ const hw = Math.max(3, Math.round(5 * s)); let n = 0, sx = 0, sy = 0, sxx = 0, syy = 0, sxy = 0; for (let yy = Math.max(0, py - hw); yy <= Math.min(w - 1, py + hw); yy++) for (let xx = Math.max(0, px - hw); xx <= Math.min(w - 1, px + hw); xx++) if (d[yy * w + xx] > 0.5 * pk) { n++; sx += xx; sy += yy; sxx += xx * xx; syy += yy * yy; sxy += xx * yy; }
    if (n > 22 * s * s) return null; if (n >= 5) { const mx = sx / n, my = sy / n, cxx = (sxx - n * mx * mx) / (n - 1) + 0.08, cyy = (syy - n * my * my) / (n - 1) + 0.08, cxy = (sxy - n * mx * my) / (n - 1), tr = cxx + cyy, dd = Math.sqrt(Math.max(0, (cxx - cyy) * (cxx - cyy) / 4 + cxy * cxy)); if (Math.sqrt((tr / 2 + dd) / Math.max(1e-9, tr / 2 - dd)) > 3.2) return null; }
    /* 四周一圈（離 7–10 像素）不能也一樣亮：線、邊、一堆雜點 */ const ring = [], r0 = 49 * s * s, r1 = 100 * s * s; for (let yy = 0; yy < w; yy++) for (let xx = 0; xx < w; xx++) { const rr = (xx - px) * (xx - px) + (yy - py) * (yy - py); if (rr >= r0 && rr <= r1) ring.push(d[yy * w + xx]); } if (ring.length && pct(ring, 97) > 0.6 * pk) return null;
    let sw = 0, cx = 0, cy = 0; for (let yy = Math.max(0, py - 2); yy <= Math.min(w - 1, py + 2); yy++) for (let xx = Math.max(0, px - 2); xx <= Math.min(w - 1, px + 2); xx++) { const v = Math.max(0, d[yy * w + xx] - 0.3 * pk); sw += v; cx += v * xx; cy += v * yy; }
    return [xi - M + cx / sw, yi - M + cy / sw, pk / sd];
  };
  /* ── 沿線疊加（2026-12-25，docs/2026-12/2026-12-25_軌跡更完整.md）：一格一格找不到（球旁邊有收桿的球桿、球太淡）時，把接下來十幾格「沿著同一條平滑的路」的反應加起來看 ──
     fr＝這一段的每一格 { k, x, y（照曲線球該在的位置，G 的座標）, u（0–1：在這一段的哪裡）, refs（當背景的 4 格）, sh（那 4 格各自要挪幾個像素：鏡頭晃動） }。
     每一格：減掉 4 格背景的中位數 → 帶通 → 只留「一小團」（四個方向、3 像素外的兩邊都比它低；一條線、一道邊不算：收桿時停在天空裡的球桿）→ 除以這一小區的雜訊（中位數，球桿只佔一小部分不會把它拉高）。
     每一條候選的路＝終點偏多少（R 以內）＋中間彎多少；分數＝每一格的反應（最多算 6）加起來。同樣的找法在旁邊 30 個位置（離 44–76 像素）各做一次，那是「這裡沒有球時會找到多少」；
     要比那 30 個的平均高 5 個標準差、比其中最高的高三成、一半以上的格子有反應才算。回傳 { ok, g, sc, dmax, hit, pol, pts: [[第幾格, x, y, z]] } */
  /* 大的那一次模糊（標準差約 3 像素）用三次方框平均代替：每個像素的工作量和模糊多寬無關，比 25 格的高斯快五倍以上；只拿來減掉一大片的明暗，不需要很準 */
  const boxPass = (src, dst, W, H, r, vert) => { const n = vert ? H : W, m = vert ? W : H, st = vert ? W : 1, inv = 1 / (2 * r + 1); for (let j = 0; j < m; j++) { const o = vert ? j : j * W; let acc = 0; for (let i = -r; i <= r; i++) acc += src[o + Math.min(n - 1, Math.max(0, i)) * st]; for (let i = 0; i < n; i++) { dst[o + i * st] = acc * inv; acc += src[o + Math.min(n - 1, i + r + 1) * st] - src[o + Math.max(0, i - r) * st]; } } };
  const blurWide = (src, W, H, s) => { const a = new Float32Array(W * H), b = new Float32Array(W * H), rs = [Math.max(1, Math.round(2 * s)), Math.max(1, Math.round(3 * s)), Math.max(1, Math.round(3 * s))]; let x = src; for (const r of rs) { boxPass(x, a, W, H, r, 0); boxPass(a, b, W, H, r, 1); x = b; } return b; };
  const SKD = (() => { const o = []; [44, 60, 76].forEach(d => { for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 + d; o.push([Math.cos(a) * d, Math.sin(a) * d]); } }); return o; })();
  TJ.stackWin = (G, W, H, fr, R, s, quick) => {
    const n = fr.length; let lx = 1e9, ly = 1e9, hx = -1e9, hy = -1e9; fr.forEach(f => { lx = Math.min(lx, f.x); ly = Math.min(ly, f.y); hx = Math.max(hx, f.x); hy = Math.max(hy, f.y); });
    /* quick：先只算路附近的一小塊，連「每一格平均 1 倍雜訊」都不到就不用算旁邊那 30 個位置（大部分的段落到這裡就結束） */ const M = Math.ceil(R + (quick ? 14 : 84) * s), bx0 = Math.max(0, Math.floor(lx - M)), by0 = Math.max(0, Math.floor(ly - M)), bx1 = Math.min(W, Math.ceil(hx + M) + 1), by1 = Math.min(H, Math.ceil(hy + M) + 1), w = bx1 - bx0, h = by1 - by0; if (w < 40 || h < 40) return null;
    const ks = spotKer(s), N = w * h, B = Math.max(8, Math.round(16 * s)), bw = Math.ceil(w / B), bh = Math.ceil(h / B), D3 = Math.max(2, Math.round(3 * s)), D2 = Math.max(1, Math.round(2 * s)), dirs = [D3, D3 * w, D2 * w + D2, D2 * w - D2], maps = [], hist = new Uint16Array(256); let nz = 0, ns = 0;
    for (const f of fr) { const g = G[f.k], rf = f.refs.map(j => G[j]); if (!g || rf.length !== 4 || rf.some(x => !x)) { maps.push(null); continue; }
      const d = new Float32Array(N), so = f.sh.map(v => v[1] * W + v[0]), L = g.length; for (let y = 0; y < h; y++) { let p = (by0 + y) * W + bx0; for (let x = 0; x < w; x++, p++) { let a = p + so[0], b = p + so[1], c = p + so[2], e = p + so[3]; a = rf[0][a < 0 ? 0 : a >= L ? L - 1 : a]; b = rf[1][b < 0 ? 0 : b >= L ? L - 1 : b]; c = rf[2][c < 0 ? 0 : c >= L ? L - 1 : c]; e = rf[3][e < 0 ? 0 : e >= L ? L - 1 : e]; let lo = a, hi = a; if (b < lo) lo = b; else if (b > hi) hi = b; if (c < lo) lo = c; else if (c > hi) hi = c; if (e < lo) lo = e; else if (e > hi) hi = e; d[y * w + x] = g[p] - (a + b + c + e - lo - hi) * 0.5; } }
      const b = blur(d, w, h, ks[0]), b3 = blurWide(d, w, h, s); for (let i = 0; i < N; i++) b[i] -= b3[i];
      const sd = new Float32Array(bw * bh); for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++) { /* 中位數用計數的（一格 0.05 階，256 格）：排序太慢 */ hist.fill(0); let m = 0; for (let y = by * B; y < Math.min(h, by * B + B); y++) for (let x = bx * B; x < Math.min(w, bx * B + B); x++) { const v = Math.abs(b[y * w + x]) * 20; hist[v > 255 ? 255 : v | 0]++; m++; } let c = 0, q = 0; while (q < 255 && (c += hist[q]) <= (m >> 1)) q++; sd[by * bw + bx] = 1.4826 * (q + 0.5) / 20 + 0.25; nz += sd[by * bw + bx]; ns++; }
      const z = [new Float32Array(N), new Float32Array(N)], zd = [new Float32Array(N), new Float32Array(N)];
      for (let y = D3; y < h - D3; y++) for (let x = D3; x < w - D3; x++) { const i = y * w + x, v = b[i], pol = v > 0 ? 1 : -1, p = pol * v; let m = p; for (let q = 0; q < 4 && m > 0; q++) { const a = pol * b[i + dirs[q]], c = pol * b[i - dirs[q]], e = p - Math.max(a, c, 0); if (e < m) m = e; } if (m > 0) { const sv = sd[((y / B) | 0) * bw + ((x / B) | 0)]; /* 很強、兩邊卻有一邊差不多強：是線或邊上的起伏，不是一小團 */ if (m >= 0.5 * p - sv) z[pol > 0 ? 0 : 1][i] = m / sv; } }
      for (let q = 0; q < 2; q++) { const a = z[q], o = zd[q]; for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const i = y * w + x; let m = a[i]; if (a[i - 1] > m) m = a[i - 1]; if (a[i + 1] > m) m = a[i + 1]; for (let e = -1; e <= 1; e++) { if (a[i - w + e] > m) m = a[i - w + e]; if (a[i + w + e] > m) m = a[i + w + e]; } o[i] = m; } }
      maps.push({ b, z, zd }); }
    if (maps.filter(Boolean).length < Math.max(6, n >> 1)) return null;
    /* 候選的路：終點偏 (ex, ey)、中間彎 (cx, cy)；每一格的位移先算好 */ const st = R <= 10 * s ? 1 : 2, E = [], bend = [-2.5 * s, 0, 2.5 * s]; for (let ex = -Math.floor(R); ex <= R; ex += st) for (let ey = -Math.floor(R); ey <= R; ey += st) if (ex * ex + ey * ey <= R * R) for (const cx of bend) for (const cy of bend) E.push([ex, ey, cx, cy]);
    const nh = E.length, ox = new Float32Array(nh * n), oy = new Float32Array(nh * n); for (let j = 0; j < nh; j++) for (let i = 0; i < n; i++) { const u = fr[i].u, v = 4 * u * (1 - u); ox[j * n + i] = E[j][0] * u + E[j][2] * v; oy[j * n + i] = E[j][1] * u + E[j][3] * v; }
    const inBox = (dx, dy) => fr.every(f => f.x + dx - R - 4 > bx0 && f.y + dy - R - 4 > by0 && f.x + dx + R + 4 < bx1 - 1 && f.y + dy + R + 4 < by1 - 1);
    const run = (q, dx, dy) => { let best = -1, bj = 0; for (let j = 0; j < nh; j++) { let S = 0; for (let i = 0; i < n; i++) { const m = maps[i]; if (!m) continue; const x = Math.round(fr[i].x + dx + ox[j * n + i]) - bx0, y = Math.round(fr[i].y + dy + oy[j * n + i]) - by0, v = m.zd[q][y * w + x]; S += v > 6 ? 6 : v; } if (S > best) { best = S; bj = j; } } return [best, bj]; };
    if (!inBox(0, 0)) return null; let out = null; const nOk = maps.filter(Boolean).length; const hitOf = (q, j) => { let c = 0; for (let i = 0; i < n; i++) { const m = maps[i]; if (m && m.zd[q][(Math.round(fr[i].y + oy[j * n + i]) - by0) * w + Math.round(fr[i].x + ox[j * n + i]) - bx0] >= 1.5) c++; } return c; }; if (quick) { const a = run(0, 0, 0), b = run(1, 0, 0); return { pre: (a[0] >= 1.1 * nOk && hitOf(0, a[1]) >= (n >> 1)) || (b[0] >= 1.1 * nOk && hitOf(1, b[1]) >= (n >> 1)) }; }
    for (let q = 0; q < 2; q++) { const me = run(q, 0, 0), dec = []; /* 自己都不到「每一格平均 1.1 倍雜訊」就不用和旁邊比了 */ if (me[0] < 1.1 * nOk) continue; for (const d of SKD) if (inBox(d[0] * s, d[1] * s)) dec.push(run(q, d[0] * s, d[1] * s)[0]); if (dec.length < 12) continue;
      let mu = 0, va = 0, dmax = 0; dec.forEach(v => { mu += v; if (v > dmax) dmax = v; }); mu /= dec.length; dec.forEach(v => { va += (v - mu) * (v - mu); }); const g = (me[0] - mu) / (Math.sqrt(va / dec.length) + 0.5); if (!out || g > out.g) out = { g, sc: me[0], dmax, mu, j: me[1], q, nd: dec.length }; }
    if (!out) return null; const j = out.j, q = out.q, pol = q ? -1 : 1, pts = []; let hit = 0;
    for (let i = 0; i < n; i++) { const m = maps[i]; if (!m) continue; const x = Math.round(fr[i].x + ox[j * n + i]) - bx0, y = Math.round(fr[i].y + oy[j * n + i]) - by0; if (m.zd[q][y * w + x] >= 1.5) hit++; let pv = 0, px = x, py = y; for (let yy = y - 2; yy <= y + 2; yy++) for (let xx = x - 2; xx <= x + 2; xx++) { const v = m.z[q][yy * w + xx]; if (v > pv) { pv = v; px = xx; py = yy; } } if (pv < 1.8) continue;
      let sw = 0, cx = 0, cy = 0; for (let yy = py - 2; yy <= py + 2; yy++) for (let xx = px - 2; xx <= px + 2; xx++) { const v = Math.max(0, pol * m.b[yy * w + xx]); sw += v; cx += v * xx; cy += v * yy; } pts.push(sw > 0 ? [i, bx0 + cx / sw, by0 + cy / sw, pv] : [i, bx0 + px, by0 + py, pv]); }
    return { ok: out.g > 5 && out.sc > 1.3 * out.dmax && hit >= (n >> 1), g: +out.g.toFixed(1), sc: +out.sc.toFixed(1), dmax: +out.dmax.toFixed(1), hit, n, pol, pts, noise: +(nz / Math.max(1, ns)).toFixed(2) }; };
  /* 球相對背景有時亮有時暗（上升時被太陽照亮、下降時背光），兩種都看，取明顯的 */
  const patch = (G, pre, W, H, k, x, y, R, db) => { const a = patch1(G, pre, W, H, k, x, y, R, 1, db), b = patch1(G, pre, W, H, k, x, y, R, -1, db); return a && (!b || a[2] >= b[2]) ? a : b; };
  TJ.patch = patch;
  TJ.refine = (r, G, ts, W, H, ball, pre, y1, o) => {
    o = o || {}; const S = r.S, fd = r.fd, bx = ball[0], by = ball[1], g = r.g, DB = 0.0427 * g.pxm, Hc = y1, nearest = t => { let b = -1, bd = 1e9; for (let i = 0; i < ts.length; i++) { if (!G[i]) continue; const d = Math.abs(ts[i] - t); if (d < bd) { bd = d; b = i; } } return b; };
    /* 背景的紋理（9×9 的標準差）：樹、橋、草上的點門檻加倍 */
    const tex = (x, y) => { x = Math.round(Math.min(W - 1, Math.max(0, Math.floor(x)))); y = Math.min(Hc - 1, Math.max(0, Math.floor(y))); let s = 0, s2 = 0; for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) { const v = pre[r101(y + dy, Hc) * W + r101(x + dx, W)]; s += v; s2 += v * v; } return Math.sqrt(Math.max(0, s2 / 81 - s * s / 6561)); };
    const ELM = t => { const a = pred(r.p, t), b = pred(r.p, t + fd); return 1.8 + Math.hypot(b[0] - a[0], b[1] - a[1]) / 3; }, BIG = Math.max(60 * S * S, 2 * DB * DB), byk = new Map();
    /* 先確認第一段的每一點：回原始畫面看那裡是不是一個小而明顯的點；留下最密的一段 */
    r.pts.forEach(q => { const k = nearest(q[0]), c = patch(G, pre, W, Hc, k, q[1], q[2], Math.ceil(2.5 * S), DB); if (c && c[2] >= ZC && c[3] >= 3.5 && c[4] <= BIG && c[5] < RING && c[6] < ELM(q[0]) && (tex(c[0], c[1]) <= 8 || c[2] >= 2 * ZC)) byk.set(k, [q[0], c[0], c[1], c[2], 0]); });
    const i0 = nearest(r.pts[0][0]), i1 = nearest(r.pts[r.pts.length - 1][0]); let best = 0, cur = 0, s0 = i0, seg = null;
    for (let k = i0; k <= i1; k++) { if (!G[k]) continue; if (cur <= 0) { cur = 0; s0 = k; } cur += (byk.has(k) ? 1 : -1.2) * fd * 60; if (cur > best) { best = cur; seg = [s0, k]; } }
    if (!seg) return []; let pts = []; for (let k = seg[0]; k <= seg[1]; k++) if (byk.has(k)) pts.push(byk.get(k)); if (pts.length < 3) return pts;
    /* 往後追：不能比起點低；過了最高點之後只能往下 */
    let k = nearest(pts[pts.length - 1][0]) + 1, miss = 0; const MAXMISS = Math.max(5, Math.floor(0.2 / fd)), tEnd = o.tEnd || 3.6;
    while (k < ts.length && G[k] && ts[k] < tEnd && miss <= MAXMISS) {
      if (o.dead && o.dead()) break;
      const P = pts.slice(-7), tl = P[P.length - 1][0], tt = P.map(q => q[0] - tl), deg = P.length >= 6 ? 2 : 1, w = P.map((q, i) => 0.4 + 0.6 * i / (P.length - 1)), px = polyfitW(tt, P.map(q => q[1]), w, deg), py = polyfitW(tt, P.map(q => q[2]), w, deg), dt = ts[k] - tl, xp = polyval(px, dt), yp = polyval(py, dt), sp = Math.hypot(px[px.length - 2], py[py.length - 2]) * fd;
      if (!(xp >= 2 && xp < W - 2 && yp >= 2 && yp < Hc - 2)) break;
      const c = patch(G, pre, W, Hc, k, xp, yp, Math.ceil(Math.max(8 * S, 1.5 * sp + 2 * S) * (1 + 0.3 * miss)), DB); let ok = !!(c && c[2] >= ZC && c[3] >= 3.5 && c[4] <= 1.3 * BIG && c[5] < RING && c[6] < 1.8 + sp / 3);
      if (ok) { const L = pts[pts.length - 1], den = Math.max(ts[k] - L[0], fd), vx = (c[0] - L[1]) / den * fd, vy = (c[1] - L[2]) / den * fd; if (tex(c[0], c[1]) > 6 && c[2] < 2 * ZC) ok = false; if (c[1] > by - 0.03 * g.h) break; if (py[py.length - 2] * fd > 0.3 && (vy < -1.0 * S || Math.abs(vx) > Math.abs(vy) + 1.0 * S)) ok = false; }
      if (ok) { pts.push([ts[k], c[0], c[1], c[2], 1]); miss = 0; } else miss++; k++;
    }
    /* 往前補：照模型的位置，一格一格往起點找 */
    k = nearest(pts[0][0]) - 1; const front = [];
    while (k >= 0 && G[k] && ts[k] > r.p[5] + 0.5 * fd && ts[k] > 0) {
      const [u, y] = pred(r.p, ts[k]), xp = u + bx, yp = y + by, dist = Math.hypot(u, y); if (dist < 0.05 * g.h) break;
      const c = (xp >= 2 && xp < W - 2 && yp >= 2 && yp < Hc - 2) ? patch(G, pre, W, Hc, k, xp, yp, Math.ceil(3 * S + 0.02 * dist), DB) : null;
      if (c && c[2] >= ZC && c[3] >= 3.5 && c[5] < RING && c[6] < ELM(ts[k])) front.push([ts[k], c[0], c[1], c[2], 2]); k--;
    }
    return front.reverse().concat(pts);
  };
  /* 遠的小點整條路：候選點 → 串線 → 沿線追。回傳和 track.py 同樣的欄位。
     減法（2026-12-15，使用者：別的 App 是即時的，一桿算好幾秒不及格）：
     1. 只看球附近那一塊（左右 0.85、往上 2.5 個站姿高度；測試集追到的球最遠到 0.62、2.11），不到整張的六成
     2. 候選點先只找擊球後 0.45 秒；串得起來、沿線追得下去就不用再找（63 桿裡 53 桿這樣就夠），不夠才找到 1.2 秒 */
  const cropTo = (g, W, c) => { const o = new Uint8Array(c.w * c.h); for (let y = 0; y < c.h; y++) o.set(g.subarray((y + c.y0) * W + c.x0, (y + c.y0) * W + c.x0 + c.w), y * c.w); return o; };
  TJ.far = (G, ts, W, H, ball, hStand, pose, o) => {
    o = o || {}; const tm = {}, t0 = Date.now(), h = hStand || 0.36 * H, c = { x0: Math.max(0, Math.floor(ball[0] - 0.85 * h)), y0: Math.max(0, Math.floor(ball[1] - 2.5 * h)) }; c.w = Math.min(W, Math.ceil(ball[0] + 0.85 * h)) - c.x0; c.h = Math.floor(Math.min(H, ball[1] + 0.02 * H)) - c.y0;
    const Gc = G.map(g => g ? cropTo(g, W, c) : null), bc = [ball[0] - c.x0, ball[1] - c.y0], pc = (pose || []).map(q => ({ t: q.t, lm: q.lm.map(p => [p[0] - c.x0, p[1] - c.y0, p[2]]) })), S0 = W < c.h + c.y0 ? Math.max(c.h + c.y0, W) / 1280 : W / 720, tsv = ts.filter((t, i) => G[i]); tm.crop = Date.now() - t0;
    const D = TJ.detectInit(Gc, ts, c.w, H, bc, c.h, S0); tm.bg = Date.now() - t0 - tm.crop; let r = null; tm.detect = 0; tm.fit = 0; tm.refine = 0;
    for (const T1 of (o.T1 ? [o.T1] : [0.45, 1.2])) {
      let t1 = Date.now(); TJ.detectMore(D, Gc, ts, c.w, bc, T1); tm.detect += Date.now() - t1; t1 = Date.now(); r = TJ.fit(D.cand, tsv, W, H, bc, hStand, pc, o); tm.fit += Date.now() - t1; r.candC = D.cand; r.T1 = T1; r.ncand = D.cand.length; r.tm = tm; r.pre = D.pre; r.N = D.N; r.S0 = S0; r.y1 = c.h; r.crop = c; r.Gc = Gc; r.ballc = bc; r.ball = ball;
      if (!r.ok) continue; t1 = Date.now(); TJ.farFinish(r, G, ts, W, H, o); tm.refine += Date.now() - t1; if (r.found && r.n >= 6 && r.n2 >= 8 && r.t1 >= T1 - 0.05) break;
    }
    tm.all = Date.now() - t0; return r;
  };
  /* 往回接（2026-12-16，鐵桿、挖起桿：球剛出去那幾格在人身上看不到，串到的是最高點附近那一段，位移太小被當成「沒找到」）：
     串到的線起點離擊球超過 0.15 秒時，從第一點照最近兩點的速度一格一格往回找候選點：要朝球座的方向、每一步比上一步長（往回是越來越快）但不超過 2.4 倍、
     離預測的位置不超過半步；漏一格可以，連漏兩格就停。接到的點插在前面（記號 3） */
  TJ.backFill = (pts, cand, ts, G, ball, S, h) => {
    if (pts.length < 4 || pts[0][0] < 0.15) return 0; const by = new Map(); for (const c of cand) { const k = Math.round(c[0] * 1000); if (!by.has(k)) by.set(k, []); by.get(k).push(c); }
    const fr = []; ts.forEach((t, i) => { if (G[i] && t > 0.02 && t < pts[0][0] - 1e-4) fr.push(t); }); let a = pts[0], b = pts[1], n = 0, miss = 0, k = fr.length - 1; if (b[0] - a[0] > 0.11) return 0;
    let vx = (a[1] - b[1]) / (b[0] - a[0]), vy = (a[2] - b[2]) / (b[0] - a[0]); if ((ball[0] - a[1]) * vx + (ball[1] - a[2]) * vy <= 0) return 0;
    for (; k >= 0 && miss < 2; k--) { const t = fr[k], dt = a[0] - t; if (dt < 0.004) continue; const px = a[1] + vx * dt * 1.2, py = a[2] + vy * dt * 1.2, step = Math.hypot(vx, vy) * dt, R = Math.max(5 * S, 0.5 * step); let best = null, bd = R;
      for (const c of by.get(Math.round(t * 1000)) || []) { const d = Math.hypot(c[1] - px, c[2] - py), mv = Math.hypot(c[1] - a[1], c[2] - a[2]), fw = (c[1] - a[1]) * vx + (c[2] - a[2]) * vy; if (d < bd && fw > 0 && mv > 0.8 * step && mv < 2.4 * step + 3 * S) { bd = d; best = c; } }
      if (!best) { miss++; continue; } if (Math.hypot(best[1] - ball[0], best[2] - ball[1]) < 0.05 * h) break; vx = (best[1] - a[1]) / dt; vy = (best[2] - a[2]) / dt; b = a; a = [t, best[1], best[2], best[3], 3]; pts.unshift(a); n++; miss = 0; }
    return n; };
  /* 球往旁邊飛得遠（右曲、打偏）會從「球附近那一塊」的左右邊出去，沿線追就停在邊上（2026-12-24：1659 第 1 桿往右 25°，0.8 秒就到邊）：
     配好的曲線在解出來的畫格裡會走出去時，把那一塊往那一邊加寬、背景重算，其他座標跟著改。回傳有沒有加寬 */
  TJ.widen = (r, G, ts, W, q) => {
    const c = r.crop, C = q && q.curve, tE = Math.min(ts[ts.length - 1] - q.t0, C[C.length - 1][0]); if (!c || !C) return false; let lo = c.x0, hi = c.x0 + c.w; const m = Math.ceil(24 * (r.S || 1)); for (const p of C) { if (p[0] > tE) break; if (!(p[2] > c.y0 && p[2] < c.y0 + c.h)) continue; lo = Math.min(lo, p[1] - m); hi = Math.max(hi, p[1] + m); }
    const x0 = Math.max(0, Math.floor(lo)), x1 = Math.min(W, Math.ceil(hi)), dx = c.x0 - x0; if (x0 >= c.x0 && x1 <= c.x0 + c.w) return false; const c2 = { x0, y0: c.y0, w: x1 - x0, h: c.h }; r.crop = c2; r.Gc = G.map(g => g ? cropTo(g, W, c2) : null); r.pre = TJ.background(r.Gc, preIdx(ts, r.Gc), c2.w, r.y1).pre;
    if (dx) { const mv = L => L && L.map(p => { const z = p.slice(); z[1] += dx; return z; }); r.ptsC = mv(r.ptsC); r.candC = mv(r.candC); if (r.ballc) r.ballc = [r.ballc[0] + dx, r.ballc[1]]; } return true; };
  /* 沿線追（可以在多解了後面的畫格之後再叫一次，從第一段的點重新追）。在裁過的那一塊裡做，回傳的點換回整張畫面的座標 */
  TJ.addGc = (r, G, W) => { for (let i = r.Gc.length; i < G.length; i++) r.Gc.push(G[i] ? cropTo(G[i], W, r.crop) : null); return r; };
  TJ.farFinish = (r, G, ts, W, H, o) => {
    TJ.addGc(r, G, W); const c = r.crop; if (!r.ptsC) r.ptsC = r.pts;
    const pc0 = TJ.refine(Object.assign({}, r, { pts: r.ptsC }), r.Gc, ts, c.w, c.h, r.ballc, r.pre, c.h, o || {}), nb = (o && o.noBack) || !r.candC ? 0 : TJ.backFill(pc0, r.candC, ts, r.Gc, r.ballc, r.S || 1, r.g.h); r.back = nb;
    const pts = pc0.map(q => [q[0], q[1] + c.x0, q[2] + c.y0, q[3], q[4]]); r.pts0 = r.ptsC.map(q => [q[0], q[1] + c.x0, q[2] + c.y0]); r.pts = pts; r.n2 = pts.length; if (pts.length < 3) { r.found = false; r.grade = "-"; return r; }
    let span = 0, it = 0; pts.forEach((q, i) => { span = Math.max(span, Math.hypot(q[1] - pts[0][1], q[2] - pts[0][2]) / r.g.h); if (q[2] < pts[it][2]) it = i; }); r.span = span; r.t0 = pts[0][0]; r.t1 = pts[pts.length - 1][0]; r.dur = r.t1 - r.t0;
    r.apex = it < pts.length - 3 && pts[pts.length - 1][2] - pts[it][2] > 4 * r.S; r.found = pts.length >= 5 && span >= 0.06; r.grade = r.found ? (r.apex || r.dur >= 0.8 ? "A" : "B") : "-"; return r;
  };
});
SWING.tjMods[SWING.tjMods.length - 1]();
