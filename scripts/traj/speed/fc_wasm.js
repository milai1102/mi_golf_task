/* 把 frameCands 裡「差分＋模糊＋門檻」那一段換成 WebAssembly 的原型（不改正式的檔案：讀原始碼、在記憶體裡換掉那一段）。
   - 工作用的陣列（dv、zb、zm、mv、sat…）直接開在 wasm 的記憶體上，後半段的 JS（連通區塊、量每個候選）原封不動接著用；
   - 畫格、背景第一次用到時抄進 wasm 的記憶體（一格只抄一次，留 20 格輪替）；
   - 前後參考格不齊（一段影片的頭尾）時走原本的 JS。
   use(variant)：variant = "js"（原本的）、"wasm"（純量）、"simd"。載入後 SWING.traj 就是換過的。 */
const fs = require("fs"), path = require("path");
const make = (wasmBytes, opt) => {
  opt = opt || {}; const inst = new WebAssembly.Instance(new WebAssembly.Module(wasmBytes), { env: { abort: () => { throw new Error("wasm abort"); } } }), X = inst.exports, mem = X.memory; let base = (X.__heap_base ? X.__heap_base.value : 65536) + 1024, top = base, st = { copyMs: 0, kernMs: 0, calls: 0, fallback: 0 };
  const self = { gen: 0 }, need = bytes => { const pages = Math.ceil((top + bytes + 65536 - mem.buffer.byteLength) / 65536); if (pages > 0) { mem.grow(pages); self.gen++; } }, al = (bytes, a) => { top = (top + (a || 16) - 1) & ~((a || 16) - 1); const p = top; top += bytes; return p; };
  let L = null; const now = () => Number(process.hrtime ? process.hrtime.bigint() : BigInt(Math.round(performance.now() * 1e6))) / 1e6;
  /* 每換一種大小重排一次記憶體：輸出 → 背景 → 20 格畫格 */
  const alloc = (WS, n, W, y1) => { top = base; const NS = 20, sz = n * 2 + n * 4 * 2 + n * 3 + (W + 1) * (y1 + 1) * 4 + n * 4 * 3 + n * 2 + n * 4 + NS * (n + 16) + 4096; need(sz + 65536);
    L = { n, W, y1, dv: al(n * 2), tb: al(n * 4), zb: al(n * 4), zm: al(n), mv: al(n), sgv: al(n), sat: al((W + 1) * (y1 + 1) * 4), l1: al(n * 4), l2: al(n * 4), l3: al(n * 4), pre: al(n * 2), N: al(n * 4), cnt: al(16), slots: [], preOf: null, NOf: null, tick: 0 }; for (let i = 0; i < NS; i++) L.slots.push({ p: al(n + 16), g: null, used: 0 });
    const b = mem.buffer; WS.dv = new Int16Array(b, L.dv, n); WS.tb = new Float32Array(b, L.tb, n); WS.zb = new Float32Array(b, L.zb, n); WS.zm = new Uint8Array(b, L.zm, n); WS.mv = new Uint8Array(b, L.mv, n); WS.sgv = new Int8Array(b, L.sgv, n); WS.sat = new Int32Array(b, L.sat, (W + 1) * (y1 + 1)); WS.l1 = new Int32Array(b, L.l1, n); WS.l2 = new Int32Array(b, L.l2, n); WS.l3 = new Int32Array(b, L.l3, n); L.u8 = new Uint8Array(b); L.cntV = new Int32Array(b, L.cnt, 4); WS.gen = self.gen; };
  const slot = g => { let s = L.slots.find(q => q.g === g); if (!s) { s = L.slots.reduce((a, q) => (q.used < a.used ? q : a)); s.g = g; L.u8.set(g.length > L.n ? g.subarray(0, L.n) : g, s.p); } s.used = ++L.tick; return s.p; };
  const fn = opt.simd === false ? X.kern : X.kernSimd;
  const kern = (WS, f, pre, N, a2, b2, c2, d2, a3, b3, c3, d3, W, y1, H, bx, by, K) => { const t0 = now(); if (L.preOf !== pre) { new Int16Array(mem.buffer, L.pre, L.n).set(pre); L.preOf = pre; } if (L.NOf !== N) { new Float32Array(mem.buffer, L.N, L.n).set(N); L.NOf = N; }
    const pf = slot(f), p = [a2, b2, c2, d2, a3, b3, c3, d3].map(slot); /* 抄的時候可能把還要用的那一格換掉：20 格輪替、一次只用 9 格，不會 */ const t1 = now();
    fn(pf, L.pre, p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], L.N, L.dv, L.sgv, L.mv, L.l1, L.l2, L.sat, L.tb, L.zb, L.zm, L.l3, W, y1, H, bx, by, K[3], K[2], K[1], K[0], L.cnt); const t2 = now(); st.copyMs += t1 - t0; st.kernMs += t2 - t1; st.calls++; return L.cntV; };
  /* 近的大球：只把球附近那一塊（w×hh）抄進來；6 張參考畫面抄一次，之後每一格抄一張、算差分 */
  const nearInit = (G, W, x0, y0, w, hh, refs) => { const n = w * hh, ns = (n + 63) & ~63, p0 = (top + 63) & ~63; need(p0 - top + ns * 17 + 4096); const b = mem.buffer, u8 = new Uint8Array(b), at = k => p0 + k * ns, put = (g, dst) => { for (let y = 0; y < hh; y++) { const o = (y + y0) * W + x0; u8.set(g.subarray(o, o + w), dst + y * w); } };
    refs.forEach((g, k) => put(g, at(k))); const cur = at(6), dpP = at(7), dnP = at(8), hpP = at(9), hnP = at(13), cP = p0 + ns * 17 + 64, cV = new Int32Array(b, cP & ~3, 2), dp = new Uint8Array(b, dpP, n), dn = new Uint8Array(b, dnP, n), hp = new Int32Array(b, hpP, n), hn = new Int32Array(b, hnP, n);
    return { dp, dn, diff: g => { const t0 = now(); put(g, cur); const t1 = now(); X.nearDiff(cur, at(0), at(1), at(2), at(3), at(4), at(5), n, dpP, dnP, hpP, hnP, cP & ~3); st.copyMs += t1 - t0; st.kernMs += now() - t1; return [hp.subarray(0, cV[0]), hn.subarray(0, cV[1])]; } }; };
  self.alloc = alloc; self.kern = kern; self.st = st; self.mem = mem; self.nearInit = opt.simd === false ? null : nearInit; return self;
};
/* 整理過的 JS（不靠 wasm）：差分不分支（最小、最大用位元運算，r3 一律算），每一列的陣列位移先算好；模糊照原本的式子。結果要和原本的逐位元相同 */
const kernJS = (WS, f, pre, N, a2, b2, c2, d2, a3, b3, c3, d3, W, y1, H, bx, by, K08) => {
  const { dv, zb, zm, mv, sat, sgv } = WS, mvL = WS.l1, chL = WS.l2, zl = WS.l3, tb = WS.tb, W1 = W + 1; let nMv = 0, nCh = 0, nZ = 0;
  for (let y = 0; y < y1; y++) { let run = 0, p = y * W, s1 = (y + 1) * W1 + 1, s0 = y * W1 + 1; const pe = p + W; sat[s1 - 1] = 0;
    for (; p < pe; p++, s1++, s0++) { const v = f[p], r1 = v - pre[p]; let a = a2[p], b = b2[p], c = c2[p], e = d2[p], t = a - b, m = t & (t >> 31), lo = b + m, hi = a - m; t = c - e; m = t & (t >> 31); let l2 = e + m, h2 = c - m; t = l2 - lo; lo = lo + (t & (t >> 31)); t = hi - h2; hi = hi - (t & (t >> 31));
      const r2 = v - ((a + b + c + e - lo - hi) >> 1); a = a3[p]; b = b3[p]; c = c3[p]; e = d3[p]; t = a - b; m = t & (t >> 31); lo = b + m; hi = a - m; t = c - e; m = t & (t >> 31); l2 = e + m; h2 = c - m; t = l2 - lo; lo = lo + (t & (t >> 31)); t = hi - h2; hi = hi - (t & (t >> 31));
      const r3 = v - ((a + b + c + e - lo - hi) >> 1); t = r2 - r3; m = t & (t >> 31); const mx = r2 - m, mn = r3 + m; t = r1 - mx; const pos = mx + (t & (t >> 31)); t = mn - r1; const neg = -mn + (t & (t >> 31)); t = pos - neg; const d = pos - (t & (t >> 31));
      dv[p] = d; sgv[p] = (t >= 0 || r1 === 0) ? 1 : -1; const q = r2 < 0 ? -r2 : r2;
      if (q > 10) { run++; if (q > 14) { mv[p] = 1; mvL[nMv++] = p; } } sat[s1] = sat[s0] + run; if (r1 > 18 || r1 < -18) chL[nCh++] = p; } }
  const k0 = K08[3], k1_ = K08[2], k2_ = K08[1], k3 = K08[0], r101 = (i, n) => { if (n === 1) return 0; while (i < 0 || i >= n) i = i < 0 ? -i : 2 * n - 2 - i; return i; };
  for (let y = 0; y < y1; y++) { const o = y * W; for (let p = o + 3, pe = o + W - 3; p < pe; p++) tb[p] = k0 * dv[p] + k1_ * (dv[p - 1] + dv[p + 1]) + k2_ * (dv[p - 2] + dv[p + 2]) + k3 * (dv[p - 3] + dv[p + 3]); for (const x of [0, 1, 2, W - 3, W - 2, W - 1]) { let s_ = 0; for (let k = -3; k <= 3; k++) s_ += K08[k + 3] * dv[o + r101(x + k, W)]; tb[o + x] = s_; } }
  const W2 = 2 * W, W3 = 3 * W;
  for (let y = 0; y < y1; y++) { const o = y * W, inn = y >= 3 && y < y1 - 3, hw = (by - y) + 0.06 * H, okY = y < by + 0.004 * H;
    if (inn) for (let x = 0, p = o; x < W; x++, p++) { const s_ = k0 * tb[p] + k1_ * (tb[p - W] + tb[p + W]) + k2_ * (tb[p - W2] + tb[p + W2]) + k3 * (tb[p - W3] + tb[p + W3]); zb[p] = s_; if (s_ > 3.75 && okY && s_ > 3.75 + 3.75 * N[p] && Math.abs(x - bx) < hw) { zm[p] = 2; zl[nZ++] = p; } }
    else for (let x = 0; x < W; x++) { const p = o + x; let s_ = 0; for (let k = -3; k <= 3; k++) s_ += K08[k + 3] * tb[r101(y + k, y1) * W + x]; zb[p] = s_; if (s_ > 3.75 && okY && s_ > 3.75 + 3.75 * N[p] && Math.abs(x - bx) < hw) { zm[p] = 2; zl[nZ++] = p; } } }
  return [nMv, nCh, nZ];
};
/* 讀正式的 traj.js，把那一段換成「有 wasm 就叫 wasm」，回傳 SWING.traj */
const use = (variant, o) => {
  o = o || {}; if (/^prod/.test(variant)) { /* 正式的：src/web/swing/ 的四個檔照原樣載入（traj_wasm.js 接上 WebAssembly）。prod＝自動、prodw＝不用 SIMD、prodj＝關掉 */ global.SWING = {}; global.__fc = null; ["traj.js", "traj_phys.js", "traj_near.js", "traj_wasm.js"].forEach(n => eval(fs.readFileSync(path.join(__dirname, "../../../src/web/swing", n), "utf8"))); SWING.traj.fcSetup(variant === "prodj" ? false : variant === "prodw" ? "wasm" : true); return SWING.traj; }
  const dir = path.join(__dirname, "../../../src/web/swing"), P = require("./patches.js"), patched = name => { let t = fs.readFileSync(path.join(dir, name), "utf8"); (o.patches || []).forEach(k => P[k].forEach(([f, a, b]) => { if (f !== name) return; if (t.split(a).length !== 2) throw new Error("patch " + k + " 的標記不是唯一：" + a.slice(0, 50)); t = t.replace(a, () => b); })); return t; }; let src = patched("traj.js"); global.SWING = {}; global.__fc = null;
  if (variant === "js2" || variant === "js2i") { const rep = (a, b) => { if (src.split(a).length !== 2) throw new Error("標記不是唯一：" + a.slice(0, 40)); src = src.replace(a, b); }; __fc = { kern: kernJS, st: { kernMs: 0, copyMs: 0, fallback: 0 } };
    if (variant === "js2i") rep("WS.dv = new Float32Array(n);", "WS.dv = new Int16Array(n);");
    rep("if (full) for (let y = 0; y < y1; y++) {", "if (full) { WS.l1 = mvL; WS.l2 = chL; WS.l3 = zl; WS.tb = tb; const __c = __fc.kern(WS, f, pre, N, a2, b2, c2, d2, a3, b3, c3, d3, W, y1, H, bx, by, K08); nMv = __c[0]; nCh = __c[1]; nZ = __c[2]; } else { __fc.st.fallback++; if (full) for (let y = 0; y < y1; y++) {");
    rep("/* 連在一起的一團（8 方向） */", "} /* 連在一起的一團（8 方向） */"); }
  else if (variant !== "js") { const rep = (a, b) => { if (src.split(a).length !== 2) throw new Error("標記不是唯一：" + a.slice(0, 40)); src = src.replace(a, b); };
    __fc = make(fs.readFileSync(o.wasm || path.join(__dirname, "wasm/kern.wasm")), { simd: variant !== "wasm" });
    rep("const n = W * y1; if (WS.n !== n) {", "const n = W * y1; if (WS.n !== n || WS.gen !== __fc.gen) {"); rep("WS.sgv = new Int8Array(n); }", "WS.sgv = new Int8Array(n); __fc.alloc(WS, n, W, y1); }");
    rep("if (full) for (let y = 0; y < y1; y++) {", "if (full) { const __c = __fc.kern(WS, f, pre, N, a2, b2, c2, d2, a3, b3, c3, d3, W, y1, H, bx, by, K08); nMv = __c[0]; nCh = __c[1]; nZ = __c[2]; } else { __fc.st.fallback++; if (full) for (let y = 0; y < y1; y++) {");
    rep("/* 連在一起的一團（8 方向） */", "} /* 連在一起的一團（8 方向） */"); }
  eval(src); eval(patched("traj_phys.js")); let sn = patched("traj_near.js");
  if (__fc && __fc.nearInit && o.near !== false) { const rep = (a, b) => { if (sn.split(a).length !== 2) throw new Error("標記不是唯一：" + a.slice(0, 40)); sn = sn.replace(a, b); };
    rep("const dp = new Float32Array(n), dn = new Float32Array(n),", "const __nb = __fc.nearInit(G, W, x0, y0, w, hh, refs), dp = __nb.dp, dn = __nb.dn,"); rep("const g = G[k], hotP = [], hotN = [];", "const g = G[k]; let hotP = [], hotN = []; if (__nb) { const __h = __nb.diff(g); hotP = __h[0]; hotN = __h[1]; } else"); }
  eval(sn); return SWING.traj;
};
module.exports = { make, use };
