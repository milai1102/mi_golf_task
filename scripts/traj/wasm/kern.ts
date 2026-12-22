// frameCands 最重的那一段（差分＋模糊＋門檻）搬到 WebAssembly 的原型（AssemblyScript）。
// 結果要和 src/web/swing/traj.js 的 JS 逐位元相同：差分全部是整數；水平模糊的每一項是「float32 的係數 × 小整數」，
// 加起來不到 53 位元，用 double 算是精確的，所以怎麼排順序都一樣；垂直模糊照 JS 同樣的運算順序用 double 算。
// 兩個版本：kern（純量）、kernSimd（一次 8 個點的 i16x8、模糊用 f64x2）。
// 建置：npx asc kern.ts -o kern.wasm -O3 --enable simd --runtime stub --noAssert

// @ts-ignore
@inline function r101(i: i32, n: i32): i32 { if (n == 1) return 0; while (i < 0 || i >= n) i = i < 0 ? -i : 2 * n - 2 - i; return i; }

// 一列的尾巴和純量版共用：一個點的差分
// @ts-ignore
@inline function px1(p: i32, f: usize, pre: usize, a2: usize, b2: usize, c2: usize, d2: usize, a3: usize, b3: usize, c3: usize, d3: usize, dv: usize, sgv: usize): i32 {
  const v: i32 = load<u8>(f + p), r1: i32 = v - <i32>load<i16>(pre + (<usize>p << 1));
  let a: i32 = load<u8>(a2 + p), b: i32 = load<u8>(b2 + p), c: i32 = load<u8>(c2 + p), e: i32 = load<u8>(d2 + p);
  let lo = a < b ? a : b, hi = a < b ? b : a, l2 = c < e ? c : e, h2 = c < e ? e : c; if (l2 < lo) lo = l2; if (h2 > hi) hi = h2;
  const r2 = v - ((a + b + c + e - lo - hi) >> 1); let d: i32, sg: i32;
  if (r1 >= 0 && r2 >= r1) { d = r1; sg = 1; } else if (r1 <= 0 && r2 <= r1) { d = -r1; sg = r1 == 0 ? 1 : -1; }
  else { a = load<u8>(a3 + p); b = load<u8>(b3 + p); c = load<u8>(c3 + p); e = load<u8>(d3 + p); lo = a < b ? a : b; hi = a < b ? b : a; l2 = c < e ? c : e; h2 = c < e ? e : c; if (l2 < lo) lo = l2; if (h2 > hi) hi = h2;
    const r3 = v - ((a + b + c + e - lo - hi) >> 1), mx = r2 > r3 ? r2 : r3, mn = r2 < r3 ? r2 : r3, pos = r1 < mx ? r1 : mx, neg = -r1 < -mn ? -r1 : -mn; sg = pos >= neg ? 1 : -1; d = pos > neg ? pos : neg; }
  store<i16>(dv + (<usize>p << 1), <i16>d); store<i8>(sgv + p, <i8>sg);
  // 回傳：bit0 |r2|>10、bit1 |r2|>14、bit2 |r1|>18
  return ((r2 > 10 || r2 < -10) ? 1 : 0) | ((r2 > 14 || r2 < -14) ? 2 : 0) | ((r1 > 18 || r1 < -18) ? 4 : 0);
}

