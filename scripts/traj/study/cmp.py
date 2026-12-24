"""兩次整組的結果逐桿比：追到幾秒、幾點、距離、可信度怎麼變。用法：python cmp.py 前/all.json 後/all.json [--eye eye.json]（有 eye 就順便報新追到的點是不是在離線找到的球上）"""
import sys, json, numpy as np
a = [x for x in sys.argv[1:] if not x.startswith("--")]; A = {r["name"]: r for r in json.load(open(a[0]))}; B = {r["name"]: r for r in json.load(open(a[1]))}
far = lambda r: r.get("phys") and r["phys"].get("method") == "far" and not r["phys"].get("launch")
N = [n for n in A if n in B and far(A[n]) and far(B[n])]; dt = np.array([B[n]["phys"]["tlast"] - A[n]["phys"]["tlast"] for n in N]); dn = np.array([B[n]["phys"]["nin"] - A[n]["phys"]["nin"] for n in N]); ry = np.array([B[n]["phys"]["carry_yd"] / A[n]["phys"]["carry_yd"] - 1 for n in N])
print("兩邊都有遠的線：%d 桿｜追得比較久（多 0.1 秒以上）%d、比較短 %d｜點數 多 %d、少 %d｜追到幾秒 中位 %.2f → %.2f｜距離改變 |中位| %.1f%%、超過 10%% 的 %d 桿" % (len(N), (dt > 0.1).sum(), (dt < -0.1).sum(), (dn > 0).sum(), (dn < 0).sum(), np.median([A[n]["phys"]["tlast"] for n in N]), np.median([B[n]["phys"]["tlast"] for n in N]), 100 * np.median(np.abs(ry)), (np.abs(ry) > 0.1).sum()))
tr = {}
for n in A:
    if n in B: k = ((A[n].get("phys") or {}).get("trust") or "沒有線", (B[n].get("phys") or {}).get("trust") or "沒有線"); tr[k] = tr.get(k, 0) + 1
print("可信度 前→後：", "；".join("%s→%s %d" % (k[0], k[1], v) for k, v in sorted(tr.items()) if k[0] != k[1]) or "沒有變")
sd = [(A[n]["phys"]["sdV"] / A[n]["phys"]["speed"], B[n]["phys"]["sdV"] / B[n]["phys"]["speed"]) for n in N]; print("初速的不確定（相對）中位 %.1f%% → %.1f%%；超過 10%% 的 %d → %d 桿" % (100 * np.median([s[0] for s in sd]), 100 * np.median([s[1] for s in sd]), sum(s[0] > 0.1 for s in sd), sum(s[1] > 0.1 for s in sd)))
for n in sorted(N, key=lambda n: -abs(B[n]["phys"]["carry_yd"] / A[n]["phys"]["carry_yd"] - 1)):
    p, q = A[n]["phys"], B[n]["phys"]
    if abs(q["carry_yd"] / p["carry_yd"] - 1) > 0.05 or q["tlast"] < p["tlast"] - 0.1: print("  %s %s：%.0f → %.0f 碼（%s→%s）追到 %.2f → %.2f 秒、%d → %d 點、rms %.1f → %.1f" % (A[n].get("club"), n[-26:], p["carry_yd"], q["carry_yd"], p["trust"], q["trust"], p["tlast"], q["tlast"], p["nin"], q["nin"], p["rms"], q["rms"]))
for n in A:
    if n in B and bool(A[n].get("phys")) != bool(B[n].get("phys")): p, q = A[n].get("phys"), B[n].get("phys"); print("  %s %s：%s → %s" % (A[n].get("club"), n[-26:], "%.0f 碼 %s" % (p["carry_yd"], p["trust"]) if p else "沒有線", "%.0f 碼 %s %s" % (q["carry_yd"], q["trust"], "hunt" if q.get("hunt") else "launch" if q.get("launch") else "") if q else "沒有線"))
ms = lambda R: np.median([r.get("msAll") or 0 for r in R.values() if r.get("msAll")]); print("每桿時間（離線 JS）中位 %.0f → %.0f ms" % (ms(A), ms(B)))
