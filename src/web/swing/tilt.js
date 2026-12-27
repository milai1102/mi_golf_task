  /* ---- 相機傾角（使用者 2026-12-16：用人的身高和手機的傾角估相機的參數，傾角蠻重要的）。軌跡用它定地平線（traj_phys.js 的 TJ.horizon）。
     開相機那一次點按裡要動作感應器的權限（iOS 要 DeviceMotionEvent.requestPermission，一定要在點按裡叫；其他瀏覽器直接聽），
     聽 devicemotion 的 accelerationIncludingGravity（含重力的加速度，低通），錄影中每 0.2 秒記一筆當下的角度；開相機時寫進除錯紀錄的是最近 5 秒的中位數。
     定義（裝置座標：x 往螢幕右、y 往螢幕上、z 從螢幕朝使用者；後鏡頭的光軸＝−z）：
       pitch＝光軸和水平面的夾角，度。正＝鏡頭往上仰，負＝往下俯。
       roll ＝繞光軸轉了幾度。0＝畫面是正的；正＝從手機後面（使用者這一側）看，手機順時針歪。
     「上」是哪個方向：規格說靜止時這個向量指向上方（平放螢幕朝上 z＝+9.8），但有的瀏覽器正負號相反，不照機型寫死——
       畫面是正的，所以「螢幕的上方」（照 screen.orientation.angle：0＝+y、90＝+x、180＝−y、270＝−x）一定大致朝上；向量在這個方向的分量是正是負，就是這台的正負號（sg：seen＝這次看到的、kept＝之前看到記下來的、assumed＝沒看到，當成規格的）。
       螢幕方向鎖住又橫著拿的時候看不出來，所以原始的中位數（raw）和角度（ang）也一起存，離線可以重算。正負號 2026-12-17、數值 2026-12-25 用影片對過（同一段裡兩桿的差，感應器和影像差不到 10 個像素）。
     不合理就不給：重力大小離 9.8 超過 1.5、筆數不到 3、擊球那一秒手機轉了 6 度以上（一桿一桿看，不是整段）。拿不到權限、沒有感應器都只寫進除錯紀錄，不影響開相機和錄影。
     畫面上不加任何東西。 ---- */
  const TILT = (() => {
    let perm = "", listening = false, lp = null, lpT = 0, lastS = 0, buf = [], ser = [], clock = null, nEv = 0, logged = false;
    const med = L => { const v = L.slice().sort((a, b) => a - b); return v.length ? (v.length % 2 ? v[v.length >> 1] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2) : null; }, deg = r => r * 180 / Math.PI, cl = v => Math.max(-1, Math.min(1, v));
    const angNow = () => { try { const a = screen.orientation && typeof screen.orientation.angle === "number" ? screen.orientation.angle : typeof window.orientation === "number" ? window.orientation : 0; return ((Math.round(a / 90) * 90) % 360 + 360) % 360; } catch (e) { return 0; } };
    const kept = () => { try { const v = +localStorage.getItem("mi-swing-tiltsg"); return v === 1 || v === -1 ? v : 0; } catch (e) { return 0; } };
    /* 純計算：a＝含重力的加速度 [x, y, z]、ang＝螢幕轉了幾度、sg0＝之前記下來的正負號（0＝沒有） */
    const calc = (a, ang, sg0) => { const g = Math.hypot(a[0], a[1], a[2]); if (!(g > 8.3 && g < 11.3)) return null; const U = { 0: [0, 1, 0], 90: [1, 0, 0], 180: [0, -1, 0], 270: [-1, 0, 0] }[ang] || [0, 1, 0], R = { 0: [1, 0, 0], 90: [0, -1, 0], 180: [-1, 0, 0], 270: [0, 1, 0] }[ang] || [1, 0, 0];
      const du = (a[0] * U[0] + a[1] * U[1]) / g; let sg = 1, how = "assumed"; if (Math.abs(du) > 0.5) { sg = du > 0 ? 1 : -1; how = "seen"; } else if (sg0) { sg = sg0; how = "kept"; }
      const up = [sg * a[0] / g, sg * a[1] / g, sg * a[2] / g]; return { pitch: +deg(Math.asin(cl(-up[2]))).toFixed(1), roll: +deg(Math.atan2(-(up[0] * R[0] + up[1] * R[1]), up[0] * U[0] + up[1] * U[1])).toFixed(1), g: +g.toFixed(2), sg, how }; };
    const now = () => { if (buf.length < 3) return null; const a = [0, 1, 2].map(i => med(buf.map(q => q[i]))), ang = angNow(), c = calc(a, ang, kept()); if (!c) return null; if (c.how === "seen") { try { localStorage.setItem("mi-swing-tiltsg", String(c.sg)); } catch (e) {} } return Object.assign(c, { ang, raw: a.map(v => +v.toFixed(2)) }); };
    /* 低通照時間算（0.15 秒），事件來得快慢都一樣；ser 每 0.2 秒記一筆當下的角度 */
    const onEv = e => { try { const a = e && e.accelerationIncludingGravity; if (!a || a.x == null || a.y == null || a.z == null) return; nEv++; const t = performance.now(), k = lp ? 1 - Math.exp(-Math.min(1, Math.max(0.001, (t - lpT) / 1000)) / 0.15) : 1; lpT = t; lp = lp ? [lp[0] + (a.x - lp[0]) * k, lp[1] + (a.y - lp[1]) * k, lp[2] + (a.z - lp[2]) * k] : [a.x, a.y, a.z];
        if (t - lastS < 195) return; lastS = t; buf.push(lp.slice()); if (buf.length > 25) buf.shift();
        if (!logged && buf.length >= 5) { logged = true; const c = now(); dlog("相機傾角", c ? { perm, pitch: c.pitch, roll: c.roll, g: c.g, sg: c.how, ang: c.ang } : { perm, why: "數值不合理", raw: lp.map(v => +v.toFixed(2)) }); }
        if (clock) { const tc = clock(); if (tc != null && (!ser.length || tc > ser[ser.length - 1][0])) { const c = calc(lp, angNow(), kept()); if (c) ser.push([+tc.toFixed(2), c.pitch, c.roll]); } } } catch (er) {} };
    const listen = () => { if (listening) return; listening = true; try { window.addEventListener("devicemotion", onEv); } catch (e) { listening = false; } };
    /* 一定要在點按裡叫（iOS）。不重複問（使用者 2026-12-18：每次開相機都跳權限很煩）：
       先聽 0.3 秒，有收到感應器的資料就是已經給過了，不叫 requestPermission；沒收到才問，而且這一次開網頁（sessionStorage）最多問一次，被拒絕就記著不再問。走了哪一條寫進除錯紀錄「相機傾角」的 path */
    const SK = "mi-tilt-ask", ssGet = () => { try { return sessionStorage.getItem(SK) || ""; } catch (e) { return ""; } }, ssSet = v => { try { sessionStorage.setItem(SK, v); } catch (e) {} };
    /* only＝只聽、不問（從桿弟進來的，桿弟問過了） */ const ask = only => { try { if (SWING.CFG.tilt === false) { perm = "off"; return; } if (listening && nEv) return; const D = window.DeviceMotionEvent; if (!D) { perm = "none"; dlog("相機傾角", { perm, why: "沒有動作感應器" }); return; }
        if (typeof D.requestPermission !== "function") { perm = "auto"; listen(); setTimeout(() => { if (!nEv) dlog("相機傾角", { perm, path: "不用問", why: "沒有收到感應器的資料" }); }, 3000); return; }
        const was = ssGet(), n0 = nEv; listen(); setTimeout(() => { if (nEv > n0) { perm = "granted"; dlog("相機傾角", { perm, path: "已經有資料，不問" }); return; }
          if (was && was !== "asking") { perm = was; dlog("相機傾角", { perm, path: (only ? "在桿弟問過" : "這次已經問過") + (was === "granted" ? "" : "，不再問") }); return; }
          if (only) { perm = ""; dlog("相機傾角", { perm: was || "沒問過", path: "從桿弟進來，不在這裡問" }); return; }
          ssSet("asking"); D.requestPermission().then(r => { perm = String(r); ssSet(perm); dlog("相機傾角", { perm, path: "問了" }); if (r !== "granted") { listening = false; try { window.removeEventListener("devicemotion", onEv); } catch (e) {} } }, e => { perm = "err"; try { sessionStorage.removeItem(SK); } catch (er) {} dlog("相機傾角", { perm, path: "問了", why: String(e && e.message || e).slice(0, 60) }); }); }, 300); } catch (e) { perm = "err"; } };
    /* 一段錄影：begin(錄到第幾秒的時鐘) … end(每一次「繼續」的時間 [{t}])。回傳整段的結果（沒有就 null，原因寫進除錯紀錄）。
       ser＝每 0.2 秒一筆 [錄到第幾秒, 俯仰, 左右傾]，v 2＝當下的值（v542 以前是「前 5 秒的中位數」、每秒一筆，慢了兩秒半：手拿著拍時一桿會差到 65 個像素，2026-12-25）。
       segs＝每一段（暫停和繼續之間）各自的中位數和標準差；段和段之間手機放下來又舉起來，整段的標準差大是正常的，不能因為這樣就整段不要 */
    const begin = clk => { ser = []; clock = clk; };
    const stat = L => { const P = L.map(q => q[1]), mp = med(P), sd = Math.sqrt(P.reduce((a, v) => a + (v - mp) * (v - mp), 0) / P.length); return { pitch: +mp.toFixed(1), roll: +med(L.map(q => q[2])).toFixed(1), n: L.length, sd: +sd.toFixed(2) }; };
    const end = cuts => { clock = null; const S = ser; ser = []; if (!listening || S.length < 3) { if (perm && perm !== "off") dlog("相機傾角", { rec: false, perm, n: S.length, why: listening ? "筆數不夠" : "沒有在聽" }); return null; }
      const c = now(), T0 = [0].concat((cuts || []).map(q => q && q.t).filter(t => t > 0.1)), segs = T0.map((t, i) => { const L = S.filter(q => q[0] >= t && q[0] < (T0[i + 1] || 1e9)); return L.length ? Object.assign({ t: +t.toFixed(2) }, stat(L)) : null; }).filter(Boolean);
      /* 每一段都亂跳、或一秒不到一筆合理的：感應器給的不是重力 */ if (segs.every(q => q.sd > 12) || S.length < 0.6 * S[S.length - 1][0]) { dlog("相機傾角", { rec: false, n: S.length, segs: segs.map(q => [q.t, q.pitch, q.sd]), why: "數值不合理" }); return null; }
      const o = Object.assign({ v: 2 }, stat(S), { sg: c ? c.how : "", ang: c ? c.ang : angNow(), raw: c ? c.raw : null, segs, ser: S.length > 1500 ? S.filter((q, i) => i % Math.ceil(S.length / 1500) === 0) : S }); dlog("相機傾角", { rec: true, pitch: o.pitch, roll: o.roll, n: o.n, sd: o.sd, sg: o.sg, ang: o.ang, segs: segs.map(q => [q.t, q.pitch, q.roll, q.sd]) }); return o; };
    /* 某一桿擊球那一刻的 [俯仰, 左右傾, 大概差多少度]，沒有就 null。cuts＝每一次「繼續」的時間，不跨段拿。
       shots（剪好的檔，每一桿寫在檔案裡）→ ser 擊球前後 0.4 秒 → 舊的 ser（前 5 秒的中位數，所以拿擊球後 1.5–3.5 秒的）。那一秒手機轉了 6 度以上就不信 */
    const at = (T, t, cuts) => { if (!T || t == null) return null; const h = (T.shots || []).find(q => Math.abs(q[0] - t) < 0.6); if (h) return [h[1], h[2] || 0, h[3] != null ? h[3] : 1]; if (!T.ser || !T.ser.length) return null;
      const C = (cuts && cuts.length ? cuts : T.segs || []).map(q => q && q.t).filter(x => x > 0), a = Math.max(-1, ...C.filter(x => x <= t + 0.05)), b = Math.min(1e9, ...C.filter(x => x > t + 0.05)), pick = (x, y) => T.ser.filter(q => q[0] >= Math.max(a, t + x) && q[0] <= Math.min(b, t + y));
      let L = T.v === 2 ? pick(-0.4, 0.4) : pick(1.5, 3.5); if (!L.length) L = T.v === 2 ? pick(-1, 1) : pick(-0.5, 5); if (!L.length && T.v !== 2) L = pick(-2, 1); if (!L.length) return null; const P = L.map(q => q[1]); if (Math.max(...P) - Math.min(...P) > 6) return null;
      return [+med(P).toFixed(1), +med(L.map(q => q[2])).toFixed(1), T.v === 2 ? 0.5 : 1]; };
    /* 算軌跡用的那一個：這一桿的值；只有整段一個中位數的檔（v542 以前存出去的），就用整段的，差多少看整段的標準差 */
    const of = (T, t, cuts) => { if (!T) return null; const r = at(T, t, cuts); if (r) return r; return T.pitch != null && !(T.ser && T.v === 2) ? [T.pitch, T.roll || 0, Math.max(0.5, T.sd || 0)] : null; };
    /* 寫進檔案（MIsw）的：raw＝整段沒有剪，每 0.2 秒那一串也放進去（一分鐘約 5 KB）；剪好的時間對不上，只放每一桿的（shots[].tilt） */
    const meta = (T, raw) => (T ? Object.assign({ pitch: T.pitch, roll: T.roll, n: T.n, sd: T.sd, sg: T.sg, ang: T.ang, raw: T.raw }, T.v ? { v: T.v, segs: T.segs } : {}, raw && T.ser ? { ser: T.ser } : {}, raw && T.shots ? { at: T.shots } : {}) : null);
    /* 從檔案讀回來。secs＝這個檔現在多長：和存的時候差半秒以上就是在相簿剪過，時間對不上了，每一桿、每 0.2 秒的都不用（整段的留著） */
    const from = (I, secs) => { const T = I && I.tilt, d = ((I && I.segs) || []).reduce((a, q) => a + (q.d || 0), 0), same = !(secs > 0 && d > 0) || !!I.joined /* 好幾段合成的檔，segs 只有第一段的 */ || Math.abs(d - secs) < 0.5, sh = same ? ((T && T.at) || []).concat(((I && I.shots) || []).filter(s => s && s.tilt && s.hit != null).map(s => [s.hit].concat(s.tilt))) : []; if (!(T && T.pitch != null)) return sh.length ? { pitch: sh[0][1], roll: sh[0][2] || 0, sd: 3, shots: sh } : null; const o = Object.assign({}, T); delete o.at; if (sh.length) { o.shots = sh; /* 整段沒剪的舊檔：每一桿記的是慢兩秒半的值，掃描時從畫面補（img），補不了才用 */ if (I.raw && !(T.ser && T.v === 2) && sh.every(q => q.length < 4)) o.re = 1; } if (!same) { delete o.ser; delete o.segs; } return o; };
    /* 檔案裡只有整段一個中位數、而且手機真的在動（標準差 0.5 度以上；腳架都在 0.1 上下）：掃描揮桿的時候順便從畫面補回每一刻的仰角（tiltimg.js）。不需要就回 null */
    const img = T => { const X = SWING.tiltImg; if (!X || SWING.CFG.tiltImg === false || !T || T.pitch == null || (T.ser && T.v === 2) || (T.shots && !T.re) || !((T.sd || 0) > 0.5)) return null; const K = X.tracker(); let n = 0, ms = 0, off = false;
      return { want: t => !off && K.want(t), add: (t, c, g) => { if (c.width !== X.W || c.height !== X.H) { off = true; return; } const t0 = performance.now(); try { K.add(t, X.gray(g.getImageData(0, 0, X.W, X.H).data)); n++; } catch (e) { off = true; } ms += performance.now() - t0; },
        /* 掃完：補好的傾角，補不了就照原來的 */ end: zoom => { if (!n) return T; let r = null; try { r = X.solve(K.done(), T, zoom); } catch (e) { r = { why: String(e && e.message || e).slice(0, 60) }; } dlog("從畫面補仰角", { ok: !!r.tilt, why: r.why, n: r.n, all: r.all, refs: r.refs, sd: r.sd, sd0: T.sd, mix: r.mix, ms: Math.round(ms) }); if (r.tilt) { delete r.tilt.shots; delete r.tilt.re; } return r.tilt || T; } }; };
    return { ask, begin, end, now, at, of, meta, from, img, calc, perm: () => perm };
  })();
  ST.tilt = TILT;
