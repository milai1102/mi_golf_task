/* 全站預先定位＋重開時回到上次那一頁（使用者 2026-12-18 晚上，docs/2026-12/2026-12-18_桿弟一條路與不等GPS.md）。
   這一段放在 <head> 裡自己一個 <script>，比頁面主程式（幾 MB 的資料）更早跑：
   ① 任何一頁打開、回到畫面就開始定位（只有已經給過權限的人：沒給過的在桿弟第一次用時才問），最後一次的位置存在 localStorage（mi-gps-last），
      桿弟一打開就先用它畫藍點和距離，再等新的定位；畫面切到背景就停，回來先要一次（maximumAge 0）再連續定位。
      桿弟頁只先要一次（連續定位由桿弟自己管，不開兩個 watch）；影片頁開著相機時停（錄影優先）。
   ② 加到主畫面的 App 被 iPhone 關掉、重開時（iPhone 從起始頁開）：回到上次看的那一頁（使用者 2026-12-18 晚上：桿弟、成績的哪一頁、影片、關於都一樣；mi-last-page）。
   這裡不能用 // 註解（和其他網頁片段一樣，build_report 會原樣插進頁面） */
window.MIGPS = (() => {
  const LK = "mi-gps-last", OK = "mi-gps-ok", path = location.pathname, isCad = /caddie\.html$/.test(path), isSw = /swing\.html$/.test(path);
  const geo = !!(navigator.geolocation && window.isSecureContext);
  const S = { wid: null, last: null, subs: [], tsubs: [], tm: [], visAt: Date.now(), visGot: false, openGot: false, on: false, held: false, n: 0, wAt: 0 };
  const ls = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} return null; };
  try { const o = JSON.parse(ls(LK) || "null"); if (o && isFinite(o.lat) && isFinite(o.lon) && isFinite(o.t)) S.last = o; } catch (e) {}
  const time = e => { S.tm.push(e); if (S.tm.length > 50) S.tm.shift(); S.tsubs.forEach(f => { try { f(e); } catch (er) {} }); try { if (typeof MILOG !== "undefined" && MILOG.add) MILOG.add("預先定位", e); } catch (er) {} };
  const put = (g, src) => { if (!g || !g.coords) return; const c = g.coords, now = Date.now(), r1 = v => v == null ? null : Math.round(v * 10) / 10; S.n++;
    S.last = { lat: +(+c.latitude).toFixed(6), lon: +(+c.longitude).toFixed(6), acc: r1(c.accuracy), t: now };
    /* 桿弟按＋時還在等定位（mi-gps-want＝按的時間），人就換到別頁（按「錄影」、切頁籤）：按下去 20 秒內第一個定位替它記著（mi-gps-got），回桿弟再填進那一桿（2026-12-25） */
    { const w = +ls("mi-gps-want") || 0; if (w && !(c.accuracy > 45)) { if (now - w < 20000) ls("mi-gps-got", JSON.stringify(Object.assign({ w }, S.last))); ls("mi-gps-want", null); } }
    if (now - S.wAt > 2000) { S.wAt = now; ls(LK, JSON.stringify(S.last)); } ls(OK, "1");
    if (!S.openGot) { S.openGot = true; time({ k: "open", ms: Math.round(performance.now()), src, acc: S.last.acc, page: path.split("/").pop() }); }
    if (!S.visGot) { S.visGot = true; time({ k: "vis", ms: now - S.visAt, src, acc: S.last.acc, page: path.split("/").pop() }); }
    if (src !== "cad") S.subs.forEach(f => { try { f(g); } catch (er) {} }); };
  const err = (e, src) => { if (e && e.code === 1) { ls(OK, null); stop(); S.on = false; } time({ k: "err", code: e && e.code, src }); };
  const opt = { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 };
  const once = src => { if (!geo) return; try { navigator.geolocation.getCurrentPosition(g => put(g, src), e => err(e, src), opt); } catch (e) {} };
  const stop = () => { if (S.wid != null) { try { navigator.geolocation.clearWatch(S.wid); } catch (e) {} S.wid = null; } };
  const camOn = () => isSw && !!document.querySelector(".sw-camon");
  const go = why => { if (document.visibilityState !== "visible") return; S.visAt = Date.now(); S.visGot = false; if (!geo || !S.on) return; if (camOn()) { S.held = true; stop(); return; } S.held = false; once(why); if (isCad) return; stop(); try { S.wid = navigator.geolocation.watchPosition(g => put(g, "watch"), e => err(e, "watch"), opt); } catch (e) {} };
  const start = () => { if (S.on) return; S.on = true; go("open"); };
  if (geo) {
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") go("vis"); else stop(); });
    addEventListener("pageshow", e => { if (e.persisted) go("vis"); });
    if (isSw) setInterval(() => { if (!S.on || document.visibilityState !== "visible") return; if (camOn()) { if (S.wid != null) { stop(); S.held = true; } } else if (S.held) go("cam"); }, 2000);
    const known = ls(OK) === "1";
    if (isCad && known) start();
    else { let done = false; const fb = () => { if (done) return; done = true; if (known) start(); };
      try { navigator.permissions.query({ name: "geolocation" }).then(st => { done = true; if (st.state === "granted") start(); else if (st.state === "denied") ls(OK, null); st.onchange = () => { if (st.state === "granted") start(); else { stop(); S.on = false; } }; }, fb); } catch (e) { fb(); } }
  }
  /* ② 重開 App 回到上次那一頁：每一頁打開時記下自己（mi-last-page，只記檔名，不記 # 和 ?：影片頁回到主畫面，不回到相機這種暫時的狀態）；加到主畫面的 App、這一次開啟的第一頁（sessionStorage 還沒有 mi-sess）、網址沒有 #／?、上次的不是這一頁時，換過去一次。站內換頁、一般瀏覽器不動 */
  const LP = "mi-last-page", here = path.split("/").pop() || "index.html";
  const jump = (() => { let first = false; try { first = !sessionStorage.getItem("mi-sess"); sessionStorage.setItem("mi-sess", String(Date.now())); } catch (e) { first = false; }
    const sa = (() => { try { return matchMedia("(display-mode: standalone)").matches || navigator.standalone === true || ls("__mi_sa") === "1"; } catch (e) { return false; } })();
    /* App 重開、打球中（mi-live，golive.js）：不管上次停在哪一頁，直接到上場的地圖 */
    if (first && !location.hash && !location.search) try { const o = JSON.parse(ls("mi-live") || "null"), d = new Date(), t = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); if (o && o.d === t && o.c) { const u = "caddie.html#live=" + encodeURIComponent(o.c); if (isCad) history.replaceState(null, "", u); else { location.replace(u); return "caddie.html"; } } } catch (e) {}
    let lp = null; try { lp = JSON.parse(ls(LP) || "null"); } catch (e) {}
    if (first && sa && !location.hash && !location.search && lp && typeof lp.p === "string" && /^[a-z]+\.html$/.test(lp.p) && lp.p !== here) { try { sessionStorage.setItem("mi-jump", JSON.stringify({ from: here, to: lp.p, age: Math.round((Date.now() - (lp.t || 0)) / 1000), t: Date.now() })); location.replace(lp.p); return lp.p; } catch (e) {} }
    /* 從桿弟按「錄影」進來的（swing.html#cam=…）是上場的一部分：App 被關掉再開回到桿弟，不停在影片主畫面（2026-12-25） */
    const mark = () => ls(LP, JSON.stringify({ p: isSw && /^#cam=/.test(location.hash) ? "caddie.html" : here, t: Date.now() })); mark(); addEventListener("pageshow", e => { if (e.persisted) mark(); }); return ""; })();
  return { last: () => S.last, sub: f => { S.subs.push(f); }, onTime: f => { S.tsubs.push(f); S.tm.forEach(e => { try { f(e); } catch (er) {} }); }, put: g => put(g, "cad"), started: () => S.on, watching: () => S.wid != null, jump, n: () => S.n };
})();
