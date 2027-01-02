/* 使用步驟（每一頁都帶；docs/2027-01/2027-01-02_用得順嗎.md）：打開哪一頁、每個功能做到哪一步、哪裡出錯。平常只存在這台裝置（localStorage 的 mi-use），
   球友按了「用得順嗎？」的答案（下面的 MIFEEL）、或在「回報問題」帶著除錯紀錄送出，才跟著走；沒按的人一行都不送。用來看大家停在哪一步，決定先改什麼。
   只有下面 CAD、SW 寫好的幾個字，不記：成績、位置、球場、影片、打的字、按鍵的座標。送出去的時間是從第一行算起，不是幾月幾號。
   一定不能影響打球和錄影：只在記憶體加一行，隔 3 秒才寫；寫不進去就算了，任何錯都不往外丟。
   一行＝[時間, 做了什麼, 補充, 連續幾次]；最多 400 行、14 天。桿弟的 clog、影片的 dlog 各叫一次 cad／sw */
const MIUSE = (() => {
  const K = "mi-use", MAX = 400, KEEP = 14 * 86400000; let pend = [], timer = null, last = null;
  const read = () => { try { const a = JSON.parse(localStorage.getItem(K) || "[]"); return Array.isArray(a) ? a.filter(r => Array.isArray(r) && typeof r[1] === "string") : []; } catch (e) { return []; } };
  const flush = () => { if (timer) { clearTimeout(timer); timer = null; } if (!pend.length) return; try { const cut = Date.now() - KEEP, a = read().concat(pend).filter(r => r[0] > cut).slice(-MAX); pend = []; last = null; localStorage.setItem(K, JSON.stringify(a)); } catch (e) { pend = []; } };
  /* 算「用過一次」的，失敗的也算 */ const HIT = { "影片・錄好一段": "swing", "影片・錄影沒存好": "swing", "影片・相機打不開": "swing", "影片・從相簿加入": "swing", "影片・相簿的影片打不開": "swing", "桿弟・記成績": "caddie", "成績・點開一場": "rounds" };
  const add = (w, x) => { try { if (HIT[w]) setTimeout(() => MIFEEL.hit(HIT[w]), 0); /* 除錯模式關掉的人：步驟不記 */ if (localStorage.getItem("mi-swing-debug") === "0") return; x = x == null ? "" : String(x).slice(0, 80); if (last && last[1] === w && last[2] === x) { last[3]++; return; } last = [Date.now(), w, x, 1]; pend.push(last); if (pend.length > MAX) pend.shift(); if (!timer) timer = setTimeout(flush, 3000); } catch (e) {} };
  /* 程式錯誤的字可能帶到別的東西：網址、引號裡的字、長的數字（座標）都拿掉 */ const msg = m => String(m || "").replace(/(https?|blob|file):\S+/g, "").replace(/(["'`])[^"'`]*\1|「[^」]*」/g, "…").replace(/-?\d+\.\d+|\d{4,}/g, "#").replace(/\s+/g, " ").slice(0, 80);
  /* 手機系統和瀏覽器只留種類和大版號 */ const kind = () => { const u = navigator.userAgent, v = r => (r.exec(u) || [])[1] || "", os = /iPhone|iPad|iPod/.test(u) ? "iOS " + v(/OS (\d+)/) : /Android/.test(u) ? "Android " + v(/Android (\d+)/) : "其他"; return os + "・" + (/Line\//i.test(u) ? "LINE" : /FBAN|FBAV|Instagram/.test(u) ? "FB／IG" : /CriOS|EdgiOS|FxiOS/.test(u) ? "iOS 別的瀏覽器" : /SamsungBrowser/.test(u) ? "Samsung" : /Edg/.test(u) ? "Edge" : /Chrome\/(\d+)/.test(u) ? "Chrome " + v(/Chrome\/(\d+)/) : /Version\/(\d+).*Safari/.test(u) ? "Safari " + v(/Version\/(\d+)/) : "別的瀏覽器"); };
  const CAD = { pickcourse: () => ["選球場"], newcourse: () => ["自己新增球場"], plus: () => ["記一桿"], score: () => ["記成績"], done: () => ["打完一場"], edit: () => ["改一桿"], del: () => ["刪一桿"], delround: () => ["刪一場"], gpsdeny: () => ["沒開定位權限"], gpserr: d => d.code === 1 ? ["沒開定位權限"] : ["定位失敗"], mode: d => [d.mode === "live" ? "上場" : d.mode === "view" ? "規劃" : "補登或看過去"], err: d => ["出錯", msg(d.m)], jserr: d => ["出錯", msg(d.m)] };
  const SW = { "相機權限": d => d.ok === 0 ? [/NotAllowed/.test(d.err || "") ? "沒開相機權限" : "相機打不開"] : d.v && !d.reuse ? ["開相機"] : null, "影片庫存一段": d => d.ok ? ["錄好一段"] : ["錄影沒存好"], "影片庫檢查好一段": d => [d.n ? "找到揮桿" : "沒找到揮桿"], "軌跡先算好": d => ["算好軌跡", d.ms ? Math.round(d.ms / 1000) + " 秒" : ""], "從相簿加入": d => d.ok ? ["從相簿加入"] : d.ok === 0 ? ["相簿的影片打不開"] : null, "影片庫開一段": () => ["看影片"],
    "存檔直接交檔": d => d.err || d.r === "fail" || d.flash ? ["存不出去"] : d.r === "cancel" ? ["取消存檔"] : d.r === "tap" ? null : ["存檔或分享"], "暫存區存不了": () => ["存不出去"], "程式錯誤": d => ["出錯", msg(typeof d === "string" ? d : d.m)], ERROR: d => ["出錯", msg(typeof d === "string" ? d : "")] };
  const via = (T, page) => (k, d) => { try { const f = Object.prototype.hasOwnProperty.call(T, k) && T[k], r = f && f(d || {}); if (r) add(page + "・" + r[0], r[1]); } catch (e) {} };
  const PAGE = { "index.html": "成績", "data.html": "成績・統計", "courses.html": "成績・球場", "caddie.html": "桿弟", "swing.html": "影片", "about.html": "設定", "bag.html": "我的球袋", "howto.html": "使用說明" }, pg = typeof REPORT !== "undefined" ? PAGE[REPORT.page] : "";
  /* 左右滑用的隔壁頁沒有程式，不會記到 */
  if (pg) { add("打開" + pg); addEventListener("pagehide", flush); document.addEventListener("visibilitychange", () => { if (document.hidden) flush(); }); addEventListener("pageshow", e => { if (e.persisted) add("打開" + pg); });
    if (!/^(caddie|swing)\.html$/.test(REPORT.page)) addEventListener("error", e => add(pg + "・出錯", msg(e.message)));
    if (REPORT.page === "index.html") document.addEventListener("click", e => { const t = e.target && e.target.closest ? e.target : null; if (!t) return; if (t.closest(".rz-first")) { const c = t.closest("[data-k]"); if (c) add("成績・" + ({ eg: "看範例", rec: "記一場", cam: "錄揮桿" }[c.dataset.k] || "圖卡")); } else if (t.closest("[data-r]")) add("成績・點開一場"); }, true); }
  /* 送出去的那一份：第一行是收件程式認的（scripts/sendup/server.py 的 LOGH） */
  const text = () => { flush(); const a = read(), t0 = a.length ? a[0][0] : 0, p2 = n => String(n).padStart(2, "0"), at = t => { const s = Math.round((t - t0) / 1000); return "第 " + (Math.floor(s / 86400) + 1) + " 天 " + p2(Math.floor(s / 3600) % 24) + ":" + p2(Math.floor(s / 60) % 60) + ":" + p2(s % 60); };
    const app = (navigator.standalone || (window.matchMedia && matchMedia("(display-mode: standalone)").matches)) ? "主畫面的 App" : "瀏覽器";
    return ["mi_golf 除錯紀錄", "==== 使用步驟", "v" + ((typeof REPORT !== "undefined" && REPORT.ver) || "0") + "・" + app + "・" + kind()].concat(a.map(r => at(r[0]) + " " + r[1] + (r[2] ? "（" + r[2] + "）" : "") + (r[3] > 1 ? " ×" + r[3] : "")), "==== 使用步驟結束").join("\n").replace(/[\x00-\x08\x0b-\x1f]/g, ""); };
  /* 最近幾分鐘有沒有出錯、做不成的 */ const upset = min => read().concat(pend).some(r => Date.now() - r[0] < min * 60000 && /出錯|沒開|打不開|失敗|沒找到|找不到|沒存好|存不出去/.test(r[1]));
  return { add, upset, cad: via(CAD, "桿弟"), sw: via(SW, "影片"), text, flush, read };
})();

/* 用了幾次之後當場問一句（使用者 2027-01-02）：「影片用得順嗎？」很順／不順；不順就原地換成五個困難，點一個。按了就送：答案、使用步驟、手機種類（卡片上寫清楚），沒有成績、位置、影片、打的字，也沒有編號認得出是誰。
   問的頻率（T）和 Google 的模型、Opus 討論過，不要隨便調密：用過 need 次才問；任何兩張卡片隔 gap 天；答過的隔 again 天再問一次（看改了有沒有變好）；按 ✕、沒理它的隔 later 天，連續兩次就永遠不問；剛出錯的 calm 分鐘內不問（只問到生氣的人，比例會偏；次數倒是失敗的也算，不然只問得到用得順的人）。
   正在打球、錄影、存檔、看影片、有別的卡片、看作者的資料時不出現；桿弟頁一律不出現（到成績頁才問）。
   mi-feel＝{ t: 上次出現的時間, f: { 功能: { n: 上次問完之後用過幾次, t: 上次問的時間, c: 答過幾次, x: 按過幾次 ✕ } }, p: [功能, 第幾次]＝按了「不順」還沒說哪裡 } */
const MIFEEL = (() => {
  const K = "mi-feel", DAY = 86400000, T = { need: { swing: 3, caddie: 3, rounds: 3 }, gap: 14, again: 90, later: 90, calm: 10 }, RES = ["index.html", "data.html"];
  const Q = { swing: ["影片", [["miss", "沒抓到揮桿"], ["trace", "軌跡不準"], ["slow", "太慢、會卡"], ["save", "錄不了、存不了"]]], caddie: ["桿弟", [["course", "找不到球場"], ["yards", "碼數不準"], ["record", "不好記桿"], ["lost", "不知道按哪裡"]]], rounds: ["成績", [["wrong", "數字不對"], ["chart", "看不懂圖"], ["small", "字太小"], ["edit", "想改成績"]]] }, WHERE = { swing: ["swing.html"].concat(RES), caddie: RES, rounds: RES };
  const get = () => { try { const o = JSON.parse(localStorage.getItem(K) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } }, put = (k, f) => { try { const o = get(); o.f = o.f || {}; const z = o.f[k] = Object.assign({ n: 0, t: 0, c: 0, x: 0 }, o.f[k]); f(z, o); localStorage.setItem(K, JSON.stringify(o)); return true; } catch (e) { return false; } };
  const pg = typeof REPORT !== "undefined" ? REPORT.page : "", on = typeof REPORT !== "undefined" && !!REPORT.send; let tm = null;
  const due = () => { const o = get(), now = Date.now(), near = (t, d) => t && Math.abs(now - t) < d * DAY; if (near(o.t, T.gap)) return ""; return Object.keys(Q).find(k => { const z = (o.f || {})[k]; return z && WHERE[k].includes(pg) && z.n >= T.need[k] && (z.x || 0) < 2 && !near(z.t, z.last === "x" ? T.later : T.again); }) || ""; };
  const free = () => { try { return !document.hidden && !document.body.classList.contains("tabs-off") && !document.body.dataset.stay && !GOLIVE.on() && !GOLIVE.busy() && !(typeof AV !== "undefined" && AV.on()) && !document.querySelector(".ask-bg,.bk-nag,.sw-lmodal,.sw-busy,.sw-camon") && !MIUSE.upset(T.calm); } catch (e) { return false; } };
  const post = (q, ok, k, nth) => MINOTE.send({ text: "", log: MIUSE.text(), imgs: [], feel: { q, ok, k, nth: Math.min(99, nth) } }).catch(() => {});
  const show = k => { let nth = 0; if (!put(k, (z, o) => { nth = z.c; z.n = 0; z.t = o.t = Date.now(); z.last = "x"; z.x++; })) return; /* 先當成沒有理它，按了答案才改掉 */
    const el = h("div", "bk-nag fl-nag", document.body), x = h("button", "fl-x", el, "✕"), t = h("b", "", el, Q[k][0] + "用得順嗎？"), s = h("small", "", el), r = h("div", "fl-r", el); MSG(s, "會送出答案、使用步驟、手機種類\n沒有成績、位置、影片"); el.setAttribute("role", "status"); x.type = "button"; x.setAttribute("aria-label", "關掉"); let st = 0;
    const see = h("button", "fl-s", el, "看內容"); see.type = "button"; see.addEventListener("click", () => { ASK("會送出這些", { sub: MIUSE.text().split("\n").slice(1).join("\n"), info: 1, ok: "知道了" }); document.querySelector(".ask-card").classList.add("fl-see"); });
    const key = (w, f) => { const b = h("button", "", r, w); b.type = "button"; b.addEventListener("click", f); return b; };
    const send = (ok, c) => { if (st === 2) return; st = 2; put(k, (z, o) => { z.c++; z.x = 0; z.last = "a"; delete o.p; }); post(k, ok, c, nth); };
    const bye = () => { [x, s, r, see].forEach(e => e.remove()); t.textContent = "謝謝你"; /* 還沒填過「喜歡哪個功能」的人，這時候多一行字連過去；不理它就自己不見 */ let lk = false; try { lk = !localStorage.getItem("mi-like"); } catch (e) {} if (lk) { const a = h("a", "fl-s", el, "喜歡哪個功能？"); a.href = "about.html#like"; } setTimeout(() => el.remove(), lk ? 5000 : 1500); };
    /* 按了「不順」、沒點困難就關掉或離開：照樣送「不順」，不然只剩說順的人。離開的那一下來不及送，先記著（o.p），下次打開成績、設定再送 */ x.addEventListener("click", () => { if (st === 1) send(0, ""); el.remove(); });
    key("很順", () => { send(1, ""); bye(); }); key("不順", () => { st = 1; put(k, (z, o) => { z.x = 0; z.last = "a"; o.p = [k, nth]; }); t.textContent = "哪裡不順？"; r.replaceChildren(); s.remove(); see.remove(); r.classList.add("q"); Q[k][1].forEach(([c, w]) => key(w, () => { send(0, c); bye(); })); key("其他，我來說", () => { send(0, "other"); location.href = "about.html#note"; }); }); };
  /* 要問的時候才每 3 秒看一次有沒有空，問了就停 */
  const wait = () => { if (tm || !on || !due()) return; tm = setInterval(() => { const k = due(); if (k && !free()) return; clearInterval(tm); tm = null; if (k) show(k); }, 3000); };
  const hit = k => { put(k, z => { z.n = Math.min(99, z.n + 1); }); wait(); };
  if (on && WHERE.swing.includes(pg)) setTimeout(wait, 500);
  if (on && !/^(swing|caddie)\.html$/.test(pg)) setTimeout(() => { const p = get().p; if (Array.isArray(p) && Q[p[0]] && put(p[0], (z, o) => { z.c++; delete o.p; })) post(p[0], 0, "", +p[1] || 0); }, 1500);
  return { hit, due, get, T };
})();
