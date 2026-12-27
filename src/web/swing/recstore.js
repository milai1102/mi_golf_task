  /* ---- 錄影直接寫進檔案（2026-12-18，docs/2026-12/2026-12-18_錄影寫進檔案不佔記憶體.md）----
     原本錄影時每一塊（一秒）都留在記憶體裡、另外寫一份進 IndexedDB（錄影保險），停止時整段接成一個 Blob 再存進影片庫：
     Chrome 量到停止那一刻存 Blob 的那一邊是檔案大小的 2.9 倍，而且跟著錄影長度變大，iPhone 上網頁被系統關掉。
     手機原生的相機是一邊錄一邊寫進檔案，記憶體固定。這裡照做：每收到一塊就交給一個專用的 Worker，用 OPFS（網頁自己的檔案系統）的
     createSyncAccessHandle 接在同一個檔案的後面、flush，寫好就放掉記憶體裡那一塊。這個檔案就是錄影保險，也是影片庫存的原始錄影（不再多存一份）。
     停止時重排只讀小盒子，影片庫存「剪接頭＋這個檔的哪幾段」，影像一個位元組都不讀進 JS。
     裝置能不能用：只看有沒有這些功能，而且開相機時真的寫一小段、關掉、從主執行緒讀回來比對（CLAUDE.md：做了之後程式自己驗證），
     不過關就退回原本的做法（記憶體＋IndexedDB 的錄影保險）。選了哪一種寫在除錯紀錄「錄影寫進檔案」。
     createWritable 不當退路：有 OPFS 卻沒有 createSyncAccessHandle 的瀏覽器幾乎沒有，而且它寫到關掉才算數，網頁被關掉保險就沒了 ---- */
  /* ---- 錄影優先（2026-12-22，docs/2026-12/2026-12-22_錄影到一半跳掉.md）----
     錄影中、暫停中網頁只做四件事：相機、錄影、寫檔、邊錄邊算姿勢。其他的（救回上次的錄影、檢查有沒有打到球、算軌跡、縮圖、補縮圖、清檔）都排進 HUSH.job，一次只做一件：
     lv 1＝錄影中不做；lv 0＝相機開著就不做（要另外掃整段的）。按下錄影（begin）的時候正在做的那一件馬上停（tok.x、guard 會丟出來），記憶體放掉，錄完再從頭做那一件 */
  const HUSH = (() => { let lvl = 0, cur = null, seq = 0; const Q = [], stops = new Set(), cuts = new Set(); /* lvl：0 沒開相機、1 相機開著、2 錄影中 */ let still = 0; /* still：正在把影片錄成新檔（export.js），背景的一律等，不然搶運算會掉格（2026-12-22：v496 起剛錄完就合成，每桿 190 格掉到 40 格） */ const may = j => !still && (j.lv === 0 ? lvl === 0 : lvl < 2);
    const next = () => { if (cur) return; Q.sort((a, b) => a.pri - b.pri || b.id - a.id); const i = Q.findIndex(may); if (i < 0) return; const j = cur = Q.splice(i, 1)[0]; j.tok = { x: false }; j.run = (async () => { let r = null, er = null; const tok = j.tok; /* 一件卡住不能擋住後面的（存檔、回看都在排隊）：叫它停 8 秒還沒停、或做了 10 分鐘還沒好，就不等它了 */ let bye = null; const over = new Promise(res => { bye = res; }), t0 = Date.now(); let tx = 0; const iv = setInterval(() => { if (tok.x && !tx) tx = Date.now(); if ((tx && Date.now() - tx > 8000) || Date.now() - t0 > 600000) { dlog("背景工作卡住，跳過", { job: j.name, s: Math.round((Date.now() - t0) / 1000), cut: tok.x ? 1 : 0 }); bye("stuck"); } }, 500);
      try { r = await Promise.race([j.fn(tok), over]); if (r === "stuck") { r = null; er = new Error("卡住"); j.no = true; tok.x = true; } } catch (e) { er = e; } clearInterval(iv); cur = null; if (j.no) j.rej(er); else if (tok.x) { Q.push(j); } else if (er) j.rej(er); else j.res(r); setTimeout(next, 30); })(); };
    const cut = () => { if (cur && !may(cur)) { cur.tok.x = true; cuts.forEach(f => f()); cuts.clear(); } };
    return { lvl: () => lvl, rec: () => lvl === 2, busy: () => !!cur, left: () => Q.length + (cur ? 1 : 0), names: () => (cur ? ["*" + cur.name] : []).concat(Q.map(j => j.name)),
      level: v => { if (v === lvl) return; lvl = v; cut(); next(); },
      still: async on => { still = Math.max(0, still + (on ? 1 : -1)); if (!on) return next(); const nm = cur ? cur.name : "", t0 = performance.now(); cut(); while (cur && performance.now() - t0 < 3000) await new Promise(r => setTimeout(r, 20)); if (nm) dlog("讓存檔先", { job: nm, ms: Math.round(performance.now() - t0), still: cur ? 1 : 0 }); },
      /* pri 小的先做，同樣的新的先做；fn(tok) 可能會從頭再做一次 */ job: (name, lv, pri, fn) => new Promise((res, rej) => { Q.push({ name, lv, pri, fn, res, rej, id: ++seq, tok: { x: false } }); next(); }),
      /* 等很久的東西（影片元件載入…）：要讓路時馬上丟出來 */ guard: (p, tok) => new Promise((res, rej) => { if (tok && tok.x) return rej(new Error("讓錄影先")); const f = () => rej(new Error("讓錄影先")); if (tok) cuts.add(f); Promise.resolve(p).then(v => { cuts.delete(f); res(v); }, e => { cuts.delete(f); rej(e); }); }),
      onRec: f => { stops.add(f); },
      /* 按下錄影：背景的停下來、放掉記憶體，最多等 ms 毫秒（正在做的那一件收尾） */ begin: async ms => { const t0 = performance.now(), nm = cur ? cur.name : ""; HUSH.level(2); stops.forEach(f => { try { f(); } catch (e) {} }); while (cur && performance.now() - t0 < ms) await new Promise(r => setTimeout(r, 20)); if (nm) dlog("讓錄影先", { job: nm, ms: Math.round(performance.now() - t0), left: Q.length + (cur ? 1 : 0), still: cur ? 1 : 0 }); } }; })();
  ST.hush = HUSH;

  const RECF = (() => {
    let wk = null, seq = 0, probeP = null, mode = "", why = ""; const wait = new Map(), held = new Set();
    /* Worker 裡跑的程式：每個檔各有自己的 handle（2026-12-22：原本只有一個，救回上次的錄影、存檔寫磁碟時會把正在錄的那一個關掉，之後每一塊都寫不進去），照順序一個動作一個動作做，每一塊寫完就 flush、回報寫到哪裡。
       寫一塊失敗：重新打開同一個檔、切回上一塊寫好的地方再寫一次（iOS 的儲存程序被系統重開過，舊的 handle 就不能用了）；還是不行才算失敗 */
    const wsrc = () => { let dir = null, q = Promise.resolve(); const H = new Map();
      const root = async () => dir || (dir = await (await navigator.storage.getDirectory()).getDirectoryHandle("rec", { create: true }));
      const drop = async x => { try { await x.h.close(); } catch (e) {} };
      const get = async name => { const fh = await (await root()).getFileHandle(name, { create: true }); return { h: await fh.createSyncAccessHandle(), size: 0, dead: false }; };
      const put = async (h, u, at) => { let o = 0; while (o < u.length) { const k = await h.write(o ? u.subarray(o) : u, { at: at + o }); if (!(k > 0)) throw new Error("write " + k); o += k; } };
      const free = b => { try { if (b.transfer) b.transfer(0); } catch (e) {} };
      const ops = {
        open: async m => { const o = H.get(m.name); if (o) { await drop(o); H.delete(m.name); } const x = await get(m.name); H.set(m.name, x); x.size = await x.h.getSize(); if (m.trunc != null && m.trunc <= x.size) { await x.h.truncate(m.trunc); x.size = m.trunc; } else if (!m.keep) { await x.h.truncate(0); x.size = 0; } return { size: x.size }; },
        add: async m => { let x = H.get(m.name), re = 0; if (!x || x.dead) throw new Error("已經停寫"); const u = new Uint8Array(m.buf), at = x.size;
          try { try { if (self.__fail) self.__fail(m); await put(x.h, u, at); await x.h.flush(); } catch (e) { if (/Quota/i.test(e.name + e.message)) throw e; re = 1; await drop(x); dir = null; const y = await get(m.name); H.set(m.name, y); y.size = at; x = y; if ((await y.h.getSize()) < at) throw new Error("檔案變短了"); await y.h.truncate(at); if (self.__fail) self.__fail(m); await put(y.h, u, at); await y.h.flush(); }
            x.size = at + u.length; free(m.buf); return { size: x.size, sq: m.sq, re };
          } catch (e) { x.dead = true; x.size = at; try { await x.h.truncate(at); await x.h.flush(); } catch (e2) {} throw e; } },
        read: async m => { const x = H.get(m.name), b = new Uint8Array(Math.max(0, Math.min(m.n, x.size - m.a))); const k = b.length ? await x.h.read(b, { at: m.a }) : 0; return { buf: b.buffer, k, tr: [b.buffer] }; },
        close: async m => { const x = H.get(m.name); if (!x) return { size: 0 }; H.delete(m.name); try { await x.h.flush(); } catch (e) {} await drop(x); return { size: x.size }; },
        fail: async m => { let n = m.after; self.__fail = m.off ? null : z => { if (m.only && z.name.indexOf(m.only)) return; if (n-- > 0) return; if (m.once) self.__fail = null; const e = new Error(m.msg || "test"); e.name = m.err || "QuotaExceededError"; throw e; }; return {}; },
        probe: async m => { if (!self.FileSystemSyncAccessHandle && !(self.FileSystemFileHandle && FileSystemFileHandle.prototype.createSyncAccessHandle)) throw new Error("沒有 createSyncAccessHandle"); await ops.open({ name: m.name }); const h = H.get(m.name).h, u = new Uint8Array(m.n); for (let i = 0; i < u.length; i++) u[i] = (i * 31 + 7) & 255; await put(h, u, 0); await h.flush(); const b = new Uint8Array(4096); await h.read(b, { at: m.n - 4096 }); for (let i = 0; i < b.length; i++) if (b[i] !== u[m.n - 4096 + i]) throw new Error("讀回來不一樣"); return ops.close(m); }
      };
      onmessage = e => { const m = e.data; q = q.then(() => ops[m.op](m)).then(r => postMessage(Object.assign({ id: m.id }, r, { tr: undefined }), (r && r.tr) || []), err => postMessage({ id: m.id, err: String((err && (err.name + ": " + err.message)) || err).slice(0, 160) })); }; };
    const kill = e => { wait.forEach(p => p[1](e || new Error("worker"))); wait.clear(); try { wk && wk.terminate(); } catch (e2) {} wk = null; };
    const worker = () => { if (wk) return wk; const w = new Worker(URL.createObjectURL(new Blob(["(" + wsrc.toString() + ")();"], { type: "text/javascript" })));
      w.onmessage = e => { const p = wait.get(e.data.id); if (p) { wait.delete(e.data.id); e.data.err ? p[1](new Error(e.data.err)) : p[0](e.data); } };
      w.onerror = e => { dlog("錄影寫進檔案出錯", { worker: String((e && e.message) || e).slice(0, 120) }); if (wk === w) kill(); };
      return (wk = w); };
    /* 每一個動作都有時間上限（儲存空間沒有回應時不能一直等） */
    const call = (m, tr, ms) => MITMO(new Promise((res, rej) => { let w; try { w = worker(); } catch (e) { return rej(e); } m.id = ++seq; wait.set(m.id, [res, rej]); w.postMessage(m, tr || []); }), ms || 15000, "寫檔沒有回應").catch(e => { wait.delete(m.id); throw e; });
    const dirOf = async () => (await navigator.storage.getDirectory()).getDirectoryHandle("rec", { create: true });
    const file = async name => { try { const fh = await (await dirOf()).getFileHandle(name); return await fh.getFile(); } catch (e) { return null; } };
    const remove = async name => { if (!name || held.has(name)) return false; try { await (await dirOf()).removeEntry(name); MIREC.ungone(name); return true; } catch (e) { if (e && e.name === "NotFoundError") { MIREC.ungone(name); return true; } if (/^(rec|alb)_/.test(name)) MIREC.gone(name); return false; } };
    /* 這台裝置能不能用：有 OPFS、Worker，Worker 裡寫 256 KB、flush、關掉，主執行緒用 getFile 讀回來逐位元組比對，再刪掉。過關就記住；不過關的下一次要用時再試（一時的問題不能讓這一次打開都留在記憶體） */
    const probe = () => probeP || (probeP = (async () => { const t0 = performance.now(), name = "probe_" + Date.now() + ".bin", n = 262144;
      try { if (SWING.CFG && SWING.CFG.recFile === false) throw new Error("swing_cfg.recFile 關掉"); if (!(navigator.storage && navigator.storage.getDirectory)) throw new Error("沒有 OPFS"); if (!window.Worker) throw new Error("沒有 Worker");
        await call({ op: "probe", name, n }, null, 6000); const f = await MITMO(file(name), 3000); if (!f || f.size !== n) throw new Error("讀回來大小不對 " + (f && f.size)); const b = new Uint8Array(await f.slice(0, n).arrayBuffer()); for (let i = 0; i < n; i += 97) if (b[i] !== ((i * 31 + 7) & 255)) throw new Error("讀回來內容不一樣"); await remove(name); mode = "opfs"; why = "";
      } catch (e) { mode = "mem"; why = String((e && e.message) || e).slice(0, 100); probeP = null; if (!held.size) kill(e); remove(name); }
      dlog("錄影寫進檔案", { mode, why, ms: Math.round(performance.now() - t0) }); return mode; })());
    const list = async () => { const o = []; if (!(navigator.storage && navigator.storage.getDirectory)) return o; const d = await dirOf(); for await (const [name, fh] of d.entries()) { if (fh.kind !== "file") continue; try { const f = await fh.getFile(); o.push({ name, size: f.size, at: f.lastModified }); } catch (e) { o.push({ name, size: 0, at: Date.now() }); } } return o; };
    /* 清檔（2026-12-22 改）：錄影的檔（rec_ 開頭）只有「使用者刪掉、當時刪不掉」的（MIREC.gone）才清，沒有人指到的是還沒救回來的錄影，由 recPend 放回暫存區，絕對不能自動刪；
       存檔暫時寫的檔（swing_…、probe_…、chk_…）5 分鐘沒動就清（now：馬上清），正在用的（held）不碰 */
    const gc = async (now, refs) => { if (HUSH.rec()) return 0; try { let n = 0, b = 0; for (const f of await MITMO(list(), 5000)) { if (held.has(f.name) || (refs && refs.has(f.name)) || (/^rec_/.test(f.name) ? !MIREC.isGone(f.name) : /^alb_/.test(f.name) ? /* 從相簿加進來的：影片庫還指著就留，沒人指到（加到一半網頁被關掉）5 分鐘後清 */ !MIREC.isGone(f.name) && !(refs && !refs.has(f.name) && Date.now() - f.at > 300000) : !now && Date.now() - f.at < 300000)) continue; if (await remove(f.name)) { n++; b += f.size; } } if (n) dlog("錄影檔清掉", { n, mb: Math.round(b / 1048576) }); return n; } catch (e) { return 0; } };
    /* 存好的暫時檔過一下就刪（ms），錄影中不刪、錄完再刪 */ const later = (name, ms) => { if (name) setTimeout(() => { if (HUSH.rec()) return later(name, 20000); remove(name); }, ms); };
    /* 開相機、每一段開始錄之前都真的寫一次（2026-12-22：網頁程式沒關、儲存空間卻壞掉的時候，重新載入也沒有用）：不行就換一個新的 Worker 再試。able＝這個瀏覽器本來就有這個功能（沒有的走記憶體、短的） */
    const able = () => !(SWING.CFG && SWING.CFG.recFile === false) && !!(navigator.storage && navigator.storage.getDirectory && window.Worker) && !/沒有 createSyncAccessHandle/.test(why);
    const check = async () => { for (let k = 0; k < 2; k++) { probeP = null; if ((await probe()) === "opfs") return true; if (!able()) return false; if (!held.size) kill(); } return false; };
    return { probe, check, able, bye: () => { kill(new Error("離開這一頁了")); probeP = null; }, mode: () => mode, why: () => why, call, file, remove, gc, later, list, hold: n => held.add(n), free: n => held.delete(n), held: n => held.has(n),
      /* 錄影保險救回來時：切掉最後一塊寫到一半的，再交給影片庫 */
      trunc: async (name, size) => { try { await call({ op: "open", name, trunc: size, keep: true }); await call({ op: "close", name }); } catch (e) { dlog("錄影寫進檔案出錯", { trunc: String((e && e.message) || e).slice(0, 80) }); } return file(name); } };
  })();

  /* ---- 錄影的保險（2026-12-08；2026-12-18 改成每一段一筆）：網頁被滑掉、手機休眠、分頁被系統回收，下次打開還找得回來（recPend、recKeep）。
     三個地方都記：IndexedDB mi-swing-rec（一段一筆 "f"＋開始時間）、localStorage 的帳本 MIREC（IndexedDB 壞掉也在）、檔案本身（rec_<開始時間>，兩邊都沒記到也找得到）。放進影片庫之後才清這一段的，檔案留給影片庫用。
     不能寫檔時的退路：每一塊寫進 IndexedDB 的 chunks（key＝開始時間×1000＋第幾塊，一段一段分開；以前的只有一段 "cur"）。存不進去不能影響錄影：全部包起來 ---- */
  const REC = (() => { const D = MIDB("mi-swing-rec", d => { if (!d.objectStoreNames.contains("chunks")) d.createObjectStore("chunks", { autoIncrement: true }); if (!d.objectStoreNames.contains("meta")) d.createObjectStore("meta"); });
    const safe = pr => pr.catch(e => { console.warn("錄影保險", (e && e.message) || e); return null; }), keyOf = m => m.key || ((m.opfs ? "f" : "m") + m.t), rng = m => (keyOf(m) === "cur" ? IDBKeyRange.upperBound(1e15) : IDBKeyRange.bound(m.t * 1000, m.t * 1000 + 999));
    const read = () => D.tx(["meta"], "readonly", (t, out) => { const s = t.objectStore("meta"), g = s.getAll(), k = s.getAllKeys(); g.onsuccess = () => { k.onsuccess = () => out((g.result || []).map((v, i) => Object.assign({}, v, { key: k.result[i] }))); }; });
    return {
      begin: meta => { MIREC.begin({ t: meta.t, f: meta.opfs || null, nm: meta.name, ty: meta.type, lo: meta.loc || undefined, z: meta.zoom, fps: meta.fps, sz: 0, s: 0, k: "開始" }); return safe(D.tx(["meta"], "readwrite", t => { t.objectStore("meta").put(Object.assign({ n: 0, size: 0, done: false }, meta), keyOf(meta)); })); },
      add: (m, k, blob) => safe(D.tx(["chunks", "meta"], "readwrite", t => { t.objectStore("chunks").put(blob, m.t * 1000 + k); const s = t.objectStore("meta"), g = s.get(keyOf(m)); g.onsuccess = () => { const v = g.result; if (v) { v.n = k; v.size += blob.size; s.put(v, keyOf(m)); } }; })),
      size: (m, size, n) => safe(D.tx(["meta"], "readwrite", t => { const s = t.objectStore("meta"), k = keyOf(m), g = s.get(k); g.onsuccess = () => { const v = g.result; if (v) { v.size = size; v.n = n; s.put(v, k); } }; }, { once: 1, ms: 4000 })),
      end: m => safe(D.tx(["meta"], "readwrite", t => { const s = t.objectStore("meta"), k = keyOf(m), g = s.get(k); g.onsuccess = () => { const v = g.result; if (v) { v.done = true; s.put(v, k); } }; })),
      /* 清一段：已經在影片庫、或使用者按「丟掉」的才清；只清紀錄，檔案不刪 */
      clear: m => { if (!m || !m.t) return Promise.resolve(); MIREC.drop(m.t); return safe(D.tx(["chunks", "meta"], "readwrite", t => { t.objectStore("meta").delete(keyOf(m)); if (!m.opfs) t.objectStore("chunks").delete(rng(m)); })); },
      /* 真的寫一筆、讀回來、刪掉（MIDB 斷線會自己重開一次） */ check: () => D.tx(["meta"], "readwrite", (t, out) => { const s = t.objectStore("meta"); s.put({ t: 0 }, "chk"); const g = s.get("chk"); g.onsuccess = () => { out(!!g.result); s.delete("chk"); }; }, { ms: 2500 }), err: () => D.err(),
      pending: () => recPend().then(a => (a && a[0]) || null),
      all: () => safe(read()).then(a => a || []), read,
      load: m => safe((async () => { if (m.opfs) { const f0 = await RECF.file(m.opfs); if (!f0) return null; let end = f0.size; if (/\.(mp4|mov)$/.test(m.opfs)) { const T = await topOf(f0); let k = T.length - 1; while (k > 0 && T[k].t !== "mdat") k--; if (k > 0 && T[k].t === "mdat") end = T[k].e; } else if (m.size > 0 && m.size < f0.size) end = m.size;
          const f = end < f0.size ? await RECF.trunc(m.opfs, end) : f0; return f ? new File([f], m.name, { type: m.type, lastModified: m.t || Date.now() }) : null; }
        return D.tx(["chunks"], "readonly", (t, out) => { const a = t.objectStore("chunks").getAll(rng(m)); a.onsuccess = () => out(a.result.length ? new File([new Blob(a.result, { type: m.type })], m.name, { type: m.type, lastModified: m.t || Date.now() }) : null); }); })()) }; })();

  /* 還沒放進暫存區的錄影，舊的先：錄影保險＋帳本＋沒有人指到的錄影檔，扣掉影片庫有的、正在錄正在存的、使用者刪掉的。
     影片庫讀不到就回 null（不知道哪些已經放好了，什麼都不做，更不能清檔） */
  const recPend = async () => { let ids; try { ids = await LIB.ids(); } catch (e) { dlog("上次的錄影先不動", { why: String(e && e.message || e).slice(0, 80) }); return null; }
    const M = new Map(), files = new Map((await RECF.list().catch(() => [])).map(f => [f.name, f])), nm = t => { const d = new Date(t), z = n => String(n).padStart(2, "0"); return `camera_${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}_${z(d.getHours())}${z(d.getMinutes())}`; };
    for (const f of files.values()) { const q = /^rec_(\d+)\.(\w+)$/.exec(f.name); if (q) M.set(+q[1], { t: +q[1], opfs: f.name, size: 0, name: nm(+q[1]) + "." + q[2], type: q[2] === "mov" ? "video/quicktime" : "video/" + q[2] }); }
    for (const x of MIREC.all()) M.set(x.t, Object.assign(M.get(x.t) || {}, { t: x.t, name: x.nm, type: x.ty, loc: x.lo || null, zoom: x.z, fps: x.fps, size: x.sz || 0 }, x.f ? { opfs: x.f } : {})); for (const v of await REC.all()) M.set(v.t, Object.assign(M.get(v.t) || {}, v));
    const out = []; for (const m of M.values()) { if (!m.t || (m.opfs && RECF.held(m.opfs))) continue; if (ids.has(m.t)) { REC.clear(m); continue; } if (LIB.inMem(m.t)) continue; if (m.opfs) { const f = files.get(m.opfs), g = MIREC.isGone(m.opfs); if (!f || g || f.size < 20000) { REC.clear(m); if (f) { MIREC.gone(m.opfs); RECF.remove(m.opfs); } continue; } m.size = f.size; } else if (!(m.n > 0 && m.size > 20000)) { REC.clear(m); continue; } out.push(m); }
    return out.sort((a, b) => a.t - b.t); };

  /* 空間：還剩多少、夠錄幾秒。不夠錄滿一段時先清暫時檔，再從最舊的、已經存到相簿的開始刪（還沒存的不自動刪） */
  const recSpace = async clean => { const bps = CAM.bps / 8 * 1.05, free = async () => { try { const e = await MITMO(navigator.storage.estimate(), 2500); return e && e.quota ? Math.max(0, e.quota - (e.usage || 0)) : null; } catch (e) { return null; } }, need = CAM.max * bps + 64 * 1048576; let f = await free(), del = 0; if (f == null) return { secs: null, del };
    if (f < need && clean) { await RECF.gc(true); f = await free(); if (f != null && f < need) { const a = (await LIB.list()).filter(m => m.saved && !m.mem && m.id !== ST.libCur).sort((x, y) => x.t - y.t); for (const m of a) { if (f >= need || HUSH.rec()) break; if (await LIB.badSave(m)) continue; /* 舊版標錯「已存」的不刪 */ await LIB.del(m.id); del++; f += m.raw || m.size || 0; } if (del) f = await free(); } dlog("空間不夠", { free: Math.round((f || 0) / 1048576), del }); }
    return { secs: f >= need ? null : Math.max(0, Math.floor((f - 32 * 1048576) / bps)), del }; };

  /* ---- 一段錄影（camera.js 開始錄的時候開一個）：add 收每一塊、read 給錄影中先算軌跡讀某幾個位元組、end 停止時交出整段的檔。
     OPFS：每一塊交給 Worker 寫進檔案，寫好（flush）才放掉。寫不進去（空間滿了…）就叫 onFail：錄影馬上停、告訴使用者，已經寫好的照常放進暫存區；不能再默默留在記憶體一直錄（30 Mbps 一分鐘 225 MB，網頁會被系統關掉）。
     不能寫檔（沒有 OPFS、這一次打不開）：留在記憶體＋IndexedDB 的保險，最長只錄 swing_cfg.memMaxSec 秒（預設 30，約 110 MB） ---- */
  const recSession = async (meta, o) => { o = o || {}; const md = await within(RECF.probe(), 4000).catch(() => "mem"), name = "rec_" + meta.t + "." + (/mp4/.test(meta.type) ? "mp4" : /quicktime/.test(meta.type) ? "mov" : "webm"), clock = o.clock || (() => 0);
    let opfs = md === "opfs", n = 0, size = 0, sq = 0, done = 0, bad = "", okSec = 0, beat = 0, nRe = 0, chain = Promise.resolve(); const pend = new Map(), t0 = performance.now(), mem = [];
    if (opfs) { RECF.hold(name); try { await RECF.call({ op: "open", name }, null, 4000); } catch (e) { opfs = false; bad = String((e && e.message) || e).slice(0, 80); RECF.free(name); } }
    const m = Object.assign({}, meta, opfs ? { opfs: name } : {}); REC.begin(m); dlog("錄影寫進檔案", { start: 1, mode: opfs ? "opfs" : "mem", why: bad || (opfs ? "" : RECF.why()) });
    const fail = (e, k) => { if (bad) return; bad = String((e && e.message) || e).slice(0, 80); dlog("錄影寫進檔案出錯", { at: k, size, why: bad }); if (o.onFail && k !== "close") try { o.onFail(/Quota|space|空間/i.test(bad)); } catch (e2) {} };
    /* 帳本：3 秒記一次（同步寫 localStorage），暫停、停止也記 */ const mark = (k, now) => { const t = performance.now(); if (!now && t - beat < 3000) return; beat = t; MIREC.step(m.t, Object.assign({ sz: size, s: +clock().toFixed(1), n: done }, k ? { k } : {})); };
    return {
      opfs: () => opfs && !bad, bad: () => bad, max: () => (opfs ? 0 : +SWING.CFG.memMaxSec > 0 ? +SWING.CFG.memMaxSec : 30), name, mark, okSec: () => okSec,
      n: () => n + mem.length,
      /* ab：這一塊的內容（live.js 數格數已經讀過一次的同一份，不再讀第二次）；沒有就自己讀 */
      add: (blob, ab0) => { const sec = clock(); if (!opfs) { mem.push(blob); size += blob.size; done++; REC.add(m, mem.length, blob); mark("錄影中"); return; } if (bad) return; const k = ++sq; pend.set(k, blob); n++;
        chain = chain.then(async () => { if (bad) return; const ab = ab0 ? await ab0 : await blob.arrayBuffer(); if (bad) return; const r = await RECF.call({ op: "add", name, buf: ab, sq: k }, [ab]); pend.delete(k); size = r.size; done++; okSec = sec; if (r.re && nRe++ < 5) dlog("錄影寫進檔案出錯", { at: k, why: "重開檔案再寫，好了" }); REC.size(m, size, done); mark("錄影中"); }).catch(e => fail(e, k)); },
      read: async (a, b) => { if (!opfs) return new Blob(mem).slice(a, b); if (bad) throw new Error("寫檔失敗"); const p = chain.then(() => RECF.call({ op: "read", name, a, n: b - a })); chain = p.then(() => {}, () => {}); const r = await p; if (r.buf.byteLength !== b - a) throw new Error("讀到的不夠 " + r.buf.byteLength + "/" + (b - a)); return new Blob([r.buf]); },
      /* 停止：等每一塊都寫好、關掉，交出整段的檔（磁碟上那一份，不讀進記憶體）＋OPFS 的檔名。寫失敗的那一塊以後的不要了（最多最後兩三秒），檔案切在最後一塊完整的地方；lost＝少了幾塊 */
      end: async type => { mark("停止", 1); if (!opfs) { const b = new Blob(mem, { type }); mem.length = 0; REC.end(m); return { file: b, opfs: null, size: b.size, lost: 0 }; }
        await chain; let r = null; try { r = await RECF.call({ op: "close", name }); } catch (e) { fail(e, "close"); }
        const lost = pend.size; pend.clear(); let f = await RECF.file(name); if (f && f.size > size) f = (await RECF.trunc(name, size)) || f.slice(0, size);
        dlog("錄影寫進檔案", { end: 1, chunks: n, mb: +((f ? f.size : 0) / 1048576).toFixed(1), left: lost, ok: !!f && !lost && !bad, ms: Math.round(performance.now() - t0) }); REC.end(m); mark("寫好了", 1);
        return { file: f || new Blob([], { type }), opfs: f ? name : null, size: f ? f.size : 0, lost, sec: lost ? okSec : 0 }; },
      meta: m,
      /* 太短、不要的：整個丟掉 */
      discard: async () => { mem.length = 0; if (opfs) { MIREC.gone(name); try { await RECF.call({ op: "close", name }); } catch (e) {} RECF.free(name); await RECF.remove(name); } REC.clear(m); },
      release: () => RECF.free(name) }; };
  MIBYE.on(() => { RECF.bye(); });
  ST.recf = RECF; ST.recPend = recPend; ST.recSpace = recSpace;
