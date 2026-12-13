/* 把飛出去之後的球找回來（使用者 2026-12-11 19:31–21:07：一開始很快抓不到沒關係，球到高點附近飛得慢、最清楚；知道球從哪裡出去，順著追過去；
   出球到高點轉折有一秒多，拿這段時間和位置算就很準；算出離譜的就什麼都不給）。
   用他從網頁錄的四桿查到的（docs/2026-12/2026-12-11_追球.md）：
   - 球常常飛在「人的範圍」裡面（那個範圍把揮桿掃過的地方都算進去），原本每一輪都跳過那一塊，所以後面追不到；
   - 球會左右彎（側旋），不在一條直線上；
   - 打得低又偏向人那一側的球，會被人擋住，那種就是看不到。
   做法：
   1. 和擊球前的畫面比（不是和前一格比：球到高處幾乎不動），找「原本沒有、小而亮（或小而暗）」的點，人的範圍裡也找；
   2. 找球座上那顆球：擊球前一直在、擊球後不見了的一小團；
   3. 相鄰兩格的點當種子，照「下一格大概在上一格加上速度」往後、往前接，接出一條一條的軌跡；
   4. 每一條問：是不是從球座那個方向來的、一開始的速度配不配得上「0.x 秒從球座飛到這裡」、是不是越走越慢、最前面幾格配不配得上朝一個點收斂的式子
      p(t) = 收斂點 + (球座 − 收斂點) ÷ (1 + k·t)；
   5. 追到的球再配飛行的物理模型（flyFit），配不上就整條不要。身上的皺摺、球桿、燈下的蟲過不了這幾關。
   純計算，掛在 SWING 上，node 也能測（tests/ball_node.js）。 */
/* 球座上的球：擊球前每一格都亮、擊球後 0.1–0.7 秒每一格都暗的一小團，大小像一顆球（寬高差不多）。回傳像素座標 */
SWING.goneBall = (frames, W, H, ts, hit, o) => {
  const thr = o && o.goneThr || 25, n = frames.length, N = W * H, lo = new Uint8Array(N).fill(255), pm = new Uint8Array(N), seen = new Uint8Array(N), stack = [], gone = []; let nPre = 0, nPost = 0;
  for (let i = 0; i < n; i++) { const f = frames[i]; if (ts[i] < hit - 0.03) { nPre++; for (let p = 0; p < N; p++) if (f[p] < lo[p]) lo[p] = f[p]; } else if (ts[i] > hit + 0.1 && ts[i] < hit + 0.7) { nPost++; for (let p = 0; p < N; p++) if (f[p] > pm[p]) pm[p] = f[p]; } }
  if (nPre < 2 || nPost < 4) return gone;
  for (let y = Math.floor(H * 0.35); y < H - 2; y++) for (let x = 2; x < W - 2; x++) { const p = y * W + x; if (seen[p] || lo[p] - pm[p] < thr) continue; let c = 0, sx = 0, sy = 0, x0 = x, x1 = x, y0 = y, y1 = y; stack.length = 0; stack.push(p); seen[p] = 1;
    while (stack.length) { const q = stack.pop(), qx = q % W, qy = (q - qx) / W; c++; sx += qx; sy += qy; if (qx < x0) x0 = qx; if (qx > x1) x1 = qx; if (qy < y0) y0 = qy; if (qy > y1) y1 = qy; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const nx = qx + dx, ny = qy + dy; if (nx < 1 || ny < 1 || nx >= W - 1 || ny >= H - 1) continue; const r = ny * W + nx; if (!seen[r] && lo[r] - pm[r] >= thr) { seen[r] = 1; stack.push(r); } } }
    const bw = x1 - x0 + 1, bh = y1 - y0 + 1, mx = Math.max(bw, bh); if (c >= 6 && mx <= 0.035 * H && Math.abs(bw - bh) <= Math.max(3, 0.4 * mx) && c >= 0.5 * bw * bh && x0 > 0.02 * W && x1 < 0.98 * W) gone.push({ x: sx / c, y: sy / c, g: 1, d: (bw + bh) / 2 }); }
  return gone; };
