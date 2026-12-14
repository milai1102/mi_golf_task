"""軌跡研究共用：讀快取、算每一格的殘差（和前後幾格的中位數比，球是只出現一格的小點）"""
import json, os, glob
import cv2, numpy as np
SW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/swing"); CACHE = os.path.join(SW, "eval/traj_cache")
def files(only=None): return [f for f in sorted(glob.glob(os.path.join(CACHE, "*.npz"))) if not only or only in f]
def load(f):
    z = np.load(f, allow_pickle=True); m = json.loads(str(z["meta"])); return z["g"], z["ts"] - m["hit"], z["bg"], m
def med4(X):
    X = X.astype(np.int16); return ((X.sum(0) - X.min(0) - X.max(0)) // 2) if len(X) == 4 else np.median(X, axis=0).astype(np.int16)
def resid(G, i, gap=2, n=2):
    """第 i 格減掉前後（各隔 gap 格起、各 n 格）的中位數；回傳有號 int16（亮的球為正）"""
    T = len(G); idx = [j for j in list(range(i - gap - n + 1, i - gap + 1)) + list(range(i + gap, i + gap + n)) if 0 <= j < T]
    return G[i].astype(np.int16) - med4(G[idx])
