/* 我的球袋的資料（使用者 2026-12-20、12-28）：每支桿在不在袋子裡、平常距離、從哪裡打到哪裡、切球用不用它。
   存在這台裝置的 mi-caddie-ref（桿弟原本的鍵，舊資料不用搬）：{ c: { 桿名: [碼, 以前的「不穩定」0/1, 在袋子裡 0/1, "chip"＝切球用／"full", [偏短, 偏遠]（自己拉過才有）] }, ed: 1, m: { 桿名: "廠牌型號" }（自己寫的，只有「我的球袋」頁用；推桿只有型號，沒有碼數、不在 c 裡） }。第四格沒有就用預設；以前的「救球桿、練習中」（recovery、practice）讀成 "full"（2026-12-28 拿掉，碼數、範圍、在不在袋子裡都不動）。
   種類（木桿、鐵木桿、鐵桿、挖起桿）從桿名看，不用設、不存（LOCAL.typeOf；src/report/common.py 的 club_type 同一套）。
   預設值在 REPORT.bag.cat（src/report/caddie.py 的 bag_report）：[桿名, 簡稱, 預設碼數, 預設在不在袋子, "chip"／"full"]。
   桿弟（距離、範圍、切球用）、成績的統計頁（照種類分組）、「我的球袋」頁都讀這一份。 */