/* 一串點（照時間排、像素座標）是從哪一顆球座上的球出來的：球座在第一點的正後方（方向差 25° 內）。先挑真的找到的那顆，沒有才用原本估的 */
SWING.teeFor = (tr, tees, H) => { const A = tr[0], e3 = tr[Math.min(tr.length - 1, 3)], vx = e3.x - A.x, vy = e3.y - A.y, v = Math.hypot(vx, vy); if (v < 1e-6) return null; let best = null; for (const tee of tees) { const ex = A.x - tee.x, ey = A.y - tee.y, d0 = Math.hypot(ex, ey); if (d0 < 0.02 * H || -ey / d0 < 0.5) continue; const c = (vx * ex + vy * ey) / (v * d0); if (c < 0.9) continue; const sc = c + (tee.g ? 0.05 : 0); if (!best || sc > best.sc) best = { sc, tee }; } return best && best.tee; };
SWING.convBall = (frames, W, H, ts, hit, tees, o) => {
  const C = Object.assign({ thr: 14, pk: 26, maxA: 34, maxD: 13, fill: 0.3, link: 0.03, gap: 3, fitN: 10, rms: 0.0096, kMin: 5, kMax: 45, t1: 0.6, minIn: 8 }, o || {}), n = frames.length, N = W * H; if (!tees || !tees.length) return null;
  const hi = new Uint8Array(N), lo = new Uint8Array(N).fill(255); let nPre = 0;
  for (let i = 0; i < n; i++) { if (ts[i] >= hit - 0.03) continue; const f = frames[i]; nPre++; for (let p = 0; p < N; p++) { const v = f[p]; if (v > hi[p]) hi[p] = v; if (v < lo[p]) lo[p] = v; } }
  if (nPre < 2) return null;
  const seen = new Uint8Array(N), stack = [], flood = (p0, y1, ok, each) => { stack.length = 0; stack.push(p0); seen[p0] = 1; while (stack.length) { const q = stack.pop(), qx = q % W, qy = (q - qx) / W; each(q, qx, qy); for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const nx = qx + dx, ny = qy + dy; if (nx < 1 || ny < 1 || nx >= W - 1 || ny >= y1) continue; const r = ny * W + nx; if (!seen[r] && ok(r)) { seen[r] = 1; stack.push(r); } } } };
  const yMax = Math.max(4, Math.floor(Math.max(...tees.map(t => t.y)) - 0.08 * H)), byF = [], all = [];
  /* 大片在動的是身體和球桿：貼著它們的小點（8 像素的方格，相鄰一格內）多半是衣服的皺摺、桿身的邊，不能當種子，但已經在追的球可以從旁邊穿過去 */ const gw = Math.ceil(W / 8), gh = Math.ceil(H / 8), grid = new Uint8Array(gw * gh);
  for (let i = 0; i < n; i++) { byF.push([]); if (ts[i] < hit + 0.02 || ts[i] > hit + (C.tMax || 1.8)) continue; const f = frames[i], cs = byF[i]; seen.fill(0); grid.fill(0);
    for (let y = 2; y < yMax; y++) for (let x = 2; x < W - 2; x++) { const p = y * W + x; if (seen[p]) continue; const v = f[p], sg = v - hi[p] >= C.thr ? 1 : lo[p] - v >= C.thr ? -1 : 0; if (!sg) continue; const df = r => (sg > 0 ? f[r] - hi[r] : lo[r] - f[r]), px = [];
      let sx = 0, sy = 0, c = 0, pk = 0, x0 = x, x1 = x, y0 = y, y1 = y; flood(p, yMax, r => df(r) >= C.thr, (q, qx, qy) => { const d = df(q); sx += qx; sy += qy; c++; if (d > pk) pk = d; if (qx < x0) x0 = qx; if (qx > x1) x1 = qx; if (qy < y0) y0 = qy; if (qy > y1) y1 = qy; if (c <= C.maxA * 3) px.push(q); else grid[(qy >> 3) * gw + (qx >> 3)] = 1; });
      if (c > C.maxA * 3) { for (const q of px) grid[(((q - q % W) / W) >> 3) * gw + ((q % W) >> 3)] = 1; continue; } const bw = x1 - x0 + 1, bh = y1 - y0 + 1; if (c < 2 || c > C.maxA || pk < C.pk || Math.max(bw, bh) > C.maxD || c < C.fill * bw * bh) continue; cs.push({ x: sx / c, y: sy / c, i, sg, a: c, pk, t: ts[i] - hit, nx: new Set(), nb: 0 }); }
    for (const q of cs) { const gx = q.x >> 3, gy = q.y >> 3; for (let v = -1; v <= 1 && !q.nb; v++) for (let u = -1; u <= 1; u++) { const X = gx + u, Y = gy + v; if (X >= 0 && Y >= 0 && X < gw && Y < gh && grid[Y * gw + X]) { q.nb = 1; break; } } all.push(q); } }
  /* 順著追：速度用最近兩步平均；找的範圍跟著速度放大，最小 3.5 像素；最多跳過 gap 格（被球桿擋住、一格太淡） */
  const lk = C.link * H, step = (tr, dir) => { for (;;) { const L = dir > 0 ? tr[tr.length - 1] : tr[0], L2 = dir > 0 ? tr[tr.length - 2] : tr[1], df0 = Math.abs(L.i - L2.i); let vx = (L.x - L2.x) / df0, vy = (L.y - L2.y) / df0; if (tr.length >= 3) { const L3 = dir > 0 ? tr[tr.length - 3] : tr[2], d2 = Math.abs(L2.i - L3.i); const ax = (L2.x - L3.x) / d2, ay = (L2.y - L3.y) / d2; if (dir < 0) { /* 往回追（朝球座）：球越早越快，照前兩步的比例把速度放大 */ const g = Math.max(1, Math.min(1.7, Math.hypot(vx, vy) / Math.max(0.5, Math.hypot(ax, ay)))); vx *= g; vy *= g; } else { vx = 0.65 * vx + 0.35 * ax; vy = 0.65 * vy + 0.35 * ay; } }
      let got = null; for (let g = 1; g <= C.gap + 1 && !got; g++) { const i = L.i + dir * g; if (i < 0 || i >= n) break; const sp = Math.hypot(vx, vy), px = L.x + vx * g, py = L.y + vy * g, rad = Math.max(3.5, (dir < 0 ? 0.5 : 0.4) * sp) * Math.sqrt(g) + 2; let bd = 1e9; for (const q of byF[i]) { if (q.sg !== L.sg) continue; const d = Math.hypot(q.x - px, q.y - py); if (d <= rad && d < bd) { bd = d; got = q; } } }
      if (!got) break; if (dir > 0) { L.nx.add(got); tr.push(got); /* 球一直在飄；接上去之後 8 格幾乎沒動，是接到身上不動的點了：退回去、停 */ const m = tr.length; if (m >= 9 && Math.hypot(tr[m - 1].x - tr[m - 9].x, tr[m - 1].y - tr[m - 9].y) < 2) { tr.length = Math.max(2, m - 8); break; } } else { got.nx.add(L); tr.unshift(got); } } };
  let pick = null; const rej = {}, tC = Date.now(), late = () => (C.deadline && Date.now() > C.deadline) || Date.now() - tC > (C.convMs || 4000);
  /* 防呆（使用者 2026-12-13 08:44：在球場幫人錄，卡在那裡就超麻煩；算太久就不顯示）：草地、遠景的雜點很多時，兩兩當種子再順著追會爆量（driver/IMG_7197 一桿算 5 分鐘），每一格只留最明顯的 300 個、超過時間就放棄 */
  for (let i = 0; i < n; i++) if (byF[i].length > 300) byF[i] = byF[i].sort((p, q) => q.pk * q.a - p.pk * p.a).slice(0, 300);
  for (const a of all) { if (late()) { rej["太久"] = 1; break; } if (a.t > C.t1 || a.nb || !byF[a.i].includes(a)) continue; for (let g = 1; g <= 2; g++) { const i2 = a.i + g; if (i2 >= n) break; for (const b of byF[i2]) { if (b.sg !== a.sg || b.nb || a.nx.has(b)) continue; const d = Math.hypot(b.x - a.x, b.y - a.y) / g; if (d > lk || d < 0.4) continue; const tr = [a, b]; a.nx.add(b); step(tr, 1); step(tr, -1); const m = tr.length, no = w => { rej[w] = (rej[w] || 0) + 1; if (C.dbgT && m >= 6) console.log('  x', w, m, 't' + tr[0].t.toFixed(2) + '-' + tr[m - 1].t.toFixed(2), (tr[0].x / W).toFixed(3), (tr[0].y / H).toFixed(3), '→', (tr[m - 1].x / W).toFixed(3), (tr[m - 1].y / H).toFixed(3)); };
        if (m < C.minIn) continue; if (tr.filter(q => q.nb).length > m * 0.5) { no('貼著大片在動的東西'); continue; } const A = tr[0], Z = tr[m - 1]; if (A.t > C.t1 || Z.t - A.t < 0.27) { no('短'); continue; }
        let len = 0; for (let z = 1; z < m; z++) len += Math.hypot(tr[z].x - tr[z - 1].x, tr[z].y - tr[z - 1].y); /* 真的有移動：頭尾至少差 0.025 個畫面高，而且不是原地抖（頭尾的距離至少是走過的路的一半） */ const net = Math.hypot(Z.x - A.x, Z.y - A.y); if (len < 0.03 * H || net < 0.025 * H || net < 0.5 * len) { no('沒動'); continue; }
        const q3 = Math.max(2, Math.floor(m / 3)), sp = (u, w) => Math.hypot(tr[w].x - tr[u].x, tr[w].y - tr[u].y) / (tr[w].t - tr[u].t), vA = sp(0, q3), vZ = sp(m - 1 - q3, m - 1); if (vZ > 0.7 * vA) { no('沒有越走越慢'); continue; }
        const e3 = tr[Math.min(m - 1, 3)], dt3 = e3.t - A.t, v0x = (e3.x - A.x) / dt3, v0y = (e3.y - A.y) / dt3, v0 = Math.hypot(v0x, v0y); if (v0 < 1e-6) { no('沒動'); continue; }
        /* 這一條是從哪一顆球座上的球出來的：在它的正後方（方向差 25° 內）、0.x 秒飛得到；再用最前面幾格配收斂的式子（收斂點用最小平方直接解，k 和擊球時間差用掃的），挑配得最好的 */ const hd = tr.slice(0, Math.min(m, C.fitN)); let bf = null, why = '不在球的前面';
        for (const tee of tees) { const ex = A.x - tee.x, ey = A.y - tee.y, d0 = Math.hypot(ex, ey); if (d0 < 0.08 * H || -ey / d0 < 0.5) continue; if ((v0x * ex + v0y * ey) / (v0 * d0) < 0.9) { why = '方向不是從球座來的'; continue; } if (v0 * Math.max(0.05, A.t - 0.05) > d0 || d0 / (A.t + 0.1) > 6 * H) { why = '速度對不上'; continue; }
          for (let dl = -0.1; dl <= 0.1001; dl += 1 / 60) for (let k = C.kMin; k <= C.kMax; k *= 1.12) { let sw = 0, sx = 0, sy = 0, ok = true; for (const q of hd) { const t = q.t - dl; if (t <= 0.01) { ok = false; break; } const al = 1 / (1 + k * t), w = 1 - al; sw += w * w; sx += w * (q.x - tee.x * al); sy += w * (q.y - tee.y * al); } if (!ok) continue; const vx = sx / sw, vy = sy / sw; let e = 0; for (const q of hd) { const al = 1 / (1 + k * (q.t - dl)); e += (q.x - vx - (tee.x - vx) * al) ** 2 + (q.y - vy - (tee.y - vy) * al) ** 2; } e = Math.sqrt(e / hd.length) + (tee.g ? 0 : 0.002 * H); if (vy > tee.y - 0.1 * H) continue; if (!bf || e < bf.e) bf = { e, k, dl, vp: { x: vx, y: vy }, tee }; } if (!bf) why = '配不上收斂'; }
        if (!bf || bf.e > C.rms * H) { no(bf ? '配不上收斂' : why); continue; }
        let pkS = 0; for (const q of tr) pkS += q.pk; const sc = m + Math.min(8, pkS / m / 12) - bf.e / H * 300; if (C.dbgT) console.log('  ok', m, 'sc' + sc.toFixed(1), 't' + A.t.toFixed(2) + '-' + Z.t.toFixed(2), (A.x / W).toFixed(3), (A.y / H).toFixed(3), '→', (Z.x / W).toFixed(3), (Z.y / H).toFixed(3), 'k' + bf.k.toFixed(0), 'e' + (bf.e / H).toFixed(4), 'pk' + (pkS / m).toFixed(0), 'tee', (bf.tee.x / W).toFixed(3), (bf.tee.y / H).toFixed(3), bf.tee.g);
        if (!pick || sc > pick.sc) pick = { sc, ch: tr.slice(), tee: { x: bf.tee.x, y: bf.tee.y, g: bf.tee.g }, vp: bf.vp, k: bf.k, dl: bf.dl, rms: bf.e / H, mv: len / H }; } } }
  if (C.dbgT) console.log('  rej', JSON.stringify(rej), 'tees', tees.map(g => (g.x / W).toFixed(3) + ',' + (g.y / H).toFixed(3) + (g.g ? '' : '?')).join(' '));
  return pick; };