// 模糊＋門檻（純量，double）。cnt[2] = nZ
function blurS(dv: usize, tb: usize, zb: usize, zm: usize, zl: usize, N: usize, W: i32, y1: i32, H: i32, bx: f64, by: f64, k0: f64, k1: f64, k2: f64, k3: f64, x0: i32, x1: i32, yA: i32, yB: i32, nZ: i32, pass: i32): i32 {
  if (pass == 0) { for (let y = yA; y < yB; y++) { const o = y * W; for (let x = x0; x < x1; x++) { const p = o + x; let s: f64;
        if (x >= 3 && x < W - 3) { const q = dv + (<usize>p << 1); s = k0 * <f64>load<i16>(q) + k1 * <f64>(<i32>load<i16>(q - 2) + <i32>load<i16>(q + 2)) + k2 * <f64>(<i32>load<i16>(q - 4) + <i32>load<i16>(q + 4)) + k3 * <f64>(<i32>load<i16>(q - 6) + <i32>load<i16>(q + 6)); }
        else { s = 0; for (let k = -3; k <= 3; k++) { const kk = k < 0 ? -k : k, w = kk == 0 ? k0 : kk == 1 ? k1 : kk == 2 ? k2 : k3; s += w * <f64>load<i16>(dv + (<usize>(o + r101(x + k, W)) << 1)); } }
        store<f32>(tb + (<usize>p << 2), <f32>s); } } return nZ; }
  const W4: usize = <usize>W << 2;
  for (let y = yA; y < yB; y++) { const o = y * W, inn = y >= 3 && y < y1 - 3, hw: f64 = (by - <f64>y) + 0.06 * <f64>H, okY = <f64>y < by + 0.004 * <f64>H;
    for (let x = x0; x < x1; x++) { const p = o + x, q = tb + (<usize>p << 2); let s: f64;
      if (inn) s = k0 * <f64>load<f32>(q) + k1 * (<f64>load<f32>(q - W4) + <f64>load<f32>(q + W4)) + k2 * (<f64>load<f32>(q - 2 * W4) + <f64>load<f32>(q + 2 * W4)) + k3 * (<f64>load<f32>(q - 3 * W4) + <f64>load<f32>(q + 3 * W4));
      else { s = 0; for (let k = -3; k <= 3; k++) { const kk = k < 0 ? -k : k, w = kk == 0 ? k0 : kk == 1 ? k1 : kk == 2 ? k2 : k3; s += w * <f64>load<f32>(tb + (<usize>(r101(y + k, y1) * W + x) << 2)); } }
      store<f32>(zb + (<usize>p << 2), <f32>s);
      if (s > 3.75 && okY && s > 3.75 + 3.75 * <f64>load<f32>(N + (<usize>p << 2)) && Math.abs(<f64>x - bx) < hw) { store<u8>(zm + p, 2); store<i32>(zl + (<usize>nZ << 2), p); nZ++; } } }
  return nZ;
}

export function kern(f: usize, pre: usize, a2: usize, b2: usize, c2: usize, d2: usize, a3: usize, b3: usize, c3: usize, d3: usize, N: usize, dv: usize, sgv: usize, mv: usize, mvL: usize, chL: usize, sat: usize, tb: usize, zb: usize, zm: usize, zl: usize, W: i32, y1: i32, H: i32, bx: f64, by: f64, k0: f64, k1: f64, k2: f64, k3: f64, cnt: usize): void {
  let nMv = 0, nCh = 0; const W1 = W + 1; for (let x = 0; x <= W; x++) store<i32>(sat + (<usize>x << 2), 0);
  for (let y = 0; y < y1; y++) { const o = y * W, so: usize = sat + (<usize>((y + 1) * W1 + 1) << 2), sp: usize = sat + (<usize>(y * W1 + 1) << 2); let run = 0; store<i32>(so - 4, 0);
    for (let x = 0; x < W; x++) { const p = o + x, m = px1(p, f, pre, a2, b2, c2, d2, a3, b3, c3, d3, dv, sgv); if (m & 1) { run++; if (m & 2) { store<u8>(mv + p, 1); store<i32>(mvL + (<usize>nMv << 2), p); nMv++; } } store<i32>(so + (<usize>x << 2), load<i32>(sp + (<usize>x << 2)) + run); if (m & 4) { store<i32>(chL + (<usize>nCh << 2), p); nCh++; } } }
  blurS(dv, tb, zb, zm, zl, N, W, y1, H, bx, by, k0, k1, k2, k3, 0, W, 0, y1, 0, 0); const nZ = blurS(dv, tb, zb, zm, zl, N, W, y1, H, bx, by, k0, k1, k2, k3, 0, W, 0, y1, 0, 1);
  store<i32>(cnt, nMv); store<i32>(cnt + 4, nCh); store<i32>(cnt + 8, nZ);
}

