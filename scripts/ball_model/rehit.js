/* 離線重跑「找揮桿 → 有沒有打到球（切球、空揮）」：SWING.detect＋hitchk.js 的 SWING.hitJudge／SWING.hitPost，畫格用 ffmpeg 解（不開瀏覽器）。
   瀏覽器裡用 WebCodecs 解同一段，取到的格可能差一格，所以只拿來快速試；驗收照舊用 eval_set.py 整組跑。站姿那一格有沒有人（單張模式）這裡不做（當作有人）。
   要有樣本：eval_set.py 加 --samples 跑出來的結果。
   用法（repo 根目錄）：node scripts/ball_model/rehit.js data/swing/eval/<次> [--only 名稱片段] [--cfg '{"hitCfg":{…}}'] [--out 資料夾] [-v]
   --out：每段寫一個和 eval_set.py 同格式的 json（只有 swings），可以直接給 acc_score.py 算找到率、切對率。整組平行跑：
     ls data/swing/eval/<次>/*.json | xargs -P 12 -I{} sh -c 'node scripts/ball_model/rehit.js data/swing/eval/<次> --only $(basename {} .json) --out <輸出>' */
const fs = require("fs"), cp = require("child_process"), R = require("path").resolve(__dirname, "../..") + "/";
const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; }, V = process.argv.includes("-v");
global.localStorage = { getItem: () => null };
const src = ["core.js", "ball.js"].map(n => fs.readFileSync(R + "src/web/swing/" + n, "utf8")).join(""), i0 = src.indexOf("const SWING"), j0 = src.indexOf("})();", i0);
const SWING = eval("(" + src.slice(src.indexOf("(() =>", i0), j0 + 4) + ")");
Object.assign(SWING.CFG, JSON.parse(arg("--cfg") || "{}"));
eval(fs.readFileSync(R + "src/web/swing/hitchk.js", "utf8").replace(/const HITCHK = [\s\S]*?\n  \}\)\(\);/, ""));
const st = fs.readFileSync(R + "src/web/swing/stand.js", "utf8"), PRI = eval("(" + st.match(/const PRI = (\{[^;]*?\}),/)[1] + ")"), clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const predBall = (p, asp) => { const hx = (p.hands[0] - p.feet[0] * asp) * p.side / p.h, hy = (p.hands[1] - p.feet[1]) / p.h; const dx = clamp(PRI.ax[0] * hx + PRI.ax[1] * hy + PRI.ax[2], 0.2, 0.8), dy = clamp(PRI.ay[0] * hx + PRI.ay[1] * hy + PRI.ay[2], -0.3, 0.05); return [p.feet[0] + p.side * dx * p.h / asp, p.feet[1] + dy * p.h]; };
const guessOf = (samples, t, asp) => { let b = null; for (const s of samples) if (s && s.ft && Math.abs(s.t - t) < 0.45 && (!b || Math.abs(s.t - t) < Math.abs(b.t - t))) b = s; if (!b) return null; const fy = b.ft[1], hg = fy - b.tp, y0 = Math.max(0, b.tp - 0.07 * hg), p = { h: fy - y0, feet: b.ft, side: b.wd[0] >= b.ft[0] ? 1 : -1, hands: [b.wd[0] * asp, b.wd[1]] }; if (!(p.h > 0.08)) return null; const g = predBall(p, asp); return { x: g[0], y: g[1], h: p.h, fx: b.ft[0], fy: b.ft[1] }; };
const dims = f => { const o = cp.execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation", "-of", "json", f]).toString(), s = JSON.parse(o).streams[0], r = Math.abs(((s.side_data_list || [])[0] || {}).rotation || 0) % 180; return r ? [s.height, s.width] : [s.width, s.height]; };
/* 一段時間的灰階小塊：照 decode.js 取「顯示時間 ≤ t 的最後一格」 */
const frames = (f, box, a, b, red) => { const [x, y, w, h] = box, r = cp.spawnSync("ffmpeg", ["-nostdin", "-copyts", "-ss", String(Math.max(0, a - 1)), "-i", f, "-to", String(b + 0.1), "-vf", `crop=${w}:${h}:${x}:${y},format=rgb24,showinfo`, "-fps_mode", "passthrough", "-f", "rawvideo", "pipe:"], { maxBuffer: 3 * (1 << 30) }); const pts = [...r.stderr.toString().matchAll(/pts_time:([\d.]+)/g)].map(m => +m[1]), n = w * h, F = [], FR = []; for (let k = 0; k < pts.length; k++) { const d = r.stdout.subarray(k * n * 3, (k + 1) * n * 3); F.push(SWING.ballGray(d, n, 3, red)); if (!red) FR.push(SWING.ballRed(d, n, 3)); } return { pts, F, FR }; };
const one = (f, S, samples, dur, W, H) => { const K = S.keys, addr = K.addr != null ? K.addr : K.hit - 0.8, hz = 15, lim = (dur || 1e9) - 0.05, end1 = Math.min(lim, Math.max(K.hit, K.top != null ? K.top : K.hit) + 0.9);
  const G = guessOf(samples, addr, W / H); if (!G) return { ok: null, why: "站姿沒有腳的位置" }; const hb = G.h * H, rr = Math.round((S.chip ? 0.3 : 0.42) * hb) + Math.round(3 * Math.max(3, 0.011 * hb)) + 2, x0 = Math.max(0, Math.round(G.x * W) - rr), y0 = Math.max(0, Math.round(G.y * H) - rr), x1 = Math.min(W, Math.round(G.x * W) + rr), y1 = Math.min(H, Math.round(G.y * H) + rr); if (x1 - x0 < 20 || y1 - y0 < 20) return { ok: null, why: "球位在畫面外" };
  const box = [x0, y0, x1 - x0, y1 - y0], A = Math.max(0, addr - 0.1), B = Math.min(lim, end1 + 2.5), fr = frames(f, box, A, B, S.chip), pick = t => { let k = -1; for (let i = 0; i < fr.pts.length; i++) if (fr.pts[i] <= t + 1e-6) k = i; return k; };
  const build = e => { const F = [], FR = S.chip ? null : [], ts = []; for (let t = A; t <= e + 1e-6; t += 1 / hz) { const k = pick(+t.toFixed(4)); if (k >= 0) { F.push(fr.F[k]); if (FR) FR.push(fr.FR[k]); ts.push(+t.toFixed(4)); } } return { F, FR, ts }; };
  let q = build(end1); const jd = (q, last) => { const A = [q.ts, box[2], box[3], G.x * W - box[0], G.y * H - box[1], G.h * H, { addr, last, atEnd: q.ts.length && q.ts[q.ts.length - 1] >= lim - 0.1, feet: [G.fx * W - box[0], G.fy * H - box[1]], cfg: SWING.CFG.hitCfg, full: !S.chip, hit: K.hit, fcfg: SWING.CFG.emptyCfg }]; return SWING.hitRed(SWING.hitJudge(q.F, ...A), q.FR, ...A); };
  let r = jd(q); if (r.ok !== true && r.more > end1 + 0.05 && end1 < lim) { q = build(Math.min(lim, r.more + 0.4)); r = jd(q, true); } else if (r.more) r = jd(q, true); r.at = [G.fx, G.fy, G.h]; r.box = box; r.WH = [W, H]; r.addr = addr; return r; };
/* 擊球聲：和 hitchk.js 一樣每一桿取前後 1.6 秒（這裡用 ffmpeg 解，取樣率照原檔）；--nosnd 不看聲音 */
const sndOf = (f, S) => { const t0 = Math.max(0, S.keys.hit - 1.6), r = cp.spawnSync("ffmpeg", ["-nostdin", "-loglevel", "error", "-ss", String(t0), "-t", String(S.keys.hit + 1.8 + 0.1 * (S.seg || 0) - t0), "-i", f, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "pipe:"], { maxBuffer: 1 << 26 }), b = r.stdout; if (!b || b.length < 48000 * 4) return null; return SWING.sndLevel(new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + (b.length & ~3))), 48000, S.keys.hit - t0, S.seg); };
const TR = process.env.TRUTH || R + "data/swing/truth/"; /* ACC、TRUTH：測試影片、答案放別的地方時指定（worktree 裡沒有 data/swing） */
const T = JSON.parse(fs.readFileSync(TR + "swings.json")), C = JSON.parse(fs.readFileSync(TR + "counts.json")), dir = process.argv[2], only = arg("--only");
let tot = 0, got = 0, cut = 0;
(async () => { for (const fn of fs.readdirSync(dir).filter(f => f.endsWith(".json")).sort()) { if (only && !fn.includes(only)) continue;
  const d = JSON.parse(fs.readFileSync(dir + "/" + fn)); if (!d.samples) continue; const key = d.club + "/" + d.video.replace(/\.[^.]+$/, ""), c = C[key]; if (!c || c.drop) continue; const vf = (process.env.ACC || R + "data/swing/.acc/") + d.club + "/" + d.video; const [W, H] = dims(vf), tr = T[key] || {};
  const cx = d.cuts ? { cuts: d.cuts } : {}; let D = SWING.detect(d.samples, d.dur, cx); if (!D.swings.length) { const D2 = SWING.detect(d.samples, d.dur, { ...cx, relax: true }); if (D2.swings.length) D = D2; }
  const memo = new Map(), jg = S => { if (!memo.has(S)) memo.set(S, one(vf, S, d.samples, d.dur, W, H)); return memo.get(S); }, lines = [];
  /* 和 hitchk.js 的 HITCHK.run 同一個順序：空揮 → 切球；判斷之後的取捨照 SWING.hitPost（有的話） */
  const sm = new Map(), snd = process.argv.includes("--nosnd") ? null : S => { if (!sm.has(S)) sm.set(S, sndOf(vf, S)); return sm.get(S); }; const P = await SWING.hitPost(D, jg, { dur: d.dur, snd }); P.moved.forEach(m => lines.push(`   → 擊球 ${m.from} 移到 ${m.to}`));
  memo.forEach((r, S) => lines.push(`   ${S.chip ? "切" : "全"} hit ${(S.keys.hit0 != null ? S.keys.hit0 : S.keys.hit).toFixed(2)} addr ${(+S.keys.addr).toFixed(2)} snd ${sm.get(S) == null ? "-" : sm.get(S)} → ${r.ok} ${r.why || ""} td ${r.td || ""} c ${r.c || ""} ${(r.tries || []).map(t => `[${t.x},${t.y} c${t.c} ${t.why}${t.td ? " " + t.td : ""}]`).join(" ")}`));
  if (arg("--out")) { fs.mkdirSync(arg("--out"), { recursive: true }); fs.writeFileSync(arg("--out") + "/" + fn, JSON.stringify({ club: d.club, video: d.video, sec: 0, swings: D.swings.map(S => ({ hit: S.keys.hit, chip: !!S.chip })), rejected: D.rejected, hitchk: P.out })); }
  const hits = D.swings.map(s => s.keys.hit).sort((a, b) => a - b), n = c.n; tot += n; got += Math.min(n, hits.length); cut += hits.length;
  console.log(`${key.slice(0, 62).padEnd(62)} 答案 ${n} 切 ${hits.length}  ${hits.map(x => x.toFixed(2)).join(",")}${tr.hits ? "   真的 " + tr.hits.join(",") : ""}`);
  if (V) { lines.sort().forEach(l => console.log(l)); [...new Set(D.rejected.filter(x => /切|送桿|橫推|空揮/.test(x.why)).map(x => `   ✗ ${(+x.t).toFixed(2)} ${x.why}`))].forEach(l => console.log(l)); } }
console.log(`答案 ${tot}・切 ${cut}・min 和 ${got}`); })();
