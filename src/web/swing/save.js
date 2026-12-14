  /* ---- 存檔：剪接、原畫質（使用者 2026-12-13 21:53–22:20）----
     三個選項：這一桿／全部 N 桿（合成一個檔）／原始檔。前兩種用 SWING.mp4Cut 只剪接不重新壓縮，每一桿在新檔裡的時間、人的範圍寫在檔案裡（MIsw）；
     原始檔也走同一條（整段一段），只是把「開頭先空 0.04 秒」拿掉，第一格在第 0 秒（照片的縮圖才不會是黑的，使用者 2026-12-13 23:16）。
     有骨架、紅線的影片暫停不存（exportClips 留著，第二階段再決定）。剪接幾十毫秒就好，所以按了直接叫出分享選單 */
  const headOf = async file => { const mv = await moovOf(file); if (!mv) return null; const b = new Uint8Array(await file.slice(0, 64).arrayBuffer()); let ft = null;
    if (b.length >= 8 && String.fromCharCode(b[4], b[5], b[6], b[7]) === "ftyp") { const sz = ((b[0] << 24) | (b[1] << 16) | (b[2] << 8) | b[3]) >>> 0; if (sz >= 8 && sz < 4096) ft = new Uint8Array(await file.slice(0, sz).arrayBuffer()); }
    const o = new Uint8Array((ft ? ft.length : 0) + mv.length); if (ft) o.set(ft, 0); o.set(mv, ft ? ft.length : 0); return { head: o, qt: !!ft && String.fromCharCode(ft[8], ft[9], ft[10], ft[11]) === "qt  " }; };
  const cutName = (V, n, raw, qt) => { const d = new Date(V.when || Date.now()), z = x => String(x).padStart(2, "0"), zm = V.zoom && V.zoom < 0.99 ? "_z" + Math.round(V.zoom * 100) : ""; return `swing_${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}_${z(d.getHours())}${z(d.getMinutes())}_${raw ? "原始" : n + "桿"}${zm}.${qt ? "mov" : "mp4"}`; };
  const cutMeta = (V, its, raw) => map => { const m = t => (t == null || !(t === t) ? null : map(t)), ver = ((document.querySelector(".pmeta") || {}).textContent || "").match(/^v\d+/);
    return { app: "mi_golf_task", ver: ver ? ver[0] : "", src: V.name || "", srcWhen: V.when || null, fd: V.fd || null, zoom: V.zoom || 1, aim: V.aim || null, raw: !!raw,
      shots: its.map(it => { const S = it.s, k = S.keys || {}, b = S.box; return { n: shotNo(it), t0: m(S.t0), t1: m(S.t1), addr: m(k.addr), top: m(k.top), hit: m(k.hit), fin: m(k.fin), srcHit: k.hit != null ? +k.hit.toFixed(3) : null, chip: !!S.chip, box: b ? b.map(v => +(+v).toFixed(3)) : null }; }) }; };
  /* 交出檔案：電腦直接下載；手機叫分享選單（被擋就留一顆「存到手機」）；除錯模式另外帶除錯紀錄 */
  const deliver = async (O, file, fin) => { const extra = dbgFiles(), all = [file].concat(extra), dl1 = f => { const a = document.createElement("a"), u = URL.createObjectURL(f); a.href = u; a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); }, dl = () => all.forEach((f, i) => setTimeout(() => dl1(f), i * 400)), canAll = () => { try { return !!(navigator.canShare && navigator.canShare({ files: all })); } catch (e) { return false; } }, set = () => (canAll() ? all : [file]);
    if (window.matchMedia && matchMedia("(hover: hover) and (pointer: fine)").matches) { dl(); O.txt.textContent += "・已下載到「下載」資料夾"; O.cx.remove(); const again = h("button", "sw-save", O.ov, "再下載一次"), cl = h("button", "sw-cxl", O.ov, "關閉"); again.type = cl.type = "button"; again.addEventListener("click", dl); cl.addEventListener("click", fin); return; }
    try { if (navigator.canShare && navigator.canShare({ files: set() })) { await navigator.share({ files: set() }); dlog("直接分享", "ok " + set().length); if (!extra.length || canAll()) return fin(); } } catch (e) { dlog("直接分享", String(e && e.name || e)); }
    O.cx.remove(); const sv = h("button", "sw-save need", O.ov, "存到手機"), cl = h("button", "sw-cxl", O.ov, "關閉"); sv.type = cl.type = "button"; cl.addEventListener("click", fin);
    sv.addEventListener("click", async () => { try { if (navigator.canShare && navigator.canShare({ files: set() })) { await navigator.share({ files: set() }); if (!extra.length || canAll()) return fin(); return; } } catch (e) { if (e && e.name === "AbortError") return; dlog("分享失敗", String(e && e.name || e)); } dl(); fin(); });
    if (extra.length && !canAll()) extra.forEach(f => { const b = h("button", "sw-cxl", O.ov, "存除錯紀錄"); b.type = "button"; b.addEventListener("click", async () => { try { if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f] }); return; } } catch (e) { if (e && e.name === "AbortError") return; } dl1(f); }); }); };
  const saveCut = async (V, its, raw, done) => { root.classList.add("sw-busy"); let over = false; const fin = () => { if (over) return; over = true; root.classList.remove("sw-busy"); O.ov.remove(); done(); }, O = overlay(() => fin()); O.bar.remove(); O.txt.textContent = raw ? "準備原始檔…" : "剪接中…";
    const t0 = performance.now(); let file = null, why = "", r = null;
    try { const H = V.file ? await headOf(V.file) : null; if (!H) why = "不是 MP4／MOV"; else { r = SWING.mp4Cut(H.head, raw ? [{ t0: 0, t1: 1e9 }] : its.map(it => ({ t0: it.s.t0, t1: it.s.t1 })), cutMeta(V, raw ? [] : its, raw)); if (r.err) why = r.err; else file = new File([r.head].concat(r.ranges.map(([o, l]) => V.file.slice(o, o + l))), cutName(V, its.length, raw, H.qt), { type: H.qt ? "video/quicktime" : "video/mp4" }); } } catch (e) { why = String(e && e.message || e).slice(0, 160); }
    if (over) return;
    if (!file && raw && V.file) { file = V.file; why = "原檔照舊（" + why + "）"; }
    dlog("存檔", { raw: !!raw, n: its.length, ok: !!file, why, size: file ? file.size : 0, src: V.file ? V.file.size : 0, segs: r && r.info ? r.info.segs.length : 0, ms: Math.round(performance.now() - t0) });
    ST.lastCut = file ? { name: file.name, size: file.size, type: file.type, info: r && r.info, why } : { why };
    if (!file) { O.txt.textContent = `這段影片不能剪接（${why}）。可以改存「原始檔」`; O.cx.textContent = "關閉"; return; }
    O.txt.textContent = `做好了（${raw ? "原始檔" : its.length + " 桿"}・${(file.size / 1048576).toFixed(1)} MB・原畫質）`; O.ov.classList.add("done", "cut");
    await deliver(O, file, fin); };
