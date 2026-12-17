  /* ---- 錄影中先算軌跡（使用者 2026-12-15 深夜：「錄了 15 秒就有 15 秒的運算時間，不拿來算就是浪費」「步驟要一直往前移，算出來先存起來」）----
     錄影時每收到一塊（一秒）：拿邊錄邊算的姿勢（live.js）跑一次找揮桿；新找到的一桿，等它前後的畫面都錄到了，
     就從已經錄到的片段裡只拿「檔頭＋那幾秒的片段」組成一個小檔（Blob.slice，不複製整段）、重排成一般的 MP4，交給同一套 TRAJ（traj_ui.js）算，結果照擊球時間存著。
     按停止之後：還沒算到的，人還在相機畫面、沒在錄的時候接著從影片庫那一份算；結果寫進影片庫那一筆（meta.tj），之後從瀏覽打開、按「軌跡」直接出來。
     錄影優先：一次只算一桿；邊錄邊算量到錄影掉格（live.js 的 recLow）或已經停算，這一段就不再邊錄邊算軌跡，留到停止後。
     每一桿花多久、算的時候錄到幾格寫在除錯紀錄「錄影中先算軌跡」。swing_cfg.tjRec: false 關掉 ---- */
  const TJREC = (() => {
    let on = false, off = "", blobOf = null, zoom = 1, pf = null, list = [], seen = [], cur = null, base = 0, stat = null, gen = 0; const reg = {};
    const can = () => { try { return SWING.CFG.tjRec !== false && !localStorage.getItem("__tj_norec") && !!window.VideoDecoder; } catch (e) { return false; } };
    const keep = S2 => { const t = S2.tj; if (!t || (!t.done && /讀不出來|出錯|還不能|載入失敗/.test(t.why || ""))) return null; return t; };
    const shift = (B, d) => (B ? Object.assign({}, B, { pts: B.pts.map(p => Object.assign({}, p, { t: +(p.t + d).toFixed(4) })) }) : null);
    /* 一桿：從錄到的片段組小檔來算。F＝每個片段在整段裡的位元組位置和時間（live.js 邊收邊記） */
    const one = async (S, L, g) => { const t0 = performance.now(), I = LIVE.frags(), F = I.F, hit = S.keys.hit, chip = !!S.chip, ad = S.keys.addr != null && S.keys.addr < hit - 0.2 ? S.keys.addr : null;
      if (!F.length) return "wait"; if (!I.ok || !I.ts) { off = "片段讀不懂"; return; } const sec = k => (F[k].t - F[0].t) / I.ts, wA = Math.min(ad == null || hit - ad > 4 ? hit - 0.8 : ad, hit - (chip ? 2.0 : 0.6)) - 0.15, wB = hit + 3.3; /* 要等到下一個片段的開頭也收到：每一格的時間是照「下一段從哪裡開始」平均排的，少了它，同一格在小檔和整段裡的時間會差到 0.1 秒，算出來就不一樣 */ const N = F.length; let a = 0, b = -1; for (let k = 0; k + 1 < N; k++) { if (sec(k) <= wA) a = k; if (b < 0 && sec(k + 1) >= wB) b = k; } if (b < 0) return "wait"; /* 站姿那一格離擊球很遠（站了很久才打）：只多帶它在的那一個片段，中間的不帶 */ const idx = []; if (ad != null) { let c = 0; for (let k = 0; k + 1 < N; k++) if (sec(k) <= ad - 0.05) c = k; if (c < a) idx.push(c); } for (let k = a; k <= b; k++) idx.push(k);
      const all = blobOf(), u8 = new Uint8Array(await new Blob([all.slice(0, F[0].o)].concat(idx.map(k => all.slice(F[k].o, F[k + 1].o)))).arrayBuffer()), out = SWING.defrag(u8, { end: { [I.vid]: idx.map(k => F[k + 1].t) } }); if (!out) { off = "小檔重排不了"; return; }
      /* 小檔裡的時間：重排之後可能照原本的時間（tfdt 留著）、也可能從 0 開始，看第一格的時間就知道差多少 */ const file = new File([out], "tjrec.mp4", { type: "video/mp4" }), T = await trackOf(file); if (!T || !T.ord.length) { off = "小檔讀不懂"; return; } const tA = sec(idx[0]) - T.P[T.ord[0]], S2 = { keys: { hit: hit - tA, addr: ad == null ? null : ad - tA }, chip, zoom, t1: hit - tA + 3, tilt: (() => { try { const c = TILT.now(); return c ? [c.pitch, c.roll] : null; } catch (e) { return null; } })() }; const h0 = LIVE.health();
      await TRAJ.ensure({ file }, S2); await TRAJ.release(); const h1 = LIVE.health(), tj = keep(S2), ms = Math.round(performance.now() - t0); if (tj && tj.land) tj.land = +(tj.land + tA).toFixed(2);
      if (tj) L.push({ hit: +hit.toFixed(3), ad: ad == null ? null : +ad.toFixed(3), tj, vr: SWING.TJV, msg: S2.tjMsg || "", ball: shift(S2.tjBall, tA), rec: 1, dbg: S2.tjDbg ? Object.assign({ tA }, S2.tjDbg) : undefined }); stat.n++; stat.ms.push(ms); if (h1.low > h0.low || h1.halt) { stat.drop++; off = "錄影掉格"; }
      dlog("錄影中先算軌跡", { hit: +hit.toFixed(2), ms, mb: +(u8.length / 1048576).toFixed(1), done: !!(tj && tj.done), why: S2.tj && S2.tj.why, yd: tj && tj.yd, rate: h1.rate, drop: h1.low > h0.low || h1.halt ? 1 : 0, off }); };
    const tick = tNow => { if (!on || off || cur) return; let D = null; const h = LIVE.health(); if (!h.on) return; if (h.halt || h.low > base) { off = "錄影掉格"; dlog("錄影中先算軌跡", { off }); return; }
      try { D = SWING.detect(LIVE.peek().slice(), tNow, pf); } catch (e) { return; } const S = D.swings.find(s => s.keys && s.keys.hit != null && tNow >= s.keys.hit + 3.3 && !seen.some(q => Math.abs(q - s.keys.hit) < 0.5)); if (!S) return;
      const L = list, g = gen; cur = one(S, L, g).then(r => { if (r !== "wait") seen.push(S.keys.hit); }, e => { seen.push(S.keys.hit); dlog("錄影中先算軌跡", { err: String(e && e.message || e).slice(0, 120) }); }).then(() => { cur = null; }); };
    return {
      start: (getBlob, z, p) => { gen++; list = []; seen = []; off = ""; zoom = z || 1; pf = p || null; blobOf = getBlob; stat = { n: 0, ms: [], drop: 0 }; on = can(); base = LIVE.health().low || 0; },
      tick,
      /* 停止：回傳這一段已經算好的（同一個陣列，停止那一刻還在算的那一桿算完也會進來） */
      stop: () => { const was = on; on = false; if (was) dlog("錄影中先算軌跡", { stop: 1, n: stat.n, ok: list.filter(x => x.tj.done).length, ms: stat.ms.join(","), drop: stat.drop, off }); return { list, wait: cur || Promise.resolve() }; },
      /* 停止之後：影片庫那一份存好了，沒在錄的時候把剩下的算完、寫回那一筆 */
      after: async (id, R, live, secs, p, z, idle, tl) => { reg[id] = R.list; if (!can() || !live || !live.samples) return; try { await R.wait; let D = SWING.detect(live.samples, secs, p || null); if (!D.swings.length) D = SWING.detect(live.samples, secs, Object.assign({ relax: true }, p || {}));
          const f = await LIB.file(id); if (!f) return; await HITCHK.run(f, D, live.samples, secs, "after"); let n = 0; const t0 = performance.now(); if (R.list.length) await LIB.patch(id, { tj: R.list });
          for (const S of D.swings) { if (!S.keys || S.keys.hit == null || R.list.some(x => Math.abs(x.hit - S.keys.hit) < 0.35)) continue; if (!idle() || document.hidden || ST.libCur === id || LIB.dead(id)) break; const S2 = { keys: S.keys, chip: !!S.chip, zoom: z || 1, t1: S.t1, tilt: tl ? TILT.at(tl, S.keys.hit) || [tl.pitch, tl.roll || 0] : null }; await TRAJ.ensure({ file: f }, S2); await TRAJ.release(); if (LIB.dead(id)) { delete reg[id]; break; } const tj = keep(S2); if (tj) { R.list.push({ hit: +S.keys.hit.toFixed(3), ad: S.keys.addr != null && S.keys.addr < S.keys.hit - 0.2 ? +S.keys.addr.toFixed(3) : null, tj, vr: SWING.TJV, msg: S2.tjMsg || "", ball: S2.tjBall || null }); n++; await LIB.patch(id, { tj: R.list }); } await sleep(100); }
          if (n) dlog("停止後接著算軌跡", { n, ms: Math.round(performance.now() - t0), all: R.list.length, of: D.swings.length }); } catch (e) { dlog("停止後接著算軌跡", { err: String(e && e.message || e).slice(0, 120) }); } },
      /* 回看：把先算好的配到每一桿上。擊球和站姿的時間要和回看這一桿一模一樣才用：補算過漏掉的姿勢之後，同一桿的時間可能差一兩格，取到的畫格就不同、算出來會不一樣；那種的丟掉，交給回看的背景先算重算，同一段影片每次結果才一樣 */
      adopt: (shots, id, saved) => { const P0 = reg[id] || saved || [], P = P0.filter(p => p.vr === SWING.TJV), old = P0.length - P.length; let n = 0, diff = 0; if (old) dlog("軌跡先算好的是舊版，重算", { old, vr: SWING.TJV }); /* 舊版算法存下的軌跡不用（使用者 2026-12-17 20:25：v348 打開 v336 錄的，還是舊的落點和數字）；改了軌跡算法就把 SWING.TJV 加一 */ for (const S of shots) { if (S.tj || !S.keys || S.keys.hit == null) continue; const ad = S.keys.addr != null && S.keys.addr < S.keys.hit - 0.2 ? S.keys.addr : null, p = P.find(x => Math.abs(x.hit - S.keys.hit) < 0.35); if (!p) continue; if (Math.abs(p.hit - S.keys.hit) > 0.002 || (p.ad == null) !== (ad == null) || (ad != null && Math.abs(p.ad - ad) > 0.002)) { diff++; continue; } S.tj = Object.assign({}, p.tj); SWING.tjEnd(S); S.tjMsg = p.msg; S.tjBall = p.ball ? Object.assign({}, p.ball) : null; if (p.dbg) S.tjDbg0 = p.dbg; n++; } if (n) TRAJ.sib(shots); if (n || diff) dlog("軌跡用先算好的", { n, diff, of: shots.length }); return n; },
      state: () => ({ on, off, n: stat ? stat.n : 0, list })
    };
  })();
  ST.tjRec = TJREC;
