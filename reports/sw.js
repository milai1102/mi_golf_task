/* 沒有網路也打得開（國外沒開漫遊、山上沒訊號；docs/2027-01/2027-01-02_國外沒有地圖.md）。
   只做一件事：打開網頁時先向網路拿最新的，拿不到（或 5 秒還沒來）才用上一次存在手機裡的那一份。按「更新」（?r=）一定等網路，不會拿到舊的。
   其他的東西（圖、影片、程式庫、空拍、檢查新版）都不經過這裡。任何一步出錯就當作沒有這個檔。 */
const BOX = "mi-pages-1", WAIT = 5000;
const key = u => { const p = new URL(u); return p.origin + (p.pathname.endsWith("/") ? p.pathname + "index.html" : p.pathname); };
const isPage = u => { const p = new URL(u); return p.origin === self.location.origin && /(\/|\.html)$/.test(p.pathname); };
const keep = async (u, r) => { try { if (!r || r.status !== 200 || r.redirected || r.type !== "basic") return; const c = await caches.open(BOX); await c.put(key(u), r); } catch (e) {} };
const old = async u => { try { const c = await caches.open(BOX); return await c.match(key(u)); } catch (e) { return undefined; } };
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil((async () => { try { for (const k of await caches.keys()) if (k.startsWith("mi-pages-") && k !== BOX) await caches.delete(k); } catch (er) {} await self.clients.claim(); })()));
self.addEventListener("fetch", e => {
  const q = e.request; if (q.method !== "GET" || !isPage(q.url)) return;
  const must = new URL(q.url).searchParams.has("r");
  if (q.mode !== "navigate") { if (must) return; e.respondWith((async () => { const r = await fetch(q); e.waitUntil(keep(q.url, r.clone())); return r; })()); return; }
  const net = fetch(q).then(r => { const c = r.clone(); e.waitUntil(keep(q.url, c)); return r; });
  e.respondWith((async () => {
    const had = old(q.url); if (must) return net.catch(async er => { const h = await had; if (h) return h; throw er; });
    const late = new Promise(ok => setTimeout(async () => { const h = await had; if (h) ok(h); }, WAIT));
    return Promise.race([net.catch(async er => { const h = await had; if (h) return h; throw er; }), late]);
  })());
  e.waitUntil(net.catch(() => {}));
});
