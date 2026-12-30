/* 錄影標的是哪一洞（使用者 2026-12-30：打完忘了切到下一洞就到下一個發球台錄，影片標成上一洞；docs/2026-12/2026-12-30_錄影自己認洞.md）：
   平常就是桿弟停著的那一洞；人的位置看得出來在別洞才改標那一洞。只改影片上的字，桿弟停在哪一洞、記桿、成績都不動。純計算，tests/camhole_node.js 用真的打球位置驗。
   pick(C 球場, 緯度, 經度, { j 區, n 第幾個, done 這一洞記好了, next 下一洞 {j,n}（後九還沒選＝每一區的第一洞，看站在哪一個發球台）, all 今天打的每一洞 [{j,n}] }) → 要改標的 { j, n }，不改＝null。看不準一律不改 */
const CAMHOLE = (() => {
  /* 發球台的圈 50 碼：八里第 17 洞開球的位置離資料裡的發球台 40 碼多（2026-12-27），40 碼會漏；這一洞還沒記好、人還在這一洞上時縮成 40 碼（IN），不然在球道上靠近下一洞的發球台會改錯 */ const TEE = 50, IN = 40, FAR = 60, NEAR = 30, SURE = 25;
  const seg = (p, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy, t = l ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l)) : 0; return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy); };
  /* 離這一洞的發球台（每一個梯台取最近的）、旗桿、中線各幾碼；沒有位置的洞＝null */
  const at = (C, q, lat, lon) => { const L = q && C.layouts[q.j], H = L && L.holes[q.n]; if (!H || !H.ll || H.sch || H.nopos) return null; const g = H.ll, dx = lon - g[1], dy = lat - g[0], p = [g[2] * dx + g[3] * dy + g[4], g[5] * dx + g[6] * dy + g[7]], yd = b => Math.hypot(p[0] - b[0], p[1] - b[1]) * H.k, pp = H.path && H.path.length > 1 ? H.path : [H.tee, H.pin]; let m = Infinity; for (let i = 1; i < pp.length; i++) m = Math.min(m, seg(p, pp[i - 1], pp[i]) * H.k);
    return { tee: Math.min(...(H.tees || []).concat([H.tee]).map(yd)), pin: yd(H.pin), line: m }; };
  const pick = (C, lat, lon, o) => { const me = at(C, o, lat, lon); if (!me) return null; let nq = o.next, nx = null; if (Array.isArray(nq)) { const A = nq.map(q => [q, at(C, q, lat, lon)]).filter(x => x[1]).sort((a, b) => a[1].tee - b[1].tee)[0]; nq = A && A[1].tee <= TEE ? A[0] : null; } nx = at(C, nq, lat, lon);
    /* 兩個發球台都在旁邊：比較近的那一個 */ if (nx && me.tee <= TEE && me.tee <= nx.tee) return null;
    /* 站在下一洞的發球台：這一洞記好了就是下一洞；還沒記，要比離這一洞的旗桿近（果嶺邊推桿、切球不算） */ if (nx && nx.tee <= (o.done || me.line > FAR ? TEE : IN)) return o.done || nx.tee < me.pin ? nq : null;
    /* 忘了切好幾洞：離這一洞很遠，站在別的發球台上（比離下一洞的球道還近：發球台常在前一洞的果嶺旁邊） */ if (me.tee > TEE && me.line > FAR) { let b = null; (o.all || []).forEach(q => { if (q.j === o.j && q.n === o.n) return; const x = at(C, q, lat, lon); if (x && x.tee <= SURE && (!b || x.tee < b.t)) b = { t: x.tee, q }; }); if (b && (!nx || b.t < nx.line)) return { j: b.q.j, n: b.q.n }; }
    /* 已經走到下一洞的球道上 */ if (nx && (o.done ? nx.line < me.line && nx.line <= FAR : me.line > FAR && nx.line <= NEAR)) return nq;
    return null; };
  return { pick, TEE }; })();
if (typeof module !== "undefined") module.exports = CAMHOLE;
