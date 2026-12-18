/* 球場簡圖 → 桿弟資料（src/web/caddie/coursedata.js）和舊的桿弟資料（Garmin／空拍建的 REPORT）逐洞比。
   用法：node tests/coursedata_node.js 舊的caddie.html   （舊的：MI_CADDIE_SRC=old python3 src/build_report.py 產生的 reports/caddie.html）
   印出每一座打過的球場：洞數、發球台／旗桿／路線最大差（像素）、k、多邊形個數不同的洞；最後一行「不同 N 洞」。 */
const fs = require("fs"), path = require("path");
const CD = require(path.join(__dirname, "../src/web/caddie/coursedata.js"));
const s = fs.readFileSync(process.argv[2], "utf8"), i = s.indexOf("const REPORT = ") + 15;
let depth = 0, j = i; for (; j < s.length; j++) { const c = s[j]; if (c === "{") depth++; else if (c === "}") { depth--; if (!depth) break; } else if (c === '"') { j++; while (s[j] !== '"') { if (s[j] === "\\") j++; j++; } } }
const R = JSON.parse(s.slice(i, j + 1)), sec = R.sections.find(x => x.kind === "caddie");
const d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
let bad = 0, tot = 0;
const seen = new Set();
sec.data.forEach(c => {
  const f = path.join(__dirname, "../data/course_model", c.short + ".txt"); if (!fs.existsSync(f)) { console.log(c.short, "沒有檔"); return; }
  const { course, geo } = CD.toCaddie(CD.parse(fs.readFileSync(f, "utf8")), {});
  const st = { n: 0, tee: 0, pin: 0, path: 0, k: 0, poly: 0, miss: 0, extra: 0 };
  c.layouts.forEach(L => {
    const L1 = course.layouts.find(x => x.cid === L.cid); if (!L1) { st.miss += L.holes.length; return; }
    L.holes.forEach(H0 => { const key = L.cid + "_" + H0.h; if (seen.has(key)) return; seen.add(key); tot++; const H1 = L1.holes.find(x => x.h === H0.h); if (!H1) { st.miss++; bad++; return; } st.n++;
      st.tee = Math.max(st.tee, d(H0.tee, H1.tee)); st.pin = Math.max(st.pin, d(H0.pin, H1.pin)); st.k = Math.max(st.k, Math.abs(H0.k - H1.k));
      if (H0.path.length === H1.path.length) st.path = Math.max(st.path, ...H0.path.map((q, t) => d(q, H1.path[t]))); else st.path = 999;
      const g0 = (R.geo[L.cid] || {})[H0.h] || {}, g1 = geo[L.cid][H0.h] || {}; let pd = 0;
      ["outline", "fairway", "green", "sand", "water", "tree"].forEach(k => { const a = (g0[k] || []).filter(p => p && p.length >= 3).length, b = (g1[k] || []).length; if (a !== b) { pd++; if (b < a) console.log("  少了", c.short, L.label, H0.h, k, a, "→", b); } });
      if (pd) st.poly++; if (d(H0.tee, H1.tee) > 2 || d(H0.pin, H1.pin) > 2 || Math.abs(H0.k - H1.k) > 0.001) bad++; });
  });
  console.log(`${c.short} ${course.layouts.map(x => x.label || "-").join("/")}：${st.n} 洞，缺 ${st.miss}，發球台 ${st.tee.toFixed(2)} 旗桿 ${st.pin.toFixed(2)} 路線 ${st.path.toFixed(2)} k ${st.k.toFixed(4)}，多邊形個數不同 ${st.poly} 洞`);
});
console.log(`共 ${tot} 洞，位置不同 ${bad} 洞`);
