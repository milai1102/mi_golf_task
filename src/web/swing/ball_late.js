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
  const C = Object.assign({ thr: 14, pk: 26, maxA: 34, maxD: 13, fill: 0.3, link: 0.03, gap: 3, fitN: 24, minN: 6, rms: 0.006, move: 0.015, kMin: 6, kMax: 120, t1: 0.6, tMax: 1.1, minIn: 8 }, o || {}), n = frames.length, N = W * H, pre = [];
  for (let i = 0; i < n; i++) if (ts[i] < hit - 0.03) pre.push(i);
  if (pre.length < 2 || !tee) return null;
  const hi = new Uint8Array(N), lo = new Uint8Array(N).fill(255);
  for (const i of pre) { const f = frames[i]; for (let p = 0; p < N; p++) { const v = f[p]; if (v > hi[p]) hi[p] = v; if (v < lo[p]) lo[p] = v; } }
  const yMax = Math.max(4, Math.floor(tee.y - 0.08 * H)), seen = new Uint8Array(N), stack = [], chains = [];
  /* 大片在動的是身體和球桿：它們旁邊（一兩格 8 像素的方格內）的小點多半是衣服的皺摺、桿身的邊，不當候選 */ const gw = Math.ceil(W / 8), gh = Math.ceil(H / 8), grid = new Uint8Array(gw * gh);
  for (let i = 0; i < n; i++) { if (ts[i] < hit + 0.02) continue; const f = frames[i], cs = [], bigPx = []; seen.fill(0); grid.fill(0);
    for (let y = 2; y < yMax; y++) for (let x = 2; x < W - 2; x++) { const p = y * W + x; if (seen[p]) continue; const v = f[p], sg = v - hi[p] >= C.thr ? 1 : lo[p] - v >= C.thr ? -1 : 0; if (!sg) continue;
      let sx = 0, sy = 0, c = 0, pk = 0, x0 = x, x1 = x, y0 = y, y1 = y, big = false; stack.length = 0; stack.push(p); seen[p] = 1;
      while (stack.length) { const q = stack.pop(), qx = q % W, qy = (q - qx) / W, d = sg > 0 ? f[q] - hi[q] : lo[q] - f[q]; sx += qx; sy += qy; c++; if (d > pk) pk = d; if (qx < x0) x0 = qx; if (qx > x1) x1 = qx; if (qy < y0) y0 = qy; if (qy > y1) y1 = qy; if (c > C.maxA * 3) big = true; if (big) grid[(qy >> 3) * gw + (qx >> 3)] = 1; else bigPx.push(q);
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const nx = qx + dx, ny = qy + dy; if (nx < 1 || ny < 1 || nx >= W - 1 || ny >= yMax) continue; const r = ny * W + nx; if (seen[r]) continue; const dv = sg > 0 ? f[r] - hi[r] : lo[r] - f[r]; if (dv >= C.thr) { seen[r] = 1; stack.push(r); } } }
      if (big) for (const q of bigPx) grid[(((q - q % W) / W) >> 3) * gw + ((q % W) >> 3)] = 1; bigPx.length = 0; const bw = x1 - x0 + 1, bh = y1 - y0 + 1; if (C.dbg && sx / c > C.dbg[0] * W && sx / c < C.dbg[1] * W && sy / c > C.dbg[2] * H && sy / c < C.dbg[3] * H) console.log('  blob t+' + (ts[i] - hit).toFixed(2), (sx / c / W).toFixed(3), (sy / c / H).toFixed(3), 'a' + c, 'pk' + pk, bw + 'x' + bh, big ? 'BIG' : ''); if (big || c < 2 || c > C.maxA || pk < C.pk || Math.max(bw, bh) > C.maxD || c < C.fill * bw * bh) continue; cs.push({ x: sx / c, y: sy / c, i, sg, a: c, pk }); }
    for (let z = cs.length - 1; z >= 0; z--) { const gx = cs[z].x >> 3, gy = cs[z].y >> 3; let near = 0; for (let v = -1; v <= 1 && !near; v++) for (let u = -1; u <= 1; u++) { const X = gx + u, Y = gy + v; if (X >= 0 && Y >= 0 && X < gw && Y < gh && grid[Y * gw + X]) { near = 1; break; } } if (near && C.nearBig !== false) cs.splice(z, 1); }
    for (const q of cs) { let best = null, bd = 1e9; for (const ch of chains) { const l = ch[ch.length - 1]; if (l.sg !== q.sg || l.i >= i || i - l.i > C.gap) continue; const d = Math.hypot(q.x - l.x, q.y - l.y) / (i - l.i); if (d <= C.link * H && d < bd) { bd = d; best = ch; } } if (best) best.push(q); else chains.push([q]); } }
  /* 不靠「相鄰格子最近的接起來」（點一多就接錯）：直接假設一條從球座出去的射線。挑兩個點（早一點的 c1、晚 0.1–0.5 秒的 c2），
     它們要在同一條射線上、c2 比較遠；照「沿射線走了 s(t)＝S·k·t÷(1＋k·t)」解出 k 和 S（擊球時間差 dl 用掃的），再數所有格子裡有幾格的點落在這條預測上。
     格數最多的那一條就是球。身上的點不會動、蟲不會從球座出發，湊不到那麼多格 */
  const byF = []; for (let i = 0; i < n; i++) byF.push([]); const all = []; for (const ch of chains) for (const q of ch) { const ex = q.x - tee.x, ey = q.y - tee.y, s = Math.hypot(ex, ey); if (s < 0.06 * H || -ey / s < 0.5) continue; q.s = s; q.ux = ex / s; q.uy = ey / s; q.t = ts[q.i] - hit; byF[q.i].push(q); all.push(q); }
  let pick = null; const tolP = (C.tolP || 0.007) * H, tolS = (C.tolS || 0.012) * H;
  /* 球只會經過一個地方一次：同一個位置隔了 0.25 秒以上還有點的，是身上的皺摺或反光，不算「飛過去的那幾格」 */ const stay = q => { if (q.st != null) return q.st; let st = 0; for (let i = 0; i < n && !st; i++) { if (Math.abs(i - q.i) < 8) continue; for (const z of byF[i]) if (Math.abs(z.x - q.x) <= 4 && Math.abs(z.y - q.y) <= 4) { st = 1; break; } } return (q.st = st); };
  for (const c1 of all) { if (c1.t > C.t1 || c1.t < 0.02) continue; for (let i2 = c1.i + 3; i2 < n && ts[i2] - ts[c1.i] <= 0.5; i2++) for (const c2 of byF[i2]) { if (c2.sg !== c1.sg || c2.s < c1.s + 0.006 * H || c1.ux * c2.ux + c1.uy * c2.uy < 0.9994) continue; const ux = (c1.ux + c2.ux) / 2, uy = (c1.uy + c2.uy) / 2, un = Math.hypot(ux, uy);
      for (let dl = -0.1; dl <= 0.1001; dl += 1 / 60) { const t1 = c1.t - dl, t2 = c2.t - dl; if (t1 <= 0.012) continue; const den = t1 * t2 * (c2.s - c1.s), k = (c1.s * t2 - c2.s * t1) / den; if (!(k > C.kMin && k < C.kMax)) continue; const S = c1.s * (1 + k * t1) / (k * t1); if (S > 1.2 * H || S < 0.15 * H) continue;
        const inl = []; let far = 0; for (let i = 0; i < n; i++) { const t = ts[i] - hit - dl; if (t <= 0.012 || t > C.tMax) continue; const sp = S * k * t / (1 + k * t); let b = null, bd = 1e9; for (const q of byF[i]) { if (q.sg !== c1.sg) continue; const ex = q.x - tee.x, ey = q.y - tee.y, al = (ex * ux + ey * uy) / un, pp = Math.abs(ex * uy - ey * ux) / un, d = Math.abs(al - sp); if (pp <= tolP && d <= tolS && d + pp < bd) { bd = d + pp; b = q; } } if (b) { inl.push(b); if (1 / (1 + k * t) >= 0.07 && !stay(b)) far++; } }
        if (inl.length < C.minIn || far < 2 || inl.filter(stay).length > inl.length * 0.6 || ts[inl[inl.length - 1].i] - ts[inl[0].i] < 0.27) continue; const sc = inl.length + 0.5 * far; if (!pick || sc > pick.sc) pick = { sc, ch: inl, fitN: inl.length, vp: { x: tee.x + ux / un * S, y: tee.y + uy / un * S }, k, dl, rms: 0, mv: (inl[inl.length - 1].s - inl[0].s) / H }; } } }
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
