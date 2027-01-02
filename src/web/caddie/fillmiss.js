/* 漏記的桿補在哪裡（記完成績，幾 ON 比記的桿多）：純計算，caddie.js 的 genMissing 用。
   怎麼算、差幾碼、參數怎麼來的：docs/2027-01/2027-01-01_漏記的桿猜位置.md；和研究用的 scripts/fill/fill.py 是同一套（tests/fillmiss_node.js 逐題比），改了兩邊一起改。
   1. 每個記到的點投影到路線上：離發球台走了幾碼、偏左右幾碼。
   2. 一桿走多遠：打得到旗桿就瞄旗桿，打不到就是那支桿的平常距離；前後散開、一到兩成打壞；離旗桿越近越可能這一桿就上果嶺。
   3. 每一段（第一筆之前、兩筆之間、最後一筆之後）少 0、1、2…桿各有多合理：漏掉的落點在路線上每 4 碼試一個，機率加起來。
   4. 各種分法挑最合理的；位置取機率的中間，左右照前後兩點連起來。第一筆之前少的第一桿就是開球，放發球台。
   一起給把握 p（補對段的機率，說幾成就是幾成）：不到 LOW 的標 low，圈旁畫「?」。
   輸入都是碼：hole＝{tee, tees, pin, path, par, on, pen, shots:[{p, c, hz}]}；D＝{桿名:平常碼數, long 球道上的長桿, drive 開球, driver 一號木的桿名}。不用補回傳 null */
