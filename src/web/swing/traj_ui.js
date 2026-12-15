  /* ---- 軌跡（使用者 2026-12-15：做上去才能拿去測，例如室內切球）：回看按「軌跡」才算這一桿。
     從檔案解出擊球前 0.6 秒到後 1.5 秒的畫格（原解析度、灰階）→ 站姿那一格的骨架（站姿高度、兩腳、推球的位置）→ SWING.traj.run（找球座上的球、追球、配飛行模型）
     → 畫成紅線（S.ball，和原本的畫法同一套），最上面的資訊列寫飛行距離、球速、起飛角。追到的球到畫格的尾巴還看得到，就再解後面 1.5 秒接著追。
     不給離譜的數字：trust 是 none 的只畫量到的那一段、不寫距離。每一步花多久寫在除錯紀錄「軌跡」。 ---- */
  const TRAJ = (() => {
    /* 讀畫格（使用者 2026-12-15：要快）。原本每一格畫到畫布再讀回來、轉灰階，一格 20–40 ms，HDR 的影片（iPhone 的 HLG）要先轉色、一格 100 ms 以上。
       改成直接拿解碼出來的亮度那一層（Y）：不經過畫布、不轉色。第一格兩種做法都做、比一次（相關係數），對不上（方向、格式不是預期的）就整段退回畫布；結果寫進除錯紀錄。
       一次解到底：解到擊球後 1.5 秒時先算（o.mid），不用再往後追就停；不用回到前一個關鍵格重解。 */
    const lmPx = (lm, W, H) => lm.map(p => [p.x * W, p.y * H, p.visibility == null ? 1 : p.visibility]);
    let ybuf = null; const lutL = new Uint8Array(256), lutF = new Uint8Array(256); for (let v = 0; v < 256; v++) { lutF[v] = v; lutL[v] = Math.max(0, Math.min(255, Math.round((v - 16) * 255 / 219))); }
    const yGray = async (fr, rot) => { const f = fr.format; if (!f || !/^(I420|I422|I444|NV12)/.test(f)) return null; const ten = /P1[02]$/.test(f), vr = fr.visibleRect, w0 = vr.width, h0 = vr.height; if (w0 !== fr.displayWidth || h0 !== fr.displayHeight) return null;
      const need = fr.allocationSize(); if (!ybuf || ybuf.length < need) ybuf = new Uint8Array(need); const lay = await fr.copyTo(ybuf), st = lay[0].stride, off = lay[0].offset, lut = fr.colorSpace && fr.colorSpace.fullRange ? lutF : lutL, sh = f.endsWith("P12") ? 4 : 2;
      const W = rot % 180 ? h0 : w0, H = rot % 180 ? w0 : h0, g = new Uint8Array(W * H);
      for (let sy = 0; sy < h0; sy++) { let j = off + sy * st, o, d; if (!rot) { o = sy * W; d = 1; } else if (rot === 90) { o = h0 - 1 - sy; d = W; } else if (rot === 270) { o = (H - 1) * W + sy; d = -W; } else { o = (h0 - 1 - sy) * W + w0 - 1; d = -1; }
        if (ten) for (let sx = 0; sx < w0; sx++, j += 2, o += d) g[o] = lut[Math.min(255, (ybuf[j] | (ybuf[j + 1] << 8)) >> sh)]; else for (let sx = 0; sx < w0; sx++, j++, o += d) g[o] = lut[ybuf[j]]; }
      return { g, W, H }; };
    const cGray = c => { const W = c.videoWidth || c.width, H = c.videoHeight || c.height, px = c.getContext("2d").getImageData(0, 0, W, H).data, g = new Uint8Array(W * H); for (let i = 0, j = 0; i < g.length; i++, j += 4) g[i] = (px[j] * 77 + px[j + 1] * 150 + px[j + 2] * 29) >> 8; return { g, W, H, px }; };
    const corr = (a, b) => { let n = 0, sa = 0, sb = 0, saa = 0, sbb = 0, sab = 0; for (let i = 0; i < a.length; i += 101) { const x = a[i], y = b[i]; n++; sa += x; sb += y; saa += x * x; sbb += y * y; sab += x * y; } const va = saa - sa * sa / n, vb = sbb - sb * sb / n; return va > 0 && vb > 0 ? (sab - sa * sb / n) / Math.sqrt(va * vb) : 0; };
    /* o：t0、t1（要哪一段）、extra（另外要的時間）、gray(g, W, H, t)、canvas(c, t)（needC(t) 是真的那幾格，另外給轉好方向的畫布）、mid＝{ t, fn }（過了 t 叫一次 fn，回傳 false 就不再解） */
    const decodeGray = async (file, T, o) => { const S = T.S, P = T.P, O = T.ord, want = new Set(); let kLast = -1; for (const k of O) { const t = P[k]; if ((t >= o.t0 - 1e-6 && t <= o.t1 + 1e-6) || o.extra.some(q => Math.abs(q - t) < 1e-4)) { want.add(Math.round(t * 1e6)); kLast = Math.max(kLast, k); } } if (!want.size) return null;
      let k0 = 1e9; for (let k = 0; k < P.length; k++) if (want.has(Math.round(P[k] * 1e6))) k0 = Math.min(k0, k); while (k0 > 0 && S.sync && !S.sync[k0]) k0--;
      const st = { n: 0, dec: 0, y: -1, r: null, fmt: null, msY: 0, msC: 0 }, q = []; let err = null, stop = false, asked = false; const dec = new VideoDecoder({ output: fr => q.push(fr), error: e => { err = String(e && e.message || e); } });
      const draw = fr => { const rot = T.rot, w0 = fr.displayWidth, h0 = fr.displayHeight, sw = rot % 180 ? h0 : w0, sh = rot % 180 ? w0 : h0; if (upc.width !== sw || upc.height !== sh) { upc.width = sw; upc.height = sh; } upx.save(); upx.translate(sw / 2, sh / 2); upx.rotate(rot * Math.PI / 180); upx.drawImage(fr, -w0 / 2, -h0 / 2, w0, h0); upx.restore(); upc.videoWidth = sw; upc.videoHeight = sh; return upc; };
      const one = async fr => { const t = fr.timestamp / 1e6; st.dec++; if (stop || err || !want.has(fr.timestamp)) return; if (o.mid && !asked && t > o.mid.t) { asked = true; if (!(await o.mid.fn())) { stop = true; return; } }
        let G = null, c = null; const ta = performance.now(); if (st.y !== 0) { try { G = await yGray(fr, T.rot); } catch (e) { G = null; } if (!G) st.y = 0; } st.msY += performance.now() - ta; const tb = performance.now();
        if (st.y === -1 && G) { c = draw(fr); const C = cGray(c); st.r = C.g.length === G.g.length ? +corr(C.g, G.g).toFixed(3) : 0; st.fmt = fr.format; st.y = st.r >= 0.9 ? 1 : 0; if (!st.y) G = C; }
        if (!G) { c = draw(fr); G = cGray(c); } else if (o.needC(t) && !c) c = draw(fr); st.msC += performance.now() - tb; st.n++; o.gray(G.g, G.W, G.H, t); if (c && (o.needC(t) || st.n === 1)) o.canvas(c, t); };
      const drain = async all => { q.sort((a, b) => a.timestamp - b.timestamp); while (q.length > (all ? 0 : 4)) { const fr = q.shift(); try { await one(fr); } finally { fr.close(); } } };
      try { dec.configure(T.conf); let i = k0; while (i <= kLast && !stop && !err) { let j = i, bytes = 0; while (j <= kLast && bytes < (4 << 20) && (j === i || S.off[j] === S.off[j - 1] + S.size[j - 1])) { bytes += S.size[j]; j++; } const buf = new Uint8Array(await file.slice(S.off[i], S.off[i] + bytes).arrayBuffer()); let p = 0;
          for (let k = i; k < j && !stop; k++) { dec.decode(new EncodedVideoChunk({ type: !S.sync || S.sync[k] ? "key" : "delta", timestamp: Math.round(P[k] * 1e6), duration: Math.round(S.dur[k] / S.ts * 1e6), data: buf.subarray(p, p + S.size[k]) })); p += S.size[k]; while (dec.decodeQueueSize > 12 && !err) await new Promise(r => setTimeout(r, 0)); await drain(false); }
          i = j; } if (!stop) { await dec.flush(); await drain(true); } } catch (e) { err = err || String(e && e.message || e); }
      q.forEach(fr => { try { fr.close(); } catch (e) {} }); try { dec.close(); } catch (e) {} if (err) { dlog("軌跡解碼失敗", err.slice(0, 120)); return null; } st.msY = Math.round(st.msY); st.msC = Math.round(st.msC); return st; };
    const run = async (V, S, say) => {
      const TJ = SWING.traj, file = V.file, tm = {}, tA = performance.now(), fail = why => { S.tj = { why, tm }; dlog("軌跡", { why, tm }); return why; };
      if (!file || !window.VideoDecoder) return fail("這個瀏覽器（或這種影片）還不能算軌跡"); const T = await trackOf(file); if (!T) return fail("這種影片還不能算軌跡");
      try { await loadImg(); } catch (e) { return fail("骨架模型載入失敗"); }
      const back = S.chip ? 2.0 : 0.6; let hit = S.keys.hit; const hit0 = hit, addr = S.keys.addr != null && S.keys.addr < hit - 0.2 ? S.keys.addr : hit - 0.8, poseT = [-0.3, 0.15, 0.4, 0.8, 1.3].map(d => hit + d); let W = 0, H = 0, lmA = null, bg = null; const G = [], ts = [], pose = [], near = (t, L) => L.some(q => Math.abs(q - t) < 0.5 / 60 + 1e-3);
      const frameT = t => { let b = null; for (const k of T.ord) { if (T.P[k] <= t + 1e-6) b = T.P[k]; else break; } return b == null ? t : b; }, pT = poseT.map(frameT), aT = frameT(addr);
      const isP = t => Math.abs(t - aT) < 1e-4 || pT.some(q => Math.abs(q - t) < 1e-4), gray = (g, w, h2, t) => { W = w; H = h2; if (t < hit - back - 0.02) return; G.push(g); ts.push(t - hit); };
      const canvas = (c, t) => { if (isP(t)) { const lm = lmNow(c); if (lm) { if (Math.abs(t - aT) < 1e-4) lmA = lm; else pose.push({ t: t - hit, lm: lmPx(lm, W, H) }); } } if (!bg) bg = c.getContext("2d").getImageData(0, 0, W, H).data; };
      let r = null, bad = null, n1 = 0, tP = 0;
      /* 第一段（解到擊球後 1.5 秒就算）：找球座上的球和它離開的那一格 → 追球、配飛行模型。回傳要不要接著解後面的畫格。
         切球：姿勢抓的擊球時間會差到 1 秒，所以多解前面 2 秒，找到球離開的時間之後，全部改成以那一刻為準 */
      const phase1 = () => { tm.decode = Math.round(performance.now() - tA); tm.frames = G.length; const t1 = performance.now(); n1 = G.length; if (G.length < 20) { bad = "畫格讀不出來"; return false; }
        const p = lmA && ST.stand.calc.pose(lmA, W / H); if (!p) { bad = "站姿那一格找不到人，算不了軌跡"; return false; } const h = p.h * H, pred = ST.stand.calc.predBall(p, W / H), guess = [pred[0] * W, pred[1] * H]; let tf = null;
        try { const aR = aT - hit; tf = TJ.teeFind(G, ts, W, H, guess, h, null, S.chip ? { pre: [Math.max(ts[0] - 0.01, aR - 0.25), Math.max(ts[0] + 0.3, aR + 0.2)], post: ts[ts.length - 1] - 0.03, dep: [-2.0, 1.0] } : null); } catch (e) { dlog("軌跡找球出錯", String(e && e.message || e).slice(0, 200)); }
        tm.tee = Math.round(performance.now() - t1); if (!tf) { bad = "找不到球座上的球"; return false; }
        if (S.chip && tf.q) { const sh = ts[Math.max(0, tf.q.i0 - 1)]; if (Math.abs(sh) > 0.03) { hit += sh; for (let i = 0; i < ts.length; i++) ts[i] -= sh; pose.forEach(q => { q.t -= sh; }); let k0 = 0; while (k0 < ts.length - 20 && ts[k0] < -0.62) k0++; if (k0) { G.splice(0, k0); ts.splice(0, k0); tf.q.i0 -= k0; } tm.shift = +sh.toFixed(2); } }
        const a = { G, ts, W, H, ball: tf.ball, teeQ: tf.q, h, feet: [p.feet[0] * W, p.feet[1] * H], pose, bg, zoom: S.zoom || 1, chip: !!S.chip }; try { r = TJ.run(a); r.tee = tf; r.zoom = a.zoom; } catch (e) { dlog("軌跡出錯", String(e && (e.stack || e.message) || e).slice(0, 300)); bad = "計算出錯"; return false; } tm.run = Math.round(performance.now() - t1); tm.parts = r.ms; n1 = G.length; tP = performance.now();
        /* 遠的那條追到畫格的尾巴還看得到：接著解後面的畫格 */
        return !!(r.far && r.far.found && r.far.t1 > ts[ts.length - 1] - 0.3 && (!r.phys || r.phys.method === "far")); };
      say("算軌跡：讀畫格…"); let did = false; const st = await decodeGray(file, T, { t0: hit0 - back - 0.02, t1: hit0 + 3.2, extra: [aT], gray, canvas, needC: t => !bg || isP(t), mid: { t: hit0 + 1.5, fn: async () => { did = true; say("算軌跡：找球…"); await sleep(20); const go = phase1(); if (go) say("算軌跡：往後追…"); return go; } } });
      if (!st) return fail("畫格讀不出來"); tm.dec = st; if (!did) phase1(); if (bad) return fail(bad);
      if (G.length > n1 && r.far && r.far.found) { try { const f = TJ.farFinish(r.far, G, ts, W, H), q = f.found && TJ.physOf("far", f, { G, ts, W, H, zoom: r.zoom, ball: r.ball, sky: r.sky, prior: r.prior }); if (q && !q.err && q.found) { TJ.trust(q, r.prior, f.S); r.phys = q; } } catch (e) { dlog("軌跡往後追出錯", String(e && e.message || e).slice(0, 200)); } tm.more = Math.round(performance.now() - tP); tm.frames = G.length; }
      const q = r.phys; tm.all = Math.round(performance.now() - tA); if (!q) { const why = r.why || (r.far && r.far.why) || "看不清楚球飛出去"; S.tj = { why, tm, ball: r.ball }; dlog("軌跡", { why, tee: r.tee && r.tee.how, ball: r.ball && r.ball.map(Math.round), near: r.near && (r.near.why || r.near.n2), far: r.far && (r.far.why || r.far.n2), prior: r.prior && r.prior.kind, tm }); return "影片裡" + (r.why ? "找不到球座上的球" : "看不清楚球飛出去") + "，沒有畫軌跡"; }
      /* 畫成紅線：量到的那一段照模型的位置，之後是模型算的（e），trust＝none 只畫量到的那一段 */
      const none = q.trust === "none", C = q.curve, step = Math.max(1, Math.floor(C.length / 70)), pts = []; for (let i = 0; i < C.length; i += step) { if (none && C[i][0] > q.tlast + 0.02) break; pts.push({ t: hit + q.t0 + C[i][0], x: C[i][1] / W, y: C[i][2] / H, e: C[i][0] > q.tlast ? 1 : 0 }); } if (!none) { const L = C[C.length - 1]; if (pts[pts.length - 1].t < hit + q.t0 + L[0]) pts.push({ t: hit + q.t0 + L[0], x: L[1] / W, y: L[2] / H, e: 1 }); }
      S.ball = S.tjBall = { tj: true, pts, src: "tj", gnd: none ? null : { hor: q.yh / H, y0: r.ball[1] / H }, q: none ? {} : { fl: { tg: 1, carry: q.carry_m, v: q.speed, th: q.elev } } };
      S.tj = { done: true, chip: S.chip ? 1 : 0, trust: q.trust, method: q.method, v: +q.speed.toFixed(1), th: +q.elev.toFixed(1), az: +q.azim.toFixed(1), yd: Math.round(q.carry_yd), det: +q.det.toFixed(2), n: q.nin, seen: +q.tlast.toFixed(2), tm };
      dlog("軌跡", Object.assign({ tee: r.tee && r.tee.how, ball: r.ball.map(Math.round), prior: r.prior && r.prior.kind, typ: q.typ_yd && Math.round(q.typ_yd), sky: r.sky && Math.round(r.sky), W, H }, S.tj));
      const yd = q.carry_yd < 30 ? Math.round(q.carry_yd) : Math.round(q.carry_yd / 5) * 5; return none ? "只看得到出手那一段，距離定不出來，不寫數字" : "約 " + yd + " 碼・球速 " + Math.round(q.speed) + " m/s・起飛角 " + Math.round(q.elev) + "°" + (q.trust === "prior" ? "（線索少，距離照這種球桿的常態估）" : "");
    };
    return { run };
  })();
