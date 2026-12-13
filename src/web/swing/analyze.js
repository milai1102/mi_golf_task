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
  /* 補掃（使用者 2026-12-12 19:58：抓不到那一桿就是零分）：邊播邊取的畫格密度看手機當下有多快，同一段影片每次取到的格子不一樣，
     門檻邊上的揮桿（切球、半揮、比較慢的下桿）有時找得到、有時找不到（測試集 chip/IMG_9467 三次各找到 7、6、5 桿，合起來 9 桿）。
     找揮桿之後，被「差一點」刷掉的地方（下桿太慢、沒有揮下來、切球的各項）而且那附近取得不夠密的，一格一格跳著以每秒 15 格重取一次，再找一次 */
  const rescan = async (video, tok, samples, dur, onProg) => { const D0 = SWING.detect(samples, dur), hz = SWING.CFG.hz, inSw = t => D0.swings.some(s => t >= s.keys.take - 0.6 && t <= s.keys.fin + 0.6), ts0 = D0.rejected.filter(r => /下桿太慢|沒有揮下來|沒有掉回去|沒有送桿|送桿式：沒有停住/.test(r.why)).map(r => r.t).filter(t => t === t && !inSw(t)).sort((a, b) => a - b), W = []; for (const t of ts0) { const a = Math.max(0, t - 0.7), b = Math.min(dur || t + 1.0, t + 1.0); if (W.length && a <= W[W.length - 1][1] + 0.2) W[W.length - 1][1] = Math.max(W[W.length - 1][1], b); else W.push([a, b]); }
    const sparse = W.filter(([a, b]) => samples.filter(f => f && f.t >= a && f.t <= b).length < (b - a) * hz * 0.7).slice(0, 8); /* 最多 8 段、每段 1.7 秒：補掃要在幾秒內做完 */ if (!sparse.length) return { samples, n: 0, win: 0 }; const add = []; let k = 0; const tot = sparse.reduce((s, [a, b]) => s + Math.ceil((b - a) * hz), 0);
    /* 每一段只跳一次到開頭，之後用播放（每秒 15 格就算一次）：一格一格跳每次都要從關鍵格重新解碼，實測一格 0.3 秒 */ /* 補掃有時間上限（使用者 2026-12-13 14:29：錄完之後「再確認一次」幾乎和錄影一樣久，以前沒有）：最多影片長度的 15%、至少 5 秒、最多 15 秒，超過就用已經補到的 */ const tB = performance.now(), budget = Math.min(15000, Math.max(5000, 150 * (dur || 0))); let cut = 0; for (const [a, b] of sparse) { if (tok.x) return { samples, n: 0, win: 0 }; if (performance.now() - tB > budget) { cut++; continue; } await seekTo(video, a); await frameReady(video); const got = await new Promise(res => { let next = a, done = false, n = 0, last = performance.now(); const fin = () => { if (done) return; done = true; clearInterval(wd); try { video.pause(); } catch (e) {} res(n); }; const wd = setInterval(() => { if (tok.x || performance.now() - last > 2500) fin(); }, 300); const cb = (now, meta) => { if (done) return; last = performance.now(); const t = meta && meta.mediaTime != null ? meta.mediaTime : video.currentTime; if (t >= next - 0.5 / 30) { const f = poseAt(video, t); if (f) add.push(f); n++; k++; next = t + 1 / hz; if (onProg) onProg(Math.min(1, k / tot)); } if (t >= b || video.ended || performance.now() - tB > budget + 1500) return fin(); video.requestVideoFrameCallback(cb); }; if (!video.requestVideoFrameCallback) return fin(); try { video.playbackRate = 0.5; } catch (e) {} video.requestVideoFrameCallback(cb); video.play().catch(() => fin()); }); if (!got) for (let t = a; t <= b + 1e-6; t += 1 / hz) { if (tok.x) break; await seekTo(video, t); await frameReady(video); const f = poseAt(video, t); if (f) add.push(f); } } try { video.playbackRate = 1; } catch (e) {}
    /* 補到的格子和原本的合在一起（時間太近的原本那一格不要）：中途因為時間到停下來，那一段後半原本的格子還在 */ const ta = add.map(f => f.t).sort((p, q) => p - q), near = t => { let lo = 0, hi = ta.length - 1; while (lo <= hi) { const m = (lo + hi) >> 1; if (Math.abs(ta[m] - t) < 0.03) return true; if (ta[m] < t) lo = m + 1; else hi = m - 1; } return false; }, out = samples.filter(f => !f || !near(f.t)).concat(add).sort((p, q) => (p ? p.t : 0) - (q ? q.t : 0)); return { samples: out, n: add.length, win: sparse.length, cut }; };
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
    if (tok.x || frames.length < 8) return; let dup = 0; for (let i = 1; i < frames.length; i++) { let same = true; for (let p = 0; p < frames[i].length; p += 997) if (frames[i][p] !== frames[i - 1][p]) { same = false; break; } if (same) dup++; } const tb0 = performance.now(), DL = { deadline: Date.now() + Math.max(10000, 2 * ((S.t1 - S.t0) || 5.3) * 1000) } /* 防呆（使用者 2026-12-13 08:44：在球場幫人錄卡在那裡超麻煩）：算球太久就放棄、不顯示。上限是片段長度的兩倍、至少 10 秒：CPU 慢 4 倍時正常的一號木要 5.6–6 秒，只給片段長度會整批放棄；球是在背景算的，不擋回看 */; let r = SWING.ballTrack(frames, W, H, ts, S.keys.hit, S.tbox || S.box, ballOpt(S, DL)), dense = 0;
    /* 擊球後那一小段改用影片原本的每一格（使用者 2026-12-10 21:35）：從後面拍，球出去 0.05 秒內就被人擋住，每秒 30 格只抓得到一兩格，還會把擊球前的桿頭當成球；
       影片是每秒 50 格以上時，擊球前 0.03 秒到後 0.2 秒一格一格看，只找「剛飛出去的兩三格」。只有長串沒找到（或只找到剛出去的）時才做 */
    if (!tok.x && fd < 0.021 && !(r && r.pts.length && !r.ln)) { const F3 = [], T3 = [], t3a = mid(S.keys.hit - 0.03), t3b = Math.min(video.duration - fd, S.keys.hit + 0.2), tk3 = t => { bctx.drawImage(video, 0, 0, W, H); const d = bctx.getImageData(0, 0, W, H).data, g = new Uint8Array(W * H); for (let p = 0, q = 0; p < g.length; p++, q += 4) g[p] = (d[q] * 77 + d[q + 1] * 150 + d[q + 2] * 29) >> 8; F3.push(g); T3.push(t); };
      const tsk = Date.now(); for (let t = t3a; t <= t3b + 1e-6; t += fd) { if (tok.x) return; await seekTo(video, t); await frameReady(video); tk3(t); } DL.deadline += Date.now() - tsk /* 跳格等影片的時間不算 */;
      if (F3.length >= 8) { const r3 = SWING.ballTrack(F3, W, H, T3, S.keys.hit, S.tbox || S.box, ballOpt(S, Object.assign({}, DL, { onlyLaunch: true, dense: true }))); dense = F3.length; if (r3 && r3.pts.length) r = r3; } }
    /* 出手關卡（使用者 2026-12-13 16:11：出手找不到球，後面全部不要做、畫面寫「條件太差，無法計算軌跡」；SWING.launchGate）。測試用 localStorage __swing_gate=log：只記結果不擋 */
    let gate = ""; if (!tok.x && SWING.launchGate) { let gm = ""; try { gm = localStorage.getItem("__swing_gate") || ""; } catch (e) {} gate = SWING.launchGate(r, W, H, S.keys.hit, SWING.CFG.ball); S.gate = gate; if (gate && gm !== "log") r = null; }
    /* 把飛出去之後的球追回來（使用者 2026-12-11 21:07；ball_late.js）：看得到球往下掉的那一種原本就畫得對，不動；其他的（沒找到、只抓到出手那幾格、只有往上一段）都試。先讓畫面喘一口氣再算 */
    let lateMs = 0; if (!tok.x && r && SWING.ballRefine) { /* 看得到球往下掉的也進去：線不動，只補算距離（ballRefine 裡處理） */ await new Promise(res => setTimeout(res, 0)); if (tok.x) return; const tl0 = performance.now(); try { r = SWING.ballRefine(r, frames, W, H, ts, S.keys.hit, S.tbox || S.box, ballOpt(S, DL)); } catch (e) { dlog("追球出錯", { m: String(e && e.message || e).slice(0, 120) }); } lateMs = Math.round(performance.now() - tl0); }
    let slow = 0; if (Date.now() > DL.deadline) { slow = Math.round(performance.now() - tb0); r = null; } S.ballSlow = slow; /* 推桿式的短切（2d 抓到的，上桿幾乎沒抬手）不可能飛 80 公尺以上：配出這種距離的是認錯的東西，整條不要（測試集 2026-12-13：室內短切算出 216 碼）。一般的切球、半揮不套用（使用者 2026-12-13 14:03：A 桿 80 碼被這條刷掉） */ let chipFar = 0; if (r && S.thru && r.q && r.q.fl && typeof r.q.fl === "object" && r.q.fl.carry > ((SWING.CFG && SWING.CFG.chipMaxM) || 80)) { chipFar = Math.round(r.q.fl.carry); r = null; }
    /* 看得不夠久就不給距離、不畫算出來的那一段（使用者 2026-12-13 17:13：室內切球出現七八十碼；整組結果裡，沒看到球往下掉、量到的點不到 0.8 秒的，一號木算出 23–163 碼、全錯；看到往下掉或追到 0.8 秒以上的才合理）。
       只留量到的那一段線，資訊列不寫數字 */ let shortObs = 0; if (r && r.pts && r.pts.length) { const M = r.pts.filter(q => !q.e), span = M.length ? M[M.length - 1].t - S.keys.hit : 0; if (!((r.down || 0) >= 5 || span >= ((SWING.CFG.ball && SWING.CFG.ball.distSpan) || 0.8))) { shortObs = +span.toFixed(2); r.pts = M; r.est = 0; r.gnd = null; if (r.q && r.q.fl && typeof r.q.fl === "object") r.q.fl = Object.assign({}, r.q.fl, { tg: null, carry: 0, short: shortObs }); if (M.length < 2) r = null; } }
    if (r && r.pts.length) { /* 算出來的落地時間超過這一桿片段的結尾，就把算的那一段壓進片段裡，不然線長不到落地 */ const E = r.pts.filter(q => q.e), te = S.t1 - 0.3; if (E.length && E[E.length - 1].t > te && te > E[0].t) { const ta = E[0].t, k = (te - ta) / (E[E.length - 1].t - ta); E.forEach(q => { q.t = ta + (q.t - ta) * k; }); } S.ball = r; } dlog("找球", { gate, shortObs, slow, chipFar, hit: +S.keys.hit.toFixed(2), club: S.club || "", chip: S.chip ? 1 : 0, frames: frames.length, dup, step: +step.toFixed(4), w: W, h: H, box: (S.tbox || S.box || []).map(v => +v.toFixed(2)), up: r ? r.n : 0, down: r ? r.down : 0, est: r && r.est || 0, bad: r && r.bad || "", dnCut: r && r.dnCut || 0, q: r && r.q ? [Math.round(r.q.el), +r.q.curv.toFixed(3), +r.q.fit.toFixed(4), +r.q.cy.toFixed(2)].concat(r.q.away != null ? [r.q.away, r.q.slow] : []) : [], fl: r && r.q && r.q.fl ? (typeof r.q.fl === "object" ? Object.assign({}, r.q.fl, { dM: undefined }) : r.q.fl) : "", conv: r && r.conv || "", arc: r && r.arc || "", lateMs, dense, grab: Math.round(tb0 - tc0), play: S.grabPlay || 0, fill: S.grabFill || 0, ms: Math.round(performance.now() - tb0) }); };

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
