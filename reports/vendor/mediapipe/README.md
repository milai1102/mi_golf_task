# MediaPipe Tasks Vision（姿勢辨識）

「揮桿」頁在手機瀏覽器裡找出影片中的人體骨架用的程式庫，放在這裡由 GitHub Pages 直接提供（練習場網路不穩，不從 CDN 臨時抓）。

- `vision_bundle.mjs`、`vision_wasm_internal.js`、`vision_wasm_internal.wasm`：npm 套件 `@mediapipe/tasks-vision` **0.10.21**（Apache-2.0，見 `LICENSE`）。
  選這一版是因為它不會回傳使用統計；1.x 版的程式裡有回報到 `odml.pa.googleapis.com` 的使用統計，所以不用。升級前先 `grep odml vision_bundle.mjs` 確認。
- `pose_landmarker_lite.task`、`pose_landmarker_full.task`：Google 提供的姿勢模型，由 `.github/workflows/vendor.yml` 從官方網址下載，檢查碼在 `MODELS.sha256`。
- 影片只在使用者的手機上運算，不上傳。
