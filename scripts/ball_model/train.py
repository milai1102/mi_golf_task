"""訓練找球的小模型。輸入：三格 64×64（這一格、和前一格的差、和後一格的差）；輸出：球在哪裡的熱度圖。
全部是卷積，所以訓練用 64×64，實際用的時候可以丟更大的區塊。
合成資料：在沒有球的小塊上貼一顆模糊的球（各種速度、方向、亮度），前後兩格貼在軌跡上前後的位置。
用法：python3 scripts/ball_model/train.py 訓練影片名,... 驗收影片名,...  → data/swing/ball_model/ball_v0.onnx"""
import glob, os, sys, numpy as np, torch, torch.nn as nn
D = os.path.join(os.path.dirname(__file__), "..", "..", "data", "swing", "ball_model"); P = 64; torch.manual_seed(0); rng = np.random.default_rng(0)
def load(names):
    X, Y = [], []
    for n in names:
        n, _, sw = n.partition(":"); z = np.load(os.path.join(D, f"ds_{n}.npz")); k = np.ones(len(z["X"]), bool)
        if sw: k = np.isin(z["M"][:, 0], [abs(int(v)) for v in sw.split("+")]) ^ sw.startswith("-")      # 名稱:3+5 只要第 3、5 桿；名稱:-6+7 不要第 6、7 桿
        X.append(z["X"][k]); Y.append(z["Y"][k])
    return np.concatenate(X), np.concatenate(Y)
def feat(X):                                   # X: N×3×P×P uint8 → N×3×P×P float（這一格、差、差）
    X = X.astype(np.float32) / 255; return np.stack([X[:, 1], X[:, 1] - X[:, 0], X[:, 1] - X[:, 2]], 1)
def heat(Y, s=2.0):
    yy, xx = np.mgrid[0:P, 0:P]; H = np.zeros((len(Y), 1, P, P), np.float32)
    for i, (x, y) in enumerate(Y):
        if x >= 0: H[i, 0] = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * s * s))
    return H
def streak(img, x0, y0, x1, y1, amp, wid):
    yy, xx = np.mgrid[0:P, 0:P].astype(np.float32); dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy + 1e-6
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1); d2 = (xx - (x0 + t * dx)) ** 2 + (yy - (y0 + t * dy)) ** 2
    return np.clip(img.astype(np.float32) + amp * np.exp(-d2 / (2 * wid * wid)), 0, 255)
def synth(neg, n):                             # 在負樣本上貼球
    X = np.empty((n, 3, P, P), np.uint8); Y = np.empty((n, 2), np.float32)
    for k in range(n):
        b = neg[rng.integers(len(neg))].astype(np.float32); cx, cy = rng.uniform(10, P - 10, 2); ang = rng.uniform(0, 2 * np.pi); sp = rng.choice([rng.uniform(0, 4), rng.uniform(4, 16), rng.uniform(16, 45)])
        vx, vy = sp * np.cos(ang), sp * np.sin(ang); wid = rng.uniform(0.8, 2.6); L = sp * rng.uniform(0.25, 0.9) / 2
        amp = rng.uniform(18, 110) * (1 if rng.random() < 0.8 else -0.6) / (1 + L / 6)          # 拖得越長越淡；偶爾是比背景暗的球
        ux, uy = np.cos(ang), np.sin(ang)
        for j, o in ((0, -1), (1, 0), (2, 1)):
            px, py = cx + o * vx, cy + o * vy
            if o == 0 or rng.random() < 0.85: b[j] = streak(b[j], px - ux * L, py - uy * L, px + ux * L, py + uy * L, amp * rng.uniform(0.8, 1.2), wid)
        X[k] = b.astype(np.uint8); Y[k] = [cx, cy]
    return X, Y