// ==== SIMD ==== 這一行以下要 SIMD；build.sh 做純量版（kern_s.wasm）時只取這一行以上
// @ts-ignore
@inline function med4v(a: v128, b: v128, c: v128, e: v128): v128 { const lo = i16x8.min_s(i16x8.min_s(a, b), i16x8.min_s(c, e)), hi = i16x8.max_s(i16x8.max_s(a, b), i16x8.max_s(c, e)); return i16x8.shr_s(i16x8.sub(i16x8.sub(i16x8.add(i16x8.add(a, b), i16x8.add(c, e)), lo), hi), 1); }

export function kernSimd(f: usize, pre: usize, a2: usize, b2: usize, c2: usize, d2: usize, a3: usize, b3: usize, c3: usize, d3: usize, N: usize, dv: usize, sgv: usize, mv: usize, mvL: usize, chL: usize, sat: usize, tb: usize, zb: usize, zm: usize, zl: usize, W: i32, y1: i32, H: i32, bx: f64, by: f64, k0: f64, k1: f64, k2: f64, k3: f64, cnt: usize): void {
  let nMv = 0, nCh = 0; const W1 = W + 1, W8 = W & ~7; for (let x = 0; x <= W; x++) store<i32>(sat + (<usize>x << 2), 0);
  const c10 = i16x8.splat(10), c14 = i16x8.splat(14), c18 = i16x8.splat(18), one = i16x8.splat(1), mone = i16x8.splat(-1), zero = i16x8.splat(0);
  for (let y = 0; y < y1; y++) { const o = y * W, so: usize = sat + (<usize>((y + 1) * W1 + 1) << 2), sp: usize = sat + (<usize>(y * W1 + 1) << 2); let run = 0; store<i32>(so - 4, 0);
    let x = 0;
    for (; x < W8; x += 8) { const p = o + x, v = v128.load8x8_u(f + p), r1 = i16x8.sub(v, v128.load(pre + (<usize>p << 1)));
      const r2 = i16x8.sub(v, med4v(v128.load8x8_u(a2 + p), v128.load8x8_u(b2 + p), v128.load8x8_u(c2 + p), v128.load8x8_u(d2 + p)));
      const r3 = i16x8.sub(v, med4v(v128.load8x8_u(a3 + p), v128.load8x8_u(b3 + p), v128.load8x8_u(c3 + p), v128.load8x8_u(d3 + p)));
      const mx = i16x8.max_s(r2, r3), mn = i16x8.min_s(r2, r3), pos = i16x8.min_s(r1, mx), neg = i16x8.min_s(i16x8.neg(r1), i16x8.neg(mn)), d = i16x8.max_s(pos, neg);
      const sg = v128.bitselect(one, mone, v128.or(i16x8.ge_s(pos, neg), i16x8.eq(r1, zero)));
      v128.store(dv + (<usize>p << 1), d); v128.store64_lane(sgv + p, i8x16.narrow_i16x8_s(sg, sg), 0);
      const ar2 = i16x8.abs(r2), b10 = i16x8.bitmask(i16x8.gt_s(ar2, c10)), b18 = i16x8.bitmask(i16x8.gt_s(i16x8.abs(r1), c18)), sq = so + (<usize>x << 2), pq = sp + (<usize>x << 2);
      if (b10 == 0) { const rv = i32x4.splat(run); v128.store(sq, i32x4.add(v128.load(pq), rv)); v128.store(sq + 16, i32x4.add(v128.load(pq + 16), rv)); }
      else { const b14 = i16x8.bitmask(i16x8.gt_s(ar2, c14)); for (let j = 0; j < 8; j++) { if ((b10 >> j) & 1) { run++; if ((b14 >> j) & 1) { store<u8>(mv + p + j, 1); store<i32>(mvL + (<usize>nMv << 2), p + j); nMv++; } } store<i32>(sq + (<usize>j << 2), load<i32>(pq + (<usize>j << 2)) + run); } }
      if (b18 != 0) { let b = b18; while (b) { const j = ctz<i32>(b); store<i32>(chL + (<usize>nCh << 2), p + j); nCh++; b &= b - 1; } } }
    for (; x < W; x++) { const p = o + x, m = px1(p, f, pre, a2, b2, c2, d2, a3, b3, c3, d3, dv, sgv); if (m & 1) { run++; if (m & 2) { store<u8>(mv + p, 1); store<i32>(mvL + (<usize>nMv << 2), p); nMv++; } } store<i32>(so + (<usize>x << 2), load<i32>(sp + (<usize>x << 2)) + run); if (m & 4) { store<i32>(chL + (<usize>nCh << 2), p); nCh++; } } }
  // 水平模糊：中間的點一次 8 個（整數相加是精確的，再換成 double 乘係數），兩邊各留給純量
  const xa = 8, xb = ((W - 8 - xa) & ~7) + xa, K0 = f64x2.splat(k0), K1 = f64x2.splat(k1), K2 = f64x2.splat(k2), K3 = f64x2.splat(k3);
  for (let y = 0; y < y1; y++) { const o = y * W;
    for (let x = xa; x < xb; x += 8) { const q = dv + (<usize>(o + x) << 1), c = v128.load(q), s1 = i16x8.add(v128.load(q - 2), v128.load(q + 2)), s2 = i16x8.add(v128.load(q - 4), v128.load(q + 4)), s3 = i16x8.add(v128.load(q - 6), v128.load(q + 6)), t = tb + (<usize>(o + x) << 2);
      const cl = i32x4.extend_low_i16x8_s(c), ch = i32x4.extend_high_i16x8_s(c), al = i32x4.extend_low_i16x8_s(s1), ah = i32x4.extend_high_i16x8_s(s1), bl = i32x4.extend_low_i16x8_s(s2), bh = i32x4.extend_high_i16x8_s(s2), el = i32x4.extend_low_i16x8_s(s3), eh = i32x4.extend_high_i16x8_s(s3);
      v128.store64_lane(t, f32x4.demote_f64x2_zero(f64x2.add(f64x2.add(f64x2.add(f64x2.mul(K0, f64x2.convert_low_i32x4_s(cl)), f64x2.mul(K1, f64x2.convert_low_i32x4_s(al))), f64x2.mul(K2, f64x2.convert_low_i32x4_s(bl))), f64x2.mul(K3, f64x2.convert_low_i32x4_s(el)))), 0);
      const cl2 = v128.shuffle<i32>(cl, cl, 2, 3, 0, 1), al2 = v128.shuffle<i32>(al, al, 2, 3, 0, 1), bl2 = v128.shuffle<i32>(bl, bl, 2, 3, 0, 1), el2 = v128.shuffle<i32>(el, el, 2, 3, 0, 1);
      v128.store64_lane(t + 8, f32x4.demote_f64x2_zero(f64x2.add(f64x2.add(f64x2.add(f64x2.mul(K0, f64x2.convert_low_i32x4_s(cl2)), f64x2.mul(K1, f64x2.convert_low_i32x4_s(al2))), f64x2.mul(K2, f64x2.convert_low_i32x4_s(bl2))), f64x2.mul(K3, f64x2.convert_low_i32x4_s(el2)))), 0);
      v128.store64_lane(t + 16, f32x4.demote_f64x2_zero(f64x2.add(f64x2.add(f64x2.add(f64x2.mul(K0, f64x2.convert_low_i32x4_s(ch)), f64x2.mul(K1, f64x2.convert_low_i32x4_s(ah))), f64x2.mul(K2, f64x2.convert_low_i32x4_s(bh))), f64x2.mul(K3, f64x2.convert_low_i32x4_s(eh)))), 0);
      const ch2 = v128.shuffle<i32>(ch, ch, 2, 3, 0, 1), ah2 = v128.shuffle<i32>(ah, ah, 2, 3, 0, 1), bh2 = v128.shuffle<i32>(bh, bh, 2, 3, 0, 1), eh2 = v128.shuffle<i32>(eh, eh, 2, 3, 0, 1);
      v128.store64_lane(t + 24, f32x4.demote_f64x2_zero(f64x2.add(f64x2.add(f64x2.add(f64x2.mul(K0, f64x2.convert_low_i32x4_s(ch2)), f64x2.mul(K1, f64x2.convert_low_i32x4_s(ah2))), f64x2.mul(K2, f64x2.convert_low_i32x4_s(bh2))), f64x2.mul(K3, f64x2.convert_low_i32x4_s(eh2)))), 0); } }
  blurS(dv, tb, zb, zm, zl, N, W, y1, H, bx, by, k0, k1, k2, k3, 0, xa, 0, y1, 0, 0); blurS(dv, tb, zb, zm, zl, N, W, y1, H, bx, by, k0, k1, k2, k3, xb, W, 0, y1, 0, 0);
  // 垂直模糊＋門檻：上下各 3 列用純量；中間一次 2 個點（double，運算順序和 JS 一樣），過了 3.75 的才進純量的完整判斷
  let nZ = blurS(dv, tb, zb, zm, zl, N, W, y1, H, bx, by, k0, k1, k2, k3, 0, W, 0, 3 < y1 ? 3 : y1, 0, 1);
  const W4: usize = <usize>W << 2, W2x = W & ~1, T375 = f64x2.splat(3.75);
  for (let y = 3; y < y1 - 3; y++) { const o = y * W, hw: f64 = (by - <f64>y) + 0.06 * <f64>H, okY = <f64>y < by + 0.004 * <f64>H;
    for (let x = 0; x < W2x; x += 2) { const p = o + x, q = tb + (<usize>p << 2);
      const s = f64x2.add(f64x2.add(f64x2.add(f64x2.mul(K0, f64x2.promote_low_f32x4(v128.load64_zero(q))), f64x2.mul(K1, f64x2.add(f64x2.promote_low_f32x4(v128.load64_zero(q - W4)), f64x2.promote_low_f32x4(v128.load64_zero(q + W4))))), f64x2.mul(K2, f64x2.add(f64x2.promote_low_f32x4(v128.load64_zero(q - 2 * W4)), f64x2.promote_low_f32x4(v128.load64_zero(q + 2 * W4))))), f64x2.mul(K3, f64x2.add(f64x2.promote_low_f32x4(v128.load64_zero(q - 3 * W4)), f64x2.promote_low_f32x4(v128.load64_zero(q + 3 * W4)))));
      v128.store64_lane(zb + (<usize>p << 2), f32x4.demote_f64x2_zero(s), 0);
      if (okY && v128.any_true(f64x2.gt(s, T375))) { for (let j = 0; j < 2; j++) { const sj = j == 0 ? f64x2.extract_lane(s, 0) : f64x2.extract_lane(s, 1); if (sj > 3.75 && sj > 3.75 + 3.75 * <f64>load<f32>(N + (<usize>(p + j) << 2)) && Math.abs(<f64>(x + j) - bx) < hw) { store<u8>(zm + p + j, 2); store<i32>(zl + (<usize>nZ << 2), p + j); nZ++; } } } }
    if (W2x < W) nZ = blurS(dv, tb, zb, zm, zl, N, W, y1, H, bx, by, k0, k1, k2, k3, W2x, W, y, y + 1, nZ, 1); }
  if (y1 > 3) nZ = blurS(dv, tb, zb, zm, zl, N, W, y1, H, bx, by, k0, k1, k2, k3, 0, W, y1 - 3 > 3 ? y1 - 3 : 3, y1, nZ, 1);
  store<i32>(cnt, nMv); store<i32>(cnt + 4, nCh); store<i32>(cnt + 8, nZ);
}

