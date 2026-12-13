  /* ---- 邊錄邊算（使用者 2026-12-14 02:43–02:47：按停止之後一秒內看到切好的揮桿）----
     錄影的同時在預覽畫面上算姿勢：取樣規則和分析檔案一樣（沒動作每秒 5 格、有動作每秒 12 格，對齊整數倍的時間點），時間用「錄到第幾秒」（暫停的時間不算）。
     按停止時姿勢已經有了，open() 直接拿來找揮桿、馬上進回看；每一桿的關鍵畫面之後照舊在背景從檔案校正。
     錄影優先：最重要的是錄到的格數：MP4 每一塊數一次這一秒真的錄了幾格，低於相機格數的 85% 就停算 3 秒，三次就整段不算了（沒算到的停止後從檔案補）；每秒數一次預覽實際送來幾格，連續兩秒掉到相機格數的七成以下（手機忙不過來）就先停算 1.5 秒；平常姿勢最多佔一半的時間（`liveBusy`），算不完的格子就跳過；
     沒算到的時間（太忙、切到背景、最後一段）停止後從檔案補算那幾段（decode.js 的 rng），不會漏（補算只算沒算到的那幾段，一定不比整段重算慢）；補不了（不是 MP4／MOV、瀏覽器不支援）就照舊分析整個檔案 ---- */
  const LIVE = (() => {
    let on = false, halt = false, v = null, clock = null, paused = null, S = [], nextG = 0, dense = true, lastAct = -9, prevH = null, chain = 0, ms = 0, n = 0, perSec = 0, secT = 0, low = 0, why = "", fpsCam = 0, lastT = -1, cool = 0, drops = 0, gaps = [], bud = 0, lastPn = 0, fz = 0;
    const C = () => SWING.CFG;
    /* 錄到的格數（不是預覽的）：MP4 的錄影每秒交一塊（moof＋mdat），數 moof 裡影像軌的 trun 有幾格，就知道這一秒真的錄了幾格；mdat 不留，只跳過。數得到就只看它（預覽慢一點不影響錄影）；WebM 數不到，才看預覽 */
    let vid = 0, skipN = 0, carry = null, recN = 0, recT = 0, rec0 = 0, chunkN = 0, recLow = 0, recRate = [];
    const u32 = (b, p) => ((b[p] << 24) | (b[p + 1] << 16) | (b[p + 2] << 8) | b[p + 3]) >>> 0, ty = (b, p) => String.fromCharCode(b[p + 4], b[p + 5], b[p + 6], b[p + 7]);
    const walk = (b, s, e, f) => { let p = s; while (p + 8 <= e) { let z = u32(b, p), h = 8; if (z === 1) { z = u32(b, p + 12) + u32(b, p + 8) * 4294967296; h = 16; } else if (z === 0) z = e - p; if (z < h || p + z > e) break; f(ty(b, p), p, p + z, h); p += z; } };
    const box = (b, s, e, t) => { if (t === "moov") walk(b, s + 8, e, (t1, s1, e1) => { if (t1 !== "trak") return; let id = 0, vd = false; walk(b, s1 + 8, e1, (t2, s2, e2) => { if (t2 === "tkhd") id = u32(b, s2 + (b[s2 + 8] ? 28 : 20)); if (t2 === "mdia") walk(b, s2 + 8, e2, (t3, s3) => { if (t3 === "hdlr" && ty(b, s3 + 12) === "vide") vd = true; }); }); if (vd) vid = id; });
      if (t === "moof") walk(b, s + 8, e, (t1, s1, e1) => { if (t1 !== "traf") return; let id = 0, n = 0; walk(b, s1 + 8, e1, (t2, s2) => { if (t2 === "tfhd") id = u32(b, s2 + 12); if (t2 === "trun") n += u32(b, s2 + 12); }); if (vid && id === vid) recN += n; }); };
    const feed = b => { let p = 0; if (carry) { const m = new Uint8Array(carry.length + b.length); m.set(carry); m.set(b, carry.length); b = m; carry = null; } while (p < b.length) { if (skipN) { const k = Math.min(skipN, b.length - p); skipN -= k; p += k; continue; } if (b.length - p < 16) { carry = b.slice(p); return; } let z = u32(b, p); const t = ty(b, p); if (z === 1) z = u32(b, p + 12) + u32(b, p + 8) * 4294967296; if (z < 8) { vid = -1; return; } if (t === "mdat" || t === "free" || t === "skip" || t === "ftyp") { skipN = z; continue; } if (z > 8 << 20) { vid = -1; return; } if (b.length - p < z) { carry = b.slice(p); return; } box(b, p, p + z, t); p += z; } };
    const frame = (now, meta, id) => { if (!on || id !== chain) return; try {
        perSec++; const pn = performance.now(); bud = Math.min(150, bud + (lastPn ? pn - lastPn : 0) * (C().liveBusy || 0.5)); lastPn = pn; if (!secT) secT = pn; if (pn - secT >= 1000) { const rate = perSec * 1000 / (pn - secT); perSec = 0; secT = pn; if (!paused() && !recRate.length && fpsCam && rate < fpsCam * 0.7 && pn > cool && ++low >= 2) { low = 0; drops++; cool = pn + 1500; if (drops <= 5) dlog("邊錄邊算先停一下", { fps: +rate.toFixed(0), cam: fpsCam }); } else if (rate >= fpsCam * 0.7) low = 0; }
        if (!paused() && ST.pl && !halt && pn > cool && bud > 0 && !document.hidden) { const t = clock(); if (t + 0.004 >= nextG) { const t1 = performance.now(), f = poseAt(v, t), d = performance.now() - t1; ms += d; bud -= d; n++; if (t - (lastT < 0 ? 0 : lastT) > (dense ? 1.6 / (C().hzScan || C().hz) : 0.45)) gaps.push([Math.max(0, lastT), t]); lastT = t;
            if (f && (f.h > C().actH || (prevH != null && Math.abs(f.h - prevH) > C().actDh))) lastAct = t; prevH = f ? f.h : null; dense = t - lastAct < C().actHold; S.push(f); const g = dense ? (C().hzScan || C().hz) : (C().hzIdle || C().hz); nextG = (Math.floor((t + 0.004) * g) + 1) / g; } }
      } catch (e) { why = "出錯 " + String(e && e.message || e).slice(0, 60); on = false; dlog("邊錄邊算停掉", { why }); return; }
      hook(); };
    const hook = () => { const id = ++chain; try { v.requestVideoFrameCallback((a, b) => frame(a, b, id)); } catch (e) { on = false; why = "瀏覽器不支援"; } };
    return {
      start: (video, clk, pz, fps) => { if (SWING.CFG.live === false || !video || !video.requestVideoFrameCallback) { why = video ? "瀏覽器不支援" : "沒有畫面"; on = false; return; } v = video; clock = clk; paused = pz; fpsCam = fps || 0; S = []; nextG = 0; dense = true; lastAct = -9; prevH = null; ms = 0; n = 0; perSec = 0; secT = 0; why = ""; lastT = -1; cool = 0; drops = 0; gaps = []; bud = 0; lastPn = 0; halt = false; vid = 0; skipN = 0; carry = null; recN = 0; recT = 0; rec0 = 0; chunkN = 0; recLow = 0; recRate = []; on = true; hook(); dlog("邊錄邊算", { fps: fpsCam, pl: !!ST.pl }); },
      chunk: async (blob, pz) => { if (!on || vid < 0 || !blob || !blob.size) return; try { const b = new Uint8Array(await blob.arrayBuffer()); if (!on) return; feed(b); chunkN++; const now = performance.now(); if (chunkN === 1 || pz || !vid) { recT = now; rec0 = recN; return; } if (recN === rec0) return; const dt = (now - recT) / 1000; if (dt < 0.6) return; const rate = (recN - rec0) / dt; recT = now; rec0 = recN; recRate.push(Math.round(rate)); if (recRate.length > 30) recRate.shift();
          if (fpsCam && rate < fpsCam * 0.85 && performance.now() > cool) { recLow++; drops++; cool = performance.now() + 3000; dlog("邊錄邊算先停一下", { rec: Math.round(rate), cam: fpsCam }); if (recLow >= 3) { halt = true; dlog("邊錄邊算停掉", { why: "錄影掉格" }); } } } catch (e) { vid = -1; } },
      freeze: () => { fz = clock ? clock() : 0; },
      stop: d0 => { const dur = fz || d0; fz = 0; const was = on; on = false; chain++; const G = gaps.slice(); if (dur - Math.max(0, lastT) > 0.45) G.push([Math.max(0, lastT), dur]); const miss = G.reduce((a, g) => a + g[1] - g[0], 0), ok = !why && n >= 5 && dur > 0;
        const info = { ok, was, why, halt, rec: recRate.slice(-8).join(","), n, got: S.filter(Boolean).length, miss: +miss.toFixed(1), gaps: G.length, drops, msF: n ? +(ms / n).toFixed(1) : 0 }; dlog("邊錄邊算結果", info);
        return ok ? { samples: S.slice(), gaps: G, frames: n, stuck: false, rate: 0, ms1: info.msF, dense: 0, idle: 0, need: 0, live: true } : null; },
      stopNow: () => { on = false; chain++; }
    };
  })();
  ST.live = LIVE;
