/* 現成的函式庫（OpenCV.js，WebAssembly 版）值不值得：node scripts/traj/speed/opencv_bench.js <node_modules 的路徑> <倒出來的一桿資料夾>
   量：檔案多大、載入多久、同樣大小的一格做「和 8 張參考的差分（min/max/absdiff 組起來）＋高斯模糊＋門檻＋連通區塊」多久。
   它的運算是單精度、順序不同，結果不會和現在的 JS 逐位元相同（只比時間）。 */
const fs = require("fs"), path = require("path"), nm = process.argv[2], d = process.argv[3], f = path.join(nm, "@techstark/opencv-js/dist/opencv.js"), t0 = Date.now();
(async () => { let cv = require(f); if (cv instanceof Promise) cv = await cv; else if (!cv.Mat) await new Promise(r => { cv.onRuntimeInitialized = r; }); const load = Date.now() - t0, m = JSON.parse(fs.readFileSync(path.join(d, "meta.json"), "utf8")), W = m.W, H = m.H, n = W * H, i0 = m.ts.findIndex(t => t > 0.15), fd = fs.openSync(path.join(d, "g.bin"), "r");
  const fr = k => { const b = Buffer.alloc(n); fs.readSync(fd, b, 0, n, k * n); const M = new cv.Mat(H, W, cv.CV_8UC1); M.data.set(b); return M; }, F = [0, -3, -2, 2, 3, -7, -6, 6, 7].map(g => fr(i0 + g)), pre = fr(0), tm = [];
  for (let rep = 0; rep < 5; rep++) { const t1 = Date.now(), mats = [], T = () => { const x = new cv.Mat(); mats.push(x); return x; };
    /* 4 張的中位數＝(總和−最小−最大)/2：用 16 位元算 */
    const med4 = (a, b, c, e) => { const lo = T(), hi = T(), t = T(), s = T(), o = T(); cv.min(a, b, lo); cv.min(lo, c, lo); cv.min(lo, e, lo); cv.max(a, b, hi); cv.max(hi, c, hi); cv.max(hi, e, hi); cv.addWeighted(a, 0.5, b, 0.5, 0, s, cv.CV_16S); cv.addWeighted(c, 0.5, e, 0.5, 0, t, cv.CV_16S); cv.add(s, t, s); cv.addWeighted(lo, 0.5, hi, 0.5, 0, t, cv.CV_16S); cv.subtract(s, t, o); return o; };
    const v16 = T(); F[0].convertTo(v16, cv.CV_16S); const p16 = T(); pre.convertTo(p16, cv.CV_16S); const r1 = T(), r2 = T(), r3 = T(); cv.subtract(v16, p16, r1); cv.subtract(v16, med4(F[1], F[2], F[3], F[4]), r2); cv.subtract(v16, med4(F[5], F[6], F[7], F[8]), r3);
    const mx = T(), mn = T(), pos = T(), neg = T(), nr1 = T(), nmn = T(), dd = T(), df = T(), bl = T(), th = T(), lab = T(), stats = T(), cen = T(), z = cv.Mat.zeros(H, W, cv.CV_16S); mats.push(z); cv.max(r2, r3, mx); cv.min(r2, r3, mn); cv.min(r1, mx, pos); cv.subtract(z, r1, nr1); cv.subtract(z, mn, nmn); cv.min(nr1, nmn, neg); cv.max(pos, neg, dd);
    dd.convertTo(df, cv.CV_32F); cv.GaussianBlur(df, bl, new cv.Size(7, 7), 0.8, 0.8, cv.BORDER_REFLECT_101); cv.threshold(bl, th, 3.75, 255, cv.THRESH_BINARY); const th8 = T(); th.convertTo(th8, cv.CV_8U); const nc = cv.connectedComponentsWithStats(th8, lab, stats, cen, 8, cv.CV_32S);
    tm.push(Date.now() - t1); if (!rep) console.log("連通區塊", nc); mats.forEach(x => x.delete()); }
  tm.sort((a, b) => a - b); console.log(JSON.stringify({ 檔案MB: +(fs.statSync(f).size / 1048576).toFixed(1), 載入ms: load, 一格ms: tm[tm.length >> 1], W, H })); process.exit(0); })();