// 近的大球（traj_near.js 的 blobs）每一格的差分：和 6 張參考畫面比，「比每一張都亮多少」「比每一張都暗多少」各取最小。
// JS 的寫法是一個點一個點、逐張比（遇到 0 就跳出）；這裡用無號飽和減法一次 16 個點，結果相同。
export function nearDiff(g: usize, r0: usize, r1: usize, r2: usize, r3: usize, r4: usize, r5: usize, n: i32, dp: usize, dn: usize, hp: usize, hn: usize, cnt: usize): void {
  let nP = 0, nN = 0, p = 0; const n16 = n & ~15, c14 = i8x16.splat(14);
  for (; p < n16; p += 16) { const v = v128.load(g + p); let a = v128.load(r0 + p), mp = i8x16.sub_sat_u(v, a), mn = i8x16.sub_sat_u(a, v);
    a = v128.load(r1 + p); mp = i8x16.min_u(mp, i8x16.sub_sat_u(v, a)); mn = i8x16.min_u(mn, i8x16.sub_sat_u(a, v)); a = v128.load(r2 + p); mp = i8x16.min_u(mp, i8x16.sub_sat_u(v, a)); mn = i8x16.min_u(mn, i8x16.sub_sat_u(a, v));
    a = v128.load(r3 + p); mp = i8x16.min_u(mp, i8x16.sub_sat_u(v, a)); mn = i8x16.min_u(mn, i8x16.sub_sat_u(a, v)); a = v128.load(r4 + p); mp = i8x16.min_u(mp, i8x16.sub_sat_u(v, a)); mn = i8x16.min_u(mn, i8x16.sub_sat_u(a, v));
    a = v128.load(r5 + p); mp = i8x16.min_u(mp, i8x16.sub_sat_u(v, a)); mn = i8x16.min_u(mn, i8x16.sub_sat_u(a, v)); v128.store(dp + p, mp); v128.store(dn + p, mn);
    let b = i8x16.bitmask(i8x16.gt_u(mp, c14)); while (b) { store<i32>(hp + (<usize>nP << 2), p + ctz<i32>(b)); nP++; b &= b - 1; }
    b = i8x16.bitmask(i8x16.gt_u(mn, c14)); while (b) { store<i32>(hn + (<usize>nN << 2), p + ctz<i32>(b)); nN++; b &= b - 1; } }
  for (; p < n; p++) { const v: i32 = load<u8>(g + p); let mp: i32 = 255, mn: i32 = 255;
    for (let q = 0; q < 6; q++) { const r = q == 0 ? r0 : q == 1 ? r1 : q == 2 ? r2 : q == 3 ? r3 : q == 4 ? r4 : r5, d = v - <i32>load<u8>(r + p), a = d > 0 ? d : 0, b = d < 0 ? -d : 0; if (a < mp) mp = a; if (b < mn) mn = b; }
    store<u8>(dp + p, <u8>mp); store<u8>(dn + p, <u8>mn); if (mp > 14) { store<i32>(hp + (<usize>nP << 2), p); nP++; } if (mn > 14) { store<i32>(hn + (<usize>nN << 2), p); nN++; } }
  store<i32>(cnt, nP); store<i32>(cnt + 4, nN);
}

