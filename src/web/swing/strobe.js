  /* ---- 頻閃（使用者 2026-12-14 晚上，issue #226）：一桿的關鍵動作疊在同一張圖上，慢動作播放、每過一個關鍵動作多留一個殘影，播完停在完整的頻閃圖。
     只疊 4 格（使用者：不需要每一張都疊上去，太多會很亂）：頂點、下桿（雙手下到頂點和站姿一半高度的那一格，照位置取）、擊球、收桿；背景是站姿那一格。
     畫法 B（離線樣本 scripts/ball_model/strobe_sample.py 挑的）：身體只留站姿一次，其他格只疊手臂（肩膀到手腕的一條帶子）和球桿
     （和站姿那一格不同、在雙手 0.62 個身高內、細長、和雙手連在一起的像素；旁人、網子、影子不疊）。 */
  const STROBE = (() => {
    const F = document.createElement("canvas"), fx = F.getContext("2d", { willReadFrequently: true }), AR = document.createElement("canvas"), ax = AR.getContext("2d", { willReadFrequently: true });
    /* 方框裡有沒有（r 半徑）：先橫再直的前綴和，dil＝有一個就算，ero＝全部都要 */
    const box = (m, W, H, r, all) => { const t = new Uint8Array(W * H), o = new Uint8Array(W * H), need = all ? 1 : 0;
      for (let y = 0; y < H; y++) { let c = 0; const row = y * W; for (let x = -r; x < W; x++) { if (x + r < W) c += m[row + x + r]; if (x - r - 1 >= 0) c -= m[row + x - r - 1]; if (x >= 0) { const n = Math.min(W - 1, x + r) - Math.max(0, x - r) + 1; t[row + x] = all ? (c === n ? 1 : 0) : (c > 0 ? 1 : 0); } } }
      for (let x = 0; x < W; x++) { let c = 0; for (let y = -r; y < H; y++) { if (y + r < H) c += t[(y + r) * W + x]; if (y - r - 1 >= 0) c -= t[(y - r - 1) * W + x]; if (y >= 0) { const n = Math.min(H - 1, y + r) - Math.max(0, y - r) + 1; o[y * W + x] = all ? (c === n ? 1 : 0) : (c > 0 ? 1 : 0); } } } return o; };
    /* 姿勢用分析骨架的同一個單張模型（poseImg）：分割模型在分析過影片之後 detect 會中止（Aborted，2026-12-14 實測），而且畫法 B 不需要人形遮罩——
       背景在每一格都一樣，沿著手臂畫一條帶子取像素，帶子裡的背景疊上去看不出來 */
    const grab = async (video, t) => { await seekTo(video, t); await frameShown(video); fx.drawImage(video, 0, 0, F.width, F.height); const px = fx.getImageData(0, 0, F.width, F.height), lm = await poseImg(video); return { t, px, lm }; };
    const hands = (g, W, H) => [(g.lm[15].x + g.lm[16].x) / 2 * W, (g.lm[15].y + g.lm[16].y) / 2 * H];
    const height = (g, H) => { const ys = g.lm.map(p => p.y); return (Math.max(...[27, 28, 29, 30, 31, 32].map(i => g.lm[i].y)) - Math.min(...[0, 2, 5, 7, 8].map(i => g.lm[i].y))) * 1.07 * H; };
    /* 這一格要疊的：手臂＋球桿，回傳 RGBA（透明度照 alpha） */
    const layer = (g, base, W, H, hh, alpha) => { const n = W * H, [hx, hy] = hands(g, W, H), R2 = (0.62 * hh) ** 2, a = g.px.data, b = base.px.data, club = new Uint8Array(n);
      AR.width = W; AR.height = H; ax.clearRect(0, 0, W, H); ax.strokeStyle = "#fff"; ax.lineCap = "round"; ax.lineWidth = Math.max(5, 0.075 * hh); ax.beginPath(); for (const [p, q] of [[11, 13], [13, 15], [12, 14], [14, 16], [15, 16]]) { ax.moveTo(g.lm[p].x * W, g.lm[p].y * H); ax.lineTo(g.lm[q].x * W, g.lm[q].y * H); } ax.stroke(); const ad = ax.getImageData(0, 0, W, H).data, arm = new Uint8Array(n); for (let i = 0; i < n; i++) arm[i] = ad[i * 4 + 3] > 128 ? 1 : 0;
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x; if (arm[i] || (x - hx) ** 2 + (y - hy) ** 2 > R2) continue; const j = i * 4; if (Math.max(Math.abs(a[j] - b[j]), Math.abs(a[j + 1] - b[j + 1]), Math.abs(a[j + 2] - b[j + 2])) > 40) club[i] = 1; }
      const k = Math.max(1, Math.round(0.015 * hh)), thick = box(box(club, W, H, k, true), W, H, k + 2, false); for (let i = 0; i < n; i++) if (thick[i]) club[i] = 0; /* 球桿是細的：粗的色塊（身體動到、遮罩沒蓋到的衣服、影子）去掉 */
      const reach = box(Uint8Array.from(club, (c, i) => c | arm[i]), W, H, 2, false), seen = new Uint8Array(n), st = []; let s0 = -1, bd = 1e9; /* 只留和雙手連在一起的那一塊 */
      for (let y = Math.max(0, Math.round(hy) - 6); y <= Math.min(H - 1, Math.round(hy) + 6); y++) for (let x = Math.max(0, Math.round(hx) - 6); x <= Math.min(W - 1, Math.round(hx) + 6); x++) { const i = y * W + x, d = (x - hx) ** 2 + (y - hy) ** 2; if (reach[i] && d < bd) { bd = d; s0 = i; } }
      if (s0 >= 0) { seen[s0] = 1; st.push(s0); while (st.length) { const i = st.pop(), x = i % W, y = (i - x) / W; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= W || Y >= H) continue; const q = Y * W + X; if (reach[q] && !seen[q]) { seen[q] = 1; st.push(q); } } } }
      const out = new ImageData(W, H), o = out.data, m = new Uint8Array(n); for (let i = 0; i < n; i++) m[i] = arm[i] || (club[i] && seen[i]) ? 1 : 0;
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x; let s = 0, c = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const X = x + dx, Y = y + dy; if (X >= 0 && Y >= 0 && X < W && Y < H) { s += m[Y * W + X]; c++; } } if (!s) continue; const j = i * 4; o[j] = a[j]; o[j + 1] = a[j + 1]; o[j + 2] = a[j + 2]; o[j + 3] = Math.round(255 * alpha * s / c); }
      const cv = document.createElement("canvas"); cv.width = W; cv.height = H; cv.getContext("2d").putImageData(out, 0, 0); return cv; };
    /* 做一桿的頻閃：回傳 { layers: [{ t, name, cv }], addr, fin }；找不到人的那一格不疊，找不到站姿或頂點就整桿不做 */
    const build = async (video, S, samples, onStep) => { const K = S.keys; if (!K) return { why: "這一桿找不到關鍵動作" }; const vw = video.videoWidth, vh = video.videoHeight, k = Math.min(1, 720 / Math.max(vw, vh)), W = F.width = Math.round(vw * k), H = F.height = Math.round(vh * k), t0 = performance.now();
      const base = await grab(video, K.addr); if (!base.lm) return { why: "站姿那一格找不到人" + (base.err ? "（" + base.err + "）" : "") }; const top = await grab(video, K.top); if (!top.lm) return { why: "頂點那一格找不到人" }; onStep && onStep(2);
      /* 下桿那一格：用掃描時每一格的雙手高度（V.samples 的 h，越高越大），頂點之後第一個降到頂點和站姿一半的時間；不用一格一格跳去找（一桿從 14 秒變 5 秒） */
      const sm = (samples || []).filter(z => z && z.t > K.top && z.t < K.hit && z.h === z.h), hAt = t => { let b = null; (samples || []).forEach(z => { if (z && z.h === z.h && (!b || Math.abs(z.t - t) < Math.abs(b.t - t))) b = z; }); return b ? b.h : null; }, hA = hAt(K.addr), hT = hAt(K.top);
      let tD = K.top + 0.6 * (K.hit - K.top); if (hA != null && hT != null) { const z = sm.find(z => z.h <= (hA + hT) / 2); if (z) tD = z.t; } const down = await grab(video, tD); onStep && onStep(3);
      const hit = await grab(video, K.hit), fin = await grab(video, K.fin), hh = height(base, H), list = [["頂點", top], ["下桿", down], ["擊球", hit], ["收桿", fin]].filter(([, g]) => g && g.lm), N = list.length;
      const layers = list.map(([name, g], j) => ({ t: g.t, name, cv: layer(g, base, W, H, hh, 0.5 + 0.45 * (j + 1) / N) }));
      dlog("頻閃", { n: layers.length, W, H, down: +(tD - K.top).toFixed(3), ms: Math.round(performance.now() - t0) }); return { layers, addr: K.addr, fin: K.fin }; };
    return { build };
  })();
  ST.strobe = STROBE;
  /* 頻閃存檔（使用者 2026-12-14 晚上：不要圖片，一律存影片）：選項和存影片同一套（這一桿／全部 N 桿）；存的就是畫面上的頻閃動畫——
     0.25 倍慢動作從站姿播到收桿、每過一個關鍵動作多留一個殘影、最後完整的頻閃圖停 2 秒；全部＝每一桿依序接成一段。
     先把每一桿的殘影做好（還沒做的才做），再錄畫布（MediaRecorder，重新壓縮、不是原畫質剪接）；跳時間的空檔錄影暫停，影片裡不會卡住。沒有聲音（慢動作） */
  const saveStrobe = async (V, its, done) => { root.classList.add("sw-busy"); let over = false; const v = V.el, muted = v.muted, stop = { x: false }, fin = () => { if (over) return; over = true; stop.x = true; root.classList.remove("sw-busy"); try { v.pause(); v.playbackRate = ST.rate; v.muted = muted; } catch (e) {} O.ov.remove(); done(); }, O = overlay(() => fin());
    const bar = p => { O.fill.style.width = Math.round(p * 100) + "%"; }; O.txt.textContent = "做頻閃影片…"; bar(0);
    const types = ["video/mp4;codecs=avc1.42E01E", "video/mp4", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"], mime = window.MediaRecorder ? types.find(t => MediaRecorder.isTypeSupported(t)) : null, cv = document.createElement("canvas");
    if (!mime || !cv.captureStream) { O.txt.textContent = "這個瀏覽器不能把頻閃存成影片"; O.cx.textContent = "關閉"; return; }
    const t0 = performance.now(), ok = []; v.muted = true;
    for (let i = 0; i < its.length && !stop.x; i++) { const S = its[i].s; O.txt.textContent = `準備頻閃 ${i + 1}/${its.length}…`; if (!S.stb) { try { S.stb = await STROBE.build(v, S, V.samples); } catch (e) { S.stb = { why: String(e && e.message || e).slice(0, 60) }; } } if (S.stb.layers && S.stb.layers.length) ok.push(S.stb); bar(0.4 * (i + 1) / its.length); }
    if (stop.x) return; if (!ok.length) { O.txt.textContent = "做不了頻閃：" + ((its[0].s.stb || {}).why || "找不到人"); O.cx.textContent = "關閉"; return; }
    const vw = v.videoWidth, vh = v.videoHeight, k = Math.min(1, 1280 / Math.max(vw, vh)); cv.width = Math.round(vw * k / 2) * 2; cv.height = Math.round(vh * k / 2) * 2; const g = cv.getContext("2d"), chunks = [], rec = new MediaRecorder(cv.captureStream(30), { mimeType: mime, videoBitsPerSecond: 8e6 }); rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
    const paint = (R, all) => { g.drawImage(v, 0, 0, cv.width, cv.height); const t = v.currentTime; R.layers.forEach(L => { if (all || t >= L.t - 0.001) g.drawImage(L.cv, 0, 0, cv.width, cv.height); }); };
    const hold = (R, ms) => new Promise(res => { const e = performance.now() + ms, f = () => { if (stop.x) return res(); paint(R, true); if (performance.now() < e) requestAnimationFrame(f); else res(); }; f(); });
    const run = R => new Promise(res => { const f = () => { if (stop.x) return res(); if (v.currentTime >= R.fin + 0.12 || v.paused || v.ended) { v.pause(); return res(); } paint(R, false); requestAnimationFrame(f); }; v.play().then(() => requestAnimationFrame(f), () => res()); });
    let started = false;
    for (let i = 0; i < ok.length && !stop.x; i++) { const R = ok[i]; O.txt.textContent = `錄頻閃 ${i + 1}/${ok.length}…`; if (started) rec.pause(); await seekTo(v, R.addr); await frameShown(v); paint(R, false); if (!started) { rec.start(500); started = true; } else rec.resume();
      await hold(R, 300); v.playbackRate = 0.25; await run(R); v.playbackRate = ST.rate; if (stop.x) break; rec.pause(); await seekTo(v, R.addr); await frameShown(v); rec.resume(); await hold(R, 2000); bar(0.4 + 0.6 * (i + 1) / ok.length); }
    const blob = await new Promise(res => { rec.onstop = () => res(new Blob(chunks, { type: mime.split(";")[0] })); try { if (rec.state === "paused") rec.resume(); rec.stop(); } catch (e) { res(null); } });
    v.muted = muted; if (stop.x) return;
    const ext = /mp4/.test(mime) ? "mp4" : "webm", name = cutName(V, ok.length, false, false).replace(/\.(mp4|mov)$/, "") + "_頻閃." + ext, file = blob && blob.size ? new File([blob], name, { type: blob.type }) : null;
    dlog("頻閃存檔", { n: ok.length, of: its.length, mime, size: file ? file.size : 0, ms: Math.round(performance.now() - t0) }); ST.lastStrobe = file ? { name, size: file.size, type: file.type } : { why: "沒有錄到" };
    if (!file) { O.txt.textContent = "頻閃影片沒有錄成功"; O.cx.textContent = "關閉"; return; }
    O.txt.textContent = `做好了（頻閃・${ok.length} 桿・${(file.size / 1048576).toFixed(1)} MB）`; O.ov.classList.add("done", "cut"); await deliver(O, file, fin); };
