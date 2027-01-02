/* 桿弟的球場資料：MI 球場簡圖（data/course_model/<簡稱>.txt，格式 docs/guide/course_model.md）。
   只有桿弟頁載入（src/web/caddie/）。頁面裡只有索引 REPORT.cm（全台每一座：名稱、別名、分區、每一洞的標準桿和碼數）；
   選到一座球場才讀它的 .txt，轉成桿弟原本用的資料（sec.data 的 layouts／holes、REPORT.geo 的多邊形，像素），讀過的存在手機（IndexedDB mi-course）。
   每一洞三種：
   ① 有 frame（打過的球場）：照原本的圖框轉回來，和原本的桿弟一模一樣（#339 驗過 452 洞）。
   ② 有發球台和旗桿、沒有 frame（OSM、看空拍點的）：自己擺一個圖框（旗桿在上、發球台在下）；沒有球洞範圍、球道就照格式的預設推（沿路線的帶子）。
   ③ 沒有位置（或標了「圖未確認」）：退化成示意洞（schHole，標 sch）：發球台在下、旗桿在上一直線，長度＝計分卡碼數，兩側樹林，照樣給建議、能記桿；上場有 GPS 才錨定到真的位置（caddie.js 的 schSync）。
      還沒讀到檔的球場（holder）暫時是整座球場範圍的樣子（unk＋nopos，只記 GPS），讀到之後換成真的。
   空拍圖不隨網站附帶：地圖左上角、定位下面的「空拍」鍵按了還沒下載就當場把國土測繪中心的圖磚存在手機，之後這座球場才有照片底圖。 */
