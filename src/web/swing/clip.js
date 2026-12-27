  /* ---- 剪接（使用者 2026-12-13 21:50–22:20）：存檔不重新壓縮，只把原檔裡那幾段的畫格、聲音原封不動接成一個新的 MP4。
     畫質、解析度、每秒格數、聲音都和原檔一樣；每一桿在新檔案裡的時間寫在 moov/udta/MIsw（JSON），第二階段研究直接讀。
     不重新壓縮的限制：每一段只能從「關鍵格」開始、在下一個關鍵格之前結束（一段最多早 / 晚一個關鍵格間隔，iPhone 約 0.2–0.5 秒）。
     第一格一律放在第 0 秒（原檔「先空 0.04 秒」的編輯清單會讓播放器、照片的縮圖一開頭是黑的，使用者 2026-12-13 23:16）。
     SWING.mp4Cut(head, segs, meta, log) 是純計算（log＝要寫進 moov/udta/MIlg 的除錯紀錄文字，可以不給）：head＝檔案開頭到 moov 結束之前用得到的盒子（ftyp、moov 的位元組），segs＝[{t0,t1}]（原檔的秒），
     回傳 { head: Uint8Array（新檔的 ftyp+moov+mdat 頭）, ranges: [[原檔位移, 長度]…]（照順序接在 head 後面）, segs: [{s0, s1, at, d}] } ----
     node 測試：node tests/clip_cut.js 原檔 輸出 t0-t1,t0-t1 */
  let track = null, join = null;
  const mp4Cut = (() => {
    const CONT = { moov: 1, trak: 1, mdia: 1, minf: 1, stbl: 1, edts: 1, udta: 1, dinf: 1 };
    const tree = (b, a, z) => { const o = []; let p = a; const u32 = q => ((b[q] << 24) | (b[q + 1] << 16) | (b[q + 2] << 8) | b[q + 3]) >>> 0;
      while (p + 8 <= z) { let sz = u32(p), hd = 8; const t = String.fromCharCode(b[p + 4], b[p + 5], b[p + 6], b[p + 7]); if (sz === 1) { sz = u32(p + 8) * 4294967296 + u32(p + 12); hd = 16; } else if (sz === 0) sz = z - p; if (sz < hd || p + sz > z) break;
        const n = { t, at: p }; if (CONT[t]) n.kids = tree(b, p + hd, p + sz); else n.raw = b.subarray(p + hd, p + sz); o.push(n); p += sz; } return o; };
    const size = n => 8 + (n.kids ? n.kids.reduce((a, k) => a + size(k), 0) : n.raw.length);
    const put = (n, o, p) => { const s = size(n); o[p] = s >>> 24; o[p + 1] = (s >>> 16) & 255; o[p + 2] = (s >>> 8) & 255; o[p + 3] = s & 255; for (let i = 0; i < 4; i++) o[p + 4 + i] = n.t.charCodeAt(i); p += 8;
      if (n.kids) { for (const k of n.kids) p = put(k, o, p); } else { o.set(n.raw, p); p += n.raw.length; } return p; };
    const W = () => { const a = []; const w = { u8: v => { a.push(v & 255); return w; }, u16: v => w.u8(v >>> 8).u8(v), u32: v => w.u8(v >>> 24).u8(v >>> 16).u8(v >>> 8).u8(v), i32: v => w.u32(v >>> 0), u64: v => w.u32(Math.floor(v / 4294967296)).u32(v % 4294967296), done: () => Uint8Array.from(a) }; return w; };
    const R = raw => { const u32 = q => ((raw[q] << 24) | (raw[q + 1] << 16) | (raw[q + 2] << 8) | raw[q + 3]) >>> 0; return { u32, i32: q => u32(q) | 0, u64: q => u32(q) * 4294967296 + u32(q + 4) }; };
    const kid = (n, t) => n && n.kids && n.kids.find(k => k.t === t);
    /* 一條軌的每一個樣本：dts、長度、檔案位移、是不是關鍵格、顯示時間的位移、用哪一個樣本描述 */
    const samples = trak => { const mdia = kid(trak, "mdia"), mdhd = kid(mdia, "mdhd"), hdlr = kid(mdia, "hdlr"), stbl = kid(kid(mdia, "minf"), "stbl"); if (!mdhd || !hdlr || !stbl) return null;
      const g = t => kid(stbl, t), M = R(mdhd.raw), ts = mdhd.raw[0] === 1 ? M.u32(20) : M.u32(12), type = String.fromCharCode(...hdlr.raw.subarray(8, 12));
      const stts = g("stts"), stsz = g("stsz"), stsc = g("stsc"), stco = g("stco"), co64 = g("co64"), ctts = g("ctts"), stss = g("stss"); if (!ts || !stts || !stsz || !stsc || !(stco || co64)) return null;
      const Z = R(stsz.raw), fixed = Z.u32(4), N = Z.u32(8), S = { type, ts, N, size: new Uint32Array(N), off: new Float64Array(N), dts: new Float64Array(N), dur: new Uint32Array(N), cto: new Int32Array(N), sync: stss ? new Uint8Array(N) : null, sdi: new Uint32Array(N), cttsV: ctts ? ctts.raw[0] : -1 };
      for (let i = 0; i < N; i++) S.size[i] = fixed || Z.u32(12 + 4 * i);
      { const T = R(stts.raw), n = T.u32(4); let i = 0, d = 0; for (let e = 0; e < n && i < N; e++) { const c = T.u32(8 + 8 * e), dl = T.u32(12 + 8 * e); for (let k = 0; k < c && i < N; k++, i++) { S.dts[i] = d; S.dur[i] = dl; d += dl; } } S.end = d; }
      if (ctts) { const C = R(ctts.raw), n = C.u32(4), v1 = ctts.raw[0] === 1; let i = 0; for (let e = 0; e < n && i < N; e++) { const c = C.u32(8 + 8 * e), o = v1 ? C.i32(12 + 8 * e) : C.u32(12 + 8 * e); for (let k = 0; k < c && i < N; k++, i++) S.cto[i] = o; } }
      if (stss) { const Y = R(stss.raw), n = Y.u32(4); for (let e = 0; e < n; e++) { const k = Y.u32(8 + 4 * e) - 1; if (k >= 0 && k < N) S.sync[k] = 1; } }
      { const C = R(stsc.raw), n = C.u32(4), O = stco ? R(stco.raw) : R(co64.raw), nc = O.u32(4), co = c => (stco ? O.u32(8 + 4 * c) : O.u64(8 + 8 * c)); let i = 0;
        for (let e = 0; e < n; e++) { const f = C.u32(8 + 12 * e) - 1, spc = C.u32(12 + 12 * e), sd = C.u32(16 + 12 * e), last = e + 1 < n ? C.u32(8 + 12 * (e + 1)) - 1 : nc;
          for (let c = f; c < last && i < N; c++) { let p = co(c); for (let k = 0; k < spc && i < N; k++, i++) { S.off[i] = p; S.sdi[i] = sd; p += S.size[i]; } } } }
      /* 原檔的編輯清單：開頭空幾秒（empty）、從媒體的哪裡開始（mt） */
      S.empty = 0; S.mt = 0; const elst = kid(kid(trak, "edts"), "elst"); if (elst) { const E = R(elst.raw), v1 = elst.raw[0] === 1, n = E.u32(4); let p = 8; for (let e = 0; e < n; e++) { const sd = v1 ? E.u64(p) : E.u32(p), mt = v1 ? E.u64(p + 8) : E.i32(p + 4); p += v1 ? 20 : 12; if (mt === -1 || mt === 18446744073709552000) { S.emptyMv = (S.emptyMv || 0) + sd; continue; } S.mt = mt; break; } }
      return S; };
    /* 影像軌的資料（解碼掃描 decode.js 用）：樣本表、顯示時間、編碼設定（stsd 的 avcC／hvcC）、旋轉角度 */
    track = head => { const top = tree(head, 0, head.length), moov = top.find(n => n.t === "moov"); if (!moov) return null; const mvhd = kid(moov, "mvhd"), MV = R(mvhd.raw), mts = mvhd.raw[0] === 1 ? MV.u32(20) : MV.u32(12);
      for (const t of moov.kids.filter(k => k.t === "trak")) { const S = samples(t); if (!S || S.type !== "vide" || !S.N) continue; const stsd = kid(kid(kid(kid(t, "mdia"), "minf"), "stbl"), "stsd").raw, tk = kid(t, "tkhd").raw, TK = R(tk), m0 = tk[0] === 1 ? 52 : 40, a = TK.i32(m0) / 65536, b = TK.i32(m0 + 4) / 65536;
        const fmt = String.fromCharCode(stsd[12], stsd[13], stsd[14], stsd[15]); let cfg = null; for (let p = 16; p + 8 < stsd.length; p++) { const ty = String.fromCharCode(stsd[p + 4], stsd[p + 5], stsd[p + 6], stsd[p + 7]); if (ty === "avcC" || ty === "hvcC" || ty === "vpcC") { const sz = R(stsd).u32(p); cfg = { type: ty, raw: stsd.slice(p + 8, p + sz) }; break; } }
        const pres = i => (S.dts[i] + S.cto[i] - S.mt) / S.ts + (S.emptyMv || 0) / mts; return { S, fmt, cfg, rot: Math.round(Math.atan2(b, a) * 180 / Math.PI / 90) * 90 % 360, pres }; } return null; };
    /* ---- 接起好幾段剪好的檔（使用者 2026-12-21：暫存區選了好幾段，存剪好的揮桿時可以合成一個檔）：SWING.mp4Join(heads, meta, log)
       heads＝每一段 mp4Cut 出來的 head（ftyp＋moov＋mdat 頭，照先後）；每一條軌的編碼設定（stsd）、時間單位都要一樣，不一樣就 { err: "格式不同" }，呼叫的一邊退回一段一個檔。
       不重新壓縮：照順序把每一段的樣本接起來，聲音每一段跟著那一段的影像長度（不會越接越差）。回傳 { head, ranges: [[第幾段, 那一段剪好的檔裡的位移, 長度]…], info, len, at: [每一段在新檔的開始秒] }；
       meta(at) 回傳要寫進 MIsw 的物件 ---- */
    join = (heads, meta, log, logMax) => {
      const P = heads.map(h => { const top = tree(h, 0, h.length), moov = top.find(n => n.t === "moov"); if (!moov) return null; return { top, moov, traks: moov.kids.filter(k => k.t === "trak").map(t => ({ t, S: samples(t) })).filter(x => x.S && (x.S.type === "vide" || x.S.type === "soun")) }; });
      if (!P.length || P.some(p => !p)) return { err: "找不到 moov" };
      const stsdOf = x => kid(kid(kid(kid(x.t, "mdia"), "minf"), "stbl"), "stsd"), sig = p => p.traks.map(x => x.S.type + ":" + x.S.ts + ":" + Array.from(stsdOf(x).raw).join(",")).join("|"), s0 = sig(P[0]);
      for (const p of P) if (sig(p) !== s0) return { err: "格式不同" };
      const A = P[0], Vk = A.traks.findIndex(x => x.S.type === "vide"); if (Vk < 0) return { err: "找不到影像軌" }; if (P.some(p => p.traks.some(x => !x.S.N))) return { err: "空的軌" };
      const mvhd = kid(A.moov, "mvhd"), MV = R(mvhd.raw), mts = mvhd.raw[0] === 1 ? MV.u32(20) : MV.u32(12);
      const L = A.traks.map(() => []), acc = A.traks.map(() => 0), at = []; let vAcc = 0;
      P.forEach((p, pi) => { const Sv = p.traks[Vk].S; at.push(vAcc); vAcc += Sv.end / Sv.ts; const last = pi === P.length - 1;
        p.traks.forEach((x, k) => { const S = x.S; for (let i = 0; i < S.N; i++) { if (k !== Vk && acc[k] >= vAcc - (last ? 1e-6 : 0.5 * S.dur[i] / S.ts)) break; L[k].push([pi, i]); acc[k] += S.dur[i] / S.ts; } }); });
      const ranges = []; let mdatLen = 0; const offs = A.traks.map(() => []);
      P.forEach((p, pi) => p.traks.forEach((x, k) => { for (const [q, i] of L[k]) { if (q !== pi) continue; offs[k].push(mdatLen); const l = ranges[ranges.length - 1]; if (l && l[0] === pi && l[1] + l[2] === x.S.off[i]) l[2] += x.S.size[i]; else ranges.push([pi, x.S.off[i], x.S.size[i]]); mdatLen += x.S.size[i]; } }));
      const full = (t, w) => ({ t, raw: w.done() }); let maxMv = 0;
      A.traks.forEach((x, k) => { const Sx = (q, i) => P[q].traks[k].S, list = L[k], n = list.length, stbl = kid(kid(kid(x.t, "mdia"), "minf"), "stbl"), S0 = x.S;
        const stts = W().u32(0), runs = []; for (const [q, i] of list) { const d = Sx(q).dur[i], l = runs[runs.length - 1]; if (l && l[1] === d) l[0]++; else runs.push([1, d]); } stts.u32(runs.length); runs.forEach(r => stts.u32(r[0]).u32(r[1]));
        const kids = [stsdOf(x), full("stts", stts)], cv = Math.max(...P.map(p => p.traks[k].S.cttsV));
        if (cv >= 0) { const w = W().u8(cv).u8(0).u16(0), cr = []; for (const [q, i] of list) { const c = Sx(q).cto[i], l = cr[cr.length - 1]; if (l && l[1] === c) l[0]++; else cr.push([1, c]); } w.u32(cr.length); cr.forEach(r => w.u32(r[0]).i32(r[1])); kids.push(full("ctts", w)); }
        if (P.some(p => p.traks[k].S.sync)) { const ks = []; list.forEach(([q, i], j) => { const y = Sx(q).sync; if (!y || y[i]) ks.push(j + 1); }); const w = W().u32(0).u32(ks.length); ks.forEach(v => w.u32(v)); kids.push(full("stss", w)); }
        { const w = W().u32(0).u32(0).u32(n); list.forEach(([q, i]) => w.u32(Sx(q).size[i])); kids.push(full("stsz", w)); }
        { const w = W().u32(0), e = []; list.forEach(([q, i], j) => { const d = Sx(q).sdi[i], l = e[e.length - 1]; if (!l || l[2] !== d) e.push([j + 1, 1, d]); }); w.u32(e.length); e.forEach(r => w.u32(r[0]).u32(r[1]).u32(r[2])); kids.push(full("stsc", w)); }
        { const w = W().u32(0).u32(n); offs[k].forEach(o => w.u32(o)); x.stco = full("stco", w); kids.push(x.stco); }
        stbl.kids = kids;
        const dur = list.reduce((a, [q, i]) => a + Sx(q).dur[i], 0), mdhd = kid(kid(x.t, "mdia"), "mdhd"), r = mdhd.raw.slice(); if (r[0] === 1) r.set(W().u64(dur).done(), 24); else r.set(W().u32(dur).done(), 16); mdhd.raw = r;
        const mv = Math.round(dur / S0.ts * mts); maxMv = Math.max(maxMv, mv); const tkhd = kid(x.t, "tkhd"), tr = tkhd.raw.slice(); if (tr[0] === 1) tr.set(W().u64(mv).done(), 28); else tr.set(W().u32(mv).done(), 20); tkhd.raw = tr;
        const mt = k === Vk ? Math.max(0, Sx(list[0][0]).cto[list[0][1]] || 0) : 0; x.t.kids = x.t.kids.filter(c => c.t !== "edts" && c.t !== "tref");
        x.t.kids.splice(1, 0, { t: "edts", kids: [full("elst", W().u32(0).u32(1).u32(mv).u32(mt).u16(1).u16(0))] }); });
      { const r = mvhd.raw.slice(); if (r[0] === 1) r.set(W().u64(maxMv).done(), 24); else r.set(W().u32(maxMv).done(), 16); mvhd.raw = r; }
      const info = Object.assign({ v: 1, joined: heads.length }, meta && meta(at.map(v => +v.toFixed(3))) || {}), moov = A.moov;
      let ud = kid(moov, "udta"); if (!ud) { ud = { t: "udta", kids: [] }; moov.kids.push(ud); } ud.kids = ud.kids.filter(c => c.t !== "MIsw" && c.t !== "MIlg"); ud.kids.push({ t: "MIsw", raw: new TextEncoder().encode(JSON.stringify(info)) });
      if (log) { let b = new TextEncoder().encode(String(log)); const lim = logMax || 200000; if (b.length > lim) { let c = b.length - lim; while (c < b.length && b[c] !== 10) c++; b = b.subarray(Math.min(c + 1, b.length)); } if (b.length) ud.kids.push({ t: "MIlg", raw: b }); }
      moov.kids = moov.kids.filter(c => c.t !== "trak" || A.traks.some(x => x.t === c)).filter(c => c.t !== "mvex");
      const parts = [A.top.find(n => n.t === "ftyp"), moov].filter(Boolean), hl = parts.reduce((a, n) => a + size(n), 0) + 8;
      A.traks.forEach(x => { const r = x.stco.raw, w = R(r), n = w.u32(4); for (let j = 0; j < n; j++) { const v = w.u32(8 + 4 * j) + hl, q = 8 + 4 * j; r[q] = v >>> 24; r[q + 1] = (v >>> 16) & 255; r[q + 2] = (v >>> 8) & 255; r[q + 3] = v & 255; } });
      if (hl + mdatLen > 4294967295) return { err: "太大" };
      const out = new Uint8Array(hl); let p = 0; for (const n of parts) p = put(n, out, p); const sz = 8 + mdatLen; out.set([sz >>> 24, (sz >>> 16) & 255, (sz >>> 8) & 255, sz & 255, 109, 100, 97, 116], p);
      return { head: out, ranges, info, len: hl + mdatLen, at }; };
    return (head, segs, meta, log, logMax) => {
      const top = tree(head, 0, head.length), ftyp = top.find(n => n.t === "ftyp"), moov = top.find(n => n.t === "moov"); if (!moov) return { err: "找不到 moov" };
      const mvhd = kid(moov, "mvhd"), MV = R(mvhd.raw), mts = mvhd.raw[0] === 1 ? MV.u32(20) : MV.u32(12);
      const traks = moov.kids.filter(k => k.t === "trak").map(t => ({ t, S: samples(t) })).filter(x => x.S && (x.S.type === "vide" || x.S.type === "soun"));
      const V = traks.find(x => x.S.type === "vide"); if (!V) return { err: "找不到影像軌" }; if (traks.some(x => x.S.N === 0)) return { err: "空的軌" };
      /* 原檔的秒（播放器的 currentTime）→ 媒體時間：t = (dts + cto − mt)/ts + empty */
      const pres = (S, i) => (S.dts[i] + S.cto[i] - S.mt) / S.ts + (S.emptyMv || 0) / mts, isK = i => !V.S.sync || V.S.sync[i] === 1;
      /* 每一段：影像從 t0 之前最近的關鍵格開始，到 t1 之後的下一個關鍵格之前結束（整個畫面組，B 格不缺參考） */
      const Sv = V.S, rng = []; for (const g of segs) { let a = 0; for (let i = 0; i < Sv.N; i++) if (isK(i) && pres(Sv, i) <= g.t0 + 1e-4) a = i; else if (pres(Sv, i) > g.t0 + 2) break; let b = Sv.N - 1; for (let i = a + 1; i < Sv.N; i++) if (isK(i) && pres(Sv, i) >= g.t1 - 1e-4) { b = i - 1; break; } rng.push([a, b]); }
      rng.sort((x, y) => x[0] - y[0]); const M = []; for (const r of rng) { const l = M[M.length - 1]; if (l && r[0] <= l[1] + 1) l[1] = Math.max(l[1], r[1]); else M.push(r.slice()); }
      /* 各段：影像照上面；其他軌（聲音）從同一個顯示時間開始，累計長度跟著影像，接了好幾段也不會越差越多 */
      const outSeg = []; let vAcc = 0; M.forEach(([a, b]) => { const vd = ((b + 1 < Sv.N ? Sv.dts[b + 1] : Sv.end) - Sv.dts[a]) / Sv.ts; outSeg.push({ s0: pres(Sv, a), s1: pres(Sv, a) + vd, at: vAcc, d: vd, a, b }); vAcc += vd; });
      const segOf = traks.map(x => { const S = x.S; if (x === V) return outSeg.map(sg => { const L = []; for (let i = sg.a; i <= sg.b; i++) L.push(i); return L; });
        let acc = 0; return outSeg.map((sg, si) => { let i = 0; const st = sg.s0 - 0.5 * (S.dur[0] || 0) / S.ts; while (i < S.N && pres(S, i) < st) i++; const L = [], end = si === outSeg.length - 1 ? sg.at + sg.d - 1e-6 : sg.at + sg.d - 0.5 * (S.dur[0] || 0) / S.ts; while (i < S.N && acc < end) { L.push(i); acc += S.dur[i] / S.ts; i++; } return L; }); });
      const ranges = []; let mdatLen = 0; const offs = traks.map(() => []);
      outSeg.forEach((sg, si) => traks.forEach((x, k) => { for (const i of segOf[k][si]) { offs[k].push(mdatLen); const L = ranges[ranges.length - 1]; if (L && L[0] + L[1] === x.S.off[i]) L[1] += x.S.size[i]; else ranges.push([x.S.off[i], x.S.size[i]]); mdatLen += x.S.size[i]; } }));
      const box = (t, raw) => ({ t, raw }), full = (t, w) => box(t, w.done());
      let maxMv = 0;
      traks.forEach((x, k) => { const S = x.S, L = segOf[k].flat(), n = L.length, stbl = kid(kid(kid(x.t, "mdia"), "minf"), "stbl");
        const stts = W().u32(0); const runs = []; for (const i of L) { const l = runs[runs.length - 1]; if (l && l[1] === S.dur[i]) l[0]++; else runs.push([1, S.dur[i]]); } stts.u32(runs.length); runs.forEach(r => stts.u32(r[0]).u32(r[1]));
        const kids = [kid(stbl, "stsd"), full("stts", stts)];
        if (S.cttsV >= 0) { const w = W().u8(S.cttsV).u8(0).u16(0), cr = []; for (const i of L) { const l = cr[cr.length - 1]; if (l && l[1] === S.cto[i]) l[0]++; else cr.push([1, S.cto[i]]); } w.u32(cr.length); cr.forEach(r => w.u32(r[0]).i32(r[1])); kids.push(full("ctts", w)); }
        if (S.sync) { const ks = []; L.forEach((i, j) => { if (S.sync[i]) ks.push(j + 1); }); const w = W().u32(0).u32(ks.length); ks.forEach(v => w.u32(v)); kids.push(full("stss", w)); }
        { const w = W().u32(0).u32(0).u32(n); L.forEach(i => w.u32(S.size[i])); kids.push(full("stsz", w)); }
        { const w = W().u32(0), e = []; L.forEach((i, j) => { const l = e[e.length - 1]; if (!l || l[2] !== S.sdi[i]) e.push([j + 1, 1, S.sdi[i]]); }); w.u32(e.length); e.forEach(r => w.u32(r[0]).u32(r[1]).u32(r[2])); kids.push(full("stsc", w)); }
        { const w = W().u32(0).u32(n); offs[k].forEach(o => w.u32(o)); x.stco = full("stco", w); kids.push(x.stco); }
        stbl.kids = kids;
        const dur = L.reduce((q, i) => q + S.dur[i], 0), mdhd = kid(kid(x.t, "mdia"), "mdhd"), r = mdhd.raw.slice(); const v1 = r[0] === 1; if (v1) { const w = W().u64(dur).done(); r.set(w, 24); } else { const w = W().u32(dur).done(); r.set(w, 16); } mdhd.raw = r;
        const mv = Math.round(dur / S.ts * mts); maxMv = Math.max(maxMv, mv); const tkhd = kid(x.t, "tkhd"), tr = tkhd.raw.slice(); if (tr[0] === 1) tr.set(W().u64(mv).done(), 28); else tr.set(W().u32(mv).done(), 20); tkhd.raw = tr;
        /* 編輯清單：不留開頭的空白；影像從第一格的顯示時間開始（有 B 格時 cto 不是 0） */
        const mt = x === V ? Math.max(0, S.cto[L[0]] || 0) : 0; x.t.kids = x.t.kids.filter(c => c.t !== "edts" && c.t !== "tref");
        x.t.kids.splice(1, 0, { t: "edts", kids: [full("elst", W().u32(0).u32(1).u32(mv).u32(mt).u16(1).u16(0))] }); });
      { const r = mvhd.raw.slice(); if (r[0] === 1) r.set(W().u64(maxMv).done(), 24); else r.set(W().u32(maxMv).done(), 16); mvhd.raw = r; }
      /* 每一桿在新檔案裡的時間：原檔的秒 → 新檔的秒 */
      const map = t => { for (const sg of outSeg) if (t >= sg.s0 - 1e-3 && t <= sg.s1 + 1e-3) return +(sg.at + t - sg.s0).toFixed(3);
        /* 超出檔案頭尾一點點（2 秒內）就夾到頭尾，不寫 null（2026-12-27）：「錄了幾秒」常比檔案真正的長度多幾毫秒到幾十毫秒，最後一桿的結尾寫成 null，從暫存區存檔時那一桿就默默不見 */
        const e = outSeg[outSeg.length - 1], f = outSeg[0]; if (e.b === Sv.N - 1 && t > e.s1 && t <= e.s1 + 2) return +(e.at + e.d).toFixed(3); if (f.a === 0 && t < f.s0 && t >= f.s0 - 2) return +f.at.toFixed(3); return null; };
      const info = Object.assign({ v: 1, segs: outSeg.map(sg => ({ at: +sg.at.toFixed(3), d: +sg.d.toFixed(3), src: +sg.s0.toFixed(3) })) }, meta && meta(map) || {});
      const js = new TextEncoder().encode(JSON.stringify(info)); let ud = kid(moov, "udta"); if (!ud) { ud = { t: "udta", kids: [] }; moov.kids.push(ud); } ud.kids = ud.kids.filter(c => c.t !== "MIsw"); ud.kids.push({ t: "MIsw", raw: js });
      /* 除錯紀錄寫在旁邊的 MIlg（UTF-8 文字；使用者 2026-12-16：存檔時就寫進檔案，上傳影片就一起到）。原檔已經有的接在前面，最多 logMax 個位元組（留後面的）；沒有紀錄就不寫 */
      if (log) { const old = ud.kids.find(c => c.t === "MIlg"), enc = new TextEncoder().encode(String(log)), lim = logMax || 200000; let b = enc; if (old && old.raw && old.raw.length) { b = new Uint8Array(old.raw.length + 1 + enc.length); b.set(old.raw, 0); b[old.raw.length] = 10; b.set(enc, old.raw.length + 1); }
        if (b.length > lim) { let c = b.length - lim; while (c < b.length && b[c] !== 10) c++; b = b.subarray(Math.min(c + 1, b.length)); } ud.kids = ud.kids.filter(c => c.t !== "MIlg"); if (b.length) ud.kids.push({ t: "MIlg", raw: b }); }
      moov.kids = moov.kids.filter(c => c.t !== "trak" || traks.some(x => x.t === c)).filter(c => c.t !== "mvex");
      const parts = [ftyp, moov].filter(Boolean), hl = parts.reduce((a, n) => a + size(n), 0) + 8, base = hl;
      traks.forEach(x => { const r = x.stco.raw, w = R(r), n = w.u32(4); for (let j = 0; j < n; j++) { const v = w.u32(8 + 4 * j) + base, q = 8 + 4 * j; r[q] = v >>> 24; r[q + 1] = (v >>> 16) & 255; r[q + 2] = (v >>> 8) & 255; r[q + 3] = v & 255; } });
      if (base + mdatLen > 4294967295) return { err: "太大" };
      const out = new Uint8Array(hl); let p = 0; for (const n of parts) p = put(n, out, p); const s = 8 + mdatLen; out.set([s >>> 24, (s >>> 16) & 255, (s >>> 8) & 255, s & 255, 109, 100, 97, 116], p);
      return { head: out, ranges, info, len: hl + mdatLen };
    };
  })();
  /* 讀檔案裡寫的 MIsw（剪接過的檔案、第二階段用） */
  const mp4Info = head => { const b = head; for (let i = 4; i + 4 < b.length; i++) if (b[i] === 77 && b[i + 1] === 73 && b[i + 2] === 115 && b[i + 3] === 119) { const sz = ((b[i - 4] << 24) | (b[i - 3] << 16) | (b[i - 2] << 8) | b[i - 1]) >>> 0; try { return JSON.parse(new TextDecoder().decode(b.subarray(i + 4, i - 4 + sz))); } catch (e) { return null; } } return null; };
  /* 讀檔案裡寫的 MIlg（除錯紀錄的文字），沒有就 null */
  const mp4Log = head => { const b = head; for (let i = 4; i + 4 < b.length; i++) if (b[i] === 77 && b[i + 1] === 73 && b[i + 2] === 108 && b[i + 3] === 103) { const sz = ((b[i - 4] << 24) | (b[i - 3] << 16) | (b[i - 2] << 8) | b[i - 1]) >>> 0; if (sz < 8 || i - 4 + sz > b.length) continue; try { return new TextDecoder().decode(b.subarray(i + 4, i - 4 + sz)); } catch (e) { return null; } } return null; };
  /* 影片檔的內容對不對得上檔頭（2026-12-18 上場：錄影保險救回來的兩段整段黑畫面，檔頭說第一格在 X，X 那裡其實是別的東西）：照檔頭的樣本表讀第一格、中間一格、最後一格的開頭，
     H.264／HEVC 每一格是一串「長度＋NAL」，長度要剛好接得起來、NAL 的第一個位元要是 0。不解碼、只讀三小塊（每塊最多 256 KB）。
     head＝ftyp＋moov 的位元組，read(位移, 長度) → Promise<Uint8Array>，size＝檔案大小。回傳 { ok: true／false／null（讀不懂、不是 H.264／HEVC，不判斷）, k, why } */
  const mp4Sane = async (head, read, size) => { try { const Q = track(head); if (!Q || !Q.S || !Q.S.N || !Q.cfg) return { ok: null, why: "讀不懂" }; const S = Q.S, c = Q.cfg.raw, nl = Q.cfg.type === "avcC" && c.length > 4 ? (c[4] & 3) + 1 : Q.cfg.type === "hvcC" && c.length > 21 ? (c[21] & 3) + 1 : 0; if (!nl) return { ok: null, why: "不是 H.264／HEVC" };
      for (const k of [...new Set([0, S.N >> 1, S.N - 1])]) { const o = S.off[k], z = S.size[k]; if (!(z > nl) || !(o >= 0) || (size && o + z > size)) return { ok: false, k, why: "超出檔案" }; const b = await read(o, Math.min(z, 262144)); let p = 0, n = 0;
        while (p + nl <= b.length) { let L = 0; for (let i = 0; i < nl; i++) L = L * 256 + b[p + i]; if (L < 1 || p + nl + L > z || (p + nl < b.length && (b[p + nl] & 0x80))) return { ok: false, k, why: "NAL 接不起來" }; p += nl + L; n++; } if (!n) return { ok: false, k, why: "空的" }; }
      return { ok: true, n: S.N }; } catch (e) { return { ok: null, why: String(e && e.message || e).slice(0, 60) }; } };
  /* 檔案裡寫的揮桿（MIsw.shots、影片庫的 sw）→ 可以剪的：v557 以前存的，最後一桿的結尾超出檔尾幾毫秒就寫成 null（擊球也可能），擊球時間還在的一律救回來。結尾是 null 只有「超出檔尾」這一種原因，所以就是檔尾（最多到擊球後 postHitMax／postChipMax）。end＝檔案真正幾秒 */
  const num = v => (typeof v === "number" && isFinite(v) ? v : null);
  const shotFix = (a, end, C) => (a || []).map(x => { C = C || {}; const E = end > 0 ? end : 1e9; let hit = num(x.hit), t0 = num(x.t0), t1 = num(x.t1); if (hit == null && num(x.srcHit) != null && x.srcHit <= E + 2) hit = Math.min(E, x.srcHit); const max = x.chip ? C.postChipMax || 4 : C.postHitMax || 7;
      if (t0 == null && hit != null) t0 = Math.max(0, hit - (C.preHit || 1.8)); if (t1 == null && hit != null) t1 = hit + max; if (t1 != null && t1 > E) t1 = E; return Object.assign({}, x, { hit, t0, t1 }); }).filter(x => x.t0 != null && x.t1 != null && x.t1 > x.t0);
  /* 使用者刪掉的那幾桿（擊球時間 rm）對到現在找到的哪幾桿：一對一、最近的、1 秒內（換版重新找，擊球時間會差一點）。回傳要拿掉的位置 */
  const hitDrop = (hits, rm) => { const out = new Set(); (rm || []).forEach(r => { let b = -1, d = 1; hits.forEach((v, i) => { if (v == null || out.has(i)) return; const q = Math.abs(v - r); if (q <= d) { d = q; b = i; } }); if (b >= 0) out.add(b); }); return out; };
  Object.assign(SWING, { shotFix, hitDrop, mp4Log, mp4Cut, mp4Info, mp4Sane, mp4Track: h => track(h), mp4Join: (h, m, l, x) => join(h, m, l, x) });
