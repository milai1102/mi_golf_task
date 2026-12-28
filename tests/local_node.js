/* 新版「成績頁在瀏覽器裡算」的對照測試：Python 的正式流程（tests/local_ref.py）和網頁的 src/web/local*.js，用作者的同一份資料逐數字比。
   用法：python3 tests/local_ref.py > /tmp/ref.json && python3 scripts/export_personal.py --out /tmp/hist.json && node tests/local_node.js /tmp/ref.json /tmp/hist.json [只比這幾張圖的 id,…]
   數字容許 1e-9 的差（Python 和 JS 的浮點運算順序可能差最後一位）；文字（說明裡的數字）要一模一樣。 */
const fs = require("fs"), path = require("path"), vm = require("vm");
const ROOT = path.join(__dirname, ".."), ref = JSON.parse(fs.readFileSync(process.argv[2], "utf8")), file = JSON.parse(fs.readFileSync(process.argv[3], "utf8")), only = process.argv[4] ? process.argv[4].split(",") : null;
const html = fs.readFileSync(path.join(ROOT, "reports/caddie.html"), "utf8"), REPORT = JSON.parse(/const REPORT = (\{.*?\});\n/s.exec(html)[1]);
const mem = {}, localStorage = { getItem: k => k in mem ? mem[k] : null, setItem: (k, v) => { mem[k] = String(v); }, removeItem: k => { delete mem[k]; }, key: i => Object.keys(mem)[i], get length() { return Object.keys(mem).length; } };
const ctx = { REPORT, localStorage, console }; vm.createContext(ctx);
const order = fs.readFileSync(path.join(ROOT, "src/web/ORDER"), "utf8").split(/\s+/).filter(n => /^(myrounds|local[a-z_]*)\.js$/.test(n) && n !== "local_ui.js");
order.forEach(n => vm.runInContext(fs.readFileSync(path.join(ROOT, "src/web", n), "utf8"), ctx, { filename: n }));
vm.runInContext("this.LOCAL = LOCAL;", ctx);
const L = ctx.LOCAL; mem[L.HK] = JSON.stringify(L.fromFile(file)); L.reset();
let bad = 0, nOk = 0;
const diff = (a, b, p, out) => { if (out.length > 8) return;
  if (typeof a === "number" && typeof b === "number") { if (!(a === b || Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b)))) out.push(`${p}: JS ${a}  Python ${b}`); return; }
  if (a === null || b === null || typeof a !== "object" || typeof b !== "object") { if (a !== b) out.push(`${p}: JS ${JSON.stringify(a)}  Python ${JSON.stringify(b)}`); return; }
  if (Array.isArray(a) !== Array.isArray(b)) { out.push(`${p}: 型別不同`); return; }
  const ks = new Set(Object.keys(a).concat(Object.keys(b))); ks.forEach(k => { if (!(k in a)) out.push(`${p}.${k}: JS 沒有`); else if (!(k in b)) out.push(`${p}.${k}: Python 沒有`); else diff(a[k], b[k], p + "." + k, out); }); };
const D = L.db(); console.log("JS 讀到", D.R.length, "場", D.H.length, "洞", D.S.length, "桿");
const targets = ref.rounds && ref.rounds.targets;
Object.keys(ref).forEach(id => { if (only && !only.includes(id)) return; const R = ref[id], S = L.SECTIONS[id.replace(/^_/, "")];
  if (!S) { console.log("・還沒搬：", id, R.title || R.error || ""); return; }
  let G; try { G = S.f(D, targets); } catch (e) { G = { error: String(e) }; }
  if (R.error || G.error) { if (!(R.error && G.error)) { console.log("✗", id, "Python", R.error || "ok", "JS", G.error || "ok"); bad++; } else { console.log("✓", id, "（兩邊都算不出來）"); nOk++; } return; }
  /* 網站沒有設個人目標（config 的 targets）就不畫目標線、也不寫那一句；Python 那一份一律有：不比這幾樣 */ if (!REPORT.targets && id === "score-par") { [G, R].forEach(x => { delete x.data.target; delete x.data.targetLabel; }); R.note = R.note.replace(/目標線：[^。]*。/, ""); }
  const out = []; diff(JSON.parse(JSON.stringify(G)), R, id, out);
  if (out.length) { bad++; console.log("✗", id); out.forEach(x => console.log("   ", x)); } else { nOk++; console.log("✓", id); } });
console.log(bad ? `不一致 ${bad} 張` : `全部一致（${nOk} 張）`); process.exit(bad ? 1 : 0);
