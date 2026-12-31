/* 成績 → 場次 → 一場的明細裡的「開球」（使用者 2026-12-19：開球改成一張散布圖；每洞的揮桿圖拿掉了，要看每一桿到桿弟看）。
   只有成績的場次頁（index.html）載入。球場路線和桿弟同一份：data/course_model/<簡稱>.txt（選到的那一座才讀），用 CD.parse／CD.toCaddie 轉成球洞的圖框和路線。
   場次裡每一桿的座標是這一洞的圖框（REPORT.cc 第 5 格，和球場檔的 frame 同一個），先換成經緯度、再換進球場檔的圖框。
   開球：這一場所有 Par 4、5 的一號木桿開球放在同一張扇形散布圖上（發球台在下方中心，往上是距離，左右是偏離路線）。 */
const RMAP = (() => {
  const YD = 1.09361, MLAT = 110540, mlon = lat => 111320 * Math.cos(lat * Math.PI / 180), MODELS = {};
  const MIN_W = 320;

  /* ---------- 球場資料（和桿弟同一份檔、同一份快取 CD.text，一座只讀一次；讀不到的不記，下次打開再試） ---------- */
  const loadModel = short => MODELS[short] || (MODELS[short] = (async () => { let m = null;
    try { if (typeof CD !== "undefined" && CD.text) { const t = await CD.text(short); if (t.txt) m = CD.toCaddie(CD.parse(t.txt)); } } catch (e) {}
    if (!m) delete MODELS[short]; return m; })());
  const courseOf = r => { const cs = (REPORT.cc && REPORT.cc.courses) || []; return cs.find(c => c.short === r.short) || cs.find(c => c.name === r.course) || null; };
  const ccHole = (C, cid, n) => { if (!C) return null; for (let i = 0; i < C.layouts.length; i++) { const L = C.layouts[i]; if (L.cid !== cid) continue; const H = L.holes.find(x => x[0] === n); if (H) return { H, li: i }; } return null; };

  /* ---------- 圖框的換算 ---------- */
  const toLl = (ll, p) => { const [lat0, lon0, a, b, c, d, e, f] = ll, det = a * e - b * d, X = p[0] - c, Y = p[1] - f; return [lat0 + (a * Y - d * X) / det, lon0 + (X * e - b * Y) / det]; };
  const distM = (a, b) => Math.hypot((a[0] - b[0]) * MLAT, (a[1] - b[1]) * mlon(a[0]));
  const kOf = (ll, lat) => { const det = Math.abs(ll[2] * ll[6] - ll[3] * ll[5]) || 1; return Math.sqrt(MLAT * mlon(lat) / det) / 0.9144; };
  /* 一洞的新圖框：{ H, geo, conv(舊圖框的點) → 新圖框的點 }；球場資料讀不到時 H 只有圖框，沒有 geo */
  const frameOf = (model, C, cur) => {
    const hit = ccHole(C, cur.cid, cur.h), cch = hit && hit.H; if (!cch) return null;
    const ll0 = cch[5]; if (!ll0) return null;
    const tee0 = cur.shots[0] ? toLl(ll0, [cur.shots[0][2], cur.shots[0][3]]) : null;
    let H = null, geo = null;
    if (model) { const ML = model.course.layouts.find(L => L.cid === cur.cid) || model.course.layouts[hit.li]; if (ML) { const m = ML.holes.find(x => x.h === cur.h); if (m) { H = Object.assign({}, m); geo = (model.geo[ML.cid] || {})[String(cur.h)] || null; } } }
    if (H && H.sch) { const pl = cch[4]; if (tee0 && pl) { const k = Math.max(0.3, distM(tee0, pl) / 0.9144 / 540); H.ll = CD.aimLL(tee0, pl, +k.toFixed(4)); } }
    if (!H) { const k = kOf(ll0, cch[4][0]), a = cur.shots[0] ? [cur.shots[0][2], cur.shots[0][3]] : null, b = cur.pin; H = { h: cur.h, par: cur.par, k, ll: ll0, tee: a || b, pin: b || a, path: a && b ? [a, b] : null }; }
    const conv = p => CD.px(H.ll, ...toLl(ll0, p));
    return { H, geo, conv, ll0 };
  };

  /* ---------- 一洞放在小地圖裡的資料 ---------- */
  const holeData = (model, C, cur) => {
    const F = frameOf(model, C, cur); if (!F) return null;
    const pts = cur.shots.map(s => F.conv([s[2], s[3]])), ends = cur.shots.map(s => F.conv([s[4], s[5]])), last = ends.length ? ends[ends.length - 1] : null;
    return Object.assign(F, { pts, ends, last, pin: cur.pin ? F.conv(cur.pin) : (F.H.pin || null) });
  };

  /* ---------- 開球散布圖 ---------- */
  /* 一個點在路線上的位置：沿路線走了幾碼（s）、離路線左右幾碼（正＝右）；路線兩端往外延長 */
  const along = (H, q) => {
    const P = H.path && H.path.length > 1 ? H.path : [H.tee, H.pin]; let best = null, acc = 0;
    for (let i = 1; i < P.length; i++) { const ax = P[i - 1][0], ay = P[i - 1][1], dx = P[i][0] - ax, dy = P[i][1] - ay, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, vx = q[0] - ax, vy = q[1] - ay;
      let t = vx * ux + vy * uy; const tc = i === 1 ? Math.min(t, L) : i === P.length - 1 ? Math.max(t, 0) : Math.min(Math.max(t, 0), L), d = Math.hypot(vx - ux * tc, vy - uy * tc);
      if (!best || d < best.d) best = { d, s: acc + tc, lat: ux * vy - uy * vx }; acc += L; }
    return { s: best.s * H.k, lat: best.lat * H.k };
  };
  /* 落點在不在球道上（使用者和手錶都沒記的時候才用；tests/fairway_ref.py 用 Python 另外算一次來比）：落在球場檔描過的球道裡＝是；落在沙坑、水裡＝不是；沒有描過球道的洞回傳 null＝沒有判斷，不當成沒上。
     FWS＝相信哪一種來源的球道、邊上放寬幾碼：從 Garmin 球洞圖描的球道系統性偏窄，作者 453 個有手錶球位的開球，不放寬只認得出三分之二（一致 82%），放寬 5 碼一致 90%（95% 信賴 87–93%）、上球道的總數也對得上（235／230）；
     空拍自動找的（aerial_auto）常常整片草地都是「球道」、照預設推的帶子沒有來源，都不拿來判斷。 */
  const FWS = CD.FWS, edgeD = CD.edgeD;   /* 放寬幾碼只有一份，在 coursedata.js，桿弟猜球位也用 */
  const inside = (q, pl) => { let c = false; for (let i = 0, j = pl.length - 1; i < pl.length; j = i++) { const a = pl[i], b = pl[j]; if ((a[1] > q[1]) !== (b[1] > q[1]) && q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
  const onFairway = (H, geo, q) => { const F = ((geo && geo.fairway) || []).filter(pl => pl.src in FWS); if (!F.length || H.sch) return null;
    if (["sand", "water"].some(k => (geo[k] || []).some(pl => inside(q, pl)))) return false; return F.some(pl => inside(q, pl) || edgeD(q, pl) * H.k <= FWS[pl.src]); };
  const COL = { fw: "#2f9e44", L: "#2f9e44", R: "#2f9e44", na: "#2f9e44", pen: "#e03131" };   /* 只分「罰桿」和其他：偏哪一邊、離譜的原因都直接寫在球旁邊，不用顏色和圖例 */
  const driveData = (r, model) => {
    const C = courseOf(r), out = [];
    r.gps.holes.forEach(cur => { const s0 = cur.shots[0], row = r.holes[cur.n - 1] || [], par = cur.par || row[1]; if (!s0 || s0[1] !== "d" || !(par >= 4)) return;
      const D = holeData(model, C, cur); if (!D) return; const a = D.pts[0], b = D.ends[0]; if (!a || !b) return;
      const A = along(D.H, a), B = along(D.H, b), fwd = Math.max(0, B.s - A.s), lat = B.lat - A.lat, hz = (row[3] && row[3][0] && row[3][0][4]) || s0[9] || (/Water|OB/i.test(s0[7] || "") ? "罰桿" : "");
      /* 記下來的（使用者的球位、手錶的、匯入檔裡的）一定優先；沒記而且落點是真的（有下一桿、有距離）才照球場檔判斷 */
      const dv = (r.gps.drive || []).find(d => d.hole === cur.n), /* 沒有描過球道的洞，桿弟的球位自動是「長草」，不是使用者記的沒上（2026-12-31 礁溪寫成「上球道 0 球」）：不算；手錶量的（不是 "site"）照算 */ drawn = s0[8] !== "site" || !model || ((D.geo && D.geo.fairway) || []).length > 0, fwk = dv && dv.fw != null && (dv.fw || drawn) ? !!dv.fw : dv && dv.fw === false ? null : cur.shots.length > 1 && s0[6] > 0 ? onFairway(D.H, D.geo, b) : null;
      out.push({ n: cur.n, fwd, lat, hz, kind: hz ? "pen" : fwk === null ? "na" : fwk ? "fw" : lat < 0 ? "L" : "R" }); });
    return out;
  };
  /* 球場檔在手機裡（桿弟用過、或這一場打開時先抓好了）就直接畫；2.5 秒還讀不到先寫記下來的，讀到了再換成圖 */
  const keyOf = r => { const C = courseOf(r); return C ? C.short : r.short; };
  const PASTN = 5;
  /* 前幾場的開球（比這一場早、最近的 PASTN 場，有一號木開球的才算）：只給散布圖那一條「前 5 場」的平均線（使用者 2026-12-26：每一球都畫成淡點太亂，一條線就好；前 10 場的平均和前 5 場中間值只差 3 碼，不另外畫）；球場檔一座一座讀，讀不到的那一場就不放 */
  const pastOf = async (r, all) => { const L = (all || []).filter(x => x.gps && x.date < r.date && x.cat !== "short" && x.gps.holes.some(q => q.shots[0] && q.shots[0][1] === "d")).sort((a, b) => a.date < b.date ? 1 : -1).slice(0, PASTN + 3), out = [];
    for (const x of L) { if (out.length >= PASTN) break; const model = await loadModel(keyOf(x)); if (!model) continue; let d = []; try { d = driveData(x, model).filter(okDist); } catch (e) {} if (d.length >= 5) out.push(d); }
    return out; };
  const drivePanel = (r, host, all) => {
    const box = h("div", "", host); h("div", "rmload", box, "讀取球場…"); let drawn = false;
    const paint = model => { if (!box.isConnected || (drawn && !model)) return; drawn = true; box.replaceChildren(); const d = driveData(r, model); paintDrive(r, box, d, !model); if (model && d.length) pastOf(r, all).then(past => { if (past.length >= 2 && box.isConnected) { box.replaceChildren(); paintDrive(r, box, d.map(p => Object.assign({}, p)), false, past); } }); };
    const t = setTimeout(() => paint(null), 2500); loadModel(keyOf(r)).then(model => { clearTimeout(t); paint(model); });
  };
  const warm = r => { if (r && r.gps) loadModel(keyOf(r)); };
  const fwTxt = d => { const fw = d.filter(p => p.kind === "fw").length, na = d.filter(p => p.kind === "na").length; return na === d.length ? "上球道沒有判斷" : `上球道 ${fw} 球` + (na ? `・${na} 球沒有判斷` : ""); };
  const okDist = p => p.kind !== "pen" && Math.abs(p.lat) < p.fwd;
  const paintDrive = (r, host, d, off, past) => {
    if (!d.length) { h("p", "note", host, "這一場沒有一號木開球紀錄"); return; }
    /* 沒有球場檔就不知道路線往哪裡彎，左右偏幾碼是錯的（狗腿洞差到 40 碼）：不畫圖，只寫記下來的 */
    if (off) { h("div", "", h("div", "rmsum", host), `一號木 ${d.length} 球・${fwTxt(d)}`); MSG(h("p", "note", host), "球場還沒下載，有網路時再打開就有圖"); return; }
    const W = Math.max(host.clientWidth, MIN_W), nar = W < 560, Hh = nar ? 420 : 440, top = 24, bot = 30, cx = W / 2, ty = Hh - bot;
    const med = d.map(p => p.fwd).sort((x, y) => x - y)[Math.floor((d.length - 1) / 2)], maxF = Math.max(...d.map(p => p.fwd)), maxL = Math.max(20, ...d.map(p => Math.abs(p.lat)));
    /* 前幾場的平均：刻度要包住這條線（這一場特別遠或特別近的時候） */
    const P = past ? [].concat(...past) : [], pavg = P.length ? Math.round(P.reduce((a, p) => a + p.fwd, 0) / P.length) : null;
    const minF = Math.min(...d.map(p => p.fwd), ...(pavg ? [pavg] : [])), lo = Math.max(0, Math.floor((minF - 12) / 50) * 50), R = Math.max(lo + 100, Math.ceil((Math.max(maxF, pavg || 0) + 10) / 50) * 50); let sc = (ty - top) / (R - lo); sc = Math.min(sc, (W / 2 - 18) / maxL);
    const cyT = ty + lo * sc, far = d.filter(okDist).sort((a, b) => b.fwd - a.fwd), use = far.length ? far : d, avg = Math.round(use.reduce((a, p) => a + p.fwd, 0) / use.length);
    /* 平均、最遠、最近只算量得到距離的球：罰桿那一球沒有距離（OB 重打會變成 10 碼），偏得比往前還多的是球場檔的路線對不上（使用者 2026-12-26：除了平均，再加最遠和最近） */
    const best = far.length >= 3 ? far[0] : null, worst = best ? far[far.length - 1] : null, yd = p => Math.round(p.fwd);
    d.forEach(p => { p.odd = p.kind === "pen" || (d.length >= 3 && p.fwd < 0.7 * med) || Math.abs(p.lat) >= 35; p.x = cx + p.lat * sc; p.y = cyT - p.fwd * sc;
      p.why = !p.odd ? "" : p.kind === "pen" ? (/OB/i.test(p.hz) ? "OB" : /水|Water/i.test(p.hz) ? "下水" : "罰桿") : Math.abs(p.lat) >= 35 ? (p.lat < 0 ? "偏左 " : "偏右 ") + Math.round(Math.abs(p.lat)) + " 碼" : "只打 " + Math.round(p.fwd) + " 碼"; p.tag = p === best ? "最遠 " + yd(p) : p === worst ? "最近 " + yd(p) : ""; p.lab = p.tag && /^只打/.test(p.why) ? p.tag : [p.tag, p.why].filter(Boolean).join("・"); });
    const rr = 12; for (let it = 0; it < 14; it++) for (let i = 0; i < d.length; i++) for (let j = i + 1; j < d.length; j++) { const dx = d[j].x - d[i].x, dy = d[j].y - d[i].y, L = Math.hypot(dx, dy); if (L < 2 * rr - 0.5) { const m = (2 * rr - L) / 2, ux = L ? dx / L : 1, uy = L ? dy / L : 0; d[i].x -= ux * m; d[i].y -= uy * m; d[j].x += ux * m; d[j].y += uy * m; } }
    const svg = el("svg", { viewBox: `0 0 ${W} ${Hh}`, role: "img", "aria-label": "一號木開球散布圖" }, host), cid = "rmclip" + Math.round(Math.random() * 1e6);
    el("clipPath", { id: cid }, el("defs", {}, svg)).appendChild(el("rect", { x: 0, y: top - 14, width: W, height: ty + 6 - (top - 14) }, null));
    const g0 = el("g", { "clip-path": `url(#${cid})` }, svg);
    const arc = (v, k) => { /* k：me＝這一場的平均（粗實線，主角）、pv＝前幾場（細虛線）、不寫＝刻度（使用者 2026-12-26 晚上：「平均才是最重要的數字，前面的才用虛線」） */  const rad = v * sc, a = Math.min(Math.PI / 2.4, Math.asin(Math.min(1, (W / 2 - 6) / rad))), x1 = cx - Math.sin(a) * rad, x2 = cx + Math.sin(a) * rad, y1 = cyT - Math.cos(a) * rad;
      el("path", Object.assign({ d: `M${x1},${y1} A${rad},${rad} 0 0 1 ${x2},${y1}`, fill: "none" }, k === "me" ? { stroke: "var(--acc-txt)", "stroke-width": 4, "stroke-linecap": "round", class: "rmavg" } : k === "pv" ? { stroke: "var(--ink2)", "stroke-width": 1.6, "stroke-dasharray": "5 5", "stroke-opacity": 0.8 } : { stroke: "var(--grid)", "stroke-width": 1.5 }), g0); return { x1, x2, y1, at: x => cyT - Math.sqrt(Math.max(0, rad * rad - (x - cx) * (x - cx))) }; };
    const boxes = [];
    for (let v = Math.ceil(lo / 50) * 50; v <= R; v += 50) { if (Math.abs(v - avg) * sc < 16) continue; const q = arc(v); if (v > lo) { el("text", { x: q.x2 - 2, y: q.y1 - 4, "text-anchor": "end", class: "tick" }, svg, v + " 碼"); boxes.push([q.x2 - 56, q.y1 - 20, q.x2, q.y1]); } }
    /* 兩條平均線的字寫在弧的左端；那裡有球就一起往下挪一點，再不行換到右端 */
    const hitA = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1], balls = d.map(p => [p.x - rr - 7, p.y - rr - 7, p.x + rr + 7, p.y + rr + 7]), qa = arc(avg, "me"), AL = [["平均 " + avg, qa, qa.at(qa.x1 + 96) - 9, 100, { "font-weight": 800, fill: "var(--acc-txt)", style: "font-size:22px;fill:var(--acc-txt)" }, "tick", 22]];
    if (pavg) { const q = arc(pavg, "pv"); AL.push([`前 ${past.length} 場 ${pavg}`, q, pavg > avg ? Math.min(q.at(q.x1 + 100) - 7, qa.at(qa.x1 + 96) - 36) : Math.max(q.y1 + 18, qa.y1 + 21), 104, {}, "tick rmpavg", 16]); }
    const boxA = (rt, dy) => AL.map(([, q, y, w, , , fh]) => rt ? [q.x2 - w, y + dy - fh, q.x2, y + dy + 4] : [q.x1, y + dy - fh, q.x1 + w, y + dy + 4]), at = [[0, 0], [0, 12], [0, 24], [0, 36], [0, 48], [1, 0], [1, 24], [1, 48]].find(([rt, dy]) => !boxA(rt, dy).some(b => balls.concat(boxes).some(o => hitA(b, o)))) || [0, 0];
    boxA(at[0], at[1]).forEach((b, k) => { const [s, q, y, , o, cl] = AL[k]; el("text", Object.assign({ x: at[0] ? q.x2 - 2 : q.x1 + 2, y: y + at[1], "text-anchor": at[0] ? "end" : "start", class: cl, stroke: "var(--surface)", "stroke-width": 3, "paint-order": "stroke" }, o), svg, s); boxes.push(b); });
    el("line", { x1: cx, x2: cx, y1: ty, y2: top - 8, stroke: "var(--ink)", "stroke-dasharray": "4 4", "stroke-opacity": 0.6 }, svg);
    if (lo === 0) { el("circle", { cx, cy: ty, r: 5, fill: "var(--ink)" }, svg); el("text", { x: cx, y: ty + 23, "text-anchor": "middle", class: "tick" }, svg, "發球台"); } else el("text", { x: cx, y: ty + 23, "text-anchor": "middle", class: "tick" }, svg, `發球台 ↓${lo} 碼`);
    d.forEach(p => boxes.push([p.x - rr - 6, p.y - rr - 6, p.x + rr + 6, p.y + rr + 6]));
    const tw = s => { let w = 0; for (const c of s) w += c.charCodeAt(0) > 255 ? 16 : 9.2; return w + 2; }, hit = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
    /* 先找完全沒擋到的位置；沒有就容許蓋到弧上的碼數（字有底色的描邊），再沒有才放在旁邊、不超出圖 */
    const nTick = boxes.length - d.length, lbl = []; d.filter(p => p.lab).sort((a, b) => b.fwd - a.fwd).forEach(p => { const w = tw(p.lab), hh = 19; let pick = null;
      for (const free of [boxes, boxes.slice(nTick)]) { for (const rad of [rr + 9, rr + 24, rr + 40, rr + 58]) { for (const ang of [0, 180, -90, 90, -45, 45, 225, 135, -20, 200, 20, 160]) { const a = ang * Math.PI / 180, ax = p.x + Math.cos(a) * rad, ay = p.y + Math.sin(a) * rad, bx = Math.cos(a) >= 0.3 ? [ax, ax + w] : Math.cos(a) <= -0.3 ? [ax - w, ax] : [ax - w / 2, ax + w / 2], bb = [bx[0], ay - hh / 2, bx[1], ay + hh / 2];
          if (bb[0] < 2 || bb[2] > W - 2 || bb[1] < 18 || bb[3] > ty + 4) continue; if (free.some(q => hit(bb, q))) continue; pick = { bb, rad, bx, ay }; break; } if (pick) break; } if (pick) break; }
      if (!pick) { const x0 = p.x + rr + 6 + w > W - 2 ? p.x - rr - 6 - w : p.x + rr + 6; pick = { bb: [x0, p.y - 9, x0 + w, p.y + 9], rad: 0, bx: [x0, x0 + w], ay: p.y }; }
      boxes.push(pick.bb); lbl.push([p, pick, w]); });
    d.slice().sort((a, b) => (a.odd ? 1 : 0) - (b.odd ? 1 : 0)).forEach(p => { const g = el("g", { "data-hole": p.n, "data-odd": p.odd ? 1 : 0, "data-kind": p.kind }, svg);
      if (p.odd) el("circle", { cx: p.x, cy: p.y, r: rr + 6, fill: "none", stroke: "var(--down)", "stroke-width": 2.2 }, g);
      el("circle", { cx: p.x, cy: p.y, r: rr, fill: COL[p.kind], stroke: "var(--surface)", "stroke-width": 2 }, g);
      el("text", { x: p.x, y: p.y + 4.7, "text-anchor": "middle", "font-size": 13, "font-weight": 800, fill: "#fff" }, g, String(p.n)); });
    lbl.forEach(([p, k, w]) => { const lft = k.bx[0] < p.x - 4 && k.bx[1] <= p.x + 2, mid = k.bx[0] < p.x && k.bx[1] > p.x, tx = mid ? (k.bx[0] + k.bx[1]) / 2 : lft ? k.bx[1] : k.bx[0];
      if (k.rad > rr + 30) { const ex = mid ? tx : lft ? k.bx[1] + 2 : k.bx[0] - 2; el("line", { x1: p.x, y1: p.y, x2: ex, y2: k.ay, stroke: p.odd ? "var(--down)" : "var(--ink2)", "stroke-width": 1, "stroke-opacity": 0.7 }, svg); }
      el("text", { x: tx, y: k.ay + 5.5, "text-anchor": mid ? "middle" : lft ? "end" : "start", "font-size": 16, "font-weight": 800, fill: p.odd ? "var(--down)" : "var(--ink)", stroke: "var(--surface)", "stroke-width": 3, "paint-order": "stroke", [p.odd ? "data-why" : "data-tag"]: p.n, class: p.odd ? "rmwhy" : "rmtag" }, svg, p.lab); });
    const odd = d.filter(p => p.odd).sort((a, b) => a.n - b.n), sm = h("div", "rmsum", host);
    { const o = h("div", "", sm); [`一號木 ${d.length} 球・`, fwTxt(d)] /* 平均在圖上已經是最大的字，這裡不重複 */.forEach(t => h("span", "", o, t)); }
    if (odd.length) { const o = h("div", "rmbad", sm, "要檢討："); odd.forEach((p, i) => h("span", "", o, `第 ${p.n} 洞 ${p.why}` + (i < odd.length - 1 ? "、" : ""))); }
  };
  return { drive: drivePanel, driveData, along, onFairway, warm };
})();