/* 追到的球（有時間、有位置，通常 0.2 秒到 1 秒多）配物理模型，算出看不到之後怎麼飛（使用者 2026-12-11 21:07：出球到高點轉折有一秒多，拿這段時間算速度很準）。
   和 flightFit 用同一套相機假設和空氣阻力、上升力；不同的是每一點都照它的時間比，而且球可以左右彎（側旋：橫向的力和上升力一樣跟球速平方成正比，所以越飛越彎得少；橫向位移＝c×G(t)，G 是 (球速÷初速)² 積分兩次，c 直接用最小平方解）。
   球速 v、仰角 θ、左右 φ、擊球時間差用掃的。配不上（平均誤差超過 flyRms）就不給 */
SWING.flyFit = (obs, W, H, box, tee, hit, o) => {
  const C = Object.assign({}, SWING.CFG.ball, o || {}); if (!box || !obs || obs.filter(q => !q.sp).length < 6) return null; const f = (C.focal || 0.79) * H, cx = W / 2, camH = C.flyCamH || 1.2, kD = C.kD || 0.0045, kL = C.kL || 0.004, D = Math.PI / 180;
  const feet = (box[3] - 0.04 * (box[3] - box[2])) * H, hor = feet - (box[3] - box[2]) * H / 1.25 * camH / (C.personH || 1.75) + (C.horDy || 0) * H, y0 = tee.y; if (!(y0 > hor + 0.03 * H)) return { bad: "地平線估不出來" };
  const Z0 = f * camH / (y0 - hor), X0 = (tee.x - cx) * Z0 / f, tL = Math.max(...obs.filter(q => !q.sp).map(q => q.t)) - hit, dt = 0.01, cMax = C.flyC || 10;
  const gOf = (tr, v) => { const G = [0]; let g1 = 0, g2 = 0; for (let a = 1; a < tr.length; a++) { const sp = Math.hypot(tr[a][3] - tr[a - 1][3], tr[a][2] - tr[a - 1][2]) / dt / v; g1 += sp * sp * dt; g2 += g1 * dt; G.push(g2); } return G; };
  /* obs 裡標 sp 的點（原本那一輪抓到的出手那幾格：拖長的亮線，位置是真的、時間差半格）只比「離這條線多遠」，不比時間 */ const tim = obs.filter(q => !q.sp), spa = obs.filter(q => q.sp), tS0 = Math.min(...tim.map(q => q.t)) - hit, KS = 16;
  const ev = (v, th, d0, phs, full) => { const tr = SWING.flightSim(v, th * D, 0, kD, kL, tL + 0.2, dt), G = gOf(tr, v), R = [], Y = [], T = [], lerp = (tau, A) => { const kk = tau / dt, a = Math.max(0, Math.min(tr.length - 2, Math.floor(kk))), u = Math.max(0, Math.min(1, kk - a)); A[0] = tr[a][3] + (tr[a + 1][3] - tr[a][3]) * u; A[1] = Math.max(0, tr[a][2] + (tr[a + 1][2] - tr[a][2]) * u); A[2] = G[a] + (G[a + 1] - G[a]) * u; }, A = [0, 0, 0];
    for (const q of tim) { const tau = q.t - hit - d0; if (tau <= 0.005 || tr[tr.length - 1][0] < tau - 0.05) return null; lerp(tau, A); R.push(A[0]); Y.push(A[1]); T.push(A[2]); }
    const cR = [], cY = [], cG = []; if (spa.length) for (let k = 0; k <= KS; k++) { lerp(Math.max(0, tS0 - d0) * k / KS, A); cR.push(A[0]); cY.push(A[1]); cG.push(A[2]); }
    let best = null; for (const ph of phs) { const sn = Math.sin(ph * D), cs = Math.cos(ph * D); let sb = 0, sr = 0; const xs = [], bs = [], ys = []; let ey = 0; for (let i = 0; i < tim.length; i++) { const Z = Z0 + R[i] * cs, xp = cx + f * (X0 + R[i] * sn) / Z, yp = hor - f * (Y[i] - camH) / Z, b = f * T[i] / Z; xs.push(tim[i].x - xp); bs.push(b); ys.push(tim[i].y - yp); sb += b * b; sr += b * (tim[i].x - xp); ey += (tim[i].y - yp) ** 2; }
      const c = Math.max(-cMax, Math.min(cMax, sb > 0 ? sr / sb : 0)); let e = ey, mx = 0; for (let i = 0; i < tim.length; i++) { const d = (xs[i] - c * bs[i]) ** 2; e += d; if (full) mx = Math.max(mx, d + ys[i] * ys[i]); }
      if (spa.length) { const px = [], py = []; for (let k = 0; k <= KS; k++) { const Z = Z0 + cR[k] * cs; px.push(cx + f * (X0 + cR[k] * sn + c * cG[k]) / Z); py.push(hor - f * (cY[k] - camH) / Z); } for (const q of spa) { let m = 1e18; for (let k = 1; k <= KS; k++) { const vx = px[k] - px[k - 1], vy = py[k] - py[k - 1], L2 = vx * vx + vy * vy || 1, u = Math.max(0, Math.min(1, ((q.x - px[k - 1]) * vx + (q.y - py[k - 1]) * vy) / L2)), d = (px[k - 1] + u * vx - q.x) ** 2 + (py[k - 1] + u * vy - q.y) ** 2; if (d < m) m = d; } e += m; if (full) mx = Math.max(mx, m); } }
      if (!best || e < best.e) best = { e, v, th, ph, c, d0, mx: Math.sqrt(mx) }; } return best; };
  const rng = (a, b, s) => { const r = []; for (let x = a; x <= b + 1e-9; x += s) r.push(x); return r; }; let B = null;
  for (const v of rng(C.thHi ? 12 : 18, 84, 3)) for (const th of rng(4, C.thHi ? C.thHi - 2 : 44, 2)) for (const d0 of rng(-0.05, 0.05, 1 / 60)) { const r = ev(v, th, d0, rng(-24, 24, 2)); if (r && (!B || r.e < B.e)) B = r; }
  if (!B) return { bad: "配不出來" };
  for (const st of [[1, 0.5, 0.5], [0.25, 0.25, 0.25]]) { const b0 = B; for (const v of rng(b0.v - 3 * st[0], b0.v + 3 * st[0], st[0])) for (const th of rng(b0.th - 4 * st[1], b0.th + 4 * st[1], st[1])) for (const d0 of [b0.d0 - 1 / 120, b0.d0, b0.d0 + 1 / 120]) { if (v < 10 || th < 2) continue; const r = ev(v, th, d0, rng(b0.ph - 4 * st[2], b0.ph + 4 * st[2], st[2])); if (r && r.e < B.e) B = r; } }
  const rms = Math.sqrt(B.e / obs.length) / H, mxR = (ev(B.v, B.th, B.d0, [B.ph], true) || { mx: 1e9 }).mx;
  const info = { mx: +(mxR / H).toFixed(4), fly: 1, v: +B.v.toFixed(1), th: +B.th.toFixed(1), ph: +B.ph.toFixed(1), c: +B.c.toFixed(2), d0: +B.d0.toFixed(3), rms: +rms.toFixed(4), n: obs.length, hor: +(hor / H).toFixed(3) };
  if (rms > (C.flyRms || 0.006) || mxR > (C.flyMax || 0.02) * H) return { bad: "追到的球配不上飛行模型 " + JSON.stringify(info) }; if (B.v < (C.thHi ? 10 : 14) || B.v > 82 || B.th < 6 || B.th > (C.thHi || 42) || Math.abs(B.ph) > 22 || Math.abs(B.d0) > 0.055) return { bad: "配出來的數字不合理 " + JSON.stringify(info) };
  const full = SWING.flightSim(B.v, B.th * D, 0, kD, kL, 12, dt), GF = gOf(full, B.v), last = full[full.length - 1], tEnd = last[0], sn = Math.sin(B.ph * D), cs = Math.cos(B.ph * D), at = tau => { const kk = Math.max(0, Math.min(tEnd, tau)) / dt, a = Math.min(full.length - 2, Math.floor(kk)), u = Math.min(1, kk - a), R = full[a][3] + (full[a + 1][3] - full[a][3]) * u, Y = Math.max(0, full[a][2] + (full[a + 1][2] - full[a][2]) * u), X = R * sn + B.c * (GF[a] + (GF[a + 1] - GF[a]) * u), Z = R * cs; return { X, Z, Y, x: cx + f * (X0 + X) / (Z0 + Z), y: hor - f * (Y - camH) / (Z0 + Z) }; };
  const L = at(tEnd); info.carry = Math.round(Math.hypot(L.X, L.Z)); info.tEnd = +tEnd.toFixed(2); info.dM = []; for (let tq = 0; tq < tEnd; tq += 0.25) { const p = at(tq); info.dM.push(Math.round(Math.hypot(p.X, p.Z))); } info.dM.push(info.carry); let top = 0; for (const r of full) if (r[2] > top) top = r[2]; info.top = Math.round(top);
  if (L.x < -0.3 * W || L.x > 1.3 * W) return { bad: "落點離畫面太遠 " + JSON.stringify(info) };
  return { at, t0: hit + B.d0, tEnd, info, gnd: { hor: hor / H, y0: y0 / H } }; };
