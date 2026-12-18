/* 把這台裝置上的資料（匯入的歷史＋桿弟記的場次，LOCAL.db()）算成各頁的圖，放進 REPORT.sections，boot.js 照常畫。
   - 成績的四頁（REPORT.local）：網站本身沒有任何人的成績。一場都沒有時最上面一行「還沒有成績。先看作者的高爾夫球資料當範例，或用桿弟記第一場。」＋上下兩顆大鍵（使用者 2026-12-18：不放編出來的範例卡片）；
     資料不夠的圖寫「再記 N 場就會出現」。
   - 看作者的高爾夫球資料（authorview.js）時，讀的是作者的檔，最上面一塊「正在看作者的高爾夫球資料」＋「回到原來的狀態」，場次最下面「用桿弟記你的第一場」。
   - 桿弟頁：有自己的紀錄（或正在看作者的高爾夫球資料）就把「依紀錄」的模型換成算出來的（LOCAL.caddieModel，和 Python 的 caddie_model 同一套）；沒有的人照舊只有「我設定的距離」。 */
(() => {
  if (typeof REPORT === "undefined" || typeof LOCAL === "undefined") return;
  const MIN_CLUB = 10, MIN_ROUNDS = 3, MIN_E = 10;
  const PAGES = { "index.html": ["rounds"], "data.html": ["club-distance", "score-trend", "handicap", "score-par", "putt-count"], "more.html": LOCAL.MORE || [], "courses.html": ["courses"] };
  const TITLES = { rounds: "場次", "club-distance": "各球桿擊球距離（碼）", "score-trend": "總桿的變化", handicap: "差點", "score-par": "各洞型每洞平均超出標準桿幾桿", "putt-count": "推桿：18 洞裡一推、兩推、三推各幾洞", courses: "打過的球場",
    "putt-holes": "每月的推桿：18 洞裡幾洞一推、兩推、三推", "club-recent": "各球桿：最近 10 場與過去比較（碼）", "seq-cost": "一洞裡全揮桿失敗幾次與該洞成績", "mishit-trend": "每場的打壞率", "mishit-club": "各球桿的打壞率（按季）", "seq-club": "各球桿的成功與失敗（由前後擊球判斷）",
    "seq-chain": "上一桿的結果會不會影響這一桿", chip: "切球之後還要幾桿進洞", "chip-once": "切球一次上果嶺的比例", "score-par-dist": "各洞型的成績分布", "length-par3": "三桿洞：洞長與成績", "length-par4": "四桿洞：洞長與成績", "length-par5": "五桿洞：洞長與成績",
    blowup: "爆桿的洞多打在哪裡", "putt-trend": "每場推桿數（換算 18 洞）", "putt-share": "推桿佔總桿的比例", "putt-par": "各洞型的推桿數", "putt-approach": "上果嶺那一桿的距離與推桿數", "putt-course": "各球場的推桿數" };

  /* ---- 桿弟頁：依紀錄的模型換成這台裝置算的 ---- */
  const caddie = () => { const sec = (REPORT.sections || []).find(s => s.kind === "caddie"); if (!sec || !sec.model || !REPORT.cc || !REPORT.cc.cad) return;
    const D = LOCAL.db(); if (!D.R.length) return;
    const H = LOCAL.hist(), imported = Object.keys(H.rounds || {}).length > 0, M = sec.model;
    /* 球袋：匯入歷史的人照網站設定的球袋（作者的 data/config.json，和原本的網站一樣）；只有桿弟紀錄的人用「我設定的距離」那張表裡的每一支桿 */
    const bag = imported ? REPORT.cc.cad.bag : ((M.ref && M.ref.cat) || []).map(z => z[0]);
    const m = LOCAL.caddieModel(D, { bag }), clubs = {}; Object.keys(m.clubs).forEach(c => { if (m.clubs[c].n >= MIN_CLUB) clubs[c] = m.clubs[c]; });
    if (Object.keys(clubs).length < 3 || LOCAL.nRounds(D) < MIN_ROUNDS) return;   /* 記到三支桿各 10 桿以上、3 場以上才換；之前照舊用「我設定的距離」 */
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
  if (av) out.push(Object.assign({ id: "av", title: "", short: "", kind: "avtop" }, X));
  else if (!n) out.push(Object.assign({ id: "first", title: "", short: "", kind: "lempty" }, X));
  ids.forEach(id => { const S = LOCAL.SECTIONS[id], base = { id, title: TITLES[id] || id, short: NS[id] || TITLES[id] || id, note: "", data: [], table: { head: [], rows: [] } };
    if (id === "rounds" && !n) return;
    const need = S ? S.need(D) : 1; if (need > 0) { out.push(Object.assign(base, { kind: "need", need })); return; }
    try { const sec = S.f(D, REPORT.targets || {}); sec.short = NS[id] || sec.title; out.push(sec); } catch (e) { console.error(id, e); out.push(Object.assign(base, { kind: "need", need: 0 })); } });
  if (av && REPORT.page === "index.html") out.push(Object.assign({ id: "mine", title: "", short: "", kind: "lmine" }, X));   /* 看作者的高爾夫球資料時：場次最下面一顆，馬上可以開始記自己的 */
  REPORT.sections = out;
})();
DRAW.need = (sec, host) => { const b = h("div", "lneed", host); h("b", "", b, sec.need ? `再記 ${sec.need} 場就會出現` : "場次還不夠，這張圖算不出來"); };
/* 一場都沒有（也沒在看作者的高爾夫球資料）：一行說明＋上下兩顆大鍵，和影片頁入口的「開相機錄／選影片」同一種（圖示＋標題＋一行小字；使用者 2026-12-18：「看作者的高爾夫球資料」就是範例，第一次來的人要一眼看懂） */
const LICO = { av: '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>', cad: '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 21V3l11 4.5L6 12"/><path d="M3 21h8"/></svg>' };
const lbig = (el, ico, title, sub) => { el.classList.add("lbig"); el.textContent = ""; const i = h("span", "lbico", el); i.innerHTML = ico; const t = h("span", "lbtx", el); h("b", "", t, title); if (sub) h("small", "", t, sub); return el; };
DRAW.lempty = (sec, host) => { const b = h("div", "lfirst l0", host); h("p", "", b, "還沒有成績。先看作者的高爾夫球資料當範例，或用桿弟記第一場。"); const col = h("div", "lfc", b);
  if (typeof AV !== "undefined") { const n = REPORT.avn && REPORT.avn.n; lbig(AV.button(col, "go", REPORT.page), LICO.av, AV.LABEL, n ? n + " 場真實紀錄・記一陣子之後會長這樣" : "真實紀錄・記一陣子之後會長這樣"); }
  const a = lbig(h("a", "go2", col), LICO.cad, "用桿弟記第一場", "上場時用桿弟記，成績會出現在這裡"); a.href = "caddie.html"; };
DRAW.lmine = (sec, host) => { const b = h("div", "lfirst lmine", host), row = h("div", "lfr", b), a = h("a", "go", row, "用桿弟記你的第一場 ›"); a.href = "caddie.html"; };
