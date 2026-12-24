/* 軌跡：先猜整條線、再看畫面（2026-12-24 夜，docs/2026-12/2026-12-24_先猜線再找球.md）。全揮桿，前面的做法沒有線、或只靠球桿常態時才算。
   前面的做法都是「先在每一格挑夠亮的點，再串起來」：球淡（傍晚的天空、遠方的山）、被頭擋住一段、只看得到七八格時，每一格自己都不夠亮，門檻放低又滿地都是雜點，串不起來。
   這裡反過來：每一種可能的飛法（初速、起飛角、方向、側旋）都先算好整條線，把三十幾格沿著那條線的證據加起來——一格一格都不明顯的球，二十格合起來就很明顯。
   1. seekMaps：每一格每個位置「這一格才有的一小點」有多明顯（和前後的格子比、扣掉大片的變化、除以附近的雜訊）
   2. seekScore：換成「有多不尋常」——附近常常這麼亮的（樹、草）、同一點別的時間也這麼亮的（會閃的樹枝）不算什麼
   3. seekGrid：三十幾萬條線各加總一次（查表，很快）
   4. 最好的幾條沿線把真的點找出來、配飛行模型，收緊再找，直到點和線差不到一個像素
   5. 對照組：同一條線往旁邊挪八個方向、同一個地方換別的時間，也有幾成的格子「剛好有點」。真的球那條要明顯比對照組多才算 */
