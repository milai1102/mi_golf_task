  /* ---- 相機傾角（使用者 2026-12-16：用人的身高和手機的傾角估相機的參數，傾角蠻重要的）。這一版只記錄，不改任何算法。
     開相機那一次點按裡要動作感應器的權限（iOS 要 DeviceMotionEvent.requestPermission，一定要在點按裡叫；其他瀏覽器直接聽），
     聽 devicemotion 的 accelerationIncludingGravity（含重力的加速度，低通），每 0.2 秒留一筆、算最近 5 秒的中位數。
     定義（裝置座標：x 往螢幕右、y 往螢幕上、z 從螢幕朝使用者；後鏡頭的光軸＝−z）：
       pitch＝光軸和水平面的夾角，度。正＝鏡頭往上仰，負＝往下俯。
       roll ＝繞光軸轉了幾度。0＝畫面是正的；正＝從手機後面（使用者這一側）看，手機順時針歪。
     「上」是哪個方向：規格說靜止時這個向量指向上方（平放螢幕朝上 z＝+9.8），但有的瀏覽器正負號相反，不照機型寫死——
       畫面是正的，所以「螢幕的上方」（照 screen.orientation.angle：0＝+y、90＝+x、180＝−y、270＝−x）一定大致朝上；向量在這個方向的分量是正是負，就是這台的正負號（sg：seen＝這次看到的、kept＝之前看到記下來的、assumed＝沒看到，當成規格的）。
       螢幕方向鎖住又橫著拿的時候看不出來，所以原始的中位數（raw）和角度（ang）也一起存，離線可以重算。**實機的正負號還沒有和影片裡的地平線對過。**
     不合理就不給：重力大小離 9.8 超過 1.5、筆數不到 3、整段的 pitch 標準差超過 5°（手一直在動）。拿不到權限、沒有感應器都只寫進除錯紀錄，不影響開相機和錄影。
     畫面上不加任何東西。 ---- */
  const TILT = (() => {
    let perm = "", listening = false, lp = null, lastS = 0, buf = [], ser = [], clock = null, nEv = 0, logged = false;
    const med = L => { const v = L.slice().sort((a, b) => a - b); return v.length ? (v.length % 2 ? v[v.length >> 1] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2) : null; }, deg = r => r * 180 / Math.PI, cl = v => Math.max(-1, Math.min(1, v));
    const angNow = () => { try { const a = screen.orientation && typeof screen.orientation.angle === "number" ? screen.orientation.angle : typeof window.orientation === "number" ? window.orientation : 0; return ((Math.round(a / 90) * 90) % 360 + 360) % 360; } catch (e) { return 0; } };
    const kept = () => { try { const v = +localStorage.getItem("mi-swing-tiltsg"); return v === 1 || v === -1 ? v : 0; } catch (e) { return 0; } };
    /* 純計算：a＝含重力的加速度 [x, y, z]、ang＝螢幕轉了幾度、sg0＝之前記下來的正負號（0＝沒有） */
    const calc = (a, ang, sg0) => { const g = Math.hypot(a[0], a[1], a[2]); if (!(g > 8.3 && g < 11.3)) return null; const U = { 0: [0, 1, 0], 90: [1, 0, 0], 180: [0, -1, 0], 270: [-1, 0, 0] }[ang] || [0, 1, 0], R = { 0: [1, 0, 0], 90: [0, -1, 0], 180: [-1, 0, 0], 270: [0, 1, 0] }[ang] || [1, 0, 0];
      const du = (a[0] * U[0] + a[1] * U[1]) / g; let sg = 1, how = "assumed"; if (Math.abs(du) > 0.5) { sg = du > 0 ? 1 : -1; how = "seen"; } else if (sg0) { sg = sg0; how = "kept"; }
      const up = [sg * a[0] / g, sg * a[1] / g, sg * a[2] / g]; return { pitch: +deg(Math.asin(cl(-up[2]))).toFixed(1), roll: +deg(Math.atan2(-(up[0] * R[0] + up[1] * R[1]), up[0] * U[0] + up[1] * U[1])).toFixed(1), g: +g.toFixed(2), sg, how }; };
    const now = () => { if (buf.length < 3) return null; const a = [0, 1, 2].map(i => med(buf.map(q => q[i]))), ang = angNow(), c = calc(a, ang, kept()); if (!c) return null; if (c.how === "seen") { try { localStorage.setItem("mi-swing-tiltsg", String(c.sg)); } catch (e) {} } return Object.assign(c, { ang, raw: a.map(v => +v.toFixed(2)) }); };
    const onEv = e => { try { const a = e && e.accelerationIncludingGravity; if (!a || a.x == null || a.y == null || a.z == null) return; nEv++; lp = lp ? [lp[0] + (a.x - lp[0]) * 0.2, lp[1] + (a.y - lp[1]) * 0.2, lp[2] + (a.z - lp[2]) * 0.2] : [a.x, a.y, a.z];
        const t = performance.now(); if (t - lastS < 200) return; lastS = t; buf.push(lp.slice()); if (buf.length > 25) buf.shift();
        if (!logged && buf.length >= 5) { logged = true; const c = now(); dlog("相機傾角", c ? { perm, pitch: c.pitch, roll: c.roll, g: c.g, sg: c.how, ang: c.ang } : { perm, why: "數值不合理", raw: lp.map(v => +v.toFixed(2)) }); }
        if (clock) { const tc = clock(); if (tc != null && (!ser.length || tc - ser[ser.length - 1][0] >= 1)) { const c = now(); if (c) ser.push([+tc.toFixed(1), c.pitch, c.roll]); } } } catch (er) {} };
    const listen = () => { if (listening) return; listening = true; try { window.addEventListener("devicemotion", onEv); } catch (e) { listening = false; } };
    /* 一定要在點按裡叫（iOS）。不重複問（使用者 2026-12-18：每次開相機都跳權限很煩）：
       先聽 0.3 秒，有收到感應器的資料就是已經給過了，不叫 requestPermission；沒收到才問，而且這一次開網頁（sessionStorage）最多問一次，被拒絕就記著不再問。走了哪一條寫進除錯紀錄「相機傾角」的 path */
    const SK = "mi-tilt-ask", ssGet = () => { try { return sessionStorage.getItem(SK) || ""; } catch (e) { return ""; } }, ssSet = v => { try { sessionStorage.setItem(SK, v); } catch (e) {} };
    const ask = () => { try { if (SWING.CFG.tilt === false) { perm = "off"; return; } if (listening && nEv) return; const D = window.DeviceMotionEvent; if (!D) { perm = "none"; dlog("相機傾角", { perm, why: "沒有動作感應器" }); return; }
        if (typeof D.requestPermission !== "function") { perm = "auto"; listen(); setTimeout(() => { if (!nEv) dlog("相機傾角", { perm, path: "不用問", why: "沒有收到感應器的資料" }); }, 3000); return; }
        const was = ssGet(), n0 = nEv; listen(); setTimeout(() => { if (nEv > n0) { perm = "granted"; dlog("相機傾角", { perm, path: "已經有資料，不問" }); return; }
          if (was && was !== "asking") { perm = was; dlog("相機傾角", { perm, path: was === "granted" ? "這次已經問過" : "這次被拒絕過，不再問" }); return; }
          ssSet("asking"); D.requestPermission().then(r => { perm = String(r); ssSet(perm); dlog("相機傾角", { perm, path: "問了" }); if (r !== "granted") { listening = false; try { window.removeEventListener("devicemotion", onEv); } catch (e) {} } }, e => { perm = "err"; try { sessionStorage.removeItem(SK); } catch (er) {} dlog("相機傾角", { perm, path: "問了", why: String(e && e.message || e).slice(0, 60) }); }); }, 300); } catch (e) { perm = "err"; } };
    /* 一段錄影：begin(錄到第幾秒的時鐘) … end() 回傳整段的結果（沒有、不合理就 null，原因寫進除錯紀錄） */
    const begin = clk => { ser = []; clock = clk; const c = now(); if (c) ser.push([0, c.pitch, c.roll]); };
    const end = () => { clock = null; const S = ser; ser = []; if (!listening || S.length < 3) { if (perm && perm !== "off") dlog("相機傾角", { rec: false, perm, n: S.length, why: listening ? "筆數不夠" : "沒有在聽" }); return null; }
      const P = S.map(q => q[1]), mp = med(P), sd = Math.sqrt(P.reduce((a, v) => a + (v - mp) * (v - mp), 0) / P.length), c = now(); if (sd > 5) { dlog("相機傾角", { rec: false, n: S.length, sd: +sd.toFixed(1), why: "抖動太大" }); return null; }
      const o = { pitch: +mp.toFixed(1), roll: +med(S.map(q => q[2])).toFixed(1), n: S.length, sd: +sd.toFixed(2), sg: c ? c.how : "", ang: c ? c.ang : angNow(), raw: c ? c.raw : null, ser: S.length > 130 ? S.filter((q, i) => i % Math.ceil(S.length / 130) === 0) : S }; dlog("相機傾角", { rec: true, pitch: o.pitch, roll: o.roll, n: o.n, sd: o.sd, sg: o.sg, ang: o.ang }); return o; };
    /* 某一桿擊球前後的值（擊球前 2 秒到後 1 秒的中位數；沒有就 null） */
    const at = (T, t) => { if (!T || !T.ser || t == null) return null; const L = T.ser.filter(q => q[0] >= t - 2 && q[0] <= t + 1); return L.length ? [+med(L.map(q => q[1])).toFixed(1), +med(L.map(q => q[2])).toFixed(1)] : null; };
    return { ask, begin, end, now, at, calc, perm: () => perm };
  })();
  ST.tilt = TILT;
