/* 除錯紀錄的保存（使用者 2026-12-16：錄一整天，最後複製一次；一萬行也沒關係，重點是重要的東西要記到）。
   每一行存在記憶體，另外批次寫進 IndexedDB（mi-swing-log），重新整理、關掉再開都還在；超過 logDays 天或 logMax 行的舊資料自動清。
   存不進去（無痕、空間滿）就只留記憶體，任何錯都不往外丟。每次打開網頁先寫一行分隔（時間、版本、瀏覽器）。
   高頻的同一類紀錄一分鐘最多 8 行，多的合成一行「另外 N 行省略」；錯誤和重要的行（錄影、軌跡、相機自檢…）不限。
   除錯模式（mi-swing-debug）是唯一的開關（使用者 2026-12-16）：關著時 add 直接回去、什麼都不記不存，已經存的留著等過期。
   MILOG.mk(o) 可以帶 { idb, now, max, days, flushMs, ls } 給測試用。
   第二份（2026-12-22：錄影一直跳掉的那天複製出來是 0 行，IndexedDB 沒有回應時一行都看不到）：最近 300 行重要的另外同步寫在 localStorage（mi-swing-ring，每行最多 220 字），
   打開時先讀這一份、再等 IndexedDB；IndexedDB 沒有回應（3 秒）、斷線就再試，還是不行寫在複製出來的那一份裡，之後每 30 秒再試一次。
   設定頁和錄影頁複製的是同一份 MILOG.report()：開頭、裝置現在的狀況（diag.js 的 MIDIAG）、紀錄 */
