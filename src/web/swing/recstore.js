  /* ---- 錄影直接寫進檔案（2026-12-18，docs/2026-12/2026-12-18_錄影寫進檔案不佔記憶體.md）----
     原本錄影時每一塊（一秒）都留在記憶體裡、另外寫一份進 IndexedDB（錄影保險），停止時整段接成一個 Blob 再存進影片庫：
     Chrome 量到停止那一刻存 Blob 的那一邊是檔案大小的 2.9 倍，而且跟著錄影長度變大，iPhone 上網頁被系統關掉。
     手機原生的相機是一邊錄一邊寫進檔案，記憶體固定。這裡照做：每收到一塊就交給一個專用的 Worker，用 OPFS（網頁自己的檔案系統）的
     createSyncAccessHandle 接在同一個檔案的後面、flush，寫好就放掉記憶體裡那一塊。這個檔案就是錄影保險，也是影片庫存的原始錄影（不再多存一份）。
     停止時重排只讀小盒子，影片庫存「剪接頭＋這個檔的哪幾段」，影像一個位元組都不讀進 JS。
     裝置能不能用：只看有沒有這些功能，而且開相機時真的寫一小段、關掉、從主執行緒讀回來比對（CLAUDE.md：做了之後程式自己驗證），
     不過關就退回原本的做法（記憶體＋IndexedDB 的錄影保險）。選了哪一種寫在除錯紀錄「錄影寫進檔案」。
     createWritable 不當退路：有 OPFS 卻沒有 createSyncAccessHandle 的瀏覽器幾乎沒有，而且它寫到關掉才算數，網頁被關掉保險就沒了 ---- */
  const RECF = (() => {
    let wk = null, seq = 0, probeP = null, mode = "", why = ""; const wait = new Map(), held = new Set();
    /* Worker 裡跑的程式：一次一個動作照順序做（open → add… → close），每一塊寫完就 flush、回報寫到哪裡 */
    const wsrc = () => { let dir = null, h = null, size = 0, dead = false, q = Promise.resolve();
      const root = async () => dir || (dir = await (await navigator.storage.getDirectory()).getDirectoryHandle("rec", { create: true }));
      const put = async (u, at) => { let o = 0; while (o < u.length) { const k = await h.write(o ? u.subarray(o) : u, { at: at + o }); if (!(k > 0)) throw new Error("write " + k); o += k; } };
      const ops = {
        open: async m => { if (h) { try { await h.flush(); await h.close(); } catch (e) {} h = null; } const fh = await (await root()).getFileHandle(m.name, { create: true }); h = await fh.createSyncAccessHandle(); dead = false; size = await h.getSize(); if (m.trunc != null && m.trunc <= size) { await h.truncate(m.trunc); size = m.trunc; } else if (!m.keep) { await h.truncate(0); size = 0; } return { size }; },
        add: async m => { if (dead || !h) throw new Error("已經停寫"); try { const u = new Uint8Array(m.buf); await put(u, size); await h.flush(); size += u.length; return { size, sq: m.sq }; } catch (e) { dead = true; try { await h.truncate(size); } catch (e2) {} throw e; } },
        read: async m => { const b = new Uint8Array(Math.max(0, Math.min(m.n, size - m.a))); const k = b.length ? await h.read(b, { at: m.a }) : 0; return { buf: b.buffer, k, tr: [b.buffer] }; },
        close: async () => { if (h) { await h.flush(); await h.close(); h = null; } return { size }; },
        probe: async m => { if (!self.FileSystemSyncAccessHandle && !(self.FileSystemFileHandle && FileSystemFileHandle.prototype.createSyncAccessHandle)) throw new Error("沒有 createSyncAccessHandle"); await ops.open({ name: m.name }); const u = new Uint8Array(m.n); for (let i = 0; i < u.length; i++) u[i] = (i * 31 + 7) & 255; await put(u, 0); await h.flush(); const b = new Uint8Array(4096); await h.read(b, { at: m.n - 4096 }); for (let i = 0; i < b.length; i++) if (b[i] !== u[m.n - 4096 + i]) throw new Error("讀回來不一樣"); return ops.close(); }
      };
      onmessage = e => { const m = e.data; q = q.then(() => ops[m.op](m)).then(r => postMessage(Object.assign({ id: m.id }, r), (r && r.tr) || []), err => postMessage({ id: m.id, err: String((err && (err.name + ": " + err.message)) || err).slice(0, 160) })); }; };
    const worker = () => { if (wk) return wk; const w = new Worker(URL.createObjectURL(new Blob(["(" + wsrc.toString() + ")();"], { type: "text/javascript" })));
      w.onmessage = e => { const p = wait.get(e.data.id); if (p) { wait.delete(e.data.id); e.data.err ? p[1](new Error(e.data.err)) : p[0](e.data); } };
      w.onerror = e => { dlog("錄影寫進檔案出錯", { worker: String((e && e.message) || e).slice(0, 120) }); wait.forEach(p => p[1](new Error("worker"))); wait.clear(); try { w.terminate(); } catch (e2) {} wk = null; };
      return (wk = w); };
    const call = (m, tr) => new Promise((res, rej) => { let w; try { w = worker(); } catch (e) { return rej(e); } m.id = ++seq; wait.set(m.id, [res, rej]); w.postMessage(m, tr || []); });
    const dirOf = async () => (await navigator.storage.getDirectory()).getDirectoryHandle("rec", { create: true });
    const file = async name => { try { const fh = await (await dirOf()).getFileHandle(name); return await fh.getFile(); } catch (e) { return null; } };
    const remove = async name => { if (!name || held.has(name)) return false; try { await (await dirOf()).removeEntry(name); return true; } catch (e) { return false; } };
    /* 這台裝置能不能用：有 OPFS、Worker，Worker 裡寫 256 KB、flush、關掉，主執行緒用 getFile 讀回來逐位元組比對，再刪掉。結果記住（一次打開網頁只測一次） */
    const probe = () => probeP || (probeP = (async () => { const t0 = performance.now(), name = "probe_" + Date.now() + ".bin", n = 262144;
      try { if (SWING.CFG && SWING.CFG.recFile === false) throw new Error("swing_cfg.recFile 關掉"); if (!(navigator.storage && navigator.storage.getDirectory)) throw new Error("沒有 OPFS"); if (!window.Worker) throw new Error("沒有 Worker");
        await within(call({ op: "probe", name, n }), 6000); const f = await file(name); if (!f || f.size !== n) throw new Error("讀回來大小不對 " + (f && f.size)); const b = new Uint8Array(await f.slice(0, n).arrayBuffer()); for (let i = 0; i < n; i += 97) if (b[i] !== ((i * 31 + 7) & 255)) throw new Error("讀回來內容不一樣"); await remove(name); mode = "opfs"; why = "";
      } catch (e) { mode = "mem"; why = String((e && e.message) || e).slice(0, 100); try { if (wk) wk.terminate(); } catch (e2) {} wk = null; remove(name); }
      dlog("錄影寫進檔案", { mode, why, ms: Math.round(performance.now() - t0) }); return mode; })());
    /* 清掉沒有人用的檔：影片庫、錄影保險都沒有指到、這次打開網頁沒在用（held）、而且 5 分鐘內沒動過的（另一個分頁剛錄的、正在存的都不會碰到） */
    const gc = async keep => { try { if (!(navigator.storage && navigator.storage.getDirectory)) return 0; const d = await dirOf(); let n = 0, mb = 0; for await (const [name, fh] of d.entries()) { if (keep.has(name) || held.has(name) || fh.kind !== "file" || /^rec_/.test(name)) continue; /* 2026-12-22：錄影本身（rec_…）絕不自動清——IndexedDB 一時讀不到時，「沒有人指到」會把還沒存的錄影全刪掉 */ let f = null; try { f = await fh.getFile(); } catch (e) { continue; } if (Date.now() - f.lastModified < 300000) continue; mb += f.size; if (await remove(name)) n++; } if (n) dlog("錄影檔清掉", { n, mb: Math.round(mb / 1048576) }); return n; } catch (e) { return 0; } };
    return { probe, mode: () => mode, why: () => why, call, file, remove, gc, hold: n => held.add(n), free: n => held.delete(n), held: n => held.has(n),
      /* 錄影保險救回來時：切掉最後一塊寫到一半的（照保險記的、已經 flush 好的大小），再交給影片庫 */
      trunc: async (name, size) => { try { await call({ op: "open", name, trunc: size, keep: true }); await call({ op: "close" }); } catch (e) { dlog("錄影寫進檔案出錯", { trunc: String((e && e.message) || e).slice(0, 80) }); } return file(name); } };
  })();

  /* ---- 錄影的保險（2026-12-08；2026-12-18 改成每一段一筆）：網頁被滑掉、手機休眠、分頁被系統回收，下次打開還找得回來，主畫面一打開就自己放進影片庫（camera.js 的 recFix）。
     OPFS 那一種：錄影本身已經在檔案裡，這裡只記「哪一個檔、flush 到哪裡、鏡頭倍率、格數」（IndexedDB mi-swing-rec 的 meta，一段一筆 "f"＋開始時間），
     下一段開始錄不會動到上一段（上一段可能還在存進影片庫）。放進影片庫之後只清這一筆，檔案留給影片庫用。
     退回原本那一種：每一塊另外寫進 chunks（只有一段，"cur"）。存不進去（無痕模式、空間不夠）不能影響錄影：全部包起來，失敗就當作沒有這個保險 ---- */
  const REC = (() => { let dbp = null; const db = () => dbp || (dbp = new Promise((res, rej) => { try { const q = indexedDB.open("mi-swing-rec", 1); q.onupgradeneeded = () => { const d = q.result; if (!d.objectStoreNames.contains("chunks")) d.createObjectStore("chunks", { autoIncrement: true }); if (!d.objectStoreNames.contains("meta")) d.createObjectStore("meta"); }; q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); } catch (e) { rej(e); } }).catch(e => { dbp = null; throw e; }));
    const tx = (names, mode, fn) => db().then(d => new Promise((res, rej) => { const t = d.transaction(names, mode); let out; t.oncomplete = () => res(out); t.onerror = t.onabort = () => rej(t.error); fn(t, v => (out = v)); }));
    const safe = pr => pr.catch(e => { console.warn("錄影保險", (e && e.message) || e); return null; });
    const keyOf = m => (m && m.opfs ? "f" + m.t : "cur");
    const all = () => safe(tx(["meta"], "readonly", (t, out) => { const s = t.objectStore("meta"), g = s.getAll(), k = s.getAllKeys(); g.onsuccess = () => { k.onsuccess = () => out((g.result || []).map((v, i) => Object.assign({}, v, { key: k.result[i] }))); }; })).then(a => a || []);
    return {
      begin: meta => safe(tx(["chunks", "meta"], "readwrite", t => { if (!meta.opfs) { t.objectStore("chunks").clear(); } t.objectStore("meta").put(Object.assign({ n: 0, size: 0, done: false }, meta), keyOf(meta)); })),
      add: blob => safe(tx(["chunks", "meta"], "readwrite", t => { t.objectStore("chunks").add(blob); const m = t.objectStore("meta"), g = m.get("cur"); g.onsuccess = () => { const v = g.result; if (v) { v.n++; v.size += blob.size; m.put(v, "cur"); } }; })),
      /* OPFS 那一種：寫好一塊、flush 之後記下大小 */
      size: (m, size, n) => safe(tx(["meta"], "readwrite", t => { const s = t.objectStore("meta"), k = keyOf(m), g = s.get(k); g.onsuccess = () => { const v = g.result; if (v) { v.size = size; v.n = n; s.put(v, k); } }; })),
      end: m => safe(tx(["meta"], "readwrite", t => { const s = t.objectStore("meta"), k = keyOf(m || {}), g = s.get(k); g.onsuccess = () => { const v = g.result; if (v) { v.done = true; s.put(v, k); } }; })),
      /* 清一段（m）或全部（不帶）：只清紀錄，檔案不刪（影片庫在用；沒人用的由 RECF.gc 清）。正在錄、正在存的那幾段（RECF.held）不清 */
      clear: m => safe((async () => { const a = m ? [Object.assign({}, m, { key: m.key || keyOf(m) })] : await all(); await tx(["chunks", "meta"], "readwrite", t => { for (const v of a) { if (v.opfs && RECF.held(v.opfs) && !m) continue; t.objectStore("meta").delete(v.key); if (v.key === "cur") t.objectStore("chunks").clear(); } }); })()),
      all,
      /* 上次沒放進影片庫的（最舊的那一段先）；正在錄、正在存的不算 */
      pending: () => all().then(a => a.filter(v => v.n > 0 && v.size > 20000 && !(v.opfs && RECF.held(v.opfs))).sort((x, y) => (x.t || 0) - (y.t || 0))[0] || null),
      load: m => safe((async () => { if (m && m.opfs) { const f0 = await RECF.file(m.opfs); if (!f0) return null; const f = f0.size > m.size && m.size > 0 ? await RECF.trunc(m.opfs, m.size) : f0; return f ? new File([f], m.name, { type: m.type, lastModified: m.t || Date.now() }) : null; }
        return tx(["chunks", "meta"], "readonly", (t, out) => { const a = t.objectStore("chunks").getAll(), g = t.objectStore("meta").get("cur"); a.onsuccess = () => { g.onsuccess = () => { const v = g.result; out(v && a.result.length ? new File([new Blob(a.result, { type: v.type })], v.name, { type: v.type, lastModified: v.t || Date.now() }) : null); }; }; }); })()) }; })();

  /* ---- 一段錄影（camera.js 開始錄的時候開一個）：add 收每一塊、read 給錄影中先算軌跡讀某幾個位元組、end 停止時交出整段的檔。
     OPFS：每一塊交給 Worker 寫進檔案，寫好（flush）才放掉；寫失敗（空間滿了…）就從那一塊開始改留在記憶體，停止時＝檔案裡已經寫好的＋記憶體裡的，不會少。
     記憶體（退路）：和原本一樣，每一塊留在記憶體、另外寫進 IndexedDB 的保險 ---- */
  const recSession = async meta => { const md = await within(RECF.probe(), 4000).catch(() => "mem"), name = "rec_" + meta.t + "." + (/mp4/.test(meta.type) ? "mp4" : /quicktime/.test(meta.type) ? "mov" : "webm");
    let opfs = md === "opfs", n = 0, size = 0, sq = 0, done = 0, bad = "", tail = [], chain = Promise.resolve(); const pend = new Map(), t0 = performance.now(), mem = [];
    if (opfs) { RECF.hold(name); try { await within(RECF.call({ op: "open", name }), 4000); } catch (e) { opfs = false; bad = String((e && e.message) || e).slice(0, 80); RECF.free(name); } }
    const m = Object.assign({}, meta, opfs ? { opfs: name } : {}); REC.begin(m); dlog("錄影寫進檔案", { start: 1, mode: opfs ? "opfs" : "mem", why: bad || (opfs ? "" : RECF.why()) });
    const fail = (e, k) => { if (bad) return; bad = String((e && e.message) || e).slice(0, 80); dlog("錄影寫進檔案出錯", { at: k, size, why: bad }); };
    return {
      opfs: () => opfs && !bad, name,
      n: () => n + mem.length,
      add: blob => { if (!opfs) { mem.push(blob); REC.add(blob); return; } if (bad) { tail.push(blob); n++; return; }
        const k = ++sq; pend.set(k, blob); n++;
        /* 主執行緒讀成 ArrayBuffer、整塊轉交（transfer，不複製）給 Worker：交 Blob 過去的話，Worker 幾乎不配置記憶體、很少做垃圾回收，
           每一塊 Blob 的資料會一直留在瀏覽器裡（Chrome 量到錄影中瀏覽器程序跟著長）。照順序一塊一塊交；前面有一塊失敗就不再交（不然會接錯位置） */
        chain = chain.then(async () => { if (bad) return; const ab = await blob.arrayBuffer(); if (bad) return; const r = await RECF.call({ op: "add", buf: ab, sq: k }, [ab]); pend.delete(k); size = r.size; done++; REC.size(m, size, done); }).catch(e => fail(e, k));
        /* 一塊寫失敗，Worker 之後的每一塊都不寫（不然會接錯位置）。寫失敗之後：寫好的留在檔案裡，還沒寫好的那幾塊（pend，照順序）和之後的（tail）改留在記憶體 */ },
      /* 錄影中先算軌跡：讀檔案裡 [a, b) 這一段（記憶體那一種直接切） */
      read: async (a, b) => { if (!opfs) return new Blob(mem).slice(a, b); if (bad) throw new Error("寫檔失敗"); const p = chain.then(() => RECF.call({ op: "read", a, n: b - a })); chain = p.then(() => {}, () => {}); const r = await p; if (r.buf.byteLength !== b - a) throw new Error("讀到的不夠 " + r.buf.byteLength + "/" + (b - a)); return new Blob([r.buf]); },
      /* 停止：等每一塊都寫好、關掉，交出整段的檔（磁碟上那一份，不讀進記憶體）＋OPFS 的檔名（影片庫直接用這一份） */
      end: async type => { if (!opfs) { const b = new Blob(mem, { type }); mem.length = 0; REC.end(m); return { file: b, opfs: null, size: b.size }; }
        await chain; let r = null; try { r = await RECF.call({ op: "close" }); } catch (e) { fail(e, "close"); }
        const left = [...pend.keys()].sort((x, y) => x - y).map(k => pend.get(k)).concat(tail); pend.clear(); tail = [];
        let f = await RECF.file(name); if (f && r && f.size !== r.size) f = f.slice(0, r.size); const ok = !!f && !left.length && !bad;
        dlog("錄影寫進檔案", { end: 1, chunks: n, mb: +((f ? f.size : 0) / 1048576).toFixed(1), left: left.length, ok, ms: Math.round(performance.now() - t0) });
        if (!ok) { const b = new Blob((f ? [f] : []).concat(left), { type }); REC.end(m); return { file: b, opfs: null, size: b.size, keepName: name }; }
        REC.end(m); return { file: f, opfs: name, size: f.size, meta: m };
      },
      meta: m,
      /* 太短、不要的：整個丟掉 */
      discard: async () => { mem.length = 0; if (opfs) { try { await RECF.call({ op: "close" }); } catch (e) {} RECF.free(name); await RECF.remove(name); } REC.clear(m); },
      release: () => RECF.free(name) }; };
  ST.recf = RECF;
