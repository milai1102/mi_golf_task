/* ===== 揮桿：從手機選影片 → 找出每一次完整的揮桿 → 一桿一桿回看 =====
   影片只在這支手機的瀏覽器裡運算，不上傳。姿勢辨識用 reports/vendor/mediapipe/ 的 MediaPipe Pose Landmarker。
   設計與當時的討論：docs/2026-12/2026-12-07_揮桿分析_開工文件.md
   這個檔案裡不要用雙斜線註解（其他片段是一行寫到底，習慣統一）。 */
const SWING = (() => {
  /* 找揮桿用的門檻。h＝雙手比臀部高多少（以「肩到臀的長度」為 1；手在肩膀高度約 1，站姿時約 0 上下） */
  const CFG = Object.assign({
    hz: 15,          /* 分析用的取樣頻率（每秒幾點） */
    hzScan: 12,      /* 掃描有動作時每秒取幾點（找揮桿前一律重新取樣成 hz；關鍵畫面之後用單張模式逐格校正） */
    hzIdle: 5,       /* 掃描時沒有動作（站著、走路、沒有人）每秒只取幾點，播快一點；雙手動起來或舉高就改用 hzScan（使用者 2026-12-09 20:08、21:02：加速很重要，畫面靜止本來就要加速） */
    actH: 0.4,       /* 雙手高過這個高度就算有動作 */
    actDh: 0.25,     /* 或者：和上一點比，雙手高度變了這麼多（晃桿、走路的小動作不算） */
    actHold: 1.2,    /* 動作停了之後，還要用 hz 取樣多久（秒） */
    rateMax: 3,      /* 有動作時最快幾倍速播 */
    rateIdle: 6,     /* 沒有動作時最快幾倍速播 */
    top: 0.8,        /* 上桿頂點：雙手至少要舉到這個高度，半揮桿、晃桿到不了 */
    riseMin: 1.0,    /* 或者：頂點比站姿時的雙手高出這麼多（肩臀長度的倍數） */
    riseSoft: 0.8,   /* 補抓短桿時，頂點至少比站姿高出這麼多 */
    fin: 0.65,       /* 收桿：雙手至少要到這個高度 */
    dip: 0.4,        /* 頂點和收桿之間，雙手至少要下降這麼多（＝有揮下來） */
    low: 0.5,        /* 站姿時雙手的高度上限 */
    stillV: 0.8,     /* 站好不動：雙手移動速度低於這個值（每秒幾個肩臀長度） */
    stillB: 0.7,     /* 站好不動：身體左右移動速度也要低於這個值（每秒幾個肩臀長度）；走路時雙手相對臀部不動，只看雙手會把走路當成站好（使用者 2026-12-09 22:33） */
    stillMin: 0.4,   /* 站好至少要停多久（秒），連續來回揮的練習沒有這一段 */
    backMax: 3.5,    /* 上桿最長幾秒（從起桿到頂點） */
    downMax: 0.9,    /* 下桿最長幾秒（頂點到擊球） */
    thruMax: 1.5,    /* 擊球到收桿最長幾秒 */
    preHit: 1.8,     /* 片段：擊球前幾秒開始（2026-12-08 從 2.5 縮短：前面站著等太久） */
    postHit: 3.5,    /* 片段：擊球後幾秒結束（2026-12-08 從 1.5 拉長：要看得到球飛出去、落下） */
    pre: 0.5,        /* 上桿特別慢時，至少留起桿前幾秒 */
    preMax: 2,       /* 站姿最多往前留幾秒 */
    post: 0.5,       /* 收桿特別晚時，至少留收桿後幾秒 */
    gapMax: 0.45,    /* 連續這麼久沒抓到人，就當作中斷 */
    visMin: 0.6,     /* 關節的信心低於這個值就當作看不清楚，不拿來量角度 */
    riseChip: 0.3,   /* 切球：上桿、送桿至少比站姿／擊球高出多少（軀幹長） */
    holdChip: 0.4,   /* 切球：送桿最高點之後這麼久，手還要留在上面（晃桿會馬上掉回來） */
    dipChip: 0.25,   /* 切球：頂點到擊球至少掉多少 */
    downChip: 0.5,   /* 切球：頂點到擊球最長幾秒（撿球、撥球的動作比較慢，用這個擋掉） */
    thruChip: 1.0,   /* 切球：擊球到送桿最高點最長幾秒 */
    cmpMax: 8        /* 比較用的另一段影片最長幾秒（從這裡存出去的一桿約 5.3 秒） */
  }, ((typeof REPORT !== "undefined" && REPORT.sections.find(x => x.kind === "swing")) || { data: {} }).data.cfg || {});

  /* 一格骨架 → 一筆特徵。asp＝影片寬÷高（骨架座標是 0–1，要換成同一個比例尺） */
  const feat = (lm, t, asp) => {
    if (!lm || lm.length < 25) return null;
    const vis = i => (lm[i].visibility == null ? 1 : lm[i].visibility);
    const sx = (lm[11].x + lm[12].x) / 2 * asp, sy = (lm[11].y + lm[12].y) / 2, px = (lm[23].x + lm[24].x) / 2 * asp, py = (lm[23].y + lm[24].y) / 2;
    const tor = Math.hypot(sx - px, sy - py);
    if (!(tor > 0.04) || Math.max(vis(11), vis(12)) < 0.3 || Math.max(vis(23), vis(24)) < 0.3) return null;
    let wa = Math.max(vis(15), 0.05), wb = Math.max(vis(16), 0.05);
    const hx = (lm[15].x * wa + lm[16].x * wb) / (wa + wb) * asp, hy = (lm[15].y * wa + lm[16].y * wb) / (wa + wb);
    const r4 = v => Math.round(v * 1e4) / 1e4;
    const yt = Math.min(lm[15].y, lm[16].y, lm[0].y), av = Math.max(vis(27), vis(28)), yb = av > 0.3 ? Math.max(lm[27].y, lm[28].y, lm[29] ? lm[29].y : 0, lm[30] ? lm[30].y : 0) : NaN, xs = [11, 12, 15, 16, 23, 24].map(i => lm[i].x);
    return { t: Math.round(t * 1000) / 1000, h: r4((py - hy) / tor), x: r4((hx - px) / tor), tor: r4(tor), c: r4(Math.max(vis(15), vis(16))), yt: r4(yt), yb: r4(yb), ny: r4(lm[0].y), xl: r4(Math.min(...xs)), xr: r4(Math.max(...xs)), cx: r4((sx + px) / 2 / asp), bx: r4((sx + px) / 2) };
  };

  /* 不等間隔的樣本 → 等間隔（沒抓到人的地方是 NaN），再做三點中位數去掉單格的跳動 */
  const grid = (samples, hz, gapMax) => {
    const S = samples.filter(Boolean).slice().sort((a, b) => a.t - b.t);
    if (S.length < 2) return { t0: 0, n: 0, h: [], x: [], v: [], bv: [] };
    const t0 = S[0].t, n = Math.floor((S[S.length - 1].t - t0) * hz) + 1, H = new Array(n).fill(NaN), X = new Array(n).fill(NaN), B = new Array(n).fill(NaN), TR = new Array(n).fill(NaN);
    let j = 0;
    for (let i = 0; i < n; i++) {
      const t = t0 + i / hz;
      while (j + 1 < S.length && S[j + 1].t <= t) j++;
      const a = S[j], b = S[Math.min(j + 1, S.length - 1)];
      if (b.t - a.t > gapMax) { if (Math.abs(a.t - t) < 0.5 / hz) { H[i] = a.h; X[i] = a.x; B[i] = a.bx; } else if (Math.abs(b.t - t) < 0.5 / hz) { H[i] = b.h; X[i] = b.x; B[i] = b.bx; } continue; }
      const f = b.t > a.t ? Math.min(1, Math.max(0, (t - a.t) / (b.t - a.t))) : 0;
      H[i] = a.h + (b.h - a.h) * f; X[i] = a.x + (b.x - a.x) * f; if (a.bx != null && b.bx != null) { B[i] = a.bx + (b.bx - a.bx) * f; TR[i] = a.tor + (b.tor - a.tor) * f; }
    }
    const med3 = A => A.map((v, i) => { const w = [A[i - 1], v, A[i + 1]].filter(z => z === z); if (v !== v || w.length < 2) return v; w.sort((p, q) => p - q); return w[Math.floor(w.length / 2)]; });
    const h = med3(H), x = med3(X), bb = med3(B), v = new Array(n).fill(NaN), bv = new Array(n).fill(NaN);
    for (let i = 0; i < n; i++) { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1); if (b > a && h[a] === h[a] && h[b] === h[b]) v[i] = Math.hypot(h[b] - h[a], x[b] - x[a]) * hz / (b - a); }
    /* 身體（肩臀中點）左右移動的速度：走路的時候雙手相對臀部可能是靜止的，要另外看身體有沒有在動 */
    for (let i = 0; i < n; i++) { const a = Math.max(0, i - 2), b = Math.min(n - 1, i + 2); if (b > a && bb[a] === bb[a] && bb[b] === bb[b] && TR[i] > 0) bv[i] = Math.abs(bb[b] - bb[a]) / TR[i] * hz / (b - a); }
    return { t0, n, h, x, v, bv };
  };

  /* 找出每一次完整的揮桿：站好不動 → 上桿到頂點 → 很快揮下來 → 收桿。
     回傳 { swings: [{ t0, t1, keys: { addr, take, top, hit, fin } }], rejected: [...] }，時間是影片裡的秒數 */
  const detect = (samples, dur, cfg) => {
    const C = Object.assign({}, CFG, cfg || {}), G = grid(samples, C.hz, C.gapMax), { h, v, n } = G, T = i => G.t0 + i / C.hz, out = [], rejected = [];
    if (n < C.hz) return { swings: out, rejected, grid: G };
    /* 1. 雙手舉高的區段（高於收桿門檻），區段中間如果有明顯的下降就切成兩段 */
    let runs = [], s = -1;
    for (let i = 0; i <= n; i++) { const hi = i < n && h[i] >= C.fin; if (hi && s < 0) s = i; if (!hi && s >= 0) { runs.push([s, i - 1]); s = -1; } }
    const split = ([a, b]) => { if (b - a < 2) return [[a, b]]; let best = -1, bd = 0;
      for (let i = a + 1; i < b; i++) { let L = -9, R = -9; for (let k = a; k < i; k++) L = Math.max(L, h[k]); for (let k = i + 1; k <= b; k++) R = Math.max(R, h[k]); const d = Math.min(L, R) - h[i]; if (d > bd) { bd = d; best = i; } }
      return bd >= C.dip ? split([a, best - 1]).concat(split([best + 1, b])) : [[a, b]]; };
    runs = runs.flatMap(split).filter(r => r[1] >= r[0]);
    const peak = ([a, b]) => { let m = a; for (let i = a; i <= b; i++) if (h[i] > h[m]) m = i; return m; };
    /* 2. 相鄰的兩段：前一段是頂點、後一段是收桿，中間要很快地降下去 */
    const usedA = new Set(), usedB = new Set();
    const pair = (A, B, soft) => { const pa = peak(A), pb = peak(B);
      /* 頂點夠高才算。短桿（劈起桿）上桿很快、很短，取樣常常只碰到頂點的邊，絕對高度差一點；改看「比站姿高出多少」：站姿的高度取頂點前 2 秒裡偏低的那一成多 */
      if (soft || h[pa] < C.top) { const w = []; for (let i = Math.max(0, A[0] - Math.round(2 * C.hz)); i < A[0]; i++) if (h[i] === h[i]) w.push(h[i]); w.sort((p, q) => p - q); const base = w.length >= 5 ? w[Math.floor(w.length * 0.2)] : NaN; if (!(h[pa] - base >= (soft ? C.riseSoft : C.riseMin))) return false; }
      let lo = A[1] + 1, gapNaN = false; for (let i = A[1] + 1; i < B[0]; i++) { if (h[i] !== h[i]) gapNaN = true; else if (h[lo] !== h[lo] || h[i] < h[lo]) lo = i; }
      if (B[0] - A[1] <= 1) lo = A[1] + 1 < B[0] ? A[1] + 1 : -1;
      const hitI = lo >= 0 && h[lo] === h[lo] ? lo : (A[1] + B[0]) / 2, low = lo >= 0 && h[lo] === h[lo] ? h[lo] : NaN;
      const why = x => rejected.push({ t: T(pa), why: x });
      if (!(gapNaN || low !== low || Math.min(h[pa], h[pb]) - low >= C.dip)) { why("沒有揮下來"); return false; }
      if ((hitI - pa) / C.hz > C.downMax) { why("下桿太慢"); return false; }
      /* 收桿：擊球後第一次到達收桿高度（接近後一段的最高點） */
      let fi = pb; for (let i = B[0]; i <= pb; i++) if (h[i] >= h[pb] - 0.08 || (i > B[0] && v[i] === v[i] && v[i] < C.stillV * 1.25)) { fi = i; break; }
      if ((fi - hitI) / C.hz > C.thruMax) { why("沒有收桿"); return false; }
      /* 3. 頂點之前要有站好不動的站姿；起桿＝站姿結束的那一刻 */
      const back = Math.max(0, A[0] - Math.round(C.backMax * C.hz)), need = Math.max(2, Math.round(C.stillMin * C.hz));
      let take = -1, cnt = 0;
      for (let i = A[0] - 1; i >= back; i--) { const still = h[i] === h[i] && h[i] <= C.low && v[i] === v[i] && v[i] < C.stillV && !(G.bv[i] > C.stillB); if (still) { cnt++; if (cnt >= need) { take = i + cnt - 1; break; } } else cnt = 0; }
      let loose = false;
      if (take < 0) { if (!C.relax) { why("沒有站姿"); return false; }
        /* 寬鬆模式（已經剪好的短片，開頭就在揮了）：起桿＝雙手開始往上的地方，沒有就從影片開頭算 */
        loose = true; take = A[0]; while (take > back && h[take - 1] === h[take - 1] && h[take - 1] < h[take]) take--; }
      /* 手離開站姿的位置才算起桿（站好之後常有一小段很慢的啟動） */
      while (take + 1 < A[0] && h[take + 1] === h[take + 1] && h[take + 1] <= C.low && v[take + 1] < C.stillV * 1.5) take++;
      /* 站姿往前延伸：容許小小的晃桿，最多留 preMax 秒 */
      let a0 = take, miss = 0; const lim = Math.max(0, take - Math.round(C.preMax * C.hz));
      for (let i = take - 1; i >= lim; i--) { const ok = h[i] === h[i] && h[i] <= C.low && v[i] < C.stillV * 1.6; if (ok) { a0 = i; miss = 0; } else if (++miss > C.hz * 0.5) break; }
      let prevEnd = 0; out.forEach(o => { if (o.keys.hit < T(pa) && o.t1 > prevEnd) prevEnd = o.t1; }); if (out.some(o => T(pa) >= o.keys.take - 0.01 && T(pa) <= o.keys.fin + 0.01)) return false;
      const tTake = T(take), tTop = T(pa), tHit = T(hitI), tFin = T(fi);
      /* 片段以擊球為準往前、往後各取固定的長度（擊球是抓得最準的時間點，每一桿長度也一樣）；上桿特別慢或收桿特別晚才往外多留 */
      let t0 = Math.min(tHit - C.preHit, tTake - C.pre); t0 = Math.max(0, prevEnd, t0);
      if (tTop - tTake < (soft ? 0.12 : 0.25) && !loose) { why("上桿太短"); return false; }
      if (tTake < prevEnd - 0.01) { why("和上一桿重疊"); return false; }
      let t1 = Math.max(tHit + C.postHit, tFin + C.post); if (dur) t1 = Math.min(t1, dur);
      usedA.add(A[0]); usedB.add(B[0]); out.push({ t0, t1, lim: Math.max(0, prevEnd), loose, soft: !!soft, keys: { addr: Math.max(t0, tTake - 0.3), take: Math.min(tTake, tTop), top: tTop, hit: tHit, fin: tFin } });
      return true; };
    for (let r = 0; r + 1 < runs.length; r++) if (pair(runs[r], runs[r + 1], false)) r++;
    /* 2b. 短桿（劈起桿）上桿又快又短，頂點常常到不了「雙手舉高」的門檻，上面那一輪配不到。補一輪：從每一個還沒用到的收桿往回找——收桿前最低的那一點是擊球，再往前 downMax 秒裡最高的那一點當頂點，只要比站姿高出 riseSoft 就算 */
    runs.forEach(B => { if (usedB.has(B[0]) || usedA.has(B[0])) return; let lo = -1; for (let i = Math.max(0, B[0] - C.hz); i < B[0]; i++) if (h[i] === h[i] && (lo < 0 || h[i] <= h[lo])) lo = i; if (lo < 1) return; let pa = -1; for (let i = Math.max(0, lo - Math.round(C.downMax * C.hz)); i < lo; i++) if (h[i] === h[i] && (pa < 0 || h[i] > h[pa])) pa = i; if (pa < 0 || h[pa] >= C.fin) return; pair([pa, pa], B, true); });
    /* 2c. 切球、小劈起桿（2026-12-08，issue #81）：雙手只上到腰或胸口，整個過程都到不了「雙手舉高」的門檻，上面兩輪一段都看不到。
       不看絕對高度，只看形狀：站好不動 → 手比站姿高出 riseChip（上桿）→ downChip 秒內掉回站姿附近（擊球）→ thruChip 秒內又升高 riseChip（送桿）。
       試揮和真的打分不出來，一樣會收（使用者可以刪） */
    if (C.chip !== false) { const hzr = C.hz, W2 = Math.round(2 * hzr), dn = Math.max(2, Math.round(C.downChip * hzr)), th = Math.max(2, Math.round(C.thruChip * hzr)), need = Math.max(2, Math.round(C.stillMin * hzr)), cw = (i, x) => rejected.push({ t: T(i), why: x }), inOld = ti => out.some(o => ti >= o.keys.take - 0.3 && ti <= o.keys.fin + 0.3);
      for (let pa = 2; pa < n - 3; pa++) { if (!(h[pa] === h[pa]) || !(h[pa] >= h[pa - 1] && h[pa] >= h[pa + 1]) || h[pa] >= C.top) continue;
        const w = []; for (let i = Math.max(0, pa - W2); i < pa; i++) if (h[i] === h[i]) w.push(h[i]); if (w.length < 5) continue; w.sort((p, q) => p - q); const base = w[Math.floor(w.length * 0.2)]; if (!(h[pa] - base >= C.riseChip)) continue;
        let hi = -1; for (let i = pa + 1; i <= Math.min(n - 1, pa + dn); i++) { if (h[i] !== h[i]) continue; if (hi >= 0 && h[pa] - h[hi] >= C.dipChip && h[i] > h[hi] + 0.12) break; if (h[i] > h[pa] + 0.02) { hi = -2; break; } if (hi < 0 || h[i] < h[hi]) hi = i; } if (hi < 0 || !(h[pa] - h[hi] >= Math.max(C.dipChip, 0.45 * (h[pa] - base)))) { cw(pa, "切：沒有掉回去 " + hi); continue; }
        let pb = -1; for (let i = hi + 1; i <= Math.min(n - 1, hi + th); i++) if (h[i] === h[i] && (pb < 0 || h[i] > h[pb])) pb = i; if (pb < 0 || !(h[pb] - h[hi] >= C.riseChip)) { cw(pa, "切：沒有送桿"); continue; }
        /* 晃桿也是小小地上去、下來、再上去，但是馬上又掉回來；真的打出去送桿會停一下 */
        { const q = Math.min(n - 1, pb + Math.round(C.holdChip * hzr)); if (!(h[q] === h[q]) || h[q] < h[hi] + 0.5 * (h[pb] - h[hi])) { cw(pa, "切：送桿沒有停住（晃桿）"); continue; } } let fi = pb; for (let i = hi + 1; i <= pb; i++) if (h[i] >= h[pb] - 0.08) { fi = i; break; }
        let take = -1, cnt = 0; const back = Math.max(0, pa - Math.round(C.backMax * hzr)); for (let i = pa - 1; i >= back; i--) { const still = h[i] === h[i] && Math.abs(h[i] - base) <= 0.12 && v[i] === v[i] && v[i] < C.stillV && !(G.bv[i] > C.stillB); if (still) { cnt++; if (cnt >= need) { take = i + cnt - 1; break; } } else cnt = 0; } if (take < 0) { cw(pa, "切：沒有站姿"); continue; }
        let top = pa; for (let i = take; i < hi; i++) if (h[i] > h[top]) top = i; if (top !== pa) { cw(pa, "切：不是最高點"); continue; }
        while (take + 1 < pa && h[take + 1] === h[take + 1] && Math.abs(h[take + 1] - base) <= 0.1 && v[take + 1] < C.stillV * 1.5) take++;
        const tTake = T(take), tTop = T(pa), tHit = T(hi), tFin = T(fi); if (tTop - tTake < 0.12 || inOld(tTop) || inOld(tHit)) { cw(pa, "切：太短或重疊"); continue; }
        let prevEnd = 0; out.forEach(o => { if (o.keys.hit < tTop && o.t1 > prevEnd) prevEnd = o.t1; }); if (tTake < prevEnd - 0.01 && out.some(o => o.keys.hit < tTop && o.keys.fin + 0.3 > tTake)) continue;
        let t0 = Math.max(0, Math.min(tHit - C.preHit, tTake - C.pre)), t1 = Math.max(tHit + C.postHit, tFin + C.post); if (dur) t1 = Math.min(t1, dur);
        out.push({ t0, t1, lim: 0, loose: false, soft: true, chip: true, keys: { addr: Math.max(t0, tTake - 0.3), take: Math.min(tTake, tTop), top: tTop, hit: tHit, fin: tFin } }); pa = fi; } }
    out.sort((p, q) => p.t0 - q.t0);
    for (let i = 0; i + 1 < out.length; i++) if (out[i].t1 > out[i + 1].t0) out[i].t1 = Math.max(out[i].keys.fin + 0.2, out[i + 1].t0);
    return { swings: out, rejected, grid: G };
  };
  /* 取景檢查：距離夠不夠、有沒有切到。回傳 { ok, msg, top, bot, size }（比例都是相對畫面高度） */
  const framing = samples => {
    const S = samples.filter(Boolean); if (S.length < 10) return null;
    const q = (A, f) => { const B = A.filter(v => v === v).sort((a, b) => a - b); return B.length ? B[Math.min(B.length - 1, Math.floor(B.length * f))] : NaN; };
    const top = (S.map(z => z.yt).filter(v => v === v).sort((a, b) => a - b)[1]), bot = q(S.map(z => z.yb), 0.98), size = q(S.map(z => z.yb - z.ny), 0.5), xl = q(S.map(z => z.cx), 0.05), xr = q(S.map(z => z.cx), 0.95), feet = S.filter(z => z.yb === z.yb).length / S.length;
    const r = { top, bot, size, ok: false, msg: "" };
    if (top < 0.07) r.msg = "雙手舉高時貼到畫面上緣：手機再退後一點";
    else if (feet < 0.5 || bot > 0.985) r.msg = "腳沒有入鏡：手機再退後一點，或鏡頭往下";
    else if (xl < 0.12 || xr > 0.88) r.msg = "人太靠近畫面左右邊緣：站到畫面中間";
    else if (size < 0.3) r.msg = "人太小：手機可以再近一點";
    else { r.ok = true; r.msg = "取景可以"; }
    return r; };
  /* 一格骨架裡分析要用的關節（畫面比例座標），和由它算出的角度 */
  const JN = { nose: 0, ls: 11, rs: 12, le: 13, re: 14, lw: 15, rw: 16, lh: 23, rh: 24, lk: 25, rk: 26, la: 27, ra: 28 };
  const joints = lm => { const o = {}; for (const k in JN) { const p = lm[JN[k]]; o[k] = [Math.round(p.x * 1e4) / 1e4, Math.round(p.y * 1e4) / 1e4, Math.round((p.visibility == null ? 1 : p.visibility) * 100) / 100]; } return o; };
  const ang2 = (a, b, c) => { const v1 = [a[0] - b[0], a[1] - b[1]], v2 = [c[0] - b[0], c[1] - b[1]], d = (v1[0] * v2[0] + v1[1] * v2[1]) / ((Math.hypot(...v1) * Math.hypot(...v2)) || 1e-6); return Math.acos(Math.max(-1, Math.min(1, d))) * 180 / Math.PI; };
  const measure = (j, asp) => { const P = k => [j[k][0] * asp, j[k][1]], mid = (a, b) => [(P(a)[0] + P(b)[0]) / 2, (P(a)[1] + P(b)[1]) / 2], S = mid("ls", "rs"), H = mid("lh", "rh"), tor = Math.hypot(S[0] - H[0], S[1] - H[1]) || 1e-6;
    const ang = (a, b, c) => { const v1 = [a[0] - b[0], a[1] - b[1]], v2 = [c[0] - b[0], c[1] - b[1]], d = (v1[0] * v2[0] + v1[1] * v2[1]) / ((Math.hypot(...v1) * Math.hypot(...v2)) || 1e-6); return Math.acos(Math.max(-1, Math.min(1, d))) * 180 / Math.PI; };
    const side = j.lk[2] + j.la[2] >= j.rk[2] + j.ra[2] ? "l" : "r", W = mid("lw", "rw");
    return { spine: Math.atan2(Math.abs(S[0] - H[0]), H[1] - S[1]) * 180 / Math.PI, knee: 180 - ang(P(side + "h"), P(side + "k"), P(side + "a")), tor, S, H, N: P("nose"), W, shW: Math.abs(P("ls")[0] - P("rs")[0]) / tor }; };
  /* 一桿的數字：節奏、站姿前傾、膝蓋、頂點雙手高度、頭的移動、擊球時起身多少。從正後方或正面拍，數字才有意義 */
  /* 關節要「看得到」才量：信心夠（visibility）而且沒有貼到畫面邊緣。看不清楚就不量、不下結論，避免誤判（使用者 2026-12-08） */
  const seen = (j, names) => names.every(n => j[n] && (j[n][2] == null || j[n][2] >= CFG.visMin) && j[n][0] > 0.015 && j[n][0] < 0.985 && j[n][1] > 0.005 && j[n][1] < 0.995);
  const analyze = (S, asp) => { const K = S.keys, P = S.pose; if (!K) return null; const r = { back: K.top - K.take, down: K.hit - K.top }, miss = []; r.tempo = r.down > 0.03 ? r.back / r.down : null;
    if (P && P.addr) { const a = measure(P.addr, asp), bodyA = seen(P.addr, ["ls", "rs", "lh", "rh"]); r.shW = a.shW; if (bodyA) { r.spine = a.spine; if (seen(P.addr, ["lk", "rk", "la", "ra"])) r.knee = a.knee; } else miss.push("站姿");
      if (P.top) { const t = measure(P.top, asp), arms = seen(P.top, ["ls", "rs", "le", "re", "lw", "rw"]); if (seen(P.top, ["ls", "rs", "lw", "rw"])) { r.topHands = (t.S[1] - t.W[1]) / a.tor; r.topHead = (t.N[1] - t.W[1]) / a.tor; } else miss.push("頂點的手"); if (seen(P.top, ["nose"]) && seen(P.addr, ["nose"])) r.headTop = Math.hypot(t.N[0] - a.N[0], t.N[1] - a.N[1]) / a.tor;
        if (arms) { const bend = d => 180 - ang2([P.top[d + "s"][0] * asp, P.top[d + "s"][1]], [P.top[d + "e"][0] * asp, P.top[d + "e"][1]], [P.top[d + "w"][0] * asp, P.top[d + "w"][1]]), bl = bend("l"), br = bend("r"); r.trailSide = br >= bl ? "r" : "l"; r.trailElbow = Math.max(bl, br); r.leadArm = Math.min(bl, br); } else miss.push("頂點的手肘"); }
      if (P.fin) { if (seen(P.fin, ["nose", "lw", "rw"])) { const f = measure(P.fin, asp); r.finHands = (f.N[1] - f.W[1]) / a.tor; } else miss.push("收桿的手"); }
      if (P.hit) { const i = measure(P.hit, asp); if (bodyA && seen(P.hit, ["ls", "rs", "lh", "rh"])) { r.rise = a.spine - i.spine; r.hipUp = (a.H[1] - i.H[1]) / a.tor; } else if (bodyA) miss.push("擊球"); if (seen(P.hit, ["nose"]) && seen(P.addr, ["nose"])) r.headHit = Math.hypot(i.N[0] - a.N[0], i.N[1] - a.N[1]) / a.tor; } }
    if (miss.length) r.miss = miss; return r; };
  /* 白話的建議。只有「有出處的範圍」才講好壞（站姿前傾、擊球時起身、上桿過不過肩），其他只講和自己平常、和右邊那一桿差多少。門檻與出處在 docs/2026-12/2026-12-08_揮桿建議.md */
  const ADV = Object.assign({ spineLo: 25, spineHi: 50, ref: [35, 45], rise: 10, face: 0.45, minN: 3, elbow: [55, 85], elbowHi: 100, elbowMax: 130, fin: 0.3, sdMax: { spine: 8, trailElbow: 18, finHands: 0.18 } }, CFG.adv || {});
  const DIFF = [["spine", 4, "站姿", "°", "多彎", "較直", 0], ["knee", 6, "膝蓋", "°", "多彎", "較直", 0], ["topHands", 0.1, "頂點雙手", " 身", "較高", "較低", 2], ["rise", 5, "擊球時上身", "°", "多挺起", "少挺起", 0], ["headHit", 0.06, "頭的移動", " 身", "較大", "較小", 2], ["trailElbow", 12, "頂點後手肘", "°", "折得較多", "較直", 0], ["finHands", 0.1, "收桿雙手", " 身", "較高", "較低", 2]];
  const diffs = (m, o, sd) => { const out = []; DIFF.forEach(([k, min, name, unit, up, dn, dp]) => { if (m[k] == null || m[k] !== m[k] || o[k] == null || o[k] !== o[k]) return; const d = m[k] - o[k]; if (Math.abs(d) < Math.max(min, sd && sd[k] ? 2 * sd[k].sd : 0)) return; out.push(`${name}${d > 0 ? up : dn} ${Math.abs(d).toFixed(dp)}${unit}`); }); return out; };
  const advise = (m, st, bm, bname, ref) => { const items = [], R = v => Math.round(v), face = m.shW != null && m.shW > ADV.face, sgn = v => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(2); st = st || {}; const r0 = ADV.ref[0], r1 = ADV.ref[1];
    const wild = k => st[k] && st[k].n >= ADV.minN && st[k].sd > ADV.sdMax[k], skip = (k, key, name) => items.push({ lv: "info", key, t: `${name}量不準，不判斷`, d: `這段 ${st[k].n} 桿量到 ${k === "finHands" ? st[k].min.toFixed(2) + "–" + st[k].max.toFixed(2) + " 身" : R(st[k].min) + "–" + R(st[k].max) + "°"}，差太多（人太小、被擋住或拍的角度的關係）`, say: `${name}每一桿量到的差太多，這段影片量不準，不判斷` });
    if (m.miss && m.miss.length) items.push({ lv: "info", key: "addr", t: "有些地方看不清楚，沒有量", d: `${m.miss.join("、")}（太小、出鏡或被擋住）`, say: "這一桿有些關節看不清楚，那幾項沒有量" });
    if (face) items.push({ lv: "info", key: "addr", t: "正面拍的影片", d: "前傾和起身要從正後方拍才看得出來，這裡不判斷", say: "這段是從正面拍的，前傾和起身要從正後方拍才看得出來" });
    else if (m.spine != null && wild("spine")) skip("spine", "addr", "站姿前傾");
    else if (m.spine != null) { const s = st.spine, all = s && s.n >= ADV.minN ? `；這段 ${s.n} 桿是 ${R(s.min)}–${R(s.max)}°` : "", ref = `一般選手 ${r0}–${r1}°`, sp = R(m.spine), sayAll = s && s.n >= ADV.minN ? `這段影片的 ${s.n} 桿都在 ${R(s.min)} 到 ${R(s.max)} 度之間，` : "";
      if (m.spine < ADV.spineLo) items.push({ lv: "warn", key: "addr", t: "站姿偏直", d: `你的前傾 ${sp}°，${ref}${all}`, cue: "從髖關節往前折、臀部往後坐，背保持直", tip: `前傾 ${sp}°・偏直（${ref}）`, say: `站姿偏直。你的前傾是 ${sp} 度，一般選手大約 ${r0} 到 ${r1} 度。${sayAll}建議從髖關節往前折，臀部往後坐，背保持直` });
      else if (m.spine > ADV.spineHi) items.push({ lv: "warn", key: "addr", t: "站姿偏彎", d: `你的前傾 ${sp}°，${ref}${all}`, cue: "胸口抬起來一點，重心放在腳掌中間", tip: `前傾 ${sp}°・偏彎（${ref}）`, say: `站姿偏彎。你的前傾是 ${sp} 度，一般選手大約 ${r0} 到 ${r1} 度。${sayAll}建議胸口抬起來一點，重心放在腳掌中間` });
      else { const low = m.spine < r0; items.push({ lv: "ok", key: "addr", t: low ? `站姿略直（${sp}°）` : `站姿前傾 ${sp}°`, d: ref + all, tip: `前傾 ${sp}°（${ref}）`, say: low ? `站姿前傾 ${sp} 度，比一般選手的 ${r0} 到 ${r1} 度直一點，還在可以的範圍` : `站姿前傾 ${sp} 度，在一般選手的範圍裡` }); } }
    if (m.topHands != null) { if (m.topHands < 0) items.push({ lv: "warn", key: "top", t: "上桿偏短", d: `頂點時雙手沒有過肩（${sgn(m.topHands)} 身）；完整的揮桿雙手會高過肩膀`, cue: "肩膀再多轉一點，把雙手帶過肩膀", tip: `雙手比肩低 ${Math.abs(m.topHands).toFixed(2)} 身`, say: "上桿偏短。頂點的時候雙手沒有高過肩膀，完整的揮桿雙手會高過肩膀。建議肩膀再多轉一點，把雙手帶過肩膀" }); else items.push({ lv: "ok", key: "top", t: "上桿雙手過肩", d: `頂點時高過肩膀 ${m.topHands.toFixed(2)} 身`, tip: `雙手高過肩 ${m.topHands.toFixed(2)} 身`, say: "上桿頂點雙手有高過肩膀" }); }
    if (!face && m.trailElbow != null && wild("trailElbow")) skip("trailElbow", "top", "頂點後手肘");
    /* 量到的角度不合理就不說（使用者 2026-12-09 14:58：不合理、或畫面的資訊不足以判斷，就不要說明）：超過業餘常見的上限（elbowMax 130°）多半是拍攝角度造成的——
       從斜前方拍，後手臂朝著鏡頭，畫面上看起來被壓短、像折得很彎（第 5 桿 143°、這段平均 140° 就是這樣）。這一桿或這段平均超過就整條不寫 */
    else if (!face && m.trailElbow != null && (m.trailElbow > ADV.elbowMax || (st.trailElbow && st.trailElbow.n >= ADV.minN && st.trailElbow.mean > ADV.elbowMax))) {}
    else if (!face && m.trailElbow != null) { const se = st.trailElbow, many = se && se.n >= ADV.minN, e = R(m.trailElbow), ev = many ? se.mean : m.trailElbow, ref = `職業選手 ${ADV.elbow[0]}–${ADV.elbow[1]}°，業餘常見 95–125°`, all = many ? `；這段 ${se.n} 桿平均 ${R(se.mean)}°（${R(se.min)}–${R(se.max)}°）` : ""; if (ev > ADV.elbowHi) items.push({ lv: "warn", key: "top", t: "頂點後手肘折太多", d: `你的後手肘彎了 ${e}°，${ref}${all}`, cue: "上桿時雙手離胸口遠一點，後手肘撐開到接近直角", tip: `後手肘彎 ${e}°・折太多（職業 ${ADV.elbow[0]}–${ADV.elbow[1]}°）`, say: `上桿頂點的後手肘折太多。你${many ? "這段影片平均" : ""}彎了 ${R(ev)} 度，職業選手大約 ${ADV.elbow[0]} 到 ${ADV.elbow[1]} 度，手肘折太多，前手臂就會跟著彎、上桿變窄。建議上桿時雙手離胸口遠一點，後手肘撐開到接近直角` }); else if (ev > ADV.elbow[1]) items.push({ lv: "info", key: "top", t: `頂點後手肘折得偏多（${R(ev)}°）`, d: ref + all, say: `上桿頂點後手肘${many ? "平均" : ""}彎了 ${R(ev)} 度，比職業選手的 ${ADV.elbow[0]} 到 ${ADV.elbow[1]} 度多一點，可以試著把後手肘撐開一些` }); else items.push({ lv: "ok", key: "top", t: `頂點後手肘彎 ${e}°`, d: ref + all, say: `上桿頂點後手肘彎 ${e} 度，沒有折太多` }); }
    if (!face && m.finHands != null && wild("finHands")) skip("finHands", "fin", "收桿雙手的高度");
    else if (!face && m.finHands != null) { const sf = st.finHands, manyF = sf && sf.n >= ADV.minN, fv = manyF ? sf.mean : m.finHands, allF = manyF ? `；這段 ${sf.n} 桿平均 ${sf.mean.toFixed(2)} 身` : ""; if (fv > ADV.fin) items.push({ lv: "warn", key: "fin", t: "收桿雙手太高", d: `雙手高過鼻子 ${m.finHands.toFixed(2)} 身${allF}，到頭頂上面了；一般收在靠目標那一側的耳朵旁、肩膀上方`, cue: "收桿時讓手臂彎起來，把雙手收到耳朵旁邊", tip: `雙手高過鼻子 ${m.finHands.toFixed(2)} 身・太高（一般收在耳朵旁）`, say: "收桿的時候雙手太高，舉到頭頂上面了。一般是收在靠目標那一側的耳朵旁邊、肩膀上方。建議收桿時讓手臂彎起來，把雙手收到耳朵旁邊" }); else items.push({ lv: "ok", key: "fin", t: "收桿雙手的高度可以", d: m.finHands >= 0 ? `比鼻子高 ${m.finHands.toFixed(2)} 身` : `比鼻子低 ${Math.abs(m.finHands).toFixed(2)} 身`, tip: "收桿雙手在頭的旁邊", say: "收桿雙手的高度可以" }); }
    if (!face && m.rise != null) { if (m.rise >= ADV.rise) items.push({ lv: "warn", key: "hit", t: "擊球時起身", d: `上身比站姿挺起 ${R(m.rise)}°；職業選手到擊球幾乎維持站姿的前傾`, cue: "下桿時臀部留在後面，維持站姿的前傾到擊球", tip: `比站姿挺起 ${R(m.rise)}°`, say: `擊球時起身了。上身比站姿挺起 ${R(m.rise)} 度，職業選手到擊球幾乎維持站姿的前傾。建議下桿時臀部留在後面` }); else items.push({ lv: "ok", key: "hit", t: "擊球時前傾有維持", d: `和站姿差 ${R(Math.abs(m.rise))}°`, tip: `前傾和站姿差 ${R(Math.abs(m.rise))}°`, say: "擊球時前傾有維持住" }); }
    items.sort((a, b) => (a.lv === "warn" ? 0 : 1) - (b.lv === "warn" ? 0 : 1));
    const mean = {}; let n = 0; for (const k in st) { mean[k] = st[k].mean; n = Math.max(n, st[k].n); }
    /* 切球、短桿：手本來就不會過肩、收桿也不高，頂點和收桿的結論不適用，只留站姿和擊球的 */
    if (m.chip) { for (let i = items.length - 1; i >= 0; i--) if (items[i].key === "top" || items[i].key === "fin") items.splice(i, 1); items.push({ lv: "info", key: "", t: "這一桿是切球／短桿", d: "雙手只上到腰或胸口；只看站姿和擊球，頂點、收桿的建議不適用" }); }
    return { items, own: n >= ADV.minN + 1 ? diffs(m, mean, st) : [], cmp: bm ? diffs(m, bm, null) : null, bname, ref: ref && ref.m ? diffs(m, ref.m, null) : null, rname: ref ? ref.name : "" }; };
  const adviceText = a => { const w = a.items.filter(x => x.lv === "warn"), o = a.items.filter(x => x.lv !== "warn"), out = []; if (w.length) out.push(w.length > 1 ? `有 ${w.length} 個地方要注意` : "有一個地方要注意"); else out.push("沒有明顯的問題"); w.forEach(x => out.push(x.say)); o.forEach(x => out.push(x.say)); if (a.ref) out.push(a.ref.length ? `和你設定的參考比，${a.ref.join("，")}` : "和你設定的參考比，沒有明顯的差別"); if (a.cmp) out.push(a.cmp.length ? `和右邊那一桿比，${a.cmp.join("，")}` : "和右邊那一桿比，沒有明顯的差別"); if (a.own.length) out.push(`這一桿和平常不一樣，${a.own.join("，")}`); return out.join("。") + "。"; };
  /* 兩桿對時間：照階段（開頭→起桿→頂點→擊球→收桿→結尾）一段一段對 */
  const knots = S => (S.keys ? [S.t0, Math.max(S.t0, S.keys.take), S.keys.top, S.keys.hit, S.keys.fin, S.t1] : [S.t0, S.t1]);
  const mapT = (A, B, t) => { const a = knots(A), b = knots(B); if (a.length !== b.length) return B.t0 + (B.t1 - B.t0) * Math.max(0, Math.min(1, (t - A.t0) / Math.max(0.01, A.t1 - A.t0)));
    for (let i = 0; i + 1 < a.length; i++) if (t <= a[i + 1] || i + 2 === a.length) { const f = a[i + 1] > a[i] ? Math.max(0, Math.min(1, (t - a[i]) / (a[i + 1] - a[i]))) : 0; return b[i] + (b[i + 1] - b[i]) * f; } return B.t1; };
  const phaseRate = (A, B, t) => { const a = knots(A), b = knots(B); if (a.length !== b.length) return (B.t1 - B.t0) / Math.max(0.01, A.t1 - A.t0); for (let i = 0; i + 1 < a.length; i++) if (t < a[i + 1] || i + 2 === a.length) return (b[i + 1] - b[i]) / Math.max(0.01, a[i + 1] - a[i]); return 1; };
  /* 這一桿裡人的範圍（比例座標），用來把人放成一樣大。上面多留兩成：骨架只到手腕，手和握把還在更上面 */
  /* 人的範圍只看揮桿那一段（站姿前 0.2 秒到收桿後 0.8 秒）。片段現在留到擊球後 3.5 秒，後面常常是伸手勾下一顆球、走動，算進去範圍會被撐得很寬：
     放大變小，而且找球時把球飛過的地方也當成「人」排除掉（使用者 2026-12-08 22:07：切球 4 桿只有 1 桿畫出軌跡）。tight＝找球用，只看到收桿後 0.4 秒。左右留的邊不能縮：試過只留一點，室內沒有球的影片 6 桿有 5 桿把球桿當成球 */
  const bbox = (samples, S, tight) => { const ta = S.keys ? S.keys.addr - 0.2 : S.t0, tb = S.keys ? S.keys.fin + (tight ? 0.4 : 0.8) : S.t1, Z = samples.filter(z => z && z.t >= ta && z.t <= tb); if (Z.length < 3) return null; const mn = (k, d) => Math.min(...Z.map(z => (z[k] === z[k] ? z[k] : d))), mx = (k, d) => Math.max(...Z.map(z => (z[k] === z[k] ? z[k] : d)));
    const y0 = mn("yt", 1), y1 = mx("yb", 0), x0 = mn("xl", 1), x1 = mx("xr", 0), hh = y1 - y0, mxx = Math.max(0.06, (x1 - x0) * 0.35); return [Math.max(0, x0 - mxx), Math.min(1, x1 + mxx), Math.max(0, y0 - hh * 0.2), Math.min(1, y1 + hh * 0.08)]; };
  /* 人的範圍只看關節，球和桿頭在外面（一號木的球離手最遠）：站姿時雙手在髖部的哪一邊，球就在那一邊，往那邊多留 0.42 個身高。正面拍（雙手在兩髖中間）不用留 */
  const reach = (box, j, asp) => { if (!box || !j || !j.lw || !j.rw || !j.lh || !j.rh || !(asp > 0)) return box; const wx = (j.lw[0] + j.rw[0]) / 2, hx = (j.lh[0] + j.rh[0]) / 2, u = (box[3] - box[2]) / asp, d = wx - hx; if (Math.abs(d) < 0.04 * u) return box; const b = box.slice(); if (d > 0) b[1] = Math.min(1, Math.max(b[1], wx + 0.42 * u)); else b[0] = Math.max(0, Math.min(b[0], wx - 0.42 * u)); return b; };
  /* ---- 球的軌跡（2026-12-08）：擊球後每一格和前後兩格比，留下「只有這一格特別亮或特別暗」的小點；人的範圍裡不找（球桿、手）；
     從擊球附近開始，把一格接一格、方向一致、越來越慢、往上飛的點串起來，最長的那一串就是球。抓不到就回傳 null，不畫 ---- */
  /* 球的軌跡：frames＝灰階畫格（Uint8Array，每格 W×H），ts＝每格的時間，hit＝擊球時間，box＝人的範圍 [x0,x1,y0,y1]（0–1） */
  /* ---- 球飛行的物理模型（2026-12-10，參考另一個模型的建議）：相機在人後面、離地 camH 公尺、焦距 focal×畫面高；地平線用人的大小估；
     球從起點（地上）以 速度 v、仰角 θ、左右 φ 飛出去，受重力、空氣阻力（kD）和上升力（kL，倒旋）；投影回畫面後和量到的點比，找最合的 v、θ、φ 和擊球時間。
     先驗：球速越快仰角越低（一號木約 12°、劈起桿約 35°）；左右偏 0±5°。配不好、數字不合理就不畫。側旋看不出來，一律畫直球 ---- */
  const flightSim = (v, th, ph, kD, kL, tMax, dt) => { const out = []; let X = 0, Y = 0, Z = 0, vx = v * Math.cos(th) * Math.sin(ph), vy = v * Math.sin(th), vz = v * Math.cos(th) * Math.cos(ph), t = 0; out.push([0, 0, 0, 0]);
    while (t < tMax) { const sp = Math.hypot(vx, vy, vz) || 1, dy = vy / sp; let lx = -dy * vx / sp, ly = 1 - dy * dy, lz = -dy * vz / sp; const ln = Math.hypot(lx, ly, lz) || 1; lx /= ln; ly /= ln; lz /= ln;
      vx += (-kD * sp * vx + kL * sp * sp * lx) * dt; vy += (-9.81 - kD * sp * vy + kL * sp * sp * ly) * dt; vz += (-kD * sp * vz + kL * sp * sp * lz) * dt; X += vx * dt; Y += vy * dt; Z += vz * dt; t += dt; out.push([t, X, Y, Z]); if (Y < 0 && t > 0.1) break; } return out; };
  /* 配法（2026-12-10 實測：從後面拍時看得到的只有剛出去的兩三格，畫面上幾乎是一條直線、看不出減速，速度和仰角分不開）：
     1. 用起點和頭 0.15 秒的點配出「畫面上出去的方向」和「每秒走幾像素」；點離這條線太遠就不畫。
     2. 這條線往前延伸會到達球飛行方向的消失點；仰角 θ 決定消失點在線上的哪裡，θ 再決定 φ（左右）和球速 v。
     3. 在 6–45° 裡找「球速和仰角最符合一般擊球」的那一個（球速越快仰角越低：θ ≈ 12° + 0.55×(62 − v)）。
     4. 用這組 v、θ、φ 算整段飛行（重力＋阻力＋上升力），投影回畫面畫出來。 */
  const flightFit = (obs, W, H, box, st, hit, fdt, C) => { if (!obs || obs.length < 2 || !box) return null; const f = (C.focal || 0.79) * H, cx = W / 2, camH = C.camH || 1, kD = C.kD || 0.0045, kL = C.kL || 0.004, D = Math.PI / 180;
    const feet = (box[3] - 0.04 * (box[3] - box[2])) * H, hor = feet - (box[3] - box[2]) * H / 1.25 * camH / 1.75, y0 = st.y; if (!(y0 > hor + 0.03 * H)) return { bad: "地平線估不出來" };
    const Z0 = f * camH / (y0 - hor), X0 = (st.x - cx) * Z0 / f, prj = (X, Y, Z) => [cx + f * (X0 + X) / (Z0 + Z), hor - f * (Y - camH) / (Z0 + Z)], p0 = { x: st.x, y: y0 };
    const tF = Math.min(...obs.map(o => o.t)), E = obs.filter(o => o.t <= tF + 0.17); /* 用量到的頭 0.17 秒，不看擊球時間（擊球時間差一兩格） */ if (E.length < 2) return { bad: "出去的點太少" };
    let sx = 0, sy = 0, sw = 0; E.forEach(o => { const w = Math.hypot(o.x - p0.x, o.y - p0.y); sx += (o.x - p0.x) * w; sy += (o.y - p0.y) * w; sw += w * w; }); const ln = Math.hypot(sx, sy) || 1, ux = sx / ln, uy = sy / ln; if (uy > -0.2) return { bad: "不是往上飛" };
    const lat = Math.sqrt(E.reduce((a, o) => a + ((o.x - p0.x) * uy - (o.y - p0.y) * ux) ** 2, 0) / E.length); if (lat > (C.flLat || 0.015) * H) return { bad: "出去的點不在一條線上 " + (lat / H).toFixed(3) };
    const dist = E.map(o => ({ d: (o.x - p0.x) * ux + (o.y - p0.y) * uy, t: o.t - hit }));
    let spd = 0; { const D2 = dist.slice().sort((p, q) => p.t - q.t); if (D2.length >= 2) { const a0 = D2[0], a1 = D2[D2.length - 1]; spd = (a1.d - a0.d) / Math.max(1e-3, a1.t - a0.t); } else spd = D2[0].d / Math.max(fdt, D2[0].t); } if (!(spd > 0)) return { bad: "算不出速度" };
    const thOf = lam => { const vx = p0.x + lam * ux, vy = p0.y + lam * uy, dx = (vx - cx) / f; return [Math.atan2((hor - vy) / f, Math.hypot(1, dx)), Math.atan(dx), vx, vy]; };
    /* 只有兩三格時速度和仰角分不開（2026-12-10 實測：照「球速越快仰角越低」去配，配到 12 m/s、39° 這種不合理的組合，因為相機距離估不準）。
       所以仰角、球速用一般長桿的值（flTh 14°、flV 45 m/s，可用 swing_cfg.ball 改），只用量到的方向決定左右 φ；畫出來的形狀照真的球飛行算 */
    /* 點多（6 點以上，看得到往上彎）時才在 10–46° 裡挑最貼近量到的點的仰角；球速照「仰角越高球速越低」給。挑完再量一次：量到的每一點離畫出來的線都要在 dist 以內，不然不畫 */
    const lamOf = thD => { let lo = 1, hi = 1e5; for (let it = 0; it < 60; it++) { const m = Math.sqrt(lo * hi); if (thOf(m)[0] < thD * D) lo = m; else hi = m; } const tp = thOf(Math.sqrt(lo * hi)); return Math.abs(tp[0] / D - thD) > 0.5 ? null : tp; };
    /* 長桿的球速用固定的一般值 flV 45 m/s（不用使用者自己的距離，換人用才不會錯；使用者 2026-12-10 21:35）。實測球速 45→65 m/s 畫出來的線最多只差畫面高 3.5%（最高點高一點、落點幾乎不動），所以不必估 */
    const vOf = thD => Math.max(20, Math.min(70, 62 - (thD - 12) / 0.55)), curveOf = (thD, ph, v) => { const tr = flightSim(v, thD * D, ph * D, kD, kL, 12, 0.02); return tr.map(r => prj(r[1], Math.max(0, r[2]), r[3])); };
    const gap = (cv, o) => { let m = 1e9; for (let a = 1; a < cv.length; a++) { const A = cv[a - 1], Bq = cv[a], vx = Bq[0] - A[0], vy = Bq[1] - A[1], L2 = vx * vx + vy * vy || 1, u = Math.max(0, Math.min(1, ((o.x - A[0]) * vx + (o.y - A[1]) * vy) / L2)); m = Math.min(m, Math.hypot(A[0] + u * vx - o.x, A[1] + u * vy - o.y)); } return m; };
    let B = null; for (const thD of (obs.length >= 6 ? [10, 14, 18, 22, 26, 30, 34, 38, 42, 46] : [C.flTh || 14])) { const tp = lamOf(thD); if (!tp) continue; const ph = tp[1] / D, v = obs.length >= 6 ? vOf(thD) : (C.flV || 45), cv = curveOf(thD, ph, v), g = Math.max(...obs.map(o => gap(cv, o))); if (!B || g < B.g) B = { th: thD, ph, v, g }; }
    if (!B) return { bad: "這個方向到不了一般的仰角" }; const info = { v: +B.v.toFixed(0), th: B.th, ph: +B.ph.toFixed(1), lat: +(lat / H).toFixed(4), gap: +(B.g / H).toFixed(4), n: obs.length, spd: Math.round(spd) };
    if (B.g > (C.flGap || 0.025) * H) return { bad: "量到的點離算出來的線太遠 " + JSON.stringify(info) };
    if (B.v < 12 || B.v > 85) return { bad: "球速不合理 " + JSON.stringify(info) }; if (Math.abs(B.ph) > 40) return { bad: "方向不合理 " + JSON.stringify(info) };
    const full = flightSim(B.v, B.th * D, B.ph * D, kD, kL, 12, 0.01), last = full[full.length - 1], tEnd = last[0], tLast = Math.max(...obs.map(o => o.t)); info.carry = Math.round(Math.hypot(last[1], last[3]));
    const at = tau => { const kk = tau / 0.01, a = Math.min(full.length - 2, Math.floor(kk)), u = Math.min(1, kk - a), p = full[a], q = full[a + 1]; return [p[1] + (q[1] - p[1]) * u, p[2] + (q[2] - p[2]) * u, p[3] + (q[3] - p[3]) * u]; };
    { const L = prj(last[1], 0, last[3]); if (L[0] < -0.5 * W || L[0] > 1.5 * W) return { bad: "落點離畫面太遠 " + JSON.stringify(info) }; }
    const pts = []; for (let tau = 0; tau <= tEnd + 1e-6; tau += fdt) { const P = at(Math.min(tau, tEnd)), q = prj(P[0], Math.max(0, P[1]), P[2]); pts.push({ t: hit + tau, x: q[0] / W, y: q[1] / H, e: hit + tau > tLast ? 1 : 0 }); }
    return { pts, gnd: { hor: hor / H, y0: y0 / H }, info }; };
  const ballTrack = (frames, W, H, ts, hit, box, o) => { if (!frames || frames.length < 6) return null; if (box && (box[1] - box[0]) * (box[3] - box[2]) > 0.6) return null;
    const C = Object.assign({ thr: 22, maxA: 0.00022, maxD: 0.05, minN: 5, minLen: 0.12, straight: 0.92, gap: 3, gap2: 3, maxC: 300, late: 0.45, ms: 6000, up: 0.25, rise: 0.07, turn: 7, qEl: 20, qCurv: 0.14, qFit: 0.008, qCy: 0.3, qAway: 0.0025, awayN: 10, awaySlow: 2.5, streakA: 4, streakD: 2.5, streakW: 8, decay: 0.85, tolK: 0.35, camH: 1.0, landK: 0.2, apexMax: 2.5, landMax: 8 }, o || {}), n = frames.length, N = W * H, cands = [];
    const maxA = Math.max(12, C.maxA * N), maxD = C.maxD * W, lab = new Uint8Array(N), st = new Int32Array(N);
    /* 球飛遠之後在畫面上動得很慢，前後各差一格幾乎重疊、比不出來，線就斷在半路（使用者 2026-12-08：追久一點）。擊球 0.25 秒之後再多比一次「前後各差三格」的 */
  for (let i = 0; i < n; i++) { cands.push([]); for (const gp of (ts[i] > hit + 0.25 ? [1, C.gap2] : [1])) { if (i < gp || i > n - 1 - gp) continue; const a = frames[i - gp], b = frames[i], c = frames[i + gp]; lab.fill(0);
      for (let p = 0; p < N; p++) { const v = b[p], d1 = v - a[p], d2 = v - c[p]; if ((d1 >= C.thr && d2 >= C.thr) || (d1 <= -C.thr && d2 <= -C.thr)) lab[p] = 1; }
      for (let p = 0; p < N; p++) { if (lab[p] !== 1) continue; let sp = 0, cnt = 0, sx = 0, sy = 0, x0 = W, x1 = 0, y0 = H, y1 = 0; st[sp++] = p; lab[p] = 2;
        while (sp) { const q = st[--sp], x = q % W, y = (q - x) / W; cnt++; sx += x; sy += y; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
          for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue; const r = yy * W + xx; if (lab[r] === 1) { lab[r] = 2; st[sp++] = r; } } }
        /* 速度快的球（一號木、鐵木桿；使用者 2026-12-10 18:56）在一格裡拖成一條細線：面積和長度都超過小點的上限，但很細（寬不到約 5 像素），也算候選，用中心點 */ const ext = Math.max(x1 - x0, y1 - y0) + 1; if (cnt >= 2 && ((cnt <= maxA && x1 - x0 <= maxD && y1 - y0 <= maxD) || (cnt <= maxA * C.streakA && ext <= maxD * C.streakD && cnt <= ext * C.streakW))) { const cx = sx / cnt, cy = sy / cnt; const inB = box && !C.nobox && cx >= box[0] * W && cx <= box[1] * W && cy >= box[2] * H && cy <= box[3] * H, inT = inB && cx >= (box[0] + 0.17 * (box[1] - box[0])) * W && cx <= (box[1] - 0.17 * (box[1] - box[0])) * W; if (cx > 0.02 * W && cx < 0.98 * W && !inT && !(gp > 1 && cands[i].some(q => Math.abs(q.x - cx) < 3 && Math.abs(q.y - cy) < 3))) cands[i].push({ x: cx, y: cy, a: cnt, i, m: inB ? 1 : 0 }); } } }
      if (cands[i].length > C.maxC) cands[i] = cands[i].sort((p, q) => q.a - p.a).slice(0, C.maxC); }
    const i0 = ts.findIndex(t => t >= hit - 0.15); if (i0 < 0) return null;
    let best = null; const fdt = (ts[n - 1] - ts[0]) / (n - 1), minV = 0.004 * H, maxV = (C.maxV || 0.3) * H;
    const ext = (ch, v) => { let last = ch[ch.length - 1], miss = 0, f = last.i + 1; while (f < n && miss < C.gap) { const g = f - last.i, /* 球越飛越慢：預測下一點時先打個折（快的球一格就慢三四成，不打折會差太遠接不上；使用者 2026-12-10 一號木追不到） */ dk = Math.pow(C.decay, g), px = last.x + v[0] * g * dk, py = last.y + v[1] * g * dk, sp = Math.hypot(v[0], v[1]), tol = 4 + C.tolK * sp * g; let bq = null, bd = tol;
        for (const q of cands[f]) { const d = Math.hypot(q.x - px, q.y - py); if (d < bd) { const nx = (q.x - last.x) / g, ny = (q.y - last.y) / g, ns = Math.hypot(nx, ny); if (ns < sp * 0.45 || ns > sp * 1.25) continue; if ((nx * v[0] + ny * v[1]) / (ns * sp || 1) < 0.9) continue; bd = d; bq = q; } }
        if (bq) { const g2 = f - last.i, nv = [(bq.x - last.x) / g2, (bq.y - last.y) / g2]; v = [v[0] * 0.4 + nv[0] * 0.6, v[1] * 0.4 + nv[1] * 0.6]; ch.push(bq); last = bq; miss = 0; } else miss++; f++; } return ch; };
    const T0 = Date.now(); for (let i = Math.max(1, i0); i < n - 3 && !C.onlyLaunch; i++) { if (ts[i] > hit + C.late || Date.now() - T0 > C.ms) break; for (const a of cands[i]) { if (a.m) continue; for (let g = 1; g <= 2; g++) { if (i + g >= n) continue; for (const b of cands[i + g]) { if (b.m) continue; const v = [(b.x - a.x) / g, (b.y - a.y) / g], sp = Math.hypot(v[0], v[1]); if (sp < minV || sp > maxV || -v[1] < C.up * sp) continue;
        let ch = ext([a, b], v); { let ap = 0; for (let k = 1; k < ch.length; k++) if (ch[k].y < ch[ap].y) ap = k; if (ap < ch.length - 1) ch = ch.slice(0, ap + 1); } if (ch.length < C.minN) continue; let len = 0; for (let k = 1; k < ch.length; k++) len += Math.hypot(ch[k].x - ch[k - 1].x, ch[k].y - ch[k - 1].y); const net = Math.hypot(ch[ch.length - 1].x - a.x, ch[ch.length - 1].y - a.y);
        if (len < C.minLen * H || net / len < C.straight || a.y - ch[ch.length - 1].y < C.rise * H) continue; if (box) { const c2 = ch[Math.min(3, ch.length - 1)], gy = (box[3] - 0.06 * (box[3] - box[2])) * H, bw = (box[1] - box[0]) * W, ox = a.y - c2.y > 1 ? a.x + (a.x - c2.x) * Math.max(0, gy - a.y) / (a.y - c2.y) : 1e9; if (ox < box[0] * W - 1.5 * bw || ox > box[1] * W + 1.5 * bw) continue; } const sc = ch.length + len / H * 4; if (!best || sc > best.sc) best = { sc, ch, len }; } } } }
    /* 只看得到剛飛出去的兩三格（使用者 2026-12-10 20:00：從後面拍，球一出去就被人擋住，但出去的角度很清楚）：
       擊球後 0.2 秒內，連三格（中間一格可以是拖成細線的）方向一致、往上、速度差不多，下一格算出來的位置在人的範圍裡（被擋住）或出了畫面，就當成球剛出去的那一段，後面用補完的弧線畫 */
    let launch = false, teeP = null;
    /* 擊球後一格一格看的那一段（每秒 60 格，findBall 傳 onlyLaunch）：球被人擋住前常常只有兩格，而且桿頭也在附近飛，三格連成一串的反而常是桿頭（2026-12-10 夜間一號木實測）。
       所以改成：擊球後相鄰兩格（有第三格更好）方向往上、速度合理，沿著這條線往回找「擊球前有、擊球後不見了」的那顆球（球座上的球），找到才算，起點就用那顆球的位置 */
    const inBoxT = (x, y) => box && x >= box[0] * W && x <= box[1] * W && y >= box[2] * H && y <= box[3] * H; let goneC = null; const goneL = () => { if (goneC) return goneC; const A0 = frames[0], B0 = frames[n - 1], inBox = inBoxT, gyL = (box[3] - 0.06 * (box[3] - box[2])) * H, gone = [], seen = new Uint8Array(N);
      for (let y = Math.max(1, Math.round(gyL - 0.25 * H)); y < H - 1; y++) for (let x = 1; x < W - 1; x++) { const p = y * W + x; if (seen[p] || Math.abs(A0[p] - B0[p]) < 40 || inBox(x, y)) continue; const st2 = [p]; seen[p] = 1; let c = 0, sx = 0, sy = 0, x0 = x, x1 = x, y0 = y, y1 = y; while (st2.length && c < 400) { const q = st2.pop(), qx = q % W, qy = (q - qx) / W; c++; sx += qx; sy += qy; x0 = Math.min(x0, qx); x1 = Math.max(x1, qx); y0 = Math.min(y0, qy); y1 = Math.max(y1, qy); for (const d of [-1, 1, -W, W]) { const r = q + d; if (r > 0 && r < N && !seen[r] && Math.abs(A0[r] - B0[r]) >= 40) { seen[r] = 1; st2.push(r); } } }
        const sz = Math.max(x1 - x0, y1 - y0) + 1; if (c >= 6 && c <= Math.max(30, 0.0004 * N) && sz <= 0.035 * W) gone.push({ x: sx / c, y: sy / c, c }); } return (goneC = gone); };
    /* 沿著 a→b 往回找那顆不見了的球（擊球前有、之後沒有）；沒有就不是球（室內沒有球的影片、桿頭） */
    const teeOf = (a, b) => { const v = [b.x - a.x, b.y - a.y], s1 = Math.hypot(v[0], v[1]) || 1, ux = -v[0] / s1, uy = -v[1] / s1; let r = null; for (const g of goneL()) { const wx = g.x - a.x, wy = g.y - a.y, pj = wx * ux + wy * uy, pp = Math.abs(wx * uy - wy * ux); if (pj < 0.3 * s1 || pj > 4.5 * s1 || pp > 0.015 * H) continue; if (!r || pp < r.pp) r = { g, pp }; } return r; };
    if (!best && C.dense && C.tee !== false && box && n >= 4) { const inBox = inBoxT, gone = goneL(); let tb = null; for (let i = 0; i < n - 1 && ts[i] <= hit + 0.2; i++) { if (ts[i] < hit - (C.lnPre != null ? C.lnPre : 0.01)) continue; for (const a of cands[i]) { if (a.m || inBox(a.x, a.y)) continue; for (const b of cands[i + 1]) { if (b.m || inBox(b.x, b.y)) continue; const v = [b.x - a.x, b.y - a.y], s1 = Math.hypot(v[0], v[1]); if (s1 < 0.03 * H || s1 > 0.16 * H || -v[1] < 0.3 * s1) continue; const ux = -v[0] / s1, uy = -v[1] / s1;
            for (const g of gone) { const wx = g.x - a.x, wy = g.y - a.y, pj = wx * ux + wy * uy, pp = Math.abs(wx * uy - wy * ux); if (pj < 0.3 * s1 || pj > 4.5 * s1 || pp > 0.015 * H) continue; const mA = Math.max(6, 0.3 * g.c); if (a.a < mA || b.a < mA) continue; let c3 = null; if (i + 2 < n) for (const c of cands[i + 2]) { if (c.m || c.a < mA) continue; const v2 = [c.x - b.x, c.y - b.y], s2 = Math.hypot(v2[0], v2[1]); if (s2 > 0.5 * s1 && s2 < 1.3 * s1 && (v[0] * v2[0] + v[1] * v2[1]) / (s1 * s2) > Math.cos(12 * Math.PI / 180)) { c3 = c; break; } }
              const sc = (c3 ? 1 : 0) - pp / H * 10 + s1 / H - i * 0.01; if (!tb || sc > tb.sc) tb = { sc, ch: c3 ? [a, b, c3] : [a, b], g, L: s1 }; } } } }
      if (tb) { best = { sc: 0, ch: tb.ch, len: tb.L }; launch = true; teeP = { x: tb.g.x / W, y: tb.g.y / H }; } }
    if (!best && C.launch !== false && box && !C.dense) { const gyL = (box[3] - 0.06 * (box[3] - box[2])) * H, inBox = (x, y) => x >= box[0] * W && x <= box[1] * W && y >= box[2] * H && y <= box[3] * H; let lb = null;
      for (let i = Math.max(1, i0); i < n - 3 && ts[i] <= hit + 0.2; i++) for (const a of cands[i]) { if (ts[i] < hit - (C.lnPre != null ? C.lnPre : 0.01)) break; if (a.m || a.y < gyL - 0.25 * H) continue; for (const b of cands[i + 1]) { if (b.m) continue; const v1 = [b.x - a.x, b.y - a.y], s1 = Math.hypot(v1[0], v1[1]); if (s1 < 0.03 * H || s1 > 0.16 * H || -v1[1] < 0.3 * s1) continue;
          for (const c of cands[i + 2]) { if (c.m) continue; const v2 = [c.x - b.x, c.y - b.y], s2 = Math.hypot(v2[0], v2[1]); if (s2 < 0.6 * s1 || s2 > 1.3 * s1 || (v1[0] * v2[0] + v1[1] * v2[1]) / (s1 * s2) < Math.cos(12 * Math.PI / 180)) continue; const nx = c.x + v2[0] * C.decay, ny = c.y + v2[1] * C.decay; if (!(inBox(nx, ny) || nx < 0 || nx > W || ny < 0)) continue; const L = s1 + s2; if (!lb || L > lb.L) lb = { L, ch: [a, b, c] }; } } }
      if (lb && C.tee !== false) { const tq = teeOf(lb.ch[0], lb.ch[1]); if (tq) teeP = { x: tq.g.x / W, y: tq.g.y / H }; else lb = null; } if (lb) { best = { sc: 0, ch: lb.ch, len: lb.L }; launch = true; } }
    if (!best) return null; let ch = best.ch; const ang = (p, q, r) => { const ux = q.x - p.x, uy = q.y - p.y, vx = r.x - q.x, vy = r.y - q.y; return Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / ((Math.hypot(ux, uy) * Math.hypot(vx, vy)) || 1)))) * 180 / Math.PI; };
    /* 頭幾個點常混到草屑、桿頭：方向和後面差太多的拿掉 */
    while (ch.length > C.minN && ang(ch[0], ch[1], ch[2]) > C.turn) ch = ch.slice(1);
    /* 起點：沿著一開始的方向往回延伸到地面（人的腳邊那個高度）；延伸太長就不延 */
    const gy0 = box ? (box[3] - 0.06 * (box[3] - box[2])) * H : H; while (ch.length > C.minN && ch[0].y > gy0 + 0.02 * H) ch = ch.slice(1);
  const a = ch[0], b = ch[1], gy = box ? (box[3] - 0.06 * (box[3] - box[2])) * H : a.y; let og = null;
    if (gy > a.y + 2 && b.y < a.y) { const k = (gy - a.y) / (a.y - b.y), ox = a.x + (a.x - b.x) * k; if (gy - a.y < 0.5 * H && ox > -0.1 * W && ox < 1.1 * W) og = { x: ox / W, y: gy / H }; }
    /* 球飛出去是一條平滑的線：不直接連量到的點，而是配一條曲線（沿著飛行方向當軸，左右的偏移配成二次式；點少就配直線），畫的是配出來的線 */
  const p0 = ch[0], pz = ch[ch.length - 1], dl = Math.hypot(pz.x - p0.x, pz.y - p0.y) || 1, dx = (pz.x - p0.x) / dl, dy = (pz.y - p0.y) / dl, nx = -dy, ny = dx, Q = ch.map(p => ({ i: p.i, s: (p.x - p0.x) * dx + (p.y - p0.y) * dy, e: (p.x - p0.x) * nx + (p.y - p0.y) * ny }));
  for (let k = 1; k < Q.length; k++) if (Q[k].s < Q[k - 1].s) Q[k].s = Q[k - 1].s;
  const deg = Q.length >= 7 ? 2 : 1, M = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], Y = [0, 0, 0]; Q.forEach(q => { const u = q.s / dl, v = [1, u, u * u]; for (let r = 0; r <= deg; r++) { Y[r] += v[r] * q.e; for (let c = 0; c <= deg; c++) M[r][c] += v[r] * v[c]; } });
  const co = [0, 0, 0]; { const m = deg + 1, A = M.slice(0, m).map((r, k) => r.slice(0, m).concat(Y[k])); let ok = true; for (let c = 0; c < m && ok; c++) { let pv = c; for (let r = c + 1; r < m; r++) if (Math.abs(A[r][c]) > Math.abs(A[pv][c])) pv = r; if (Math.abs(A[pv][c]) < 1e-9) { ok = false; break; } [A[c], A[pv]] = [A[pv], A[c]]; for (let r = 0; r < m; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let k = c; k <= m; k++) A[r][k] -= f * A[c][k]; } } if (ok) for (let c = 0; c < m; c++) co[c] = A[c][m] / A[c][c]; }
  const ev = sv => { const u = sv / dl, e = co[0] + co[1] * u + co[2] * u * u; return { x: p0.x + sv * dx + e * nx, y: p0.y + sv * dy + e * ny }; }, sm = Q.map(q => Object.assign({ i: q.i }, ev(q.s)));
  { const t0 = ev(0), t1 = ev(dl * 0.05), ty = t0.y - t1.y, tx = t0.x - t1.x; og = null; if (gy > t0.y + 2 && ty > 0.5) { const k = (gy - t0.y) / ty, ox = t0.x + tx * k; if (gy - t0.y < 0.5 * H && ox > -0.1 * W && ox < 1.1 * W) og = { x: ox / W, y: gy / H }; } }
  /* 起點要是「被打走的那顆球」原來的位置，不是地上別的球（使用者 2026-12-08：打很多球時旁邊有一堆球，線從那邊出發是錯的）：
     比較擊球前和擊球後的畫面，沿著軌跡往回延伸的那條線附近，找「原來有、後來不見了」的白色小東西，而且周圍完全沒有跟著變（打擊墊、球座上的球才這麼乾淨；草地上草會動，分不出來，就不用）；找不到就用延伸到地面的那一點。
     2026-12-08 實測：一號木球座上的球抓得到；草地劈起桿 8 桿都分不出來，用延伸點（離真正的球幾個像素） */
  let src = "ext", dbg = null; { const ib = ts.findIndex(t => t >= hit + 0.25), t0 = ev(0), t1 = ev(dl * 0.05), ty = t0.y - t1.y, tx = t0.x - t1.x; if (ib > 0 && ty > 0.5) { const A0 = frames[0], B0 = frames[ib], R = Math.round(0.06 * W), ya = Math.round(Math.max(t0.y + 0.01 * H, gy - 0.07 * H)), yb = Math.round(Math.min(H - 9, gy + 0.07 * H)), inB = (x, y) => box && x >= box[0] * W && x <= box[1] * W && y >= box[2] * H && y <= box[3] * H;
    let bs = 0, bx = 0, by = 0; const dif = (x, y) => (x < 0 || y < 0 || x >= W || y >= H ? 0 : A0[y * W + x] - B0[y * W + x] >= 40 ? 1 : 0);
    for (let y = Math.max(8, ya); y <= yb; y += 2) { const lx = Math.round(t0.x + tx * (y - t0.y) / ty); for (let x = Math.max(8, lx - R); x <= Math.min(W - 9, lx + R); x += 2) { if (inB(x, y) || !dif(x, y)) continue; let inn = 0, ring = 0; for (let v = -8; v <= 8; v++) for (let u = -8; u <= 8; u++) { if (!dif(x + u, y + v)) continue; if (Math.abs(u) <= 3 && Math.abs(v) <= 3) inn++; else ring++; } const sc = inn - ring * 1.5 - Math.abs(x - lx) / R * 4; if (inn >= 8 && ring <= 1 && sc > bs) { bs = sc; bx = x; by = y; dbg = [inn, ring]; } } }
    if (bs > 0 && by - t0.y < 0.55 * H) { let sx2 = 0, sy2 = 0, c2 = 0; for (let v = -4; v <= 4; v++) for (let u = -4; u <= 4; u++) if (dif(bx + u, by + v)) { sx2 += bx + u; sy2 += by + v; c2++; } og = { x: sx2 / c2 / W, y: sy2 / c2 / H }; src = "ball"; } } } if (teeP) { og = teeP; src = "tee"; }
  /* 過了最高點之後往下掉的那一段（使用者 2026-12-08：追久一點；切球、高拋球飛得久，上面那一串只到最高點）：
     用最高點附近幾格配「左右等速、上下等加速」的拋物線，一格一格往後預測，預測的位置附近有點就收進來、再重配；連續 6 格沒有就停，落地反彈（又往上）也停。
     只有已經確定是球的軌跡才往下接，所以不會多出假的線；至少接到 5 點、真的有往下掉才算 */
  let dn = [], dnRaw = []; { const P = ch.slice(-6).map(p => ({ i: p.i, x: p.x, y: p.y })), fitP = () => { const m = P.length, i0 = P[m - 1].i; let s0 = m, s1 = 0, s2 = 0, s3 = 0, s4 = 0, y0 = 0, y1 = 0, y2 = 0, x0s = 0, x1s = 0; for (const q of P) { const u = q.i - i0; s1 += u; s2 += u * u; s3 += u * u * u; s4 += u * u * u * u; y0 += q.y; y1 += u * q.y; y2 += u * u * q.y; x0s += q.x; x1s += u * q.x; }
      const det = s0 * (s2 * s4 - s3 * s3) - s1 * (s1 * s4 - s3 * s2) + s2 * (s1 * s3 - s2 * s2), dx2 = s0 * s2 - s1 * s1; if (Math.abs(det) < 1e-6 || Math.abs(dx2) < 1e-6) return null;
      const a = (y0 * (s2 * s4 - s3 * s3) - s1 * (y1 * s4 - s3 * y2) + s2 * (y1 * s3 - s2 * y2)) / det, b = (s0 * (y1 * s4 - y2 * s3) - y0 * (s1 * s4 - s3 * s2) + s2 * (s1 * y2 - s2 * y1)) / det, c = (s0 * (s2 * y2 - s3 * y1) - s1 * (s1 * y2 - s2 * y1) + y0 * (s1 * s3 - s2 * s2)) / det, e = (s0 * x1s - s1 * x0s) / dx2, d = (x0s - e * s1) / s0; return f => { const u = f - i0; return [d + e * u, a + b * u + Math.max(c, 0) * u * u, b + 2 * Math.max(c, 0) * u]; }; };
    let pr = P.length >= 4 ? fitP() : null, miss = 0, up = 0; const apexY = ch[ch.length - 1].y;
    for (let f = ch[ch.length - 1].i + 1; pr && f < n && miss < 6; f++) { const q = pr(f), tol = 6 + 2.5 * miss + 0.2 * Math.abs(q[2]); let bq = null, bd = tol; for (const cnd of cands[f]) { const dd = Math.hypot(cnd.x - q[0], cnd.y - q[1]); if (dd < bd) { bd = dd; bq = cnd; } }
      if (!bq) { miss++; continue; } const last = dn.length ? dn[dn.length - 1] : ch[ch.length - 1]; if (bq.y < last.y - 1.5 && dn.length >= 4 && last.y - apexY > 0.03 * H) { if (++up >= 2) { dn.pop(); break; } } else up = 0; dn.push({ i: f, x: bq.x, y: bq.y }); P.push({ i: f, x: bq.x, y: bq.y }); if (P.length > 9) P.shift(); miss = 0; pr = fitP() || pr; }
    dnRaw = dn.slice(); if (dn.length < 5 || dn[dn.length - 1].y - apexY < 0.04 * H) { dn = []; dnRaw = []; } else { const all = [sm[sm.length - 2] || sm[sm.length - 1], sm[sm.length - 1]].concat(dn); dn = dn.map((q, k) => { const j = k + 2, a0 = Math.max(0, j - 2), b0 = Math.min(all.length - 1, j + 2); let sx = 0, sy = 0; for (let z = a0; z <= b0; z++) { sx += all[z].x; sy += all[z].y; } return { i: q.i, x: sx / (b0 - a0 + 1), y: sy / (b0 - a0 + 1) }; }); } }
  /* 軌跡合不合理（使用者 2026-12-08 23:58：很平的、很歪的線一看就知道是錯的，不如不要畫；不是拋物線就不要）：
     四件事任何一項不合格就整條不畫（門檻 qEl、qCurv、qFit、qCy，2026-12-09 用 12 桿確定是球的軌跡和 9 條故意放進來的錯線定的：真的球 curv ≤ 0.08、fit ≤ 0.005、cy ≥ 0.58）：
     el＝飛出去的仰角，太平的不要；curv＝上升那一段彎多少（彎的量 ÷ 長度），太彎的不要；fit＝量到的點離畫出來的線多遠，歪歪的不要；cy＝對時間配拋物線，上下的加速度只能往下（球越飛越往下彎），往上彎的不是球。*/
  /* 往下掉的那一段不能掉到比起點還低（使用者 2026-12-09 00:32 的截圖：線從最高點一路畫到腳邊以下）：球是往遠處飛，落點在畫面上一定比起點高；掉過頭就是接到別的東西，整段往下的不要，只留往上的 */
  let dnCut = 0; { const gY = og ? og.y * H : ch[0].y; if (dnRaw.some(q => q.y > gY - 0.01 * H)) { dnCut = dnRaw.length; dn = []; dnRaw = []; } }
  const R = ch.concat(dnRaw), qfit = () => { const m = R.length, i0 = R[0].i, sp = Math.max(1, R[m - 1].i - i0); let s0 = m, s1 = 0, s2 = 0, s3 = 0, s4 = 0, y0 = 0, y1 = 0, y2 = 0, x0s = 0, x1s = 0; for (const q of R) { const u = (q.i - i0) / sp; s1 += u; s2 += u * u; s3 += u * u * u; s4 += u * u * u * u; y0 += q.y; y1 += u * q.y; y2 += u * u * q.y; x0s += q.x; x1s += u * q.x; }
      const det = s0 * (s2 * s4 - s3 * s3) - s1 * (s1 * s4 - s3 * s2) + s2 * (s1 * s3 - s2 * s2), dx2 = s0 * s2 - s1 * s1; if (Math.abs(det) < 1e-9 || Math.abs(dx2) < 1e-9) return null;
      const a = (y0 * (s2 * s4 - s3 * s3) - s1 * (y1 * s4 - s3 * y2) + s2 * (y1 * s3 - s2 * y2)) / det, b = (s0 * (y1 * s4 - y2 * s3) - y0 * (s1 * s4 - s3 * s2) + s2 * (s1 * y2 - s2 * y1)) / det, c = (s0 * (s2 * y2 - s3 * y1) - s1 * (s1 * y2 - s2 * y1) + y0 * (s1 * s3 - s2 * s2)) / det, e = (s0 * x1s - s1 * x0s) / dx2, d = (x0s - e * s1) / s0;
      let ss = 0; for (const q of R) { const u = (q.i - i0) / sp; ss += (q.x - d - e * u) ** 2 + (q.y - a - b * u - c * u * u) ** 2; } const pz2 = ch[ch.length - 1];
      return { rms: Math.sqrt(ss / m) / H, cy: c / H, el: Math.atan2(ch[0].y - pz2.y, Math.abs(pz2.x - ch[0].x)) * 180 / Math.PI, bend: co[2] * ny / dl, curv: Math.abs(co[2]) / dl, fit: Math.sqrt(Q.reduce((t, q) => { const u = q.s / dl; return t + (q.e - co[0] - co[1] * u - co[2] * u * u) ** 2; }, 0) / Q.length) / dl, vxa: (ch[ch.length - 1].x - ch[Math.max(0, ch.length - 6)].x) / Math.max(1, ch[ch.length - 1].i - ch[Math.max(0, ch.length - 6)].i) / W, vxd: dnRaw.length ? (dnRaw[dnRaw.length - 1].x - ch[ch.length - 1].x) / (dnRaw[dnRaw.length - 1].i - ch[ch.length - 1].i) / W : 0, n: m }; }, qq = qfit();
  /* 往遠處飛的球（一號木、長鐵桿從後面拍；使用者 2026-12-10 18:33 夜間練習場：球很清楚卻沒畫）：畫面上先往上、越來越慢、最後往旁邊彎，是透視造成的，不是拋物線，「太彎」「歪歪的」會擋掉。
     另外用「等速往遠處飛」的模型配：位置＝消失點＋起點偏移 ÷（1＋k×時間），左右再加一點等速（側旋、斜飛）；配得很準（平均誤差 qAway 以內）、而且速度明顯越來越慢，才當成球 */
  const awayFit = () => { const m = R.length; if (m < C.awayN) return null; const i0 = R[0].i; let best = null;
      for (let g = 0; g < 56; g++) { const k = 0.005 * Math.pow(1.15, g), S = R.map(q => 1 / (1 + k * (q.i - i0))), T = R.map(q => q.i - i0);
        const sol = (cols, ys) => { const nn = cols.length, A = cols.map(ci => cols.map(cj => ci.reduce((t, v, z) => t + v * cj[z], 0))), Y = cols.map(ci => ci.reduce((t, v, z) => t + v * ys[z], 0)); for (let c = 0; c < nn; c++) { let pv = c; for (let r = c + 1; r < nn; r++) if (Math.abs(A[r][c]) > Math.abs(A[pv][c])) pv = r; if (Math.abs(A[pv][c]) < 1e-9) return null; [A[c], A[pv]] = [A[pv], A[c]]; [Y[c], Y[pv]] = [Y[pv], Y[c]]; for (let r = 0; r < nn; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let z = c; z < nn; z++) A[r][z] -= f * A[c][z]; Y[r] -= f * Y[c]; } } return Y.map((v, c) => v / A[c][c]); };
        const one = R.map(() => 1), cx = sol([one, S, T], R.map(q => q.x)), cy2 = sol([one, S], R.map(q => q.y)); if (!cx || !cy2) continue; let ss = 0; R.forEach((q, z) => { ss += (cx[0] + cx[1] * S[z] + cx[2] * T[z] - q.x) ** 2 + (cy2[0] + cy2[1] * S[z] - q.y) ** 2; }); if (!best || ss < best.ss) best = { ss, k }; }
      if (!best) return null; const sp = z => Math.hypot(R[z + 1].x - R[z].x, R[z + 1].y - R[z].y) / Math.max(1, R[z + 1].i - R[z].i), h3 = Math.max(2, Math.floor((m - 1) / 3)); let v0 = 0, v1 = 0; for (let z = 0; z < h3; z++) { v0 += sp(z); v1 += sp(m - 2 - z); }
      return { rms: Math.sqrt(best.ss / m) / H, k: best.k, slow: v1 > 0 ? v0 / v1 : 99 }; };
  let bad = !qq ? "配不出拋物線" : qq.el < C.qEl ? "太平" : qq.curv > C.qCurv ? "太彎" : qq.fit > C.qFit ? "歪歪的" : qq.cy < -C.qCy ? "往上彎" : "";
  if ((bad === "太彎" || bad === "歪歪的") && !dnRaw.length) { const aw = awayFit(); if (aw) { qq.away = +aw.rms.toFixed(4); qq.slow = +aw.slow.toFixed(1); if (aw.rms <= C.qAway && aw.slow >= C.awaySlow && qq.el >= C.qEl && qq.cy >= -C.qCy) bad = ""; } }
  if (launch) bad = ""; /* 找到的長串不合格時，改看「剛飛出去的兩三格」那一種 */ if (bad && !C.noSane && C.launch !== false && !C.onlyLaunch) { const r2 = ballTrack(frames, W, H, ts, hit, box, Object.assign({}, o || {}, { onlyLaunch: true })); if (r2 && r2.pts && r2.pts.length) return Object.assign(r2, { mainBad: bad }); } if (bad && !C.noSane) return { pts: [], o: null, src, dbg, n: ch.length, down: 0, len: best.len / H, q: qq, bad, raw: R.map(p => [Math.round(p.x), Math.round(p.y), p.i]) };
  /* 把拋物線算完到落地（使用者 2026-12-09 01:10：線在半空中就斷掉，要算到落地為止）：球飛遠了、太小，看不到之後，用最後 12 個點對時間配「左右等速、上下等加速」的拋物線接下去，這一段是算的（標 e，畫成虛線）。
     落地的高度：球往遠處飛，落點在畫面上比起點高、靠近地平線。地平線用人估（相機大約在 camH 公尺高，人的腳到頭是 1.75 公尺），落點放在地平線往起點 landK 的地方；沒有人的範圍就用起點的高度。
     配出來不是往下彎的、最高點還要 apexMax 秒以上才到、landMax 秒內落不了地的，不接（一號木這種一路往上的就是這樣） */
  const drawn = sm.concat(dn), est = []; let gnd = null; { const y0 = og ? og.y * H : ch[0].y; let yL = y0; if (box) { const feet = (box[3] - 0.04 * (box[3] - box[2])) * H, hp = (box[3] - box[2]) * H / 1.25, hor = feet - hp * C.camH / 1.75; yL = hor < y0 ? hor + C.landK * (y0 - hor) : y0 - 0.02 * H; if (hor < y0) gnd = { hor: hor / H, y0: y0 / H }; }
    const P = R.slice(-12), lastR = P[P.length - 1], m = P.length, i0 = lastR.i; if (dn.length >= 5 && m >= 6 && lastR.y < yL - 0.02 * H) { let s0 = m, s1 = 0, s2 = 0, s3 = 0, s4 = 0, a0 = 0, a1 = 0, a2 = 0, x0s = 0, x1s = 0; for (const q of P) { const u = q.i - i0; s1 += u; s2 += u * u; s3 += u * u * u; s4 += u * u * u * u; a0 += q.y; a1 += u * q.y; a2 += u * u * q.y; x0s += q.x; x1s += u * q.x; }
      const det = s0 * (s2 * s4 - s3 * s3) - s1 * (s1 * s4 - s3 * s2) + s2 * (s1 * s3 - s2 * s2), dx2 = s0 * s2 - s1 * s1; if (Math.abs(det) > 1e-6 && Math.abs(dx2) > 1e-6) {
        const a = (a0 * (s2 * s4 - s3 * s3) - s1 * (a1 * s4 - s3 * a2) + s2 * (a1 * s3 - s2 * a2)) / det, b = (s0 * (a1 * s4 - a2 * s3) - a0 * (s1 * s4 - s3 * s2) + s2 * (s1 * a2 - s2 * a1)) / det, c = (s0 * (s2 * a2 - s3 * a1) - s1 * (s1 * a2 - s2 * a1) + a0 * (s1 * s3 - s2 * s2)) / det, e = (s0 * x1s - s1 * x0s) / dx2, d = (x0s - e * s1) / s0, fy = u => a + b * u + c * u * u, fx = u => d + e * u;
        const apexU = c > 1e-4 ? -b / (2 * c) : 1e9, maxU = Math.round(C.landMax / fdt); if (c > 1e-4 && apexU * fdt < C.apexMax) { const tmp = []; let ok = false; for (let u = 1; u <= maxU; u++) { const y = fy(u), x = fx(u); if (x < -0.3 * W || x > 1.3 * W) break; if (y >= yL && b + 2 * c * u > 0) { const py = fy(u - 1), k = (yL - py) / ((y - py) || 1); tmp.push({ u: u - 1 + k, x: fx(u - 1 + k), y: yL }); ok = true; break; } tmp.push({ u, x, y }); }
          /* 尾巴最後三點的平滑只有半邊，會往回縮；接上算的那一段之前，換成拋物線上的位置，接起來才不會有折角 */
          if (ok) { for (let k = Math.max(0, drawn.length - 3); k < drawn.length; k++) if (drawn[k].i > ch[ch.length - 1].i) { const u = drawn[k].i - i0; drawn[k] = { i: drawn[k].i, x: fx(u), y: fy(u) }; } tmp.forEach(q => est.push({ t: ts[i0] + q.u * fdt, x: q.x / W, y: q.y / H, e: 1 })); } } } }
    /* 只看到往上那一段（或只看到剛飛出去的兩三格）：不再自己畫補線，改用「球飛行的物理模型」配量到的點，畫模型算出來的整條線（使用者 2026-12-10 20:41：坊間的程式是拿那幾格套曲線算出來的；配出來很怪就不要畫）。見 flightFit */
    if (!est.length && !dn.length && C.complete !== false && box) { const obs = R.map(p => ({ x: p.x, y: p.y, t: ts[p.i] })), st = og && og.x > 0.02 && og.x < 0.98 ? { x: og.x * W, y: og.y * H } : { x: ch[0].x, y: ch[0].y }, M = flightFit(obs, W, H, box, st, hit, fdt, C);
      if (qq) qq.fl = M && M.info ? M.info : M && M.bad ? M.bad : "沒配"; if (M && !M.bad) { drawn.length = 0; M.pts.forEach(q => est.push(q)); gnd = M.gnd; } } }
  return { pts: drawn.map(p => ({ t: ts[p.i], x: p.x / W, y: p.y / H })).concat(est), o: og, src, dbg, n: ch.length, down: dn.length, est: est.length, dnCut, len: best.len / H, q: qq, gnd: est.length ? gnd : null, ln: launch };
  };
  /* 從 mov／mp4 的 moov 找出聲音軌（AAC）的每一個取樣在檔案裡的位置和時間。b＝moov 整個盒子的 Uint8Array（含 8 位元組的頭） */
  const mp4Audio = b => {
    const u32 = p => ((b[p] << 24) | (b[p + 1] << 16) | (b[p + 2] << 8) | b[p + 3]) >>> 0, u64 = p => u32(p) * 4294967296 + u32(p + 4), cc = p => String.fromCharCode(b[p], b[p + 1], b[p + 2], b[p + 3]);
    const kids = (p0, p1) => { const o = []; let p = p0; while (p + 8 <= p1) { let sz = u32(p), hd = 8; const t = cc(p + 4); if (sz === 1) { sz = u64(p + 8); hd = 16; } else if (sz === 0) sz = p1 - p; if (sz < 8 || p + sz > p1 + 0) break; o.push({ t, a: p + hd, z: p + sz }); p += sz; } return o; };
    const find = (L, t) => L.find(x => x.t === t), top = kids(0, b.length), moov = find(top, "moov") || { a: 0, z: b.length }; let out = null;
    for (const trak of kids(moov.a, moov.z).filter(x => x.t === "trak")) { const mdia = find(kids(trak.a, trak.z), "mdia"); if (!mdia) continue; const M = kids(mdia.a, mdia.z), hdlr = find(M, "hdlr"), mdhd = find(M, "mdhd"), minf = find(M, "minf"); if (!hdlr || !mdhd || !minf || cc(hdlr.a + 8) !== "soun") continue;
      const ts = b[mdhd.a] === 1 ? u32(mdhd.a + 20) : u32(mdhd.a + 12), stbl = find(kids(minf.a, minf.z), "stbl"); if (!stbl || !ts) continue; const S = kids(stbl.a, stbl.z), stsd = find(S, "stsd"), stts = find(S, "stts"), stsc = find(S, "stsc"), stsz = find(S, "stsz"), stco = find(S, "stco"), co64 = find(S, "co64"); if (!stsd || !stts || !stsc || !stsz || !(stco || co64)) continue;
      const fmt = cc(stsd.a + 12); let asc = null; for (let p = stsd.a; p + 8 < stsd.z; p++) if (b[p] === 0x65 && b[p + 1] === 0x73 && b[p + 2] === 0x64 && b[p + 3] === 0x73) { let q = p + 8; const end = Math.min(stsd.z, p - 4 + u32(p - 4));
          while (q < end) { const tag = b[q++]; let len = 0, c; do { c = b[q++]; len = (len << 7) | (c & 0x7f); } while (c & 0x80 && q < end); if (tag === 0x03) q += 3; else if (tag === 0x04) q += 13; else if (tag === 0x05) { asc = b.subarray(q, q + len); break; } else q += len; } break; }
      if (fmt !== "mp4a" || !asc || asc.length < 2) { out = out || { err: "聲音格式 " + fmt + (asc ? "" : "（找不到設定）") }; continue; }
      let obj = asc[0] >> 3, fi = ((asc[0] & 7) << 1) | (asc[1] >> 7), ch = (asc[1] >> 3) & 15; const RATES = [96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350]; if (obj > 4 || obj < 1 || fi > 12 || ch < 1 || ch > 7) { out = out || { err: "AAC 類型 " + obj + "/" + fi + "/" + ch }; continue; }
      const n = u32(stsz.a + 8), fixed = u32(stsz.a + 4), size = new Uint32Array(n); for (let i = 0; i < n; i++) size[i] = fixed || u32(stsz.a + 12 + i * 4);
      const nc = u32((stco || co64).a + 4), choff = new Float64Array(nc); for (let i = 0; i < nc; i++) choff[i] = stco ? u32(stco.a + 8 + i * 4) : u64(co64.a + 8 + i * 8);
      const ne = u32(stsc.a + 4), off = new Float64Array(n); let si = 0; for (let e = 0; e < ne && si < n; e++) { const first = u32(stsc.a + 8 + e * 12) - 1, per = u32(stsc.a + 12 + e * 12), next = e + 1 < ne ? u32(stsc.a + 8 + (e + 1) * 12) - 1 : nc; for (let c = first; c < next && c < nc && si < n; c++) { let p = choff[c]; for (let k = 0; k < per && si < n; k++) { off[si] = p; p += size[si]; si++; } } }
      const nt = u32(stts.a + 4), time = new Float64Array(n + 1); let ti = 0, tt = 0; for (let e = 0; e < nt && ti < n; e++) { const cnt = u32(stts.a + 8 + e * 8), d = u32(stts.a + 12 + e * 8); for (let k = 0; k < cnt && ti < n; k++) { time[ti++] = tt / ts; tt += d; } } time[n] = tt / ts; if (si < n || ti < n) { out = out || { err: "聲音索引不完整" }; continue; }
      return { n, size, off, time, obj, fi, ch, rate: RATES[fi], dur: tt / ts }; }
    return out || { err: "沒有聲音軌" }; };
  /* 把 t0–t1 秒的 AAC 取樣包成 ADTS（每一格前面加 7 位元組的頭），瀏覽器就能當成一般的 .aac 解碼。read(a, z)＝讀檔案的一段，回傳 Uint8Array */
  const adtsClip = async (A, t0, t1, read) => { let i0 = 0, i1 = A.n - 1; while (i0 < A.n - 1 && A.time[i0 + 1] <= t0) i0++; while (i1 > i0 && A.time[i1] >= t1) i1--; i0 = Math.max(0, i0 - 2); let lo = Infinity, hi = 0, tot = 0; for (let i = i0; i <= i1; i++) { lo = Math.min(lo, A.off[i]); hi = Math.max(hi, A.off[i] + A.size[i]); tot += A.size[i] + 7; } if (!(hi > lo) || hi - lo > 300e6) return null;
    const src = await read(lo, hi), out = new Uint8Array(tot); let p = 0; for (let i = i0; i <= i1; i++) { const L = A.size[i] + 7; out[p] = 0xff; out[p + 1] = 0xf1; out[p + 2] = ((A.obj - 1) << 6) | (A.fi << 2) | (A.ch >> 2); out[p + 3] = ((A.ch & 3) << 6) | (L >> 11); out[p + 4] = (L >> 3) & 0xff; out[p + 5] = ((L & 7) << 5) | 0x1f; out[p + 6] = 0xfc; out.set(src.subarray(A.off[i] - lo, A.off[i] - lo + A.size[i]), p + 7); p += L; }
    return { bytes: out, t0: A.time[i0], frames: i1 - i0 + 1 }; };
  /* 影片是什麼時候拍的（使用者 2026-12-09：存出去的影片左下角打上日期時間，比較好認是哪一段）：先找 iPhone 寫在影片裡、含時區的拍攝時間（com.apple.quicktime.creationdate），
     沒有再用 mvhd 的建立時間（從 1904 年起算的秒數，UTC）；不合理的（2005 年以前、比現在晚一天以上）不用 */
  const shotDate = (mv, now) => { if (!mv || !mv.length) return null; now = now || Date.now(); const ok = t => t > Date.UTC(2005, 0, 1) && t < now + 864e5 ? t : null; let str = ""; for (let i = 0; i < mv.length; i++) str += mv[i] >= 32 && mv[i] < 127 ? String.fromCharCode(mv[i]) : " ";
    const k = str.indexOf("com.apple.quicktime.creationdate"), m = /(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?([+-])(\d{2}):?(\d{2})/.exec(k >= 0 ? str.slice(k) : str); if (m) { const t = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6]) - (m[7] === "-" ? -1 : 1) * ((+m[8]) * 60 + (+m[9])) * 60000, r = ok(t); if (r) return r; }
    const j = str.indexOf("mvhd"); if (j >= 4 && j + 16 <= mv.length) { const v = mv[j + 4], at = j + 8, u32 = o => ((mv[o] << 24) | (mv[o + 1] << 16) | (mv[o + 2] << 8) | mv[o + 3]) >>> 0, sec = v === 1 ? u32(at) * 4294967296 + u32(at + 4) : u32(at); if (sec) return ok((sec - 2082844800) * 1000); } return null; };
  /* iPhone 的網頁錄影（MediaRecorder 每秒交一塊）是分段的 MP4（moof／mdat，沒有總長度），別的播放器放不了、瀏覽器報的長度也不對，找揮桿會失敗（使用者 2026-12-09 19:15）。把它重排成一般的 MP4：照分段裡的索引把每一格接成一個 mdat、寫出 stts／stsz／stco，不重新編碼。不是分段的、讀不懂的回傳 null。每一段裡每一格的長度 Safari 寫得亂（有 1 格、還有 -1＝4294967295，播到那裡就卡住、存下來的檔案放不了：使用者 2026-12-09 20:04），所以每一段的格子照下一段的開始時間平均分配 */
  const defrag = (u8) => { const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength), N = u8.length; const u32 = o => dv.getUint32(o), u64 = o => dv.getUint32(o) * 4294967296 + dv.getUint32(o + 4), typ = o => String.fromCharCode(u8[o], u8[o + 1], u8[o + 2], u8[o + 3]); const kids = (s, e) => { const r = []; let p = s; while (p + 8 <= e) { let sz = u32(p), h = 8; const t = typ(p + 4); if (sz === 1) { sz = u64(p + 8); h = 16; } else if (sz === 0) sz = e - p; if (sz < 8 || p + sz > e) break; r.push({ t, p, c: p + h, e: p + sz }); p += sz; } return r; }; const one = (s, e, t) => kids(s, e).find(b => b.t === t), path = (b, ...ts) => { for (const t of ts) { if (!b) return null; b = one(b.c, b.e, t); } return b; }; const top = kids(0, N), moov = top.find(b => b.t === "moov"), moofs = top.filter(b => b.t === "moof"); if (!moov || !moofs.length) return null; const mvhd = one(moov.c, moov.e, "mvhd"), mvts = u32(mvhd.c + (u8[mvhd.c] === 1 ? 20 : 12)); const trex = {}; const mvex = one(moov.c, moov.e, "mvex"); if (mvex) kids(mvex.c, mvex.e).filter(b => b.t === "trex").forEach(b => { trex[u32(b.c + 4)] = { sdi: u32(b.c + 8), dur: u32(b.c + 12), size: u32(b.c + 16), flags: u32(b.c + 20) }; }); const tracks = kids(moov.c, moov.e).filter(b => b.t === "trak").map(tk => { const th = one(tk.c, tk.e, "tkhd"), id = u32(th.c + (u8[th.c] === 1 ? 20 : 12)), md = path(tk, "mdia", "mdhd"), ts = u32(md.c + (u8[md.c] === 1 ? 20 : 12)); return { tk, id, ts, s: [], base0: null }; }); const byId = {}; tracks.forEach(t => { byId[t.id] = t; }); for (const mf of moofs) { for (const tf of kids(mf.c, mf.e).filter(b => b.t === "traf")) { const th = one(tf.c, tf.e, "tfhd"), fl = u32(th.c) & 0xffffff, id = u32(th.c + 4), T = byId[id]; if (!T) continue; const dx = trex[id] || { dur: 0, size: 0, flags: 0 }; let q = th.c + 8, base = mf.p, dDur = dx.dur, dSize = dx.size, dFlags = dx.flags; if (fl & 1) { base = u64(q); q += 8; } if (fl & 2) q += 4; if (fl & 8) { dDur = u32(q); q += 4; } if (fl & 0x10) { dSize = u32(q); q += 4; } if (fl & 0x20) { dFlags = u32(q); q += 4; } const td = one(tf.c, tf.e, "tfdt"); let t = td ? (u8[td.c] === 1 ? u64(td.c + 4) : u32(td.c + 4)) : null; if (T.base0 === null) T.base0 = t || 0; if (t === null) t = T.next || 0; let pos = null; const i0 = T.s.length, f0 = t; for (const tr of kids(tf.c, tf.e).filter(b => b.t === "trun")) { const v = u8[tr.c], f = u32(tr.c) & 0xffffff, cnt = u32(tr.c + 4); let r = tr.c + 8, ff = null; if (f & 1) { pos = base + dv.getInt32(r); r += 4; } else if (pos === null) pos = base; if (f & 4) { ff = u32(r); r += 4; } for (let i = 0; i < cnt; i++) { let d = dDur, sz = dSize, sf = i === 0 && ff !== null ? ff : dFlags, co = 0; if (f & 0x100) { d = u32(r); r += 4; } if (f & 0x200) { sz = u32(r); r += 4; } if (f & 0x400) { sf = u32(r); r += 4; } if (f & 0x800) { co = v === 0 ? u32(r) : dv.getInt32(r); r += 4; } if (pos + sz > N) return null; T.s.push({ o: pos, z: sz, d, sync: !(sf & 0x10000), co, t }); pos += sz; t += d; } } T.next = t; (T.fr = T.fr || []).push({ i0, i1: T.s.length, t0: f0 }); } } tracks.forEach(T => { if (!T.s.length) return; const ok = T.s.map(s => s.d).filter(d => d > 0 && d < T.ts * 5).sort((a, b) => a - b), med = ok.length ? ok[ok.length >> 1] : Math.round(T.ts / 30); (T.fr || []).forEach((F, k) => { const nx = T.fr[k + 1], bad = []; let sum = 0; for (let i = F.i0; i < F.i1; i++) { const d = T.s[i].d; if (d > 0 && d < T.ts * 5) sum += d; else bad.push(i); } const n = F.i1 - F.i0, gap = nx ? nx.t0 - F.t0 : 0, span = gap > 0 && gap < n * T.ts ? gap : sum + bad.length * med; if (!n) return; for (let i = F.i0; i < F.i1; i++) { const a = F.t0 + Math.round(span * (i - F.i0) / n), z = F.t0 + Math.round(span * (i + 1 - F.i0) / n); T.s[i].t = a; T.s[i].d = Math.max(1, z - a); } }); }); const live = tracks.filter(T => T.s.length); if (!live.length) return null; const box = (t, ...parts) => { const len = 8 + parts.reduce((a, p) => a + p.length, 0), b = new Uint8Array(len), d = new DataView(b.buffer); d.setUint32(0, len); for (let i = 0; i < 4; i++) b[4 + i] = t.charCodeAt(i); let o = 8; parts.forEach(p => { b.set(p, o); o += p.length; }); return b; }; const full = (t, v, f, body) => { const h = new Uint8Array(4); h[0] = v; h[1] = (f >> 16) & 255; h[2] = (f >> 8) & 255; h[3] = f & 255; return box(t, h, body); }; const be = (...ws) => { const b = new Uint8Array(ws.length * 4), d = new DataView(b.buffer); ws.forEach((w, i) => d.setUint32(i * 4, w >>> 0)); return b; }; const be64 = x => be(Math.floor(x / 4294967296), x % 4294967296); const copy = b => u8.subarray(b.p, b.e); const ftyp = box("ftyp", new Uint8Array([105, 115, 111, 109, 0, 0, 2, 0, 105, 115, 111, 109, 105, 115, 111, 50, 97, 118, 99, 49, 109, 112, 52, 49])); let dataLen = 0; live.forEach(T => T.s.forEach(s => { dataLen += s.z; })); const big = dataLen + 16 > 4294967295; const traks = [], chunks = []; let maxDur = 0; live.forEach(T => { const durTs = T.s.reduce((a, s) => a + s.d, 0), mvDur = Math.round(durTs * mvts / T.ts); maxDur = Math.max(maxDur, mvDur); T.durTs = durTs; T.mvDur = mvDur; }); const placeholder = []; live.forEach(T => { const tk = T.tk, thd = one(tk.c, tk.e, "tkhd"), th = u8.slice(thd.p, thd.e), tdv = new DataView(th.buffer), tv = th[8]; if (tv === 1) { tdv.setUint32(8 + 4 + 24, Math.floor(T.mvDur / 4294967296)); tdv.setUint32(8 + 4 + 28, T.mvDur % 4294967296); } else tdv.setUint32(8 + 4 + 16, T.mvDur); th[11] = th[11] | 3; const mdia = one(tk.c, tk.e, "mdia"), mdh = one(mdia.c, mdia.e, "mdhd"), mh = u8.slice(mdh.p, mdh.e), mdv = new DataView(mh.buffer), mv = mh[8]; if (mv === 1) { mdv.setUint32(8 + 4 + 20, Math.floor(T.durTs / 4294967296)); mdv.setUint32(8 + 4 + 24, T.durTs % 4294967296); } else mdv.setUint32(8 + 4 + 12, T.durTs); const hdlr = copy(one(mdia.c, mdia.e, "hdlr")), minf = one(mdia.c, mdia.e, "minf"), stbl = one(minf.c, minf.e, "stbl"), stsd = copy(one(stbl.c, stbl.e, "stsd")); const minfOther = kids(minf.c, minf.e).filter(b => b.t !== "stbl").map(copy); const stts = []; T.s.forEach(s => { const l = stts[stts.length - 1]; if (l && l[1] === s.d) l[0]++; else stts.push([1, s.d]); }); const sttsB = full("stts", 0, 0, be(stts.length, ...stts.flat())); const hasCo = T.s.some(s => s.co), neg = T.s.some(s => s.co < 0), cts = []; if (hasCo) T.s.forEach(s => { const l = cts[cts.length - 1]; if (l && l[1] === s.co) l[0]++; else cts.push([1, s.co]); }); const cttsB = hasCo ? full("ctts", neg ? 1 : 0, 0, be(cts.length, ...cts.flat())) : null; const syncIdx = []; T.s.forEach((s, i) => { if (s.sync) syncIdx.push(i + 1); }); const stssB = syncIdx.length < T.s.length ? full("stss", 0, 0, be(syncIdx.length, ...syncIdx)) : null; const stszB = full("stsz", 0, 0, be(0, T.s.length, ...T.s.map(s => s.z))); const stscB = full("stsc", 0, 0, be(1, 1, T.s.length, 1)); const stcoB = big ? full("co64", 0, 0, be(1, 0xFFFFFF00 + placeholder.length, 0)) : full("stco", 0, 0, be(1, 0xFFFFFF00 + placeholder.length)); placeholder.push({ T, stcoB }); const stblB = box("stbl", ...[stsd, sttsB, cttsB, stssB, stszB, stscB, stcoB].filter(Boolean)); let elst = null; const lead = T.s[0].t; if (lead > 0) { const off = Math.round(lead * mvts / T.ts); elst = box("edts", full("elst", 0, 0, be(2, off, 0xffffffff, 0x00010000, T.mvDur, 0, 0x00010000))); } traks.push(box("trak", ...[th, elst, box("mdia", mh, hdlr, box("minf", ...minfOther, stblB))].filter(Boolean))); }); const mh = u8.slice(mvhd.p, mvhd.e), mhv = new DataView(mh.buffer); if (mh[8] === 1) { mhv.setUint32(8 + 4 + 20, Math.floor(maxDur / 4294967296)); mhv.setUint32(8 + 4 + 24, maxDur % 4294967296); } else mhv.setUint32(8 + 4 + 12, maxDur); const moovB = box("moov", mh, ...traks); const head = ftyp.length + moovB.length + (big ? 16 : 8); let off = head; placeholder.forEach(({ T }) => { T.chunkOff = off; off += T.s.reduce((a, s) => a + s.z, 0); }); const res = new Uint8Array(off), rv = new DataView(res.buffer); res.set(ftyp, 0); res.set(moovB, ftyp.length); const mb = moovB; placeholder.forEach(({ T, stcoB }) => { const at = indexOfBox(mb, stcoB); if (at < 0) throw new Error("stco"); const p = ftyp.length + at + 16; if (big) { rv.setUint32(p, Math.floor(T.chunkOff / 4294967296)); rv.setUint32(p + 4, T.chunkOff % 4294967296); } else rv.setUint32(p, T.chunkOff); }); let mp = ftyp.length + moovB.length; if (big) { rv.setUint32(mp, 1); res.set([109, 100, 97, 116], mp + 4); rv.setUint32(mp + 8, Math.floor((off - mp) / 4294967296)); rv.setUint32(mp + 12, (off - mp) % 4294967296); } else { rv.setUint32(mp, off - mp); res.set([109, 100, 97, 116], mp + 4); } let w = head; live.forEach(T => T.s.forEach(s => { res.set(u8.subarray(s.o, s.o + s.z), w); w += s.z; })); return res; function indexOfBox(hay, needle) { outer: for (let i = 0; i + needle.length <= hay.length; i++) { if (hay[i] !== needle[0] || hay[i + 4] !== needle[4] || hay[i + 5] !== needle[5]) continue; for (let j = 0; j < needle.length; j++) if (hay[i + j] !== needle[j]) continue outer; return i; } return -1; } };
  return { CFG, feat, grid, detect, framing, joints, measure, analyze, advise, adviceText, ADV, knots, mapT, phaseRate, bbox, ballTrack, flightFit, reach, mp4Audio, adtsClip, shotDate, defrag };
})();

