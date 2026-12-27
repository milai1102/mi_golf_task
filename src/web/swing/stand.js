  /* ---- 站位偵測（使用者 2026-12-14 issue #220）：錄影前在預覽上找人。
     畫面空空的（自己錄自己，一開始沒人）→ 照原本的預設人形和球圈；
     偵測到人、站著不走動約 1 秒（不管姿勢，使用者 2026-12-14：知道那是人就好）→ 沿著這個人的邊緣畫出人形；擺好準備擊球的姿勢時，再找（使用者 2026-12-14：不是一個綠圈，是貼著人的輪廓），腳前方的球畫紅點（找得到真的球就畫在球上，找不到用身高比例推的位置）；人離開 2 秒以上 → 回到預設。
     輪廓用姿勢模型的分割遮罩（另外一個開了 outputSegmentationMasks 的模型，只在這裡用）：每一列取人最左、最右的點，左邊往下、右邊往上接成一圈；只看骨架範圍附近，旁邊別的人不算。
     偵測到的結果寫進除錯紀錄「站位偵測」和錄影檔的 MIsw.aim.det（之後出錯時拿來查）。
     只在按錄影之前跑（錄影中交給邊錄邊算）；每 0.5 秒一格，用同一個姿勢模型，耗電有限 ---- */
  const STAND = (() => {
    let on = false, rec = false, v = null, cb = null, tmr = 0, hist = [], cur = null, lostAt = 0, busy = false, seg = null, segP = null, dead = false;
    const C = () => Object.assign({ every: 220, need: 2, lost: 1500, tilt: 12, move: 0.05, size: 0.1, walk: 0.3, recEvery: 500, recNeed: 2, still: 0.03, agree: 0.04 }, (SWING.CFG && SWING.CFG.stand) || {});
    /* 錄影中（使用者 2026-12-14：每一桿也把人形和球找出來、即時畫出來，先做來實驗）：每 0.7 秒一格、連續 2 格站好就算；球換了位置（超過半顆球）也更新，每一桿站好都重新找一次球；每次偵測的耗時記在除錯紀錄 */
    /* 一格骨架 → 是不是「站好準備擊球」，是的話給人的範圍（畫面比例 0–1）、站姿高度、兩腳中間 */
    const pose = (lm, asp) => {
      const vis = i => (lm[i].visibility == null ? 1 : lm[i].visibility);
      if (Math.min(vis(11), vis(12), vis(23), vis(24)) < 0.5 || Math.max(vis(27), vis(28)) < 0.5) return null;
      const sx = (lm[11].x + lm[12].x) / 2 * asp, sy = (lm[11].y + lm[12].y) / 2, hx = (lm[23].x + lm[24].x) / 2 * asp, hy = (lm[23].y + lm[24].y) / 2;
      const tilt = Math.atan2(Math.abs(sx - hx), hy - sy) * 180 / Math.PI, wy = Math.max(lm[15].y, lm[16].y);
      const stance = tilt > C().tilt && wy > sy + 0.6 * (hy - sy); /* 人形不需要這一條（使用者 2026-12-14：知道那是人就好）；只有站好準備擊球時才找球—— 上身前傾、雙手在軀幹下段以下＝準備擊球；走動、站直聊天、上桿都不算（2026-12-14 測試集：從偏低、偏正面拍時，準備擊球的雙手看起來和髖部一樣高，原本「低於髖部」漏掉 12 桿） */
      const ids = [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32].filter(i => vis(i) > 0.3), xs = ids.map(i => lm[i].x), ys = ids.map(i => lm[i].y);
      const foot = [27, 28, 29, 30, 31, 32].filter(i => vis(i) > 0.3), fy = Math.max(...foot.map(i => lm[i].y)), fx = foot.reduce((a, i) => a + lm[i].x, 0) / foot.length;
      const top = Math.min(...ys), hgt = fy - top, head = hgt * 0.07; /* 骨架最高點是眼睛、耳朵，頭頂再高一點 */
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.max(0, top - head);
      const hx2 = (lm[15].x + lm[16].x) / 2; /* 球在手的那一側（右打、左打不用另外設） */
      return { box: [x0, x1, y0, fy], h: fy - y0, feet: [fx, fy], side: (Math.abs(hx2 - fx) * asp < 0.05 * (fy - y0) && Math.abs(hx2 * asp - hx) > 0.1 * (hy - sy) ? hx2 * asp - hx : hx2 - fx) >= 0 ? 1 : -1 /* 雙手就在腳的正上方（貼著身體的小切）：改看雙手在臀部的哪一邊（2026-12-27，和 hitchk.js 的 SWING.sideOf 同一個規則） */, stance, hands: [hx2 * asp, (lm[15].y + lm[16].y) / 2] };
    };
    /* 遮罩 → 輪廓（畫面比例 0–1）：骨架範圍左右各放寬 25%，每一列取遮罩最左、最右，約 48 列 */
    const outline = (m, mw, mh, box) => { const xa = Math.max(0, Math.floor((box[0] - (box[1] - box[0]) * 0.25) * mw)), xb = Math.min(mw - 1, Math.ceil((box[1] + (box[1] - box[0]) * 0.25) * mw)), ya = Math.max(0, Math.floor((box[2] - 0.03) * mh)), yb = Math.min(mh - 1, Math.ceil((box[3] + 0.02) * mh)), st = Math.max(1, Math.round((yb - ya) / 48)), Lp = [], Rp = [];
      for (let y = ya; y <= yb; y += st) { let l = -1, r = -1; for (let x = xa; x <= xb; x++) if (m[y * mw + x] > 0.5) { if (l < 0) l = x; r = x; } if (l >= 0 && r - l >= 1) { Lp.push([l / mw, y / mh]); Rp.push([(r + 1) / mw, y / mh]); } }
      return Lp.length >= 6 ? Lp.concat(Rp.reverse()).map(q => [+q[0].toFixed(4), +q[1].toFixed(4)]) : null; };
    /* 腳前方的球（離線驗證 scripts/ball_model/stand_ball_eval.py 的 web_pick，逐步一樣；答案是 132 桿逐張看站穩那一格標的 data/swing/truth/stand_ball.json）：
       先用雙手和兩腳的相對位置推球在哪裡（119 桿配的直線，換一段影片驗證過：九成以上離球不到 0.15 個站姿高度），再在推的位置 0.2 個站姿高度內，
       找和周圍顏色差最多的小圓點（Lab 色差、中心比外圈亮；不只白球，橘色的練習球也算，使用者 2026-12-14），乘上離推的位置近不近，取最高的；不夠明顯就用推的。
       範圍鎖在推的位置附近，所以不會跳到遠處的籃子、別的球（使用者：框在那顆球附近就好，離譜的才是全錯） */
    const PRI = { ax: [1.96, -1.32, -0.45], ay: [-0.47, 0.98, 0.49] }, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
    const predBall = (p, asp) => { const hx = (p.hands[0] - p.feet[0] * asp) * p.side / p.h, hy = (p.hands[1] - p.feet[1]) / p.h;
      const dx = clamp(PRI.ax[0] * hx + PRI.ax[1] * hy + PRI.ax[2], 0.2, 0.8), dy = clamp(PRI.ay[0] * hx + PRI.ay[1] * hy + PRI.ay[2], -0.3, 0.05); return [p.feet[0] + p.side * dx * p.h / asp, p.feet[1] + dy * p.h]; };
    /*BALLPICK*/ /* 純計算（tests/stand_ball.js 拿離線裁好的圖逐張比對 scripts/ball_model/stand_ball_eval.py 的 web_pick）：px＝裁出來的 RGBA（球約 12 像素），pm＝人的遮罩，
       (pX, pY)＝推的位置，Hk＝站姿高度（像素）。每一點三種大小：中心方框和外圈方框的 Lab 色差（中心要比外圈亮），而且和 8 個方向的旁邊都要有色差（圓的才算，桿身、桿頭邊順著線的方向顏色一樣），顏色越鮮豔打越多折（cpen：白的優先，橘色的球座排後面；附近沒有白點時橘色的球照樣選得到），
       乘上離推的位置近不近（高斯 sig，超過 rmax 不看），取最高的那一點 */
    const ballPick = (px, w, h, pm, pX, pY, Hk, P) => {
      const lin = c => (c /= 255) > 0.04045 ? Math.pow((c + 0.055) / 1.055, 2.4) : c / 12.92, flab = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116, W1 = w + 1, I = [0, 1, 2].map(() => new Float64Array(W1 * (h + 1)));
      for (let y = 0; y < h; y++) { const r = [0, 0, 0]; for (let x = 0; x < w; x++) { const q = y * w + x, R = lin(px[q * 4]), G = lin(px[q * 4 + 1]), B = lin(px[q * 4 + 2]);
        const fx = flab((R * 0.4124 + G * 0.3576 + B * 0.1805) / 0.95047), fy = flab(R * 0.2126 + G * 0.7152 + B * 0.0722), fz = flab((R * 0.0193 + G * 0.1192 + B * 0.9505) / 1.08883), L = [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
        for (let c = 0; c < 3; c++) { r[c] += L[c]; I[c][(y + 1) * W1 + x + 1] = I[c][y * W1 + x + 1] + r[c]; } } }
      const box = (x, y, a) => { x = Math.min(w - 1, Math.max(0, x)); y = Math.min(h - 1, Math.max(0, y)); const xa = Math.max(0, x - a), ya = Math.max(0, y - a), xb = Math.min(w, x + a + 1), yb = Math.min(h, y + a + 1), n = (xb - xa) * (yb - ya); return I.map(T => (T[yb * W1 + xb] - T[ya * W1 + xb] - T[yb * W1 + xa] + T[ya * W1 + xa]) / n); };
      const near = (x, y) => { for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const X = x + dx, Y = y + dy; if (X >= 0 && Y >= 0 && X < w && Y < h && pm[Y * w + X]) return true; } return false; };
      const dE = (c, o) => Math.hypot(c[0] - o[0], c[1] - o[1], c[2] - o[2]), DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]];
      const RS = [3.7, 5.0, 6.6].map(r => { const a = Math.max(1, Math.round(0.6 * r)), b = Math.round(2 * r); return [a, b, DIRS.map(([dx, dy]) => { const f = dx && dy ? 1.414 : 1; return [Math.round(dx * b / f), Math.round(dy * b / f)]; })]; });
      let bw = 0, bx = -1, by = -1;
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const dd = Math.hypot(x - pX, y - pY) / Hk; if (dd >= P.rmax) continue; const wp = Math.exp(-0.5 * (dd / P.sig) ** 2); if (wp <= bw || near(x, y)) continue;
        let vb = 0; for (const [a, b, off] of RS) { const c = box(x, y, a), o = box(x, y, b); if (c[0] - o[0] <= 3) continue; let v = dE(c, o); for (const [ox, oy] of off) { if (v <= vb) break; const sd = box(x + ox, y + oy, a); v = c[0] - sd[0] > 0 ? Math.min(v, dE(c, sd)) : 0; } if (P.cpen) v *= 1 - P.cpen * Math.min(1, Math.hypot(c[1], c[2]) / 40); if (v > vb) vb = v; }
        const ww = Math.min(vb, P.vmax) / P.vmax * wp; if (ww > bw) { bw = ww; bx = x; by = y; } }
      return { bw, bx, by }; }; /*BALLPICK_END*/
    const bcv = document.createElement("canvas"), bcx = bcv.getContext("2d", { willReadFrequently: true });
    const findBall = (p, mask, mw, mh) => {
      const vw = v.videoWidth, vh = v.videoHeight, asp = vw / vh, pred = predBall(p, asp), H = p.h * vh, P = Object.assign({ sig: 0.08, rmax: 0.18, vmax: 25, wmin: 0.1, cpen: 0.5 }, C().ball || {});
      const k = Math.min(1, 12 / (0.029 * H)), R = P.rmax * H, x0 = Math.max(0, pred[0] * vw - R), y0 = Math.max(0, pred[1] * vh - R), sw = Math.min(vw, pred[0] * vw + R) - x0, sh = Math.min(vh, pred[1] * vh + R) - y0;
      const out = { pred: pred.map(x => +x.toFixed(4)) }; if (sw < 8 || sh < 8) return out;
      const w = Math.max(8, Math.round(sw * k)), h = Math.max(8, Math.round(sh * k)), n = w * h; bcv.width = w; bcv.height = h; bcx.drawImage(v, x0, y0, sw, sh, 0, 0, w, h);
      const px = bcx.getImageData(0, 0, w, h).data, pm = new Uint8Array(w * h);
      if (mask) for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const mx = Math.round((x0 + x / k) / vw * mw), my = Math.round((y0 + y / k) / vh * mh); if (mx >= 0 && my >= 0 && mx < mw && my < mh && mask[my * mw + mx] > 0.3) pm[y * w + x] = 1; }
      const { bw, bx, by } = ballPick(px, w, h, pm, (pred[0] * vw - x0) * k, (pred[1] * vh - y0) * k, H * k, P);
      out.w = +bw.toFixed(3); if (bw >= P.wmin && bx >= 0) out.ball = [+((x0 + bx / k) / vw).toFixed(4), +((y0 + by / k) / vh).toFixed(4)]; return out; };
    /* 外框的顏色跟著背景挑（使用者 2026-12-14：要根據背景挑適當的顏色）：人形外面一圈（往外推人寬的 12%）取樣背景的平均顏色，
       綠、桃紅、青藍、黃四種裡挑和背景差最多的（加權 RGB 距離）；草地、綠色墊子上就不會用綠色 */
    const COLS = ["#7CFF9B", "#FF4FD8", "#3BD5FF", "#FFE14D"], rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
    const pickCol = (ol, box) => { try { const w = small.width, h = small.height, img = sctx.getImageData(0, 0, w, h).data, cx = (box[0] + box[1]) / 2, cy = (box[2] + box[3]) / 2, push = (box[1] - box[0]) * 0.12; let r = 0, g = 0, b = 0, n = 0;
        for (const q of ol) { const dx = q[0] - cx, dy = q[1] - cy, d = Math.hypot(dx, dy) || 1, x = Math.round((q[0] + dx / d * push) * w), y = Math.round((q[1] + dy / d * push) * h); if (x < 0 || y < 0 || x >= w || y >= h) continue; const i = (y * w + x) * 4; r += img[i]; g += img[i + 1]; b += img[i + 2]; n++; }
        if (!n) return COLS[0]; const bg = [r / n, g / n, b / n]; let best = COLS[0], bd = -1; for (const c of COLS) { const k = rgb(c), d = Math.sqrt(2 * (k[0] - bg[0]) ** 2 + 4 * (k[1] - bg[1]) ** 2 + 3 * (k[2] - bg[2]) ** 2); if (d > bd) { bd = d; best = c; } } return best; } catch (e) { return COLS[0]; } };
    /* 球記號的顏色：球四周一圈（0.09–0.15 個站姿高度）的背景平均色，白、綠、桃紅、青藍、黃裡挑差最多的；白色偏好一點（使用者 2026-12-14：白的看起來舒服） */
    const pickBallCol = (b, hh) => { try { const w = small.width, h = small.height, img = sctx.getImageData(0, 0, w, h).data; let r = 0, g = 0, bl = 0, n = 0;
        for (let a = 0; a < 24; a++) for (const rr of [0.09, 0.12, 0.15]) { const x = Math.round((b[0] + Math.cos(a / 24 * 6.2832) * rr * hh * h / w) * w), y = Math.round((b[1] + Math.sin(a / 24 * 6.2832) * rr * hh) * h); if (x < 0 || y < 0 || x >= w || y >= h) continue; const i = (y * w + x) * 4; r += img[i]; g += img[i + 1]; bl += img[i + 2]; n++; }
        if (!n) return "#FFFFFF"; const bg = [r / n, g / n, bl / n]; let best = "#FFFFFF", bd = -1; for (const c of ["#FFFFFF"].concat(COLS)) { const k = rgb(c), d = Math.sqrt(2 * (k[0] - bg[0]) ** 2 + 4 * (k[1] - bg[1]) ** 2 + 3 * (k[2] - bg[2]) ** 2) * (c === "#FFFFFF" ? 1.15 : 1); if (d > bd) { bd = d; best = c; } } return best; } catch (e) { return "#FFFFFF"; } };
    /* 球的位置要站穩的幾格都找到、而且彼此差不到 agree 個站姿高度才算：取中間值；不一致就只畫推的位置 */
    const agreeBall = (q, asp) => { if (!q.fb) return null; const bs = hist.filter(x => x.still && x.fb && x.fb.ball).map(x => x.fb.ball); if (bs.length < 2) return null;
      const med = [0, 1].map(i => bs.map(b => b[i]).sort((a, b) => a - b)[bs.length >> 1]); if (!bs.every(b => Math.hypot((b[0] - med[0]) * asp, b[1] - med[1]) < C().agree * q.h)) return null; return med.map(x => +x.toFixed(4)); };
    const segModel = () => { if (seg) return Promise.resolve(seg); if (segP) return segP; const P = segP = make("IMAGE", ST.delegate || "CPU", { outputSegmentationMasks: true }).catch(() => make("IMAGE", "CPU", { outputSegmentationMasks: true })).then(x => { if (segP !== P) { try { x.close(); } catch (e) {} return null; } return (seg = x); }); return P; };
    const tick = async () => {
      if (!on || busy) return; busy = true;
      try {
        const SM = await segModel(); if (!on || !SM || seg !== SM || !v || !v.videoWidth || v.paused) return;
        const t1 = performance.now(), asp = shrink(v), r = seg.detect(small), lm = r && r.landmarks && r.landmarks[0], p = lm ? pose(lm, asp) : null, now = performance.now();
        if (p && r.segmentationMasks && r.segmentationMasks[0]) { const M = r.segmentationMasks[0]; try { const m = M.getAsFloat32Array(); p.ol = outline(m, M.width, M.height, p.box); if (p.ol) p.col = pickCol(p.ol, p.box); const pv = hist[hist.length - 1]; p.still = !!(p.stance && pv && pv.stance && Math.hypot(p.hands[0] - pv.hands[0], p.hands[1] - pv.hands[1]) < C().still * p.h && Math.hypot(p.feet[0] - pv.feet[0], p.feet[1] - pv.feet[1]) < C().move); /* 找球只在人站穩的那幾格：準備擊球的姿勢、雙手和腳跟上一格比都沒動（使用者 2026-12-14：人晃來晃去時找球，危險因子很大） */ if (p.still) { p.fb = findBall(p, m, M.width, M.height); const B = p.fb && (p.fb.ball || p.fb.pred); if (B) p.bcol = pickBallCol(B, p.h); } } catch (e) {} }
        try { (r.segmentationMasks || []).forEach(M => M.close()); } catch (e) {}
        /* 出現要快、不能晃一下就不見（使用者 2026-12-15：要即時才有互動的感覺；手拿著拍一定會晃）：
           連續 need 格（約 0.3–0.5 秒）腳和身高差不多＝站好了，馬上出現；出現之後每一格跟著人平滑移動（一半舊的、一半新的）；
           漏掉幾格、晃一下都不動它，連續 lost 毫秒找不到人才收起來；人真的在走（一秒內腳移動超過 walk 個站姿高度）也收起來，站好再出現 */
        if (p) { hist.push(p); if (hist.length > 5) hist.shift(); lostAt = 0; } else { if (!lostAt) lostAt = now; if (now - lostAt > 700) hist = []; }
        const need = rec ? C().recNeed : C().need, dq = (a, b) => Math.hypot((a.feet[0] - b.feet[0]) * asp, a.feet[1] - b.feet[1]);
        if (p) { const q = p, tail = hist.slice(-need), st = tail.length >= need && tail.every(x => dq(x, tail[0]) < C().move && Math.abs(x.h - tail[0].h) < C().size * tail[0].h), old = hist.length >= 4 ? hist[hist.length - 4] : null, walk = !!old && dq(q, old) > C().walk * q.h && dq(q, hist[hist.length - 2]) > C().move * 0.6; /* 一秒內移動很多、而且這一格還在動才算在走（剛走進來站好的不算） */
          if (cur && walk) { cur = null; hist = [q]; dlog("站位偵測", { walk: true }); cb && cb(null); }
          /* 內建的人形是準備擊球的姿勢，所以擺好姿勢（上身前傾、雙手放低）才出現；出現之後只照「擺好姿勢的那幾格」更新位置和大小——上桿時手舉過頭、站直時身高都不一樣，照著變人形會忽大忽小 */ else if (cur || (st && q.stance)) { const k = cur ? 0.5 : 1, fz = !!cur && !q.stance, mix = (a, b) => +(a + (b - a) * k).toFixed(4), ab = agreeBall(q, asp), nb = q.fb && q.fb.ball;
            const big = !cur || q.stance !== cur.stance || (!!q.fb && !cur.pred) || (!!ab && !cur.ball) || (rec && nb && (!cur.ball || Math.hypot(nb[0] - cur.ball[0], (nb[1] - cur.ball[1]) / asp) > 0.015 * cur.h));
            const nx = { box: fz ? cur.box : q.box.map((x, i) => (cur ? mix(cur.box[i], x) : +x.toFixed(4))), h: fz ? cur.h : cur ? mix(cur.h, q.h) : +q.h.toFixed(4), feet: fz ? cur.feet : q.feet.map((x, i) => (cur ? mix(cur.feet[i], x) : +x.toFixed(4))), asp: +asp.toFixed(4), ol: q.ol || (cur && cur.ol) || null, col: (cur && cur.col) || q.col || null, side: cur && !q.stance ? cur.side : q.side, stance: q.stance, pred: q.fb ? q.fb.pred : q.stance && cur ? cur.pred : null, ball: ab || (q.stance && cur && !walk && cur.ball && !(rec && nb) ? cur.ball : null), bcol: q.bcol || (cur && cur.bcol) || null, nb: q.fb ? q.fb.n || 0 : 0, rec, k: (cur ? cur.k : 0) + (big ? 1 : 0), ms: Math.round(performance.now() - t1) };
            const moved = big || !cur || Math.abs(nx.feet[0] - cur.feet[0]) + Math.abs(nx.feet[1] - cur.feet[1]) + Math.abs(nx.h - cur.h) > 0.002; cur = nx; if (big) dlog("站位偵測", Object.assign({}, cur, { ol: cur.ol ? cur.ol.length : 0 })); if (moved) cb && cb(cur); } }
        else if (cur && lostAt && now - lostAt > C().lost) { cur = null; dlog("站位偵測", { lost: true }); cb && cb(null); }
      } catch (e) { dlog("站位偵測", { err: String(e && e.message || e).slice(0, 60) }); /* 模型出錯之後不能再叫它（會整個卡住）：這次打開網頁就不再偵測 */ dead = true; stop(); } finally { busy = false; }
    };
    const stop = () => { on = false; clearInterval(tmr); tmr = 0; };
    /* 放掉分割模型（2026-12-18：錄影中、暫停中網頁被系統關掉三次）：它是另一份姿勢模型（自己的 WebAssembly、GPU 時自己的 WebGL），錄影中邊錄邊算已經有一份。
       原本開始錄影、關相機就放掉，錄完回到預覽再載。2026-12-22 改成留著、只是不算：Chrome 量到每載一次、關一次網頁就多約 20 MB 還不回來，一段錄影載兩次，連錄 10 段多 700 MB 以上。
       只有存大檔（save.js 的 diet）才真的放掉；swing_cfg.mdlKeep: false 恢復每次放掉 */
    const drop = why => { const m = seg; seg = null; segP = null; if (!m) return; /* 出過錯（WebAssembly Aborted）的模型不能 close：closeGraph 會一直轉、整個網頁卡死（2026-12-18 swing_flow 點相機縮圖卡住就是這個），直接丟掉 */ if (dead) { dlog("站位偵測", { drop: why, close: 0 }); return; } const go = () => { if (busy) return setTimeout(go, 100); if (dead) return; try { m.close(); } catch (e) {} dlog("站位偵測", { drop: why }); }; go(); };
    return {
      start: (video, onChange) => { if (SWING.CFG.stand === false || dead) return; stop(); v = video; cb = onChange; hist = []; cur = null; lostAt = 0; rec = false; on = true; tmr = setInterval(tick, C().every); },
      /* 開始錄影：停掉、放掉模型（2026-12-18 起預設；SWING.CFG.stand.inRec: true 才照舊錄影中也偵測，那時候模型不放） */
      record: () => { if (!on) return; clearInterval(tmr); if (!C().inRec) { stop(); if (SWING.CFG.mdlKeep === false) drop("rec"); return; } rec = true; hist = []; cur = null; lostAt = 0; /* 錄影中的畫面是另一層，站好的位置要重新通知一次才畫得出來 */ tmr = setInterval(tick, C().recEvery); },
      /* 一段錄完回到錄影前的節奏（使用者 2026-12-15：錄完留在相機，馬上可以錄下一段） */ preview: () => { if (!v || !cb || SWING.CFG.stand === false || dead) return; clearInterval(tmr); rec = false; hist = []; cur = null; lostAt = 0; on = true; tmr = setInterval(tick, C().every); },
      stop: () => { stop(); if (SWING.CFG.mdlKeep === false) drop("stop"); }, free: () => { stop(); drop("存大檔"); }, state: () => ({ on, seg: !!seg, busy }), now: () => cur, calc: { pose, predBall }
    };
  })();
  ST.stand = STAND;
