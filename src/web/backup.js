/* 備份（設定 → 備份；使用者 2026-12-16）：把這台裝置上存的設定和紀錄（localStorage 的 mi-* 鍵）匯出成一個 JSON 檔、從檔案放回來，並定期提醒備份。
   影片（IndexedDB mi-swing-lib）、除錯紀錄（mi-swing-log）、錄影保險（mi-swing-rec）不包：太大，影片存到相簿就是它的備份。
   給別的程式呼叫：MIBK.export({ reason }) 要跟在一次點按後面（iPhone 的分享選單）；MIBK.card(host) 畫匯出／匯入的卡片；存好了發一個 mi-backup 事件（設定頁那一列「上次 12/25」跟著換）；
   新的紀錄類的鍵要合併而不是覆蓋，在 MIBK.mergers 登記 (手機的字串, 檔案的字串) => 合併後的字串。 */
const MIBK = (() => {
  const APP = "mi-golf-backup", FMT = 1, LAST = "mi-backup-last", STATE = "mi-backup-state", DAY = 86400000;
  /* 不包的鍵：只對今天有效的狀態、這台裝置自己的暫存、除錯用的；其他 mi-* 一律包（之後新加的設定自動帶到） */
  const SKIP = { "mi-live": "現在打球中的是哪一座（只對今天有效，golive.js）", "mi-gps-want": "按＋時在等的定位（這台裝置）", "mi-gps-got": "替桿弟記著的定位（這台裝置）", "mi-caddie-replan": "以前「重新規劃」的位置（2026-12-27 起不用）", "mi-caddie-hint": "規劃的落點可以拖，提示過了（這台裝置）", "mi-caddie-today": "今天正在打的是哪一場（只對今天有效，每一桿在桿弟的紀錄裡）", "mi-caddie-last": "桿弟最後看的那一頁（只對今天有效）", "mi-av": "正在看作者的高爾夫球資料（只是讀的來源，不是自己的資料）", "mi-av-data": "作者的資料暫存（網站上就有）", "mi-backup-last": "備份本身的時間（這台裝置的）", "mi-backup-state": "提醒的狀態（這台裝置的）", "mi-backup-ask": "問過的紀錄",
    "mi-caddie": "上次看的球場和洞（今天的狀態）", "mi-last-page": "這台裝置上次看的那一頁（重開 App 回到那一頁）", "mi-gps-last": "這台裝置最後一次的定位", "mi-gps-ok": "這台裝置給過定位權限", "mi-caddie-mode": "今天的模式", "mi-caddie-force": "今天手動選的洞", "mi-caddie-start": "今天從第幾洞開打", "mi-caddie-round": "今天選的場次", "mi-caddie-combo": "今天的前後九", "mi-caddie-nine": "這一場打哪兩區（前九、後九）", "mi-caddie-notee": "今天哪幾洞不要自動補開球",
    "mi-caddie-avview": "看作者資料時打開的過去一場（暫存）", "mi-caddie-track": "舊版暫存", "mi-caddie-sim": "舊版暫存",
    "mi-res": "上次看的成績分頁", "mi-view-log": "畫面大小的紀錄（這台裝置的，viewfix.js）", "mi-note-n": "還有幾則回報沒送出去（這台裝置的，notesend.js）", "mi-use": "使用步驟（這台裝置的，uselog.js）", "mi-feel": "「用得順嗎？」問過沒有（這台裝置的，uselog.js）", "mi-persist": "瀏覽器同不同意保留資料（這台裝置的）",
    "mi-swing-crumb": "錄影當掉時的除錯紀錄", "mi-swing-ring": "除錯紀錄的第二份", "mi-swing-logdb": "除錯紀錄的資料庫名字", "mi-swing-recs": "還沒放進暫存區的錄影（這台裝置的檔案）", "mi-swing-gone": "刪掉的錄影檔名", "mi-swing-cut": "上次錄到一半的紀錄", "mi-swing-sharen": "這台裝置分享選單一次能交幾段", "mi-swing-tiltsg": "這台裝置感應器的正負號", "mi-swing-club": "舊版暫存" };
  const ROUNDS = ["mi-caddie-shots", "mi-caddie-days", "mi-caddie-post"];
  const now = () => Date.now() + (+(() => { try { return localStorage.getItem("__bk_skew"); } catch (e) { return 0; } })() || 0);
  const get = k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, put = (k, v) => { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } };
  const J = s => { try { return s == null ? null : JSON.parse(s); } catch (e) { return null; } };
  const keys = () => { const a = []; try { if (typeof window.__cadLogFlush === "function") window.__cadLogFlush(); } catch (e) {} try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.startsWith("mi-") && !(k in SKIP)) a.push(k); } } catch (e) {} return a.sort(); };
  const p2 = v => String(v).padStart(2, "0"), ymd = d => d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate()), md = t => { const d = new Date(t); return (d.getMonth() + 1) + "/" + d.getDate(); };
  const isRound = r => !!r && typeof r === "object" && r.holes && typeof r.holes === "object";
  const stamp = r => { let m = 0; Object.values(r.holes || {}).forEach(x => { if (!x) return; m = Math.max(m, +x.st || 0, +x.ed || 0); (Array.isArray(x.s) ? x.s : []).forEach(s => { m = Math.max(m, s && +s.t || 0); }); }); return m; };
  const nHoles = r => Object.values(r.holes || {}).filter(x => x && ((Array.isArray(x.s) && x.s.length) || x.putts != null)).length;
  /* 桿弟的每一場：正式＝今天的 mi-caddie-shots＋過去的 mi-caddie-days（日期為 key），補登＝mi-caddie-post（日期為 key） */
  const roundsOf = get1 => { const live = {}, post = {}, sh = J(get1("mi-caddie-shots")), dy = J(get1("mi-caddie-days")), ps = J(get1("mi-caddie-post"));
    if (dy && typeof dy === "object") Object.keys(dy).forEach(d => { if (isRound(dy[d])) live[d] = dy[d]; });
    if (isRound(sh) && sh.day && nHoles(sh)) live[sh.day] = sh;
    if (ps && typeof ps === "object") Object.keys(ps).forEach(d => { if (isRound(ps[d])) post[d] = ps[d]; });
    return { live, post, sh, dy, ps }; };
  const countRounds = R => Object.values(R.live).filter(nHoles).length + Object.values(R.post).filter(nHoles).length;
  /* 同一場兩邊都有：照最後一次記錄的時間（每一桿的 t、每一洞記成績的 st），新的為準；一樣新就留手機上的。手機上有、檔案沒有的不動 */
  const newer = (a, b) => { if (!a) return b; if (!b) return a; const sa = stamp(a), sb = stamp(b); return sb > sa || (sb === sa && nHoles(b) > nHoles(a)) ? b : a; };
  const mergeRounds = (P, F) => { const out = {}, today = ymd(new Date(now())), live = {}, post = {};
    new Set(Object.keys(P.live).concat(Object.keys(F.live))).forEach(d => { live[d] = newer(P.live[d], F.live[d]); });
    new Set(Object.keys(P.post).concat(Object.keys(F.post))).forEach(d => { post[d] = newer(P.post[d], F.post[d]); });
    const days = {}; Object.keys(live).sort().forEach(d => { if (d !== today) days[d] = live[d]; });
    if (live[today]) out["mi-caddie-shots"] = JSON.stringify(live[today]); else if (P.sh) out["mi-caddie-shots"] = JSON.stringify({ day: today, holes: {} });
    if (P.dy || F.dy || Object.keys(days).length) out["mi-caddie-days"] = JSON.stringify(days);
    if (P.ps || F.ps) out["mi-caddie-post"] = JSON.stringify(post);
    return out; };
  /* 桿弟測試紀錄：兩邊的事件合起來、照時間排，最多 8000 筆（和桿弟自己的上限一樣） */
  const mergeLog = (a, b) => { const A = J(a), B = J(b); if (!Array.isArray(A)) return b; if (!Array.isArray(B)) return a; const seen = new Set(), all = []; A.concat(B).forEach(e => { const s = JSON.stringify(e); if (seen.has(s)) return; seen.add(s); all.push(e); }); all.sort((x, y) => String(x && x.t || "").localeCompare(String(y && y.t || ""))); return JSON.stringify(all.slice(-8000)); };
  /* 成績頁用的場次（#287 myrounds.js 的 mi-caddie-rounds：{"日期|球場": {date, course_short, holes: {洞: {st, shots: [{t…}]}}}}）：以場次 key 合併，兩邊都有的取最後記錄時間新的；
     按過儲存的時間（mi-caddie-saved：{"日期|球場": ISO}）兩邊合起來、取晚的 */
  const rStamp = r => { let m = 0; Object.values((r && r.holes) || {}).forEach(x => { if (!x) return; m = Math.max(m, +x.st || 0, +x.ed || 0); (Array.isArray(x.shots) ? x.shots : Array.isArray(x.s) ? x.s : []).forEach(z => { m = Math.max(m, z && +z.t || 0); }); }); return m; };
  const byKey = pick => (a, b) => { const A = J(a), B = J(b); if (!A || typeof A !== "object" || Array.isArray(A)) return b; if (!B || typeof B !== "object" || Array.isArray(B)) return a; const o = Object.assign({}, A); Object.keys(B).forEach(k => { o[k] = k in A ? pick(A[k], B[k]) : B[k]; }); return JSON.stringify(o); };
  const unionList = (a, b) => { const x = J(a), y = J(b), l = (Array.isArray(x) ? x : []).concat(Array.isArray(y) ? y : []); return JSON.stringify([...new Set(l)].sort()); };
  /* 規劃（mi-caddie-view：{day, holes: {簡稱|分區|洞號: {s: […]}}}，每座球場每一洞一份）：兩邊都有的洞取最後記的那一份，只有一邊有的都留 */
  const planMerge = (a, b) => { const A = J(a), B = J(b); if (!A || !A.holes) return b; if (!B || !B.holes) return a; const o = Object.assign({}, A, { holes: Object.assign({}, A.holes) }), t = r => Math.max(0, ...((r && Array.isArray(r.s) ? r.s : []).map(z => +(z && z.t) || 0))); Object.keys(B.holes).forEach(k => { const x = o.holes[k], y = B.holes[k]; if (!x || t(y) > t(x)) o.holes[k] = y; }); return JSON.stringify(o); };
  /* 打球行事曆（mi-caddie-sched：[{c, d, t}]，sched.js）：兩邊合起來，同一座球場同一天取 t 新的 */
  const schedMerge = (a, b) => { const A = J(a), B = J(b); if (!Array.isArray(A)) return b; if (!Array.isArray(B)) return a; const m = {}; A.concat(B).forEach(e => { if (!e || !e.c) return; const k = e.c + "|" + (e.d || ""); if (!m[k] || (+e.t || 0) > (+m[k].t || 0)) m[k] = e; }); return JSON.stringify(Object.values(m)); };
  const mergers = { /* 自己新增的球場：兩邊合起來，同一座取改得晚的、標準桿兩邊都留 */ "mi-mycourses": byKey((a, b) => { const n = (b && b.t || 0) > (a && a.t || 0) ? b : a, o = n === a ? b : a; return Object.assign({}, n, { p: Object.assign({}, o && o.p, n && n.p), y: Object.assign({}, o && o.y, n && n.y), d: Object.assign({}, o && o.d, n && n.d) }); }), "mi-caddie-sched": schedMerge, "mi-caddie-view": planMerge, "mi-caddie-keep": unionList, "mi-caddie-log": mergeLog, "mi-caddie-rounds": byKey((a, b) => rStamp(b) > rStamp(a) || (rStamp(b) === rStamp(a) && Object.keys((b && b.holes) || {}).length > Object.keys((a && a.holes) || {}).length) ? b : a), "mi-caddie-saved": byKey((a, b) => String(b || "") > String(a || "") ? b : a), "mi-caddie-btnraw": byKey((a, b) => b || a), "mi-caddie-anchor": byKey((a, b) => a && a.br == null && b && b.br != null ? b : a),
    "mi-hist": (a, b) => { const A = J(a), B = J(b); if (!A || !A.rounds) return b; if (!B || !B.rounds) return a; return JSON.stringify(typeof LOCAL !== "undefined" ? LOCAL.mergeHist(A, B) : B); } };
  const uaShort = () => { const u = navigator.userAgent || "", dev = /iPhone/.test(u) ? "iPhone" : /iPad/.test(u) ? "iPad" : /Android/.test(u) ? "Android" : /Mac/.test(u) ? "Mac" : /Windows/.test(u) ? "Windows" : /Linux/.test(u) ? "Linux" : "其他", br = /CriOS|Chrome/.test(u) && !/Edg/.test(u) ? "Chrome" : /Edg/.test(u) ? "Edge" : /FxiOS|Firefox/.test(u) ? "Firefox" : /Safari/.test(u) ? "Safari" : "其他", os = (/OS (\d+)[_.](\d+)/.exec(u) || /Android (\d+)/.exec(u) || []).slice(1).join("."); return dev + (os ? " " + os : "") + " " + br; };
  const sigNow = () => { const R = roundsOf(get), a = []; Object.keys(R.live).sort().forEach(d => { if (nHoles(R.live[d])) a.push("L" + d + ":" + stamp(R.live[d]) + ":" + nHoles(R.live[d])); }); Object.keys(R.post).sort().forEach(d => { if (nHoles(R.post[d])) a.push("P" + d + ":" + stamp(R.post[d]) + ":" + nHoles(R.post[d])); }); return { n: a.length, s: a.join("|") + "#" + (get("mi-caddie-ref") || "") + "#" + (get("mi-caddie-route") || "") }; };
  const state = () => J(get(STATE)) || {}, setState = o => put(STATE, JSON.stringify(o));
  const lastT = () => { const v = get(LAST); const t = v ? Date.parse(v) : NaN; return isFinite(t) ? t : 0; };
  const fname = () => (String((typeof REPORT !== "undefined" && REPORT.title) || "高爾夫").replace(/\s+/g, "") || "高爾夫") + "_備份_" + ymd(new Date(now())).replace(/-/g, "") + ".json";
  const pack = reason => { const o = { app: APP, fmt: FMT, site: (typeof REPORT !== "undefined" && REPORT.title) || "", ver: (typeof REPORT !== "undefined" && REPORT.ver) || "", exported: new Date(now()).toISOString(), reason: reason || "", ua: uaShort(), keys: {} }; keys().forEach(k => { o.keys[k] = get(k); }); return o; };
  const done = () => { put(LAST, new Date(now()).toISOString()); const st = state(); st.sig = sigNow().s; delete st.snooze; setState(st); hideNag(); try { dispatchEvent(new Event("mi-backup")); } catch (e) {} };
  /* 匯出：iPhone 交給分享選單（「儲存到檔案」），不支援就直接下載。要跟在一次點按後面 */
  const doExport = (opt = {}) => { const o = pack(opt.reason), txt = JSON.stringify(o), fn = fname(), down = () => { const u = URL.createObjectURL(new Blob([txt], { type: "application/json" })), a = document.createElement("a"); a.href = u; a.download = fn; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000); done(); return { ok: true, how: "download", name: fn, n: Object.keys(o.keys).length }; };
    try { const f = new File([txt], fn, { type: "application/json" }); if (!opt.download && navigator.canShare && navigator.canShare({ files: [f] }) && navigator.share) return navigator.share({ files: [f], title: fn }).then(() => { done(); return { ok: true, how: "share", name: fn, n: Object.keys(o.keys).length }; }, e => (e && e.name === "AbortError") ? { ok: false, how: "cancel", name: fn } : down()); } catch (e) {}
    return Promise.resolve(down()); };
  /* 檢查檔案；回傳 { err } 或 { o, items, date } */
  /* 新版（2026-12-18）：scripts/export_personal.py 匯出的「完整歷史」檔（app = mi-golf-history）也從這裡放進來：變成 mi-hist，同一場（日期｜球場）以新的為準、手機上有檔案沒有的不刪 */
  const hist = o => { if (typeof LOCAL === "undefined") return { err: "請先重新載入網頁再匯入" }; let H; try { H = LOCAL.fromFile(o); } catch (e) { return { err: "這個歷史成績檔讀不懂" }; }
    const ds = Object.values(H.rounds).map(r => r.r[1]).sort(); if (!ds.length) return { err: "這個歷史成績檔是空的" };
    const t = Date.parse(o.exported); return { o, label: "歷史成績檔", K: { "mi-hist": JSON.stringify(H) }, items: [ds.length + " 場成績（" + ds[0] + " 至 " + ds[ds.length - 1] + "）"], date: isFinite(t) ? md(t) : "", year: isFinite(t) ? new Date(t).getFullYear() : 0 }; };
  const check = txt => { let o = null; try { o = JSON.parse(txt); } catch (e) { return { err: "這不是備份檔" }; } if (!o || typeof o !== "object") return { err: "這不是備份檔" }; if (o.app === "mi-golf-history") return hist(o); if (o.app === "mi-caddie-log") return { err: "這是桿弟的「匯出檔案」，不是備份檔" }; if (o.app !== APP || !o.keys || typeof o.keys !== "object") return { err: "這不是這個網站的備份檔" }; if (!(+o.fmt >= 1)) return { err: "這不是這個網站的備份檔" }; if (+o.fmt > FMT) return { err: "備份比網頁新，請先重新載入網頁" };
    const K = {}; Object.keys(o.keys).forEach(k => { if (typeof k === "string" && k.startsWith("mi-") && !(k in SKIP) && typeof o.keys[k] === "string") K[k] = o.keys[k]; }); if (!Object.keys(K).length) return { err: "這個備份檔是空的" };
    const items = [], has = k => k in K, R = roundsOf(k => K[k] == null ? null : K[k]), nR = countRounds(R); let rest = Object.keys(K).length;
    const take = (cond, txt2, ks) => { if (!cond) return; items.push(txt2); rest -= ks.filter(has).length; };
    take(has("mi-caddie-ref"), "各桿距離", ["mi-caddie-ref"]);
    { const a = J(K["mi-caddie-rounds"]); take(has("mi-caddie-rounds"), (a && typeof a === "object" ? Object.keys(a).length : 0) + " 場成績", ["mi-caddie-rounds", "mi-caddie-saved", "mi-src"]); }
    take(ROUNDS.some(has), nR + " 場桿弟紀錄", ROUNDS);
    { const a = J(K["mi-hist"]); take(has("mi-hist"), (a && a.rounds ? Object.keys(a.rounds).length : 0) + " 場歷史成績", ["mi-hist"]); }
    take(has("mi-caddie-view"), "桿弟規劃", ["mi-caddie-view"]);
    take(has("mi-caddie-route"), "桿弟預設路線", ["mi-caddie-route"]);
    take(has("mi-caddie-photo"), "桿弟設定", ["mi-caddie-photo"]);
    { const a = J(K["mi-caddie-log"]); take(has("mi-caddie-log"), "桿弟測試紀錄 " + (Array.isArray(a) ? a.length : 0) + " 筆", ["mi-caddie-log"]); }
    { const sw = Object.keys(K).filter(k => k.startsWith("mi-swing-")); take(sw.length > 0, "錄影設定", sw); }
    take(has("mi-theme") || has("mi-theme-cad"), "深淺色", ["mi-theme", "mi-theme-cad"].filter(has));
    if (rest > 0) items.push("其他 " + rest + " 項");
    const t = Date.parse(o.exported); return { o, K, items, date: isFinite(t) ? md(t) : "", year: isFinite(t) ? new Date(t).getFullYear() : 0 }; };
  /* 放回來：設定類直接覆蓋；桿弟的場次照每一場合併；登記了合併方式的鍵照那個方式 */
  const apply = K => { const plan = {}, P = roundsOf(get); if (ROUNDS.some(k => k in K)) { if (ROUNDS.every(k => get(k) == null)) ROUNDS.forEach(k => { if (k in K) plan[k] = K[k]; }); else Object.assign(plan, mergeRounds(P, roundsOf(k => K[k] == null ? null : K[k]))); }
    Object.keys(K).forEach(k => { if (ROUNDS.includes(k)) return; const cur = get(k), mg = MIBK.mergers[k]; plan[k] = cur != null && mg ? mg(cur, K[k]) : K[k]; });
    let bad = 0; Object.keys(plan).forEach(k => { if (plan[k] == null) return; if (!put(k, plan[k])) bad++; });
    const st = state(); if (!st.first) st.first = now(); setState(st); return { n: Object.keys(plan).length, bad }; };
  const card = host => { const box = h("div", "bk-box", host); box.id = "backup"; const row = h("div", "bk-row", box), bE = h("button", "bk-b go", row, "匯出備份"), bI = h("button", "bk-b", row, "匯入備份"), last = h("div", "bk-last", box), msg = MSG(h("div", "bk-msg", box)); bE.type = bI.type = "button";
    const fin = h("input", "", box); fin.type = "file"; fin.accept = ".json,application/json"; fin.hidden = true;
    const paintLast = () => { const t = lastT(); last.textContent = t ? "上次備份：" + md(t) : "還沒備份過"; }; paintLast();
    const say = (t, bad) => { msg.textContent = t; msg.classList.toggle("bad", !!bad); };
    bE.addEventListener("click", () => { say(""); doExport({ reason: "about" }).then(r => { if (r.ok) { paintLast(); say(r.how === "share" ? "已備份" : "已下載 " + r.name); } else say("沒有存"); }).catch(() => say("匯出失敗，再按一次", true)); });
    bI.addEventListener("click", () => { say(""); fin.value = ""; fin.click(); });
    fin.addEventListener("change", () => { const f = fin.files && fin.files[0]; if (!f) return; if (f.size > 20e6) { say("檔案太大，不是備份檔", true); return; } const rd = new FileReader(); rd.onerror = () => say("讀不到這個檔案", true); rd.onload = () => { const c = check(String(rd.result || "")); if (c.err) { say(c.err, true); return; } ASK("放回" + (c.label || "這個備份") + "？", { sub: (c.year && c.year !== new Date(now()).getFullYear() ? c.year + "/" : "") + c.date + " 匯出\n" + c.items.join("\n"), ok: "放回來", off: () => say("沒有改"), go: () => { const r = apply(c.K); say(r.bad ? "有 " + r.bad + " 項放不回去（手機空間不夠）" : "放回來了，重新載入…", !!r.bad); if (!r.bad) setTimeout(() => location.reload(), 600); } }); }; rd.readAsText(f); });
    return box; };
  /* 定期提醒：成績、設定頁打開時，距離上次備份（沒備份過就從第一次看到紀錄起）超過 N 天、而且之後有新的紀錄，底部跳一張小卡；「之後再說」隔 3 天再問 */
  let nagEl = null; const hideNag = () => { if (nagEl) { nagEl.remove(); nagEl = null; } };
  const nagDue = () => { const N = Math.max(1, +((typeof REPORT !== "undefined" && REPORT.backup_days) || 7)), sg = sigNow(); if (!sg.n) return 0; const st = state(), t = now(); let ch = false; if (!st.first) { st.first = t; ch = true; } if (ch) setState(st); const base = lastT() || st.first; if (t - base < N * DAY) return 0; if (st.sig === sg.s) return 0; if (st.snooze && t - st.snooze < 3 * DAY) return 0; return Math.floor((t - base) / DAY); };
  const nag = () => { const d = nagDue(); if (!d) return; hideNag(); nagEl = h("div", "bk-nag", document.body); nagEl.setAttribute("role", "status"); MSG(h("div", "bk-nt", nagEl), "已經 " + d + " 天沒備份了"); const row = h("div", "bk-row", nagEl), a = h("button", "bk-b go", row, "現在備份"), b = h("button", "bk-b", row, "之後再說"); a.type = b.type = "button";
    a.addEventListener("click", () => { doExport({ reason: "nag" }).then(r => { if (!r.ok) return; hideNag(); document.querySelectorAll(".bk-last").forEach(e => { e.textContent = "上次備份：" + md(lastT()); }); }); });
    b.addEventListener("click", () => { const st = state(); st.snooze = now(); setState(st); hideNag(); }); };
  const NAG_PAGES = ["index.html", "data.html", "courses.html", "about.html"];
  if (typeof REPORT !== "undefined" && NAG_PAGES.includes(REPORT.page)) { const go = () => { if (document.querySelector(".ask-bg") || document.hidden) { setTimeout(go, 1000); return; } try { nag(); } catch (e) {} }; setTimeout(go, 1200); }
  return { export: doExport, /* 「回報問題」附上成績和桿弟：和匯出的備份檔同一份 */ text: () => JSON.stringify(pack("note")), last: () => lastT() ? md(lastT()) : "", card, check, apply, mergers, nag, nagDue, SKIP, keys };
})();
window.MIBK = MIBK;
