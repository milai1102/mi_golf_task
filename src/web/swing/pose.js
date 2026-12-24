  /* ---- 姿勢（實驗室，2026-12-24，docs/2026-12/2026-12-24_揮桿姿勢研究.md）：一顆「姿勢」取代骨架、分析、頻閃。
     只看從後面拍得準的三件事，而且拿這個人自己站姿的位置當尺（不和別人比角度）：
       ① 起身：擊球時臀部離開站姿的線往球靠近（人形遮罩最後面的那一點，不是骨架的髖關節：轉身時髖關節的點自己會往前 1–2%）
       ② 頭升高：擊球時頭頂比站姿高
       ③ 雙手往外繞：下桿的手在同一個高度比上桿靠外
     每一桿各自算，不做平均。鏡頭晃動先用背景量出來扣掉；背景對不起來就不判斷。門檻在 SWING.CFG.pose（swing_cfg.pose 可覆寫）。
     純計算的部分（POSE.path、POSE.pick、POSE.shift、POSE.edge）沒有用到畫面，可以單獨測。 ---- */
  const POSE = (() => {
    const C = () => Object.assign({ ee: 0.04, up: 0.05, ott: 0, cm: 130, vis: 0.4, cam: 0.012, max: 0.3 }, (SWING.CFG && SWING.CFG.pose) || {});
    let seg = null, segP = null; const cv = document.createElement("canvas"), g2 = document.createElement("canvas");
    /* 遮罩只能用 GPU 算：這一版的程式庫用 CPU 輸出遮罩會整個中止（image_frame.cc 的 ChannelSize 檢查；2026-12-24 實測），所以不管找揮桿用哪一種，這裡一律要 GPU；要不到、算到一半中止，這一次開網頁就不再試（segBad），寫「看不清楚」 */ let segBad = false; const segLoad = () => segP || (segP = make("IMAGE", "GPU", { outputSegmentationMasks: true }).then(x => (seg = x)));
    const free = () => { const s = seg; seg = null; segP = null; try { s && s.close(); } catch (e) {} };
    /* 人形遮罩的邊：臀部最後面的那一點（從髖關節往背後走到遮罩的邊，取最後面的一列）、頭頂（鼻子附近每一行往上走到邊） */
    const edge = (lm, m, mw, mh, sg0) => { const hx = (lm[23].x + lm[24].x) / 2, hy = (lm[23].y + lm[24].y) / 2, sy = (lm[11].y + lm[12].y) / 2, wx = (lm[15].x + lm[16].x) / 2, ty = hy - sy; if (!(ty > 0.05)) return null;
      const sg = sg0 || (wx > hx ? 1 : -1), on = (x, y) => x >= 0 && x < mw && y >= 0 && y < mh && m[y * mw + x] > 0.5; let ext = null, rows = 0;
      for (let y = Math.round((hy - 0.18 * ty) * mh); y <= Math.round((hy + 0.3 * ty) * mh); y++) { let x = Math.round(hx * mw); if (!on(x, y)) continue; while (on(x - sg, y)) x -= sg; const e = sg > 0 ? x : x + 1; rows++; if (ext == null || (sg > 0 ? e < ext : e > ext)) ext = e; }
      let top = null; const nx = Math.round(lm[0].x * mw), r = Math.round(0.35 * ty * mh); for (let x = nx - r; x <= nx + r; x++) { let y = Math.round(lm[0].y * mh); if (!on(x, y)) continue; while (on(x, y - 1)) y--; if (top == null || y < top) top = y; }
      if (ext == null || rows < 3 || top == null) return null; return { sg, ext: ext / mw, top: top / mh }; };
    /* 鏡頭動了多少：整張縮小的灰階，人以外的地方分成小塊各自找位移，取中位數；單位：畫面寬、畫面高。塊數不夠（背景沒有紋路）當成沒動，塊和塊對不起來＝不能用 */
    const shift = (a, b, W, H, box) => { const hw = 10, SR = 12, dxs = [], dys = []; let tex = 0;
      for (let py = hw + SR; py + hw + SR < H; py += 20) for (let px = hw + SR; px + hw + SR < W; px += 15) {
        if (box && px > box[0] * W - hw - 4 && px < box[1] * W + hw + 4 && py > box[2] * H - hw - 4 && py < box[3] * H + hw + 4) continue;
        let s1 = 0, s2 = 0, n = 0; for (let y = -hw; y < hw; y++) for (let x = -hw; x < hw; x++) { const v = a[(py + y) * W + px + x]; s1 += v; s2 += v * v; n++; } if (s2 / n - (s1 / n) * (s1 / n) < 36) continue; tex++;
        const sad = (ox, oy) => { let s = 0; for (let y = -hw; y < hw; y++) { const ra = (py + y) * W + px, rb = (py + y + oy) * W + px + ox; for (let x = -hw; x < hw; x++) s += Math.abs(a[ra + x] - b[rb + x]); } return s; };
        let best = Infinity, bx = 0, by = 0, sum = 0, cnt = 0; for (let oy = -SR; oy <= SR; oy += 1) for (let ox = -SR; ox <= SR; ox += 1) { const s = sad(ox, oy); sum += s; cnt++; if (s < best) { best = s; bx = ox; by = oy; } }
        if (!(best < 0.5 * sum / cnt) || Math.abs(bx) === SR || Math.abs(by) === SR) continue; const sub = (m1, c0, p1) => { const d = m1 - 2 * c0 + p1; return d > 0 ? Math.max(-0.5, Math.min(0.5, 0.5 * (m1 - p1) / d)) : 0; };
        dxs.push(bx + sub(sad(bx - 1, by), best, sad(bx + 1, by))); dys.push(by + sub(sad(bx, by - 1), best, sad(bx, by + 1))); }
      const med = A => { const s = A.slice().sort((p, q) => p - q); return s[Math.floor(s.length / 2)]; }; if (dxs.length < 4) return { dx: 0, dy: 0, n: dxs.length, tex, ok: tex < 4 };
      const mx = med(dxs), my = med(dys), sp = med(dxs.map((v, i) => Math.hypot(v - mx, dys[i] - my))); return { dx: mx / W, dy: my / H, n: dxs.length, tex, ok: sp <= 1.2 }; };
    /* 一格：照人的範圍裁出來放大 → 骨架＋遮罩；另外留一張整張縮小的灰階 */
    const shot = (c, bx, sg0) => { const vw = c.videoWidth || c.width, vh = c.videoHeight || c.height, mx = (bx[1] - bx[0]) * 0.12, my = (bx[3] - bx[2]) * 0.06, x0 = Math.max(0, bx[0] - mx) * vw, x1 = Math.min(1, bx[1] + mx) * vw, y0 = Math.max(0, bx[2] - my) * vh, y1 = Math.min(1, bx[3] + my) * vh, sw = Math.max(8, x1 - x0), sh = Math.max(8, y1 - y0), k = Math.min(2, 480 / Math.max(sw, sh)), w = Math.max(2, Math.round(sw * k)), hh = Math.max(2, Math.round(sh * k));
      cv.width = w; cv.height = hh; cv.getContext("2d").drawImage(c, x0, y0, sw, sh, 0, 0, w, hh); const GH = 240, GW = Math.max(8, Math.round(GH * vw / vh)); g2.width = GW; g2.height = GH; const gx = g2.getContext("2d", { willReadFrequently: true }); gx.drawImage(c, 0, 0, GW, GH); const d = gx.getImageData(0, 0, GW, GH).data, gray = new Uint8Array(GW * GH); for (let i = 0; i < gray.length; i++) gray[i] = (d[4 * i] * 77 + d[4 * i + 1] * 150 + d[4 * i + 2] * 29) >> 8;
      const o = { gray, GW, GH, asp: vw / vh }; let r = null; try { r = seg.detect(cv); } catch (e) { o.err = String(e && e.message || e); segBad = true; return o; } const lm = r && r.landmarks && r.landmarks[0], M = r && r.segmentationMasks && r.segmentationMasks[0];
      if (lm && M) { let e = null; try { e = edge(lm, M.getAsFloat32Array(), M.width, M.height, sg0); } catch (er) { o.err = String(er && er.message || er); } const fx = x => (x0 + x * sw) / vw, fy = y => (y0 + y * sh) / vh, vis = i => (lm[i].visibility == null ? 1 : lm[i].visibility);
        if (e) Object.assign(o, { sg: e.sg, butt: fx(e.ext), top: fy(e.top), hip: [fx((lm[23].x + lm[24].x) / 2), fy((lm[23].y + lm[24].y) / 2)], head: [fx(lm[0].x), fy((lm[0].y + lm[7].y + lm[8].y) / 3)], foot: fy((lm[27].y + lm[28].y) / 2), vis: Math.min(Math.max(vis(23), vis(24)), Math.max(vis(27), vis(28))) }); }
      try { ((r && r.segmentationMasks) || []).forEach(q => q.close()); } catch (e) {} return o; };
    /* 雙手的路徑（refine 留下的每一格關節 S.trk）：下桿和上桿在同一個高度時的水平差，+＝下桿比較靠球那一邊 */
    const path = (trk, K, hip, sg, SH, asp) => { if (!trk || !K || !(SH > 0)) return null; const hand = j => { const a = j.lw, b = j.rw, wa = Math.max(a[2], 0.05), wb = Math.max(b[2], 0.05); return [(a[0] * wa + b[0] * wb) / (wa + wb), (a[1] * wa + b[1] * wb) / (wa + wb)]; };
      const pt = p => { const q = hand(p.j); return { t: p.t, px: q[0], py: q[1], x: (q[0] - hip[0]) * asp * sg / SH, y: (hip[1] - q[1]) / SH }; }, T = trk.filter(p => p && p.j && p.j.lw && p.j.rw).sort((p, q) => p.t - q.t), B = T.filter(p => p.t >= K.take - 0.02 && p.t <= K.top + 0.001).map(pt), D = T.filter(p => p.t >= K.top - 0.001 && p.t <= K.hit + 0.001).map(pt);
      if (B.length < 4 || D.length < 3) return null; const ys = A => A.map(p => p.y), lo = Math.max(Math.min(...ys(B)), Math.min(...ys(D))), hi = Math.min(Math.max(...ys(B)), Math.max(...ys(D))); if (!(Math.max(...ys(B)) - Math.min(...ys(B)) > 0.15) || !(hi > lo)) return null;
      const at = (A, y) => { const s = A.slice().sort((p, q) => p.y - q.y); if (y <= s[0].y) return s[0].x; for (let i = 1; i < s.length; i++) if (y <= s[i].y) { const u = (y - s[i - 1].y) / Math.max(1e-9, s[i].y - s[i - 1].y); return s[i - 1].x + (s[i].x - s[i - 1].x) * u; } return s[s.length - 1].x; };
      let sum = 0; for (let i = 0; i < 6; i++) { const y = lo + (0.35 + 0.1 * i) * (hi - lo); sum += at(D, y) - at(B, y); } return { ott: sum / 6, b: B.map(p => [p.px, p.py]), d: D.map(p => [p.px, p.py]) }; };
    /* 這一桿最該看的一件事：超過門檻最多的那一項；都沒有＝好 */
    const pick = (o, c) => { c = c || C(); const L = []; if (o.ee != null && o.ee >= c.ee) L.push({ k: "ee", v: o.ee, r: o.ee / c.ee }); if (c.ott > 0 && o.ott != null && o.ott >= c.ott) L.push({ k: "ott", v: o.ott, r: o.ott / c.ott }); if (o.up != null && o.up >= c.up) L.push({ k: "up", v: o.up, r: o.up / c.up }); L.sort((p, q) => q.r - p.r); const f = L[0] || null; if (f) f.cm = Math.round(f.v * c.cm); return f; };
    const TXT = { ee: ["臀部往前", "練習：臀部貼著椅背揮"], up: ["頭升高", "練習：前傾留到擊球後"], ott: ["雙手往外繞", "練習：下桿先讓雙手往下掉"], ok: ["這一桿沒有起身", ""], no: ["這一桿看不清楚", ""], cam: ["鏡頭在動，沒有判斷", ""], chip: ["切球只畫線，不判斷", ""], busy: ["姿勢分析中", ""] };
    /* 上一桿同一項的數字放在後面（不做平均，只是並排），看下一桿有沒有變好 */ const words = (S, pv) => { const o = S.po; if (!o) return TXT.busy; if (!o.ok) return o.why === "cam" ? TXT.cam : TXT.no; if (o.chip) return TXT.chip; if (!o.find) return TXT.ok; const k = o.find.k, q = pv && pv.po && pv.po.ok && pv.po[k] != null ? "，上一桿 " + Math.max(0, Math.round(pv.po[k] * C().cm)) : ""; return [TXT[k][0] + " " + o.find.cm + " 公分" + q, TXT[k][1]]; };
    /* 算一桿：站姿、擊球各解一格 */
    const run = async (it, tok) => { const S = it.s, V = it.v, K = S.keys, c = C(), t0 = performance.now(), o = { ok: false }; S.po = null; S.poBusy = true;
      try { if (!K || !V.file || !S.box || !S.pose || !S.pose.addr) { o.why = "nofile"; return o; } if (segBad) { o.why = "nogpu"; return o; } try { await segLoad(); } catch (e) { segBad = true; segP = null; o.why = "nogpu"; return o; } if (tok && tok.x) return null; const F = {}; let sg = 0;
        const okD = await decodeEach(V.file, [K.addr, K.hit].sort((p, q) => p - q), (cc, t) => { const k = Math.abs(t - K.addr) < Math.abs(t - K.hit) ? "a" : "h"; if (F[k] || segBad) return; F[k] = shot(cc, S.box, k === "h" ? sg : 0); if (k === "a" && F.a.sg) sg = F.a.sg; }, tok || { x: false }); if (tok && tok.x) return null;
        const a = F.a, b = F.h; if (!okD || !a || !b || a.butt == null || b.butt == null) { o.why = (a && a.err) || (b && b.err) || "noedge"; return o; } const SH = a.foot - a.head[1], asp = a.asp; if (!(SH > 0.08) || Math.min(a.vis, b.vis) < c.vis) { o.why = "vis"; return o; }
        const sh = shift(a.gray, b.gray, a.GW, a.GH, S.pbox || S.box); o.sh = { dx: +sh.dx.toFixed(4), dy: +sh.dy.toFixed(4), n: sh.n, ok: sh.ok }; Object.assign(o, { sg: a.sg, SH, asp, butt0: a.butt, top0: a.top, hip0: a.hip, foot: a.foot, buttH: b.butt, topH: b.top, hipH: b.hip });
        if (!sh.ok) { o.why = "cam"; return o; } const ee = (b.butt - sh.dx - a.butt) * asp * a.sg / SH, up = (a.top - (b.top - sh.dy)) / SH; if (Math.abs(ee) > c.max || Math.abs(up) > c.max) { o.why = "odd"; return o; } o.ee = ee; o.up = up;
        const camMv = Math.hypot(sh.dx * asp, sh.dy); const P = camMv <= c.cam ? path(S.trk, K, a.hip, a.sg, SH, asp) : null; if (P) { o.ott = P.ott; o.pb = P.b; o.pd = P.d; } o.ok = true; if (S.chip) o.chip = 1; else o.find = pick(o, c); return o;
      } catch (e) { o.why = String(e && e.message || e); console.error(e); return o; } finally { o.ms = Math.round(performance.now() - t0); if (!(tok && tok.x)) { S.po = o; } S.poBusy = false; dlog("姿勢", { ok: o.ok ? 1 : 0, why: o.why || "", ee: o.ee != null ? +o.ee.toFixed(3) : "", up: o.up != null ? +o.up.toFixed(3) : "", ott: o.ott != null ? +o.ott.toFixed(3) : "", find: o.find ? o.find.k : "", sh: o.sh || "", chip: S.chip ? 1 : 0, ms: Math.round(performance.now() - t0) }); } };
    /* 排隊：一次一桿，錄影時讓開（HUSH）；全部做完放掉遮罩的模型 */
    const Q = []; let going = false; const need = (it, done) => { const S = it.s; if (!S || S.po || S.poBusy || Q.some(q => q.it === it)) return; Q.unshift({ it, done }); if (going) return; going = true;
      HUSH.job("姿勢", 1, 3, async tok => { try { while (Q.length && !tok.x) { const q = Q.shift(); if (ST.items.indexOf(q.it) < 0) continue; await run(q.it, tok); try { q.done && q.done(q.it); } catch (e) {} } } finally { going = false; if (!Q.length) free(); } }); };
    /* 畫在影片上：站姿的兩條線（臀部後緣的直線、頭頂的橫線）整段都在；停在擊球那一格時，有問題的那一項畫紅色箭頭；雙手往外繞畫上桿（白虛線）和下桿（紅線）的路徑 */
    const line = (g, pts, col, lw, dash) => { g.setLineDash(dash || []); g.lineCap = "round"; g.lineJoin = "round"; g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.strokeStyle = "rgba(20,40,16,.85)"; g.lineWidth = lw + 3; g.stroke(); g.strokeStyle = col; g.lineWidth = lw; g.stroke(); g.setLineDash([]); };
    const arrow = (g, a, b, lw) => { const L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L < lw * 2) return; const ux = (b[0] - a[0]) / L, uy = (b[1] - a[1]) / L, hd = Math.min(L * 0.6, lw * 4); line(g, [a, [b[0] - ux * hd * 0.6, b[1] - uy * hd * 0.6]], "#ff4d4d", lw); g.beginPath(); g.moveTo(b[0], b[1]); g.lineTo(b[0] - ux * hd - uy * hd * 0.6, b[1] - uy * hd + ux * hd * 0.6); g.lineTo(b[0] - ux * hd + uy * hd * 0.6, b[1] - uy * hd - ux * hd * 0.6); g.closePath(); g.fillStyle = "#ff4d4d"; g.strokeStyle = "rgba(20,40,16,.85)"; g.lineWidth = 1.5; g.fill(); g.stroke(); };
    const draw = (g, S, t, W, H, ref, fd) => { const o = S.po, K = S.keys; if (!o || !K || o.butt0 == null || t < K.addr - 0.6 || t > K.fin + 0.5) return; const lw = Math.max(1.5, ref * 0.005), f = o.sh && o.sh.ok ? Math.max(0, Math.min(1, (t - K.take) / Math.max(0.05, K.hit - K.take))) : 0, ox = (o.sh ? o.sh.dx : 0) * f * W, oy = (o.sh ? o.sh.dy : 0) * f * H;
      const bx = o.butt0 * W + ox, ty = o.top0 * H + oy, hx = o.hip0[0] * W + ox, len = o.SH / o.asp * W; line(g, [[bx, ty], [bx, o.foot * H + oy]], "#fff", lw); line(g, [[bx, ty], [bx + o.sg * len * 0.62, ty]], "#fff", lw);
      if (!o.ok || !o.find) return; const atHit = Math.abs(t - K.hit) <= Math.max(fd * 1.5, 0.04);
      if (o.find.k === "ee" && atHit) arrow(g, [bx, o.hipH[1] * H], [o.buttH * W, o.hipH[1] * H], lw * 1.3); if (o.find.k === "up" && atHit) { const x = o.hipH[0] * W + o.sg * len * 0.3; arrow(g, [x, ty], [x, o.topH * H], lw * 1.3); }
      if (o.find.k === "ott" && o.pb && o.pd && t >= K.take - 0.05) { line(g, o.pb.map(p => [p[0] * W, p[1] * H]), "#fff", lw * 0.8, [lw * 3, lw * 3]); line(g, o.pd.map(p => [p[0] * W, p[1] * H]), "#ff4d4d", lw); } };
    return { C, run, need, draw, words, pick, path, shift, edge, free, TXT };
  })();
  SWING.POSE = POSE;
