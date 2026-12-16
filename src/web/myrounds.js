/* 「成績→我的」：把這支手機上桿弟記的每一場（正式、補登；不含預覽）轉成場次卡片的資料（使用者 2026-12-16：不需要手錶，桿弟記的就是他的場次）。
   定義和 Python 的正式流程一樣：src/ingest_caddie.py（手機的紀錄 → data/raw/caddie 的格式）、src/site_round.py（只有桿弟紀錄的場次）、
   src/merge_shots.py＋src/build_db.py（每一桿的距離、罰桿、漏記）、src/report/roundlist.py（卡片）、src/report/rounds.py 的 bad_shot（失誤）。
   球場資料（標準桿、洞長、旗桿）是 build_report.py 寫進 REPORT.cc 的；tests/myrounds_node.js 和 Python（tests/myrounds_ref.py）逐洞比對。
   桿弟只保留 14 天，所以每次打開成績或桿弟頁都把轉好的存一份到 mi-caddie-rounds（不會自己清），這一份才是「我的」的來源。 */
const MYR = (() => {
  const AK = "mi-caddie-rounds", SK = "mi-src", YD = 1.09361, HAZ = { W: "下水", O1: "OB", O2: "OB" }, HZP = { W: 1, O1: 1, O2: 2 };
  const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k) || "null"); return v == null ? d : v; } catch (e) { return d; } };
  const CC = () => (typeof REPORT !== "undefined" && REPORT.cc) || null;
  const distM = (a, b) => Math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * Math.cos(a[0] * Math.PI / 180));
  /* Python 的 round() 是「一半取偶數」，距離剛好 .5 的機會很小，還是照它做 */
  const pround = x => { const f = Math.floor(x), d = x - f; return d > 0.5 ? f + 1 : d < 0.5 ? f : (f % 2 === 0 ? f : f + 1); };
  const pxToLl = (ll, x, y) => { const [lat0, lon0, a, b, c, d, e, f] = ll, det = a * e - b * d; return [lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det]; };
  const r6 = v => Math.round(v * 1e6) / 1e6;
  const course = (cc, short) => cc.courses.find(c => c.short === short);
  const holeIdx = cc => { const o = {}; cc.courses.forEach(c => c.layouts.forEach(L => L.holes.forEach(H => { const k = L.cid + "_" + H[0]; if (!o[k]) o[k] = { c, L, H }; }))); return o; };

  /* 手機上的紀錄：正式（今天＋之前保留的幾天）和補登；同一天兩邊都有時同一洞以正式為主（ingest_caddie.main） */
  const stores = () => {
    const live = {}, post = {}, t = J("mi-caddie-shots", null), days = J("mi-caddie-days", {}), P = J("mi-caddie-post", {});
    [t].concat(Object.values(days || {})).forEach(d => { if (d && d.day && d.holes && !live[d.day]) live[d.day] = d; });
    Object.entries(P || {}).forEach(([k, d]) => { if (!d || d.from === "sim" || !d.holes) return; post[d.day || k] = d; });
    const out = {};
    new Set(Object.keys(live).concat(Object.keys(post))).forEach(date => {
      const a = (live[date] || {}).holes || {}, b = (post[date] || {}).holes || {}, holes = Object.assign({}, a), pk = new Set();
      Object.keys(b).forEach(k => { if (!(k in holes)) { holes[k] = b[k]; pk.add(k); } });
      out[date] = { holes, pk };
    });
    return out;
  };
  const bestFix = s => { const c = [s.g, s.f].filter(v => v && v[0] != null); if (!c.length) return null; let v = c[0]; c.forEach(x => { const e = q => q.length > 2 && q[2] != null ? q[2] : 999; if (e(x) < e(v)) v = x; }); return [v[0], v[1]]; };
  /* 一天的紀錄 → {簡稱: data/raw/caddie 的格式}（ingest_caddie.one；分球場存） */
  const toRaw = (cc, HI, date, holes, pk) => {
    const out = {};
    Object.entries(holes).forEach(([key, v]) => {
      const [short, li, h] = key.split("|"), C = course(cc, short), L = C && C.layouts[+li]; if (!L || !v) return;
      const ck = L.cid + "_" + h, X = HI[ck], ll = X && X.H[5];
      const raw = (v.s || []).filter(x => x && typeof x === "object").map(x => Object.assign({}, x));
      raw.forEach((s, i) => { if (s.hz && i + 1 < raw.length && !["W", "O1", "O2"].includes(raw[i + 1].l)) { raw[i + 1].l = s.hz; raw[i + 1].pen = s.pen || HZP[s.hz] || 1; delete s.pen; } });
      const shots = raw.map(s => { let fx = bestFix(s), pos = fx ? "gps" : null, drag = null;
        if (s.mv && fx && ll && s.p && s.fr === ll.slice(2).map(q => Math.floor(q + 0.5)).join(":")) { const q = pxToLl(ll, s.p[0], s.p[1]); drag = [r6(q[0]), r6(q[1])]; }
        if (!fx && ll && s.p) { fx = pxToLl(ll, s.p[0], s.p[1]); pos = "map"; }
        const o = { club: s.c, t: s.t || null }; if (fx) { o.lat = r6(fx[0]); o.lon = r6(fx[1]); o.pos = pos; }
        if (s.l) o.lie = s.l; if (s.pen) o.pen = s.pen; if (drag) o.drag = drag; if (s.ins) o.ins = 1; if (s.auto) o.auto = 1; if (s.est) o.est = 1;
        Object.keys(o).forEach(k => o[k] == null && delete o[k]); return o; });
      const o = { on: v.on, putts: v.putts, steps: v.steps, st: v.st, post: pk.has(key) ? 1 : null, shots }; Object.keys(o).forEach(k => o[k] == null && delete o[k]);
      (out[short] = out[short] || { date, course_short: short, source: "mi-caddie", holes: {} }).holes[ck] = o;
    });
    return out;
  };
  /* 手機上的紀錄存一份到 mi-caddie-rounds（桿弟只留 14 天；這一份不自己清）。桿弟還留著的日子以桿弟為準，整天重寫 */
  const sync = () => {
    const cc = CC(); if (!cc) return;
    try {
      const A = J(AK, {}) || {}, S = stores(), HI = holeIdx(cc), before = JSON.stringify(A);
      Object.entries(S).forEach(([date, d]) => { Object.keys(A).forEach(k => { if (k.split("|")[0] === date) delete A[k]; });
        Object.entries(toRaw(cc, HI, date, d.holes, d.pk)).forEach(([short, r]) => { if (Object.values(r.holes).some(x => x.on != null && x.putts != null)) A[date + "|" + short] = r; }); });
      const s = JSON.stringify(A); if (s !== before) localStorage.setItem(AK, s);
    } catch (e) { console.error("MYR.sync", e); }
  };
  const has = () => { const A = J(AK, {}) || {}; return Object.keys(savedAll()).some(k => k in A); };

  /* ---- 場次卡片（site_round → merge_shots → build_db → section_roundlist） ---- */
  const pstdev = a => { const m = a.reduce((x, y) => x + y, 0) / a.length; return Math.sqrt(a.reduce((x, y) => x + (y - m) * (y - m), 0) / a.length); };
  const pct = (a0, p) => { const a = a0.slice().sort((x, y) => x - y), i = (a.length - 1) * p, lo = Math.floor(i), hi = Math.min(lo + 1, a.length - 1); return a[lo] + (a[hi] - a[lo]) * (i - lo); };
  const kdeMode = a => { const n = a.length, sd = pstdev(a), iqr = pct(a, .75) - pct(a, .25), hh = Math.max(0.9 * Math.min(sd, iqr ? iqr / 1.34 : sd) * Math.pow(n, -0.2), 3);
    let best = null, peak = -1; for (let x = Math.trunc(Math.min(...a)); x <= Math.trunc(Math.max(...a)); x++) { let d = 0; for (const v of a) d += Math.exp(-0.5 * ((x - v) / hh) ** 2); if (d > peak) { best = x; peak = d; } } return best; };
  const roundOf = (cc, HI, R) => {
    const C = course(cc, R.course_short); if (!C) return null;
    const t0 = v => { const ts = (v.shots || []).map(s => s.t).filter(Boolean).concat(v.st ? [v.st] : []); const m = ts.length ? Math.min(...ts) : 0; return m || 9e15; };
    const done = Object.entries(R.holes).filter(([k, v]) => v.putts != null && v.on != null).sort((a, b) => t0(a[1]) - t0(b[1]));
    const holes = [];
    done.forEach(([k, v]) => { const X = HI[k]; if (!X || X.c.short !== R.course_short) return;
      const [h, par, lenM, lenYd, pin] = X.H, st = v.on + v.putts, pen0 = (v.shots || []).reduce((a, s) => a + (s.pen || 0), 0);
      const ms = (v.shots || []).map(s => ({ club: s.club, s: s.drag || (s.lat != null ? [s.lat, s.lon] : null), lie: s.lie, pen: s.pen || 0, est: s.est }));
      ms.forEach((m, i) => { const nx = ms[i + 1]; m.e = (nx && nx.s) || pin || null; m.dist = m.s && m.e ? pround(distM(m.s, m.e)) : null; m.ps = m.s && pin ? pround(distM(m.s, pin)) : null; m.haz = nx && nx.lie ? HAZ[nx.lie] || null : null; });
      ms.forEach(m => { if (m.haz) m.dist = null; });
      ms.forEach((m, i) => { if (m.est) { m.dist = null; if (i) ms[i - 1].dist = null; } });
      const pen = pen0 || null, miss = Math.max(st - ms.length - (pen || 0) - v.putts, 0);
      holes.push({ h, par, yd: lenM ? lenYd : null, cid: X.L.cid, pl: X.L.pl || [], st, putts: v.putts, on: v.on, pen, miss, ms: ms.map(m => ({ club: m.club, yd: m.dist != null ? pround(m.dist * YD) : null, haz: m.haz, ps: m.ps })) });
    });
    if (!holes.length) return null;
    const n = holes.length, short = cc.short_courses.includes(C.name), cat = short ? "short_course" : n === 18 ? "full_18" : n === 9 ? "nine" : "partial";
    /* 分區：同一個分區的洞照順序，18 洞的組合卡（兩個區名）後九用第二個 */
    const grp = {}; holes.forEach((x, i) => (grp[x.cid] = grp[x.cid] || []).push(i)); const lab = [];
    Object.values(grp).forEach(ix => ix.forEach((i, j) => { const L = holes[i].pl; lab[i] = L.length ? (L.length === 2 && ix.length > 9 && j >= 9 ? L[1] : L[0]) : ""; }));
    const groups = lab.filter((x, i) => i === 0 || x !== lab[i - 1]), parts = groups.length >= 2 && groups.every(Boolean) ? lab : null;
    const tot = holes.reduce((a, x) => a + x.st, 0), par = holes.reduce((a, x) => a + x.par, 0);
    return { date: R.date, course: C.name, short: R.course_short, cat, n, strokes: tot, over: tot - par, hcp: null, holes, parts, combo: parts ? groups.join("＋") : "" };
  };
  const build = (cc, raws) => {
    const HI = holeIdx(cc), R = raws.map(r => roundOf(cc, HI, r)).filter(Boolean), roles = cc.roles || {}, DRV = cc.driver, SAND = cc.sand;
    R.sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : 0);
    const dd = {}; R.filter(r => r.cat !== "short_course").forEach(r => r.holes.forEach(x => x.ms.forEach(m => { if (m.yd > 0) (dd[m.club] = dd[m.club] || []).push(m.yd); })));
    const MED = {}, MODE = {}; Object.entries(dd).forEach(([c, v]) => { if (v.length >= 15) { MED[c] = v.slice().sort((a, b) => a - b)[Math.floor(v.length / 2)]; MODE[c] = kdeMode(v); } });
    const isChip = c => roles[c] === "chip" || c === SAND;
    const bad = (ms, k) => { const { club: c, yd: d, haz, ps } = ms[k]; if (haz) return "pen"; if (isChip(c)) return k + 1 < ms.length ? "chip" : 0;
      if (d == null || !["full", "recovery"].includes(roles[c]) && c !== DRV) return 0;
      const room = ps ? ps * YD : null, m = c === DRV ? MED[c] : MODE[c] || MED[c], k_ = c === DRV ? cc.mishit : cc.success;
      if (!m) return 0; return d < k_ * m && (room == null || d < k_ * room) ? "mis" : 0; };
    const order = R.filter(r => r.cat !== "short_course"), dist = new Map();
    R.forEach(r => r.holes.forEach(x => x.ms.forEach(m => { if (m.yd != null) { const k = m.club; if (!dist.has(r)) dist.set(r, {}); (dist.get(r)[k] = dist.get(r)[k] || []).push(m.yd); } })));
    const med = (rs, c) => { const d = [].concat(...rs.map(r => (dist.get(r) || {})[c] || [])).sort((a, b) => a - b); return d.length ? [Math.round(d[Math.floor((d.length - 1) / 2)]), d.length] : null; };
    const clubs = (cc.full || []).slice(); R.forEach(r => r.holes.forEach(x => x.ms.forEach(m => { const c = m.club; if (c && !clubs.includes(c) && !isChip(c) && (roles[c] || "full") !== "practice" && m.yd != null) clubs.push(c); })));
    const recent = cc.recent || 10;
    return R.reverse().map(r => { const i = order.indexOf(r), prev = i >= 0 ? order.slice(0, i) : order;
      const holes = r.holes.map(x => [x.h, x.par, x.yd, x.ms.map((m, k) => [m.club || "?", m.yd, "site", "", m.haz || "", bad(x.ms, k)]), x.putts, false, x.st, x.pen || 0, x.on, x.miss]);
      const len = {}; r.holes.forEach((x, k) => { if (x.yd > 0) len[k + 1] = x.yd; });
      const pv = holes.map(x => x[4]).filter(v => v != null);
      return { date: r.date, course: r.course, short: r.short, tag: { short_course: "小九洞", partial: "未完成", nine: "9 洞" }[r.cat] || "", cat: { full_18: "full", short_course: "short" }[r.cat] || "partial", n: r.n, strokes: r.strokes, over: r.over, hcp: null,
        putts: pv.length ? pv.reduce((a, b) => a + b, 0) : null, est: false, holes, len, clubs: clubs.filter(c => med([r], c)).map(c => [c, med([r], c), med(prev.slice(-recent), c), med(prev, c)]), gps: null, site: true, parts: r.parts, combo: r.combo, mine: 1 }; });
  };
  /* 「我的」只列按過「儲存這一場」、而且每一洞都記好的場次（存檔裡沒按過的也留著，不會因為桿弟只留 14 天就不見） */
  const rounds = () => { const cc = CC(); if (!cc) return []; sync(); const A = J(AK, {}) || {}, S = savedAll(), HI = holeIdx(cc); return build(cc, Object.keys(A).filter(k => S[k] && complete(cc, HI, A[k])).map(k => A[k])); };
  /* 讀誰的資料：mine＝這支手機上桿弟記的、demo＝網站上的（作者的）。沒選過時：有紀錄就是 mine */
  const src = () => { let v = null; try { v = localStorage.getItem(SK); } catch (e) {} return v === "mine" || v === "demo" ? v : has() ? "mine" : "demo"; };
  const setSrc = v => { try { localStorage.setItem(SK, v); } catch (e) {} };
  try { sync(); } catch (e) {}
  /* 數據、球場頁這一版還沒換成「我的」：選了「我的」的人在那兩頁看到一行「範例」 */
  if (typeof addEventListener === "function") addEventListener("DOMContentLoaded", () => { try { const rs = document.querySelector(".rsub"); if (rs && typeof REPORT !== "undefined" && REPORT.subon && (REPORT.cc || REPORT.subon !== "index.html")) { const sw = document.createElement("div"); sw.className = "srcsw2"; sw.setAttribute("role", "tablist"); const cur = src(); [["mine", "我的"], ["demo", "範例"]].forEach(([k, t]) => { const b = document.createElement("button"); b.type = "button"; b.textContent = t; b.className = k === cur ? "on" : ""; b.setAttribute("aria-selected", k === cur ? "true" : "false"); b.addEventListener("click", () => { if (k === src()) return; setSrc(k); if (k === "mine" && REPORT.subon === "courses.html") { location.href = "index.html"; return; } offC(); if (REPORT.subon === "index.html") { sw.querySelectorAll("button").forEach(x => x.className = x === b ? "on" : ""); dispatchEvent(new Event("mi-src")); } else location.reload(); }); sw.append(b); }); rs.append(sw); offC(); } } catch (e) {} });   /* 選「我的」時「球場」先關掉（使用者 2026-12-16：自己用網頁記的成績暫時沒有球場這一頁，只有範例才有）；停在球場頁又是「我的」就回到我的場次 */
  const offC = () => { try { const a = document.querySelector('.rsub a[href="courses.html"]'); if (!a) return; const off = src() === "mine"; a.classList.toggle("off", off); if (off) { a.setAttribute("aria-disabled", "true"); a.tabIndex = -1; } else { a.removeAttribute("aria-disabled"); a.removeAttribute("tabindex"); } } catch (e) {} };
  if (typeof addEventListener === "function") addEventListener("DOMContentLoaded", () => { try { if (typeof REPORT !== "undefined" && REPORT.subon === "courses.html" && src() === "mine") location.replace("index.html"); } catch (e) {} });
  /* 「我的｜範例」放進最上面「場次｜數據｜球場」那一排的右邊（使用者 2026-12-16：描述的是這些是誰的資料，同一排比較緊湊一致） */
  if (typeof addEventListener === "function") addEventListener("DOMContentLoaded", () => { try { if (typeof REPORT === "undefined" || !REPORT.subon || REPORT.subon === "index.html" || src() !== "mine") return;
    const m = document.getElementById("main"); if (!m) return; const d = document.createElement("div"); d.className = "srcdemo"; const b = document.createElement("b"); b.textContent = "範例"; d.append(b, "這一頁還是作者的資料"); const a = document.createElement("a"); a.href = "index.html"; a.textContent = "我的場次 ›"; d.append(a); m.before(d); } catch (e) {} });
  /* 桿弟「成績明細」的「儲存這一場」（使用者 2026-12-16）：這一場每一洞都記好成績才出現；按了就列進「成績→我的」，再按一次＝更新。
     一場要幾洞：這個球場的九洞一組（18 洞的分 OUT／IN）有兩組以上就是 18 洞（任兩組記完），只有一組就是 9 洞 */
  const VK2 = "mi-caddie-saved", savedAll = () => J(VK2, {}) || {}, saved = (date, short) => savedAll()[date + "|" + short] || null;
  const complete = (cc, HI, R) => { const C = cc && course(cc, R.course_short); if (!C) return false; const G = [];
    C.layouts.forEach(L => { for (let a = 0; a < L.holes.length; a += 9) G.push(L.holes.slice(a, a + 9).map(H => L.cid + "_" + H[0])); });
    const ok = k => { const v = R.holes[k]; return v && v.on != null && v.putts != null; };
    return G.filter(g => g.every(ok)).length >= Math.min(2, G.length); };
  const ready = (date, short) => { const cc = CC(); if (!cc) return false; sync(); const R = (J(AK, {}) || {})[date + "|" + short]; return !!R && complete(cc, holeIdx(cc), R); };
  const save = (date, short) => { if (!ready(date, short)) return false; const o = savedAll(); o[date + "|" + short] = new Date().toISOString(); try { localStorage.setItem(VK2, JSON.stringify(o)); } catch (e) {} return true; };
  return { sync, rounds, save, saved, ready, build, toRaw, stores, holeIdx, src, setSrc, has, AK };
})();
