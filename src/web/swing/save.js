  /* ---- 存檔：剪接、原畫質（使用者 2026-12-13 21:53–22:20）----
     三個選項：這一桿／全部 N 桿（合成一個檔）／原始影片（影片庫裡的那一段存完標「已存」，2026-12-18）。前兩種用 SWING.mp4Cut 只剪接不重新壓縮，每一桿在新檔裡的時間、人的範圍寫在檔案裡（MIsw）；
     原始檔也走同一條（整段一段），只是把「開頭先空 0.04 秒」拿掉，第一格在第 0 秒（照片的縮圖才不會是黑的，使用者 2026-12-13 23:16）。
     有骨架、紅線的影片暫停不存（exportClips 留著，第二階段再決定）。剪接幾十毫秒就好，所以按了直接叫出分享選單 */
  const headOf = async file => { const mv = await moovOf(file); if (!mv) return null; const b = new Uint8Array(await file.slice(0, 64).arrayBuffer()); let ft = null;
    if (b.length >= 8 && String.fromCharCode(b[4], b[5], b[6], b[7]) === "ftyp") { const sz = ((b[0] << 24) | (b[1] << 16) | (b[2] << 8) | b[3]) >>> 0; if (sz >= 8 && sz < 4096) ft = new Uint8Array(await file.slice(0, sz).arrayBuffer()); }
    const o = new Uint8Array((ft ? ft.length : 0) + mv.length); if (ft) o.set(ft, 0); o.set(mv, ft ? ft.length : 0); return { head: o, qt: !!ft && String.fromCharCode(ft[8], ft[9], ft[10], ft[11]) === "qt  " }; };
  /* 交給分享選單前先把檔案讀進記憶體（使用者的 iPhone 2026-12-16）：影片庫的檔在 IndexedDB 裡，直接交出去，幾百 MB 的分享選單閃一下就關掉（AbortError），
     切成小份交出去雖然「存成功」，存到相簿的卻不能用；12-14 從相機錄完直接存的 370 MB（在記憶體裡）一按就存好。所以一律分塊讀進記憶體再交，讀完要使用者再按一次（分享要跟在點按後面） */
  /* 存檔前先放掉用不到的：軌跡的 Worker（畫格、WebAssembly 的記憶體只會長不會縮） */ const freeMem = () => { try { TRAJ.release(); } catch (e) {} };
  /* 存大檔之前先騰出記憶體（2026-12-21：iPhone 存 2 分鐘的原始影片，409–411 MB 四次、278 MB 一次，讀進記憶體之後「交給分享」那一刻網頁被系統關掉；那幾次背景多半還在算軌跡）。
     分享選單會把整個檔再讀一份（WebKit 在網頁程序裡讀成一整塊再交出去），這一份躲不掉，所以網頁自己要先空出來：停掉背景的軌跡（ST.tjHold，算到一半的那一桿最多等 8 秒收尾）再放掉它的 Worker、
     停掉背景分析、放掉單張模式的姿勢模型、放掉畫面上影片的解碼（存完放回去）。Worker 和模型都在網頁程序裡，一個幾百 MB。
     小檔（swing_cfg.saveBigMB 以下，預設 150 MB；成功過的 180–330 MB 和當掉的 278 MB 混在一起，門檻取在它們下面）照舊：只放掉軌跡的 Worker、讀完直接交分享選單。
     大檔讀完不自動交，出現「存到手機」讓使用者按：放掉的東西要等回收，按的那一兩秒就是回收的時間；也不會因為等收尾超過「跟在點按後面」的時間被拒絕 */
  const bigMB = () => (+SWING.CFG.saveBigMB > 0 ? +SWING.CFG.saveBigMB : 150);
  const diet = async (size, where) => { if (!(size > bigMB() * 1048576)) { freeMem(); return null; } const t0 = performance.now(), o = { where, mb: Math.round(size / 1048576), big: bigMB(), bg: 0, vid: 0 }; ST.tjHold = true;
    (ST.vids || []).forEach(V => { if (V.bg && !V.bg.x) { V.bg.x = true; o.bg++; } });
    try { await within(TRAJ.release(), 8000); o.tj = Math.round(performance.now() - t0); } catch (e) { o.tj = "逾時"; }
    o.pi = ST.pi ? 1 : 0; try { dropImg("存大檔"); } catch (e) {}
    (ST.vids || []).forEach(V => { const el = V.el; if (!el || !V.url || !el.getAttribute("src")) return; try { el.pause(); el.removeAttribute("src"); el.load(); V.unl = 1; o.vid++; } catch (e) {} });
    o.cam = ST.camKeep ? 1 : 0; o.ms = Math.round(performance.now() - t0); dlog("存大檔先騰記憶體", o); ST.crumb("騰記憶體", o.ms); return o; };
  const undiet = d => { if (!d) return; ST.tjHold = false; (ST.vids || []).forEach(V => { if (!V.unl) return; V.unl = 0; try { V.el.src = V.url; } catch (e) {} }); };
  /* 每讀一塊就馬上變成一個 Blob、放掉那塊陣列（2026-12-16：原本先把全部陣列留著、最後再合成一個檔，那一刻記憶體是檔案的兩倍，258 MB 的影片存相簿網頁被關掉） */ const toMem = async (f, prog) => { const CH = 16 * 1048576, parts = []; for (let o = 0; o < f.size; o += CH) { let u = new Uint8Array(await f.slice(o, o + CH).arrayBuffer()); parts.push(new Blob([u])); u = null; if (prog) prog(Math.min(1, (o + CH) / f.size)); } return new File(parts, f.name, { type: f.type || "video/mp4", lastModified: f.lastModified || Date.now() }); };
  const cutName = (V, n, raw, qt) => { const d = new Date(V.when || Date.now()), z = x => String(x).padStart(2, "0"), zm = V.zoom && V.zoom < 0.99 ? "_z" + Math.round(V.zoom * 100) : ""; return `swing_${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}_${z(d.getHours())}${z(d.getMinutes())}_${raw ? "原始" : n + "桿"}${zm}.${qt ? "mov" : "mp4"}`; };
  const cutMeta = (V, its, raw) => map => { const m = t => (t == null || !(t === t) ? null : map(t)), ver = ((document.querySelector(".pmeta") || {}).textContent || "").match(/^v\d+/);
    return { app: "mi_golf_task", ver: ver ? ver[0] : "", src: V.name || "", srcWhen: V.when || null, fd: V.fd || null, zoom: V.zoom || 1, aim: V.aim || null, tilt: V.tilt ? { pitch: V.tilt.pitch, roll: V.tilt.roll, n: V.tilt.n, sd: V.tilt.sd, sg: V.tilt.sg, ang: V.tilt.ang, raw: V.tilt.raw } : null, raw: !!raw, note: V.cnote || null,
      shots: its.map(it => { const S = it.s, k = S.keys || {}, b = S.box; return { tilt: TILT.at(V.tilt, k.hit), n: shotNo(it), t0: m(S.t0), t1: m(S.t1), addr: m(k.addr), top: m(k.top), hit: m(k.hit), fin: m(k.fin), srcHit: k.hit != null ? +k.hit.toFixed(3) : null, chip: !!S.chip, box: b ? b.map(v => +(+v).toFixed(3)) : null }; }) }; };
  /* 交出檔案：電腦直接下載；手機叫分享選單（被擋就留一顆「存到手機」）；除錯模式另外帶除錯紀錄 */
  const deliver = async (O, file, fin, ok, noAuto) => { const okd = () => { if (ok) { try { ok(); } catch (e) {} ok = null; } }; const extra = dbgFiles(), all = [file].concat(extra), dl1 = f => { const a = document.createElement("a"), u = URL.createObjectURL(f); a.href = u; a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); }, dl = () => all.forEach((f, i) => setTimeout(() => dl1(f), i * 400)), canAll = () => { try { return !!(navigator.canShare && navigator.canShare({ files: all })); } catch (e) { return false; } }, set = () => (canAll() ? all : [file]);
    if (window.matchMedia && matchMedia("(hover: hover) and (pointer: fine)").matches) { dl(); okd(); O.txt.textContent += "・已下載到「下載」資料夾"; O.cx.remove(); const again = h("button", "sw-save", O.ov, "再下載一次"), cl = h("button", "sw-cxl", O.ov, "關閉"); again.type = cl.type = "button"; again.addEventListener("click", dl); cl.addEventListener("click", fin); return; }
    if (noAuto) dlog("直接分享", "大檔等按「存到手機」"); else try { if (navigator.canShare && navigator.canShare({ files: set() })) { ST.crumb("交給分享"); await navigator.share({ files: set() }); ST.crumb("完成"); okd(); dlog("直接分享", "ok " + set().length); if (!extra.length || canAll()) return fin(); } } catch (e) { dlog("直接分享", String(e && e.name || e)); }
    O.cx.remove(); const sv = h("button", "sw-save need", O.ov, "存到手機"), cl = h("button", "sw-cxl", O.ov, "關閉"); sv.type = cl.type = "button"; cl.addEventListener("click", fin);
    sv.addEventListener("click", async () => { try { if (navigator.canShare && navigator.canShare({ files: set() })) { ST.crumb("交給分享"); await navigator.share({ files: set() }); ST.crumb("完成"); okd(); if (!extra.length || canAll()) return fin(); return; } } catch (e) { if (e && e.name === "AbortError") return; dlog("分享失敗", String(e && e.name || e)); } dl(); okd(); fin(); });
    if (extra.length && !canAll()) extra.forEach(f => { const b = h("button", "sw-cxl", O.ov, "存除錯紀錄"); b.type = "button"; b.addEventListener("click", async () => { try { if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f] }); return; } } catch (e) { if (e && e.name === "AbortError") return; } dl1(f); }); }); };
  /* 剪好的檔（不讀進記憶體）：回看的存檔和暫存區的「存檔」共用（2026-12-21）。原始影片剪不了就交原檔 */
  const cutFile = async (V, its, raw) => { let file = null, why = "", r = null;
    try { const H = V.file ? await headOf(V.file) : null; if (!H) why = "不是 MP4／MOV"; else { r = SWING.mp4Cut(H.head, raw ? [{ t0: 0, t1: 1e9 }] : its.map(it => ({ t0: it.s.t0, t1: it.s.t1 })), cutMeta(V, raw ? [] : its, raw), MILOG.since(ST.logMark || 0)); if (r.err) why = r.err; else file = new File([r.head].concat(r.ranges.map(([o, l]) => V.file.slice(o, o + l))), cutName(V, its.length, raw, H.qt), { type: H.qt ? "video/quicktime" : "video/mp4" }); } } catch (e) { why = String(e && e.message || e).slice(0, 160); }
    if (!file && raw && V.file) { file = V.file; why = "原檔照舊（" + why + "）"; } return { file, why, r }; };
  const saveCut = async (V, its, raw, done, ok) => { root.classList.add("sw-busy"); let over = false, dt = null; const fin = () => { if (over) return; over = true; ST.crumb("完成"); root.classList.remove("sw-busy"); O.ov.remove(); undiet(dt); dt = null; done(); }, O = overlay(() => fin()); O.bar.remove(); O.txt.textContent = raw ? "準備原始影片…" : "剪接中…";
    const t0 = performance.now(), C = await cutFile(V, its, raw); let file = C.file; const why = C.why, r = C.r;
    if (over) return;
    ST.lastCutFile = file; dlog("存檔", { log: r && r.head && SWING.mp4Log(r.head) ? 1 : 0, raw: !!raw, n: its.length, ok: !!file, why, size: file ? file.size : 0, src: V.file ? V.file.size : 0, segs: r && r.info ? r.info.segs.length : 0, ms: Math.round(performance.now() - t0) });
    ST.lastCut = file ? { name: file.name, size: file.size, type: file.type, info: r && r.info, why } : { why };
    if (!file) { O.txt.textContent = `這段影片不能剪接（${why}）。可以改存「原始影片」`; O.cx.textContent = "關閉"; return; }
    ST.crumb("開始存檔", Math.round(file.size / 1048576)); if (file.size > bigMB() * 1048576) O.txt.textContent = "先停下背景的計算…"; dt = await diet(file.size, "回看"); if (over) { undiet(dt); dt = null; return; } try { const tm = performance.now(); O.txt.textContent = `讀取中（${(file.size / 1048576).toFixed(0)} MB）…`; file = await toMem(file); ST.crumb("讀進記憶體"); dlog("讀進記憶體", { mb: Math.round(file.size / 1048576), ms: Math.round(performance.now() - tm) }); } catch (e) { dlog("讀進記憶體失敗", String(e && (e.name || e.message) || e).slice(0, 60)); }
    if (over) return;
    O.txt.textContent = `做好了（${raw ? "原始影片" : its.length + " 桿"}・${(file.size / 1048576).toFixed(1)} MB・原畫質）`; O.ov.classList.add("done", "cut");
    await deliver(O, file, fin, ok, !!dt); };