/* 用追到的球畫整條線。r：原本的結果（可以沒有）。看得到球往下掉的（切球、高拋球）原本就畫得對，不動；其他的都來這裡試：
   這裡追到的後半段（小而清楚的點，位置和時間都準）加上原本那一輪抓到的出手那幾格（r.rw：拖長的亮線，時間差半格，所以只比位置）一起配飛行模型；合在一起配不上就只用後半段；後半段沒追到、但原本有一長串卻畫不出來的，也拿來配。
   配得上才換掉原本的線，而且量到的格數要比原本多。配不上的原本怎樣就怎樣。
   畫法：球座 → 第一個量到的點用模型算的（平移到剛好接上）；量到的那一段照球真的在的位置；看不到之後照模型飛到落地（標 e：算的），接點的落差 1 秒內收掉 */
SWING.ballRefine = (r, frames, W, H, ts, hit, box, o) => {
  /* 看得到球往下掉的（切球、挖起桿、半揮的鐵桿：慢、高、整條都在畫面裡）：線照原本畫（畫得對），但距離也要算（使用者 2026-12-12 19:58：慢的高球抓不到、算不出距離就是零分）。
     量到的點上升、下降都有，時間也都在，正好拿來配飛行模型：配得上就只把球速、仰角、距離加上去，線不動 */
  if (r && r.pts && r.pts.length && !r.ln && r.down > 0) { if (r.q && r.q.fl && typeof r.q.fl === "object" && r.q.fl.tg != null) return r; const meas = (r.rw ? r.rw.map(q => ({ x: q[0], y: q[1], t: q[2] })) : r.pts.filter(q => !q.e).map(q => ({ x: q.x * W, y: q.y * H, t: q.t }))).filter(q => q.t > hit + 0.004).sort((p, q) => p.t - q.t), tee = r.o ? { x: r.o.x * W, y: r.o.y * H } : { x: r.pts[0].x * W, y: Math.max(r.pts[0].y, box ? box[3] - 0.04 * (box[3] - box[2]) : 0) * H } /* 沒找到球座：線的起點那一條直線、腳的高度 */; if (meas.length < 6) return Object.assign({}, r, { arc: "量到的點不夠 " + meas.length }); /* 相機的高度、手機有沒有往上仰（地平線）估不準，弧線又整條看得到，所以這兩個一起找：配得最好的那一組 */ let fit = null; for (const ch of (o && o.flyCamH ? [o.flyCamH * 0.8, o.flyCamH, o.flyCamH * 1.25] : [0.9, 1.2, 1.6])) for (const hd of [-0.06, -0.03, 0, 0.03]) { if (o && o.deadline && Date.now() > o.deadline) break; const g = SWING.flyFit(meas, W, H, box, tee, hit, Object.assign({}, o || {}, { thHi: 62, flyCamH: ch, horDy: hd, flyRms: Math.max((o && o.flyRms) || 0.006, meas.length >= 30 ? 0.02 : 0.01), flyMax: Math.max((o && o.flyMax) || 0.02, meas.length >= 30 ? 0.06 : 0.03) }) /* 上升、下降都量到、點又多：形狀已經被量到的點綁住，容許的誤差放寬一點（相機的位置、角度只能估） */); if (!g) continue; if (!g.bad) { if (!fit || fit.bad || g.info.rms < fit.info.rms) fit = g; } else if (!fit) fit = g; } if (!fit || fit.bad) return Object.assign({}, r, { arc: fit ? String(fit.bad).slice(0, 160) : "沒有人的範圍" }); return Object.assign({}, r, { arc: "ok", q: Object.assign({}, r.q || {}, { fl: Object.assign({}, fit.info, { tg: fit.info.rms, arc: 1 }) }) }); } /* 球在地上、在腳的高度附近：比腳高出 0.3 個身高以上的「不見了的一小團」是身上的東西 */ const yT = box ? (box[3] - 0.04 * (box[3] - box[2]) - 0.3 * (box[3] - box[2]) / 1.25) * H : 0, /* 球和人差不多遠，所以球在畫面上的大小算得出來（球 4.3 公分、人 175 公分）：差太多的不是球（鞋子、褲管的一角） */ dB = box ? (box[3] - box[2]) / 1.25 * H * 0.043 / ((o && o.personH) || 1.75) : 0, tees = SWING.goneBall(frames, W, H, ts, hit, o && o.conv).filter(g => g.y >= yT && (!dB || (g.d >= 0.5 * dB && g.d <= 1.7 * dB))), t0 = r && (r.o || r.tee); if (t0 && t0.x > 0.02 && t0.x < 0.98) tees.push({ x: t0.x * W, y: t0.y * H, g: 0 });
  const cv = SWING.convBall(frames, W, H, ts, hit, tees, o && o.conv), old = r && r.rw ? r.rw.map(q => ({ x: q[0], y: q[1], t: q[2] - hit, T: q[2] })).filter(q => q.t > 0.004).sort((p, q) => p.t - q.t) : [], cands = [], had = r && r.pts && r.pts.length && (r.est > 0 || r.down > 0) ? r.n || 0 : 0;
  if (cv) { const pts = cv.ch.map(q => ({ x: q.x, y: q.y, t: q.t, T: ts[q.i], m: 1 })), early = old.filter(q => q.t < pts[0].t - 0.01); if (early.length) cands.push({ obs: early.map(q => Object.assign({ sp: 1 }, q)).concat(pts), tee: cv.tee, tag: "both" }); cands.push({ obs: pts, tee: cv.tee, tag: "conv", early }); }
  else if (old.length >= 8 && !(r.q && r.q.fl && typeof r.q.fl === "object")) { const tee = SWING.teeFor(old, tees, H); if (tee) cands.push({ obs: old, tee, tag: "old" }); }
  let use = null, why = ""; for (const c of cands) { if (c.obs.length <= had) { why = why || "沒有比原本多"; continue; } const fit = SWING.flyFit(c.obs.map(q => ({ x: q.x, y: q.y, t: q.T, sp: q.sp })), W, H, box, c.tee, hit, o); if (fit && !fit.bad) { use = Object.assign(c, { fit }); break; } why = fit ? fit.bad : "沒有人的範圍"; }
  const note = cv ? { n: cv.ch.length, k: +cv.k.toFixed(1), t: [+cv.ch[0].t.toFixed(2), +cv.ch[cv.ch.length - 1].t.toFixed(2)] } : cands.length ? { n: 0 } : null;
  if (!use) return note ? Object.assign({}, r || { pts: [], o: null, src: "", n: 0, down: 0 }, { conv: Object.assign(note, { bad: why }) }) : r;
  const fit = use.fit, tee = use.tee, fdt = 1 / 30, pts = [], tA = fit.t0; let obs = use.obs;
  /* 只用後半段配的時候，出手那幾格不參加配（時間不準），但位置是真的：離配出來的線不遠（0.03 個畫面高以內）就讓線從它們身上過 */ if (use.early && use.early.length) { const cvp = []; for (let tau = 0; tau <= obs[0].t + 0.05; tau += 0.004) cvp.push(fit.at(tau)); const ok = use.early.filter(q => { let m = 1e9; for (const p of cvp) m = Math.min(m, Math.hypot(p.x - q.x, p.y - q.y)); return m <= 0.03 * H; }); /* 原本抓到的前半段大半不在這條線上：兩邊講的不一樣，不知道誰對，就不換 */ if (use.early.length >= 3 && ok.length < use.early.length * 0.6) return Object.assign({}, r, { conv: Object.assign(note, { bad: "和原本抓到的前半段對不上" }) }); if (ok.length) obs = ok.concat(obs); }
  const tF = obs[0].T, tL = obs[obs.length - 1].T;
  /* 後半段的點前後各兩點平均一下去掉抖動；出手那幾格離得遠，不平均 */ const sm = obs.map((q, z) => { if (!q.m) return { x: q.x, y: q.y }; let sx = 0, sy = 0, c = 0; for (let u = Math.max(0, z - 2); u <= Math.min(obs.length - 1, z + 2); u++) { if (!obs[u].m) continue; sx += obs[u].x; sy += obs[u].y; c++; } return { x: sx / c, y: sy / c }; });
  const mF = fit.at(tF - tA), dFx = sm[0].x - mF.x, dFy = sm[0].y - mF.y, mL = fit.at(tL - tA), dLx = sm[sm.length - 1].x - mL.x, dLy = sm[sm.length - 1].y - mL.y;
  for (let t = Math.min(tA, tF - fdt / 2); t < tF - 1e-6; t += fdt / 4) { const p = fit.at(t - tA), w = Math.max(0, t - tA) / Math.max(1e-6, tF - tA); pts.push({ t, x: (p.x + dFx * w) / W, y: (p.y + dFy * w) / H, e: 0 }); }
  /* 量到的點中間隔比較遠的地方（出手那幾格和後半段之間）用模型補上，補的點照兩頭的落差平移，線才不會折 */ obs.forEach((q, z) => { if (z) { const p0 = obs[z - 1], g = q.T - p0.T; if (g > fdt * 1.5) { const a0 = fit.at(p0.T - tA), a1 = fit.at(q.T - tA), d0x = sm[z - 1].x - a0.x, d0y = sm[z - 1].y - a0.y, d1x = sm[z].x - a1.x, d1y = sm[z].y - a1.y; for (let t = p0.T + fdt / 2; t < q.T - 1e-6; t += fdt / 2) { const w = (t - p0.T) / g, p = fit.at(t - tA); pts.push({ t, x: (p.x + d0x * (1 - w) + d1x * w) / W, y: (p.y + d0y * (1 - w) + d1y * w) / H, e: 0 }); } } } pts.push({ t: q.T, x: sm[z].x / W, y: sm[z].y / H, e: 0 }); });
  let est = 0; for (let t = tL + fdt; t <= tA + fit.tEnd + 1e-6; t += fdt) { const p = fit.at(t - tA), w = Math.max(0, 1 - (t - tL)); pts.push({ t, x: (p.x + dLx * w) / W, y: (p.y + dLy * w) / H, e: 1 }); est++; }
  /* 每一點記下「模型的第幾秒」（m），回看時碼數跟著球跳要用；之後線的時間被壓進片段裡也不受影響 */ pts.forEach(q => { q.m = +Math.max(0, q.t - tA).toFixed(3); });
  return Object.assign({}, r || {}, { pts, o: { x: tee.x / W, y: tee.y / H }, src: "conv", bad: "", ln: false, est, down: 0, dnCut: 0, n: obs.length, gnd: fit.gnd, rw: undefined, conv: Object.assign(note, { use: use.tag }), q: Object.assign({ el: 0, curv: 0, fit: 0, cy: 0 }, r && r.q || {}, { fl: Object.assign({}, fit.info, { tg: fit.info.rms, conv: use.tag }) }) }); };
