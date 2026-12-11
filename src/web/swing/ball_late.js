/* 把後面的球找回來（使用者 2026-12-11 19:31、19:38：一開始很快抓不到沒關係，但球到最高點附近其實很清楚、也飛得慢，那時候最好追；出手的點和最高點連起來，線就對了）。
   出手那兩三格只定得出方向，仰角和球速是照球桿的一般值，所以每一桿的線形狀都一樣。這裡在擊球之後的畫格裡找「擊球前沒有、現在多出來的小亮點（或小暗點）」——
   和擊球前的畫面比，不是和前一格比：球到高處在畫面上幾乎不動，和前一格比會看不到。只看球前面那一塊（從球座沿出手方向的扇形、人的範圍以外），
   把連續好幾格、慢慢移動的點串起來。找到的點交回 ballTrack 和出手的點一起配（6 點以上會用時間配仰角和球速），配得上才用；隔壁打位的球時間和路線對不上，會被擋掉。
   純計算，掛在 SWING 上，node 也能測（tests/ball_node.js）。 */
SWING.lateBall = (frames, W, H, ts, hit, box, tee, dir, o) => {
  const C = Object.assign({ thr: 12, t0: 0.15, cone: 0.72, maxA: 50, link: 0.035, minN: 6, gap: 2 }, o || {}), n = frames.length, N = W * H, pre = [];
  for (let i = 0; i < n; i++) if (ts[i] < hit - 0.03) pre.push(i);
  if (pre.length < 2 || !tee) return [];
  const hi = new Uint8Array(N), lo = new Uint8Array(N).fill(255);
  for (const i of pre) { const f = frames[i]; for (let p = 0; p < N; p++) { const v = f[p]; if (v > hi[p]) hi[p] = v; if (v < lo[p]) lo[p] = v; } }
  const bx = box ? [box[0] * W, box[1] * W, box[2] * H, box[3] * H] : null, inBox = (x, y) => bx && x >= bx[0] && x <= bx[1] && y >= bx[2] && y <= bx[3];
  const yMax = Math.floor(tee.y - 0.04 * H), cands = [], seen = new Uint8Array(N), stack = [];
  for (let i = 0; i < n; i++) { cands.push([]); if (ts[i] < hit + C.t0) continue; const f = frames[i]; seen.fill(0);
    for (let y = 2; y < yMax; y++) for (let x = 2; x < W - 2; x++) { const p = y * W + x; if (seen[p]) continue; const v = f[p], sg = v - hi[p] >= C.thr ? 1 : lo[p] - v >= C.thr ? -1 : 0; if (!sg) continue;
        let sx = 0, sy = 0, c = 0, pk = 0; stack.length = 0; stack.push(p); seen[p] = 1;
        while (stack.length) { const q = stack.pop(), qx = q % W, qy = (q - qx) / W, d = sg > 0 ? f[q] - hi[q] : lo[q] - f[q]; sx += qx; sy += qy; c++; if (d > pk) pk = d; if (c > C.maxA * 4) break;
          for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const nx = qx + dx, ny = qy + dy; if (nx < 1 || ny < 1 || nx >= W - 1 || ny >= yMax) continue; const r = ny * W + nx; if (seen[r]) continue; const dv = sg > 0 ? f[r] - hi[r] : lo[r] - f[r]; if (dv >= C.thr * 0.6) { seen[r] = 1; stack.push(r); } } }
        if (c < 2 || c > C.maxA) continue; const cx = sx / c, cy = sy / c, ex = cx - tee.x, ey = cy - tee.y, er = Math.hypot(ex, ey) || 1;
        if (inBox(cx, cy) || er < 0.1 * H || -ey / er < C.cone) continue; /* 出手那幾格的方向不一定可靠（可能抓到的是桿頭），所以只要求在球座上方的扇形裡 */ cands[i].push({ x: cx, y: cy, i, a: c, pk, sg }); } }
  /* 串起來：同一種（亮或暗）、相鄰格子離得近；球越飛越遠，在畫面上越走越慢 */
  const chains = [];
  for (let i = 0; i < n; i++) for (const q of cands[i]) { let best = null, bd = 1e9; for (const ch of chains) { const l = ch[ch.length - 1]; if (l.sg !== q.sg || q.i - l.i < 1 || q.i - l.i > C.gap + 1) continue; const d = Math.hypot(q.x - l.x, q.y - l.y) / (q.i - l.i); if (d <= C.link * H && d < bd) { bd = d; best = ch; } } if (best && best[best.length - 1].i < q.i) best.push(q); else chains.push([q]); }
  const good = [];
  for (const ch of chains) { if (ch.length < C.minN) continue; const a = ch[0], b = ch[ch.length - 1], span = Math.hypot(b.x - a.x, b.y - a.y); let path = 0; for (let k = 1; k < ch.length; k++) path += Math.hypot(ch[k].x - ch[k - 1].x, ch[k].y - ch[k - 1].y);
    /* 原地抖動的不是球（燈、反光）；來回亂跳的也不是 */ if (span < 0.012 * H || path > span * 2.2 + 0.01 * H) continue; good.push({ ch, sc: ch.length + 4 * Math.min(1, span / (0.1 * H)) }); }
  good.sort((p, q) => q.sc - p.sc); return good.slice(0, C.top || 3).map(gd => { const pick = gd.ch, step = Math.max(1, Math.floor(pick.length / 24)), out = []; for (let k = 0; k < pick.length; k += step) out.push({ x: pick[k].x, y: pick[k].y, t: ts[pick[k].i] }); return out; }); };
/* r：只靠出手那幾格配出來的結果；rerun(extra)：用同一批畫格、多帶 extra 這些點再配一次。配得上（用時間配出仰角和球速）才換，不然留原來的 */
SWING.ballRefine = (r, rerun, frames, W, H, ts, hit, box, o) => {
  if (!r || !r.pts || !r.pts.length || !r.o || !r.q || !r.q.fl || typeof r.q.fl !== "object" || (r.q.fl.tg != null && !r.q.fl.few)) return r;
  const tee = { x: r.o.x * W, y: r.o.y * H }, sets = SWING.lateBall(frames, W, H, ts, hit, box, tee, null, o); let why = "";
  for (const late of sets) { if (late.length < 4) continue; const r2 = rerun(late), f2 = r2 && r2.q && r2.q.fl; if (r2 && r2.pts && r2.pts.length && f2 && typeof f2 === "object" && f2.all) return Object.assign(r2, { late: late.length, latePts: late.map(q => [+(q.x / W).toFixed(4), +(q.y / H).toFixed(4), +(q.t - hit).toFixed(3)]) }); why = f2 && (typeof f2 === "string" ? f2 : f2.tT) || (r2 && r2.bad) || "沒配"; }
  return Object.assign(r, { late: sets.length ? sets[0].length : 0, lateBad: why || undefined }); };
