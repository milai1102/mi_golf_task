/* 從成績打開桿弟（使用者 2026-12-19）：成績 → 場次明細「在桿弟看這一場」帶 #open=日期|球場簡稱（|分區名|洞號：從那一洞開始）到桿弟頁，這裡把那一場放回桿弟的紀錄，桿弟就切到那一天、那座球場、第 1 洞。
   任何一場都能打開，不限 14 天：
   ① 桿弟本地（正式、補登，14 天內）已經有這一場：直接用，不轉換、不蓋改的時間（ed）。
   ② 沒有：先看成績頁現在用的那一份（和 local.js allRounds 同一個規則：桿弟的 mi-caddie-rounds 比匯入的 mi-hist 新才用它，否則用匯入的），
      轉成桿弟的紀錄格式放進「補登」（mi-caddie-post）：每洞的幾 ON、推桿、步數照放；有位置的桿放 GPS（f）、p 先放 [0,0]，桿弟載入球場後自己照圖框算（和 caddie.js reframeAll 同一條路），沒有位置的桿不亂放。
      這是 myrounds.js toRaw（桿弟 → 場次紀錄）的反方向，欄位定義要一致。
   ③ 重新打開的那一天記在 mi-caddie-keep，caddie.js 清 14 天以前的紀錄時跳過它；桿弟改過就照平常蓋 ed、成績頁自動換成新的那一份。打開不算修改。
   ④ 看作者的高爾夫球資料（AV 開著）時改用預覽：轉好的洞放進另一個鍵 mi-caddie-avview（另外存、不算成績；mi-caddie-view 是自己的規劃，不能蓋掉），不碰自己的正式、補登、keep、規劃。
   純函式放在 REOPEN，不碰畫面；球場對不上時回傳 msg，由桿弟寫一句訊息並停在選球場。 */