/* 出手關卡（使用者 2026-12-13 16:11：出手找不到球，後面全部不要做，畫面上寫「條件太差，無法計算軌跡」，存出去只有影片；
   15:43：起點錯了，後面再怎麼算都是錯的；14:29：只看到出手幾格就用一般的球速畫整條線，是猜的）。
   今天練習場九段（docs/2026-12/2026-12-13_九段影片診斷.md）抓到的多半是桿頭、桿身、影子、人：在畫面上動，但不是從球那裡出發、不是一路往上越走越遠。
   過關要全部成立：量到的點（不是算的）在擊球後 0.3 秒內至少 gateN 格；前幾格離起點（找得到球座上那顆球就用它，找不到就用第一格）一格比一格遠、每一步方向差不多、往上走；
   找得到球座的，第一格要離它不遠、而且方向接得上；找不到球座的要更長一串（gateNoTee 格）才算。不過關回傳原因字串，過關回傳空字串 */
SWING.launchGate = (r, W, H, hit, o) => {
  const C = Object.assign({ gateN: 6, gateNoTee: 10, gateWin: 0.3, gateTurn: 45, gateTilt: 60, gateFirst: 0.2 }, o || {});
  if (!r || !r.rw || !r.rw.length) return "出手沒看到球";
  const P = r.rw.filter(p => p[2] > hit - 0.02).sort((a, b) => a[2] - b[2]); if (!P.length) return "出手沒看到球";
  const near = P.filter(p => p[2] <= P[0][2] + C.gateWin); if (P[0][2] > hit + 0.25) return "出手沒看到球";
  const og = r.o || r.tee, tee = og && og.x > 0.02 && og.x < 0.98 ? [og.x * W, og.y * H] : null;
  if (near.length < (tee ? C.gateN : C.gateNoTee)) return tee ? "出手只看到幾格" : "沒找到球座、出手只看到幾格";
  const O = tee || P[0], K = near.slice(0, Math.min(near.length, 8)), d = p => Math.hypot(p[0] - O[0], p[1] - O[1]);
  for (let i = 1; i < K.length; i++) if (d(K[i]) <= d(K[i - 1])) return "出手的點沒有越走越遠";
  const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI, dif = (x, y) => { const z = Math.abs(x - y) % 360; return z > 180 ? 360 - z : z; };
  const a0 = ang(K[0], K[K.length - 1]); if (dif(a0, -90) > C.gateTilt) return "出手不是往上飛";
  for (let i = 1; i < K.length; i++) if (dif(ang(K[i - 1], K[i]), a0) > C.gateTurn) return "出手的方向亂跳";
  if (tee) { if (Math.hypot(K[0][0] - tee[0], K[0][1] - tee[1]) > C.gateFirst * H) return "第一格離球座太遠"; if (d(K[0]) > 2 && dif(ang(tee, K[0]), a0) > C.gateTurn) return "出手接不上球座"; }
  return "";
};
