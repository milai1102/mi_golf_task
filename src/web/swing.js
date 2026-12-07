/* ===== 揮桿：從手機選影片 → 找出每一次完整的揮桿 → 一桿一桿回看 =====
   影片只在這支手機的瀏覽器裡運算，不上傳。姿勢辨識用 reports/vendor/mediapipe/ 的 MediaPipe Pose Landmarker。
   設計與當時的討論：docs/2026-12/2026-12-07_揮桿分析_開工文件.md
   這個檔案裡不要用雙斜線註解（其他片段是一行寫到底，習慣統一）。 */
const SWING = (() => {
  /* 找揮桿用的門檻。h＝雙手比臀部高多少（以「肩到臀的長度」為 1；手在肩膀高度約 1，站姿時約 0 上下） */
  const CFG = Object.assign({
    hz: 15,          /* 分析用的取樣頻率（每秒幾點） */
    top: 0.8,        /* 上桿頂點：雙手至少要舉到這個高度，半揮桿、晃桿到不了 */
    fin: 0.65,       /* 收桿：雙手至少要到這個高度 */
    dip: 0.4,        /* 頂點和收桿之間，雙手至少要下降這麼多（＝有揮下來） */
    low: 0.5,        /* 站姿時雙手的高度上限 */
    stillV: 0.8,     /* 站好不動：雙手移動速度低於這個值（每秒幾個肩臀長度） */
    stillMin: 0.4,   /* 站好至少要停多久（秒），連續來回揮的練習沒有這一段 */
    backMax: 3.5,    /* 上桿最長幾秒（從起桿到頂點） */
    downMax: 0.9,    /* 下桿最長幾秒（頂點到擊球） */
    thruMax: 1.5,    /* 擊球到收桿最長幾秒 */
    pre: 1.0,        /* 片段至少包含起桿前幾秒的站姿 */
    preMax: 2,       /* 站姿最多往前留幾秒 */
    post: 1.5,       /* 收桿後多留幾秒 */
    gapMax: 0.45     /* 連續這麼久沒抓到人，就當作中斷 */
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
    return { t: Math.round(t * 1000) / 1000, h: r4((py - hy) / tor), x: r4((hx - px) / tor), tor: r4(tor), c: r4(Math.max(vis(15), vis(16))), yt: r4(yt), yb: r4(yb), ny: r4(lm[0].y), xl: r4(Math.min(...xs)), xr: r4(Math.max(...xs)) };
  };

  /* 不等間隔的樣本 → 等間隔（沒抓到人的地方是 NaN），再做三點中位數去掉單格的跳動 */
  const grid = (samples, hz, gapMax) => {
    const S = samples.filter(Boolean).slice().sort((a, b) => a.t - b.t);
    if (S.length < 2) return { t0: 0, n: 0, h: [], x: [], v: [] };
    const t0 = S[0].t, n = Math.floor((S[S.length - 1].t - t0) * hz) + 1, H = new Array(n).fill(NaN), X = new Array(n).fill(NaN);
    let j = 0;
    for (let i = 0; i < n; i++) {
      const t = t0 + i / hz;
      while (j + 1 < S.length && S[j + 1].t <= t) j++;
      const a = S[j], b = S[Math.min(j + 1, S.length - 1)];
      if (b.t - a.t > gapMax) { if (Math.abs(a.t - t) < 0.5 / hz) { H[i] = a.h; X[i] = a.x; } else if (Math.abs(b.t - t) < 0.5 / hz) { H[i] = b.h; X[i] = b.x; } continue; }
      const f = b.t > a.t ? Math.min(1, Math.max(0, (t - a.t) / (b.t - a.t))) : 0;
      H[i] = a.h + (b.h - a.h) * f; X[i] = a.x + (b.x - a.x) * f;
    }
    const med3 = A => A.map((v, i) => { const w = [A[i - 1], v, A[i + 1]].filter(z => z === z); if (v !== v || w.length < 2) return v; w.sort((p, q) => p - q); return w[Math.floor(w.length / 2)]; });
    const h = med3(H), x = med3(X), v = new Array(n).fill(NaN);
    for (let i = 0; i < n; i++) { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1); if (b > a && h[a] === h[a] && h[b] === h[b]) v[i] = Math.hypot(h[b] - h[a], x[b] - x[a]) * hz / (b - a); }
    return { t0, n, h, x, v };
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
    for (let r = 0; r + 1 < runs.length; r++) {
      const A = runs[r], B = runs[r + 1], pa = peak(A), pb = peak(B);
      if (h[pa] < C.top) continue;
      let lo = A[1] + 1, gapNaN = false; for (let i = A[1] + 1; i < B[0]; i++) { if (h[i] !== h[i]) gapNaN = true; else if (h[lo] !== h[lo] || h[i] < h[lo]) lo = i; }
      if (B[0] - A[1] <= 1) lo = A[1] + 1 < B[0] ? A[1] + 1 : -1;
      const hitI = lo >= 0 && h[lo] === h[lo] ? lo : (A[1] + B[0]) / 2, low = lo >= 0 && h[lo] === h[lo] ? h[lo] : NaN;
      const why = x => rejected.push({ t: T(pa), why: x });
      if (!(gapNaN || low !== low || Math.min(h[pa], h[pb]) - low >= C.dip)) { why("沒有揮下來"); continue; }
      if ((hitI - pa) / C.hz > C.downMax) { why("下桿太慢"); continue; }
      /* 收桿：擊球後第一次到達收桿高度（接近後一段的最高點） */
      let fi = B[0]; for (let i = B[0]; i <= B[1]; i++) if (h[i] >= h[pb] - 0.08) { fi = i; break; }
      if ((fi - hitI) / C.hz > C.thruMax) { why("沒有收桿"); continue; }
      /* 3. 頂點之前要有站好不動的站姿；起桿＝站姿結束的那一刻 */
      const back = Math.max(0, A[0] - Math.round(C.backMax * C.hz)), need = Math.max(2, Math.round(C.stillMin * C.hz));
      let take = -1, cnt = 0;
      for (let i = A[0] - 1; i >= back; i--) { const still = h[i] === h[i] && h[i] <= C.low && v[i] === v[i] && v[i] < C.stillV; if (still) { cnt++; if (cnt >= need) { take = i + cnt - 1; break; } } else cnt = 0; }
      if (take < 0) { why("沒有站姿"); continue; }
      /* 手離開站姿的位置才算起桿（站好之後常有一小段很慢的啟動） */
      while (take + 1 < A[0] && h[take + 1] === h[take + 1] && h[take + 1] <= C.low && v[take + 1] < C.stillV * 1.5) take++;
      /* 站姿往前延伸：容許小小的晃桿，最多留 preMax 秒 */
      let a0 = take, miss = 0; const lim = Math.max(0, take - Math.round(C.preMax * C.hz));
      for (let i = take - 1; i >= lim; i--) { const ok = h[i] === h[i] && h[i] <= C.low && v[i] < C.stillV * 1.6; if (ok) { a0 = i; miss = 0; } else if (++miss > C.hz * 0.5) break; }
      const prevEnd = out.length ? out[out.length - 1].t1 : 0;
      let t0 = Math.min(T(a0) - 0.3, T(take) - C.pre); t0 = Math.max(0, prevEnd, t0);
      const tTake = T(take), tTop = T(pa), tHit = T(hitI), tFin = T(fi);
      if (tTop - tTake < 0.25) { why("上桿太短"); continue; }
      if (tTake < prevEnd - 0.01) { why("和上一桿重疊"); continue; }
      let t1 = tFin + C.post; if (dur) t1 = Math.min(t1, dur);
      out.push({ t0, t1, keys: { addr: Math.max(t0, tTake - 0.2), take: tTake, top: tTop, hit: tHit, fin: tFin } });
      r++;
    }
    for (let i = 0; i + 1 < out.length; i++) if (out[i].t1 > out[i + 1].t0) out[i].t1 = Math.max(out[i].keys.fin + 0.2, out[i + 1].t0);
    return { swings: out, rejected, grid: G };
  };
  /* 取景檢查：距離夠不夠、有沒有切到。回傳 { ok, msg, top, bot, size }（比例都是相對畫面高度） */
  const framing = samples => {
    const S = samples.filter(Boolean); if (S.length < 10) return null;
    const q = (A, f) => { const B = A.filter(v => v === v).sort((a, b) => a - b); return B.length ? B[Math.min(B.length - 1, Math.floor(B.length * f))] : NaN; };
    const top = (S.map(z => z.yt).filter(v => v === v).sort((a, b) => a - b)[1]), bot = q(S.map(z => z.yb), 0.98), size = q(S.map(z => z.yb - z.ny), 0.5), xl = q(S.map(z => z.xl), 0.01), xr = q(S.map(z => z.xr), 0.99), feet = S.filter(z => z.yb === z.yb).length / S.length;
    const r = { top, bot, size, ok: false, msg: "" };
    if (top < 0.07) r.msg = "雙手舉高時貼到畫面上緣：手機再退後一點";
    else if (feet < 0.5 || bot > 0.985) r.msg = "腳沒有入鏡：手機再退後一點，或鏡頭往下";
    else if (xl < 0.02 || xr > 0.98) r.msg = "身體太靠近畫面左右邊緣：人站到畫面中間";
    else if (size < 0.3) r.msg = "人太小：手機可以再近一點";
    else { r.ok = true; r.msg = "取景可以"; }
    return r; };
  return { CFG, feat, grid, detect, framing };
})();

