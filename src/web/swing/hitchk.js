  /* ---- 切球要真的打到球才算一桿（使用者 2026-12-16：切球之前的試揮、對準時的晃桿、撥球、擦臉都不算；切球不保留空揮的情況）。
     只看切球那幾條（2c 切球、2d 送桿式、2e 橫推，S.chip）；全揮桿、空揮的測試集照舊。
     做法：從檔案解出站姿前 0.1 秒到擊球後 0.9 秒（每秒 15 格，只畫推的球位附近一塊、灰階；解碼最花時間，所以盡量少解，送桿式的擊球時間抓早了才往後再解一段）。
     站姿那幾格裡找像一顆球的小團（中心比外圈亮、離推的位置越近越好，取前五名），看它的亮度差隨時間：
     站姿到擊球大致一直在（桿頭晃過去擋住一下沒關係）、站姿 0.1 秒以後才不見（橫推小切抓的站姿會晚，2026-12-14 1348 第 2 桿球在站姿後 0.16 秒就走了）、不見之後 0.8 秒都沒回來、而且附近（0.12 個站姿高度內，兩腳附近不算）沒有多出一顆之前沒有的球
     （撥球、把球推到位置上是球移了十幾公分，還在畫面裡）＝球被打走了。找不到這樣的一團就不算這一桿。
     解不了檔案、站姿那一格沒有腳的位置（舊的樣本）就照舊留著，不因為量不到而刪掉真的揮桿。結果寫在除錯紀錄「切球有沒有打到球」。 ---- */
  /* 看球用的灰階。切球：亮度和紅色取大的——白球兩個一樣，橘色的球在草地上亮度只比草亮一點，紅色差一倍（2026-12-24：橘球旁邊晃桿，桿頭的反光比球亮，被當成球打走了）。
     全揮桿照舊只看亮度：它是看「最亮的那一顆有沒有不見」，加紅色會讓皮膚、泥土跟著變亮，空揮反而認不出來（測試集多兩桿假的） */
  SWING.ballGray = (d, n, st, red) => { const g = new Uint8Array(n); for (let i = 0, j = 0; i < n; i++, j += st) { const y = (d[j] * 77 + d[j + 1] * 150 + d[j + 2] * 29) >> 8; g[i] = red && d[j] > y ? d[j] : y; } return g; };
  /* 全揮桿的有色球（2026-12-24 17:44：桃紅色的球在草地上亮度和草一樣，程式盯著一根一直在的草，把真的打到的一桿當成空揮拿掉）：亮度沒看到球走掉時，再用「紅比綠多多少」看一次（草 0、皮膚和泥土 50 以下、桃紅和橘色的球 100 以上）。
     只會把一桿救回來，不會拿掉任何一桿 */
  SWING.ballRed = (d, n, st) => { const g = new Uint8Array(n); for (let i = 0, j = 0; i < n; i++, j += st) { const v = d[j] - d[j + 1]; g[i] = v > 0 ? v : 0; } return g; };
  SWING.hitRed = (r, FR, ts, cw, ch, gx, gy, hb, o) => { if (!o.full || !r || r.ok === true || !FR || FR.length !== ts.length) return r; const q = SWING.hitJudge(FR, ts, cw, ch, gx, gy, hb, Object.assign({}, o, { fcfg: Object.assign({}, o.fcfg || {}, { cmin: 70, cSure: 0 }) })); if (!q || q.ok !== true) return r; const z = Object.assign({}, r, { ok: true, x: q.x, y: q.y, c: q.c, td: q.td, col: 1 }); delete z.why; delete z.stay; delete z.sure; delete z.more; return z; };
  SWING.hitJudge = (F, ts, cw, ch, gx, gy, hb, o) => {
    /* 純計算（tests/hitchk_node.js）：F＝每一格的灰階小塊（cw×ch），ts＝秒，(gx,gy)＝推的球位（小塊裡的像素），hb＝站姿高度（像素），o＝{ addr, feet（兩腳中間，小塊裡的像素）, cfg } */
    const C = Object.assign({ cmin: 30, footF: 0.22, cRel: 0.5, okRel: 0.7, lateChip: 1.0, on: 0.5, after: 0.1, offS: 0.35, fr: 0.5, back: 0.8, newC: 0.6, mv: 0.12, foot: 0.18, nCand: 5, R: 0.22 }, o.cfg || {}, o.full ? Object.assign({ R: 0.35, footF: 0.28, early: 0.4, late: 0.6, trk: 3, cSure: 62 }, o.fcfg || {}) : {}), n = F.length, rb = Math.max(3, 0.011 * hb), ri = Math.max(1, Math.round(0.7 * rb)), rg = Math.max(ri + 1, Math.round(1.6 * rb)), ro = Math.max(rg + 2, Math.round(3 * rb)), R = C.R * hb;
    const pre = []; for (let k = 0; k < n; k++) if (ts[k] <= o.addr + 0.15) pre.push(k); if (pre.length < 2 || n < 10) return { ok: null, why: "畫格太少" };
    const med = L => { const M = new Float32Array(cw * ch), v = new Float32Array(L.length); for (let p = 0; p < M.length; p++) { for (let k = 0; k < L.length; k++) v[k] = F[L[k]][p]; v.sort(); M[p] = L.length & 1 ? v[L.length >> 1] : (v[(L.length >> 1) - 1] + v[L.length >> 1]) / 2; } return M; };
    const w1 = cw + 1, integ = M => { const I = new Float64Array(w1 * (ch + 1)); for (let y = 0; y < ch; y++) { let s = 0; for (let x = 0; x < cw; x++) { s += M[y * cw + x]; I[(y + 1) * w1 + x + 1] = I[y * w1 + x + 1] + s; } } return I; };
    const ai = (2 * ri + 1) ** 2, ag = (2 * rg + 1) ** 2, ao = (2 * ro + 1) ** 2 - ag, con = I => { const bx = (x0, y0, x1, y1) => I[y1 * w1 + x1] - I[y0 * w1 + x1] - I[y1 * w1 + x0] + I[y0 * w1 + x0]; return (x, y) => bx(x - ri, y - ri, x + ri + 1, y + ri + 1) / ai - (bx(x - ro, y - ro, x + ro + 1, y + ro + 1) - bx(x - rg, y - rg, x + rg + 1, y + rg + 1)) / ao; };
    const conF = (f, x, y) => { let si = 0, so = 0; for (let yy = y - ro; yy <= y + ro; yy++) { const r = yy * cw, dy = Math.abs(yy - y); for (let xx = x - ro; xx <= x + ro; xx++) { const g = f[r + xx], dx = Math.abs(xx - x); if (dx <= ri && dy <= ri) si += g; if (dx > rg || dy > rg) so += g; } } return si / ai - so / ao; };
    const cA = con(integ(med(pre.slice(-4)))), cands = [];
    for (let y = ro; y < ch - ro - 1; y++) for (let x = ro; x < cw - ro - 1; x++) { const d = Math.hypot(x - gx, y - gy); if (d > R || (C.footF && o.feet && Math.hypot(x - o.feet[0], y - o.feet[1]) < C.footF * hb)) continue; const c = cA(x, y); if (c < C.cmin) continue; cands.push([c * Math.exp(-0.5 * Math.pow(d / hb / 0.12, 2)), x, y, c]); }
    cands.sort((a, b) => b[0] - a[0]); const top = []; for (const q of cands) { if (top.length >= C.nCand) break; if (top.every(p => Math.hypot(p[1] - q[1], p[2] - q[2]) > 3 * rb)) top.push(q); }
    const tries = []; let best = null, more = 0; /* more：畫格不夠看到不見之後 back 秒（擊球時間抓早了），要再解到這個時間 */
    /* 切球：比最亮的那一顆暗很多（不到 cRel 倍）的不算（2026-12-21 練習場：球旁邊一堆球，空揮時球堆和球都一直在，旁邊一個暗暗的小點（桿頭、草）被擋一下就當成「打走了」） */ const cTop = top.reduce((m, q) => Math.max(m, q[3]), 0);
    for (const [, x, y, c0] of top) { if (!o.full && c0 < (C.cRel || 0) * cTop) { tries.push({ x, y, c: +c0.toFixed(1), why: "太暗" }); continue; }
      /* 全揮桿（空揮的判斷）：手拿著拍會晃，球在畫面上一格移幾個像素，所以每一格在上一格的位置附近（±trk 像素）找最亮的那一點跟著走；不見的那幾格位置不動（不會慢慢爬到球座上） */
      let px = x, py = y; const c = o.full && C.trk ? F.map(f => { let b = -1e9, bx = px, by = py; for (let dy = -C.trk; dy <= C.trk; dy++) for (let dx = -C.trk; dx <= C.trk; dx++) { const xx = px + dx, yy = py + dy; if (xx < ro || yy < ro || xx >= cw - ro - 1 || yy >= ch - ro - 1) continue; const v = conF(f, xx, yy); if (v > b) { b = v; bx = xx; by = yy; } } if (b > C.on * c0) { px = bx; py = by; } return b; }) : F.map(f => conF(f, x, y)), on = c.map(q => q > C.on * c0), tr = { x, y, c: +c0.toFixed(1), s: c.map(v => Math.round(v)) }; tries.push(tr);
      let dep = -1; for (let k = 1; k < n; k++) { if (on[k] || !on[k - 1] || ts[k] < o.addr + C.after) continue; if (ts[n - 1] < ts[k] + C.back - 0.07) { more = Math.max(more, ts[k] + C.back + 0.1); dep = -2; break; } let m = k, off = true, nn = 0; while (m < n && ts[m] < ts[k] + C.offS) { if (on[m]) { off = false; break; } m++; nn++; } if (!off || nn < 3 || ts[m - 1] < ts[k] + C.offS - 0.12) continue; let a = 0, b = 0; for (let j = 0; j < k; j++) if (ts[j] >= o.addr - 0.05) { b++; if (on[j]) a++; } if (!b || a / b < C.fr) continue; dep = k; break; }
      if (dep === -2) { tr.why = !o.last || o.atEnd ? "畫格不夠" : "太晚才不見"; if (!o.last) break; continue; } if (dep < 0) { tr.why = "一直在"; continue; } const td = ts[dep]; tr.td = +td.toFixed(2); if (o.full && o.hit != null && (td < o.hit - C.early || td > o.hit + C.late)) { tr.why = td < o.hit ? "太早不見" : "太晚不見"; continue; } if (!o.full && o.hit != null && C.lateChip && td > o.hit + C.lateChip) { tr.why = "太晚不見"; continue; } /* 切球：球在擊球之後 lateChip 秒還沒走，是後面撥球、拉球的動作（2026-12-21） */
      let back = false; for (let k = dep; k < n && ts[k] < td + C.back; k++) if (on[k]) back = true; if (back) { tr.why = "又出現"; continue; }
      /* 撥球、把球推到位置上：球移了一點、還在畫面裡（不見之後 0.3–0.8 秒，原本那裡附近多出一顆之前沒有的球；兩腳附近的不算，白鞋子會動） */ const L = []; for (let k = dep; k < n; k++) if (ts[k] >= td + 0.3 && ts[k] <= td + 0.8) L.push(k);
      if (L.length && !o.full) { const cB = con(integ(med(L))), fr = []; for (let yy = ro; yy < ch - ro - 1; yy += 2) for (let xx = ro; xx < cw - ro - 1; xx += 2) { const dd = Math.hypot(xx - x, yy - y); if (dd <= 2 * rb || dd > C.mv * hb) continue; if (o.feet && Math.hypot(xx - o.feet[0], yy - o.feet[1]) < C.foot * hb) continue; const b = cB(xx, yy); if (b < Math.max(C.cmin, C.newC * c0) || cA(xx, yy) > 0.35 * b) continue; fr.push([xx, yy, +b.toFixed(0)]); } if (fr.length) { tr.why = "移到旁邊"; tr.to = fr.slice(0, 3); continue; } }
      tr.ok = 1; if (o.full) { tr.why = "ok"; continue; } best = tr; break;
    }
    /* 全揮桿：看全部的候選，最亮的那一顆（球在太陽下最亮；桿頭的反光、草上的小點比較暗）說了算：它在擊球那一刻不見＝打走了，一直在＝這一下沒打到球（空揮）。
       只是球旁邊有別的球（練習場的球堆，2026-12-21）時最亮的常常是球堆裡的一顆：所以在擊球那一刻不見的那一顆只要有最亮的 okRel 倍，就算打走了（桿頭反光、草上的小點多半不到一半） */
    let stay = null; if (o.full) { const dd = tries.filter(t => t.why === "ok" || t.why === "一直在").sort((a, b) => b.c - a.c), dec = dd[0], ok2 = dd.find(t => t.why === "ok" && t.c >= C.okRel * (dec ? dec.c : 0)); if (ok2) best = ok2; else if (dec) stay = dec; }
    /* 全揮桿：確定沒打到（sure，2026-12-21 只有空揮的影片）：所有候選裡最亮的那一顆很亮（cSure 以上，練習場草地上真的打到、球沒找到時最亮的一直在的只有 56）、
       而且擊球之後還在（一直在，或擊球 late 秒以後才不見：空揮完走過去擋住），其他候選沒有一顆在擊球附近不見（ok）、又出現、移到旁邊、畫格不夠。只標記，拿不拿在 hitPost */
    let sure = 0; if (o.full && !best && C.cSure) { const tp = tries.slice().sort((a, b) => b.c - a.c)[0]; if (tp && tp.c >= C.cSure && (tp.why === "一直在" || tp.why === "太晚不見") && !tries.some(t => t.why === "ok" || t.why === "又出現" || t.why === "移到旁邊" || t.why === "畫格不夠")) { sure = 1; if (!stay) stay = tp; } }
    const g = { gx: Math.round(gx), gy: Math.round(gy), hb: Math.round(hb), ts: ts.map(t => +t.toFixed(2)) }; return best ? Object.assign({ ok: true, x: best.x, y: best.y, c: best.c, td: best.td, tries }, g) : stay ? Object.assign({ ok: false, why: sure && stay.why === "太晚不見" ? "太晚不見" : "一直在", stay: 1, sure, x: stay.x, y: stay.y, c: stay.c, tries }, g) : tries.some(t => t.why === "畫格不夠") ? Object.assign({ ok: null, why: "畫格不夠", tries, more }, g) : Object.assign({ ok: false, why: top.length ? tries.map(t => t.why).join("、") : "找不到像球的", tries, more }, g);
  };
  /* ---- 擊球聲（2026-12-25，docs/2026-12/2026-12-25_先揮兩下再打.md）：打到球有一聲又短又大的聲音，空揮沒有。
     量法：5 毫秒一格的高頻能量（相鄰取樣的差），擊球前 0.4 秒到後 0.6 秒最大的一格 ÷ 前後 1.5 秒的中位數。每暫停一次，錄影的聲音會比畫面再晚約 0.1 秒，所以第幾段（seg）就往後多看幾個 0.1 秒。
     球場、練習場 253 個真的全揮桿最低 18.6 倍；空揮 17 次裡 12 次在 9 倍以下（其他是桿子打到草、旁邊的人打球）。只用來說「沒打到」和幫站姿錄不到的那一桿作證。切球很輕（真的有 1.2 倍的），平常不用；同一段影片的全揮桿聽得到、這一下卻很安靜（不到 sndChip 倍；那種影片裡真的切球最低 45 倍），才當成晃桿。切球的擊球時間會差到 1 秒，所以前後 1 秒都看（wide）。
     pcm＝一段聲音，t＝擊球在這一段裡的秒數。量不到（沒有聲音、整段都是 0）回 null ---- */
  SWING.sndLevel = (pcm, rate, t, seg, wide) => { const w = Math.max(1, Math.round(rate / 200)), n = Math.floor((pcm.length - 1) / w), at = x => Math.max(0, Math.min(n, Math.round(x * rate / w))), e = new Float32Array(Math.max(0, n)); for (let i = 0; i < n; i++) { let s = 0; for (let j = i * w + 1; j <= (i + 1) * w; j++) s += Math.abs(pcm[j] - pcm[j - 1]); e[i] = s / w; }
    const a = at(t - (wide ? 1 : 0.4)), b = at(t + (wide ? 1 : 0.6) + 0.1 * (seg || 0)), B = Array.from(e.subarray(at(t - 1.5), at(t + 1.5))).sort((p, q) => p - q), bg = B.length ? B[B.length >> 1] : 0; if (b - a < 100 || B.length < 200 || !(bg > 1e-7)) return null; let m = 0; for (let i = a; i < b; i++) m = Math.max(m, e[i]); return +(m / bg).toFixed(1); };
  /* ---- 判斷之後的取捨（純計算；hitchk.js 的 HITCHK.run 和離線的 scripts/ball_model/rehit.js 用同一份）：D＝SWING.detect 的結果（就地改），jg(S)＝這一桿的 hitJudge 結果（可以是 Promise），o.dur＝影片長度。
     1. 空揮不算一桿（使用者 2026-12-18：空揮不切才算對）。只在有把握時拿掉：全揮桿 A 站姿時腳前找不到球（hitJudge 一顆像球的都沒有、或找到的一直在＝沒打走），
        而且之後 gap 秒內、同一個位置（兩腳中間差不到 1 個站姿高度）有一桿確定打走了球（hitJudge ok）。看不清楚（解不了、畫格不夠、球移到旁邊）就留著；
        後面沒有確定打到的一桿就不拿。例外是 hitJudge 標了 sure（腳前很亮的球擊球之後還在，2026-12-21）：不用等後面那一桿，可以把整段拿光（只有空揮的影片）。只有一桿的影片不看（省時間）。
        另外看擊球聲（o.snd(S)＝SWING.sndLevel，沒有就 null，2026-12-25：站上去先揮一兩下才打的人，後面那一桿不一定找得到球）：很安靜（不到 sndMin 倍）而且沒看到球走掉＝空揮，不用等後面那一桿（同一段影片別的桿聽得到擊球聲，就只看聲音）；聲音很大（sndHit 倍以上）就不照「後面有打到的一桿」拿掉。
        站姿錄不到的（S.weak，剛開始錄就打）反過來：要看到球走掉、或有擊球聲（sndOk 倍以上）才留。
     2. 切球要真的打到球才算一桿（見上面 hitJudge）。
     3. 先空揮再打（使用者 2026-12-21 練習場：每一球都先在球旁邊空揮一次，0.4–0.7 秒後才真的打）：姿勢上兩下連在一起，找到的那一桿常常是空揮那一下，
        hitJudge 看到的「球不見」是後面真的那一下。所以切球以球不見的那一格（td）為擊球：差超過 shift 秒就把擊球移過去；
        移過去之後兩桿的擊球差不到 same2 秒（同一顆球），或切球落在一桿全揮桿的起桿到收桿之間，只留一桿（全揮桿優先，其次擊球本來就最接近球不見的那一桿）。 ---- */
  SWING.hitPost = async (D, jg, o) => {
    o = o || {}; const CF = SWING.CFG, out = [], eLog = [], moved = [], H = new Map(), J = async S => { if (!H.has(S)) H.set(S, await jg(S)); return H.get(S); };
    const row = (S, r, x) => Object.assign({ hit: +S.keys.hit.toFixed(2), ok: r && r.ok, why: r && r.why, td: r && r.td, c: r && r.c, ms: r && r.ms, msD: r && r.msD, dec: r && r.dec, ext: r && r.ext, n: r && r.n, g: r ? [r.gx, r.gy, r.hb] : null, gn: r && r.gn, box: r && r.box, addr: r && r.addr, at: r && r.at, tsr: r && r.ts, tries: ((r && r.tries) || []).map(q => [q.x, q.y, q.c, q.td || 0, q.why || "ok", q.to || null, q.s]) }, x || {});
    /* 「一直在」的亮點要多亮才當成真的球（2026-12-23，50 → 62，和 cSure 同一個）：測試集真的打到、只是認錯亮點的最高 55.8，真的空揮最低 69；50 的時候手機上一桿 51.7 的 7 號鐵被當成空揮拿掉 */
    const isEmpty = r => r && r.ok === false && (r.why === "找不到像球的" || (r.stay && r.c >= (CF.emptyCfg && CF.emptyCfg.cStay || 62)));
    /* 不會動的亮點不是球（2026-12-22，1658 第 1 桿：墊子上幾個亮點比球還亮，球明明被打走，卻照「最亮的一直在」當成空揮）：後面那一桿 b 確定把球打走之後，
       畫面同一個位置（差不到 1.5 個球的半徑）、差不多亮的那一點還在，它就是地上的記號、別的球，不是 a 這一桿的球。拿掉這些再看一次：剩下的裡面有一顆在擊球那一刻不見（okRel 照舊）＝打到了。
       真的空揮不受影響：腳前那顆球一直在、後面那一桿才不見，不會被當成記號；手拿著拍、畫面移了位置對不上，照舊 */
    const markHit = (a, b) => { if (!a || !b || !a.tries || !b.tries || !a.box || !b.box) return false; const tol = 1.5 * Math.max(3, 0.011 * (a.hb || 0)), M = b.tries.filter(q => q.why === "一直在").map(q => [q.x + b.box[0], q.y + b.box[1], q.c]), isM = q => M.some(m => Math.hypot(q.x + a.box[0] - m[0], q.y + a.box[1] - m[1]) <= tol && q.c < 1.6 * m[2] && m[2] < 1.6 * q.c), L = a.tries.filter(q => (q.why === "ok" || q.why === "一直在") && !isM(q)).sort((p, q) => q.c - p.c); if (L.length === a.tries.filter(q => q.why === "ok" || q.why === "一直在").length || !L.length) return false; const okR = (CF.hitCfg && CF.hitCfg.okRel) || 0.7; return L.some(q => q.why === "ok" && q.c >= okR * L[0].c); };
    let eDrop = 0;
    /* chipOf：照切球的看法判斷有沒有打到球。收桿舉過肩的（S.big）照全揮桿的看法 */ const chipOf = S => S.chip && !S.big;
    const SC = Object.assign({ sndMin: 10, sndOk: 18, sndHit: 60, sndRel: 0.1, sndNear: 0.25, sndChip: 10 }, CF.sndCfg || {}), sndOf = S => (o.snd ? o.snd(S) : null), top1 = D.swings.reduce((m, S) => Math.max(m, S.keys && S.keys.hit != null && !chipOf(S) ? sndOf(S) || 0 : 0), 0), /* loud：聽得很清楚、而且和這段影片最大聲的那一桿差不多（試揮打到草也有 100 倍，真的那兩桿 900–3000 倍） */ loud = S => sndOf(S) >= SC.sndHit && sndOf(S) >= SC.sndNear * top1, cut = (S, r, why) => { D.swings.splice(D.swings.indexOf(S), 1); D.rejected.push({ t: S.keys.hit, why }); eDrop++; eLog.push({ hit: +S.keys.hit.toFixed(2), ok: r && r.ok, why: r && r.why, td: r && r.td, c: r && r.c, ms: r && r.ms, snd: sndOf(S), by: null, q: 1 }); out.push(row(S, r, { full: 1, empty: 1, snd: sndOf(S), by: null })); };
    /* heard：這段影片裡有一桿聽得到擊球聲＝麥克風是好的，那時候「安靜」比「看到球不見」可靠（手拿著拍、鏡頭在移，會把還在地上的球看成不見，1338 的試揮） */ const heard = !!o.snd && D.swings.some(S => !chipOf(S) && S.keys && S.keys.hit != null && sndOf(S) >= SC.sndOk);
    for (const S of D.swings.slice()) { if (chipOf(S) || !S.keys || S.keys.hit == null) continue; const s = sndOf(S);
      if (S.weak) { if (s >= SC.sndOk) continue; const r = heard && s != null ? null : await J(S); if (!(r && r.ok === true)) cut(S, r, "沒有站姿，也沒看到打到球"); continue; }
      if (CF.emptyChk === false || s == null || s >= SC.sndMin) continue; const r = heard ? null : await J(S); /* 聽得到別的桿時不用再解畫面看球 */ if (heard || (r && r.ok === false)) cut(S, r, "空揮：沒有擊球聲"); }
    if (CF.emptyChk !== false) { const C = Object.assign({ gap: 30, same: 1 }, CF.emptyCfg || {}), L = D.swings.filter(S => S.keys && S.keys.hit != null && !S.weak);
      if (L.length >= 2 && L.some(S => !chipOf(S))) { const drop = [], seen = new Set();
        for (const A of L) { if (chipOf(A)) continue; const nx = L.filter(B => B.keys.hit > A.keys.hit && B.keys.hit - A.keys.hit <= C.gap); if (!nx.length) continue; const a = await J(A); let by = null, mark = 0; /* quiet：沒看到球走掉，而且聲音不到後面那一桿的 sndRel 倍（試揮擦到草也有一點聲音，2026-12-18 082553：37 倍，真的那兩桿 578、877 倍） */ const sA = sndOf(A), emp = isEmpty(a) && !loud(A), quiet = B => a && a.ok === false && sA != null && sA < SC.sndRel * (sndOf(B) || 0); if (a && a.at && (emp || nx.some(quiet))) for (const B of nx) { if (!emp && !quiet(B)) continue; const b = await J(B); if (b && b.ok === true && b.at && Math.hypot(b.at[0] - a.at[0], (b.at[1] - a.at[1])) <= C.same * Math.max(a.at[2], b.at[2])) { if (a.stay && markHit(a, b)) { mark = 1; break; } by = B; break; } }
          seen.add(A); eLog.push({ hit: +A.keys.hit.toFixed(2), ok: a && a.ok, why: a && a.why, td: a && a.td, c: a && a.c, ms: a && a.ms, by: by ? +by.keys.hit.toFixed(2) : null, mark: mark || undefined }); out.push(row(A, a, { full: 1, empty: by ? 1 : 0, by: by ? +by.keys.hit.toFixed(2) : null, mark })); if (by) drop.push([A, by]); }
        for (const B of L) if (!chipOf(B) && H.has(B) && !seen.has(B)) { const b = H.get(B); eLog.push({ hit: +B.keys.hit.toFixed(2), ok: b.ok, why: b.why, td: b.td, c: b.c, ms: b.ms, by: null }); out.push(row(B, b, { full: 1, empty: 0, by: null })); }
        if (drop.length >= D.swings.length) drop.length = 0;
        /* 確定沒打到（hitJudge 的 sure）：不用等後面有打到的一桿也拿掉，所以只有空揮的影片會是 0 桿（2026-12-21）。已經判斷過的有一桿 sure，才把還沒判斷的全揮桿也判斷（這種影片才多花時間） */
        const sureOf = S => { const r = H.get(S); return r && r.ok === false && r.sure && !loud(S); }; /* 聽得很清楚的不拿：地上不會動的亮點也會被當成「球還在」（2026-12-25 1523 第 2 桿，470 倍） */
        if (C.sure !== false && L.some(S => !chipOf(S) && sureOf(S))) { for (const B of L) if (!chipOf(B) && !H.has(B)) { const b = await J(B); eLog.push({ hit: +B.keys.hit.toFixed(2), ok: b.ok, why: b.why, td: b.td, c: b.c, ms: b.ms, by: null, sure: b.sure || 0 }); out.push(row(B, b, { full: 1, empty: 0, by: null })); }
          for (const A of L) if (!chipOf(A) && sureOf(A) && !drop.some(q => q[0] === A)) drop.push([A, null]); }
        eDrop = drop.length; const sOut = new Map(out.map(q => [q.hit, q])); for (const [A] of drop) { const q = sOut.get(+A.keys.hit.toFixed(2)); if (q) { q.empty = 1; q.sure = H.get(A).sure || 0; } const e = eLog.find(q => q.hit === +A.keys.hit.toFixed(2)); if (e) e.sure = H.get(A).sure || 0; }
        for (const [A, by] of drop) { D.swings.splice(D.swings.indexOf(A), 1); D.rejected.push({ t: A.keys.hit, why: by ? "空揮：站姿時腳前沒有球（之後 " + by.keys.hit.toFixed(2) + " 秒打到球）" : "空揮：腳前的球一直在（沒有被打走）" }); } } }
    if (CF.hitChk !== false) for (const S of D.swings.slice()) { if (!chipOf(S) || !S.keys) continue; if (heard && sndOf(S) != null && sndOf(S) < SC.sndChip) { D.swings.splice(D.swings.indexOf(S), 1); D.rejected.push({ t: S.keys.hit, why: "切：沒有打到球（沒有擊球聲，同一段別的桿聽得到）" }); continue; } const r = await J(S); out.push(row(S, r));
      if (r.ok === false) { D.swings.splice(D.swings.indexOf(S), 1); D.rejected.push({ t: S.keys.hit, why: "切：沒有打到球（" + r.why + "）" }); } }
    /* 3. 先空揮再打：切球以球不見的那一格為擊球，同一顆球只留一桿 */
    const C3 = Object.assign({ shift: 0.25, same2: 0.4 }, CF.hitCfg || {}); if (CF.hitChk !== false && C3.shift) {
      for (const S of D.swings) { const r = S.chip && H.get(S); if (!r || r.ok !== true || !(r.td > 0) || Math.abs(r.td - S.keys.hit) <= C3.shift || (S.big && r.td < S.keys.hit)) continue; const K = S.keys, h0 = K.hit, td = r.td;
        K.hit0 = h0; K.hit = td; K.top = Math.min(K.top, td); K.take = Math.min(K.take, K.top); K.addr = Math.min(K.addr, K.take); K.fin = Math.max(K.fin, td); S.t0 = Math.max(0, Math.min(S.t0, td - (CF.preHit || 1.8))); S.t1 = Math.max(S.t1, td + (CF.postChip || 1.8)); if (o.dur) S.t1 = Math.min(S.t1, o.dur);
        moved.push({ from: +h0.toFixed(2), to: +td.toFixed(2) }); }
      const L = D.swings.filter(S => S.keys && S.keys.hit != null).sort((a, b) => a.keys.hit - b.keys.hit), gone = new Set(), dist = S => { const r = H.get(S); return S.keys.hit0 != null ? Math.abs(S.keys.hit0 - S.keys.hit) : r && r.td > 0 ? Math.abs(r.td - S.keys.hit) : 0; };
      for (const A of L) { if (!A.chip || gone.has(A)) continue; for (const B of L) { if (B === A || gone.has(B)) continue; const inFull = !B.chip && A.keys.hit >= B.keys.take - 0.1 && A.keys.hit <= B.keys.fin + 0.1; if (!inFull && !(B.chip && Math.abs(B.keys.hit - A.keys.hit) < C3.same2)) continue;
        const lose = inFull ? A : dist(A) > dist(B) ? A : B; gone.add(lose); const keep = lose === A ? B : A; D.swings.splice(D.swings.indexOf(lose), 1); D.rejected.push({ t: lose.keys.hit0 != null ? lose.keys.hit0 : lose.keys.hit, why: "切：和 " + keep.keys.hit.toFixed(2) + " 秒是同一桿（先空揮再打）" }); if (lose === A) break; } }
      D.swings.sort((a, b) => a.keys.hit - b.keys.hit); }
    /* 切球：球不見的那一格（dep，秒）和那顆球的位置（db，畫面比例）跟著這一桿走，算軌跡時照這個，不再自己猜一次球什麼時候離開（2026-12-22，traj_phys.js 的 TJ.shot1） */
    for (const S of D.swings) { const r = S.chip && H.get(S); if (!r || r.ok !== true || !(r.td > 0) || (S.big && Math.abs(r.td - S.keys.hit) > C3.shift)) continue; S.keys.dep = r.td; if (r.box && r.WH && r.x != null) S.keys.db = [(r.x + r.box[0]) / r.WH[0], (r.y + r.box[1]) / r.WH[1]]; }
    return { out, eLog, eDrop, moved }; };
  /* 找揮桿的附加設定：片段長度照目標距離（SWING.postFor，aimUi 開著才有）＋暫停過的錄影每一段的開始（cuts，camera.js 的 [{ t, club }]）。沒有就 null */
  SWING.pfOf = (aim, cuts) => { const p = Object.assign({}, (aim && SWING.postFor(aim.d)) || {}); if (cuts && cuts.length > 1) p.cuts = cuts.map(c => +(+c.t).toFixed(3)); return Object.keys(p).length ? p : null; };
  const HITCHK = (() => {
    /* 算過的記著（同一段影片同一桿）。鍵另外帶站姿那一格的骨架數字：時間都在整數倍的格子上，兩段影片剛好同一個時間會拿錯（2026-12-25；不用檔名，同一段錄影在存檔檢查、算軌跡、回看時是不同的檔）。解不了、出錯的不記，下次再試 */
    const memo = new Map(), skey = (Z, S) => { const a = +S.keys.addr || 0, z = (Z || []).find(q => q && q.t >= a); return [a.toFixed(3), (+S.keys.hit).toFixed(3), z ? z.t + "," + z.h + "," + z.x : ""].join("|"); };
    /* 每一桿的擊球聲（SWING.sndLevel）：只讀那 3 秒的 AAC（ball.js 的 mp4Audio、adtsClip），用 OfflineAudioContext 解——不開 AudioContext，免得和相機的麥克風搶聲音。解不了就 null（只看畫面） */
    const sndAt = async (file, S) => { const OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (!OAC) return null; if (file.__aac === undefined) { let A = null; try { const mv = await moovOf(file); A = mv ? SWING.mp4Audio(mv) : null; } catch (e) {} try { file.__aac = A; } catch (e) {} } const A = file.__aac; if (!A || A.err) return null;
      const h = S.keys.hit, cl = await SWING.adtsClip(A, Math.max(0, h - 1.6), h + 1.8 + 0.1 * (S.seg || 0), async (a, z) => new Uint8Array(await file.slice(a, z).arrayBuffer())); if (!cl) return null; const buf = await MITMO(decodeBytes(new OAC(1, 1, A.rate), cl.bytes.buffer), 4000, "聲音解太久"); return SWING.sndLevel(buf.getChannelData(0), buf.sampleRate, h - cl.t0, S.seg, S.chip && !S.big); };
    /* 站姿那一格的球位：兩腳、雙手、骨架最高點 → stand.js 同一條推球位置的直線 */
    const guessOf = (samples, t, asp) => { let b = null; for (const s of samples) if (s && s.ft && Math.abs(s.t - t) < 0.45 && (!b || Math.abs(s.t - t) < Math.abs(b.t - t))) b = s; if (!b) return null;
      const fy = b.ft[1], hg = fy - b.tp, y0 = Math.max(0, b.tp - 0.07 * hg), p = { h: fy - y0, feet: b.ft, side: b.wd[0] >= b.ft[0] ? 1 : -1, hands: [b.wd[0] * asp, b.wd[1]] }; if (!(p.h > 0.08)) return null; const g = ST.stand.calc.predBall(p, asp); return { x: g[0], y: g[1], h: p.h, fx: b.ft[0], fy: b.ft[1] }; };
    /* 先解站姿前 0.1 秒到擊球後 0.9 秒（解碼最花時間，盡量少解）；球不見得晚（送桿式的擊球時間會抓早半秒），畫格不夠判斷才往後再解一段 */
    const one = async (file, S, samples, dur, tok) => {
      const K = S.keys, addr = K.addr != null ? K.addr : K.hit - 0.8, hz = 15, lim = (dur || 1e9) - 0.05, end1 = Math.min(lim, Math.max(K.hit, K.top != null ? K.top : K.hit) + 0.9), grid = (a, b) => { const o = []; for (let t = a; t <= b + 1e-6; t += 1 / hz) o.push(+t.toFixed(4)); return o; };
      let G = null, W = 0, H = 0, box = null, dec = 0, msD = 0; const F = [], cp = S.chip && !S.big, FR = cp ? null : [], ts = [];
      const crop = (sw, sh) => { if (!W) { W = sw; H = sh; G = guessOf(samples, addr, W / H); if (G) { const hb = G.h * H, r = Math.round((cp ? 0.3 : 0.42) * hb) + Math.round(3 * Math.max(3, 0.011 * hb)) + 2, x0 = Math.max(0, Math.round(G.x * W) - r), y0 = Math.max(0, Math.round(G.y * H) - r), x1 = Math.min(W, Math.round(G.x * W) + r), y1 = Math.min(H, Math.round(G.y * H) + r); box = x1 - x0 >= 20 && y1 - y0 >= 20 ? [x0, y0, x1 - x0, y1 - y0] : null; } } return box || [0, 0, 2, 2]; };
      const grab = async times => { const ok = await decodeEach(file, times, (c, t) => { if (!box || (ts.length && t <= ts[ts.length - 1] + 1e-4)) return; const d = c.getContext("2d").getImageData(0, 0, box[2], box[3]).data, g = SWING.ballGray(d, box[2] * box[3], 4, cp); F.push(g); if (FR) FR.push(SWING.ballRed(d, box[2] * box[3], 4)); ts.push(t); }, tok, crop); if (ST.decStat) { dec += ST.decStat.dec || 0; msD += ST.decStat.ms || 0; } if (tok && tok.x) throw new Error("讓錄影先"); return ok; };
      const judge = last => { const A = [ts, box[2], box[3], G.x * W - box[0], G.y * H - box[1], G.h * H, { addr, last, atEnd: ts.length && ts[ts.length - 1] >= lim - 0.1, feet: [G.fx * W - box[0], G.fy * H - box[1]], cfg: SWING.CFG.hitCfg, full: !cp, hit: K.hit, fcfg: SWING.CFG.emptyCfg }]; return SWING.hitRed(SWING.hitJudge(F, ...A), FR, ...A); };
      if (!(await grab(grid(Math.max(0, addr - 0.1), end1)))) return { ok: null, why: "解不了" }; if (!G) return { ok: null, why: "站姿沒有腳的位置" }; if (!box) return { ok: null, why: "球位在畫面外" };
      let r = judge(), more = 0; if (r.ok !== true && r.more > end1 + 0.05 && end1 < lim) { more = Math.min(lim, r.more + 0.4); if (await grab(grid(end1 + 1 / hz, more))) r = judge(true); } else if (r.more) r = judge(true);
      r.dec = dec; r.msD = Math.round(msD); r.n = F.length; if (more) r.ext = +(more - end1).toFixed(2); r.at = [G.fx, G.fy, G.h]; r.gn = [+G.x.toFixed(4), +G.y.toFixed(4)]; r.box = box; r.WH = [W, H]; r.addr = addr; return r; };
    /* D＝SWING.detect 的結果（就地改）；確定沒打到球的切球移到 D.rejected。同一段影片同一桿（站姿、擊球時間一樣）算過就用上次的結果 */
    /* 站姿那一格有沒有人（2026-12-17：練習場沒人的時候，連續模式的骨架把旁邊的球籃、看板認成人，切出兩桿假的）：站姿前後 0.25 秒三格用單張模式（每一格各算各的）找人，一格都找不到才不收 */
    const pmemo = new Map(), person = async (file, S, tok) => { const a = S.keys.addr != null ? S.keys.addr : S.keys.hit - 0.8, T = [a - 0.25, a, Math.min(a + 0.25, S.keys.hit - 0.3)].filter(t => t >= 0).map(t => +t.toFixed(4)); let seen = 0, n = 0; const hs = []; try { await loadImg(); } catch (e) { return null; } ST.piUse = (ST.piUse || 0) + 1; let ok; try { ok = await decodeEach(file, T, c => { n++; const lm = lmNow(c), p = lm && ST.stand.calc.pose(lm, c.width / c.height); hs.push(lm ? (p ? +p.h.toFixed(3) : -1) : null); if (p) seen++; }, tok); } finally { ST.piUse--; } S.whoH = hs; return ok && n >= 2 ? seen > 0 : null; };
    const who = async (file, D, samples, tag, tok) => { if (SWING.CFG.addrChk === false || !D.swings.length) return; const t0 = performance.now(), out = [];
      for (const S of D.swings.slice()) { if (!S.keys || S.keys.hit == null) continue; const key = skey(samples, S); let r = pmemo.get(key); if (r === undefined) { try { r = await person(file, S, tok); } catch (e) { r = null; } if (tok && tok.x) return; if (r !== null) pmemo.set(key, r); } out.push([+S.keys.hit.toFixed(2), r, S.whoH]); if (r === false) { D.swings.splice(D.swings.indexOf(S), 1); D.rejected.push({ t: S.keys.hit, why: "站姿那一格沒有人" }); } }
      dlog("站姿有沒有人", { tag, n: out.length, drop: out.filter(q => q[1] === false).length, ms: Math.round(performance.now() - t0), each: out }); };
    /* tok.x＝開始錄影了，馬上停（算到一半的不記、D 只改到一半，呼叫的那一邊要整個重來） */ const run = async (file, D, samples, dur, tag, tok) => {
      if (file && window.VideoDecoder && D) { try { await who(file, D, samples, tag, tok); } catch (e) {} if (tok && tok.x) return; }
      ST.hitLog = []; if (!file || !window.VideoDecoder || !D) return; const t0 = performance.now();
      const jg = async S => { const key = skey(samples, S); let r = memo.get(key); const ta = performance.now();
        if (!r) { try { r = await one(file, S, samples, dur, tok); } catch (e) { if (tok && tok.x) throw e; r = { ok: null, why: "出錯 " + String(e && e.message || e).slice(0, 60) }; } r.ms = Math.round(performance.now() - ta); if (r.why === "解不了" || /^出錯/.test(r.why || "")) io++; else memo.set(key, r); } return r; }; let io = 0;
      const sm = new Map(), tS = performance.now(); let sErr = ""; if (SWING.CFG.sndChk !== false && D.swings.some(S => !S.chip || S.big)) for (const S of D.swings) { if (!S.keys || S.keys.hit == null) continue; const key = "s" + skey(samples, S); let v = memo.get(key); if (v === undefined) { try { v = await sndAt(file, S); memo.set(key, v); } catch (e) { v = null; sErr = String(e && (e.name + " " + e.message) || e).slice(0, 60); } } if (tok && tok.x) return; sm.set(S, v); }
      if (sm.size) dlog("擊球聲", { tag, ms: Math.round(performance.now() - tS), err: sErr || undefined, each: [...sm].map(([S, v]) => [+S.keys.hit.toFixed(2), v]) });
      let P; try { P = await SWING.hitPost(D, jg, { dur, snd: S => { const v = sm.get(S); return v == null ? null : v; } }); } catch (e) { if (tok && tok.x) return; dlog("空揮", { tag, err: String(e && e.message || e).slice(0, 80) }); return; } ST.hitLog = P.out; const ms = Math.round(performance.now() - t0);
      if (P.eLog.length) dlog("空揮", { tag, n: P.eLog.length, drop: P.eDrop, ms, each: P.eLog });
      const oc = P.out.filter(q => !q.full); if (oc.length) dlog("切球有沒有打到球", { tag, n: oc.length, drop: oc.filter(q => q.ok === false).length, ms, each: oc.map(q => ({ hit: q.hit, ok: q.ok, why: q.why, td: q.td, c: q.c, ms: q.ms, msD: q.msD, dec: q.dec, ext: q.ext })) });
      if (P.moved.length) dlog("切球以球不見的那一格為擊球", { tag, each: P.moved }); return { io }; };
    return { run };
  })();
  /* 切球的軌跡看得出來是錯的（traj_ui.js 用；使用者 2026-12-16：看得出來錯就不給答案，什麼都不畫、不寫數字）：q＝物理曲線（p0＝量到的第一個點 [秒, x, y]），ball＝球座上的球（像素），h＝站姿高度（像素）。回傳 null＝沒看出問題。
     球速超過 chipV、距離超過 chipYd、起飛角超過 chipTh 就不給（起飛角 2026-12-22：測試集切球對的線最高 45°，出現過的 52–67° 全部是錯的——只看到往上那一段、跟到草皮，或一號木上桿短被當成切球）。
     球離兩腳中間超過 chipRho 個站姿高度也不給（2026-12-22：真的切球 104 桿都在 0.46 以內，一號木上桿短、被當成切球的那一桿 0.68，數字一定是錯的）。量到的第一個點離球多遠（q.d0，個站姿高度）只記下來：遠的方法（far）第一個點本來就在 0.6–0.8 個站姿高度，真的切球和認錯的分不開（2026-12-16 測過），chipD 預設 0＝不用 */
  SWING.tjOdd = (q, ball, h) => { const C = Object.assign({ chipV: 30, chipYd: 75, chipTh: 50, chipRho: 0.57, chipD: 0 }, SWING.CFG.hitCfg || {});
    if (q.rho > C.chipRho) return { why: "站姿像一號木，不是切球", rho: +q.rho.toFixed(2) };
    if (q.speed > C.chipV) return { why: "球速超出切球的範圍", v: +q.speed.toFixed(1) }; if (q.carry_yd > C.chipYd) return { why: "距離超出切球的範圍", yd: Math.round(q.carry_yd) }; if (q.elev > C.chipTh) return { why: "起飛角超出切球的範圍", th: Math.round(q.elev) };
    const P = q.p0 ? [q.p0] : q.pts && q.inl ? q.pts.filter((p, i) => q.inl[i]) : []; if (ball && h > 0 && P.length) { const d = Math.hypot(P[0][1] - ball[0], P[0][2] - ball[1]) / h; q.d0 = +d.toFixed(2); q.t0p = +P[0][0].toFixed(2); if (C.chipD && d > C.chipD) return { why: "線沒有從球出發", d: +d.toFixed(2) }; } return null; };