const REOPEN = (() => {
  const K = { keep: "mi-caddie-keep", post: "mi-caddie-post", live: "mi-caddie-shots", days: "mi-caddie-days", mode: "mi-caddie-mode", sel: "mi-caddie", start: "mi-caddie-start", combo: "mi-caddie-combo", rounds: "mi-caddie-rounds", hist: "mi-hist", view: "mi-caddie-view", av: "mi-caddie-avview", nine: "mi-caddie-nine" };
  const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k) || "null"); return v == null ? d : v; } catch (e) { return d; } };
  const put = (k, v) => { localStorage.setItem(k, JSON.stringify(v)); };
  const p2 = v => String(v).padStart(2, "0");
  const todayStr = () => { const d = new Date(); return d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate()); };
  const pxToLl = (ll, x, y) => { const [lat0, lon0, a, b, c, d, e, f] = ll, det = a * e - b * d; return [lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det]; };
  const llToPx = (ll, lat, lon) => [Math.round(ll[2] * LOND(lon - ll[1]) + ll[3] * (lat - ll[0]) + ll[4]), Math.round(ll[5] * LOND(lon - ll[1]) + ll[6] * (lat - ll[0]) + ll[7])];
  const r6 = v => Math.round(v * 1e6) / 1e6;
  const HZ = { "下水": "W", "OB": "O1" }, HZP = { W: 1, O1: 1, O2: 2 };
  const kept = () => { const a = J(K.keep, []); return Array.isArray(a) ? a : []; };
  const CC = () => (typeof REPORT !== "undefined" && REPORT.cc) || null;
  const ccHole = (cid, h) => { const cc = CC(); if (!cc) return null; for (const c of cc.courses) for (const L of c.layouts) if (String(L.cid) === String(cid)) { const H = L.holes.find(x => String(x[0]) === String(h)); return H ? H[5] : null; } return null; };
  const frSig = ll => ll.slice(2).map(q => Math.floor(q + 0.5)).join(":");
  const hasShort = (o, short) => !!(o && o.holes && Object.keys(o.holes).some(k => k.split("|")[0] === short));
  const layoutOf = (E, cid) => E.layouts.findIndex(L => String(L.cid) === String(cid));

  /* 桿弟記的那一場（mi-caddie-rounds 的格式，myrounds.js toRaw 的輸出）→ 桿弟存的洞 */
  const holesFromRounds = (E, short, R) => {
    const out = {}; let miss = 0;
    Object.entries(R.holes || {}).forEach(([ck, v]) => {
      const [cid, h] = ck.split("_"), j = layoutOf(E, cid); if (j < 0 || !v) { miss++; return; }
      const ll = ccHole(cid, h), raw = v.shots || [], s = raw.map(x => {
        const o = { c: x.club || null, t: x.t || 0, p: [0, 0] };
        if (x.lat != null && x.lon != null) o.f = [x.lat, x.lon, 5, 1];
        if (x.drag && ll) { o.p = llToPx(ll, x.drag[0], x.drag[1]); o.mv = 1; o.fr = frSig(ll); if (!o.f) o.f = [x.drag[0], x.drag[1], 5, 1]; }
        if (x.lie) o.l = x.lie; if (x.pen) o.pen = x.pen; if (x.ins) o.ins = 1; if (x.auto) o.auto = 1; if (x.est) o.est = 1;
        return o; });
      s.forEach((o, i) => { const n = s[i + 1]; if (n && HZP[n.l]) { o.hz = n.l; o.pen = n.pen || HZP[n.l]; delete n.l; delete n.pen; } });
      const hv = { s, pen: +v.pen || 0, putts: v.putts != null ? v.putts : null, on: v.on != null ? v.on : null, steps: v.steps != null ? v.steps : null }; if (v.st) hv.st = v.st; if (v.tp && v.tp.lat != null) hv.tp = [v.tp.lat, v.tp.lon]; if (v.ed) hv.ed = v.ed; if (v.pp && v.pp.lat != null) { /* 自己新增的球場沒有圖框：先放 [0,0]，桿弟照 GPS 算 */ hv.pp = { p: ll ? llToPx(ll, v.pp.lat, v.pp.lon) : [0, 0], f: [v.pp.lat, v.pp.lon, 5, 1], t: v.pp.t || 0 }; if (ll) hv.pp.fr = frSig(ll); if (v.pp.est) hv.pp.est = 1; }
      out[`${short}|${j}|${h}`] = hv; });
    return { holes: out, miss }; };

  /* 場次檔的分區名是 Garmin 的英文（「Bombax Golf Country Club ~ Mountain」），球場資料裡的分區名是中文（青山）；對不上就整場打不開（斑芝花，使用者 2026-12-20）。
     這裡照 rounds.py layout_labels 的規則（~ 後面、+ 前面、/ 分前後九、尾巴的 Left／Right 不算）把英文換成區名，再用區名找分區；整場有每洞的區名（x.parts）就優先用它 */
  const ZH = { East: "東", West: "西", South: "南", North: "北", Center: "中", Mountain: "青山", Lake: "綠水", Left: "左", Right: "右", Arnold: "阿諾", Palmer: "帕瑪" };
  const labelsOf = ln => { if (String(ln).indexOf("~") < 0) return []; const suf = String(ln).split("~")[1].split("+")[0].trim();
    return suf.split("/").map(part => { let w = part.trim().split(/\s+/).filter(Boolean); if (w.length > 1 && (w[w.length - 1] === "Left" || w[w.length - 1] === "Right")) w = w.slice(0, -1); return w.every(x => ZH[x]) ? w.map(x => ZH[x]).join("") : w.join(" "); }); };
  const areaLayout = (C, lname, seq, parts) => {
    let L = C.layouts.find(z => z.lname === lname || (z.pl || []).includes(lname)); if (L) return L;
    const labs = labelsOf(lname), want = (parts && parts[seq - 1]) || (labs.length === 2 && seq > 9 ? labs[1] : labs[0]);
    return want ? C.layouts.find(z => z.label === want || (z.pl || []).includes(want)) || null : null; };

  /* 匯入的歷史（mi-hist 的一場：{r, h, s, x}，欄位照 local.js COLS）→ 桿弟存的洞。有位置的桿來自 x.gps（球洞圖上的像素），沒有就只放每洞的成績 */
  const holesFromHist = (E, short, date, R) => {
    const out = {}; let miss = 0; const cc = CC(), C = cc && cc.courses.find(c => c.short === short), parts = (R.x || {}).parts, gps = ((R.x || {}).gps || {}).holes || [], base = Date.parse(date + "T08:00:00+08:00") || 0;
    (R.h || []).forEach(row => {
      const [seq, h, lname, , strokes, , putts, , , pen, , , , , stg, steps] = row; if (strokes == null) return;
      let j = -1; const Lc = C && areaLayout(C, lname, seq, parts); if (Lc) j = layoutOf(E, Lc.cid);
      if (j < 0 && E.layouts.length === 1) j = 0; if (j < 0) { miss++; return; }
      const G = gps.find(g => g.n === seq), ll = G && ccHole(G.cid, G.h), s = [], rw = (R.s || []).filter(z => z[0] === seq && z[3] !== "PUTT").sort((a, b) => a[1] - b[1]);
      if (G && ll) G.shots.forEach((x, i) => { const [club, , sx, sy, , , , , , haz] = x; if (sx == null) return; const q = pxToLl(ll, sx, sy), o = { c: club || null, t: base + (seq * 12 + i) * 60000, p: [0, 0], f: [r6(q[0]), r6(q[1]), 5, 1] }; if (rw.length === G.shots.length && rw[i][7] != null) { o.dy = rw[i][7]; o.tp = rw[i][8]; } if (HZ[haz]) { o.hz = HZ[haz]; o.pen = HZP[o.hz]; } s.push(o); });
      const hv = { s, pen: Math.max(0, (+pen || 0) - s.reduce((t, o) => t + (o.pen || 0), 0)), putts, on: stg != null ? stg : strokes - (putts || 0), steps: steps != null ? steps : null, sq: seq }; /* sq＝這一場第幾洞：沒有每一桿的場次也知道先打哪一區 */ /* 這一天的旗桿不在圖上的位置（臨時果嶺）：匯入的場次把那一天的旗桿寫在 pin */ if (G && ll && Array.isArray(G.pin)) { const q = pxToLl(ll, G.pin[0], G.pin[1]); hv.tp = [r6(q[0]), r6(q[1])]; } out[`${short}|${j}|${h}`] = hv; });
    return { holes: out, miss }; };

  /* 這一場該用哪一份：和 local.js allRounds 一樣，桿弟存的（mi-caddie-rounds）比匯入的（mi-hist）新才用它 */
  const pickSource = (date, short) => {
    const key = date + "|" + short, A = J(K.rounds, {}) || {}, Hh = J(K.hist, {}) || {}, I = (Hh.rounds || {})[key], R = A[key], t = I ? Date.parse(I.t || "") : 0;
    const ed = R && typeof MYR !== "undefined" ? MYR.edOf(R) : 0;
    if (R && (!I || ed > (isFinite(t) ? t : 0))) return { kind: "rounds", R };
    if (I) return { kind: "hist", R: I };
    if (R) return { kind: "rounds", R };
    return null; };

  /* 桿弟存的那一天（正式今天、之前的天、補登）：這座球場有洞就用它 */
  const storeOf = (date, short) => {
    const live = J(K.live, null), days = J(K.days, {}) || {}, post = J(K.post, {}) || {}, L = live && live.day === date ? live : days[date];
    if (hasShort(L, short)) return "live"; if (hasShort(post[date], short)) return "post"; return null; };

  /* 打開那一場：寫好桿弟的紀錄、球場、分區、模式。kind："add"＝從桿弟補登一場（按鍵寫「補登 M/D」），其他＝過去的比賽（「過去 M/D」，從成績打開、或桿弟選「過去的比賽」）。回傳 { ok, msg } */
  const avOn = () => { try { return typeof AV !== "undefined" && AV.on() && !!AV.hist(); } catch (e) { return false; } };
  const open = (list, date, short, lname, hole, kind, nn) => {
    const E = list.find(c => c.short === short), ci = list.indexOf(E);
    if (!E) return { ok: 0, msg: `找不到球場「${short}」` };
    const av = avOn(); let mode = av ? null : storeOf(date, short), miss = 0;
    if (av) {
      /* 看作者的高爾夫球資料時：用預覽打開，放進預覽的紀錄（mi-caddie-avview，另外存、不算成績），不寫進自己的正式、補登，也不記 keep；回到我的資料之後自己的成績不會多出作者的場次 */
      const I = ((AV.hist() || {}).rounds || {})[date + "|" + short], conv = I ? holesFromHist(E, short, date, I) : { holes: {}, miss: 0 };
      miss = conv.miss; put(K.av, { day: date, holes: conv.holes }); mode = "view";
    } else if (!mode) {
      const src = pickSource(date, short), conv = src ? (src.kind === "hist" ? holesFromHist(E, short, date, src.R) : holesFromRounds(E, short, src.R)) : { holes: {}, miss: 0 };
      miss = conv.miss; const post = J(K.post, {}) || {}, d = post[date] && post[date].holes ? post[date] : { day: date, holes: {}, from: "reopen" };
      Object.keys(conv.holes).forEach(k => { if (!d.holes[k]) d.holes[k] = conv.holes[k]; }); post[date] = d; put(K.post, post); mode = "post"; }
    if (!av) { const ks = kept(); if (!ks.includes(date)) { ks.push(date); put(K.keep, ks); } }
    /* 分區：照桿弟存的那一天裡這座球場的洞，最早記的那一個分區；從那一區的第 1 洞開始（使用者：一洞一洞切） */
    const S = mode === "view" ? J(K.av, { holes: {} }) : mode === "live" ? (() => { const lv = J(K.live, null); return lv && lv.day === date ? lv : (J(K.days, {}) || {})[date]; })() : (J(K.post, {}) || {})[date];
    const first = {}, tOf = v => { if (v.sq) return v.sq; const ts = ((v.s || []).map(x => x.t || 0)).concat(v.st || 0).filter(Boolean); return ts.length ? Math.min(...ts) : 9e15; };
    Object.entries(S.holes).forEach(([k, v]) => { const [sh, j, h] = k.split("|"); if (sh !== short || !v) return; const t = tOf(v); if (!first[j] || t < first[j].t) first[j] = { t, h }; });
    const js = Object.keys(first).map(Number).sort((a, b) => first[a].t - first[b].t); let li = js.length ? js[0] : 0, hi = 0;
    /* 從指定的洞開始（成績的「回顧」點一筆失誤）：分區用名字找、洞用洞號找，找不到就從第 1 洞 */
    if (lname && hole != null) { const cc = CC(), C = cc && cc.courses.find(c => c.short === short), exact = C && C.layouts.find(z => z.lname === lname || (z.pl || []).includes(lname)); let hn = hole, Lc = C && areaLayout(C, lname, 1, null);
      if (C && !exact && labelsOf(lname).length === 2 && +hole > 9) { Lc = areaLayout(C, lname, 10, null) || Lc; hn = +hole - 9; }
      const j = Lc ? layoutOf(E, Lc.cid) : (E.layouts.length === 1 ? 0 : -1);
      if (j >= 0) { const k = E.layouts[j].holes.findIndex(x => String(x.h) === String(hn)); if (k >= 0) { li = j; hi = k; } } }
    /* 網址帶「前九,後九」（#open=…|add|f,b；2026-12-22 起面板不再產生，舊網址照樣能用，沒帶就由 caddie.js 從第一區開始）：那一天這座球場還沒有紀錄時，從選的前九開始，兩區寫進 mi-caddie-nine（d＝那一天） */
    const pk = k => { const m = /^(\d+):(\d+)$/.exec(k || ""); return m && E.layouts[+m[1]] && E.layouts[+m[1]].holes[+m[2]] ? [+m[1], +m[2]] : null; }, q = nn && !js.length && typeof RNINE !== "undefined" ? RNINE.parse(nn) : { f: null, b: null }, nf = pk(q.f), nb = pk(q.b);
    if (nf) { li = nf[0]; hi = nf[1]; }
    const L = E.layouts[li] || E.layouts[0];
    const tod = todayStr(), s10 = nf && nf[1] ? 10 : 1;
    put(K.sel, [ci, li, short, hi, tod, L.cid, L.holes[hi] ? L.holes[hi].h : null]);
    put(K.start, { day: tod, sh: short, j: js.length ? js[0] : li, s: s10 }); put(K.combo, { day: tod, sh: short, f: js.length ? js[0] : li, b: js.length > 1 ? js[1] : nb ? nb[0] : null });
    if (nf) { const o0 = J(K.nine, null) || {}, mem = Object.assign({}, o0.mem || {}); mem[short] = [q.f, nb ? q.b : null]; put(K.nine, { day: tod, d: date, sh: short, f: q.f, b: nb ? q.b : null, mem }); }
    /* 今天剛打完的那一場：和過去的比賽一樣打開（只能看、按修改才能改；使用者 2026-12-25）；今天還沒打完的照舊是上場 */ let td = 0; try { td = date === tod && kind !== "add" && (mode === "post" || (mode === "live" && MYR.ready(date, short))) ? 1 : 0; /* post＝今天這一場只在匯入的歷史裡 */ } catch (e) {}
    put(K.mode, Object.assign({ day: tod, mode, d: date, man: true, onc: false, k: kind === "add" ? "add" : "past" }, td ? { td: 1 } : {}));
    return { ok: 1, msg: miss ? `有 ${miss} 洞對不上分區，沒放進來` : "" }; };

  /* 桿弟頁一打開呼叫：網址有 #open=日期|簡稱 就處理，處理完把 # 拿掉 */
  /* 球場清單和桿弟的 sec.data 同一份順序（coursedata.js boot：索引每一座、有分區的）；要在 CD.boot 之前跑，boot 才會讀到這裡選好的球場 */
  const courses = sec => typeof CD !== "undefined" && CD.IDX && CD.IDX.length ? CD.IDX.map(CD.holder).filter(c => c.layouts.length) : (sec && sec.data) || [];
  /* 成績 → 球場收集的小卡「在桿弟規劃 ›」帶 #course=簡稱：選好那座球場（第一個分區、第 1 洞），模式切到預覽（規劃）。不碰任何紀錄 */
  const planCourse = (sec, short, md) => { const list = courses(sec), E = list.find(c => c.short === short), ci = list.indexOf(E);
    if (!E) return { ok: 0, msg: `找不到球場「${short}」` };
    let T = null; if (md === "live") try { T = RTODAY.list().find(e => e.c === short) ? (J("mi-caddie-today", {}).s || {})[short] || null : null; } catch (e) {} const tj = T && T.li != null && E.layouts[T.li] ? T.li : 0, tn = T && T.h != null ? E.layouts[tj].holes.findIndex(x => String(x.h) === String(T.h)) : -1; if (tn >= 0) { const Lt = E.layouts[tj]; put(K.sel, [ci, tj, short, tn, todayStr(), Lt.cid, Lt.holes[tn].h]); put(K.mode, { day: todayStr(), mode: "live", man: true, onc: false }); return { ok: 0, msg: "", plan: short, keep: 1 }; }
    const L = E.layouts[0], tod = todayStr();
    put(K.sel, [ci, 0, short, 0, tod, L.cid, L.holes[0] ? L.holes[0].h : null]); put(K.start, { day: tod, sh: short, j: 0, s: 1 }); put(K.combo, { day: tod, sh: short, f: 0, b: null }); put(K.mode, { day: tod, mode: md === "live" ? "live" : "view", man: true, onc: false });
    return { ok: 0, msg: "", plan: short }; };
  const run = sec => {
    /* 打球行事曆（成績 → 場次「即將上場」的卡片，sched.js）：#plan=日期|簡稱（日期可以空）＝那座球場的規劃；#live=簡稱＝那一天當天，上場記錄 */
    const sp = /^#(plan|live)=(.*)$/.exec(location.hash || "");
    if (sp) { try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {} let v; try { v = decodeURIComponent(sp[2]); } catch (e) { return null; } const a = v.split("|"), short = sp[1] === "live" ? a[0] : a[1], d = sp[1] === "plan" && /^\d{4}-\d\d-\d\d$/.test(a[0] || "") ? a[0] : null; if (!short) return null;
      if (sp[1] === "plan" && typeof RSCHED !== "undefined") RSCHED.setPref(short, d); try { return planCourse(sec, short, sp[1]); } catch (e) { return { ok: 0, msg: "打不開這座球場", err: String(e).slice(0, 120) }; } }
    const pc = /^#course=(.+)$/.exec(location.hash || "");
    if (pc) { try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {} let v; try { v = decodeURIComponent(pc[1]); } catch (e) { return null; } try { return planCourse(sec, v); } catch (e) { return { ok: 0, msg: "打不開這座球場", err: String(e).slice(0, 120) }; } }
    let m = /^#open=(.+)$/.exec(location.hash || ""); if (!m) return null;
    try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
    let v; try { v = decodeURIComponent(m[1]); } catch (e) { return null; }
    const [date, short, lname, hole, via, nn] = v.split("|"); if (!/^\d{4}-\d\d-\d\d$/.test(date || "") || !short) return null;
    try { const r = open(courses(sec), date, short, lname, hole, via === "add" ? "add" : "past", nn); r.date = date; r.short = short; return r; } catch (e) { return { ok: 0, msg: "打不開這一場", err: String(e).slice(0, 120) }; } };
  /* 刪除這一場（使用者 2026-12-19，桿弟「這一場要做什麼？」選「過去的比賽」才有，past.js）：那一天、那座球場在這台手機上的每一份都拿掉——
     桿弟的正式（今天 mi-caddie-shots、之前的天 mi-caddie-days）、補登（mi-caddie-post）裡這座球場的洞，成績頁的那一場（mi-caddie-rounds、匯入的 mi-hist、儲存的記號 mi-caddie-saved），
     那一天已經沒有任何洞時也拿掉 mi-caddie-keep 的日期。不留刪除記號：之後匯入舊的備份會把它帶回來（使用者：匯入就是覆蓋，這是預期的）。規劃（mi-caddie-view）不碰。回傳拿掉了幾樣 */
  const has = (date, short) => { const live = J(K.live, null), days = J(K.days, {}) || {}, post = J(K.post, {}) || {}, key = date + "|" + short;
    return hasShort(live && live.day === date ? live : null, short) || hasShort(days[date], short) || hasShort(post[date], short) || !!(J(K.rounds, {}) || {})[key] || !!((J(K.hist, {}) || {}).rounds || {})[key]; };
  const drop = (date, short) => { let n = 0; const key = date + "|" + short, cut = o => { if (!o || !o.holes) return false; let c = false; Object.keys(o.holes).forEach(k => { if (k.split("|")[0] === short) { delete o.holes[k]; c = true; n++; } }); return c; }, left = o => !!(o && o.holes && Object.keys(o.holes).length);
    const live = J(K.live, null); if (live && live.day === date && cut(live)) put(K.live, live);
    [K.days, K.post].forEach(k => { const A = J(k, {}) || {}; if (cut(A[date])) { if (!left(A[date])) delete A[date]; put(k, A); } });
    const A = J(K.rounds, {}) || {}; if (A[key]) { delete A[key]; put(K.rounds, A); n++; }
    const Hh = J(K.hist, null); if (Hh && Hh.rounds && Hh.rounds[key]) { delete Hh.rounds[key]; put(K.hist, Hh); n++; }
    const S = J("mi-caddie-saved", null); if (S && S[key]) { delete S[key]; put("mi-caddie-saved", S); }
    const lv = J(K.live, null), dd = J(K.days, {}) || {}, pp = J(K.post, {}) || {}; if (!left(lv && lv.day === date ? lv : null) && !left(dd[date]) && !left(pp[date])) { const ks = kept(); if (ks.includes(date)) put(K.keep, ks.filter(x => x !== date)); }
    return n; };
  const api = { last: null, run, open, planCourse, kept, holesFromRounds, holesFromHist, pickSource, has, drop };
  /* 包在 coursedata.js 的 boot 外面：先處理 #open，再讓 boot 讀上次選的球場 */
  /* 從成績來的「返回」（使用者 2026-12-20）：成績點「桿弟 ›」或回顧點一桿時，roundlist.js 把成績頁的網址（index.html#r=…）記在 sessionStorage mi-back-from；桿弟一打開帶 #open= 就把它領走、改記 mi-cad-back，右下角出現「返回」（全站共用的 .bksq），按了回成績那一場；
     重新整理、上一頁回來照舊留著，從頁籤進來、重開 App、選過去的比賽／補登（#open= 沒有 mi-back-from）都清掉，沒有返回鍵 */
  const backInit = () => { let keep = null; try { const pend = sessionStorage.getItem("mi-back-from"), live = /^#live=/.test(location.hash || ""), has = live || /^#(open|plan)=/.test(location.hash || ""), nav = (performance.getEntriesByType("navigation")[0] || {}).type || "";
      /* 上場記錄也有返回（使用者 2026-12-26：每一頁同一個出口）；從成績「進行中」進來的回成績 */ if (has) { keep = pend; sessionStorage.removeItem("mi-back-from"); } else if (nav === "reload" || nav === "back_forward") keep = sessionStorage.getItem("mi-cad-back"); else sessionStorage.removeItem("mi-back-from");
      if (keep && /^[\w.-]+\.html(#r=.*)?$/.test(keep)) sessionStorage.setItem("mi-cad-back", keep); else { keep = null; sessionStorage.removeItem("mi-cad-back"); } } catch (e) { keep = null; }
    return keep; };
  const backBtn = url => { if (!url) return; const a = document.createElement("a"); a.className = "bksq"; a.href = url; a.setAttribute("aria-label", "返回成績"); const i = document.createElement("b"); i.textContent = "‹"; const t = document.createElement("span"); t.textContent = "返回"; a.append(i, t);
    document.documentElement.classList.add("has-back"); if (!a.parentNode) { document.body.appendChild(a); const pd = document.createElement("div"); pd.className = "bksq-pad"; document.body.appendChild(pd); dispatchEvent(new Event("resize")); } };
  if (typeof DRAW !== "undefined" && DRAW.caddie) { const _prev = DRAW.caddie; DRAW.caddie = (sec, host) => { const st = /^#start$/.test(location.hash || ""); if (st) try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {} const bu = backInit(); if (bu) document.documentElement.classList.add("has-back"); try { api.last = run(sec); } catch (e) { api.last = null; } _prev(sec, host); backBtn(bu);
    /* 成績空白頁的「記一場」帶 #start：直接是上場記錄（選球場），和在三張圖卡按「上場記錄」一樣；已經停在地圖上就不動 */ if (st) { const b = document.querySelector(".cad-home .ch-live"); if (b) b.click(); } }; }
  return api;
})();
