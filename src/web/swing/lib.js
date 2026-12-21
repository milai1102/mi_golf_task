  /* ---- 影片庫（使用者 2026-12-15：錄完要存檔、回主畫面、再開相機，球友都打完了；整個流程不對）----
     開相機錄的每一段，按停止就自動留一份在網頁自己的儲存空間（IndexedDB mi-swing-lib，寫在手機的硬碟上，關掉網頁還在），人留在相機畫面、馬上可以錄下一段。
     留的是整理好的檔案（不分段、第一格在第 0 秒，檔案裡寫了揮桿的位置 MIsw），所以之後存到相簿不用再處理、也不佔記憶體。
     另外記：錄影中算好的姿勢（點進去看時不用重掃）、幾桿、縮圖（第一桿上桿頂點那一格、照人的範圍裁，不是影片第一格）、有沒有存到相簿。
     瀏覽頁面（相機左下角的縮圖、主畫面的「瀏覽影片」進來）：一張一張卡片，點了進原本的回看；存到相簿在回看的「存檔」→「原始影片」（暫存區只留刪除，2026-12-18）。
     網頁讀不到相簿，所以瀏覽只看得到網頁自己這一份：存到相簿的過 libDays 天（預設 3）自動刪掉這一份，還沒存的不自動刪（刪了就真的沒了）。
     存不進去（無痕模式、空間滿了）不能弄丟剛錄的：先留在記憶體裡（卡片標「只在記憶體」），這次打開網頁的期間照樣看得到、存得了 ---- */
  /* ---- 影片庫的檔「長胖了」要修（使用者的 iPhone 2026-12-16 18:09 除錯紀錄）----
     存進 IndexedDB 的是「剪接頭＋原始錄影的很多小片段」組成的檔；iPhone 存的時候每一個小片段都存成它所在的那一整塊錄影（約 1 秒、3.6 MB），
     所以 431 MB 的一段讀回來變成 2517 MB（＝705 個片段 × 3.6 MB），照剪接頭的位置去讀全都錯位：分享選單收不了、切出來的不能看、讀進記憶體就把網頁撐掉。
     檔案裡其實還是「原始錄影的每一塊」（有重複）：跳過剪接頭，一個一個盒子往下讀，留第一個 ftyp＋moov（錄影的開頭）和每一個 moof＋mdat（照 mfhd 的序號，重複的只留一份），
     接成原本的分段錄影，再用同一套 unfrag 重排成一般的 MP4。只讀盒子的開頭，不把整個檔讀進記憶體 */
  /* 剪好的檔（剪接頭＋f 的幾段）每一段落在原始錄影 raw 的哪裡：f 是 unfrag(raw)（＝重排的檔頭＋raw 的幾段）或 raw 本身；對不上就回 null（照舊存剪好的檔） */
  const rawPieces = async (raw, f, ranges) => { let map, h0 = 0; if (f === raw) map = [{ f: 0, a: 0, l: raw.size }]; else { const P = SWING.defragPlan(await topOf(raw), raw.size); if (!P) return null; h0 = P.head.length; let off = h0; map = P.ranges.map(([a, l]) => { const x = { f: off, a, l }; off += l; return x; }); if (off !== f.size) return null; }
    const out = []; for (const [o, l] of ranges) { if (o < h0) return null; let need = l; for (const x of map) { const s0 = Math.max(o, x.f), e0 = Math.min(o + l, x.f + x.l); if (s0 < e0) { const a = x.a + (s0 - x.f), n = e0 - s0, L = out[out.length - 1]; if (L && L[0] + L[1] === a) L[1] += n; else out.push([a, n]); need -= n; } } if (need) return null; } return out; };
  const fixBloat = async (f, want) => { const t0 = performance.now(), N = f.size, rd = async (a, n) => new Uint8Array(await f.slice(a, Math.min(N, a + n)).arrayBuffer()), u32 = (b, i) => ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0, tag = (b, i) => String.fromCharCode(b[i], b[i + 1], b[i + 2], b[i + 3]), OK = /^(ftyp|moov|moof|mdat|free|skip|wide|uuid|styp|sidx|mfra|meta|udta)$/;
    try { let p = 0, k = 0, init0 = -1, init = null, cur = null, dup = 0, sync = 0; const frags = new Map();
      for (let i = 0; i < 4 && p + 8 <= N; i++) { const b = await rd(p, 16), t = tag(b, 4); let sz = u32(b, 0), hd = 8; if (sz === 1) { sz = u32(b, 8) * 4294967296 + u32(b, 12); hd = 16; } if (t === "mdat") { p += hd; break; } if (!OK.test(t) || sz < 8) return null; p += sz; }
      while (p + 8 <= N && k++ < 200000) { const b = await rd(p, 32), t = tag(b, 4); let sz = u32(b, 0); if (sz === 1) sz = u32(b, 8) * 4294967296 + u32(b, 12);
        if (!OK.test(t) || sz < 8 || p + sz > N) { const w = await rd(p + 1, 8 << 20); let q = -1; for (let i = 4; i + 4 <= w.length; i++) if (w[i] === 109 && w[i + 1] === 111 && w[i + 2] === 111 && w[i + 3] === 102) { q = i - 4; break; } sync++; if (q < 0) { p += 1 + Math.max(1, w.length - 8); continue; } p = p + 1 + q; cur = null; continue; }
        if (t === "ftyp" && !init) init0 = p; else if (t === "moov" && !init && init0 >= 0) init = [init0, p + sz];
        else if (t === "moof") cur = { seq: tag(b, 12) === "mfhd" ? u32(b, 20) : -1, a: p }; else if (t === "mdat" && cur) { if (frags.has(cur.seq)) dup++; else frags.set(cur.seq, { a: cur.a, e: p + sz }); cur = null; }
        p += sz; }
      const seqs = [...frags.keys()].sort((a, b) => a - b), gaps = seqs.length ? seqs[seqs.length - 1] - seqs[0] + 1 - seqs.length : 0;
      const info = { in: Math.round(N / 1048576), want: Math.round(want / 1048576), init: !!init, frags: seqs.length, dup, gaps, sync };
      if (!init || !seqs.length) { dlog("影片庫修檔", Object.assign(info, { ok: false })); return null; }
      const raw = new File([f.slice(init[0], init[1])].concat(seqs.map(s => f.slice(frags.get(s).a, frags.get(s).e))), f.name, { type: "video/mp4", lastModified: f.lastModified }), out = await unfrag(raw), ok = out !== raw && Math.abs(out.size - want) < want * 0.05 + 2e6;
      dlog("影片庫修檔", Object.assign(info, { raw: Math.round(raw.size / 1048576), out: Math.round(out.size / 1048576), ok, ms: Math.round(performance.now() - t0) })); return out !== raw ? new File([out], f.name, { type: "video/mp4", lastModified: f.lastModified }) : null; } catch (e) { dlog("影片庫修檔", { ok: false, err: String(e && e.message || e).slice(0, 80) }); return null; } };
  const LIB = (() => {
    let dbp = null; const cache = {}, mem = {};
    const db = () => dbp || (dbp = new Promise((res, rej) => { try { const q = indexedDB.open("mi-swing-lib", 1); q.onupgradeneeded = () => { const d = q.result; if (!d.objectStoreNames.contains("meta")) d.createObjectStore("meta", { keyPath: "id" }); if (!d.objectStoreNames.contains("blob")) d.createObjectStore("blob"); }; q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); } catch (e) { rej(e); } }));
    const tx = (names, mode, fn) => db().then(d => new Promise((res, rej) => { const t = d.transaction(names, mode); let out; t.oncomplete = () => res(out); t.onerror = t.onabort = () => rej(t.error || new Error("存不進去")); fn(t, v => (out = v)); }));
    const days = () => (SWING.CFG && SWING.CFG.libDays) || 3; let gcAt = 0;
    const dead = new Set(), del = async id => { dead.add(id); delete cache[id]; delete got[id]; delete mem[id]; const M = await meta(id); await tx(["meta", "blob"], "readwrite", t => { t.objectStore("meta").delete(id); t.objectStore("blob").delete(id); t.objectStore("blob").delete("h" + id); }).catch(() => null);
      /* 原始錄影在 OPFS 的（2026-12-18 起）：檔案一起刪；錄影保險還指著同一個檔的那一筆也清掉 */ if (M && M.opfs) { await RECF.remove(M.opfs); const R = (await REC.all()).filter(v => v.opfs === M.opfs); for (const v of R) await REC.clear(v); } };
    const patch = (id, o) => { if (dead.has(id)) return Promise.resolve(); if (mem[id]) { Object.assign(mem[id].meta, o); return Promise.resolve(); } return tx(["meta"], "readwrite", t => { const s = t.objectStore("meta"), g = s.get(id); g.onsuccess = () => { if (g.result) s.put(Object.assign(g.result, o)); }; }).catch(() => null); };
    /* 清單：新的在前；順手把「存過相簿、超過 libDays 天」的刪掉。姿勢資料很大，清單不帶（要開那一段時才讀） */
    const list = async () => { let all = []; try { all = await tx(["meta"], "readonly", (t, out) => { const g = t.objectStore("meta").getAll(); g.onsuccess = () => out(g.result || []); }); } catch (e) { all = []; }
      const old = all.filter(m => m.saved && Date.now() - m.saved > days() * 864e5); for (const m of old) await del(m.id); if (old.length) dlog("影片庫清掉", { n: old.length, days: days() });
      /* 沒有人用的錄影檔（OPFS）：影片庫、錄影保險都沒指到的，一分鐘最多清一次 */ if (Date.now() - gcAt > 60000) { gcAt = Date.now(); REC.all().then(R => RECF.gc(new Set(all.filter(m => old.indexOf(m) < 0 && m.opfs).map(m => m.opfs).concat(R.filter(v => v.opfs).map(v => v.opfs))))).catch(() => {}); }
      return all.filter(m => old.indexOf(m) < 0).concat(Object.keys(mem).map(k => mem[k].meta)).map(m => { const o = Object.assign({}, m); delete o.live; delete o.tj; return o; }).sort((a, b) => b.t - a.t); };
    const meta = id => mem[id] ? Promise.resolve(mem[id].meta) : tx(["meta"], "readonly", (t, out) => { const g = t.objectStore("meta").get(id); g.onsuccess = () => out(g.result || null); }).catch(() => null);
    /* 檔案：只是指到硬碟上那一份（不讀進記憶體）；先拿好放著，按「存到相簿」時才能馬上交給分享選單 */
    /* got：已經讀好的檔（null＝讀不到），存到相簿時要「不等待」直接交給分享選單：iPhone 規定分享要緊跟在點按後面，先等讀檔就被拒絕（2026-12-16 七段都存不了） */
    const got = {};
    /* 讀出來的檔只留最近兩段（2026-12-16：原本每一段都留著，Chrome 實測每錄一段多佔兩倍大小的記憶體，錄一整天會把網頁撐掉） */ const cKeep = []; const cTouch = id => { const i = cKeep.indexOf(id); if (i >= 0) cKeep.splice(i, 1); cKeep.push(id); while (cKeep.length > 2) { const o = cKeep.shift(); delete cache[o]; delete got[o]; } };
    const file = id => mem[id] ? Promise.resolve(mem[id].file) : (cTouch(id), cache[id] || (cache[id] = tx(["meta", "blob"], "readonly", (t, out) => { const g = t.objectStore("blob").get(id), hd = t.objectStore("blob").get("h" + id), m = t.objectStore("meta").get(id); m.onsuccess = () => out({ M: m.result, R: g.result, Hh: hd.result }); }).then(async o => { const M = o.M, Hh = o.Hh; let R = o.R; /* 原始錄影在 OPFS（2026-12-18 起錄的）：指到那個檔，不讀進記憶體 */ if (M && M.opfs) { R = await RECF.file(M.opfs); if (!R) dlog("影片庫讀檔失敗", { opfs: 1, why: "檔案不見了" }); } if (!R || !M) return null; const ty = { type: M.type || R.type || "video/mp4", lastModified: M.t }; return M.pieces && Hh ? { f: new File([Hh].concat(M.pieces.map(([a, l]) => R.slice(a, a + l))), M.name, ty), sz: M.size || 0, R, raw: M.raw || 0, name: M.name, ty } : { f: new File([R], M.name, ty), sz: M.size || 0 }; }).catch(e => { dlog("影片庫讀檔失敗", String(e && (e.name || e.message) || e).slice(0, 60)); return null; }).then(async x => { let f = x && x.f; if (f && x.sz && f.size !== x.sz) { /* 大小和存的時候不一樣就是被存壞了：變大好幾倍，或整段原始錄影被塞在剪接頭後面（16:47 那段只差 27 KB，讀回來＝剪接頭＋整個原始錄影） */ const r = await fixBloat(f, x.sz); if (r) f = r; else f = null; }
      /* 剪接頭＋原始錄影：大小對得上不代表內容對（2026-12-18 上場：錄影保險救回來的兩段整段黑畫面）。原始錄影那一份被存成「每個小片段都是整塊」時，剪接頭指的位置全錯、大小卻一樣：
         原始錄影的大小和存的時候不一樣、或第一格／中間／最後一格的內容對不上檔頭（mp4Sane），就從原始錄影那一份裡把每一塊錄影撿回來重排（fixBloat），撿回來的也要對得上才用 */
      else if (f && x.R) { const big = x.raw && x.R.size !== x.raw, s0 = big ? null : await saneOf(f); if (big || (s0 && s0.ok === false)) { const r = await fixBloat(new File([x.R], x.name, x.ty), x.sz), s1 = r ? await saneOf(r) : null, ok = !!(r && s1 && s1.ok !== false); dlog("影片庫的檔內容不對", { id, raw: x.raw, R: x.R.size, why: big ? "原始錄影大小不對" : s0.why, k: s0 && s0.k, fix: ok, fixWhy: s1 && s1.why }); f = ok ? r : null; } }
      if (cKeep.indexOf(id) >= 0) got[id] = f; if (!f) delete cache[id]; return f; })));
    const fileNow = id => (mem[id] ? mem[id].file : got[id]);
    const thumbHost = (() => { const d = document.createElement("div"); d.style.cssText = "position:fixed;left:0;bottom:0;width:2px;height:2px;overflow:hidden;opacity:0.01;pointer-events:none;z-index:-1"; return d; })();
    const darkOf = c => { try { const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data; let mx = 0; for (let i = 0; i < d.length; i += 4 * 97) mx = Math.max(mx, d[i], d[i + 1], d[i + 2]); return mx < 24; } catch (e) { return false; } };
    /* 縮圖：第一桿站好準備擊球那一格（使用者 2026-12-16：選有人站好的畫面；原本是上桿頂點），跳到那一格、照人的範圍裁成 3:4（沒有人的範圍就裁中間）。iPhone 上不在畫面裡的影片跳完常常沒有畫格，畫出來整張黑（使用者 2026-12-16 21:31）：影片放進一個看不見的小容器、畫完檢查是不是黑的，黑的就播一下再畫，還是黑就不要縮圖 */
    const thumb = async (f, t, box) => { const u = URL.createObjectURL(f), v = mkVideo(u); try { if (!thumbHost.isConnected) document.body.appendChild(thumbHost); thumbHost.appendChild(v); await within(ready(v), 8000); await within(seekTo(v, Math.max(0.05, t)), 6000); try { await within(frameReady(v), 2500); } catch (e) {} const vw = v.videoWidth, vh = v.videoHeight; if (!vw || !vh) return null;
        let cw = Math.min(vw, vh * 0.75), ch = cw / 0.75, cx = vw / 2, cy = vh / 2; if (box) { ch = Math.min(vh, Math.max((box[3] - box[2]) * vh * 1.25, vh * 0.3)); cw = Math.min(vw, ch * 0.75); ch = cw / 0.75; cx = (box[0] + box[1]) / 2 * vw; cy = (box[2] + box[3]) / 2 * vh; }
        const x0 = Math.max(0, Math.min(vw - cw, cx - cw / 2)), y0 = Math.max(0, Math.min(vh - ch, cy - ch / 2)), c = document.createElement("canvas"); c.width = 240; c.height = 320; const g = c.getContext("2d", { willReadFrequently: true }), draw = () => g.drawImage(v, x0, y0, cw, ch, 0, 0, 240, 320);
        draw(); let tries = 0; while (darkOf(c) && tries < 3) { tries++; try { await within(v.play(), 1500); await sleep(180 * tries); v.pause(); await within(frameReady(v), 800); } catch (e) { try { v.pause(); } catch (e2) {} } draw(); }
        const dark = darkOf(c); dlog("縮圖", { t: +(+t).toFixed(2), tries, dark }); return dark ? null : c.toDataURL("image/jpeg", 0.72); } catch (e) { dlog("縮圖做不出來", String(e && e.message || e).slice(0, 60)); return null; } finally { try { v.pause(); v.removeAttribute("src"); v.load(); v.remove(); } catch (e) {} URL.revokeObjectURL(u); } };
    /* 收一段剛錄好的：o＝{ file, when, secs, zoom, aim, cuts, live（錄影中算的姿勢）, fps, pf }。回傳清單用的那一筆 */
    const add = async o => { const t0 = performance.now(), d = new Date(o.when), z = x => String(x).padStart(2, "0"), ver = ((document.querySelector(".pmeta") || {}).textContent || "").match(/^v\d+/);
      ST.crumb("影片庫開始"); let f = o.file; try { f = await unfrag(o.file); } catch (e) {}
      let n = null, shots = [], tT = Math.min(1, o.secs / 2), box = null; const L = o.live;
      if (L && L.samples) { try { let D = SWING.detect(L.samples, o.secs, o.pf || null); if (!D.swings.length) { const D2 = SWING.detect(L.samples, o.secs, Object.assign({ relax: true }, o.pf || {})); if (D2.swings.length) D = D2; } await HITCHK.run(f, D, L.samples, o.secs, "lib"); n = D.swings.length; shots = D.swings.map((S, i) => ({ n: i + 1, t0: S.t0, t1: S.t1, k: S.keys || {}, chip: !!S.chip })); if (n) { const S = D.swings[0]; const K = S.keys || {}; tT = isFinite(K.addr) ? K.addr : isFinite(K.top) ? K.top : (S.t0 + S.t1) / 2; box = SWING.bbox(L.samples, S); } } catch (e) { dlog("影片庫找揮桿出錯", String(e && e.message || e).slice(0, 80)); } }
      const qt = /quicktime|\.mov$/i.test((f.type || "") + (f.name || "")), webm = /webm/i.test((f.type || "") + (f.name || "")), name = `swing_${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}_${z(d.getHours())}${z(d.getMinutes())}${z(d.getSeconds())}_原始${o.zoom && o.zoom < 0.99 ? "_z" + Math.round(o.zoom * 100) : ""}.${webm ? "webm" : qt ? "mov" : "mp4"}`;
      let out = null, why = "", cutR = null; try { const H = webm ? null : await headOf(f); if (!H) why = "不是 MP4／MOV"; else { const r = SWING.mp4Cut(H.head, [{ t0: 0, t1: 1e9 }], map => { const m = t => (t == null || !(t === t) ? null : map(t)); return { app: "mi_golf_task", ver: ver ? ver[0] : "", src: o.file.name || "", srcWhen: o.when, zoom: o.zoom || 1, aim: o.aim || null, tilt: o.tilt ? { pitch: o.tilt.pitch, roll: o.tilt.roll, n: o.tilt.n, sd: o.tilt.sd, sg: o.tilt.sg, ang: o.tilt.ang, raw: o.tilt.raw } : null, raw: true, lib: true, shots: shots.map(s => ({ tilt: TILT.at(o.tilt, s.k.hit), n: s.n, t0: m(s.t0), t1: m(s.t1), addr: m(s.k.addr), top: m(s.k.top), hit: m(s.k.hit), fin: m(s.k.fin), srcHit: s.k.hit != null ? +(+s.k.hit).toFixed(3) : null, chip: s.chip })) }; }, MILOG.since(ST.logMark || 0)); if (r.err) why = r.err; else out = new File([r.head].concat(r.ranges.map(([a, l]) => f.slice(a, a + l))), name, { type: H.qt ? "video/quicktime" : "video/mp4", lastModified: o.when }); cutR = { head: r.head, ranges: r.ranges, f }; } } catch (e) { why = String(e && e.message || e).slice(0, 80); }
      if (!out) out = new File([f], name, { type: f.type || "video/mp4", lastModified: o.when });
      const m = { id: o.when, t: o.when, name, type: out.type, size: out.size, secs: +o.secs.toFixed(2), zoom: o.zoom || 1, aim: o.aim || null, tilt: o.tilt || null, cuts: o.cuts || [], fps: o.fps || 0, n, hits: shots.map(s => (s.k.hit != null ? +(+s.k.hit).toFixed(2) : null)), thumb: null, saved: 0, live: L || null, tj: (o.tj || []).slice() };
      /* 存原始錄影一份＋剪接頭＋「剪好的檔每一塊在原始錄影的哪裡」，讀的時候再接起來（2026-12-16）：直接存「剪接頭＋原始錄影的幾百個小片段」，iPhone 把每個小片段存成整塊錄影，檔長胖 4–6 倍、佔空間又吃記憶體 */
      let pcs = null; if (cutR && out) { try { pcs = await rawPieces(o.file, cutR.f, cutR.ranges); } catch (e) { pcs = null; } if (pcs) { let n2 = cutR.head.length; pcs.forEach(([, l]) => (n2 += l)); if (n2 !== out.size) pcs = null; } }
      if (pcs) { m.pieces = pcs; m.raw = o.file.size; }
      /* 錄影已經在 OPFS 的檔裡（recstore.js）：原始錄影就用那一個檔，影片庫只記檔名＋剪接頭（不再多存一份）。剪不了的 MP4（pcs 是 null）才照舊另外存一份 */ const op = o.opfs && (pcs || !cutR) ? o.opfs : null; if (op) m.opfs = op;
      let ok = true; try { await tx(["meta", "blob"], "readwrite", t => { t.objectStore("meta").put(m); if (pcs) { if (!op) t.objectStore("blob").put(new Blob([o.file], { type: o.file.type || "video/mp4" }), m.id); t.objectStore("blob").put(new Blob([cutR.head]), "h" + m.id); } else if (!op) t.objectStore("blob").put(out, m.id); }); } catch (e) { ok = false; why += " 存不進去：" + String(e && (e.name || e.message) || e).slice(0, 60); m.mem = true; mem[m.id] = { meta: m, file: out }; }
      ST.crumb("影片庫存好", ok ? 1 : 0); dlog("影片庫存一段", { ok, n, secs: m.secs, size: m.size, opfs: !!m.opfs, why, ms: Math.round(performance.now() - t0) });
      const src = ok ? await file(m.id) : out; m.tT = tT; m.tb = box; m.thumb = src ? await thumb(src, tT, box) : null; ST.crumb("縮圖好了", m.thumb ? 1 : 0); await patch(m.id, { thumb: m.thumb, tT, tb: box });
      const o2 = Object.assign({}, m); delete o2.live; delete o2.tj; return o2; };
    const usage = async () => { try { const e = await navigator.storage.estimate(); return { used: e.usage || 0, quota: e.quota || 0 }; } catch (e) { return null; } };
    const persist = () => { try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist().then(p => dlog("影片庫要求不自動清", p ? "可以" : "沒有答應")).catch(() => {}); } catch (e) {} };
    /* 補縮圖：舊的一段縮圖是黑的（iPhone 沒畫格）或沒有縮圖，打開暫存區時在背景一段一段重做 */
    let reQ = Promise.resolve(); const rethumb = (m, cb) => (reQ = reQ.then(async () => { if (dead.has(m.id) || m.mem) return; try { const r = await file(m.id), f = r && (r.f || r); if (!f || !f.size) return; const tT = m.tT != null ? m.tT : (m.hits && m.hits[0] != null ? Math.max(0.05, m.hits[0] - 1.5) : Math.min(1, (m.secs || 2) / 2)); const th = await thumb(f, tT, m.tb || null); if (th && !dead.has(m.id)) { m.thumb = th; await patch(m.id, { thumb: th }); cb && cb(th); } } catch (e) { dlog("補縮圖出錯", String(e && e.message || e).slice(0, 60)); } }));
    const isDark = src => new Promise(res => { const im = new Image(); im.onload = () => { try { const c = document.createElement("canvas"); c.width = 24; c.height = 32; c.getContext("2d").drawImage(im, 0, 0, 24, 32); res(darkOf(c)); } catch (e) { res(false); } }; im.onerror = () => res(false); im.src = src; });
    return { add, list, meta, file, fileNow, patch, del, usage, persist, days, rethumb, isDark, thumb, dead: id => dead.has(id) };
  })();
  ST.lib = LIB;

  /* 從影片庫開一段：和剛錄完一樣交給 open()（帶著錄影中算好的姿勢，不用重掃），進原本的回看 */
  const libOpen = async id => { ST.libNb = null; const m = await LIB.meta(id), f = m ? await LIB.file(id) : null; if (!m || !f) return false;
    if (ST.camSuspend) { try { ST.camSuspend(); } catch (e) {} } root.querySelectorAll(".sw-lib").forEach(e => e.remove());
    ST.camSecs = m.secs; ST.camCuts = m.cuts || []; ST.camZoom = m.zoom || 1; ST.camAim = m.aim || null; ST.camTilt = m.tilt || null; ST.cam = Object.assign(ST.cam || {}, { fps: m.fps || 30, fpsReal: m.fps || 30 });
    ST.liveRes = m.live && m.live.samples ? Object.assign({}, m.live, { samples: m.live.samples.slice(), gaps: (m.live.gaps || []).map(g => g.slice()) }) : null;
    ST.tjPre = { id, list: m.tj || [] }; ST.replaceAll = true; ST.libCur = id; ST.pendNote = m.note || ""; ST.libOpening = true; dlog("影片庫開一段", { secs: m.secs, n: m.n, live: !!ST.liveRes });
    ST.logMark = MILOG.mark(); try { await open(f, true); } catch (e) { console.error(e); dlog("影片庫開不了", String(e && e.message || e).slice(0, 80)); ST.libOpening = false; libShow(); return false; } ST.libOpening = false;
    if (ST.libCur === id && ST.vids.length) { const its = ST.items.filter(x => !x.whole), n = its.length, r3 = v => (v == null || !isFinite(v) ? null : +(+v).toFixed(3)), sw = its.map(x => { const k = x.s.keys || {}; return { t0: r3(x.s.t0), t1: r3(x.s.t1), addr: r3(k.addr), top: r3(k.top), hit: r3(k.hit), fin: r3(k.fin), chip: !!x.s.chip, box: x.s.box ? x.s.box.map(r3) : null }; }); /* 回看找到的揮桿記進影片庫（sw）：暫存區的「全部 N 桿」照這個剪，和回看存的一樣（2026-12-21） */ if (n !== m.n || JSON.stringify(sw) !== JSON.stringify(m.sw || null)) LIB.patch(id, { n, sw }); } return true; };

  /* 刪掉一段影片前的確認（使用者 2026-12-16：錄錯的要能直接刪）。瀏覽頁長按卡片、選取→刪除、回看的「存檔」→「刪除這段影片」（2026-12-18 放回來）都用；還沒存到相簿的多一行提醒。
     確定之後先停掉還在排隊算的（LIB.del 之後 patch 不會寫回、TJREC.after 看 LIB.dead 就停），再刪 */
  const libDelAsk = (host, m, done) => { root.querySelectorAll(".sw-lmodal").forEach(e => e.remove()); const mo = h("div", "sw-lmodal sw-ldel", host), c = h("div", "", mo); h("b", "", c, "確定刪除這段影片嗎？"); if (!m.saved) h("small", "", c, "這段還沒存到相簿，刪了就沒有了");
    const ok = h("button", "sw-lok", c, "刪除"), no = h("button", "sw-lno", c, "取消"); ok.type = no.type = "button"; no.addEventListener("click", () => mo.remove());
    ok.addEventListener("click", async () => { ok.disabled = no.disabled = true; try { await LIB.del(m.id); if (ST.tjPre && ST.tjPre.id === m.id) ST.tjPre = null; dlog("影片庫", { del: 1, saved: !!m.saved }); } catch (e) { dlog("影片庫刪不掉", String(e && e.message || e).slice(0, 80)); } mo.remove(); done(); }); return mo; };
  /* 回看的「‹」「›」跨段（使用者 2026-12-17）：影片庫照錄影時間排，‹＝錄得比較早的上一段、›＝比較晚的下一段。鄰居照這一段記一次（每換一桿都 build，不每次讀整個影片庫） */
  ST.libNbr = async id => { if (ST.libNb && ST.libNb.id === id) return ST.libNb; const L = await LIB.list(), i = L.findIndex(m => m.id === id); const r = { id, next: i > 0 ? L[i - 1] : null, prev: i >= 0 && i < L.length - 1 ? L[i + 1] : null }; if (ST.libCur === id) ST.libNb = r; return r; };
  /* 換到相鄰的一段：和從清單點開一樣（libOpen，ST.libVia／libFrom 不動），往前往後都停在第 1 桿（使用者 2026-12-17 21:00）；中間淡淡寫「下一段 17:05」 */
  ST.libStep = async (m, d) => { ST.libStepping = true; dlog("回看換段", { d, n: m.n }); let ok = false; try { ok = await libOpen(m.id); } finally { ST.libStepping = false; }
    if (ok && ST.libCur === m.id) { const t = new Date(m.t), z = x => String(x).padStart(2, "0"); stage.querySelectorAll(".sw-segfl").forEach(e => e.remove()); const e = h("div", "sw-segfl", stage, `${d > 0 ? "下一段" : "上一段"} ${z(t.getHours())}:${z(t.getMinutes())}`); setTimeout(() => e.remove(), 1600); } return ok; };
  /* 返回＝回到上一層，從哪裡來就回哪裡（使用者 2026-12-16：所有的邏輯行為必須很一致）。ST.libFrom＝最外層（"cam" 相機／"home" 主畫面），ST.libVia＝回看是從哪裡打開的（"list" 瀏覽清單／"direct" 相機左下角的縮圖）。
     回看的「全部影片」是把回看換成清單（不是再疊一層），所以清單的返回回到最外層 */
  const libCamOn = () => !!(ST.camKeep && ST.camKeep.stream && ST.camKeep.stream.getVideoTracks().some(t => t.readyState === "live"));
  const libOrigin = () => { ST.libCur = null; root.querySelectorAll(".sw-lib,.sw-lmodal").forEach(e => e.remove()); if (ST.libFrom === "cam" && libCamOn()) camera(); else empty(); };
  const libBack = () => { if (ST.libVia === "list") libShow(); else libOrigin(); };
  ST.libBack = libBack; ST.libOrigin = libOrigin;
  /* 回看的「刪除這段影片」（使用者 2026-12-18：回看要能直接刪整段，不用再回暫存區）：先問一次（同一個 libDelAsk，還沒存到相簿的多一行提醒）；
     刪了之後換到下一段（‹ › 的順序：比較晚的那一段，沒有就比較早的那一段），一段都不剩就照「返回」回到從哪裡來；寫「刪了 1 段」。LIB.del 先標 dead，背景還在算的軌跡不會寫回 */
  const libToast = t => { root.querySelectorAll(".sw-ltoast").forEach(e => e.remove()); const e = h("div", "sw-ltoast", root, t); setTimeout(() => e.remove(), 3500); };
  ST.libDelSeg = async (id, stop) => { const m = await LIB.meta(id); if (!m) return; const nb = await ST.libNbr(id).catch(() => null);
    libDelAsk(root, m, async () => { stop(); ST.libNb = null; const to = nb && (nb.next || nb.prev); dlog("回看刪整段", { to: to ? (nb.next ? 1 : -1) : 0, via: ST.libVia || "" });
      if (to && !LIB.dead(to.id)) { const ok = await ST.libStep(to, nb.next ? 1 : -1); if (ok) return libToast("刪了 1 段"); }
      if (ST.libVia === "list") return libShow(null, "刪了 1 段"); libOrigin(); libToast("刪了 1 段"); }); };

  /* 瀏覽頁面。from＝"cam"（相機左下角進來，返回＝回相機，相機一直開著）或 "home"（主畫面進來）；從回看返回時不帶，照上次的 */
  const libShow = async (from, note) => { if (from) ST.libFrom = from; ST.libCur = null; ST.tok.x = true; ST.tok = { x: false }; try { halt(); } catch (e) {} ST.vids.forEach(v => { if (v.bg) v.bg.x = true; }); root.classList.remove("an");
    root.querySelectorAll(".sw-empty,.sw-lib,.sw-lmodal").forEach(e => e.remove()); stage.style.display = panel.style.display = sheet.style.display = "none"; root.querySelectorAll(".sw-nav").forEach(e => e.remove());
    const camOn = libCamOn;
    /* 上面只留標題和那一行容量，返回、選取放最下面一條（使用者 2026-12-17：上面的按鍵都是很高層次的，下面是細節，包含回上頁；拇指在下面）。平常「‹ 主畫面／相機」＋「選取」，選取時「取消選取」＋「刪除（N）」（「存到相簿（N）」2026-12-18 拿掉：一批要按一次，存很多段沒有用；存到相簿在回看的「存檔」→「原始影片」） */
    const box = h("div", "sw-lib", root), ltop = h("div", "sw-ltop", box), hd = h("div", "sw-lhd", ltop); h("b", "", hd, "暫存區");
    /* 標題正下面紅字寫 3 天的規則（使用者 2026-12-21：「還可錄約 N 小時」不重要，3 天會自動刪才要講清楚）。照 LIB.list 實際做的：存到相簿的（saved）過 libDays 天刪，還沒存的不自動刪 */ h("p", "sw-lrule", hd, `存到相簿的影片 ${LIB.days()} 天後自動刪除`);
    const info = h("p", "sw-linfo", ltop, "讀取中…"), grid = h("div", "sw-lgrid", box), bar = h("div", "sw-lbar", box), bk = h("button", "bksq sw-lback", bar); h("b", "", bk, "‹"); h("span", "", bk, "返回"); bk.setAttribute("aria-label", ST.libFrom === "cam" && camOn() ? "回相機" : "回主畫面"); const bSel = h("button", "sw-lsel", hd, "選取"), bDl = h("button", "sw-ldl", bar, "刪除"), bSv = h("button", "sw-lsv", bar, "存檔"); bk.type = bSel.type = bDl.type = bSv.type = "button"; bDl.hidden = bSv.hidden = true;
    bk.addEventListener("click", () => { box.remove(); libOrigin(); });
    let all = [], sel = null, sure = 0; const pick = new Set();
    const toast = t => { root.querySelectorAll(".sw-ltoast").forEach(e => e.remove()); if (!t) return; const e = h("div", "sw-ltoast", box, t); setTimeout(() => e.remove(), 3500); };
    /* 最下面那一條一直在：平常「‹ 返回」＋「選取」；選取時「取消選取」＋「刪除（N）」 */ const paintBar = () => { bk.hidden = false; bDl.hidden = !sel; bSel.textContent = sel ? "取消" : "選取"; bSel.disabled = !sel && !all.length; box.classList.toggle("sel", !!sel); bDl.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/></svg><span>${sure ? `確定刪除 ${pick.size} 段` : `刪除 ${pick.size}`}</span>`; bDl.classList.toggle("sure", !!sure); bDl.disabled = false; bDl.classList.toggle("none", !pick.size); bSv.hidden = !sel; bSv.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg><span>存檔 ${pick.size}</span>`; bSv.classList.toggle("none", !pick.size); grid.querySelectorAll(".sw-lcard").forEach(c => c.classList.toggle("on", pick.has(+c.dataset.id))); };
    const paint = () => { grid.replaceChildren(); let day = ""; const z = x => String(x).padStart(2, "0"), wk = "日一二三四五六";
      if (!all.length) h("p", "sw-lnone", grid, "還沒有影片。用「開相機錄」錄的每一段都會出現在這裡");
      all.forEach(m => { const d = new Date(m.t), dk = `${d.getMonth() + 1}/${d.getDate()}（${wk[d.getDay()]}）`; if (dk !== day) { day = dk; h("h3", "sw-lday", grid, dk); }
        const c = h("button", "sw-lcard" + (m.saved ? " saved" : ""), grid); c.type = "button"; c.dataset.id = m.id; if (m.thumb) { const im = h("img", "", c); im.src = m.thumb; im.alt = ""; } else h("i", "sw-lph", c);
        { const put = th => { if (!c.isConnected) return; const o = c.querySelector("img,.sw-lph"); const im = document.createElement("img"); im.src = th; im.alt = ""; o ? o.replaceWith(im) : c.prepend(im); }; if (!m.mem) (m.thumb ? LIB.isDark(m.thumb) : Promise.resolve(true)).then(bad => { if (bad && c.isConnected) LIB.rethumb(m, put); }); }
        h("span", "sw-lck", c); h("em", m.saved ? "ok" : "", c, m.mem ? "只在記憶體" : m.saved ? "已存" : "未存"); const t = h("span", "sw-ltx", c); if (m.note) h("i", "sw-lnt", t, m.note); h("b", "", t, `${z(d.getHours())}:${z(d.getMinutes())}`); h("small", "", t, (m.n == null ? "" : m.n + " 桿・") + fmt(Math.round(m.secs || 0)));
        /* 長按（0.5 秒；電腦按右鍵）＝這一段的選單：「存檔」（綠，再選全部 N 桿／原始影片）／「刪除這段影片」（紅框，照舊再問一次）／取消（使用者 2026-12-21）。手指移開 10 像素（捲動）、放開就不算；長按之後那一下點按不算點開 */
        let lpT = 0, lpXY = null, lpHit = 0; const lpOff = () => { clearTimeout(lpT); lpT = 0; }, lpGo = () => { lpOff(); if (sel || !box.isConnected || box.querySelector(".sw-lmodal")) return; lpHit = Date.now(); pressMenu(m); };
        c.addEventListener("pointerdown", e => { lpOff(); if (sel || (e.pointerType === "mouse" && e.button !== 0)) return; lpXY = [e.clientX, e.clientY]; lpT = setTimeout(lpGo, 500); }); c.addEventListener("pointermove", e => { if (lpT && lpXY && Math.hypot(e.clientX - lpXY[0], e.clientY - lpXY[1]) > 10) lpOff(); }); ["pointerup", "pointercancel", "pointerleave"].forEach(k => c.addEventListener(k, lpOff));
        c.addEventListener("contextmenu", e => { e.preventDefault(); lpGo(); });
        c.addEventListener("click", async () => { if (Date.now() - lpHit < 1200 || box.querySelector(".sw-lmodal")) return; if (sel) { pick.has(m.id) ? pick.delete(m.id) : pick.add(m.id); sure = 0; paintBar(); return; } c.classList.add("busy"); ST.libVia = "list"; const ok = await libOpen(m.id); if (!ok && box.isConnected) { c.classList.remove("busy"); toast("這段影片讀不到"); } }); });
      paintBar(); };
    const load = async () => { all = await LIB.list(); if (!box.isConnected) return;  const u = await LIB.usage(), sz = all.reduce((a, m) => a + (m.size || 0), 0), gb = b => (b >= 1073741824 ? (b / 1073741824).toFixed(1) + " GB" : Math.round(b / 1048576) + " MB"), left = u && u.quota ? Math.max(0, u.quota - u.used) : 0, mins = left ? Math.floor(left / (((SWING.CFG && SWING.CFG.camMbps) || 30) * 1e6 / 8 * 60)) : 0;
      /* 剩下的空間只在真的不夠（不到 10 分鐘）時才寫，平常不寫（使用者 2026-12-21：不重要） */ const low = !!left && mins < 10; info.textContent = (all.length ? `${all.length} 段・${gb(sz)}` : "") + (low ? `${all.length ? "・" : ""}空間只夠再錄約 ${mins} 分鐘` : ""); info.classList.toggle("warn", low); paint(); return all; };
    bSel.addEventListener("click", () => { sel = sel ? null : true; pick.clear(); sure = 0; paintBar(); });
    bDl.addEventListener("click", async () => { if (!pick.size) { toast("先點選要刪的影片"); return; } if (!sure) { sure = 1; paintBar(); setTimeout(() => { if (sure) { sure = 0; paintBar(); } }, 3500); return; } sure = 0; const n = pick.size; for (const id of pick) await LIB.del(id); pick.clear(); sel = null; toast(`刪了 ${n} 段`); load(); });
    /* 存檔（使用者 2026-12-21：暫存區要能存；一次存很多段不穩，一段一個檔、一段一段存，每一段跳一次分享選單可以接受）：先問「要存哪一種？」全部 N 桿（剪好的）／原始影片。
       每一段先讀進記憶體（和回看的存檔同一套 cutFile、toMem），讀好了才出現「存下一段」：iPhone 的分享要跟在點按後面，按下去直接交出去；上一段放掉才讀下一段。
       第一段先試著直接交（剛按完「要存哪一種？」），不准就也出現一顆鍵；大檔（saveBigMB 以上）先騰出記憶體、不直接交（save.js 的 diet，2026-12-21）。取消分享＝這一段沒存，照樣可以存下一段或停止。電腦一段一段直接下載。
       「全部 N 桿」照影片庫那個檔裡寫的揮桿（MIsw），不重掃；一桿都沒有的那一段改存原始影片 */
    const saveRun = async (L, raw) => { root.querySelectorAll(".sw-lmodal").forEach(e => e.remove()); const N = L.length, desk = !!(window.matchMedia && matchMedia("(hover: hover) and (pointer: fine)").matches), mo = h("div", "sw-lmodal sw-lsvp", box), c = h("div", "", mo), tt = h("b", "", c, "準備中…"), sm = h("small", "", c, ""), go = h("button", "sw-lok", c, ""), stp = h("button", "sw-lno", c, "停止"); go.type = stp.type = "button"; go.hidden = true;
      let i = 0, okN = 0, stop = false, cur = null, dt = null; const t0 = performance.now(); ST.crumb("暫存區存檔", N); dlog("暫存區存檔開始", { n: N, raw: !!raw, desk });
      const end = () => { if (stop) return; stop = true; cur = null; undiet(dt); dt = null; mo.remove(); sel = null; pick.clear(); sure = 0; paintBar(); dlog("暫存區存檔結束", { n: N, ok: okN, raw: !!raw, ms: Math.round(performance.now() - t0) }); load().then(() => toast(okN ? `存好了 ${okN} 段` : "沒有存")); };
      stp.addEventListener("click", end);
      const mark = m => { okN++; LIB.patch(m.id, { saved: Date.now() }); };
      const dl = f => { const a = document.createElement("a"), u = URL.createObjectURL(f); a.href = u; a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); };
      const share = async f => { try { if (navigator.canShare && navigator.canShare({ files: [f] })) { ST.crumb("交給分享"); await navigator.share({ files: [f] }); ST.crumb("完成"); return "ok"; } } catch (e) { const n = String(e && e.name || e); dlog("暫存區分享", n); return n === "AbortError" ? "cancel" : n === "NotAllowedError" ? "tap" : "fail"; } return "dl"; };
      const prep = async m => { freeMem(); const f = await LIB.file(m.id); if (!f) return { why: "讀不到" }; const V = { file: f, when: m.t, zoom: m.zoom || 1, aim: m.aim || null, tilt: m.tilt || null, name: m.name, fd: null, cnote: m.note || "" }; let its = [], rw = raw, alt = "";
        if (!raw) { try { let sh = m.sw; if (!sh) { const H = await headOf(f), I = H && SWING.mp4Info(H.head); sh = (I && I.shots) || []; } its = sh.filter(x => x.t0 != null && x.t1 != null && x.t1 > x.t0).map((x, k) => ({ n: x.n || k + 1, s: { t0: x.t0, t1: x.t1, keys: { addr: x.addr, top: x.top, hit: x.hit, fin: x.fin }, chip: !!x.chip, box: x.box || null } })); } catch (e) { its = []; } if (!its.length) { rw = true; alt = "沒有揮桿，存原始影片"; } }
        const C = await cutFile(V, its, rw); if (!C.file) return { why: C.why || "剪不了" }; if (stop) return {}; const d = await diet(C.file.size, "暫存區"); if (stop) { undiet(d); return {}; } if (d) dt = d; sm.textContent = `第 ${i + 1}／${N} 段・讀取中（${(C.file.size / 1048576).toFixed(0)} MB）…`; const file = await toMem(C.file); dlog("暫存區存一段", { i: i + 1, raw: rw, n: its.length, mb: Math.round(file.size / 1048576), note: (m.note || "").length }); return { file, alt, big: !!d }; };
      const after = (r, m) => { if (stop) return; if (r === "tap") return ask(m); if (r === "ok") mark(m); else if (r === "dl") { dl(cur.file); mark(m); } cur = null; i++; next(); };
      const ask = m => { tt.textContent = i ? `已存 ${okN}／${N}` : `準備好了`; sm.textContent = cur.alt ? `第 ${i + 1} 段${cur.alt}` : `第 ${i + 1} 段・${(cur.file.size / 1048576).toFixed(0)} MB`; go.textContent = i ? `存下一段（${i + 1}／${N}）` : `存第 1 段（1／${N}）`; go.hidden = false; go.disabled = false;
        go.onclick = async () => { if (!cur) return; go.disabled = true; const r = await share(cur.file); after(r, m); }; };
      const next = async () => { if (stop) return; go.hidden = true; if (i >= N) { tt.textContent = `存好了 ${okN}／${N} 段`; sm.textContent = desk ? "已下載到「下載」資料夾" : ""; stp.textContent = "關閉"; stp.classList.add("sw-lok"); stp.classList.remove("sw-lno"); return; }
        const m = L[i]; tt.textContent = i ? `已存 ${okN}／${N}` : "準備中…"; sm.textContent = `第 ${i + 1}／${N} 段…`; let P; try { P = await prep(m); } catch (e) { P = { why: String(e && e.message || e).slice(0, 60) }; } if (stop) return;
        if (!P.file) { dlog("暫存區存不了", { i: i + 1, why: P.why }); i++; return next(); } cur = P;
        if (desk) { dl(P.file); mark(m); cur = null; i++; tt.textContent = `已存 ${okN}／${N}`; await sleep(500); return next(); }
        if (i === 0 && !P.big) { const r = await share(P.file); return after(r, m); } ask(m); };
      next(); };
    /* 長按一段的選單：「存檔」先問同一個「要存哪一種？」（askKind），再走同一個 saveRun，大檔騰記憶體、手機上「存到手機」那一下都一樣；刪除走同一個 libDelAsk */
    const pressMenu = m => { root.querySelectorAll(".sw-lmodal").forEach(e => e.remove()); const d = new Date(m.t), z = x => String(x).padStart(2, "0"), mo = h("div", "sw-lmodal sw-lpress", box), c = h("div", "", mo);
      h("b", "", c, `${d.getMonth() + 1}/${d.getDate()} ${z(d.getHours())}:${z(d.getMinutes())}・${fmt(Math.round(m.secs || 0))}`); h("small", "", c, (m.n == null ? "" : m.n + " 桿・") + (m.mem ? "只在記憶體" : m.saved ? "已存到相簿" : "還沒存到相簿"));
      const sv = h("button", "sw-lok", c, "存檔"), dl = h("button", "sw-lred", c, "刪除這段影片"), no = h("button", "sw-lno", c, "取消"); sv.type = dl.type = no.type = "button"; dlog("暫存區長按", { saved: !!m.saved });
      sv.addEventListener("click", () => askKind([m])); dl.addEventListener("click", () => libDelAsk(box, m, () => { toast("刪了 1 段"); load(); })); no.addEventListener("click", () => mo.remove()); };
    /* 「要存哪一種？」全部 N 桿（剪好的）／原始影片／取消：選取→「存檔 N」和長按→「存檔」共用（使用者 2026-12-21：兩條路都要能選） */
    const askKind = L => { root.querySelectorAll(".sw-lmodal").forEach(e => e.remove()); dlog("暫存區要存哪一種", { n: L.length, sw: L.map(m => m.n == null ? -1 : m.n) });
      const mo = h("div", "sw-lmodal sw-lsvq", box), c = h("div", "", mo); h("b", "", c, "要存哪一種？"); if (L.length > 1) h("small", "", c, `${L.length} 段，一段一個檔，一段一段存`);
      const nOne = L.length === 1 ? L[0].n : null, hasSw = L.some(m => m.n !== 0), bA = hasSw ? h("button", "sw-lopt", c, nOne ? `全部 ${nOne} 桿（剪好的）` : "全部桿（剪好的）") : null, bR = h("button", "sw-lopt", c, "原始影片"), no = h("button", "sw-lno", c, "取消");
      [bA, bR, no].forEach(b => b && (b.type = "button")); if (bA) bA.addEventListener("click", () => saveRun(L, false)); bR.addEventListener("click", () => saveRun(L, true)); no.addEventListener("click", () => mo.remove()); };
    bSv.addEventListener("click", () => { if (!pick.size) { toast("先點選要存的影片"); return; } sure = 0; paintBar(); askKind(all.filter(m => pick.has(m.id)).sort((a, b) => a.t - b.t)); });
    await load(); if (!box.isConnected) return; LIB.persist(); if (note) toast(note); };
  ST.libShow = libShow;
