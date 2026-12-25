/* QR code（ISO 18004；位元組模式、容錯 M、版本 1–10）：電腦版那一頁把「這個網站的網址」畫成 QR，在瀏覽器裡算，別人架自己的網站不用另外做圖。QR.matrix(字) → 0/1 的方陣；QR.svg(字) → svg 字串。tests/pcpage.py 用 OpenCV 讀回來核對 */
const QR = (() => {
  const EC = [0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26], BL = [0, [[1, 16]], [[1, 28]], [[1, 44]], [[2, 32]], [[2, 43]], [[4, 27]], [[4, 31]], [[2, 38], [2, 39]], [[3, 36], [2, 37]], [[4, 43], [1, 44]]];
  const AL = [0, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]];
  const E = [], L = []; { let x = 1; for (let i = 0; i < 255; i++) { E[i] = x; L[x] = i; x <<= 1; if (x & 256) x ^= 285; } for (let i = 255; i < 512; i++) E[i] = E[i - 255]; }
  const mul = (a, b) => (a && b ? E[L[a] + L[b]] : 0);
  const gen = n => { let g = [1]; for (let i = 0; i < n; i++) { const r = new Array(g.length + 1).fill(0); g.forEach((c, k) => { r[k] ^= c; r[k + 1] ^= mul(c, E[i]); }); g = r; } return g; };
  const rs = (d, n) => { const g = gen(n), r = d.concat(new Array(n).fill(0)); for (let i = 0; i < d.length; i++) { const c = r[i]; if (c) g.forEach((q, k) => { r[i + k] ^= mul(q, c); }); } return r.slice(d.length); };
  const bch = (v, p, n) => { let x = v << n; const top = z => 31 - Math.clz32(z); while (x && top(x) >= n) x ^= p << (top(x) - n); return (v << n) | x; };
  const MK = [(r, c) => (r + c) % 2, r => r % 2, (r, c) => c % 3, (r, c) => (r + c) % 3, (r, c) => ((r >> 1) + Math.floor(c / 3)) % 2, (r, c) => (r * c) % 2 + (r * c) % 3, (r, c) => ((r * c) % 2 + (r * c) % 3) % 2, (r, c) => ((r + c) % 2 + (r * c) % 3) % 2];
  const matrix = txt => {
    const B = [...new TextEncoder().encode(txt)]; let v = 1, cap = 0; for (; v <= 10; v++) { cap = BL[v].reduce((a, [n, k]) => a + n * k, 0); if (B.length <= cap - (v > 9 ? 3 : 2)) break; } if (v > 10) throw new Error("QR 太長");
    const bits = []; const put = (x, n) => { for (let i = n - 1; i >= 0; i--) bits.push((x >> i) & 1); }; put(4, 4); put(B.length, v > 9 ? 16 : 8); B.forEach(b => put(b, 8)); for (let i = 0; i < 4 && bits.length < cap * 8; i++) bits.push(0); while (bits.length % 8) bits.push(0);
    const D = []; for (let i = 0; i < bits.length; i += 8) D.push(parseInt(bits.slice(i, i + 8).join(""), 2)); for (let p = 0; D.length < cap; p ^= 1) D.push(p ? 17 : 236);
    const ds = []; let o = 0; BL[v].forEach(([n, k]) => { for (let i = 0; i < n; i++) { ds.push(D.slice(o, o + k)); o += k; } }); const es = ds.map(d => rs(d, EC[v])), out = [];
    for (let i = 0; i < Math.max(...ds.map(d => d.length)); i++) ds.forEach(d => { if (i < d.length) out.push(d[i]); }); for (let i = 0; i < EC[v]; i++) es.forEach(e => out.push(e[i]));
    const N = 17 + 4 * v, M = Array.from({ length: N }, () => new Array(N).fill(null)), set = (r, c, x) => { if (r >= 0 && c >= 0 && r < N && c < N) M[r][c] = x ? 1 : 0; };
    [[0, 0], [0, N - 7], [N - 7, 0]].forEach(([a, b]) => { for (let r = -1; r < 8; r++) for (let c = -1; c < 8; c++) { const q = Math.max(Math.abs(r - 3), Math.abs(c - 3)); set(a + r, b + c, q !== 2 && q !== 4); } });
    AL[v].forEach(a => AL[v].forEach(b => { if (M[a][b] !== null) return; for (let r = -2; r < 3; r++) for (let c = -2; c < 3; c++) set(a + r, b + c, Math.max(Math.abs(r), Math.abs(c)) !== 1); }));
    for (let i = 8; i < N - 8; i++) { if (M[6][i] === null) set(6, i, i % 2 === 0); if (M[i][6] === null) set(i, 6, i % 2 === 0); }
    const fmt = (G, k) => { const f = bch(k, 1335, 10) ^ 21522; for (let i = 0; i < 15; i++) { const b = (f >> i) & 1; if (i < 6) G[i][8] = b; else if (i < 8) G[i + 1][8] = b; else G[N - 15 + i][8] = b; if (i < 8) G[8][N - 1 - i] = b; else if (i < 9) G[8][7] = b; else G[8][14 - i] = b; } G[N - 8][8] = 1; };
    fmt(M, 0); if (v > 6) { const w = bch(v, 7973, 12); for (let i = 0; i < 18; i++) { const b = (w >> i) & 1, r = Math.floor(i / 3), c = i % 3 + N - 11; M[r][c] = b; M[c][r] = b; } }
    const free = []; let up = true; for (let c = N - 1; c > 0; c -= 2) { if (c === 6) c--; for (let i = 0; i < N; i++) { const r = up ? N - 1 - i : i; [c, c - 1].forEach(q => { if (M[r][q] === null) free.push([r, q]); }); } up = !up; }
    const st = []; out.forEach(b => { for (let i = 7; i >= 0; i--) st.push((b >> i) & 1); }); let best = null, bs = Infinity;
    for (let k = 0; k < 8; k++) { const G = M.map(r => r.slice()); free.forEach(([r, c], i) => { G[r][c] = (st[i] || 0) ^ (MK[k](r, c) === 0 ? 1 : 0); }); fmt(G, k); const s = pen(G); if (s < bs) { bs = s; best = G; } } return best; };
  const pen = G => { const N = G.length; let s = 0, dark = 0; const line = a => { let run = 1; for (let i = 1; i <= N; i++) { if (i < N && a[i] === a[i - 1]) run++; else { if (run > 4) s += run - 2; run = 1; } } const t = a.join(""); for (let i = 0; i + 11 <= N; i++) { const q = t.substr(i, 11); if (q === "10111010000" || q === "00001011101") s += 40; } };
    for (let i = 0; i < N; i++) { line(G[i]); line(G.map(r => r[i])); for (let j = 0; j < N; j++) { dark += G[i][j]; if (i && j && G[i][j] === G[i - 1][j] && G[i][j] === G[i][j - 1] && G[i][j] === G[i - 1][j - 1]) s += 3; } } return s + Math.floor(Math.abs(dark / N / N * 20 - 10)) * 10; };
  const svg = txt => { const G = matrix(txt), N = G.length; let d = ""; G.forEach((r, y) => r.forEach((x, c) => { if (x) d += `M${c + 4} ${y + 4}h1v1h-1z`; })); return `<svg viewBox="0 0 ${N + 8} ${N + 8}" shape-rendering="crispEdges" role="img" aria-label="QR code"><path fill="#fff" d="M0 0h${N + 8}v${N + 8}H0z"/><path fill="#000" d="${d}"/></svg>`; };
  return { matrix, svg }; })();
