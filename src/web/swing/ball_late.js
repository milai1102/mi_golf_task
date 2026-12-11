/* 把後面的球找回來（使用者 2026-12-11 19:31–20:42：一開始很快抓不到沒關係，球到最高點附近很清楚、飛得慢，最好追；出手的點和最高點連起來，線就對了；先把彈道畫準）。
   用原始錄影查到的（docs/2026-12/2026-12-11_預測距離.md）：從後面拍，球在畫面上是朝一個點收斂的——
       p(t) = 收斂點 + (球座 − 收斂點) ÷ (1 + k·t)
   而且球常常飛在「人的範圍」裡面（那個範圍把揮桿掃過的地方都算進去），原本每一輪都跳過那一塊，所以後面追不到。
   這裡不靠相機高度、焦距那些假設（實測差很多：手機放得低又仰著拍），直接在畫面上量：
   1. 和擊球前的畫面比（不是和前一格比：球到高處幾乎不動），找「原本沒有、小而亮（或小而暗）」的點，人的範圍裡也找；
   2. 相鄰格子離得近的串起來；
   3. 每一串用上面的式子配（球座固定，收斂點和 k 是配出來的，擊球時間容許差 0.1 秒）：配得上、真的有往收斂點移動的才是球。
      身上的皺摺、桿身的反光、燈下的蟲都不會從球座朝一個點收斂，會被篩掉。
   純計算，掛在 SWING 上，node 也能測（tests/ball_node.js）。 */
SWING.convBall = (frames, W, H, ts, hit, tee, o) => {
  const C = Object.assign({ thr: 14, pk: 26, maxA: 34, maxD: 13, fill: 0.3, link: 0.03, gap: 3, fitN: 24, minN: 6, rms: 0.006, move: 0.015, kMin: 10, kMax: 110, t1: 0.6 }, o || {}), n = frames.length, N = W * H, pre = [];
  for (let i = 0; i < n; i++) if (ts[i] < hit - 0.03) pre.push(i);
  if (pre.length < 2 || !tee) return null;
  const hi = new Uint8Array(N), lo = new Uint8Array(N).fill(255);
  for (const i of pre) { const f = frames[i]; for (let p = 0; p < N; p++) { const v = f[p]; if (v > hi[p]) hi[p] = v; if (v < lo[p]) lo[p] = v; } }
  const yMax = Math.max(4, Math.floor(tee.y - 0.08 * H)), seen = new Uint8Array(N), stack = [], chains = [];
  for (let i = 0; i < n; i++) { if (ts[i] < hit + 0.02) continue; const f = frames[i], cs = []; seen.fill(0);
    for (let y = 2; y < yMax; y++) for (let x = 2; x < W - 2; x++) { const p = y * W + x; if (seen[p]) continue; const v = f[p], sg = v - hi[p] >= C.thr ? 1 : lo[p] - v >= C.thr ? -1 : 0; if (!sg) continue;
      let sx = 0, sy = 0, c = 0, pk = 0, x0 = x, x1 = x, y0 = y, y1 = y, big = false; stack.length = 0; stack.push(p); seen[p] = 1;
      while (stack.length) { const q = stack.pop(), qx = q % W, qy = (q - qx) / W, d = sg > 0 ? f[q] - hi[q] : lo[q] - f[q]; sx += qx; sy += qy; c++; if (d > pk) pk = d; if (qx < x0) x0 = qx; if (qx > x1) x1 = qx; if (qy < y0) y0 = qy; if (qy > y1) y1 = qy; if (c > C.maxA * 6) big = true;
        if (!big) for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const nx = qx + dx, ny = qy + dy; if (nx < 1 || ny < 1 || nx >= W - 1 || ny >= yMax) continue; const r = ny * W + nx; if (seen[r]) continue; const dv = sg > 0 ? f[r] - hi[r] : lo[r] - f[r]; if (dv >= C.thr) { seen[r] = 1; stack.push(r); } } }
      const bw = x1 - x0 + 1, bh = y1 - y0 + 1; if (C.dbg && sx / c > C.dbg[0] * W && sx / c < C.dbg[1] * W && sy / c > C.dbg[2] * H && sy / c < C.dbg[3] * H) console.log('  blob t+' + (ts[i] - hit).toFixed(2), (sx / c / W).toFixed(3), (sy / c / H).toFixed(3), 'a' + c, 'pk' + pk, bw + 'x' + bh, big ? 'BIG' : ''); if (big || c < 2 || c > C.maxA || pk < C.pk || Math.max(bw, bh) > C.maxD || c < C.fill * bw * bh) continue; cs.push({ x: sx / c, y: sy / c, i, sg, a: c, pk }); }
    for (const q of cs) { let best = null, bd = 1e9; for (const ch of chains) { const l = ch[ch.length - 1]; if (l.sg !== q.sg || l.i >= i || i - l.i > C.gap) continue; const d = Math.hypot(q.x - l.x, q.y - l.y) / (i - l.i); if (d <= C.link * H && d < bd) { bd = d; best = ch; } } if (best) best.push(q); else chains.push([q]); } }
  let pick = null;
  for (const full of chains) { const ch = full.filter(q => q.i - full[0].i <= C.fitN); if (ch.length < C.minN || ts[ch[0].i] > hit + C.t1) continue; const a0 = ch[0], aL = ch[ch.length - 1], mv = Math.hypot(aL.x - a0.x, aL.y - a0.y); if (mv < C.move * H) continue; let b = null;
    for (let dl = -0.1; dl <= 0.1001; dl += 1 / 60) { if (ts[a0.i] - hit - dl <= 0.012) continue; for (let k = C.kMin; k <= C.kMax; k += 2) { let sxx = 0, vx = 0, vy = 0; const A = ch.map(q => 1 / (1 + k * (ts[q.i] - hit - dl))); ch.forEach((q, z) => { const u = 1 - A[z]; sxx += u * u; vx += u * (q.x - tee.x * A[z]); vy += u * (q.y - tee.y * A[z]); }); if (sxx < 1e-6) continue; vx /= sxx; vy /= sxx; let ss = 0; ch.forEach((q, z) => { const u = 1 - A[z]; ss += (vx * u + tee.x * A[z] - q.x) ** 2 + (vy * u + tee.y * A[z] - q.y) ** 2; }); const rms = Math.sqrt(ss / ch.length); if (!b || rms < b.rms) b = { rms, k, dl, vx, vy }; } }
    if (!b || b.rms > C.rms * H || b.k <= C.kMin || b.k >= C.kMax) continue; const ex = b.vx - tee.x, ey = b.vy - tee.y, er = Math.hypot(ex, ey) || 1;
    /* 收斂點要在球座上方、離垂直 60° 內、在畫面附近；這一串要真的是朝它靠近 */ if (b.vy > tee.y - 0.1 * H || -ey / er < 0.5 || b.vx < -0.2 * W || b.vx > 1.2 * W || b.vy < -0.2 * H) continue; const d0 = Math.hypot(a0.x - b.vx, a0.y - b.vy), dL = Math.hypot(aL.x - b.vx, aL.y - b.vy); if (dL > d0 * 0.8) continue;
    const sc = ch.length * mv / Math.max(0.5, b.rms); if (!pick || sc > pick.sc) pick = { sc, ch: full, fitN: ch.length, vp: { x: b.vx, y: b.vy }, k: b.k, dl: b.dl, rms: b.rms / H, mv: mv / H }; }
  return pick; };
