/* 切頁籤先在背景準備好（使用者 2026-12-19：在桿弟點「成績」有時頓很久；docs/2026-12/2026-12-19_切頁籤的速度.md）。
   頁籤是四個獨立的網頁，GitHub Pages 的 HTML 只快取 10 分鐘（max-age=600）：在桿弟待超過 10 分鐘再點，就要整頁重抓（成績 1.3 MB，壓縮後約 410 KB）再解析。
   所以每一頁打開、閒下來之後，把另外幾個頁籤的 HTML 用「問一下有沒有改」（If-None-Match，沒改只回 304）抓進瀏覽器快取，之後每 8 分鐘（畫面看得到時）再問一次，快取一直是新的。
   不抓的情況：省流量模式、2G／3G、錄影頁（錄影優先，不和相機搶）、分頁在背景。不讀內容、不解析，只放進快取。
   這裡不能用 // 註解（行內程式會被接在一起） */
(() => {
  if (!/^https?:/.test(location.protocol) || /swing\.html$/.test(location.pathname)) return;
  const cn = navigator.connection || {}, slow = () => cn.saveData || /(^|-)[23]g$/.test(cn.effectiveType || ""), EVERY = 8 * 60 * 1000;
  let last = 0, busy = false;
  const run = async () => {
    if (busy || document.hidden || slow()) return; busy = true; last = Date.now();
    try {
      const me = location.pathname.split("/").pop() || "index.html", seen = new Set([me]);
      const hs = [...document.querySelectorAll("#ptabs a[href]")].map(a => a.getAttribute("href").split("#")[0]).filter(x => x && !/^https?:|^\?/.test(x));
      for (const u of hs) {
        if (seen.has(u)) continue; seen.add(u); if (document.hidden) break;
        try { const r = await fetch(u, { cache: "no-cache", credentials: "same-origin" }); await r.arrayBuffer(); } catch (e) {}
        await new Promise(ok => setTimeout(ok, 1500));
      }
    } catch (e) {}
    busy = false;
  };
  const idle = f => (window.requestIdleCallback ? requestIdleCallback(f, { timeout: 8000 }) : setTimeout(f, 3000));
  const go = () => setTimeout(() => idle(run), 6000);
  if (document.readyState === "complete") go(); else addEventListener("load", go, { once: true });
  setInterval(() => { if (!document.hidden && Date.now() - last > EVERY) idle(run); }, 60000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden && last && Date.now() - last > EVERY) idle(run); });
})();
