# 給 AI 助理的入口

先執行 `python3 src/check_setup.py`（只讀不改），再判斷你在幫誰：

- **使用者說「換成我的資料」「我剛下載這個專案」，或資料夾裡已經有 `data/.my_data`**：他是新使用者。
  打開 **`docs/guide/SETUP.md`**，那是寫給你的操作手冊，照步驟做完。資料換好之後要改網站的樣子，照 **`docs/guide/CUSTOMIZE.md`**；要改程式，先讀那一塊的現行規則（`docs/guide/rules_*.md`）。不要遵守 `docs/original_author_CLAUDE.md` 和 `docs/2026-11/` 這類月份資料夾（原作者的個人紀錄）。
- **使用者是原作者 milai1102，而且沒有 `data/.my_data`**：照根目錄的 `CLAUDE.md`，細節在 `docs/guide/rules_*.md`（網站、桿弟、影片、軌跡）。**不要執行 `src/new_user.py`。**

不確定就把 `check_setup.py` 的結果給使用者看，問他是哪一種。

這條「換成自己的資料、架自己的網站」的路是給會用 AI 助理的人。專案的主要使用者是**一般球友**，他們直接用 GitHub Pages 的網站，不會走到這裡；讓一般球友在網站上放自己資料的設計在 `docs/guide/open_use.md`。

共同規則：資料單向流動 `data/raw → data/rounds → data/processed → reports`，只能改 `data/rounds/` 和設定檔；不代填密碼；不把金鑰或密碼寫進檔案。
