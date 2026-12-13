  /* ---- 解碼掃描（WebCodecs，2026-12-14）：驗收第 3 條「同一段影片每次結果一樣」。
     原本邊播邊取畫格：播放速度跟著手機快慢變，送來哪幾格每次不同，同一段影片有時 5 桿、有時 7 桿（測試集 28 段有 15 段兩次不一樣）。
     改成自己解碼：從檔案讀出每一格的壓縮資料交給 VideoDecoder，每一格都拿得到、時間是檔案裡記的，跟手機快慢無關；姿勢只算取樣時間到了的那幾格
     （有動作每 1/12 秒、沒動作每 1/5 秒，對齊整數倍的時間點，和原本 scan 的取樣規則一樣）。瀏覽器不支援、不是 MP4／MOV、解不出來就回傳 null，照舊邊播邊取。 ---- */
  const codecOf = c => { const b = c.raw, x = v => v.toString(16).padStart(2, "0"); if (c.type === "avcC") return "avc1." + x(b[1]) + x(b[2]) + x(b[3]);
    const sp = b[1] >> 6, tier = (b[1] >> 5) & 1, prof = b[1] & 31; let f = ((b[2] << 24) | (b[3] << 16) | (b[4] << 8) | b[5]) >>> 0, r = 0; for (let i = 0; i < 32; i++) { r = (r << 1) | (f & 1); f >>>= 1; } r >>>= 0;
    const cons = []; for (let i = 6; i < 12; i++) cons.push(b[i]); while (cons.length && !cons[cons.length - 1]) cons.pop();
    return "hvc1." + ["", "A", "B", "C"][sp] + prof + "." + r.toString(16) + "." + (tier ? "H" : "L") + b[12] + (cons.length ? "." + cons.map(v => v.toString(16)).join(".") : ""); };
  const poseFrame = (fr, T, t) => { const rot = T.rot, w0 = fr.displayWidth, h0 = fr.displayHeight, sw = rot % 180 ? h0 : w0, sh = rot % 180 ? w0 : h0, k = Math.min(1, 480 / Math.max(sw, sh)), w = Math.max(2, Math.round(sw * k)), hh = Math.max(2, Math.round(sh * k));
    if (small.width !== w || small.height !== hh) { small.width = w; small.height = hh; } sctx.save(); sctx.translate(w / 2, hh / 2); sctx.rotate(rot * Math.PI / 180); const dw = rot % 180 ? hh : w, dh = rot % 180 ? w : hh; sctx.drawImage(fr, -dw / 2, -dh / 2, dw, dh); sctx.restore();
    let r; try { ts += 40; r = ST.pl.detectForVideo(small, ts); } catch (e) { return null; } const lm = r && r.landmarks && r.landmarks[0]; return lm ? SWING.feat(lm, t, sw / sh) : null; };
  const scanDecode = async (file, tok, onProg) => {
    if (!window.VideoDecoder || !window.EncodedVideoChunk || !ST.pl) return null; const t0 = performance.now(); let H = null; try { H = await headOf(file); } catch (e) {} const T = H && SWING.mp4Track(H.head); if (!T || !T.cfg) { dlog("解碼掃描", { skip: H ? "沒有影像設定" : "不是 MP4／MOV" }); return null; }
    const S = T.S, codec = codecOf(T.cfg), conf = { codec, description: T.cfg.raw, optimizeForLatency: false }; let ok = false; try { ok = (await VideoDecoder.isConfigSupported(conf)).supported; } catch (e) {} if (!ok) { dlog("解碼掃描", { skip: "不支援 " + codec }); return null; }
    const C = SWING.CFG, dur = S.end / S.ts, samples = [], q = []; let err = null, nextG = 0, dense = true, lastAct = -9, prevH = null, nDense = 0, nIdle = 0, secD = 0, secI = 0, lastT = -1, poseN = 0;
    const dec = new VideoDecoder({ output: fr => q.push(fr), error: e => { err = String(e && e.message || e); } }); try { dec.configure(conf); } catch (e) { dlog("解碼掃描", { skip: "設定失敗 " + codec }); return null; }
    /* 解出來的畫格自己檢查（使用者 2026-12-14 01:46 iPhone：影片是黑的、「畫面裡找不到人」）：有些瀏覽器把解碼器的畫格畫到畫布上是全黑的，前 6 格量一次亮度的變化，幾乎沒有變化就不用這一套，改回邊播邊取 */
    let blackN = 0, checkN = 0; const blank = () => { try { const d = sctx.getImageData(0, 0, small.width, small.height).data; let s = 0, s2 = 0, n = 0; for (let i = 0; i < d.length; i += 4 * 37) { const y = (d[i] * 77 + d[i + 1] * 150 + d[i + 2] * 29) >> 8; s += y; s2 += y * y; n++; } const m = s / n; return Math.sqrt(Math.max(0, s2 / n - m * m)) < 3; } catch (e) { return false; } };
    const take = fr => { const t = fr.timestamp / 1e6; if (t + 0.004 >= nextG) { const f = poseFrame(fr, T, t); poseN++; if (checkN < 6) { checkN++; if (blank()) blackN++; if (checkN === 6 && blackN === 6) err = "解出來的畫格是黑的"; } if (f && (f.h > C.actH || (prevH != null && Math.abs(f.h - prevH) > C.actDh))) lastAct = t; prevH = f ? f.h : null; const dn = t - lastAct < C.actHold; if (lastT >= 0 && t > lastT && t - lastT < 1) { if (dense) secD += t - lastT; else secI += t - lastT; } dense = dn; if (dense) nDense++; else nIdle++; lastT = t; samples.push(f); const g = dense ? (C.hzScan || C.hz) : (C.hzIdle || C.hz); nextG = (Math.floor((t + 0.004) * g) + 1) / g; onProg(dur ? t / dur : 0, samples); } fr.close(); };
    const drain = () => { q.sort((a, b) => a.timestamp - b.timestamp); while (q.length > 4) take(q.shift()); };
    try { let i = 0; const B = 4 << 20; while (i < S.N && !tok.x && !err) { let j = i, bytes = 0; while (j < S.N && bytes < B && (j === i || S.off[j] === S.off[j - 1] + S.size[j - 1])) { bytes += S.size[j]; j++; } const buf = new Uint8Array(await file.slice(S.off[i], S.off[i] + bytes).arrayBuffer()); let p = 0;
        for (let k = i; k < j; k++) { dec.decode(new EncodedVideoChunk({ type: !S.sync || S.sync[k] ? "key" : "delta", timestamp: Math.round(T.pres(k) * 1e6), duration: Math.round(S.dur[k] / S.ts * 1e6), data: buf.subarray(p, p + S.size[k]) })); p += S.size[k];
          while (dec.decodeQueueSize > 12 && !err) await new Promise(r => setTimeout(r, 0)); drain(); if (q.length > 24) await new Promise(r => setTimeout(r, 0)); }
        i = j; await new Promise(r => setTimeout(r, 0)); }
      if (!err && !tok.x) await dec.flush(); } catch (e) { err = err || String(e && e.message || e); }
    q.sort((a, b) => a.timestamp - b.timestamp); while (q.length) { const fr = q.shift(); if (err || tok.x) fr.close(); else take(fr); } try { dec.close(); } catch (e) {}
    if (err || tok.x) { dlog("解碼掃描", { fail: err || "取消", codec, at: +lastT.toFixed(2), n: samples.length }); return null; }
    const fd = S.N > 1 ? dur / S.N : 1 / 30; dlog("解碼掃描", { codec, rot: T.rot, frames: S.N, pose: poseN, dense: nDense, idle: nIdle, ms: Math.round(performance.now() - t0) });
    return { samples, fd, frames: poseN, stuck: false, rate: 0, ms1: 0, dense: nDense, idle: nIdle, need: nIdle ? secD * (C.hzScan || C.hz) + secI * C.hzIdle : 0, decoded: true }; };
