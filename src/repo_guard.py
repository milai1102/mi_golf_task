"""建網站的檢查：公開網站只能從進版控的檔產生（2026-12-22）。

data/raw/gps（手錶的原始 GPS）只在一份工作副本裡，以前建網站時默默讀它，在 git worktree 建的網站就少了 30 座球場的輪廓、
一半的球場難度，誰也沒發現。這裡在建的時候記下讀過哪些檔、列過哪些資料夾，建完和 git 比對：
- 讀了 .gitignore 擋掉的（私人檔、衍生物）→ 錯誤，build_report.py 以失敗結束。
- 讀了還沒 git add 的新檔 → 提醒：要一起進 commit，不然別的地方建出來不一樣。
不是 git 的資料夾（下載的壓縮檔）沒辦法比，略過。
"""
import os, subprocess, sys


class Guard:
    def __init__(self, root):
        self.root = os.path.realpath(root); self.seen = set(); self.on = True
        sys.addaudithook(self._hook)

    def _hook(self, event, args):
        if not self.on or event not in ("open", "os.listdir", "os.scandir"): return
        p = args[0] if args else None
        if not isinstance(p, (str, bytes, os.PathLike)): return
        if event == "open" and isinstance(args[1], str) and any(c in args[1] for c in "wax"): return          # 寫出去的不算
        p = os.path.realpath(os.path.abspath(os.fsdecode(p)))
        if p.startswith(self.root + os.sep) and "__pycache__" not in p: self.seen.add(os.path.relpath(p, self.root))

    def check(self):
        """回傳 (錯誤：被 .gitignore 擋掉的, 提醒：還沒加進 git 的)；不是 git 的資料夾回傳 None。"""
        self.on = False
        git = lambda *a, inp=None: subprocess.run(["git", "-C", self.root, *a], input=inp, capture_output=True, text=True)
        seen = sorted(p for p in self.seen if os.path.exists(os.path.join(self.root, p)))
        try: top = git("rev-parse", "--show-toplevel")
        except OSError: return None
        if top.returncode or os.path.realpath(top.stdout.strip()) != self.root: return None
        tracked = set(git("ls-files", "-z").stdout.split("\0")); left = [p for p in seen if p not in tracked and not any(t.startswith(p + "/") for t in tracked)]
        ig = set(git("check-ignore", "-z", "--stdin", inp="\0".join(left)).stdout.split("\0")) if left else set()
        return [p for p in left if p in ig], [p for p in left if p not in ig]


def report(guard):
    """印出結果；有讀到私人檔就回傳 False。"""
    r = guard.check()
    if r is None: print("（不是 git 的資料夾，沒有檢查網站用到的檔有沒有進版控）"); return True
    bad, new = r
    if new: print("⚠️ 網站用到還沒加進 git 的檔，要一起 commit，不然別的地方建出來不一樣：\n  " + "\n  ".join(new[:20]))
    if bad: print("❌ 網站用到不進版控的檔（.gitignore），在別的地方建出來會不一樣。把要用的、不是個人的部分整理成進版控的檔，不要直接讀：\n  " + "\n  ".join(bad[:20]) + (f"\n  …共 {len(bad)} 個" if len(bad) > 20 else ""))
    return not bad
