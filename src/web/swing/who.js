  /* ---- 選人（一個人的揮桿存成一支影片；使用者 2026-12-27，docs/2026-12/2026-12-27_選人輸出.md）：純計算，把選到的幾段裡的揮桿照「今天的衣著」分成幾個人。
     不認臉、不存身分、不跨天：只看帽子、上身、袖子、手臂、大腿、小腿、鞋的顏色（每個部位三個數字）和右打左打；同一天、同一座球場才比。畫面和取畫格在 who_ui.js，離線驗證在 scripts/swing_who/（tests/who_node.js）。
     WHO.feat(px, w, h, m, lm)  一格：RGBA、人形遮罩（0–255；網頁沒有，給 null）、33 個關節（裁圖裡的比例）→ 七個部位的顏色
     WHO.join([feat…])          同一桿幾格取中位數 → 一桿的外觀（約 200 個位元組，存在影片庫的 meta.who）
     WHO.dist(a, b, same)       兩桿的外觀差多少（same＝同一段影片，光線一樣）
     WHO.split(shots, cfg)      分人。shots 照打的先後：[{ f, day, place, clip, hole, tee, ord }] → { people: [{ i, rep }], unsure, over }
     怎麼分（使用者想的做法）：一段一段接——同一段裡先分出幾個人（光線一樣，差很多就一定是不同人），再到下一段找最像的那一個，一對一指派，用已經認過的所有樣本更新這個人；接完再一段一段重新指派一次。都不像＝新的人。
     顏色怎麼抗光線：每個部位取亮度、紅綠比、藍綠比的對數，兩桿相減之後先扣掉「整個人一起變」的那一份（太陽、陰天、白平衡；腳邊的草變多少當參考），扣多少有代價；剩下的才是衣服不同。
     分不開的：兩個人上衣和褲子都一樣。所以畫面上每一桿都能自己拿掉、加回，看不出來的不放。 ---- */
  const WHO = (() => {
  const P = ["cap", "back", "slv", "fore", "thigh", "shin", "shoe"], EPS = 0.01;
  const CFG = { w: { cap: 1, back: 1.3, slv: 1, fore: 0.7, thigh: 1.2, shin: 0.9, shoe: 0.7 }, sig: [0.42, 0.11, 0.11], sigIn: [0.3, 0.07, 0.07], mis: [0.3, 0.1, 0.09], sat: 2.5, tau: [0.8, 0.16, 0.2], tauIn: [0.4, 0.08, 0.1], gk: [0.7, 0.2, 0.4], cap: 12, side: 6,
    /* 分群：cin、cout＝同一段、不同段的分界（差多少以內算同一個人）；kin、kout＝超過分界一點點有多確定；tee＝同一洞的開球區再打一球的機會少，扣多少 */ cin: 2.35, gap: 0.2, kin: 4, mxin: 20, cout: 2.35, kout: 1.5, mxout: 2.5, tee: 1.5, top: 3, allin: 0.8, wear: 1.9, max: 4, over: 0, starts: 8, low: -0.4, many: 4, few: 0.4, solo: 0.2 };
  const LIN = new Float32Array(256).map((_, i) => { const c = i / 255; return c > 0.04045 ? Math.pow((c + 0.055) / 1.055, 2.4) : c / 12.92; });
  const med = A => { const s = A.slice().sort((p, q) => p - q), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
  /* 一條線段附近的點：u＝沿線的比例、v＝離線多遠（正＝球那一側），單位都是像素 */
  /* m＝null：沒有遮罩也能做——每一塊都是沿著關節連線的窄條，本來就在人身上；帽子只看眼睛正上方，地面避開兩條腿。這樣不用另外載「有遮罩」的姿勢模型（那個一定要 GPU），直接用找揮桿時確認「站姿有沒有人」那一格的關節 */
  const feat = (px, w, h, m, lm) => { const NM = !m;
    const X = i => lm[i][0] * w, Y = i => lm[i][1] * h, mid = (i, j) => [(X(i) + X(j)) / 2, (Y(i) + Y(j)) / 2], sh = mid(11, 12), hp = mid(23, 24), an = mid(27, 28), hd = mid(15, 16), leg = Math.abs(an[1] - hp[1]), H = Math.max(20, leg / 0.47);
    const sd = hd[0] >= an[0] ? 1 : -1, nl = Y(28) >= Y(27) ? [24, 26, 28, 30, 32] : [23, 25, 27, 29, 31], na = sd > 0 ? [12, 14, 16] : [11, 13, 15], B = {}; P.forEach(k => B[k] = [[], [], []]);
    const put = (k, i) => { const r = LIN[px[i * 4]], g = LIN[px[i * 4 + 1]], b = LIN[px[i * 4 + 2]], q = B[k]; q[0].push(Math.log2(0.2126 * r + 0.7152 * g + 0.0722 * b + EPS)); q[1].push(Math.log2((r + EPS) / (g + EPS))); q[2].push(Math.log2((b + EPS) / (g + EPS))); };
    const line = (k, a, b, u0, u1, v0, v1) => { const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy); if (L < 4) return; const ux = dx / L, uy = dy / L, r = Math.max(Math.abs(v0), Math.abs(v1)) * H + 2;
      const xa = Math.max(0, Math.floor(Math.min(a[0], b[0]) - r)), xb = Math.min(w - 1, Math.ceil(Math.max(a[0], b[0]) + r)), ya = Math.max(0, Math.floor(Math.min(a[1], b[1]) - r)), yb = Math.min(h - 1, Math.ceil(Math.max(a[1], b[1]) + r));
      for (let y = ya; y <= yb; y++) for (let x = xa; x <= xb; x++) { const i = y * w + x; if (!NM && m[i] < 150) continue; const px_ = x - a[0], py = y - a[1], u = (px_ * ux + py * uy) / L; if (u < u0 || u > u1) continue; let v = (px_ * uy - py * ux) / H * sd; if (v < v0 || v > v1) continue; put(k, i); } };
    const pt = i => [X(i), Y(i)];
    line("back", sh, hp, 0.15, 0.85, -0.13, -0.005);
    line("slv", pt(na[0]), pt(na[1]), 0.35, 0.9, -0.018, 0.018); line("fore", pt(na[1]), pt(na[2]), 0.15, 0.75, -0.013, 0.013);
    line("thigh", pt(nl[0]), pt(nl[1]), 0.3, 0.9, -0.035, 0.035); line("shin", pt(nl[1]), pt(nl[2]), 0.15, 0.8, -0.022, 0.022); line("shoe", pt(nl[3]), pt(nl[4]), 0, 1, -0.02, 0.03);
    /* 帽子（或頭髮）：眼睛以上、頭附近 */ const ex = (X(7) + X(8)) / 2, ey = Math.min(Y(2), Y(5), Y(7), Y(8)), nx = X(0); for (let y = Math.max(0, Math.floor(ey - 0.1 * H)); y < Math.min(h, ey - 0.012 * H); y++) for (let x = Math.max(0, Math.floor(Math.min(ex, nx) - 0.06 * H)); x < Math.min(w, Math.max(ex, nx) + 0.06 * H); x++) { const i = y * w + x; if (NM ? y > ey - 0.075 * H && Math.abs(x - (ex + nx) / 2) < 0.035 * H : m[i] >= 150) put("cap", i); }
    /* 腳邊的地面（不是人的地方）：同一塊光照在人和腳邊的草上，拿它當「現在多亮、偏什麼色」的參考 */
    const seg = (x, y, i, j) => { const ax = X(i), ay = Y(i), dx = X(j) - ax, dy = Y(j) - ay, u = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-6))); return Math.hypot(x - ax - u * dx, y - ay - u * dy); }, nearLeg = (x, y) => [[25, 27], [26, 28], [27, 31], [28, 32], [27, 29], [28, 30]].some(([i, j]) => seg(x, y, i, j) < 0.055 * H);
    const G = [[], [], []], fx = an[0], fy = Math.max(Y(31), Y(32)); for (let y = Math.max(0, Math.floor(fy - 0.16 * H)); y < Math.min(h, fy + 0.04 * H); y += 2) for (let x = Math.max(0, Math.floor(fx - 0.28 * H)); x < Math.min(w, fx + 0.28 * H); x += 2) { const i = y * w + x; if (NM ? nearLeg(x, y) : m[i] > 20) continue; const r = LIN[px[i * 4]], g = LIN[px[i * 4 + 1]], b = LIN[px[i * 4 + 2]]; G[0].push(Math.log2(0.2126 * r + 0.7152 * g + 0.0722 * b + EPS)); G[1].push(Math.log2((r + EPS) / (g + EPS))); G[2].push(Math.log2((b + EPS) / (g + EPS))); }
    const gnd = G[0].length > 30 ? G.map(a => +med(a).toFixed(3)) : null;
    const c = {}, min = 0.00012 * H * H + 6; P.forEach(k => { c[k] = B[k][0].length >= min ? B[k].map(a => +med(a).toFixed(3)) : null; });
    return { c, sd, gnd };
  };
  const join = F => { F = F.filter(Boolean); if (!F.length) return null; /* 三格裡朝向和多數不一樣的那一格是關節找錯了，不用 */ { const m = Math.sign(F.reduce((s, f) => s + f.sd, 0)); if (m) F = F.filter(f => f.sd === m); } const c = {}; P.forEach(k => { const A = F.map(f => f.c[k]).filter(Boolean); c[k] = A.length ? [0, 1, 2].map(j => +med(A.map(a => a[j])).toFixed(3)) : null; }); const gs = F.map(f => f.gnd).filter(Boolean), gnd = gs.length ? [0, 1, 2].map(j => +med(gs.map(a => a[j])).toFixed(3)) : null; return { c, gnd, sd: Math.sign(F.reduce((s, f) => s + f.sd, 0)) || 1 }; };
  /* 回傳每一個部位的差（扣掉一起變的那一份）和一起變的那一份有多大。地面亮度差多少先扣掉一部分（gk）；兩桿的光線差越多，各部位本來就越不一致（一半曬到太陽），容許的差跟著放寬（mis） */
  const parts = (a, b, same, C) => { const K = P.filter(k => a.c[k] && b.c[k]), t = same ? C.tauIn : C.tau, sg = same ? C.sigIn : C.sig, r = {}; let sw = 0, off = 0; K.forEach(k => { r[k] = 0; sw += C.w[k]; }); if (!K.length) return { r, off: 0, sw: 0, K };
    const G = [0, 1, 2].map(j => a.gnd && b.gnd ? C.gk[j] * (a.gnd[j] - b.gnd[j]) : 0); let lum = 0;
    for (let j = 0; j < 3; j++) { const D = K.map(k => a.c[k][j] - b.c[k][j]); let s2 = sg[j] ** 2 + (C.mis[j] * Math.min(C.sat, j ? lum : Math.abs(G[0]))) ** 2, g = 0, W = K.map(k => C.w[k]);
      for (let it = 0; it < 6; it++) { let n = G[j] / t[j] ** 2, d = 1 / t[j] ** 2; K.forEach((k, i) => { n += W[i] * D[i] / s2; d += W[i] / s2; }); g = n / d; W = K.map((k, i) => C.w[k] / (1 + (D[i] - g) ** 2 / s2 / 4)); if (!j) { lum = Math.abs(g); s2 = sg[0] ** 2 + (C.mis[0] * Math.min(C.sat, lum)) ** 2; } }
      K.forEach((k, i) => { r[k] += (D[i] - g) ** 2 / s2; }); off += ((g - G[j]) / t[j]) ** 2; }
    K.forEach(k => { r[k] = Math.min(C.cap, r[k]); }); return { r, off, sw, K, lum }; };
  const val = (q, C, drop) => { let s = 0, w = 0; for (const k of q.K || []) { if (drop && drop.includes(k)) continue; s += C.w[k] * q.r[k]; w += C.w[k]; } return w ? Math.sqrt((s + q.off) / w) : 1.5; };
  const dist = (a, b, same, cfg) => { const C = cfg || CFG; if (!a || !b) return 1.5; return val(parts(a, b, same, C), C) + (a.sd !== b.sd ? C.side : 0); };
  /* 兩桿是同一個人的把握（正＝同一人、負＝不同人）。同一段影片裡光線一樣，外觀差很多就幾乎一定是不同人；不同段的分數比較不確定，靠很多桿加起來決定 */
  const link = (p, q, C, ctx) => { const same = p.day === q.day && p.clip === q.clip, d = dist(p.f, q.f, same && !C.flat, C), k = same && !C.flat ? [C.cin, C.kin, C.mxin] : [C.cout, C.kout, C.mxout]; if (same && !C.flat && d > C.cin + C.gap) return -C.mxin; let s = Math.max(-k[2], Math.min(k[2], k[1] * (k[0] - d)));
    if (ctx && p.tee && q.tee && p.hole === q.hole && p.place === q.place) s -= C.tee; return s; };
  /* 分群：把握加起來最大的分法。先兩兩合併（平均把握最高的先），再一桿一桿試著搬到別群，搬了比較好就搬 */
  const cluster = (M, n) => { let G = Array.from({ length: n }, (_, i) => [i]); const sum = (a, b) => { let s = 0; for (const i of a) for (const j of b) s += M[i][j] <= -CFG.mxin / 2 ? -1e4 : M[i][j]; return s; };
    for (;;) { let bv = 0, bi = -1, bj = -1; for (let i = 0; i < G.length; i++) for (let j = 0; j < i; j++) { const v = sum(G[i], G[j]) / (G[i].length * G[j].length); if (v > bv) { bv = v; bi = i; bj = j; } } if (bi < 0) break; G[bj] = G[bj].concat(G[bi]); G.splice(bi, 1); }
    for (let it = 0, ch = true; ch && it < 30; it++) { ch = false; for (let i = 0; i < n; i++) { const a = G.findIndex(g => g.includes(i)), own = G[a].reduce((s, j) => s + (j === i ? 0 : M[i][j]), 0); let bv = Math.max(own, 0) + 1e-6, bk = own < -1e-6 ? -1 : a; G.forEach((g, k) => { if (k === a) return; const v = sum([i], g); if (v > bv) { bv = v; bk = k; } }); if (bk !== a) { G[a] = G[a].filter(j => j !== i); if (bk < 0) G.push([i]); else G[bk].push(i); G = G.filter(g => g.length); ch = true; } }
      /* 兩段影片之間整組換（同一段的兩個人都接錯時，一桿一桿搬會卡住） */ for (let a = 0; a < G.length; a++) for (let b = 0; b < a; b++) { if (sum(G[a], G[b]) > 1e-6) { G[b] = G[b].concat(G[a]); G.splice(a, 1); ch = true; break; }
        for (const i of G[a].slice()) for (const j of G[b].slice()) { if (!G[a].includes(i) || !G[b].includes(j)) continue; const A = G[a].filter(x => x !== i), B = G[b].filter(x => x !== j); if (sum([i], B) + sum([j], A) > sum([i], A) + sum([j], B) + 1e-6) { G[a] = A.concat(j); G[b] = B.concat(i); ch = true; } } } }
    return G; };
  /* 一段一段接：從第 start 段開始，先把這一段裡的幾桿分成幾個人，再一對一指派給已經認過的人（分數＝和那個人最像的 top 桿的平均把握），都不像＝新的人；往後接完再往前接。
     refine：全部接完之後，一段一段拿出來、和其他所有段重新指派一次，直到不變（接錯的會被後面的證據改回來） */
  const assign = (V, nk) => { const n = V.length, used = new Array(nk).fill(false); let bs = -1e9, bp = null; const cur = new Array(n).fill(-1), rec = (i, s) => { if (i === n) { if (s > bs) { bs = s; bp = cur.slice(); } return; } cur[i] = -1; rec(i + 1, s); for (let k = 0; k < nk; k++) if (!used[k] && V[i][k] > 0) { used[k] = true; cur[i] = k; rec(i + 1, s + V[i][k]); used[k] = false; } cur[i] = -1; }; rec(0, 0); return bp; };
  const chain = (S, cfg, o) => { o = Object.assign({ start: 0, refine: true, ctx: true, M: null }, o); const C = Object.assign({}, CFG, cfg), n = S.length, M = o.M || S.map((_, i) => S.map((_, j) => i === j ? 0 : link(S[i], S[j], C, o.ctx)));
    const L = []; S.forEach((s, i) => { const q = L.find(c => c.k === s.day + s.clip); if (q) q.i.push(i); else L.push({ k: s.day + s.clip, i: [i] }); });
    /* 同一段裡先合：把握＞0 才算同一個人（再打一球） */ L.forEach(c => { const m = c.i.map(a => c.i.map(b => M[a][b])); c.p = cluster(m, c.i.length).map(g => g.map(x => c.i[x])); });
    let G = []; const score = (p, g) => { const v = []; for (const a of p) { const q = g.map(b => M[a][b]).sort((x, y) => y - x).slice(0, C.top); v.push(q.reduce((x, y) => x + y, 0) / q.length); } return v.reduce((x, y) => x + y, 0) / v.length; };
    const put = c => { const V = c.p.map(p => G.map(g => score(p, g))), b = c.p.length ? assign(V, G.length) : []; c.p.forEach((p, i) => { if (b[i] >= 0) G[b[i]] = G[b[i]].concat(p); else G.push(p.slice()); }); }, st = Math.min(L.length - 1, o.start);
    for (let i = st; i < L.length; i++) put(L[i]); for (let i = st - 1; i >= 0; i--) put(L[i]); let it = 0;
    if (o.refine) { const key = () => { const g = new Array(n); G.forEach((q, k) => { const m = Math.min(...q); q.forEach(i => { g[i] = m; }); }); return g.join(); }; let k0 = key(); for (it = 1; it <= 12; it++) { for (const c of L) { G = G.map(g => g.filter(i => !c.i.includes(i))).filter(g => g.length); put(c); }
        /* 兩個人其實是同一個人：合起來的平均把握＞0 */ for (let a = 0; a < G.length; a++) for (let b = 0; b < a; b++) { let s = 0; for (const i of G[a]) for (const j of G[b]) s += M[i][j] <= -C.mxin / 2 ? -1e6 : M[i][j]; if (s > 0) { G[b] = G[b].concat(G[a]); G.splice(a, 1); a = Math.max(0, a - 1); b = -1; if (a === 0) break; } }
        const k1 = key(); if (k1 === k0) break; k0 = k1; } }
    /* 接不起來的小群：① 大家每一洞都在（三個人以上的那幾段）、這一群出現的時候剛好少了那一個人 → 多半就是他（太陽、樹蔭差太多），放寬 allin；
       ② 換了衣服：時間不重疊、從來沒有同一段出現，帽子、褲子、鞋子都一樣（wear 以內）→ 同一個人 */
    const joined = [], cl = q => new Set(q.map(i => S[i].day + S[i].clip)), np = {}; if (o.ctx && !C.flat) { /*JOIN*/ L.forEach(c => { np[c.k] = c.p.length; }); for (;;) { let bv = 0, B = null; for (let a = 0; a < G.length; a++) for (let b = 0; b < a; b++) { const ca = cl(G[a]), cb = cl(G[b]); if ([...ca].some(x => cb.has(x))) continue; let s = 0; const lo = []; for (const i of G[a]) for (const j of G[b]) { s += M[i][j]; lo.push(S[i].f && S[j].f && S[i].f.sd === S[j].f.sd ? val(parts(S[i].f, S[j].f, false, C), C, ["back", "slv", "fore"]) : 9); } s /= lo.length;
          const full = x => [...x].some(k => np[k] >= 3), v1 = C.allin && full(ca) && full(cb) ? s + C.allin : 0, tm = q => [Math.min(...q.map(i => S[i].ord)), Math.max(...q.map(i => S[i].ord))], ta = tm(G[a]), tb = tm(G[b]), ml = med(lo), v2 = (ta[1] < tb[0] || tb[1] < ta[0]) && ml < C.wear ? C.wear - ml : 0, v = Math.max(v1, v2); if (v > bv) { bv = v; B = [a, b, v1 >= v2 ? "all" : "wear"]; } }
        if (!B && C.max && G.length > C.max) { /* ③ 一組最多 max 個人：多出來的小群，和它從來沒有同一段、又最像的那一群合（差太多就不合） */ const Q = []; for (let a = 0; a < G.length; a++) for (let b = 0; b < a; b++) { const ca = cl(G[a]); if ([...cl(G[b])].some(x => ca.has(x))) continue; let s = 0; for (const i of G[a]) for (const j of G[b]) s += M[i][j]; Q.push([s / G[a].length / G[b].length, a, b]); } Q.sort((x, y) => y[0] - x[0]); if (Q.length && Q[0][0] > -C.over) B = [Q[0][1], Q[0][2], "max"]; }
        if (!B) break; joined.push(B[2]); G[B[1]] = G[B[1]].concat(G[B[0]]); G.splice(B[0], 1); } }
    G.sort((a, b) => b.length - a.length); const g = new Array(n); G.forEach((q, k) => q.forEach(i => { g[i] = k; }));
    const sure = S.map((_, i) => { const v = G.map(q => { const w = q.filter(j => j !== i); return w.length ? score([i], w) : 0; }), own = v[g[i]], alt = Math.max(-9, ...v.filter((_, k) => k !== g[i])); return +(own - Math.max(0, alt)).toFixed(2); });
    return { g, sure, n: G.length, M, it, joined }; };
  /* 給網頁用的：換幾個起點各接一次，取最多次出現的那一種分法；換起點就跑掉的、和別人一樣像的（sure ＜ low）標成「看不出來」，不放進任何人。
     回傳 { people: [{ i: [第幾桿…], rep }], unsure: [第幾桿…], over }；people 照桿數多到少，rep＝最像他自己的那一桿（當小圖）；over＝超過 max 個人（多半是同一個人被拆成兩個，畫面上可以兩個都點） */
  const split = (S0, cfg) => { /* 算不出外觀的（找不到人）直接算看不出來 */ const has = S0.map((_, i) => i).filter(i => S0[i].f), r = split1(has.map(i => S0[i]), cfg); return { people: r.people.map(p => ({ i: p.i.map(i => has[i]), rep: has[p.rep] })), unsure: r.unsure.map(i => has[i]).concat(S0.map((_, i) => i).filter(i => !S0[i].f)).sort((a, b) => a - b), over: r.over }; };
  const split1 = (S, cfg) => { const C = Object.assign({}, CFG, cfg), n = S.length; if (!n) return { people: [], unsure: [], over: false }; let M = S.map((_, i) => S.map((_, j) => i === j ? 0 : link(S[i], S[j], C, true)));
    /* 每一段都只有一個人（一人錄一段、練習場）：沒有「同一段裡的兩個人」可以比，只能跨段比，門檻收緊一點，寧可拆開也不要混到別人 */ if (!S.some((s, i) => S.some((q, j) => j < i && s.clip === q.clip && s.day === q.day && M[i][j] < 0))) { C.cout -= C.solo; M = S.map((_, i) => S.map((_, j) => i === j ? 0 : link(S[i], S[j], C, true))); }
    const nc = new Set(S.map(s => s.day + s.clip)).size, ns = Math.min(C.starts, nc), R = [];
    for (let k = 0; k < ns; k++) R.push(chain(S, C, { start: Math.floor(k * nc / ns), M })); const kk = r => { const m = {}; return r.g.map((x, i) => (m[x] = m[x] == null ? i : m[x])).join(); }, cnt = {}; R.forEach(r => { const k = kk(r); cnt[k] = (cnt[k] || 0) + 1; }); const best = R.slice().sort((a, b) => cnt[kk(b)] - cnt[kk(a)])[0];
    /* 換起點時，這一桿和自己這一群的人還在不在一起 */ const stay = S.map((_, i) => { const mate = S.map((_, j) => j).filter(j => j !== i && best.g[j] === best.g[i]); if (!mate.length) return 1; return R.reduce((a, r) => a + mate.filter(j => r.g[j] === r.g[i]).length / mate.length, 0) / R.length; });
    let G = Array.from({ length: best.n }, (_, k) => S.map((_, i) => i).filter(i => best.g[i] === k)); const unsure = []; /* 最少兩桿才算一個人：別人都有好幾桿、只有自己一桿的，多半是接不起來的那一桿 */ if (G.length > C.max || G.some(g => g.length >= C.many)) { G.filter(g => g.length < 2).forEach(g => unsure.push(...g)); G = G.filter(g => g.length > 1); }
    G = G.map(g => g.length < 3 ? g : g.filter(i => { const ok = best.sure[i] >= C.low && stay[i] >= 0.6; if (!ok) unsure.push(i); return ok; })).filter(g => g.length); /* 拿掉看不出來的之後才落單的，一樣不算一個人（2026-12-30 礁溪：深藍外套在樹蔭下的一桿變成第五個人） */ if (G.length > C.max) { G.filter(g => g.length < 2).forEach(g => unsure.push(...g)); G = G.filter(g => g.length > 1); }
    /* 抓大放小（使用者 2026-12-30）：分出超過 max 個人時，桿數比別人少很多的那一群（不到前 max 群中位數的 few 成）多半是同一個人在樹蔭下的幾桿，也放進看不出來的。一起打球的人桿數差不多，真的第五個人不會被放掉 */ while (G.length > C.max) { G.sort((a, b) => b.length - a.length); const q = G[G.length - 1]; if (q.length > C.few * med(G.slice(0, C.max).map(g => g.length))) break; unsure.push(...q); G.pop(); }
    return { people: G.sort((a, b) => b.length - a.length).map(g => ({ i: g, rep: g.slice().sort((a, b) => best.sure[b] - best.sure[a])[0] })), unsure: unsure.sort((a, b) => a - b), over: G.length > C.max, sure: best.sure, stay }; };
  return { P, CFG, feat, join, parts, val, dist, link, cluster, chain, split };
})();
  SWING.WHO = WHO;
