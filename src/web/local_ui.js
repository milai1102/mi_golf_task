/* 把這台裝置上的資料（匯入的歷史＋桿弟記的場次，LOCAL.db()）算成各頁的圖，放進 REPORT.sections，boot.js 照常畫。
   - 成績的四頁（REPORT.local）：網站本身沒有任何人的成績。一場都沒有時最上面一行「還沒有成績。先用作者的資料當範例，或用桿弟記第一場。」＋上下兩顆大鍵（使用者 2026-12-18：不放編出來的範例卡片）；
     資料不夠的圖不出現、不寫（使用者 2026-12-22：「放一堆那種東西在那裡，根本就沒有用」）；記了幾場、整頁一張都還畫不出來時，只有一句「再記 N 場就有統計」。
   - 看作者的高爾夫球資料（authorview.js）時，讀的是作者的檔，頁首有「範例」小鍵，場次最下面「用桿弟記你的第一場」。
   - 桿弟頁：有自己的紀錄（或正在看作者的高爾夫球資料）就把「依紀錄」的模型換成算出來的（LOCAL.caddieModel，和 Python 的 caddie_model 同一套）；沒有的人照舊只有「我設定的距離」。 */
(() => {
  if (typeof REPORT === "undefined" || typeof LOCAL === "undefined") return;
  const MIN_CLUB = 10, MIN_ROUNDS = 3, MIN_E = 10;
  const PAGES = { "index.html": ["rounds"], "data.html": ["club-distance", "score-trend", "score-par"], "courses.html": ["courses"] };
  const TITLES = { rounds: "場次", "club-distance": "各球桿擊球距離（碼）", "score-trend": "總桿的變化", "score-par": "各洞型每洞平均超出標準桿幾桿", courses: "球場收集" };

  /* ---- 桿弟頁：依紀錄的模型換成這台裝置算的 ---- */
  /* 這台裝置的紀錄（看作者的資料時是作者的）算出的每支桿：桿弟的「依紀錄」和「我的球袋」頁的「紀錄 N 碼」共用。記到三支桿各 10 桿以上、3 場以上才算有；沒有回 null */
  const recModel = () => { if (!REPORT.cc || !REPORT.cc.cad) return null;
    const D = LOCAL.db(); if (!D.R.length) return null;
    const H = LOCAL.hist(), imported = Object.keys(H.rounds || {}).length > 0;
    /* 球袋：匯入歷史的人照網站設定的球袋（作者的 data/config.json，和原本的網站一樣）；只有桿弟紀錄的人用「我設定的距離」那張表裡的每一支桿 */
    const bag = imported ? REPORT.cc.cad.bag : ((REPORT.bag && REPORT.bag.cat) || []).map(z => z[0]);
    const m = LOCAL.caddieModel(D, { bag }), clubs = {}; Object.keys(m.clubs).forEach(c => { if (m.clubs[c].n >= MIN_CLUB) clubs[c] = m.clubs[c]; });
    if (Object.keys(clubs).length < 3 || LOCAL.nRounds(D) < MIN_ROUNDS) return null;
    return { D, H, m, clubs }; };
  LOCAL.recClubs = () => { try { const r = recModel(); return r ? { clubs: r.clubs, bag: r.m.bag.filter(c => c in r.clubs) } : null; } catch (e) { return null; } };
  const caddie = () => { const sec = (REPORT.sections || []).find(s => s.kind === "caddie"); if (!sec || !sec.model) return;
    const r = recModel(); if (!r) return;   /* 之前照舊用「我設定的距離」 */
    const { D, H, m, clubs } = r, M = sec.model;
    M.clubs = clubs; M.bag = m.bag.filter(c => c in clubs); M.today = {}; Object.keys(m.today).forEach(c => { if (c in clubs) M.today[c] = m.today[c]; }); M.shots = m.shots;
    if (LOCAL.nRounds(D) >= MIN_E && "FRT".split("").every(g => m.E[g] && m.E[g].length)) { M.E = m.E; M.green = m.green; M.bunker = m.bunker; }   /* 「還要幾桿」的表：自己的場次夠多才換，不然用網站內建的 */
    if (H.cad) { M.lat = H.cad.lat || {}; M.cov = H.cad.cov || {}; if (H.cad.latr) M.latr = H.cad.latr; if (H.cad.covr) M.covr = H.cad.covr; }
    M.device = 1; };
  if (REPORT.page === "caddie.html") { try { caddie(); } catch (e) { console.error("local caddie", e); } }

  if (!REPORT.local) return;
  if (typeof AV !== "undefined" && AV.on() && !AV.hist()) AV.heal();   /* 開關開著、暫存的檔不見了：背景重新下載 */
  const av = !!LOCAL.avOn();
  let D; try { D = LOCAL.db(); } catch (e) { console.error("LOCAL.db", e); D = LOCAL.makeDb([]); }
  const n = D.R.length; REPORT.meta = REPORT.meta.replace(/^(v[^・]*)/, "$1・" + (av ? "作者的資料 " : "這台裝置 ") + n + " 場");
  const ids = PAGES[REPORT.page] || [], NS = REPORT.navshort || {}, out = [], X = { note: "", data: [], table: { head: [], rows: [] } };
  if (!av && !n && REPORT.page !== "courses.html") out.push(Object.assign({ id: "first", title: "", short: "", kind: "lempty" }, X));
  let lack = Infinity; ids.forEach(id => { const S = LOCAL.SECTIONS[id], base = { id, title: TITLES[id] || id, short: NS[id] || TITLES[id] || id, note: "", data: [], table: { head: [], rows: [] } };
    if (id === "rounds" && !n) return;
    const need = S ? S.need(D) : 1; if (need > 0) { lack = Math.min(lack, need); return; }
    try { const sec = S.f(D, REPORT.targets || {}); sec.short = NS[id] || sec.title; out.push(sec); } catch (e) { console.error(id, e); out.push(Object.assign(base, { kind: "need", need: 0 })); } });
  if (n && !out.length && isFinite(lack)) out.push(Object.assign({ id: "need", title: "", short: "", kind: "need", need: lack }, X));
  if (av && REPORT.page === "index.html") out.push(Object.assign({ id: "mine", title: "", short: "", kind: "lmine" }, X));   /* 看作者的高爾夫球資料時：場次最下面一顆，馬上可以開始記自己的 */
  REPORT.sections = out;
})();
DRAW.need = (sec, host) => { const b = h("div", "lneed", host); MSG(h("b", "", b), sec.need ? `再記 ${sec.need} 場就有統計` : "這張圖畫不出來"); };
/* 一場都沒有（也沒在看作者的高爾夫球資料）：一行說明＋上下兩顆大鍵，和影片頁入口的「開相機錄／選影片」同一種（圖示＋標題＋一行小字；使用者 2026-12-18：「看作者的高爾夫球資料」就是範例，第一次來的人要一眼看懂） */
const LICO = { av: '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>', cad: '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 21V3l11 4.5L6 12"/><path d="M3 21h8"/></svg>' };
const lbig = (el, ico, title, sub) => { el.classList.add("lbig"); el.textContent = ""; const i = h("span", "lbico", el); i.innerHTML = ico; const t = h("span", "lbtx", el); h("b", "", t, title); if (sub) h("small", "", t, sub); return el; };
DRAW.lempty = (sec, host) => { if (REPORT.page === "index.html" && typeof RSCHED !== "undefined") { const lv = typeof RTODAY !== "undefined" ? RTODAY.section(host) : []; RSCHED.section(host, null, lv); if (typeof RTODAY !== "undefined") RTODAY.bares().forEach(b => RTODAY.bareEl(host, b)); } const b = h("div", "lfirst l0", host); MSG(h("p", "", b), "還沒有成績。先用作者的資料當範例，或用桿弟記第一場。"); const col = h("div", "lfc", b);
  if (typeof AV !== "undefined") { const n = REPORT.avn && REPORT.avn.n; lbig(AV.button(col, "go", REPORT.page), LICO.av, AV.LABEL, (n ? n + " 場" : "") + "真實紀錄"); }
  const a = lbig(h("a", "go2", col), LICO.cad, "用桿弟記第一場", "成績會出現在這裡"); a.href = "caddie.html"; };
DRAW.lmine = (sec, host) => { const b = h("div", "lfirst lmine", host), row = h("div", "lfr", b), a = h("a", "go", row, "用桿弟記你的第一場 ›"); a.href = "caddie.html"; };
