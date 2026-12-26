/* 看作者的高爾夫球資料（使用者 2026-12-18）：作者自己真實、長期的紀錄當範例。
   - 「關於 → 關於作者」和成績頁一場都沒有時的「看作者的高爾夫球資料」：下載網站上公開的 author_data.json（scripts/export_personal.py --public 產生），存在這台裝置（mi-av-data，存不下就只放這次開著的分頁），
     打開 mi-av 這個開關。開著的時候成績四頁、桿弟的「依紀錄」讀作者的資料；畫面和看自己的資料完全一樣，只有頁首版號鍵旁多一顆「範例」小鍵（使用者 2026-12-19：不能插橘色框破壞介面），點了開面板、可以「回到我的資料」。
   - 只換讀的來源：這台裝置自己的資料（mi-hist、mi-caddie-*、mi-caddie-rounds…）一個字都不讀寫；桿弟記的桿照樣記在自己的紀錄裡。
   - 「回到我的資料」＝關掉開關、丟掉暫存的檔，不刪任何自己的資料。
   - 作者自己要把它變成自己的：「關於 → 匯入備份」選同一個檔（backup.js 認得 mi-golf-history）。 */
const AV = (() => {
  const K = "mi-av", KD = "mi-av-data", FILE = "author_data.json", LABEL = "用作者的資料當範例", LABEL_ABOUT = "換成作者的資料（範例）";   /* 使用者 2026-12-20：「看」不對，會讓人誤會這個功能要幹什麼；成績空白頁寫「用作者的資料當範例」，關於頁的資料列寫「換成作者的資料（範例）」 */
  const J = s => { try { return JSON.parse(s); } catch (e) { return null; } };
  const flag = () => { try { return J(localStorage.getItem(K)); } catch (e) { return null; } };
  const raw = () => { let t = null; try { t = localStorage.getItem(KD); } catch (e) {} if (!t) try { t = sessionStorage.getItem(KD); } catch (e) {} return t; };
  let H = undefined;
  const on = () => !!flag();
  const hist = () => { if (H !== undefined) return H; H = null; const o = J(raw()); if (o && typeof LOCAL !== "undefined") { try { H = LOCAL.fromFile(o); } catch (e) { H = null; } } return H; };
  const meta = () => { const f = flag() || {}; return { n: f.n || 0, first: f.first || "", last: f.last || "" }; };
  const md = d => d ? (+d.slice(5, 7)) + "/" + (+d.slice(8, 10)) : "";
  const extent = () => { const m = meta(); return m.n ? `${m.n} 場・到 ${md(m.last)}` : ""; };
  const store = txt => { try { localStorage.setItem(KD, txt); try { sessionStorage.removeItem(KD); } catch (e) {} return "local"; } catch (e) {} try { localStorage.removeItem(KD); } catch (e) {} try { sessionStorage.setItem(KD, txt); return "session"; } catch (e) {} return ""; };
  /* 下載作者的檔、存起來、打開開關 */
  const load = async () => { const v = (typeof REPORT !== "undefined" && REPORT.ver) || ""; const r = await fetch(FILE + "?v=" + encodeURIComponent(v) + "&r=" + Date.now(), { cache: "no-store" }); if (!r.ok) throw new Error("HTTP " + r.status);
    const txt = await r.text(), o = J(txt); if (!o || o.app !== "mi-golf-history" || !Array.isArray(o.rounds)) throw new Error("檔案格式不對");
    const ds = o.rounds.map(R => R && R.r && R.r[1]).filter(Boolean).sort(); if (!store(txt)) throw new Error("這台裝置存不下");
    try { localStorage.setItem(K, JSON.stringify({ on: 1, n: ds.length, first: ds[0] || "", last: ds[ds.length - 1] || "", at: o.exported || "" })); } catch (e) { throw new Error("這台裝置存不下"); }
    H = undefined; return ds.length; };
  const start = async (btn, go) => { const lab = btn && (btn.querySelector("b") || btn), was = lab && lab.textContent; if (btn) { btn.disabled = true; lab.textContent = "下載中…"; }
    try { await load(); location.href = go || "index.html"; } catch (e) { if (btn) { btn.disabled = false; lab.textContent = was; } ASK("下載不了", { sub: "確認有網路再試一次", ok: "知道了", info: 1 }); } };
  const stop = () => { try { localStorage.removeItem(K); localStorage.removeItem(KD); } catch (e) {} try { sessionStorage.removeItem(KD); } catch (e) {} H = null; location.reload(); };
  /* 按鍵：用作者的資料當範例（成績空白頁、關於頁「資料與備份」裡各一個） */
  const button = (host, cls, go, label) => { const b = h("button", cls || "av-go", host, label || LABEL); b.type = "button"; b.addEventListener("click", () => start(b, go)); return b; };
  /* 頁首的「範例」小鍵（版號鍵旁邊，只在開著時有，不佔版面）：點了開小面板，說明正在看作者的資料＋「回到我的資料」 */
  const sheet = () => { const ex = extent(); ASK("正在看作者的資料", { sub: (ex ? ex + "\n" : "") + "你自己的資料都還在", ok: "回到我的資料", go: stop }); };
  const pill = () => { if (!on()) return; const t1 = document.getElementById("h1"); if (!t1 || t1.querySelector(".av-pill")) return; const b = h("button", "av-pill", t1, "範例"); b.type = "button"; b.title = "正在用作者的資料當範例"; b.addEventListener("click", sheet); };
  /* 手機（使用者 2026-12-26：「範例」的按鍵目的是要切回來，很奇怪）：看範例＝進去看，頁籤收起來，右下角「返回」就回到自己的 */
  const leave = () => { try { localStorage.removeItem(K); localStorage.removeItem(KD); } catch (e) {} try { sessionStorage.removeItem(KD); } catch (e) {} H = null; location.href = "index.html"; };
  const back = () => { if (document.querySelector("body>.bksq")) return; const b = h("button", "bksq", document.body); b.type = "button"; h("b", "", b, "‹"); h("span", "", b, "返回"); b.setAttribute("aria-label", "返回，不看作者的資料"); b.addEventListener("click", leave); h("div", "bksq-pad", document.body); };
  /* 開關開著、可是暫存的檔不見了（例如只放在分頁裡、分頁關掉了）：在背景重新下載一次再重新整理，下載不了就關掉開關 */
  const heal = () => { if (on() && !raw()) load().then(() => location.reload(), () => { try { localStorage.removeItem(K); } catch (e) {} }); };
  return { on, hist, meta, extent, start, stop, button, pill, back, leave, heal, K, KD, LABEL, LABEL_ABOUT };
})();
if (typeof window !== "undefined") window.AV = AV;
