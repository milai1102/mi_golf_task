/* 從畫面量鏡頭上下動了多少，補回每一刻的仰角（2026-12-25，docs/2026-12/2026-12-25_每一桿自己的地平線.md）。純計算，node 可以單獨測（tests/tiltimg_node.js）。
   給誰用：檔案裡只有「整段一個仰角中位數」的影片（v542 以前存出去的原始影片）。手拿著錄、中間暫停好幾次，每一桿的仰角差好幾度，整段一個值會差到一百多個像素。
   做法：遠處的背景（樹、球道）在畫面上下移了幾個像素＝仰角變了幾度，和拿在哪裡、站的人是誰無關；每 0.4 秒一格都對到同一張參考畫面，就有「相對的」仰角；
   整串的中位數要等於手機記的中位數，絕對值就定了。用今天 12 段驗證：照這樣算回去，手機每一桿記的值對得上（差 0.2 度以內）。
   現在錄的影片檔案裡有每 0.2 秒的值，不用這一套。 */
(() => {
  const W = 270, H = 480, Y0 = 120, Y1 = 350, RH = Y1 - Y0, Q = 4, CW = (W / Q) | 0, CH = (RH / Q) | 0, B = 22, F = ((SWING.traj && SWING.traj.FOC) || 0.71) * H;
  /* RGBA（270×480）→ 只留中間那一段的灰階 */
  const gray = d => { const g = new Uint8Array(W * RH); for (let i = 0, p = Y0 * W * 4; i < g.length; i++, p += 4) g[i] = (d[p] * 77 + d[p + 1] * 150 + d[p + 2] * 29) >> 8; return g; };
  /* 縮成四分之一、扣掉附近的平均（只留樹、草的輪廓，天空亮一點暗一點沒關係） */
  const small = g => { const s = new Float32Array(CW * CH); for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { let v = 0; for (let j = 0; j < Q; j++) for (let i = 0; i < Q; i++) v += g[(y * Q + j) * W + x * Q + i]; s[y * CW + x] = v / (Q * Q); }
    const o = new Float32Array(s.length), r = 4; for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { let v = 0, n = 0; for (let j = Math.max(0, y - r); j <= Math.min(CH - 1, y + r); j++) for (let i = Math.max(0, x - r); i <= Math.min(CW - 1, x + r); i++) { v += s[j * CW + i]; n++; } o[y * CW + x] = Math.max(-25, Math.min(25, s[y * CW + x] - v / n)); } return o; };
  const coarse = (a, b, w) => { let best = [-2, 0, 0]; const [X0, X1, Y2, Y3] = w || [-14, 14, -22, 22]; for (let dy = Y2; dy <= Y3; dy++) for (let dx = X0; dx <= X1; dx++) { let ab = 0, aa = 0, bb = 0; for (let y = Math.max(0, -dy); y < Math.min(CH, CH - dy); y++) for (let x = Math.max(0, -dx), e = Math.min(CW, CW - dx); x < e; x++) { const u = a[y * CW + x], v = b[(y + dy) * CW + x + dx]; ab += u * v; aa += u * u; bb += v * v; } const c = ab / (Math.sqrt(aa * bb) + 1e-6) * Math.min(1, (CH - Math.abs(dy)) / CH + 0.35); if (c > best[0]) best = [c, dx, dy]; } return best; };
  /* 一小塊一小塊對（相關係數），再用「平移＋旋轉＋一點點縮放」找多數一致的（人、球車、搖的樹枝自己會被排除） */
  const blocks = (a, b, f0, RX, RY) => { const P = [], n = B * B, NX = 2 * RX + 1;
    for (let y = 2; y + B < RH - 2; y += B - 4) for (let x = 2; x + B < W - 2; x += B) { let s = 0, s2 = 0; for (let j = 0; j < B; j++) for (let i = 0; i < B; i++) { const v = a[(y + j) * W + x + i]; s += v; s2 += v * v; } const va = s2 - s * s / n; if (va < n * 60) continue; const [cx, cy] = f0(x + B / 2 - W / 2, y + B / 2 + Y0 - H / 2), M = []; let bs = -2, bi = 0, bj = 0;
      for (let dy = -RY; dy <= RY; dy++) for (let dx = -RX; dx <= RX; dx++) { const yy = y + cy + dy, xx = x + cx + dx; let r = -1; if (yy >= 0 && xx >= 0 && yy + B <= RH && xx + B <= W) { let t = 0, t2 = 0, ab = 0; for (let j = 0; j < B; j++) { let p = (y + j) * W + x, q = (yy + j) * W + xx; for (let i = 0; i < B; i++) { const v = b[q++]; t += v; t2 += v * v; ab += a[p++] * v; } } const vb = t2 - t * t / n; r = vb < n * 20 ? -1 : (ab - s * t / n) / Math.sqrt(va * vb); } M.push(r); if (r > bs) { bs = r; bi = dx; bj = dy; } }
      if (bs < 0.62 || Math.abs(bi) === RX || Math.abs(bj) === RY) continue; const at = (i, j) => M[(j + RY) * NX + i + RX], sub = (l, m, h) => { const k = l - 2 * m + h; return k < -1e-6 ? Math.max(-0.5, Math.min(0.5, 0.5 * (l - h) / k)) : 0; };
      P.push([x + B / 2 - W / 2, y + B / 2 + Y0 - H / 2, cx + bi + sub(at(bi - 1, bj), bs, at(bi + 1, bj)), cy + bj + sub(at(bi, bj - 1), bs, at(bi, bj + 1))]); } return P; };
  /* 參數 [dx, dy, s, r]：u＝dx＋s·x−r·y、v＝dy＋s·y＋r·x */
  const lsq = L => { let n = 0, sx = 0, sy = 0, su = 0, sv = 0; for (const p of L) { n++; sx += p[0]; sy += p[1]; su += p[2]; sv += p[3]; } sx /= n; sy /= n; su /= n; sv /= n; let d = 1e-6, a = 0, b = 0; for (const p of L) { const x = p[0] - sx, y = p[1] - sy, u = p[2] - su, v = p[3] - sv; d += x * x + y * y; a += x * u + y * v; b += x * v - y * u; } const s = a / d, r = b / d; return [su - s * sx + r * sy, sv - s * sy - r * sx, s, r]; };
  const errOf = (m, p) => Math.hypot(m[0] + m[2] * p[0] - m[3] * p[1] - p[2], m[1] + m[2] * p[1] + m[3] * p[0] - p[3]);
  const vote = P => { if (P.length < 8) return null; let best = null, bn = 0; const er = (m, p) => { const a = m[0] + m[2] * p[0] - m[3] * p[1] - p[2], b = m[1] + m[2] * p[1] + m[3] * p[0] - p[3]; return a * a + b * b; };
    for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) { if (Math.hypot(P[i][0] - P[j][0], P[i][1] - P[j][1]) < 60) continue; const m = lsq([P[i], P[j]]); if (Math.abs(m[2]) > 0.06 || Math.abs(m[3]) > 0.12) continue; let k = 0; for (const p of P) if (er(m, p) < 1) k++; if (k > bn) { bn = k; best = m; } }
    if (!best || bn < 7 || bn < 0.3 * P.length) return null; let L = P.filter(p => errOf(best, p) < 1.2); best = lsq(L); L = P.filter(p => errOf(best, p) < 1); if (L.length < 7) return null; best = lsq(L); return { m: best, n: L.length, of: P.length }; };
  /* m0：上一格對到同一張參考畫面的結果（鏡頭 0.4 秒動不了多少，先在附近找，找到夠多塊就不用整片找） */
  const align = (A, Bb, m0) => { if (m0) { const q = vote(blocks(A.g, Bb.g, (x, y) => [Math.round(m0[0] + m0[2] * x - m0[3] * y), Math.round(m0[1] + m0[2] * y + m0[3] * x)], 3, 4)); if (q && q.n >= 18 && q.n >= 0.5 * q.of) return q; }
    const c = coarse(A.s, Bb.s); if (c[0] < 0.12) return null; return vote(blocks(A.g, Bb.g, () => [c[1] * Q, c[2] * Q], 5, 9)); };
  /* 一格一格加進來（只留參考畫面，不留每一格）：add(t, gray)；done() → { L: [[t, 在畫面中線往下挪幾個像素（270×480 的）, 轉幾度, 對得上幾塊]], all, refs }，對不起來的那一格不在 L 裡。
     對不到任何一張參考就先自成一群，之後哪一格兩群都對得上，就把兩群接起來 */
  const tracker = () => { const refs = [], out = []; let ng = 0, lastT = -9; const good = q => q.n >= 18 && q.n >= 0.5 * q.of;
    const best = (f, L) => { let h = null; for (const r of L) { const q = align(r, f, r.m); r.m = q ? q.m : null; if (q && (!h || q.n > h.q.n)) h = { r, q }; if (h && good(h.q)) break; } return h; }, at = h => [h.r.y + h.q.m[1], h.r.rot + h.q.m[3] * 180 / Math.PI];
    return { want: t => t - lastT >= 0.39,
      add: (t, g) => { lastT = t; const f = { t, g, s: small(g) }, ord = refs.slice().sort((a, b) => b.use - a.use); let h = best(f, ord.slice(0, 8)) || best(f, ord.slice(8));
        if (!h) { refs.push(Object.assign(f, { y: 0, rot: 0, k: ng++, use: t, m: null })); out.push([t, 0, 0, 0, ng - 1]); return; }
        h.r.use = t; const [y, rot] = at(h), k = h.r.k; const oth = ord.filter(r => r.k !== k).slice(0, 4), h2 = oth.length ? best(f, oth) : null; if (h2 && good(h2.q)) { const [y2, o2] = at(h2), k2 = h2.r.k; refs.forEach(r => { if (r.k === k2) { r.y += y - y2; r.rot += rot - o2; r.k = k; } }); out.forEach(o => { if (o[4] === k2) { o[1] += y - y2; o[2] += rot - o2; o[4] = k; } }); }
        out.push([t, y, rot, h.q.n, k]); if ((h.q.n < 18 || h.q.n < 0.45 * h.q.of) && refs.length < 24) refs.push(Object.assign(f, { y, rot, k, use: t, m: null })); },
      done: () => { if (!out.length) return { L: [], all: 0, refs: 0 }; const cnt = {}; out.forEach(o => (cnt[o[4]] = (cnt[o[4]] || 0) + 1)); const k = +Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a])[0]; return { L: out.filter(o => o[4] === k).map(o => [+o[0].toFixed(2), +o[1].toFixed(2), +o[2].toFixed(2), o[3]]), all: out.length, refs: refs.length }; } }; };
  const track = fr => { const T = tracker(); fr.forEach(f => T.add(f.t, f.g)); return T.done(); };
  const med = L => { const v = L.slice().sort((a, b) => a - b); return v.length ? (v[(v.length - 1) >> 1] + v[v.length >> 1]) / 2 : 0; }, deg = r => r * 180 / Math.PI, rad = d => d * Math.PI / 180;
  /* 手機當初記的是「每秒一筆、前 5 秒的中位數」：照同樣的方法算一次，整串的中位數要等於手機的中位數。
     按「繼續」之後頭兩三筆還混著暫停時手機放低的角度（中位數被拉低），手機記的標準差比畫面量到的大多少，就知道混了幾成（放低時差大約 12 度）：比中位數高一點的那個百分位才是真的中位數。
     回傳補好 ser 的傾角（v 2），不能信就回 null 和原因 */
  const solve = (R, tilt, zoom) => { const f = F * (zoom && zoom < 1 ? 0.7 : 1), L = R.L; if (!tilt || tilt.pitch == null) return { why: "沒有整段的仰角" }; if (L.length < 6 || L.length < 0.7 * R.all) return { why: "背景對不起來", n: L.length, all: R.all };
    const T1 = L[L.length - 1][0], sim = Pp => { const S = []; for (let x = 0; x <= T1; x += 1) { const w = L.map((q, i) => [q[0], Pp[i]]).filter(q => q[0] <= x + 0.01 && q[0] > x - 5).map(q => q[1]); if (w.length) S.push(med(w)); } return S; }, ang = h => L.map(q => deg(Math.atan((h + q[1]) / f))), qt = (S, p) => { const v = S.slice().sort((a, b) => a - b), x = p * (v.length - 1), i = Math.floor(x); return v[i] + (v[Math.min(v.length - 1, i + 1)] - v[i]) * (x - i); }, sdOf = S => { const m = S.reduce((a, v) => a + v, 0) / S.length; return Math.sqrt(S.reduce((a, v) => a + (v - m) * (v - m), 0) / S.length); };
    let h = f * Math.tan(rad(tilt.pitch)) - med(L.map(q => q[1])); const sd = sdOf(sim(ang(h))), mix = Math.max(0, Math.min(0.15, ((tilt.sd || 0) ** 2 - sd * sd) / 144)), pc = Math.max(0.3, (0.5 - mix) / (1 - mix));
    for (let i = 0; i < 4; i++) h += f * (Math.tan(rad(tilt.pitch)) - Math.tan(rad(qt(sim(ang(h)), pc)))); const P = ang(h), r0 = med(L.map(q => q[2]));
    return { tilt: Object.assign({}, tilt, { v: 2, img: 1, ser: L.map((q, i) => [q[0], +P[i].toFixed(1), +((tilt.roll || 0) - (q[2] - r0)).toFixed(1)]) }), sd: +sd.toFixed(2), mix: +mix.toFixed(3), n: L.length, all: R.all, refs: R.refs }; };
  SWING.tiltImg = { gray, tracker, track, solve, align, small, W, H };
})();