DRAW.swing = (sec, host) => {
  const KEYS = [["addr", "站姿"], ["take", "起桿"], ["top", "頂點"], ["hit", "擊球"], ["fin", "收桿"]], RATES = [1, 0.5, 0.25], PXF = 6;
  const BONES = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24], [23, 25], [25, 27], [24, 26], [26, 28], [27, 31], [28, 32]];
  const root = h("div", "sw-wrap", host), ST = { vids: [], items: [], swings: [], samples: [], k: 0, cmp: -1, fd: 1 / 30, rate: 1, skel: false, picking: false, pl: null, pi: null, tok: { x: false } };
  window.__swing = ST;
  /* 除錯紀錄（使用者 2026-12-08：在手機上測，AI 看不到 log，像隔空抓藥）：重要的步驟、錯誤都記一行，主畫面有一顆「複製除錯紀錄」，貼給 AI 看。
     只記技術資訊（影片長度、大小、格式、每一步的結果、錯誤訊息），不記影片內容、檔名 */
  const T0 = Date.now(); ST.dbg = []; const dlog = (...a) => { try { const line = ((Date.now() - T0) / 1000).toFixed(1) + " " + a.map(x => (typeof x === "string" ? x : JSON.stringify(x))).join(" "); ST.dbg.push(line.slice(0, 400)); if (ST.dbg.length > 300) ST.dbg.splice(0, ST.dbg.length - 300); } catch (e) {} };
  /* 程式出錯也記進除錯紀錄（使用者 2026-12-09 15:14：電腦上有時候燈號全部變灰、清單沒有反白，像是畫面做到一半停了；這裡重現不了，要靠紀錄找） */
  if (!window.__swErr) { window.__swErr = 1; window.addEventListener("error", e => { try { if (!document.querySelector(".sw-wrap")) return; dlog("程式錯誤", String(e.message || e.error || "").slice(0, 160) + " @" + String(e.lineno || "") + ":" + String(e.colno || "") + " " + String(e.error && e.error.stack || "").split("\n").slice(0, 3).join(" | ").slice(0, 300)); } catch (x) {} }); window.addEventListener("unhandledrejection", e => { try { if (!document.querySelector(".sw-wrap")) return; const r = e.reason; dlog("程式錯誤（非同步）", String(r && r.message || r || "").slice(0, 160) + " " + String(r && r.stack || "").split("\n").slice(0, 3).join(" | ").slice(0, 300)); } catch (x) {} }); }
  window.addEventListener("error", e => dlog("ERROR", String(e.message || e).slice(0, 200), (e.filename || "").split("/").pop() + ":" + e.lineno)); window.addEventListener("unhandledrejection", e => dlog("REJECT", String(e.reason && (e.reason.message || e.reason) || "").slice(0, 200)));
  const dbgText = () => { const gen = (document.querySelector(".pmeta") || {}).textContent || ""; return ["mi_golf 揮桿頁除錯紀錄", new Date().toISOString(), navigator.userAgent, "畫面 " + innerWidth + "x" + innerHeight + " dpr " + devicePixelRatio + " vv " + (window.visualViewport ? Math.round(visualViewport.height) : "-") + " doc " + document.documentElement.clientHeight + " swvh " + (root.style.getPropertyValue("--swvh") || "-") + " 影片區 " + (() => { const r = stage.getBoundingClientRect(), a = root.querySelector(".sw-acts"), ar = a ? a.getBoundingClientRect() : null; return Math.round(r.top) + "–" + Math.round(r.bottom) + (ar ? " 按鍵列到 " + Math.round(ar.bottom) : ""); })() + " 捲動 " + Math.round(window.scrollY), "網站 " + gen.trim().slice(0, 120), "相機 " + JSON.stringify(ST.cam || null), "上次存檔 " + JSON.stringify(ST.lastExport || null), "影片 " + JSON.stringify(ST.vids.map(v => ({ dur: +(+v.dur).toFixed(1), fd: +(+v.fd).toFixed(4), asp: +(+v.asp).toFixed(3), size: v.file ? v.file.size : 0, type: v.file ? v.file.type : "", ms: v.scanMs }))), "揮桿 " + JSON.stringify(ST.items.filter(x => !x.whole).map(x => ({ n: x.n, hit: +x.s.keys.hit.toFixed(2), ball: x.s.ball ? x.s.ball.n : 0, loose: !!x.s.loose, chip: !!x.s.chip, shW: x.s.m && x.s.m.shW != null ? +x.s.m.shW.toFixed(2) : null, el: x.s.m && x.s.m.trailElbow != null ? Math.round(x.s.m.trailElbow) : null }))), "步驟 " + (ST.log || []).slice(-12).join(" > "), "---"].concat(ST.dbg).join("\n"); };
  const dbgCopy = async btn => { const t = dbgText(); let ok = false; try { await navigator.clipboard.writeText(t); ok = true; } catch (e) { try { const ta = document.createElement("textarea"); ta.value = t; ta.style.cssText = "position:fixed;left:0;top:0;opacity:0"; document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); ta.remove(); } catch (e2) {} } const o = btn.textContent; btn.textContent = ok ? "已複製，貼給 AI" : "複製失敗"; setTimeout(() => { btn.textContent = o; }, 2500); };
  ST.dbgText = dbgText;
  /* 線的粗細照「看得到的寬度」ref 算，不照放大後整張畫格的寬度：放大到人的時候整張畫格比畫面寬好幾倍，照它算線會粗成一片、看起來糊（使用者 2026-12-10 09:25） */ const skelPaint = (g, lm, x, y, W, H, ref) => { const lw = Math.max(2, (ref || W) / 130); g.lineCap = "round"; g.lineWidth = lw; g.strokeStyle = "#4ade80"; BONES.forEach(([a, b]) => { if ((lm[a].visibility || 0) < 0.3 || (lm[b].visibility || 0) < 0.3) return; g.beginPath(); g.moveTo(x + lm[a].x * W, y + lm[a].y * H); g.lineTo(x + lm[b].x * W, y + lm[b].y * H); g.stroke(); });
    const sm = [(lm[11].x + lm[12].x) / 2, (lm[11].y + lm[12].y) / 2], hm = [(lm[23].x + lm[24].x) / 2, (lm[23].y + lm[24].y) / 2]; g.strokeStyle = "#ffd23f"; g.lineWidth = lw * 1.3; g.beginPath(); g.moveTo(x + sm[0] * W, y + sm[1] * H); g.lineTo(x + hm[0] * W, y + hm[1] * H); g.stroke();
    g.fillStyle = "#fff"; [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28].forEach(i => { if ((lm[i].visibility || 0) < 0.3) return; g.beginPath(); g.arc(x + lm[i].x * W, y + lm[i].y * H, lw * 1.1, 0, 7); g.fill(); }); };
  const fmt = t => { t = Math.max(0, t); const m = Math.floor(t / 60), s = Math.floor(t % 60); return m + ":" + String(s).padStart(2, "0"); };
  /* 球的軌跡：紅線，跟著時間長出來；起點是沿著一開始的方向延伸到地面的那一點。
     線要粗、起點最粗越遠越細（使用者 2026-12-09 23:27，參考別的 App：手機畫面小、戶外背景雜，細線看不到；越遠越細也有遠近感），寬度照整條線的長度算，長出來的時候不會變。
     看得到落地的那一桿另外畫「地面軌跡」：從起點到落點的一條直線（使用者 2026-12-10 09:10：地上的投影應該是直線），看得出往左還是往右。
     跟著時間長出去，長到哪裡用地平線、起點、落點換算（距離照時間平均增加，遠的地方在畫面上走得慢）。現在畫成淺灰的實線（2026-12-11），紅線剛打出去那一段由淡變紅 */
  /* 揮桿平面的兩條白線（使用者 2026-12-11 04:32、04:44 參考別的 App：上桿、下桿時看桿子在不在這兩條線之間）：照站姿那一格，從球拉兩條線，
     一條經過雙手（桿身的角度），一條經過肩膀。開著「分析」時整段都畫，播放時看得到桿子跑到哪裡。不用認出球桿，只用骨架和球的位置。
     球的位置：找球時找到「不見了的那一顆」（src ball／tee）就用它；不然從雙手沿著一般桿身的角度（畫面上和地面約 50°）往下到腳踝的高度估。正面拍的影片不畫（看不出平面） */
  const planePaint = (g, S, W, H, ref) => { const j = S && S.pose && S.pose.addr; if (!j || !j.lw || !j.ls || !j.lh || !j.la || (S.m && S.m.shW != null && S.m.shW > SWING.ADV.face)) return 0;
    const P = n => [j[n][0] * W, j[n][1] * H], mid = (a, b) => [(P(a)[0] + P(b)[0]) / 2, (P(a)[1] + P(b)[1]) / 2], Hd = mid("lw", "rw"), Sh = mid("ls", "rs"), Hp = mid("lh", "rh"), An = mid("la", "ra"), B = S.ball, o = B && B.o && /ball|tee/.test(B.src || "") ? B.o : null;
    let b; if (o && o.x > 0 && o.x < 1 && o.y > 0 && o.y < 1) b = [o.x * W, o.y * H]; else { const side = Math.sign(Hd[0] - Hp[0]) || 1, dy = An[1] - Hd[1]; if (dy < 0.05 * H) return 0; b = [Hd[0] + side * dy / Math.tan(50 * Math.PI / 180), An[1] - 0.01 * H]; }
    if (b[0] < 0 || b[0] > W || b[1] < 0.3 * H || b[1] > H) return 0; const lw = Math.max(2, (ref || W) / 170), far = q => { const dx = q[0] - b[0], dy = q[1] - b[1], L = Math.hypot(dx, dy) || 1, k = 3 * Math.hypot(W, H) / L; return [b[0] + dx * k, b[1] + dy * k]; };
    g.save(); g.lineCap = "round"; g.setLineDash([]); [Hd, Sh].forEach(q => { const e = far(q); for (let pass = 0; pass < 2; pass++) { g.strokeStyle = pass ? "rgba(255,255,255,.85)" : "rgba(0,0,0,.3)"; g.lineWidth = pass ? lw : lw + 2; g.beginPath(); g.moveTo(b[0], b[1]); g.lineTo(e[0], e[1]); g.stroke(); } }); g.restore(); return 2; };
  const ballPaint = (g, B, t, x, y, W, H, ref) => { if (!B || !B.pts || B.pts.length < 2) return 0; const P0 = B.pts, f0 = Math.max(0.03, (P0[P0.length - 1].t - P0[0].t) / (P0.length - 1) || 0.033), P = (B.o ? [{ t: P0[0].t - f0, x: B.o.x, y: B.o.y }] : []).concat(P0); if (t < P[0].t) return 0;
    const Q = []; { const ad = (q, e) => Q.push({ t: q.t, x: x + q.x * W, y: y + q.y * H, e }); ad(P[0], 0); for (let i = 1; i < P.length - 1; i++) { const a = Q[Q.length - 1], c = { t: P[i].t, x: x + P[i].x * W, y: y + P[i].y * H }, m = { t: (P[i].t + P[i + 1].t) / 2, x: x + (P[i].x + P[i + 1].x) / 2 * W, y: y + (P[i].y + P[i + 1].y) / 2 * H }; for (let k = 1; k <= 4; k++) { const u = k / 4, v = 1 - u; Q.push({ t: a.t * v * v + 2 * c.t * u * v + m.t * u * u, x: a.x * v * v + 2 * c.x * u * v + m.x * u * u, y: a.y * v * v + 2 * c.y * u * v + m.y * u * u, e: P[i + 1].e ? 1 : 0 }); } } ad(P[P.length - 1], P[P.length - 1].e ? 1 : 0); }
    const len = [0]; for (let i = 1; i < Q.length; i++) len.push(len[i - 1] + Math.hypot(Q[i].x - Q[i - 1].x, Q[i].y - Q[i - 1].y)); const tot = len[len.length - 1] || 1, lw0 = Math.max(5, (ref || W) / 48), wAt = s2 => lw0 * (1 - 0.68 * Math.min(1, s2 / tot));
    let n = 0; while (n < Q.length && Q[n].t <= t) n++; const L = Q.slice(0, n); if (n < Q.length && n > 0) { const a = Q[n - 1], b = Q[n], k = (t - a.t) / ((b.t - a.t) || 1); L.push({ t, x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, e: b.e }); len[L.length - 1] = len[n - 1] + Math.hypot(L[L.length - 1].x - a.x, L[L.length - 1].y - a.y); }
    if (L.length < 2) return 0;
    /* 一段一段畫，每一段用自己的寬度；dash(i) 為真的那一段是虛線（估的） */
    /* af(i)：那一段的透明度（不給就是 1）；半透明的那幾段用平頭，圓頭疊在一起會一顆一顆變深 */ const strokeTaper = (A, wf, col, out, dash, af) => { for (let pass = 0; pass < 2; pass++) for (let i = 1; i < A.length; i++) { if (dash && dash(i)) continue; const w = wf(i), a = af ? af(i) : 1; g.globalAlpha = a; g.lineCap = a < 0.99 ? "butt" : "round"; g.strokeStyle = pass ? col : out; g.lineWidth = pass ? w : w + Math.max(2, w * 0.35); g.beginPath(); g.moveTo(A[i - 1].x, A[i - 1].y); g.lineTo(A[i].x, A[i].y); g.stroke(); } g.globalAlpha = 1; g.lineCap = "round"; };
    g.save(); g.lineCap = "round"; g.lineJoin = "round"; g.setLineDash([]);
    const last = P[P.length - 1]; if (B.gnd && last.e && B.gnd.y0 > B.gnd.hor) { const yh = y + B.gnd.hor * H, y0 = y + B.gnd.y0 * H, yL = y + last.y * H, r = (y0 - yh) / Math.max(1, yL - yh), tL = last.t, t0 = P[0].t;
      if (r > 1 && r < 60 && tL > t0) { const U = L.map(q => Math.max(0, Math.min(1, (q.t - t0) / (tL - t0)))), xs = L[0].x, xL = x + last.x * W, G = L.map((q, i) => { const gy = yh + (y0 - yh) / (1 + (r - 1) * U[i]), f = (y0 - gy) / Math.max(1, y0 - yL); return { x: xs + (xL - xs) * f, y: gy }; }), LG = [0]; for (let i = 1; i < G.length; i++) LG.push(LG[i - 1] + Math.hypot(G[i].x - G[i - 1].x, G[i].y - G[i - 1].y)); /* 地面軌跡（使用者 2026-12-10 16:44：虛線看不清楚；2026-12-11 04:28 參考別的 App 改成灰色）：粗的淺灰實線、越遠越細，外面一圈淡淡的深色邊，草地、打擊墊上都看得到，跟著時間長出去 */ const gw = i => lw0 * 0.6 * (1 - 0.5 * U[i]); strokeTaper(G, gw, "rgba(205,205,205,.9)", "rgba(0,0,0,.3)", () => false); } }
    /* 估的那一段也畫實線（使用者 2026-12-10 18:41：虛線看起來斷斷續續，實線沒問題） */ /* 剛打出去那一段由淡變紅（使用者 2026-12-11 04:28 參考別的 App：球剛被打到最快，顏色淡，之後才是清楚的紅線）：透明度從 0.12 照長度慢慢加到 1，前四分之一的長度（最少 0.06 個畫面寬）走完 */ const fadeL = Math.max(0.25 * tot, 0.06 * (ref || W)), fa = i => { const u = Math.min(1, len[i] / fadeL); return 0.12 + 0.88 * u * u * (3 - 2 * u); }; strokeTaper(L, i => wAt(len[i]), "#ff3b30", "rgba(0,0,0,.35)", () => false, fa); g.restore(); return L.length; };
  /* 聲音（使用者 2026-12-08：存出來的影片一定要有聲音、要大聲一點；20:00 回報 iPhone 上存出來沒聲音或跑調）：
     平常播放用影片自己的聲音，不經過任何處理（音高一定對）。存檔是把畫布錄下來，畫布沒有聲音，所以把原始檔的聲音整段解碼出來（瀏覽器會自己換算取樣率），
     存檔時和畫面同時播進一條音軌，放大 `swing_cfg.gain` 倍（預設 3）後接限幅器。不再把影片元件接進 WebAudio（iPhone 上會沒聲音、音高不對） */
  const CFG_GAIN = () => (SWING.CFG.gain == null ? 3 : +SWING.CFG.gain); let actx = null;
  const TYPES_A = ["video/mp4;codecs=avc1.42E01E,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];
  const audioCtx = () => { try { const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return null; actx = actx || new AC(); if (actx.state === "suspended") actx.resume().catch(() => {}); return actx; } catch (e) { return null; } };
  /* iPhone（WebKit）的 decodeAudioData 解不了 mov／mp4 影片檔（使用者 2026-12-08 21:46 的除錯紀錄：聲音解碼失敗 null）。
     所以自己從檔案裡把那一桿的 AAC 聲音挑出來（只讀索引和那幾秒，不用把整個檔案讀進記憶體），包成 .aac 再解碼。不是 mov／mp4、或不是 AAC，才退回整段解碼 */
  const moovOf = async file => { let p = 0; for (let k = 0; k < 200 && p + 8 <= file.size; k++) { const hb = new Uint8Array(await file.slice(p, Math.min(file.size, p + 16)).arrayBuffer()); if (hb.length < 8) break; let sz = ((hb[0] << 24) | (hb[1] << 16) | (hb[2] << 8) | hb[3]) >>> 0; const ty = String.fromCharCode(hb[4], hb[5], hb[6], hb[7]); if (sz === 1 && hb.length >= 16) sz = (((hb[8] << 24) | (hb[9] << 16) | (hb[10] << 8) | hb[11]) >>> 0) * 4294967296 + (((hb[12] << 24) | (hb[13] << 16) | (hb[14] << 8) | hb[15]) >>> 0); else if (sz === 0) sz = file.size - p; if (!/^[a-zA-Z0-9 ]{4}$/.test(ty) || sz < 8) return null; if (ty === "moov") return sz > 80e6 ? null : new Uint8Array(await file.slice(p, p + sz).arrayBuffer()); p += sz; } return null; };
  /* 分段的 MP4（iPhone 網頁錄影、從錄影保險救回來的、存下的整段錄影）先重排成一般的 MP4 再開；檔案太大（超過 600 MB）或重排失敗就照原樣開 */
  const unfrag = async file => { try { if (!/mp4|quicktime|mov/i.test((file.type || "") + (file.name || "")) || file.size > 600e6) return file; const mv = await moovOf(file); if (!mv) return file; let mvex = false; for (let i = 8; i + 4 <= mv.length; i++) if (mv[i] === 109 && mv[i + 1] === 118 && mv[i + 2] === 101 && mv[i + 3] === 120) { mvex = true; break; } if (!mvex) return file; const t0 = performance.now(), out = SWING.defrag(new Uint8Array(await file.arrayBuffer())); if (!out) { dlog("重建影片", { ok: false, why: "讀不懂" }); return file; } const f = new File([out], (file.name || "camera.mp4").replace(/\.\w+$/, "") + ".mp4", { type: "video/mp4", lastModified: file.lastModified || Date.now() }); dlog("重建影片", { ok: true, in: file.size, out: f.size, ms: Math.round(performance.now() - t0) }); return f; } catch (e) { dlog("重建影片", { ok: false, why: String(e && e.message || e).slice(0, 80) }); return file; } };
  const aacIndex = V => V.aacP || (V.aacP = (async () => { try { const mv = V.file && await moovOf(V.file); if (!mv) return { err: "不是 mov／mp4" }; return SWING.mp4Audio(mv); } catch (e) { return { err: "讀不到索引 " + String(e && e.message || e).slice(0, 60) }; } })().then(A => { dlog("聲音索引", A.err ? A.err : { n: A.n, rate: A.rate, ch: A.ch, obj: A.obj, dur: +A.dur.toFixed(1) }); return A; }));
  const decodeBytes = (c, ab) => new Promise((res, rej) => { try { const pr = c.decodeAudioData(ab, res, e => rej(e || new Error("解碼失敗"))); if (pr && pr.then) pr.then(res, e => rej(e || new Error("解碼失敗"))); } catch (e) { rej(e); } });
  const clipAudio = async (V, S) => { const c = audioCtx(); if (!c) return { why: "這個瀏覽器不能處理聲音" }; const A = await aacIndex(V); if (!A.err) { try { const cl = await SWING.adtsClip(A, S.t0 - 0.2, S.t1 + 0.2, async (a, z) => new Uint8Array(await V.file.slice(a, z).arrayBuffer())); if (cl) { const buf = await decodeBytes(c, cl.bytes.buffer); dlog("聲音片段", { t0: +cl.t0.toFixed(2), frames: cl.frames, sec: +buf.duration.toFixed(2), rate: buf.sampleRate, ctx: c.sampleRate }); return { buf, t0: cl.t0 }; } } catch (e) { dlog("聲音片段解碼失敗", String(e && (e.name + " " + e.message) || e)); } }
    const r = await decodeAudio(V); return r.buf ? { buf: r.buf, t0: 0 } : { why: A.err && A.err !== "不是 mov／mp4" ? "聲音讀不出來（" + A.err + "）" : r.why }; };
  const decodeAudio = V => { if (V.abufP) return V.abufP; V.abufP = (async () => { const c = audioCtx(); if (!c || !V.file) return { why: "這個瀏覽器不能處理聲音" }; if (V.file.size > 700e6) return { why: "影片太大，沒有處理聲音" }; try { const ab = await V.file.arrayBuffer(), buf = await new Promise((res, rej) => { const pr = c.decodeAudioData(ab, res, rej); if (pr && pr.then) pr.then(res, rej); }); return buf && buf.length ? { buf } : { why: "這段影片沒有聲音" }; } catch (e) { dlog("聲音解碼失敗", String(e && (e.name + " " + e.message) || e)); return { why: "這段影片沒有聲音，或聲音讀不出來" }; } })(); V.abufP.then(r => dlog("聲音解碼", r.buf ? { sec: +r.buf.duration.toFixed(1), rate: r.buf.sampleRate, ch: r.buf.numberOfChannels, ctx: actx && actx.sampleRate, state: actx && actx.state } : r.why)); return V.abufP; };
  /* 存出去的影片右下角標上第幾桿（使用者 2026-12-08：連續好幾段，要看得出這是哪一桿）：大的白字、黑邊 */
  /* 左下角小字：這一桿是什麼時候打的（日期在上、時間在下，和右下角的大號碼底線對齊；字比號碼小很多，不搶眼） */
  const fmtWhen = ms => { const d = new Date(ms), z = n => String(n).padStart(2, "0"); return [`${d.getFullYear()}/${z(d.getMonth() + 1)}/${z(d.getDate())}`, `${z(d.getHours())}:${z(d.getMinutes())}:${z(d.getSeconds())}`]; };
  const whenPaint = (g, ms, x, y, W, H) => { if (!ms) return 0; const big = Math.round(Math.min(W, H) * 0.16), pad = Math.round(big * 0.3), fs = Math.max(11, Math.round(Math.min(W, H) * 0.042)), L = fmtWhen(ms); g.save(); g.font = `700 ${fs}px system-ui,-apple-system,sans-serif`; g.textAlign = "left"; g.textBaseline = "alphabetic"; g.lineJoin = "round"; g.lineWidth = Math.max(2, fs * 0.22); g.strokeStyle = "rgba(0,0,0,.7)"; g.fillStyle = "rgba(255,255,255,.92)";
    const bx = x + Math.round(pad * 0.8), by = y + H - pad; [[L[0], by - Math.round(fs * 1.25)], [L[1], by]].forEach(([t, yy]) => { g.strokeText(t, bx, yy); g.fillText(t, bx, yy); }); g.restore(); return 1; };
  const shotAt = it => (it && it.v && it.v.when ? it.v.when + Math.round(1000 * (it.whole || !it.s.keys ? it.s.t0 : it.s.keys.hit)) : 0);
  const numPaint = (g, n, x, y, W, H, it) => { if (it && whenPaint(g, shotAt(it), x, y, W, H)) numPaint.ts = (numPaint.ts || 0) + 1; if (!n) return 0; const fs = Math.round(Math.min(W, H) * 0.16), pad = Math.round(fs * 0.3); g.save(); g.font = `900 ${fs}px system-ui,-apple-system,sans-serif`; g.textAlign = "right"; g.textBaseline = "alphabetic"; g.lineJoin = "round"; g.lineWidth = Math.max(3, fs * 0.14); g.strokeStyle = "rgba(0,0,0,.75)"; g.strokeText(String(n), x + W - pad, y + H - pad); g.fillStyle = "#fff"; g.fillText(String(n), x + W - pad, y + H - pad); g.restore(); return 1; };
  /* 放大和存檔不要讓人塞滿畫面（使用者 2026-12-08 22:11、2026-12-10 12:28：人太大有壓迫感，人佔畫面高度三分之一就夠）：範圍的高度是人的 3 倍（`swing_cfg.cropPad`），多出來的四分之三放在上面（`swing_cfg.cropSky`）；原本的影片裡人就比較大時，最多退到整個畫面 */
  const PAD = () => (SWING.CFG.cropPad > 1 ? +SWING.CFG.cropPad : 3), SKY = () => (SWING.CFG.cropSky >= 0.5 && SWING.CFG.cropSky <= 1 ? +SWING.CFG.cropSky : 0.75);
  /* 有抓到球的那一桿，放大和存檔的範圍要把軌跡包進來（人會小一點，但是看得到球飛出去） */
  const vboxOf = S => { const b = S.box; if (!b || !S.ball) return b; const P = S.ball.pts.concat(S.ball.o ? [S.ball.o] : []), xs = P.map(q => q.x), ys = P.map(q => q.y); return [Math.max(0, Math.min(b[0], Math.min(...xs) - 0.05)), Math.min(1, Math.max(b[1], Math.max(...xs) + 0.05)), Math.max(0, Math.min(b[2], Math.min(...ys) - 0.03)), Math.min(1, Math.max(b[3], Math.max(...ys) + 0.02))]; };
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const within = (p, ms) => Promise.race([p, new Promise((_, rej) => setTimeout(() => rej(new Error("等太久（" + Math.round(ms / 1000) + " 秒）")), ms))]);
  const base = new URL("vendor/mediapipe/", location.href).href;
  /* 手機上影片的高度要照「現在真的看得到的高度」算（使用者 2026-12-08 23:55：存檔回來之後影片變得太高，下面的按鍵被擠到畫面外、按不到）。
     iPhone 從分享選單回來時，CSS 的 100dvh 有時會變成整個螢幕的高度；改成自己量（視窗、可視範圍、文件三個取最小），每次畫面變動、回到網頁、重畫時都重量一次 */
  const fitVh = () => { try { const vv = window.visualViewport, hs = [window.innerHeight, vv && vv.height, document.documentElement.clientHeight].filter(x => x > 200), hgt = hs.length ? Math.min(...hs) : 0; if (hgt) root.style.setProperty("--swvh", Math.round(hgt) + "px"); } catch (e) {} };
  fitVh(); ["resize", "orientationchange", "pageshow", "focus"].forEach(ev => window.addEventListener(ev, () => setTimeout(fitVh, 60))); document.addEventListener("visibilitychange", () => setTimeout(fitVh, 120)); try { window.visualViewport && window.visualViewport.addEventListener("resize", fitVh); } catch (e) {} ST.fitVh = fitVh;
  const picker = h("input", "", root); picker.type = "file"; picker.accept = "video/*"; picker.style.display = "none";
  /* 選完影片到網頁拿到檔案之間，iPhone 要先把影片從相簿準備好（從 iCloud 下載、轉檔），影片越長越久，這段時間網頁什麼都不知道，畫面還停在主畫面，看起來可以再選別的（使用者 2026-12-09 11:54）。
     所以按了「選影片」、回到網頁之後還沒拿到檔案，就蓋一層「正在讀取影片」，主畫面的鍵都按不到；拿到檔案、取消選擇（cancel）、按「取消」才拿掉。按了「取消」之後才到的檔案不用 */
  const PW = { on: false, t: 0, ov: null, tm: 0, drop: false };
  const pwHide = () => { clearTimeout(PW.tm); if (PW.ov) { PW.ov.remove(); PW.ov = null; } };
  const pwShow = () => { if (!PW.on || PW.ov) return; PW.ov = h("div", "sw-pwait", root); h("b", "", PW.ov, "正在讀取影片…"); h("small", "", PW.ov, "手機正在準備檔案，影片越長越久"); const c = h("button", "sw-cxl", PW.ov, "取消"); c.type = "button"; c.addEventListener("click", () => { PW.on = false; PW.drop = true; pwHide(); dlog("選影片等待", { cancel: Math.round(performance.now() - PW.t) }); }); };
  const pick = () => { PW.on = true; PW.drop = false; PW.t = performance.now(); pwHide(); picker.click(); };
  const pwBack = () => { if (!PW.on || PW.ov || document.visibilityState === "hidden") return; clearTimeout(PW.tm); PW.tm = setTimeout(pwShow, 600); };
  window.addEventListener("focus", pwBack); document.addEventListener("visibilitychange", pwBack); picker.addEventListener("cancel", () => { PW.on = false; pwHide(); });
  setInterval(() => { if (PW.on && performance.now() - PW.t > 180000) { PW.on = false; pwHide(); } }, 5000);
  const stage = h("div", "sw-stage", root), panel = h("div", "sw-panel", root), sheet = h("div", "sw-sheet", root); sheet.style.display = "none";
  /* 影片上疊了詳細、選單、進度框時，用 class 標在 stage 上（原本用 CSS 的 :has，有的瀏覽器拿掉疊層後沒有重算，播放列一直藏著；使用者 2026-12-10 12:15 電腦版剛進回看看不到播放鍵） */
  const xMark = () => { stage.classList.toggle("x-full", !!stage.querySelector(".sw-full")); stage.classList.toggle("x-menu", !!stage.querySelector(".sw-menu")); stage.classList.toggle("x-ov", !!stage.querySelector(".sw-ov")); };
  try { new MutationObserver(xMark).observe(stage, { childList: true }); } catch (e) {}

  /* ---- 姿勢模型：第一次用到才載入。掃影片用連續模式（會追蹤上一格），畫骨架用單張模式（兩支影片交替也不會互相干擾） ---- */
  let MOD = null, MODEL = ""; try { MODEL = localStorage.getItem("__swing_model") || ""; } catch (e) {}
  const make = async (mode, delegate) => { MOD = MOD || await import(base + "vision_bundle.mjs"); return MOD.PoseLandmarker.createFromOptions({ wasmLoaderPath: base + "vision_wasm_internal.js", wasmBinaryPath: base + "vision_wasm_internal.wasm" }, { baseOptions: { modelAssetPath: base + (MODEL || sec.data.model || "pose_landmarker_lite.task"), delegate }, runningMode: mode, numPoses: 1 }); };
  const loadPose0 = async () => { if (ST.pl) return ST.pl; let force = ""; try { force = localStorage.getItem("__swing_delegate") || ""; } catch (e) {}
    if (force === "CPU" || ST.delegate === "CPU") { ST.pl = await make("VIDEO", "CPU"); ST.delegate = "CPU"; return ST.pl; }
    try { ST.pl = await make("VIDEO", "GPU"); ST.delegate = "GPU"; } catch (e) { ST.pl = await make("VIDEO", "CPU"); ST.delegate = "CPU"; } return ST.pl; };
  /* 兩個模型都只載一次；同時有好幾個地方要用（一打開頁面的預載、分析、骨架）時共用同一個載入，不會載兩份 */
  const loadPose = () => ST.pl ? Promise.resolve(ST.pl) : (ST.plP = ST.plP || loadPose0().finally(() => { ST.plP = null; }));
  const loadImg = () => ST.pi ? Promise.resolve(ST.pi) : (ST.piP = ST.piP || (() => { const del = ST.delegate || "GPU"; return within(make("IMAGE", del), 20000).then(p => { ST.pi = p; ST.piDel = del; return p; }); })().finally(() => { ST.piP = null; }));
  let ts = 0; const small = document.createElement("canvas"), sctx = small.getContext("2d");
  const shrink = video => { const vw = video.videoWidth || 9, vh = video.videoHeight || 16, k = Math.min(1, 480 / Math.max(vw, vh)), w = Math.max(2, Math.round(vw * k)), hh = Math.max(2, Math.round(vh * k)); if (small.width !== w || small.height !== hh) { small.width = w; small.height = hh; } sctx.drawImage(video, 0, 0, w, hh); return vw / vh; };
  const poseFull = (video, t) => { let r, asp; const t1 = performance.now(); try { asp = shrink(video); const t2 = performance.now(); ST.dDraw = ST.dDraw ? ST.dDraw * 0.9 + (t2 - t1) * 0.1 : t2 - t1; ts += 40; r = ST.pl.detectForVideo(small, ts); } catch (e) { return null; } const d = performance.now() - t1; ST.dms = ST.dms ? ST.dms * 0.9 + d * 0.1 : d;
    const lm = r && r.landmarks && r.landmarks[0], f = lm ? SWING.feat(lm, t, asp) : null; if (f) f.j = SWING.joints(lm); return f; };
  const poseAt = (video, t) => { const f = poseFull(video, t); if (f) delete f.j; return f; };
  /* 校正和分析用單張模式：每一格各算各的，不受前後畫格影響，同一段影片每次結果才會一樣 */
  /* 人在畫面裡小的時候（站得遠），整張縮小後手腳只剩幾個點，角度量不準：先照人的範圍裁出來、放大到 480 再辨識，關節座標再換回整張畫面的比例 */
  const shrinkBox = (video, bx) => { const vw = video.videoWidth || 9, vh = video.videoHeight || 16; if (!bx || bx[3] - bx[2] > 0.72) return { asp: shrink(video), map: null };
    const mx = (bx[1] - bx[0]) * 0.12, my = (bx[3] - bx[2]) * 0.06, x0 = Math.max(0, bx[0] - mx) * vw, x1 = Math.min(1, bx[1] + mx) * vw, y0 = Math.max(0, bx[2] - my) * vh, y1 = Math.min(1, bx[3] + my) * vh, sw = Math.max(8, x1 - x0), sh = Math.max(8, y1 - y0), k = Math.min(2, 480 / Math.max(sw, sh)), w = Math.max(2, Math.round(sw * k)), hh = Math.max(2, Math.round(sh * k));
    if (small.width !== w || small.height !== hh) { small.width = w; small.height = hh; } sctx.drawImage(video, x0, y0, sw, sh, 0, 0, w, hh); return { asp: vw / vh, map: p => ({ x: (x0 + p.x * sw) / vw, y: (y0 + p.y * sh) / vh, z: p.z, visibility: p.visibility }) }; };
  const poseStill = (video, t, bx) => { if (!ST.pi) return poseFull(video, t); let r, c; try { c = shrinkBox(video, bx); r = ST.pi.detect(small); } catch (e) { return null; } let lm = r && r.landmarks && r.landmarks[0]; if (lm && c.map) lm = lm.map(c.map); const f = lm ? SWING.feat(lm, t, c.asp) : null; if (f) f.j = SWING.joints(lm); return f; };
  const lmNow = video => { try { shrink(video); const r = ST.pi.detect(small); return (r && r.landmarks && r.landmarks[0]) || null; } catch (e) { return null; } };
  const poseImg = async video => { if (!ST.pi) { try { await loadImg(); } catch (e) { return null; } } try { shrink(video); const r = ST.pi.detect(small); return (r && r.landmarks && r.landmarks[0]) || null; } catch (e) { return null; } };

  const seekTo = (video, t) => new Promise(res => {
    let done = false; const fin = () => { if (done) return; done = true; video.removeEventListener("seeked", fin); res(); };
    video.addEventListener("seeked", fin); setTimeout(() => { if (!done && !document.hidden) video.__to = (video.__to || 0) + 1; fin(); }, 2500);
    try { video.currentTime = Math.max(0, Math.min(t, (video.duration || t) - 0.001)); } catch (e) { fin(); }
  });
  const frameShown = video => new Promise(res => { if (!video.requestVideoFrameCallback) return res(true); let done = false; video.requestVideoFrameCallback(() => { if (!done) { done = true; res(true); } }); setTimeout(() => { if (!done) { done = true; res(false); } }, 300); });
  const frameReady = video => new Promise(res => { let done = false; const fin = () => { if (!done) { done = true; res(); } }; if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(fin); setTimeout(fin, 70); });

  /* ---- 掃過整段影片：邊播邊取畫格（比一格一格跳快很多），播放速度看這支裝置算得多快自動調整 ---- */
  const scan = (video, tok, onProg, forceSeek) => new Promise(resolve => {
    const samples = [], dur = Math.min(video.duration, video.__dur || Infinity), C = SWING.CFG; let lastFrame = performance.now(), dEMA = 0, rate = 1, ended = false, lastT = -1, seekMode = !!forceSeek || !video.requestVideoFrameCallback, frames = 0, minDt = 9, wasStuck = false;
    const q0 = video.getVideoPlaybackQuality ? video.getVideoPlaybackQuality().totalVideoFrames : 0;
    const finish = () => { if (ended) return; ended = true; clearInterval(wd); video.pause(); video.removeEventListener("ended", finish);
      let fd = 0; const q1 = video.getVideoPlaybackQuality ? video.getVideoPlaybackQuality().totalVideoFrames : 0, span = lastT;
      if (!forceSeek && q1 - q0 > 30 && span > 1) { const fps = (q1 - q0) / span; if (fps >= 20 && fps <= 250) fd = 1 / fps; }
      if (!fd && minDt < 0.06 && minDt > 0.003) fd = minDt;
      resolve({ samples, fd: fd || 1 / 30, frames, stuck: wasStuck, rate: +rate.toFixed(2), ms1: +dEMA.toFixed(1), dense: nDense, idle: nIdle, need: nIdle ? secD * (C.hzScan || C.hz) + secI * C.hzIdle : 0 }); };
    /* 短片（存出去的一桿、剪好的片段，沒有站很久的部分）不分快慢，整段照 hz 細看：v127 對 5.5 秒的一桿只取到 37 格，選進來比較時找不到揮桿 */ const adapt = !(dur > 0 && dur <= (C.cmpMax || 8) + 4), hzD = adapt ? (C.hzScan || C.hz) : C.hz; let lastAct = -9, prevH = null, dense = true, nDense = 0, nIdle = 0, secD = 0, secI = 0; const setRate = () => { if (!dEMA) return; const want = dense ? Math.max(0.2, Math.min(C.rateMax || 3, 1000 / (dEMA * hzD * 1.15))) : Math.max(0.5, Math.min(C.rateIdle || 4, 1000 / (dEMA * (C.hzIdle || C.hz) * 1.15))); if (Math.abs(want - rate) / rate > 0.12) { rate = want; try { video.playbackRate = rate; } catch (e) {} } };
    const push = t => { const t1 = performance.now(), f = poseAt(video, t), d = performance.now() - t1;
      if (!seekMode && adapt && C.hzIdle && C.hzIdle < hzD) { if (f && (f.h > C.actH || (prevH != null && Math.abs(f.h - prevH) > C.actDh))) lastAct = t; prevH = f ? f.h : null; const dn = t - lastAct < C.actHold; if (dn !== dense) { dense = dn; setRate(); } if (lastT >= 0 && t > lastT && t - lastT < 1) { if (dense) secD += t - lastT; else secI += t - lastT; } if (dense) nDense++; else nIdle++; } dEMA = dEMA ? dEMA * 0.8 + d * 0.2 : d; if (lastT >= 0 && t > lastT) minDt = Math.min(minDt, t - lastT); lastT = t; frames++; samples.push(f); lastFrame = performance.now(); onProg(dur ? t / dur : 0, samples); };
    /* iPhone 上邊播邊取畫格時，影片還在播、畫格回呼卻斷了（使用者 2026-12-09 兩段錄影都在 12.4 秒停住，改一格一格跳之後 iPhone 跳完不換畫面，一桿都找不到）：回呼用編號串起來，斷了就重接、從停住的地方接著播，接三次都不行才一格一格跳 */
    let chain = 0, resumes = 0; const hook = () => { const id = ++chain; video.requestVideoFrameCallback((n, m) => onFrame(n, m, id)); };
    const onFrame = (now, meta, id) => { if (ended || tok.x || seekMode || id !== chain) return; const t = meta && meta.mediaTime != null ? meta.mediaTime : video.currentTime;
      if (t !== lastT) push(t);
      if (frames % 20 === 0 && dEMA) setRate();
      hook(); };
    /* 一格一格跳也不能無限跑（使用者 2026-12-09 11:58：相機錄的一段卡在「找揮桿 0%」）：跳了 8 次畫面時間都沒動、或整段花超過影片長度的 8 倍＋60 秒，就用已經掃到的收尾，不要卡住 */
    const stepScan = async () => { seekMode = true; video.pause(); dlog("一格一格掃", { from: +Math.max(0, lastT).toFixed(2), dur: +(+dur).toFixed(2), frames }); const tS = performance.now(); let t = lastT < 0 ? 0 : lastT + 1 / C.hz, stuck = 0, prev = -1, nudge = 0; while (!ended && !tok.x && t < dur) { await seekTo(video, t); if (!(await frameShown(video))) { nudge++; try { await Promise.race([video.play(), sleep(800)]); } catch (e) {} video.pause(); await seekTo(video, t); await frameShown(video); } const ct = video.currentTime; stuck = Math.abs(ct - prev) < 1e-4 ? stuck + 1 : 0; prev = ct; if (stuck >= 8 || performance.now() - tS > (dur * 8 + 60) * 1000) { wasStuck = true; dlog("掃描卡住", { t: +t.toFixed(2), ct: +ct.toFixed(2), dur: +(+dur).toFixed(2), frames, stuck }); break; } push(t); t += 1 / C.hz; } if (nudge) dlog("跳完沒換畫面", { n: nudge }); finish(); };
    const wd = setInterval(() => { if (ended) return; if (tok.x) return finish(); if (seekMode) return; const idle = performance.now() - lastFrame;
      if (video.ended || (dur && video.currentTime >= dur - 0.05) || (dur && lastT >= dur - 0.7 && idle > 1500)) return finish();
      if (document.hidden) { lastFrame = performance.now(); return; }
      if (idle > 2500 && video.paused) video.play().catch(() => {});
      if (idle > 2500 && !video.paused && video.currentTime > lastT + 0.5) { dlog("畫格回呼斷了", { t: +lastT.toFixed(2), ct: +video.currentTime.toFixed(2), rate: +rate.toFixed(2), frames }); video.pause(); seekTo(video, Math.max(0, lastT) + 0.01).then(() => { if (ended || seekMode) return; lastFrame = performance.now(); hook(); video.play().catch(() => {}); }); lastFrame = performance.now(); return; }
      if (idle > 7000) { if (resumes < 3) { resumes++; dlog("掃描停住", { t: +lastT.toFixed(2), ct: +video.currentTime.toFixed(2), paused: video.paused, rs: video.readyState, ns: video.networkState, err: video.error ? video.error.code : 0, rate: +rate.toFixed(2), frames, n: resumes }); video.pause(); lastFrame = performance.now(); seekTo(video, Math.max(0, lastT) + 0.01).then(() => { if (ended || seekMode) return; lastFrame = performance.now(); hook(); video.play().catch(() => {}); }); return; } stepScan(); } }, 500);
    video.addEventListener("ended", finish);
    video.muted = true; video.playbackRate = 1;
    if (seekMode) stepScan(); else { hook(); video.play().catch(() => stepScan()); }
  });

  /* ---- 找球：擊球前後約 1.6 秒，每 1/30 秒抓一格縮小的灰階畫面，交給 SWING.ballTrack ---- */
  /* 追到擊球後幾秒（使用者 2026-12-08 22:45：追久一點；原來 1.35 秒，切球飛很久，線畫到一半就停）。每多一秒，每一桿多抓 30 格、多佔約 15 MB */
  /* 背景分析抓畫格改用「播放」，不要一格一格跳（使用者 2026-12-09 21:02、23:24：加速）：iPhone 每跳一次要 50–60 ms，一桿抓 84 格光跳就 5 秒。
     從 a 播到 b，每到下一個取樣時間就交給 fn；fn 算得慢就自動放慢播放速度，所以不會漏格。回呼斷了（1.5 秒沒有新畫格）就停，回傳停在哪裡，剩下的由呼叫的人一格一格跳補完 */
  const bgHost = (() => { const d = document.createElement("div"); d.style.cssText = "position:fixed;left:0;bottom:0;width:2px;height:2px;overflow:hidden;opacity:0.01;pointer-events:none;z-index:-1"; return d; })();
  /* iPhone 上背景那支影片有時候不給播（v130 使用者 09:36：前兩桿播放一格都沒抓到，各等滿 40、45 秒）：0.8 秒內沒有第一格就放棄，這一場之後都改回一格一格跳，影片也拿出容器、回到原來的樣子 */
  const playGrab = (video, a, b, step, fn, tok) => new Promise(res => { if (!video.requestVideoFrameCallback || ST.noPlay) return res({ ok: false, last: a - step, n: 0 }); let next = a, last = a - step, rate = 0.5, done = false, lastCb = performance.now(), id = 0, n = 0, t0p = 0;
    const fin = (ok, why) => { if (done) return; done = true; clearInterval(wd); try { video.pause(); video.playbackRate = 1; } catch (e) {} if (!n && !ok && why) { video.__sick = true; const fv = document.querySelector(".sw-stage video"); dlog("播放抓格不行", { why, t: +a.toFixed(2), fg: !!(fv && !fv.paused), rs: video.readyState, seekMs: Math.round(t0p), hidden: document.hidden }); } res({ ok, last, n }); };
    const cb = (now, meta, my) => { if (done || my !== id) return; if (tok && tok.x) return fin(false); const t = meta && meta.mediaTime != null ? meta.mediaTime : video.currentTime; lastCb = performance.now();
      if (t >= next - step * 0.45) { const t1 = performance.now(); try { fn(t); } catch (e) {} n++; last = t; const ms = performance.now() - t1; next = Math.max(next + step, t + step * 0.55); const want = Math.max(0.08, Math.min(1, step * 1000 * 0.6 / Math.max(1, ms))); if (Math.abs(want - rate) / rate > 0.15) { rate = want; try { video.playbackRate = rate; } catch (e) {} } }
      if (t >= b - 1e-3 || video.ended) return fin(true); const my2 = ++id; video.requestVideoFrameCallback((n2, m2) => cb(n2, m2, my2)); };
    const wd = setInterval(() => { if (done) return; if (tok && tok.x) return fin(false); if (performance.now() - lastCb > 1500) fin(false, n ? "" : "1.5 秒沒有第一格"); }, 200);
    if (!video.isConnected) { if (!bgHost.isConnected) document.body.appendChild(bgHost); bgHost.appendChild(video); }
    const ts0 = performance.now(); seekTo(video, Math.max(0, a - 0.02)).then(() => { if (done) return; lastCb = performance.now(); t0p = lastCb - ts0; try { video.muted = true; video.playbackRate = rate; } catch (e) {} const my = ++id; video.requestVideoFrameCallback((n2, m2) => cb(n2, m2, my)); const p = video.play(); if (p && p.catch) p.catch(e => fin(false, "不給播：" + String(e && e.name || e))); }); });

  /* 播放抓到的畫格有缺（畫面沒送出那一格），缺的時間點再一格一格跳去補，結果和原來逐格跳的一樣 */
  const holes = (got, a, b, step, max) => { const out = [], g = got.slice().sort((p, q) => p - q); let j = 0; for (let t = a, k = 0; t <= b + 1e-6 && k < max; t += step, k++) { while (j < g.length && g[j] < t - step * 0.5) j++; if (!(j < g.length && Math.abs(g[j] - t) <= step * 0.5)) out.push(t); } return out; };
  const BALL_SEC = () => (SWING.CFG.ballSec > 0.5 && SWING.CFG.ballSec <= 3.2 ? +SWING.CFG.ballSec : 2.6);
  const bcv = document.createElement("canvas"); let bctx = null;
  const findBall = async (video, S, tok, fd) => { S.ball = null; let off = ""; try { off = localStorage.getItem("__swing_noball") || ""; } catch (e) {} const vw = video.videoWidth, vh = video.videoHeight; if (off || !S.keys || !vw || !vh) return;
    const k = Math.min(1, 960 / Math.max(vw, vh)), W = Math.max(2, Math.round(vw * k)), H = Math.max(2, Math.round(vh * k)), step = Math.max(1, Math.round(1 / 30 / fd)) * fd, mid = t => (Math.floor(t / fd) + 0.5) * fd, a = Math.max(0, S.keys.hit - 0.25), b = Math.min(video.duration - fd, S.t1 - 0.05, S.keys.hit + BALL_SEC()), frames = [], ts = [];
    if (bcv.width !== W || bcv.height !== H) { bcv.width = W; bcv.height = H; bctx = null; } if (!bctx) bctx = bcv.getContext("2d", { willReadFrequently: true }); if (!bctx) return;
    const tc0 = performance.now(), take = t => { bctx.drawImage(video, 0, 0, W, H); const d = bctx.getImageData(0, 0, W, H).data, g = new Uint8Array(W * H); for (let p = 0, q = 0; p < g.length; p++, q += 4) g[p] = (d[q] * 77 + d[q + 1] * 150 + d[q + 2] * 29) >> 8; frames.push(g); ts.push(t); };
    const pg = await playGrab(video, mid(a), b, step, t => { if (frames.length < 92) take(t); }, tok); if (tok.x) return; S.grabPlay = pg.n;
    /* 抓畫格太慢（舊手機、解碼慢）就用已經抓到的去找，不要整桿放棄 */ const hs = holes(ts, mid(a), b, step, 92); S.grabFill = hs.length; for (const t of hs) { if (tok.x) return; if (performance.now() - tc0 > 20000 && frames.length >= 30) break; await seekTo(video, t); await frameReady(video); take(t); }
    { const ord = ts.map((t, i) => i).sort((p, q) => ts[p] - ts[q]), F2 = ord.map(i => frames[i]), T2 = ord.map(i => ts[i]); frames.length = 0; ts.length = 0; F2.forEach(x => frames.push(x)); T2.forEach(x => ts.push(x)); }
    if (tok.x || frames.length < 8) return; let dup = 0; for (let i = 1; i < frames.length; i++) { let same = true; for (let p = 0; p < frames[i].length; p += 997) if (frames[i][p] !== frames[i - 1][p]) { same = false; break; } if (same) dup++; } const tb0 = performance.now(); let r = SWING.ballTrack(frames, W, H, ts, S.keys.hit, S.tbox || S.box, ballOpt(S)), dense = 0;
    /* 擊球後那一小段改用影片原本的每一格（使用者 2026-12-10 21:35）：從後面拍，球出去 0.05 秒內就被人擋住，每秒 30 格只抓得到一兩格，還會把擊球前的桿頭當成球；
       影片是每秒 50 格以上時，擊球前 0.03 秒到後 0.2 秒一格一格看，只找「剛飛出去的兩三格」。只有長串沒找到（或只找到剛出去的）時才做 */
    if (!tok.x && fd < 0.021 && !(r && r.pts.length && !r.ln)) { const F3 = [], T3 = [], t3a = mid(S.keys.hit - 0.03), t3b = Math.min(video.duration - fd, S.keys.hit + 0.2), tk3 = t => { bctx.drawImage(video, 0, 0, W, H); const d = bctx.getImageData(0, 0, W, H).data, g = new Uint8Array(W * H); for (let p = 0, q = 0; p < g.length; p++, q += 4) g[p] = (d[q] * 77 + d[q + 1] * 150 + d[q + 2] * 29) >> 8; F3.push(g); T3.push(t); };
      for (let t = t3a; t <= t3b + 1e-6; t += fd) { if (tok.x) return; await seekTo(video, t); await frameReady(video); tk3(t); }
      if (F3.length >= 8) { const r3 = SWING.ballTrack(F3, W, H, T3, S.keys.hit, S.tbox || S.box, ballOpt(S, { onlyLaunch: true, dense: true })); dense = F3.length; if (r3 && r3.pts.length) r = r3; } }
    if (r && r.pts.length) { /* 算出來的落地時間超過這一桿片段的結尾，就把算的那一段壓進片段裡，不然線長不到落地 */ const E = r.pts.filter(q => q.e), te = S.t1 - 0.3; if (E.length && E[E.length - 1].t > te && te > E[0].t) { const ta = E[0].t, k = (te - ta) / (E[E.length - 1].t - ta); E.forEach(q => { q.t = ta + (q.t - ta) * k; }); } S.ball = r; } dlog("找球", { hit: +S.keys.hit.toFixed(2), club: S.club || "", chip: S.chip ? 1 : 0, frames: frames.length, dup, step: +step.toFixed(4), w: W, h: H, box: (S.tbox || S.box || []).map(v => +v.toFixed(2)), up: r ? r.n : 0, down: r ? r.down : 0, est: r && r.est || 0, bad: r && r.bad || "", dnCut: r && r.dnCut || 0, q: r && r.q ? [Math.round(r.q.el), +r.q.curv.toFixed(3), +r.q.fit.toFixed(4), +r.q.cy.toFixed(2)].concat(r.q.away != null ? [r.q.away, r.q.slow] : []) : [], fl: r && r.q && r.q.fl || "", dense, grab: Math.round(tb0 - tc0), play: S.grabPlay || 0, fill: S.grabFill || 0, ms: Math.round(performance.now() - tb0) }); };

  /* ---- 校正關鍵畫面並記下分析要用的關節：頂點到擊球之間逐格看，擊球＝雙手回到最接近站姿位置的那一格 ---- */
  const refine = async (video, S, tok, fd) => {
    const K = S.keys, mid = t => (Math.floor(t / fd) + 0.5) * fd, step = Math.max(1, Math.round(Math.max(fd, 1 / 60, (K.hit + 0.25 - K.top + 0.25) / 60) / fd)) * fd, a = mid(Math.max(S.t0, K.top - 0.25)), b = Math.min(S.t1, K.hit + 0.25), pts = [], tR0 = performance.now(); /* 一格一格跳很慢時（iPhone 1080p 的 HEVC），補格有時間上限，用已經抓到的算，不要整桿等到 40 秒失敗（使用者 2026-12-10 16:28） */ const late = n => performance.now() - tR0 > 18000 && n >= 15;
    S.pose = {}; if (!ST.pi && !ST.piFail) { try { let no = ""; try { no = localStorage.getItem("__swing_nopi") || ""; } catch (e) {} if (no) throw new Error("測試：不用單張模式"); await loadImg(); } catch (e) { ST.piFail = String(e && e.message || e); console.error(e); } }
    { const gt = []; const r1 = await playGrab(video, a, b, step, t => { if (gt.length < 90) { gt.push(t); const f = poseStill(video, t, S.box); if (f) pts.push(f); } }, tok); if (tok.x) return; S.refPlay = r1.n; for (const t of holes(gt, a, b, step, 90)) { if (tok.x) return; if (late(pts.length)) break; await seekTo(video, t); await frameReady(video); const f = poseStill(video, t, S.box); if (f) pts.push(f); } pts.sort((p, q) => p.t - q.t); }
    const grab = async (name, t) => { await seekTo(video, mid(t)); await frameReady(video); const f = poseStill(video, t, S.box); if (f) S.pose[name] = f.j; return f; };
    if (!S.loose) {
      /* 起桿：雙手剛起動時幾乎不動，粗掃會晚一點。往前細看，找雙手最後一次還停在站姿位置的那一格 */
      const w0 = Math.max(S.lim || 0, Math.min(K.take, K.top - 0.6) - 0.9), st2 = Math.max(1, Math.round(1 / 15 / fd)) * fd, tk = [];
      { const gt = [], e2 = K.top - 0.1; await playGrab(video, mid(w0), e2, st2, t => { if (gt.length < 45) { gt.push(t); const f = poseStill(video, t, S.box); if (f) tk.push(f); } }, tok); if (tok.x) return; for (const t of holes(gt, mid(w0), e2, st2, 45)) { if (tok.x) return; if (late(tk.length) || performance.now() - tR0 > 28000) break; await seekTo(video, t); await frameReady(video); const f = poseStill(video, t, S.box); if (f) tk.push(f); } tk.sort((p, q) => p.t - q.t); }
      const bs = tk.filter(p => p.t <= w0 + 0.45);
      if (bs.length >= 3) { const med = A2 => A2.slice().sort((p, q) => p - q)[Math.floor(A2.length / 2)], rh = med(bs.map(p => p.h)), rx = med(bs.map(p => p.x)), dist = p => Math.hypot(p.h - rh, p.x - rx);
        const j = tk.findIndex((p, i) => dist(p) > 0.18 && tk.slice(i).every(q => dist(q) > 0.12));
        if (j >= 1) { let i = j; while (i > 0 && dist(tk[i]) > 0.05) i--; const nt = (tk[i].t + tk[Math.min(i + 1, j)].t) / 2;
          if (nt < K.top - 0.25) { K.take = nt; K.addr = Math.max(S.lim || 0, nt - 0.3); S.t0 = Math.max(S.lim || 0, Math.min(S.t0, nt - SWING.CFG.pre)); } } }
    }
    const A = await grab("addr", K.addr);
    if (pts.length >= 4) {
      let top = pts[0]; pts.forEach(p => { if (p.t <= K.top + 0.2 && p.h > top.h) top = p; });
      const after = pts.filter(p => p.t > top.t + 0.05);
      if (after.length) { let hit = after[0];
        if (A) after.forEach(p => { if (Math.hypot(p.h - A.h, p.x - A.x) < Math.hypot(hit.h - A.h, hit.x - A.x)) hit = p; }); else after.forEach(p => { if (p.h < hit.h) hit = p; });
        if (hit.t - top.t >= 0.08 && hit.t - top.t <= SWING.CFG.downMax) { K.top = top.t; K.hit = hit.t; if (K.fin <= K.hit) K.fin = Math.min(S.t1, K.hit + 0.3); S.pose.top = top.j; S.pose.hit = hit.j; S.fine = true; } }
    }
    if (!S.pose.top) await grab("top", K.top); if (!S.pose.hit) await grab("hit", K.hit);
    await grab("fin", K.fin);
  };

  const saveRaw = async f => { try { if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f] }); return; } } catch (e) { if (e && e.name === "AbortError") return; } const a = document.createElement("a"), u = URL.createObjectURL(f); a.href = u; a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); };
  /* ---- 畫面：還沒有影片 ---- */
  /* 入口畫面（使用者 2026-12-09 12:26、12:42：這是入口，主要功能在最上面，輔助的資訊放在下面）：
     最上面兩個大按鍵，開相機錄在上（之後主要用這個）、選影片在下，每個有圖示和一行小字；下面才是輔助：上次沒分析完的錄影、回到剛才的影片、訊息卡（存下整段錄影放在卡片裡）、不上傳的說明、很淡的「複製除錯紀錄」 */
  const ICO = { zoomOut: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 4h6v6M10 20H4v-6M20 4l-6 6M4 20l6-6"/></svg>', zoomIn: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10h-6V4M4 14h6v6M14 10l6-6M10 14l-6 6"/></svg>', cam: '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 10l5-3v10l-5-3z"/><rect x="3" y="6" width="12" height="12" rx="2.5"/></svg>', pick: '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 15l5-5 4 4 3-3 6 6"/><circle cx="15.5" cy="8.5" r="1.5"/></svg>', back: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>' };
  const bigBtn = (parent, cls, ico, title, sub) => { const b = h("button", cls, parent); b.type = "button"; const i = h("span", "sw-bico", b); i.innerHTML = ico; const t = h("span", "sw-btx", b); h("b", "", t, title); h("small", "", t, sub); return b; };
  const empty = msg => { stage.style.display = panel.style.display = sheet.style.display = "none"; root.querySelectorAll(".sw-empty").forEach(e => e.remove());
    const box = h("div", "sw-empty", root);
    const go = h("div", "sw-start", box);
    bigBtn(go, "sw-pick sw-pcam", ICO.cam, "開相機錄", "架好手機，錄完自動找出每一桿").addEventListener("click", () => camera());
    bigBtn(go, "sw-pick need", ICO.pick, "選影片", "從相簿選錄好的揮桿影片").addEventListener("click", () => pick());
    const aux = h("div", "sw-aux", box);
    /* 從回看按「主畫面」回來：剛才那一段還在，可以直接回去；選了新的影片或錄了新的才換掉 */
    if (ST.items.length) { ST.replaceAll = true; const r = h("button", "sw-hback", aux); r.type = "button"; r.innerHTML = ICO.back; h("span", "", r, `回到剛才的影片（${ST.items.filter(x => !x.whole).length} 桿）`); r.addEventListener("click", () => { ST.replaceAll = false; root.querySelectorAll(".sw-empty").forEach(e => e.remove()); build(); }); }
    if (msg) { const card = h("div", "sw-notice", aux), i = msg.indexOf("。"), p = h("p", "sw-err", card); h("b", "", p, i > 0 ? msg.slice(0, i) : msg); if (i > 0 && msg.slice(i + 1).trim()) h("span", "", p, msg.slice(i + 1).trim());
      /* 剛錄的那一段沒有找到揮桿：整段錄影還在記憶體裡，讓使用者可以存下來（不然就白錄了）；重錄或選別的影片就丟掉 */
      if (ST.rawRec) { const f = ST.rawRec, r = h("button", "sw-raw", card, `存下剛才整段錄影（${(f.size / 1048576).toFixed(1)} MB）`); r.type = "button"; r.addEventListener("click", () => saveRaw(f)); } }
    /* 說明、版本、除錯紀錄放在畫面最下面，中間留白（使用者 2026-12-09 19:54） */ const foot = h("div", "sw-efoot", box);
    /* 找到揮桿的錄影也可以存下整段（很淡，和除錯紀錄放一起）：球的軌跡要用原始的錄影才查得出問題，存出去的一桿已經裁過、畫過線（使用者 2026-12-10 19:31：以後都用網頁錄） */
    if (ST.rawRec && !box.querySelector(".sw-raw")) { const f = ST.rawRec, r = h("button", "sw-dbg", foot, `存下整段錄影（${(f.size / 1048576).toFixed(0)} MB，給 AI 查問題用）`); r.type = "button"; r.addEventListener("click", () => saveRaw(f)); } h("p", "sw-note", foot, "影片只在這台裝置上分析，不會上傳"); { const v = ((document.querySelector(".pmeta") || {}).textContent || "").match(/^v\d+/); if (v) h("p", "sw-ver", foot, "版本 " + v[0]); } { const d = h("button", "sw-dbg", foot, "複製除錯紀錄"); d.type = "button"; d.addEventListener("click", () => dbgCopy(d)); if (msg) dlog("主畫面訊息", msg); }
    if (!ST.rawRec) REC.pending().then(m => { if (!m || !box.isConnected || box.querySelector(".sw-keep")) return; const d = new Date(m.t || 0), z = n => String(n).padStart(2, "0"), k = h("div", "sw-keep", aux); aux.insertBefore(k, aux.firstChild); h("b", "", k, `上次有一段錄影還沒分析完（${z(d.getHours())}:${z(d.getMinutes())}，${(m.size / 1048576).toFixed(1)} MB）`);
      const r = h("div", "", k), go = h("button", "sw-kgo", r, "繼續分析"), no = h("button", "", r, "丟掉"); go.type = no.type = "button"; let sure = 0;
      go.addEventListener("click", async () => { go.disabled = no.disabled = true; go.textContent = "讀取中…"; const f = await REC.load(); if (!f) { k.remove(); return; } ST.rawRec = f; open(f, true).catch(e => { console.error(e); empty("分析錄影時出了問題（" + String(e && e.message || e).slice(0, 80) + "）"); }); });
      no.addEventListener("click", async () => { if (!sure) { sure = 1; no.textContent = "確定丟掉"; no.classList.add("sure"); setTimeout(() => { sure = 0; no.textContent = "丟掉"; no.classList.remove("sure"); }, 3500); return; } await REC.clear(); k.remove(); }); }); };
  ST.empty = empty;

  const overlay = cancel => { stage.querySelectorAll(".sw-ov").forEach(e => e.remove()); const ov = h("div", "sw-ov", stage), bar = h("div", "sw-bar", ov), fill = h("i", "", bar), txt = h("div", "sw-txt", ov, "準備中…"), cx = h("button", "sw-cxl", ov, "取消"), dg = h("small", "sw-dg", ov); cx.type = "button"; cx.addEventListener("click", cancel); return { ov, bar, fill, txt, cx, dg }; };
  const mkVideo = url => { const v = document.createElement("video"); v.playsInline = true; v.muted = true; v.preload = "auto"; v.setAttribute("playsinline", ""); v.setAttribute("webkit-playsinline", ""); v.src = url; return v; };
  const ready = v => new Promise((res, rej) => { if (v.readyState >= 1) return res(); v.addEventListener("loadedmetadata", res, { once: true }); v.addEventListener("error", () => rej(new Error("decode")), { once: true }); setTimeout(() => rej(new Error("timeout")), 20000); });

  /* ---- 錄影的保險（2026-12-08）：網頁被滑掉、手機休眠、分頁被系統回收，記憶體裡的錄影就沒了。
     所以錄影時每一秒收到的那一塊都順手寫進瀏覽器自己的儲存空間（IndexedDB）；分析成功才清掉。下次打開發現還有沒分析完的，問使用者要不要繼續。
     存不進去（無痕模式、空間不夠）不能影響錄影：全部包起來，失敗就當作沒有這個保險 ---- */
  const REC = (() => { let dbp = null; const db = () => dbp || (dbp = new Promise((res, rej) => { try { const q = indexedDB.open("mi-swing-rec", 1); q.onupgradeneeded = () => { const d = q.result; if (!d.objectStoreNames.contains("chunks")) d.createObjectStore("chunks", { autoIncrement: true }); if (!d.objectStoreNames.contains("meta")) d.createObjectStore("meta"); }; q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); } catch (e) { rej(e); } }).catch(e => { dbp = null; throw e; }));
    const tx = (names, mode, fn) => db().then(d => new Promise((res, rej) => { const t = d.transaction(names, mode); let out; t.oncomplete = () => res(out); t.onerror = t.onabort = () => rej(t.error); fn(t, v => (out = v)); }));
    const safe = pr => pr.catch(e => { console.warn("錄影保險", e && e.message || e); return null; });
    return { begin: meta => safe(tx(["chunks", "meta"], "readwrite", t => { t.objectStore("chunks").clear(); t.objectStore("meta").put(Object.assign({ n: 0, size: 0, done: false }, meta), "cur"); })),
      add: blob => safe(tx(["chunks", "meta"], "readwrite", t => { t.objectStore("chunks").add(blob); const m = t.objectStore("meta"), g = m.get("cur"); g.onsuccess = () => { const v = g.result; if (v) { v.n++; v.size += blob.size; m.put(v, "cur"); } }; })),
      end: () => safe(tx(["meta"], "readwrite", t => { const m = t.objectStore("meta"), g = m.get("cur"); g.onsuccess = () => { const v = g.result; if (v) { v.done = true; m.put(v, "cur"); } }; })),
      clear: () => safe(tx(["chunks", "meta"], "readwrite", t => { t.objectStore("chunks").clear(); t.objectStore("meta").clear(); })),
      pending: () => safe(tx(["meta"], "readonly", (t, out) => { const g = t.objectStore("meta").get("cur"); g.onsuccess = () => out(g.result && g.result.n > 0 && g.result.size > 20000 ? g.result : null); })),
      load: () => safe(tx(["chunks", "meta"], "readonly", (t, out) => { const a = t.objectStore("chunks").getAll(), g = t.objectStore("meta").get("cur"); a.onsuccess = () => { g.onsuccess = () => { const m = g.result; out(m && a.result.length ? new File([new Blob(a.result, { type: m.type })], m.name, { type: m.type, lastModified: m.t || Date.now() }) : null); }; }; })) }; })();
  ST.rec = REC;

  /* 網頁裡錄的影片有時沒有寫長度（duration 是 Infinity）：跳到很後面，瀏覽器就會算出來 */
  const fixDur = v => new Promise(res => { let done = false; const on = () => { if (isFinite(v.duration)) fin(); }, fin = () => { if (done) return; done = true; v.removeEventListener("durationchange", on); try { v.currentTime = 0; } catch (e) {} setTimeout(res, 200); }; v.addEventListener("durationchange", on); try { v.currentTime = 1e7; } catch (e) {} setTimeout(fin, 5000); });

  /* ---- 開相機錄影（2026-12-08）：只是另一個影片來源。錄完得到的檔案交給同一個 open()，找揮桿、找球、建議、存檔全部是同一套，沒有第二套算法。
     錄揮桿要的是格數不是解析度：解析度固定要 720p，格數從最高的開始試（120 → 60 → 相機給多少算多少）。整段錄影只留在記憶體，分析完使用者存的是切出來的那幾桿 ---- */
  /* ---- 球桿（使用者 2026-12-10 22:09–22:11）：錄影前選這一段打什麼桿，畫球的弧線時用那類球桿一般的仰角、球速（不是使用者自己的數字）。
     用球桿分，不用「切球／全揮」分：切球是揮法，從動作自己看得出來（S.chip），所以選項只有球桿。選項越少越好（使用者 22:14：多了會有選擇障礙）：木桿、鐵桿、挖起桿，加一個「不指定」＝這段打了好幾種桿（預設，照原本的畫法；使用者 22:13 原本叫「混合」，23:09 改成「不指定」，免得和混血木搞混）。一定有一顆是選著的；選的記在這台裝置（mi-swing-club），下次打開還是它。
     仰角：一般業餘全揮的大約值；切球時仰角加 6°、球速減半 ---- */
  const CLUB = { wood: { n: "木桿", th: 12, v: 55 }, iron: { n: "鐵桿", th: 18, v: 40 }, wedge: { n: "挖起桿", th: 28, v: 30 } };
  ST.hand = "R"; try { ST.hand = localStorage.getItem("mi-swing-hand") === "L" ? "L" : "R"; } catch (e) {}
  ST.club = ""; try { ST.club = localStorage.getItem("mi-swing-club") || ""; } catch (e) {} if (!CLUB[ST.club]) ST.club = "";
  const clubRow = par => { const row = h("div", "sw-club", par); row.setAttribute("role", "group"); row.setAttribute("aria-label", "這一段打什麼桿"); const bs = Object.keys(CLUB).concat([""]).map(k => { const b = h("button", "", row, k ? CLUB[k].n : "不指定"); b.type = "button"; b.dataset.k = k; b.addEventListener("click", () => { ST.club = k; try { localStorage.setItem("mi-swing-club", ST.club); } catch (e) {} paint(); if (ST.onClub) ST.onClub(); }); return b; }); const paint = () => bs.forEach(b => { b.classList.toggle("on", b.dataset.k === ST.club); b.setAttribute("aria-pressed", b.dataset.k === ST.club ? "true" : "false"); }); paint(); return row; };
  const ballOpt = (S, extra) => { const c = CLUB[S.club], o = Object.assign({}, SWING.CFG.ball, extra || {}); if (c) { o.flTh = S.chip ? c.th + 6 : c.th; o.flV = S.chip ? c.v / 2 : c.v; } else if (S.chip) { o.flTh = 30; o.flV = 20; } return o; };
  const CAM = { tries: [{ min: 100, ideal: 120 }, { min: 50, ideal: 60 }, { ideal: 60 }], w: 1280, h: 720, bps: 6e6, max: 180, min: 3 };
  const camTypes = ["video/mp4;codecs=avc1.42E01E", "video/mp4", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
  const camera = async () => {
    ST.tok.x = true; const tok = ST.tok = { x: false }; halt(); const prevReplace = ST.replaceAll; ST.rawRec = null;
    let stream = null, rec = null, tick = 0, lock = null, over = false; const stopAll = () => { clearInterval(tick); try { rec && rec.state !== "inactive" && rec.stop(); } catch (e) {} try { stream && stream.getTracks().forEach(t => t.stop()); } catch (e) {} try { lock && lock.release(); } catch (e) {} document.removeEventListener("visibilitychange", onHide); ST.camStop = null; ST.onClub = null; root.classList.remove("sw-camon", "sw-camrec", "sw-campz"); try { ov && ov.remove(); } catch (e) {} };
    const quit = msg => { over = true; tok.x = true; stopAll(); ST.replaceAll = false; ST.cmpWith = null; if (ST.items.length) { build(); if (msg) flash(msg, 9000); } else empty(msg); };
    const mime = window.MediaRecorder ? camTypes.find(t => MediaRecorder.isTypeSupported(t)) : null;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !mime) return quit("這個瀏覽器不能錄影。請改用「選影片」");
    root.querySelectorAll(".sw-empty").forEach(e => e.remove()); stage.style.display = ""; panel.style.display = sheet.style.display = "none"; stage.classList.remove("cmp"); root.classList.remove("an"); stage.replaceChildren();
    const pane = h("div", "sw-pane", stage), video = document.createElement("video"); video.playsInline = true; video.muted = true; video.autoplay = true; video.setAttribute("playsinline", ""); video.setAttribute("webkit-playsinline", ""); video.className = "sw-fit"; pane.appendChild(video);
    /* 站位框（使用者 2026-12-09 12:01：參考別的 App，畫出人要站在哪個區域）：和掃完後的取景檢查用同一套標準——左右在中間、頭上留空間給舉高的手、腳離下緣一點。
       用和影片一樣比例的畫布疊上去，影片怎麼縮放框就跟著怎麼縮放 */
    const guide = (aw, ah) => { gDim = [aw, ah]; pane.querySelectorAll(".sw-guide").forEach(e => e.remove()); const W = 900, H = Math.round(900 * ah / aw), por = H >= W, L = ST.hand === "L", X = x => L ? W - x : x, ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"); svg.setAttribute("class", "sw-guide"); svg.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;max-width:none;max-height:none"; svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
      /* 從球的正後方拍（使用者 2026-12-10 22:18–22:21）：右打的人在畫面左邊、球在右邊、球往正上方（目標）飛；左打左右翻過來 */
      /* 人形（使用者 2026-12-11 05:02：火柴人水準太差，要像別的 App 那樣一個中空、有質感的人形）：輪廓是從使用者自己的揮桿影片站姿那一格描出來的（姿勢模型的分割遮罩 → 外框 → 簡化成 81 點），
         單位是人的高度、原點在兩腳中間的地面；畫成平滑的封閉曲線：淡淡的白色填滿＋白色外框＋深色邊，任何背景上都看得清楚。不再畫方框、腳線和「人站在框裡」的字——人形自己就說明了要站哪裡。
         球桿不同，人離球的距離不同（balls：球在腳前面幾個身高），球固定在畫面上同一個位置，人往旁邊排 */
      const SILP = [.226,-.995,.192,-1.000,.174,-.992,.162,-.980,.152,-.948,.133,-.920,.099,-.902,.075,-.897,.043,-.868,.001,-.783,-.011,-.736,-.050,-.644,-.062,-.583,-.030,-.461,-.013,-.369,-.011,-.332,-.035,-.283,-.048,-.232,-.060,-.147,-.075,-.112,-.086,-.070,-.099,-.048,-.091,-.030,-.070,-.015,-.045,-.015,.006,-.003,.033,-.002,.070,-.005,.082,-.010,.096,-.024,.096,-.041,.079,-.052,.053,-.061,.019,-.090,.019,-.103,.030,-.120,.031,-.134,.042,-.142,.074,-.132,.121,-.139,.136,-.144,.148,-.159,.148,-.171,.143,-.176,.106,-.181,.087,-.188,.081,-.195,.082,-.225,.064,-.256,.067,-.283,.084,-.319,.094,-.395,.075,-.512,.075,-.541,.089,-.588,.104,-.617,.123,-.630,.148,-.612,.157,-.600,.169,-.564,.189,-.551,.189,-.527,.228,-.502,.243,-.500,.247,-.507,.245,-.541,.220,-.571,.198,-.612,.167,-.698,.179,-.790,.170,-.849,.179,-.856,.199,-.859,.241,-.895,.250,-.895,.262,-.886,.269,-.890,.259,-.908,.260,-.942,.255,-.968,.241,-.985], SILH = [0.196,-0.563], BALLU = { wood: 0.63, iron: 0.52, wedge: 0.45 }, bu = BALLU[ST.club] || BALLU.iron, bx = por ? 0.66 * W : 0.58 * W, y1 = H * 0.9, by = y1 - 0.012 * H;
      let bh = por ? 0.5 * H : 0.66 * H; while (bx - (bu + 0.14) * bh < 0.04 * W && bh > 0.25 * H) bh *= 0.95;
      const fx = bx - bu * bh, fs = Math.round((por ? W : H) * 0.045), SP = []; for (let q = 0; q < SILP.length; q += 2) SP.push([X(fx + SILP[q] * bh), y1 + SILP[q + 1] * bh]);
      const el = (t, a) => { const e = document.createElementNS(ns, t); for (const k in a) e.setAttribute(k, a[k]); svg.appendChild(e); return e; }, lab = (x, y, t, c, sz, an) => { const e = el("text", { x, y, "text-anchor": an || "middle", fill: c, "font-size": sz, "font-weight": 800, stroke: "rgba(0,0,0,.55)", "stroke-width": 6, "paint-order": "stroke" }); e.textContent = t; return e; };
      { const n = SP.length, mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], f = q => q[0].toFixed(1) + " " + q[1].toFixed(1); let d = "M" + f(mid(SP[n - 1], SP[0])); for (let q = 0; q < n; q++) d += " Q" + f(SP[q]) + " " + f(mid(SP[q], SP[(q + 1) % n])); d += "Z"; const ow = Math.max(5, bh * 0.012);
        const hn = [X(fx + SILH[0] * bh), y1 + SILH[1] * bh], cb = [X(bx - W * 0.012), by], cw = Math.max(7, bh * 0.014), cd = `M${f(hn)} L${f(cb)}`;
        el("path", { d: cd, stroke: "rgba(0,0,0,.4)", "stroke-width": cw + 5, "stroke-linecap": "round" }); el("path", { d: cd, stroke: "#fff", "stroke-width": cw, "stroke-linecap": "round" });
        el("path", { d, fill: "none", stroke: "rgba(0,0,0,.45)", "stroke-width": ow + 5, "stroke-linejoin": "round" }); el("path", { d, fill: "rgba(255,255,255,.22)", stroke: "#fff", "stroke-width": ow, "stroke-linejoin": "round" }); }
      /* 瞄準線（使用者 2026-12-10 23:02：要粗、對位靠它；2026-12-11 05:12：箭頭虛線不美觀，但這條線是我們比別人好的地方，要有很清楚的引導）：
         從球往上一條實線，像瞄準器：越遠越淡、越細（有往遠處延伸的感覺），最遠的地方一支小旗桿。相機對著旗桿後面的目標，球放在最下面的圓圈裡。黃色、底下墊深色邊 */
      const ty = por ? 0.3 * H : 0.22 * H, tx = bx, tw = Math.max(9, W * 0.011), rr = W * 0.055, br = W * 0.03;
      { const gid = "swAim" + (L ? "L" : "R"), defs = el("defs", {}), lg = document.createElementNS(ns, "linearGradient"); lg.setAttribute("id", gid); lg.setAttribute("gradientUnits", "userSpaceOnUse"); lg.setAttribute("x1", 0); lg.setAttribute("y1", by); lg.setAttribute("x2", 0); lg.setAttribute("y2", ty); [[0, 1], [1, 0.55]].forEach(([o, a]) => { const st = document.createElementNS(ns, "stop"); st.setAttribute("offset", o); st.setAttribute("stop-color", "#ffcc00"); st.setAttribute("stop-opacity", a); lg.appendChild(st); }); defs.appendChild(lg);
        const xb = X(bx), y0l = by - br - 6, y1l = ty + rr * 0.5, poly = w0 => `M${xb - w0 / 2} ${y0l} L${xb + w0 / 2} ${y0l} L${xb + w0 * 0.22} ${y1l} L${xb - w0 * 0.22} ${y1l} Z`; el("path", { d: poly(tw + 7), fill: "rgba(0,0,0,.4)" }); el("path", { d: poly(tw), fill: `url(#${gid})` });
        const ring = (cx, cy, r, w, c) => el("circle", { cx, cy, r, fill: "none", stroke: c, "stroke-width": w }), rw = Math.max(5, W * 0.007);
        /* 最遠的地方畫一支小旗桿（使用者 2026-12-11 05:14：用紅色小旗桿取代箭頭和「目標」兩個字，一看就知道往果嶺的方向打）：綠色的小果嶺、白色旗桿、紅旗 */
        { const ph = rr * 2.6, pw = Math.max(4, W * 0.006), fy = ty - ph, fw = rr * 1.5, fh = rr * 1.05; el("ellipse", { cx: xb, cy: ty, rx: rr * 1.25, ry: rr * 0.42, fill: "#2fb35a", stroke: "rgba(0,0,0,.4)", "stroke-width": 3 }); el("ellipse", { cx: xb, cy: ty, rx: rr * 0.28, ry: rr * 0.1, fill: "rgba(0,0,0,.55)" });
          el("line", { x1: xb, y1: ty, x2: xb, y2: fy, stroke: "rgba(0,0,0,.4)", "stroke-width": pw + 4, "stroke-linecap": "round" }); el("path", { d: `M${xb} ${fy} L${xb + fw} ${fy + fh / 2} L${xb} ${fy + fh} Z`, fill: "#e11d2e", stroke: "rgba(0,0,0,.4)", "stroke-width": 3, "stroke-linejoin": "round" }); el("line", { x1: xb, y1: ty, x2: xb, y2: fy, stroke: "#fff", "stroke-width": pw, "stroke-linecap": "round" }); }
        ring(xb, by, br, rw + 5, "rgba(0,0,0,.4)"); ring(xb, by, br, rw, "#fff"); el("circle", { cx: xb, cy: by, r: br * 0.42, fill: "#fff" }); }
      lab(X(bx + W * 0.055), by + fs * 0.35, "球", "#fff", fs, L ? "end" : "start");
      pane.appendChild(svg); };
    let gDim = [9, 16]; ST.camGuide = guide; ST.onClub = () => guide(gDim[0], gDim[1]); guide(9, 16); let gA = 0; const reG = () => { if (video.videoWidth && video.videoWidth / video.videoHeight !== gA) { gA = video.videoWidth / video.videoHeight; guide(video.videoWidth, video.videoHeight); } }; ["loadedmetadata", "resize", "playing"].forEach(ev => video.addEventListener(ev, reG));
    /* 和 iPhone 的相機一樣（使用者 2026-12-09 22:32）：畫面撐滿整個螢幕，最下面中間一顆圓形的錄影鍵（紅色圓點＝開始；錄影中變成閃動的紅色方塊＝停止並分析），右邊「取消」；提示和時間用半透明的字疊在畫面上 */ root.classList.add("sw-camon"); fitVh(); const ov = h("div", "sw-camov", stage), ctop = h("div", "sw-ctop", ov), cbot = h("div", "sw-cbot", ov); clubRow(cbot); const txt = h("div", "sw-txt", ctop, "開相機…"), inf = h("small", "", ctop, ""); { const hd = h("div", "sw-hand", ctop), mk = (k, t) => { const b = h("button", "", hd, t); b.type = "button"; b.dataset.k = k; b.addEventListener("click", () => { ST.hand = k; try { localStorage.setItem("mi-swing-hand", k); } catch (e) {} paint(); guide(gDim[0], gDim[1]); }); return b; }, bs = [mk("R", "右打"), mk("L", "左打")], paint = () => bs.forEach(b => { b.classList.toggle("on", b.dataset.k === ST.hand); b.setAttribute("aria-pressed", b.dataset.k === ST.hand ? "true" : "false"); }); paint(); } const bPz = h("button", "sw-pz", cbot); bPz.type = "button"; bPz.setAttribute("aria-label", "暫停"); h("i", "", bPz); const go = h("button", "sw-rec", cbot), cx = h("button", "sw-cxl", cbot, "取消"); h("i", "", go); go.type = cx.type = "button"; go.setAttribute("aria-label", "開始錄"); go.disabled = true; cx.addEventListener("click", () => { REC.clear(); quit(); });
    ST.camStop = () => quit(); const wake = async () => { try { if (navigator.wakeLock && (!lock || lock.released)) lock = await navigator.wakeLock.request("screen"); } catch (e) {} return !!(lock && !lock.released); }, onHide = () => { if (document.hidden) { if (rec && rec.state === "recording") finish(); } else if (!over) wake(); }; document.addEventListener("visibilitychange", onHide);
    let err = null; for (const au of [{ echoCancellation: false, noiseSuppression: false, autoGainControl: false }, false]) { for (const fr of CAM.tries) { try { stream = await navigator.mediaDevices.getUserMedia({ audio: au, video: { facingMode: { ideal: "environment" }, width: { ideal: CAM.w }, height: { ideal: CAM.h }, frameRate: fr } }); break; } catch (e) { err = e; if (e && (e.name === "NotAllowedError" || e.name === "SecurityError" || e.name === "NotFoundError")) break; } } if (stream) break; }
    const camAu = !!(stream && stream.getAudioTracks().length), mimeC = (camAu && TYPES_A.find(t => MediaRecorder.isTypeSupported(t))) || mime;
    if (tok.x || over) { try { stream && stream.getTracks().forEach(t => t.stop()); } catch (e) {} return; }
    if (!stream) return quit(err && (err.name === "NotAllowedError" || err.name === "SecurityError") ? "沒有相機的權限。請在瀏覽器的設定允許這個網站用相機，或用手機的相機錄好再按「選影片」" : err && err.name === "NotFoundError" ? "這台裝置找不到相機" : "相機打不開（" + String(err && (err.name || err.message) || "").slice(0, 60) + "）");
    video.srcObject = stream; try { await video.play(); } catch (e) {}
    const tr = stream.getVideoTracks()[0], set = (tr && tr.getSettings && tr.getSettings()) || {}, fps = Math.round(set.frameRate || 0), res = Math.min(set.width || 0, set.height || 0); ST.cam = { w: set.width || 0, h: set.height || 0, fps, mime: mimeC, audio: camAu, state: "ready" };
    const awake = await wake(); ST.cam.wake = awake; /* 只寫有問題的（使用者 2026-12-10 22:29：720p、每秒幾格、螢幕不會關這些是廢話）：格數太少、沒有聲音、螢幕可能自動關 */ inf.textContent = [fps && fps < 50 ? "⚠ 每秒只有 " + fps + " 格" : "", camAu ? "" : "⚠ 沒有聲音", awake ? "" : "⚠ 螢幕可能自動關，請先把自動鎖定調長"].filter(Boolean).join("・"); inf.hidden = !inf.textContent; /* 已經畫了人站在哪裡，不再寫「手機架好，全身入鏡」（使用者 22:29） */ txt.textContent = ""; txt.hidden = true; go.disabled = false; if (tr) tr.addEventListener("ended", () => { if (rec && rec.state === "recording") finish(); else if (!over) quit("相機被關掉了"); });
    const chunks = []; let t0 = 0, finishing = false, recName = "camera.mp4", recAt = 0, acc = 0, pzOn = false; const cuts = [];
    /* 暫停（使用者 2026-12-11 05:02、05:12，參考 iPhone 相機：錄影中左邊一顆暫停鍵）：在發球台一次錄好幾個人，錄完一個先暫停、對好下一個人再繼續。
       暫停時人形和瞄準線恢復清楚，可以換右打／左打、換球桿；暫停的時間不算。每一段的交界和那一段選的球桿記在 cuts，切片段時不跨段（open() 之後用 ST.camCuts） */
    const active = () => acc + (pzOn || !t0 ? 0 : (performance.now() - t0) / 1000), segMark = () => cuts.push({ t: active(), club: ST.club });
    const setPz = on => { if (!rec || finishing || pzOn === on) return; try { on ? rec.pause() : rec.resume(); } catch (e) { return; } if (on) { acc = active(); pzOn = true; } else { segMark(); pzOn = false; t0 = performance.now(); } root.classList.toggle("sw-campz", on); bPz.classList.toggle("on", on); bPz.setAttribute("aria-label", on ? "繼續錄" : "暫停"); ST.cam.state = on ? "paused" : "rec"; dlog("錄影" + (on ? "暫停" : "繼續"), { at: +active().toFixed(1), segs: cuts.length }); showT(); };
    let showT = () => {}; bPz.addEventListener("click", () => setPz(!pzOn));
    const finish = () => { if (finishing || !rec) return; if (pzOn) { acc = active(); try { rec.resume(); } catch (e) {} } finishing = true; root.classList.remove("sw-campz"); clearInterval(tick); go.disabled = true; txt.hidden = false; txt.textContent = "整理錄影…"; try { rec.state !== "inactive" ? rec.stop() : done(); } catch (e) { done(); } };
    const done = () => { if (over) return; const secs = active(), blob = new Blob(chunks, { type: mimeC.split(";")[0] }); stopAll(); over = true; ST.cam = Object.assign(ST.cam || {}, { state: "done", secs, size: blob.size });
      if (secs < CAM.min || blob.size < 20000) { REC.clear(); ST.replaceAll = false; return ST.items.length ? (build(), flash("錄得太短，沒有分析", 6000)) : empty("錄得太短。至少錄完一整桿"); }
      REC.end(); ST.camSecs = secs; ST.camCuts = cuts.slice(); const file = new File([blob], recName, { type: blob.type, lastModified: recAt || Date.now() }); ST.replaceAll = prevReplace; ST.rawRec = file;
      open(file, true).catch(e => { console.error(e); const why = "分析錄影時出了問題（" + String(e && e.message || e).slice(0, 80) + "）"; if (ST.items.length) { build(); flash(why, 9000); } else empty(why); }); };
    go.addEventListener("click", async () => { if (rec && rec.state === "recording") return finish(); if (rec) return;
      try { rec = new MediaRecorder(stream, { mimeType: mimeC, videoBitsPerSecond: CAM.bps }); } catch (e) { return quit("這個瀏覽器不能錄影（" + String(e && e.message || e).slice(0, 60) + "）"); }
      rec.ondataavailable = e => { if (e.data && e.data.size) { chunks.push(e.data); REC.add(e.data); } }; rec.onstop = done; rec.onerror = () => finish();
      await wake();
      const d0 = new Date(), z0 = n => String(n).padStart(2, "0"); recName = `camera_${d0.getFullYear()}${z0(d0.getMonth() + 1)}${z0(d0.getDate())}_${z0(d0.getHours())}${z0(d0.getMinutes())}.${mimeC.indexOf("mp4") >= 0 ? "mp4" : "webm"}`; recAt = Date.now(); REC.begin({ t: recAt, type: mimeC.split(";")[0], name: recName });
      t0 = performance.now(); acc = 0; cuts.length = 0; segMark(); try { rec.start(1000); } catch (e) { return quit("錄影沒有開始（" + String(e && e.message || e).slice(0, 60) + "）"); } ST.cam.state = "rec"; root.classList.add("sw-camrec"); go.setAttribute("aria-label", "停止並分析"); go.classList.add("on"); 
      const show = () => { const sec = active(); txt.hidden = false; txt.textContent = (pzOn ? "已暫停 " : "") + fmt(sec) + (!pzOn && sec > CAM.max - 30 ? "（" + Math.max(0, Math.ceil(CAM.max - sec)) + " 秒後自動停）" : ""); if (sec >= CAM.max) finish(); }; showT = show; show(); tick = setInterval(show, 500); });
  };

  /* ---- 選了影片：分析後加進清單（可以再加第二段影片，拿來和第一段比較） ---- */
  const open = async (file, direct) => {
    if (ST.camStop && !direct) { try { ST.camStop(); } catch (e) {} } if (!direct) ST.rawRec = null; ST.vids.forEach(v => { if (v.bg && !ST.cmpWith) v.bg.x = true; }); ST.tok.x = true; const tok = ST.tok = { x: false }; halt();
    /* 從主畫面選了新的影片（或錄了新的）：先把舊影片整個放掉再開始。手機同時開著好幾支影片，新的那一支可能解不出來、分析到一半出錯，
       結果畫面又回到舊影片（使用者 2026-12-08 20:25：先處理 3 秒那段，回主畫面選第二段，出來的還是原來那 3 秒）。放掉之後不管成功失敗，都不可能再看到舊的 */
    if (ST.replaceAll && !ST.cmpWith && ST.vids.length) { ST.vids.forEach(x => { try { x.el.pause(); x.el2 && x.el2.pause(); x.el.removeAttribute("src"); x.el.load(); if (x.el2) { x.el2.removeAttribute("src"); x.el2.load(); } URL.revokeObjectURL(x.url); } catch (e) {} x.abufP = null; x.file = null; }); ST.vids = []; ST.items = []; ST.trash = []; ST.sheet = null; ST.k = 0; ST.cmp = -1; ST.picking = false; ST.pickV = null; stage.replaceChildren(); panel.replaceChildren(); sheet.replaceChildren(); }
    root.querySelectorAll(".sw-empty").forEach(e => e.remove()); stage.style.display = ""; panel.style.display = sheet.style.display = "none"; stage.classList.remove("cmp");
    file = await unfrag(file); if (tok.x) return; if (direct) ST.rawRec = file;
    const url = URL.createObjectURL(file), video = mkVideo(url); stage.replaceChildren(); const pane = h("div", "sw-pane", stage); pane.appendChild(video); video.className = "sw-fit";
    const fromHome = !!ST.replaceAll; let lock = null; const back = msg => { tok.x = true; ST.cmpWith = null; ST.replaceAll = false; URL.revokeObjectURL(url); try { lock && lock.release(); } catch (e) {} if (ST.items.length && !fromHome) { build(); if (msg) flash(msg, 9000); } else empty(msg); };
    dlog("開影片", { size: file.size, type: file.type, direct: !!direct, fromHome, cmp: !!ST.cmpWith, had: ST.vids.length }); try { await ready(video); if (!isFinite(video.duration)) await fixDur(video); } catch (e) { dlog("打不開", String(e && e.message || e)); return back("影片打不開。換一段試試"); } dlog("影片", { dur: +(+video.duration).toFixed(2), w: video.videoWidth, h: video.videoHeight, rec: direct && ST.camSecs ? +ST.camSecs.toFixed(2) : undefined });
    /* 相機錄的知道實際錄了幾秒：瀏覽器報的長度差太多（有的手機錄出來的檔案長度不對）就用實際的，掃描才不會跑過頭或一直停在 0% */
    if (direct && ST.camSecs > 0 && !(Math.abs(video.duration - ST.camSecs) <= Math.max(2, ST.camSecs * 0.25))) { video.__dur = ST.camSecs; dlog("影片長度不對", { dur: +(+video.duration).toFixed(2), rec: +ST.camSecs.toFixed(2) }); }
    const vDur = () => Math.min(video.duration, video.__dur || Infinity);
    /* 比較用的影片只收從這裡存出去的一桿（固定 4 秒）：超過 CMP_MAX 秒的不收、不分析（使用者 2026-12-08：長影片一定不是我們存的，先分析、存出一桿再來比） */
    if (ST.cmpWith && !(vDur() <= SWING.CFG.cmpMax + 0.05)) return back("這段太長，不是存出去的一桿。先分析、存出那一桿再來比");
    try { video.muted = true; await within(video.play(), 1500); await sleep(120); video.pause(); } catch (e) {}
    await seekTo(video, Math.min(0.2, (vDur() || 1) / 2)); await frameReady(video); if (tok.x) return;
    const ans = direct ? "go" : await new Promise(res => { const ov = h("div", "sw-ov sw-cf", stage); h("div", "sw-txt", ov, `這段影片長 ${fmt(vDur())}，要分析嗎？`); clubRow(ov); const ok = h("button", "sw-save", ov, "開始分析"), re = h("button", "sw-cxl", ov, "重選"), cx = h("button", "sw-cxl", ov, "取消"); ok.type = re.type = cx.type = "button"; h("small", "", ov, "只在這台裝置上分析，不會上傳");
      ok.addEventListener("click", () => res("go")); re.addEventListener("click", () => { res("re"); pick(); }); cx.addEventListener("click", () => res("no")); });
    stage.querySelectorAll(".sw-ov").forEach(e => e.remove()); if (tok.x) return; if (ans !== "go") return back();
    const O = overlay(() => back()); ST.log = []; let stepN = "", stepT = performance.now(); const step = n => { stepN = n; stepT = performance.now(); ST.log.push(n); O.dg.textContent = ""; }, tick = setInterval(() => { if (tok.x || !O.ov.isConnected) return clearInterval(tick); const w = (performance.now() - stepT) / 1000; if (w > 8) O.dg.textContent = `停在「${stepN}」${Math.round(w)} 秒。太久的話按取消再選一次`; }, 1000);
    step("準備"); try { lock = navigator.wakeLock && await navigator.wakeLock.request("screen"); } catch (e) {}
    try { await ready(video); } catch (e) { return back("影片打不開。請選手機錄的影片"); }
    if (tok.x) return;
    if (!(vDur() > 0.5) || !isFinite(vDur()) || !video.videoWidth) return back("讀不到畫面。換一段試試");
    try { O.txt.textContent = "載入姿勢辨識…"; await loadPose(); } catch (e) { console.error(e); return back("辨識程式載入失敗。確認網路再試"); }
    if (tok.x) return;
    /* 第一次辨識要花幾秒準備，先對第一格跑一次暖機；順便量這台裝置算一格要多久，用顯示晶片反而很慢的就改用處理器算 */
    await seekTo(video, 0); await frameReady(video); step("暖機"); poseAt(video, 0);
    const bench = () => { const t1 = performance.now(); for (let i = 0; i < 3; i++) poseAt(video, 0); return (performance.now() - t1) / 3; };
    let ms = bench();
    if (ms > 120 && ST.delegate === "GPU" && !ST.tried) { ST.tried = true; const old = ST.pl, oldMs = ms; try { O.txt.textContent = "調整辨識方式…"; await sleep(30); ST.pl = await make("VIDEO", "CPU"); ST.delegate = "CPU"; poseAt(video, 0); ms = bench(); if (ms > oldMs) { ST.pl.close && ST.pl.close(); ST.pl = old; ST.delegate = "GPU"; ms = oldMs; } else { old.close && old.close(); if (ST.pi && ST.piDel === "GPU") { try { ST.pi.close && ST.pi.close(); } catch (e) {} ST.pi = null; } } } catch (e) { ST.pl = old; ST.delegate = "GPU"; } }
    ST.dms = ms; if (tok.x) return;
    const t0 = performance.now(); let found = 0, lastDet = 0; step("找揮桿");
    let res = await scan(video, tok, (p, samples) => { stepT = performance.now(); O.fill.style.width = Math.round(p * 100) + "%";
      if (performance.now() - lastDet > 1500) { lastDet = performance.now(); found = SWING.detect(samples, vDur()).swings.length; }
      O.txt.textContent = `找揮桿 ${Math.round(p * 100)}%` + (found ? `・已找到 ${found} 桿` : ""); });
    if (tok.x) return; step("整理"); O.txt.textContent = "整理中…"; await sleep(0);
    /* 邊播邊取的畫格太稀（裝置太慢、播放被系統暫停）就改成一格一格跳著重掃，寧可慢也不要漏掉揮桿 */
    /* 沒有動作的地方本來就取得疏（使用者 2026-12-09 21:02），要照兩種取樣該有的格數算，不然會誤以為太稀、又整段一格一格重掃 */ if (!res.stuck && res.frames < (res.need || vDur() * SWING.CFG.hz) * 0.55) { step("仔細找揮桿"); res = await scan(video, tok, p => { stepT = performance.now(); O.fill.style.width = Math.round(p * 100) + "%"; O.txt.textContent = `仔細找揮桿 ${Math.round(p * 100)}%`; }, true); }
    if (tok.x) return;
    let D = SWING.detect(res.samples, vDur());
    if (!D.swings.length) { const D2 = SWING.detect(res.samples, vDur(), { relax: true }); if (D2.swings.length) D = D2; }
    /* 掃完就先給看（使用者 2026-12-09：不要讓人乾等）：每一桿的關鍵畫面校正、找球改到背景一桿一桿做（bgStart）。
       比較用的另一段（從這裡存出去的一桿，很短）照舊全部做完才顯示 */
    let noPrg = ""; try { noPrg = localStorage.getItem("__swing_noprog") || ""; } catch (e) {} const useProg = !ST.cmpWith && !noPrg && D.swings.length <= 40;
    const cutsD = direct && ST.camCuts && ST.camCuts.length > 1 ? ST.camCuts : null; D.swings.forEach(S => { S.club = ST.club; if (cutsD && S.keys) { /* 暫停過的錄影：片段不跨段，球桿用那一段選的 */ let a = 0; cutsD.forEach((c, q) => { if (c.t <= S.keys.hit + 0.05) a = q; }); S.club = cutsD[a].club; S.t0 = Math.max(S.t0, cutsD[a].t + 0.02); if (cutsD[a + 1]) S.t1 = Math.min(S.t1, cutsD[a + 1].t - 0.02); } S.box = SWING.bbox(res.samples, S); S.tbox = SWING.bbox(res.samples, S, true); S.st = useProg ? { mov: 0, ball: 0 } : { mov: 2, ball: 2 }; });
    if (!useProg && D.swings.length <= 40) for (let i = 0; i < D.swings.length; i++) { if (tok.x) return; step(`校正關鍵畫面 ${i + 1}/${D.swings.length}`); O.txt.textContent = `校正關鍵畫面 ${i + 1}/${D.swings.length}`; O.fill.style.width = Math.round(100 * i / D.swings.length) + "%"; const rt = { dead: false, get x() { return tok.x || this.dead; } };
      D.swings[i].box = SWING.bbox(res.samples, D.swings[i]); D.swings[i].tbox = SWING.bbox(res.samples, D.swings[i], true);
      try { await within(refine(video, D.swings[i], rt, res.fd), 40000); } catch (e) { rt.dead = true; console.error(e); ST.log.push("校正失敗 " + (e && e.message || e)); await sleep(300); }
      if (!rt.x) { step(`找球 ${i + 1}/${D.swings.length}`); O.txt.textContent = `找球的軌跡 ${i + 1}/${D.swings.length}`; const bt = { dead: false, get x() { return tok.x || this.dead; } }; try { await within(findBall(video, D.swings[i], bt, res.fd), 45000); } catch (e) { bt.dead = true; D.swings[i].ball = null; console.error(e); ST.log.push("找球失敗 " + (e && e.message || e)); dlog("找球失敗", String(e && e.message || e)); await sleep(200); } } }
    if (tok.x) return; step("畫面"); clearInterval(tick);
    /* 一桿都找不到的影片不收：不能對時間、不能比較，留著也沒有用（使用者 2026-12-08） */
    ST.last = { samples: res.samples, swings: D.swings, rejected: D.rejected, dur: vDur(), fd: res.fd }; { const g = res.samples.filter(Boolean), hs = g.map(z => z.h).filter(x => x === x).sort((p, q) => p - q); ST.lastSamples = res.samples; dlog("掃描", { dense: res.dense, idle: res.idle, rate: res.rate, msF: res.ms1, msDraw: ST.dDraw ? +ST.dDraw.toFixed(1) : null, n: res.samples.length, got: g.length, fd: +res.fd.toFixed(4), frames: res.frames, hmin: hs.length ? +hs[0].toFixed(2) : null, hmed: hs.length ? +hs[hs.length >> 1].toFixed(2) : null, hmax: hs.length ? +hs[hs.length - 1].toFixed(2) : null, swings: D.swings.map(S => +S.keys.hit.toFixed(1)), rejected: (D.rejected || []).length, why: (D.rejected || []).reduce((o, r) => { const k = String(r.why).replace(/ -?\d+$/, ""); o[k] = (o[k] || 0) + 1; return o; }, {}), hz: +(g.length / Math.max(1, vDur())).toFixed(1), ball: D.swings.map(S => (S.ball ? S.ball.n : 0)), piFail: ST.piFail || "", ms: Math.round(performance.now() - t0) }); }
    if (!D.swings.length) { const g0 = res.samples.filter(Boolean).length; return back(g0 < res.samples.length * 0.3 || g0 < 5 ? "畫面裡找不到人。全身入鏡再試一次" : "找不到揮桿。從站好開始，打完整的一桿"); }
    try { lock && lock.release(); } catch (e) {}
    /* 拍攝時間：相機錄的用開始錄的時間；從相簿選的讀影片裡記的時間；從這裡存出去的一桿（很短）不讀：那是存檔的時間，而且畫面上已經有日期了 */
    let when = null; if (direct) when = file.lastModified || null; else if (!(vDur() <= SWING.CFG.cmpMax + 0.05)) { try { const mv = await within(moovOf(file), 8000); when = mv ? SWING.shotDate(mv) : null; } catch (e) { when = null; } } dlog("拍攝時間", when ? new Date(when).toISOString() : "沒有");
    const got = res.samples.filter(Boolean).length, V = { file, id: ST.vids.length, tag: String.fromCharCode(65 + ST.vids.length % 26), name: file.name, url, el: video, el2: null, dur: vDur(), fd: res.fd, asp: video.videoWidth / video.videoHeight, when, samples: res.samples, rejected: D.rejected, scanMs: Math.round(performance.now() - t0) };
    V.frame = SWING.framing(D.swings.length ? res.samples.filter(z => z && D.swings.some(S => z.t >= S.t0 && z.t <= S.t1)) : res.samples);
    const keepV = ST.cmpWith && ST.items.indexOf(ST.cmpWith) >= 0 ? ST.cmpWith.v : null; if (ST.replaceAll || keepV) { ST.vids.filter(x => x !== keepV).forEach(x => { try { x.el.pause(); x.el2 && x.el2.pause(); x.el.removeAttribute("src"); x.el.load(); URL.revokeObjectURL(x.url); } catch (e) {} }); ST.vids = ST.vids.filter(x => x === keepV); ST.items = ST.items.filter(x => x.v === keepV); if (keepV) keepV.tag = "A"; V.id = ST.vids.length; V.tag = String.fromCharCode(65 + ST.vids.length); } ST.replaceAll = false;
    if (direct && D.swings.length) REC.clear(); ST.vids.push(V); const first = ST.items.length;
    if (D.swings.length) D.swings.forEach((S, i) => { post(V, S); if (S.st.mov < 2) S.m = null; ST.items.push({ v: V, s: S, n: i + 1 }); });
    else { V.note = got < res.samples.length * 0.3 || got < 5 ? "畫面裡找不到人" : "找不到揮桿"; ST.items.push({ v: V, s: { t0: 0, t1: vDur(), keys: null }, n: 0, whole: true }); }
    const cw = ST.cmpWith ? ST.items.indexOf(ST.cmpWith) : -1; ST.cmpWith = null; ST.picking = false; ST.pickV = null;
    if (cw >= 0 && D.swings.length) { ST.k = cw; ST.cmp = first; } else { ST.k = first; ST.cmp = -1; } build();
    if (useProg) dlog("先給看", { swings: D.swings.length, ms: Math.round(performance.now() - t0) });
  };

  /* ---- 背景分析（使用者 2026-12-09）：掃完整段就進回看畫面，每一桿的「動作」（校正關鍵畫面、量角度）和「球」（找軌跡）在背景一桿一桿做。
     正在看的那一桿先做；用另一個影片元件做，不動畫面上那一支；刪掉的不做（復原了再補）；回主畫面就停，回來接著做 ---- */
  const post = (V, S) => { S.pbox = SWING.bbox(V.samples, S); S.box = SWING.reach(S.pbox, S.pose && S.pose.addr, V.asp); try { S.m = SWING.analyze(S, V.asp); if (S.m) S.m.chip = !!S.chip; } catch (e) { console.error(e); S.m = null; } };
  const pend = V => ST.items.filter(x => !x.whole && x.v === V && x.s.st && (x.s.st.mov < 2 || x.s.st.ball < 2));
  ST.bgBusy = () => ST.vids.some(V => pend(V).length > 0);
  const bgPaint = S => { try { ST.bgPaint && ST.bgPaint(S); } catch (e) { console.error(e); } };
  const bgStart = V => { if (!V || (V.bg && !V.bg.x) || !pend(V).length) return; const tk = V.bg = { x: false }, alive = () => !tk.x && ST.vids.indexOf(V) >= 0;
    (async () => { const t0 = performance.now(); let ea = null, lock = null, nDone = 0; ST.noPlay = false; try { lock = navigator.wakeLock && await navigator.wakeLock.request("screen"); } catch (e) {}
      try { ea = mkVideo(V.url); await within(ready(ea), 15000); await seekTo(ea, Math.min(0.1, V.dur / 2)); } catch (e) { dlog("背景分析的影片打不開，改用畫面上那一支", String(e && e.message || e)); ea = V.el; }
      /* 背景那支影片沒反應（使用者 2026-12-10 16:28、16:30 iPhone：播放一格都沒有、之後一格一格跳也卡住，切到別的 App 再回來才恢復）：
         跳一格等了 2.5 秒還沒好兩次、或播放抓不到第一格，就把這支丟掉、換一支新的（不放進看不見的容器，只一格一格跳，和 v130 以前一樣），這一桿重做一次 */
      try { if (localStorage.getItem("__swing_bgsick") && ea !== V.el) ea.__sick = true; } catch (e) {} let heals = 0; const sick = () => ea && ea !== V.el && ((ea.__to || 0) >= 2 || !!ea.__sick);
      const heal = async () => { if (heals >= 3) return false; heals++; dlog("背景影片沒反應，換一支新的", { to: ea.__to || 0, play: !!ea.__sick, hidden: document.hidden, n: heals }); try { ea.pause(); ea.removeAttribute("src"); ea.load(); ea.remove(); } catch (e) {} ST.noPlay = true; try { ea = mkVideo(V.url); await within(ready(ea), 15000); await seekTo(ea, Math.min(0.1, V.dur / 2)); return true; } catch (e) { dlog("背景分析的影片打不開，改用畫面上那一支", String(e && e.message || e)); ea = V.el; return true; } };
      while (alive()) { const P = pend(V); if (!P.length) break; const now = ST.items[ST.k], it = P.find(x => x === now) || (ST.cmp >= 0 && P.find(x => x === ST.items[ST.cmp])) || P[0], S = it.s;
        if (sick()) await heal();
        if (S.st.mov < 2) { const K0 = Object.assign({}, S.keys), T0 = S.t0, B0 = S.box; S.st.mov = 1; bgPaint(); const ta = performance.now();
          for (let tr = 0; tr < 2; tr++) { if (tr) { if (!sick() || !(await heal())) break; S.keys = Object.assign({}, K0); S.t0 = T0; } S.box = SWING.bbox(V.samples, S); const rt = { dead: false, get x() { return !alive() || this.dead || sick(); } };
            try { await within(refine(ea, S, rt, V.fd), 40000); } catch (e) { rt.dead = true; console.error(e); dlog("校正失敗", String(e && e.message || e)); } if (!alive() || !sick()) break; }
          if (!alive()) { S.keys = K0; S.t0 = T0; S.box = B0; S.st.mov = 0; break; } post(V, S); S.st.mov = 2; S.msMov = Math.round(performance.now() - ta); bgPaint(S); }
        if (S.st.ball < 2) { S.st.ball = 1; bgPaint(); const tb = performance.now();
          for (let tr = 0; tr < 2; tr++) { if (tr && (!sick() || !(await heal()))) break; const bt = { dead: false, get x() { return !alive() || this.dead || sick(); } };
            try { await within(findBall(ea, S, bt, V.fd), 45000); } catch (e) { bt.dead = true; S.ball = null; console.error(e); dlog("找球失敗", String(e && e.message || e)); } if (!alive() || !sick()) break; }
          if (!alive()) { S.ball = null; S.st.ball = 0; break; } S.st.ball = 2; S.msBall = Math.round(performance.now() - tb); nDone++; dlog("背景分析", { n: it.n, mov: S.msMov || 0, ball: S.msBall, play: [S.refPlay || 0, S.grabPlay || 0] }); bgPaint(S); }
        await sleep(0); }
      if (ea && ea !== V.el) { try { ea.removeAttribute("src"); ea.load(); ea.remove(); } catch (e) {} } try { lock && lock.release(); } catch (e) {}
      dlog(alive() ? "背景分析完成" : "背景分析暫停", { n: nDone, left: pend(V).length, ms: Math.round(performance.now() - t0) }); if (V.bg === tk) V.bg = null; bgPaint(); })().catch(e => { console.error(e); dlog("背景分析出錯", String(e && e.message || e)); if (V.bg === tk) V.bg = null; bgPaint(); }); };

  /* ---- 回看 ---- */
  let halt = () => {}, flash = () => {};
  const build = () => {
    root.classList.remove("sw-busy"); fitVh(); setTimeout(fitVh, 400); halt(); stage.style.display = panel.style.display = ""; stage.replaceChildren(); panel.replaceChildren();
    let raf = 0, want = null, seeking = false, skBusy = false, dead = false;
    ST.dragT = null;
    halt = () => { dead = true; cancelAnimationFrame(raf); ST.vids.forEach(v => { try { v.el.pause(); v.el2 && v.el2.pause(); } catch (e) {} }); };
    const A = () => ST.items[ST.k], B = () => (ST.cmp >= 0 ? ST.items[ST.cmp] : null), cur = () => A().s, vidA = () => A().v.el;
    const vidB = () => { const b = B(); if (!b) return null; if (b.v !== A().v) return b.v.el; if (!b.v.el2) b.v.el2 = mkVideo(b.v.url); return b.v.el2; };
    const fdA = () => A().v.fd, clamp = t => Math.max(cur().t0, Math.min(cur().t1 - 0.001, t)), tNow = () => (want != null ? want : vidA().currentTime);
    ST.video = vidA(); ST.fd = fdA(); ST.swings = ST.items.filter(x => !x.whole).map(x => x.s); ST.samples = A().v.samples; ST.whole = !!A().whole; ST.note = A().v.note || ""; ST.frame = A().v.frame; ST.scanMs = A().v.scanMs; ST.rejected = A().v.rejected;
    /* 左右兩格：每一格裡的影片照人的範圍放大（比較時兩邊的人一樣大），上面疊一層畫骨架的畫布 */
    const panes = [];
    const mkPane = (it, video) => { const pane = h("div", "sw-pane", stage), inner = h("div", "sw-in", pane), cv = document.createElement("canvas"), an = document.createElement("canvas"), bl = document.createElement("canvas"); inner.appendChild(video); inner.appendChild(cv); inner.appendChild(an); inner.appendChild(bl); video.className = ""; const lab = h("span", "sw-lab", pane, label(it)), tip = h("span", "sw-tip", pane); tip.style.display = "none"; const P = { it, video, pane, inner, cv, an, bl, lab, tip }; panes.push(P); return P; };
    const paneRef = P => P.pane.clientWidth * Math.min(2, devicePixelRatio || 1);
    const label = it => (it.whole ? "整段" : (ST.vids.length > 1 ? it.v.tag : "") + it.n);
    const layout0 = () => panes.forEach(P => { const pw = P.pane.clientWidth, ph = P.pane.clientHeight, asp = P.it.v.asp; if (!pw || !ph) return; let iw = pw, ih = pw / asp; if (ih > ph) { ih = ph; iw = ph * asp; }
      let z = 1, cx = 0.5, cy = 0.5; const bx = panes.length > 1 ? P.it.s.box : ST.zoom ? vboxOf(P.it.s) : null; const ph2 = bx && ph > 320 ? ph - ((stage.querySelector(".sw-ctl") || {}).offsetHeight || 0) : ph; /* 放大到人時，人排在下面那一列播放鍵和滾輪的上面，腳和球不被蓋住 */ if (bx) { const zW = pw / ((bx[1] - bx[0]) * iw); z = Math.min(zW, ph2 / ((bx[3] - bx[2]) * ih) / PAD(), 4); cx = (bx[0] + bx[1]) / 2; z = Math.max(1, z); /* 人小一點優先（使用者 2026-12-10 19:04：填滿畫面時人還是太大、有壓迫感）：最多退到整個畫面；但人站在邊邊時（19:30：人為什麼沒有移到中間）再放大一點把人移到中間，放到人佔畫面高度一半為止 */ { const zc = pw / (2 * Math.max(0.05, Math.min(cx, 1 - cx)) * iw), zP = ph2 * 0.5 / ((bx[3] - bx[2]) * ih); z = Math.max(z, Math.min(zc, zP, 4)); } cy = (bx[2] + bx[3]) / 2 - Math.max(0, ph2 / (ih * z) - (bx[3] - bx[2])) * (SKY() - 0.5); }
      const w = iw * z, hh = ih * z, left = Math.min(Math.max(pw - w, 0) / 2 + 0, Math.max(pw - w, pw / 2 - w * cx)), top = Math.min(Math.max(ph - hh, 0) / 2, Math.max(ph - hh, ph2 / 2 - hh * cy));
      Object.assign(P.inner.style, { width: w + "px", height: hh + "px", left: (w <= pw ? (pw - w) / 2 : Math.min(0, Math.max(pw - w, pw / 2 - w * cx))) + "px", top: (hh <= ph ? (ph - hh) / 2 : Math.min(0, Math.max(ph - hh, ph2 / 2 - hh * cy))) + "px" });
      const dpr = Math.min(2, devicePixelRatio || 1); if (P.cv.width !== Math.round(w * dpr)) { P.cv.width = P.an.width = P.bl.width = Math.round(w * dpr); P.cv.height = P.an.height = P.bl.height = Math.round(hh * dpr); } });
    const drawBall = () => panes.forEach(P => { const g = P.bl.getContext("2d"); g.clearRect(0, 0, P.bl.width, P.bl.height); if (ST.sheet && !P.it.whole && !ST.full) planePaint(g, P.it.s, P.bl.width, P.bl.height, paneRef(P)); if (P.it.s.ball) ballPaint(g, P.it.s.ball, P.video.currentTime, 0, 0, P.bl.width, P.bl.height, paneRef(P)); }), layout = () => { layout0(); drawBall(); };
    const drawSkel = async () => { if (!ST.skel) { panes.forEach(P => P.cv.getContext("2d").clearRect(0, 0, P.cv.width, P.cv.height)); return; } if (skBusy) return; skBusy = true;
      try { for (const P of panes) { const lm = await poseImg(P.video), g = P.cv.getContext("2d"), W = P.cv.width, H = P.cv.height; g.clearRect(0, 0, W, H); if (!lm || dead) continue; skelPaint(g, lm, 0, 0, W, H, paneRef(P)); } } catch (e) { console.error(e); }
      skBusy = false; };
    if (ST.zoom == null) ST.zoom = true;
    mkPane(A(), vidA()); if (B()) mkPane(B(), vidB()); stage.classList.toggle("cmp", panes.length > 1);
    /* 人有時近有時遠：單獨看一桿也照人的範圍放大，每一桿人一樣大；右上角可以切回原始畫面 */
    /* 按鈕寫「按了會變成什麼」，前面加圖示（使用者 2026-12-10 12:27：「原始畫面」看不懂）：放大時寫「看全景」（往外擴的箭頭），全景時寫「放大到人」（往內縮的箭頭） */
    if (panes.length === 1 && !A().whole && cur().box) { const zb = h("button", "sw-zm", stage); zb.type = "button"; const zl = () => { zb.innerHTML = (ST.zoom ? ICO.zoomOut : ICO.zoomIn) + "<span>" + (ST.zoom ? "看全景" : "放大到人") + "</span>"; zb.setAttribute("aria-label", ST.zoom ? "看全景" : "放大到人"); }; zl(); zb.addEventListener("click", e => { e.stopPropagation(); ST.zoom = !ST.zoom; zl(); layout(); drawSkel(); drawAnn(); }); }

    if (ST.note) h("p", "sw-err", panel, ST.note);
    const msg = h("p", "sw-msg", panel); msg.style.display = "none"; let msgT = 0; flash = (t, ms) => { msg.textContent = t; msg.style.display = t ? "" : "none"; clearTimeout(msgT); if (t && !ST.picking) msgT = setTimeout(() => (msg.style.display = "none"), ms || 3500); };
    const keys = h("div", "sw-keys", stage), kb = {};
    KEYS.forEach(([k, name]) => { const b = h("button", "", keys, name); b.type = "button"; kb[k] = b; b.addEventListener("click", () => { const K = cur().keys; if (!K) return; pause(); ST.tipK = k; go(K[k]); }); });
    /* 「詳細」打開後原地變成「收起」，「唸出來」就在它正下方：用哪一隻手打開，就用同一隻手收起（使用者 2026-12-10 09:36、11:01） */
    const bMore = h("button", "more", keys, "詳細"); bMore.type = "button"; bMore.addEventListener("click", () => { pause(); if (ST.full) { ST.full = false; try { window.speechSynthesis && speechSynthesis.cancel(); } catch (e) {} } else ST.full = true; showSheet(); });
    const bRead = h("button", "rd", keys, "唸出來"); bRead.type = "button"; if (!window.speechSynthesis) bRead.disabled = true; bRead.addEventListener("click", () => { try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(SWING.adviceText(adv(cur()))); u.lang = "zh-TW"; speechSynthesis.speak(u); } catch (e) {} });
    /* 細調用的滾輪：整條刻度跟著手指走，一格刻度＝影片一格，不管這一桿多長都一樣細（專業揮桿軟體的做法） */
    /* 播放鍵＋滾輪＋倍率疊在影片最下面一條半透明的列（使用者 2026-12-10 11:16–11:22，參考 Google 相簿：播放鍵在左下、旁邊是進度條；電腦滑鼠移進影片才出現，移開就收起；手機一直疊著）。
       放大到人的時候，人的範圍排在這一列上面，腳和球不會被蓋住；播放鍵不放在影片中間（停下來看關鍵畫面時會蓋住人和畫的線）；點影片照舊是播放／暫停 */
    const ctl = h("div", "sw-ctl", stage), bPlay = h("button", "sw-play", ctl); h("i", "", bPlay); bPlay.setAttribute("aria-label", "播放");
    const jog = h("div", "sw-jog", ctl), tape = h("div", "sw-tape", jog), needle = h("i", "sw-needle", jog); jog.setAttribute("aria-label", "拖曳細調時間"); let marks = [];
    const bRate = h("button", "sw-rt", ctl, ST.rate + "×"); bRate.setAttribute("aria-label", "播放速度");
    const tapIc = h("div", "sw-tapic", stage); h("i", "", tapIc);
    const row = h("div", "sw-row", panel), list = h("div", "sw-list", row);
    const acts = h("div", "sw-acts", panel), bCmp = h("button", "", acts, "比較"), bSk = h("button", "", acts, "骨架"), bAn = h("button", "", acts, "分析"), bSave = h("button", "", acts, "存檔"), bAdd = h("button", "", acts, "主畫面");
    /* 刪掉不要的一桿（打壞的、認錯的）：按兩下才刪，刪了可以復原；剩下的才算平均、才會存進「全部合成」 */
    ST.trash = (ST.trash || []).filter(x => ST.vids.indexOf(x.v) >= 0); const nKeep = ST.items.filter(x => !x.whole && x.v === A().v).length, nGone = ST.trash.filter(x => x.v === A().v).length;
    /* 刪除放在影片上、寫清楚是刪「揮桿」（使用者 2026-12-08：放在下面那一列會誤會是刪什麼）；按了先問一次 */
    if (!ST.whole && ST.cmp < 0 && !ST.picking && nKeep > 1) { const bDel = h("button", "sw-delv", stage, "刪除揮桿"); bDel.type = "button"; bDel.addEventListener("click", e => { e.stopPropagation(); pause(); stage.querySelectorAll(".sw-ov,.sw-menu").forEach(x => x.remove());
      const ov = h("div", "sw-ov sw-dq", stage); h("div", "sw-txt", ov, `確定要刪除第 ${A().n} 桿這個揮桿片段嗎？`); const yes = h("button", "sw-save sw-dyes", ov, "刪除"), no = h("button", "sw-cxl", ov, "取消"); yes.type = no.type = "button"; no.addEventListener("click", () => ov.remove());
      yes.addEventListener("click", () => { const it = A(); ST.trash.push(it); ST.items.splice(ST.k, 1); let k = ST.items.findIndex((x, i) => i >= ST.k && x.v === it.v && !x.whole); if (k < 0) k = ST.items.map(x => x.v === it.v && !x.whole).lastIndexOf(true); ST.k = Math.max(0, k); ST.full = false; build();  }); }); }
    const foot = h("div", "sw-foot", panel), fc = h("span", "", foot, ST.whole ? "整段影片" : nGone ? `共 ${nKeep} 桿・刪了 ${nGone} 桿` : "");
    if (nGone && !ST.whole) { const ub = h("button", "sw-undo", fc, "復原"); ub.type = "button"; ub.addEventListener("click", () => { const i = ST.trash.map(x => x.v === A().v).lastIndexOf(true); if (i < 0) return; const it = ST.trash.splice(i, 1)[0], curIt = A(); let at = ST.items.findIndex(x => x.v === it.v && !x.whole && x.n > it.n); if (at < 0) { at = ST.items.map(x => x.v === it.v).lastIndexOf(true) + 1; } ST.items.splice(at, 0, it); ST.k = ST.items.indexOf(it); ST.cmp = -1; ST.picking = false; build(); }); } if (!foot.textContent) foot.style.display = "none";
    root.querySelectorAll("button").forEach(b => (b.type = "button")); bRate.classList.toggle("on", ST.rate !== 1); bSk.classList.toggle("on", ST.skel); bCmp.classList.toggle("on", ST.cmp >= 0 || ST.picking); if (ST.cmp >= 0 || ST.picking) bCmp.textContent = "結束比較"; bCmp.classList.add("sm");
    if (ST.whole) { bAn.disabled = true; bCmp.disabled = true; }
    const tapeFor = () => { const S = cur(), n = Math.max(1, Math.round((S.t1 - S.t0) / fdA())); tape.style.width = n * PXF + "px"; marks.forEach(m => m.remove()); marks = [];
      if (S.keys) KEYS.forEach(([k, name]) => { const m = h("b", "sw-mk" + (k === "hit" ? " hit" : ""), tape, name[0]); m.style.left = (S.keys[k] - S.t0) / fdA() * PXF + "px"; marks.push(m); }); };
    /* 停在站姿、頂點、擊球的畫面時，把量到的東西直接畫在人身上：黃線＝量到的，白色虛線＝參考（站姿是參考範圍，擊球是站姿時的那條線），下面一行字寫結論 */
    const tipOf = (S, k) => { const a = adv(S); if (!a) return null; const L = a.items.filter(x => x.key === k && x.tip); return L.find(x => x.lv === "warn") || L[0] || null; }, warnOf = (S, k, t) => { const a = adv(S); return !!(a && a.items.some(x => x.key === k && x.lv === "warn" && x.t.indexOf(t) >= 0)); };
    const drawAnn = () => { const S0 = cur(), t0 = tNow(); let k = S0.keys ? ["addr", "top", "hit", "fin"].find(x => Math.abs(t0 - S0.keys[x]) <= Math.max(fdA() * 0.75, 0.02)) : null; /* 結論只在按了關鍵畫面鍵（或詳細裡的「看…」）停下來時才出現，一播放、一拖就不見（使用者 2026-12-10 11:17） */ if (k !== ST.tipK) k = null; panes.forEach(P => { const g = P.an.getContext("2d"), W = P.an.width, H = P.an.height, S = P.it.s; g.clearRect(0, 0, W, H); P.tip.style.display = "none"; if (!k || ST.full || !ST.sheet || !S.keys || !S.pose || !S.pose[k] || !S.m || !vidA().paused) return;
      const it = tipOf(S, k); if (!it) return;
      const j = S.pose[k], X = n => [j[n][0] * W, j[n][1] * H], mid = (a, b) => [(X(a)[0] + X(b)[0]) / 2, (X(a)[1] + X(b)[1]) / 2], Sm = mid("ls", "rs"), Hm = mid("lh", "rh"), tor = Math.hypot(Sm[0] - Hm[0], Sm[1] - Hm[1]), lw = Math.max(2.5, paneRef(P) / 150);
      const ang = (a, b, c) => { const v1 = [a[0] - b[0], a[1] - b[1]], v2 = [c[0] - b[0], c[1] - b[1]], dd = (v1[0] * v2[0] + v1[1] * v2[1]) / ((Math.hypot(...v1) * Math.hypot(...v2)) || 1e-6); return Math.acos(Math.max(-1, Math.min(1, dd))) * 180 / Math.PI; };
      const line = (a, b, c, dash) => { g.strokeStyle = c; g.lineWidth = lw; g.setLineDash(dash ? [lw * 2.5, lw * 2.5] : []); g.lineCap = "round"; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); g.setLineDash([]); };
      const ext = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], YEL = "#ffd23f", REF = "rgba(255,255,255,.9)";
      const dot = (p, c, r, hollow) => { g.beginPath(); g.arc(p[0], p[1], r, 0, 7); if (hollow) { g.strokeStyle = c; g.lineWidth = lw; g.setLineDash([lw * 2, lw * 2]); g.stroke(); g.setLineDash([]); } else { g.fillStyle = c; g.fill(); } };
      const rot = (p, o, deg) => { const a = deg * Math.PI / 180, x = p[0] - o[0], y = p[1] - o[1]; return [o[0] + x * Math.cos(a) - y * Math.sin(a), o[1] + x * Math.sin(a) + y * Math.cos(a)]; };
      if (k === "addr") { const dir = (Sm[0] - Hm[0] || j.nose[0] * W - Hm[0]) >= 0 ? 1 : -1, cur0 = Math.atan2(Math.abs(Sm[0] - Hm[0]), Hm[1] - Sm[1]) * 180 / Math.PI, tgt = (SWING.ADV.ref[0] + SWING.ADV.ref[1]) / 2, ray = d => [Hm[0] + dir * Math.sin(d * Math.PI / 180) * tor * 1.25, Hm[1] - Math.cos(d * Math.PI / 180) * tor * 1.25], r0 = ray(SWING.ADV.ref[0]), r1 = ray(SWING.ADV.ref[1]);
        g.fillStyle = "rgba(255,255,255,.16)"; g.beginPath(); g.moveTo(Hm[0], Hm[1]); g.lineTo(r0[0], r0[1]); g.lineTo(r1[0], r1[1]); g.closePath(); g.fill(); line(Hm, r0, REF, true); line(Hm, r1, REF, true);
        if (it.lv === "warn") { const d = dir * (tgt - cur0), gs = rot(Sm, Hm, d), gn = rot(X("nose"), Hm, d); line(Hm, gs, REF, true); dot(gs, REF, lw * 1.6); dot(gn, REF, tor * 0.2, true); }
        line(Hm, ext(Hm, Sm, 1.25), YEL); }
      else if (k === "top") { const Wm = mid("lw", "rw"); line([Sm[0] - tor * 0.7, Sm[1]], [Sm[0] + tor * 0.7, Sm[1]], REF, true); line([Wm[0], Sm[1]], Wm, YEL); dot(Wm, YEL, lw * 2);
        if (warnOf(S, "top", "手肘") && S.m.trailSide) { const d = S.m.trailSide, sh = X(d + "s"), el = X(d + "e"), wr = X(d + "w"), over = S.m.trailElbow - (SWING.ADV.elbow[0] + SWING.ADV.elbow[1]) / 2, c1 = rot(wr, el, over), c2 = rot(wr, el, -over), a1 = 180 - ang(sh, el, c1), gw = Math.abs(a1 - (S.m.trailElbow - over)) < Math.abs(180 - ang(sh, el, c2) - (S.m.trailElbow - over)) ? c1 : c2; line(sh, el, YEL); line(el, wr, YEL); line(el, gw, REF, true); dot(gw, REF, lw * 2.2, true); } }
      else if (k === "fin") { const Wm = mid("lw", "rw"), N = X("nose"), tg = [Wm[0], N[1] + tor * 0.05]; dot(Wm, YEL, lw * 2); if (it.lv === "warn") { line(Wm, tg, REF, true); dot(tg, REF, lw * 2.6, true); } line([N[0] - tor * 0.6, N[1]], [N[0] + tor * 0.6, N[1]], REF, true); }
      else { const a = S.pose.addr; if (a) { const AS = [(a.ls[0] + a.rs[0]) / 2 * W, (a.ls[1] + a.rs[1]) / 2 * H], AH = [(a.lh[0] + a.rh[0]) / 2 * W, (a.lh[1] + a.rh[1]) / 2 * H]; line(AH, ext(AH, AS, 1.25), REF, true); } line(Hm, ext(Hm, Sm, 1.25), YEL); }
      P.tip.textContent = (it.lv === "warn" ? "⚠ " : "") + (panes.length > 1 ? it.tip.replace(/（.*）$/, "") : it.tip + (it.cue ? "\n" + it.cue : "")); P.tip.className = "sw-tip" + (it.lv === "warn" ? " warn" : ""); P.tip.style.display = ""; }); };
    /* 滾輪要跟手（使用者 2026-12-10 12:19、12:25：電腦和手機拖起來都頓頓的）：刻度和時間標籤照手指的位置馬上動，不等影片跳完；影片只跳最新的那一格（go() 跳完一格才接下一個，不排隊）；放開時手指還在動就照慣性滑一段再停（像 iPhone 相簿） */
    const tLab = h("div", "sw-tlab", stage); let tLabT = 0;
    const showT = t => { const S = cur(); if (!S) return; let tx; if (S.keys && !A().whole) { const r = t - S.keys.hit; tx = Math.abs(r) < fdA() * 0.5 ? "擊球" : (r < 0 ? "擊球前 " : "擊球後 ") + Math.abs(r).toFixed(2) + " 秒"; } else tx = (t - S.t0).toFixed(2) + " 秒"; tLab.textContent = tx; tLab.classList.add("on"); clearTimeout(tLabT); tLabT = setTimeout(() => tLab.classList.remove("on"), 1200); };
    let glide = 0; const stopGlide = () => { cancelAnimationFrame(glide); glide = 0; };
    const dragTo = t => { const c = clamp(t); ST.dragT = c; paint(); showT(c); go(c); return c; };
    const endDrag = () => { stopGlide(); const t = ST.dragT; ST.dragT = null; if (t != null) { const S = cur(); go(S.t0 + Math.round((t - S.t0) / fdA()) * fdA()); } };
    const scrub = el => { let drag = null;
      el.addEventListener("pointerdown", e => { if (e.target.closest && (e.target.closest(".sw-ov,.sw-keys,.sw-full,.sw-menu,.sw-zm,.sw-delv,.sw-play,.sw-rt,.sw-rtm") || (el === stage && e.target.closest(".sw-jog,.sw-ctl")))) return; if (glide) endDrag(); drag = { x: e.clientX, t: tNow(), moved: false, id: e.pointerId, hist: [[performance.now(), e.clientX]] }; });
      el.addEventListener("pointermove", e => { if (!drag) return; const dx = e.clientX - drag.x; if (!drag.moved && Math.abs(dx) < 6) return; if (!drag.moved) { drag.moved = true; ST.tipK = null; pause(); el.setPointerCapture && el.setPointerCapture(drag.id); el.classList.add("drag"); stage.classList.add("sw-drag"); } const now = performance.now(); drag.hist.push([now, e.clientX]); while (drag.hist.length > 2 && now - drag.hist[0][0] > 90) drag.hist.shift(); dragTo(drag.t - (e.clientX - drag.x) / PXF * fdA()); e.preventDefault(); });
      const up = e => { const d = drag; drag = null; el.classList.remove("drag"); stage.classList.remove("sw-drag"); if (d && !d.moved && el === stage && e.type === "pointerup") { toggle(); tapIc.classList.toggle("pz", !vidA().paused); tapIc.classList.remove("go"); void tapIc.offsetWidth; tapIc.classList.add("go"); return; }
        if (!d || !d.moved) return; const H = d.hist, a = H[0], b = H[H.length - 1], dt = b[0] - a[0]; let v = dt > 8 && performance.now() - b[0] < 80 && e.type === "pointerup" ? (b[1] - a[1]) / dt : 0;
        if (Math.abs(v) < 0.25) return endDrag(); v = Math.max(-4, Math.min(4, v)); let last = performance.now(); const S = cur();
        const tick = () => { const now = performance.now(), ms = Math.min(40, now - last); last = now; v *= Math.pow(0.994, ms); const t = clamp((ST.dragT != null ? ST.dragT : tNow()) - v * ms / PXF * fdA()); dragTo(t); if (Math.abs(v) < 0.03 || t <= S.t0 || t >= S.t1 - 0.002 || dead) return endDrag(); glide = requestAnimationFrame(tick); }; glide = requestAnimationFrame(tick); };
      el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up); };
    scrub(jog); scrub(stage);
    const syncB = async t => { const b = B(); if (!b) return; await seekTo(vidB(), SWING.mapT(cur(), b.s, t)); };
    /* iPhone 有時候停著的影片跳了時間、畫面卻沒有換（解碼被系統暫停）。跳完等一下看有沒有新的畫格出來，沒有就播一下再停，逼它把那一格畫出來 */
    let shownT = -9;
    const go = t => { want = clamp(t); if (seeking) return; seeking = true; (async () => { const v = vidA(); let x = null, got = false; const arm = () => { got = false; if (v.requestVideoFrameCallback) v.requestVideoFrameCallback(() => { got = true; }); };
      while (want != null && !dead) { x = want; want = null; arm(); await Promise.all([seekTo(v, x), syncB(x)]); }
      if (!dead && x != null && ST.dragT == null && v.requestVideoFrameCallback && Math.abs(x - shownT) > fdA() * 0.5) { for (let i = 0; i < 6 && !got && want == null; i++) await sleep(50);
        if (!got && want == null && v.paused && !dead) { ST.nudges = (ST.nudges || 0) + 1; try { await within(v.play(), 800); v.pause(); await seekTo(v, x); } catch (e) { try { v.pause(); } catch (e2) {} } } }
      if (x != null) shownT = x; seeking = false; if (want != null && !dead) return go(want); paint(); drawSkel(); })(); };
    const paint = () => { if (dead) return; const S = cur(), t = ST.dragT != null ? ST.dragT : tNow(); tape.style.transform = `translateX(${(jog.clientWidth / 2 - (t - S.t0) / fdA() * PXF).toFixed(1)}px)`;
      KEYS.forEach(([k]) => { kb[k].disabled = !S.keys; kb[k].classList.toggle("on", !!S.keys && vidA().paused && Math.abs(t - S.keys[k]) <= Math.max(fdA() * 0.75, 0.02)); });
      { const pz = vidA().paused; stage.classList.toggle("sw-pl", !pz); bPlay.classList.toggle("on", !pz); bPlay.setAttribute("aria-label", pz ? "播放" : "暫停"); } drawAnn(); drawBall(); };
    const loop = () => { cancelAnimationFrame(raf); const tick = () => { if (dead) return; const v = vidA(), b = B(); if (v.paused) return paint();
        if (v.currentTime >= cur().t1 - 0.02) { pause(); paint(); drawSkel(); return; }
        if (b) { const vb = vidB(), tb = SWING.mapT(cur(), b.s, v.currentTime), r = Math.max(0.1, Math.min(8, ST.rate * SWING.phaseRate(cur(), b.s, v.currentTime))); if (Math.abs(vb.playbackRate - r) > 0.02) vb.playbackRate = r; if (Math.abs(vb.currentTime - tb) > 0.2) vb.currentTime = tb; if (vb.paused) vb.play().catch(() => {}); }
        paint(); if (ST.skel) drawSkel(); raf = requestAnimationFrame(tick); }; raf = requestAnimationFrame(tick); };
    const pause = () => { vidA().pause(); const vb = vidB(); vb && vb.pause(); cancelAnimationFrame(raf); };
    const play = async () => { ST.tipK = null; if (glide || ST.dragT != null) { stopGlide(); ST.dragT = null; } const S = cur(), v = vidA(); if (v.currentTime >= S.t1 - 0.06 || v.currentTime < S.t0 - 0.05) await Promise.all([seekTo(v, S.t0), syncB(S.t0)]); v.playbackRate = ST.rate; v.muted = ST.rate !== 1; try { await v.play(); } catch (e) { v.muted = true; try { await v.play(); } catch (e2) {} } loop(); paint(); };
    const toggle = () => (vidA().paused ? play() : (pause(), paint(), drawSkel()));
    const marksList = () => [...list.children].forEach((b, i) => { b.classList.toggle("on", i === ST.k); b.classList.toggle("on2", i === ST.cmp); });
    const lights = []; ST.items.forEach((it, i) => { const b = h("button", "", list); b.type = "button"; h("b", "", b, label(it)); h("small", "", b, fmt(it.s.keys ? it.s.keys.take : 0)); if (!it.whole) { const lt = h("i", "sw-lt", b); h("span", "", lt); lights.push([it, lt]); }
      b.addEventListener("click", () => { if (ST.picking) { if (i === ST.k || it.whole || (ST.pickV && it.v !== ST.pickV)) return flash("點亮著的那幾桿來比較"); ST.picking = false; ST.pickV = null; ST.cmp = i; return build(); } if (i === ST.cmp) ST.cmp = -1; ST.k = i; ST.auto = true; build(); }); });
    const step = d => { let k = ST.k + d; while (k >= 0 && k < ST.items.length && k === ST.cmp) k += d; if (k < 0 || k >= ST.items.length) return; ST.k = k; ST.auto = true; build(); };

    bPlay.addEventListener("click", toggle);
    const onKey = e => { if (root.classList.contains("sw-busy")) return; if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return; if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); pause(); const tk = clamp(tNow() + (e.key === "ArrowLeft" ? -1 : 1) * fdA() * (e.shiftKey ? 5 : 1)); go(tk); showT(tk); } else if (e.key === " ") { e.preventDefault(); toggle(); } else if ((e.key === "ArrowUp" || e.key === "ArrowDown" || e.key === "PageUp" || e.key === "PageDown") && !ST.picking) { e.preventDefault(); pause(); step(e.key === "ArrowUp" || e.key === "PageUp" ? -1 : 1); } }; document.addEventListener("keydown", onKey); const h0 = halt; halt = () => { h0(); document.removeEventListener("keydown", onKey); };
    /* 倍率：點了在原地往上展開三個選項，選一個就收起（使用者 2026-12-10 12:19：一個一個輪看不到有哪些、要按好幾下）。點別的地方也收起 */
    const setRate = r => { ST.rate = r; bRate.textContent = r + "×"; bRate.classList.toggle("on", r !== 1); vidA().playbackRate = r; if (!vidA().paused) vidA().muted = r !== 1; };
    const rtClose = () => { ctl.querySelectorAll(".sw-rtm").forEach(x => x.remove()); bRate.setAttribute("aria-expanded", "false"); document.removeEventListener("pointerdown", rtOut, true); }, rtOut = e => { if (!e.target.closest || !e.target.closest(".sw-rtm,.sw-rt")) rtClose(); };
    bRate.setAttribute("aria-haspopup", "true"); bRate.addEventListener("click", e => { e.stopPropagation(); if (ctl.querySelector(".sw-rtm")) return rtClose(); const m = h("div", "sw-rtm", ctl); RATES.forEach(r => { const b = h("button", r === ST.rate ? "on" : "", m, r + "×"); b.type = "button"; b.addEventListener("click", ev => { ev.stopPropagation(); setRate(r); rtClose(); }); }); bRate.setAttribute("aria-expanded", "true"); document.addEventListener("pointerdown", rtOut, true); });
    { const h1 = halt; halt = () => { h1(); document.removeEventListener("pointerdown", rtOut, true); }; }
    bCmp.addEventListener("click", () => { if (ST.cmp >= 0 || ST.picking) { ST.cmp = -1; ST.picking = false; ST.pickV = null; return build(); } if (bCmp.classList.contains("wait")) return flash("全部分析完才能比較"); pause(); if (stage.querySelector(".sw-menu.cmpm")) return stage.querySelectorAll(".sw-menu").forEach(m => m.remove());
      const menu = menuAt("rowm cmpm"); h("b", "", menu, "和哪一段影片比？"); const row = h("div", "sw-mrow", menu);
      ST.vids.forEach(V => { const cand = ST.items.map((x, i) => (x.v === V && !x.whole && i !== ST.k ? i : -1)).filter(i => i >= 0), same = V === A().v, b = h("button", "sw-vbtn", row, same ? "這一段" : "影片 " + V.tag); b.type = "button"; b.disabled = !cand.length;
        b.addEventListener("click", () => { menu.remove(); if (cand.length === 1) { ST.cmp = cand[0]; return build(); } ST.picking = true; ST.pickV = V; bCmp.classList.add("on"); bCmp.textContent = "結束比較"; bCmp.classList.add("sm"); flash("點要放在右邊比較的那一桿"); const el = list.children[cand[0]]; el && el.scrollIntoView && el.scrollIntoView({ block: "nearest", inline: "center" }); [...list.children].forEach((c, i) => c.classList.toggle("dim", cand.indexOf(i) < 0)); }); });
      const ad = h("button", "sw-vbtn", row, "選影片"), cl = h("button", "cx", row, "取消"); ad.type = cl.type = "button"; ad.addEventListener("click", () => { menu.remove(); ST.replaceAll = false; ST.cmpWith = A(); pick(); }); cl.addEventListener("click", () => menu.remove()); });
    bSk.addEventListener("click", async () => { ST.skel = !ST.skel; bSk.classList.toggle("on", ST.skel); if (ST.skel && !ST.pi) flash("載入骨架…"); await drawSkel(); if (msg.textContent === "載入骨架…") flash(""); });
    const menuAt = (cls) => { stage.querySelectorAll(".sw-menu").forEach(m => m.remove()); return h("div", "sw-menu " + cls, stage); };
    bAdd.addEventListener("click", () => { ST.vids.forEach(v => { if (v.bg) v.bg.x = true; }); pause(); ST.cmpWith = null; ST.cmp = -1; ST.picking = false; ST.replaceAll = true; root.classList.remove("an"); empty(); });

    /* ---- 數字：這一桿、全部的平均、比較的那一桿 ---- */
    const ROWS = [["tempo", "節奏（上桿：下桿）", v => v.toFixed(1) + " : 1"], ["back", "上桿時間", v => v.toFixed(2) + " 秒"], ["down", "下桿時間", v => v.toFixed(2) + " 秒"], ["spine", "站姿前傾", v => Math.round(v) + "°"], ["knee", "站姿膝蓋彎曲", v => Math.round(v) + "°"], ["topHands", "頂點雙手高過肩", v => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(2) + " 身"], ["trailElbow", "頂點後手肘彎曲", v => Math.round(v) + "°"], ["leadArm", "頂點前手臂彎曲", v => Math.round(v) + "°"], ["finHands", "收桿雙手高過鼻子", v => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(2) + " 身"], ["headTop", "頭的移動（到頂點）", v => v.toFixed(2) + " 身"], ["headHit", "頭的移動（到擊球）", v => v.toFixed(2) + " 身"], ["rise", "擊球時上身挺起", v => (v >= 0 ? "+" : "−") + Math.abs(Math.round(v)) + "°"], ["hipUp", "擊球時臀部抬高", v => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(2) + " 身"]];
    const stats = () => { const same = ST.items.filter(x => !x.whole && x.v === A().v && x.s.m), o = {}; ROWS.forEach(([k]) => { const a = same.map(x => x.s.m[k]).filter(v => v != null && v === v); if (a.length) { const mean = a.reduce((p, q) => p + q, 0) / a.length; o[k] = { mean, n: a.length, min: Math.min(...a), max: Math.max(...a), sd: a.length > 1 ? Math.sqrt(a.reduce((p, q) => p + (q - mean) ** 2, 0) / (a.length - 1)) : 0 }; } }); return o; };
    const statsOf = it => { const same = ST.items.filter(x => !x.whole && x.v === it.v && x.s.m), o = {}; ROWS.forEach(([k]) => { const a = same.map(x => x.s.m[k]).filter(v => v != null && v === v); if (a.length) { const mean = a.reduce((p, q) => p + q, 0) / a.length; o[k] = { mean, n: a.length, min: Math.min(...a), max: Math.max(...a), sd: a.length > 1 ? Math.sqrt(a.reduce((p, q) => p + (q - mean) ** 2, 0) / (a.length - 1)) : 0 }; } }); return o; };
    const adv = S => { if (!S.m) return null; const it = ST.items.find(x => x.s === S), b = B(), isA = S === cur(); let ref = isA ? getRef() : null; if (ref && it && ref.id === it.v.name + "#" + it.n) ref = null; return SWING.advise(S.m, it ? statsOf(it) : {}, isA && b && b.s.m ? b.s.m : null, isA && b ? label(b) : "", ref); };
    const LV = { warn: "⚠", ok: "✓", info: "–" }, wide = () => matchMedia("(min-width:900px)").matches;
    const getRef = () => { try { return JSON.parse(localStorage.getItem("mi-swing-ref") || "null"); } catch (e) { return null; } };
    const fill = (el, a, phone) => { const m = cur().m, b = B(), st = stats(), ref = getRef();
      const hd = h("div", "sw-ahd", el); h("b", "", hd, `第 ${label(A())} 桿`); const hb = h("span", "", hd); if (window.speechSynthesis && !phone) { const sp = h("button", "", hb, "唸出來"); sp.type = "button"; sp.addEventListener("click", () => { try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(SWING.adviceText(a)); u.lang = "zh-TW"; speechSynthesis.speak(u); } catch (e) {} }); }
      const ul = h("div", "sw-adv", el); a.items.forEach(x => { const r = h("button", "sw-ai " + x.lv, ul); r.type = "button"; h("i", "", r, LV[x.lv]); const bx = h("span", "", r); h("b", "", bx, x.t); h("small", "", bx, x.d); if (x.cue) h("em", "", bx, x.cue); const kk = KEYS.find(q => q[0] === x.key); /* 切球那一條沒有對應的關鍵畫面（key 是空的）：v130 在這裡出錯，整個詳細和燈號都停在半路（使用者 2026-12-10 09:23） */ if (kk) h("u", "", r, "看" + kk[1] + " ›"); r.addEventListener("click", () => { if (!kk) return; ST.full = false; pause(); ST.tipK = x.key; go(cur().keys[x.key]); showSheet(); stage.scrollIntoView && stage.scrollIntoView({ block: "nearest", behavior: "smooth" }); }); });
      const line = (t, arr) => { const c = h("div", "sw-ac", el); h("b", "", c, t); h("span", "", c, arr.length ? arr.join("、") : "沒有明顯的差別"); };
      if (a.ref) line(`和參考（${a.rname}）比`, a.ref); if (a.cmp) line(`和右邊 ${a.bname} 比`, a.cmp); if (a.own.length) line("和這段的平均比", a.own);
      const dt = h("details", "sw-num", el); dt.open = phone || !!ST.numOpen; dt.addEventListener("toggle", () => (ST.numOpen = dt.open)); h("summary", "", dt, "數字");
      const t = h("table", "", dt), hr = h("tr", "", t); ["", "這一桿", b ? "右邊 " + label(b) : null, ref ? "參考" : null, `這段平均`].filter(x => x != null).forEach(x => h("th", "", hr, x));
      ROWS.forEach(([k, name, f]) => { if (m[k] == null || m[k] !== m[k]) return; const tr = h("tr", "", t); h("td", "", tr, name); h("td", "", tr, f(m[k])); if (b) h("td", "", tr, b.s.m && b.s.m[k] != null ? f(b.s.m[k]) : "–"); if (ref) h("td", "", tr, ref.m && ref.m[k] != null ? f(ref.m[k]) : "–"); const s2 = st[k]; h("td", "", tr, s2 ? f(s2.mean) + (s2.n > 1 ? `（${s2.n} 桿）` : "") : "–"); });
      const rr = h("div", "sw-refrow", el), mine = ref && ref.id === A().v.name + "#" + A().n; h("span", "", rr, ref ? `參考：${ref.name}` : "可以把喜歡的一桿設成參考，之後每一桿都和它比"); const rb = h("button", "", rr, mine ? "取消參考" : "這一桿設為參考"); rb.type = "button"; rb.addEventListener("click", () => { try { if (mine) localStorage.removeItem("mi-swing-ref"); else localStorage.setItem("mi-swing-ref", JSON.stringify({ id: A().v.name + "#" + A().n, name: (A().v.name || "影片").replace(/\.[^.]+$/, "").slice(0, 18) + " 第 " + A().n + " 桿", m: cur().m })); } catch (e) {} showSheet(); });
      const d2 = h("details", "sw-num", el); h("summary", "", d2, "怎麼算的、參考從哪裡來"); h("p", "", d2, "兩條白線＝揮桿平面：照站姿那一格，從球拉到雙手（桿身的角度）和肩膀。上桿、下桿時桿子在兩條線中間比較好；跑到上面那條之上＝太陡，跑到下面那條之下＝太平。只是看的參考，不判斷；正面拍的影片不畫。"); h("p", "", d2, `前傾＝臀到肩的連線和垂直線的夾角（畫面上的黃線），白色虛線是一般選手的範圍 ${SWING.ADV.ref[0]}–${SWING.ADV.ref[1]}°（一號木桿的一般教學範圍；GOLFTEC 量到的巡迴賽平均約 40°）。量法和教練用的儀器不完全一樣，低於 ${SWING.ADV.spineLo}° 或高於 ${SWING.ADV.spineHi}° 才提醒。`); h("p", "", d2, `起身＝擊球時的前傾比站姿少 ${SWING.ADV.rise}° 以上。上桿偏短＝頂點時雙手沒有高過肩膀。「身」＝肩到臀的長度。`); h("p", "", d2, "收桿雙手太高＝收桿時雙手比鼻子高 " + SWING.ADV.fin + " 身以上（到頭頂上面）；一般的檢查點是收在靠目標那一側的耳朵旁邊。後手肘＝頂點時彎得比較多的那隻手的手肘，量的是畫面上的角度。"); h("p", "", d2, "起桿的時間點誤差約 ±0.2 秒，節奏只列數字、不給建議。其他項目沒有可靠的標準，只和自己平常、參考、右邊那一桿比。");
      const stdT = h("table", "sw-std", d2); [["項目", "職業選手", "業餘常見", "這裡"], ["站姿前傾", "約 40°", "—", "✓"], ["頂點後手肘彎曲", "55–85°", "95–125°", "✓"], ["收桿雙手", "耳朵旁、肩膀上方", "—", "✓"], ["擊球時前傾", "和站姿幾乎一樣", "站起來", "✓"], ["頂點肩膀傾斜", "36°", "25–30°", "量不準"], ["頂點胸口轉／骨盆轉", "約 100°／40°", "—", "要正面或 3D"], ["擊球時骨盆打開", "30–40°", "約 20°", "要正面或 3D"], ["節奏（上桿：下桿）", "3 : 1", "4 : 1 以上", "只列數字"], ["一號木桿揮桿平面", "45–50°", "—", "還認不出球桿"]].forEach((r, i) => { const tr = h("tr", "", stdT); r.forEach(c => h(i ? "td" : "th", "", tr, c)); });
      h("p", "", d2, "出處：GOLFTEC（站姿前傾、肩膀傾斜、骨盆）、golf.com 引用的 Webb 與 Granato（後手肘）、Sportsbox（胸口與骨盆的轉動）、Tour Tempo（節奏）、Trackman（揮桿平面）、HackMotion（收桿的檢查點）。"); };
    /* 詳細出錯不能拖垮整個回看畫面（v130：詳細的一行出錯，後面的燈號、畫面都不再更新） */ const showSheet = () => { try { showSheet0(); } catch (e) { console.error(e); dlog("詳細出錯", String(e && e.message || e).slice(0, 120)); } }; const showSheet0 = () => { sheet.replaceChildren(); stage.querySelectorAll(".sw-full").forEach(e => e.remove()); const m = cur().m, a = adv(cur()), on = !!(m && ST.sheet), w = wide(); keys.style.display = ST.sheet && !ST.whole ? "" : "none"; bMore.style.display = w ? "none" : ""; { const fo = !!ST.full && !w; keys.classList.toggle("full", fo); stage.classList.toggle("x-kfull", fo); bMore.textContent = fo ? "收起" : "詳細"; }
      if (!m && ST.sheet && cur().st && cur().st.mov < 2) { if (w) { root.classList.add("an"); sheet.style.display = ""; h("p", "sw-bgw", sheet, "這一桿還在分析中"); } else { root.classList.remove("an"); sheet.style.display = "none"; if (ST.full) { ST.full = false; flash("這一桿還在分析中"); } } return; }
      root.classList.toggle("an", on && w); sheet.style.display = on && w ? "" : "none"; if (!on) return; const frm = el => { if (ST.frame && !ST.frame.ok && !ST.whole) h("p", "sw-frm", el, "⚠ 取景：" + ST.frame.msg); }; if (w) { fill(sheet, a, false); frm(sheet); return; }
      if (ST.full) { const fu = h("div", "sw-full", stage); fill(fu, a, true); frm(fu); } };
    bAn.addEventListener("click", () => { ST.sheet = !ST.sheet; bAn.classList.toggle("on", ST.sheet); ST.full = false; showSheet(); drawAnn(); drawBall(); });
    /* 一進來先不開分析（使用者 2026-12-10 12:26）：先看揮桿，分析還在背景算；打開以後在這段影片裡換桿子維持開著，換新的影片又從關的開始 */ if (ST.sheet == null) ST.sheet = false; bAn.classList.toggle("on", !!ST.sheet); showSheet();

    /* ---- 存檔：把片段在網頁裡重播一次錄下來（照原速，幾秒的片段就等幾秒），再用分享功能存到相簿。比較中就存左右並排的畫面；開著骨架就一起畫進去 ---- */
    const exportClips = async (idx, withB, opt) => { opt = opt || {};
      root.classList.add("sw-busy"); /* 每次存檔都換一個新的聲音環境（使用者 2026-12-10 18:55、19:03 iPhone：第一次存成功，之後開相機錄過一段再存，錄影一片資料都沒有。舊的聲音環境在相機收音之後還寫著 running，其實已經不送聲音，錄影就一直等聲音） */ const ctxOld = actx && actx.state; try { if (actx && actx.state !== "closed") actx.close(); } catch (e) {} actx = null; audioCtx(); dlog("存檔開始", { n: idx.length, withB: !!withB, skel: !!ST.skel, zoom: !!ST.zoom, ctx: actx && actx.state, ctxOld, types: TYPES_A.filter(t => window.MediaRecorder && MediaRecorder.isTypeSupported(t)) }); pause(); const its = idx.map(i => ST.items[i]), total = its.reduce((a, it) => a + it.s.t1 - it.s.t0, 0), O = overlay(() => { stop.x = true; }), stop = { x: false }, close = () => { root.classList.remove("sw-busy"); O.ov.remove(); build(); };
      const types = ["video/mp4;codecs=avc1.42E01E", "video/mp4", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"], mime = window.MediaRecorder ? types.find(t => MediaRecorder.isTypeSupported(t)) : null, cv = document.createElement("canvas");
      const no = () => { O.bar.remove(); O.txt.textContent = "這個瀏覽器不能在網頁裡存影片"; O.cx.textContent = "關閉"; O.cx.onclick = close; };
      if (!mime || !cv.captureStream) return no();
      const two = withB && panes.length > 1, pr = stage.getBoundingClientRect(), scale = two ? Math.min(3, 1280 / pr.width) : 0, v0 = vidA();
      if (two) { cv.width = Math.round(pr.width * scale / 2) * 2; cv.height = Math.round(pr.height * scale / 2) * 2; } else { if (ST.zoom && !ST.whole) { cv.width = 720; cv.height = 1280; } else { const k = Math.min(1, 1280 / Math.max(v0.videoWidth, v0.videoHeight)); cv.width = Math.round(v0.videoWidth * k / 2) * 2; cv.height = Math.round(v0.videoHeight * k / 2) * 2; } }
      let crop = null; const cropOf = it => { const bx = vboxOf(it.s), vw = it.v.el.videoWidth, vh = it.v.el.videoHeight, a = cv.width / cv.height; if (!ST.zoom || !bx || !vw) return null; let sh = Math.max((bx[3] - bx[2]) * vh * PAD(), (bx[1] - bx[0]) * vw / a), sw = sh * a; if (sh > vh) { sh = vh; sw = sh * a; } { const cxp = (bx[0] + bx[1]) / 2 * vw, wc = 2 * Math.min(cxp, vw - cxp), wP = 2 * (bx[3] - bx[2]) * vh * a; if (sw > wc) { sw = Math.max(wc, Math.min(sw, wP)); sh = sw / a; } } if (sw > vw + 1) return null; sw = Math.min(sw, vw); const sx = Math.max(0, Math.min(vw - sw, (bx[0] + bx[1]) / 2 * vw - sw / 2)), sy = Math.max(0, Math.min(vh - sh, (bx[2] + bx[3]) / 2 * vh - sh / 2 - Math.max(0, sh - (bx[3] - bx[2]) * vh) * (SKY() - 0.5))); return { sx, sy, sw, sh, vw, vh }; };
      let sk = ST.skel, skN = 0, blN = 0, nmN = 0, exS = null, exIt = null, exN = 0; numPaint.ts = 0; if (sk && !ST.pi) { O.txt.textContent = "載入骨架…"; try { await loadImg(); } catch (e) { sk = false; } }
      const ctx = cv.getContext("2d"), stream = cv.captureStream(30), chunks = []; let rec, auN = 0, auWhy = "", mimeR = mime, abuf = null, aGain = null, aSrc = null; O.txt.textContent = "準備聲音…"; const auds = []; for (const it of (two ? [its[0]] : its)) auds.push(it.whole ? await decodeAudio(it.v).then(r => (r.buf ? { buf: r.buf, t0: 0 } : r)) : await clipAudio(it.v, it.s)); const ad = auds[0], ac = audioCtx(), ma = TYPES_A.find(t => MediaRecorder.isTypeSupported(t)); let aT0 = ad.t0 || 0;
      if (opt.noAudio) auWhy = "錄影開始後沒有資料，改成只錄畫面"; else if (ad.buf && ac && ma) { try { const dest = ac.createMediaStreamDestination(), lim = ac.createDynamicsCompressor(); aGain = ac.createGain(); aGain.gain.value = CFG_GAIN() > 0 ? CFG_GAIN() : 1; lim.threshold.value = -6; lim.knee.value = 6; lim.ratio.value = 12; lim.attack.value = 0.002; lim.release.value = 0.15; aGain.connect(lim); lim.connect(dest); const tr = dest.stream.getAudioTracks()[0]; if (tr) { stream.addTrack(tr); abuf = ad.buf; auN = 1; mimeR = ma; } } catch (e) { auWhy = "聲音接不上（" + String(e && e.message || e).slice(0, 40) + "）"; } } else auWhy = ad.why || "這個瀏覽器不能把聲音錄進去";
      let aOff = 0, aAt = 0, aFix = 0; const aStart = (t, len) => { if (!abuf || !aGain) return; try { aStop(); aSrc = ac.createBufferSource(); aSrc.buffer = abuf; aSrc.connect(aGain); aOff = Math.max(0, Math.min(abuf.duration - 0.01, t - aT0)); aAt = ac.currentTime; aSrc.start(0, aOff, Math.max(0.05, len)); } catch (e) {} }, aStop = () => { try { aSrc && aSrc.stop(); } catch (e) {} aSrc = null; };
      /* 聲音要對上畫面（使用者 2026-12-08 20:26：存出來聲音的位置跑掉）：不是「按下播放」就開始放聲音，而是等影片真的送出畫面，照那一格的時間從聲音的同一個位置開始；
         之後每一格都對一次，差超過 0.1 秒就從正確的位置重放 */
      const aSync = (tm, S) => { if (!abuf) return; if (!aSrc) { if (tm > S.t0 + 0.015) aStart(tm, S.t1 - tm); return; } const pos = aT0 + aOff + (ac.currentTime - aAt); if (Math.abs(pos - tm) > 0.1 && tm < S.t1 - 0.15) { aFix++; aStart(tm, S.t1 - tm); } };
      try { rec = new MediaRecorder(stream, { mimeType: mimeR, videoBitsPerSecond: 8e6 }); } catch (e) { if (!auN) return no(); try { stream.getAudioTracks().forEach(t => stream.removeTrack(t)); auN = 0; abuf = null; auWhy = "這個瀏覽器不能把聲音錄進去"; mimeR = mime; rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 8e6 }); } catch (e2) { return no(); } }
      const draw = video => { if (!two && crop) { const k = cv.width / crop.sw; ctx.fillStyle = "#000"; ctx.fillRect(0, 0, cv.width, cv.height); ctx.drawImage(video, crop.sx, crop.sy, crop.sw, crop.sh, 0, 0, cv.width, cv.height); if (sk) { const lm = lmNow(video); if (lm) { skelPaint(ctx, lm, -crop.sx * k, -crop.sy * k, crop.vw * k, crop.vh * k, cv.width); skN++; } } if (exS && exS.ball && ballPaint(ctx, exS.ball, video.currentTime, -crop.sx * k, -crop.sy * k, crop.vw * k, crop.vh * k, cv.width)) blN++; nmN += numPaint(ctx, exN, 0, 0, cv.width, cv.height, exIt); return; }
        if (!two) { if (video.videoWidth) { const k = Math.min(cv.width / video.videoWidth, cv.height / video.videoHeight), w = video.videoWidth * k, hh = video.videoHeight * k; ctx.fillStyle = "#000"; ctx.fillRect(0, 0, cv.width, cv.height); ctx.drawImage(video, (cv.width - w) / 2, (cv.height - hh) / 2, w, hh); if (sk) { const lm = lmNow(video); if (lm) { skelPaint(ctx, lm, (cv.width - w) / 2, (cv.height - hh) / 2, w, hh); skN++; } } if (exS && exS.ball && ballPaint(ctx, exS.ball, video.currentTime, (cv.width - w) / 2, (cv.height - hh) / 2, w, hh)) blN++; nmN += numPaint(ctx, exN, (cv.width - w) / 2, (cv.height - hh) / 2, w, hh, exIt); } return; }
        ctx.fillStyle = "#000"; ctx.fillRect(0, 0, cv.width, cv.height); panes.forEach(P => { const r = P.pane.getBoundingClientRect(), ir = P.inner.getBoundingClientRect(); ctx.save(); ctx.beginPath(); ctx.rect((r.left - pr.left) * scale, (r.top - pr.top) * scale, r.width * scale, r.height * scale); ctx.clip();
          ctx.drawImage(P.video, (ir.left - pr.left) * scale, (ir.top - pr.top) * scale, ir.width * scale, ir.height * scale); if (sk) { const lm = lmNow(P.video); if (lm) { skelPaint(ctx, lm, (ir.left - pr.left) * scale, (ir.top - pr.top) * scale, ir.width * scale, ir.height * scale, r.width * scale); skN++; } } if (P.it.s.ball && ballPaint(ctx, P.it.s.ball, P.video.currentTime, (ir.left - pr.left) * scale, (ir.top - pr.top) * scale, ir.width * scale, ir.height * scale, r.width * scale)) blN++; nmN += numPaint(ctx, P.it.n, (r.left - pr.left) * scale, (r.top - pr.top) * scale, r.width * scale, r.height * scale, P.it); ctx.restore(); }); };
      rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); }; const done = new Promise(r => (rec.onstop = r)); let lock = null; try { lock = navigator.wakeLock && await navigator.wakeLock.request("screen"); } catch (e) {}
      let doneT = 0, started = false;
      for (const it of its) { if (stop.x) break; exS = it.s; exIt = it; exN = it.whole ? 0 : it.n; if (auN) { const au = auds[two ? 0 : its.indexOf(it)]; abuf = au && au.buf ? au.buf : null; aT0 = (au && au.t0) || 0; } crop = two ? null : cropOf(it); const S = it.s, video = two ? vidA() : it.v.el; video.playbackRate = 1; video.muted = true; await seekTo(video, S.t0); if (two) await syncB(S.t0); await frameReady(video); draw(video);
        /* 不在開始前停下來等資料（v136 這樣做，存出來的影片開頭有 1.4 秒不動的畫面，使用者 2026-12-10 19:30）；錄完一片都沒有才拿掉聲音重做（見下面） */
        if (!started) { started = true; rec.start(200); }
        else { try { rec.resume(); } catch (e) {} }
        await new Promise(res => { let fin = false; const end = () => { if (fin) return; fin = true; aStop(); video.pause(); const vb = two && vidB(); vb && vb.pause(); res(); };
          const stepF = (now, meta) => { if (fin) return; const t = video.currentTime; aSync(meta && meta.mediaTime != null ? meta.mediaTime : t, S); if (two) { const b = B(), vb = vidB(), tb = SWING.mapT(S, b.s, t), r = Math.max(0.1, Math.min(8, SWING.phaseRate(S, b.s, t))); if (Math.abs(vb.playbackRate - r) > 0.02) vb.playbackRate = r; if (Math.abs(vb.currentTime - tb) > 0.2) vb.currentTime = tb; if (vb.paused) vb.play().catch(() => {}); }
            draw(video); /* 製作影片時畫面上看到的也要有紅線，和存出去的一樣（使用者 2026-12-08 23:47：不然會以為沒有存到軌跡） */ if (two) drawBall(); else if (panes[0]) { const P0 = panes[0], g0 = P0.bl.getContext("2d"); g0.clearRect(0, 0, P0.bl.width, P0.bl.height); if (exS && exS.ball) ballPaint(g0, exS.ball, video.currentTime, 0, 0, P0.bl.width, P0.bl.height, paneRef(P0)); } const p = Math.min(100, Math.round(100 * (doneT + t - S.t0) / total)); O.fill.style.width = p + "%"; O.txt.textContent = `製作影片 ${p}%`;
            if (stop.x || t >= S.t1 - 0.02 || video.ended) return end(); if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(stepF); else requestAnimationFrame(stepF); };
          video.addEventListener("ended", end, { once: true }); video.play().then(() => stepF()).catch(end); setTimeout(end, (S.t1 - S.t0 + 4) * 1000); });
        draw(video); await sleep(120); try { rec.pause(); } catch (e) {} doneT += S.t1 - S.t0; }
      /* 停止錄影不能無限等（使用者 2026-12-09 11:31：iPhone 上卡在「製作影片 100%」）：錄影是暫停狀態時先繼續再停（Safari 停一個暫停中的錄影，有時不會通知結束）；6 秒還沒結束就用已經收到的片段，一片都沒有就說做不出來，不要卡住 */
      O.txt.textContent = "整理影片…"; try { if (rec.state === "paused") rec.resume(); } catch (e) {} try { rec.state !== "inactive" && rec.requestData && rec.requestData(); } catch (e) {} try { rec.state !== "inactive" && rec.stop(); } catch (e) {}
      const stopped = await Promise.race([done.then(() => true), sleep(6000).then(() => false)]); if (!stopped) { try { rec.requestData && rec.requestData(); } catch (e) {} await sleep(1000); } dlog("存檔停止錄影", { ok: stopped, state: rec.state, chunks: chunks.length }); stream.getTracks().forEach(t => t.stop()); try { lock && lock.release(); } catch (e) {}
      /* 錄完一片資料都沒有（使用者 2026-12-10 18:55、19:03 iPhone：連存幾次都是 0 片）：拿掉聲音從頭重做一次，還是沒有才說做不出來 */
      const noData = !stop.x && !chunks.length ? { au: auN, vtr: stream.getVideoTracks().map(t => t.readyState + (t.muted ? "/muted" : "")).join(","), atr: stream.getAudioTracks().map(t => t.readyState + (t.muted ? "/muted" : "")).join(","), ctx: actx && actx.state, hidden: document.hidden } : null; if (noData) { dlog("存檔錄影沒有資料", Object.assign(noData, { retryNoAudio: !opt.noAudio })); if (!opt.noAudio) { O.ov.remove(); return exportClips(idx, withB, { noAudio: true }); } close(); return flash("影片做不出來（手機的錄影沒有反應）。關掉這個分頁重新打開再存一次；還是不行請貼「複製除錯紀錄」", 9000); }
      if (stop.x) return close(); if (!chunks.length || chunks.reduce((a, c) => a + c.size, 0) < 20000) { close(); return flash("影片做不出來（錄影沒有正常結束）。再按一次「存檔」試試，還是不行請貼「複製除錯紀錄」", 8000); }
      const ext = mimeR.indexOf("mp4") >= 0 ? "mp4" : "webm", d = new Date(), name = `swing_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}_${two ? "compare" : idx.length > 1 ? "all" + idx.length : label(its[0])}.${ext}`, file = new File(chunks, name, { type: mimeR.split(";")[0] });
      dlog("存檔完成", { mime: mimeR, recMime: rec.mimeType, tracksV: stream.getVideoTracks().length, tracksA: stream.getAudioTracks().length, ctx: ac && ac.state, rate: ac && ac.sampleRate, auN, auWhy, aFix, chunks: chunks.length, size: file.size }); ST.lastExport = { name, size: file.size, type: file.type, segs: idx.length, two: !!two, w: cv.width, h: cv.height, skel: skN, ball: blN, num: nmN, audio: auN, audioWhy: auWhy, audioFix: aFix, t0: its[0].s.t0, crop: !!crop, when: numPaint.ts || 0, whenAt: shotAt(its[0]) }; ST.lastFile = file;
      O.bar.remove(); O.cx.remove(); O.txt.textContent = `做好了（${(file.size / 1048576).toFixed(1)} MB・${auN ? "有聲音" : "沒有聲音：" + auWhy}）`; O.ov.classList.add("done");
      /* 做好就直接叫出手機的儲存／分享選單，不再多按一次「儲存」（使用者 2026-12-08 23:35：按了存檔就應該直接存）。
         瀏覽器規定分享一定要緊接在使用者按下去之後；影片要做好幾秒，有時瀏覽器會拒絕（NotAllowedError），那時才留下「儲存」讓使用者按 */
      let auto = ""; try { if (!stop.x && navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file] }); dlog("直接分享", "ok"); return close(); } } catch (e) { auto = String(e && e.name || e); dlog("直接分享", auto); }
      const sv = h("button", "sw-save need", O.ov, "存到手機"), cl = h("button", "sw-cxl", O.ov, "關閉"); sv.type = cl.type = "button"; cl.addEventListener("click", close);
      sv.addEventListener("click", async () => { try { if (navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file] }); return close(); } } catch (e) { if (e && e.name === "AbortError") return; }
        const a = document.createElement("a"), u = URL.createObjectURL(file); a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); close(); }); };
    /* 存檔的選單：這一桿／（比較中）左右並排／全部合成一段 */
    bSave.addEventListener("click", () => { if (bSave.classList.contains("wait")) return flash("全部分析完才能存檔"); pause(); if (stage.querySelector(".sw-menu.rowm")) return stage.querySelectorAll(".sw-menu").forEach(m => m.remove()); const all = ST.items.map((x, i) => (!x.whole && x.v === A().v ? i : -1)).filter(i => i >= 0), menu = menuAt("rowm sw-modal"), add = (t, f, c) => { const b = h("button", c || "", r, t); b.type = "button"; b.addEventListener("click", () => { menu.remove(); f(); }); };
      h("b", "", menu, "要存哪些？" + (ST.skel ? "（含骨架）" : "")); const r = h("div", "sw-mrow", menu);
      add(ST.whole ? "整段" : "這一桿", () => exportClips([ST.k], false)); if (B()) add("左右並排", () => exportClips([ST.k], true)); if (all.length > 1) add(`全部 ${all.length} 桿`, () => exportClips(all, false)); add("取消", () => {}, "cx"); });

    let wasWide = wide(); const ro = () => { layout(); paint(); if (wide() !== wasWide) { wasWide = wide(); showSheet(); } }; addEventListener("resize", ro); const oldHalt = halt; halt = () => { oldHalt(); removeEventListener("resize", ro); };
    /* 背景分析的燈號：每一桿兩顆（動作、球），灰＝還沒輪到、紅＝分析中、綠＝做完；影片上方「分析中 n/N」；全部做完燈號和這一行都收起來，存檔、比較才能按 */
    const bgl = h("div", "sw-bgl", stage); bgl.style.display = "none";
    ST.bgPaint = S => { if (dead) return; const V = A().v, all = ST.items.filter(x => !x.whole && x.v === V && x.s.st), done = all.filter(x => x.s.st.mov === 2 && x.s.st.ball === 2).length, busy = done < all.length;
      lights.forEach(([it, lt]) => { const st = it.s.st, show = !!st && pend(it.v).length > 0; lt.style.display = show ? "" : "none"; /* 一桿一顆燈（使用者 2026-12-10 12:35：動作、球分兩顆太細）：灰＝還沒輪到、紅＝分析中、綠＝做完 */ if (show) lt.children[0].className = st.mov === 2 && st.ball === 2 ? "ok" : st.mov || st.ball ? "run" : ""; });
      bgl.style.display = busy && !A().whole ? "" : "none"; bgl.textContent = `分析中 ${done}/${all.length}`; bSave.classList.toggle("wait", ST.bgBusy()); if (ST.cmp < 0 && !ST.picking) bCmp.classList.toggle("wait", ST.bgBusy());
      if (S && (S === cur() || (B() && S === B().s))) { tapeFor(); layout(); drawBall(); drawAnn(); } if (S) showSheet(); };
    try { ST.bgPaint(); } catch (e) { dlog("燈號出錯", String(e && e.message || e).slice(0, 160)); } try { if (!A().whole) bgStart(A().v); } catch (e) { dlog("背景分析沒有開始", String(e && e.message || e).slice(0, 160)); }
    marksList(); tapeFor(); const on = list.children[ST.k]; if (on && on.scrollIntoView) on.scrollIntoView({ block: "nearest", inline: "center" });
    if (ST.picking) flash("點要放在右邊比較的那一桿");
    (async () => { const auto = ST.auto; ST.auto = false; const vb = vidB(); try { await ready(vidA()); if (vb) await ready(vb); } catch (e) {} if (dead) return; layout(); vidA().playbackRate = ST.rate; const t = cur().keys && B() ? cur().keys.addr : cur().t0; await Promise.all([seekTo(vidA(), t), syncB(t)]); if (dead) return; layout(); paint(); await drawSkel(); if (auto && !B()) play(); })();
  };

  /* 一打開揮桿頁就在背景載入辨識程式（使用者 2026-12-09：每次分析都要等載入，浪費時間）：選影片、看第一格、按「開始分析」的這段時間就載好了。
     只預載掃描用的那一個；單張模式的模型等掃完、背景分析時才載（使用者已經在看影片了，不用等）。兩個都先載好時，實測同一段影片掃描抓到的畫格比較少（2051 對 2208、2241 格），多認出一桿收桿後走過來的假揮桿 */
  setTimeout(() => { const t = performance.now(); let no = ""; try { no = localStorage.getItem("__swing_nopi") || localStorage.getItem("__swing_nopre") || ""; } catch (e) {} if (no) return; loadPose().then(() => dlog("預載", { ms: Math.round(performance.now() - t), del: ST.delegate })).catch(e => dlog("預載失敗", String(e && e.message || e))); }, 400);
  picker.addEventListener("change", () => { const f = picker.files && picker.files[0]; picker.value = ""; const late = PW.drop; if (PW.on || late) dlog("選影片等待", { ms: Math.round(performance.now() - PW.t), size: f ? f.size : 0, late }); PW.on = false; PW.drop = false; pwHide(); if (late) return; if (f) open(f).catch(e => { console.error(e); const why = "分析時出了問題，請再選一次影片（" + String(e && e.message || e).slice(0, 80) + "；停在 " + ((ST.log || []).slice(-1)[0] || "開始") + "）"; dlog("分析出錯", String(e && (e.stack || e.message) || e).slice(0, 300)); ST.tok.x = true; const home = !!ST.replaceAll; ST.replaceAll = false; ST.cmpWith = null; try { if (ST.items.length && !home) { build(); flash(why, 12000); } else empty(why); } catch (e2) { console.error(e2); stage.replaceChildren(); ST.vids = []; ST.items = []; empty(why); } }); });
  empty();
};