class Net(nn.Module):
    def __init__(s, c=20):
        super().__init__(); A = lambda i, o, d=1: nn.Sequential(nn.Conv2d(i, o, 3, padding=d, dilation=d), nn.BatchNorm2d(o), nn.ReLU(inplace=True))
        s.f = nn.Sequential(A(3, c), A(c, c), A(c, c, 2), A(c, c, 4), A(c, c, 2), A(c, c), nn.Conv2d(c, 1, 1))
    def forward(s, x): return s.f(x)
def peaks(H, thr):                              # 每一塊取最高的一點
    N = len(H); flat = H.reshape(N, -1); i = flat.argmax(1); return np.stack([i % P, i // P], 1), flat.max(1) > thr, flat.max(1)
def score(net, X, Y, thr=0.5):
    net.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(X), 256): out.append(torch.sigmoid(net(torch.from_numpy(feat(X[i:i + 256])))).numpy())
    H = np.concatenate(out)[:, 0]; pk, on, mx = peaks(H, thr); pos = Y[:, 0] >= 0; d = np.hypot(pk[:, 0] - Y[:, 0], pk[:, 1] - Y[:, 1])
    return {"正樣本": int(pos.sum()), "找到而且在3px內": int((on & pos & (d <= 3)).sum()), "找到但位置錯": int((on & pos & (d > 3)).sum()), "沒找到": int((~on & pos).sum()), "負樣本": int((~pos).sum()), "負樣本誤報": int((on & ~pos).sum())}
if __name__ == "__main__":
    tr, te = sys.argv[1].split(","), sys.argv[2].split(","); Xr, Yr = load(tr); neg = Xr[Yr[:, 0] < 0]; print("真實訓練樣本", len(Xr), "其中有球", int((Yr[:, 0] >= 0).sum()))
    net = Net(); opt = torch.optim.Adam(net.parameters(), 2e-3); print("參數", sum(p.numel() for p in net.parameters()))
    EP = int(os.environ.get("EP", 14))
    for ep in range(EP):
        Xs, Ys = synth(neg, 4000); X = np.concatenate([Xr, Xs]); Y = np.concatenate([Yr, Ys]); fl = rng.random(len(X)) < 0.5; X[fl] = X[fl][:, :, :, ::-1]; Y[fl & (Y[:, 0] >= 0), 0] = P - 1 - Y[fl & (Y[:, 0] >= 0), 0]
        gain = rng.uniform(0.6, 1.3, (len(X), 1, 1, 1)); X = np.clip(X * gain, 0, 255).astype(np.uint8); idx = rng.permutation(len(X)); net.train(); tot = 0
        for i in range(0, len(idx), 64):
            j = idx[i:i + 64]; x = torch.from_numpy(feat(X[j])); h = torch.from_numpy(heat(Y[j])); o = net(x); p = torch.sigmoid(o)
            loss = (nn.functional.binary_cross_entropy_with_logits(o, h, reduction="none") * (1 + 30 * h) * ((p - h).abs() ** 1.5 + 0.02)).mean(); opt.zero_grad(); loss.backward(); opt.step(); tot += loss.item()
        if ep == EP * 2 // 3:
            for g in opt.param_groups: g["lr"] = 5e-4
        print(ep, round(tot, 3), flush=True)
    for n in te:
        Xt, Yt = load([n]); print("驗收", n, score(net, Xt, Yt))
    Xs, Ys = synth(neg, 2000); print("合成", score(net, Xs, Ys)); print("訓練的真實", score(net, Xr, Yr))
    net.eval(); out = os.path.join(D, "ball_v0.onnx"); torch.onnx.export(net, torch.zeros(1, 3, P, P), out, input_names=["x"], output_names=["heat"], dynamic_axes={"x": {0: "n", 2: "h", 3: "w"}, "heat": {0: "n", 2: "h", 3: "w"}}, opset_version=17); torch.save(net.state_dict(), os.path.join(D, "ball_v0.pt")); print("存到", out, os.path.getsize(out), "bytes")