/* 用找回來的球畫整條線。r：原本的結果（要有球座的位置）。量到的那一段照球真的在的位置畫（前面用配出來的收斂曲線，從球座平滑地接到第一個量到的點）；
   球遠到看不見之後接一段慢慢往下飄到落地的（標 e：算的）。相機的幾何不可靠，所以不算公尺、不寫距離（q.fl.conv＝1，沒有 tg） */
SWING.ballRefine = (r, frames, W, H, ts, hit, box, o) => {
  const t0 = r && (r.o || r.tee); if (!t0) return r; const tee = { x: t0.x * W, y: t0.y * H }, cv = SWING.convBall(frames, W, H, ts, hit, tee, o); if (!cv) return r;
  const fdt = 1 / 30, pts = [], tA = hit + cv.dl, ch = cv.ch, tF = ts[ch[0].i], at = t => { const a = 1 / (1 + cv.k * Math.max(0, t - tA)); return { x: cv.vp.x * (1 - a) + tee.x * a, y: cv.vp.y * (1 - a) + tee.y * a }; };
  for (let t = Math.min(tA, tF - fdt); t < tF - 1e-6; t += fdt / 2) { const p = at(t); pts.push({ t: Math.max(hit, t), x: p.x / W, y: p.y / H, e: 0 }); }
  /* 量到的點：前後各兩點平均一下，去掉抖動 */ ch.forEach((q, z) => { let sx = 0, sy = 0, c = 0; for (let u = Math.max(0, z - 2); u <= Math.min(ch.length - 1, z + 2); u++) { sx += ch[u].x; sy += ch[u].y; c++; } pts.push({ t: ts[q.i], x: sx / c / W, y: sy / c / H, e: 0 }); });
  const L = ch[ch.length - 1], Lp = pts[pts.length - 1], K = ch[Math.max(0, ch.length - 7)], dtK = Math.max(fdt, ts[L.i] - ts[K.i]), vx = (L.x - K.x) / dtK, vy = (L.y - K.y) / dtK;
  let hor = null; if (box) { const feet = (box[3] - 0.04 * (box[3] - box[2])) * H; hor = feet - (box[3] - box[2]) * H / 1.25 / 1.75; }
  const yL = Lp.y * H, land = hor != null && hor > yL + 0.012 * H && hor < tee.y - 0.03 * H ? hor : Math.min(tee.y - 0.03 * H, yL + 0.035 * H), T = 2.6, xL = Lp.x * W;
  for (let tau = fdt; tau <= T + 1e-6; tau += fdt) { const u = tau / T, x = xL + vx * tau * (1 - u / 2), y = yL + vy * tau * (1 - u) * (1 - u) + (land - yL) * u * u; pts.push({ t: ts[L.i] + tau, x: x / W, y: y / H, e: 1 }); }
  return Object.assign({}, r, { pts, o: { x: tee.x / W, y: tee.y / H }, src: "conv", bad: "", est: Math.round(T / fdt), down: 0, n: ch.length, late: ch.length, gnd: { hor: (land - 0.004 * H) / H, y0: tee.y / H }, q: Object.assign({}, r.q || {}, { fl: { conv: 1, n: ch.length, k: cv.k, dl: +cv.dl.toFixed(3), vp: [+(cv.vp.x / W).toFixed(3), +(cv.vp.y / H).toFixed(3)], rms: +cv.rms.toFixed(4), mv: +cv.mv.toFixed(3) } }) }); };
