/* 「先揮兩下再打」與「上桿短、收桿高」（2026-12-25，docs/2026-12/2026-12-25_先揮兩下再打.md）：core.js 的 SWING.detect、hitchk.js 的 SWING.sndLevel／SWING.hitPost。
   tests/fixtures/compact_1225.json＝球場 7 段錄影開頭的姿勢數字（每一格 [秒, 雙手高度, 雙手左右, 軀幹長, 身體左右]，沒有影像）；擊球時間是逐格看球離開球座的那一格。
   用法（repo 根目錄）：node tests/firstswing_node.js */
const fs = require("fs"), path = require("path"), W = path.join(__dirname, "../src/web/swing/"); global.localStorage = { getItem: () => null };
const src = ["core.js", "ball.js"].map(n => fs.readFileSync(W + n, "utf8")).join(""), i0 = src.indexOf("const SWING"), j0 = src.indexOf("})();", i0), SWING = eval("(" + src.slice(src.indexOf("(() =>", i0), j0 + 4) + ")"); eval(fs.readFileSync(W + "hitchk.js", "utf8"));
let bad = 0; const ok = (name, got, want) => { const p = got === want; if (!p) bad++; console.log((p ? "OK  " : "NG  ") + name + "：" + got + (p ? "" : "（要 " + want + "）")); };
const FX = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures/compact_1225.json"))), S = k => FX[k].s.map(([t, h, x, tor, bx]) => ({ t, h, x, tor, bx })), near = (D, t, f) => D.swings.some(s => Math.abs(s.keys.hit - t) < 0.3 && (!f || f(s)));
/* 1. 上桿雙手只高出 0.76–0.96、收桿舉過肩：要當全揮桿，不是切球（原本當成切球，再被「切球要打到球」拿掉） */
for (const [k, t] of [["1201", 3.11], ["1211", 3.94], ["1225", 18.0], ["1338", 14.83], ["1431", 10.42], ["1554", 16.67]]) ok(k + " 上桿短的那一桿是全揮桿", near(SWING.detect(S(k), FX[k].b), t, s => !s.chip), true);
/* 2. 剛按下錄影就打（1.7 秒擊球，錄不到站姿）：先收、標 weak；暫停後繼續的那一段也一樣（cuts） */
{ const D = SWING.detect(S("1238"), 16); ok("1238 開始 1.7 秒就打：收、標 weak", near(D, 1.72, s => s.weak), true); const L = S("1201"), Z = S("1238").map(s => ({ ...s, t: s.t + 9.05 })), j = L.filter(s => s.t < 9).concat(Z);
  const D2 = SWING.detect(j, 25, { cuts: [0, 9.03] }); ok("接在別人後面、有 cuts：找得到", near(D2, 10.77, s => s.weak && s.seg === 1), true); ok("有 cuts：前一段照樣找到", near(D2, 3.11, s => !s.chip && s.seg === 0), true); ok("有 cuts：片段不跨段", D2.swings.every(s => s.seg ? s.t0 >= 9.03 : s.t1 <= 9.03), true); }
/* 3. 擊球聲：安靜的底噪＋一聲短促的敲擊；空揮只有揮桿的風聲（慢慢變大） */
{ const R = 44100, mk = (hit, wind) => { const a = new Float32Array(R * 4); let s = 7; for (let i = 0; i < a.length; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; const t = i / R; a[i] = (s / 0x7fffffff - 0.5) * 0.002 * (1 + (wind ? 4 * Math.exp(-Math.pow((t - 2) / 0.15, 2)) : 0)) + (hit && t >= hit && t < hit + 0.01 ? Math.sin(i * 0.9) * 0.2 * Math.exp(-(t - hit) / 0.003) : 0); } return a; };
  ok("擊球聲：打到球 18 倍以上", SWING.sndLevel(mk(2.05), R, 2) >= 18, true); ok("擊球聲：空揮的風聲不到 10 倍", SWING.sndLevel(mk(0, 1), R, 2) < 10, true); ok("擊球聲：整段沒有聲音 → 量不到", SWING.sndLevel(new Float32Array(R * 4), R, 2), null); ok("擊球聲：第 4 段聲音晚 0.75 秒也聽得到", SWING.sndLevel(mk(2.75), R, 2, 3) >= 18, true); }
