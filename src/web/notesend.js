/* 「設定 → 回報問題」送出去的那一段（每一頁都帶；畫面在 about/note.js，收件在 scripts/sendup/server.py 的 /app/note；使用者 2026-12-31，docs/2026-12/2026-12-31_回報問題.md）。
   按「送出」先存進這台裝置（IndexedDB mi-note），再送；伺服器收好了才刪。收件的伺服器不是一直開著：沒開、沒有網路就留著，重新載入、換了版本、重新打開 App 的時候各問一次，不定時問。
   影片頁、桿弟頁不問（錄影優先、不干擾打球）。localStorage 的 mi-note-n＝還有幾則沒送：沒有的時候連資料庫都不開。
   伺服器說內容不對的那一則（再送也不會收）就拿掉；其他原因一律留著 */
const MINOTE = (() => {
  const FLAG = "mi-note-n", base = () => { try { return localStorage.getItem("__send") || REPORT.send; } catch (e) { return REPORT.send; } };
  const left = () => { try { return +localStorage.getItem(FLAG) || 0; } catch (e) { return 0; } }, mark = n => { try { if (n) localStorage.setItem(FLAG, String(n)); else localStorage.removeItem(FLAG); } catch (e) {} };
  const lim = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error("沒有回應")), ms))]);
  const open = () => lim(new Promise((ok, no) => { const q = indexedDB.open("mi-note", 1); q.onupgradeneeded = () => q.result.createObjectStore("n", { keyPath: "id" }); q.onsuccess = () => ok(q.result); q.onerror = q.onblocked = () => no(q.error || new Error("打不開")); }), 5000);
  const run = async (mode, f) => { const d = await open(); try { return await lim(new Promise((ok, no) => { const t = d.transaction("n", mode), r = f(t.objectStore("n")); t.oncomplete = () => ok(r && r.result); t.onerror = t.onabort = () => no(t.error || new Error("存不進去")); }), 8000); } finally { d.close(); } };
  /* 還沒送的草稿（去影片清單勾影片時，圖片先放這裡）用固定的編號，不算在要送的裡面 */ const DR = "draft", all = async () => ((await run("readonly", s => s.getAll())) || []).filter(x => x.id !== DR), keep = x => run("readwrite", s => s.put(x)), drop = id => run("readwrite", s => s.delete(id));
  /* 送一則：回傳 "ok"、"bad"（內容不對，不用再送）、"later" */
  const post = async x => { const ac = new AbortController(), t = setTimeout(() => ac.abort(), x.bak ? 180000 : 60000); try { const r = await fetch(base() + "/app/note", { method: "POST", body: JSON.stringify(x), headers: { "Content-Type": "application/json", "X-MI-Ver": String(REPORT.ver || "0") }, signal: ac.signal, cache: "no-store" }), o = await r.json(); return o && o.ok ? "ok" : o && o.why === "format" ? "bad" : "later"; } catch (e) { return "later"; } finally { clearTimeout(t); } };
  let busy = null;
  const flush = () => busy || (busy = (async () => { try { if (!base()) return; const L = (await all()).sort((a, b) => a.t - b.t); let n = L.length; mark(n); for (const x of L) { const r = await post(x); if (r === "later") break; await drop(x.id); mark(--n); } } catch (e) {} finally { busy = null; } })());
  /* 存好就算數，送是背後的事；這台裝置存不了（無痕、空間滿）就當場送，兩個都不行才回 false */
  const send = async x => { const id = [...crypto.getRandomValues(new Uint8Array(16))].map(v => v.toString(16).padStart(2, "0")).join(""), q = Object.assign({ id, t: Date.now(), ver: String(REPORT.ver || "0") }, x); try { await keep(q); } catch (e) { return (await post(q)) === "ok"; } mark(left() + 1); if (busy) busy.then(flush); else flush(); return true; };
  /* 什麼時候問：重新載入、換了版本、這次剛打開 App；在頁籤之間換頁不問 */
  try { const K = "mi-note-q", nav = (performance.getEntriesByType("navigation")[0] || {}).type, was = sessionStorage.getItem(K), v = String(REPORT.ver || "0"); if (/^(swing|caddie)\.html$/.test(REPORT.page || "")) { /* 不問 */ } else { sessionStorage.setItem(K, v); if (left() && (nav === "reload" || was !== v)) setTimeout(flush, 2500); } } catch (e) {}
  const draft = async v => { try { if (v === undefined) return (await run("readonly", s => s.get(DR))) || null; if (v) await keep(Object.assign({ id: DR }, v)); else await drop(DR); } catch (e) {} return null; };
  /* 收件現在開著沒有：影片要當場傳，選之前先問 */ const hi = async () => { try { const ac = new AbortController(), t = setTimeout(() => ac.abort(), 8000), r = await fetch(base() + "/app/hi", { method: "POST", body: "", headers: { "Content-Type": "application/octet-stream", "X-MI-Ver": String(REPORT.ver || "0") }, signal: ac.signal, cache: "no-store" }), o = await r.json(); clearTimeout(t); return o && o.ok ? "ok" : (o && o.why) || "off"; } catch (e) { return navigator.onLine === false ? "net" : "off"; } };
  return { send, flush, left, draft, hi, on: () => !!REPORT.send };
})();
