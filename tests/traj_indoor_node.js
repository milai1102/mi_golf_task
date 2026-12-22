/* 室內切球的軌跡（2026-12-22）：node tests/traj_indoor_node.js。純計算、合成資料：地平線用哪一個、球離開的那一格、碰到牆之前的自由飛行、朝手機走過來不算全揮桿 */
const fs = require("fs"), path = require("path"), S0 = path.join(__dirname, "../src/web/swing"); global.SWING = {}; global.localStorage = { getItem: () => null };
["traj.js", "traj_phys.js", "traj_near.js"].forEach(f => eval(fs.readFileSync(path.join(S0, f), "utf8")));
const TJ = SWING.traj; let bad = 0; const ck = (n, ok, x) => { console.log(ok ? "OK " : "XX ", n, x === undefined ? "" : JSON.stringify(x)); if (!ok) bad++; };
/* 地平線：有仰角一律用仰角（天花板的邊、草皮墊的邊都不管）；沒有仰角才看天空、草地 */
const A = { H: 1920, zoom: 0.7, tilt: [5.5, 0.9] }, hy = (sky, gr, a) => { const z = TJ.horizon(a || A, sky, gr); return z ? z.how + Math.round(z.y) : null; };
ck("有仰角：天花板的邊 608、草皮墊的邊 1388 都不影響", [hy(608, null), hy(null, 1388), hy(null, null), hy(1300, null)].every(v => v === "tilt1062"), [hy(608, null), hy(null, 1388)]);
ck("沒有仰角：天空、草地、都沒有", hy(1000, 1100, { H: 1920 }) === "sky1000" && hy(null, 1100, { H: 1920 }) === "grass1100" && hy(null, null, { H: 1920 }) === null);
ck("左右傾太大：不用仰角", hy(1000, null, { H: 1920, tilt: [5, 12] }) === "sky1000");
const z = TJ.horizon(A, null, null); ck("看不看得到外面", TJ.outdoor(1920, z, 1000, null) && TJ.outdoor(1920, z, null, 1070) && !TJ.outdoor(1920, z, 608, null) && !TJ.outdoor(1920, z, null, 1388) && !TJ.outdoor(1920, z, null, null));
/* 球離開的那一格：起桿時桿頭移走（-0.85 秒，亮度變一點）不算 */
{ const ts = [], c = []; for (let i = 0; i < 100; i++) { const t = -2 + i / 30; ts.push(t); c.push(t < -0.85 ? 135 : t < -0.02 ? 118 : t < 0.03 ? 40 : 1); } const i = TJ.leave(c, ts); ck("球離開的那一格", Math.abs(ts[i]) < 0.03, ts[i]); ck("那前後沒有不見：不猜", TJ.leave(c.map(() => 118), ts) === -1); }
/* 自由飛行：球速 7 m/s、30°，0.27 秒碰到牆彈回來 */
const fly = (tc, noise) => { const pxm = 580, Z0 = 1.83, f = 1062, camH = 1.08, vz = 7 * Math.cos(Math.PI / 6), vy = 7 * Math.sin(Math.PI / 6), P = []; let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647 - 0.5; for (let k = 1; k < 20; k++) { const t = k / 30, t0 = 0.012, u = t - t0, uc = Math.min(u, tc), z = vz * uc - (u > tc ? 0.6 * (u - tc) : 0), x = 0.02 * uc + (u > tc ? 0.35 * (u - tc) : 0), y = vy * uc - 0.5 * 9.81 * uc * uc + (u > tc ? (0.3 * (vy - 9.81 * tc)) * (u - tc) - 0.5 * 9.81 * (u - tc) ** 2 : 0); if (y < 0) break; P.push([t, f * x / (Z0 + z) + noise * rnd(), f * (camH - y) / (Z0 + z) - f * camH / Z0 + noise * rnd()]); } return { P, e: 0.5 * 9.81 * f / Z0, Z0, vz }; };
{ const q = fly(0.27, 2), r = TJ.freeFlight(q.P, q.e, 1 / 30, 2.4); ck("碰到牆：切在碰到的那一格附近", r && r.hit && Math.abs(q.P[r.k - 1][0] - 0.28) <= 0.05, r && { k: r.k, t: q.P[r.k - 1][0] }); ck("往前的速度照自由飛行那一段算（差一成半以內）", r && Math.abs(r.p[2] * q.Z0 / q.vz - 1) < 0.15, r && r.p[2] * q.Z0); }
{ const q = fly(9, 2), r = TJ.freeFlight(q.P, q.e, 1 / 30, 2.4); ck("沒碰到東西：整條都留", r && !r.hit && r.k === q.P.length, r && { k: r.k, n: q.P.length }); }
console.log(bad ? "有問題 " + bad : "全部通過"); process.exit(bad ? 1 : 0);
