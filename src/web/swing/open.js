  /* ---- 選了影片：分析後加進清單（可以再加第二段影片，拿來和第一段比較） ---- */
  const fileZoom = f => { const m = /_z(\d{2,3})(?=[._])/.exec((f && f.name) || ""); const z = m ? +m[1] / 100 : 1; return z > 0.3 && z < 1 ? z : 1; };
/* 點進去馬上看得到（使用者 2026-12-26：隨便錄一段沒有揮桿的，點進去卡在「找揮桿…」很久）：從影片庫開的（direct）一律先以「整段影片」進回看、可以播，找揮桿在背後做（下面的 seg），
     找到了清單才出現 1、2…：使用者還沒動過就跳到第 1 桿（軌跡照舊自己開），正在播、按過什麼就只補清單、不打斷；找不到就維持整段，不寫訊息。
     影片庫已經找好的（meta.det：LIB.finish 或上一次打開算完存的，同一版程式才用）不重找，直接到第 1 桿。
     V.finding＝還在找；ST.anP＝背後找揮桿的那一件，一次一件：換段、返回時上一件看 tok.x 停下來，下一件才開始（同一個姿勢模型不能兩段混著用） */
  const DETV = (((document.querySelector(".pmeta") || {}).textContent || "").match(/v\d+/) || ["v?"])[0], detVer = () => DETV, snapOf = o => { try { return structuredClone(o); } catch (e) { return null; } };
  /* 錄影中算好的姿勢一個人都沒有、沒算到的空檔也都很短：不用再補算，就是沒有揮桿 */ const nobody = L => !!(L && L.samples && L.samples.length >= 5 && !L.samples.some(Boolean) && (L.gaps || []).every(g => g[1] - g[0] < 3));
