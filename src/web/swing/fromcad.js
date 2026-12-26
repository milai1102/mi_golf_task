  /* ---- 從桿弟按「錄影」進來（使用者 2026-12-25：在球場上錄一段不用切來切去；docs/2026-12/2026-12-25_桿弟錄影鍵與成績收合.md）----
     網址 swing.html#cam=球場|哪一區|第幾洞|在哪裡（開球區／剩 135 碼（離旗桿）／空的）：不停在主畫面、直接開相機；這一趟錄的每一段都記著是哪一洞（loc「南寶 B 第 5 洞・開球區」，和使用者自己寫的備註分開存；備註框的第一行先寫好它，note.js 的 split）；相機的「返回」回桿弟（桿弟停在原本那一洞）。
     直接從影片頁進相機的沒有這個 #，什麼都不變 */
  const QC = (() => { let a = null; try { const m = /^#cam=(.+)$/.exec(location.hash || ""); a = m ? decodeURIComponent(m[1]).split("|").map(x => x.trim().slice(0, 12)) : null; } catch (e) {} const on = !!(a && a[0]), loc = on ? [a[0], a[1], a[2] ? `第 ${a[2]} 洞` : ""].filter(Boolean).join(" ") + (a[3] ? "・" + a[3] : "") : null; let gone = false;
    /* 回桿弟：剛錄的那一段還在存就等它存好（最多 12 秒；真的來不及，錄影保險還在，下次打開影片頁會放進暫存區）。沒有網路時用上一頁（瀏覽器留著的那一份），不重新載入 */
    const back = async saving => { if (gone) return; gone = true; dlog("回桿弟", { saving: !!saving }); if (saving) { const o = h("div", "sw-qcw", root); MSG(o, "存檔中…"); const t0 = Date.now(); while (saving() && Date.now() - t0 < 12000) await sleep(150); } try { MILOG.flush(); } catch (e) {} if (navigator.onLine === false && history.length > 1) { history.back(); setTimeout(() => location.replace("caddie.html"), 1500); } else location.replace("caddie.html"); /* 換頁沒有成功（沒有網路）：主畫面回來，才有地方按 */ setTimeout(() => { gone = false; root.querySelectorAll(".sw-qcw").forEach(e => e.remove()); empty(); }, 5000); };
    /* 換頁之後沒有點擊，iPhone 不給問動作感應器的權限：先聽聽看，要不到就等使用者按錄影鍵那一下再問（問不問得到都不影響錄影） */ let tilt = on; const ask = click => { if (!on || (click && !tilt)) return; if (click) tilt = false; try { TILT.ask(); } catch (e) {} };
    return { on, loc, back, ask }; })();
  ST.qc = QC;
