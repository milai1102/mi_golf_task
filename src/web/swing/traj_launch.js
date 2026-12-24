/* 軌跡：出手的那幾格（2026-12-22，docs/2026-12/2026-12-22_今天沒有軌跡的桿.md）。只在全揮桿、原本的做法（遠的小點）沒有線時才算。
   一號木、球道木打往人那一側時，球離開球座後只看得到 4–8 格就被頭、身體擋住，每一格是一條 20–70 像素的淡淡的拖影，一個點一個點看都不夠亮。
   知道球座在哪裡、哪一格離開，就只剩下「往哪個方向、多快、多久變小」：從球座往每個方向拉一條射線，把拖影那一段的亮度沿線平均（幾十個像素一起看才明顯），
   位置要照透視走：r(τ)＝R·cτ／(1＋cτ)（往遠處飛的球：一開始快、越來越慢，R＝消失點），每一格都要在。 */
(SWING.tjMods = SWING.tjMods || []).push(function () {
  /* tMax 看到離開後幾秒；phi、dphi 方向（度）；dr 射線每幾像素一點；tLo 球離開的時間往前試幾格；zMin 一格要多明顯（倍雜訊），zC 粗找時的；gap 一格走不到幾像素就停；per 每個方向留幾條；nMin、sMin 過關要幾格、總分幾分 */
  const TJ = SWING.traj, LC = TJ.LC = { tMax: 0.3, phi: 40, dphi: 0.25, dr: 2, tLo: -2.5, zMin: 2.5, gap: 6, per: 4, zC: 1.3, nMin: 4, sMin: 20 };
  const med = a => { const b = Float32Array.from(a).sort(), n = b.length; return n ? (n & 1 ? b[n >> 1] : (b[(n >> 1) - 1] + b[n >> 1]) / 2) : 0; };
  const med4 = (a, b, c, d) => { const lo = Math.min(a, b, c, d), hi = Math.max(a, b, c, d); return (a + b + c + d - lo - hi) / 2; };
  /* 在動的一大塊（人、球桿）：4 像素一格數有幾個點在動，連成一片、夠大的，往外留 2 格 */
  const bigMask = (dif, w, h, x0, y0, S) => {
    const gw = (w >> 2) + 1, gh = (h >> 2) + 1, cnt = new Uint8Array(gw * gh); for (let y = 0; y < h; y++) { const o = y * w, g = (y >> 2) * gw; for (let x = 0; x < w; x++) { const d = dif[o + x]; if (d > 14 || d < -14) cnt[g + (x >> 2)]++; } }
    const seen = new Uint8Array(gw * gh), out = new Uint8Array(gw * gh), st = []; for (let q0 = 0; q0 < cnt.length; q0++) { if (cnt[q0] < 3 || seen[q0]) continue; const mem = []; let tot = 0; st.push(q0); seen[q0] = 1; while (st.length) { const q = st.pop(), gy = (q / gw) | 0, gx = q - gy * gw; mem.push(q); tot += cnt[q]; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const yy = gy + dy, xx = gx + dx; if (yy < 0 || xx < 0 || yy >= gh || xx >= gw) continue; const r = yy * gw + xx; if (cnt[r] >= 3 && !seen[r]) { seen[r] = 1; st.push(r); } } } if (tot > 400 * S * S) for (const q of mem) { const gy = (q / gw) | 0, gx = q - gy * gw; for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const yy = gy + dy, xx = gx + dx; if (yy >= 0 && xx >= 0 && yy < gh && xx < gw) out[yy * gw + xx] = 1; } } }
    return (x, y) => { const xx = (x - x0) >> 2, yy = (y - y0) >> 2; return xx < 0 || yy < 0 || xx >= gw || yy >= gh ? 1 : out[yy * gw + xx]; };
  };
  /* 軀幹和腿的裡面（時間最近的那一格骨架）：衣服的條紋、皺摺在動，裡面一塊一塊的細線會被當成拖影；球不會出現在身體前面，整塊不看。頭、手臂不算（球常常貼著頭飛出去，那邊靠「在動的一大塊」擋） */
  const torso = (pose, t, h) => {
    let L = null, bd = 0.3; (pose || []).forEach(q => { const d = Math.abs(q.t - t); if (d < bd) { bd = d; L = q.lm; } }); if (!L) return () => false; const ok = i => L[i] && L[i][2] >= 0.3, T = [11, 12, 24, 23], seg = [[23, 25, 0.05], [25, 27, 0.04], [24, 26, 0.05], [26, 28, 0.04], [11, 12, 0.05], [12, 24, 0.045], [11, 23, 0.045], [23, 24, 0.06]].filter(v => ok(v[0]) && ok(v[1])).map(v => [L[v[0]], L[v[1]], v[2] * h]), poly = T.every(ok) ? T.map(i => L[i]) : null; let bx0 = 1e9, bx1 = -1e9, by0 = 1e9, by1 = -1e9; seg.forEach(v => [v[0], v[1]].forEach(q => { bx0 = Math.min(bx0, q[0]); bx1 = Math.max(bx1, q[0]); by0 = Math.min(by0, q[1]); by1 = Math.max(by1, q[1]); })); const pd = 0.06 * h;
    return (x, y) => { if (x < bx0 - pd || x > bx1 + pd || y < by0 - pd || y > by1 + pd) return false; if (poly) { let inn = false; for (let i = 0, j = 3; i < 4; j = i++) { const a = poly[i], b = poly[j]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) inn = !inn; } if (inn) return true; } for (const [a, b, R] of seg) { const dx = b[0] - a[0], dy = b[1] - a[1], u = Math.min(1, Math.max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / Math.max(dx * dx + dy * dy, 1e-6))); const ex = x - a[0] - u * dx, ey = y - a[1] - u * dy; if (ex * ex + ey * ey < R * R) return true; } return false; };
  };
  TJ.launchMap = (G, ts, W, H, ball, h, i0, pose) => {
    const K = [], tDep = ts[i0]; for (let i = Math.max(4, i0 - 2); i < G.length - 3; i++) { if (ts[i] > tDep + LC.tMax) break; K.push(i); }
    const nP = Math.round(2 * LC.phi / LC.dphi) + 1, r0 = 0.06 * h, nR = Math.floor((1.4 * h - r0) / LC.dr), M = [], S = Math.max(W, H) / 1280, wS = 5 * S, x0 = Math.max(0, Math.floor(ball[0] - h)), x1 = Math.min(W, Math.ceil(ball[0] + h)), y0 = Math.max(0, Math.floor(ball[1] - 1.45 * h)), y1 = Math.min(H, Math.ceil(ball[1])), w = x1 - x0, dif = new Float32Array(w * (y1 - y0));
    for (const i of K) {
      const f = G[i], A = G[i - 3], B = G[i - 2], C = G[i + 2], D = G[i + 3]; for (let y = y0, k = 0; y < y1; y++) for (let x = x0, p = y * W + x0; x < x1; x++, p++, k++) { let a = A[p], b = B[p], c = C[p], d = D[p], lo = a < b ? a : b, hi = a < b ? b : a; if (c < lo) lo = c; if (c > hi) hi = c; if (d < lo) lo = d; if (d > hi) hi = d; dif[k] = f[p] - (a + b + c + d - lo - hi) / 2; }
      const L = new Float32Array(nP * nR), X = new Uint8Array(nP * nR), big = bigMask(dif, w, y1 - y0, x0, y0, S), body = torso(pose, ts[i], h), val = (x, y) => { const xi = x | 0, yi = y | 0; return xi < x0 || yi < y0 || xi >= x1 || yi >= y1 ? 0 : dif[(yi - y0) * w + xi - x0]; };
      for (let a = 0; a < nP; a++) { const ph = (-LC.phi + a * LC.dphi) * Math.PI / 180, ux = Math.sin(ph), uy = -Math.cos(ph), px = -uy, py = ux; for (let k = 0; k < nR; k++) { const r = r0 + k * LC.dr, x = ball[0] + ux * r + 0.5, y = ball[1] + uy * r + 0.5; if (big(x, y) || body(x, y)) { X[a * nR + k] = 1; continue; } const c = (val(x, y) + val(x + px * 1.3, y + py * 1.3) + val(x - px * 1.3, y - py * 1.3)) / 3, s1 = (val(x + px * wS, y + py * wS) + val(x + px * (wS + 2), y + py * (wS + 2))) / 2, s2 = (val(x - px * wS, y - py * wS) + val(x - px * (wS + 2), y - py * (wS + 2))) / 2; const v = c > 0 ? Math.max(0, c - Math.max(s1, s2, 0)) : Math.min(0, c - Math.min(s1, s2, 0)); L[a * nR + k] = Math.max(-30, Math.min(30, v)); } }
      M.push({ i, t: ts[i], L, X });
    }
    return { K, M, nP, nR, r0 };
  };
  TJ.launchFind = (mp, i0, ts, h) => {
    const { M, nP, nR, r0 } = mp, n1 = nR + 1, fd = med(ts.slice(1).map((t, i) => t - ts[i])), cumOf = A => { const c = new Float32Array(nP * n1); for (let a = 0; a < nP; a++) { let s = 0; const o = a * nR, q = a * n1; for (let k = 0; k < nR; k++) { c[q + k] = s; s += A[o + k]; } c[q + nR] = s; } return c; };
    /* 球座的位置差幾個像素、球稍微往旁邊彎，方向就會跟著距離飄半度：先用左右 0.5° 內最亮的找（粗），最好的幾條再一格一格用原本的量（細） */
    const fat = M.map(m => { const o = new Float32Array(nP * nR); for (let a = 0; a < nP; a++) for (let k = 0; k < nR; k++) { let v = 0; for (let d = -2; d <= 2; d++) { const b = a + d; if (b < 0 || b >= nP) continue; const x = m.L[b * nR + k]; if (Math.abs(x) > Math.abs(v)) v = x; } o[a * nR + k] = v; } return o; });
    const cL = M.map(m => cumOf(m.L)), cF = fat.map(cumOf), cX = M.map(m => cumOf(m.X));
    /* 每一格、每個距離的雜訊：各個方向（不含人和球桿）的絕對值的中位數 */
    const nzOf = As => M.map((m, j) => { const o = new Float32Array(nR), A = As[j]; for (let k = 0; k < nR; k++) { const v = []; for (let a = 0; a < nP; a += 3) if (!m.X[a * nR + k]) v.push(Math.abs(A[a * nR + k])); o[k] = 1.5 * (v.length > 8 ? med(v) : 2) + 0.6; } return o; }), nL = nzOf(M.map(m => m.L)), nF = nzOf(fat);
    /* 一格的分數：拖影那一段的平均 ÷ 雜訊；前後兩邊同樣長的一段不能也一樣亮（不然是球桿、邊線）。被人擋住（遮罩）回傳 null */
    const zOf = (cum, nz, j, a, k0, k1, zm) => { const b = a * n1, len = k1 - k0; if (k0 < 0 || k1 > nR || cX[j][b + k1] - cX[j][b + k0] > 0.35 * len) return null; const c = cum[j], v = Math.abs(c[b + k1] - c[b + k0]) / len; if (v < zm * nz[j][(k0 + k1) >> 1] * 2 / Math.sqrt(Math.min(16, len))) return 0; const g = Math.max(2, len >> 2), p0 = k0 - g - len, q1 = k1 + g + len, e0 = p0 >= 0 ? Math.abs(c[b + k0 - g] - c[b + p0]) / len : 0, e1 = q1 <= nR ? Math.abs(c[b + q1] - c[b + k1 + g]) / len : 0; return Math.max(0, v - Math.max(e0, e1)) / nz[j][(k0 + k1) >> 1] * Math.sqrt(Math.min(16, len)) / 2; };
    /* 旁邊（左右 1.5–6°、同一段距離）本來就一片都在閃（手拿著拍時的棕櫚葉、欄杆）：那裡的一點不算什麼，分數照旁邊的平均往下打折 */
    const calm = (j, a, k0, k1) => { let s = 0, n = 0; for (let d = 6; d <= 24; d += 2) for (const b of [a - d, a + d]) if (b >= 0 && b < nP) for (let k = Math.max(0, k0); k < Math.min(nR, k1); k++) if (!M[j].X[b * nR + k]) { s += Math.abs(M[j].L[b * nR + k]); n++; } const z = nL[j][Math.min(nR - 1, Math.max(0, (k0 + k1) >> 1))]; return n < 8 ? 1 : Math.min(1, z / (1.9 * s / n + 0.6)); };
    const segs = (t0, c, R) => { const o = [], rr = u => R * c * u / (1 + c * u); for (let j = 0; j < M.length; j++) { const ta = M[j].t - t0; if (ta <= 0.3 * fd || rr(ta) < 0.12 * h) continue; if (ta > 3 * fd && rr(ta) - rr(ta - fd) < LC.gap) break; let k0 = Math.round((rr(Math.max(0.02 * fd, ta - 0.25 * fd)) - r0) / LC.dr), k1 = Math.round((rr(ta + 0.25 * fd) - r0) / LC.dr) + 1; if (k1 - k0 < 3) { const m = (k0 + k1) >> 1; k0 = m - 1; k1 = m + 2; } o.push([j, k0, k1, rr(ta)]); } return o; };
    /* 一條假設的總分：看得到加分、該看到卻沒有扣分、被擋住小扣；開頭幾格（最快、最淡、和球桿疊在一起）看不到不算斷，看到之後最多漏一格 */
    const walk = (seg, zf, zm) => { let s = 0, n = 0, bs = 0, bn = 0, last = -1, miss = 0, lead = 0; for (const q of seg) { const z = zf(q); if (z == null) { if (n) miss += 0.5; else lead += 0.5; s -= 0.5; } else if (z > zm) { n++; s += Math.min(8, z) - 1 + 0.02 * Math.min(50, z); } else if (n) { miss++; s -= 2; } else { lead++; s -= 1.5; } if (s > bs) { bs = s; bn = n; last = q[0]; } if (miss > 1.5 || lead > 2.5) break; } return [bs, bn, last]; };
    const T0 = [], C = [], R = [], by = []; for (let q = LC.tLo; q <= 0.51; q += 0.25) T0.push(ts[i0] + q * fd); for (let c = 5; c <= 27; c *= 1.12) C.push(c); for (let r = 0.6; r <= 1.7; r *= 1.05) R.push(r * h);
    for (const t0 of T0) for (const c of C) for (const Rr of R) { const seg = segs(t0, c, Rr); if (seg.length < 3) continue; for (let a = 0; a < nP; a += 2) { const w = walk(seg, q => zOf(cF, nF, q[0], a, q[1], q[2], LC.zC), LC.zC); if (w[1] >= 3) { const L = by[a] || (by[a] = []); if (L.length < LC.per || w[0] > L[L.length - 1].s) { L.push({ s: w[0], a, t0, c, R: Rr }); L.sort((x, y) => y.s - x.s); if (L.length > LC.per) L.length = LC.per; } } } }
    let best = null; /* 每個方向各留最好的幾條再細看：人和球桿旁邊的假線分數常常比較高，全部一起排會把真的擠掉 */
    for (const L of by) for (const p of L || []) { const zf = q => { let z = null; const len = q[2] - q[1], w = Math.max(1, Math.round(len / 3)); for (let d = -2; d <= 2; d++) { const a = p.a + d; if (a < 0 || a >= nP) continue; for (let e = -w; e <= w; e += w) { const v = zOf(cL, nL, q[0], a, q[1] + e, q[2] + e, LC.zMin); if (v != null && (z == null || v > z)) { z = v; q[4] = a; q[5] = e; } } } return z ? z * calm(q[0], q[4], q[1] + q[5], q[2] + q[5]) : z; }, seg = segs(p.t0, p.c, p.R), w = walk(seg, zf, LC.zMin); if (w[1] >= 3 && (!best || w[0] > best.s)) best = { s: w[0], n: w[1], last: w[2], phi: -LC.phi + p.a * LC.dphi, t0: p.t0, c: p.c, R: p.R, seg: seg.map(q => ({ t: M[q[0]].t, i: M[q[0]].i, r: q[3] + (q[5] || 0) * LC.dr, len: (q[2] - q[1]) * LC.dr, phi: q[4] == null ? null : -LC.phi + q[4] * LC.dphi, z: zf(q), on: q[0] <= w[2] })) }; }
    if (best) best.z = best.seg.map(q => [+q.t.toFixed(3), +(q.r / h).toFixed(3), q.z == null ? null : +q.z.toFixed(1), q.on ? 1 : 0]);
    return best;
  };
  /* 每一格的球在哪裡：拖影那一段附近，和前後幾格的差（同一種正負）加權的重心 */
  TJ.launchPts = (b, G, W, H, ball) => {
    const S = Math.max(W, H) / 1280, out = [], hw = 4 * S;
    for (const q of b.seg) {
      if (!q.on || q.z == null || q.z <= LC.zMin) continue; const ph = q.phi * Math.PI / 180, ux = Math.sin(ph), uy = -Math.cos(ph), i = q.i, L = Math.max(4, q.len), m = new Map(); let pk = 0, sg = 1;
      for (let u = q.r - 0.8 * L; u <= q.r + 0.8 * L; u++) for (let v = -hw; v <= hw; v++) { const x = Math.round(ball[0] + ux * u - uy * v), y = Math.round(ball[1] + uy * u + ux * v); if (x < 0 || y < 0 || x >= W || y >= H) continue; const p = y * W + x; if (m.has(p)) continue; const d = G[i][p] - med4(G[i - 3][p], G[i - 2][p], G[i + 2][p], G[i + 3][p]); m.set(p, d); if (Math.abs(d) > pk) { pk = Math.abs(d); sg = Math.sign(d); } }
      let sw = 0, sx = 0, sy = 0; m.forEach((d, p) => { const w = Math.max(0, sg * d - 0.3 * pk); if (w > 0) { sw += w; sx += w * (p % W); sy += w * ((p / W) | 0); } }); if (sw > 0) out.push([q.t, sx / sw, sy / sw, q.z, 4]);
    }
    return out;
  };
  /* 出手的那幾格 → 物理曲線。過關：連續 LC.nMin 格以上、分數 LC.sMin 以上；時間改成以離開球座那一刻為準再配（姿勢抓的擊球時間會早 0.04–0.1 秒），配完加回去 */
  TJ.launch = (a, env) => {
    const q = a.teeQ, r = { ok: false }; if (!env.prior || env.prior.kind !== "full") { r.why = "不是全揮桿"; return r; } if (!q || !(q.i0 > 3)) { r.why = "不知道球哪一格離開"; return r; } /* 球離開的那一格常常判得晚一兩格（桿頭、球座在晃），所以往前 LC.tLo 格開始試 */ const b = TJ.launchFind(TJ.launchMap(a.G, a.ts, a.W, a.H, a.ball, a.h, q.i0, a.pose), q.i0, a.ts, a.h); if (!b) { r.why = "沒有"; return r; }
    r.s = +b.s.toFixed(1); r.n = b.n; r.phi = b.phi; r.c = +b.c.toFixed(1); r.R = +(b.R / a.h).toFixed(2); r.t0 = +b.t0.toFixed(3); r.z = b.z; r.b0 = b.t0; r.pts = TJ.launchPts(b, a.G, a.W, a.H, a.ball); if (b.n < LC.nMin || b.s < LC.sMin) { r.why = "不夠明顯"; return r; }
    r.ok = true; let p = TJ.launchPhys(r, a, env, 1); /* 貼得不緊時放開起飛角的常態再配一次：貼得多就換；放開之後起飛角不到 3.5°（打到球的上緣、貼著地飛：1224 1800 第 1 桿）而且一樣貼的也換——原本的起飛角和距離是常態拉出來的，這種 TJ.trust 只畫看到的那一段、不寫距離 */ const S = Math.max(a.H, a.W) / 1280; if (!p || p.rms > 1.2 * S) { const p2 = TJ.launchPhys(r, a, env, 1, 15); if (p2 && p2.found && p2.nin >= r.pts.length - 1 && (!p || !p.found || p2.rms < 0.6 * p.rms || (p2.elev < 3.5 && p2.rms <= p.rms))) { p = p2; p.low = p2.elev < 3.5 && p2.nin >= 5; } } if (!p) { r.why = "配不上"; return r; } r.phys = p; return r;
  };
  /* 出手那幾格配飛行模型；k＝初速用常態的幾倍、sth＝起飛角放多寬（度） */
  TJ.launchPhys = (r, a, env, k, sth) => {
    const g = { h: a.h, pxm: a.h / 1.55 }, S = Math.max(a.H, a.W) / 1280, t0 = r.b0, ts = a.ts.map(t => t - t0), p = TJ.physOf("far", { pts: r.pts.map(v => [v[0] - t0, v[1], v[2], v[3], v[4]]), g, S, tee: a.ball }, Object.assign({}, env, { ts, geo: env.geo && Object.assign({}, env.geo, { t0: [0, 0.03], late: 0 }), minN: 3, fewPts: 1, prior: Object.assign({}, env.prior, { s: [k * env.prior.s[0], 2.5], tight: 1 }, sth ? { th: [env.prior.th[0], sth] } : {}) /* 只有幾格，初速定不出來：照這種球桿的常態，只讓一點點 */, noShake: 1 /* 出手那 0.2 秒人在畫面中間整個轉過去，量晃動會把人當成鏡頭在動（量到 18 像素、背景其實沒動），而且時間這麼短手拿著也晃不了多少 */ })); if (!p || p.err) return null;
    p.t0 += t0; p.pts.forEach(v => { v[0] += t0; }); p.launch = 1; return p;
  };
  /* 出手那幾格的線再往後追（2026-12-24）：球從頭、身體旁邊出來之後常常還看得到，只是太淡、或在天空裡和背景差一兩階，候選點（TJ.frameCands）的門檻收不到；
     有了方向就只看那條線附近，用 TJ.spot 一格一格找。初速猜三種（常態的 0.8、1、1.2 倍），追到最多點的那一種。
     要連得起來的 LO.n 點以上、和出手那幾格一起照平常的條件重配得很貼才算；分數不到 LC.sMin 的出手（自己不夠畫線）追得到也算 */
  const LO = TJ.LO = { dens: 0.5, n: 8, s: 9, k: [1, 0.8, 1.2] };
  TJ.launchOn = (l, a, env, f) => {
    if (!l || !l.pts || l.pts.length < 3 || l.s < LO.s || !f || !f.Gc || !f.pre || !env.prior || env.prior.kind !== "full") return null; const S = Math.max(a.H, a.W) / 1280, ph = g => TJ.physOf("far", g, env); let best = null; l.on = [];
    for (const k of LO.k) { const q0 = k === 1 && l.phys ? l.phys : TJ.launchPhys(l, a, env, k); if (!q0) continue; const g = Object.assign({}, f, { pts: l.pts.map(p => p.slice()), S, sure: 1, more: 0 }); TJ.widen(g, env.G, env.ts, env.W, q0); const q = TJ.chase(g, q0, env, ph, LO.n); l.on.push(q0.chase ? [q0.chase.tried, q0.chase.kept].concat(q0.chase.no || []) : q.chase ? [q.chase.tried, q.chase.kept, "ok"] : 0); if (q === q0 || !q.found) continue; if (!best || q.nin > best.nin) { best = q; best.g = g; } }
    if (!best) return null; const g = best.g; delete best.g; let q = best; try { q = TJ.follow(g, q, env, ph); q = TJ.chase(g, q, env, ph); } catch (e) {} q.on = 1;
    /* 頭尾之間要有一半以上的格子看得到：零零星星的幾點可能是別的東西 */ const P = q.pts.filter((p, i) => q.inl[i]), nf = env.ts.filter(t => t >= P[0][0] - 1e-4 && t <= P[P.length - 1][0] + 1e-4).length; l.got = [q.nin, nf, +q.rms.toFixed(1), Math.round(q.carry_yd)]; if (q.nin < LO.dens * nf) return null; q.gf = g; return q;
  };
  /* 擊球前人、桿子在那裡、之後走開的地方，背景換成擊球後的（2026-12-24，docs/2026-12/2026-12-24_手持先扶正.md）。只在全揮桿第一輪、照飛行模型找都沒有線時才做：
     球常常從頭的旁邊、上面出來，那裡擊球前是人的頭，和它比，天空、樹全部都「變了」，球就算亮一百多階也被當成人的一部分丟掉。
     換的條件：擊球後 0.6 秒以後每 0.1 秒一格的中位數和擊球前差 6 階以上、而且後來都停住（中間一半的差不到 12 階）。回傳換了幾成的像素、重新找過的一輪 */
  TJ.far2 = (a, env, f, o) => {
    if (!f || !f.Gc || !f.pre || !f.N) return null; const ts = env.ts, F = []; let lt = 0.5; ts.forEach((t, i) => { if (t > lt + 0.095 && f.Gc[i]) { F.push(f.Gc[i]); lt = t; } }); const n = F.length; if (n < 5) return null; const pre = f.pre.slice(), N = f.N.slice(), v = new Uint8Array(n), A = F[0], M = F[n >> 1], Z = F[n - 1]; let c = 0;
    for (let p = 0; p < pre.length; p++) { const b = pre[p]; if ((Math.abs(A[p] - b) > 6) + (Math.abs(M[p] - b) > 6) + (Math.abs(Z[p] - b) > 6) < 2) continue; for (let q = 0; q < n; q++) { const x = F[q][p]; let j = q - 1; while (j >= 0 && v[j] > x) { v[j + 1] = v[j]; j--; } v[j + 1] = x; } const m = v[n >> 1], sp = v[(n * 3) >> 2] - v[n >> 2]; if (Math.abs(m - b) > 6 && sp < 12) { pre[p] = m; N[p] = Math.min(N[p], sp / 2 + 0.5); c++; } }
    const fr = +(100 * c / pre.length).toFixed(1); if (fr < 0.2) return null; const D = { cand: [], pre, N, y1: f.y1, next: 0, S0: f.S0, H: a.H }, k = f.crop, tsv = ts.filter((t, i) => env.G[i]), pc = (a.pose || []).map(q => ({ t: q.t, lm: q.lm.map(p => [p[0] - k.x0, p[1] - k.y0, p[2]]) }));
    TJ.detectMore(D, f.Gc, ts, k.w, f.ballc, 1.2); const r = TJ.fit(D.cand, tsv, a.W, a.H, f.ballc, a.h, pc, o || {}); Object.assign(r, { candC: D.cand, T1: 1.2, ncand: D.cand.length, tm: f.tm, pre, N, S0: f.S0, y1: f.y1, crop: k, Gc: f.Gc, ballc: f.ballc, ball: f.ball, bg2: fr }); if (r.ok) TJ.farFinish(r, env.G, ts, a.W, a.H, o || {}); return r;
  };
  /* 照飛行模型找球（2026-12-23）：第一輪（traj.js 的 TJ.fit）只用球座的位置串點，球只露出中間一小段（前面被人、後面被球桿擋住）、整段位移不大時就串不起來或不敢認。
     現在相機離球多遠、哪一格離開都量得到，模型和真的球只差一兩個像素，所以反過來找：拿一個候選點＋一種初速＋一種側旋，解出起飛角和方向，整條線就定了，看其他格在那條線上有沒有點。
     每一個對上的點有多少份量，看那附近平常有多少雜點（空的天空一點很有份量、人和球桿旁邊幾乎不算）。找到之後回原始畫面沿線追（TJ.follow），要追到 HU.n 格以上、連著看得到、配得很準才算 */
  const HU = TJ.HU = { many: 1, n: 9, sc: 12, dens: 0.5, span: 0.05, rms: 0.8 };
  TJ.hunt = (a, env, f, out) => {
    const r = out.hunt = { why: "沒有" }, pr = env.prior, ge = env.geo; if (!f.candC || !f.Gc || !f.pre || !ge || !f.g) return null; const S = f.S || Math.max(a.W, a.H) / 1280, c0 = f.crop, sh = TJ.shkOf(env), D = Math.PI / 180, kl = pr.kl || 0.0045, t0 = ge.t0[0];
    const ki = new Map(); env.ts.forEach((t, i) => ki.set(Math.round(t * 1000), i)); const F = []; let cur = null;
    for (const c of f.candC) { const t = c[0]; if (t < t0 + 0.12 || t > 1.25 || c[3] > 60 * S * S || c[4] < 3.5) continue; if (!cur || cur.t !== t) F.push(cur = { t, c: [] }); cur.c.push(TJ.steady(sh, ki.get(Math.round(t * 1000)), c[1] + c0.x0, c[2] + c0.y0).concat([c[4]])); } if (F.length < 8) return null;
    /* 每一點附近平常有幾個點（每格、每平方像素） */ const cell = 12 * S, gw = Math.ceil(a.W / cell) + 2, gh = Math.ceil(a.H / cell) + 2, den = new Float32Array(gw * gh); F.forEach(q => q.c.forEach(p => { den[(Math.floor(p[1] / cell) + 1) * gw + Math.floor(p[0] / cell) + 1]++; })); const lam = p => { let s = 0; const x = Math.floor(p[0] / cell) + 1, y = Math.floor(p[1] / cell) + 1; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) s += den[(y + dy) * gw + x + dx] || 0; return s / (9 * cell * cell * F.length); }; F.forEach(q => q.c.forEach(p => { p.push(lam(p)); }));
    const C = TJ.cam({ H: a.H, W: a.W, zoom: a.zoom, sky: env.sky, g: f.g, tee: ge.c || a.ball }, 0, ge.ks[0]), nT = F.length, best = [], TH = []; for (let v = 3; v <= 38; v += 1.25) TH.push(v * D);
    /* 初速：常態 ±1.8 個標準差；離球近的站姿（pr.lo）可能是小揮，慢的那一邊多試幾種（2026-12-24：常態 45 m/s 的站姿，球其實 24 m/s，永遠試不到） */ const VS = []; for (let u = -1.8; u <= 1.81; u += 0.6) VS.push(pr.s[0] + u * pr.s[1]); if (pr.lo > 9) for (let v = pr.s[0] - 1.8 * pr.s[1] - 4.5; v > Math.max(14, pr.s[0] - 1.8 * pr.lo); v -= 4.5) VS.push(v);
    for (const side of [-0.35, 0, 0.35, 0.7]) for (const s of VS) {
      /* 每一種起飛角：每一格的時間球在哪裡（右、上、前） */ const T = TH.map(th => { const q = TJ.sim(s, th, 0, kl, F[nT - 1].t - t0 + 0.05, false, side), o = new Float32Array(nT * 3); for (let k = 0; k < nT; k++) { const w = (F[k].t - t0) / 0.01, i = Math.min(q.n - 2, Math.floor(w)), z = w - i; o[3 * k] = q.X[i] + (q.X[i + 1] - q.X[i]) * z; o[3 * k + 1] = q.Y[i] + (q.Y[i + 1] - q.Y[i]) * z; o[3 * k + 2] = q.Z[i] + (q.Z[i + 1] - q.Z[i]) * z; } return o; });
      for (let k1 = 0; k1 < nT; k1 += 2) for (const p1 of F[k1].c) { if (p1[3] * 80 * S * S > 0.5) continue;
          /* 起飛角：這一格的高度對得上（往上飛的那一段，角度越大越高）；方向：左右對得上 */ const yOf = j => C.yh - C.f * (T[j][3 * k1 + 1] - C.camH) / (C.Z0 + T[j][3 * k1 + 2]); let j = -1; for (let i = 0; i + 1 < TH.length; i++) if ((yOf(i) - p1[1]) * (yOf(i + 1) - p1[1]) <= 0) { j = i; break; } if (j < 0) continue; const ya = yOf(j), yb = yOf(j + 1), w = (ya - p1[1]) / ((ya - yb) || 1e-6), at = (k, d) => T[j][3 * k + d] * (1 - w) + T[j + 1][3 * k + d] * w, Z1 = at(k1, 2), az = ((p1[0] - C.cx) * (C.Z0 + Z1) / C.f - C.X0 - at(k1, 0)) / Z1; if (Math.abs(az) > 0.3) continue; const ca = Math.cos(az), sa = Math.sin(az);
          let sc = 0, bs = 0, n = 0, bn = 0, m = [], bm = null, miss = 0; for (let k = 0; k < nT; k++) { const X = at(k, 0), Y = at(k, 1), Zz = at(k, 2), z = C.Z0 + Zz * ca - X * sa, x = C.cx + C.f * (C.X0 + X * ca + Zz * sa) / z, y = C.yh - C.f * (Y - C.camH) / z, tl = S * (2 + 14 * Math.abs(F[k].t - F[k1].t)), t2 = Math.min(tl, 5 * S) ** 2; let bd = t2, bp = null; for (const p of F[k].c) { const dx = p[0] - x, dy = p[1] - y, d = dx * dx + dy * dy; if (d < bd) { bd = d; bp = p; } }
            if (bp) { sc += Math.min(3, -Math.log(Math.min(1, bp[3] * Math.PI * t2 + 0.03))); n++; miss = 0; m.push([k, bp]); } else if (n) { sc -= 0.8; miss++; } if (sc > bs) { bs = sc; bn = n; bm = m.length; } if (sc < 0 || miss > 6) { if (bs > 0 && F[k].t > F[k1].t) break; sc = 0; n = 0; m = []; miss = 0; if (F[k].t <= F[k1].t) { bs = 0; bm = null; } } }
          if (bn >= 5 && bs >= 0.6 * HU.sc) { best.push({ s: bs, n: bn, m: m.slice(0, bm) }); } } }
    best.sort((x, y) => y.s - x.s); if (!best.length) return null; r.s = +best[0].s.toFixed(1); r.n = best[0].n; const seen = []; let ans = null;
    for (const h of best) { if (seen.length >= 6) break; const key = h.m[h.m.length >> 1], kx = key[1][0], ky = key[1][1], kt = F[key[0]].t; if (seen.some(v => v.some(q => Math.abs(q[0] - kt) < 1e-4 && Math.hypot(q[1] - kx, q[2] - ky) < 2))) continue; const pts = h.m.map(q => [F[q[0]].t].concat(TJ.shaken(sh, ki.get(Math.round(F[q[0]].t * 1000)), q[1][0], q[1][1]), [q[1][2], 5])); seen.push(pts);
      const g = Object.assign({}, f, { pts, S, sure: 1 }), q = TJ.farPhys(g, env); if (!q || q.err || !q.found) continue; const P = q.pts.filter((p, i) => q.inl[i]), tA = P[0][0], tB = P[P.length - 1][0], nf = F.filter(v => v.t >= tA - 1e-4 && v.t <= tB + 1e-4).length; let len = 0; for (let i = 1; i < P.length; i++) len += Math.hypot(P[i][1] - P[i - 1][1], P[i][2] - P[i - 1][2]);
      const z = TJ.zPri(q, pr); const L = len / a.h, R = q.rms / S; /* 看得又長又多的（15 格、0.3 個站姿高度以上）容許一兩格認偏 */ if (!((R <= HU.rms || (R <= 1.5 * HU.rms && L >= 0.3 && q.nin >= 15)) && z <= 3 && q.nin >= HU.dens * nf && ((L >= HU.span && q.nin >= HU.n) || (R <= HU.rms / 2 && ((L >= 0.04 && q.nin >= 12) || (L >= 0.1 && q.nin >= 8))) || (q.nin >= 15 && q.rms <= HU.many && q.nin >= 0.8 * nf && L >= 0.03 && z <= 2.5) /* 往正前方飛的球在畫面上只走一點點，可是十五格以上都貼著飛行模型、幾乎每一格都看得到 */))) { (r.rej = r.rej || []).push([q.nin, nf, +(len / a.h).toFixed(2), +q.rms.toFixed(1), +z.toFixed(1)]); continue; } if (!ans || q.nin > ans.nin) { ans = q; ans.gf = g; r.got = [+h.s.toFixed(1), h.n, q.nin, nf, +(len / a.h).toFixed(2), +q.rms.toFixed(1), +z.toFixed(1)]; } }
    if (ans) { ans.hunt = 1; r.why = ""; } return ans;
  };
});
SWING.tjMods[SWING.tjMods.length - 1]();
