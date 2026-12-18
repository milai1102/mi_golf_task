/* 新版（2026-12-18，先不上線）：把這台裝置上的資料（匯入的歷史＋桿弟記的場次，LOCAL.db()）算成各頁的圖，放進 REPORT.sections，boot.js 照常畫。
   - 成績的四頁（REPORT.local）：網站本身沒有任何人的成績。一場都沒有時，「場次」放兩張範例卡片（標「範例」，只是讓人看懂卡片長什麼樣子，不進任何統計）＋「用桿弟記第一場」；
     有一場以上，範例就完全不出現。資料不夠的圖寫「再記 N 場就會出現」。
   - 桿弟頁：有自己的紀錄就把「依紀錄」的模型換成這台裝置算的（LOCAL.caddieModel，和 Python 的 caddie_model 同一套）；沒有的人照舊只有「我設定的距離」。 */
(() => {
  if (typeof REPORT === "undefined" || typeof LOCAL === "undefined") return;
  const MIN_CLUB = 10, MIN_ROUNDS = 3, MIN_E = 10;
  const PAGES = { "index.html": ["rounds"], "data.html": ["club-distance", "score-trend", "handicap", "score-par", "putt-count"], "more.html": LOCAL.MORE || [], "courses.html": ["courses"] };
  const TITLES = { rounds: "場次", "club-distance": "各球桿擊球距離（碼）", "score-trend": "總桿的變化", handicap: "差點", "score-par": "各洞型每洞平均超出標準桿幾桿", "putt-count": "推桿：18 洞裡一推、兩推、三推各幾洞", courses: "打過的球場",
    "putt-holes": "每月的推桿：18 洞裡幾洞一推、兩推、三推", "club-recent": "各球桿：最近 10 場與過去比較（碼）", "seq-cost": "一洞裡全揮桿失敗幾次與該洞成績", "mishit-trend": "每場的打壞率", "mishit-club": "各球桿的打壞率（按季）", "seq-club": "各球桿的成功與失敗（由前後擊球判斷）",
    "seq-chain": "上一桿的結果會不會影響這一桿", chip: "切球之後還要幾桿進洞", "chip-once": "切球一次上果嶺的比例", "score-par-dist": "各洞型的成績分布", "length-par3": "三桿洞：洞長與成績", "length-par4": "四桿洞：洞長與成績", "length-par5": "五桿洞：洞長與成績",
    blowup: "爆桿的洞多打在哪裡", "putt-trend": "每場推桿數（換算 18 洞）", "putt-share": "推桿佔總桿的比例", "putt-par": "各洞型的推桿數", "putt-approach": "上果嶺那一桿的距離與推桿數", "putt-course": "各球場的推桿數" };

  /* ---- 範例卡片：編出來的兩場（不是任何人的成績），用同一套程式算成卡片 ---- */
  const sample = () => { const cc = REPORT.cc; if (!cc) return [];
    const C = cc.courses.find(c => c.layouts.some(L => L.holes.length >= 18 && L.holes.every(H => H[1]))) || cc.courses.find(c => c.layouts.some(L => L.holes.length >= 9 && L.holes.every(H => H[1]))); if (!C) return [];
    const L = C.layouts.find(L => L.holes.length >= 18 && L.holes.every(H => H[1])) || C.layouts.find(L => L.holes.length >= 9), HS = L.holes.slice(0, 18);
    const day = k => { const d = new Date(Date.now() - k * 86400000), p = v => String(v).padStart(2, "0"); return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate()); };
    const OFF = [[1, 0, 2, 1, 0, 1, 3, 1, 0, 1, 2, 0, 1, 1, 0, 2, 1, 1], [2, 1, 1, 0, 3, 1, 1, 2, 1, 0, 1, 2, 1, 0, 2, 1, 1, 2]], PUT = [[2, 2, 1, 2, 2, 3, 2, 2, 2, 2, 1, 2, 2, 3, 2, 2, 2, 2], [2, 3, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 3, 2, 2, 1, 2, 2]];
    const pick = d => d > 175 ? "鐵木桿" : d > 135 ? "7鐵" : d > 105 ? "9鐵" : d > 70 ? "P杆" : "A杆";
    const one = (j, ago) => { const h = [], s = []; let tot = 0, par = 0, nsh = 0;
      HS.forEach((H, i) => { const p = H[1], yd = H[3] || { 3: 150, 4: 360, 5: 500 }[p] || 360, st = p + OFF[j][i % 18], pu = Math.min(PUT[j][i % 18], st - 1), on = st - pu; let rem = yd;
        for (let k = 0; k < on; k++) { const last = k === on - 1, d = last ? rem : k === 0 && p > 3 ? Math.min(220 - 10 * j - (i % 3) * 8, Math.round(rem * 0.62)) : Math.max(10, Math.min(165, Math.round((rem - 30) / (on - k)) + (i % 4) * 6, rem - 15 * (on - 1 - k))), club = k === 0 && p > 3 && !last ? "一號木桿" : pick(d);
          s.push([i + 1, k + 1, club, k === 0 ? "TEE" : rem <= 60 ? "CHIP" : "APPROACH", k === 0 ? "TeeBox" : "Fairway", last ? "Green" : "Fairway", Math.round(d / 1.09361), d, Math.round(rem / 1.09361), Math.round(Math.max(0, rem - d) / 1.09361), "site", null, null]); rem = Math.max(0, rem - d); }
        h.push([i + 1, H[0], "", p, st, st - p, pu, "manual", 0, null, null, H[2] || Math.round(yd / 1.09361), yd, on, on, null]); tot += st; par += p; nsh += on; });
      return { key: "範例" + j, r: ["範例_" + j, day(ago), C.name, "", HS.length === 18 ? "full_18" : "nine", HS.length, tot, par, tot - par, nsh, 1, null, null, 0, null, null, C.short], h, s, x: {} }; };
    const cards = LOCAL.SECTIONS.rounds.f(LOCAL.makeDb([one(0, 6), one(1, 20)]), REPORT.targets || {}).data;
    cards.forEach(c => { c.tag = "範例"; c.sample = 1; }); return cards; };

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
  let D; try { D = LOCAL.db(); } catch (e) { console.error("LOCAL.db", e); D = LOCAL.makeDb([]); }
  const n = D.R.length; REPORT.meta = REPORT.meta.replace(/^(v[^・]*)/, "$1・這台裝置 " + n + " 場");
  const ids = PAGES[REPORT.page] || [], NS = REPORT.navshort || {}, out = [];
  ids.forEach(id => { const S = LOCAL.SECTIONS[id], base = { id, title: TITLES[id] || id, short: NS[id] || TITLES[id] || id, note: "", data: [], table: { head: [], rows: [] } };
    if (id === "rounds" && !n) { out.push(Object.assign(base, { kind: "roundlist", data: sample(), sample: 1, targets: REPORT.targets || {} })); return; }
    const need = S ? S.need(D) : 1; if (need > 0) { out.push(Object.assign(base, { kind: "need", need, none: !n && !out.some(x => x.none) })); return; }   /* 「用桿弟記一場」只放在第一張 */
    try { const sec = S.f(D, REPORT.targets || {}); sec.short = NS[id] || sec.title; out.push(sec); } catch (e) { console.error(id, e); out.push(Object.assign(base, { kind: "need", need: 0, none: !n })); } });
  REPORT.sections = out;
})();
DRAW.need = (sec, host) => { const b = h("div", "lneed", host); h("b", "", b, sec.need ? `再記 ${sec.need} 場就會出現` : "場次還不夠，這張圖算不出來"); if (sec.none) { const a = h("a", "", b, "用桿弟記一場 ›"); a.href = "caddie.html"; } };
