/* 新版（2026-12-18，先不上線）：成績頁的統計全部在瀏覽器裡、用這台裝置上的資料算。網站本身不放任何人的成績。
   資料（LOCAL.db()）＝匯入的歷史（mi-hist：scripts/export_personal.py 匯出、「關於 → 匯入備份」放進來）＋桿弟記的場次（myrounds.js 轉成同一種列）。
   每一個 section_xxx 都是 Python（src/report/stats.py、roundlist.py、rounds.py）同名函式的逐行翻譯：同一份資料兩邊算出來要一樣（tests/local_ref.py ＋ tests/local_node.js 逐數字比）。
   改 Python 的定義就要一起改這裡。純計算，不碰畫面（畫面在 local_ui.js）。 */
const LOCAL = (() => {
  const YD = 1.09361, MIN_N = 10, HK = "mi-hist";
  const ROLE_LABEL = { full: "全揮桿", chip: "切球桿", recovery: "救球桿", practice: "練習中" }, ROLE_ORDER = Object.keys(ROLE_LABEL);
  const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k) || "null"); return v == null ? d : v; } catch (e) { return d; } };
  const CC = () => (typeof REPORT !== "undefined" && REPORT.cc) || null;

  /* ---- 和 Python 一樣的數字處理 ---- */
  /* round(x, nd)：真的剛好在一半（二進位上精確的 .5）才取偶數，其他照精確值四捨五入（toFixed 也是照精確值） */
  const pround = (x, nd = 0) => { if (x == null || !isFinite(x)) return x; const p2 = Math.pow(2, nd + 1), t = x * p2;
    if (Number.isInteger(t) && Math.abs(t) % 2 === 1 && Math.abs(x) < 1e15) { const f = Math.pow(10, nd), lo = Math.floor(x * f), v = lo % 2 === 0 ? lo : lo + 1; return nd ? v / f : v; }
    const v = nd ? parseFloat(x.toFixed(nd)) : Math.round(x); return v === 0 ? 0 : v; };
  const pf = v => Number.isInteger(v) ? v.toFixed(1) : String(v);   /* Python 印 float：5.0 不是 5 */
  const fx = (x, nd) => pround(x, nd).toFixed(nd), fsign = (x, nd) => (x >= 0 ? "+" : "") + fx(x, nd);
  /* statistics.mean：先用 fsum 的方式精確加總 */
  const fsum = a => { const p = []; for (let x of a) { let i = 0; for (let y of p) { if (Math.abs(x) < Math.abs(y)) { const t = x; x = y; y = t; } const hi = x + y, lo = y - (hi - x); if (lo) p[i++] = lo; x = hi; } p.length = i; p.push(x); } return p.reduce((s, v) => s + v, 0); };
  const mean = a => { const n = a.length; if (!n) throw new Error("mean of empty"); return fsum(a) / n; };
  const median = a0 => { const a = a0.slice().sort((x, y) => x - y), n = a.length; if (!n) throw new Error("median of empty"); return n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2; };
  const pstdev = a => { const m = mean(a); return Math.sqrt(mean(a.map(x => (x - m) * (x - m)))); };
  const pct = (a0, p) => { const a = a0.slice().sort((x, y) => x - y), i = (a.length - 1) * p, lo = Math.floor(i), hi = Math.min(lo + 1, a.length - 1); return a[lo] + (a[hi] - a[lo]) * (i - lo); };
  const kdeMode = a => { const n = a.length, sd = pstdev(a), iqr = pct(a, .75) - pct(a, .25), hh = Math.max(0.9 * Math.min(sd, iqr ? iqr / 1.34 : sd) * Math.pow(n, -0.2), 3);
    let best = null, peak = -1; for (let x = Math.trunc(Math.min(...a)); x <= Math.trunc(Math.max(...a)); x++) { let d = 0; for (const v of a) d += Math.exp(-0.5 * ((x - v) / hh) ** 2); if (d > peak) { best = x; peak = d; } } return best; };
  const sum = a => a.reduce((s, v) => s + v, 0), cnt = (a, f) => a.reduce((s, v) => s + (f(v) ? 1 : 0), 0);
  const lgamma = x => { const g = 7, c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x); x -= 1; let a = c[0]; const t = x + g + 0.5; for (let i = 1; i < g + 2; i++) a += c[i] / (x + i); return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a); };
  const tPvalue = (t, df) => { const c = Math.exp(lgamma((df + 1) / 2) - lgamma(df / 2)) / Math.sqrt(df * Math.PI), f = x => c * Math.pow(1 + x * x / df, -(df + 1) / 2);
    const a = Math.abs(t), n = 4000, hs = 80 / n; let s = 0; for (let i = 0; i <= n; i++) s += (i === 0 || i === n ? 1 : i % 2 ? 4 : 2) * f(a + i * hs); return Math.min(1, 2 * (s * hs / 3)); };
  const erfc = x => { const z = Math.abs(x), t = 1 / (1 + 0.5 * z), r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277))))))))); return x >= 0 ? r : 2 - r; };
  const wilson = (x, n, z = 1.96) => { const p = x / n, den = 1 + z * z / n, ctr = (p + z * z / (2 * n)) / den, hw = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den; return [pround(100 * (ctr - hw)), pround(100 * (ctr + hw))]; };
  /* common.add_trend：對場次順序做線性迴歸，趨勢線＋95% 信賴帶 */
  const addTrend = (sec, unit) => { const ys = sec.data.map(d => d.v), n = ys.length, xs = ys.map((_, i) => i), mx = sum(xs) / n, my = sum(ys) / n;
    const sxx = sum(xs.map(x => (x - mx) ** 2)), b = sum(xs.map((x, i) => (x - mx) * (ys[i] - my))) / sxx, a = my - b * mx;
    const sse = sum(xs.map((x, i) => (ys[i] - a - b * x) ** 2)), se = Math.sqrt(sse / (n - 2) / sxx); if (!(n > 2)) throw new Error("trend needs 3"); const pv = se ? tPvalue(b / se, n - 2) : 0;
    let lo = 0, hi = 20; for (let k = 0; k < 40; k++) { const mid = (lo + hi) / 2; if (tPvalue(mid, n - 2) > 0.05) lo = mid; else hi = mid; }
    const sr = Math.sqrt(sse / (n - 2)), band = xs.map(x => { const w = hi * sr * Math.sqrt(1 / n + (x - mx) ** 2 / sxx); return [pround(a + b * x - w, 2), pround(a + b * x + w, 2)]; });
    sec.opts = sec.opts || {}; sec.opts.trend = { y0: pround(a, 2), y1: pround(a + b * (n - 1), 2), per10: pround(b * 10, 1), sig: pv < 0.05, unit, band };
    sec.note += ` 橫軸依場次順序等距排列。趨勢線是對場次順序做線性迴歸：每 10 場 ${fsign(b * 10, 1)}${unit}，p = ${fx(pv, 3)}；p 小於 0.05 才算統計上顯著。趨勢線畫成虛線，淡色帶狀是迴歸線的 95% 信賴帶。`;
    return sec; };

  /* ---- 資料：和 golf.db 同樣的三張表 ---- */
  const COLS = { r: ["file", "date", "course", "layouts", "category", "holes_played", "strokes", "par", "over_par", "shots_recorded", "has_putts", "rating", "slope", "rating_approx", "adj_strokes", "differential", "course_short"],
    h: ["seq", "hole", "layout", "par", "strokes", "over_par", "putts", "putts_source", "unrecorded", "penalties", "fairway", "length_m", "length_yd", "shots_recorded", "strokes_to_green", "first_putt_steps"],
    s: ["seq", "shot_no", "club", "shot_type", "start_lie", "end_lie", "distance_m", "distance_yd", "to_pin_start_m", "to_pin_end_m", "source", "watch_club", "hazard"] };
  const obj = (cols, a) => { const o = {}; cols.forEach((c, i) => { o[c] = a[i] === undefined ? null : a[i]; }); return o; };
  /* 一場＝{key, r, h, s, x}（欄位照 COLS）；mi-hist＝{v, at, rounds: {key: 一場（多一個 t：匯入的時間）}, cad} */
  const histOwn = () => { const o = J(HK, null); return o && o.rounds && typeof o.rounds === "object" ? o : { v: 1, rounds: {}, cad: null }; };
  /* 看作者的高爾夫球資料（authorview.js，使用者 2026-12-18）：只換讀的來源，這台裝置自己的資料（mi-hist、桿弟記的場次）一個字都不動 */
  const avOn = () => typeof AV !== "undefined" && AV.on() && !!AV.hist(), hist = () => (avOn() && AV.hist()) || histOwn();
  /* 匯入的歷史和桿弟記的合在一起：同一場（日期｜球場）兩邊都有時**每一洞各自取新的**（使用者 2026-12-19：只在匯入檔的場次，在桿弟改一洞，不能讓整場換成桿弟那一份、其他洞的球桿距離就不見）：
     桿弟那一洞有 ed（桿弟寫入時內容變了才蓋）而且晚於匯入檔的匯出時間（t）才用桿弟那一洞（成績、每一桿、擊球路線），否則用匯入檔那一洞；整場的總桿、推桿、桿差等由合起來的洞重算。
     所以整場都比匯入檔新（每一洞都改過）只是它的特例；沒有 ed 的舊紀錄一洞都不換。匯入的有同一場時，桿弟那一場沒按「儲存這一場」也算（已經是成績裡的一場，改了就要看得到）；匯入的沒有的照舊要按過儲存才列。 */
  const tOf = R => { const t = Date.parse(R && R.t || ""); return isFinite(t) ? t : 0; };
  const hkey = h => h[2] + "|" + h[1];
  const mergeRound = (I, R) => {
    const t = tOf(I), rs = {}; (R.h || []).forEach(h => { rs[hkey(h)] = h; }); const use = {};
    (I.h || []).forEach(h => { const q = rs[hkey(h)]; if (q && (R.he || {})[q[0]] > t) use[h[0]] = q; });
    if (!Object.keys(use).length) return I;
    const M = JSON.parse(JSON.stringify(I)), q2i = {}; Object.keys(use).forEach(a => { q2i[use[a][0]] = +a; });
    M.h = M.h.map(h => { const q = use[h[0]]; return q ? [h[0]].concat(q.slice(1)) : h; });
    M.s = M.s.filter(r => !(r[0] in use)).concat(R.s.filter(r => r[0] in q2i).map(r => [q2i[r[0]]].concat(r.slice(1)))).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const gx = (R.x && R.x.gps) || null, mx = M.x && M.x.gps ? M.x.gps : null;
    if (gx) { const keep = mx ? mx.holes.filter(g => !(g.n in use)) : [], add = gx.holes.filter(g => g.n in q2i).map(g => Object.assign({}, g, { n: q2i[g.n] })); const dk = mx ? mx.drive.filter(d => !(d.hole in use)) : [], da = (gx.drive || []).filter(d => d.hole in q2i).map(d => Object.assign({}, d, { hole: q2i[d.hole] }));
      M.x.gps = { holes: keep.concat(add).sort((a, b) => a.n - b.n), drive: dk.concat(da).sort((a, b) => a.hole - b.hole) }; }
    else if (mx) { mx.holes = mx.holes.filter(g => !(g.n in use)); mx.drive = mx.drive.filter(d => !(d.hole in use)); }
    const r = M.r, strokes = sum(M.h.map(h => h[4])), par = sum(M.h.map(h => h[3])), adj = sum(M.h.map(h => Math.min(h[4], h[3] + 4)));
    r[6] = strokes; r[7] = par; r[8] = strokes - par; r[9] = sum(M.h.map(h => h[13]));
    if (r[11] != null && r[12]) { r[14] = adj; r[15] = pround(113 / r[12] * (adj - r[11]), 1); }
    return M; };
  const allRounds = () => { const H = hist(), out = {}; Object.values(H.rounds).forEach(R => { if (R && R.r) out[R.key] = R; });
    if (!avOn()) try { if (typeof MYR !== "undefined") MYR.rowsAll(true).forEach(R => { const I = out[R.key]; if (I) out[R.key] = mergeRound(I, R); else if (R.saved) out[R.key] = R; }); } catch (e) { console.error("MYR.rowsAll", e); }
    return Object.values(out); };
  /* 照檔名排、從 1 編 round_id（和 build_db.py 一樣） */
  const makeDb = list => { const rs = list.slice().sort((a, b) => a.r[0] < b.r[0] ? -1 : a.r[0] > b.r[0] ? 1 : 0), R = [], Hs = [], S = [];
    rs.forEach((x, i) => { const rid = i + 1, r = obj(COLS.r, x.r); r.round_id = rid; r.x = x.x || {}; r.key = x.key; R.push(r);
      (x.h || []).forEach(a => { const o = obj(COLS.h, a); o.round_id = rid; Hs.push(o); }); (x.s || []).forEach(a => { const o = obj(COLS.s, a); o.round_id = rid; S.push(o); }); });
    const byId = new Map(R.map(r => [r.round_id, r])), hk = new Map(Hs.map(h => [h.round_id + "_" + h.seq, h])), sh = new Map();
    S.forEach(s => { const k = s.round_id + "_" + s.seq; if (!sh.has(k)) sh.set(k, []); sh.get(k).push(s); });
    return { R, H: Hs, S, rid: id => byId.get(id), hole: (id, seq) => hk.get(id + "_" + seq), shots: (id, seq) => sh.get(id + "_" + seq) || [], cad: (hist().cad || null) }; };
  /* 匯出檔（scripts/export_personal.py，app = "mi-golf-history"）→ mi-hist 的格式；欄位順序照檔案自己寫的 cols 對回 COLS */
  const fromFile = o => { if (!o || o.app !== "mi-golf-history" || !Array.isArray(o.rounds) || !o.cols) throw new Error("not a history file");
    const map = k => COLS[k].map(c => o.cols[k].indexOf(c)), mr = map("r"), mh = map("h"), ms = map("s"), pick = (a, m) => m.map(i => i < 0 ? null : a[i]), t = o.exported || "", rounds = {};
    o.rounds.forEach(R => { if (!R || !R.key || !Array.isArray(R.r)) return; rounds[R.key] = { key: R.key, t, r: pick(R.r, mr), h: (R.h || []).map(a => pick(a, mh)), s: (R.s || []).map(a => pick(a, ms)), x: R.x || {} }; });
    return { v: 1, at: t, rounds, cad: o.cad || null }; };
  /* 兩份歷史合併：同一場（日期｜球場）用匯入時間新的；只有一邊有的都留（不刪） */
  const mergeHist = (a, b) => { const A = a && a.rounds ? a : { rounds: {} }, B = b && b.rounds ? b : { rounds: {} }, o = Object.assign({}, A.rounds);
    Object.keys(B.rounds).forEach(k => { const x = o[k], y = B.rounds[k]; if (!x || String(y.t || "") >= String(x.t || "")) o[k] = y; });
    const newer = String(B.at || "") >= String(A.at || ""); return { v: 1, at: newer ? B.at : A.at, rounds: o, cad: (newer ? B.cad || A.cad : A.cad || B.cad) || null }; };
  let DB0 = null; const db = () => DB0 || (DB0 = makeDb(allRounds())), reset = () => { DB0 = null; };
  const byDate = (R, desc) => R.slice().sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.round_id - b.round_id) * (desc ? -1 : 1));
  const recentIds = (D, n) => new Set(byDate(D.R, true).slice(0, n).map(r => r.round_id));
  const cfg = () => { const c = CC() || {}; return { roles: c.roles || {}, DRIVER: c.driver || "", SAND: c.sand || "", FAIRWAY: c.fairway || "", full: c.full || [], RECENT: c.recent || 10, MIS: c.mishit || 0.7, SUC: c.success || 0.9, woods: c.woods || [] }; };
  const nonShort = (D, r) => r.category !== "short_course";
  const lastNo = (D, s) => { const a = D.shots(s.round_id, s.seq).filter(x => x.shot_type !== "PUTT"); return a.length ? Math.max(...a.map(x => x.shot_no)) : null; };

  /* ---- rounds.bad_shot ---- */
  const badShot = (C, shots, k, med, mode) => { const [c, d, , , hz, pin] = shots[k]; if (hz) return "pen";
    const chip = x => C.roles[x] === "chip" || x === C.SAND; if (chip(c)) return k + 1 < shots.length ? "chip" : 0;
    if (d == null || !["full", "recovery"].includes(C.roles[c]) && c !== C.DRIVER) return 0;
    const room = pin ? pin * YD : null; let m, kk; if (c === C.DRIVER) { m = med[c]; kk = C.MIS; } else { m = (mode || {})[c] || med[c]; kk = C.SUC; }
    if (!m) return 0; return d < kk * m && (room == null || d < kk * room) ? "mis" : 0; };

  /* ---- roundlist.section_roundlist ---- */
  const areaOf = r => { const cs = ((CC() || {}).courses || []).find(c => c.short === r.course_short), lay = r.layouts || "", L = cs && cs.layouts.find(z => z.lname === lay); return cs && cs.layouts.length >= 2 && L && L.holes.length >= 18 && lay.indexOf(" / ") < 0 && L.pl.length === 1 ? L.pl[0] : ""; };
  const section_roundlist = (D, targets) => { const C = cfg(), tags = { short_course: "小九洞", partial: "未完成", nine: "9 洞" }, out = [], CLUBS = C.full;
    const order = byDate(D.R.filter(r => r.category !== "short_course")).map(r => r.round_id), dist = new Map();
    D.S.forEach(s => { if (s.distance_yd != null && s.shot_type !== "PUTT") { const k = s.round_id + "|" + s.club; if (!dist.has(k)) dist.set(k, []); dist.get(k).push(s.distance_yd); } });
    const med = (rids, club) => { const d = [].concat(...rids.map(r => dist.get(r + "|" + club) || [])).sort((a, b) => a - b); return d.length ? [pround(d[Math.floor((d.length - 1) / 2)]), d.length] : null; };
    const clubTable = rid => { const i = order.indexOf(rid), prev = i >= 0 ? order.slice(0, i) : order; return CLUBS.filter(c => med([rid], c)).map(c => [c, med([rid], c), med(prev.slice(-C.RECENT), c), med(prev, c)]); };
    const dd = new Map(); D.S.forEach(s => { const r = D.rid(s.round_id); if (r.category !== "short_course" && s.distance_yd > 0 && s.shot_type !== "PUTT") { if (!dd.has(s.club)) dd.set(s.club, []); dd.get(s.club).push(s.distance_yd); } });
    const MED = {}, MODE = {}; dd.forEach((v, c) => { if (v.length >= 15) { MED[c] = v.slice().sort((a, b) => a - b)[Math.floor(v.length / 2)]; MODE[c] = kdeMode(v); } });
    byDate(D.R, true).forEach(r => { const holes = D.H.filter(h => h.round_id === r.round_id).sort((a, b) => a.seq - b.seq).map(h => {
        const shots = D.shots(r.round_id, h.seq).filter(s => s.shot_type !== "PUTT").sort((a, b) => a.shot_no - b.shot_no).map(s => [s.club, s.distance_yd, s.source, s.watch_club, s.hazard, s.to_pin_start_m]);
        return [h.hole, h.par, h.length_yd, shots.map(([c, d, sr, wc, hz], k) => [c || "?", d, sr === "site" ? sr : "", wc || "", hz || "", badShot(C, shots, k, MED, MODE)]), h.putts, h.putts_source === "estimated", h.strokes, h.penalties || 0, h.strokes_to_green, h.unrecorded || 0]; });
      const pv = holes.map(x => x[4]).filter(v => v != null), len = {}; D.H.filter(h => h.round_id === r.round_id && h.length_yd > 0).forEach(h => { len[h.seq] = pround(h.length_yd); });
      out.push({ date: r.date, course: r.course, short: r.course_short, area: areaOf(r), tag: tags[r.category] || "", cat: { full_18: "full", short_course: "short" }[r.category] || "partial", n: r.holes_played, strokes: r.strokes, over: r.over_par, hcp: r.differential,
        putts: pv.length ? sum(pv) : null, est: holes.some(x => x[5]), holes, len, clubs: clubTable(r.round_id), gps: r.x.gps || null, site: !!r.x.site, parts: r.x.parts || null, combo: r.x.combo || "" }); });
    const T = targets || {}, note = "由新到舊排列，預設只列完整打完 18 洞的場次，上方按鈕可加入未打完與短球場的場次。每張卡片的柱子是每一洞超出標準桿幾桿（Par 是一小段綠色、Birdie 是往下的藍色），下面的紅點是三推以上的洞；" + (T.putts != null ? "綠色的數字代表達到目標（總桿 " + T.score + "、推桿 " + T.putts + "、三推 " + T.three + " 洞、爆桿 " + T.blow + " 洞以下）。" : "") + "點任一場看計分卡與細節。擊球欄是被手錶記錄到的擊球，依序為球桿與距離（碼）。沒有手錶紀錄的洞，推桿數由「總桿 − 記錄擊球 − 罰桿」推算。";
    return { id: "rounds", title: "場次", note, kind: "roundlist", data: out, targets: T, table: { head: [], rows: [] } }; };

  /* ---- stats.section_chip_once ---- */
  const CHIP_MAX_YD = 60;
  const section_chip_once = D => { const C = cfg(), recent = recentIds(D, C.RECENT), holes = new Map();
    D.S.forEach(s => { const r = D.rid(s.round_id); if (r.category === "short_course" || s.shot_type === "PUTT" || s.start_lie === "Green" || s.start_lie === "Bunker" || s.start_lie == null || s.to_pin_start_m == null || !(s.to_pin_start_m * YD <= CHIP_MAX_YD)) return;
      const h = D.hole(s.round_id, s.seq), k = s.round_id + "_" + s.seq; if (!holes.has(k)) holes.set(k, { rid: s.round_id, a: [] }); holes.get(k).a.push([s.shot_no, s.end_lie, h.strokes - s.shot_no - (h.penalties || 0), lastNo(D, s)]); });
    const res = { false: [], true: [] };
    holes.forEach(({ rid, a }) => { a.sort((x, y) => x[0] - y[0]); const [no, el, , last] = a[0]; res[recent.has(rid)].push(a.length > 1 ? 1 : no === last && el === "Green" ? 0 : 2); });
    const cols = [[false, "過去"], [true, "最近 " + C.RECENT + " 場"]].map(([k, label]) => { const a = res[k], x = cnt(a, v => v === 0), [lo, hi] = wilson(x, a.length);
      return { label, n: a.length, x, top: `95% 信賴區間 ${lo}–${hi}%`, sub: a.length + " 洞", p: [0, 1, 2].map(q => pround(100 * cnt(a, v => v === q) / a.length, 1)) }; });
    const [n1, x1] = [cols[0].n, cols[0].x], [n2, x2] = [cols[1].n, cols[1].x], pp = (x1 + x2) / (n1 + n2), z = (x2 / n2 - x1 / n1) / Math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)), pv = erfc(Math.abs(z) / Math.SQRT2);
    if (!isFinite(z)) throw new Error("chip_once: no data");
    const labels = ["一次上果嶺", "切了兩次以上", "其他"];
    const note = `對象：每一洞第一次在離旗桿 ${CHIP_MAX_YD} 碼內、不在果嶺也不在沙坑的擊球，不分球桿。不含中油短球場。「一次上果嶺」＝這一洞只記錄到這一次切球，而且落點在果嶺。「其他」是落點不在果嶺。限制：手錶沒偵測到的第二次切球看不出來，所以這個比例會偏高。兩個時期「一次上果嶺」比例的差異：雙比例 z 檢定 z = ${fx(z, 2)}，p = ${fx(pv, 2)}（p 小於 0.05 才算統計上顯著）。過去不包含最近 ${C.RECENT} 場。`;
    const table = { head: ["時期", "洞數"].concat(labels, ["一次上果嶺的 95% 信賴區間"]), rows: cols.map(c => [c.label, c.n].concat(c.p.map(v => pf(v) + "%"), [c.top.replace("95% 信賴區間 ", "")])) };
    cols.forEach(c => { c.v = c.p[0]; [c.lo, c.hi] = wilson(c.x, c.n); });
    const verdict = `${fx(cols[0].p[0], 0)}% → ${fx(cols[1].p[0], 0)}%` + (pv < 0.05 ? "（差異達統計顯著）" : `（差異未達統計顯著，p = ${fx(pv, 2)}）`);
    return { id: "chip-once", title: "切球一次上果嶺的比例", note, kind: "rate", data: { cols, verdict }, table }; };

  /* ---- stats.section_club_distance ---- */
  const BAD_CLUB = new Set(["", "Putter", "已刪除球桿", "未知球桿"]);
  const section_club_distance = D => { const C = cfg(), roles = C.roles, role = c => roles[c] || "full", recent = recentIds(D, 10), by = new Map(), byR = new Map();
    const push = (m, k, v) => { if (!m.has(k)) m.set(k, []); m.get(k).push(v); };
    D.S.forEach(s => { if (s.shot_type === "PUTT" || s.shot_type == null || s.distance_yd == null || s.club == null || BAD_CLUB.has(s.club)) return; const club = s.club, st = s.shot_type, ex = ["full", "practice"].includes(role(club)) && ["CHIP", "RECOVERY"].includes(st);
      if (recent.has(s.round_id) && !ex) push(byR, club, s.distance_yd); if (ex) return; push(by, club, s.distance_yd); });
    const data = [], skipped = [];
    by.forEach((a, club) => { if (a.length < MIN_N) { skipped.push(`${club}（${a.length} 桿）`); return; }
      data.push({ club, role: role(club), group: ROLE_LABEL[role(club)], n: a.length, pts: a.slice().sort((x, y) => x - y), p5: pround(pct(a, .05)), p95: pround(pct(a, .95)), p10: pround(pct(a, .1)), q1: pround(pct(a, .25)), med: pround(pct(a, .5)),
        q3: pround(pct(a, .75)), p90: pround(pct(a, .9)), mean: pround(mean(a)), mode: kdeMode(a), min: Math.min(...a), max: Math.max(...a) }); });
    data.sort((a, b) => ROLE_ORDER.indexOf(a.role) - ROLE_ORDER.indexOf(b.role) || b.med - a.med);
    const total = sum([...by.values()].map(a => a.length)), totalR = sum([...byR.values()].map(a => a.length));
    data.forEach(d => { d.share = pround(100 * d.n / total); d.success = pround(100 * cnt(d.pts, v => v >= C.SUC * d.mode) / d.n); const rc = byR.get(d.club) || [];
      if (!totalR) throw new Error("division by zero"); d.share10 = pround(100 * rc.length / totalR); d.success10 = rc.length >= MIN_N ? pround(100 * cnt(rc, v => v >= C.SUC * d.mode) / rc.length) : null; });
    let note = "切球桿的成功率是另一種定義：每一洞第一次在離旗桿 60 碼內切球，只切一次就上果嶺的比例，不分球桿，整組共用一個數字（細節見第二頁「切球一次上果嶺的比例」）。近 10 場的兩列只算最近 10 場，箭頭代表和全部場次相比升或降 3 個百分點以上；近 10 場不到 10 桿的球桿不算成功率。使用率＝該桿佔全部擊球的比例。成功率＝該桿打到眾數的 90% 以上的比例。粗體數字是眾數（最常打出的距離，由核密度估計的最高點求得），細線旁的小字是中位數。平均會被打壞的球拉低，所以不標在圖上。色條每格 10 碼，顏色是球落在該距離的機率（以該桿最高的一格為紅）。色條只畫成功的範圍（眾數的 90% 以上，到第 95 百分位為止），彩色的點是成功的球，灰點是沒成功的球。每洞最後一筆被記錄的擊球，Garmin 不知道落點，會當成打到旗桿，所以那一桿的距離其實是「擊球點到旗桿」的距離。球桿用途依 data/club_roles.csv 分組：全揮桿的桿子排除切球與救球，切球桿與救球桿則全部計入，所以三組的距離不能互相比較。";
    if (skipped.length) note += ` 樣本不足 ${MIN_N} 桿未列入：${skipped.join("、")}。`;
    const cols = [["club", "球桿"], ["share", "使用率 %"], ["share10", "近 10 場使用率 %"], ["success", "成功率 %"], ["success10", "近 10 場成功率 %"], ["n", "桿數"], ["mode", "眾數"], ["p5", "5%"], ["q1", "25%"], ["med", "中位數"], ["q3", "75%"], ["p95", "95%"], ["mean", "平均"]];
    if (data.some(d => d.role === "chip")) { const [past, rec] = section_chip_once(D).data.cols; data.forEach(d => { if (d.role === "chip") { d.success = pround(100 * (past.x + rec.x) / (past.n + rec.n)); d.success10 = pround(rec.v); d.grouped = true; } }); }
    if (!data.length) throw new Error("no clubs");
    const table = { head: cols.map(c => c[1]), rows: data.map(d => cols.map(([k]) => d[k] == null ? "—" : d[k])) };
    return { id: "club-distance", title: "各球桿擊球距離（碼）", note, kind: "box", data, table }; };

  /* ---- stats.section_score_trend、section_handicap ---- */
  const section_score_trend = D => { const rows = byDate(D.R.filter(r => r.category === "full_18")), data = rows.map((r, i) => { const last = rows.slice(Math.max(0, i - 4), i + 1).map(x => x.strokes);
      return { date: r.date, course: r.course, v: r.strokes, measured: true, extra: "+" + r.over_par, avg: last.length >= 3 ? pround(mean(last), 1) : null }; });
    const sec = { id: "score-trend", title: "總桿的變化", note: "只列完整打完 18 洞的場次，不含中油短球場與未打完的場次。折線是最近 5 場的移動平均。", kind: "trend", data, table: { head: ["日期", "球場", "總桿", "超出標準桿", "近 5 場平均"], rows: data.map(d => [d.date, d.course, d.v, d.extra, d.avg || ""]) }, opts: { unit: " 桿", step: 5, plain: true } };
    return addTrend(sec, " 桿"); };
  const hcpIndex = diffs => { const d = diffs.slice(-20).sort((a, b) => a - b), n = d.length; if (n < 3) return null;
    const T = { 3: [1, -2.0], 4: [1, -1.0], 5: [1, 0], 6: [2, -1.0] }, [k, adj] = T[n] || [n <= 8 ? 2 : n <= 11 ? 3 : n <= 14 ? 4 : n <= 16 ? 5 : n <= 18 ? 6 : n === 19 ? 7 : 8, 0]; return pround(sum(d.slice(0, k)) / k + adj, 1); };
  const section_handicap = D => { const rows = byDate(D.R.filter(r => r.category === "full_18" && r.differential != null)), diffs = [], data = rows.map(r => { diffs.push(r.differential); return { date: r.date, course: r.course, v: r.differential, measured: true, extra: r.strokes + " 桿", avg: hcpIndex(diffs) }; });
    if (!data.length) throw new Error("no handicap"); const now = data[data.length - 1].avg;
    const note = "每一個點是那一場的差點微分：(總桿 − 球場難度) × 113 ÷ 坡度，數字越低代表打得越好，而且已經把球場的難易算進去，不同球場可以互相比較。折線是差點指數：最近 20 場裡最好的 8 場取平均（場數不足時照世界差點系統的對照表）。球場難度與坡度來自 Garmin。近似的地方：每洞最多算到標準桿 +4（正式規則是淨 Double Bogey）；前九後九分開記的球場把兩個半場的難度相加；Long Bien 缺一個半場的難度，用另一個半場的兩倍代替。";
    return { id: "handicap", title: "差點：目前 " + (now == null ? "None" : pf(now)), note, kind: "trend", data, table: { head: ["日期", "球場", "總桿", "球場難度", "坡度", "本場差點", "差點指數"], rows: data.map((d, i) => [d.date, d.course, rows[i].strokes, pround(rows[i].rating, 1), pround(rows[i].slope), d.v, d.avg || ""]) },
      opts: { unit: "", step: 5, plain: true, line: "差點指數", dot: "每一場的差點" } }; };

  /* ---- stats.section_score_pair、section_putt_count ---- */
  const TGT = () => (typeof REPORT !== "undefined" && REPORT.targets) || {};   /* 個人目標：data/config.json 的 targets，預設沒有（2026-12-18：網站上不放作者個人的目標） */
  const holesNS = D => D.H.filter(h => D.rid(h.round_id).category !== "short_course");
  const section_score_pair = D => { const C = cfg(), RN = C.RECENT, recent = recentIds(D, RN), rows = holesNS(D).map(h => [h.round_id, Math.min(h.par, 5), h.over_par]);
    const nFull = cnt(D.R, r => r.category === "full_18"), per = {}; D.H.forEach(h => { if (D.rid(h.round_id).category === "full_18") { const p = Math.min(h.par, 5); per[p] = (per[p] || 0) + 1; } });
    const groups = [], trows = [];
    [[3, "三桿洞"], [4, "四桿洞"], [5, "五桿洞"]].forEach(([par, name]) => { const old = rows.filter(x => x[1] === par && !recent.has(x[0])).map(x => x[2]), nw = rows.filter(x => x[1] === par && recent.has(x[0])).map(x => x[2]);
      if (!nFull || !(par in per)) throw new Error("score_pair: no full rounds"); const mo = mean(old), mn = mean(nw), k = per[par] / nFull;
      groups.push({ label: name, old: pround(mo, 2), new: pround(mn, 2), foot: [fx(k, 0) + " 洞", `${fx(mo * k, 1)} → ${fx(mn * k, 1)} 桿`] }); trows.push([name, old.length, nw.length, pround(mo, 2), pround(mn, 2), pround(k, 1), pround(mo * k, 1), pround(mn * k, 1)]); });
    const note = `柱子是每洞平均超出標準桿幾桿：淡色是過去，實色是最近 ${RN} 場，過去不包含最近 ${RN} 場。不含中油短球場；六桿洞併入五桿洞。目標線：每洞都打 Bogey 就是總桿 90。每場合計＝每洞平均 × 一場平均有幾個這種洞。`;
    return { id: "score-par", title: "各洞型每洞平均超出標準桿幾桿", note, kind: "pair", data: { groups, mode: "over", step: 0.5, target: TGT().over != null ? TGT().over : null, targetLabel: TGT().over != null ? "目標：每洞超出 " + TGT().over + " 桿" : "", foot: [["每場有", 38], ["每場合計丟", 55]] },
      table: { head: ["洞型", "過去洞數", "近期洞數", "過去每洞", "近期每洞", "每場幾洞", "過去每場合計", "近期每場合計"], rows: trows } }; };
  const section_putt_count = D => { const C = cfg(), RN = C.RECENT, recent = recentIds(D, RN), rows = holesNS(D).filter(h => h.putts != null), old = rows.filter(h => !recent.has(h.round_id)).map(h => h.putts), nw = rows.filter(h => recent.has(h.round_id)).map(h => h.putts);
    if (!old.length || !nw.length) throw new Error("putt_count: need past and recent"); const groups = [], trows = [];
    [["一推", p => p === 1], ["兩推", p => p === 2], ["三推以上", p => p >= 3]].forEach(([name, t]) => { const vo = 18 * cnt(old, t) / old.length, vn = 18 * cnt(nw, t) / nw.length; groups.push({ label: name, old: pround(vo, 1), new: pround(vn, 1) }); trows.push([name, pround(vo, 1), pround(vn, 1)]); });
    const ao = mean(old), an = mean(nw);
    const note = `把每一洞依推桿數分成一推、兩推、三推以上，換算成 18 洞裡各有幾洞。淡色是過去，實色是最近 ${RN} 場，過去不包含最近 ${RN} 場。不含中油短球場。沒有手錶紀錄的洞，推桿數由「總桿 − 記錄擊球 − 罰桿」推算，上限 3 推。每洞平均推桿：過去 ${fx(ao, 2)}，最近 ${RN} 場 ${fx(an, 2)}。`;
    return { id: "putt-count", title: "推桿：18 洞裡一推、兩推、三推各幾洞", note, kind: "pair", data: { groups, mode: "holes", step: 3, unit: " 洞", foot: [], legendNote: `每場推桿：${fx(ao * 18, 1)} → ${fx(an * 18, 1)}` + (TGT().putts ? `（目標 ${TGT().putts} 以下）` : "") },
      table: { head: ["", "過去（洞）", `最近 ${RN} 場（洞）`], rows: trows.concat([["每洞平均推桿", pround(ao, 2), pround(an, 2)]]) } }; };

  /* 各頁有哪些圖、每一張至少要幾場才畫得出來（不夠就寫「再記 N 場就會出現」）。need(D) 回傳還差幾場，0＝夠了 */
  const nRounds = (D, f) => cnt(D.R, f || (r => r.category !== "short_course"));
  const SECTIONS = {
    rounds: { f: section_roundlist, need: D => Math.max(0, 1 - D.R.length) },
    "club-distance": { f: section_club_distance, need: D => Math.max(0, 3 - nRounds(D)) },
    "score-trend": { f: section_score_trend, need: D => Math.max(0, 3 - nRounds(D, r => r.category === "full_18")) },
    handicap: { f: section_handicap, need: D => Math.max(0, 3 - nRounds(D, r => r.category === "full_18" && r.differential != null)) },
    "score-par": { f: section_score_pair, need: D => Math.max(0, (cfg().RECENT + 1) - nRounds(D)) },
    "putt-count": { f: section_putt_count, need: D => Math.max(0, (cfg().RECENT + 1) - nRounds(D)) },
    "chip-once": { f: section_chip_once, need: D => Math.max(0, (cfg().RECENT + 1) - nRounds(D)) } };
  const reg = (id, f, need) => { SECTIONS[id] = { f, need }; };
  return { db, reset, makeDb, hist, histOwn, avOn, fromFile, mergeHist, allRounds, COLS, HK, SECTIONS, reg, cfg, byDate, recentIds, nRounds, holesNS, lastNo, badShot,
    U: { pround, pf, fx, fsign, mean, median, pstdev, pct, kdeMode, sum, cnt, tPvalue, erfc, wilson, addTrend, hcpIndex, YD, MIN_N, ROLE_LABEL, ROLE_ORDER } };
})();
if (typeof window !== "undefined") window.LOCAL = LOCAL;