/* 4. 取捨：先揮兩下（安靜）再打（有聲音）。球看錯（鏡頭在移，把還在的球看成不見）也照聲音；沒有聲音可聽就照舊 */
(async () => { const mf = (hit, x) => Object.assign({ t0: hit - 1.8, t1: hit + 3, keys: { addr: hit - 1, take: hit - 0.8, top: hit - 0.3, hit, fin: hit + 0.8 } }, x), at = [0.5, 0.8, 0.3], run = async (L, ball, snd) => { const D = { swings: L, rejected: [] }; await SWING.hitPost(D, S => ({ at, ...ball(S.keys.hit) }), { dur: 60, snd: snd && (S => snd(S.keys.hit)) }); return D.swings.map(s => s.keys.hit).join(","); };
  const no = { ok: false, why: "一直在", stay: 1, c: 40 }, yes = { ok: true };
  ok("揮兩下（安靜、球還在）再打", await run([mf(5), mf(10), mf(17)], h => (h === 17 ? yes : no), h => (h === 17 ? 900 : 2)), "17");
  ok("試揮時球看錯成不見：照聲音拿掉", await run([mf(5), mf(17)], () => yes, h => (h === 17 ? 900 : 2)), "17");
  ok("整段都聽不到（麥克風不好）而球不見：留著", await run([mf(5), mf(17)], () => yes, () => 2), "5,17");
  ok("沒有聲音可聽：照舊", await run([mf(5), mf(17)], h => (h === 17 ? yes : no), null), "5,17");
  ok("球旁邊的亮點一直在（sure）、聲音和別桿一樣大：留著", await run([mf(5), mf(17)], h => (h === 17 ? yes : { ok: false, why: "一直在", stay: 1, sure: 1, c: 72 }), h => (h === 17 ? 416 : 470)), "5,17");
  ok("試揮打到草（103 倍、真的 3100 倍）、球還在（sure）→ 拿掉", await run([mf(5), mf(17)], h => (h === 17 ? yes : { ok: false, why: "一直在", stay: 1, sure: 1, c: 112 }), h => (h === 17 ? 3100 : 103)), "17");
  const mc = hit => Object.assign(mf(hit), { chip: true }); ok("站位時晃桿（切球的形狀）、球看錯成不見，同一段的全揮桿聽得到 → 拿掉", await run([mc(3), mf(17)], () => yes, h => (h === 17 ? 900 : 2)), "17"); ok("切球有一點聲音 → 留著", await run([mc(3), mf(17)], () => yes, h => (h === 17 ? 900 : 45)), "3,17"); ok("整段都是切球、都很輕 → 留著", await run([mc(3), mc(17)], () => yes, () => 1.3), "3,17");
  ok("真的打到、球找不到、聲音很大：留著", await run([mf(5), mf(17)], h => (h === 17 ? yes : { ok: false, why: "找不到像球的" }), () => 300), "5,17");
  ok("試揮擦到草（37 倍，真的那一桿 877 倍）、球還在 → 拿掉", await run([mf(5), mf(17)], h => (h === 17 ? yes : no), h => (h === 17 ? 877 : 37)), "17");
  ok("站姿錄不到、有擊球聲 → 留著", await run([mf(1.7, { weak: true }), mf(17)], h => (h === 17 ? yes : no), h => (h === 17 ? 900 : 1600)), "1.7,17");
  ok("站姿錄不到、沒有擊球聲 → 不收", await run([mf(1.7, { weak: true }), mf(17)], () => yes, h => (h === 17 ? 900 : 5)), "17");
  ok("站姿錄不到、沒有聲音、沒看到球走 → 不收", await run([mf(1.7, { weak: true }), mf(17)], h => (h === 17 ? yes : no), null), "17");
  ok("找揮桿的設定：沒有暫停 → null", SWING.pfOf(null, [{ t: 0 }]), null); ok("找揮桿的設定：暫停過 → cuts", JSON.stringify(SWING.pfOf(null, [{ t: 0 }, { t: 12.1 }])), '{"cuts":[0,12.1]}');
  console.log(bad ? `${bad} 項不對` : "全部對"); process.exit(bad ? 1 : 0); })();
