/* 我的球袋的資料（使用者 2026-12-20、12-28）：每支桿在不在袋子裡、平常距離、穩定度（一般／不穩定）、切球用不用它。
   存在這台裝置的 mi-caddie-ref（桿弟原本的鍵，舊資料不用搬）：{ c: { 桿名: [碼, 不穩定 0/1（原本叫「範圍大」）, 在袋子裡 0/1, "chip"＝切球用／"full"] }, ed: 1 }。第四格沒有就用預設；以前的「救球桿、練習中」（recovery、practice）讀成 "full"（2026-12-28 拿掉，碼數、範圍、在不在袋子裡都不動）。
   種類（木桿、鐵木桿、鐵桿、挖起桿）從桿名看，不用設、不存（LOCAL.typeOf；src/report/common.py 的 club_type 同一套）。
   預設值在 REPORT.bag.cat（src/report/caddie.py 的 bag_report）：[桿名, 簡稱, 預設碼數, 預設在不在袋子, "chip"／"full"]。
   桿弟（距離、穩定度、切球用）、成績的統計頁（照種類分組）、「我的球袋」頁都讀這一份。 */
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
      c[n] = v ? [r5(+v[0] || d0), v[1] ? 1 : 0, v[2] ? 1 : 0, role] : [med[n] ? r5(med[n]) : d0, 0, (rb.length ? rb.includes(n) : on0) ? 1 : 0, role]; });
    return { use: !ctx.hasRec || o.ed ? "set" : "rec", c, ed: o.ed ? 1 : 0 }; };
  const save = o => { try { localStorage.setItem(K, JSON.stringify(o)); return true; } catch (e) { return false; } };
  /* 失誤（切不上／打壞）、統計頁的切球成功率用：桿名 → "chip"（切球用）／"full"。看作者的高爾夫球資料時用作者的（authorRoles）；自己的資料用自己在「我的球袋」設的 */
  const roles = authorRoles => { if (typeof AV !== "undefined" && AV.on() && authorRoles) return authorRoles; const m = {}, c = read({}).c; Object.keys(c).forEach(n => { m[n] = c[n][3]; }); return m; };
  /* 切球用的最多兩支（使用者 2026-12-27）：袋子裡、打開「切球用」的，長的在前。以前存了超過兩支的不改資料，只取紀錄裡離旗桿 60 碼內最常用的兩支（cnt＝桿名 → 幾次），沒有紀錄取最長的兩支。c＝read().c；ok(桿名) 不成立的不算。桿弟寫「A／56」用 */
  const MAXC = 2, two = (c, cnt, ok) => { const a = Object.keys(c).filter(n => c[n][2] && c[n][3] === "chip" && (!ok || ok(n))), L = (x, y) => c[y][0] - c[x][0]; if (a.length > MAXC) { const k = n => (cnt && cnt[n]) || 0; a.sort((x, y) => k(y) - k(x) || L(x, y)); a.length = MAXC; } return a.sort(L); };
  /* 袋子裡有幾支（「設定」頁那一列）：和「我的球袋」頁打開時算的一樣 */
  const count = () => { let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {} const c = read({ bag: rec ? rec.bag : [], hasRec: !!rec }).c; return cat().filter(z => c[z[0]][2]).length; };
  return { K, typeOf, canChip, MAXC, two, cat, count, defRole, read, save, roles, r5, big: () => B().big || 1.8, reach: () => B().reach == null ? 0.1 : B().reach };
})();
if (typeof window !== "undefined") window.MYBAG = MYBAG;
