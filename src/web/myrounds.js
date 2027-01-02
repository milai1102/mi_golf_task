/* 「成績→我的」：把這支手機上桿弟記的每一場（正式、補登；不含預覽）轉成場次卡片的資料（使用者 2026-12-16：不需要手錶，桿弟記的就是他的場次）。
   定義和 Python 的正式流程一樣：src/ingest_caddie.py（手機的紀錄 → data/raw/caddie 的格式）、src/site_round.py（只有桿弟紀錄的場次）、
   src/merge_shots.py＋src/build_db.py（每一桿的距離、罰桿、漏記）、src/report/roundlist.py（卡片）、src/report/rounds.py 的 bad_shot（失誤）。
   球場資料（標準桿、洞長、旗桿）是 build_report.py 寫進 REPORT.cc 的；tests/myrounds_node.js 和 Python（tests/myrounds_ref.py）逐洞比對。
   桿弟只保留 14 天，所以每次打開成績或桿弟頁都把轉好的存一份到 mi-caddie-rounds（不會自己清），這一份才是「我的」的來源。 */
const MYR = (() => {
  const AK = "mi-caddie-rounds", YD = 1.09361, TEMPG = 40, HAZ = { W: "下水", O1: "OB", O2: "OB" }, HZP = { W: 1, O1: 1, O2: 2 };
  const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k) || "null"); return v == null ? d : v; } catch (e) { return d; } };
  const CC = () => (typeof REPORT !== "undefined" && REPORT.cc) || null;
  const LOND = d => d > 180 ? d - 360 : d < -180 ? d + 360 : d; const distM = (a, b) => Math.hypot((a[0] - b[0]) * 111320, LOND(a[1] - b[1]) * 111320 * Math.cos(a[0] * Math.PI / 180));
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
  const bestFix = s => { /* 連續定位停住時 f 是很久以前的位置（第 4 格＝幾秒前）：超過 30 秒就不用，和 ingest_caddie.py 一樣 */ const old = s.f && s.f.length > 3 && (s.f[3] || 0) > 30 && s.g && s.g[0] != null, c = [s.g, old ? null : s.f].filter(v => v && v[0] != null); if (!c.length) return null; let v = c[0]; c.forEach(x => { const e = q => q.length > 2 && q[2] != null ? q[2] : 999; if (e(x) < e(v)) v = x; }); return [v[0], v[1]]; };
  /* 一天的紀錄 → {簡稱: data/raw/caddie 的格式}（ingest_caddie.one；分球場存） */
  const toRaw = (cc, HI, date, holes, pk) => {
    const out = {};
    Object.entries(holes).forEach(([key, v]) => {
      const [short, li, h] = key.split("|"), C = course(cc, short), L = C && C.layouts[+li]; if (!L || !v) return;
      const ck = L.cid + "_" + h, X = HI[ck], ll = X && X.H[5];
      const raw = (v.s || []).filter(x => x && typeof x === "object").map(x => Object.assign({}, x));
      /* 先決定哪幾桿的罰桿要移到下一桿、各幾桿，再一次移：連續兩桿都罰（第 2 桿 OB、第 3 桿下水）時，一邊移一邊蓋會少算一次（2026-12-27；ingest_caddie.py 同一套） */
      const mv = raw.map((s, i) => s.hz && i + 1 < raw.length && !["W", "O1", "O2"].includes(raw[i + 1].l) ? s.pen || HZP[s.hz] || 1 : 0);
      mv.forEach((n, i) => { if (n) delete raw[i].pen; }); mv.forEach((n, i) => { if (n) { raw[i + 1].l = raw[i].hz; raw[i + 1].pen = (raw[i + 1].pen || 0) + n; } });
      const shots = raw.map(s => { let fx = bestFix(s), pos = fx ? "gps" : null, drag = null;
        if (s.mv && fx && ll && s.p && s.fr === ll.slice(2).map(q => Math.floor(q + 0.5)).join(":")) { const q = pxToLl(ll, s.p[0], s.p[1]); drag = [r6(q[0]), r6(q[1])]; }
        if (!fx && ll && s.p) { fx = pxToLl(ll, s.p[0], s.p[1]); pos = "map"; }
        const o = { club: s.c, t: s.t || null }; if (fx) { o.lat = r6(fx[0]); o.lon = r6(fx[1]); o.pos = pos; }
        if (s.l) o.lie = s.l; if (s.pen) o.pen = s.pen; if (drag) o.drag = drag; if (s.ins) o.ins = 1; if (s.auto) o.auto = 1; if (s.est) o.est = 1;
        Object.keys(o).forEach(k => o[k] == null && delete o[k]); return o; });
      let pp = null; if (v.pp && Array.isArray(v.pp.p)) { let fx = bestFix(v.pp), pos = fx ? "gps" : null; if (!fx && ll) { fx = pxToLl(ll, v.pp.p[0], v.pp.p[1]); pos = "map"; } if (fx) { pp = { lat: r6(fx[0]), lon: r6(fx[1]), pos }; if (v.pp.t) pp.t = v.pp.t; if (v.pp.est) pp.est = 1; } }
      /* 臨時果嶺（使用者 2026-12-25）：在果嶺上記了位置、第一推沒幾步，離圖上的旗桿卻遠得多＝這一天的旗桿不在圖上，用開始推桿的位置；只算這一場，球場檔不動（ingest_caddie.py 同一套） */
      const pin0 = X && X.H[4], tp = pp && pp.pos === "gps" && v.steps != null && v.steps !== "" && pin0 && distM([pp.lat, pp.lon], pin0) * YD - v.steps > TEMPG ? { lat: pp.lat, lon: pp.lon } : null;
      /* 沒有圖的球場少按了幾桿：不知道漏在哪兩下之間，這一洞的碼數都不算（當成估的），總桿照填的算 */ if (C.my && v.on != null && v.on - (v.pen || 0) - shots.reduce((x, z) => x + (z.pen || 0), 0) > shots.length) shots.forEach(z => { z.est = 1; });
      const o = { on: v.on, putts: v.putts, steps: v.steps, pen: v.pen || null, st: v.st, post: pk.has(key) ? 1 : null, ed: v.ed, pp, tp, shots }; Object.keys(o).forEach(k => o[k] == null && delete o[k]);
      (out[short] = out[short] || { date, course_short: short, source: "mi-caddie", holes: {} }).holes[ck] = o;
    });
    return out;
  };
  /* 手機上的紀錄存一份到 mi-caddie-rounds（桿弟只留 14 天；這一份不自己清）。桿弟還留著的日子以桿弟為準，那一天桿弟有的球場重寫（桿弟沒有的球場不動） */
  const sync = () => {
    const cc = CC(); if (!cc) return;
    try {
      const A = J(AK, {}) || {}, S = stores(), HI = holeIdx(cc), before = JSON.stringify(A);
      Object.entries(S).forEach(([date, d]) => { const shs = new Set(Object.keys(d.holes).map(k => k.split("|")[0])); Object.keys(A).forEach(k => { const q = k.split("|"); if (q[0] === date && shs.has(q[1])) delete A[k]; });
        Object.entries(toRaw(cc, HI, date, d.holes, d.pk)).forEach(([short, r]) => { if (Object.values(r.holes).some(x => (x.on != null && x.putts != null) || (x.shots || []).length)) A[date + "|" + short] = r; }); });
      const s = JSON.stringify(A); if (s !== before) localStorage.setItem(AK, s);
    } catch (e) { console.error("MYR.sync", e); }
  };

  /* ---- 一場 → 和資料庫一樣的三張表的列（site_round.py → merge_shots.merge_round → build_db.py，只有桿弟紀錄的場次）＋場次頁、球場頁要的座標（rounds.round_gps 的「只有網站紀錄」那一段） ---- */
  const LIE = { T: "TeeBox", F: "Fairway", R: "Rough", B: "Bunker", W: "Water" };
  const fileOf = (date, name) => date + "_" + name.replace(/ /g, "_").replace(/&/g, "and") + ".csv";
  const rateOf = (cc, fname, layouts) => { const RT = cc.rate || { cards: {}, manual: {} }; if (!layouts.every(l => l in RT.cards)) return [null, null, 0]; if (fname in RT.manual) return RT.manual[fname].concat([0]);
    const cards = layouts.map(l => RT.cards[l]), ok = cards.filter(c => c[1] && c[2]); if (!ok.length) return [null, null, 0]; if (cards.length === 1 || ok[0][1] > 50) return [ok[0][1], ok[0][2], 0];
    const slope = ok.reduce((t, c) => t + c[2], 0) / ok.length; if (ok.length === cards.length && cards.length === 2) return [ok[0][1] + ok[1][1], slope, 0]; return [ok[0][1] * 2, slope, 1]; };
  const rowsOf = (cc, R) => {
    const C = course(cc, R.course_short); if (!C) return null;
    const HS = {}; cc.courses.forEach(c => { if (c.short !== R.course_short) return; c.layouts.forEach(L => L.holes.forEach(H => { HS[L.cid + "_" + H[0]] = { L, H }; })); });   /* caddie_holes()：同一個簡稱的每一筆都算，後面的蓋前面的 */
    const t0 = v => { const ts = (v.shots || []).map(s => s.t).filter(Boolean).concat(v.st ? [v.st] : []); const m = ts.length ? Math.min(...ts) : 0; return m || 9e15; };
    const done = Object.entries(R.holes).filter(([, v]) => v.putts != null && v.on != null).sort((a, b) => t0(a[1]) - t0(b[1]));
    const fname = fileOf(R.date, C.name), Hr = [], Sr = [], lays = [], pins = [], gps = [], drive = [], roles = typeof MYBAG !== "undefined" ? MYBAG.roles(cc.roles) : cc.roles || {}, woods = cc.woods || [];
    let tot = 0, par = 0, nsh = 0, adj = 0; const he = {};
    done.forEach(([k, v], i) => { const seq = i + 1, X = HS[k]; if (!X) return; const [h, p, lenM, , pin0] = X.H, pin = v.tp ? [v.tp.lat, v.tp.lon] : pin0, ll = X.H[5], st = v.on + v.putts, lname = X.L.lname || "";
      if (!lays.includes(lname)) lays.push(lname); if (pin) pins.push([pin[0], pin[1]]);
      const ms = (v.shots || []).map(s => ({ club: s.club, s: s.drag ? [s.drag[0], s.drag[1]] : s.lat != null ? [s.lat, s.lon] : null, lie: s.lie || null, pen: s.pen || 0, est: s.est }));
      const ppt = v.pp && v.pp.lat != null ? [v.pp.lat, v.pp.lon] : null;
      ms.forEach((m, j) => { const nx = ms[j + 1]; m.e = nx ? nx.s : ppt || pin || null; m.dist = m.s && m.e ? pround(distM(m.s, m.e)) : null; m.ps = m.s && pin ? pround(distM(m.s, pin)) : null; m.pe = m.e && pin ? pround(distM(m.e, pin)) : null; m.haz = nx && nx.lie ? HAZ[nx.lie] || null : null; });
      ms.forEach(m => { if (m.haz) m.dist = null; }); ms.forEach((m, j) => { if (m.est) { m.dist = null; if (j) ms[j - 1].dist = null; } });
      /* v.pen＝記成績時填的罰桿，不知道是哪一桿（ingest_caddie.py 同一套） */ const pen0 = ms.reduce((t, m) => t + m.pen, 0) + (+v.pen || 0), pen = pen0 || null, unrec = Math.max(st - ms.length - (pen || 0) - v.putts, 0);
      let fw = null; if (p >= 4 && ms.length >= 2 && ms[1].lie && ms[0].s && ms[1].s && pin) { if (ms[1].lie === "F") fw = "HIT"; else if (["R", "B", "W", "O1", "O2"].includes(ms[1].lie)) { const [y0, x0] = ms[0].s, [y1, x1] = ms[1].s, [yp, xp] = pin; fw = (xp - x0) * (y1 - y0) - (yp - y0) * (x1 - x0) > 0 ? "RIGHT" : "LEFT"; } }
      he[seq] = +v.ed || Math.max(+v.st || 0, ...(Array.isArray(v.shots) ? v.shots : Array.isArray(v.s) ? v.s : []).map(z => z && +z.t || 0)); tot += st; par += p; nsh += ms.length; adj += Math.min(st, p + 4);
      Hr.push([seq, h, lname, p, st, st - p, v.putts, "manual", unrec, pen, fw, lenM || null, lenM ? pround(lenM * YD) : null, ms.length, v.on, v.steps == null || v.steps === "" ? null : +v.steps]);
      ms.forEach((m, j) => { const nx = ms[j + 1], el = nx ? (nx.lie ? LIE[nx.lie] || "Unknown" : "Unknown") : "Green", stype = j === 0 ? "TEE" : m.ps != null && m.ps <= 55 ? "CHIP" : "APPROACH";
        Sr.push([seq, j + 1, m.club, stype, LIE[m.lie] || "Unknown", el, m.dist, m.dist != null ? pround(m.dist * YD) : null, m.ps, m.pe, "site", null, m.haz]); });
      /* 擊球路線（球洞圖上的座標）：rounds.round_gps 只有網站紀錄的那一段 */
      if (ll) { const px = q => q ? [pround(ll[2] * (q[1] - ll[1]) + ll[3] * (q[0] - ll[0]) + ll[4]), pround(ll[5] * (q[1] - ll[1]) + ll[6] * (q[0] - ll[0]) + ll[7])] : null, pinp = px(pin), cur = { n: seq, h, cid: X.L.cid, par: p, pin: pinp, shots: [] }; gps.push(cur);
        const pts = ms.map(m => px(m.s));
        ms.forEach((m, j) => { const sp = pts[j], ep = j + 1 < ms.length ? pts[j + 1] : pinp; if (!sp || !ep) return; const club = m.club || "", cat = club === cc.driver ? "d" : roles[club] === "chip" ? "c" : woods.includes(club) || club.includes("木") ? "w" : "i", yd = m.dist != null ? pround(m.dist * YD) : 0;
          cur.shots.push([m.club, cat, sp[0], sp[1], ep[0], ep[1], yd, j + 1 === ms.length ? "Green" : "", "site", m.haz || ""]);
          /* 上不上球道：這裡只看使用者記的第二桿球位；沒記的寫 null，「開球」畫圖時照球場檔的球道判斷（roundmap.js 的 onFairway） */
          if (cat === "d" && j === 0 && m.dist && !m.haz) drive.push({ hole: seq, yd, fw: ms.length > 1 && ms[1].lie ? ms[1].lie === "F" : null }); }); } });
    if (!Hr.length) return null;
    const k = Hr.length, cat = (cc.short_courses || []).includes(C.name) ? "short_course" : k === 18 ? "full_18" : k === 9 ? "nine" : "partial", [rating, slope, approx] = cat === "full_18" ? rateOf(cc, fname, lays) : [null, null, 0];
    const diff = rating ? pround(113 / slope * (adj - rating), 1) : null;
    /* rounds.round_parts：每一洞屬於哪一區（照分區名稱分組，18 洞的組合卡後九用第二個區名） */
    const bySeq = {}; Hr.forEach(x => { (bySeq[x[2]] = bySeq[x[2]] || []).push(x[0]); }), lab = {};
    Object.entries(bySeq).forEach(([ln, ss]) => { const L = (C.layouts.find(z => z.lname === ln) || {}).pl || []; ss.sort((a, b) => a - b).forEach((q, j) => { lab[q] = L.length ? (L.length === 2 && (ss.length === 18 ? j >= 9 : Hr[q - 1] && Hr[q - 1][1] > 9) ? L[1] : L[0]) : ""; }); });
    const per = Object.keys(lab).map(Number).sort((a, b) => a - b).map(q => lab[q]), groups = per.filter((x, j) => j === 0 || x !== per[j - 1]), parts = groups.length >= 2 && groups.every(Boolean) ? per : null;
    gps.sort((a, b) => a.n - b.n); drive.sort((a, b) => a.hole - b.hole);
    return { key: R.date + "|" + R.course_short, r: [fname, R.date, C.name, lays.join(" / "), cat, k, tot, par, tot - par, nsh, 1, rating, slope, approx, rating ? adj : null, diff, R.course_short], h: Hr, s: Sr,
      x: { gps: gps.length ? { holes: gps, drive } : null, parts, combo: parts ? groups.join("＋") : "", site: true, cl: {}, pins }, ed: edOf(R), he };
  };
  /* 這一場最後一次改的時間（毫秒）：每一洞的 ed（caddie.js 改了才蓋）、記成績的 st、每一桿按下去的 t 取最晚的；舊紀錄沒有 ed 就是記錄的時間 */
  const edOf = R => { let m = 0; Object.values((R && R.holes) || {}).forEach(v => { if (!v) return; m = Math.max(m, +v.ed || 0, +v.st || 0); (v.shots || []).forEach(z => { m = Math.max(m, z && +z.t || 0); }); }); return m; };
  /* 「成績」用的場次：每一洞都記好的一律自動列進來、之後改了也自動更新（使用者 2026-12-20：不要「儲存這一場」鍵；存檔裡的留著，不會因為桿弟只留 14 天就不見）。all 參數不再有用，留著不影響呼叫 */
  /* 每一場都有一個家（使用者 2026-12-23）：隔天就進打過的，不管有沒有打完；今天的在「進行中」那張卡片，全部記完才先進統計 */
  const dayStr = () => { const d = new Date(), z = v => String(v).padStart(2, "0"); return d.getFullYear() + "-" + z(d.getMonth() + 1) + "-" + z(d.getDate()); };
  /* 只記了桿、一洞成績都沒有的（算不出總桿，不進統計）：場次列表照日期列一行，點了到桿弟補 */
  const bare = () => { const cc = CC(); if (!cc) return []; sync(); const A = J(AK, {}) || {}, td = dayStr(); return Object.keys(A).filter(k => k.split("|")[0] < td && !Object.values(A[k].holes || {}).some(x => x && x.on != null && x.putts != null)).map(k => { const q = k.split("|"); return { date: q[0], short: q[1], shots: Object.values(A[k].holes || {}).reduce((t, x) => t + ((x && x.shots) || []).length, 0) }; }); };
  const rowsAll = all => { const cc = CC(); if (!cc) return []; sync(); const A = J(AK, {}) || {}, HI = holeIdx(cc); const td = dayStr(); return Object.keys(A).filter(k => k.split("|")[0] < td || complete(cc, HI, A[k])).map(k => { const R = rowsOf(cc, A[k]); if (R) R.saved = true; return R; }).filter(Boolean); };
  /* 測試用：桿弟的原始紀錄 → 場次卡片（和 Python 的 section_roundlist 比） */
  const build = (cc, raws) => typeof LOCAL === "undefined" ? [] : LOCAL.SECTIONS.rounds.f(LOCAL.makeDb(raws.map(r => rowsOf(cc, r)).filter(Boolean))).data;
  const has = () => rowsAll().length > 0;
  try { sync(); } catch (e) {}
  /* 桿弟「成績明細」的「儲存這一場」（使用者 2026-12-16）：這一場每一洞都記好成績才出現；按了就列進「成績→我的」，再按一次＝更新。
     一場要幾洞：這個球場的九洞一組（18 洞的分 OUT／IN）有兩組以上就是 18 洞（任兩組記完），只有一組就是 9 洞 */
  const VK2 = "mi-caddie-saved", savedAll = () => J(VK2, {}) || {}, saved = (date, short) => savedAll()[date + "|" + short] || null;
  const complete = (cc, HI, R) => { const C = cc && course(cc, R.course_short); if (!C) return false; const G = [];
    C.layouts.forEach(L => { for (let a = 0; a < L.holes.length; a += 9) G.push(L.holes.slice(a, a + 9).map(H => L.cid + "_" + H[0])); });
    const ok = k => { const v = R.holes[k]; return v && v.on != null && v.putts != null; };
    return G.filter(g => g.every(ok)).length >= Math.min(2, G.length); };
  const ready = (date, short) => { const cc = CC(); if (!cc) return false; sync(); const R = (J(AK, {}) || {})[date + "|" + short]; return !!R && complete(cc, holeIdx(cc), R); };
  const save = (date, short) => { if (!ready(date, short)) return false; const o = savedAll(); o[date + "|" + short] = new Date().toISOString(); try { localStorage.setItem(VK2, JSON.stringify(o)); } catch (e) {} return true; };
  return { TEMPG, sync, rowsAll, bare, rowsOf, edOf, save, saved, ready, build, toRaw, stores, holeIdx, has, AK };
})();