const open = async (file, direct) => { HUSH.level(1); if (!ST.libOpening) ST.libCur = null; if (!direct) ST.logMark = MILOG.mark();
    if (ST.camStop && !direct) { try { ST.camStop(); } catch (e) {} } if (!direct) ST.rawRec = null; ST.vids.forEach(v => { if (v.bg && !ST.cmpWith) v.bg.x = true; }); ST.tok.x = true; const tok = ST.tok = { x: false }; halt();
    /* 從主畫面選了新的影片（或錄了新的）：先把舊影片整個放掉再開始。手機同時開著好幾支影片，新的那一支可能解不出來、分析到一半出錯，
       結果畫面又回到舊影片（使用者 2026-12-08 20:25：先處理 3 秒那段，回主畫面選第二段，出來的還是原來那 3 秒）。放掉之後不管成功失敗，都不可能再看到舊的 */
    if (ST.replaceAll && !ST.cmpWith && ST.vids.length) { ST.vids.forEach(x => { try { x.el.pause(); x.el2 && x.el2.pause(); x.el.removeAttribute("src"); x.el.load(); if (x.el2) { x.el2.removeAttribute("src"); x.el2.load(); } URL.revokeObjectURL(x.url); } catch (e) {} x.abufP = null; x.file = null; }); ST.vids = []; ST.items = []; ST.trash = []; ST.sheet = null; ST.k = 0; ST.cmp = -1; ST.picking = false; ST.pickV = null; stage.replaceChildren(); panel.replaceChildren(); sheet.replaceChildren(); }
    root.querySelectorAll(".sw-empty,.sw-lib").forEach(e => e.remove()); stage.style.display = ""; panel.style.display = sheet.style.display = "none"; stage.classList.remove("cmp");
    file = await unfrag(file); if (tok.x) return; if (direct) ST.rawRec = file;
    const url = URL.createObjectURL(file), video = mkVideo(url); stage.replaceChildren(); const pane = h("div", "sw-pane", stage); pane.appendChild(video); video.className = "sw-fit";
    const fromHome = !!ST.replaceAll; let lock = null; const back = msg => { tok.x = true; ST.cmpWith = null; ST.replaceAll = false; URL.revokeObjectURL(url); try { lock && lock.release(); } catch (e) {} if (ST.items.length && !fromHome) { build(); if (msg) flash(msg, 9000); } else empty(msg); };
    dlog("開影片", { size: file.size, type: file.type, direct: !!direct, fromHome, cmp: !!ST.cmpWith, had: ST.vids.length }); try { await ready(video); if (!isFinite(video.duration)) await fixDur(video); } catch (e) { dlog("打不開", String(e && e.message || e)); return back("影片打不開。換一段試試"); } dlog("影片", { dur: +(+video.duration).toFixed(2), w: video.videoWidth, h: video.videoHeight, rec: direct && ST.camSecs ? +ST.camSecs.toFixed(2) : undefined });
    /* 相機錄的知道實際錄了幾秒：瀏覽器報的長度差太多（有的手機錄出來的檔案長度不對）就用實際的，掃描才不會跑過頭或一直停在 0% */
    if (direct && ST.camSecs > 0 && !(Math.abs(video.duration - ST.camSecs) <= Math.max(2, ST.camSecs * 0.25))) { video.__dur = ST.camSecs; dlog("影片長度不對", { dur: +(+video.duration).toFixed(2), rec: +ST.camSecs.toFixed(2) }); }
    const vDur = () => Math.min(video.duration, video.__dur || Infinity);
    /* 比較用的影片只收從這裡存出去的一桿（固定 4 秒）：超過 CMP_MAX 秒的不收、不分析（使用者 2026-12-08：長影片一定不是我們存的，先分析、存出一桿再來比） */
    if (ST.cmpWith && !(vDur() <= SWING.CFG.cmpMax + 0.05)) return back("這段太長。先存出一桿再來比");
    try { video.muted = true; await within(video.play(), 1500); await sleep(120); video.pause(); } catch (e) {}
    await seekTo(video, Math.min(0.2, (vDur() || 1) / 2)); await frameReady(video); if (tok.x) return;
    const seg = direct && ST.libCur != null && !ST.cmpWith ? ST.libCur : null, det = seg != null && ST.libDet && ST.liveRes ? ST.libDet : null, cam = { cuts: ST.camCuts || null, zoom: ST.camZoom || 1, aim: ST.camAim || null, tilt: ST.camTilt || null, live: ST.liveRes || null, fps: (ST.cam && (ST.cam.fpsReal || ST.cam.fps)) || 30 }; ST.libDet = null; if (direct) ST.liveRes = null;
    const V0 = seg != null ? { file, aim: cam.aim, cuts: cam.cuts, tilt: cam.tilt, zoom: cam.zoom, id: 0, tag: "A", name: file.name, url, el: video, el2: null, dur: vDur(), fd: 1 / cam.fps, asp: video.videoWidth / (video.videoHeight || 1), when: file.lastModified || null, samples: [], rejected: [], cnote: ST.pendNote || "", ctag: ST.pendTag || null, loc: ST.pendLoc || null, lib: seg, scanMs: 0 } : null;
    if (V0 && !det) { if (!(vDur() > 0.5) || !isFinite(vDur()) || !video.videoWidth) return back("讀不到畫面。換一段試試"); V0.finding = true; ST.replaceAll = false; ST.vids = [V0]; ST.items = [wholeIt(V0)]; ST.k = 0; ST.cmp = -1; ST.picking = false; ST.pickV = null; ST.allSeg = false; ST.pendNote = ""; ST.pendLoc = null; build(); dlog("先給看整段", { live: !!cam.live, gaps: cam.live ? cam.live.gaps.length : null }); segTouch(V0, tok);
      const prev = ST.anP; ST.anP = (async () => { if (prev) await Promise.race([prev, sleep(8000)]); if (!tok.x) await find(); })().catch(e => { console.error(e); dlog("背後找揮桿出錯", String(e && (e.stack || e.message) || e).slice(0, 200)); }).then(() => { segEnd(V0, tok); }); return; }
    const ans = direct ? "go" : await new Promise(res => { const ov = MSG.box(h("div", "sw-ov sw-cf", stage)); h("div", "sw-txt", ov, `影片長 ${fmt(vDur())}，要分析嗎？`); const ok = h("button", "sw-save", ov, "開始分析"), re = h("button", "sw-cxl", ov, "重選"), cx = h("button", "sw-cxl", ov, "取消"); ok.type = re.type = cx.type = "button";
      ok.addEventListener("click", () => res("go")); re.addEventListener("click", () => { res("re"); pick(); }); cx.addEventListener("click", () => res("no")); });
    stage.querySelectorAll(".sw-ov").forEach(e => e.remove()); if (tok.x) return; if (ans !== "go") return back();
    return find();
    async function find() { const bg = !!V0 && !det; let el2 = null; const elA = async () => { if (!bg) return video; if (!el2) { el2 = mkVideo(url); if (!bgHost.isConnected) document.body.appendChild(bgHost); bgHost.appendChild(el2); await within(ready(el2), 15000); if (video.__dur) el2.__dur = video.__dur; } return el2; }; try { return await find1(bg, elA); } finally { if (el2) { try { el2.pause(); el2.removeAttribute("src"); el2.load(); el2.remove(); } catch (e) {} } } }
    async function find1(bg, elA) { const O = V0 ? { ov: { isConnected: true }, fill: { style: {} }, txt: {}, dg: {} } : overlay(() => back()); if (bg) tok.soft = true; ST.log = []; let stepN = "", stepT = performance.now(); const step = n => { stepN = n; stepT = performance.now(); ST.log.push(n); O.dg.textContent = ""; }, tick = setInterval(() => { if (tok.x || !O.ov.isConnected || (V0 && !V0.finding)) return clearInterval(tick); const w = (performance.now() - stepT) / 1000; if (w > 8) { if (!O.dg.textContent) dlog("找揮桿停住", { at: stepN, s: Math.round(w) }); O.dg.textContent = "太久可以取消"; } }, 1000);
    step("準備"); if (!bg) try { lock = navigator.wakeLock && await navigator.wakeLock.request("screen"); } catch (e) {}
    try { await ready(video); } catch (e) { return back("影片打不開。請選手機錄的影片"); }
    if (tok.x) return;
    if (!(vDur() > 0.5) || !isFinite(vDur()) || !video.videoWidth) return back("讀不到畫面。換一段試試");
    /* 影片庫正在檢查這一段（LIB.finish，錄完自己做的）：等它做完用它的，不要同一段兩邊一起算 */ let dt = det; if (bg) { dt = await LIB.detNow(seg, tok); if (tok.x) return; if (dt) { const M1 = await LIB.meta(seg); if (tok.x) return; if (M1 && M1.live && M1.live.samples) cam.live = Object.assign({}, M1.live, { samples: M1.live.samples.slice(), gaps: (M1.live.gaps || []).slice() }); else dt = null; } }
    let liveR = direct ? cam.live : null; if (dt && liveR) liveR.gaps = []; const none = !dt && nobody(liveR); if (none) { dlog("錄影中沒有看到人，不再找", { n: liveR.samples.length, gaps: liveR.gaps.length }); liveR.gaps = []; } const pose = !(V0 && (dt || none || (liveR && !liveR.gaps.length)));
    if (pose) { try { O.txt.textContent = "找揮桿…"; await loadPose(); } catch (e) { console.error(e); if (bg) return dlog("辨識程式載入失敗", String(e && e.message || e).slice(0, 120)); return back("辨識程式載入失敗。確認網路再試"); } }
    if (tok.x) return;
    /* 第一次辨識要花幾秒準備，先對第一格跑一次暖機；順便量這台裝置算一格要多久，用顯示晶片反而很慢的就改用處理器算 */
    const warm = pose && !(bg && ST.benched); if (warm) { if (!bg) { await seekTo(video, 0); await frameReady(video); } step("暖機"); poseAt(video, 0); ST.benched = true; }
    const bench = async () => { let s = 0; for (let i = 0; i < 3; i++) { /* 背後做的：每一次中間讓一下，這時候按播放才會動 */ if (bg) await sleep(0); const t1 = performance.now(); poseAt(video, 0); s += performance.now() - t1; } return s / 3; };
    let ms = warm ? await bench() : ST.dms || 0;
    if (warm && ms > 120 && ST.delegate === "GPU" && !ST.tried) { ST.tried = true; const old = ST.pl, oldMs = ms; try { await sleep(30); ST.pl = await make("VIDEO", "CPU"); ST.delegate = "CPU"; poseAt(video, 0); ms = await bench(); if (ms > oldMs) { ST.pl.close && ST.pl.close(); ST.pl = old; ST.delegate = "GPU"; ms = oldMs; } else { old.close && old.close(); if (ST.pi && ST.piDel === "GPU") { try { ST.pi.close && ST.pi.close(); } catch (e) {} ST.pi = null; } } } catch (e) { ST.pl = old; ST.delegate = "GPU"; } }
    ST.dms = ms; if (tok.x) return;
    const t0 = performance.now(); let found = 0, lastDet = 0; step("找揮桿");
    const prog = (p, samples) => { stepT = performance.now(); O.fill.style.width = Math.round(p * 100) + "%";
      if (performance.now() - lastDet > 1500) { lastDet = performance.now(); found = SWING.detect(samples, vDur()).swings.length; }
      O.txt.textContent = `找揮桿 ${Math.round(p * 100)}%`; };
    /* 先試自己解碼（decode.js：每次取到同樣的畫格），不支援才邊播邊取 */ /* 邊錄邊算的姿勢已經有了（live.js）就直接用，不再掃 */ ST.liveRes = null; if (liveR) { liveR.fd = liveR.fdx || 1 / cam.fps; step("用錄影中算好的姿勢"); if (liveR.gaps.length) { const tG = performance.now(), rg = SWING.CFG.decode !== false ? await scanDecode(file, tok, () => {}, liveR.gaps) : null; dlog("補算沒算到的", { gaps: liveR.gaps.length, ok: !!rg, n: rg ? rg.samples.length : 0, ms: Math.round(performance.now() - tG) }); if (tok.x) return; if (rg) { const all = liveR.samples.concat(rg.samples), g = all.filter(Boolean).sort((p, q) => p.t - q.t); liveR.samples = g.concat(all.filter(z => !z)); liveR.fd = rg.fd || liveR.fd; liveR.gaps = []; } else liveR = null; } } let tiltV = direct ? cam.tilt : null, tInfo = null; if (!direct) { try { const Hd = await headOf(file); tInfo = Hd && SWING.mp4Info(Hd.head); tiltV = TILT.from(tInfo, vDur()); } catch (e) {} if (!tiltV) { try { const q = JSON.parse(localStorage.getItem("__swing_tilt") || "null"); if (q && q.pitch != null) tiltV = q; } catch (e) {} } } const tImg = liveR ? null : TILT.img(tiltV);
    let res = liveR || (SWING.CFG.decode !== false ? await scanDecode(file, tok, prog, null, tImg) : null) || (tok.x ? null : await scan(await elA(), tok, prog)); if (!res) return;
    if (tok.x) return; step("整理"); await sleep(0);
    /* 邊播邊取的畫格太稀（裝置太慢、播放被系統暫停）就改成一格一格跳著重掃，寧可慢也不要漏掉揮桿 */
    /* 沒有動作的地方本來就取得疏（使用者 2026-12-09 21:02），要照兩種取樣該有的格數算，不然會誤以為太稀、又整段一格一格重掃 */ if (!res.decoded && !res.live && !res.stuck && res.frames < (res.need || vDur() * SWING.CFG.hz) * 0.55) { step("仔細找揮桿"); res = await scan(await elA(), tok, p => { stepT = performance.now(); O.fill.style.width = Math.round(p * 100) + "%"; O.txt.textContent = `找揮桿 ${Math.round(p * 100)}%`; }, true); }
    if (tok.x) return;
    if (SWING.CFG.rescan) { const tR = performance.now(); step("補掃"); const rr = await rescan(await elA(), tok, res.samples, vDur(), p => { stepT = performance.now(); O.fill.style.width = Math.round(p * 100) + "%"; O.txt.textContent = `找揮桿 ${Math.round(p * 100)}%`; }); if (tok.x) return; if (rr.n) res.samples = rr.samples; dlog("補掃", { win: rr.win, n: rr.n, cut: rr.cut || 0, ms: Math.round(performance.now() - tR) }); }
    ST.lastSamples = res.samples; /* 測試集用：找揮桿的輸入留一份，離線可以重跑 SWING.detect */
    /* 相機錄的：擊球後留多久照錄影前設的目標距離（SWING.postFor） */ const PF = direct ? SWING.pfOf(SWING.CFG.aimUi === true ? cam.aim : null, cam.cuts) : null; if (PF) dlog("找揮桿的設定", PF);
    let D = dt ? snapOf(dt.D) : null, io = 0; const reuse = !!D; if (!D) D = SWING.detect(res.samples, vDur(), PF);
    if (!D.swings.length && !reuse) { const D2 = SWING.detect(res.samples, vDur(), Object.assign({ relax: true }, PF)); if (D2.swings.length) D = D2; }
    /* 站姿那一格要有人、切球要真的打到球才算（hitchk.js，使用者 2026-12-16；2026-12-17 沒人的假揮桿） */ if (D.swings.length && !reuse) { step("切球有沒有打到球"); const hk = await HITCHK.run(file, D, res.samples, vDur(), direct ? "open-cam" : "open", tok); if (tok.x) return; io = hk && hk.io || 0; }
    /* 找好的記進影片庫：下次打開不用再補算、再檢查（同一版程式）。讀不到檔的那一次（io）不記 */ const dS = seg != null && !reuse && !io && !res.stuck ? snapOf({ swings: D.swings, rejected: D.rejected }) : null;
    /* 用擊球聲補找姿勢漏掉的揮桿（sound.js，使用者 2026-12-13 20:40：室內短切一桿都沒抓到）。聲音只當錨點（使用者 22:16：練習場的聲音四面八方），一定要看到人站著、球在那一刻離開地上才補。比較用的短片不做 */ if (!ST.cmpWith && file && SWING.CFG.snd !== false && !reuse) { step("擊球聲"); await soundHits(file, res.samples, D, vDur(), ballGoneAt(await elA(), res.fd)); if (tok.x) return; }
    /* 掃完就先給看（使用者 2026-12-09：不要讓人乾等）：每一桿的關鍵畫面校正、找球改到背景一桿一桿做（bgStart）。
       比較用的另一段（從這裡存出去的一桿，很短）照舊全部做完才顯示 */
    let noPrg = ""; try { noPrg = localStorage.getItem("__swing_noprog") || ""; } catch (e) {} const useProg = !ST.cmpWith && !noPrg && D.swings.length <= 40;
    /* 手機的仰角（軌跡的地平線，#340）：相機錄的照錄影時記的；選進來的檔案讀檔案裡寫的 MIsw（這個網站存的才有）；每一桿用擊球前後的值 */ if (tImg && res.decoded) tiltV = tImg.end(fileZoom(file)); const cutsT = direct ? cam.cuts : null;
    const tiltOf = S => (S.keys && S.keys.hit != null ? TILT.of(tiltV, S.keys.hit, cutsT) : null);
    const cutsD = direct && cam.cuts && cam.cuts.length > 1 ? cam.cuts : null; D.swings.forEach(S => { S.club = ST.club; S.zoom = direct ? cam.zoom : fileZoom(file); S.tilt = tiltOf(S); if (cutsD && S.keys) { /* 暫停過的錄影：片段不跨段，球桿用那一段選的 */ let a = 0; cutsD.forEach((c, q) => { if (c.t <= S.keys.hit + 0.05) a = q; }); S.club = cutsD[a].club; S.t0 = Math.max(S.t0, cutsD[a].t + 0.02); if (cutsD[a + 1]) { S.t1 = Math.min(S.t1, cutsD[a + 1].t - 0.02); if (S.t1Max) S.t1Max = Math.max(S.t1, Math.min(S.t1Max, cutsD[a + 1].t - 0.02)); } } S.box = SWING.bbox(res.samples, S); S.tbox = SWING.bbox(res.samples, S, true); S.st = useProg ? { mov: 0, ball: 0 } : { mov: 2, ball: 2 }; });
    if (!useProg && D.swings.length <= 40) for (let i = 0; i < D.swings.length; i++) { if (tok.x) return; step(`校正關鍵畫面 ${i + 1}/${D.swings.length}`); O.txt.textContent = `校正關鍵畫面 ${i + 1}/${D.swings.length}`; O.fill.style.width = Math.round(100 * i / D.swings.length) + "%"; const rt = { dead: false, get x() { return tok.x || this.dead; } };
      D.swings[i].box = SWING.bbox(res.samples, D.swings[i]); D.swings[i].tbox = SWING.bbox(res.samples, D.swings[i], true);
      try { await within(refine(video, D.swings[i], rt, res.fd), 40000); } catch (e) { rt.dead = true; console.error(e); ST.log.push("校正失敗 " + (e && e.message || e)); await sleep(300); }
      if (!rt.x) { step(`找球 ${i + 1}/${D.swings.length}`); O.txt.textContent = `找球的軌跡 ${i + 1}/${D.swings.length}`; const bt = { dead: false, get x() { return tok.x || this.dead; } }; try { await within(findBall(video, D.swings[i], bt, res.fd), 45000); } catch (e) { bt.dead = true; D.swings[i].ball = null; console.error(e); ST.log.push("找球失敗 " + (e && e.message || e)); dlog("找球失敗", String(e && e.message || e)); await sleep(200); } } }
    if (tok.x) return; step("畫面"); clearInterval(tick);
    /* 一桿都找不到的影片不收：不能對時間、不能比較，留著也沒有用（使用者 2026-12-08） */
    ST.last = { samples: res.samples, swings: D.swings, rejected: D.rejected, dur: vDur(), fd: res.fd }; { const g = res.samples.filter(Boolean), hs = g.map(z => z.h).filter(x => x === x).sort((p, q) => p - q); ST.lastSamples = res.samples; dlog("掃描", { dense: res.dense, idle: res.idle, rate: res.rate, msF: res.ms1, msDraw: ST.dDraw ? +ST.dDraw.toFixed(1) : null, n: res.samples.length, got: g.length, fd: +res.fd.toFixed(4), frames: res.frames, hmin: hs.length ? +hs[0].toFixed(2) : null, hmed: hs.length ? +hs[hs.length >> 1].toFixed(2) : null, hmax: hs.length ? +hs[hs.length - 1].toFixed(2) : null, swings: D.swings.map(S => +S.keys.hit.toFixed(1)), rejected: (D.rejected || []).length, why: (D.rejected || []).reduce((o, r) => { const k = String(r.why).replace(/ -?\d+$/, ""); o[k] = (o[k] || 0) + 1; return o; }, {}), hz: +(g.length / Math.max(1, vDur())).toFixed(1), ball: D.swings.map(S => (S.ball ? S.ball.n : 0)), piFail: ST.piFail || "", ms: Math.round(performance.now() - t0) }); }
    /* 一桿都沒找到也進回看，整段當一桿（使用者 2026-12-13 22:08：跳到另一個畫面是不一致的設計）；存檔可以選「原始檔」 */ const noSw = D.swings.length ? "" : (res.samples.filter(Boolean).length < res.samples.length * 0.3 || res.samples.filter(Boolean).length < 5 ? "畫面裡找不到人" : "找不到揮桿") + "，整段當一桿；可以存「原始影片」";
    try { lock && lock.release(); } catch (e) {}
    /* 拍攝時間：相機錄的用開始錄的時間；從相簿選的讀影片裡記的時間；從這裡存出去的一桿（很短）不讀：那是存檔的時間，而且畫面上已經有日期了 */
    if (bg) { if (dS) LIB.patch(seg, Object.assign({ det: { v: detVer(), D: dS }, live: { samples: res.samples, fd: res.fd, fdx: res.fd, frames: res.frames, gaps: [], live: true } }, liveR ? {} : { scanned: 1 }, tiltV ? { tilt: tiltV } : {})); return segFill(V0, tok, D, res, tiltV, Math.round(performance.now() - t0)); }
    let when = null; if (direct) when = file.lastModified || null; else if (!(vDur() <= SWING.CFG.cmpMax + 0.05)) { try { const mv = await within(moovOf(file), 8000); when = mv ? SWING.shotDate(mv) : null; } catch (e) { when = null; } } dlog("拍攝時間", when ? new Date(when).toISOString() : "沒有");
    const got = res.samples.filter(Boolean).length, V = { file, aim: direct ? cam.aim : null, cuts: direct ? cam.cuts : null, tilt: tiltV, zoom: direct ? cam.zoom : fileZoom(file), id: ST.vids.length, tag: String.fromCharCode(65 + ST.vids.length % 26), name: file.name, url, el: video, el2: null, dur: vDur(), fd: res.fd, asp: video.videoWidth / video.videoHeight, when, samples: res.samples, rejected: D.rejected, cnote: direct ? ST.pendNote || "" : "", ctag: direct ? ST.pendTag || null : null, loc: direct ? ST.pendLoc || null : tInfo && tInfo.loc || null, lib: direct ? ST.libCur : null, scanMs: Math.round(performance.now() - t0) };
    V.frame = SWING.framing(D.swings.length ? res.samples.filter(z => z && D.swings.some(S => z.t >= S.t0 && z.t <= S.t1)) : res.samples);
    const keepV = ST.cmpWith && ST.items.indexOf(ST.cmpWith) >= 0 ? ST.cmpWith.v : null; if (ST.replaceAll || keepV) { ST.vids.filter(x => x !== keepV).forEach(x => { try { x.el.pause(); x.el2 && x.el2.pause(); x.el.removeAttribute("src"); x.el.load(); URL.revokeObjectURL(x.url); } catch (e) {} }); ST.vids = ST.vids.filter(x => x === keepV); ST.items = ST.items.filter(x => x.v === keepV); if (keepV) keepV.tag = "A"; V.id = ST.vids.length; V.tag = String.fromCharCode(65 + ST.vids.length); } ST.replaceAll = false;
    ST.vids.push(V); const first = ST.items.length;
    if (D.swings.length) D.swings.forEach((S, i) => { post(V, S); if (S.st.mov < 2) S.m = null; ST.items.push({ v: V, s: S, n: i + 1 }); });
    else { V.note = (got < res.samples.length * 0.3 || got < 5 ? "畫面裡找不到人" : "找不到揮桿") + "，整段當一桿；要留下來就存「原始影片」"; ST.items.push(wholeIt(V)); }
    const cw = ST.cmpWith ? ST.items.indexOf(ST.cmpWith) : -1; ST.cmpWith = null; ST.picking = false; ST.pickV = null;
    if (cw >= 0 && D.swings.length) { ST.k = cw; ST.cmp = first; } else { ST.k = first; ST.cmp = -1; } ST.allSeg = false; ST.pendNote = ""; ST.pendLoc = null; build();
    if (useProg) dlog("先給看", { swings: D.swings.length, ms: Math.round(performance.now() - t0), live: !!res.live }); if (direct && ST.stopAt) { dlog("停止到可看", { ms: Math.round(performance.now() - ST.stopAt), live: !!res.live }); ST.stopToView = Math.round(performance.now() - ST.stopAt); ST.stopAt = 0; } if (noSw) dlog("沒有揮桿", noSw); }
  };
  /* 整段當一桿（從 0.1 秒開始：網頁錄的檔案開頭先空 0.04 秒，停在 0 秒畫面是黑的） */ const wholeIt = V => ({ v: V, s: { t0: Math.min(0.1, V.dur / 2), t1: V.dur, keys: null }, n: 0, whole: true });
  /* 還在背後找的時候使用者按過什麼（播、拖、打開卡片）：找到了就只補清單，不換畫面 */ const segTouch = (V, tok) => { const f = () => { V.touched = true; off(); }, off = () => ["pointerdown", "keydown", "wheel"].forEach(k => root.removeEventListener(k, f, true)); ["pointerdown", "keydown", "wheel"].forEach(k => root.addEventListener(k, f, true)); V.touchOff = off; };
  /* 背後那一件結束（找到、找不到、出錯、離開了）：把「找揮桿…」收起來 */ const segEnd = (V, tok) => { try { V.touchOff && V.touchOff(); } catch (e) {} const was = V.finding; V.finding = false; if (was && !tok.x && ST.vids.indexOf(V) >= 0 && ST.segFound) ST.segFound(); };
  const segFill = (V, tok, D, res, tilt, ms) => { if (tok.x || ST.vids.indexOf(V) < 0) return; V.samples = res.samples; V.rejected = D.rejected; V.fd = res.fd; V.tilt = tilt; V.scanMs = ms; V.frame = SWING.framing(D.swings.length ? res.samples.filter(z => z && D.swings.some(S => z.t >= S.t0 && z.t <= S.t1)) : res.samples); V.finding = false;
    const got = res.samples.filter(Boolean).length, keep = !!V.touched || !V.el.paused || root.classList.contains("sw-busy") || !!root.querySelector(".sw-lmodal"); dlog("背後找揮桿好了", { n: D.swings.length, keep, ms, live: !!res.live });
    if (!D.swings.length) { V.note = (got < res.samples.length * 0.3 || got < 5 ? "畫面裡找不到人" : "找不到揮桿") + "，整段當一桿；要留下來就存「原始影片」"; if (ST.segFound) ST.segFound(); }
    else { const its = D.swings.map((S, i) => { post(V, S); if (S.st.mov < 2) S.m = null; return { v: V, s: S, n: i + 1 }; }); ST.items = its; ST.k = 0; ST.cmp = -1; ST.allSeg = keep; if (keep) ST.segFound && ST.segFound(); else build(); }
    if (ST.libSw) ST.libSw(V.lib); };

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
            try { await within(refine(ea, S, rt, V.fd, V.file), 40000); } catch (e) { rt.dead = true; console.error(e); dlog("校正失敗", String(e && e.message || e)); } if (!alive() || !sick()) break; }
          if (!alive()) { S.keys = K0; S.t0 = T0; S.box = B0; S.st.mov = 0; break; } post(V, S); S.st.mov = 2; S.msMov = Math.round(performance.now() - ta); dlog("校正一桿", Object.assign({ n: it.n, ms: S.msMov }, S.tm || {})); bgPaint(S); }
        if (S.st.ball < 2 && !SWING.CFG.stage2) { S.st.ball = 2; nDone++; } if (S.st.ball < 2) { S.st.ball = 1; bgPaint(); const tb = performance.now();
          for (let tr = 0; tr < 2; tr++) { if (tr && (!sick() || !(await heal()))) break; const bt = { dead: false, get x() { return !alive() || this.dead || sick(); } };
            try { await within(findBall(ea, S, bt, V.fd), 45000); } catch (e) { bt.dead = true; S.ball = null; console.error(e); dlog("找球失敗", String(e && e.message || e)); } if (!alive() || !sick()) break; }
          if (!alive()) { S.ball = null; S.st.ball = 0; break; } S.st.ball = 2; S.msBall = Math.round(performance.now() - tb); nDone++; dlog("背景分析", { n: it.n, mov: S.msMov || 0, ball: S.msBall, play: [S.refPlay || 0, S.grabPlay || 0] }); bgPaint(S); }
        await sleep(0); }
      if (ea && ea !== V.el) { try { ea.removeAttribute("src"); ea.load(); ea.remove(); } catch (e) {} } try { lock && lock.release(); } catch (e) {}
      dlog(alive() ? "背景分析完成" : "背景分析暫停", { n: nDone, left: pend(V).length, ms: Math.round(performance.now() - t0) }); if (V.bg === tk) V.bg = null; bgPaint(); })().catch(e => { console.error(e); dlog("背景分析出錯", String(e && e.message || e)); if (V.bg === tk) V.bg = null; bgPaint(); }); };

