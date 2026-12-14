  /* ---- 站位偵測（使用者 2026-12-14 issue #220）：錄影前在預覽上找人。
     畫面空空的（自己錄自己，一開始沒人）→ 照原本的預設人形和球圈；
     偵測到人、站著不走動約 1 秒（不管姿勢，使用者 2026-12-14：知道那是人就好）→ 沿著這個人的邊緣畫出人形；擺好準備擊球的姿勢時，再找（使用者 2026-12-14：不是一個綠圈，是貼著人的輪廓），腳前方的球畫紅點（找得到真的球就畫在球上，找不到用身高比例推的位置）；人離開 2 秒以上 → 回到預設。
     輪廓用姿勢模型的分割遮罩（另外一個開了 outputSegmentationMasks 的模型，只在這裡用）：每一列取人最左、最右的點，左邊往下、右邊往上接成一圈；只看骨架範圍附近，旁邊別的人不算。
     偵測到的結果寫進除錯紀錄「站位偵測」和錄影檔的 MIsw.aim.det（之後出錯時拿來查）。
     只在按錄影之前跑（錄影中交給邊錄邊算）；每 0.5 秒一格，用同一個姿勢模型，耗電有限 ---- */
  const STAND = (() => {
    let on = false, rec = false, v = null, cb = null, tmr = 0, hist = [], cur = null, lostAt = 0, busy = false, seg = null, segP = null;
    const C = () => Object.assign({ every: 500, need: 3, lost: 2000, tilt: 12, move: 0.03, size: 0.06, recEvery: 700, recNeed: 2, still: 0.03, agree: 0.04 }, (SWING.CFG && SWING.CFG.stand) || {});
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
      return { box: [x0, x1, y0, fy], h: fy - y0, feet: [fx, fy], side: hx2 >= fx ? 1 : -1, stance, hands: [hx2 * asp, (lm[15].y + lm[16].y) / 2] };
    };
    /* 遮罩 → 輪廓（畫面比例 0–1）：骨架範圍左右各放寬 25%，每一列取遮罩最左、最右，約 48 列 */
    const outline = (m, mw, mh, box) => { const xa = Math.max(0, Math.floor((box[0] - (box[1] - box[0]) * 0.25) * mw)), xb = Math.min(mw - 1, Math.ceil((box[1] + (box[1] - box[0]) * 0.25) * mw)), ya = Math.max(0, Math.floor((box[2] - 0.03) * mh)), yb = Math.min(mh - 1, Math.ceil((box[3] + 0.02) * mh)), st = Math.max(1, Math.round((yb - ya) / 48)), Lp = [], Rp = [];
      for (let y = ya; y <= yb; y += st) { let l = -1, r = -1; for (let x = xa; x <= xb; x++) if (m[y * mw + x] > 0.5) { if (l < 0) l = x; r = x; } if (l >= 0 && r - l >= 1) { Lp.push([l / mw, y / mh]); Rp.push([(r + 1) / mw, y / mh]); } }
      return Lp.length >= 6 ? Lp.concat(Rp.reverse()).map(q => [+q[0].toFixed(4), +q[1].toFixed(4)]) : null; };
    /* 腳前方的球（和離線驗證 scripts/ball_model/stand_ball_check.py 同一套）：先照身高比例推（兩腳中間往手那一側 bu 個站姿高度、比腳高 0.083 個），
       再從原始畫格裁出推的位置附近（半徑 0.5 個站姿高度，但只接受 0.2 以內的），找比周圍亮、夠白、圓、大小像一顆球（直徑約站姿高度的 3%）的小點，人的範圍除外；找不到就用推的 */
    const bcv = document.createElement("canvas"), bcx = bcv.getContext("2d", { willReadFrequently: true });
    const findBall = (p, mask, mw, mh) => {
      const vw = v.videoWidth, vh = v.videoHeight, bu = (C().bu || 0.52), pred = [p.feet[0] + p.side * bu * p.h * vh / vw, p.feet[1] - 0.083 * p.h], dball = p.h * vh * 0.029;
      const rad = p.h * vh * 0.5, k = Math.min(1, 14 / Math.max(1, dball)), x0 = Math.max(0, pred[0] * vw - rad), y0 = Math.max(0, pred[1] * vh - rad), sw = Math.min(vw, pred[0] * vw + rad) - x0, sh = Math.min(vh, pred[1] * vh + rad) - y0;
      const out = { pred: pred.map(x => +x.toFixed(4)) }; if (sw < 8 || sh < 8) return out;
      const w = Math.max(8, Math.round(sw * k)), h = Math.max(8, Math.round(sh * k)), d = dball * k; bcv.width = w; bcv.height = h; bcx.drawImage(v, x0, y0, sw, sh, 0, 0, w, h);
      const px = bcx.getImageData(0, 0, w, h).data, g = new Float32Array(w * h); for (let i = 0; i < w * h; i++) g[i] = 0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2];
      const I = new Float64Array((w + 1) * (h + 1)); for (let y = 0; y < h; y++) { let r = 0; for (let x = 0; x < w; x++) { r += g[y * w + x]; I[(y + 1) * (w + 1) + x + 1] = I[y * (w + 1) + x + 1] + r; } }
      const R = Math.max(2, Math.round(d * 1.5)), bg = (x, y) => { const a = Math.max(0, x - R), b = Math.max(0, y - R), c = Math.min(w, x + R + 1), e = Math.min(h, y + R + 1); return (I[e * (w + 1) + c] - I[b * (w + 1) + c] - I[e * (w + 1) + a] + I[b * (w + 1) + a]) / ((c - a) * (e - b)); };
      const grow = d * 1.0, inMask = (x, y) => { if (!mask) return false; const fx = (x0 + x / k) / vw, fy = (y0 + y / k) / vh; for (const [ox, oy] of [[0, 0], [grow, 0], [-grow, 0], [0, grow], [0, -grow]]) { const mx = Math.round((fx + ox / k / vw) * mw), my = Math.round((fy + oy / k / vh) * mh); if (mx >= 0 && my >= 0 && mx < mw && my < mh && mask[my * mw + mx] > 0.3) return true; } return false; };
      const on = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const q = y * w + x; if (g[q] > 150 && g[q] - bg(x, y) > 25) on[q] = 1; }
      const seen = new Uint8Array(w * h), cand = [];
      for (let q0 = 0; q0 < w * h; q0++) { if (!on[q0] || seen[q0]) continue; const st = [q0]; seen[q0] = 1; let n = 0, sx = 0, sy = 0, xa = w, xb = 0, ya = h, yb = 0; while (st.length) { const q = st.pop(), x = q % w, y = (q - x) / w; n++; sx += x; sy += y; if (x < xa) xa = x; if (x > xb) xb = x; if (y < ya) ya = y; if (y > yb) yb = y; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; const r = Y * w + X; if (on[r] && !seen[r]) { seen[r] = 1; st.push(r); } } }
        const bw = xb - xa + 1, bh = yb - ya + 1, dd = (bw + bh) / 2; if (dd < d * 0.35 || dd > d * 3 || n < 0.5 * bw * bh || Math.max(bw, bh) > 1.8 * Math.min(bw, bh)) continue;
        const cx = sx / n, cy = sy / n; if (inMask(cx, cy)) continue; const fx = (x0 + cx / k) / vw, fy = (y0 + cy / k) / vh;
        const dist = Math.hypot((fx - pred[0]) * vw, (fy - pred[1]) * vh) / (p.h * vh); cand.push({ x: fx, y: fy, dist, s: dist + Math.abs(Math.log(dd / d)) * 0.1 }); }
      cand.sort((a, b) => a.s - b.s); out.n = cand.length; /* 只接受推的位置附近（0.2 個站姿高度）的白點，找不到就畫在推的位置，不跳到遠處的籃子、別的球（2026-12-14 模擬） */ if (cand.length && cand[0].dist < 0.2) out.ball = [+cand[0].x.toFixed(4), +cand[0].y.toFixed(4)]; return out; };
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
    const segModel = () => seg ? Promise.resolve(seg) : (segP = segP || make("IMAGE", ST.delegate || "CPU", { outputSegmentationMasks: true }).catch(() => make("IMAGE", "CPU", { outputSegmentationMasks: true })).then(x => (seg = x)));
    const tick = async () => {
      if (!on || busy) return; busy = true;
      try {
        await segModel(); if (!on || !v || !v.videoWidth || v.paused) return;
        const t1 = performance.now(), asp = shrink(v), r = seg.detect(small), lm = r && r.landmarks && r.landmarks[0], p = lm ? pose(lm, asp) : null, now = performance.now();
        if (p && r.segmentationMasks && r.segmentationMasks[0]) { const M = r.segmentationMasks[0]; try { const m = M.getAsFloat32Array(); p.ol = outline(m, M.width, M.height, p.box); if (p.ol) p.col = pickCol(p.ol, p.box); const pv = hist[hist.length - 1]; p.still = !!(p.stance && pv && pv.stance && Math.hypot(p.hands[0] - pv.hands[0], p.hands[1] - pv.hands[1]) < C().still * p.h && Math.hypot(p.feet[0] - pv.feet[0], p.feet[1] - pv.feet[1]) < C().move); /* 找球只在人站穩的那幾格：準備擊球的姿勢、雙手和腳跟上一格比都沒動（使用者 2026-12-14：人晃來晃去時找球，危險因子很大） */ if (p.still) { p.fb = findBall(p, m, M.width, M.height); const B = p.fb && (p.fb.ball || p.fb.pred); if (B) p.bcol = pickBallCol(B, p.h); } } catch (e) {} }
        try { (r.segmentationMasks || []).forEach(M => M.close()); } catch (e) {}
        if (p) { hist.push(p); if (hist.length > Math.max(C().need, C().recNeed)) hist.shift(); lostAt = 0; } else { hist = []; if (!lostAt) lostAt = now; }
        /* 連續 need 格都站好、腳的位置和身高都沒什麼變＝站穩了 */
        const need = rec ? C().recNeed : C().need, st = hist.length >= need && hist.every(q => Math.hypot(q.feet[0] - hist[0].feet[0], q.feet[1] - hist[0].feet[1]) < C().move && Math.abs(q.h - hist[0].h) < C().size * hist[0].h);
        if (st) { const q = hist[hist.length - 1], nb = q.fb && q.fb.ball, moved = !cur || (q.stance && !cur.stance) || (q.fb && !cur.pred) || (q.fb && !cur.ball && agreeBall(q, asp)) || Math.hypot(q.feet[0] - cur.feet[0], q.feet[1] - cur.feet[1]) > C().move || Math.abs(q.h - cur.h) > C().size * cur.h || (rec && nb && (!cur.ball || Math.hypot(nb[0] - cur.ball[0], (nb[1] - cur.ball[1]) / cur.asp) > 0.015 * cur.h));
          if (moved) { cur = { box: q.box.map(x => +x.toFixed(4)), h: +q.h.toFixed(4), feet: q.feet.map(x => +x.toFixed(4)), asp: +asp.toFixed(4), ol: q.ol || null, col: q.col || null, side: q.side, stance: q.stance, pred: q.fb ? q.fb.pred : null, ball: agreeBall(q, asp), bcol: q.bcol || null, nb: q.fb ? q.fb.n || 0 : 0, rec, ms: Math.round(performance.now() - t1) }; dlog("站位偵測", Object.assign({}, cur, { ol: cur.ol ? cur.ol.length : 0 })); cb && cb(cur); } }
        else if (cur && lostAt && now - lostAt > C().lost) { cur = null; dlog("站位偵測", { lost: true }); cb && cb(null); }
      } catch (e) { dlog("站位偵測", { err: String(e && e.message || e).slice(0, 60) }); stop(); } finally { busy = false; }
    };
    const stop = () => { on = false; clearInterval(tmr); tmr = 0; };
    return {
      start: (video, onChange) => { if (SWING.CFG.stand === false) return; stop(); v = video; cb = onChange; hist = []; cur = null; lostAt = 0; rec = false; on = true; tmr = setInterval(tick, C().every); },
      /* 開始錄影：改成錄影中的節奏（SWING.CFG.stand.inRec === false 就停掉，回到原本錄影中不偵測） */
      record: () => { if (!on) return; clearInterval(tmr); if ((C().inRec) === false) { stop(); return; } rec = true; hist = []; cur = null; /* 錄影中的畫面是另一層，站好的位置要重新通知一次才畫得出來 */ tmr = setInterval(tick, C().recEvery); },
      stop, now: () => cur
    };
  })();
  ST.stand = STAND;