DRAW.swing = (sec, host) => {
  const KEYS = [["addr", "站姿"], ["take", "起桿"], ["top", "頂點"], ["hit", "擊球"], ["fin", "收桿"]], RATES = [1, 0.5, 0.25];
  const root = h("div", "sw-wrap", host), ST = { url: null, tok: { x: false }, swings: [], samples: [], k: 0, fd: 1 / 30, rate: 1, whole: false, pl: null };
  window.__swing = ST;
  const fmt = t => { t = Math.max(0, t); const m = Math.floor(t / 60), s = Math.floor(t % 60); return m + ":" + String(s).padStart(2, "0"); };
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const base = new URL("vendor/mediapipe/", location.href).href;
  const picker = h("input", "", root); picker.type = "file"; picker.accept = "video/*"; picker.style.display = "none";

  /* ---- 姿勢模型：第一次用到才載入 ---- */
  const loadPose = async () => {
    if (ST.pl) return ST.pl;
    const mod = await import(base + "vision_bundle.mjs"), fileset = { wasmLoaderPath: base + "vision_wasm_internal.js", wasmBinaryPath: base + "vision_wasm_internal.wasm" };
    const make = delegate => mod.PoseLandmarker.createFromOptions(fileset, { baseOptions: { modelAssetPath: base + (sec.data.model || "pose_landmarker_lite.task"), delegate }, runningMode: "VIDEO", numPoses: 1 });
    let force = ""; try { force = localStorage.getItem("__swing_delegate") || ""; } catch (e) {}
    if (force === "CPU") { ST.pl = await make("CPU"); ST.delegate = "CPU"; return ST.pl; }
    try { ST.pl = await make("GPU"); ST.delegate = "GPU"; } catch (e) { ST.pl = await make("CPU"); ST.delegate = "CPU"; }
    return ST.pl;
  };
  /* 辨識前先把畫格縮到長邊 480（模型本來就只看 256 見方），手機算得快很多 */
  let ts = 0; const small = document.createElement("canvas"), sctx = small.getContext("2d", { willReadFrequently: false });
  const poseAt = (video, t) => { const vw = video.videoWidth || 9, vh = video.videoHeight || 16, k = Math.min(1, 480 / Math.max(vw, vh)), w = Math.max(2, Math.round(vw * k)), hh = Math.max(2, Math.round(vh * k));
    if (small.width !== w || small.height !== hh) { small.width = w; small.height = hh; }
    ts += 40; let r; const t1 = performance.now(); try { sctx.drawImage(video, 0, 0, w, hh); r = ST.pl.detectForVideo(small, ts); } catch (e) { return null; } const d = performance.now() - t1; ST.dms = ST.dms ? ST.dms * 0.9 + d * 0.1 : d;
    const lm = r && r.landmarks && r.landmarks[0]; return lm ? SWING.feat(lm, t, vw / vh) : null; };

  /* ---- 畫面：還沒選影片 ---- */
  const empty = msg => {
    root.querySelectorAll(".sw-empty,.sw-stage,.sw-panel").forEach(e => e.remove());
    const box = h("div", "sw-empty", root);
    if (msg) h("p", "sw-err", box, msg);
    const b = h("button", "sw-pick need", box, "選影片"); b.type = "button"; b.addEventListener("click", () => picker.click());
    h("p", "sw-note", box, "影片只在這支手機上分析，不會上傳");
  };

  const seekTo = (video, t) => new Promise(res => {
    let done = false; const fin = () => { if (done) return; done = true; video.removeEventListener("seeked", fin); res(); };
    video.addEventListener("seeked", fin); setTimeout(fin, 2500);
    try { video.currentTime = Math.max(0, Math.min(t, (video.duration || t) - 0.001)); } catch (e) { fin(); }
  });
  const frameReady = video => new Promise(res => { let done = false; const fin = () => { if (!done) { done = true; res(); } }; if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(fin); setTimeout(fin, 70); });

  /* ---- 掃過整段影片：邊播邊取畫格（比一格一格跳快很多），播放速度看這支手機算得多快自動調整 ---- */
  const scan = (video, tok, onProg, forceSeek) => new Promise(resolve => {
    const samples = [], dur = video.duration, C = SWING.CFG; let lastFrame = performance.now(), dEMA = 0, rate = 1, ended = false, lastT = -1, seekMode = !!forceSeek || !video.requestVideoFrameCallback, frames = 0, minDt = 9;
    const q0 = video.getVideoPlaybackQuality ? video.getVideoPlaybackQuality().totalVideoFrames : 0;
    const finish = () => { if (ended) return; ended = true; clearInterval(wd); video.pause(); video.removeEventListener("ended", finish);
      let fd = 0; const q1 = video.getVideoPlaybackQuality ? video.getVideoPlaybackQuality().totalVideoFrames : 0, span = lastT;
      if (q1 - q0 > 30 && span > 1) { const fps = (q1 - q0) / span; if (fps >= 20 && fps <= 250) fd = 1 / fps; }
      if (!fd && minDt < 0.06 && minDt > 0.003) fd = minDt;
      resolve({ samples, fd: fd || 1 / 30, frames }); };
    const push = t => { const t1 = performance.now(), f = poseAt(video, t), d = performance.now() - t1; dEMA = dEMA ? dEMA * 0.8 + d * 0.2 : d; if (lastT >= 0 && t > lastT) minDt = Math.min(minDt, t - lastT); lastT = t; frames++; samples.push(f); lastFrame = performance.now(); onProg(dur ? t / dur : 0, samples); };
    const onFrame = (now, meta) => { if (ended || tok.x || seekMode) return; const t = meta && meta.mediaTime != null ? meta.mediaTime : video.currentTime;
      if (t !== lastT) push(t);
      if (frames % 20 === 0 && dEMA) { const want = Math.max(0.2, Math.min(3, 1000 / (dEMA * C.hz * 1.15))); if (Math.abs(want - rate) / rate > 0.2) { rate = want; try { video.playbackRate = rate; } catch (e) {} } }
      video.requestVideoFrameCallback(onFrame); };
    const stepScan = async () => { seekMode = true; video.pause(); let t = lastT < 0 ? 0 : lastT + 1 / C.hz; while (!ended && !tok.x && t < dur) { await seekTo(video, t); await frameReady(video); push(t); t += 1 / C.hz; } finish(); };
    const wd = setInterval(() => { if (ended) return; if (tok.x) return finish(); if (seekMode) return; const idle = performance.now() - lastFrame;
      if (video.ended || (dur && video.currentTime >= dur - 0.05)) return finish();
      if (document.hidden) { lastFrame = performance.now(); return; }
      if (idle > 2500 && video.paused) video.play().catch(() => {});
      if (idle > 7000) stepScan(); }, 500);
    video.addEventListener("ended", finish);
    video.muted = true; video.playbackRate = 1;
    if (seekMode) stepScan(); else { video.requestVideoFrameCallback(onFrame); video.play().catch(() => stepScan()); }
  });

  /* ---- 校正關鍵畫面：頂點到擊球之間一格一格看，擊球＝雙手回到最接近站姿位置的那一格 ---- */
  const refine = async (video, S, tok, fd) => {
    const K = S.keys, step = Math.max(fd, 1 / 60), a = Math.max(S.t0, K.top - 0.2), b = Math.min(S.t1, K.hit + 0.25), pts = [];
    await seekTo(video, K.addr); await frameReady(video); const A = poseAt(video, K.addr);
    for (let t = a; t <= b + 1e-6 && pts.length < 90; t += Math.max(step, (b - a) / 60)) { if (tok.x) return; await seekTo(video, t); await frameReady(video); const f = poseAt(video, t); if (f) pts.push(f); }
    if (pts.length < 4) return;
    let top = pts[0]; pts.forEach(p => { if (p.t <= K.top + 0.2 && p.h > top.h) top = p; });
    const after = pts.filter(p => p.t > top.t + 0.05); if (!after.length) return;
    let hit = after[0];
    if (A) after.forEach(p => { if (Math.hypot(p.h - A.h, p.x - A.x) < Math.hypot(hit.h - A.h, hit.x - A.x)) hit = p; }); else after.forEach(p => { if (p.h < hit.h) hit = p; });
    if (hit.t - top.t >= 0.08 && hit.t - top.t <= SWING.CFG.downMax) { K.top = top.t; K.hit = hit.t; if (K.fin <= K.hit) K.fin = Math.min(S.t1, K.hit + 0.3); S.fine = true; }
  };

  /* ---- 選了影片 ---- */
  const open = async file => {
    ST.tok.x = true; const tok = ST.tok = { x: false };
    if (ST.url) URL.revokeObjectURL(ST.url);
    root.querySelectorAll(".sw-empty,.sw-stage,.sw-panel").forEach(e => e.remove());
    const stage = h("div", "sw-stage", root), video = h("video", "", stage), ov = h("div", "sw-ov", stage), bar = h("div", "sw-bar", ov), fill = h("i", "", bar), txt = h("div", "sw-txt", ov, "準備中…"), cx = h("button", "sw-cxl", ov, "取消");
    video.playsInline = true; video.muted = true; video.preload = "auto"; video.setAttribute("playsinline", ""); video.setAttribute("webkit-playsinline", "");
    cx.type = "button"; cx.addEventListener("click", () => { tok.x = true; empty(); });
    ST.url = URL.createObjectURL(file); ST.file = { name: file.name, size: file.size, type: file.type }; ST.video = video;
    let lock = null; try { lock = navigator.wakeLock && await navigator.wakeLock.request("screen"); } catch (e) {}
    const fail = msg => { tok.x = true; try { lock && lock.release(); } catch (e) {} empty(msg); };
    const meta = new Promise((res, rej) => { video.addEventListener("loadedmetadata", res, { once: true }); video.addEventListener("error", () => rej(new Error("decode")), { once: true }); setTimeout(() => rej(new Error("timeout")), 20000); });
    video.src = ST.url;
    try { await meta; } catch (e) { return fail("這個檔案打不開。請選手機錄的影片（.mov 或 .mp4）"); }
    if (tok.x) return;
    if (!(video.duration > 0.5) || !isFinite(video.duration)) return fail("讀不到這段影片的長度，換一段試試");
    try { txt.textContent = "載入姿勢辨識…"; await loadPose(); } catch (e) { console.error(e); return fail("姿勢辨識載入失敗。確認網路後再試一次"); }
    if (tok.x) return;
    /* 第一次辨識要花幾秒準備，先對第一格跑一次暖機，不然影片會在這段時間自己播過去 */
    await seekTo(video, 0); await frameReady(video); poseAt(video, 0);
    /* 量這支手機算一格要多久；用顯示晶片反而很慢的裝置（少數）改用處理器算，挑快的 */
    const bench = () => { const t1 = performance.now(); for (let i = 0; i < 3; i++) poseAt(video, 0); return (performance.now() - t1) / 3; };
    let ms = bench();
    if (ms > 120 && ST.delegate === "GPU" && !ST.tried) { ST.tried = true; const old = ST.pl, oldMs = ms; try { txt.textContent = "調整辨識方式…"; await sleep(30); localStorage.setItem("__swing_delegate", "CPU"); ST.pl = null; await loadPose(); localStorage.removeItem("__swing_delegate"); poseAt(video, 0); ms = bench(); if (ms > oldMs) { ST.pl.close && ST.pl.close(); ST.pl = old; ST.delegate = "GPU"; ms = oldMs; } else old.close && old.close(); } catch (e) { try { localStorage.removeItem("__swing_delegate"); } catch (e2) {} ST.pl = old; ST.delegate = "GPU"; } }
    ST.dms = ms;
    if (tok.x) return;
    const t0 = performance.now(); let found = 0, lastDet = 0;
    let res = await scan(video, tok, (p, samples) => { fill.style.width = Math.round(p * 100) + "%";
      if (performance.now() - lastDet > 1500) { lastDet = performance.now(); found = SWING.detect(samples, video.duration).swings.length; }
      txt.textContent = `找揮桿 ${Math.round(p * 100)}%` + (found ? `・已找到 ${found} 桿` : ""); });
    if (tok.x) return;
    /* 邊播邊取的畫格太稀（手機太慢、播放被系統暫停）就改成一格一格跳著重掃，寧可慢也不要漏掉揮桿 */
    if (res.frames < video.duration * SWING.CFG.hz * 0.55) { found = 0; res = await scan(video, tok, (p, samples) => { fill.style.width = Math.round(p * 100) + "%"; txt.textContent = `仔細找揮桿 ${Math.round(p * 100)}%`; }, true); }
    if (tok.x) return;
    const D = SWING.detect(res.samples, video.duration); ST.samples = res.samples; ST.rejected = D.rejected; ST.fd = res.fd; ST.scanMs = Math.round(performance.now() - t0);
    const got = res.samples.filter(Boolean).length;
    if (D.swings.length && D.swings.length <= 30) { for (let i = 0; i < D.swings.length; i++) { if (tok.x) return; txt.textContent = `校正關鍵畫面 ${i + 1}/${D.swings.length}`; fill.style.width = Math.round(100 * i / D.swings.length) + "%"; try { await refine(video, D.swings[i], tok, res.fd); } catch (e) { console.error(e); } } }
    if (tok.x) return;
    try { lock && lock.release(); } catch (e) {}
    ov.remove(); ST.swings = D.swings; ST.whole = !D.swings.length; ST.note = ""; ST.frame = SWING.framing(D.swings.length ? res.samples.filter(z => z && D.swings.some(S => z.t >= S.t0 && z.t <= S.t1)) : res.samples);
    if (ST.whole) { ST.swings = [{ t0: 0, t1: video.duration, keys: null }]; ST.note = got < res.samples.length * 0.3 || got < 5 ? "畫面裡找不到人。全身要入鏡，再錄一次試試" : "沒有找到完整的揮桿（要先站好，再做一次完整的上桿到收桿）"; }
    player(stage, video);
  };

  /* ---- 回看：只看揮桿的片段，直接跳到關鍵畫面，慢動作、一格一格看 ---- */
  const player = (stage, video) => {
    const panel = h("div", "sw-panel", root); let raf = 0, want = null, seeking = false;
    const cur = () => ST.swings[ST.k], clamp = t => Math.max(cur().t0, Math.min(cur().t1 - 0.001, t));
    const big = h("button", "sw-big hide", null); big.type = "button";
    if (ST.note) h("p", "sw-err", panel, ST.note);
    const keys = h("div", "sw-keys", panel), kb = {};
    KEYS.forEach(([k, name]) => { const b = h("button", "", keys, name); b.type = "button"; kb[k] = b; b.addEventListener("click", () => { const K = cur().keys; if (!K) return; pause(); go(K[k]); }); });
    /* 細調用的滾輪：整條刻度跟著手指走，一格刻度＝影片一格，不管這一桿多長都一樣細（專業揮桿軟體的做法） */
    const PXF = 11, jog = h("div", "sw-jog", panel), tape = h("div", "sw-tape", jog), needle = h("i", "sw-needle", jog), rd = h("span", "sw-rd", jog); jog.setAttribute("aria-label", "拖曳細調時間"); let marks = [];
    const ctl = h("div", "sw-ctl", panel), bPrev = h("button", "", ctl, "◀ 一格"), bPlay = h("button", "sw-play", ctl, "播放"), bNext = h("button", "", ctl, "一格 ▶"), bRate = h("button", "", ctl, "1×");
    [bPrev, bPlay, bNext, bRate].forEach(b => (b.type = "button"));
    const row = h("div", "sw-row", panel), pv = h("button", "sw-nav", row, "◀"), list = h("div", "sw-list", row), nx = h("button", "sw-nav", row, "▶"); pv.type = nx.type = "button"; pv.setAttribute("aria-label", "上一桿"); nx.setAttribute("aria-label", "下一桿");
    const acts = h("div", "sw-acts", panel), bSave = h("button", "", acts, "存這一桿"), bAll = h("button", "", acts, "全部合成一段"), again = h("button", "", acts, "換影片"); [bSave, bAll, again].forEach(b => (b.type = "button")); again.addEventListener("click", () => picker.click());
    if (ST.whole) { bSave.style.display = bAll.style.display = "none"; } else if (ST.swings.length < 2) bAll.style.display = "none";
    const foot = h("div", "sw-foot", panel), cnt = h("span", "", foot, ST.whole ? "整段影片" : `共 ${ST.swings.length} 桿`); if (ST.frame) h("span", ST.frame.ok ? "sw-fok" : "sw-fbad", foot, (ST.frame.ok ? "✓ " : "⚠ ") + ST.frame.msg);
    const tapeFor = () => { const S = cur(), n = Math.max(1, Math.round((S.t1 - S.t0) / ST.fd)); tape.style.width = n * PXF + "px"; marks.forEach(m => m.remove()); marks = [];
      if (S.keys) KEYS.forEach(([k, name]) => { const m = h("b", "sw-mk" + (k === "hit" ? " hit" : ""), tape, name[0]); m.style.left = (S.keys[k] - S.t0) / ST.fd * PXF + "px"; marks.push(m); }); };
    { let drag = null; const tNow = () => (want != null ? want : video.currentTime);
      jog.addEventListener("pointerdown", e => { pause(); drag = { x: e.clientX, t: tNow() }; jog.setPointerCapture && jog.setPointerCapture(e.pointerId); jog.classList.add("drag"); e.preventDefault(); });
      jog.addEventListener("pointermove", e => { if (!drag) return; go(drag.t - Math.round((e.clientX - drag.x) / PXF) * ST.fd); });
      const up = () => { drag = null; jog.classList.remove("drag"); }; jog.addEventListener("pointerup", up); jog.addEventListener("pointercancel", up); }
    const go = t => { want = clamp(t); if (seeking) return; seeking = true; (async () => { while (want != null) { const x = want; want = null; await seekTo(video, x); } seeking = false; paint(); })(); };
    const paint = () => { const S = cur(), t = want != null ? want : video.currentTime; tape.style.transform = `translateX(${(jog.clientWidth / 2 - (t - S.t0) / ST.fd * PXF).toFixed(1)}px)`;
      rd.textContent = S.keys ? (t - S.keys.hit >= 0 ? "+" : "−") + Math.abs(t - S.keys.hit).toFixed(2) + " 秒" : fmt(t);
      KEYS.forEach(([k]) => { kb[k].disabled = !S.keys; kb[k].classList.toggle("on", !!S.keys && Math.abs(t - S.keys[k]) <= Math.max(ST.fd * 0.75, 0.02)); });
      bPlay.textContent = video.paused ? "播放" : "暫停"; };
    const loop = () => { cancelAnimationFrame(raf); const tick = () => { if (video.paused) return paint(); if (video.currentTime >= cur().t1 - 0.02) { video.pause(); paint(); return; } paint(); raf = requestAnimationFrame(tick); }; raf = requestAnimationFrame(tick); };
    const pause = () => { video.pause(); cancelAnimationFrame(raf); };
    const play = async () => { const S = cur(); if (video.currentTime >= S.t1 - 0.06 || video.currentTime < S.t0 - 0.05) await seekTo(video, S.t0); video.playbackRate = ST.rate; try { await video.play(); } catch (e) {} loop(); paint(); };
    const toggle = () => (video.paused ? play() : (pause(), paint()));
    const select = async (k, auto) => { pause(); ST.k = Math.max(0, Math.min(ST.swings.length - 1, k)); [...list.children].forEach((b, i) => b.classList.toggle("on", i === ST.k)); const on = list.children[ST.k]; if (on && on.scrollIntoView) on.scrollIntoView({ block: "nearest", inline: "center" });
      pv.disabled = ST.k === 0; nx.disabled = ST.k === ST.swings.length - 1; tapeFor(); await seekTo(video, cur().t0); paint(); if (auto) play(); };
    ST.swings.forEach((S, i) => { const b = h("button", "", list); b.type = "button"; h("b", "", b, ST.whole ? "整段" : String(i + 1)); h("small", "", b, fmt(S.keys ? S.keys.take : 0)); b.addEventListener("click", () => select(i, true)); });
    if (ST.swings.length < 2) { pv.style.display = nx.style.display = "none"; }
    pv.addEventListener("click", () => select(ST.k - 1, true)); nx.addEventListener("click", () => select(ST.k + 1, true));
    bPlay.addEventListener("click", toggle); big.addEventListener("click", toggle); video.addEventListener("click", toggle);
    bPrev.addEventListener("click", () => { pause(); go((want != null ? want : video.currentTime) - ST.fd); });
    bNext.addEventListener("click", () => { pause(); go((want != null ? want : video.currentTime) + ST.fd); });
    bRate.addEventListener("click", () => { ST.rate = RATES[(RATES.indexOf(ST.rate) + 1) % RATES.length]; bRate.textContent = ST.rate + "×"; bRate.classList.toggle("on", ST.rate !== 1); video.playbackRate = ST.rate; });
    /* ---- 存檔：把片段在網頁裡重播一次錄下來（照原速，一桿幾秒就等幾秒），再用手機的分享功能存到相簿 ---- */
    const exportClips = async idx => {
      pause(); const segs = idx.map(i => ST.swings[i]), total = segs.reduce((a, S) => a + S.t1 - S.t0, 0);
      const ov = h("div", "sw-ov", stage), bar = h("div", "sw-bar", ov), fill = h("i", "", bar), txt = h("div", "sw-txt", ov, "製作影片…"), cx = h("button", "sw-cxl", ov, "取消"); cx.type = "button"; big.classList.add("hide");
      const stop = { x: false }, close = () => { ov.remove(); paint(); }; cx.addEventListener("click", () => { stop.x = true; });
      const types = ["video/mp4;codecs=avc1.42E01E", "video/mp4", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"], mime = window.MediaRecorder ? types.find(t => MediaRecorder.isTypeSupported(t)) : null;
      const cv = document.createElement("canvas"), vw = video.videoWidth, vh = video.videoHeight, k = Math.min(1, 1280 / Math.max(vw, vh)); cv.width = Math.round(vw * k / 2) * 2; cv.height = Math.round(vh * k / 2) * 2;
      if (!mime || !cv.captureStream) { txt.textContent = "這個瀏覽器不能在網頁裡存影片"; cx.textContent = "關閉"; cx.onclick = close; return; }
      const ctx = cv.getContext("2d"), draw = () => ctx.drawImage(video, 0, 0, cv.width, cv.height), stream = cv.captureStream(30), chunks = [];
      let rec; try { rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 8e6 }); } catch (e) { txt.textContent = "這個瀏覽器不能在網頁裡存影片"; cx.textContent = "關閉"; cx.onclick = close; return; }
      rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
      const done = new Promise(r => (rec.onstop = r)); let lock = null; try { lock = navigator.wakeLock && await navigator.wakeLock.request("screen"); } catch (e) {}
      let doneT = 0, started = false; video.playbackRate = 1;
      for (const S of segs) { if (stop.x) break; await seekTo(video, S.t0); await frameReady(video); draw();
        if (!started) { rec.start(200); started = true; } else { try { rec.resume(); } catch (e) {} }
        await new Promise(res => { let fin = false; const end = () => { if (fin) return; fin = true; video.pause(); res(); };
          const step = () => { if (fin) return; draw(); const t = video.currentTime; fill.style.width = Math.min(100, Math.round(100 * (doneT + t - S.t0) / total)) + "%"; txt.textContent = `製作影片 ${Math.min(100, Math.round(100 * (doneT + t - S.t0) / total))}%`;
            if (stop.x || t >= S.t1 - 0.02 || video.ended) return end(); if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(step); else requestAnimationFrame(step); };
          video.play().then(step).catch(end); setTimeout(end, (S.t1 - S.t0 + 4) * 1000); });
        draw(); await sleep(120); try { rec.pause(); } catch (e) {} doneT += S.t1 - S.t0; }
      try { rec.state !== "inactive" && rec.stop(); } catch (e) {} await done; stream.getTracks().forEach(t => t.stop()); try { lock && lock.release(); } catch (e) {}
      await seekTo(video, cur().t0);
      if (stop.x || !chunks.length) return close();
      const ext = mime.indexOf("mp4") >= 0 ? "mp4" : "webm", d = new Date(), name = `swing_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}_${idx.length > 1 ? "all" + idx.length : idx[0] + 1}.${ext}`, file = new File(chunks, name, { type: mime.split(";")[0] });
      ST.lastExport = { name, size: file.size, type: file.type, segs: idx.length };
      bar.remove(); cx.remove(); txt.textContent = `做好了（${(file.size / 1048576).toFixed(1)} MB）`; ov.classList.add("done");
      const sv = h("button", "sw-save need", ov, "儲存"), cl = h("button", "sw-cxl", ov, "關閉"); sv.type = cl.type = "button"; cl.addEventListener("click", close);
      sv.addEventListener("click", async () => { try { if (navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file] }); return; } } catch (e) { if (e && e.name === "AbortError") return; }
        const a = document.createElement("a"), u = URL.createObjectURL(file); a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); }); };
    bSave.addEventListener("click", () => exportClips([ST.k])); bAll.addEventListener("click", () => exportClips(ST.swings.map((_, i) => i)));
    addEventListener("resize", paint);
    video.addEventListener("pause", paint); video.addEventListener("ended", paint);
    video.playbackRate = 1; select(0, false);
  };

  picker.addEventListener("change", () => { const f = picker.files && picker.files[0]; picker.value = ""; if (f) open(f).catch(e => { console.error(e); empty("分析時出了問題，請再選一次影片"); }); });
  empty();
};
