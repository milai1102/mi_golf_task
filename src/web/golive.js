/* 打球中打開 App，直接到桿弟（使用者 2026-12-28：「將長按退化到如果是在打球的過程，按一下長按之後程式自己判斷就跳到桿弟的功能」；docs/2026-12/2026-12-28_打開就問新增擊球點.md）
   打球中＝按了「上場」、選好球場、還沒打完：桿弟每次畫圖留一份 mi-live＝{ d: 今天, c: 球場 }，打完、刪掉就拿掉。只看這一件，不看人在不在球場、停在哪一頁、怎麼打開的（網頁分不出長按還是點圖示）。
   只在「打開」的那一下換：從背景回來（這裡）、App 被關掉重開（gps_pre.js 的 jump）。進來之後要切去成績、影片、設定都可以，不會再拉回來。什麼都不記。
   不換的時候：已經在上場的地圖；正在錄影、存影片、選檔案、分享（換頁會斷掉）。 */
const GOLIVE = (() => {
  const isCad = /caddie\.html$/.test(location.pathname); let away = false, pick = 0, share = 0;
  const on = () => { try { const o = JSON.parse(localStorage.getItem("mi-live") || "null"), d = new Date(), t = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); return o && o.d === t && o.c ? o.c : null; } catch (e) { return null; } };
  /* 站內換頁、滑回上一頁也會收到「回到畫面」，那不是打開 App */ addEventListener("pagehide", () => { away = true; }); addEventListener("pageshow", e => { if (e.persisted) setTimeout(() => { away = false; }, 800); });
  document.addEventListener("click", e => { if (e.target && e.target.matches && e.target.matches('input[type="file"]')) pick = Date.now(); }, true); ["change", "cancel"].forEach(k => document.addEventListener(k, e => { if (e.target && e.target.type === "file") setTimeout(() => { pick = 0; }, 1500); }, true));
  try { const f = navigator.share; if (f) navigator.share = (...a) => { share = Date.now(); const end = () => setTimeout(() => { share = 0; }, 1500); let p; try { p = f.apply(navigator, a); } catch (e) { end(); throw e; } Promise.resolve(p).then(end, end); return p; }; } catch (e) {}
  const busy = () => { const n = Date.now(); try { return away || n - pick < 300000 || n - share < 180000 || !!document.querySelector(".sw-camon,.sw-busy,.sw-lsvp"); /* 相機開著、回看存檔、暫存區存檔的面板 */ } catch (e) { return false; } };
  const back = () => { const c = on(); if (!c || busy() || (isCad && window.__cadLive && window.__cadLive())) return; try { sessionStorage.removeItem("mi-back-from"); } catch (e) {} const u = "#live=" + encodeURIComponent(c); if (isCad) { location.hash = u; location.reload(); } else location.href = "caddie.html" + u; };
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") back(); });
  return { on, busy };
})();
