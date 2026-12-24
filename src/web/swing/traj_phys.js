/* 軌跡的物理曲線（scripts/traj/phys.py 搬過來）：追到的點只是線索，畫出來的是飛行模型（重力＋阻力＋升力）算的整條線。
   相機從後面拍；地平線從畫面找（找不到當相機水平），焦距 0.79×畫面高（廣角 ×0.7），球離相機多遠用站姿高度估（約 1.55 公尺）。
   每一桿回傳初速、起飛角、方向、飛行距離、曲線，和「這個數字能不能信」（trust：meas 量到的／prior 靠球桿常態／none 不給距離）。 */
/* 包成一個函式放進 SWING.tjMods：網頁把這幾段的原始碼丟進 Worker 執行（算的時候畫面不會停住），node 測試照舊直接執行 */
(SWING.tjMods = SWING.tjMods || []).push(function () {
  const TJ = SWING.traj, G_ = 9.81, KL0 = 0.0045, kdOf = kl => 0.004 + 0.33 * kl, rad = d => d * Math.PI / 180, deg = r => r * 180 / Math.PI;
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
  /* 相機：球在畫面上的位置（r.tee）、那裡一公尺幾像素（站姿高度 ÷1.55，再乘 exp(ks)：ks 由球自己的大小來，見 TJ.ballPx）、地平線在哪一列（r.sky，可以上下挪 dyh×畫面高） */
  const cam = (r, dyh, ks) => { const H = r.H, W = r.W, f = 0.79 * H * (r.zoom && r.zoom < 1 ? 0.7 : 1), pxm = r.g.h / 1.55 * Math.exp(ks || 0), bx = r.tee[0], by = r.tee[1]; let yh = r.sky || H / 2; let ch = r.camHfix || Math.min(r.sky ? 2.0 : 1.6, Math.max(r.sky ? 0.4 : 0.7, (by - yh) / pxm)); yh = by - ch * pxm; yh += (dyh || 0) * H; ch = (by - yh) / pxm; return { f, pxm, Z0: f / pxm, cx: W / 2, yh, camH: ch, bx, by, X0: (bx - W / 2) / pxm, W, H }; };
  /* 飛行：回傳每 dt 一點的 t、x（右）、y（上）、z（前）；落地就停。kl＝升力係數（公尺⁻¹），阻力跟著它走（轉得越快阻力越大）：kd＝0.004＋0.33kl。
     2026-12-23 起 kl 0.0045、kd 0.0055（原本 0.003、0.0045）：照公開的 TrackMan 平均值（七號鐵 53.6 m/s、16.3° 飛 172 碼、最高 32 碼；挖起桿 45.6、24.2° 飛 136 碼）對過，
     距離幾乎一樣，但最高點原本只有一半多，畫出來的線在最高點附近一定偏掉。
     side＝旋轉軸往旁邊倒的角度（弧度，正＝往右彎）：同一個升力分成往上和往旁邊兩份，所以彎多少有物理上的限度；彎得多就飛得比較低、比較近（右曲球；原本是固定的橫向加速度） */
  const sim = (s, th, ph, kl, tmax, ground, side) => {
    const dt = 0.01, kd = kdOf(kl), cs = Math.cos(side || 0), sn = Math.sin(side || 0), n = Math.ceil(tmax / dt) + 3, T = new Float64Array(n), X = new Float64Array(n), Y = new Float64Array(n), Z = new Float64Array(n); let vx = s * Math.cos(th) * Math.sin(ph), vy = s * Math.sin(th), vz = s * Math.cos(th) * Math.cos(ph), x = 0, y = 0, z = 0, t = 0, m = 1;
    while (t < tmax && m < n) {
      for (let q = 0; q < 2; q++) { const h = dt / 2, v = Math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-9, hz = Math.sqrt(vx * vx + vz * vz) + 1e-9, up = kl * v * cs, sd = kl * v * v * sn / hz, ax = -kd * v * vx - up * vy * vx / hz + sd * vz, ay = -G_ - kd * v * vy + up * hz, az = -kd * v * vz - up * vy * vz / hz - sd * vx; vx += ax * h; vy += ay * h; vz += az * h; x += vx * h; y += vy * h; z += vz * h; }
      t += dt; T[m] = t; X[m] = x; Y[m] = y; Z[m] = z; m++; if (ground && y < 0 && t > 0.05) break;
    }
    return { n: m, T, X, Y, Z };
  };
  TJ.sim = sim; TJ.cam = cam;
  const projAt = (C, S, i) => { const Z = C.Z0 + S.Z[i]; return [C.cx + C.f * (C.X0 + S.X[i]) / Z, C.yh - C.f * (S.Y[i] - C.camH) / Z]; };
  /* 球離兩腳中間多遠 ÷ 站姿高度 → 這種站姿通常的初速、起飛角（平均、標準差）。不是量到的 */
  const interp = (x, xs, ys) => { if (x <= xs[0]) return ys[0]; for (let i = 1; i < xs.length; i++) if (x <= xs[i]) return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[ys.length - 1]; };
  TJ.priorOf = (rho, P) => { P = P || { rho: [0.37, 0.42, 0.49, 0.61, 0.70], v: [38, 46, 54, 62, 64], th: [26, 20, 15, 12, 12], sv: 6, sth: 4.5 }; return rho < P.rho[0] ? { s: [11, 6], th: [22, 14], kind: "chip" } : { s: [interp(rho, P.rho, P.v), P.sv], th: [interp(rho, P.rho, P.th), P.sth], kl: interp(rho, [0.5, 0.61], [0.0048, 0.0038]) /* 鐵桿轉得快、一號木轉得慢 */, kind: "full", ...TJ.wideOf(rho, P) }; };
  /* 站姿離球近的（挖起桿、短鐵）：同一個站姿可能是全揮，也可能是 50 碼的小揮，身體的動作分不出來（舉多高、下桿多快都重疊），所以比常態慢的那一邊放寬（lo，m/s）；而且打得越慢、起飛角越高（sl，度／每 m/s）。rho 0.52 以上（鐵木桿、一號木）不變，中間照比例 */
  TJ.wideOf = (rho, P) => { const w = P.wide || { rho: [0.46, 0.52], lo: 15, sl: 0.7 }, u = Math.min(1, Math.max(0, (w.rho[1] - rho) / (w.rho[1] - w.rho[0]))); return u > 0 ? { lo: P.sv + (Math.max(P.sv, w.lo) - P.sv) * u, sl: -rad(w.sl) * u } : {}; };
  /* 手持的相機會晃：用地平線附近那一條和擊球前的畫面比，算那一格整張畫面移了、轉了多少（縮小後由粗到細對位）。
     打球的人就在那一條的中間、擊球後一直往目標轉：原本每個像素一樣重，人的動作被當成鏡頭在動，腳架上的影片也「修正」了 20–40 像素，
     球的路線整條被扭歪（2026-12-23，這才是每一桿的線都差 5–20 像素的主因）。所以對位要認背景：亮度對不上的像素（人、球桿）自己失去份量，而且從「沒有動」開始試 */
  const band = (g, W, y0, y1, k) => { const w = (W / k) | 0, h = ((y1 - y0) / k) | 0, o = new Float32Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0; for (let dy = 0; dy < k; dy++) { const p = (y0 + y * k + dy) * W + x * k; for (let dx = 0; dx < k; dx++) s += g[p + dx]; } o[y * w + x] = s / (k * k); } return { a: o, w, h }; };
  const half = b => { const w = b.w >> 1, h = b.h >> 1, o = new Float32Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const p = 2 * y * b.w + 2 * x; o[y * w + x] = (b.a[p] + b.a[p + 1] + b.a[p + b.w] + b.a[p + b.w + 1]) / 4; } return { a: o, w, h }; };
  /* 找 [dx, dy, 轉多少（弧度，繞那一條的中間）] 讓 C ≈ R。容許的亮度差照整張的中位數（最少 5）：手持、草和樹很花的背景差得多，腳架上幾乎不差。
     回傳 [dx, dy, 轉, 對得上的比例（亮度差 SC 以內、照紋理加權）] */
  const SC = 10, lk = (R, C, D, it) => {
    const w = R.w, h = R.h, xc = w / 2, yc = h / 2; let [dx, dy, ro] = D, sc = 0, SG = 0; if (!R.I) { const I = [], g = []; for (let y = 2; y < h - 2; y++) for (let x = 2; x < w - 2; x++) { if (R.m && x > R.m[0] && x < R.m[1]) continue; const o = y * w + x, gx = (R.a[o + 1] - R.a[o - 1]) / 2, gy = (R.a[o + w] - R.a[o - w]) / 2; if (gx * gx + gy * gy >= 4) { I.push(o); g.push(gx, gy); } } /* 點太多就隔幾個取一個：三千個就夠準 */ const st = Math.ceil(I.length / 3000); if (st > 1) { let k = 0; for (let i = 0; i < I.length; i += st) { I[k] = I[i]; g[2 * k] = g[2 * i]; g[2 * k + 1] = g[2 * i + 1]; k++; } I.length = k; g.length = 2 * k; } R.I = Int32Array.from(I); R.g = Float32Array.from(g); R.d = new Float32Array(I.length); }
    const { I, g, d: df } = R, n = I.length; if (n < 60) return null;
    for (let q = 0; q <= it; q++) {
      let sg = 0, si = 0; const hs = new Uint32Array(64); for (let i = 0; i < n; i++) { const o = I[i], y = (o / w) | 0, x = o - y * w, fx = x + dx - ro * (y - yc), fy = y + dy + ro * (x - xc); if (fx < 1 || fy < 1 || fx >= w - 2 || fy >= h - 2) { df[i] = 1e9; continue; } const ix = fx | 0, iy = fy | 0, ux = fx - ix, uy = fy - iy, p = iy * w + ix, d = R.a[o] - (C.a[p] * (1 - ux) * (1 - uy) + C.a[p + 1] * ux * (1 - uy) + C.a[p + w] * (1 - ux) * uy + C.a[p + w + 1] * ux * uy), gg = Math.min(400, g[2 * i] * g[2 * i] + g[2 * i + 1] * g[2 * i + 1]); df[i] = d; sg += gg; si += gg / (1 + d * d / (SC * SC)); hs[Math.min(63, Math.abs(d) | 0)]++; }
      if (sg < 400) return null; sc = si / sg; if (q === it) break; let m = 0, k = 0, tot = 0; hs.forEach(v => { tot += v; }); while (k < tot / 2) k += hs[m++]; SG = Math.max(5, 1.2 * m);
      const A = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], b = [0, 0, 0]; for (let i = 0; i < n; i++) { const d = df[i]; if (d > 1e8) continue; const o = I[i], y = (o / w) | 0, x = o - y * w, gx = g[2 * i], gy = g[2 * i + 1], gr = gy * (x - xc) - gx * (y - yc), z = 1 / (1 + d * d / (SG * SG)), k_ = z * z; A[0][0] += k_ * gx * gx; A[0][1] += k_ * gx * gy; A[0][2] += k_ * gx * gr; A[1][1] += k_ * gy * gy; A[1][2] += k_ * gy * gr; A[2][2] += k_ * gr * gr; b[0] += k_ * gx * d; b[1] += k_ * gy * d; b[2] += k_ * gr * d; }
      A[1][0] = A[0][1]; A[2][0] = A[0][2]; A[2][1] = A[1][2]; const u = TJ.solveN(A, b, 3); if (!u) break; dx += u[0]; dy += u[1]; ro += u[2]; if (Math.hypot(u[0], u[1]) < 0.01 && Math.abs(u[2]) * w < 0.03) it = q + 1;
    }
    return [dx, dy, ro, sc];
  };
  /* 回傳 Map：第幾格 → [dx, dy, 轉]（整張畫面的像素；繞 out.c 轉） */
  TJ.shake = (G, ts, W, H, yh, idx, dense) => {
    const y0 = Math.floor(Math.max(0, yh - 0.22 * H)), y1 = Math.floor(Math.min(H, yh + 0.12 * H)); let i0 = -1, bd = 1e9; ts.forEach((t, i) => { if (G[i] && Math.abs(t + 0.15) < bd) { bd = Math.abs(t + 0.15); i0 = i; } }); const out = new Map(); out.c = [W / 2, (y0 + y1) / 2]; if (i0 < 0 || y1 - y0 < 64) return out;
    /* 縮到 1/4 就夠準（約 0.3 像素）；每 0.1 秒量一格（最多 30 格）、中間用內插；腳架上的影片（中間和最後一格都沒動）就不用量 */
    const pyr = g => { const b2 = band(g, W, y0, y1, 4), b8 = half(b2), b16 = half(b8); return [b16, b8, b2]; }, R = pyr(G[i0]); /* 扶正用的（dense）要更準：打球的人站的那一段不拿來對位 */ if (dense && dense.length) R.forEach((r, l) => { r.m = dense.map(v => v / (16 >> l)); }); let D0 = [0, 0, 0], s0 = 0;
    /* 先試「和上一格量到的一樣」（第一次＝沒有動）；對得不好才在最粗的一層把 ±6 格全部試過 */
    const one = (i, mv) => { const C = pyr(G[i]), deep = d => { for (let l = 0; l < 3 && d; l++) d = lk(R[l], C[l], l ? [d[0] * 2, d[1] * 2, d[2]] : d, 8); return d; }; let z = mv ? null : lk(R[2], C[2], [0, 0, 0], 6); if (!(z && z[3] > 0.9 && Math.hypot(z[0], z[1]) < 0.5)) { for (const go of [() => lk(R[2], C[2], [D0[0], D0[1], D0[2]], 8), () => deep([D0[0] / 4, D0[1] / 4, D0[2]])]) { const v = go(); if (v && (!z || v[3] > z[3])) z = v; if (z && z[3] > 0.8) break; } /* 一格接一格量時，和上一格對得差不多好就夠了，不用把每一種位移都試一遍 */ if (!z || z[3] < (dense && s0 ? Math.min(0.75, 0.85 * s0) : 0.75)) { let d = null; for (let v = -5; v <= 5; v++) for (let u = -6; u <= 6; u++) { const t = lk(R[0], C[0], [u, v, 0], 0); if (t && (!d || t[3] > d[3])) d = t; } d = d && deep(d.slice(0, 3)); if (d && (!z || d[3] > z[3])) z = d; } } if (!(z && z[3] > 0.35 && Math.hypot(z[0], z[1]) * 4 < 0.05 * H && Math.abs(z[2]) < 0.09)) return null; D0 = z.slice(0, 3); s0 = z[3]; return [z[0] * 4, z[1] * 4, z[2]]; };
    const U = Array.from(new Set(idx.filter(i => i >= 0 && G[i]))).sort((a, b) => a - b); if (!U.length) return out; const got = [], one_ = (k, mv) => { const d = one(U[k], mv); if (d) got.push([U[k], d]); return d; }, still = d => d && Math.hypot(d[0], d[1]) + Math.abs(d[2]) * 0.3 * W < 1;
    /* dense：已經知道會動了，每一格都量（震動的腳架最後一格、中間那格剛好回到原位，不能當成沒動） */ if (!dense && still(one_(U.length - 1)) && still(one_(U.length >> 1))) { U.forEach(i => out.set(i, [0, 0, 0])); return out; } got.length = 0; D0 = [0, 0, 0]; const step = dense ? 1 : Math.max(1, Math.ceil(U.length / Math.min(30, 1 + (ts[U[U.length - 1]] - ts[U[0]]) / 0.1))); for (let k = 0; k < U.length - 1; k += step) one_(k, 1); one_(U.length - 1, 1); if (got.length < 2) return out;
    for (const i of U) { let a = got[0], b = got[got.length - 1]; for (let k = 0; k < got.length - 1; k++) if (i >= got[k][0] && i <= got[k + 1][0]) { a = got[k]; b = got[k + 1]; break; } const u = b[0] === a[0] ? 0 : Math.min(1, Math.max(0, (i - a[0]) / (b[0] - a[0]))); out.set(i, a[1].map((v, j) => v + (b[1][j] - v) * u)); }
    return out;
  };
  /* 那一格畫面上的 (x, y) ↔ 沒有晃動時的位置 */
  TJ.steady = (m, k, x, y) => { const d = m && m.get(k); return d ? [x - d[0] + d[2] * (y - m.c[1]), y - d[1] - d[2] * (x - m.c[0])] : [x, y]; };
  TJ.shaken = (m, k, x, y) => { const d = m && m.get(k); return d ? [x + d[0] - d[2] * (y - m.c[1]), y + d[1] + d[2] * (x - m.c[0])] : [x, y]; };
  /* 第二段（後面的畫格）只量新的那幾格，前面量過的照用（env.shk0） */
  TJ.shkOf = env => { if (env.shk) return env.shk; const old = env.shk0, m = TJ.shake(env.G, env.ts, env.W, env.H, env.sky || env.H / 2, env.ts.map((t, i) => i).filter(i => env.ts[i] > 0.03 && !(old && old.has(i)))); if (old) old.forEach((v, k) => m.set(k, v)); return env.shk = m; };
  /* 鏡頭真的動了（手拿著、腳架擊球時被震一下）：找候選點之前，先把每一格搬回「沒有動」的位置（2026-12-24，docs/2026-12/2026-12-24_手持先扶正.md）。
     原本找候選點是拿沒搬過的畫格和擊球前的畫面比，晃 3 像素，樹、草的邊全部變成「在動」，球就算亮一百多階也被當成雜點丟掉，整桿沒有線；扣晃動只做在後面配飛行模型的時候。
     直接改在原本的畫格上（只多一格的暫存），只搬會用到的那一塊；沒動的（腳架）一個位元都不碰，量到的那份照舊給後面用。
     m：量到的晃動（TJ.shake）；box：[x0, y0, x1, y1]。回傳搬了幾格 */
  /* 一小段：四個點照固定的比例混起來（左邊那一行算過的留著用） */ const mix = (g, buf, W, p, o, n, fx, fy) => { const a = (256 - fx) * (256 - fy) | 0, b = fx * (256 - fy) | 0, c = (256 - fx) * fy | 0, d = fx * fy | 0; let l = (g[p] * a + g[p + W] * c) | 0; for (const e = o + n | 0; o < e; o = o + 1 | 0) { p = p + 1 | 0; const u = g[p], v = g[p + W]; buf[o] = (l + (u * b + v * d) + 32768) >> 16; l = (u * a + v * c) | 0; } };
  TJ.unshake = (G, W, H, m, idx, box) => {
    let n = 0, buf = null; const [x0, y0, x1, y1] = box, w = x1 - x0, h = y1 - y0; for (const i of idx) {
      const d = m.get(i), g = G[i]; if (!d || !g || (Math.abs(d[0]) < 0.05 && Math.abs(d[1]) < 0.05 && Math.abs(d[2]) * W < 0.1)) continue; if (!buf) buf = new Uint8Array(w * h); 
      /* 轉的角度很小：一列切成 32 點一段，每一段上下的小數當成一樣（差不到 0.05 像素），比一點一點算快五倍；超出畫面的取最邊上那一點 */
      for (let y = y0; y < y1; y++) { const X = x0 + d[0] - d[2] * (y - m.c[1]), qx = Math.floor(X), fx = Math.round((X - qx) * 256); for (let k = 0; k < w; k += 32) { const n_ = Math.min(32, w - k), Y = y + d[1] + d[2] * (x0 + k + n_ / 2 - m.c[0]), qy = Math.max(0, Math.min(H - 2, Math.floor(Y))), fy = Math.max(0, Math.min(256, Math.round((Y - qy) * 256))), o = (y - y0) * w + k, p = qx + k; if (p >= 0 && p + n_ < W) mix(g, buf, W, qy * W + p, o, n_, fx, fy); else for (let e = 0; e < n_; e++) { const a = Math.max(0, Math.min(W - 1, p + e)), b = Math.max(0, Math.min(W - 1, p + e + 1)), u = qy * W; buf[o + e] = ((g[u + a] * (256 - fx) + g[u + b] * fx) * (256 - fy) + (g[u + W + a] * (256 - fx) + g[u + W + b] * fx) * fy + 32768) >> 16; } } }
      for (let y = y0; y < y1; y++) g.set(buf.subarray((y - y0) * w, (y - y0 + 1) * w), y * W + x0); n++; }
    return n; };
  /* 一段畫格扶正：量晃動（沒動就什麼都不做，量到的留在 env.shk），動了就搬、之後當成沒動。old：第一段的 { box, zero }（第二段只處理新的畫格） */
  TJ.steadyAll = (env, ball, h, old, side) => {
    const t0 = Date.now(), { G, ts, W, H } = env, all = ts.map((t, i) => i).filter(i => G[i]), yh = env.sky || H / 2, isNew = i => !old || !old.zero.has(i), m = old ? TJ.shake(G, ts, W, H, yh, all.filter(isNew), old.man) : TJ.shkOf(env); const mvOf = L => { const v = []; L.forEach(d => v.push(Math.hypot(d[0], d[1]) + Math.abs(d[2]) * 0.3 * W)); return v.sort((a, b) => b - a); }; let mv = mvOf(m)[0] || 0;
    /* 量到沒動，可能只是中間和最後那一格剛好在原位（風吹、擊球震動的腳架）：再看擊球後五格，兩格以上有動才算 */ if (!old && !mv && m.size > 1) mv = mvOf(TJ.shake(G, ts, W, H, yh, [0.07, 0.15, 0.25, 0.38, 0.55].map(t => all.find(i => ts[i] >= t)).filter(i => i != null), 1))[1] || 0; if (!old && (m.size < 2 || mv < 1.5)) return null;
    const man = old ? old.man : [ball[0] + (side > 0 ? -0.7 : 0) * h, ball[0] + (side > 0 ? 0 : 0.7) * h];
    if (!old) { const m1 = TJ.shake(G, ts, W, H, yh, all, man); m1.forEach((d, i) => m.set(i, d)); }
    const box = old ? old.box : [Math.max(0, Math.floor(ball[0] - 1.1 * h)), Math.max(0, Math.floor(ball[1] - 2.6 * h)), Math.min(W, Math.ceil(ball[0] + 1.1 * h)), Math.min(H, Math.ceil(ball[1] + 0.04 * H))], n = TJ.unshake(G, W, H, m, all.filter(isNew), box), zero = old ? old.zero : new Map(); all.forEach(i => { if (!zero.has(i)) zero.set(i, [0, 0, 0]); }); zero.c = m.c; env.shk = zero; return { box, zero, man, n, mv: +mv.toFixed(1), m, ms: Date.now() - t0 }; };
  /* 停在同一個地方的點不是球：連續 4 點以上、0.1 秒以上幾乎沒動的整段拿掉 */
  const moving = (P, S) => { const keep = P.map(() => true); let i = 0; while (i < P.length - 3) { let j = i + 1; while (j < P.length && Math.hypot(P[j][1] - P[i][1], P[j][2] - P[i][2]) < Math.max(1.5 * S, 12 * (P[j][0] - P[i][0]))) j++; if (j - i >= 4 && P[j - 1][0] - P[i][0] >= 0.1) { for (let k = i; k < j; k++) keep[k] = false; i = j; } else i++; } return keep; };
  TJ.moving = moving;
  /* 球自己的大小（直徑 42.7 公釐）＝球那裡一公尺幾像素。原本用站姿高度估，一號木、球座上的球比人遠（放在前腳那邊），估得太近一到兩成，
     整條線就要硬拗：先太右、再太左，球速也要配到不合理的快（2026-12-23）。上半圈的邊緣（下半圈有影子、球座、桿頭）找最像圓的那一個。
     回傳 { d 直徑（像素）, x, y 圓心 }；邊緣不清楚、大小不合理就 null */
  TJ.ballPx = (G, ts, W, H, ball, h, t0) => {
    const d0 = 0.0427 * h / 1.55, P = []; ts.forEach((t, i) => { if (G[i] && t < t0 - 0.1 && t > t0 - 0.62) P.push(i); }); if (P.length < 4 || d0 < 7) return null; const K = P.slice(-9), M = Math.ceil(1.6 * d0) + 3, x0 = Math.round(ball[0]) - M, y0 = Math.round(ball[1]) - M, w = 2 * M + 1; if (x0 < 0 || y0 < 0 || x0 + w > W || y0 + w > H) return null;
    const I = new Float32Array(w * w), v = new Float32Array(K.length); for (let y = 0; y < w; y++) for (let x = 0; x < w; x++) { for (let k = 0; k < K.length; k++) v[k] = G[K[k]][(y + y0) * W + x + x0]; v.sort(); I[y * w + x] = v[v.length >> 1]; }
    const at = (x, y) => { const ix = x | 0, iy = y | 0, u = x - ix, q = y - iy, p = iy * w + ix; return (I[p] * (1 - u) + I[p + 1] * u) * (1 - q) + (I[p + w] * (1 - u) + I[p + w + 1] * u) * q; }, A = []; for (let a = -195; a <= 15; a += 15) A.push([Math.cos(rad(a)), Math.sin(rad(a))]);
    let b = null; const go = (X, Y, R, dx, dr, s, sr) => { for (let cy = Y - dx; cy <= Y + dx; cy += s) for (let cx = X - dx; cx <= X + dx; cx += s) for (let r = R - dr; r <= R + dr; r += sr) { let e = 0, mn = 0; for (const [c, q] of A) { const g = at(cx + c * (r - 1), cy + q * (r - 1)) - at(cx + c * (r + 1), cy + q * (r + 1)); e += Math.max(-20, Math.min(60, g)); if (g < 4) mn++; } e /= A.length; if (!b || e > b.e) b = { e, x: cx, y: cy, r, mn }; } };
    go(M, M, 0.48 * d0, 0.5 * d0, 0.2 * d0, 1, 0.5); const c = b; go(c.x, c.y, c.r, 1, 0.75, 0.25, 0.125); const d = 2 * b.r, k = d / d0; return b.e > 10 && b.mn <= 2 && k > 0.68 && k < 1.12 ? { d, k, x: b.x + x0, y: b.y + y0, e: b.e } : null;
  };
  /* 一條追到的線 → 初速、起飛角、方向、離開的時間、往旁邊彎多少（旋轉軸的傾角）、升力、球離相機多遠、地平線，一起配（最大事後機率）：
     每一項都有「平常是多少、差多少算正常」，資料說得清楚的照資料，說不清楚的照平常的。資料的誤差用 log(1+r²)，跟丟、認錯的點自己會失去份量。
     解法是 Levenberg–Marquardt（微分用差分），先用寬的容許誤差挑出配得上的點，再照實際的誤差（腳架上一兩個像素）收緊。
     o：t0＝[平常, 標準差]（球哪一格離開是看得到的）、prior（球桿常態）、ks＝[平常, 標準差]（球的大小量的）、kl（升力的平常值） */
  /* 參數的順序：0 初速、1 起飛角、2 方向、3 離開的時間、4 側旋的傾角、5 升力、6 ks、7 地平線 */ const DX = [0.3, 0.004, 0.003, 0.002, 0.02, 0.0001, 0.01, 0.002], LO = [1.5, 0.02, -0.7, -9, -1.2, 0.0015, -0.6, -0.2], HI = [90, 1.25, 0.7, 9, 1.2, 0.009, 0.4, 0.2];
  TJ.fitPhys = (r, pts, o) => {
    const q = fit1(r, pts, o), p = o.prior; if (q.nin >= 0.85 * q.npts || o.t0[1] < 0.005) return q; let b = q;
    /* 有一截配不上：可能是真的跟丟，也可能是先入為主的東西錯了——離開的時間（手拿著晃時會看錯）、球桿常態（手舉過肩的切球）。各放開一次再配，解釋得了多三成以上的點才換 */
    const L = [Object.assign({}, o, { t0: [o.late == null ? 0.035 : o.late, 0.06] })]; if (p) L.push(Object.assign({}, L[0], { t0: o.t0, prior: Object.assign({}, p, { s: [0.6 * p.s[0], 25], th: [25, 15] }) }));
    for (const z of L) { const w = fit1(r, pts, z); if (w.nin >= 1.3 * q.nin && w.nin > b.nin && w.rms <= Math.max(1.5 * q.rms, 3 * (r.S || 1))) { w.wide = 1; b = w; } } return b; };
  /* 一條線離常態幾個標準差（初速、起飛角、方向、側旋合起來） */ TJ.zPri = (q, pr) => Math.hypot((q.speed - pr.s[0]) / (q.speed < pr.s[0] && pr.lo || pr.s[1]), (q.elev - pr.th[0] - deg(pr.sl || 0) * (q.speed - pr.s[0])) / pr.th[1], q.azim / 8, q.side / 0.5);
  const FM = { alt: [0.7, 0.8, 1.25, 1.4], it: 5, jm: 3, gain: 0.5, fl: 0.4, fj: 0.3 }, /* 鐵木桿、一號木的站姿：常態本來就猜得準，誤差照舊當一個像素以上、明顯比較好才換 */ FL = Object.assign({}, FM, { fl: 0.8, fj: 0.6, gain: 4 });
  const fit1 = (r, pts, o) => {
    const S = r.S || 1, C = cam(r, 0, o.ks[0]), P = pts.map(p => [p[0], p[1], p[2]]), full = o.prior && o.prior.kind === "full";
    const mu = [o.prior ? o.prior.s[0] : 25, o.prior ? rad(o.prior.th[0]) : 0.4, 0, o.t0[0], 0, o.kl || (full ? KL0 : 0.0055) /* 慢的切球轉得相對快，升力大、每一桿差很多 */, o.ks[0], 0], sd = [o.prior ? o.prior.s[1] : 25, o.prior ? rad(o.prior.th[1]) : 0.4, 0.25, o.t0[1], full ? 0.45 : 0.3, full ? 0.0007 : 0.0013, o.ks[1], o.hz || 0.02], w0 = sd.map(v => 1 / (v * v)),
      /* 初速、起飛角的常態用厚尾的（t 分布，自由度 4）：手舉過肩的切球、打薄的球離常態四五個標準差，資料說得清楚就要讓它過去（2026-12-21 1406 兩桿 30–45 碼的切球） */ hv = j => j < 2 && !(o.prior && o.prior.tight), sl = (o.prior && o.prior.sl) || 0, dv = (x, j) => (j === 1 && sl ? x[1] - mu[1] - sl * (x[0] - mu[0]) : x[j] - mu[j]), wj = (x, j) => (j === 0 && o.prior && o.prior.lo && x[0] < mu[0] && w0[0] < 1e3 ? 1 / (o.prior.lo * o.prior.lo) : w0[j]), pen = (x, j) => { const z = wj(x, j) * dv(x, j) * dv(x, j); return hv(j) ? 4 * Math.log1p(z / 4) : z; }, pw = (x, j) => { const w = wj(x, j); return hv(j) ? w / (1 + w * dv(x, j) * dv(x, j) / 4) : w; }, /* 常態那一份加進正規方程式 */ addP = (A, g, x) => { for (let j = 0; j < 8; j++) { const w = pw(x, j), d = dv(x, j); A[j][j] += w; if (g) g[j] += w * d; if (j === 1 && sl) { A[0][0] += w * sl * sl; A[0][1] -= w * sl; A[1][0] -= w * sl; if (g) g[0] -= w * sl * d; } } };
    const model = (x, Q) => { const Cc = cam(r, x[7], x[6]), t0 = x[3]; let tm = -1e9; for (const p of Q) if (p[0] > tm) tm = p[0]; const T = sim(x[0], x[1], x[2], x[5], Math.max(0.05, tm - t0 + 0.03), false, x[4]), out = new Float64Array(2 * Q.length); for (let k = 0; k < Q.length; k++) { const t = Math.max(0, Q[k][0] - t0) / 0.01, i = Math.min(T.n - 2, Math.floor(t)), u = Math.min(1, t - i), a = projAt(Cc, T, i), b = projAt(Cc, T, i + 1); out[2 * k] = a[0] + (b[0] - a[0]) * u; out[2 * k + 1] = a[1] + (b[1] - a[1]) * u; } return out; };
    const cost = (x, Q, sg, m) => { m = m || model(x, Q); let s = 0; for (let k = 0; k < Q.length; k++) { const a = (m[2 * k] - Q[k][1]) / sg[k], b = (m[2 * k + 1] - Q[k][2]) / sg[k]; s += Math.log1p(a * a + b * b); } for (let j = 0; j < 8; j++) s += pen(x, j); return s; };
    const clamp = x => x.map((v, j) => Math.min(HI[j], Math.max(LO[j], v)));
    /* 正規方程式：JᵀWJ（只有資料的那一份）和梯度 */
    const normal = (x, Q, sg, m) => { const n = 8, A = Array.from({ length: n }, () => new Array(n).fill(0)), g = new Array(n).fill(0), J = []; for (let j = 0; j < n; j++) { const y = x.slice(); y[j] += DX[j]; const q = model(y, Q); for (let i = 0; i < q.length; i++) q[i] = (q[i] - m[i]) / DX[j]; J.push(q); } for (let k = 0; k < Q.length; k++) { const a = m[2 * k] - Q[k][1], b = m[2 * k + 1] - Q[k][2], w = 1 / (sg[k] * sg[k] + a * a + b * b); for (let j = 0; j < n; j++) { const u = J[j][2 * k], v = J[j][2 * k + 1]; g[j] += w * (u * a + v * b); for (let i = 0; i <= j; i++) A[j][i] += w * (u * J[i][2 * k] + v * J[i][2 * k + 1]); } } for (let j = 0; j < n; j++) for (let i = 0; i < j; i++) A[i][j] = A[j][i]; return [A, g]; };
    const lm = (x, Q, sg, it) => { let m = model(x, Q), f = cost(x, Q, sg, m), la = 1e-2; for (let q = 0; q < it; q++) { const [A, g] = normal(x, Q, sg, m); addP(A, g, x); let ok = false, df = 0; for (let u = 0; u < 6; u++) { const B = A.map((v, j) => { const z = v.slice(); z[j] *= 1 + la; return z; }), d = TJ.solveN(B, g, 8); if (d) { const y = clamp(x.map((v, j) => v - d[j])), my = model(y, Q), fy = cost(y, Q, sg, my); if (fy < f) { df = f - fy; x = y; m = my; f = fy; la = Math.max(1e-6, la * 0.2); ok = true; break; } } la *= 6; } if (!ok || df < 1e-3) break; } return [x, f]; };
    const tol = P.map(p => Math.max(3 * S, 0.012 * Math.hypot(p[1] - C.bx, p[2] - C.by)));
    /* 起點：線性的式子（U(1+ct)=at、Y(1+ct)=bt+et²）試幾個離開的時間，加上幾種平常的初速、起飛角；挑最好的幾個往下配 */
    const st = [], e = 0.5 * G_ * C.pxm, Q0 = P.filter(p => p[0] <= P[0][0] + 0.5), v0 = (s, th, ph, t0) => clamp([s, th, ph, t0, 0, mu[5], mu[6], 0]);
    for (const q of [-2, -1, 0, 1, 2]) { const t0 = o.t0[0] + q * Math.min(o.t0[1], 0.03), rows = [], y = []; let mn = 1e9; Q0.forEach(p => { const t = p[0] - t0, U = p[1] - C.bx, Y = p[2] - C.by; mn = Math.min(mn, t); rows.push([-t, 0, U * t]); y.push(-U); rows.push([0, -t, Y * t]); y.push(e * t * t - Y); }); if (mn <= 0.004) continue; const z = TJ.lstsq(rows, y, 3, 1e-12); if (!z || z[2] <= 0.02) continue; const vz = z[2] * C.Z0, vx = (z[0] + (C.bx - C.cx) * z[2]) / C.pxm, vy = -(z[1] + (C.by - C.yh) * z[2]) / C.pxm; st.push(v0(Math.sqrt(vx * vx + vy * vy + vz * vz), Math.atan2(vy, Math.hypot(vx, vz)), Math.atan2(vx, vz), t0)); }
    for (const s of o.prior ? [0.5 * mu[0], 0.8 * mu[0], 1.1 * mu[0], 1.4 * mu[0]] : [5, 10, 20, 40]) for (const th of [0.2, 0.4, 0.7]) for (const ph of [-0.12, 0, 0.12]) st.push(v0(s, th, ph, o.t0[0]));
    let best = null; for (const [, x0] of st.map(x => [cost(x, P, tol), x]).sort((a, b) => a[0] - b[0]).slice(0, 5)) { const z = lm(x0, P, tol, 8); if (!best || z[1] < best[1]) best = z; } let x = lm(best[0], P, tol, 12)[0];
    const dist = z => { const m = model(z, P); return P.map((p, i) => Math.hypot(m[2 * i] - p[1], m[2 * i + 1] - p[2])); }, /* 看得到 1.2 秒以上的，資料自己就定得出初速，照舊配一次就好（省時間） */ MU = o.multi && o.prior && !o.prior.tight && P.length && P[P.length - 1][0] - o.t0[0] < 1.2 ? (o.prior.kind === "full" && !o.prior.lo ? FL : FM) : null;
    /* 從一個起點配到底：尾巴被別的東西帶走的切掉（連三格離曲線太遠之後的都不要），再照實際的誤差收緊——配得上的點，誤差的中位數當標準差（手持晃動的到 3S），配三次 */
    const finish = x => { let dd = dist(x), cut = P.length; const far = i => dd[i] > 2.5 * tol[i]; for (let i = 4; i < P.length - 2; i++) if (far(i) && far(i + 1) && far(i + 2)) { cut = i; break; }
      if (cut < P.length && cut >= 5) { x = lm(x, P.slice(0, cut), tol.slice(0, cut), 12)[0]; dd = dist(x); } else cut = P.length;
      let sg = 3 * S, Q = P; for (let q = 0; q < 3; q++) { const I = P.map((p, i) => i).filter(i => i < cut && dd[i] < (q ? Math.min(2.5 * tol[i], Math.max(3 * sg, 4 * S)) : 2.5 * tol[i])); if (I.length < 3) break; const v = I.map(i => dd[i]).sort((a, b) => a - b); sg = Math.min(3 * S, Math.max((MU ? MU.fl : 0.8) * S, 1.2 * v[v.length >> 1])); Q = I.map(i => P[i]); x = lm(x, Q, Q.map(() => sg), 12)[0]; dd = dist(x); }
      return { x, dd, cut, sg, Q }; };
    let F = finish(x), amb = null;
    /* 不要停在離球桿常態最近的那個解（2026-12-24，docs/2026-12/2026-12-24_短切被當成鐵桿.md）：只看到最高點之前的球，快又低、慢又高都「差不多」配得上，但差的是 0.4 像素和 1.7 像素。
       誤差的標準差是照目前的解量的，從常態開始就會量到大的、把資料看輕，停在那裡（50 碼的 A 桿寫成 138 碼）。所以把初速釘在 0.7–1.4 倍各重配一次，
       用同一把尺比（Jof：誤差多大一起算進機率裡），有更好的就從那裡再配到底；amb＝各倍數差多少，差得少＝初速定不出來 */
    if (MU) { const Jof = (y, e) => { let J = 1e18; for (const k of [1, 1.4, 2, 2.8, 4, 5.6, 8]) { const g = MU.fj * S * k; let u = 0; for (const d of e) u += Math.log(g) + Math.log1p(d * d / (2 * g * g)); if (4 * u < J) J = 4 * u; } for (let j = 0; j < 8; j++) J += pen(y, j); return J; };
      const pin = v => { const m0 = mu[0], w = w0[0]; mu[0] = v; w0[0] = 1e4; let y; try { y = lm(clamp([v].concat(F.x.slice(1))), F.Q, F.Q.map(() => F.sg), 8)[0]; } finally { mu[0] = m0; w0[0] = w; } return [Jof(y, dist(y)) - F.J, y]; }; F.J = Jof(F.x, F.dd);
      for (let q = 0; q < MU.it; q++) { const L = MU.alt.map(k => pin(Math.min(85, k * F.x[0]))), b = L.slice().sort((u, v) => u[0] - v[0])[0]; amb = L.map(v => v[0]); if (b[0] > MU.jm) break; let z = finish(b[1]); z.J = Jof(z.x, z.dd);
        /* 收緊那幾步又滑回去：就從釘住的那個解直接往下配 */ { const sg = MU.fl * S, y = lm(b[1], F.Q, F.Q.map(() => sg), 12)[0], dd = dist(y), J = Jof(y, dd); if (J < z.J - 0.5) z = { x: y, dd, cut: F.cut, sg, Q: F.Q, J }; if (F.J + b[0] < z.J - 0.5) z = { x: b[1], dd: dist(b[1]), cut: F.cut, sg, Q: F.Q, J: F.J + b[0] }; } if (z.J < F.J - MU.gain) F = z; else break; } }
    x = F.x; const dd = F.dd, cut = F.cut, sg = F.sg, Q = F.Q;
    /* 初速是資料說的還是常態說的：拿掉初速的常態之後，資料定得出初速到什麼程度（標準差 sdV）、想要多快（vfree） */
    const m = model(x, Q), [A] = normal(x, Q, Q.map(() => sg), m); for (let j = 1; j < 8; j++) A[j][j] += pw(x, j); const u = TJ.solveN(A, [1, 0, 0, 0, 0, 0, 0, 0], 8), sdV = u && u[0] > 0 ? Math.sqrt(u[0]) : 99, vfree = Math.max(1, Math.min(120, x[0] + (x[0] - mu[0]) * pw(x, 0) * sdV * sdV));
    let s = x[0]; const Cc = cam(r, x[7], x[6]), fly = () => sim(s, x[1], x[2], x[5], 12, true, x[4]), carryOf = q => Math.hypot(q.X[q.n - 1], q.Z[q.n - 1]); let T = fly();
    /* 硬限制：飛行距離最多 250 碼 */ while (carryOf(T) > 250 / 1.09361 && s > 5) { s *= 0.985; T = fly(); }
    const curve = []; let apex = 0; for (let i = 0; i < T.n; i++) { const q = projAt(Cc, T, i); curve.push([T.T[i], q[0], q[1], Math.hypot(T.X[i], T.Z[i])]); if (T.Y[i] > apex) apex = T.Y[i]; }
    const lim = P.map((p, i) => Math.min(2.5 * tol[i], Math.max(3 * sg, 4 * S))), ok = P.map((p, i) => i < cut && dd[i] < lim[i]), nin = ok.filter(Boolean).length; let tlast = 0, sq = 0; ok.forEach((v, i) => { if (v) { tlast = P[i][0] - x[3]; sq += dd[i] * dd[i]; } }); const carry = carryOf(T);
    return { amb, det: sdV, sdV, vfree, sg, side: x[4], speed: s, elev: deg(x[1]), azim: deg(x[2]), kl: x[5], t0: x[3], carry_m: carry, carry_yd: carry * 1.09361, apex_m: apex, tflight: T.T[T.n - 1], nin, npts: P.length, frac: nin / Math.max(1, cut), rms: nin ? Math.sqrt(sq / nin) : 99, med: nin ? dd.filter((v, i) => ok[i]).sort((a, b) => a - b)[nin >> 1] : 99, tlast, curve, inl: ok, pts: P, camH: Cc.camH, Z0: Cc.Z0, dyh: x[7], ks: x[6], yh: Cc.yh };
  };
  const good = (q, nm, el) => q.nin >= (nm || 5) && q.frac >= 0.6 && q.speed > 2 && q.speed < 88 && q.elev > (el || 3) && q.elev < 68 && Math.abs(q.azim) < 30;
  /* 這種站姿的球桿通常打多遠（碼） */
  TJ.typYd = pr => { const T = sim(pr.s[0], rad(pr.th[0]), 0, pr.kl || KL0, 12, true, 0); return Math.hypot(T.X[T.n - 1], T.Z[T.n - 1]) * 1.09361; };
  /* 相機離球多遠、球什麼時候離開，畫面上都看得到，先量好給 fitPhys：
     ks：球自己的大小（TJ.ballPx）比站姿高度估的大或小多少；量不到就用地面的透視（球比兩腳中間遠，畫面上就比較高），也沒有就照平常的 0.9
     t0：球座上的亮度掉到一半以下的那一格和前一格之間；前一格已經暗了一部分＝曝光到一半離開，就是那一格。看不清楚就照平常的（全揮：姿勢抓的擊球時間之後 0.035 秒） */
  TJ.geoOf = (a, q, sky) => {
    const g = { ks: [-0.1, 0.1], t0: [a.chip ? -0.02 : 0.035, 0.05], late: a.chip ? -0.02 : 0.035, c: null }, ts = a.ts, okT = i => i > 0 && ts[i] > -0.1 && ts[i] < 0.17, i1 = q && q.c ? TJ.leave(q.c, ts) : -1, i2 = q ? q.i0 : -1;
    if (okT(i1) && okT(i2) && Math.abs(i1 - i2) <= 1) { const L = []; for (let k = 0; k < i1; k++) if (ts[k] > ts[i1] - 0.55 && ts[k] < ts[i1] - 0.1) L.push(q.c[k]); L.sort((x, y) => x - y); const f = L.length > 3 ? q.c[i1 - 1] / L[L.length >> 1] : 1; g.t0 = f < 0.82 ? [ts[i1 - 1], 0.01] : [(ts[i1 - 1] + ts[i1]) / 2, Math.max(0.008, 0.3 * (ts[i1] - ts[i1 - 1]))]; }
    /* 兩種看法差一格以上（手拿著晃，球座那裡的亮度忽明忽暗）就只當參考 */ else { const L = [i1, i2].filter(okT); if (L.length) g.t0 = [L.reduce((s, i) => s + (ts[i - 1] + ts[i]) / 2, 0) / L.length, 0.04]; }
    const b = TJ.ballPx(a.G, ts, a.W, a.H, a.ball, a.h, g.t0[0]), ok = sky && a.feet && a.feet.length === 2 && a.ball[1] > sky + 0.05 * a.H && a.feet[1] > sky + 0.05 * a.H, gr = ok ? Math.log(Math.min(1.05, Math.max(0.72, 1.14 * (a.ball[1] + 0.013 * a.h - sky) / (a.feet[1] + 0.03 * a.h - sky)))) : null; if (b) { g.c = [b.x, b.y]; g.d = b.d; }
    /* 兩種量法平常差不到一成；差得多時（草蓋住半顆球、地不平）取中間、放寬 */ const kb = b ? Math.log(b.k) : null; if (kb != null && gr != null) g.ks = Math.abs(kb - gr) > 0.14 ? [(kb + gr) / 2, 0.1] : [0.65 * kb + 0.35 * gr, 0.05]; else if (kb != null) g.ks = [kb, 0.06]; else if (gr != null) g.ks = [gr, 0.08];
    return g;
  };
  /* 相機擺正：to 畫面上的點 → 擺正後的點，back 反過來，scale 那個高度的東西「一公尺幾像素」變多少（ln），sky 擺正後的地平線。不用擺正就回傳 null。
     cam() 是相機水平、把地平線往下挪，只有球在地平線附近才對；切球飛得高、掉下來又近，仰 8° 就差到二十像素（1216 164334 第 4 桿掉下來那一段線離球 19 像素）。
     所以切球照仰角整個轉正（測試集追得到落地的 65 桿：誤差 1.36 → 1.04 像素、53 桿變好 2 桿變差；前半段猜後半段差 10.6 → 5.5 像素）。全揮桿不轉：飛得遠、貼近地平線，誤差沒有差，
     離球近的站姿小揮只看得到前半段時反而偏近 6%。左右歪只有錄影時記了而且三度以上才轉（畫面的「往下」不是真的往下，慢的球像一直往旁邊偏：1221 1406 歪 4.9°，五桿都配出 20–65° 的假側旋） */
  TJ.levelOf = env => { const ro = env.roll || 0, pit = !!(env.sky && env.prior && env.prior.kind === "chip"); if (!ro && !pit) return null; const f = 0.79 * env.H * (env.zoom && env.zoom < 1 ? 0.7 : 1), cx = env.W / 2, cy = env.H / 2, th = pit ? Math.atan((env.sky - cy) / f) : 0, c = Math.cos(th), s = Math.sin(th), cr = Math.cos(ro), sr = Math.sin(ro);
    return { sky: pit ? cy : env.sky, to: (x, y) => { const a = x - cx, b = y - cy, u = a * cr - b * sr, v = a * sr + b * cr, z = v * s + f * c; return [cx + f * u / z, cy + f * (v * c - f * s) / z]; }, back: (x, y) => { const a = x - cx, b = y - cy, z = f * c - b * s, u = f * a / z, v = f * (b * c + f * s) / z; return [cx + u * cr + v * sr, cy - u * sr + v * cr]; }, scale: y => -Math.log(((y - cy) * s + f * c) / f) }; };
  /* 找球時（TJ.hunt、TJ.seek）用的相機：擺正之後的，畫面上的點要先 to、算出來的位置要再 back */
  TJ.camLv = (a, env, g, tee, ks) => { const lv = TJ.levelOf(env) || { to: (x, y) => [x, y], back: (x, y) => [x, y], scale: () => 0, sky: env.sky }; return { lv, C: cam({ H: a.H, W: a.W, zoom: a.zoom, sky: lv.sky, g, tee: lv.to(tee[0], tee[1]) }, 0, ks + lv.scale(tee[1])) }; };
  /* 一條追到的線 → 物理曲線。how："far"（遠的小點，出手時間一起找、扣掉相機的晃動）或 "near"（近的大球，出手時間量得到） */
  TJ.physOf = (how, r, env) => {
    const t0 = Date.now(), R = { W: env.W, H: env.H, zoom: env.zoom, camHfix: env.camHfix, g: r.g, S: r.S || 1, tee: r.tee || env.ball, sky: env.sky, hzK: env.hzK }; let pts = r.pts.map(p => p.slice());
    /* 扣掉鏡頭的晃動：整段量一次就記著（env.shk），往後、往前追的時候也要用 */
    if (how === "far" && !env.noShake) { TJ.shkOf(env); if (env.shk.size) pts = pts.map(p => { let b = -1, bd = 1e9; env.ts.forEach((t, i) => { if (env.G[i] && Math.abs(t - p[0]) < bd) { bd = Math.abs(t - p[0]); b = i; } }); return [p[0]].concat(TJ.steady(env.shk, b, p[1], p[2])); }); }
    /* 沿著曲線追到的不用再篩：最高點附近的球本來就幾乎停在畫面上 */ if (how === "far" && !r.sure) { const k = moving(pts, R.S); pts = pts.filter((p, i) => k[i]); }
    /* 相機仰著、歪著：先把點換成「同一個地方、相機擺正」會拍到的位置，在那裡配，配完換回來（TJ.levelOf） */
    const lv = TJ.levelOf(env); if (lv) pts = pts.map(p => [p[0]].concat(lv.to(p[1], p[2]), p.slice(3)));
    /* 相機、離開的時間都先量好（TJ.geoOf）；球心用量球的大小時找到的那一點 */
    const ge = env.geo || {}, pr = env.prior, hz = env.hzK || (env.sky ? 0.02 : 0.05), fit = (t0, prior, ks) => TJ.fitPhys(R, pts, { t0, prior, ks, kl: pr && pr.kl, hz, late: ge.late, multi: how === "far" }); if (pts.length < 4) return null; let q, kz = 0; /* 球座上那一點離鏡頭多遠，擺正之後也跟著變一點 */ const setTee = () => { if (lv) { kz = lv.scale(R.tee[1]); R.tee = lv.to(R.tee[0], R.tee[1]); R.sky = lv.sky; } }, ksL = k => [k[0] + kz, k[1]];
    try { if (how === "near") { setTee(); q = fit([r.tl, 0.002], null, ksL([0, 0.02])); /* 每秒 30 格時球離開的時間只知道到半格，固定住會配出很怪的解：配不好就讓時間自己動、用切球的常態拉住 */ if (r.fd > 0.025 && (!good(q) || q.frac < 0.8 || q.speed < 4)) { const q2 = fit([r.dep - 0.03, 0.03], pr, ksL([0, 0.02])); if (good(q2) && (!good(q) || q2.nin > q.nin || q.speed < 4)) q = q2; } }
      else { if (ge.c) R.tee = ge.c; setTee(); q = fit(ge.t0 || [-0.02, 0.05], pr, ksL(ge.ks || [0, 0.12])); } } catch (e) { return { err: String(e) }; }
    if (lv) { q.curve.forEach(p => { const z = lv.back(p[1], p[2]); p[1] = z[0]; p[2] = z[1]; }); q.pts = q.pts.map(p => [p[0]].concat(lv.back(p[1], p[2]))); q.yh = env.sky || q.yh; }
    /* 初速主要是資料定的（標準差不到 10%）才算量到的；不然是球桿常態拉住的，標 vfix（trust 是 prior） */
    if (how === "far" && pr && pr.kind === "full" && (env.fewPts || q.sdV > 0.1 * q.speed)) q.vfix = pr.s[0];
    /* 真的球配得到一兩個像素（測試集每一桿的中位數最差 1.7），差好幾個像素的是把不相干的點串起來（1221 1441 第 5 桿的草皮 2.8）。追了 25 格以上的不會是雜點，切球追兩秒多，模型本來就會差到兩個像素（1221 1423 第 2 桿），放寬 */ q.method = how; q.found = good(q, env.minN, env.fewPts && 1) && (how !== "far" || (env.fewPts ? q.med <= 2.5 * R.S : q.rms <= 2.7 * R.S && q.med <= (q.nin >= 25 ? 2.4 : 1.4) * R.S)); q.prior = env.prior || null; q.sky = env.sky; q.ms = Date.now() - t0; return q;
  };
  /* 照配好的曲線（會往左右彎）往後、往前再追：第一輪沿線追只看最後七點的走向，球一彎、變淡就跟丟（2026-12-23 右曲球：看得到 1.1 秒，只收到 0.5 秒）；
     最高點附近才串起來的，前面那一段（剛從人旁邊出來）也一起補。曲線告訴我們球在那一格該在哪裡（差一兩個像素），所以門檻可以低一點、範圍可以小；
     往後連著 0.4 秒、往前 0.15 秒都沒有就停（越久沒看到，範圍放大一點）；新的點要密（往後四成、往前一半以上的格子有）、重配之後一樣配得好才收 */
  TJ.follow = (f, q, env, phys) => {
    if (!f || !f.Gc || !f.pre || !q || !q.found || q.launch) return q; const S = f.S || 1, c = f.crop, W = c.w, Hc = c.h, DB = 0.0427 * f.g.pxm, key = t => Math.round(t * 1000);
    for (let round = 0; round < 4; round++) {
      const C = q.curve, at = t => { const u = (t - q.t0) / 0.01, i = Math.floor(u); if (i < 0 || i >= C.length - 1) return null; const w = u - i; return [C[i][1] + (C[i + 1][1] - C[i][1]) * w, C[i][2] + (C[i + 1][2] - C[i][2]) * w]; };
      const base = q.pts.filter((p, i) => q.inl[i]), have = new Set(base.map(p => key(p[0]))); if (base.length < 5) return q; const mean = L => { let x = 0, y = 0, n = 0; L.forEach(p => { const m = at(p[0]); if (m) { x += p[1] - m[0]; y += p[2] - m[1]; n++; } }); return n ? [x / n, y / n] : [0, 0]; }, add = [];
      const walk = (dir, den) => { const mid = !dir, L = mid ? [] : dir > 0 ? base.slice(-3) : base.slice(0, 3), te = dir > 0 ? base[base.length - 1][0] : base[0][0], tz = base[base.length - 1][0]; if (mid) dir = 1; let [ox, oy] = mean(L), lt = te, fr = 0, nf = 0; const got = [];
        for (let k = dir > 0 ? 0 : env.ts.length - 1; k >= 0 && k < env.ts.length; k += dir) { const t = env.ts[k]; if ((t - te) * dir <= 1e-4 || !f.Gc[k]) continue; if (mid) { if (t > tz - 1e-4) break; if (have.has(key(t))) { lt = t; continue; } } else if (Math.abs(t - lt) > (dir > 0 ? 0.4 : 0.15) || (dir < 0 && t < q.t0 + 0.04)) break; const m = at(t), m1 = at(t - 1 / 30) || m; if (!m) break; const o = TJ.shaken(env.shk, k, m[0] + ox, m[1] + oy), x = o[0] - c.x0, y = o[1] - c.y0; if (!(x > 4 && y > 4 && x < W - 4 && y < Hc - 4)) break; fr++;
          const mv = Math.hypot(m[0] - m1[0], m[1] - m1[1]), R = Math.ceil(Math.min(16 * S, 3 * S + 0.25 * mv + 10 * S * Math.max(0, Math.abs(t - lt) - 0.07)));
          /* 先看最近的 3 像素，沒有才放大：附近雲的亮點常常比球還亮。旁邊常有人、球桿，不看整塊有多大（e[4]），只看自己四周一圈乾不乾淨 */ let e = null; for (const r_ of [Math.ceil(1.8 * S), R]) { const z = TJ.patch(f.Gc, f.pre, W, Hc, k, x, y, r_, DB); if (z && z[2] >= 3.6 && z[3] >= 2.2 && z[5] < 0.5 && z[6] < 2.4 + mv / 4) { e = z; break; } } if (!e) continue;
          got.push([t, e[0] + c.x0, e[1] + c.y0, e[2], 4]); nf = fr; if (!mid) { ox += 0.5 * (e[0] - x); oy += 0.5 * (e[1] - y); } lt = t; }
        /* 球在動、找到的點卻停在原地：是雲、欄杆 */ for (let i = 0; i + 3 < got.length; i++) { const a = got[i], b = got[i + 3], p = at(a[0]), q_ = at(b[0]); if (p && q_ && Math.hypot(q_[0] - p[0], q_[1] - p[1]) > 2.5 * S && Math.hypot(b[1] - a[1], b[2] - a[2]) < 0.4 * Math.hypot(q_[0] - p[0], q_[1] - p[1])) for (let k = i; k <= i + 3; k++) got[k].bad = 1; } for (let i = got.length - 1; i >= 0; i--) if (got[i].bad) got.splice(i, 1);
        if (got.length >= (mid ? 1 : 3) && got.length >= den * nf) got.forEach(v => { if (!have.has(key(v[0]))) add.push(v); }); };
      walk(1, 0.4); walk(-1, 0.5); walk(0, 0.3); /* 中間漏掉的 */ if (!add.length) return q;
      const old = f.pts.filter(p => have.has(key(p[0]))), f2 = Object.assign({}, f, { sure: 1, pts: old.concat(add).sort((u, v) => u[0] - v[0]) }), q2 = phys(f2); /* 還看不到 1 秒的，新接的點自己要有六成配得上：只有一半配得上的是收桿的桿頭（1217 170517 第 2 桿） */ if (!(q2 && !q2.err && q2.found && q2.nin > q.nin && (q.tlast >= 1 || q2.nin - q.nin >= 0.6 * add.length) && q2.frac >= 0.75 && q2.rms <= Math.max(2 * S, 1.6 * q.rms))) return q; q2.fol = (q.fol || 0) + q2.nin - q.nin; q = q2; f.pts = f2.pts;
    }
    return q;
  };
  /* 沿曲線再往後追（2026-12-24）：TJ.follow 追到的最後一格之後，用 TJ.spot 一格一格找；球離開曲線也跟得上（找的中心＝曲線＋最近幾個點離曲線多遠，慢慢變），被東西擋住之後再出現也接得回來。
     只收「連得起來」的：每一點前後 0.14 秒內要有兩個點和它離曲線差不多遠；最後面零星的幾點不要。加進去重配之後要更貼（rms 不能變大、加的點自己離新的線一兩個像素以內）才收，不然原封不動。 */
  const CH = { z: 4.5, r: 6, rMax: 12, jump: 3, jumpV: 25, nb: 2, nbD: 2, nbV: 12, nMin: 5, rms: 1.3, rmsS: 1.2, dAdd: 1.5, many: 12, manyS: 2.2, slowS: 0.8, mv: 5, far: 14 };
  /* need：從出手那幾格接著追（TJ.launchOn）時，要連得起來幾點以上 */
  TJ.chase = (f, q, env, phys, need) => {
    if (!f || !f.Gc || !q || (!need && (!q.found || q.launch)) || !q.curve) return q; const S = f.S || 1, s = S / 1.5, c = f.crop, W = c.w, Hc = c.h, C = q.curve, at = t => { const u = (t - q.t0) / 0.01, i = Math.floor(u); if (i < 0 || i >= C.length - 1) return null; const w = u - i; return [C[i][1] + (C[i + 1][1] - C[i][1]) * w, C[i][2] + (C[i + 1][2] - C[i][2]) * w]; };
    const base = q.pts.filter((p, i) => q.inl[i]); if (base.length < (need ? 3 : 5)) return q; const tl = base[base.length - 1][0], /* 背景只比前後第 2、3 格：比到更遠的格子（2–9 格、挑鏡頭沒動的）試過，追到的反而少——腳架上的畫面隔遠一點也有一點點位移 */ near = [-3, -2, 2, 3];
    /* 球在畫面最高點附近幾乎停住（往遠處飛的每一種球桿都這樣），前後第 2、3 格還在同一個地方，拿來當背景就把球自己減掉了：找不到時改用「照曲線球已經離開 CH.mv 像素以上」的最近兩格，前後各兩格，最多到 CH.far 格 */
    const nearOf = (k, m) => { const o = []; for (const d of [-1, 1]) { let n = 0; for (let j = 2; j <= CH.far && n < 2; j++) { const i = k + d * j; if (i < 0 || i >= env.ts.length || !f.Gc[i]) break; const p = at(env.ts[i]); if (!p || Math.hypot(p[0] - m[0], p[1] - m[1]) >= CH.mv * s) { o.push(d * j); n++; } } } return o.length >= 4 && o.some(v => Math.abs(v) > 3) ? o : near; };
    const scan = slow => { let off = [0, 0], vo = [0, 0], tp = null, miss = 0, hist = []; const out = [];
    for (let k = 0; k < env.ts.length; k++) { const t = env.ts[k]; if (t <= tl + 1e-4 || !f.Gc[k]) continue; const m = at(t); if (!m) break; if (miss > 10) { off = [0, 0]; vo = [0, 0]; hist = []; } const dt = tp == null || hist.length < 2 ? 0 : t - tp, o = TJ.shaken(env.shk, k, m[0] + off[0] + vo[0] * dt, m[1] + off[1] + vo[1] * dt), m0 = TJ.shaken(env.shk, k, m[0], m[1]);
      const spot = nr => TJ.spot(f.Gc, W, Hc, k, o[0] - c.x0, o[1] - c.y0, Math.min(CH.rMax, CH.r + miss) * s, nr, s, CH.z); let e = spot(near); if (!e && slow) { const nr = nearOf(k, m); if (nr !== near) e = spot(nr); } if (!e) { miss++; continue; } const cur = [e[0] + c.x0 - m0[0], e[1] + c.y0 - m0[1]];
      if (hist.length) { const h = hist[hist.length - 1], g = t - h[0]; if (Math.hypot(cur[0] - h[1] - vo[0] * g, cur[1] - h[2] - vo[1] * g) > (CH.jump + CH.jumpV * g) * s) { miss++; continue; } }
      hist.push([t, cur[0], cur[1]]); if (hist.length > 6) hist.shift(); miss = 0; tp = t; const n3 = hist.slice(-3); off = [n3.reduce((u, v) => u + v[1], 0) / n3.length, n3.reduce((u, v) => u + v[2], 0) / n3.length];
      if (hist.length >= 4 && hist[hist.length - 1][0] - hist[0][0] > 0.08) { const A = hist.slice(0, 2), B = hist.slice(-2), g = (B[0][0] + B[1][0] - A[0][0] - A[1][0]) / 2; vo = [(B[0][1] + B[1][1] - A[0][1] - A[1][1]) / 2 / g, (B[0][2] + B[1][2] - A[0][2] - A[1][2]) / 2 / g]; }
      out.push([t, e[0] + c.x0, e[1] + c.y0, e[2], 4, cur[0], cur[1]]); }
      let keep = out.filter((p, i) => { let n = 0; for (let j = Math.max(0, i - 3); j <= Math.min(out.length - 1, i + 3); j++) { const u = out[j], g = Math.abs(u[0] - p[0]); if (j !== i && g < 0.14 && Math.hypot(u[5] - p[5], u[6] - p[6]) < (CH.nbD + CH.nbV * g) * s) n++; } return n >= CH.nb; });
      for (;;) { let j = keep.length - 1; while (j > 0 && keep[j][0] - keep[j - 1][0] < 0.3) j--; if (j > 0 && keep.length - j < 4) keep = keep.slice(0, j); else break; } return { out, keep }; };
    const take = ({ out, keep }, slow) => {
    q.chase = { tried: out.length, kept: keep.length }; /* 第一段畫格的最後面才又看到球（連得起來的三點以上）：請外面把後面的畫格也解出來再追一次 */ if (keep.length >= 3 && keep[keep.length - 1][0] > env.ts[env.ts.length - 1] - 0.3) f.more = 1; if (keep.length < (need || CH.nMin)) return q;
    /* 十二點以上、連著 0.3 秒跟著曲線一起走的不會是雜點：飛行模型沒算到的（風、側旋變化）讓線離球兩三個像素也收，追到落地比線貼得多近重要 */ const many = keep.length >= CH.many && keep[keep.length - 1][0] - keep[0][0] >= 0.3;
    const add = keep.map(p => p.slice(0, 5)), f2 = Object.assign({}, f, { sure: 1, pts: f.pts.filter(p => p[0] <= tl + 1e-4).concat(add).sort((u, v) => u[0] - v[0]) }), q2 = phys(f2); if (!(q2 && !q2.err && q2.found && q2.nin >= q.nin + 3 && q2.frac >= (many ? 0.9 : 0.75) && q2.rms <= Math.max((many ? CH.manyS : slow ? CH.slowS : CH.rmsS) * S, need ? 0 : CH.rms * q.rms))) { q.chase.no = q2 && !q2.err ? [q2.nin, +q2.rms.toFixed(2), +q2.frac.toFixed(2)] : "err"; return q; }
    /* 加的點自己離新的線多遠（沒有晃動的座標比） */ const C2 = q2.curve, at2 = t => { const u = (t - q2.t0) / 0.01, i = Math.floor(u); if (i < 0 || i >= C2.length - 1) return null; const w = u - i; return [C2[i][1] + (C2[i + 1][1] - C2[i][1]) * w, C2[i][2] + (C2[i + 1][2] - C2[i][2]) * w]; }, ts2 = new Set(add.map(p => Math.round(p[0] * 1000))), dd = []; q2.pts.forEach((p, i) => { if (ts2.has(Math.round(p[0] * 1000))) { const m = at2(p[0]); dd.push(m && q2.inl[i] ? Math.hypot(p[1] - m[0], p[2] - m[1]) : 99); } }); dd.sort((u, v) => u - v);
    const dm = dd.length ? dd[dd.length >> 1] : 99; q2.chase = { tried: out.length, kept: keep.length, d: +dm.toFixed(2), from: +(tl - q.t0).toFixed(2) }; if (dm > (many ? CH.manyS : CH.dAdd) * S) { q.chase.no = ["d", +dm.toFixed(2)]; return q; } q2.fol = q.fol; f.pts = f2.pts; return q2; };
    /* 兩種背景都掃一遍：連得起來比較多的先試，重配之後不夠貼就用另一次的（最高點附近多找到的一兩個假點會把後面帶偏）。
       比到遠處格子的那一次門檻比較嚴（CH.slowS）：球桿剛好從那裡掃過時，桿頭上的亮點也會連成一串（1217 170517 第 2 桿） */
    const z0 = scan(false), z1 = scan(true); if (z1.keep.length > z0.keep.length) { const z = take(z1, 1); if (z !== q) return z; } return take(z0, 0);
  };
  /* 沿線疊加（2026-12-25）：TJ.chase 之後還沒追到落地時，從最後一點起一段一段（14 格）用 TJ.stackWin 找；找到的點加進去重配，要一樣貼才收（和 TJ.chase 同一套門檻）。
     找的中心＝曲線＋最近幾點離曲線多遠（直線外推）；找不到就往後挪半段、範圍放大，空了 0.8 秒就停。背景用的 4 格看球在畫面上走多快：要離開 3 像素以上（最高點附近球幾乎不動，要隔十幾格）。
     開關：swing_cfg.tjStack: false。除錯紀錄「軌跡」的 stack（加了幾點、從第幾秒到第幾秒、試了幾段） */
  const SK = { n: 14, min: 8, gap: 0.8, r0: 6, rGap: 14, rSpan: 13.3, rMax: 26, mv: 3, far: 15, nMin: 5, vMax: 25, rounds: 3 };
  TJ.stack = (f, q, env, phys) => {
    if (!f || !f.Gc || !q || !q.found || q.launch || !q.curve) return q; const S = f.S || 1, s = S / 1.5, c = f.crop, W = c.w, Hc = c.h, ts = env.ts, nT = ts.length, t00 = Date.now(); let wins = 0, tot = 0, from = null;
    for (let round = 0; round < SK.rounds; round++) {
      const C = q.curve, at = t => { const u = (t - q.t0) / 0.01, i = Math.floor(u); if (i < 0 || i >= C.length - 1) return null; const w = u - i; return [C[i][1] + (C[i + 1][1] - C[i][1]) * w, C[i][2] + (C[i + 1][2] - C[i][2]) * w]; };
      const base = q.pts.filter((p, i) => q.inl[i]); if (base.length < 5) break; const kOf = t => { for (let k = 0; k < nT; k++) if (Math.abs(ts[k] - t) < 0.004) return k; return -1; }, m0 = k => { const m = at(ts[k]); return m && TJ.shaken(env.shk, k, m[0], m[1]); };
      const hist = []; /* q.pts 是扣掉鏡頭晃動之後的座標，要和同一種座標的曲線比（原本拿晃動過的比，鏡頭一動就差十幾個像素、整段找錯地方） */ base.slice(-8).forEach(p => { const k = kOf(p[0]), m = k >= 0 && at(p[0]); if (m) hist.push([p[0], p[1] - m[0], p[2] - m[1]]); }); if (hist.length < 3) break; const tl0 = base[base.length - 1][0]; let ke = kOf(tl0), tl = tl0; if (ke < 0) break; if (from == null) from = tl0; const add = [];
      for (let guard = 0; guard < 40; guard++) {
        const ks = []; for (let k = ke + 1; k < nT && ks.length < SK.n; k++) { if (!f.Gc[k]) continue; if (!at(ts[k])) break; ks.push(k); } if (ks.length < SK.min) break;
        /* 最近幾點離曲線多遠：夠多就配直線往後推 */ const A = hist.slice(-10), n3 = A.slice(-3); let o0 = [n3.reduce((u, v) => u + v[1], 0) / n3.length, n3.reduce((u, v) => u + v[2], 0) / n3.length], vo = [0, 0];
        if (A.length >= 5 && A[A.length - 1][0] - A[0][0] > 0.15) { let st = 0, sx = 0, sy = 0; A.forEach(v => { st += v[0]; sx += v[1]; sy += v[2]; }); st /= A.length; sx /= A.length; sy /= A.length; let tt = 0, tx = 0, ty = 0; A.forEach(v => { tt += (v[0] - st) * (v[0] - st); tx += (v[0] - st) * (v[1] - sx); ty += (v[0] - st) * (v[2] - sy); }); vo = [Math.max(-SK.vMax * s, Math.min(SK.vMax * s, tx / tt)), Math.max(-SK.vMax * s, Math.min(SK.vMax * s, ty / tt))]; const te = A[A.length - 1][0]; o0 = [sx + vo[0] * (te - st), sy + vo[1] * (te - st)]; }
        const tE = ts[ks[ks.length - 1]], fr = ks.map(k => { const m = m0(k), g = ts[k] - tl; return { k, x: m[0] + o0[0] + vo[0] * g - c.x0, y: m[1] + o0[1] + vo[1] * g - c.y0, u: g / (tE - tl) }; });
        fr.forEach((a, i) => { const b = fr[i + 1] || fr[i - 1], o = fr[i + 1] ? a : fr[i - 1], dk = Math.max(1, Math.abs((fr[i + 1] ? b.k : a.k) - o.k)), v = Math.hypot(b.x - a.x, b.y - a.y) / dk, lag = Math.max(2, Math.min(SK.far, Math.ceil(SK.mv * s / Math.max(v, 0.05)))); a.refs = []; a.sh = [];
          [-(2 * lag + 1), -lag, lag, 2 * lag + 1].forEach(d => { let j = Math.max(0, Math.min(nT - 1, a.k + d)); while (j > 0 && j < nT - 1 && !f.Gc[j]) j += d > 0 ? -1 : 1; if (!f.Gc[j] || j === a.k) return; const X = a.x + c.x0, Y = a.y + c.y0, p0 = TJ.shaken(env.shk, a.k, X, Y), p1 = TJ.shaken(env.shk, j, X, Y); a.refs.push(j); a.sh.push([Math.round(p1[0] - p0[0]), Math.round(p1[1] - p0[1])]); }); if (new Set(a.refs).size < 3) a.refs = []; });
        const gap = ts[ks[0]] - tl, R = Math.min(SK.rMax, Math.round(SK.r0 + SK.rGap * gap + SK.rSpan * (tE - ts[ks[0]]))) * s, pre = TJ.stackWin(f.Gc, W, Hc, fr, R, s, 1), o = pre && pre.pre ? TJ.stackWin(f.Gc, W, Hc, fr, R, s) : null; wins++; if (TJ.stackLog) TJ.stackLog.push({ S, c0: [c.x0, c.y0], tl: +(tl - q.t0).toFixed(3), o0: o0.map(v => +v.toFixed(1)), vo: vo.map(v => +v.toFixed(1)), round, t0: +(ts[ks[0]] - q.t0).toFixed(2), t1: +(tE - q.t0).toFixed(2), R, n: ks.length, pre: !!(pre && pre.pre), ok: !!(o && o.ok), g: o && +o.g.toFixed(1), sc: o && +o.sc.toFixed(1), dmax: o && +o.dmax.toFixed(1), hit: o && o.hit, pts: o && o.pts.length, refs: fr.filter(a => a.refs.length).length });
        if (!o || !o.ok || !o.pts.length) { ke += SK.n >> 1; if (ke >= nT - 1 || ts[ke] - tl > SK.gap) break; continue; }
        o.pts.forEach(p => { const k = ks[p[0]], m = m0(k), P = [ts[k], p[1] + c.x0, p[2] + c.y0, p[3], 4]; add.push(P); hist.push([ts[k], P[1] - m[0], P[2] - m[1]]); ke = k; tl = ts[k]; }); }
      if (add.length < SK.nMin) break;
      const many = add.length >= CH.many && add[add.length - 1][0] - add[0][0] >= 0.3, f2 = Object.assign({}, f, { sure: 1, pts: f.pts.filter(p => p[0] <= tl0 + 1e-4).concat(add).sort((u, v) => u[0] - v[0]) }), q2 = phys(f2);
      if (!(q2 && !q2.err && q2.found && q2.nin >= q.nin + 3 && q2.frac >= (many ? 0.9 : 0.75) && q2.rms <= Math.max((many ? CH.manyS : CH.rmsS) * S, CH.rms * q.rms))) { q.stack = { no: q2 && !q2.err ? [add.length, q2.nin, +q2.rms.toFixed(2), +q2.frac.toFixed(2)] : "err", wins, ms: Date.now() - t00 }; return q; }
      const C2 = q2.curve, at2 = t => { const u = (t - q2.t0) / 0.01, i = Math.floor(u); if (i < 0 || i >= C2.length - 1) return null; const w = u - i; return [C2[i][1] + (C2[i + 1][1] - C2[i][1]) * w, C2[i][2] + (C2[i + 1][2] - C2[i][2]) * w]; }, ts2 = new Set(add.map(p => Math.round(p[0] * 1000))), dd = []; q2.pts.forEach((p, i) => { if (ts2.has(Math.round(p[0] * 1000))) { const m = at2(p[0]); dd.push(m && q2.inl[i] ? Math.hypot(p[1] - m[0], p[2] - m[1]) : 99); } }); dd.sort((u, v) => u - v);
      const dm = dd.length ? dd[dd.length >> 1] : 99; if (dm > (many ? CH.manyS : CH.dAdd) * S) { q.stack = { no: ["d", add.length, +dm.toFixed(2)], wins, ms: Date.now() - t00 }; return q; }
      q2.fol = q.fol; q2.chase = q.chase; f.pts = f2.pts; tot += add.length; q = q2; if (tl > ts[nT - 1] - 0.3) { f.more = 1; break; } }
    q.stack = Object.assign(q.stack && q.stack.no ? { no: q.stack.no } : {}, { n: tot, wins, ms: Date.now() - t00 }, tot ? { from: +(from - q.t0).toFixed(2), to: +q.tlast.toFixed(2) } : {}); return q; };
  /* 剛出去那幾點常常是桿頭、手臂或壓縮留下的殘影：整條只有一部分配得上時，拿掉最前面一到三點再配，配得上的反而更多、誤差少四分之一以上才換（真的球等一下由 TJ.follow 照新的曲線往前找回來） */
  const trimFront = (f, q, ph) => { if (f.sure || !(q.frac < 0.85) || f.pts.length < 9) return q; let b = q, bp = null; for (let k = 1; k <= 3; k++) { const pts = f.pts.slice(k), z = ph(Object.assign({}, f, { pts })); if (z && !z.err && z.nin >= Math.max(8, b.nin) && z.rms <= 0.75 * q.rms && (b === q || z.nin > b.nin || z.rms < 0.75 * b.rms)) { b = z; bp = pts; } } if (bp) { f.pts = bp; b.trim = q.npts - b.npts; } return b; };
  /* 每一步花多久（除錯紀錄「軌跡」的 parts.fp、p2）：配飛行模型、照曲線往前往後、一格一格追、沿線疊加 */
  const tmAdd = (k, t) => { const m = TJ.tmP || (TJ.tmP = {}); m[k] = (m[k] || 0) + Date.now() - t; };
  const farPhys = TJ.farPhys = (f, env) => { const ph = g => TJ.physOf("far", g, env); let t = Date.now(), q = ph(f); if (q && !q.err) q = trimFront(f, q, ph); tmAdd("fit", t); if (!q || q.err || !q.found) return q; let q1 = q; t = Date.now();
    try { TJ.widen(f, env.G, env.ts, env.W, q); q1 = TJ.follow(f, q, env, ph); if (q1 !== q && TJ.widen(f, env.G, env.ts, env.W, q1)) q1 = TJ.follow(f, q1, env, ph); } catch (e) {} tmAdd("follow", t); t = Date.now();
    if (!TJ.noChase) try { q1 = TJ.chase(f, q1, env, ph); } catch (e) { q1.chase = { err: String(e && e.message || e).slice(0, 80) }; } tmAdd("chase", t); t = Date.now();
    if (!TJ.noStack && TJ.stackWin) try { q1 = TJ.stack(f, q1, env, ph); } catch (e) { q1.stack = { err: String(e && e.message || e).slice(0, 80) }; } tmAdd("stack", t);
    /* 照曲線追到第一段畫格的最後面、球還看得到：請外面把後面的畫格也解出來接著追 */ for (let i = q1.pts.length - 1; i >= 0; i--) if (q1.inl[i]) { if (q1.pts[i][0] > env.ts[env.ts.length - 1] - 0.3) f.more = 1; break; } return q1; };
  /* 不出離譜的數字（使用者 2026-12-15：能不能給別人用，關鍵是會不會出現太離譜的錯；差一兩成沒關係） */
  TJ.trust = (q, prior, S) => {
    q.trust = !q.vfix && q.sdV <= 0.1 * q.speed ? "meas" : "prior";
    /* 從出手那幾格接著追到的、看得不夠久，別的初速也差不多配得上：照實標「線索少」 */ if ((q.on || q.sk) && q.tlast < 0.8 && q.amb && Math.min(q.amb[1], q.amb[2]) < 10) q.trust = "prior";
    if (prior && prior.kind === "full") { const typ = TJ.typYd(prior), ra = q.carry_yd / typ; q.typ_yd = typ; /* 打很遠的人（2026-12-25，使用者：可能會錄到 300 碼的）：一號木常態約 175 碼，1.35 倍是 240 碼，再遠的追得再清楚也不寫碼數。看了 0.8 秒以上、資料自己定得出初速的照量到的寫；只看到一下子的照舊擋（快又低的錯解都在這裡） */ const long = q.trust === "meas" && q.tlast >= 0.8 && !(prior.lo > 9); if ((typ >= 170 && ra < 0.35 && !(q.trust === "meas" && q.tlast >= 0.8)) || ra > (long ? 2 : 1.35) || (ra < 0.6 && q.trust === "prior" && q.tlast < 0.8)) q.trust = "none"; }
    /* 只看到不到 0.8 秒、又有一截配不上或誤差兩個像素左右的：飛行模型解釋不了這顆球，初速不能信 */
    if (q.method === "far" && !q.launch && q.trust === "meas" && q.tlast < 0.8 && (q.nin < 0.85 * q.npts || q.rms > 1.2 * (S || 1))) q.trust = "none";
    /* 離球近的站姿（prior.lo 放寬的）：全揮、50 碼的小揮都是這個站姿，常態猜不出來（2026-12-24：50 碼的 A 桿寫成 138 碼）。資料定不出初速（標準差超過 15%），或只看到不到 0.6 秒而且別的初速也差不多配得上（amb）的，只畫量到的那一段、不寫距離 */
    if (prior && prior.kind === "full" && prior.lo > 9 && (q.sdV > 0.15 * q.speed || (q.tlast < 0.6 && q.amb && Math.min(q.amb[1], q.amb[2]) < 10))) q.trust = "none";
    /* 切球不會飛超過 75 碼；起飛角不到 5° 的是認錯的東西（桿頭、地上滾的）；看了 0.8 秒以上、量得到初速的低球是真的；出手那幾格（traj_launch.js）自己有一套檢查，放寬到 3.5° */
    if ((prior && prior.kind === "chip" && q.carry_yd > 75) || (q.method === "far" && q.elev < (q.launch ? 3.5 : 5) && !(q.trust === "meas" && q.tlast >= 0.8))) q.trust = "none";
    const P = q.pts.filter((p, i) => q.inl[i]); let it = 0; P.forEach((p, i) => { if (p[2] < P[it][2]) it = i; }); const apex = it < P.length - 3 && P[P.length - 1][2] - P[it][2] > 4 * (S || 1); q.grade = apex || q.tlast >= 0.8 ? "A" : "B"; q.seen = q.tlast; return q;
  };
  /* 一看就知道跟錯東西的線，整條不要（2026-12-22，docs/2026-12/2026-12-22_整組迴歸與錯的線.md；使用者 2026-12-08：不如不要顯示）。只看「初速固定在球桿常態」（vfix）的線，回傳原因或空字串：
     1. 讓初速自己配，配出來不到常態的一半（oddV）：這幾個點根本不是全揮桿的球（切球噴起來的草皮），硬套全揮的初速會寫出一百多碼。測試集裡真的球最低 0.67
     2. 只追到不到 oddT 秒，而且方向（8° 當一個標準差）和起飛角（球桿常態 ± sth）合起來離常態超過 oddS 個標準差：一個怪還可能，兩個一起怪就是把手臂、球桿的點串起來了。追不到半秒的真的球最高 2.8 */
  TJ.oddLine = (q, prior) => { if (!q || q.launch || q.method !== "far" || !prior || prior.kind !== "full") return ""; const C = { oddV: prior.lo > 9 ? 0.35 : 0.5 /* 離球近的站姿本來就有小揮 */, oddT: 0.5, oddS: 4 }; if (q.tlast < 0.8 && Math.min(q.speed, q.vfree > 0 ? q.vfree : 999) < C.oddV * prior.s[0]) return "初速差太多"; return q.vfix && q.tlast < C.oddT && Math.hypot((q.elev - prior.th[0]) / prior.th[1], q.azim / 8) > C.oddS ? "方向和起飛角都不像" : ""; };
  /* 一桿從頭到尾。a：G（灰階畫格）、ts（相對擊球的秒）、W、H、ball、h（站姿高度）、feet（兩腳的 x，算站多遠）、pose、bg（RGBA，找地平線）、zoom */
  TJ.run = a => {
    const out = { ms: {} }, t0 = Date.now(); if (!a.ball && a.guess && a.h && TJ.teeFind) { const tf = out.tee = TJ.teeFind(a.G, a.ts, a.W, a.H, a.guess, a.h, a.alt); if (tf) a = Object.assign({}, a, { ball: tf.ball, teeQ: tf.q }); out.ms.tee = Date.now() - t0; }
    if (!a.ball) { out.why = "找不到球座上的球"; return out; } out.ball = a.ball;
    const sky0 = a.bg ? TJ.skyline(a.bg, a.W, a.H) : null, gr = a.bg ? TJ.grass(a.bg, a.W, a.H) : null, hz = out.hz = TJ.horizon(a, sky0, gr), sky = hz ? hz.y : null; let prior = null; if (a.h && a.feet) { const fx = typeof a.feet[0] === "number" ? a.feet[0] : a.feet.reduce((s, v) => s + v[0], 0) / a.feet.length; out.rho = Math.abs(a.ball[0] - fx) / a.h; prior = TJ.priorOf(out.rho, a.pri); }
    /* 找揮桿時已經知道這一桿是切球（雙手沒過肩）：不管站多遠，都照切球的常態（球速放寬到 50 碼的切球） */
    if (a.chip && (!prior || prior.kind !== "chip")) prior = { s: [16, 9], th: [28, 14], kind: "chip", wide: 1 };
    const geo = out.geo = a.h ? TJ.geoOf(a, a.teeQ, sky) : null, env = { geo, G: a.G, ts: a.ts, W: a.W, H: a.H, zoom: a.zoom, camHfix: a.camHfix, ball: a.ball, sky, hzK: hz && hz.k, prior, pri: a.pri, roll: out.roll = a.tilt && Math.abs(a.tilt[1] || 0) >= 3 && Math.abs(a.tilt[1]) <= 8 ? rad(a.tilt[1]) : 0 }, cands = []; out.sky = sky; out.prior = prior; out.pri = a.pri;
    /* 已經扶正過的（下面 TJ.steadyAll 之後再進來一次）：當成鏡頭沒動 */ if (a.steady) env.shk = a.steady.zero;
    /* 切球的站姿（球離腳近）才試「近的大球」；兩條路都試，挑配得上、點多的 */
    if (TJ.near && a.near !== false && (!prior || prior.kind === "chip" || a.near === true)) { const t1 = Date.now(), n = out.near = TJ.near(Object.assign({ strict: !!(hz && hz.how === "tilt" && !TJ.outdoor(a.H, hz, sky0, gr)) }, a)); out.ms.near = Date.now() - t1; if (n && n.found && n.w >= 12) { const q = TJ.physOf("near", n, env); if (q && !q.err) cands.push(q); } }
    out.ind = TJ.outdoor(a.H, hz, sky0, gr) ? 0 : 1; out.sg = [sky0, gr].map(v => (v == null ? null : Math.round(v)));
    /* 室內（看不到外面的天空、遠方的草地：TJ.outdoor）近的大球配得上就不用再找遠的小點，省時間；有屋頂的練習場看得到草地，照樣找遠的（2026-12-17：54° 切球） */
    if (a.far !== false && !(!TJ.outdoor(a.H, hz, sky0, gr) && cands.length && cands[0].found && a.both !== true)) { const t1 = Date.now(), f = out.far = TJ.far(a.G, a.ts, a.W, a.H, a.ball, a.h, a.pose, a.opt); out.ms.far = Date.now() - t1; if (f.found) { const q = farPhys(f, env); if (q && !q.err) cands.push(q); } }
    /* 近的大球量得到出手時間和大小，配得上就用它；除非遠的那條追了很久（戶外的切球，球一直看得到） */
    let best = null; cands.forEach(q => { if (!best || (q.found ? 1 : 0) > (best.found ? 1 : 0) || (q.found === best.found && q.nin > best.nin)) best = q; }); const nq = cands.find(q => q.method === "near" && q.found), fq = cands.find(q => q.method === "far" && q.found); if (nq && !(fq && fq.tlast >= 0.8)) best = nq;
    if (best && best.found) { TJ.trust(best, prior, (out.far && out.far.S) || 1); const od = TJ.oddLine(best, prior); if (od) { out.cand = best; out.odd = od; } else out.phys = best; } else out.cand = best;
    /* 另外兩條路（TJ.hunt、TJ.launchOn）找到的，也讓第二段（後面的畫格）接得下去 */ const keepOn = q => { const g = q.gf; delete q.gf; if (!g) return; g.found = true; const P = q.pts.filter((p, i) => q.inl[i]); g.t1 = P[P.length - 1][0]; g.n2 = g.pts.length; out.far = g; };
    /* 短桿小揮、先追到的是噴起來的草皮（初速差太多）：球常常就在旁邊、更清楚（1221 1406 第 6 桿）。把那一串點拿掉再串一次，這次照切球的常態；要追到 0.8 秒以上、量得到初速才算 */
    if (out.odd && !a.chip && prior && prior.lo > 9 && out.far && out.far.candC && TJ.again) { const t1 = Date.now(), p2 = { s: [16, 9], th: [28, 14], kind: "chip", wide: 1 }; try { const f = TJ.again(a, env, out.far, out.cand), q = f && f.found && farPhys(f, Object.assign({}, env, { prior: p2 })); if (q && !q.err && q.found) { TJ.trust(q, p2, f.S || 1); if (q.trust === "meas" && q.tlast >= 0.8 && q.nin >= 15) { out.phys = q; out.odd = ""; out.prior = p2; out.far = f; } } } catch (e) { out.againErr = String(e && e.message || e).slice(0, 80); } out.ms.again = Date.now() - t1; }
    /* 全揮桿、上面都沒有線：照飛行模型在候選點裡找（TJ.hunt，traj_launch.js），還是沒有才看出手那幾格 */
    if (!out.phys && !a.chip && prior && prior.kind === "full" && TJ.hunt && !TJ.noHunt && out.far) { const t1 = Date.now(), q = TJ.hunt(a, env, out.far, out); out.ms.hunt = Date.now() - t1; if (q) { TJ.trust(q, prior, out.far.S); if (q.trust !== "none" && !TJ.oddLine(q, prior)) { out.phys = q; out.odd = ""; keepOn(q); } else out.hunt.why = "不合理"; } }
    /* 沒有量得到初速的線、鏡頭又真的動了（手拿著、腳架被震到）：把畫格扶正（TJ.steadyAll），整套再做一次，比原本的好才換。原本就量得到的照舊、不重做；切球慢，球在畫面上大又亮，原本就找得到，不做（1216 165929 第 1 桿會跟到公路上的卡車） */
    if (!a.steady && TJ.noSteady !== true && a.far !== false && out.far && a.h && !a.chip && prior && prior.kind === "full" && !(out.phys && (out.phys.trust === "meas" || out.phys.method === "near"))) { const t1 = Date.now(), side = a.feet && a.ball[0] < (typeof a.feet[0] === "number" ? a.feet[0] : a.feet[0][0]) ? -1 : 1; let z = null; try { z = TJ.steadyAll(env, a.ball, a.h, null, side); } catch (e) { out.steadyErr = String(e && e.message || e).slice(0, 80); }
      if (z) { /* 原本的整條沒有線就不會再用到它裁好的畫格（幾十 MB），先放掉 */ if (!out.phys) out.far.Gc = null; const w = Date.now() - t1, o2 = TJ.run(Object.assign({}, a, { steady: z })), p = out.phys, q = o2.phys, val = v => (v ? (v.trust === "meas" ? 2000 : v.trust === "none" ? 0 : 1000) + v.nin : -1); const junk = q && q.method === "far" && !q.launch && q.trust !== "meas" && q.rms > 1.2 * ((o2.far && o2.far.S) || 1); /* 初速靠常態又貼得不緊的不要 */ if (!p || (q && !junk && val(q) > val(p) && q.tlast >= 0.9 * p.tlast)) { if (junk) { o2.cand = q; o2.phys = null; } o2.steady = z; o2.tee = out.tee; if (out.ms.tee) o2.ms.tee = out.ms.tee; o2.ms.raw = out.ms.far; out.ms = o2.ms; Object.assign(out, o2); } out.ms.steady = w; out.ms.mv = z.mv; /* 晃了幾像素 */ out.ms.all = Date.now() - t0; return out; } }
    /* 沒有線、或初速只靠球桿常態：先猜整條線、再看每一格（TJ.seek，traj_seek.js）。找到的再照平常的方法往後追（farPhys），追得比原本久才換 */
    const seekOn = (q0, lp) => { const S = Math.max(a.H, a.W) / 1280, ki = new Map(), g = Object.assign({}, out.far, { S, sure: 1, more: 0, g: { h: a.h, pxm: a.h / 1.55 } }); env.ts.forEach((t, i) => ki.set(Math.round(t * 1000), i)); g.pts = q0.pts.filter((p, i) => q0.inl[i]).map(p => [p[0]].concat(TJ.shaken(env.shk, ki.get(Math.round(p[0] * 1000)), p[1], p[2]), [9, 4])); if (lp) g.pts = lp.filter(p => p[0] < g.pts[0][0] - 0.01).map(p => p.slice()).concat(g.pts); const p0 = g.pts; /* 往後追、往前補的點要一樣貼：只有兩三成的點變差也會把距離帶走一成（1222 1704 第 1 桿 168 → 190 碼）。平常的那一套不夠貼就只往後追（TJ.chase 自己看得比較嚴），再不行就用原本那幾點 */ const ph = z => TJ.physOf("far", z, env), base = ph(g) || q0, fine = z => z && !z.err && z.found && z.nin >= base.nin && z.rms <= Math.max(0.4 * S, 1.4 * base.rms); let q = null; try { q = farPhys(g, env); if (!fine(q)) { g.pts = p0; q = TJ.chase(g, base, env, ph); } } catch (e) {} if (!fine(q)) { q = base; g.pts = p0; } if (q.err || !q.found) return false; q.sk = 1; TJ.trust(q, prior, S); const p = out.phys; if (TJ.oddLine(q, prior) || (p && (p.launch ? q.tlast < p.tlast : q.nin < p.nin + 2 || q.tlast < p.tlast + 0.05 || (q.trust === "none" && p.trust !== "none")))) { out.seek.no = [q.nin, +q.tlast.toFixed(2), q.trust]; return false; } out.phys = q; out.odd = ""; q.gf = g; keepOn(q); return true; };
    if (TJ.seek && TJ.noSeek !== true && !a.chip && prior && prior.kind === "full" && out.far && out.far.Gc && !(out.phys && (out.phys.trust === "meas" || out.phys.method === "near"))) { const t1 = Date.now(); try { const k = TJ.seek(a, env, out); if (k.got) seekOn(k.got); } catch (e) { out.seek = { err: String(e && e.message || e).slice(0, 80) }; } out.ms.seek = Date.now() - t1; }
    /* 還是沒有：擊球前人站的地方換成擊球後的背景，再找一輪（TJ.far2，traj_launch.js） */
    if (!out.phys && !a.chip && prior && prior.kind === "full" && TJ.far2 && !TJ.noFar2 && out.far) { const t1 = Date.now(), S0 = out.far.S; let f = null, q = null; try { f = TJ.far2(a, env, out.far, a.opt); } catch (e) { out.far2 = String(e && e.message || e).slice(0, 80); }
      if (f) { const w = out.far2 = { bg: f.bg2 }, use = (q, how) => { TJ.trust(q, prior, f.S || S0 || 1); /* 多找出來的線要更嚴：初速不到常態一半的是別的東西（草皮、別人的球）；初速靠常態的，要貼得很緊才要 */ if (q.trust === "none" || TJ.oddLine(q, prior) || q.speed < 0.5 * prior.s[0] || (q.trust !== "meas" && q.rms > 0.8 * (f.S || 1))) { w.no = [how, q.nin, +q.rms.toFixed(1), Math.round(q.carry_yd)]; return; } q.bg2 = 1; w.got = how; out.ms.bg2 = 1; out.phys = q; out.odd = ""; out.far = f; keepOn(q); w.h = a.h; tooShort(out, q); }; if (f.found) { q = farPhys(f, env); if (q && !q.err && q.found) use(q, "far"); } if (!out.phys) { if (!f.g) f.g = out.far.g; const h = { }; q = TJ.hunt(a, env, f, h); w.hunt = h.hunt; if (q) use(q, "hunt"); } } out.ms.far2 = Date.now() - t1; }
    /* 出手那幾格 */ if (!out.phys && !a.chip && prior && prior.kind === "full" && TJ.launch) { const t1 = Date.now(), l = out.launch = TJ.launch(a, env); out.ms.launch = Date.now() - t1; if (l.phys && l.phys.found) { TJ.trust(l.phys, prior, Math.max(a.H, a.W) / 1280); const p = l.phys, slow = p.vfree < 0.5 * prior.s[0] && prior.s[0] - p.vfree > 2 * p.sdV; /* 這幾格自己想要的初速連常態一半都不到：是噴起來的草皮（1221 1441 第 5 桿） */ if ((p.trust !== "none" || p.low) && Math.abs(p.azim) <= 15 && !slow) out.phys = l.phys; else l.why = "不合理"; } else if (l.ok && !l.why) l.why = "配不上";
      /* 從那幾格的方向接著往後追（TJ.launchOn）：追到了就是真的球，初速由整條決定 */ if (TJ.launchOn && !TJ.noChase && out.far) { const t2 = Date.now(); let q = null; try { q = TJ.launchOn(l, a, env, out.far); } catch (e) { l.on = String(e && e.message || e).slice(0, 80); } out.ms.on = Date.now() - t2; if (q) { const S = out.far.S || Math.max(a.H, a.W) / 1280; TJ.trust(q, prior, S); const z = TJ.zPri(q, prior); l.z3 = +z.toFixed(1); if (z <= 3 && !TJ.oddLine(q, prior)) { out.phys = q; out.odd = ""; keepOn(q); } } } }
    /* 整條線猜到的那條差一點點（只看得到五六格），可是出手那幾格也都在同一條線上：兩邊是分開找的，都對上就算 */ const wk = out.seek && out.seek.weak, lp = out.launch && out.launch.pts; if (wk && lp && lp.length >= 3 && out.launch.s >= 9 && !(out.phys && !out.phys.launch)) { const S = Math.max(a.H, a.W) / 1280, L = wk.curve; let n = 0; lp.forEach(p => { const m = L[Math.max(0, Math.min(L.length - 1, Math.round((p[0] - wk.t0) / 0.01)))]; if (Math.hypot(p[1] - m[1], p[2] - m[2]) < 3 * S + 0.03 * Math.hypot(p[1] - a.ball[0], p[2] - a.ball[1])) n++; }); out.seek.both = [n, lp.length]; if (n >= 3 && n >= 0.75 * lp.length) seekOn(wk, lp); }
    out.shk = env.shk || null; out.ms.all = Date.now() - t0; return out;
  };
  /* 一桿的第一段（畫格到擊球後 1.5 秒）：找球座上的球和它離開的那一格 → 追球、配飛行模型。a 另外要 guess（骨架推的球位）、chip、aR（站姿那一格相對擊球的秒）。
     切球：姿勢抓的擊球時間會差到 1 秒，所以畫格多帶前面 2 秒，找到球離開的時間之後，ts 整個改成以那一刻為準（shift），太早的畫格丟掉。
     回傳 { r, go（要不要接著解後面的畫格）, shift, bad } */
  TJ.shot1 = a => { TJ.tmP = {}; TJ.noHunt = !!a.noHunt; TJ.noFar2 = !!a.noFar2; TJ.nearSlow = !!a.nearSlow; TJ.slowBig = !!a.slowBig; TJ.noChase = !!a.noChase; TJ.noSeek = !!a.noSeek; TJ.noStack = !!a.noStack;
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
    const r = out.r = TJ.run(Object.assign({}, a, { ball: tf.ball, teeQ: tf.q })); r.tee = tf; r.zoom = a.zoom; r.sway = swayOf(r, ts, a.W); if (r.ms) { r.ms.fp = TJ.tmP; if (r.far && r.far.tm) r.ms.fd = r.far.tm; }
    out.go = !!(r.far && r.far.found && (r.far.t1 > ts[ts.length - 1] - 0.3 || r.far.more) && (!r.phys || r.phys.method === "far")); return out;
  };
  /* 第二段：後面的畫格解出來之後，遠的那條接著追、重新配 */
  /* 換了背景才找到的（far2）：看到的那一段太短（不到 0.04 個站姿高度）距離就定不出來，線照畫、不寫數字。2026-12-24 18:00 第 2 桿：球被頭擋住，到最高點附近才出現，只走了 0.02，三號木桿算成 98 碼；其他換背景找到的都在 0.08 以上 */
  const tooShort = (out, q) => { const h = out.far2 && out.far2.h; if (!h || !out.far2.got || !q) return; const P = (q.pts || []).filter((x, i) => !q.inl || q.inl[i]); let e = 0; P.forEach(x => { e = Math.max(e, Math.hypot(x[1] - P[0][1], x[2] - P[0][2])); }); out.far2.ext = +(e / h).toFixed(3); if (out.far2.ext < 0.04) q.trust = "none"; };
  /* 每一格鏡頭晃了多少，給畫線的時候跟著移（ui_base.js 的 ballSway）：{ c 繞哪一點轉, L: [[相對擊球的秒, 右移, 下移, 轉]] }；腳架上沒動（都不到 1.5 像素）就是 null */
  const swayOf = (r, ts, W) => { const m = r.steady ? r.steady.m : r.shk; if (!r.phys || !m || !m.size) return null; const L = []; let mx = 0; Array.from(m.keys()).sort((a, b) => a - b).forEach(i => { const d = m.get(i); if (ts[i] == null) return; mx = Math.max(mx, Math.hypot(d[0], d[1]) + Math.abs(d[2]) * 0.3 * W); L.push([+ts[i].toFixed(4), +d[0].toFixed(2), +d[1].toFixed(2), +d[2].toFixed(5)]); }); return mx < 1.5 ? null : { c: m.c, L }; };
  /* 手拿著拍的：線是照擊球前那一格的畫面算的，畫的時候跟著這一格的晃動一起移，不然線和球會差到十幾像素（1215 0834 差 17）。B：S.tjBall（pts、gnd 是畫面比例），t：影片的秒 */
  TJ.sway = (B, t) => { const K = B && B.shk, L = K && K.L; if (!L || !L.length) return B; let i = 0; while (i < L.length - 1 && L[i + 1][0] <= t + 0.004) i++; const d = L[i], cx = K.c[0], cy = K.c[1], mv = q => { const u = q.x * K.W, v = q.y * K.H; return Object.assign({}, q, { x: (u + d[1] - d[3] * (v - cy)) / K.W, y: (v + d[2] + d[3] * (u - cx)) / K.H }); }; return Object.assign({}, B, { pts: B.pts.map(mv), o: B.o ? mv(B.o) : B.o, gnd: B.gnd ? Object.assign({}, B.gnd, { hor: B.gnd.hor + d[2] / K.H, y0: B.gnd.y0 + d[2] / K.H }) : B.gnd }); };
  TJ.shot2 = (r, G, ts, W, H) => { TJ.tmP = {}; const t2 = Date.now(), z = shot2_(r, G, ts, W, H); if (z && z.ms) { z.ms.p2 = TJ.tmP; z.ms.all2 = Date.now() - t2; } /* 後面的畫格晃了多少，配線的時候量過了 */ if (z) z.sway = swayOf(z, ts, W); return z; };
  const shot2_ = (r, G, ts, W, H) => { if (!(r.far && r.far.found)) return r; if (r.steady) { const e2 = { G, ts, W, H, sky: r.sky }, m0 = r.steady.m, z = r.steady = TJ.steadyAll(e2, r.ball, 0, r.steady); if (z && m0) { z.m.forEach((d, i) => m0.set(i, d)); z.m = m0; } r.shk = r.steady ? r.steady.zero : r.shk; } const p0 = r.far.pts, q0 = r.phys, own = q0 && (q0.hunt || q0.on || q0.sk) /* 照飛行模型、從出手找到的：第一輪沒有串好的線可以重追，只從找到的點接下去 */, f = own ? TJ.addGc(r.far, G, W) : TJ.farFinish(r.far, G, ts, W, H), env = { G, ts, W, H, zoom: r.zoom, ball: r.ball, geo: r.geo, sky: r.sky, hzK: r.hz && r.hz.k, prior: r.prior, pri: r.pri, roll: r.roll, shk0: r.shk }; let q = !own && f.found && farPhys(f, env); /* 重新沿線追的反而比第一段少（第一段照曲線接到的比較多），或後面接到別的東西（收桿的桿頭：一成以上配不上、誤差大很多）：從第一段的點接著追 */ if (q0 && q0.method === "far" && !q0.launch && !(q && !q.err && q.found && q.nin >= q0.nin && q.tlast >= q0.tlast && (q.nin >= 0.9 * q.npts || q.rms <= 1.5 * q0.rms))) { const f2 = Object.assign({}, r.far, { pts: p0, more: 0 }), q2 = farPhys(f2, env); if (q2 && !q2.err && q2.found && !(q && !q.err && q.found && q.nin >= q2.nin && (q.nin >= 0.9 * q.npts || q.rms <= 1.5 * q0.rms))) { q = q2; f.pts = f2.pts; } } if (q && !q.err && q.found) { if (q0) { if (q0.hunt) q.hunt = 1; if (q0.on) q.on = 1; if (q0.sk) q.sk = 1; } TJ.trust(q, r.prior, f.S); const od = TJ.oddLine(q, r.prior); if (od) { r.odd = od; if (r.phys && !r.phys.launch) r.phys = null; r.cand = q; } else { r.phys = q; r.odd = ""; tooShort(r, q); } } if (!r.steady && env.shk) r.shk = env.shk; return r; };
});
SWING.tjMods[SWING.tjMods.length - 1]();
