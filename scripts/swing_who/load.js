/* 讀 extract.py 的輸出 → 每一桿的外觀；答案（有的話）在 data/swing/truth/who_MMDD.json */
const fs = require("fs"), path = require("path");
/* 影片裡記的地方「八里 第 5 洞・開球區」→ 球場、洞、是不是開球區；沒有就只分球場／練習場／室內（檔名），不算洞號 */
const where = (loc, pl) => { const m = loc && loc.match(/^(.*?) (.+?)(?:・(.*))?$/); return m ? { place: m[1], hole: m[2], tee: /開球區/.test(m[3] || "") } : { place: pl, hole: null, tee: false }; };
module.exports = (WHO, dir, day, truthDir) => { const R = JSON.parse(fs.readFileSync(path.join(dir, day, "index.json"))), tf = path.join(truthDir, "who_" + day.slice(4) + ".json"), T = fs.existsSync(tf) ? JSON.parse(fs.readFileSync(tf)).swings : null; let ms = 0, n = 0;
  const S = R.map(r => { const F = r.fr.map(q => { const p = path.join(dir, day, q.f), px = fs.readFileSync(p + ".rgba"), m = process.env.NOMASK ? null : fs.readFileSync(p + ".mask"), t0 = performance.now(), f = WHO.feat(px, q.w, q.h, m, q.lm); ms += performance.now() - t0; n++; return f; });
    return { id: r.id, day, clip: r.clip, n: r.n, seg: r.seg, t: r.hit, when: r.when, chip: r.chip, F, f: WHO.join(F), who: T ? T[r.id] : "A", ...where(r.loc, r.place), kind: r.place, club: r.club, video: r.video, fr: r.fr }; }); S.sort((a, b) => a.clip === b.clip ? a.t - b.t : a.clip < b.clip ? -1 : 1); S.forEach((s, i) => { s.ord = i; }); S.ms = ms / Math.max(1, n); return S; };
