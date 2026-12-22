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
    r.s = +b.s.toFixed(1); r.n = b.n; r.phi = b.phi; r.c = +b.c.toFixed(1); r.R = +(b.R / a.h).toFixed(2); r.t0 = +b.t0.toFixed(3); r.z = b.z; r.pts = TJ.launchPts(b, a.G, a.W, a.H, a.ball); if (b.n < LC.nMin || b.s < LC.sMin) { r.why = "不夠明顯"; return r; }
    r.ok = true; const g = { h: a.h, pxm: a.h / 1.55 }, S = Math.max(a.H, a.W) / 1280, ts = a.ts.map(t => t - b.t0), p = TJ.physOf("far", { pts: r.pts.map(v => [v[0] - b.t0, v[1], v[2], v[3], v[4]]), g, S, tee: a.ball }, Object.assign({}, env, { ts, fixV: env.prior.s[0], minN: 3, noShake: 1 /* 出手那 0.2 秒人在畫面中間整個轉過去，量晃動會把人當成鏡頭在動（量到 18 像素、背景其實沒動），而且時間這麼短手拿著也晃不了多少 */ })); if (!p || p.err) { r.why = "配不上"; return r; }
    p.t0 += b.t0; p.pts.forEach(v => { v[0] += b.t0; }); p.launch = 1; r.phys = p; return r;
  };
});
SWING.tjMods[SWING.tjMods.length - 1]();
