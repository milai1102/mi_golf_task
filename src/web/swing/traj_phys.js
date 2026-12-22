/* 軌跡的物理曲線（scripts/traj/phys.py 搬過來）：追到的點只是線索，畫出來的是飛行模型（重力＋阻力＋升力）算的整條線。
   相機從後面拍；地平線從畫面找（找不到當相機水平），焦距 0.79×畫面高（廣角 ×0.7），球離相機多遠用站姿高度估（約 1.55 公尺）。
   每一桿回傳初速、起飛角、方向、飛行距離、曲線，和「這個數字能不能信」（trust：meas 量到的／prior 靠球桿常態／none 不給距離）。 */
/* 包成一個函式放進 SWING.tjMods：網頁把這幾段的原始碼丟進 Worker 執行（算的時候畫面不會停住），node 測試照舊直接執行 */
(SWING.tjMods = SWING.tjMods || []).push(function () {
  const TJ = SWING.traj, G_ = 9.81, KD = 0.0045, KL0 = 0.003, rad = d => d * Math.PI / 180, deg = r => r * 180 / Math.PI;
  /* 畫面裡的地平線：天空（亮、顏色淡，或偏藍）從上面往下到哪一列為止；取各欄裡偏低的（第 80 百分位）。找不到天空回傳 null。bg 是 RGBA */
  TJ.skyline = (bg, W, H) => {
    const k = 4, w = (W / k) | 0, h = (H / k) | 0, sky = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let r = 0, g = 0, b = 0; for (let dy = 0; dy < k; dy++) for (let dx = 0; dx < k; dx++) { const p = ((y * k + dy) * W + x * k + dx) * 4; r += bg[p]; g += bg[p + 1]; b += bg[p + 2]; } r = Math.round(r / 16); g = Math.round(g / 16); b = Math.round(b / 16); const v = Math.max(r, g, b), mn = Math.min(r, g, b), s = v ? Math.round(255 * (v - mn) / v) : 0; sky[y * w + x] = ((v > 120 && s < 70) || (v > 110 && b >= g && b > r + 8)) ? 1 : 0; }
    const mor = (src, ero) => { const t = new Uint8Array(w * h), o = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let v = ero ? 1 : 0; for (let d = -2; d <= 2; d++) { const xx = x + d; if (xx < 0 || xx >= w) continue; if (ero ? !src[y * w + xx] : src[y * w + xx]) { v = ero ? 0 : 1; break; } } t[y * w + x] = v; } for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let v = ero ? 1 : 0; for (let d = -2; d <= 2; d++) { const yy = y + d; if (yy < 0 || yy >= h) continue; if (ero ? !t[yy * w + x] : t[yy * w + x]) { v = ero ? 0 : 1; break; } } o[y * w + x] = v; } return o; };
    const m = mor(mor(sky, true), false), rows = [];
    for (let x = 0; x < w; x++) { let run = 0, y = 0; while (y < h && (m[y * w + x] || run < 3)) { run = m[y * w + x] ? 0 : run + 1; y++; } const r = (y - run) * k; if (r > 0.15 * H && r < 0.8 * H) rows.push(r); }
    if (rows.length <= 0.3 * w) return null; rows.sort((a, b) => a - b); const q = 0.8 * (rows.length - 1), lo = Math.floor(q), hi = Math.min(rows.length - 1, lo + 1); return rows[lo] + (rows[hi] - rows[lo]) * (q - lo);
  };
  /* 遠方草地的上緣（使用者 2026-12-17：有屋頂的練習場看不到天空）：畫面左右兩條（人站在中間）從 0.4 往下找，第一個連續幾列大半是綠色的地方。兩邊差太多就不信。bg 是 RGBA */
  TJ.grass = (bg, W, H) => {
    const k = 4, w = (W / k) | 0, y0 = Math.floor(0.4 * H / k), y1 = Math.floor(0.82 * H / k), run = Math.max(3, Math.round(0.008 * H / k)), got = [];
    for (const [a, b] of [[0.02, 0.23], [0.72, 0.98]]) { const x0 = Math.floor(a * w), x1 = Math.floor(b * w), fr = [];
      for (let y = y0; y < y1; y++) { let g = 0; for (let x = x0; x < x1; x++) { const p = ((y * k) * W + x * k) * 4, r = bg[p], gg = bg[p + 1], bb = bg[p + 2], v = Math.max(r, gg, bb), mn = Math.min(r, gg, bb), c = v - mn; if (v <= 50 || c * 255 <= 60 * v) continue; let hh = v === r ? 60 * ((gg - bb) / c) : v === gg ? 60 * ((bb - r) / c + 2) : 60 * ((r - gg) / c + 4); if (hh < 0) hh += 360; if (hh > 56 && hh < 150) g++; } fr.push(g / Math.max(1, x1 - x0)); }
      for (let i = 0; i + run <= fr.length; i++) { let ok = true; for (let j = i; j < i + run; j++) if (fr[j] <= 0.6) { ok = false; break; } if (ok) { got.push((y0 + i) * k); break; } } }
    if (!got.length) return null; if (got.length === 2 && Math.abs(got[0] - got[1]) > 0.03 * H) return null; return got.reduce((x, y) => x + y, 0) / got.length;
  };
  /* 地平線在畫面哪一列。**錄影時記了手機仰角就一律用仰角**（2026-12-22）：地平線＝畫面中間＋焦距×tan(仰角)（正＝鏡頭往上，地平線往下），同一段腳架錄的每一桿都一樣。
     天空下緣、草地上緣都只是「看起來像」：球場的天空下緣是樹梢（2026-12-18），室內的是天花板和牆的交界；室內草皮墊的邊緣只離幾公尺，一定在真的地平線下面。
     測試集戶外 46 段有仰角的本來就都用仰角；找得到遠方草地上緣的 37 段裡 35 段差不到畫面高 2.5%，另外兩段是草地找錯列，沒有一段是仰角錯。正負號也不用另外查：左右傾 8°、仰角 30° 以內時手機是直立的，正負號由重力的方向直接決定（tilt.js）。
     沒有仰角（沒給權限、別的地方來的檔）才看天空、再看草地；都沒有回傳 null（照舊當相機水平）。k＝地平線可以挪多少（畫面高的比例） */
  TJ.horizon = (a, sky, gr) => {
    const H = a.H, f = 0.79 * H * (a.zoom && a.zoom < 1 ? 0.7 : 1), t = a.tilt;
    const ty = t && isFinite(t[0]) && Math.abs(t[0]) <= 30 && !(Math.abs(t[1] || 0) > 8) ? H / 2 + f * Math.tan(rad(t[0])) : null;
    if (ty != null && ty > 0.3 * H && ty < 0.88 * H) return { y: ty, how: "tilt", k: 0.02, sky, gr };
    if (sky != null) return { y: sky, how: "sky", k: 0.02, ty }; if (gr != null) return { y: gr, how: "grass", k: 0.03, ty }; return null;
  };
  /* 看得到外面（遠方的天空或草地）嗎：有仰角時，天空的下緣要在地平線上面不遠（畫面高 12% 內），草地的上緣要貼著地平線（5% 內）；天花板、腳下的草皮墊都不算。沒有仰角就照顏色 */
  TJ.outdoor = (H, hz, sky, gr) => { if (!hz || hz.how !== "tilt") return sky != null || gr != null; return (sky != null && hz.y - sky <= 0.12 * H && hz.y - sky >= -0.05 * H) || (gr != null && Math.abs(hz.y - gr) <= 0.05 * H); };
  const cam = (r, dyh) => { const H = r.H, W = r.W, f = 0.79 * H * (r.zoom && r.zoom < 1 ? 0.7 : 1), pxm = r.g.h / 1.55, bx = r.tee[0], by = r.tee[1]; let yh = r.sky || H / 2; let ch = r.camHfix || Math.min(r.sky ? 2.0 : 1.6, Math.max(r.sky ? 0.4 : 0.7, (by - yh) / pxm)); yh = by - ch * pxm; yh += (dyh || 0) * H; ch = (by - yh) / pxm; return { f, pxm, Z0: f / pxm, cx: W / 2, yh, camH: ch, bx, by, X0: (bx - W / 2) / pxm, W, H }; };
  /* 飛行：回傳每 dt 一點的 t、x（右）、y（上）、z（前）；落地就停 */
  const sim = (s, th, ph, kl, tmax, ground, side) => {
    const dt = 0.01; let vx = s * Math.cos(th) * Math.sin(ph), vy = s * Math.sin(th), vz = s * Math.cos(th) * Math.cos(ph), x = 0, y = 0, z = 0, t = 0; const n = Math.ceil(tmax / dt) + 3, T = new Float64Array(n), X = new Float64Array(n), Y = new Float64Array(n), Z = new Float64Array(n); let m = 1; side = side || 0;
    while (t < tmax && m < n) {
      for (let q = 0; q < 2; q++) { const h = dt / 2, v = Math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-9, hz = Math.sqrt(vx * vx + vz * vz) + 1e-9, lx = -vy * vx / hz / v, ly = hz / v, lz = -vy * vz / hz / v, ax = -KD * v * vx + kl * v * v * lx + side * vz / hz, ay = -G_ - KD * v * vy + kl * v * v * ly, az = -KD * v * vz + kl * v * v * lz - side * vx / hz; vx += ax * h; vy += ay * h; vz += az * h; x += vx * h; y += vy * h; z += vz * h; }
      t += dt; T[m] = t; X[m] = x; Y[m] = y; Z[m] = z; m++; if (ground && y < 0 && t > 0.05) break;
    }
    return { n: m, T, X, Y, Z };
  };
  TJ.sim = sim;
  const projAt = (C, S, i) => { const Z = C.Z0 + S.Z[i]; return [C.cx + C.f * (C.X0 + S.X[i]) / Z, C.yh - C.f * (S.Y[i] - C.camH) / Z]; };
  /* Nelder–Mead */
  const nm = (fun, x0, step, it) => {
    const n = x0.length; let S = [x0.slice()]; for (let i = 0; i < n; i++) { const p = x0.slice(); p[i] += step[i]; S.push(p); } let F = S.map(fun);
    for (let q = 0; q < it; q++) {
      const o = F.map((v, i) => i).sort((a, b) => F[a] - F[b]); S = o.map(i => S[i]); F = o.map(i => F[i]); const c = new Array(n).fill(0); for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) c[j] += S[i][j] / n; const w = S[n], xr = c.map((v, j) => v + (v - w[j])), fr = fun(xr);
      if (fr < F[0]) { const xe = c.map((v, j) => v + 2 * (v - w[j])), fe = fun(xe); if (fe < fr) { S[n] = xe; F[n] = fe; } else { S[n] = xr; F[n] = fr; } }
      else if (fr < F[n - 1]) { S[n] = xr; F[n] = fr; }
      else { const xc = c.map((v, j) => v + 0.5 * (w[j] - v)), fc = fun(xc); if (fc < F[n]) { S[n] = xc; F[n] = fc; } else { for (let i = 1; i <= n; i++) { S[i] = S[i].map((v, j) => S[0][j] + 0.5 * (v - S[0][j])); F[i] = fun(S[i]); } } }
      let lo = Infinity, hi = -Infinity; F.forEach(v => { if (v < lo) lo = v; if (v > hi) hi = v; }); if (Math.abs(F[n] - F[0]) < 1e-7) break;
    }
    let bi = 0; F.forEach((v, i) => { if (v < F[bi]) bi = i; }); return [S[bi], F[bi]];
  };
  /* 球離兩腳中間多遠 ÷ 站姿高度 → 這種站姿通常的初速、起飛角（平均、標準差）。不是量到的 */
  const interp = (x, xs, ys) => { if (x <= xs[0]) return ys[0]; for (let i = 1; i < xs.length; i++) if (x <= xs[i]) return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[ys.length - 1]; };
  TJ.priorOf = (rho, P) => { P = P || { rho: [0.37, 0.42, 0.49, 0.61, 0.70], v: [38, 46, 54, 62, 64], th: [26, 20, 15, 12, 12], sv: 6, sth: 4.5 }; return rho < P.rho[0] ? { s: [11, 6], th: [22, 14], kind: "chip" } : { s: [interp(rho, P.rho, P.v), P.sv], th: [interp(rho, P.rho, P.th), P.sth], kind: "full" }; };
  /* 手持的相機會晃：用地平線附近那一條和擊球前的畫面比，算那一格整張畫面移了多少（縮小後由粗到細對位）。對不上回傳 null */
  const band = (g, W, y0, y1, k) => { const w = (W / k) | 0, h = ((y1 - y0) / k) | 0, o = new Float32Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0; for (let dy = 0; dy < k; dy++) { const p = (y0 + y * k + dy) * W + x * k; for (let dx = 0; dx < k; dx++) s += g[p + dx]; } o[y * w + x] = s / (k * k); } return { a: o, w, h }; };
  const half = b => { const w = b.w >> 1, h = b.h >> 1, o = new Float32Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const p = 2 * y * b.w + 2 * x; o[y * w + x] = (b.a[p] + b.a[p + 1] + b.a[p + b.w] + b.a[p + b.w + 1]) / 4; } return { a: o, w, h }; };
  const lk = (R, C, dx, dy) => {
    /* 找 d 讓 C(x+d) ≈ R(x)；回傳新的 d 和對上之後的相關係數 */
    const w = R.w, h = R.h; let cc = 0;
    for (let it = 0; it < 6; it++) {
      let a = 0, b = 0, c = 0, e = 0, f = 0, sr = 0, sc = 0, srr = 0, scc = 0, src = 0, n = 0;
      for (let y = 2; y < h - 2; y++) for (let x = 2; x < w - 2; x++) { const fx = x + dx, fy = y + dy; if (fx < 1 || fy < 1 || fx >= w - 2 || fy >= h - 2) continue; const ix = Math.floor(fx), iy = Math.floor(fy), ux = fx - ix, uy = fy - iy, p = iy * w + ix, v = C.a[p] * (1 - ux) * (1 - uy) + C.a[p + 1] * ux * (1 - uy) + C.a[p + w] * (1 - ux) * uy + C.a[p + w + 1] * ux * uy, q = y * w + x, r = R.a[q], gx = (R.a[q + 1] - R.a[q - 1]) / 2, gy = (R.a[q + w] - R.a[q - w]) / 2, d = r - v; a += gx * gx; b += gx * gy; c += gy * gy; e += gx * d; f += gy * d; sr += r; sc += v; srr += r * r; scc += v * v; src += r * v; n++; }
      if (n < 50) return null; const det = a * c - b * b; cc = (src - sr * sc / n) / Math.sqrt(Math.max(1e-9, (srr - sr * sr / n) * (scc - sc * sc / n))); if (Math.abs(det) < 1e-6) break; const ux = (c * e - b * f) / det, uy = (a * f - b * e) / det; dx += ux; dy += uy; if (Math.hypot(ux, uy) < 0.01) break;
    }
    return [dx, dy, cc];
  };
  TJ.shake = (G, ts, W, H, yh, idx) => {
    const y0 = Math.floor(Math.max(0, yh - 0.22 * H)), y1 = Math.floor(Math.min(H, yh + 0.12 * H)); let i0 = -1, bd = 1e9; ts.forEach((t, i) => { if (G[i] && Math.abs(t + 0.15) < bd) { bd = Math.abs(t + 0.15); i0 = i; } }); const out = new Map(); if (i0 < 0 || y1 - y0 < 64) return out;
    /* 縮到 1/4 就夠準（約 0.3 像素）；最多量 12 格、中間用內插；腳架上的影片（最後一格幾乎沒動）就不用量 */
    const pyr = g => { const b2 = band(g, W, y0, y1, 4), b8 = half(b2), b16 = half(b8); return [b16, b8, b2]; }, R = pyr(G[i0]), one = i => { const C = pyr(G[i]); let d = [0, 0, 0]; for (let l = 0; l < 3; l++) { const r = lk(R[l], C[l], d[0] * 2, d[1] * 2); if (!r) return null; d = r; } return d[2] > 0.6 && Math.hypot(d[0], d[1]) * 4 < 0.05 * H ? [d[0] * 4, d[1] * 4] : null; };
    const U = Array.from(new Set(idx.filter(i => i >= 0 && G[i]))).sort((a, b) => a - b); if (!U.length) return out; const last = one(U[U.length - 1]); if (last && Math.hypot(last[0], last[1]) < 0.6) { U.forEach(i => out.set(i, [0, 0])); return out; }
    const step = Math.max(1, Math.ceil(U.length / 12)), got = []; for (let k = 0; k < U.length; k += step) { const d = one(U[k]); if (d) got.push([U[k], d]); } if (last) got.push([U[U.length - 1], last]); if (got.length < 2) return out;
    for (const i of U) { let a = got[0], b = got[got.length - 1]; for (let k = 0; k < got.length - 1; k++) if (i >= got[k][0] && i <= got[k + 1][0]) { a = got[k]; b = got[k + 1]; break; } const u = b[0] === a[0] ? 0 : Math.min(1, Math.max(0, (i - a[0]) / (b[0] - a[0]))); out.set(i, [a[1][0] + (b[1][0] - a[1][0]) * u, a[1][1] + (b[1][1] - a[1][1]) * u]); }
    return out;
  };
  /* 停在同一個地方的點不是球：連續 4 點以上、0.1 秒以上幾乎沒動的整段拿掉 */
  const moving = (P, S) => { const keep = P.map(() => true); let i = 0; while (i < P.length - 3) { let j = i + 1; while (j < P.length && Math.hypot(P[j][1] - P[i][1], P[j][2] - P[i][2]) < Math.max(1.5 * S, 12 * (P[j][0] - P[i][0]))) j++; if (j - i >= 4 && P[j - 1][0] - P[i][0] >= 0.1) { for (let k = i; k < j; k++) keep[k] = false; i = j; } else i++; } return keep; };
  TJ.moving = moving;
  TJ.fitPhys = (r, pts, tl, freeT, prior, wp, fixV) => {
    /* fixV：初速固定（資料定不出初速時，照這種球桿的常態），其他照樣配 */ const fx = z => (fixV ? [fixV].concat(z.slice(1)) : z);
    wp = wp == null ? 0.15 : wp; const C = cam(r, 0), S = r.S || 1; let P = pts.map(p => [p[0], p[1], p[2]]); if (freeT) { const k = moving(P, S); P = P.filter((p, i) => k[i]); } const long_ = P[P.length - 1][0] - P[0][0] > 0.8, tolOf = Q => Q.map(p => Math.max(3 * S, 0.012 * Math.hypot(p[1] - C.bx, p[2] - C.by))), tol = tolOf(P);
    const model = (x, Q) => { const kl = long_ ? x[4] : KL0, t0 = freeT ? x[3] : tl, Cc = cam(r, x[5]); let tm = -1e9; for (const p of Q) if (p[0] > tm) tm = p[0]; const T = sim(x[0], x[1], x[2], kl, Math.max(0.05, tm - t0 + 0.03), false, x[6]), out = []; for (const p of Q) { const t = p[0] - t0; let i = Math.floor(t / 0.01); if (t <= 0) { out.push(projAt(Cc, T, 0)); continue; } if (i >= T.n - 1) { out.push(projAt(Cc, T, T.n - 1)); continue; } const a = projAt(Cc, T, i), b = projAt(Cc, T, i + 1), u = (t - T.T[i]) / (T.T[i + 1] - T.T[i]); out.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]); } return out; };
    const dataLoss = (x, Q, tq) => { const m = model(x, Q); let s = 0; for (let i = 0; i < Q.length; i++) { const rr = Math.hypot(m[i][0] - Q[i][1], m[i][1] - Q[i][2]) / tq[i]; s += Math.log1p(rr * rr); } return s / Q.length; };
    wp = P.length < 12 ? wp : wp * (12 / P.length) * (12 / P.length);
    /* 穩健的誤差＋合理範圍的懲罰：地平線可以上下挪一點，起飛角太低、球速太快都要付代價；線索少的時候球桿常態把它拉住 */
    const loss = (x, Q, tq) => {
      x = fx(x); Q = Q || P; tq = tq || tol; if (!(1.5 < x[0] && x[0] < 90 && 0.02 < x[1] && x[1] < 1.25 && Math.abs(x[2]) < 0.7 && Math.abs(x[5]) < 0.2 && Math.abs(x[6]) < 3.5) || (freeT && !(-0.15 < x[3] && x[3] < 0.1)) || (long_ && !(0.001 <= x[4] && x[4] <= 0.0055))) return 1e9;
      const e8 = Math.max(0, (rad(8) - x[1]) / rad(4)); return dataLoss(x, Q, tq) + 0.1 * (x[6] / 1.5) * (x[6] / 1.5) + 0.3 * Math.pow(x[5] / (r.sky ? r.hzK || 0.02 : 0.06), 2) + (long_ ? 0.15 * Math.pow((x[4] - KL0) / 0.0012, 2) : 0) + 0.2 * e8 * e8 + (prior ? wp * (Math.pow((x[0] - prior.s[0]) / prior.s[1], 2) + Math.pow((deg(x[1]) - prior.th[0]) / prior.th[1], 2)) : 0.2 * Math.pow(Math.max(0, (x[0] - 72) / 8), 2));
    };
    /* 先用線性的式子估起點：U(1+ct)=at、Y(1+ct)=bt+et² */
    let best = null; const inits = [], e = 0.5 * G_ * C.pxm, Q0 = P.filter(p => p[0] <= P[0][0] + 0.5), t0s = []; if (freeT) for (let t = -0.12; t < 0.07 - 1e-9; t += (TJ.PH && TJ.PH.t0 || 0.01)) t0s.push(t); else t0s.push(tl);
    for (const t0 of t0s) { let mn = 1e9; Q0.forEach(p => { mn = Math.min(mn, p[0] - t0); }); if (mn <= 0.004) continue; const rows = [], y = []; Q0.forEach(p => { const t = p[0] - t0, U = p[1] - C.bx, Y = p[2] - C.by; rows.push([-t, 0, U * t]); y.push(-U); rows.push([0, -t, Y * t]); y.push(e * t * t - Y); }); const sol = TJ.lstsq(rows, y, 3, 1e-12); if (!sol || sol[2] <= 0.02) continue; const vz = sol[2] * C.Z0, vx = (sol[0] + (C.bx - C.cx) * sol[2]) / C.pxm, vy = -(sol[1] + (C.by - C.yh) * sol[2]) / C.pxm, s_ = Math.sqrt(vx * vx + vy * vy + vz * vz); inits.push([Math.min(95, Math.max(2, s_)), Math.min(1.2, Math.max(0.03, Math.atan2(vy, Math.hypot(vx, vz)))), Math.max(-0.6, Math.min(0.6, Math.atan2(vx, vz))), t0, KL0, 0, 0]); }
    const tryIt = (x0, st, it) => { const [x, fv] = nm(z => loss(z), x0, st, it); if (!best || fv < best[1]) best = [x, fv]; };
    for (const x0 of inits) tryIt(x0, [x0[0] * 0.15, 0.08, 0.04, 0.01, 0.001, 0.02, 2.0], 140);
    for (const s0 of (TJ.PH && TJ.PH.s0 || [6, 12, 25, 45, 65])) for (const th0 of [0.2, 0.45, 0.8]) tryIt([s0, th0, 0, tl, KL0, 0, 0], [s0 * 0.3, 0.15, 0.08, 0.03, 0.002, 0.03, 2.0], 160);
    let x = fx(nm(z => loss(z), best[0], [best[0][0] * 0.1, 0.05, 0.03, 0.01, 0.001, 0.01, 1.0], 500)[0]);
    /* 尾巴被別的東西帶走的切掉：連三格離曲線太遠之後的都不要，再配一次 */
    const resid = z => { const m = model(z, P); return P.map((p, i) => Math.hypot(m[i][0] - p[1], m[i][1] - p[2]) / tol[i]); }; let rr = resid(x), ok = rr.map(v => v < 2.5), cut = P.length;
    for (let i = 4; i < P.length - 2; i++) if (!ok[i] && !ok[i + 1] && !ok[i + 2]) { cut = i; break; }
    if (cut < P.length && cut >= 5) { const P2 = P.slice(0, cut), t2 = tol.slice(0, cut); x = fx(nm(z => loss(z, P2, t2), x, [x[0] * 0.1, 0.05, 0.03, 0.01, 0.001, 0.01, 1.0], 500)[0]); rr = resid(x); ok = rr.map((v, i) => v < 2.5 && i < cut); }
    /* 初速定得出來嗎：把初速固定在 0.75 倍、1.3 倍各重配一次，只看資料的誤差變大多少；幾乎沒變＝這幾個點定不出初速 */
    const Pf = cut >= 5 ? P.slice(0, cut) : P, tf = tolOf(Pf), d0 = dataLoss(x, Pf, tf); let det = fixV ? 0 : 1e9;
    if (!fixV) for (const k of [0.75, 1.3]) { const sk = x[0] * k, z = nm(z_ => (1.5 < sk && sk < 90) ? loss([sk].concat(z_), Pf, tf) : 1e9, x.slice(1), [0.05, 0.03, 0.01, 0.001, 0.01, 1.0], 300)[0]; det = Math.min(det, dataLoss([sk].concat(z), Pf, tf) - d0); }
    let s = x[0]; const th = x[1], ph = x[2], kl = long_ ? x[4] : KL0, t0 = freeT ? x[3] : tl, Cc = cam(r, x[5]), side = x[6]; let T = sim(s, th, ph, kl, 12, true, side); const carryOf = T_ => Math.hypot(T_.X[T_.n - 1], T_.Z[T_.n - 1]);
    /* 硬限制：飛行距離最多 250 碼 */
    while (carryOf(T) > 250 / 1.09361 && s > 5) { s *= 0.985; T = sim(s, th, ph, kl, 12, true, side); }
    const curve = []; let apex = 0; for (let i = 0; i < T.n; i++) { const q = projAt(Cc, T, i); curve.push([T.T[i], q[0], q[1], Math.hypot(T.X[i], T.Z[i])]); if (T.Y[i] > apex) apex = T.Y[i]; }
    const nin = ok.filter(Boolean).length; let tlast = 0, sq = 0; ok.forEach((v, i) => { if (v) { tlast = P[i][0] - t0; sq += Math.min(rr[i], 9) * Math.min(rr[i], 9); } }); const carry = carryOf(T);
    return { det, side, speed: s, elev: deg(th), azim: deg(ph), kl, t0, carry_m: carry, carry_yd: carry * 1.09361, apex_m: apex, tflight: T.T[T.n - 1], nin, npts: P.length, frac: nin / Math.max(1, Math.min(P.length, cut)), rms: nin ? Math.sqrt(sq / nin) : 9, tlast, curve, inl: ok, pts: P, camH: Cc.camH, Z0: Cc.Z0, dyh: x[5], yh: Cc.yh };
  };
  const good = (q, nm) => q.nin >= (nm || 5) && q.frac >= 0.6 && q.speed > 2 && q.speed < 88 && q.elev > 3 && q.elev < 68 && Math.abs(q.azim) < 30;
  /* 這種站姿的球桿通常打多遠（碼） */
  TJ.typYd = pr => { const T = sim(pr.s[0], rad(pr.th[0]), 0, KL0, 12, true, 0); return Math.hypot(T.X[T.n - 1], T.Z[T.n - 1]) * 1.09361; };
  /* 一條追到的線 → 物理曲線。how："far"（遠的小點，出手時間一起找、扣掉相機的晃動）或 "near"（近的大球，出手時間量得到） */
  TJ.physOf = (how, r, env) => {
    const t0 = Date.now(), R = { W: env.W, H: env.H, zoom: env.zoom, camHfix: env.camHfix, g: r.g, S: r.S || 1, tee: r.tee || env.ball, sky: env.sky, hzK: env.hzK }; let pts = r.pts.map(p => p.slice());
    if (how === "far" && !env.noShake) { const idx = []; pts.forEach(p => { let b = -1, bd = 1e9; env.ts.forEach((t, i) => { if (env.G[i] && Math.abs(t - p[0]) < bd) { bd = Math.abs(t - p[0]); b = i; } }); idx.push(b); }); const sh = TJ.shake(env.G, env.ts, env.W, env.H, env.sky || env.H / 2, idx); if (sh.size >= 0.5 * idx.length) { let last = null; const got = idx.map(i => sh.get(i) || null); for (let i = 0; i < got.length; i++) { if (got[i]) last = got[i]; else { let nx = null; for (let j = i + 1; j < got.length; j++) if (got[j]) { nx = got[j]; break; } got[i] = last || nx || [0, 0]; } } pts = pts.map((p, i) => [p[0], p[1] - got[i][0], p[2] - got[i][1]]); } } if (how === "far") { const k = moving(pts, R.S); pts = pts.filter((p, i) => k[i]); }
    if (pts.length < 4) return null; let q; try { if (how === "near") { q = TJ.fitPhys(R, pts, r.tl, false); /* 每秒 30 格時球離開的時間只知道到半格，固定住會配出很怪的解：配不好就讓時間自己動、用切球的常態拉住 */ if (r.fd > 0.025 && (!good(q) || q.frac < 0.8 || q.speed < 4)) { const q2 = TJ.fitPhys(R, pts.map(p => [p[0] - r.dep, p[1], p[2]]), -0.03, true, env.prior, 0.03); q2.t0 += r.dep; q2.tlast += 0; if (good(q2) && (!good(q) || q2.nin > q.nin || q.speed < 4)) q = q2; } } /* 出手那幾格（traj_launch.js）：點太少、時間太短，初速一定定不出來，直接固定在常態，只配起飛角和方向 */ else if (env.fixV) { q = TJ.fitPhys(R, pts, -0.03, true, env.prior, 0.03, env.fixV); q.vfix = env.fixV; } else q = TJ.fitPhys(R, pts, -0.03, true, env.prior, 0.03); } catch (e) { return { err: String(e) }; }
    /* 初速定不出來（把初速改成 0.75、1.3 倍重配，資料的誤差幾乎沒變：det < detMin），或量到的比這種球桿的常態快太多（vMax 倍）：快又低、慢又高的線一樣配得上，
       改成初速固定在常態、只配起飛角和方向（使用者 2026-12-17：鐵木桿最多 150–160 碼，「起飛角應該比較高，距離就會比較近」）。標 vfix，trust 一定是 prior */
    const PI = env.pri, pr = env.prior; if (how === "far" && !env.fixV && PI && pr && pr.kind === "full" && q && q.speed && (q.det < PI.detMin || q.speed > PI.vMax * pr.s[0])) { try { const q2 = TJ.fitPhys(R, pts, -0.03, true, pr, 0.03, pr.s[0]); if (good(q2)) { q2.vfix = pr.s[0]; q2.vfree = q.speed; q2.ydfree = q.carry_yd; q2.det = q.det; q = q2; } } catch (e) {} }
    q.method = how; q.found = good(q, env.minN); q.prior = env.prior || null; q.sky = env.sky; q.ms = Date.now() - t0; return q;
  };
  /* 不出離譜的數字（使用者 2026-12-15：能不能給別人用，關鍵是會不會出現太離譜的錯；差一兩成沒關係） */
  TJ.trust = (q, prior, S) => {
    q.trust = !q.vfix && q.det >= 0.05 ? "meas" : "prior";
    if (prior && prior.kind === "full") { const typ = TJ.typYd(prior), ra = q.carry_yd / typ; q.typ_yd = typ; if ((typ >= 170 && ra < 0.35) || ra > 1.35 || (ra < 0.6 && q.det < 0.3 && q.tlast < 0.8)) q.trust = "none"; }
    /* 切球不會飛超過 75 碼；起飛角不到 5° 的是認錯的東西（桿頭、地上滾的） */
    if ((prior && prior.kind === "chip" && q.carry_yd > 75) || (q.method === "far" && q.elev < 5)) q.trust = "none";
    const P = q.pts.filter((p, i) => q.inl[i]); let it = 0; P.forEach((p, i) => { if (p[2] < P[it][2]) it = i; }); const apex = it < P.length - 3 && P[P.length - 1][2] - P[it][2] > 4 * (S || 1); q.grade = apex || q.tlast >= 0.8 ? "A" : "B"; q.seen = q.tlast; return q;
  };
  /* 一看就知道跟錯東西的線，整條不要（2026-12-22，docs/2026-12/2026-12-22_整組迴歸與錯的線.md；使用者 2026-12-08：不如不要顯示）。只看「初速固定在球桿常態」（vfix）的線，回傳原因或空字串：
     1. 讓初速自己配，配出來不到常態的一半（oddV）：這幾個點根本不是全揮桿的球（切球噴起來的草皮），硬套全揮的初速會寫出一百多碼。測試集裡真的球最低 0.67
     2. 只追到不到 oddT 秒，而且方向（8° 當一個標準差）和起飛角（球桿常態 ± sth）合起來離常態超過 oddS 個標準差：一個怪還可能，兩個一起怪就是把手臂、球桿的點串起來了。追不到半秒的真的球最高 2.8 */
  TJ.oddLine = (q, prior) => { if (!q || !q.vfix || q.launch || q.method !== "far" || !prior || prior.kind !== "full") return ""; const C = { oddV: 0.5, oddT: 0.5, oddS: 4 }; if (q.vfree > 0 && q.vfree < C.oddV * q.speed) return "初速差太多"; return q.tlast < C.oddT && Math.hypot((q.elev - prior.th[0]) / prior.th[1], q.azim / 8) > C.oddS ? "方向和起飛角都不像" : ""; };
  /* 一桿從頭到尾。a：G（灰階畫格）、ts（相對擊球的秒）、W、H、ball、h（站姿高度）、feet（兩腳的 x，算站多遠）、pose、bg（RGBA，找地平線）、zoom */
  TJ.run = a => {
    const out = { ms: {} }, t0 = Date.now(); if (!a.ball && a.guess && a.h && TJ.teeFind) { const tf = out.tee = TJ.teeFind(a.G, a.ts, a.W, a.H, a.guess, a.h, a.alt); if (tf) a = Object.assign({}, a, { ball: tf.ball, teeQ: tf.q }); out.ms.tee = Date.now() - t0; }
    if (!a.ball) { out.why = "找不到球座上的球"; return out; } out.ball = a.ball;
    const sky0 = a.bg ? TJ.skyline(a.bg, a.W, a.H) : null, gr = a.bg ? TJ.grass(a.bg, a.W, a.H) : null, hz = out.hz = TJ.horizon(a, sky0, gr), sky = hz ? hz.y : null; let prior = null; if (a.h && a.feet) { const fx = typeof a.feet[0] === "number" ? a.feet[0] : a.feet.reduce((s, v) => s + v[0], 0) / a.feet.length; out.rho = Math.abs(a.ball[0] - fx) / a.h; prior = TJ.priorOf(out.rho, a.pri); }
    /* 找揮桿時已經知道這一桿是切球（雙手沒過肩）：不管站多遠，都照切球的常態（球速放寬到 50 碼的切球） */
    if (a.chip && (!prior || prior.kind !== "chip")) prior = { s: [16, 9], th: [28, 14], kind: "chip", wide: 1 };
    const env = { G: a.G, ts: a.ts, W: a.W, H: a.H, zoom: a.zoom, camHfix: a.camHfix, ball: a.ball, sky, hzK: hz && hz.k, prior, pri: a.pri }, cands = []; out.sky = sky; out.prior = prior; out.pri = a.pri;
    /* 切球的站姿（球離腳近）才試「近的大球」；兩條路都試，挑配得上、點多的 */
    if (TJ.near && a.near !== false && (!prior || prior.kind === "chip" || a.near === true)) { const t1 = Date.now(), n = out.near = TJ.near(Object.assign({ strict: !!(hz && hz.how === "tilt" && !TJ.outdoor(a.H, hz, sky0, gr)) }, a)); out.ms.near = Date.now() - t1; if (n && n.found && n.w >= 12) { const q = TJ.physOf("near", n, env); if (q && !q.err) cands.push(q); } }
    out.ind = TJ.outdoor(a.H, hz, sky0, gr) ? 0 : 1; out.sg = [sky0, gr].map(v => (v == null ? null : Math.round(v)));
    /* 室內（看不到外面的天空、遠方的草地：TJ.outdoor）近的大球配得上就不用再找遠的小點，省時間；有屋頂的練習場看得到草地，照樣找遠的（2026-12-17：54° 切球） */
    if (a.far !== false && !(!TJ.outdoor(a.H, hz, sky0, gr) && cands.length && cands[0].found && a.both !== true)) { const t1 = Date.now(), f = out.far = TJ.far(a.G, a.ts, a.W, a.H, a.ball, a.h, a.pose, a.opt); out.ms.far = Date.now() - t1; if (f.found) { const q = TJ.physOf("far", f, env); if (q && !q.err) cands.push(q); } }
    /* 近的大球量得到出手時間和大小，配得上就用它；除非遠的那條追了很久（戶外的切球，球一直看得到） */
    let best = null; cands.forEach(q => { if (!best || (q.found ? 1 : 0) > (best.found ? 1 : 0) || (q.found === best.found && q.nin > best.nin)) best = q; }); const nq = cands.find(q => q.method === "near" && q.found), fq = cands.find(q => q.method === "far" && q.found); if (nq && !(fq && fq.tlast >= 0.8)) best = nq;
    if (best && best.found) { TJ.trust(best, prior, (out.far && out.far.S) || 1); const od = TJ.oddLine(best, prior); if (od) { out.cand = best; out.odd = od; } else out.phys = best; } else out.cand = best;
    /* 全揮桿、上面都沒有線：看出手那幾格（traj_launch.js） */ if (!out.phys && !a.chip && prior && prior.kind === "full" && TJ.launch) { const t1 = Date.now(), l = out.launch = TJ.launch(a, env); out.ms.launch = Date.now() - t1; if (l.phys && l.phys.found) { TJ.trust(l.phys, prior, Math.max(a.H, a.W) / 1280); if (l.phys.trust !== "none" && Math.abs(l.phys.azim) <= 15) out.phys = l.phys; else l.why = "不合理"; } else if (l.ok && !l.why) l.why = "配不上"; }
    out.ms.all = Date.now() - t0; return out;
  };
  /* 一桿的第一段（畫格到擊球後 1.5 秒）：找球座上的球和它離開的那一格 → 追球、配飛行模型。a 另外要 guess（骨架推的球位）、chip、aR（站姿那一格相對擊球的秒）。
     切球：姿勢抓的擊球時間會差到 1 秒，所以畫格多帶前面 2 秒，找到球離開的時間之後，ts 整個改成以那一刻為準（shift），太早的畫格丟掉。
     回傳 { r, go（要不要接著解後面的畫格）, shift, bad } */
  TJ.shot1 = a => {
    const G = a.G, ts = a.ts, t0 = Date.now(), out = { shift: 0 }; let tf = null;
    /* 切球：球可能比姿勢抓的擊球時間早 1 秒就打出去了（那時「站姿那一格」球已經不在），打完 1 秒多又撥下一顆過來。
       所以「之前」用最前面的畫格，「之後」從早到晚試幾個時間，第一個確認得到（那裡的對比真的消失）的就用 */
    /* 找揮桿時已經看過球什麼時候不見（hitchk.js：a.dep＝相對擊球的秒、a.db＝那顆球的位置）：球就是那時候離開的，只在它前後找，找不到就不畫（2026-12-22）。
       原本自己從頭找：站姿時桿頭貼在球後面，起桿那一刻桿頭移走，那裡的畫面一樣「變了」，就當成球離開、提早 0.8–1.9 秒，追到的是上桿的桿子——還沒打就先飛出一條線
       （測試集和 12-22 的手機紀錄，提早超過 0.3 秒的每一桿都是錯的或畫不出來） */
    if (a.chip && a.dep != null) { const d0 = a.dep; for (let i = 0; i < ts.length; i++) ts[i] -= d0; (a.pose || []).forEach(q => { q.t -= d0; }); out.shift = d0; const last = ts[ts.length - 1] - 0.03;
      const rb = Math.floor(Math.max(3, 0.011 * a.h)); let q = a.db ? TJ.teeAt(G, ts, a.W, a.H, a.db[0], a.db[1], rb) : null;
      if (!q) for (const tp of [0.4, 0.6, 1.0]) { if (tp > last) continue; const r1 = TJ.teeFind(G, ts, a.W, a.H, a.db || a.guess, a.h, null, { pre: [-0.5, -0.12], post: tp, dep: [-0.25, 0.25] }); if (!(r1 && r1.q)) continue; const i = TJ.leave(r1.q.c, ts); if (i > 0) { q = r1.q; q.i0 = i; break; } }
      if (q) { tf = { ball: [q.x0, q.y0], how: "hit", q, dep: ts[q.i0] }; a.late = 1; }
      if (!tf) { out.msTee = Date.now() - t0; out.bad = "看不清楚球什麼時候離開"; return out; } }
    else if (a.chip) { const last = ts[ts.length - 1] - 0.03; let first = null; for (const tp of [-0.3, 0.4, 1.0, last]) { if (tp > last + 1e-6) continue; const r1 = TJ.teeFind(G, ts, a.W, a.H, a.guess, a.h, null, { pre: [ts[0] - 0.01, ts[0] + 0.3], post: tp, dep: [-2.0, Math.min(1.0, tp)] }); if (r1 && !first) first = r1; if (r1 && r1.q) { tf = r1; break; } } tf = tf || first; }
    else tf = TJ.teeFind(G, ts, a.W, a.H, a.guess, a.h, null, null); out.msTee = Date.now() - t0; if (!tf) { out.bad = "找不到球座上的球"; return out; }
    if (a.chip && tf.q) { const sh = ts[Math.max(0, tf.q.i0 - 1)]; if (Math.abs(sh) > 0.03) { for (let i = 0; i < ts.length; i++) ts[i] -= sh; (a.pose || []).forEach(q => { q.t -= sh; }); let k0 = 0; while (k0 < ts.length - 20 && ts[k0] < -0.62) k0++; if (k0) { G.splice(0, k0); ts.splice(0, k0); tf.q.i0 -= k0; } out.shift += sh; } }
    const r = out.r = TJ.run(Object.assign({}, a, { ball: tf.ball, teeQ: tf.q })); r.tee = tf; r.zoom = a.zoom;
    out.go = !!(r.far && r.far.found && r.far.t1 > ts[ts.length - 1] - 0.3 && (!r.phys || r.phys.method === "far")); return out;
  };
  /* 第二段：後面的畫格解出來之後，遠的那條接著追、重新配 */
  TJ.shot2 = (r, G, ts, W, H) => { if (!(r.far && r.far.found)) return r; const f = TJ.farFinish(r.far, G, ts, W, H), q = f.found && TJ.physOf("far", f, { G, ts, W, H, zoom: r.zoom, ball: r.ball, sky: r.sky, hzK: r.hz && r.hz.k, prior: r.prior, pri: r.pri }); if (q && !q.err && q.found) { TJ.trust(q, r.prior, f.S); const od = TJ.oddLine(q, r.prior); if (od) { r.odd = od; if (r.phys && !r.phys.launch) r.phys = null; r.cand = q; } else { r.phys = q; r.odd = ""; } } return r; };
});
SWING.tjMods[SWING.tjMods.length - 1]();