// 解碼出來的亮度層（Y）→ 轉正的灰階（traj_ui.js 的 yGray）：查表（有限範圍 16–235 → 0–255）＋旋轉。照目的地一列一列寫。
export function gray(src: usize, st: i32, w0: i32, h0: i32, rot: i32, dst: usize, lut: usize): void {
  if (rot == 0) { for (let y = 0; y < h0; y++) { const s = src + <usize>(y * st), d = dst + <usize>(y * w0); for (let x = 0; x < w0; x++) store<u8>(d + x, load<u8>(lut + load<u8>(s + x))); } return; }
  if (rot == 180) { for (let y = 0; y < h0; y++) { const s = src + <usize>(y * st), d = dst + <usize>((h0 - 1 - y) * w0 + w0 - 1); for (let x = 0; x < w0; x++) store<u8>(d - x, load<u8>(lut + load<u8>(s + x))); } return; }
  const Wd = h0, Hd = w0, B = 32; // 90／270：目的地一次做 32 欄，來源只碰 32 列
  for (let x0 = 0; x0 < Wd; x0 += B) { const x1 = x0 + B < Wd ? x0 + B : Wd;
    for (let dy = 0; dy < Hd; dy++) { const d = dst + <usize>(dy * Wd);
      if (rot == 90) { for (let dx = x0; dx < x1; dx++) store<u8>(d + dx, load<u8>(lut + load<u8>(src + <usize>((h0 - 1 - dx) * st + dy)))); }
      else { for (let dx = x0; dx < x1; dx++) store<u8>(d + dx, load<u8>(lut + load<u8>(src + <usize>(dx * st + (w0 - 1 - dy))))); } } }
}
