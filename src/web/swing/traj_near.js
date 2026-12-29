/* 近的球（室內切球、短切；scripts/traj/near.py 搬過來）：球離鏡頭近、大、慢，飛零點幾秒就進網子。
   1. 在球的位置附近找到球座上的球，量它什麼時候不見（姿勢抓的擊球時間切球會差到 1 秒）
   2. 之後每一格和「擊球前」「落地後」的畫面都不同的一團＝在飛的球
   3. 任兩團定一條物理軌跡（從球座出發、重力已知），挑最多格對得上的
   畫格可以只給球附近那一塊（a.nearG、a.nearTs、a.nearOff＝那一塊左上角在整張畫面的位置），要涵蓋擊球前 2 秒到後 1.6 秒。 */
/* 包成一個函式放進 SWING.tjMods：網頁把這幾段的原始碼丟進 Worker 執行（算的時候畫面不會停住），node 測試照舊直接執行 */
(SWING.tjMods = SWING.tjMods || []).push(function () {
  const TJ = SWING.traj, G_ = 9.81;
  const pctl = (arr, q) => { const b = Float32Array.from(arr).sort(), n = b.length; if (!n) return 0; const r = q / 100 * (n - 1), lo = Math.floor(r), hi = Math.min(n - 1, lo + 1); return b[lo] + (b[hi] - b[lo]) * (r - lo); };
  const med = a => pctl(a, 50);
  /* 球座上的球：中心比外圈亮（或暗）的對比隨時間；回傳修正的位置、離開的那一格 */
  const tee = (G, ts, W, H, bx, by, r) => {
    let best = null; const R3 = 3 * r, inn = [], out = [];
    for (let dy = -R3; dy <= R3; dy++) for (let dx = -R3; dx <= R3; dx++) { const rr = Math.hypot(dx, dy); if (rr <= 0.7 * r) inn.push(dy * W + dx); else if (rr > 1.6 * r && rr < 3 * r) out.push(dy * W + dx); }
    const __runs = (R, pred) => { const o = []; for (let dy = -R; dy <= R; dy++) { let s = null; for (let dx = -R; dx <= R + 1; dx++) { const on = dx <= R && pred(Math.hypot(dx, dy)); if (on && s == null) s = dx; if (!on && s != null) { o.push(dy, s, dx); s = null; } } } return o; }; const innR = __runs(R3, rr => rr <= 0.7 * r), outR = __runs(R3, rr => rr > 1.6 * r && rr < 3 * r), wx0 = Math.max(0, Math.trunc(bx) - 5 * r), wx1 = Math.min(W, Math.trunc(bx) + 5 * r + 1), wy0 = Math.max(0, Math.trunc(by) - 5 * r), wy1 = Math.min(H, Math.trunc(by) + 5 * r + 1), ww = wx1 - wx0 + 1, wh = wy1 - wy0; if (ww < 2 || wh < 1) return null;
    const PS = G.map(g => { const P = new Int32Array(ww * wh); for (let y = 0; y < wh; y++) { let s = 0; const o = (y + wy0) * W + wx0, q = y * ww; for (let x = 0; x < ww - 1; x++) { s += g[o + x]; P[q + x + 1] = s; } } return P; }), RS = (P, x0, y0, R) => { let s = 0; for (let k = 0; k < R.length; k += 3) { const q = (y0 + R[k] - wy0) * ww + x0 - wx0; s += P[q + R[k + 2]] - P[q + R[k + 1]]; } return s; };
    for (let dy = -2 * r; dy <= 2 * r; dy += 2) for (let dx = -2 * r; dx <= 2 * r; dx += 2) {
      const x0 = Math.trunc(bx) + dx, y0 = Math.trunc(by) + dy; if (x0 - R3 < 0 || y0 - R3 < 0 || x0 + R3 >= W || y0 + R3 >= H) continue; const c = new Float32Array(G.length), p0 = y0 * W + x0;
      for (let i = 0; i < G.length; i++) c[i] = RS(PS[i], x0, y0, innR) / inn.length - RS(PS[i], x0, y0, outR) / out.length;
      const sp = pctl(c.map(Math.abs), 92); if (!best || sp > best[0]) best = [sp, x0, y0, c];
    }
    if (!best) return null; let c = best[3]; const sg = pctl(c, 92) >= -pctl(c, 8) ? 1 : -1; c = c.map(v => v * sg); const hi = pctl(c, 92), lo = pctl(c, 8); if (hi - lo < 20) return null;
    /* 「球還在」的門檻：從最低往上 15%（至少 5），不用中間值——站姿時桿頭放在球後面，最高值被撐大，中間值會把球還在的那幾格當成不在（#342） */ const on = Array.from(c).map(v => v > lo + Math.max(5, 0.15 * (hi - lo))), d = []; for (let i = 1; i < ts.length; i++) d.push(ts[i] - ts[i - 1]); const fd = med(d), n = Math.max(3, Math.floor(0.15 / fd)), cand = [];
    for (let i = n; i < c.length - n; i++) { let a = 0, b = false; for (let k = i - n; k < i; k++) if (on[k]) a++; for (let k = i; k < i + n; k++) if (on[k]) b = true; if (a / n > 0.8 && !b) cand.push(i); }
    if (!cand.length) return null; let i = cand[0]; cand.forEach(k => { if (Math.abs(ts[k]) < Math.abs(ts[i])) i = k; }); return { x0: best[1], y0: best[2], i0: i, sg, con: hi - lo, c };
  };
  TJ.tee = tee;
  /* 知道球大約什麼時候離開（找揮桿時看過，時間 0）：那個位置的亮度差掉到上桿那段時間（桿頭不在旁邊，只有球）的一半以下、而且連三格都是，就是離開的那一格。
     上面 tee() 的 15% 門檻在這裡會晚一兩格（球剛起飛的殘影、桿頭跟著掃過去都還算「在」），出手時間晚兩格球速就多兩三成（2026-12-22） */
  /* 知道那顆球在哪裡（hitchk.js 找到的，差不到一個球）：在它旁邊挑上桿那段時間最亮的位置，回傳那裡的亮度差隨時間（中心減外圈，不用積分表：只量幾十個位置）。
     tee() 要「前面大多在、後面完全沒有」才認，擊球之後桿頭、草皮飛過去就認不出來（2026-12-22 練習場草地兩桿） */
  TJ.teeAt = (G, ts, W, H, x, y, r) => { const R3 = 3 * r, inn = [], out = []; for (let dy = -R3; dy <= R3; dy++) for (let dx = -R3; dx <= R3; dx++) { const rr = Math.hypot(dx, dy); if (rr <= 0.7 * r) inn.push(dy * W + dx); else if (rr > 1.6 * r && rr < 3 * r) out.push(dy * W + dx); }
    const con = (g, p) => { let a = 0, b = 0; for (const q of inn) a += g[p + q]; for (const q of out) b += g[p + q]; return a / inn.length - b / out.length; }, pre = []; for (let i = 0; i < ts.length; i++) if (G[i] && ts[i] > -0.5 && ts[i] < -0.12) pre.push(i); if (pre.length < 4) return null; const P = pre.filter((v, i) => i % 2 === 0);
    let best = null; for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) { const xx = Math.round(x) + dx, yy = Math.round(y) + dy; if (xx - R3 < 0 || yy - R3 < 0 || xx + R3 >= W || yy + R3 >= H) continue; const m = med(P.map(i => con(G[i], yy * W + xx))); if (!best || m > best[0]) best = [m, xx, yy]; }
    if (!best || best[0] < 15) return null; const c = Float32Array.from(G, g => con(g, best[2] * W + best[1])), i0 = TJ.leave(c, ts); return i0 > 0 ? { x0: best[1], y0: best[2], i0, sg: 1, con: best[0], c } : null; };
  TJ.leave = (c, ts) => { const L = [], n = c.length; for (let i = 0; i < n; i++) if (ts[i] > -0.5 && ts[i] < -0.12) L.push(c[i]); if (L.length < 4) return -1; const h = 0.5 * med(L); if (!(h > 4)) return -1; for (let i = 1; i < n - 3; i++) if (ts[i] > -0.17 && ts[i] < 0.17 && c[i] < h && c[i + 1] < h && c[i + 2] < h) return c[i - 1] >= h ? i : -1; return -1; };
  /* 自動找球座上的球（網頁沒有人工標的球位）：guess＝從站姿推的位置。「擊球前有、擊球後 1 秒不見了」的一小團（中心圓減外圈），離推的位置越近越好；
     再和錄影前找到的球（alt）一起，用「那裡的對比有沒有在擊球前後消失」確認，取明顯的。離線對 79 桿：87% 落在球上（0.03 個站姿高度內） */
  TJ.teeFind = (G, ts, W, H, guess, h, alt, o) => {
    /* o（切球：姿勢抓的擊球時間會差到 1 秒）：pre＝站姿那一格前後的時間範圍、post＝拿來比的「之後」、dep＝球離開的時間可以落在哪個範圍 */
    o = o || {}; const pr = o.pre || [-0.6, -0.3], tp = o.post == null ? 1.0 : o.post, dr = o.dep || [-0.6, 1.0], pre = [], iPost = []; let jb = -1, bd = 1e9; ts.forEach((t, i) => { if (!G[i]) return; if (t > pr[0] && t < pr[1]) pre.push(i); if (Math.abs(t - tp) < bd) { bd = Math.abs(t - tp); jb = i; } }); const P = pre.slice(-6); if (P.length < 2 || jb < 0 || ts[jb] < tp - 0.5) return null; [jb - 1, jb, jb + 1].forEach(i => { if (i >= 0 && i < G.length && G[i]) iPost.push(i); });
    const rb = Math.max(3, 0.011 * h), R = Math.floor(0.22 * h), k1 = Math.ceil(rb), x0 = Math.trunc(guess[0]), y0 = Math.trunc(guess[1]), M = 3 * k1, xa = Math.max(0, x0 - R - M), xb = Math.min(W, x0 + R + M + 1), ya = Math.max(0, y0 - R - M), yb = Math.min(H, y0 + R + M + 1), w = xb - xa, hh = yb - ya; if (w < 4 * M || hh < 4 * M) return null;
    const D = new Float32Array(w * hh), v = new Float32Array(8), m5 = (L, p) => { const n = L.length; for (let k = 0; k < n; k++) v[k] = G[L[k]][p]; for (let i = 1; i < n; i++) { const x = v[i]; let j = i - 1; while (j >= 0 && v[j] > x) { v[j + 1] = v[j]; j--; } v[j + 1] = x; } return n & 1 ? v[n >> 1] : (v[(n >> 1) - 1] + v[n >> 1]) / 2; };
    for (let y = 0; y < hh; y++) for (let x = 0; x < w; x++) { const p = (y + ya) * W + x + xa; D[y * w + x] = Math.abs(m5(P, p) - m5(iPost, p)); }
    const inn = [], out = []; for (let dy = -M; dy <= M; dy++) for (let dx = -M; dx <= M; dx++) { const rr = Math.hypot(dx, dy); if (rr <= 0.8 * rb) inn.push(dy * w + dx); else if (rr > 1.6 * rb && rr < 3 * rb) out.push(dy * w + dx); }
    const __runs = (R, pred) => { const o = []; for (let dy = -R; dy <= R; dy++) { let s = null; for (let dx = -R; dx <= R + 1; dx++) { const on = dx <= R && pred(Math.hypot(dx, dy)); if (on && s == null) s = dx; if (!on && s != null) { o.push(dy, s, dx); s = null; } } } return o; }; const innR = __runs(M, rr => rr <= 0.8 * rb), outR = __runs(M, rr => rr > 1.6 * rb && rr < 3 * rb), w1 = w + 1, PD = new Float64Array(w1 * hh); for (let y = 0; y < hh; y++) { let s = 0; for (let x = 0; x < w; x++) { s += D[y * w + x]; PD[y * w1 + x + 1] = s; } } const RS = (x, y, R) => { let s = 0; for (let k = 0; k < R.length; k += 3) { const q = (y + R[k]) * w1 + x; s += PD[q + R[k + 2]] - PD[q + R[k + 1]]; } return s; };
    let best = null; for (let y = M; y < hh - M; y++) for (let x = M; x < w - M; x++) { const gx = x + xa, gy = y + ya, dd = Math.hypot(gx - guess[0], gy - guess[1]); if (dd > R) continue; const p = y * w + x; const c = RS(x, y, innR) / inn.length - RS(x, y, outR) / out.length, sc = c * Math.exp(-0.5 * Math.pow(dd / h / 0.12, 2)); if (!best || sc > best[2]) best = [gx, gy, sc, c]; }
    if (!best) return null; const res = { ball: [best[0], best[1]], how: "loc", con: best[3], dep: null }, cands = [["loc", best[0], best[1]]]; if (alt) cands.push(["found", alt[0], alt[1]]); let bt = null;
    for (const [nm, x, y] of cands) { const __k = [x, y, Math.floor(rb), G.length, ts[0]].join(), __m = G.__tee || (Object.defineProperty(G, "__tee", { value: new Map(), enumerable: false }), G.__tee); if (!__m.has(__k)) __m.set(__k, tee(G, ts, W, H, x, y, Math.floor(rb))); const q = __m.get(__k) && Object.assign({}, __m.get(__k)); if (q && ts[q.i0] > dr[0] && ts[q.i0] < dr[1] && (!bt || q.con > bt[1].con)) bt = [nm, q]; }
    if (bt) { res.q = bt[1]; res.ball = [bt[1].x0, bt[1].y0]; res.how = bt[0] + "+tee"; res.dep = ts[bt[1].i0]; res.teeCon = bt[1].con; } return res;
  };
  /* 手拿著拍的：挑到的那顆球其實還在原地（2026-12-29，docs/2026-12/2026-12-29_旁邊一堆球.md）。
     teeFind 比的是「擊球前」和「1 秒後」同一個位置：畫面在這一秒裡移了 5–23 像素（球的半徑才 8），球座旁邊沒有動的那堆球全部變成「不見了」，線就從球籃旁邊開始。
     was＝teeFind 挑到的位置。先用球附近的地面量晃動（TJ.shake，只量前後六格）：沒動（腳架）回傳 null；有動就把畫面對回去看那一顆，1 秒後不見了＝挑對了，也回傳 null、照原本的走（一個位元都不變）；
     還在原地才把球附近那一塊每一格搬回擊球前的位置，重新找一次。回傳的位置是整張畫面的 */
  TJ.teeHeld = (G, ts, W, H, guess, h, was) => {
    if (!TJ.shake || !(h > 0) || !was) return null; const near = t => { let b = -1, d = 0.1; ts.forEach((v, i) => { if (G[i] && Math.abs(v - t) < d) { d = Math.abs(v - t); b = i; } }); return b; }, P0 = [-0.55, -0.45, -0.35].map(near).filter(i => i >= 0), P1 = [0.95, 1.0, 1.05].map(near).filter(i => i >= 0), yh = guess[1] + 0.02 * H; if (!P0.length || !P1.length) return null;
    const shakeOf = L => TJ.shake(G, ts, W, H, yh, L), m0 = shakeOf(P0.concat(P1)); if (m0.size < 2) return null; let mv = 0; m0.forEach((d, i) => { const p = TJ.shaken(m0, i, was[0], was[1]); mv = Math.max(mv, Math.hypot(p[0] - was[0], p[1] - was[1])); }); if (mv < 2) return null;
    const rb = Math.max(3, 0.011 * h), R3 = Math.ceil(3 * rb), D = Math.max(3, Math.round(0.9 * rb)) /* 對得不準差幾個像素，在一顆球的範圍裡找 */, con = (i, z) => { const q = TJ.shaken(m0, i, z[0], z[1]); let best = -1e9; for (let v = -D; v <= D; v++) for (let u = -D; u <= D; u++) { let a = 0, n = 0, b = 0, k = 0; const cx = Math.round(q[0]) + u, cy = Math.round(q[1]) + v; if (cx - R3 < 0 || cy - R3 < 0 || cx + R3 >= W || cy + R3 >= H) continue; for (let y = -R3; y <= R3; y += 2) for (let x = -R3; x <= R3; x += 2) { const r = Math.hypot(x, y), g = G[i][(cy + y) * W + cx + x]; if (r <= 0.8 * rb) { a += g; n++; } else if (r > 1.6 * rb && r < 3 * rb) { b += g; k++; } } best = Math.max(best, a / n - b / k); } return best; };
    const c0 = med(P0.map(i => con(i, was))), c1 = med(P1.map(i => con(i, was))); if (!(c0 > 15 && c1 > 0.6 * c0)) return null;
    const m = shakeOf(ts.map((t, i) => i).filter(i => G[i] && ts[i] > -0.75)); if (m.size < 2) return null;
    const M = Math.ceil(0.22 * h + 6 * rb) + 4, x0 = Math.max(0, Math.floor(guess[0] - M)), y0 = Math.max(0, Math.floor(guess[1] - M)), w = Math.min(W, Math.ceil(guess[0] + M)) - x0, hh = Math.min(H, Math.ceil(guess[1] + M)) - y0; if (w < 40 || hh < 40) return null;
    /* 一列切成 32 點一段，每一段的小數位移當成一樣（和 TJ.unshake 同一個做法，差不到 0.05 像素） */
    const C = G.map((g, i) => { const d = g && m.get(i); if (!d) return null; const o = new Uint8Array(w * hh); for (let y = 0; y < hh; y++) for (let k = 0; k < w; k += 32) { const n = Math.min(32, w - k), xm = k + n / 2 + x0, X = k + x0 + d[0] - d[2] * (y + y0 - m.c[1]), Y = y + y0 + d[1] + d[2] * (xm - m.c[0]), ix = Math.max(0, Math.min(W - n - 2, Math.floor(X))), iy = Math.max(0, Math.min(H - 2, Math.floor(Y))), u = Math.max(0, Math.min(256, Math.round((X - ix) * 256))), v = Math.max(0, Math.min(256, Math.round((Y - iy) * 256))), a = (256 - u) * (256 - v) | 0, b = u * (256 - v) | 0, c = (256 - u) * v | 0, e = u * v | 0; let p = iy * W + ix | 0, q = y * w + k | 0; for (const z = q + n | 0; q < z; q = q + 1 | 0, p = p + 1 | 0) o[q] = (g[p] * a + g[p + 1] * b + g[p + W] * c + g[p + W + 1] * e + 32768) >> 16; } return o; });
    const k0 = C.findIndex(g => g); if (k0 < 0) return null; const tf = TJ.teeFind(C.slice(k0), ts.slice(k0), w, hh, [guess[0] - x0, guess[1] - y0], h, null, null); if (!tf) return null;
    tf.ball = [tf.ball[0] + x0, tf.ball[1] + y0]; if (tf.q) { tf.q.x0 += x0; tf.q.y0 += y0; tf.q.i0 += k0; if (k0) { const c = new Float32Array(k0 + tf.q.c.length); c.fill(tf.q.c[0]); c.set(tf.q.c, k0); tf.q.c = c; } } /* 新找到的要真的在擊球那一刻離開，而且是亮的（不是球的影子） */ if (!tf.q || !(med(P0.map(i => con(i, tf.ball))) > 15) || !(tf.dep > -0.1 && tf.dep < 0.2) || Math.hypot(tf.ball[0] - was[0], tf.ball[1] - was[1]) < 2 * rb) return null; tf.held = +mv.toFixed(1); return tf;
  };
  const K10 = (() => { const k = 9, a = new Float32Array(k); let s = 0; for (let i = 0; i < k; i++) { a[i] = Math.exp(-(i - 4) * (i - 4) / 2); s += a[i]; } return a.map(v => v / s); })();
  const r101 = (i, n) => { while (i < 0 || i >= n) i = i < 0 ? -i : 2 * n - 2 - i; return i; };
  /* 離開之後每一格的候選：和擊球前、落地後的參考畫面都不同的一團。每列 格、t、x、y、面積、長寬比、正負、峰值 */
  const blobs = (G, ts, W, H, i0, bx, by, r, h, fd) => {
    const T = G.length, refs = [0.10, 0.18, 0.26].map(d => G[Math.max(0, i0 - Math.floor(d / fd))]).concat([0.9, 1.05, 1.2].map(d => G[Math.min(T - 1, i0 + Math.floor(d / fd))]));
    const x0 = Math.floor(Math.max(0, bx - 0.7 * h)), x1 = Math.floor(Math.min(W, bx + 0.7 * h)), y0 = Math.floor(Math.max(0, by - 1.5 * h)), y1 = Math.floor(Math.min(H, by + 0.12 * h)), w = x1 - x0, hh = y1 - y0, n = w * hh, out = []; if (w < 12 || hh < 12) return out;
    const nb = TJ.fc && TJ.fc.nearInit ? TJ.fc.nearInit(G, W, x0, y0, w, hh, refs) : null, dp = nb ? nb.dp : new Float32Array(n), dn = nb ? nb.dn : new Float32Array(n), tb = new Float32Array(n), bl = new Float32Array(n), lab = new Uint8Array(n), stk = new Int32Array(n), rsv = new Float64Array(n), rst = new Int32Array(n); let rid = 0;
    for (let k = i0; k < Math.min(T, i0 + Math.floor(0.75 / fd)); k++) {
      const g = G[k]; let hotP = [], hotN = [], wD = nb && nb.live ? nb.diff(g) : null, wQ = null; if (wD && nb.chk) { wQ = nb.snap(wD); wD = null; }
      if (wD) { hotP = wD[0]; hotN = wD[1]; } else for (let y = 0; y < hh; y++) { const o = (y + y0) * W + x0; for (let x = 0; x < w; x++) { const v = g[o + x]; let mp = 255, mn = 255; for (let q = 0; q < 6; q++) { const d = v - refs[q][o + x]; if (d > 0) { if (d < mp) mp = d; mn = 0; } else { mp = 0; if (-d < mn) mn = -d; } if (!mp && !mn) break; } dp[y * w + x] = mp; dn[y * w + x] = mn; if (mp > 14) hotP.push(y * w + x); if (mn > 14) hotN.push(y * w + x); } }
      if (wQ !== null) nb.same(wQ, hotP, hotN);
      for (const [sg, d, hot] of [[1, dp, hotP], [-1, dn, hotN]]) {
        if (!hot.length) continue;
        /* 模糊（σ 1）只算亮點附近 4 像素內：別的地方不可能過門檻 */
        rid++; const L = [], todo = []; for (const p of hot) { const y = (p / w) | 0, x = p - y * w; for (let yy = Math.max(0, y - 4); yy <= Math.min(hh - 1, y + 4); yy++) for (let xx = Math.max(0, x - 4); xx <= Math.min(w - 1, x + 4); xx++) { const q = yy * w + xx; if (lab[q] !== 9) { lab[q] = 9; todo.push(q); } } }
        for (const q of todo) { const y = (q / w) | 0, x = q - y * w; let s = 0; for (let ky = -4; ky <= 4; ky++) { const yo = r101(y + ky, hh) * w, c = yo + x; let rs; if (rst[c] === rid) rs = rsv[c]; else { rs = 0; for (let kx = -4; kx <= 4; kx++) rs += K10[kx + 4] * d[yo + r101(x + kx, w)]; rsv[c] = rs; rst[c] = rid; } s += K10[ky + 4] * rs; } bl[q] = s; if (s > 14) { lab[q] = 1; L.push(q); } else lab[q] = 0; }
        for (const p0 of L) {
          if (lab[p0] !== 1) continue; let sp = 0, a = 0, sx = 0, sy = 0, bx0 = w, bx1 = 0, by0 = hh, by1 = 0, pk = 0; stk[sp++] = p0; lab[p0] = 2;
          while (sp) { const p = stk[--sp], y = (p / w) | 0, x = p - y * w; a++; sx += x; sy += y; if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y; if (bl[p] > pk) pk = bl[p]; for (let dy = -1; dy <= 1; dy++) { const yy = y + dy; if (yy < 0 || yy >= hh) continue; for (let dx = -1; dx <= 1; dx++) { const xx = x + dx; if (xx < 0 || xx >= w) continue; const q = yy * w + xx; if (lab[q] === 1) { lab[q] = 2; stk[sp++] = q; } } } }
          const bw = bx1 - bx0 + 1, bh = by1 - by0 + 1; if (a < 5 || a > 12 * Math.PI * r * r || Math.max(bw, bh) > 9 * r) continue; out.push([k, ts[k] - ts[i0], sx / a + x0, sy / a + y0, a, Math.max(bw, bh) / Math.max(1, Math.min(bw, bh)), sg, pk]);
        }
      }
    }
    return out;
  };
  const pred = (p, t, e) => { const den = 1 + p[2] * t; return [p[0] * t / den, (p[1] * t + e * t * t) / den]; };
  /* B：候選（座標相對球座）[格, t, U, Y, 面積, 長寬比, 峰值]。回傳最好的 (a,b,c)、對得上的候選 */
  const ransac = (B, e, fd, r, h, rand, late) => {
    let best = null; const n = B.length, tol0 = Math.max(4, 0.7 * r, fd > 0.025 ? 0.014 * h : 0), RB = B.map(b => Math.sqrt(b[4] / Math.PI)), WT = B.map(b => Math.min(2, Math.max(0.3, b[6] / 40))), fr = B.map(b => b[0] | 0), fmax = Math.max(...fr) + 1, ww = new Float32Array(fmax), st = new Int32Array(fmax), es = new Uint8Array(fmax), U = Float64Array.from(B, b => b[2]), Y = Float64Array.from(B, b => b[3]), AS = Float64Array.from(B, b => b[5]), TL = Float64Array.from(B, b => Math.max(tol0, 0.03 * Math.hypot(b[2], b[3]))); let stamp = 0;
    /* 算快一點（2026-12-25，結果逐位元一樣；swing_cfg.tjNearFast: false 回到原本的寫法）：球場上草地的小點一格幾百個、一共上萬個，原本每一條試的線都把全部的點看一遍（一桿 4800 萬條 × 上萬點，最慢的一桿 11 秒）。
       同一格的點時間一樣，所以一條線在那一格只有一個位置：每一格的點先照左右排好，只看那個位置附近的（容許的誤差最多是 max(tol0, 離球座的 3%)，所以查的範圍照預測的位置離球座多遠算）；對得上的點照原本的順序加分。
       兩兩配對也只看時間對的那幾格。點不是一格一格排好的、同一格的時間不一樣，就用原本的寫法 */
    let fast = !TJ.nearSlow && n > 64; const gs = new Int32Array(fmax + 1), ord = new Int32Array(n), Us = new Float64Array(n), ordY = new Int32Array(n), Ys = new Float64Array(n), tF = new Float64Array(fmax), hitJ = new Int32Array(n); if (fast) { for (let j = 1; j < n && fast; j++) if (fr[j] < fr[j - 1] || (fr[j] === fr[j - 1] && B[j][1] !== B[j - 1][1])) fast = false; if (fast && fr[0] < 0) fast = false; }
    if (fast) { for (let j = 0; j < n; j++) gs[fr[j] + 1]++; for (let f = 0; f < fmax; f++) gs[f + 1] += gs[f]; for (let f = 0; f < fmax; f++) { const a0 = gs[f], a1 = gs[f + 1]; if (a1 === a0) continue; const ix = []; for (let j = a0; j < a1; j++) ix.push(j); ix.sort((x, y) => U[x] - U[y] || x - y); for (let k = 0; k < ix.length; k++) { ord[a0 + k] = ix[k]; Us[a0 + k] = U[ix[k]]; } ix.sort((x, y) => Y[x] - Y[y] || x - y); for (let k = 0; k < ix.length; k++) { ordY[a0 + k] = ix[k]; Ys[a0 + k] = Y[ix[k]]; } } }
    /* 容許的誤差跟著離球座的距離放寬：簡化的式子（沒有阻力、尺度照人估）飛遠了會差到十幾像素 */
    const okAt = (p, t, j) => { if (t[j] <= 0) return false; const den = 1 + p[2] * t[j], u = p[0] * t[j] / den, y = (p[1] * t[j] + e * t[j] * t[j]) / den; if (Math.hypot(u - B[j][2], y - B[j][3]) >= TL[j]) return false; const rat = RB[j] / (r / den); return rat > 0.45 && rat < (t[j] < 0.1 ? 5 : 3) && (t[j] < 0.12 || B[j][5] < 2.1); };
    /* 每秒 30 格時球第一格就飛了上百像素，離開的時間差四分之一格就對不上，所以切細一點 */
    for (const dt of (late ? [-1.75, -1.5, -1.25] : []).concat(fd > 0.025 ? [-1, -0.75, -0.5, -0.25, 0] : [-1, -0.5, 0])) { /* late（球離開的那一格是照 TJ.leave 找的，已經沒有晚的問題）：那一格球可能只動了一點點，出手的時間要能落在那一格之後，不然頭幾格對不上（差到 18 像素） */
      const t = B.map(b => b[1] + (1 + dt) * fd), tA = Float64Array.from(t); let pr = [];
      /* 一格常有幾十個小點，兩兩一對有幾十萬對，隨機抽 6000 對大多抽不到球，同一桿差一格就換一條線、跟到草皮（2026-12-22，1221 1356 第 4 桿）。先用算式篩過再抽：兩點的上下定出 c 和 b，再看大小、左右對不對得上（條件和下面解出來之後的一樣，只是先算便宜的） */
      const uT = Float64Array.from(t, (v, i) => (v > 0 ? U[i] / v : 0)), yT = Float64Array.from(t, (v, i) => (v > 0 ? Y[i] / v - e * v : 0)), okS = (i, c) => { const q = RB[i] * (1 + c * tA[i]) / r; return q > 0.4 && q < (tA[i] < 0.1 ? 5.5 : 3.3) && (tA[i] < 0.12 || AS[i] < 2.1); };
      const pOk = (i, j) => { const dY = Y[j] - Y[i]; if (dY > -1 && dY < 1) return true; const N = yT[i] - yT[j]; if (N === 0 || (N > 0) !== (dY > 0)) return false; const c = N / dY; if (!(c > 0.03 && c < 13)) return false; const b = yT[i] + c * Y[i]; if (!(b < -0.13 * h)) return false; const a = uT[i] + c * U[i]; if (Math.abs(a) > 1.5 * -b || Math.abs(a * tA[j] / (1 + c * tA[j]) - U[j]) > 1.5 * TL[j]) return false; return okS(i, c) && okS(j, c); };
      if (fast) { /* 同一格的點時間一樣：c 在 0.03–13 之間，換成那一格裡「上下在哪一段」（c 對 Y 是單調的），只看那一段和上下差不到 1 像素的；範圍放寬一點，過不過關照原本的式子算，照原本的順序收 */
        for (let f = 0; f < fmax; f++) tF[f] = gs[f + 1] > gs[f] ? tA[gs[f]] : NaN;
        for (let i = 0; i < n; i++) { const ti = tA[i]; if (ti >= 0.3 || ti <= 0) continue; const Yi = Y[i], bas = i * 65536; for (let f = 0; f < fmax; f++) { const a0 = gs[f], a1 = gs[f + 1]; if (a1 === a0) continue; const tj = tF[f], d0 = tj - ti; if (!(d0 > 1.5 * fd && d0 < 0.3)) continue; const A = yT[i] + e * tj, ya = (A + 0.03 * Yi) / (1 / tj + 0.03), yb = (A + 13 * Yi) / (1 / tj + 13); let m = 0;
          if (!(ya - yb < 1e9 && yb - ya < 1e9)) { for (let j = a0; j < a1; j++) if (pOk(i, j)) pr.push(bas + j); continue; }
          let lo = ya < yb ? ya : yb, hi = ya < yb ? yb : ya; lo -= 0.5 + 1e-3 * Math.abs(lo); hi += 0.5 + 1e-3 * Math.abs(hi); let l2 = Yi - 1.5, h2 = Yi + 1.5; if (l2 <= hi && h2 >= lo) { if (l2 < lo) lo = l2; if (h2 > hi) hi = h2; l2 = 1; h2 = 0; }
          for (let pass = 0; pass < 2; pass++) { const L = pass ? l2 : lo, Hh = pass ? h2 : hi; if (L > Hh) continue; let x = a0, z = a1; while (x < z) { const c = (x + z) >> 1; if (Ys[c] < L) x = c + 1; else z = c; } for (; x < a1 && Ys[x] <= Hh; x++) { const j = ordY[x]; if (pOk(i, j)) hitJ[m++] = j; } }
          if (m > 1) hitJ.subarray(0, m).sort(); for (let k = 0; k < m; k++) pr.push(bas + hitJ[k]); } } }
      else for (let i = 0; i < n; i++) { const ti = tA[i]; if (ti >= 0.3 || ti <= 0) continue; for (let j = 0; j < n; j++) { const d = tA[j] - ti; if (!(d > 1.5 * fd && d < 0.3)) continue; if (pOk(i, j)) pr.push(i * 65536 + j); } }
      if (!pr.length) continue; const MAXP = 6000; if (pr.length > MAXP) { for (let i = 0; i < MAXP; i++) { const j = i + Math.floor(rand() * (pr.length - i)), x = pr[i]; pr[i] = pr[j]; pr[j] = x; } pr = pr.slice(0, MAXP); }
      for (const q of pr) {
        const I = (q / 65536) | 0, J = q % 65536, rows = [], y = []; for (const K of [I, J]) { rows.push([-t[K], 0, B[K][2] * t[K]]); y.push(-B[K][2]); rows.push([0, -t[K], B[K][3] * t[K]]); y.push(e * t[K] * t[K] - B[K][3]); }
        const p = TJ.lstsq(rows, y, 3, 1e-6); if (!p || !(p[2] > 0.05 && p[2] < 12 && p[1] < -0.15 * h && Math.abs(p[0]) < 1.3 * Math.abs(p[1]))) continue;
        /* 大小要對：球越遠越小；一格只算一次；要從很早就對得上（頭 0.12 秒內至少兩格） */
        let nf = 0, ne = 0, sc = 0; const pa = p[0], pb = p[1], pc = p[2]; stamp++;
        if (fast) { let m = 0; for (let f = 0; f < fmax; f++) { const a0 = gs[f], a1 = gs[f + 1]; if (a1 === a0) continue; const tj = tF[f]; if (tj <= 0) continue; const den = 1 + pc * tj, u = pa * tj / den, yv = (pb * tj + e * tj * tj) / den, Rm = Math.max(tol0, 0.0312 * Math.hypot(u, yv)) + 0.01, lo = u - Rm, hi = u + Rm; let x = a0, z = a1; while (x < z) { const c = (x + z) >> 1; if (Us[c] < lo) x = c + 1; else z = c; }
            for (; x < a1 && Us[x] <= hi; x++) { const j = ord[x], du = u - U[j], tl = TL[j]; if (du >= tl || du <= -tl) continue; const dy = yv - Y[j]; if (du * du + dy * dy >= tl * tl) continue; const rat = RB[j] * den / r; if (!(rat > 0.45 && rat < (tj < 0.1 ? 5 : 3) && (tj < 0.12 || AS[j] < 2.1))) continue; hitJ[m++] = j; } }
          if (m > 1) hitJ.subarray(0, m).sort(); for (let k = 0; k < m; k++) { const j = hitJ[k], tj = tA[j], f = fr[j]; if (st[f] !== stamp) { st[f] = stamp; ww[f] = 0; nf++; es[f] = 0; } if (WT[j] > ww[f]) { sc += WT[j] - ww[f]; ww[f] = WT[j]; } if (tj < 0.13 && !es[f]) { es[f] = 1; ne++; } } }
        else for (let j = 0; j < n; j++) { const tj = tA[j]; if (tj <= 0) continue; const den = 1 + pc * tj, du = pa * tj / den - U[j], tl = TL[j]; if (du >= tl || du <= -tl) continue; const dy = (pb * tj + e * tj * tj) / den - Y[j]; if (du * du + dy * dy >= tl * tl) continue; const rat = RB[j] * den / r; if (!(rat > 0.45 && rat < (tj < 0.1 ? 5 : 3) && (tj < 0.12 || AS[j] < 2.1))) continue; const f = fr[j]; if (st[f] !== stamp) { st[f] = stamp; ww[f] = 0; nf++; es[f] = 0; } if (WT[j] > ww[f]) { sc += WT[j] - ww[f]; ww[f] = WT[j]; } if (tj < 0.13 && !es[f]) { es[f] = 1; ne++; } }
        if (nf < 4 || ne < 2) continue; if (!best || sc > best[0]) best = [sc, p, dt];
      }
    }
    if (!best) return null; let p = best[1]; const dt = best[2], t = B.map(b => b[1] + (1 + dt) * fd); let sel = [];
    for (let it = 0; it < 3; it++) {
      const byF = new Map(); for (let j = 0; j < n; j++) { const q = pred(p, t[j], e), d = Math.hypot(q[0] - B[j][2], q[1] - B[j][3]), c = byF.get(fr[j]); if (!c || d < c[0]) byF.set(fr[j], [d, j]); }
      sel = []; Array.from(byF.keys()).sort((a, b) => a - b).forEach(f => { const j = byF.get(f)[1]; if (okAt(p, t, j)) sel.push(j); }); if (sel.length < 4) return null;
      const rows = [], y = []; sel.forEach(j => { rows.push([-t[j], 0, B[j][2] * t[j]]); y.push(-B[j][2]); rows.push([0, -t[j], B[j][3] * t[j]]); y.push(e * t[j] * t[j] - B[j][3]); }); const s = TJ.lstsq(rows, y, 3, 1e-12); if (!s) return null; p = s;
    }
    let w = 0; sel.forEach(j => { w += WT[j]; }); return { p, dt, sel, t, w };
  };
  TJ.nearRansac = ransac;
  /* 碰到東西之前的自由飛行（使用者 2026-12-22：室內球打到牆會彈回來，不要被彈回來的影響，看起飛的速度和角度就好）。
     P：追到的點 [秒（相對離開的那一格）, x, y（相對球座）]，照時間排。自由飛行（只有重力）在畫面上是 U(1+ct)=at、Y(1+ct)=bt+et²；出手的時間（那一格前後不到一格）一起找。
     從頭開始一點一點加長，量「到這一點為止」配得多準：還在飛的時候誤差一直是一兩個像素，一碰到牆、球袋、網子、地面，方向和速度突然改變，誤差馬上跳上去。
     取誤差還在 s 以內、最長的那一段；後面至少兩點離這條線超過 2s 才當成碰到東西。整條都配得好就不切，連開頭都配不好（手拿著晃、點太亂）也不切。回傳 { k（留幾點）, t（出手的時間，秒）, rms, hit } */
  const flyFit = (P, k, e, t0) => { let g = null, p = null, w = null; for (let it = 0; it < 3; it++) { const rows = [], y = []; for (let i = 0; i < k; i++) { const t = P[i][0] - t0, q = w ? w[i] : 1; if (t <= 0.004) return null; rows.push([-t * q, 0, P[i][1] * t * q]); y.push(-P[i][1] * q); rows.push([0, -t * q, P[i][2] * t * q]); y.push((e * t * t - P[i][2]) * q); } p = TJ.lstsq(rows, y, 3, 1e-9); if (!p) return null; w = []; for (let i = 0; i < k; i++) w.push(1 / Math.max(0.3, 1 + p[2] * (P[i][0] - t0))); }
    let s = 0; const d = []; for (let i = 0; i < P.length; i++) { const q = pred(p, P[i][0] - t0, e), r = Math.hypot(q[0] - P[i][1], q[1] - P[i][2]); d.push(r); if (i < k) s += r * r; } g = { p, t0, rms: Math.sqrt(s / k), d }; return g; };
  TJ.freeFlight = (P, e, fd, s) => { const n = P.length, at = k => { let b = null; for (let q = -1; q <= 0.95; q += 0.1) { const g = flyFit(P, k, e, q * fd); if (g && g.p[2] > 0 && (!b || g.rms < b.rms)) b = g; } return b; };
    for (let k = n; k >= 6; k--) { const g = at(k); if (!g || g.rms > s || g.d[k - 1] > 2 * s) continue; if (k === n) return { k, t: g.t0, rms: g.rms, p: g.p, hit: false }; let far = 0; for (let i = k; i < n; i++) if (g.d[i] > 2 * s) far++; return { k, t: g.t0, rms: g.rms, p: g.p, hit: far >= 2 }; } return null; };
  TJ.near = a => {
    const G = a.nearG || a.G, ts = a.nearTs || a.ts, off = a.nearOff || [0, 0], W = a.nearW || a.W, H = a.nearH || a.H, r = { method: "near", found: false, grade: "-", ok: false, pts: [], S: Math.max(a.W, a.H) / 1280 }, t0 = Date.now();
    if (!a.h || !a.ball) { r.why = "沒有站姿"; return r; } const h = a.h; r.g = { h, pxm: h / 1.55 }; const d = []; for (let i = 1; i < ts.length; i++) d.push(ts[i] - ts[i - 1]); const fd = med(d), rb = Math.floor(Math.max(3, 0.011 * h)), bx = a.ball[0] - off[0], by = a.ball[1] - off[1];
    const tq = (a.teeQ && !a.nearG) ? a.teeQ : tee(G, ts, W, H, bx, by, rb); if (!tq) { r.why = "球座上找不到球"; return r; } if (tq.i0 + Math.floor(0.5 / fd) >= G.length) { r.why = "球離開之後的畫格不夠"; r.dep = ts[tq.i0]; return r; }
    const x0 = tq.x0, y0 = tq.y0, i0 = tq.i0; r.dep = ts[i0]; r.tee = [x0 + off[0], y0 + off[1]]; let B = blobs(G, ts, W, H, i0, x0, y0, rb, h, fd); r.nb = B.length; if (B.length < 4) { r.why = "沒有候選"; return r; }
    B = B.filter(b => Math.hypot(b[2] - x0, b[3] - y0) > 2 * rb); const e = 0.5 * G_ * r.g.pxm; let q = null, Bq = null, seed = 1; const rand = () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    /* 亮的、暗的各配一次，再混在一起配一次，取對得上最多的（球從深色的背景飛進天空，會從比背景亮變成比背景暗） */
    const sF = Math.max(1.6 * r.S, 0.003 * h); /* 還在飛的時候配得多準：球越大（人越近）越不準 */ let ff = null;
    const kF = a.strict ? 6 : 8; /* 自由飛行至少幾格才算數：戶外的草皮、桿頭有時 6、7 格也配得上（1221 1356 第 4 桿） */
    const pick = L => { let q1 = null, B1 = null; for (const sgn of [1, -1, 0]) { const Bs = sgn ? L.filter(b => b[6] === sgn) : L; if (Bs.length < 4) continue; const qq = ransac(Bs.map(b => [b[0], b[1], b[2] - x0, b[3] - y0, b[4], b[5], b[7]]), e, fd, rb, h, rand, !!a.late); if (qq && (!q1 || qq.w > q1.w)) { q1 = qq; B1 = Bs; } } if (!q1) return null; const s1 = q1.sel.slice().sort((i, j) => q1.t[i] - q1.t[j]); return { q: q1, B: B1, s: s1, f: (f => (f && f.k >= kF ? f : null))(TJ.freeFlight(s1.map(j => [B1[j][1], B1[j][2] - x0, B1[j][3] - y0]), e, fd, sF)) }; };
    /* 挑對得上最多的那一串；再看它是不是真的自由飛行（開頭那一段誤差只有一兩個像素）。桿頭送出去也會串成一條、點還比球多（2026-12-22，1216 211907 第 7 桿），但它不照重力飛：室內（a.strict）就拿掉那些點再找一次，最多三次，都不是就不畫。戶外的球小、會飛過天空和草地的交界，配得沒那麼準，照舊用第一次的。
       碰到牆之後的點常常比之前多，整段一起找會挑到「連彈回來都勉強配得上」的那一條、把開頭幾格擠掉；所以另外只看前 0.25、0.4 秒各找一次，取自由飛行最長的 */
    for (const T1 of [9, 0.4, 0.25]) { let Bl = T1 > 1 ? B : B.filter(b => b[1] <= T1);
      for (let it = 0; it < (a.strict && T1 > 1 ? 3 : 1); it++) { const z = pick(Bl); if (!z || ((it || T1 < 1) && z.q.w < 12)) break; if (!q || (z.f && (!ff || z.f.k > ff.k || (z.f.k === ff.k && z.f.rms < ff.rms)))) { q = z.q; Bq = z.B; ff = z.f; } if (z.f) break; const rm = new Set(z.s.map(j => z.B[j])); Bl = Bl.filter(b => !rm.has(b)); } }
    if (!q) { r.why = "配不出軌跡"; return r; } const sel = q.sel.slice().sort((i, j) => q.t[i] - q.t[j]), pts = sel.map(j => [ts[i0] + Bq[j][1], Bq[j][2] + off[0], Bq[j][3] + off[1], Bq[j][7], Bq[j][6]]); let span = 0; pts.forEach(p => { span = Math.max(span, Math.hypot(p[1] - r.tee[0], p[2] - r.tee[1]) / h); });
    Object.assign(r, { ok: true, pts, p: q.p, dtf: q.dt, n2: pts.length, w: q.w, t0: pts[0][0], t1: pts[pts.length - 1][0], fd, span, dur: pts[pts.length - 1][0] - r.dep, tl: r.dep - (1 + q.dt) * fd, ms: Date.now() - t0 }); r.found = pts.length >= 5 && span >= 0.08 && q.w >= 6; r.grade = r.found ? "B" : "-";
    if (!ff && a.strict) { r.found = false; r.why = "不像自由飛行的球"; return r; }
    /* 串線時連彈回來的點一起配，開頭那幾格常常被擠掉；切出自由飛行那一段之後，照這條線把同一段時間裡漏掉的格補回來再配一次，補了更準、更長才用 */
    if (ff && ff.hit) for (let it = 0; it < 2; it++) { const by_ = new Map(), T1 = pts[ff.k - 1][0] - r.dep + 1e-6; for (const b of B) { const t = b[1] - ff.t; if (t <= 0.004 || b[1] > T1) continue; const q = pred(ff.p, t, e), d = Math.hypot(q[0] - (b[2] - x0), q[1] - (b[3] - y0)), c = by_.get(b[0]); if (d < Math.max((b[1] < 0.12 ? 0.03 : 0.014) * h, 4 * r.S) && (!c || d < c[0])) by_.set(b[0], [d, b]); }
      const L = Array.from(by_.values()).map(q => q[1]).sort((p, q) => p[1] - q[1]); if (L.length <= ff.k) break; const old = pts.slice(ff.k); let P2 = null, f2 = null; for (const c of [0, 1]) { /* 第一格常和桿頭黏在一起，配不進去就不要它 */ const Q = L.slice(c).map(b => [ts[i0] + b[1], b[2] + off[0], b[3] + off[1], b[7], b[6]]).concat(old), f = TJ.freeFlight(Q.map(p => [p[0] - ts[i0], p[1] - r.tee[0], p[2] - r.tee[1]]), e, fd, sF); if (f && (!f2 || f.k > f2.k)) { P2 = Q; f2 = f; } } if (!f2 || f2.k <= ff.k) break; ff = f2; pts.length = 0; P2.forEach(p => pts.push(p)); if (!ff.hit) break; }
    if (ff) { r.ff = { k: ff.k, n: pts.length, rms: +ff.rms.toFixed(1), hit: ff.hit ? 1 : 0, t: +ff.t.toFixed(3), at: +(pts[ff.k - 1][0] - r.dep).toFixed(2) }; if (a.noCut !== true) { r.tl = r.dep + ff.t; if (ff.hit) { r.ptsAll = pts; r.pts = pts.slice(0, ff.k); } } }
    return r;
  };
});
SWING.tjMods[SWING.tjMods.length - 1]();
