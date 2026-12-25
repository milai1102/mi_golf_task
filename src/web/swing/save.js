  /* ---- 存檔：剪接、原畫質（使用者 2026-12-13 21:53–22:20）----
     三個選項：這一桿／全部 N 桿（合成一個檔）／原始影片（影片庫裡的那一段存完標「已存」，2026-12-18）。前兩種用 SWING.mp4Cut 只剪接不重新壓縮，每一桿在新檔裡的時間、人的範圍寫在檔案裡（MIsw）；
     原始檔也走同一條（整段一段），只是把「開頭先空 0.04 秒」拿掉，第一格在第 0 秒（照片的縮圖才不會是黑的，使用者 2026-12-13 23:16）。
     有骨架、紅線的影片暫停不存（exportClips 留著，第二階段再決定）。剪接幾十毫秒就好，所以按了直接叫出分享選單 */
  const headOf = async file => { const mv = await moovOf(file); if (!mv) return null; const b = new Uint8Array(await file.slice(0, 64).arrayBuffer()); let ft = null;
    if (b.length >= 8 && String.fromCharCode(b[4], b[5], b[6], b[7]) === "ftyp") { const sz = ((b[0] << 24) | (b[1] << 16) | (b[2] << 8) | b[3]) >>> 0; if (sz >= 8 && sz < 4096) ft = new Uint8Array(await file.slice(0, sz).arrayBuffer()); }
    const o = new Uint8Array((ft ? ft.length : 0) + mv.length); if (ft) o.set(ft, 0); o.set(mv, ft ? ft.length : 0); return { head: o, qt: !!ft && String.fromCharCode(ft[8], ft[9], ft[10], ft[11]) === "qt  " }; };
  /* toMem（現在只在沒有 OPFS 時、50 MB 以下用；2026-12-21 起存檔一律先寫成磁碟上的檔，見下面 toOut）。原本：交給分享選單前先把檔案讀進記憶體（使用者的 iPhone 2026-12-16）：影片庫的檔在 IndexedDB 裡，直接交出去，幾百 MB 的分享選單閃一下就關掉（AbortError），
     切成小份交出去雖然「存成功」，存到相簿的卻不能用；12-14 從相機錄完直接存的 370 MB（在記憶體裡）一按就存好。所以一律分塊讀進記憶體再交，讀完要使用者再按一次（分享要跟在點按後面） */
  /* 存檔前先放掉用不到的：軌跡的 Worker（畫格、WebAssembly 的記憶體只會長不會縮） */ const freeMem = () => { try { TRAJ.release(); } catch (e) {} };
  /* 存大檔之前先騰出記憶體（2026-12-21：iPhone 存 2 分鐘的原始影片，409–411 MB 四次、278 MB 一次，讀進記憶體之後「交給分享」那一刻網頁被系統關掉；那幾次背景多半還在算軌跡）。
     分享選單會把整個檔再讀一份（WebKit 在網頁程序裡讀成一整塊再交出去），這一份躲不掉，所以網頁自己要先空出來：停掉背景的軌跡（ST.tjHold，算到一半的那一桿最多等 8 秒收尾）再放掉它的 Worker、
     停掉背景分析、放掉單張模式的姿勢模型、放掉畫面上影片的解碼（存完放回去）。Worker 和模型都在網頁程序裡，一個幾百 MB。
     小檔（swing_cfg.saveBigMB 以下，預設 150 MB；成功過的 180–330 MB 和當掉的 278 MB 混在一起，門檻取在它們下面）照舊：只放掉軌跡的 Worker、讀完直接交分享選單。
     大檔讀完不自動交，出現「存入相簿」讓使用者按：放掉的東西要等回收，按的那一兩秒就是回收的時間；也不會因為等收尾超過「跟在點按後面」的時間被拒絕 */
  const bigMB = () => (+SWING.CFG.saveBigMB > 0 ? +SWING.CFG.saveBigMB : 150);
  const diet = async (size, where) => { if (!(size > bigMB() * 1048576)) { freeMem(); return null; } const t0 = performance.now(), o = { where, mb: Math.round(size / 1048576), big: bigMB(), bg: 0, vid: 0 }; ST.tjHold = true;
    (ST.vids || []).forEach(V => { if (V.bg && !V.bg.x) { V.bg.x = true; o.bg++; } });
    try { await within(TRAJ.release(), 8000); o.tj = Math.round(performance.now() - t0); } catch (e) { o.tj = "逾時"; }
    o.pi = ST.pi ? 1 : 0; try { dropImg("存大檔"); STAND.free(); } catch (e) {}
    (ST.vids || []).forEach(V => { const el = V.el; if (!el || !V.url || !el.getAttribute("src")) return; try { el.pause(); el.removeAttribute("src"); el.load(); V.unl = 1; o.vid++; } catch (e) {} });
    /* 很大的檔（2 分鐘約 411 MB）連相機也先關：相機開著時交出去，網頁被系統關掉（2026-12-24 17:03），重開後相機沒開、同一個檔就存得成；返回相機時再開（ST.camOff） */ o.cam = ST.camKeep ? 1 : 0; if (o.cam && size > (+SWING.CFG.saveCamMB > 0 ? +SWING.CFG.saveCamMB : 250) * 1048576) { o.cam = "關"; ST.camRelease("存大檔"); ST.camOff = true; await sleep(800); } o.ms = Math.round(performance.now() - t0); dlog("存大檔先騰記憶體", o); ST.crumb("騰記憶體", o.ms); return o; };
  const undiet = d => { if (!d) return; ST.tjHold = false; (ST.vids || []).forEach(V => { if (!V.unl) return; V.unl = 0; try { V.el.src = V.url; } catch (e) {} }); };
  /* 每讀一塊就馬上變成一個 Blob、放掉那塊陣列（2026-12-16：原本先把全部陣列留著、最後再合成一個檔，那一刻記憶體是檔案的兩倍，258 MB 的影片存相簿網頁被關掉） */ const toMem = async (f, prog) => { const CH = 16 * 1048576, parts = []; for (let o = 0; o < f.size; o += CH) { let u = new Uint8Array(await f.slice(o, o + CH).arrayBuffer()); parts.push(new Blob([u])); u = null; if (prog) prog(Math.min(1, (o + CH) / f.size)); } return new File(parts, f.name, { type: f.type || "video/mp4", lastModified: f.lastModified || Date.now() }); };
  const cutName = (V, n, raw, qt) => { const d = new Date(V.when || Date.now()), z = x => String(x).padStart(2, "0"), zm = V.zoom && V.zoom < 0.99 ? "_z" + Math.round(V.zoom * 100) : ""; return `swing_${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}_${z(d.getHours())}${z(d.getMinutes())}_${raw ? "原始" : n + "桿"}${zm}.${qt ? "mov" : "mp4"}`; };
  const cutMeta = (V, its, raw) => map => { const m = t => (t == null || !(t === t) ? null : map(t)), ver = ((document.querySelector(".pmeta") || {}).textContent || "").match(/^v\d+/);
    return { app: "mi_golf_task", ver: ver ? ver[0] : "", src: V.name || "", srcWhen: V.when || null, fd: V.fd || null, zoom: V.zoom || 1, aim: V.aim || null, tilt: V.tilt ? { pitch: V.tilt.pitch, roll: V.tilt.roll, n: V.tilt.n, sd: V.tilt.sd, sg: V.tilt.sg, ang: V.tilt.ang, raw: V.tilt.raw } : null, raw: !!raw, cuts: raw && V.cuts && V.cuts.length > 1 ? V.cuts.map(c => m(c.t)).filter(t => t != null) : undefined, note: V.cnote || null, club: (V.ctag && V.ctag.club) || null, cnt: (V.ctag && V.ctag.cnt) || null,
      shots: its.map(it => { const S = it.s, k = S.keys || {}, b = S.box; return { tilt: TILT.at(V.tilt, k.hit), n: shotNo(it), t0: m(S.t0), t1: m(S.t1), addr: m(k.addr), top: m(k.top), hit: m(k.hit), fin: m(k.fin), srcHit: k.hit != null ? +k.hit.toFixed(3) : null, chip: !!S.chip, box: b ? b.map(v => +(+v).toFixed(3)) : null }; }) }; };
  /* ---- 存出去的檔一律先串流成磁碟上一個真的檔（使用者 2026-12-21：讀進記憶體再寫出去是錯的設計）----
     toOut：用 toDisk 照順序抄進 OPFS 的一個新檔（記憶體只多一塊 4 MB），交分享選單、下載的都是磁碟上那一個連續的檔。
     不在交分享選單之前自己讀進記憶體：WebKit 的 navigator.share 本來就會把整個檔讀進記憶體（ShareDataReader），自己先讀只是多一份（docs/2026-12/2026-12-21_暫存區長按存檔.md）。
     沒有 OPFS、空間不夠、寫不進去才退：小檔（swing_cfg.memMaxMB，預設 50 MB）讀進記憶體，大的交原本拼起來的檔（slice）。每一條路寫在除錯紀錄「存檔輸出」 */
  const memMax = () => (+SWING.CFG.memMaxMB > 0 ? +SWING.CFG.memMaxMB : 50);
  /* 把一個檔（剪好的、合成的：檔頭＋原檔的片段）照順序抄進 OPFS 的一個新檔（RECF 的 Worker、createSyncAccessHandle，和錄影寫進檔案同一套）：一次讀 4 MB、轉交給 Worker 寫、flush，寫好才讀下一塊，
     記憶體只多一塊，不管多大。先看空間（navigator.storage.estimate）；檔名就是存出去的名字（分享選單照它取名）。用完 dropDisk 刪掉；沒刪到的（網頁被關掉）下次打開暫存區由 RECF.gc 清（5 分鐘沒動、影片庫沒指到） */
  const toDisk = async (f, prog, stopped) => { const t0 = performance.now(); try { if ((await within(RECF.probe(), 4000).catch(() => "mem")) !== "opfs") return { why: "沒有 OPFS：" + RECF.why() }; } catch (e) { return { why: "沒有 OPFS" }; }
    try { const est = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate() : null; if (est && est.quota && est.quota - (est.usage || 0) < f.size + 64 * 1048576) return { why: "空間不夠", free: Math.round((est.quota - (est.usage || 0)) / 1048576) }; } catch (e) {}
    const name = f.name; RECF.hold(name); try { await within(RECF.call({ op: "open", name }), 6000); const CH = 4 * 1048576; for (let o = 0; o < f.size; o += CH) { if ((stopped && stopped()) || HUSH.rec()) throw new Error("停止"); let ab = await f.slice(o, Math.min(f.size, o + CH)).arrayBuffer(); await RECF.call({ op: "add", name, buf: ab, sq: o }, [ab]); ab = null; if (prog) prog(Math.min(1, (o + CH) / f.size)); }
      const r = await RECF.call({ op: "close", name }), d = await RECF.file(name); if (!d || d.size !== f.size || (r && r.size !== f.size)) throw new Error("大小不對 " + (d && d.size) + "/" + f.size);
      /* 寫完、關掉才 getFile，之後不再動這個檔（檔案型的 Blob 帶著修改時間，之後再寫，讀的時候會失敗）；頭、中、尾照樣本表檢查一次 */ let ok = null; try { const H = await headOf(d); if (H) ok = (await SWING.mp4Sane(H.head, async (o, n) => new Uint8Array(await d.slice(o, o + n).arrayBuffer()), d.size)).ok; } catch (e) {} if (ok === false) throw new Error("內容對不上檔頭");
      return { file: d, disk: name, ms: Math.round(performance.now() - t0), sane: ok }; 
    } catch (e) { try { await RECF.call({ op: "close", name }); } catch (e2) {} RECF.free(name); await RECF.remove(name); return { why: String(e && e.message || e).slice(0, 80) }; } };
  /* ms：存好了的檔再留一下（<a download> 的網址不能太早失效）就刪，不佔空間（2026-12-22：原本要等下次打開暫存區才清）；沒刪到的（網頁被關掉）由 RECF.gc 清。停止、出錯的馬上刪 */
  const dropDisk = (name, ms) => { if (!name) return; RECF.free(name); if (ms) RECF.later(name, ms); else RECF.remove(name); };
  ST.toDisk = toDisk;
  /* prog(0–1, "寫進檔案"／"讀進記憶體")；回傳 { file, disk（磁碟上的檔名）, how: disk｜mem｜slice } */
  const toOut = async (f, prog, stopped, where) => { const t0 = performance.now(), mb = Math.round(f.size / 1048576);
    const W = await toDisk(f, p => prog && prog(p, "寫進檔案"), stopped); if (W.file) { dlog("存檔輸出", { where, how: "disk", mb, ms: W.ms, sane: W.sane }); return { file: W.file, disk: W.disk, how: "disk" }; } if (stopped && stopped()) return { file: f, how: "stop" };
    /* 檔案本身讀不到（不是寫不進去）：不能把壞的交出去、還標成「已存」（2026-12-24 17:48） */ try { await f.slice(0, 4096).arrayBuffer(); } catch (e) { dlog("存檔輸出", { where, how: "bad", mb, why: W.why }); return { file: null, how: "bad", why: "讀不到" }; }
    if (f.size <= memMax() * 1048576) { const m = await toMem(f, p => prog && prog(p, "讀進記憶體")); dlog("存檔輸出", { where, how: "mem", mb, why: W.why, ms: Math.round(performance.now() - t0) }); return { file: m, how: "mem" }; }
    dlog("存檔輸出", { where, how: "slice", mb, why: W.why }); return { file: f, how: "slice", why: W.why }; };
  ST.toOut = toOut;
  /* 交檔：磁碟上的檔直接交分享選單（WebKit 的分享本來就會把整個檔讀進記憶體一次，不再自己多讀一份）；分享選單交不出去（閃一下就關、出錯）才換「存到檔案」（<a download>，網路程序 512 KB 一塊串流），記在除錯紀錄 */
  /* 交分享選單（不是記憶體裡的檔要看結果）：iPhone 2026-12-16 交好幾塊拼起來的檔（IndexedDB），分享選單閃一下就關（AbortError）；OPFS 上一個連續的檔可能不一樣，這裡測不了。
     不到 1 秒就回來、畫面被蓋住不到 0.5 秒、或出錯（不是取消、不是「要跟在點按後面」），當成交不出去（flash），改給「存到檔案」。結果寫在除錯紀錄「存檔直接交檔」 */
  const shareTry = async (f, watch, where) => { let r = "dl", hid = 0, hAt = document.hidden ? performance.now() : 0; const vis = () => { if (document.hidden) { if (!hAt) hAt = performance.now(); } else if (hAt) { hid += performance.now() - hAt; hAt = 0; } }, t0 = performance.now(); document.addEventListener("visibilitychange", vis);
    try { if (navigator.canShare && navigator.canShare({ files: [f] })) { ST.crumb("交給分享"); await navigator.share({ files: [f] }); ST.crumb("完成"); r = "ok"; } } catch (e) { const n = String(e && e.name || e); r = n === "AbortError" ? "cancel" : n === "NotAllowedError" ? "tap" : "fail"; }
    document.removeEventListener("visibilitychange", vis); if (hAt) hid += performance.now() - hAt; const ms = Math.round(performance.now() - t0), fl = !!watch && (r === "fail" || ((r === "ok" || r === "cancel") && ms < 1000 && hid < 500));
    dlog("存檔直接交檔", { where, method: "share", mb: Math.round(f.size / 1048576), r, ms, hid: Math.round(hid), flash: fl ? 1 : 0, watch: watch ? 1 : 0 }); return fl ? "flash" : r; };
  const dlFile = f => { const a = document.createElement("a"), u = URL.createObjectURL(f); a.href = u; a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); };
  /* 交出檔案（回看）：電腦直接下載；手機叫分享選單（被擋就留一顆「存入相簿」）；分享選單交不出去（flash）就換「存到檔案」（<a download> 指到同一個檔，不讀進記憶體） */
  const deliver = async (O, file, fin, ok, noAuto, out) => { out = out || {}; const okd = () => { if (ok) { try { ok(); } catch (e) {} ok = null; } }, watch = out.how && out.how !== "mem", mb = Math.round(file.size / 1048576), done = () => { if (out.disk) { dropDisk(out.disk, 180000); out.disk = null; } fin(); };
    if (window.matchMedia && matchMedia("(hover: hover) and (pointer: fine)").matches) { dlFile(file); okd(); O.txt.textContent += "・在「下載」資料夾"; O.cx.remove(); const again = h("button", "sw-save", O.ov, "再下載一次"), cl = h("button", "sw-cxl", O.ov, "關閉"); again.type = cl.type = "button"; again.addEventListener("click", () => dlFile(file)); cl.addEventListener("click", done); return; }
    const toFiles = () => { O.ov.querySelectorAll(".sw-save,.sw-cxl").forEach(e => e.remove()); O.txt.textContent = "分享選單沒有打開\n先存到「檔案」，再從那裡存到相簿"; const b = h("button", "sw-save need", O.ov, "存到檔案"), cl = h("button", "sw-cxl", O.ov, "關閉"); b.type = cl.type = "button"; cl.addEventListener("click", done);
      b.addEventListener("click", () => { const t0 = performance.now(); try { dlFile(file); dlog("存檔直接交檔", { where: "回看", method: "a-download", mb, ms: Math.round(performance.now() - t0) }); } catch (e) { dlog("存檔直接交檔", { where: "回看", method: "a-download", mb, err: String(e && e.name || e).slice(0, 40) }); } okd(); done(); }); };
    const go = async () => { const r = await shareTry(file, watch, "回看"); if (r === "ok") { okd(); done(); return 1; } if (r === "flash") { toFiles(); return 1; } if (r === "dl") { dlFile(file); okd(); done(); return 1; } return r; };
    if (noAuto) dlog("直接分享", "大檔等按「存入相簿」"); else if ((await go()) === 1) return;
    O.cx.remove(); const sv = h("button", "sw-save need", O.ov, "存入相簿"), cl = h("button", "sw-cxl", O.ov, "關閉"); sv.type = cl.type = "button"; cl.addEventListener("click", done);
    sv.addEventListener("click", async () => { const r = await go(); if (r === "fail") { dlFile(file); okd(); done(); } }); };
  /* 剪好的檔（不讀進記憶體）：回看的存檔和暫存區的「存檔」共用（2026-12-21）。原始影片剪不了就交原檔 */
  /* 原始影片也可以帶 its（暫存區合成原始影片，2026-12-21）：只寫進 MIsw 的 shots，剪的還是整段；回看存原始影片照舊傳空的 */ const cutFile = async (V, its, raw) => { let file = null, why = "", r = null;
    try { const H = V.file ? await headOf(V.file) : null; if (!H) why = "不是 MP4／MOV"; else { r = SWING.mp4Cut(H.head, raw ? [{ t0: 0, t1: 1e9 }] : its.map(it => ({ t0: it.s.t0, t1: it.s.t1 })), cutMeta(V, its, raw), MILOG.since(ST.logMark || 0)); if (r.err) why = r.err; else file = new File([r.head].concat(r.ranges.map(([o, l]) => V.file.slice(o, o + l))), cutName(V, its.length, raw, H.qt), { type: H.qt ? "video/quicktime" : "video/mp4" }); } } catch (e) { why = String(e && e.message || e).slice(0, 160); }
    if (!file && raw && V.file) { file = V.file; why = "原檔照舊（" + why + "）"; } return { file, why, r }; };
  const saveCut = async (V, its, raw, done, ok) => { root.classList.add("sw-busy"); let over = false, dt = null; const fin = () => { if (over) return; over = true; ST.crumb("完成"); root.classList.remove("sw-busy"); O.ov.remove(); undiet(dt); dt = null; done(); }, O = overlay(() => fin()); O.bar.remove(); O.txt.textContent = raw ? "準備原始影片…" : "剪接中…";
    const t0 = performance.now(), C = await cutFile(V, its, raw); let file = C.file; const why = C.why, r = C.r;
    if (over) return;
    ST.lastCutFile = file; dlog("存檔", { log: r && r.head && SWING.mp4Log(r.head) ? 1 : 0, raw: !!raw, n: its.length, ok: !!file, why, size: file ? file.size : 0, src: V.file ? V.file.size : 0, segs: r && r.info ? r.info.segs.length : 0, ms: Math.round(performance.now() - t0) });
    ST.lastCut = file ? { name: file.name, size: file.size, type: file.type, info: r && r.info, why } : { why };
    if (!file) { O.txt.textContent = "剪不了，請存原始影片"; O.cx.textContent = "關閉"; return; }
    ST.crumb("開始存檔", Math.round(file.size / 1048576)); const MB = file.size / 1048576, out = await toOut(file, (p, t) => { O.txt.textContent = `${t} ${(MB * p).toFixed(0)}／${MB.toFixed(0)} MB…`; }, () => over, "回看"); if (over) { dropDisk(out.disk); return; } if (!out.file) { MSG(O.txt, "沒有存\n返回再打開一次"); O.cx.textContent = "關閉"; return; } file = out.file; ST.lastOut = { how: out.how, size: file.size, name: file.name }; ST.crumb(out.how === "mem" ? "讀進記憶體" : "寫進檔案"); if (file.size > bigMB() * 1048576) O.txt.textContent = "準備中…"; dt = await diet(file.size, "回看"); if (over) { undiet(dt); dt = null; dropDisk(out.disk); return; }
    if (over) return;
    O.txt.textContent = `做好了（${(file.size / 1048576).toFixed(1)} MB）`; O.ov.classList.add("done", "cut");
    await deliver(O, file, fin, ok, !!dt, out); };
