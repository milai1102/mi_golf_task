  /* ---- 相機測試（除錯模式裡的一顆鍵；使用者 2026-12-13 16:11–16:13：在每秒 60 格的條件下，錄影能調到多高的解析度？先測再決定）。
     每一顆後鏡頭（一般、能縮到 1 以下的廣角）各試 4K、1440p、1080p、720p 要每秒 60 格，記下相機實際給的尺寸、回報的格數、自己數一秒真的收到幾格；
     再拿每秒 55 格以上、最大的那一種，用 6／12／20／30 Mbps 各錄 3 秒，看實際錄出來多少（瀏覽器不一定照給的數字錄）。
     結果寫進除錯紀錄「相機測試」，畫面上只寫一行摘要；只記技術資訊。不管哪一步失敗都往下一步走，最後一定關掉相機 ---- */
  const camTest = async (btn, out) => {
    if (camTest.busy) return; camTest.busy = true; btn.disabled = true; const say = t => { out.textContent = t; };
    const R = { res: [], bps: [] }, pv = document.createElement("video"); pv.muted = true; pv.playsInline = true; pv.autoplay = true; pv.setAttribute("playsinline", ""); pv.className = "sw-ctpv"; pv.style.cssText = "position:fixed;left:0;top:0;width:2px;height:2px;opacity:.01;pointer-events:none"; document.body.appendChild(pv); let st = null;
    const off = () => { try { st && st.getTracks().forEach(t => t.stop()); } catch (e) {} st = null; pv.srcObject = null; };
    const count = async ms => { if (!pv.requestVideoFrameCallback) return 0; let n = 0, stop = false; const cb = () => { n++; if (!stop) pv.requestVideoFrameCallback(cb); }; pv.requestVideoFrameCallback(cb); const t0 = performance.now(); await new Promise(r => setTimeout(r, ms)); stop = true; return Math.round(n / ((performance.now() - t0) / 1000)); };
    const open = async (dev, z, w, hh) => { off(); try { st = await navigator.mediaDevices.getUserMedia({ audio: false, video: Object.assign({ width: { ideal: w }, height: { ideal: hh }, frameRate: { ideal: 60 } }, dev ? { deviceId: { exact: dev } } : { facingMode: { ideal: "environment" } }, z ? { zoom: { ideal: z } } : {}) }); pv.srcObject = st; try { await pv.play(); } catch (e) {} await new Promise(r => setTimeout(r, 500)); return ""; } catch (e) { off(); return String(e && (e.name || e.message) || e).slice(0, 40); } };
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { say("不能開相機"); return; }
      say("測試中…"); let lenses = [{ n: "1x", dev: null, z: 0 }];
      if (!(await open(null, 0, 1280, 720))) { try { const ds = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === "videoinput"); for (const d of ds) { let c = null; try { c = d.getCapabilities ? d.getCapabilities() : null; } catch (e) {} const face = (c && c.facingMode) || []; if (c && c.zoom && c.zoom.min < 0.95 && !(face.length && face.indexOf("environment") < 0 && face.indexOf("user") >= 0)) { const rank = /dual wide|雙廣角|双广角/i.test(d.label) ? 0 : /ultra|超廣角|超广角/i.test(d.label) ? 1 : 2; lenses.push({ n: Math.max(c.zoom.min, CAM.wide) + "x", dev: d.deviceId, z: Math.max(c.zoom.min, CAM.wide), rank }); } } lenses = [lenses[0]].concat(lenses.slice(1).sort((p, q) => p.rank - q.rank).slice(0, 1)); } catch (e) {} }
      const sizes = [[3840, 2160], [2560, 1440], [1920, 1080], [1280, 720]];
      for (const L of lenses) for (const [w, hh] of sizes) { say(`測試中 ${L.n} ${hh}p…`); const er = await open(L.dev, L.z, w, hh), tr = st && st.getVideoTracks()[0], s = (tr && tr.getSettings && tr.getSettings()) || {}; const r = { lens: L.n, ask: hh + "p" }; if (er) r.err = er; else { r.w = s.width || pv.videoWidth; r.h = s.height || pv.videoHeight; r.fps = Math.round(s.frameRate || 0); r.real = await count(1000); if (s.zoom) r.zoom = s.zoom; } R.res.push(r); }
      const ok = R.res.filter(r => !r.err && r.real >= 55).sort((p, q) => q.w * q.h - p.w * p.h || (p.lens === "1x") - (q.lens === "1x"))[0];
      const fb = ok || R.res.filter(r => !r.err && r.w).sort((p, q) => q.real - p.real || q.w * q.h - p.w * p.h)[0];
      const mime = window.MediaRecorder ? camTypes.find(t => MediaRecorder.isTypeSupported(t)) : null;
      if (fb && mime) { const L = lenses.find(l => l.n === fb.lens) || lenses[0], big = Math.max(fb.w, fb.h), sm = Math.min(fb.w, fb.h); R.bpsAt = fb.lens + " " + sm + "p"; await open(L.dev, L.z, big, sm);
        for (const mb of [6, 12, 20, 30]) { say(`測試中 ${mb} Mbps…`); const r = { ask: mb }; try { const ch = []; const rec = new MediaRecorder(st, { mimeType: mime, videoBitsPerSecond: mb * 1e6 }); rec.ondataavailable = e => { if (e.data && e.data.size) ch.push(e.data); }; const done = new Promise(res => { rec.onstop = res; }); const t0 = performance.now(); rec.start(1000); const fr = count(3000); await new Promise(res => setTimeout(res, 3000)); rec.stop(); await Promise.race([done, new Promise(res => setTimeout(res, 3000))]); const sec = (performance.now() - t0) / 1000, by = ch.reduce((a, c) => a + c.size, 0); r.got = +(by * 8 / sec / 1e6).toFixed(1); r.real = await fr; } catch (e) { r.err = String(e && (e.name || e.message) || e).slice(0, 40); } R.bps.push(r); } }
      R.best = ok ? `${ok.lens} ${ok.w}×${ok.h} 每秒${ok.real}格` : "沒有一種到每秒 55 格"; R.mime = mime || "";
      /* 紀錄要短（使用者 2026-12-13 16:47–16:49：整串 JSON 貼進對話被截斷）：一行寫完，也放在除錯紀錄最上面「相機測試」那一行 */ const sum = R.res.map(r => `${r.lens} ${r.ask}→` + (r.err ? "失敗" : `${Math.min(r.w, r.h)}p ${r.real}格`)).join("、") + (R.bps.length ? `｜位元率（${R.bpsAt}）` + R.bps.map(b => b.ask + "→" + (b.err ? "失敗" : b.got)).join("、") + " Mbps" : ""); ST.camTestSum = sum; dlog("相機測試", sum); ST.camTest = R;
      /* 畫面上不寫結果，只叫使用者去複製紀錄（使用者 2026-12-13 20:16） */ say("完成，請複製除錯紀錄");
    } catch (e) { dlog("相機測試", { err: String(e && (e.name || e.message) || e).slice(0, 80), R }); say("沒做完，請複製除錯紀錄"); }
    finally { off(); pv.remove(); camTest.busy = false; btn.disabled = false; }
  };
