/* 除錯紀錄的保存（使用者 2026-12-16：錄一整天，最後複製一次；一萬行也沒關係，重點是重要的東西要記到）。
   每一行存在記憶體，另外批次寫進 IndexedDB（mi-swing-log），重新整理、關掉再開都還在；超過 logDays 天或 logMax 行的舊資料自動清。
   存不進去（無痕、空間滿）就只留記憶體，任何錯都不往外丟。每次打開網頁先寫一行分隔（時間、版本、瀏覽器）。
   高頻的同一類紀錄一分鐘最多 8 行，多的合成一行「另外 N 行省略」；錯誤和重要的行（錄影、軌跡、相機自檢…）不限。
   除錯模式（mi-swing-debug）是唯一的開關（使用者 2026-12-16）：關著時 add 直接回去、什麼都不記不存，已經存的留著等過期。
   MILOG.mk(o) 可以帶 { idb, now, max, days, flushMs } 給測試用 */
const MILOG = (() => {
  const KEEP = /錯|失敗|ERROR|REJECT|不行|卡住|斷了|沒反應|沒有回應|停掉|^錄影|^邊錄邊算結果|^補算|^停止|^軌跡|^相機能力|^相機傾角|^相機自檢|^相機鏡頭|^換鏡頭|^存到相簿|^存檔|^剪接|^開影片|^解碼掃描|^重建影片|^影片庫|^送出|^複製紀錄|^除錯模式|^====/;
  const mk = o => {
    o = o || {}; const now = o.now || (() => Date.now()), MAX = o.max || 10000, DAYS = o.days || 3, FL = o.flushMs || 1500, idb = o.idb !== undefined ? o.idb : (typeof indexedDB !== "undefined" ? indexedDB : null);
    let en = o.on !== undefined ? !!o.on : (() => { try { return localStorage.getItem("mi-swing-debug") !== "0"; } catch (e) { return false; } })(), L = [], seq = 0, lastMs = 0, db = null, dead = !idb, pend = [], timer = null, loaded = false; const rl = new Map();
    const key = () => { lastMs = Math.max(lastMs + 1, now() * 1000); return lastMs; };
    const p2 = n => (n < 10 ? "0" : "") + n, clock = t => { const d = new Date(t); return p2(d.getHours()) + ":" + p2(d.getMinutes()) + ":" + p2(d.getSeconds()) + "." + Math.floor(d.getMilliseconds() / 100); };
    const req = r => new Promise((res, rej) => { r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
    const flush = () => { timer = null; if (dead || !db || !pend.length) return Promise.resolve(); const b = pend; pend = [];
      return new Promise(res => { try { const tx = db.transaction("l", "readwrite"), st = tx.objectStore("l"); for (const r of b) st.put(r); tx.oncomplete = () => res(); tx.onerror = tx.onabort = () => { dead = true; res(); }; } catch (e) { dead = true; res(); } }); };
    const sched = () => { if (dead || timer) return; try { timer = setTimeout(flush, FL); } catch (e) {} };
    const put = s => { const r = { k: key(), s }; L.push(r); if (L.length > MAX) L.splice(0, L.length - MAX); if (!dead) { pend.push(r); if (pend.length > MAX) pend.splice(0, pend.length - MAX); if (/錯|失敗|ERROR|REJECT/.test(s) && db) flush(); else sched(); } return r.k; };
    const add = (...a) => { if (!en) return 0; try { const head = typeof a[0] === "string" ? a[0] : "", t = now(), body = a.map(x => (typeof x === "string" ? x : JSON.stringify(x))).join(" ").slice(0, 400);
      if (head && !KEEP.test(head)) { let w = rl.get(head); if (!w || t - w.t0 >= 60000) { if (w && w.skip) put(clock(t) + " " + head + "（一分鐘內另外 " + w.skip + " 行省略）"); w = { t0: t, n: 0, skip: 0 }; rl.set(head, w); } if (++w.n > 8) { w.skip++; return 0; } }
      return put(clock(t) + " " + body); } catch (e) { return 0; } };
    /* 打開時：讀回以前的、清掉太舊和太多的 */
    const init = async () => { try { if (!idb) throw 0; const rq = idb.open("mi-swing-log", 1); rq.onupgradeneeded = () => { try { rq.result.createObjectStore("l", { keyPath: "k" }); } catch (e) {} }; db = await req(rq);
        const old = await req(db.transaction("l").objectStore("l").getAll()), cut = (now() - DAYS * 864e5) * 1000, keepN = Math.max(0, MAX - 200), fresh = old.filter(r => r.k >= cut), kept = fresh.slice(Math.max(0, fresh.length - keepN));
        if (kept.length < old.length && old.length) { const lim = kept.length ? kept[0].k : old[old.length - 1].k + 1; try { const tx = db.transaction("l", "readwrite"); tx.objectStore("l").delete(IDBKeyRange.upperBound(lim, true)); await new Promise(res => { tx.oncomplete = tx.onerror = tx.onabort = () => res(); }); } catch (e) {} }
        const mine = new Set(L.map(r => r.k)); L = kept.filter(r => !mine.has(r.k)).concat(L); if (L.length > MAX) L.splice(0, L.length - MAX);
      } catch (e) { dead = true; db = null; pend = []; } loaded = true; flush(); };
    const P = init();
    try { if (typeof document !== "undefined") { document.addEventListener("visibilitychange", () => { if (document.hidden) flush(); }); window.addEventListener("pagehide", () => { flush(); }); } } catch (e) {}
    const isErr = s => /錯|失敗|ERROR|REJECT/.test(s);
    return { add, on: v => { if (v !== undefined) en = !!v; return en; }, flush: () => P.then(flush), ready: () => P, count: () => L.length, stored: () => !dead, mark: () => (L.length ? L[L.length - 1].k : 0), lines: () => L.map(r => r.s), text: () => L.map(r => r.s).join("\n"),
      /* 從某個記號之後的紀錄（寫進影片檔用）：前面補上最近一次打開網頁的那一行；超過 maxB 個位元組就留最新的和錯誤的行 */
      since: (k0, maxB) => { if (!en) return ""; maxB = maxB || 200000; let a = L.filter(r => r.k > k0); if (!a.length) return ""; let hd = null; for (let i = L.length - 1; i >= 0; i--) if (/^\S+ ====/.test(L[i].s)) { hd = L[i]; break; } if (hd && hd.k <= k0) a = [hd].concat(a);
        const size = s => s.length * 3 + 1; let tot = 0; a.forEach(r => { tot += size(r.s); }); if (tot <= maxB) return a.map(r => r.s).join("\n");
        const keep = new Uint8Array(a.length); let used = 0; if (hd && a[0] === hd) { keep[0] = 1; used += size(hd.s); } for (let i = a.length - 1; i >= 0; i--) if (!keep[i] && isErr(a[i].s) && used + size(a[i].s) <= maxB * 0.3) { keep[i] = 1; used += size(a[i].s); }
        for (let i = a.length - 1; i >= 0; i--) { if (keep[i]) continue; if (used + size(a[i].s) > maxB) break; keep[i] = 1; used += size(a[i].s); }
        const out = []; let gap = 0; a.forEach((r, i) => { if (keep[i]) { if (gap) { out.push("…（省略 " + gap + " 行）"); gap = 0; } out.push(r.s); } else gap++; }); return out.join("\n"); } };
  };
  const M = mk(typeof localStorage === "undefined" ? { on: true } : undefined); M.mk = mk;
  /* 把紀錄送到自己的伺服器（使用者 2026-12-16：只負責錄影跟上傳，不要再叫我複製 log）：網址帶 #up=<編碼過的上傳頁網址（含 ?k=token）> 時，
     這台裝置的除錯模式開著才把保留的全部紀錄 POST 到那個網址同一個來源的 /log?k=同一個 token（純文字），成功、失敗、逾時 8 秒都接著導到上傳頁；
     只接受 https（本機測試的 localhost 例外）；除錯模式沒開就不送、直接導過去。不寫死任何網域 */
  M.up = async () => { try { const m = /[#&]up=([^&]+)/.exec(location.hash || ""); if (!m) return false; let u = null; try { u = new URL(decodeURIComponent(m[1])); } catch (e) {}
      try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {} if (!u || !(u.protocol === "https:" || (u.protocol === "http:" && /^(localhost|127\.0\.0\.1)$/.test(u.hostname)))) { M.add("送出紀錄", { skip: "網址不是 https" }); return false; }
      if (M.on()) { await Promise.race([M.ready(), new Promise(r => setTimeout(r, 2000))]); const body = M.text(), t0 = Date.now(); let res = null;
        try { const ac = new AbortController(), tm = setTimeout(() => ac.abort(), 8000), r = await fetch(u.origin + "/log?k=" + encodeURIComponent(u.searchParams.get("k") || ""), { method: "POST", body, headers: { "Content-Type": "text/plain" }, signal: ac.signal }); clearTimeout(tm); res = { ok: r.ok, status: r.status }; } catch (e) { res = { ok: false, err: String(e && e.name || e).slice(0, 40) }; }
        res.lines = M.count(); res.chars = body.length; res.ms = Date.now() - t0; M.add("送出紀錄", res); await Promise.race([M.flush(), new Promise(r => setTimeout(r, 1000))]); }
      location.href = u.href; return true; } catch (e) { return false; } };
  try { if (typeof location !== "undefined" && typeof document !== "undefined" && /[#&]up=/.test(location.hash || "")) M.up(); } catch (e) {}
  return M;
})();
if (typeof module !== "undefined") module.exports = MILOG;