const MYBAG = (() => {
  const K = "mi-caddie-ref";
  const B = () => (typeof REPORT !== "undefined" && REPORT.bag) || { cat: [], big: 1.8, reach: 0.1 }, cat = () => B().cat || [];
  const typeOf = n => LOCAL.typeOf(n);
  /* 切球用：預設 A 桿和幾度的挖起桿。能設的只有挖起桿、7 到 9 號鐵（長桿不會拿來切） */
  const defRole = (n, z) => (z && z[4] ? z[4] === "chip" : n === "A杆" || /度$/.test(n)) ? "chip" : "full", canChip = n => typeOf(n) === "wedge" || /^[789]鐵/.test(n);
  const r5 = v => Math.max(5, Math.min(400, Math.round(v / 5) * 5));
  const raw = () => { let o = null; try { o = JSON.parse(localStorage.getItem(K) || "null"); } catch (e) {} return o && typeof o === "object" ? o : {}; };
  /* 讀：ctx.med＝{桿名: 自己紀錄的平常距離}、ctx.bag＝紀錄裡常用的桿名、ctx.hasRec＝有沒有足夠的紀錄。沒有紀錄的人一律「依設定」；有紀錄的人在「我的球袋」改過任何東西（ed）就依設定，沒改過依紀錄（使用者 2026-12-20：球袋頁不用切換「我的紀錄｜我設定的距離」，每支桿的距離下面已經寫了紀錄） */
  const read = ctx => { ctx = ctx || {}; const o = raw(), c = {}, med = ctx.med || {}, rb = ctx.bag || [];
    cat().forEach(z => { const n = z[0], d0 = z[2], on0 = z[3], v = o.c && Array.isArray(o.c[n]) ? o.c[n] : null, role = v && v[3] ? (v[3] === "chip" ? "chip" : "full") : defRole(n, z);
      c[n] = v ? [r5(+v[0] || d0), v[1] ? 1 : 0, v[2] ? 1 : 0, role].concat(Array.isArray(v[4]) && v[4].length === 2 ? [fitR(r5(+v[0] || d0), +v[4][0] || 0, +v[4][1] || 0)] : []) : [med[n] ? r5(med[n]) : d0, 0, (rb.length ? rb.includes(n) : on0) ? 1 : 0, role]; });
    const m = {}; if (o.m && typeof o.m === "object") cat().map(z => z[0]).concat("推桿").forEach(n => { const t = o.m[n]; if (typeof t === "string" && t.trim()) m[n] = t.trim().slice(0, 30); });
    return { use: !ctx.hasRec || o.ed ? "set" : "rec", c, ed: o.ed ? 1 : 0, m }; };
  /* 一支桿從哪裡打到哪裡（使用者 2026-12-31，取代「穩定度」）：[偏短, 偏遠]，十球有八球落在裡面，打壞的不算。自己拉過的存在第五格；沒拉過＝自己的紀錄（十分位到九十分位，10 球以上），沒有紀錄＝一般球友打得多散（GENS 的木桿 −16%／+10%，其他 −20%／+12%，×1.28）。以前設「不穩定」的（第二格 1）沒拉過就放大 big 倍 */
  const fitR = (d, lo, hi) => [Math.max(Math.round(d * 0.12) * 5, Math.min(d - 5, Math.round(lo / 5) * 5)), Math.max(d + 5, Math.round(hi / 5) * 5)];
  const autoR = (n, d, un, S) => { const g = typeOf(n) === "wood" ? [0.16, 0.1] : [0.2, 0.12], K = un ? B().big || 1.8 : 1; let lo = 1 - 1.28 * g[0], hi = 1 + 1.28 * g[1]; if (S && S.length >= 10) { const q = f => S[Math.min(S.length - 1, Math.floor(S.length * f))]; lo = q(0.1); hi = q(0.9); } return fitR(d, d * (1 + (lo - 1) * K), d * (1 + (hi - 1) * K)); };
  /* 一支桿的紀錄 → 全揮、沒打壞的占平常距離幾成，小到大（autoR 的 S）。C＝{ med, s: [[離旗桿, 前進, …, 第 5 個＝罰桿]] } */
  const recS = C => (C && Array.isArray(C.s) ? C.s.filter(x => x[0] >= C.med * 1.2 && !x[4] && x[1] >= C.med * 0.7).map(x => x[1] / C.med).sort((a, b) => a - b) : []);
  /* 桿弟用：自己拉的範圍是平常的幾倍 [往短, 往遠]。沒拉過＝1、以前設「不穩定」的＝big（和改之前一模一樣）。0.4–2.5 倍 */
  const spread = (n, v, S) => { const b = B().big || 1.8; if (!v) return [1, 1]; if (!v[4]) return v[1] ? [b, b] : [1, 1]; const d = v[0], a = autoR(n, d, 0, S), k = (x, y) => Math.max(0.4, Math.min(2.5, x / y)); return [k(d - v[4][0], d - a[0]), k(v[4][1] - d, a[1] - d)]; };
  const save = o => { try { localStorage.setItem(K, JSON.stringify(o)); return true; } catch (e) { return false; } };
  /* 失誤（切不上／打壞）、統計頁的切球成功率用：桿名 → "chip"（切球用）／"full"。看作者的高爾夫球資料時用作者的（authorRoles）；自己的資料用自己在「我的球袋」設的 */
  const roles = authorRoles => { if (typeof AV !== "undefined" && AV.on() && authorRoles) return authorRoles; const m = {}, c = read({}).c; Object.keys(c).forEach(n => { m[n] = c[n][3]; }); return m; };
  /* 切球用的：袋子裡、打開「切球用」的全部，幾支都可以（使用者 2027-01-01），長的在前。c＝read().c；ok(桿名) 不成立的不算 */
  const chips = (c, ok) => Object.keys(c).filter(n => c[n][2] && c[n][3] === "chip" && (!ok || ok(n))).sort((x, y) => c[y][0] - c[x][0]);
  /* 袋子裡有幾支（「設定」頁那一列）：和「我的球袋」頁打開時算的一樣 */
  const count = () => { let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {} const c = read({ bag: rec ? rec.bag : [], hasRec: !!rec }).c; return cat().filter(z => c[z[0]][2]).length; };
  return { autoR, fitR, recS, spread, K, typeOf, canChip, chips, cat, count, defRole, read, save, roles, r5, big: () => B().big || 1.8, reach: () => B().reach == null ? 0.1 : B().reach };
})();
if (typeof window !== "undefined") window.MYBAG = MYBAG;
