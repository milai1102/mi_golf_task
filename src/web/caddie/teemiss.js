/* 開球忘了按（上場的第一下「＋」按在球道中間）：看這一下的位置算不算「不可能是開球」。純計算，caddie.js 在記第一桿的時候問一次。
   寧可漏、不能錯（補錯一桿比漏一桿糟），每一關都要過：
   ① 定位夠準（誤差 ACC 公尺內）；② 這一洞有真的位置（示意洞、還沒讀到的球場、發球台是猜的都不做）；③ 人在這一洞的路線旁邊（SIDE 碼內），而且沒有別洞的路線更近；
   ④ 離這一洞每一個發球台都超過 FAR 碼，而且離果嶺比最前面那個發球台還近 FAR 碼以上（最前面的看球場檔的發球台和計分卡最短的碼數；沒有計分卡的再往前算 NOCARD 碼）；
   ⑤ 不在別洞的發球台旁邊（TEE2 碼內）：那是畫面停在別洞，不是忘了按。
   三桿洞短：離發球台 60 碼以上、剩 50 碼以內才算。打壞、只走幾十碼的開球分不出來，不管它，記成績時再補。
   數字是用 623 次真的開球、607 次第二桿定的：docs/2027-01/2027-01-01_漏記的桿猜位置.md、tests/teemiss_node.js */
const TEEMISS = (() => {
  const ACC = 25, SIDE = 60, FAR = 80, NOCARD = 80, TEE2 = 50, OTHER = 10, hy = Math.hypot;
  const pathOf = H => H.path && H.path.length > 1 ? H.path : [H.tee, H.pin];
  /* 投影到路線：離旗桿還有幾碼（沿路線）、離路線幾碼 */
  const proj = (H, q) => { const P = pathOf(H); let left = 0, best = null; for (let i = P.length - 1; i > 0; i--) { const a = P[i - 1], b = P[i], vx = b[0] - a[0], vy = b[1] - a[1], L = hy(vx, vy) || 1, t = Math.max(0, Math.min(1, ((q[0] - a[0]) * vx + (q[1] - a[1]) * vy) / (L * L))), d = hy(q[0] - a[0] - t * vx, q[1] - a[1] - t * vy) * H.k; if (!best || d < best.side) best = { side: d, rem: (left + (1 - t) * L) * H.k }; left += L; } return best; };
  const teesOf = H => (H.tees && H.tees.length ? H.tees : []).concat([H.tee]), ok = H => !!(H && H.ll && H.tee && H.pin && !H.nopos && !H.sch && !H.unk && !H.ld);
  const near = (H, q) => Math.min(...teesOf(H).map(t => hy(t[0] - q[0], t[1] - q[1]) * H.k));
  /* H＝畫面上這一洞；others＝同一座球場的其他洞；px(H, 緯度, 經度)＝這一洞圖上的位置。回傳 ""＝是忘了按；其他＝為什麼不算 */
  const why = (H, others, px, lat, lon, acc) => {
    if (!ok(H) || H.tee_guess) return "nomap"; if (!(acc <= ACC)) return "acc"; if (!isFinite(lat) || !isFinite(lon)) return "nogps";
    const q = px(H, lat, lon), me = proj(H, q), d = near(H, q); if (me.side > SIDE) return "side";
    const front = Math.min(...teesOf(H).map(t => proj(H, t).rem)), f = H.par === 3 ? Math.min(front, H.ydF || Infinity) : H.ydF ? Math.min(front, H.ydF) : front - NOCARD;
    if (H.par === 3 ? !(me.rem <= 50 && d > 60 && f - me.rem > 50) : !(d > FAR && f - me.rem > FAR)) return "tee";
    for (const O of others) { if (!ok(O) || O === H) continue; const p = px(O, lat, lon); if (near(O, p) <= TEE2) return "othertee"; if (proj(O, p).side + OTHER < me.side) return "otherhole"; }
    return ""; };
  return { why, proj };
})();
if (typeof module !== "undefined") module.exports = TEEMISS;