(SWING.tjMods = SWING.tjMods || []).push(function () {
  /* t0、t1 看離開後幾秒到幾秒；base、cap、hid、lead 一格的分數怎麼算（減掉的底、上限、被人擋住、開頭還沒看到）；az、th、v、side 試的方向（度）、起飛角（度）、初速（幾個標準差）、側旋；top 最多細看幾條、min 低於幾分不看；
     過關：R 點離線幾個像素（S 的倍數；手持的扶正過，還會差一點，用 Rs）、len 走多遠（站姿高度；頭擋到很晚才出來的走得少，short＝[走多遠, 離線幾個像素, llr]）、from 最晚幾秒要出現、z 離常態幾個標準差、llr 比對照組多多少（對數機率）；llr2 出手那幾格也在線上時可以低一點；ok 這麼好就不用再看別條 */
  const TJ = SWING.traj, SK = TJ.SK = { t0: 0.1, t1: 1.3, cap: 5, base: 1.6, hid: -0.3, lead: 0.4, az: [-17, 13, 0.25], th: [4, 34, 0.4], v: [-2, -1.3, -0.65, 0, 0.65, 1.3, 2], side: [-0.35, 0, 0.35, 0.7, 1.05], top: 8, min: 14, R: 0.7, Rs: 0.8, len: 0.08, short: [0.045, 0.55, 25], from: 0.5, z: 3.7, llr: 20, llr2: 7, ok: [35, 0.5] };
  const D = Math.PI / 180;
  /* 方框平均（半徑 r，邊界取最邊上那一點） */
  const boxf = (src, w, h, r, dst, tmp) => { const n = 2 * r + 1; for (let y = 0; y < h; y++) { const o = y * w; let s = 0; for (let i = -r; i <= r; i++) s += src[o + Math.min(w - 1, Math.max(0, i))]; for (let x = 0; x < w; x++) { tmp[o + x] = s / n; s += src[o + (x + r + 1 < w ? x + r + 1 : w - 1)] - src[o + (x - r > 0 ? x - r : 0)]; } } const c = new Float32Array(w); for (let i = -r; i <= r; i++) { const o = Math.min(h - 1, Math.max(0, i)) * w; for (let x = 0; x < w; x++) c[x] += tmp[o + x]; } for (let y = 0; y < h; y++) { const o = y * w, oa = Math.min(h - 1, y + r + 1) * w, ob = Math.max(0, y - r) * w; for (let x = 0; x < w; x++) { dst[o + x] = c[x] / n; c[x] += tmp[oa + x] - tmp[ob + x]; } } return dst; };
  /* 五點的小模糊 */
  const g5 = (src, w, h, a, b, c, dst, tmp) => { for (let y = 0; y < h; y++) { const o = y * w; for (let x = 2, p = o + 2; x < w - 2; x++, p++) tmp[p] = a * src[p] + b * (src[p - 1] + src[p + 1]) + c * (src[p - 2] + src[p + 2]); tmp[o] = tmp[o + 1] = tmp[o + 2]; tmp[o + w - 1] = tmp[o + w - 2] = tmp[o + w - 3]; } const w2 = 2 * w; for (let p = w2, e = w * (h - 2); p < e; p++) dst[p] = a * tmp[p] + b * (tmp[p - w] + tmp[p + w]) + c * (tmp[p - w2] + tmp[p + w2]); for (let x = 0; x < w; x++) { dst[x] = dst[w + x] = dst[w2 + x]; const l = (h - 3) * w + x; dst[l + w] = dst[l + w2] = dst[l]; } return dst; };
  /* 和另外四格的中間值差多少 */
  const dif4 = (f, A, B, C, E, W, x0, y0, w, h, d) => { for (let y = 0, o = 0; y < h; y++) for (let x = 0, p = (y + y0) * W + x0; x < w; x++, p++, o++) { const a = A[p], b = B[p], c = C[p], e = E[p]; let lo = a < b ? a : b, hi = a < b ? b : a; const l2 = c < e ? c : e, h2 = c < e ? e : c; if (l2 < lo) lo = l2; if (h2 > hi) hi = h2; d[o] = f[p] - (a + b + c + e - lo - hi) / 2; } };
  /* G、ts、K（要哪幾格）、box（整張畫面的 [x0, y0, x1, y1]）。回傳每一格 2 像素一點的圖：雜訊的幾倍 × ZQ（最多 254），255＝被一大片在動的東西（人、球桿）蓋住。
     存成一個位元組（四十幾格一共 8 MB 左右）：手機的記憶體吃緊，查起來也比較快 */
  const ZQ = 12, HID = 255;
  TJ.seekMaps = (G, ts, W, K, box, S) => {
    const [x0, y0, x1, y1] = box, w = x1 - x0, h = y1 - y0, n = w * h, d = new Float32Array(n), t = new Float32Array(n), a = new Float32Array(n), b = new Float32Array(n), z = new Float32Array(n), last = G.length - 1, cl = i => Math.max(0, Math.min(last, i)), sg = 0.65 * S, e1 = Math.exp(-1 / (2 * sg * sg)), e2 = Math.exp(-4 / (2 * sg * sg)), et = 1 + 2 * e1 + 2 * e2, r3 = Math.round(3 * S), rn = Math.round(10 * S), gw = w >> 1, gh = h >> 1, g4 = (w >> 2) + 1, M = [];
    for (const k of K) {
      let hid = null; z.fill(0); /* 前後第 2、5 格；0.35 秒以後球在畫面上變慢，另外比第 7、12 格（不然把球自己減掉） */
      for (const R of ts[k] > 0.35 ? [[-5, -2, 2, 5], [-12, -7, 7, 12]] : [[-5, -2, 2, 5]]) { const q = R.map(i => G[cl(k + i)]); dif4(G[k], q[0], q[1], q[2], q[3], W, x0, y0, w, h, d); if (!hid) hid = TJ.bigGrid(d, w, h, 12, 250 * S * S); g5(d, w, h, 1 / et, e1 / et, e2 / et, a, t); boxf(d, w, h, r3, b, t); for (let i = 0; i < n; i++) { let v = a[i] - b[i]; if (v < 0) v = -v; if (v > z[i]) z[i] = v; } }
      boxf(z, w, h, rn, b, t); const o = new Uint8Array(gw * gh); for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) { const p = 2 * y * w + 2 * x, q = y * gw + x; if (hid[(y >> 1) * g4 + (x >> 1)]) { o[q] = HID; continue; } let m = z[p]; if (z[p + 1] > m) m = z[p + 1]; if (z[p + w] > m) m = z[p + w]; if (z[p + w + 1] > m) m = z[p + w + 1]; m = ZQ * m / (1.25 * b[p] + 0.35); o[q] = m > 254 ? 254 : m; }
      M.push(o);
    }
    return { M, x0, y0, gw, gh };
  };
  /* 每一點換成 R 像素內最大的（被蓋住的不算、也不往外傳） */
  const maxf = (a, gw, gh, r, tmp) => { const o = new Uint8Array(a.length); for (let y = 0; y < gh; y++) { const s = y * gw; for (let x = 0; x < gw; x++) { let v = a[s + x]; if (v !== HID) for (let q = x > r ? x - r : 0, e = x + r < gw ? x + r : gw - 1; q <= e; q++) { const u = a[s + q]; if (u > v && u !== HID) v = u; } tmp[s + x] = v; } } for (let y = 0; y < gh; y++) { const s = y * gw, q0 = y > r ? y - r : 0, q1 = y + r < gh ? y + r : gh - 1; for (let x = 0; x < gw; x++) { let v = tmp[s + x]; if (v !== HID) for (let q = q0; q <= q1; q++) { const u = tmp[q * gw + x]; if (u > v && u !== HID) v = u; } o[s + x] = v; } } return o; };
  /* 一格的分數＝−ln（附近所有的格子裡，這麼明顯的有幾成），同一點隔 10 格以上也常常這麼明顯的打折。R：線可以偏幾個像素；use：要哪幾張。回傳的也是一個位元組：(分數＋base)×SQ，HID＝被蓋住 */
  const SQ = 50;
  TJ.seekScore = (E, R, use) => {
    const { M, gw, gh } = E, tmp = new Uint8Array(gw * gh), F = M.map((a, i) => { M[i] = null; return maxf(a, gw, gh, Math.max(1, Math.round(R / 2)), tmp); }), nF = F.length, nb = 64, bin = v => { const b = v >> 1; return b < nb ? b : nb - 1; };
    const cs = 8, cw = Math.ceil(gw / cs), ch = Math.ceil(gh / cs), H = new Float32Array(cw * ch * nb), Hg = new Float64Array(nb); F.forEach(c => { for (let y = 1; y < gh; y += 2) for (let x = 1; x < gw; x += 2) { const v = c[y * gw + x]; if (v !== HID) { const b = bin(v); H[((y / cs | 0) * cw + (x / cs | 0)) * nb + b]++; Hg[b]++; } } });
    const L = new Float32Array(cw * ch * nb), Tg = new Float64Array(nb); let ng = 0; for (let b = nb - 1; b >= 0; b--) Tg[b] = ng += Hg[b]; for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) { const tl = new Float64Array(nb); let N = 0; for (let b = nb - 1; b >= 0; b--) { for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const yy = y + dy, xx = x + dx; if (yy >= 0 && xx >= 0 && yy < ch && xx < cw) N += H[(yy * cw + xx) * nb + b]; } tl[b] = N; } for (let b = 0; b < nb; b++) L[(y * cw + x) * nb + b] = -Math.log((tl[b] + 100 * Tg[b] / Math.max(1, ng) + 0.3) / (N + 100)); }
    return use.map(k => { const c = F[k], o = new Uint8Array(gw * gh); for (let y = 0; y < gh; y++) { const cy = (y / cs | 0) * cw; for (let x = 0; x < gw; x++) { const p = y * gw + x, v = c[p]; if (v === HID) { o[p] = HID; continue; } let l = L[(cy + (x / cs | 0)) * nb + bin(v)]; if (l > 1.2) { let hot = 0, N = 0; const v9 = 0.9 * v; for (let j = 0; j < nF; j++) if (j < k - 10 || j > k + 10) { const u = F[j][p]; if (u !== HID) { N++; if (u >= v9) hot++; } } if (N > 5) { const q = 1 - Math.log((hot + 0.3) / (N + 0.3)); if (q < l) l = q; } } o[p] = (l > SK.cap ? SK.cap : l > 0 ? l : 0) * SQ; } } return o; });
  };
  /* 每一種飛法在每一格的位置查分數加起來（從看得到的那一格加到最好的那一格）。tt：每一格離開後幾秒。回傳每個方向、起飛角附近最好的一條，照分數排 */
  TJ.seekGrid = (E, Q, tt, C, pr, lv) => {
    const { x0, y0, gw, gh } = E, n = tt.length, rg = ([a, b, s]) => { const o = []; for (let v = a; v <= b + 1e-9; v += s) o.push(v * D); return o; }, AZ = rg(SK.az), TH = rg(SK.th), best = new Map(), P = new Float64Array(3 * n), sl = pr.sl || 0;
    for (const side of SK.side) for (const u of SK.v) { const s = pr.s[0] + u * (u < 0 && pr.lo || pr.s[1]); if (s < 12) continue; for (const th of TH) { const zt = (th - pr.th[0] * D - sl * (s - pr.s[0])) / (pr.th[1] * D); if (Math.abs(zt) > 3) continue; const q = TJ.sim(s, th, 0, pr.kl || 0.0045, tt[n - 1] + 0.05, false, side); for (let k = 0; k < n; k++) { const v = tt[k] / 0.01, i = Math.min(q.n - 2, Math.floor(v)), z = v - i; P[3 * k] = q.X[i] + (q.X[i + 1] - q.X[i]) * z; P[3 * k + 1] = q.Y[i] + (q.Y[i + 1] - q.Y[i]) * z; P[3 * k + 2] = q.Z[i] + (q.Z[i + 1] - q.Z[i]) * z; }
      for (const az of AZ) { const ca = Math.cos(az), sa = Math.sin(az); let cur = 0, b = 0, i0 = 0, j0 = 0, j1 = 0, lead = 0; for (let k = 0; k < n; k++) { const X = P[3 * k], Z = P[3 * k + 2], z = C.Z0 + Z * ca - X * sa, w = lv.back(C.cx + C.f * (C.X0 + X * ca + Z * sa) / z, C.yh - C.f * (P[3 * k + 1] - C.camH) / z), x = (w[0] - x0) >> 1, y = (w[1] - y0) >> 1, b8 = x >= 0 && y >= 0 && x < gw && y < gh ? Q[k][y * gw + x] : 30; if (cur <= -lead) { cur = -lead; i0 = k; } if (b8 !== HID) { lead += SK.lead; cur += b8 / SQ - SK.base; } else cur += SK.hid; if (cur > b) { b = cur; j0 = i0; j1 = k; } }
        const sc = b - 0.25 * (u * u + zt * zt + (az / D / 8) ** 2 + (side / 0.5) ** 2), key = Math.round(az / D) * 100 + Math.round(th / D / 1.5), o = best.get(key); if (!o || sc > o.sc) best.set(key, { sc, s, th, az, side, j0, j1 }); } } }
    return Array.from(best.values()).sort((a, b) => b.sc - a.sc);
  };
  /* 整套：回傳 { got（過關的那條，配好的飛行模型）, weak（差一點、要出手那幾格也在線上才算的）, c（看過的幾條，除錯用） } */
  TJ.seek = (a, env, out) => {
    const r = out.seek = { c: [], ms: 0 }, ge = env.geo, pr = env.prior, G = env.G, ts = env.ts, S = Math.max(a.W, a.H) / 1280, h = a.h, t00 = Date.now(); if (!ge || !pr || pr.kind !== "full" || !h) return r;
    const t0 = ge.t0[0], tee = ge.c || a.ball, g = { h, pxm: h / 1.55 }, { C, lv } = TJ.camLv(a, env, g, tee, ge.ks[0]), sh = TJ.shkOf(env), n = G.length, K = [], all = []; for (let i = 6; i < n - 3; i++) { const t = ts[i] - t0; if (t >= SK.t0 && t <= SK.t1) K.push(i); if (t >= SK.t0 || (t < -0.08 && !(i & 1))) all.push(i); } if (K.length < 8) return r;
    const box = [tee[0] - 0.65 * h, tee[1] - 1.35 * h, tee[0] + 0.45 * h, tee[1] - 0.25 * h].map((v, i) => Math.floor(Math.min(i & 1 ? a.H : a.W, Math.max(0, v)))); if (box[2] - box[0] < 80 || box[3] - box[1] < 80) return r;
    const E = TJ.seekMaps(G, ts, a.W, all, box, S), Q = TJ.seekScore(E, 3, K.map(k => all.indexOf(k))), B = TJ.seekGrid(E, Q, K.map(k => ts[k] - t0), C, pr, lv), kl = pr.kl || 0.0045; r.map = Date.now() - t00;
    const at = (L, t, tz) => { const u = (t - tz) / 0.01, i = Math.floor(u); if (i < 0 || i >= L.length - 1) return null; const w = u - i; return [L[i][1] + (L[i + 1][1] - L[i][1]) * w, L[i][2] + (L[i + 1][2] - L[i][2]) * w]; }, on = L => K.map(k => at(L.curve, ts[k], L.t0));
    /* 線上每一格附近的那一點（背景試四種：前後近的、遠的、只比後面、只比前面——人剛走開、剛走過來的地方） */
    const REF = [[-5, -2, 2, 5], [-12, -7, 7, 12], [3, 6, 9, 12], [-12, -9, -6, -3]], pick = (P, R) => { const o = []; K.forEach((k, i) => { if (!P[i]) return; const p = TJ.shaken(sh, k, P[i][0], P[i][1]); let e = null; for (const L of REF) { const z = TJ.spot(G, a.W, a.H, k, p[0], p[1], R, L.map(v => Math.max(-k, Math.min(n - 1 - k, v))), S / 1.5, 3.2); if (z && (!e || z[2] > e[2])) e = z; } if (e) o.push([ts[k], e[0], e[1], e[2], 4, i]); }); return o; }, seen = [], /* 配好的點（扣掉晃動的）換回畫面上的位置 */ raw = p => [p[0]].concat(TJ.shaken(sh, ts.findIndex(t => Math.abs(t - p[0]) < 1e-4), p[1], p[2]), [9, 4]);
    const fit = pts => TJ.physOf("far", { pts, g, S, sure: 1, tee }, env);
    let nS = 0; for (const b of B) { if (nS >= SK.top || b.sc < SK.min) break; const q0 = TJ.sim(b.s, b.th, b.az, kl, SK.t1 + 0.1, false, b.side), L0 = []; for (let i = 0; i < q0.n; i++) { const z = C.Z0 + q0.Z[i]; L0.push([q0.T[i], ...lv.back(C.cx + C.f * (C.X0 + q0.X[i]) / z, C.yh - C.f * (q0.Y[i] - C.camH) / z)]); } const P = K.map(k => at(L0, ts[k], t0)), m = [b.j0, (b.j0 + b.j1) >> 1, b.j1], dup = (A, tol) => seen.some(v => m.every(i => A[i] && v[i] && Math.hypot(A[i][0] - v[i][0], A[i][1] - v[i][1]) < tol * S)); if (dup(P, 12)) continue; seen.push(P); nS++;
      let Pc = P, pts = pick(P.map((p, i) => (i >= b.j0 - 1 && i <= b.j1 + 1 ? p : null)), 7), q = null; for (let it = 0; it < 4 && pts.length >= 5; it++) { const z = fit(pts); if (!z || z.err) break; q = z; if (it && q.rms > 2 * S) break; Pc = on(q); pts = pick(Pc, it ? 2.5 : 4); } if (!q) continue; seen.pop(); if (dup(Pc, 2)) continue; seen.push(P, Pc);
      let w = null, llr = 0, len = 0, R = 0; for (let cut = 0; cut < 2; cut++) {
        const I = q.pts.filter((p, i) => q.inl[i]); if (I.length < 5) { w = null; break; } const f0 = I[0][0], live = K.map(k => ts[k] >= f0 - 1e-4 && ts[k] <= I[I.length - 1][0] + 1e-4), nf = live.filter(Boolean).length; len = I.reduce((s, p, i) => s + (i ? Math.hypot(p[1] - I[i - 1][1], p[2] - I[i - 1][2]) : 0), 0) / h; R = q.rms / S;  w = [Math.round(b.sc), q.nin, nf, +R.toFixed(2), +len.toFixed(2), +(f0 - t0).toFixed(2)];
        if (R > (a.steady ? SK.Rs : SK.R) || len < SK.short[0] || f0 - t0 > SK.from || TJ.zPri(q, pr) > SK.z) { r.c.push(w); w = null; break; }
        /* 對照組：每一格各算「旁邊有幾成剛好有點」 */ const Pq = on(q), hit = new Float32Array(K.length), tot = new Float32Array(K.length), cnt = L => { L.forEach((p, i) => { if (p) tot[i]++; }); pick(L, 2.5).forEach(p => { hit[p[5]]++; }); }; for (let u = 0; u < 8; u++) { const an = (u + 0.5) * Math.PI / 4, rr = (u & 1 ? 12 : 18) * S; cnt(Pq.map((p, i) => (p && live[i] ? [p[0] + rr * Math.cos(an), p[1] + rr * Math.sin(an)] : null))); }
        const rate = (i0, i1) => { let c = 0, m = 0; for (let i = i0; i <= i1; i++) { c += hit[i]; m += tot[i]; } return (c + 0.5) / (m + 1); }, sc = (n, m, pc) => { const c = Math.min(0.75, Math.max(pc, 0.03)); return n * Math.log(0.75 / c) + (m - n) * Math.log(0.25 / (1 - c)); };
        /* 斷了五格以上之後又接到的那一段：連中間沒看到的一起算，不比那附近的雜點多就是接到別的東西（樹幹的邊），切掉重配（1215 0821） */ const at_ = I.map(p => K.findIndex(k => Math.abs(ts[k] - p[0]) < 1e-4)); let j = I.length - 1; while (j > 0 && I[j][0] - I[j - 1][0] < 0.18) j--; if (!cut && j >= 5 && sc(I.length - j, at_[I.length - 1] - at_[j - 1], rate(at_[j], at_[I.length - 1])) < 6) { const z = fit(I.slice(0, j).map(raw)); if (z && !z.err) { q = z; continue; } }
        /* 同一個地方換別的時間 */ let c = 0, m = 0; [9, 14, 19].forEach(d => { const v = K.map((k, i) => { const j = (i + d) % K.length; return live[j] ? Pq[j] : null; }); m += v.filter(Boolean).length; c += pick(v, 2.5).length; }); llr = sc(q.nin, nf, Math.max(rate(0, K.length - 1), (c + 0.5) / (m + 1))); w.push(Math.round(llr)); r.c.push(w); break; }
      if (!w) continue; q.llr = llr; q.len = len;
      if (len < SK.len && !(R <= SK.short[1] && llr >= SK.short[2])) continue; if (llr >= SK.llr) { const o = r.got; if (!o || (Math.abs(llr - o.llr) < 8 ? q.tlast > o.tlast : llr > o.llr)) r.got = q; if (llr >= SK.ok[0] && R <= SK.ok[1]) break; } else if (llr >= SK.llr2 && (!r.weak || llr > r.weak.llr)) r.weak = q; }
    r.ms = Date.now() - t00; return r;
  };
});
SWING.tjMods[SWING.tjMods.length - 1]();