const MILOG = (() => {
  const KEEP = /錯|失敗|ERROR|REJECT|不行|卡住|斷了|沒反應|沒有回應|停掉|^錄影|^上次|^空間|^讓錄影|^麥克風|^邊錄邊算結果|^補算|^停止|^軌跡|^相機能力|^相機傾角|^相機自檢|^相機鏡頭|^換鏡頭|^存到相簿|^存檔|^剪接|^開影片|^解碼掃描|^重建影片|^影片庫|^送出|^複製紀錄|^除錯模式|^====/;
  const mk = o => {
    o = o || {}; const now = o.now || (() => Date.now()), MAX = o.max || 10000, DAYS = o.days || 3, FL = o.flushMs || 1500, idb = o.idb !== undefined ? o.idb : (typeof indexedDB !== "undefined" ? indexedDB : null);
    let en = o.on !== undefined ? !!o.on : (() => { try { return localStorage.getItem("mi-swing-debug") !== "0"; } catch (e) { return false; } })(), L = [], seq = 0, lastMs = 0, db = null, dead = !idb, pend = [], timer = null, loaded = false; const rl = new Map(); let why = "", got = false, bye = false, retryAt = 0, tries = 0; let DBN = "mi-swing-log"; const RK = "mi-swing-ring", RN = 300, ls = o.ls !== undefined ? o.ls : (o.idb === undefined && typeof localStorage !== "undefined" ? localStorage : null); let ring = [], rT = null;
    const isBad = s => /錯|失敗|ERROR|REJECT/.test(s), rSave = () => { rT = null; if (!ls) return; for (let n = 0; n < 3; n++) { try { ls.setItem(RK, JSON.stringify(ring)); return; } catch (e) { ring = ring.slice(Math.ceil(ring.length / 2)); } } }, rAdd = r => { if (!ls) return; ring.push([r.k, r.s.slice(0, 220)]); if (ring.length > RN) ring.splice(0, ring.length - RN); if (isBad(r.s) || /錄影/.test(r.s)) { if (rT) clearTimeout(rT); rSave(); } else if (!rT) rT = setTimeout(rSave, 1000); };
    const wait = (p, ms) => new Promise((res, rej) => { const t = setTimeout(() => rej(new Error("沒有回應")), ms); p.then(v => { clearTimeout(t); res(v); }, e => { clearTimeout(t); rej(e); }); }), lost = e => { db = null; why = String((e && ((e.name && e.name !== "Error" ? e.name + " " : "") + (e.message || ""))) || e || "斷線").slice(0, 90); retryAt = now() + 30000; };
    const key = () => { lastMs = Math.max(lastMs + 1, now() * 1000); return lastMs; };
    const p2 = n => (n < 10 ? "0" : "") + n, clock = t => { const d = new Date(t); return p2(d.getHours()) + ":" + p2(d.getMinutes()) + ":" + p2(d.getSeconds()) + "." + Math.floor(d.getMilliseconds() / 100); };
    const req = r => new Promise((res, rej) => { r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
    const flush = () => { timer = null; if (dead || bye || !pend.length) return Promise.resolve(); if (!db) { if (loaded && retryAt && now() >= retryAt) { retryAt = now() + 30000; return conn().then(flush, lost); } return Promise.resolve(); } const b = pend; pend = [];
      return wait(new Promise((res, rej) => { const tx = db.transaction("l", "readwrite"), st = tx.objectStore("l"); for (const r of b) st.put(r); tx.oncomplete = () => res(); tx.onerror = tx.onabort = () => rej(tx.error || new Error("存不進去")); if (tx.commit) tx.commit(); }), 6000).catch(e => { pend = b.concat(pend); if (pend.length > MAX) pend.splice(0, pend.length - MAX); lost(e); }); };
    const sched = () => { if (dead || timer) return; try { timer = setTimeout(flush, FL); } catch (e) {} };
    const put = s => { const r = { k: key(), s }; L.push(r); if (L.length > MAX) L.splice(0, L.length - MAX); if (!dead) { pend.push(r); if (pend.length > MAX) pend.splice(0, pend.length - MAX); if (isBad(s) && db) flush(); else sched(); } return r.k; };
    const put1 = (s, imp) => { const k = put(s); if (imp) rAdd(L[L.length - 1]); return k; }, add = (...a) => { if (!en) return 0; try { const head = typeof a[0] === "string" ? a[0] : "", t = now(), body = a.map(x => (typeof x === "string" ? x : JSON.stringify(x))).join(" ").slice(0, 400);
      if (head && !KEEP.test(head)) { let w = rl.get(head); if (!w || t - w.t0 >= 60000) { if (w && w.skip) put(clock(t) + " " + head + "（一分鐘內另外 " + w.skip + " 行省略）"); w = { t0: t, n: 0, skip: 0 }; rl.set(head, w); } if (++w.n > 8) { w.skip++; return 0; } }
      return put1(clock(t) + " " + body, KEEP.test(head)); } catch (e) { return 0; } };
    /* 打開時：讀回以前的、清掉太舊和太多的 */
    const conn = async () => { let late = false; const q0 = new Promise((res, rej) => { const rq = idb.open(DBN, 1); rq.onupgradeneeded = () => { try { rq.result.createObjectStore("l", { keyPath: "k" }); } catch (e) {} }; rq.onsuccess = () => { const d = rq.result; if (late) { try { d.close(); } catch (e) {} return; } d.onclose = () => { if (db === d) lost("斷線"); }; d.onversionchange = () => { if (db === d) db = null; retryAt = now() + 3000; try { d.close(); } catch (e) {} }; res(d); }; rq.onerror = () => rej(rq.error); });
      try { db = await wait(q0, o.openMs || 3000); why = ""; } catch (e) { late = true; throw e; } };
    const load = async () => { await conn(); const old = await wait(req(db.transaction("l").objectStore("l").getAll()), 4000), cut = (now() - DAYS * 864e5) * 1000, keepN = Math.max(0, MAX - 200), fresh = old.filter(r => r.k >= cut), kept = fresh.slice(Math.max(0, fresh.length - keepN));
        if (kept.length < old.length && old.length) { const lim = kept.length ? kept[0].k : old[old.length - 1].k + 1; try { const tx = db.transaction("l", "readwrite"); tx.objectStore("l").delete(IDBKeyRange.upperBound(lim, true)); await wait(new Promise(res => { tx.oncomplete = tx.onerror = tx.onabort = () => res(); }), 6000); } catch (e) {} }
        /* 第二份裡有、IndexedDB 沒有的（網頁被關掉前最後幾行來不及寫）補進去 */ const has = new Set(kept.map(r => r.k)), extra = L.filter(r => !has.has(r.k)), pk = new Set(pend.map(r => r.k)); pend = extra.filter(r => !pk.has(r.k)).concat(pend); L = kept.concat(extra).sort((a, b) => a.k - b.k); if (L.length > MAX) L.splice(0, L.length - MAX); got = true; };
    /* 先把第二份讀進來（同步），IndexedDB 好了再合起來；第一次打不開就再試兩次（在背景），ready() 不等重試 */
    try { if (ls) DBN = ls.getItem("mi-swing-logdb") || DBN; } catch (e) {}
    try { if (ls && en) { ring = (JSON.parse(ls.getItem(RK) || "[]") || []).filter(r => Array.isArray(r) && r[0] >= (now() - DAYS * 864e5) * 1000); L = ring.map(r => ({ k: r[0], s: r[1] })); if (L.length) lastMs = L[L.length - 1].k; } } catch (e) { ring = []; }
    const init = async () => { if (!idb) { dead = true; pend = []; loaded = true; why = "這個瀏覽器沒有"; return; } try { await load(); loaded = true; flush(); } catch (e) { lost(e); loaded = true; /* 試三次都不行、別的資料庫卻是好的＝這一個壞了：換一個新名字的資料庫（舊的在背景刪掉，刪不掉也不影響），紀錄從第二份接下去 */ const renew = () => { if (!ls || db || bye) return; const old = DBN; DBN = "mi-swing-log" + (+(/(\d+)$/.exec(old) || [0, 1])[1] + 1); try { ls.setItem("mi-swing-logdb", DBN); } catch (e3) {} try { idb.deleteDatabase(old); } catch (e3) {} pend = L.slice(-MAX); load().then(() => { add("錄影紀錄的資料庫壞了，換一個新的", { old, now: DBN, why }); flush(); }, lost); };
      const again = () => { if (db) return; if (++tries > 2) return renew(); setTimeout(() => load().then(flush, e2 => { lost(e2); again(); }), tries * 1500); }; again(); } };
    const P = init();
    try { if (typeof document !== "undefined") { document.addEventListener("visibilitychange", () => { /* 換頁時不要再開新的交易：這一頁被凍起來的話，沒做完的交易會擋住下一頁（設定頁）讀紀錄；最後幾行在 localStorage 那一份，下一頁讀得到 */ if (document.hidden) { rSave(); setTimeout(() => { if (!bye) flush(); }, 50); } }); window.addEventListener("pagehide", () => { bye = true; rSave(); if (db) { const d = db; db = null; try { d.close(); } catch (e) {} } }); window.addEventListener("pageshow", e => { bye = false; if (e.persisted && loaded && !dead) conn().then(flush, lost); }); } } catch (e) {}
    const isErr = isBad;
    return { add, on: v => { if (v !== undefined) en = !!v; return en; }, flush: () => P.then(flush), ready: () => P, count: () => L.length, stored: () => !dead && !!db, full: () => got || dead, why: () => why, ring: () => ring.length, mark: () => (L.length ? L[L.length - 1].k : 0), lines: () => L.map(r => r.s), text: () => L.map(r => r.s).join("\n"),
      /* 複製出去的那一份（設定頁、錄影頁同一個）：裝置的狀況先檢查好放著（MIDIAG.refresh，按下去要馬上寫剪貼簿，不能等） */
      report: () => { const D = typeof MIDIAG !== "undefined" ? MIDIAG.lines() : null, v = typeof REPORT !== "undefined" && REPORT.ver ? "v" + REPORT.ver : ""; return ["mi_golf 除錯紀錄", new Date().toISOString() + " " + v, typeof navigator !== "undefined" ? navigator.userAgent : "", typeof innerWidth !== "undefined" ? "畫面 " + innerWidth + "x" + innerHeight + " dpr " + devicePixelRatio : ""].concat(D || ["（裝置檢查還沒好）"], (() => { try { const a = JSON.parse(ls && ls.getItem("mi-view-log") || "[]"); return a.length ? ["畫面大小："].concat(a.map(x => new Date(x[0]).toISOString().slice(5, 19) + " " + x[1] + " " + x[2] + " " + JSON.stringify(x[3]))) : []; } catch (e) { return []; } })(), ["紀錄：" + L.length + " 行" + (got && db ? "" : "（只有最近重要的 " + ring.length + " 行；完整的那一份讀不到：" + (why || "還沒讀完") + "）"), "---"], L.map(r => r.s)).join("\n"); },
      /* 從某個記號之後的紀錄（寫進影片檔用）：前面補上最近一次打開網頁的那一行；超過 maxB 個位元組就留最新的和錯誤的行 */
      since: (k0, maxB) => { if (!en) return ""; maxB = maxB || 200000; let a = L.filter(r => r.k > k0); if (!a.length) return ""; let hd = null; for (let i = L.length - 1; i >= 0; i--) if (/^\S+ ====/.test(L[i].s)) { hd = L[i]; break; } if (hd && hd.k <= k0) a = [hd].concat(/* 這一段之前出過的錄影問題（3 天內最近 20 行）也帶著：影片傳上來就看得到 */ L.filter(r => r.k <= k0 && r !== hd && /沒有收到|沒有畫面|相機重開|檢查失敗|寫進檔案出錯|^\S+ 上次|讓錄影先.*still":1/.test(r.s)).slice(-20), a).sort((x, y) => x.k - y.k);
        const size = s => s.length * 3 + 1; let tot = 0; a.forEach(r => { tot += size(r.s); }); if (tot <= maxB) return a.map(r => r.s).join("\n");
        const keep = new Uint8Array(a.length); let used = 0; if (hd && a[0] === hd) { keep[0] = 1; used += size(hd.s); } for (let i = a.length - 1; i >= 0; i--) if (!keep[i] && isErr(a[i].s) && used + size(a[i].s) <= maxB * 0.3) { keep[i] = 1; used += size(a[i].s); }
        for (let i = a.length - 1; i >= 0; i--) { if (keep[i]) continue; if (used + size(a[i].s) > maxB) break; keep[i] = 1; used += size(a[i].s); }
        const out = []; let gap = 0; a.forEach((r, i) => { if (keep[i]) { if (gap) { out.push("…（省略 " + gap + " 行）"); gap = 0; } out.push(r.s); } else gap++; }); return out.join("\n"); } };
  };
  const M = mk(typeof localStorage === "undefined" ? { on: true } : undefined); M.mk = mk;
  /* 把紀錄送到自己的伺服器（使用者 2026-12-16：只負責錄影跟上傳，不要再叫我複製 log）：網址帶 #up=<編碼過的上傳頁網址（含 ?k=token）> 時，
     先問「把除錯紀錄送出去？」、寫出送到哪個網站，按「送出」才送（2026-12-28 業師 #568：連結誰都能做，不問就送等於別人騙你點一下就拿走）。這台裝置的除錯模式開著才把保留的全部紀錄 POST 到那個網址同一個來源的 /log?k=同一個 token（純文字），成功、失敗、逾時 8 秒都接著導到上傳頁；
     只接受 https（本機測試的 localhost 例外）；除錯模式沒開、按了「不送」就留在這一頁。不寫死任何網域 */
  M.up = async () => { try { const m = /[#&]up=([^&]+)/.exec(location.hash || ""); if (!m) return false; let u = null; try { u = new URL(decodeURIComponent(m[1])); } catch (e) {}
      try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {} if (!u || !(u.protocol === "https:" || (u.protocol === "http:" && /^(localhost|127\.0\.0\.1)$/.test(u.hostname)))) { M.add("送出紀錄", { skip: "網址不是 https" }); return false; }
      if (!M.on()) return false; const yes = await new Promise(r => { if (typeof ASK === "undefined") return r(false); ASK("把除錯紀錄送出去？", { sub: "送到 " + u.host, ok: "送出", no: "不送", go: () => r(true), off: () => r(false) }); }); if (!yes) { M.add("送出紀錄", { skip: "不送" }); return false; }
      { await Promise.race([M.ready(), new Promise(r => setTimeout(r, 2000))]); if (typeof MIDIAG !== "undefined" && !MIDIAG.lines()) await Promise.race([MIDIAG.refresh(), new Promise(r => setTimeout(r, 4000))]); const body = M.report(), t0 = Date.now(); let res = null;
        try { const ac = new AbortController(), tm = setTimeout(() => ac.abort(), 8000), r = await fetch(u.origin + "/log?k=" + encodeURIComponent(u.searchParams.get("k") || ""), { method: "POST", body, headers: { "Content-Type": "text/plain" }, signal: ac.signal }); clearTimeout(tm); res = { ok: r.ok, status: r.status }; } catch (e) { res = { ok: false, err: String(e && e.name || e).slice(0, 40) }; }
        res.lines = M.count(); res.chars = body.length; res.ms = Date.now() - t0; M.add("送出紀錄", res); await Promise.race([M.flush(), new Promise(r => setTimeout(r, 1000))]); }
      location.href = u.href; return true; } catch (e) { return false; } };
  try { if (typeof location !== "undefined" && typeof document !== "undefined" && /[#&]up=/.test(location.hash || "")) M.up(); } catch (e) {}
  return M;
})();
if (typeof module !== "undefined") module.exports = MILOG;