const FILLMISS = (() => {
  const PRM = { full: { mu: 0.9535, s1: 0.18, pm: 0.1687, s0: 6 }, near: { mu: 0.6392, s1: 0.1685, pm: 0.03, s0: 12.3992 }, unk: { mu: 0.9959, s1: 0.1613, pm: 0.2135, s0: 6 }, tee: { mu: 1.0032, s1: 0.118, pm: 0.1121, s0: 6 }, reach: [-2.7432, 0.0337, 0.2334] };
  const REACH = 1.15, STEP = 4, MAX = 7, LOW = 0.8, hyp = Math.hypot, lg = z => 1 / (1 + Math.exp(-Math.max(-60, Math.min(60, z))));
  /* 路線 */
  const mkPath = p => { const cum = [0]; for (let i = 1; i < p.length; i++) cum.push(cum[i - 1] + hyp(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p, cum, total: cum[cum.length - 1] }; };
  const seg = (P, i) => { const a = P.p[i], b = P.p[i + 1], L = P.cum[i + 1] - P.cum[i] || 1; return [a[0], a[1], (b[0] - a[0]) / L, (b[1] - a[1]) / L, L]; };
  const project = (P, q) => { let best = null; const n = P.p.length - 1; for (let i = 0; i < n; i++) { const [ax, ay, ux, uy, L] = seg(P, i), t = (q[0] - ax) * ux + (q[1] - ay) * uy, c = Math.min(Math.max(t, i === 0 ? -40 : 0), i === n - 1 ? L + 40 : L), d = hyp(q[0] - ax - c * ux, q[1] - ay - c * uy), w = (q[0] - ax) * uy - (q[1] - ay) * ux; if (!best || d < best[0]) best = [d, P.cum[i] + c, w < 0 ? -d : d]; } return [best[1], best[2]]; };
  const point = (P, s, w) => { const n = P.p.length - 1; let i = 0; while (i < n - 1 && s > P.cum[i + 1]) i++; const [ax, ay, ux, uy] = seg(P, i), t = s - P.cum[i]; return [ax + t * ux + w * uy, ay + t * uy - w * ux]; };
  /* 一桿的機率：上果嶺；沒上果嶺、走了 f 碼 */
  const reach = (rem, D) => { const r = PRM.reach; return lg(-(r[0] + r[1] * rem + r[2] * Math.max(0, rem / D - 0.95))); };
  const leg = (rem, D, kind) => { const nr = rem <= REACH * D, q = nr ? PRM.near : PRM[kind], a = Math.max(5, nr ? Math.min(rem, D) : D), sg = Math.sqrt((q.s1 * a) ** 2 + q.s0 ** 2), c = 0.75 * a, k = 1 - reach(rem, D);
    return f => ((1 - q.pm) * Math.exp(-0.5 * ((f - q.mu * a) / sg) ** 2) / (sg * 2.5066) + q.pm * lg(f / 4) * lg((c - f) / 4) / (c + 8)) * k + 1e-9; };
  /* a 到 b（null＝打完就上果嶺）之間少 c 桿：[合理程度的對數, 每一桿在格子上的機率, 格子] */
  const segment = (a, Da, kind, b, c, total, Dl) => { const rem = s => Math.max(3, total - s), la = leg(rem(a), Da, kind); if (!c) return [Math.log(b != null ? la(b - a) : reach(rem(a), Da) + 1e-9), [], []];
    const e = b == null ? total : b, lo = Math.min(a, e) - 12, hi = Math.max(a, e) + 12, n = Math.floor((hi - lo) / STEP) + 1, G = Array.from({ length: n }, (_, i) => lo + i * STEP), U = G.map(g => leg(rem(g), Dl, "unk")), M = c > 1 ? G.map((x, i) => G.map(y => U[i](y - x) * STEP)) : null;
    const F = [G.map(g => la(g - a) * STEP)], R = [G.map((g, i) => b != null ? U[i](b - g) : reach(rem(g), Dl))];
    for (let t = 1; t < c; t++) { const p = F[F.length - 1], q = R[0]; F.push(G.map((_, j) => { let s = 0; for (let i = 0; i < n; i++) s += p[i] * M[i][j]; return s; })); R.unshift(G.map((_, i) => { let s = 0; for (let j = 0; j < n; j++) s += M[i][j] * q[j]; return s; })); }
    const W = F.map((f, i) => f.map((x, j) => x * R[i][j])), sum = w => w.reduce((x, y) => x + y, 0); return [Math.log(Math.max(sum(W[c - 1]), 1e-300)), W.map(w => { const s = sum(w) || 1e-300; return w.map(x => x / s); }), G]; };
  const median = (G, w) => { let c = 0; for (let i = 0; i < G.length; i++) { c += w[i]; if (c >= 0.5) return G[i] + STEP * (0.5 - (w[i] ? (c - 0.5) / w[i] : 0)); } return G[G.length - 1]; };
  const splits = (n, k) => { if (k === 1) return [[n]]; const o = []; for (let i = 0; i <= n; i++) splits(n - i, k - 1).forEach(r => o.push([i, ...r])); return o; };
  /* 每一段（第幾段、少幾桿）有多合理 */
  const table = (hole, D, n) => { const S = hole.shots, m = S.length;
    const tee = hole.tee, pin = hole.pin, P = mkPath([tee, ...hole.path.slice(1, -1), pin]), tot = P.total, X = S.map(s => project(P, s.p)), Dl = D.long, Dt = hole.par === 3 && tot < REACH * Dl ? Dl : D.drive, tab = [];
    if (!(tot > 30) || !X.every(x => isFinite(x[0])) || !(Dl > 0) || !(Dt > 0)) throw new Error("fillmiss path");
    for (let g = 0; g <= m; g++) { tab.push([]); const b = g < m ? X[g][0] : null; for (let c = 0; c <= n; c++) { let z, W = [], G = [];
      if (!g) { const d = m ? Math.min(...(hole.tees || []).concat([tee]).map(t => hyp(S[0].p[0] - t[0], S[0].p[1] - t[1]))) : 0, drv = m && S[0].c === D.driver;
        if (!c) z = !m ? -60 : Math.log(0.9 * Math.exp(-0.5 * (d / 11) ** 2) / 11 + 0.1 * Math.exp(-0.5 * (d / 40) ** 2) / 40 + 1e-9) + Math.log(drv ? 0.97 : 0.3) - (d > 80 ? 60 : 0); /* 離每個發球台 80 碼以上不可能是開球 */ else { [z, W, G] = segment(0, Dt, "tee", b, c - 1, tot, Dl); z += m ? Math.log(drv ? 0.01 : 0.7) : 0; W = [null, ...W]; } }
      else { const s = S[g - 1], Ds = D[s.c]; if (s.hz && !c) z = Math.log(1 / 150); /* 罰桿之後的球是撿出來放的，離前一桿多遠沒有意義 */ else [z, W, G] = segment(X[g - 1][0], Ds || Dl, Ds ? "full" : "unk", b, c, tot, Dl); }
      tab[g].push([z, W, G]); } }
    return { tab, X, tot, P, m }; };
  const fill = (hole, D) => { const n = hole.on - hole.shots.length - (hole.pen || 0); if (n <= 0) return null; if (n > MAX) throw new Error("fillmiss " + n); const { tab, X, tot, P, m } = table(hole, D, n), tee = hole.tee;
    const al = splits(n, m + 1).map(a => [a.reduce((z, c, g) => z + tab[g][c][0], 0), a]).sort((x, y) => y[0] - x[0]), w = al.map(z => Math.exp(z[0] - al[0][0])), tw = w.reduce((x, y) => x + y, 0), pts = [], p = w[0] / tw, pt = al.reduce((s, z, i) => s + (z[1][0] ? w[i] : 0), 0) / tw;
    al[0][1].forEach((c, g) => { const [, W, G] = tab[g][c], a = g ? X[g - 1] : [0, 0], b = g < m ? X[g] : [tot, 0]; W.forEach(q => { if (!q) { pts.push({ seg: g, p: tee.slice(), tee: 1, low: pt < LOW }); return; }
      const s = median(G, q), f = Math.min(1, Math.max(0, (s - a[0]) / (b[0] - a[0] || 1)));
      pts.push({ seg: g, p: point(P, s, a[1] + (b[1] - a[1]) * f), tee: 0, low: p < LOW }); }); });
    return { alloc: al[0][1], p, pts }; };
  /* 算不出來的時候（沒有位置的洞、少太多桿、出錯）：第一筆離發球台很遠就先補開球，其他每次塞進最長的那一段，直線平均分。一定有答案 */
  const plain = hole => { const K = hole.shots.map(s => s.p.slice()), al = [0]; let n = hole.on - K.length - (hole.pen || 0), tee = 0; if (n <= 0) return null; if (!K.length || (!hole.nopos && Math.min(...(hole.tees || []).concat([hole.tee]).map(t => hyp(K[0][0] - t[0], K[0][1] - t[1]))) > 40)) { tee = 1; n--; K.unshift(hole.tee.slice()); }
    K.push(hole.pin.slice()); const c = K.slice(1).map(() => 0), L = c.map((_, i) => hyp(K[i + 1][0] - K[i][0], K[i + 1][1] - K[i][1])); if (hole.nopos && c.length > 1) L[c.length - 1] = 0; /* 沒有位置的洞：旗桿是假的，塞在記到的中間 */ while (n-- > 0) { let b = 0; L.forEach((v, i) => { if (v / (c[i] + 1) > L[b] / (c[b] + 1)) b = i; }); c[b]++; }
    const pts = []; if (tee) pts.push({ seg: 0, p: hole.tee.slice(), tee: 1, low: !!hole.nopos }); c.forEach((m, i) => { const e = hole.nopos && i === c.length - 1 && c.length > 1 ? K[i] : K[i + 1]; for (let j = 1; j <= m; j++) pts.push({ seg: i + (tee ? 0 : 1), p: [0, 1].map(d => K[i][d] + (e[d] - K[i][d]) * j / (m + 1)), tee: 0, low: true }); }); void al; return { p: 0, pts }; };
  /* 照這樣按、真的打了 on 桿，整洞有多合理（各種分法加起來的對數）；桿數對不起來就是 -Infinity */
  const score = (hole, D) => { const n = hole.on - hole.shots.length - (hole.pen || 0); if (n < 0) return -Infinity; if (n > MAX) throw new Error("fillmiss " + n); const { tab, m } = table(hole, D, n), z = splits(n, m + 1).map(a => a.reduce((t, c, g) => t + tab[g][c][0], 0)), x = Math.max(...z); return x + Math.log(z.reduce((t, v) => t + Math.exp(v - x), 0)); };
  /* 補完之後每一桿打了幾碼（end＝最後一桿的落點） */
  const legs = (hole, D, end) => { const f = hole.on - hole.shots.length - (hole.pen || 0) > 0 ? fill(hole, D) : { pts: [] }, all = []; for (let g = 0; g <= hole.shots.length; g++) { f.pts.forEach(q => { if (q.seg === g) all.push(q.p); }); if (hole.shots[g]) all.push(hole.shots[g].p); } return all.map((p, i) => { const q = all[i + 1] || end; return hyp(p[0] - q[0], p[1] - q[1]); }); };
  /* 記完成績：最後按的幾下是在推桿（0＝都不是，1＝只按了第一推，和推桿數一樣＝每一推都按）。按一下就是一桿，這裡只認推桿，別的都不替使用者刪、不併（使用者 2027-01-02）。
     S＝每一下 [{ p 碼, d 離旗桿幾碼, g 在圖上的果嶺裡, own 選過球桿或估的, at 自動補的開球 }]。
     1. 按的次數（加罰桿）比幾 ON 多 k 下：最後 k 下就是推桿，前面剛好是幾 ON（k 不超過推桿數，而且這幾下在同一個果嶺上）。
     2. 中間漏按的時候次數會剛好或不夠，就比「多一下是推桿、中間多漏一桿」有沒有比較合理（score）：加上離旗桿幾碼、在不在果嶺裡。數字是用作者四場 72 洞、每一種漏按的組合（1,541 題）配的。
        次數剛好的門檻高很多：全部都有按的洞，一洞都不能改壞。另外，不當推桿會冒出打不到的距離（開球平常的 1.2 倍，1.35 倍就不看離旗桿多遠）、當推桿就不會，也算；有哪一下定位差（bad，誤差 20 公尺以上）就不這樣推，距離怪是定位飄的 */
  const putting = (hole, D, S, putts) => { const N = S.length, over = N + (hole.pen || 0) - hole.on, at = !!(S[0] && S[0].at), near = (a, b, r) => hyp(a.p[0] - b.p[0], a.p[1] - b.p[1]) < r, last = S[N - 1]; if (!(putts > 0) || !N) return 0;
    let top = 0; while (top < Math.min(putts, N) && !S[N - 1 - top].own && !S[N - 1 - top].at && S[N - 1 - top].d <= 100 && near(S[N - 1 - top], last, 45)) top++; if (!top) return 0;
    const far = z => z.d > 20 && !z.g, twice = k => S.some((q, i) => i && i < N - k && !S[i - 1].at && near(S[i - 1], q, 12)); /* 前面有同一個地方按兩下的，多的可能是那一下；離旗桿又遠，就不當 */ let k0 = Math.max(0, over);
    /* 第一下離每個發球台都 45 碼以上、又沒有自動補：那不是開球，開球一定漏了一桿，所以推桿比次數看起來的多一下（第一推那一下要在旗桿旁邊或果嶺裡才算） */ if (!at && !hole.nopos && over >= 0 && over + 1 <= Math.min(top, N - 1)) { const f = S[N - over - 1]; if (Math.min(...(hole.tees || []).concat([hole.tee]).map(t => hyp(S[0].p[0] - t[0], S[0].p[1] - t[1]))) > 45 && (f.d <= 15 || f.g)) return over + 1; }
    if (k0 > top || (k0 && far(S[N - k0]) && twice(k0)) || (k0 === N)) { if (!(at && over > 1 && over - 1 <= top)) return 0; k0 = over - 1; } if (at && over === 1 && last.d > 40) return 0; if (hole.nopos) return k0;
    const cut = k => Object.assign({}, hole, { shots: hole.shots.slice(0, N - k) }), miss = k => hole.on - (hole.pen || 0) - (N - k), base = miss(k0) < 0 ? null : score(cut(k0), D); if (base == null) return k0; let best = k0, bv = miss(k0) ? 0 : 2, add = 0;
    for (let k = k0 + 1; k <= top && miss(k) <= MAX; k++) { const z = S[N - k]; add += 0.43 - 1.58 * Math.log(Math.max(3, z.d)) + (z.g ? 0.97 : 0); const v = add + 0.52 * Math.max(-15 * (k - k0), Math.min(15 * (k - k0), score(cut(k), D) - base)); if (v - (k > 1 ? 2.5 : 0) > bv) { best = k; bv = v; } /* 連後面的推桿也按的人少 */ } if (best > k0 || hole.shots.some(s => s.bad)) return best;
    const w = D.drive, run = k => Math.max(...legs(cut(k), D, k ? S[N - k].p : hole.pin)), a = run(k0); for (let k = k0 + 1; k <= top && miss(k) <= MAX; k++) { const z = S[N - k]; if ((a > 1.35 * w || (a > 1.2 * w && (z.d <= 35 || z.g))) && run(k) < Math.min(a - 30, 1.2 * w)) return k; } return k0; };
  return { fill, plain, score, legs, putting };
})();
if (typeof module !== "undefined") module.exports = FILLMISS;
