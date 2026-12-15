/* 把 patches.js 的改法寫進正式的檔案：node scripts/traj/speed/apply.js [--write] 名稱…（不給名稱＝全部；沒有 --write 只檢查標記在不在、是不是唯一）
   正式的檔案之後如果改過、標記對不上，這裡會說是哪一條，要照新的原文更新 patches.js。套用之後用 cmp.js 對倒出來的桿確認結果逐字相同，再照 CLAUDE.md 整組跑。 */
const fs = require("fs"), path = require("path"), P = require("./patches.js"), a = process.argv.slice(2), wr = a.includes("--write"), names = a.filter(x => x !== "--write"), dir = path.join(__dirname, "../../../src/web/swing"), txt = {}; let bad = 0;
for (const k of (names.length ? names : Object.keys(P))) for (const [f, find, repl] of P[k]) { const t = txt[f] || (txt[f] = fs.readFileSync(path.join(dir, f), "utf8")), n = t.split(find).length - 1; if (n !== 1) { bad++; console.log("✗", k, f, "標記出現", n, "次：", find.slice(0, 60)); continue; } txt[f] = t.replace(find, () => repl); console.log("✓", k, f); }
if (wr && !bad) { for (const f in txt) fs.writeFileSync(path.join(dir, f), txt[f]); console.log("已寫入", Object.keys(txt).join("、")); } else if (wr) console.log("有標記對不上，沒有寫入");