const CD = (() => {
  const MLAT = 110540, YD = 0.9144, mlon = lat => 111320 * Math.cos(lat * Math.PI / 180), SIZE = 730;
  const IDX = (typeof REPORT !== "undefined" && REPORT.cm) || [], BY = {}; IDX.forEach(x => { BY[x.s] = x; });
  const BASE = "../data/course_model/";

  /* ---------- 讀檔（和 src/course_model/fmt.py 的 parse 同一套） ---------- */
  const coords = s => String(s || "").split(/\s+/).filter(Boolean).map(t => t.split(",").map(Number));
  const attrs = ws => { const a = {}, w = []; ws.forEach(t => { const i = t.indexOf("="); if (i > 0) a[t.slice(0, i)] = t.slice(i + 1); else w.push(t); }); return [a, w]; };
  const parse = text => {
    const M = { course: "", name: "", region: "", garmin: [], nines: [], tees: [], notes: [], center: null, boundary: null, holes: [] }; let H = null;
    String(text).split(/\r?\n/).forEach(raw => {
      const line = raw.trim(); if (!line || line[0] === "#") return;
      const f = line.split("|").map(x => x.trim()), w = f[0].split(/\s+/), kind = w[0], rest = f[0].slice(kind.length).trim();
      if (kind === "hole") { const [a, ww] = attrs(w.slice(1)); H = { n: +ww[0], par: a.par ? +a.par : null, nine: a.nine || "", attrs: a, items: [] }; delete a.par; delete a.nine; M.holes.push(H); return; }
      if (!H) {
        if (kind === "course" || kind === "name" || kind === "region") M[kind] = rest;
        else if (kind === "garmin") M.garmin.push(...w.slice(1));
        else if (kind === "tees") M.tees = w.slice(1);
        else if (kind === "note") M.notes.push(rest);
        else if (kind === "nine") { const [a, ww] = attrs(w.slice(1)); M.nines.push(Object.assign({ label: ww[0] || "" }, a)); }
        else if (kind === "center" || kind === "boundary") M[kind] = coords(f[1]);
        return;
      }
      if (kind === "todo" || kind === "note") { H.items.push({ kind: kind === "note" ? "info" : "todo", note: rest, attrs: {}, words: [] }); return; }
      const [a, ww] = attrs(w.slice(1)), sc = (f[2] || "manual").split(/\s+/);
      H.items.push({ kind, attrs: a, words: ww, coords: coords(f[1]), src: sc[0], conf: sc[1] || "", note: f[3] || "" });
    });
    return M;
  };

  /* ---------- 經緯度 ↔ 圖上像素（桿弟的仿射 ll = [lat0, lon0, a, b, c, d, e, f]） ---------- */
  const px = (ll, lat, lon) => [ll[2] * (lon - ll[1]) + ll[3] * (lat - ll[0]) + ll[4], ll[5] * (lon - ll[1]) + ll[6] * (lat - ll[0]) + ll[7]];
  const frameLL = (cs, size) => { const [[la0, lo0], [la1, lo1], [la2, lo2]] = cs, u = [lo1 - lo0, la1 - la0], v = [lo2 - lo0, la2 - la0], det = u[0] * v[1] - u[1] * v[0]; return [la0, lo0, size * v[1] / det, -size * v[0] / det, 0, -size * u[1] / det, size * u[0] / det, 0]; };
  /* 旗桿在 (365,110)、發球台在正下方；k＝每像素幾碼 */
  const aimLL = (tee, pin, k) => { const lat0 = pin[0], kx = mlon(lat0), ex = (pin[1] - tee[1]) * kx, ny = (pin[0] - tee[0]) * MLAT, L = Math.hypot(ex, ny) || 1, ux = ex / L, uy = ny / L, s = 1 / (k * YD); return [pin[0], pin[1], s * kx * uy, -s * MLAT * ux, 365, -s * kx * ux, -s * MLAT * uy, 110]; };
  /* 北朝上，中心在 (365,365) */
  const northLL = (c, k) => { const s = 1 / (k * YD); return [c[0], c[1], s * mlon(c[0]), 0, 365, 0, -s * MLAT, 365]; };
  const LOND = d => d > 180 ? d - 360 : d < -180 ? d + 360 : d; const distM = (a, b) => Math.hypot(LOND(a[1] - b[1]) * mlon((a[0] + b[0]) / 2), (a[0] - b[0]) * MLAT);
  const rnd = q => [Math.round(q[0]), Math.round(q[1])];
  const inPoly = (pt, poly) => { let ins = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [x1, y1] = poly[i], [x2, y2] = poly[j]; if ((y1 > pt[1]) !== (y2 > pt[1]) && pt[0] < (x2 - x1) * (pt[1] - y1) / (y2 - y1) + x1) ins = !ins; } return ins; };

  /* 沒有位置的洞：整座球場的範圍當圖框（同一座球場每一洞同一個圖框，GPS 記的點換洞也對得上） */
  const courseFrame = (bb, c) => { if (!bb && !c) return null; const b = bb || [c[0] - 0.004, c[1] - 0.004, c[0] + 0.004, c[1] + 0.004], cc = [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2], w = (b[3] - b[1]) * mlon(cc[0]) / YD, hgt = (b[2] - b[0]) * MLAT / YD, k = Math.max(0.3, Math.max(w, hgt) / 600); return { ll: northLL(cc, +k.toFixed(4)), k: +k.toFixed(4), c: cc }; };
  const noposHole = (n, par, yd, fr) => ({ h: n, par: par || 4, yd: yd || null, k: fr.k, ll: fr.ll, tee: [365, 368], pin: [365, 362], path: [[365, 368], [365, 362]], pll: fr.c, unk: 1, nopos: 1 });

  /* 示意洞（2026-12-19，使用者：缺資料的洞退化到最簡單的狀態，只有一個碼數就好）：沒有位置的洞自己生一個最簡單的洞——發球台在下、旗桿在上一直線，長度＝計分卡碼數
     （沒有就照標準桿：3→150、4→360、5→500，標準桿也不知道當 4），中間一條球道、旗桿旁一個果嶺、兩側都是樹林；沒有沙坑、水。圖框是固定的（旗桿 (365,110)、發球台在正下方 540 像素），
     lat/lon ↔ 像素的對應 ll 先放一個暫時的（球場中心、北朝上）：上場有 GPS 之後，桿弟（caddie.js 的 schSync）用第一桿的位置當發球台、之後走出去的方向定出真的 ll，記下的 GPS 才對得上。 */
  const SCH_YD = { 3: 150, 4: 360, 5: 500 };
  const schLL = (c, yd, k, br) => { const lat0 = c[0], lon0 = c[1], m = yd * YD, a = (br || 0) * Math.PI / 180, pin = [lat0 + Math.cos(a) * m / MLAT, lon0 + Math.sin(a) * m / mlon(lat0)]; return { ll: aimLL([lat0, lon0], pin, k), pll: pin }; };
  const schHole = (n, par, yd, c) => {
    par = par === 3 || par === 5 ? par : 4; yd = yd > 40 ? Math.round(yd) : SCH_YD[par]; const k = +(yd / 540).toFixed(5), yp = v => v / k, c0 = c || [23.7, 121.0], L = schLL(c0, yd, k, 0), X = 365, YP = 110, YT = 650;
    const H = { h: n, par, yd, k, ll: L.ll, tee: [X, YT], pin: [X, YP], path: [[X, YT], [X, YP]], pll: L.pll, sch: 1 }, g = {};
    const oval = (cx, cy, rx, ry, m) => Array.from({ length: m }, (_, i) => { const a = i / m * 2 * Math.PI; return [Math.round(cx + Math.cos(a) * rx), Math.round(cy + Math.sin(a) * ry)]; });
    const bar = (x0, x1, y0, y1, e) => { const m = 10, top = [], bot = [], rx = (x1 - x0) / 2, cx = (x0 + x1) / 2; for (let i = 0; i <= m; i++) { const a = Math.PI * i / m; top.push([cx - Math.cos(a) * rx, y0 + e - Math.sin(a) * e]); bot.push([cx + Math.cos(a) * rx, y1 - e + Math.sin(a) * e]); } return top.concat(bot).map(q => [Math.round(q[0]), Math.round(q[1])]); };
    g.green = [oval(X, YP, yp(14), yp(17), 20)];
    if (par >= 4) { const s0 = Math.max(par === 5 ? 150 : 110, yd / 3), w = yp(16); g.fairway = [bar(X - w, X + w, YP + yp(24), YT - yp(s0), yp(14))]; }
    g.outline = [bar(X - yp(62), X + yp(62), YP - yp(34), YT + yp(26), yp(40))];
    const tw = (a, b) => [[X + a, YP - yp(20)], [X + b, YP - yp(20)], [X + b, YT + yp(12)], [X + a, YT + yp(12)]];
    g.tree = [tw(-yp(86), -yp(34)), tw(yp(34), yp(86))]; g.tree.forEach(pl => { pl.dens = 0.85; });
    return { H, g };
  };

  /* 示意洞照 shape 行彎（2026-12-19，docs/guide/course_model.md「shape 行」）：沒有座標、只有網路上找到的形狀（狗腿方向、轉折碼數、水和沙坑在哪一側幾碼）。
     只改路線、球道、範圍、兩側樹林，並放上水、沙坑；果嶺、圖框、旗桿和發球台的位置不動。碼數是離發球台的距離，換成沿路線的比例。 */
  const schBend = (sc, a) => {
    const H = sc.H, g = sc.g, k = H.k, yp = v => v / k, X = 365, YP = 110, YT = 650, yd = H.yd; if (!a) return;
    const dog = a.dogleg || "N", turns = String(a.turn || "").split(",").filter(Boolean).map(Number), pts = [[X, YT]];
    const sg = dog === "L" ? [1] : dog === "R" ? [-1] : dog === "LR" ? [1, -1] : dog === "RL" ? [-1, 1] : [];
    sg.forEach((d, i) => { const t = turns[i] || (sg.length === 2 ? yd * (i ? 0.7 : 0.4) : yd * 0.55); pts.push([X + d * yp(Math.min(0.18 * yd, 60)), YT - 540 * Math.min(0.9, Math.max(0.15, t / yd))]); });
    pts.push([X, YP]); if (pts.length === 2 && !Object.keys(a).some(q => /^(water|sand)$/.test(q))) return;
    const seg = []; let len = 0; for (let i = 1; i < pts.length; i++) { const dx = pts[i][0] - pts[i - 1][0], dy = pts[i][1] - pts[i - 1][1], d = Math.hypot(dx, dy); seg.push([len, d, pts[i - 1], dx / d, dy / d]); len += d; }
    const at = s => { const z = s <= 0 ? seg[0] : (seg.find(q => s <= q[0] + q[1]) || seg[seg.length - 1]), t = s - z[0]; return [z[2][0] + z[3] * t, z[2][1] + z[4] * t, z[3], z[4]]; };
    const lat = (s, d) => { const [x, y, ux, uy] = at(s); return [Math.round(x + uy * d), Math.round(y - ux * d)]; };
    const strip = (s0, s1, d0, d1) => { const A = [], B = []; for (let s = s0; ; s = Math.min(s1, s + yp(10))) { A.push(lat(s, d0)); B.push(lat(s, d1)); if (s >= s1) break; } return A.concat(B.reverse()); };
    const par = H.par; if (pts.length > 2) {
      g.outline = [strip(-yp(26), len + yp(34), yp(-62), yp(62))];
      if (par >= 4) { const s0 = Math.max(yp(par === 5 ? 150 : 110), len / 3); g.fairway = [strip(s0, len - yp(24), yp(-16), yp(16))]; }
      g.tree = [strip(-yp(12), len + yp(20), yp(34), yp(86)), strip(-yp(12), len + yp(20), yp(-86), yp(-34))]; g.tree.forEach(pl => { pl.dens = 0.85; });
    }
    const spot = (kind, part) => {
      const m = /^([A-Z]+)(?::(\d+(?:-\d+)?|g))?$/.exec(part); if (!m) return null; const sd = m[1], q = m[2];
      const oval = (c, ux, uy, ra, rb) => Array.from({ length: 14 }, (_, i) => { const t = i / 14 * 2 * Math.PI, u = Math.cos(t) * ra, v = Math.sin(t) * rb; return [Math.round(c[0] + ux * u + uy * v), Math.round(c[1] + uy * u - ux * v)]; });
      const rb = yp(kind === "water" ? 11 : 8);
      if (sd[0] === "G") { const c0 = at(len), off = { GL: [0, 20], GR: [0, -20], GF: [-18, 0], GB: [18, 0], G: [0, 22] }[sd]; if (!off) return null; const c = [c0[0] + c0[2] * yp(off[0]) + c0[3] * yp(off[1]), c0[1] + c0[3] * yp(off[0]) - c0[2] * yp(off[1])]; return oval(c, c0[2], c0[3], yp(10), rb); }
      if (!q || q === "g") return null; const [lo, hi] = q.split("-").map(Number), a0 = Math.min(lo, hi || lo), a1 = Math.max(lo, hi || lo), mid = Math.min(0.97, Math.max(0.03, (a0 + a1) / 2 / yd)) * len, ra = yp(Math.min(40, Math.max(12, (a1 - a0) / 2)));
      const c = at(mid), d = sd === "L" ? 24 : sd === "R" ? -24 : 0, cc = lat(mid, d);
      if (sd === "X") return strip(mid - ra, mid + ra, yp(-20), yp(20));
      return oval(cc, c[2], c[3], ra, rb);
    };
    ["water", "sand"].forEach(kind => { const pl = String(a[kind] || "").split(",").map(x => spot(kind, x)).filter(Boolean); if (pl.length) g[kind] = (g[kind] || []).concat(pl); });
    if (pts.length > 2) H.path = pts.map(q => [Math.round(q[0]), Math.round(q[1])]);
    H.shp = 1;
  };

  /* 沿一條折線（公尺座標）兩側各 w 公尺的帶子，從 s0 到 s1 公尺 */
  const band = (pl, w, s0, s1) => {
    const seg = []; let tot = 0; for (let i = 1; i < pl.length; i++) { const d = Math.hypot(pl[i][0] - pl[i - 1][0], pl[i][1] - pl[i - 1][1]); seg.push([tot, d, pl[i - 1], pl[i]]); tot += d; }
    if (!seg.length) return null; s0 = Math.max(-25, s0); s1 = Math.min(tot + 25, s1); if (s1 - s0 < 5) return null;
    const at = s => { const g = seg.find(z => s <= z[0] + z[1]) || seg[seg.length - 1], d = g[1] || 1, t = (s - g[0]) / d, ux = (g[3][0] - g[2][0]) / d, uy = (g[3][1] - g[2][1]) / d; return [g[2][0] + ux * (s - g[0]), g[2][1] + uy * (s - g[0]), ux, uy, t]; };
    const L = [], R = []; for (let s = s0; ; s = Math.min(s1, s + 10)) { const [x, y, ux, uy] = at(s); L.push([x - uy * w, y + ux * w]); R.push([x + uy * w, y - ux * w]); if (s >= s1) break; }
    return L.concat(R.reverse());
  };

  /* 新格式 → 桿弟的一座球場（和 REPORT.geo 的多邊形） */
  const toCaddie = (M, ix) => {
    ix = ix || BY[M.course] || {}; const labs = M.nines.length ? M.nines.map(n => n.label) : [""], fr0 = courseFrame(M.boundary ? [Math.min(...M.boundary.map(p => p[0])), Math.min(...M.boundary.map(p => p[1])), Math.max(...M.boundary.map(p => p[0])), Math.max(...M.boundary.map(p => p[1]))] : ix.bb, M.center ? M.center[0] : ix.c);
    const L = labs.map(lb => { const nn = M.nines.find(n => n.label === lb); return { cid: (nn && nn.cid) || (!M.nines.length && M.garmin[0]) || `cm:${M.course}:${lb || 0}`, label: lb.replace(/_/g, " "), holes: [] }; }), geo = {};
    M.holes.forEach(Hm => {
      const j = Math.max(0, labs.indexOf(Hm.nine)), Ly = L[j], one = k => Hm.items.find(i => i.kind === k), all = k => Hm.items.filter(i => i.kind === k);
      const card = (() => { const c = {}; M.tees.forEach(t => { if (/^\d+$/.test(Hm.attrs[t] || "")) c[t] = +Hm.attrs[t]; }); if (c["白"]) return c["白"]; const ts = M.tees.filter(t => c[t]); return ts.length ? c[ts[ts.length >> 1]] : null; })();
      const fr = one("frame"), t = one("tee"), p = one("pin"), r = one("route"), todo = all("todo").map(i => i.note), g = {};
      const tyd = t && /^\d+$/.test(t.attrs.yd || "") ? +t.attrs.yd : null;
      let H;
      if (t && p && !todo.some(x => /圖未確認/.test(x))) {
        let ll, k;
        if (fr) { ll = frameLL(fr.coords.slice(0, 3), +(fr.attrs.size || SIZE)); k = +fr.attrs.k; }
        else { k = +Math.max(0.3, distM(t.coords[0], p.coords[0]) / YD / 540).toFixed(4); ll = aimLL(t.coords[0], p.coords[0], k); }
        const P = q => px(ll, q[0], q[1]);
        H = { h: Hm.n, par: Hm.par || 4, yd: tyd || card, k, ll, tee: rnd(P(t.coords[0])), pin: rnd(P(p.coords[0])), pll: p.coords[0].slice(), cm: fr ? 1 : 2 };
        H.path = r ? r.coords.map(q => rnd(P(q))) : [H.tee.slice(), H.pin.slice()]; H.tees = all("tee").map(q => rnd(P(q.coords[0]))); /* 每一種發球台 */
        { const c = M.tees.map(t => +Hm.attrs[t]).filter(v => v > 0); if (c.length) H.ydF = Math.min(...c); } /* 計分卡上最短（最前面）的發球台幾碼：判斷開球是不是忘了按（teemiss.js） */
        if (todo.some(x => /發球台是猜的/.test(x))) H.tee_guess = 1;
        /* 樹林、球道帶著來源 src（成績頁「開球」只相信描過的球道，roundmap.js）；樹林：dens（0–1，多密）跟著多邊形走（畫圖用，沒有＝預設）；同時包住發球台和旗桿的「樹林」一定是錯的（例如描的時候洞不見了、整張圖都是樹林，2026-12-18 揚昇 4、8 洞），不用 */
        ["outline", "fairway", "green", "sand", "water", "tree"].forEach(kd => all(kd).forEach(it => { if (it.coords.length < 3) return; const pl = it.coords.map(q => rnd(P(q))); if (kd === "tree") { if (inPoly(H.tee, pl) && inPoly(H.pin, pl)) { H.badTree = (H.badTree || 0) + 1; return; } const dn = parseFloat(it.attrs.dens); if (dn >= 0 && dn <= 1) pl.dens = dn; } if ((kd === "tree" || kd === "fairway") && it.src) pl.src = it.src; (g[kd] = g[kd] || []).push(pl); }));
        if (!g.outline) {
          /* 沒有球洞範圍（不是從 Garmin 描的）：照格式的預設推，桿弟的球位、樹林判斷才有東西可以看（docs/guide/course_model.md「缺的東西怎麼畫」） */
          const lat0 = p.coords[0][0], kx = mlon(lat0), loc = q => [(q[1] - p.coords[0][1]) * kx, (q[0] - lat0) * MLAT], back = q => [lat0 + q[1] / MLAT, p.coords[0][1] + q[0] / kx];
          const pl = (r ? r.coords : [t.coords[0], p.coords[0]]).map(loc), tot = pl.slice(1).reduce((a, q, i) => a + Math.hypot(q[0] - pl[i][0], q[1] - pl[i][1]), 0), par = H.par;
          const o = band(pl, par === 3 ? 30 : 40, -15, tot + 25); if (o) { g.outline = [o.map(q => rnd(P(back(q))))]; H.inf = (H.inf || 0) | 1; }
          if (!g.fairway && par >= 4) { const f = band(pl, 15, Math.max(par === 5 ? 150 : 110, tot / 3), tot - 22); if (f) { g.fairway = [f.map(q => rnd(P(back(q))))]; H.inf = (H.inf || 0) | 2; } }
        }
      } else { const sc = schHole(Hm.n, Hm.par, card || tyd, fr0 ? fr0.c : null), sh = one("shape"); if (sh) schBend(sc, sh.attrs); H = sc.H; Object.assign(g, sc.g); }
      if (!H) return;
      Ly.holes.push(H); geo[Ly.cid] = geo[Ly.cid] || {}; geo[Ly.cid][String(H.h)] = g;
    });
    const c = M.center ? M.center[0] : fr0 ? fr0.c : null;
    return { course: { short: M.course, name: M.name, n: ix.n || 0, last: ix.last || "", region: M.region, _bnd: M.boundary || [], ll: c ? [+c[0].toFixed(5), +c[1].toFixed(5)] : null, cm: 1, full: 1, layouts: L.filter(x => x.holes.length) }, geo };
  };

  /* 還沒讀檔的球場：照索引先排好分區和每一洞（沒有位置），讀到之後同一個位置換成真的 */
  /* 自己新增的球場（mycourses.js）：沒有圖、沒有洞長、沒有旗桿。走示意洞那一套（caddie.js 的 schSync）：第一下「＋」當發球台、往前打的方向朝上，照 GPS 擺點；my＝碼數、建議、旗桿一律不寫，pk＝標準桿填過了 */
  const myHolder = x => ({ short: x.s, name: x.nm, n: 0, last: "", region: "", ll: x.c, cm: 1, full: 1, my: x.my, layouts: x.L.map(L => ({ cid: L.cid, label: "", holes: L.h.map(z => ({ h: z[0], par: z[1] || 4, pk: !!z[1], yy: z[2] || 0, dg: ((MYC.get(x.s) || {}).d || {})[z[0]] || "", yd: 432, k: 0.8, ll: schLL(x.c || [0, 0], 432, 0.8, 0).ll, tee: [365, 650], pin: [365, 110], path: [[365, 650], [365, 110]], unk: 1, sch: 1, my: 1 })) })) });
  const schLen = (par, yd) => yd || SCH_YD[par] || SCH_YD[4];
  /* 沒有圖的球場畫的示意洞（使用者 2027-01-02：「還是需要有一個內建地圖，就是一個示意圖，要不然打起來超奇怪」）：發球台在下，往上打。還沒打之前照他填的碼數（yd）、沒有就照標準桿畫那麼長（3→150、4→360、5→500 碼）；打過的點就是球道的走向（偏 18 碼以內當直的），後面接剩下的長度；
     在果嶺上按過，旗子就在那裡。只是樣子：碼數、建議都不從這裡算。人往哪裡走，剩下的就往哪裡畫，旗子一定在人的前面（walk＝人從最後那一點往哪裡走：{ a 方向, d 碼 }；d 只有快走到旗子、或走過頭才給，平常照設定的碼數畫，剩多少才對得上；past＝已經走過轉角，不再彎一次）。圖框固定一格 0.8 碼，點不用跟著重算。P＝打過的點（圖上），pin＝第一推的位置或 null。回傳 { path, pin, g } */
  const mySchem = (par, P, pin, walk, yd, dog, seed) => { const k = 0.8, yp = v => v / k, T = [365, 650], hy = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), /* 定位突然跳到很遠的點不拿來畫（圖會大到畫不完、畫面卡住）；碼數照樣是量到的 */ Q = [T].concat(P.filter((p, i) => hy(p, T) < yp(1200) && hy(p, i ? P[i - 1] : T) > yp(12))), E = Q[Q.length - 1];
    if (pin && hy(pin, T) > yp(1200)) pin = null; if (pin) { if (hy(E, pin) < yp(12) && Q.length > 1) Q.pop(); Q.push(pin); } else { const go = Q.slice(1).reduce((a, p, i) => a + hy(p, Q[i]), 0), left = Math.max(yp(25), yp(schLen(par, yd)) - go, walk ? yp(walk.d) : 0), A = Q.length > 1 ? Q[Q.length - 2] : [T[0], T[1] + 1], d = hy(A, E) || 1, u = walk && Q.length > 1 ? [Math.sin(walk.a), -Math.cos(walk.a)] : [(E[0] - A[0]) / d, (E[1] - A[1]) / d]; /* 狗腿：還沒打過轉角（全長的一半多一點）就照他選的那一邊彎 40 度；打過了，點本身就是彎的 */ const all = go + left, w = (dog === "L" || dog === "R") && (!walk || (!walk.d && !walk.past)) ? all * 0.55 - go : 0; if (w > yp(20)) { const a = (dog === "L" ? -40 : 40) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), K = [E[0] + u[0] * w, E[1] + u[1] * w]; Q.push(K, [K[0] + (u[0] * c - u[1] * s) * (left - w), K[1] + (u[0] * s + u[1] * c) * (left - w)]); } else Q.push([E[0] + u[0] * left, E[1] + u[1] * left]); }
    const dp = (a, b) => { let m = 0, mi = -1; for (let i = a + 1; i < b; i++) { const L = hy(Q[a], Q[b]) || 1, e = Math.abs((Q[b][0] - Q[a][0]) * (Q[a][1] - Q[i][1]) - (Q[a][0] - Q[i][0]) * (Q[b][1] - Q[a][1])) / L; if (e > m) { m = e; mi = i; } } return m > yp(18) ? dp(a, mi).slice(0, -1).concat(dp(mi, b)) : [Q[a], Q[b]]; };
    let R = dp(0, Q.length - 1); for (let n = 0; n < 2 && R.length > 2; n++) { const o = [R[0]]; for (let i = 0; i < R.length - 1; i++) { const a = R[i], b = R[i + 1], m = t => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; if (i) o.push(m(0.25)); if (i < R.length - 2) o.push(m(0.75)); } o.push(R[R.length - 1]); R = o; }
    const seg = []; let len = 0; for (let i = 1; i < R.length; i++) { const d = hy(R[i], R[i - 1]) || 1; seg.push([len, d, R[i - 1], (R[i][0] - R[i - 1][0]) / d, (R[i][1] - R[i - 1][1]) / d]); len += d; }
    const at = s => { const z = s <= 0 ? seg[0] : (seg.find(q => s <= q[0] + q[1]) || seg[seg.length - 1]), t = s - z[0]; return [z[2][0] + z[3] * t, z[2][1] + z[4] * t, z[3], z[4]]; }, lat = (s, d) => { const [x, y, ux, uy] = at(s); return [Math.round(x + uy * d), Math.round(y - ux * d)]; }, /* 邊緣、球道、樹林沿路有自然的寬窄，每一洞不一樣（seed＝球場＋洞號），同一洞每次都一樣；不畫沙坑、水：不知道的障礙不能畫 */ sn = [0, 1, 2, 3, 4, 5].map(i => { const v = Math.sin((seed || 1) * 12.9898 + i * 78.233) * 43758.5453; return (v - Math.floor(v)) * 6.283; }), wv = (i, s) => 0.6 * Math.sin(s / yp(34) + sn[i]) + 0.4 * Math.sin(s / yp(15) + sn[(i + 3) % 6]), strip = (s0, s1, a0, b0, wa, wb) => { const A = [], B = [], r = Math.min(yp(14), (b0 - a0) / 2, (s1 - s0) / 2); for (let s = s0; ; s = Math.min(s1, s + yp(7))) { const a = a0 + (wa ? wa(s) : 0), b = b0 + (wb ? wb(s) : 0), e = Math.min(s - s0, s1 - s), c = e < r ? (b - a) / 2 * (1 - Math.sqrt(Math.max(0, 1 - Math.pow(1 - e / r, 2)))) : 0; A.push(lat(s, a + c)); B.push(lat(s, b - c)); if (s >= s1) break; } return A.concat(B.reverse()); };
    const G = R[R.length - 1], g = { green: [Array.from({ length: 20 }, (_, i) => { const a = i / 20 * 2 * Math.PI; return [Math.round(G[0] + Math.cos(a) * yp(14)), Math.round(G[1] + Math.sin(a) * yp(16))]; })], outline: [strip(-yp(26), len + yp(34), -yp(60), yp(60), s => yp(11) * wv(0, s), s => yp(11) * wv(1, s))], tree: [] }; [-1, 1].forEach(sd => { const n = Math.max(2, Math.round(len / yp(130))), L = (len + yp(30)) / n; for (let i = 0; i < n; i++) { const a = -yp(10) + i * L, pl = strip(a, a + L, sd < 0 ? -yp(88) : yp(36), sd < 0 ? -yp(36) : yp(88), sd < 0 ? null : s => yp(8) * wv(2, s), sd < 0 ? s => yp(8) * wv(3, s) : null); pl.dens = 0.5 + 0.45 * Math.abs(Math.sin(sn[i % 6] + sd + i * 1.7)); g.tree.push(pl); } });
    const s0 = len > yp(420) ? yp(150) : yp(110); if (len - yp(24) - s0 > yp(50)) g.fairway = [strip(s0, len - yp(22), -yp(17), yp(17), s => yp(6) * wv(4, s), s => yp(6) * wv(5, s))]; return { path: R.map(q => [Math.round(q[0]), Math.round(q[1])]), pin: [Math.round(G[0]), Math.round(G[1])], g }; };
  const holder = x => { if (x.my) return myHolder(x); const fr = courseFrame(x.bb, x.c); return { short: x.s, name: x.nm, n: x.n || 0, last: x.last || "", region: x.rg, ll: x.c, cm: 1, full: 0, layouts: x.L.map(L => ({ cid: L.cid, label: String(L.lb || "").replace(/_/g, " "), holes: fr ? L.h.map(z => Object.assign(noposHole(z[0], z[1], z[2], fr), { ld: 1 })) : [] })).filter(L => L.holes.length) }; };

  /* ---------- 瀏覽器：讀檔、存手機、空拍圖 ---------- */
  /* 球道的邊上放寬幾碼（來源不同，準的程度不同；為什麼是 5 碼看 roundmap.js 的 onFairway）。成績頁的「上不上球道」、桿弟猜球位都用這一份 */
  const FWS = { garmin: 5, osm: 0, manual: 0, web: 0, aerial: 0, gps: 0 };
  const edgeD = (q, pl) => { let m = Infinity; pl.forEach((a, i) => { const b = pl[(i + 1) % pl.length], vx = b[0] - a[0], vy = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * vx + (q[1] - a[1]) * vy) / (vx * vx + vy * vy || 1))); m = Math.min(m, Math.hypot(q[0] - a[0] - t * vx, q[1] - a[1] - t * vy)); }); return m; };
  /* 桿弟猜球位：在球道裡，或離偏窄的球道（從球洞圖描的）放寬的碼數以內；在樹林裡不放寬。
     那一洞沒有畫球道（全台 26 座整座都沒有）：離球路 LINE 碼內就當成球道，很偏的才是長草（使用者 2026-12-31；原本全部是長草）。15 碼＝手錶記過的 1157 球裡和手錶最一致的（80%，和有畫球道的照圖判斷一樣；15 碼外只有 27% 在球道） */
  const LINE = 15, segD = (q, a, b) => { const vx = b[0] - a[0], vy = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * vx + (q[1] - a[1]) * vy) / (vx * vx + vy * vy || 1))); return Math.hypot(q[0] - a[0] - t * vx, q[1] - a[1] - t * vy); };
  const nearFw = (H, geo, q) => { if (((geo && geo.tree) || []).some(pl => inPoly(q, pl))) return false; const F = (geo && geo.fairway) || []; if (F.length) return F.some(pl => FWS[pl.src] > 0 && edgeD(q, pl) * H.k <= FWS[pl.src]); if (!H.ll || H.sch || H.nopos || H.unk) return false; const P = H.path && H.path.length > 1 ? H.path : [H.tee, H.pin]; return P.some((b, i) => i > 0 && segD(q, P[i - 1], b) * H.k <= LINE); };
  if (typeof window === "undefined" || typeof indexedDB === "undefined") return { FWS, edgeD, nearFw, parse, toCaddie, holder, px, frameLL, aimLL, schLL, IDX };
  /* 讀手機裡的存檔、上網抓都有時間上限（2026-12-25 上場：讀檔一直沒有回應，桿弟停在「讀取球場…」，只能把 App 滑掉）。沒回應的資料庫連線丟掉，下一次重開 */
  const LIM = { db: 4000, txt: 1200, net: 9000, again: 2500 }, late = (p, ms, why) => new Promise((ok, no) => { const t = setTimeout(() => no(new Error(why)), ms); p.then(v => { clearTimeout(t); ok(v); }, e => { clearTimeout(t); no(e); }); });
  let dbP = null, dbC = null; const dbDrop = () => { const d = dbC; dbP = dbC = null; try { if (d) d.close(); } catch (e) {} };
  const db = () => dbP || (dbP = new Promise((ok, no) => { const q = indexedDB.open("mi-course", 1); q.onupgradeneeded = () => { const d = q.result; ["txt", "tile", "aer"].forEach(s => { if (!d.objectStoreNames.contains(s)) d.createObjectStore(s); }); }; q.onsuccess = () => { dbC = q.result; dbC.onclose = dbC.onversionchange = dbDrop; ok(dbC); }; q.onerror = () => no(q.error); }).catch(e => { dbP = null; throw e; }));
  const tx = (st, mode, fn, ms) => late(db().then(d => new Promise((ok, no) => { const t = d.transaction(st, mode), s = t.objectStore(st); let r; const q = fn(s); if (q) q.onsuccess = () => { r = q.result; }; t.oncomplete = () => ok(r); t.onerror = () => no(t.error); t.onabort = () => no(t.error); })), ms || LIM.db, "dbslow").catch(e => { if (e && e.message === "dbslow") { dbDrop(); log("cmdb", { slow: st, mode }); } throw e; });
  /* 離開這一頁就放掉資料庫：被瀏覽器凍起來的上一頁不能鎖住下一頁 */
  addEventListener("pagehide", dbDrop);
  const get = (st, k, ms) => tx(st, "readonly", s => s.get(k), ms).catch(() => null), put = (st, k, v) => tx(st, "readwrite", s => s.put(v, k)).catch(() => null), del = (st, k) => tx(st, "readwrite", s => s.delete(k)).catch(() => null);
  const log = (ev, o) => { try { if (typeof clog === "function") clog(ev, o); } catch (e) {} };

  /* 還沒讀到球場時暫時的圖框（整座球場一個） */
  const holdLL = short => { const x = BY[short], fr = x && courseFrame(x.bb, x.c); return fr ? fr.ll : null; };
  let SEC = null; const done = {}, busy = {}, FULL = {};
  const apply = (short, M) => {
    const C = SEC && SEC.data.find(c => c.short === short); if (!C) return;
    const { course, geo } = toCaddie(M, BY[short]);
    /* 分區和洞的順序和索引一樣（同一個檔產生的），mi-caddie、紀錄的鍵（簡稱|分區|洞號）不會跑掉 */
    Object.assign(C, course, { layouts: course.layouts.length ? course.layouts : C.layouts });
    Object.keys(geo).forEach(cid => { REPORT.geo[cid] = geo[cid]; });
    FULL[short] = C; done[short] = 1; window.dispatchEvent(new CustomEvent("cd-loaded", { detail: short }));
  };
  /* 上網抓：LIM.net 沒抓完就放棄；第一次可以用瀏覽器快取裡的同一版（網址帶內容的雜湊），之後一定重抓 */
  const nets = new Set(), net = async (short, hs, n) => {
    const ac = new AbortController(), o = { t: Date.now(), ac }; nets.add(o);
    try { return await late((async () => { const r = await fetch(BASE + encodeURIComponent(short) + ".txt?v=" + hs, { cache: n ? "reload" : "default", signal: ac.signal }); if (!r.ok) throw new Error("HTTP " + r.status); return r.text(); })(), LIM.net, "netslow"); }
    catch (e) { ac.abort(); throw e; } finally { nets.delete(o); }
  };
  /* 一座球場的檔（桿弟和成績頁「開球」共用同一份快取）：手機裡有、而且和網站上的是同一版就直接用；不同版、沒有、或手機的存檔 LIM.txt 內沒有回應就從網站抓，抓不到（沒網路）先用手機裡舊的。回傳 { txt, how, err }，都沒有時 txt 是 null */
  const tries = {}, text = async short => {
    const ix = BY[short]; if (!ix) return { txt: null }; const n = tries[short] || 0; tries[short] = n + 1;
    const c = await get("txt", short, n ? LIM.db : LIM.txt); if (c && c.hs === ix.hs) return { txt: c.txt, how: "cache" };
    try { const txt = await net(short, ix.hs, n); put("txt", short, { hs: ix.hs, txt, t: Date.now() }); return { txt, how: "net" }; }
    catch (e) { return { txt: c ? c.txt : null, how: "stale", err: String(e && e.message || e) }; }
  };
  /* 沒讀到就一直再試（畫面看得到時）；回到畫面、網路恢復時，卡住的那一次馬上放掉重抓 */
  const want = new Set(), FAIL = {}; let againT = 0; const offline = short => !(BY[short] && BY[short].my) && (!!FAIL[short] || (!done[short] && navigator.onLine === false));
  const again = () => { clearTimeout(againT); againT = setTimeout(() => { if (document.visibilityState === "hidden") return; want.forEach(s => load(s)); }, LIM.again); };
  const wake = () => { if (document.visibilityState === "hidden" || !want.size) return; nets.forEach(o => { if (Date.now() - o.t > 2000) o.ac.abort(); }); want.forEach(s => load(s)); };
  document.addEventListener("visibilitychange", wake); addEventListener("pageshow", wake); addEventListener("online", wake);
  const load = short => {
    if (done[short]) return Promise.resolve(true); if (busy[short]) return busy[short];
    const ix = BY[short]; if (!ix) return Promise.resolve(false); if (ix.my) return Promise.resolve(true); want.add(short);
    return (busy[short] = (async () => {
      const t0 = Date.now(), { txt, how, err } = await text(short); if (err) log("cmload", { s: short, err, have: !!txt, n: tries[short], ms: Date.now() - t0 }); if (!txt) { again(); if (!FAIL[short]) { FAIL[short] = 1; window.dispatchEvent(new CustomEvent("cd-wait", { detail: short })); } return false; } delete FAIL[short];
      try { apply(short, parse(txt)); want.delete(short); log("cmload", { s: short, how, n: tries[short], ms: Date.now() - t0 }); return true; } catch (e) { want.delete(short); log("cmload", { s: short, err: "parse " + (e && e.message) }); return false; }
    })().finally(() => { delete busy[short]; }));
  };
  /* 人在哪一座球場附近（4 公里內）就先讀那一座：GPS 才對得到洞 */
  const near = (lat, lon) => { IDX.forEach(x => { if (!x.c || done[x.s] || busy[x.s]) return; if (Math.hypot((lat - x.c[0]) * 111.2, (lon - x.c[1]) * 111.2 * Math.cos(lat * Math.PI / 180)) < 4) load(x.s); }); };
  /* 人附近有球場還在讀：先不判斷在不在球場（不然一打開就被當成不在球場切到預覽），讀到之後 cd-loaded 會用最後一次定位重算 */
  const pending = (lat, lon) => { near(lat, lon); return IDX.some(x => busy[x.s] && x.c && Math.hypot((lat - x.c[0]) * 111.2, (lon - x.c[1]) * 111.2 * Math.cos(lat * Math.PI / 180)) < 4); };
  const inCourse = (short, lat, lon) => { const x = BY[short]; if (x && x.my) return !!x.c && Math.hypot((lat - x.c[0]) * 111.2, (lon - x.c[1]) * 111.2 * Math.cos(lat * Math.PI / 180)) < 3; if (!x || !x.bb) return false; const m = 0.0008; return lat > x.bb[0] - m && lat < x.bb[2] + m && lon > x.bb[1] - m && lon < x.bb[3] + m; };

  /* 搜尋：簡稱、全名、別名（舊名、英文名）、縣市、鄉鎮 */
  const norm = s => String(s || "").toLowerCase().replace(/[\s・·\-（）()]/g, "").replace(/台/g, "臺");
  const match = (short, q) => { q = norm(q); if (!q) return true; const x = BY[short]; return [short, x && x.nm, x && x.rg, ...((x && x.al) || [])].some(s => norm(s).includes(q)); };
  /* 這座球場有多少洞有位置：2＝都有（給建議）、1＝部分、0＝只有計分卡 */
  const level = short => { const x = BY[short]; if (!x) return 2; const hs = x.L.flatMap(L => L.h), ok = hs.filter(z => z[3] === 2).length; return ok === hs.length ? 2 : ok ? 1 : 0; };

  /* ---------- 空拍圖：國土測繪中心正射影像（PHOTO2，臺灣通用）圖磚，存在手機 ---------- */
  const TWN = (lat, lon) => lat > 21.7 && lat < 26.5 && lon > 118 && lon < 122.3, ZS = [16, 17, 18, 19], KB = 20, CONC = 4;
  const turl = (z, x, y) => `https://wmts.nlsc.gov.tw/wmts/PHOTO2/default/GoogleMapsCompatible/${z}/${y}/${x}`;
  const AER = {}, KEYS = new Map(); let aerReady = null;
  const aerInit = () => aerReady || (aerReady = late(db().then(d => new Promise(ok => { const out = {}; try { const t = d.transaction("aer", "readonly"), s = t.objectStore("aer"), q = s.openCursor(); q.onsuccess = () => { const c = q.result; if (c) { out[c.key] = c.value; c.continue(); } else ok(out); }; q.onerror = () => ok(out); } catch (e) { ok(out); } })), LIM.db, "dbslow").then(o => { Object.assign(AER, o); Object.values(o).forEach(r => (r.keys || []).forEach(k => KEYS.set(k, (KEYS.get(k) || 0) + 1))); }).catch(() => { aerReady = null; dbDrop(); }));
  /* 要哪些圖磚：球場範圍＋每一洞的發球台、旗桿、輪廓（向外 60 公尺），16 到 19 級 */
  const tilesOf = short => {
    const C = SEC && SEC.data.find(c => c.short === short), x = BY[short]; if (!C || !x || !x.c) return [];
    const pts = []; C.layouts.forEach(L => L.holes.forEach(H => { if (H.nopos || H.sch || !H.ll) return; const g = (REPORT.geo[L.cid] || {})[H.h] || {}, inv = q => { const a = H.ll, X = q[0] - a[4], Y = q[1] - a[7], det = a[2] * a[6] - a[3] * a[5]; return [a[0] + (-a[5] * X + a[2] * Y) / det, a[1] + (a[6] * X - a[3] * Y) / det]; }; [H.tee, H.pin, ...(H.path || [])].forEach(q => pts.push(inv(q))); (g.outline || []).forEach(poly => poly.forEach((q, i) => { if (i % 3 === 0) pts.push(inv(q)); })); }));
    const bnd = C._bnd || []; const lat0 = x.c[0], kx = mlon(lat0), loc = q => [(q[1] - x.c[1]) * kx, (q[0] - lat0) * MLAT], P = pts.map(loc), B = bnd.map(loc);
    const inB = q => { let c = false; for (let i = 0, k = B.length - 1; i < B.length; k = i++) { const [xi, yi] = B[i], [xk, yk] = B[k]; if ((yi > q[1]) !== (yk > q[1]) && q[0] < (xk - xi) * (q[1] - yi) / (yk - yi) + xi) c = !c; } return c; };
    const segD = (q, a, b) => { const vx = b[0] - a[0], vy = b[1] - a[1], L2 = vx * vx + vy * vy || 1, t = Math.max(0, Math.min(1, ((q[0] - a[0]) * vx + (q[1] - a[1]) * vy) / L2)); return Math.hypot(q[0] - a[0] - t * vx, q[1] - a[1] - t * vy); };
    const all = P.concat(B); if (!all.length) return [];
    const la = [...pts, ...bnd].map(q => q[0]), lo = [...pts, ...bnd].map(q => q[1]), out = [];
    ZS.forEach(z => { const n = 2 ** z, txf = l => Math.floor((l + 180) / 360 * n), tyf = l => { const r = l * Math.PI / 180; return Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n); }, X2 = v => v / n * 360 - 180, Y2 = v => Math.atan(Math.sinh(Math.PI * (1 - 2 * v / n))) * 180 / Math.PI;
      const m = 0.001, ax = txf(Math.min(...lo) - m), bx = txf(Math.max(...lo) + m), ay = tyf(Math.max(...la) + m), by = tyf(Math.min(...la) - m), half = 40075016 * Math.cos(lat0 * Math.PI / 180) / n * 0.75;
      for (let X = ax; X <= bx; X++) for (let Y = ay; Y <= by; Y++) { const q = loc([(Y2(Y) + Y2(Y + 1)) / 2, (X2(X) + X2(X + 1)) / 2]), lim = 60 + half; let ok = B.length > 2 && inB(q); if (!ok && B.length > 1) for (let i = 0; i < B.length && !ok; i++) if (segD(q, B[i], B[(i + 1) % B.length]) <= lim) ok = true; if (!ok) for (let i = 0; i < P.length && !ok; i++) if (Math.hypot(q[0] - P[i][0], q[1] - P[i][1]) <= lim) ok = true; if (ok) out.push(`${z}/${X}/${Y}`); } });
    return out;
  };
  const aerOK = short => { const x = BY[short]; return !!(x && !x.my && x.c && TWN(x.c[0], x.c[1])); };
  const aerInfo = short => { const r = AER[short]; return r ? { done: r.n >= r.want, n: r.n, want: r.want, mb: r.bytes / 1048576, t: r.t } : null; };
  let stop = null; const RUN = { s: null, pct: 0 };
  /* 下載：一次最多 4 張，只抓還沒有的；斷了可以接著抓（已經存的不重抓） */
  const aerGet = async (short, prog) => {
    await aerInit(); await load(short); const keys = tilesOf(short); if (!keys.length) throw new Error("沒有範圍");
    const r = AER[short] || { keys: [], bytes: 0, n: 0 }, have = new Set(r.keys); r.want = keys.length; let i = 0, fail = 0, cancel = false; stop = () => { cancel = true; };
    const todo = keys.filter(k => !have.has(k) && !KEYS.has(k)), shared = keys.filter(k => !have.has(k) && KEYS.has(k));
    shared.forEach(k => { have.add(k); KEYS.set(k, (KEYS.get(k) || 0) + 1); });
    r.keys = [...have]; r.n = r.keys.length; prog && prog(r.n, r.want, r.bytes);
    const one = async k => { const [z, x, y] = k.split("/"); for (let a = 0; a < 3 && !cancel; a++) { try { const res = await fetch(turl(z, x, y), { mode: "cors", credentials: "omit" }); if (!res.ok) throw new Error(res.status); const b = await res.blob(); if (!/^image\//.test(b.type || "image/jpeg")) throw new Error("type"); await put("tile", k, b); have.add(k); KEYS.set(k, (KEYS.get(k) || 0) + 1); r.bytes += b.size; return; } catch (e) { await new Promise(ok => setTimeout(ok, 800 * (a + 1))); } } fail++; };
    const work = async () => { while (!cancel && i < todo.length) { const k = todo[i++]; await one(k); r.keys = [...have]; r.n = r.keys.length; prog && prog(r.n, r.want, r.bytes); if (r.n % 20 === 0) put("aer", short, Object.assign({}, r, { t: Date.now() })); } };
    const t0 = Date.now(); await Promise.all(Array.from({ length: CONC }, work));
    r.t = Date.now(); AER[short] = r; await put("aer", short, r); stop = null; log("aerget", { s: short, n: r.n, want: r.want, mb: +(r.bytes / 1048576).toFixed(1), fail, cancel, ms: Date.now() - t0 });
    return { n: r.n, want: r.want, fail, cancel };
  };
  const aerDel = async short => { await aerInit(); const r = AER[short]; if (!r) return; for (const k of r.keys) { const c = (KEYS.get(k) || 1) - 1; if (c <= 0) { KEYS.delete(k); await del("tile", k); } else KEYS.set(k, c); } delete AER[short]; await del("aer", short); URLS.forEach(u => URL.revokeObjectURL(u)); URLS.clear(); log("aerdel", { s: short }); };
  /* 畫面上要一張圖磚：手機裡有就給 blob 網址，沒有就是 null（不上網抓） */
  const URLS = new Map();
  const tileHref = (z, x, y) => { const k = `${z}/${x}/${y}`; if (URLS.has(k)) return Promise.resolve(URLS.get(k)); if (!KEYS.has(k)) return Promise.resolve(null); return get("tile", k).then(b => { if (!b) return null; const u = URL.createObjectURL(b); URLS.set(k, u); if (URLS.size > 700) { const f = URLS.keys().next().value; URL.revokeObjectURL(URLS.get(f)); URLS.delete(f); } return u; }); };
  const hasAer = short => !!(AER[short] && AER[short].n);
  const zoomOf = z => Math.max(ZS[0], Math.min(ZS[ZS.length - 1], z));

  /* 地圖左上角「空拍」鍵按了還沒下載：當場下載這座球場（prog 回報 0–1、done 回報結果）；再按一次由 aerStop 取消 */
  const AERWAIT = 12000; let aerNo = 0;
  /* 12 秒沒有任何進展（沒有網路、連線卡住）就停下來，寫「下載失敗，再按一次重試」；已經抓到的留著，下一次接著抓（使用者 2026-12-27：斷線時一直停在「下載中 0%」） */
  const aerStart = (short, prog, done) => { const no = ++aerNo; RUN.s = short; RUN.pct = 0; let last = Date.now(), n0 = -1, fin = false; const end = (r, e) => { if (fin || no !== aerNo) return; fin = true; clearInterval(iv); RUN.s = null; if (e) stop = null; done(r, e); };
    const iv = setInterval(() => { if (navigator.onLine === false || Date.now() - last > AERWAIT) { const s0 = stop; end(null, new Error("stall")); if (s0) s0(); } }, 500);
    aerGet(short, (n, w) => { if (n !== n0) { n0 = n; last = Date.now(); } RUN.pct = w ? n / w : 0; if (!fin) prog && prog(RUN.pct); }).then(res => end(res), e => end(null, e)); };
  const aerStop = () => { if (stop) stop(); };

  /* 啟動：先把全台的球場排好（還沒讀的先放索引），讀上次選的那一座再畫 */
  /* 先同步排好（還沒讀的球場畫「讀取球場…」），讀到之後發 cd-loaded，桿弟重畫那一洞：畫面不等讀檔，localStorage 的選擇也不會被晚到的畫面蓋掉 */
  const boot = sec => {
    SEC = sec; /* 手機轉橫、寬度變了會整頁重畫、再進來一次：讀好的球場要留著，不能換回還沒讀的（2026-12-25：打到一半變回「讀取球場…」，load 以為讀過了、不會再讀） */ sec.data = IDX.map(x => FULL[x.s] || holder(x)).filter(c => c.layouts.length);
    let want = null; try { const v = JSON.parse(localStorage.getItem("mi-caddie") || "null"); if (Array.isArray(v) && v[2]) want = v[2]; } catch (e) {}
    if (!want || !BY[want]) want = sec.data[0] && sec.data[0].short;
    aerInit().then(() => { if (want && done[want] && hasAer(want)) window.dispatchEvent(new CustomEvent("cd-loaded", { detail: want })); });
    if (want) setTimeout(() => load(want), 0);
  };
  /* 沒有位置的洞：右下角畫一條直的示意球道（發球台 → 旗桿，碼數照計分卡），不是真的方向 */
  const schem = H => { const d = h("div", "cd-schem"), sv = el("svg", { viewBox: "0 0 150 30", width: 150, height: 30 }, d); el("line", { x1: 12, y1: 15, x2: 132, y2: 15, stroke: "currentColor", "stroke-width": 6, "stroke-opacity": 0.25, "stroke-linecap": "round" }, sv); el("line", { x1: 12, y1: 15, x2: 132, y2: 15, stroke: "currentColor", "stroke-width": 1.4, "stroke-dasharray": "4 4" }, sv); el("circle", { cx: 12, cy: 15, r: 4, fill: "#fff", stroke: "#111", "stroke-width": 1.2 }, sv); el("line", { x1: 134, y1: 22, x2: 134, y2: 4, stroke: "currentColor", "stroke-width": 1.6 }, sv); el("polygon", { points: "134,4 146,8 134,12", fill: "#ff2d2d" }, sv); h("div", "cd-schem-t", d, `示意・Par ${H.par}${H.yd ? "・" + H.yd + " 碼" : ""}`); return d; };
  /* 剛新增、改名的球場：馬上進名單，不用重新載入 */ const addMy = x => { BY[x.s] = x; const C = myHolder(x); if (SEC) { const i = SEC.data.findIndex(c => c.my === x.my); if (i < 0) SEC.data.push(C); else SEC.data[i] = C; return SEC.data.findIndex(c => c.my === x.my); } return -1; };
  return { addMy, mySchem, schLen, FWS, edgeD, nearFw, schem, parse, toCaddie, holder, px, frameLL, aimLL, schLL, IDX, BY, holdLL, text, load, near, pending, inCourse, offline, match, level, boot, aerStart, aerStop, aerRun: RUN, aerOK, aerInfo, aerGet, aerDel, hasAer, tileHref, zoomOf, tilesOf, loaded: s => !!done[s] };
})();
if (typeof DRAW !== "undefined" && DRAW.caddie && CD.IDX.length) { const _cad = DRAW.caddie; DRAW.caddie = (sec, host) => { CD.boot(sec); _cad(sec, host); }; }
if (typeof module !== "undefined") module.exports = CD;
