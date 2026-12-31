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
    riseLow: 0.7, riseFin: 1.25, dipLow: 0.3, riseBig: 0.6,   /* 上桿短、收桿高的全揮桿（2026-12-25，docs/2026-12/2026-12-25_先揮兩下再打.md）：收桿比站姿高出 riseFin 以上（手舉到肩膀上面）時，頂點只要高出 riseLow、中間降 dipLow。取樣剛好漏掉頂點、只看到高出 riseBig 的，照舊算切球，但標 big：有沒有打到球照全揮桿的看法（hitchk.js）。球場上同一位球友上桿雙手只高出 0.76–0.96，被當成切球，再被「切球要打到球」拿掉 */
    startGap: 1.5,   /* 一段錄影開始後幾秒內就舉高雙手，可以沒有站姿（要有打到球的證據） */
    fin: 0.65,       /* 收桿：雙手至少要到這個高度 */
    dip: 0.4,        /* 頂點和收桿之間，雙手至少要下降這麼多（＝有揮下來） */
    low: 0.5,        /* 站姿時雙手的高度上限 */
    stillV: 0.8,     /* 站好不動：雙手移動速度低於這個值（每秒幾個肩臀長度） */
    stillB: 0.7,     /* 站好不動：身體左右移動速度也要低於這個值（每秒幾個肩臀長度）；走路時雙手相對臀部不動，只看雙手會把走路當成站好（使用者 2026-12-09 22:33） */
    stillMin: 0.4,   /* 站好至少要停多久（秒），連續來回揮的練習沒有這一段 */
    walkTor: 1.4, goneTor: 0.78,   /* 全揮桿：下桿到擊球的軀幹長度是站姿的幾倍。超過 walkTor＝人正朝手機走過來（打完最後一球去拿手機，手擺動的樣子像揮桿）；不到 goneTor＝人走出畫面了、骨架抓在別的東西上。都不算一桿。測試集 156 個真的全揮桿候選 0.89–1.06，走過來的 1.91、1.93，沒人的 0.37–0.69（2026-12-22） */
    backMax: 3.5,    /* 上桿最長幾秒（從起桿到頂點） */
    downMax: 0.9,    /* 下桿最長幾秒（頂點到擊球） */
    thruMax: 1.5,    /* 擊球到收桿最長幾秒 */
    preHit: 1.8,     /* 片段：擊球前幾秒開始（2026-12-08 從 2.5 縮短：前面站著等太久） */
    postHit: 5.0,    /* 片段：擊球後幾秒結束（2026-12-08 從 1.5 拉長：要看得到球飛出去、落下；2026-12-13 使用者 17:14：長桿球在空中久，3.5 → 5） */
    endPose: { drop: 0.6, walk: 0.35, flip: 0.15, pad: 0.3, min: 2.5 },   /* 全揮桿的片段結尾跟著姿勢（使用者 2026-12-17，#344：人都轉過來了片段還沒結束）：收桿之後雙手放到肩膀下 drop 個軀幹長、兩腳左右移 walk 個軀幹長（走開）、兩肩左右換邊 flip 以上（轉身），最早的那一個再留 pad 秒，至少到擊球後 min 秒、最多 postHit；軌跡算出來之後再延到落地（traj_ui.js）。false＝照舊固定 postHit */
    tjPri: { rho: [0.37, 0.42, 0.49, 0.61, 0.70], v: [38, 44, 47, 55, 60], th: [26, 21, 17, 13, 12], sv: 6, sth: 4.5, detMin: 0.3, vMax: 1.2 },   /* 軌跡的球桿常態（2026-12-17，docs/2026-12/2026-12-17_地平線與球速.md）：球離兩腳中間多遠÷站姿高度（rho，切球近、一號木遠）→ 一般球友這種球桿的初速 v（m/s）、起飛角 th（度）。只看到出手一秒的球，快又低、慢又高一樣配得上：把初速改 0.75、1.3 倍重配誤差幾乎不變（det < detMin），或量到的比常態快 vMax 倍以上（一號木常態 55–60 m/s，量到 70 以上多半是快又低的錯解），初速就固定在這裡、只配起飛角和方向，標「線索少」。不是哪一個人的數字 */
    landPad: 1.0, /* 軌跡算得出落地的那一桿，片段到球落地後幾秒結束（使用者 2026-12-22，traj_ui.js 的 SWING.tjEnd） */
    indoorMax: 2.0, /* 室內切球的落地是推算的：片段最多到擊球後幾秒（使用者 2026-12-22） */
    postHitMax: 7.0, /* 全揮桿算出軌跡時，片段最多延到擊球後幾秒（使用者 2026-12-22：數字只跳到 136 片段就停了，總表寫 150）：到球落地後 landPad 秒，不超過下一桿的開頭和影片結尾；沒有軌跡、只畫量到那一段的照舊 */
    postChip: 1.8,   /* 切球的片段擊球後幾秒結束（2026-12-13 使用者 17:14：切球很快落地，留短一點） */
    postChipMax: 4.0,   /* 切球算出軌跡、有落地時，片段最多延到擊球後幾秒（使用者 2026-12-21：30 碼的切球球還在空中片段就停了）：到落地後 landPad 秒（traj_ui.js 的 SWING.tjEnd），不超過下一桿的開頭和影片結尾；沒有軌跡（室內、沒有球）照舊 postChip */
    spd: false,      /* 影片上寫球速、起飛角（mi-spd 選單位）：設定裡的那一列 2026-12-31 拿掉，先關著，之前打開過的也不寫；要放回來就打開這個、about.js 再叫 sxUnit */
    pre: 0.5,        /* 上桿特別慢時，至少留起桿前幾秒 */
    preMax: 2,       /* 站姿最多往前留幾秒 */
    post: 0.5,       /* 收桿特別晚時，至少留收桿後幾秒 */
    gapMax: 0.45,    /* 連續這麼久沒抓到人，就當作中斷 */
    visMin: 0.6,     /* 關節的信心低於這個值就當作看不清楚，不拿來量角度 */
    riseChip: 0.3,   /* 切球：上桿、送桿至少比站姿／擊球高出多少（軀幹長） */
    riseBack: 0.15,  /* 切球（2c）的上桿只要比站姿高出這麼多（2026-12-21 練習場 10 碼的小切上桿只抬 0.19–0.25；送桿照舊要 riseChip。多抓到的試揮、晃桿由 hitchk.js 看球有沒有被打走擋掉） */
    thruTop: 1.0, thruBack: 0.5,   /* 送桿式（2d）：送桿最高點的上限（原本用全揮桿的 top 0.8，室內 60 度一桿送到 0.81 就整桿不見）；「放回來」＝手降到站姿到最高點的一半以下（原本 0.35：最後一桿打完就站直走過來，手停得比站姿高）。2026-12-23 整組 113 段只多 4 個候選，由 hitchk.js 看球有沒有被打走 */
    thruK: 0.25, thruLvl: 0.5,   /* 送桿式（2d）：開始送桿時手離站姿的高度上限（先空揮再打時手停在比站姿高一點的地方），「停住」＝手留在站姿到最高點一半以上的高度 holdThru 秒（2026-12-21：送桿衝到最高點又回到一半的高度停住） */
    holdChip: 0.4,   /* 切球：送桿最高點之後這麼久，手還要留在上面（晃桿會馬上掉回來） */
    dipChip: 0.05, dipFrac: 0.15, bodyChip: 0.5,   /* 切球：頂點到擊球至少掉多少（2026-12-21 0.1 → 0.05：10 碼的小切手幾乎不往下掉） */
    downChip: 0.5,   /* 切球：頂點到擊球最長幾秒（撿球、撥球的動作比較慢，用這個擋掉） */
    thruX: 1,        /* 切球的送桿也算橫向離開站姿：橫向位移乘這個數和往上比（0＝只看往上；2026-12-14 測試集 0.8→92.4%、1 和 1.2 都是 93.3%，多切不變） */
    thruChip: 1.0,   /* 切球：擊球到送桿最高點最長幾秒 */
    cmpMax: 8,       /* 比較用的另一段影片最長幾秒（從這裡存出去的一桿約 5.3 秒） */
    stage2: false, /* 相機畫面的目標（距離滾輪、大中小、目標框和小旗）：先收起來（使用者 2026-12-16），true 才顯示、片段長度才照目標距離 */ aimUi: false, lensUi: false, /* 軌跡找候選點用 WebAssembly（traj_wasm.js）：false 就一律用 JS */ tjWasm: true, /* 錄影時記手機的傾角（tilt.js）：false 就不要權限、不記 */ tilt: true,   /* 第二階段（找球、紅線、距離）：使用者 2026-12-13 21:50 把研究拆成兩段，第一段只切揮桿，找球的程式留著、流程先不跑 */
    snd: false,      /* 擊球聲補找揮桿（sound.js）：2026-12-14 測試集多切 13 桿（noball 也多 1 桿）、每段多花 7–60 秒，先關；只當錨點，等姿勢那一邊做好再看 */
    decode: true, live: true, liveBusy: 0.5, refDec: true, refCoarse: false,    /* 掃描先試 WebCodecs 自己解碼（decode.js），每一格都拿得到、跟手機快慢無關；不支援才邊播邊取 */
    grid: true,      /* 掃描用固定的取樣時間：有動作每 1/12 秒、沒動作每 1/5 秒，都對齊整數倍的時間點，同一段影片每次取到同樣的畫格（不再是送來幾格算幾格） */
    rescan: false    /* 補掃（找完再回頭密一點重掃）：使用者 2026-12-13 22:04 嫌慢；先關，測試集驗證過不會漏更多才定案 */
  }, ((typeof REPORT !== "undefined" && REPORT.sections.find(x => x.kind === "swing")) || { data: {} }).data.cfg || {}, (() => { try { return JSON.parse(localStorage.getItem("__swing_cfg") || "{}"); } catch (e) { return {}; } })());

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
    const o = { t: Math.round(t * 1000) / 1000, h: r4((py - hy) / tor), x: r4((hx - px) / tor), tor: r4(tor), c: r4(Math.max(vis(15), vis(16))), yt: r4(yt), yb: r4(yb), ny: r4(lm[0].y), xl: r4(Math.min(...xs)), xr: r4(Math.max(...xs)), cx: r4((sx + px) / 2 / asp), bx: r4((sx + px) / 2), su: r4((py - sy) / tor), fl: r4((lm[11].x - lm[12].x) * asp / tor), ax: vis(27) > 0.3 && vis(28) > 0.3 ? r4((lm[27].x + lm[28].x) / 2 * asp) : null };
    /* 推球在哪裡要的幾個點（和 stand.js 的 pose 同一套，畫面比例）：兩腳 ft、雙手 wd、骨架最高 tp。切球要確認「球真的被打走」時用（hitchk.js，2026-12-16） */ const fo = [27, 28, 29, 30, 31, 32].filter(i => lm[i] && vis(i) > 0.3); if (fo.length) { const ys = [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32].filter(i => lm[i] && vis(i) > 0.3).map(i => lm[i].y); o.ft = [r4(fo.reduce((a, i) => a + lm[i].x, 0) / fo.length), r4(Math.max(...fo.map(i => lm[i].y)))]; o.wd = [r4((lm[15].x + lm[16].x) / 2), r4((lm[15].y + lm[16].y) / 2)]; o.tp = r4(Math.min(...ys)); }
    return o;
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
    return { t0, n, h, x, v, bv, b: bb, tr: TR };
  };

  /* 找出每一次完整的揮桿：站好不動 → 上桿到頂點 → 很快揮下來 → 收桿。
     回傳 { swings: [{ t0, t1, keys: { addr, take, top, hit, fin } }], rejected: [...] }，時間是影片裡的秒數 */
  /* 擊球後的片段長度跟著目標距離（使用者 2026-12-14 14:15：長桿球飛得久、短切一下就落地，片段短一點、緊湊一點）：10 碼以內 1.5 秒、30 碼 2、70 碼 3、150 碼 4.5、200 碼以上 5.5，中間照比例；全揮桿至少 3.5 秒（直尺忘了調也看得到球飛出去） */
  const postFor = d => { const P = [[10, 1.5], [30, 2], [70, 3], [150, 4.5], [200, 5.5]]; let v = P[P.length - 1][1]; if (!(d > 0)) return null; if (d <= P[0][0]) v = P[0][1]; else for (let i = 1; i < P.length; i++) if (d <= P[i][0]) { const [a0, b0] = P[i - 1], [a1, b1] = P[i]; v = b0 + (b1 - b0) * (d - a0) / (a1 - a0); break; } v = Math.round(v * 10) / 10; return { postChip: v, postHit: Math.max(CFG.postFull || 3.5, v) }; };
  /* 暫停再繼續的錄影（一段裡換了人，cfg.cuts＝每一段開始的秒數，camera.js 的 cuts）：每一段各自找，站姿、起桿、收桿都不會跨到前一個人（2026-12-25）。
     「整段有沒有全揮桿」（決定要不要找送桿式、橫推的小切）還是看整支影片：任何一段有，其他段也照有的算 */
  const detect = (samples, dur, cfg) => {
    const cs = ((cfg && cfg.cuts) || []).map(c => (c && c.t != null ? c.t : +c)).filter(t => t > 0.5 && (!dur || t < dur - 0.5)).sort((a, b) => a - b); if (!cs.length) return detect1(samples, dur, cfg);
    const B = [0].concat(cs, [dur || 1e9]), one = (k, x) => detect1(samples.filter(s => s && s.t >= B[k] && s.t < B[k + 1]), dur && Math.min(dur, B[k + 1]), Object.assign({}, cfg, { segT0: B[k], durAll: dur }, x)), R = B.slice(1).map((_, k) => one(k)), full = r => r.swings.some(o => !o.chip && !o.weak && !(dur && o.keys.hit > dur - (CFG.edgeFull || 3)));
    if (R.some(full)) R.forEach((r, k) => { if (!full(r) && r.swings.some(o => o.chip)) R[k] = one(k, { anyFull: true }); });
    const swings = []; R.forEach((r, k) => r.swings.forEach(S => { S.seg = k; S.t0 = Math.max(S.t0, B[k]); S.t1 = Math.min(S.t1, B[k + 1]); swings.push(S); })); return { swings, rejected: [].concat(...R.map(r => r.rejected)), grid: grid(samples, Object.assign({}, CFG, cfg).hz, CFG.gapMax) }; };
  const detect1 = (samples, dur, cfg) => {
    const C = Object.assign({}, CFG, cfg || {}), G = grid(samples, C.hz, C.gapMax), { h, v, n } = G, T = i => G.t0 + i / C.hz, out = [], rejected = [];
    if (n < C.hz) return { swings: out, rejected, grid: G };
    const segT0 = C.segT0 || 0, durA = C.durAll || dur, hasFull = () => C.anyFull || out.some(o => !o.chip && !o.weak && !(durA && o.keys.hit > durA - (C.edgeFull || 3)));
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
      let dip = C.dip; { const w = []; for (let i = Math.max(0, A[0] - Math.round(2 * C.hz)); i < A[0]; i++) if (h[i] === h[i]) w.push(h[i]); w.sort((p, q) => p - q); const base = w.length >= 5 ? w[Math.floor(w.length * 0.2)] : NaN; const big = h[pb] - base >= C.riseFin; if ((soft || h[pa] < C.top) && !(h[pa] - base >= (big ? C.riseLow : C.riseSoft))) return false; if (big) dip = C.dipLow; }
      let lo = A[1] + 1, gapNaN = false; for (let i = A[1] + 1; i < B[0]; i++) { if (h[i] !== h[i]) gapNaN = true; else if (h[lo] !== h[lo] || h[i] < h[lo]) lo = i; }
      if (B[0] - A[1] <= 1) lo = A[1] + 1 < B[0] ? A[1] + 1 : -1;
      const hitI = lo >= 0 && h[lo] === h[lo] ? lo : (A[1] + B[0]) / 2, low = lo >= 0 && h[lo] === h[lo] ? h[lo] : NaN;
      const why = x => rejected.push({ t: T(pa), why: x });
      if (!(gapNaN || low !== low || Math.min(h[pa], h[pb]) - low >= dip)) { why("沒有揮下來"); return false; }
      if ((hitI - pa) / C.hz > C.downMax) { why("下桿太慢"); return false; }
      /* 收桿：擊球後第一次到達收桿高度（接近後一段的最高點） */
      let fi = pb; for (let i = B[0]; i <= pb; i++) if (h[i] >= h[pb] - 0.08 || (i > B[0] && v[i] === v[i] && v[i] < C.stillV * 1.25)) { fi = i; break; }
      if ((fi - hitI) / C.hz > C.thruMax) { why("沒有收桿"); return false; }
      /* 3. 頂點之前要有站好不動的站姿；起桿＝站姿結束的那一刻 */
      const back = Math.max(0, A[0] - Math.round(C.backMax * C.hz)), need = Math.max(2, Math.round(C.stillMin * C.hz));
      let take = -1, cnt = 0;
      for (let i = A[0] - 1; i >= back; i--) { const still = h[i] === h[i] && h[i] <= C.low && v[i] === v[i] && v[i] < C.stillV && !(G.bv[i] > C.stillB); if (still) { cnt++; if (cnt >= need) { take = i + cnt - 1; break; } } else cnt = 0; }
      let loose = false, weak = false;
      /* 剛按下錄影（或暫停後繼續）就打：站姿錄不到或太短（2026-12-25 12:38：1.7 秒就打到球，漏了一桿）。這一段開始後 startGap 秒內就舉高的先收，標 weak，要看到球走掉、或聽到擊球聲才算（hitchk.js） */
      if (take < 0 && !C.relax && T(A[0]) - segT0 <= C.startGap) { loose = weak = true; take = A[0]; while (take > back && h[take - 1] === h[take - 1] && h[take - 1] < h[take]) take--; }
      if (take < 0) { if (!C.relax) { why("沒有站姿"); return false; }
        /* 寬鬆模式（已經剪好的短片，開頭就在揮了）：起桿＝雙手開始往上的地方，沒有就從影片開頭算 */
        loose = true; take = A[0]; while (take > back && h[take - 1] === h[take - 1] && h[take - 1] < h[take]) take--; }
      /* 人朝手機走過來、走出畫面：下桿到擊球的軀幹長度和站姿（起桿前半秒）比。假的全揮桿不只多一桿，還會讓整段只看全揮桿、把真的切球關掉（2026-12-22 室內 5 桿只剩 1 桿、2026-12-17 室內 6 桿只剩 1 桿） */
      if (C.walkTor && !loose) { const mt = (a, b) => { const w = []; for (let i = Math.max(0, Math.round(a)); i <= Math.min(n - 1, Math.round(b)); i++) if (G.tr[i] > 0) w.push(G.tr[i]); w.sort((p, q) => p - q); return w.length >= 3 ? w[w.length >> 1] : NaN; }, r = mt(hitI - 0.5 * C.hz, hitI + 0.35 * C.hz) / mt(take - 0.5 * C.hz, take); if (r > C.walkTor || r < (C.goneTor || 0)) { why("人走過來、走開（軀幹 " + r.toFixed(2) + " 倍）"); return false; } }
      /* 手離開站姿的位置才算起桿（站好之後常有一小段很慢的啟動） */
      while (take + 1 < A[0] && h[take + 1] === h[take + 1] && h[take + 1] <= C.low && v[take + 1] < C.stillV * 1.5) take++;
      /* 站姿往前延伸：容許小小的晃桿，最多留 preMax 秒 */
      let a0 = take, miss = 0; const lim = Math.max(0, take - Math.round(C.preMax * C.hz));
      for (let i = take - 1; i >= lim; i--) { const ok = h[i] === h[i] && h[i] <= C.low && v[i] < C.stillV * 1.6; if (ok) { a0 = i; miss = 0; } else if (++miss > C.hz * 0.5) break; }
      /* 上一桿「動作」結束的地方（收桿後 post 秒），不是片段的結尾：片段擊球後留 5 秒，連著打的時候下一桿會落在裡面，最後再把上一段剪到下一段開頭 */ let prevEnd = 0; out.forEach(o => { const e = Math.min(o.t1, Math.max(o.keys.fin + C.post, o.keys.hit + (C.postChip || 1.8))); if (o.keys.hit < T(pa) && e > prevEnd) prevEnd = e; }); if (out.some(o => T(pa) >= o.keys.take - 0.01 && T(pa) <= o.keys.fin + 0.01)) return false;
      const tTake = T(take), tTop = T(pa), tHit = T(hitI), tFin = T(fi);
      /* 片段以擊球為準往前、往後各取固定的長度（擊球是抓得最準的時間點，每一桿長度也一樣）；上桿特別慢或收桿特別晚才往外多留 */
      let t0 = Math.min(tHit - C.preHit, tTake - C.pre); t0 = Math.max(0, prevEnd, t0);
      if (tTop - tTake < (soft ? 0.12 : 0.25) && !loose) { why("上桿太短"); return false; }
      if (tTake < prevEnd - 0.01) { why("和上一桿重疊"); return false; }
      let t1 = Math.max(tHit + C.postHit, tFin + C.post); if (dur) t1 = Math.min(t1, dur);
      usedA.add(A[0]); usedB.add(B[0]); out.push({ t0, t1, lim: Math.max(0, prevEnd), loose, weak, soft: !!soft, keys: { addr: Math.max(t0, tTake - 0.3), take: Math.min(tTake, tTop), top: tTop, hit: tHit, fin: tFin } });
      return true; };
    for (let r = 0; r + 1 < runs.length; r++) if (pair(runs[r], runs[r + 1], false)) r++;
    /* 2b. 短桿（劈起桿）上桿又快又短，頂點常常到不了「雙手舉高」的門檻，上面那一輪配不到。補一輪：從每一個還沒用到的收桿往回找——收桿前最低的那一點是擊球，再往前 downMax 秒裡最高的那一點當頂點，只要比站姿高出 riseSoft 就算 */
    runs.forEach(B => { if (usedB.has(B[0]) || usedA.has(B[0])) return; let lo = -1; for (let i = B[0] - 1; i >= Math.max(0, B[0] - C.hz); i--) { if (h[i] !== h[i]) continue; if (lo < 0 || h[i] < h[lo]) lo = i; else if (h[i] - h[lo] >= C.dipLow) break; } if (lo < 1) return; let pa = -1; for (let i = Math.max(0, lo - Math.round(C.downMax * C.hz)); i < lo; i++) if (h[i] === h[i] && (pa < 0 || h[i] > h[pa])) pa = i; if (pa < 0 || h[pa] >= C.fin) return; pair([pa, pa], B, true); });
    /* 2c. 切球、小劈起桿（2026-12-08，issue #81）：雙手只上到腰或胸口，整個過程都到不了「雙手舉高」的門檻，上面兩輪一段都看不到。
       不看絕對高度，只看形狀：站好不動 → 手比站姿高出 riseChip（上桿）→ downChip 秒內掉回站姿附近（擊球）→ thruChip 秒內又升高 riseChip（送桿）。
       試揮和真的打姿勢分不出來，之後由 hitchk.js 看球有沒有被打走（沒有就不收） */
    if (C.chip !== false) { const hzr = C.hz, W2 = Math.round(2 * hzr), dn = Math.max(2, Math.round(C.downChip * hzr)), th = Math.max(2, Math.round(C.thruChip * hzr)), need = Math.max(2, Math.round(C.stillMin * hzr)), cw = (i, x) => rejected.push({ t: T(i), why: x }), inOld = ti => out.some(o => !o.weak && ti >= o.keys.take - 0.3 && ti <= o.keys.fin + 0.3);
      for (let pa = 2; pa < n - 3; pa++) { if (!(h[pa] === h[pa]) || !(h[pa] >= h[pa - 1] && h[pa] >= h[pa + 1]) || h[pa] >= C.top) continue;
        const w = []; for (let i = Math.max(0, pa - W2); i < pa; i++) if (h[i] === h[i]) w.push(h[i]); if (w.length < 5) continue; w.sort((p, q) => p - q); const base = w[Math.floor(w.length * 0.2)]; if (!(h[pa] - base >= (C.riseBack != null ? C.riseBack : C.riseChip))) continue;
        let hi = -1; for (let i = pa + 1; i <= Math.min(n - 1, pa + dn); i++) { if (h[i] !== h[i]) continue; if (hi >= 0 && h[pa] - h[hi] >= C.dipChip && h[i] > h[hi] + 0.12) break; if (h[i] > h[pa] + 0.02) { hi = -2; break; } if (hi < 0 || h[i] < h[hi]) hi = i; } if (hi < 0 || !(h[pa] - h[hi] >= Math.max(C.dipChip, (C.dipFrac || 0.45) * (h[pa] - base)))) { cw(pa, "切：沒有掉回去 " + hi); continue; }
        /* 送桿：手往上抬，或（從後面拍的短切）手往目標橫著離開站姿時的位置（使用者 2026-12-14 11:07 家裡短切漏一桿：送桿時手橫著走 0.3–0.4 個軀幹長、高度沒上來）。thruX＝橫向要乘多少才和往上一樣算，0＝只看往上。只在這段影片沒有全揮桿時用（和送桿式一樣：全揮桿的影片裡，走位、對準時手橫著移動的形狀一樣，測試集多切 12 桿） */ const GX = G.x, xw = []; for (let i = Math.max(0, pa - W2); i < pa; i++) if (GX[i] === GX[i]) xw.push(GX[i]); xw.sort((p, q) => p - q); const xb = xw.length ? xw[xw.length >> 1] : NaN, xOk = C.thruX && !hasFull(); /* 先照原本只看往上；往上不成立（沒有送桿、送桿沒停住）才改看橫向，原本找得到的揮桿時間不變 */ let useX = false; const dm = i => useX ? (GX[i] === GX[i] ? C.thruX * Math.abs(GX[i] - xb) : -9) : h[i] - h[hi], pickB = () => { let p = -1; for (let i = hi + 1; i <= Math.min(n - 1, hi + th); i++) if (h[i] === h[i] && (p < 0 || dm(i) > dm(p))) p = i; return p; }, holdOk = p => { const q = Math.min(n - 1, p + Math.round(C.holdChip * hzr)); return h[q] === h[q] && dm(q) >= 0.5 * dm(p); }; let pb = pickB(); if ((pb < 0 || !(dm(pb) >= C.riseChip) || !holdOk(pb)) && xOk && xb === xb) { useX = true; const p2 = pickB(); if (p2 >= 0 && dm(p2) >= C.riseChip) pb = p2; else useX = false; } if (pb < 0 || !(dm(pb) >= C.riseChip)) { cw(pa, "切：沒有送桿"); continue; } /* 彎腰放球、站起來走開也是「手下去再上來」（測試集 2026-12-12：放寬切球的門檻後，夜間練習場放球的動作被當成切球）：揮桿的時候肩臀中點幾乎不動，放球、走路會整個移開 */ { let lo = 1e9, hb = -1e9, tr = 0, nt = 0; for (let i = Math.max(0, pa - Math.round(0.5 * hzr)); i <= pb; i++) { const b = G.b[i]; if (b === b) { lo = Math.min(lo, b); hb = Math.max(hb, b); } if (G.tr[i] > 0) { tr += G.tr[i]; nt++; } } if (nt && hb - lo > (C.bodyChip || 0.5) * tr / nt) { cw(pa, "切：身體在移動（放球、走路）"); continue; } }
        /* 晃桿也是小小地上去、下來、再上去，但是馬上又掉回來；真的打出去送桿會停一下 */
        if (!holdOk(pb)) { cw(pa, "切：送桿沒有停住（晃桿）"); continue; } let fi = pb; for (let i = hi + 1; i <= pb; i++) if (dm(i) >= dm(pb) - 0.08) { fi = i; break; }
        let take = -1, cnt = 0; const back = Math.max(0, pa - Math.round(C.backMax * hzr)); for (let i = pa - 1; i >= back; i--) { const still = h[i] === h[i] && Math.abs(h[i] - base) <= 0.12 && v[i] === v[i] && v[i] < C.stillV && !(G.bv[i] > C.stillB); if (still) { cnt++; if (cnt >= need) { take = i + cnt - 1; break; } } else cnt = 0; } if (take < 0) { cw(pa, "切：沒有站姿"); continue; }
        let top = pa; for (let i = take; i < hi; i++) if (h[i] > h[top]) top = i; if (top !== pa) { cw(pa, "切：不是最高點"); continue; }
        while (take + 1 < pa && h[take + 1] === h[take + 1] && Math.abs(h[take + 1] - base) <= 0.1 && v[take + 1] < C.stillV * 1.5) take++;
        const tTake = T(take), tTop = T(pa), tHit = T(hi), tFin = T(fi); if (tTop - tTake < 0.12 || inOld(tTop) || inOld(tHit)) { cw(pa, "切：太短或重疊"); continue; }
        let prevEnd = 0; out.forEach(o => { if (o.keys.hit < tTop && o.t1 > prevEnd) prevEnd = o.t1; }); if (tTake < prevEnd - 0.01 && out.some(o => o.keys.hit < tTop && o.keys.fin + 0.3 > tTake)) continue;
        let t0 = Math.max(0, Math.min(tHit - C.preHit, tTake - C.pre)), t1 = Math.max(tHit + (C.postChip || C.postHit), tFin + C.post); if (dur) t1 = Math.min(t1, dur);
        out.push({ t0, t1, lim: 0, loose: false, soft: true, chip: true, big: !useX && h[pa] - base >= C.riseBig && h[pb] - base >= C.riseFin, keys: { addr: Math.max(t0, tTake - 0.3), take: Math.min(tTake, tTop), top: tTop, hit: tHit, fin: tFin } }); pa = fi; } }
    /* 2d. 推桿式的短切（使用者 2026-12-13 12:40：室內切了五六球、練習場短切揮了很多次，都抓不到）：上桿幾乎沒有抬手（比站姿高不到 riseChip），
       擊球就在站姿的高度，看得到的只有送桿——站好不動 → 雙手往上 riseThru → 在上面停住 holdThru 秒 → 再放回來。
       沒停住的（晃桿）、身體在走的（放球、走路）不收；和上面已經找到的重疊也不收 */
    /* 只在這段影片沒有找到任何全揮桿時用（測試集：全揮桿的影片裡，擊球前的試揮上桿、對準時抬桿、走進打擊位，形狀都一樣，加進來多了 20 幾桿假的；姿勢分不出來，球有沒有被打走要看畫面，還沒做） */
    if (C.chip !== false && C.thru !== false && !hasFull()) { const hzr = C.hz, W2 = Math.round(2 * hzr), need = Math.max(2, Math.round((C.stillThru || C.stillMin) * hzr)), upN = Math.max(2, Math.round((C.upThru || 0.6) * hzr)), hold = Math.max(2, Math.round((C.holdThru || 0.25) * hzr)), cw = (i, x) => rejected.push({ t: T(i), why: x }), inOld = ti => out.some(o => !o.weak && ti >= o.keys.take - 0.3 && ti <= o.keys.fin + 0.3), rise = C.riseThru || 0.22;
      for (let k = 2; k < n - 3; k++) { if (!(h[k] === h[k])) continue;
        const w = []; for (let i = Math.max(0, k - W2); i < k; i++) if (h[i] === h[i]) w.push(h[i]); if (w.length < 5) continue; w.sort((p, q) => p - q); const base = w[Math.floor(w.length * 0.2)];
        if (!(Math.abs(h[k] - base) <= (C.thruK || 0.1) && h[k + 1] === h[k + 1] && h[k + 1] > h[k])) continue;
        let pk = -1; for (let i = k + 1; i <= Math.min(n - 1, k + upN); i++) if (h[i] === h[i] && (pk < 0 || h[i] > h[pk])) pk = i; if (pk < 0 || !(h[pk] - base >= rise)) continue; for (let i = pk + 1; i <= Math.min(n - 1, pk + upN); i++) { if (!(h[i] === h[i])) continue; if (h[i] < h[pk] - 0.03) break; if (h[i] > h[pk]) pk = i; } if (h[pk] >= (C.thruTop || C.top)) continue;
        let a0 = pk, a1 = pk; const lvl = h[pk] - (C.thruLvl || 0.15) * (h[pk] - base); while (a0 - 1 > k && h[a0 - 1] === h[a0 - 1] && h[a0 - 1] >= lvl) a0--; while (a1 + 1 < n && (!(h[a1 + 1] === h[a1 + 1]) || h[a1 + 1] >= lvl)) a1++; if (a1 - a0 + 1 < hold) { cw(pk, "送桿式：沒有停住"); continue; }
        let back = -1; for (let i = a1 + 1; i <= Math.min(n - 1, a1 + Math.round(2 * hzr)); i++) if (h[i] === h[i] && h[i] - base <= (C.thruBack || 0.35) * (h[pk] - base)) { back = i; break; } if (back < 0) { cw(pk, "送桿式：沒有放回來"); continue; }
        let take = -1, cnt = 0; for (let i = k; i >= Math.max(0, k - Math.round(C.backMax * hzr)); i--) { const still = h[i] === h[i] && Math.abs(h[i] - base) <= 0.12 && v[i] === v[i] && v[i] < C.stillV && !(G.bv[i] > C.stillB); if (still) { cnt++; if (cnt >= need) { take = i + cnt - 1; break; } } else cnt = 0; } if (take < 0 || take < k - Math.round(1.0 * hzr)) { cw(pk, "送桿式：沒有站姿"); continue; } /* 站好要緊接在送桿前面；晃桿一下接一下，中間沒有站好 */
        { let lo = 1e9, hb = -1e9, tr = 0, nt = 0; for (let i = Math.max(0, k - Math.round(0.5 * hzr)); i <= back; i++) { const b = G.b[i]; if (b === b) { lo = Math.min(lo, b); hb = Math.max(hb, b); } if (G.tr[i] > 0) { tr += G.tr[i]; nt++; } } if (nt && hb - lo > (C.bodyChip || 0.5) * tr / nt) { cw(pk, "送桿式：身體在移動"); continue; } }
        let kk = k; for (let i = k + 1; i < a0; i++) if (h[i] === h[i] && h[i] - base <= 0.1) kk = i; /* 擊球＝開始往上送桿前，最後一次在站姿高度 */
        /* 放回來之後 0.8 秒內又往上（而且剛剛那一段停不到 0.5 秒）：剛剛那一段其實是上桿，擊球是放回來那一下，送桿是後面那一段；停很久的是送桿，之後的小動作不管 */
        let tHit = T(kk), tFin = T(a0), nx = -1; if ((a1 - a0) / hzr < 0.5) { let m = back; for (let i = back + 1; i <= Math.min(n - 1, back + Math.round(0.8 * hzr)); i++) { if (!(h[i] === h[i])) continue; if (h[i] < h[m]) m = i; if (h[i] - h[m] >= 0.6 * rise && (nx < 0 || h[i] > h[nx])) nx = i; } }
        if (nx >= 0) { let lo = back; for (let i = back; i < nx; i++) if (h[i] === h[i] && h[i] < h[lo]) lo = i; tHit = T(lo); tFin = T(nx); }
        const tTake = Math.max(T(take), tHit - 0.8); if (inOld(tHit) || inOld(tFin) || inOld(T(k)) || inOld(T(pk))) { k = Math.max(back, nx); continue; }
        let t0 = Math.max(0, tHit - C.preHit), t1 = Math.max(tHit + (C.postChip || C.postHit), tFin + C.post); if (dur) t1 = Math.min(t1, dur);
        out.push({ t0, t1, lim: 0, loose: false, soft: true, chip: true, thru: true, keys: { addr: Math.max(t0, tTake - 0.3), take: tTake, top: tHit, hit: tHit, fin: tFin } }); k = Math.max(back, nx); } }
    /* 2e. 橫推的小切（使用者 2026-12-14 13:51、14:05：家裡 13:48 那段 6 球幾乎都沒抓到）：上桿手幾乎沒抬（比站姿高 0.1–0.2）、送桿是雙手往目標橫著推出去（相對臀部 0.25–0.45 個軀幹長）、停一下、再收回來。
       高度都沒過門檻，上面 2c、2d 都看不到；改看橫向：站好不動 → 雙手橫向離開站姿的位置 pushX 以上 → 停住 holdPush 秒（離最遠 15% 以內） → 2 秒內收回來（不到最遠的 35%）。
       和 2d 一樣只在沒有全揮桿的影片裡用；試揮的小動作（橫向不到 0.2）不收 */
    if (C.chip !== false && C.push !== false && !hasFull()) { const hzr = C.hz, W2 = Math.round(2 * hzr), X = G.x, need = Math.max(2, Math.round((C.stillThru || C.stillMin) * hzr)), upN = Math.max(2, Math.round(1.0 * hzr)), hold = Math.max(2, Math.round((C.holdPush || 0.2) * hzr)), cw = (i, x) => rejected.push({ t: T(i), why: x }), inOld = ti => out.some(o => !o.weak && ti >= o.keys.take - 0.3 && ti <= o.keys.fin + 0.3) || out.some(o => !o.push && ti > o.keys.hit && ti < o.keys.hit + (C.pushGap || 4.5)), px = C.pushX || 0.22; /* 打完一桿之後幾秒，手收桿、拿球、走回來也會橫著動（測試集：打完 1.6–3 秒多切了 9 桿），所以已經找到的一桿之後 pushGap 秒內不收 */
      for (let k = 2; k < n - 3; k++) { if (!(h[k] === h[k]) || !(X[k] === X[k])) continue;
        const wh = [], wx = []; for (let i = Math.max(0, k - W2); i < k; i++) if (h[i] === h[i] && X[i] === X[i]) { wh.push(h[i]); wx.push(X[i]); } if (wx.length < 5) continue; wh.sort((p, q) => p - q); wx.sort((p, q) => p - q); const base = wh[wh.length >> 1], xb = wx[wx.length >> 1], dx = i => Math.abs(X[i] - xb);
        if (!(dx(k) <= 0.1 && Math.abs(h[k] - base) <= 0.12 && X[k + 1] === X[k + 1] && dx(k + 1) > dx(k))) continue;
        let pk = -1; for (let i = k + 1; i <= Math.min(n - 1, k + upN); i++) if (X[i] === X[i] && (pk < 0 || dx(i) > dx(pk))) pk = i; if (pk < 0 || !(dx(pk) >= px)) continue; if (h[pk] - base >= C.riseChip + 0.2) continue;
        let a0 = pk, a1 = pk; const lvl = 0.85 * dx(pk); while (a0 - 1 > k && X[a0 - 1] === X[a0 - 1] && dx(a0 - 1) >= lvl) a0--; while (a1 + 1 < n && (!(X[a1 + 1] === X[a1 + 1]) || dx(a1 + 1) >= lvl)) a1++; if (a1 - a0 + 1 < hold) { cw(pk, "橫推：沒有停住"); continue; }
        let back = -1; for (let i = a1 + 1; i <= Math.min(n - 1, a1 + Math.round(2 * hzr)); i++) if (X[i] === X[i] && dx(i) <= 0.35 * dx(pk)) { back = i; break; } if (back < 0) { cw(pk, "橫推：沒有收回來"); continue; }
        let take = -1, cnt = 0; for (let i = k; i >= Math.max(0, k - Math.round(C.backMax * hzr)); i--) { const still = h[i] === h[i] && Math.abs(h[i] - base) <= 0.12 && dx(i) <= 0.08 && v[i] === v[i] && v[i] < C.stillV && !(G.bv[i] > C.stillB); if (still) { cnt++; if (cnt >= need) { take = i + cnt - 1; break; } } else cnt = 0; } if (take < 0 || take < k - Math.round(1.0 * hzr)) { cw(pk, "橫推：沒有站姿"); continue; }
        { let lo = 1e9, hb = -1e9, tr = 0, nt = 0; for (let i = Math.max(0, k - Math.round(0.5 * hzr)); i <= back; i++) { const b = G.b[i]; if (b === b) { lo = Math.min(lo, b); hb = Math.max(hb, b); } if (G.tr[i] > 0) { tr += G.tr[i]; nt++; } } if (nt && hb - lo > (C.bodyChip || 0.5) * tr / nt) { cw(pk, "橫推：身體在移動"); continue; } }
        let kk = k; for (let i = k + 1; i < a0; i++) if (X[i] === X[i] && dx(i) <= 0.08) kk = i; const tHit = T(kk), tFin = T(a0), tTake = Math.max(T(take), tHit - 0.8);
        if (inOld(tHit) || inOld(tFin)) { k = back; continue; }
        let t0 = Math.max(0, tHit - C.preHit), t1 = Math.max(tHit + (C.postChip || C.postHit), tFin + C.post); if (dur) t1 = Math.min(t1, dur);
        out.push({ t0, t1, lim: 0, loose: false, soft: true, chip: true, push: true, keys: { addr: Math.max(t0, tTake - 0.3), take: tTake, top: tHit, hit: tHit, fin: tFin } }); k = back; } }
    /* 全揮桿的結尾跟著姿勢（#344）：收桿之後放下雙手、走開、轉身，最早的那一個＋pad 秒；至少 min 秒、最多原本的長度。切球照舊（postChip 本來就短） */
    const EP = C.endPose, SS = EP ? samples.filter(z => z && z.su != null).sort((a, b) => a.t - b.t) : []; if (EP && SS.length) out.forEach(o => { if (o.chip || !o.keys) return; const hit = o.keys.hit, Z = SS.filter(z => z.t > hit && z.t <= o.t1), ref = Z.filter(z => z.t >= hit + 0.6 && z.t <= hit + 1.0); if (Z.length < 4) return; let fin = null, ev = null, by = "";
      for (const z of Z) { const hu = z.h - z.su; if (fin == null && z.t > hit + 0.2 && hu > 0) fin = z.t; else if (fin != null && hu < -EP.drop) { ev = z.t; by = "放下"; break; } }
      if (ref.length) { const tor = ref.reduce((a, z) => a + z.tor, 0) / ref.length, A = ref.filter(z => z.ax != null), ax = A.length ? A.reduce((a, z) => a + z.ax, 0) / A.length : null, sg = Math.sign(ref.reduce((a, z) => a + z.fl, 0)); for (const z of Z) { if (ev != null && z.t >= ev) break; if (z.t > hit + 1.0 && ax != null && z.ax != null && Math.abs(z.ax - ax) > EP.walk * tor) { ev = z.t; by = "走開"; break; } if (z.t > hit + 0.8 && sg && Math.sign(z.fl) !== sg && Math.abs(z.fl) > EP.flip) { ev = z.t; by = "轉身"; break; } } }
      if (ev == null) return; const t1 = Math.min(o.t1, Math.max(ev + EP.pad, hit + EP.min)); if (t1 < o.t1 - 0.01) { o.t1End = o.t1; o.t1 = t1; o.endBy = by; } });
    out.sort((p, q) => p.t0 - q.t0);
    for (let i = 0; i + 1 < out.length; i++) if (out[i].t1 > out[i + 1].t0) out[i].t1 = Math.max(out[i].keys.fin + 0.2, out[i + 1].t0);
    /* 切球也一樣：最多延到擊球後 postChipMax 秒（2026-12-21） */ if (C.postChipMax) out.forEach(o => { if (!o.chip || !o.keys || o.t1End) return; const e = dur ? Math.min(dur, o.keys.hit + C.postChipMax) : o.keys.hit + C.postChipMax; if (e > o.t1 + 0.01) o.t1End = e; });
    if (C.postHitMax) out.forEach(o => { if (o.chip || !o.keys) return; const e = dur ? Math.min(dur, o.keys.hit + C.postHitMax) : o.keys.hit + C.postHitMax; if (e > Math.max(o.t1, o.t1End || 0) + 0.01) o.t1End = e; });
    /* 軌跡算出來之後最多延到哪裡（不超過下一桿的開頭） */ out.forEach((o, i) => { if (o.t1End) o.t1Max = Math.max(o.t1, Math.min(o.t1End, out[i + 1] ? out[i + 1].t0 : 1e9)); });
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
    /* 2026-12-11 23:07 起球放在畫面正中間，人照人形站在旁邊、比較小（木桿時人大約佔畫面高度三分之一），所以「太靠邊」「太小」的門檻放寬，不然照著引導站反而被提醒 */
    else if (xl < 0.06 || xr > 0.94) r.msg = "人太靠近畫面左右邊緣：照畫面上的人形站";
    else if (size < 0.2) r.msg = "人太小：手機可以再近一點";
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
