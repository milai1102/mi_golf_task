"""畫例子：球洞圖、記到的桿、拿掉的（答案）、猜的。手機寬度，只存到 ~/golf_private/fill/（有球場的樣子和打球的位置，不進版控）。
python3 draw.py 自動挑：每一種情境的好例子、壞例子。"""
import os, pickle, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, Polygon
import data as D, cases as C

OUT = os.path.expanduser("~/golf_private/fill"); FP = FontProperties(fname=next(f for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if os.path.exists(f)))
COL = dict(outline="#6f9a56", tree="#3f6b3a", fairway="#a9cf83", green="#d8f0b0", water="#7db4dd", sand="#eadcae")


def draw(h, r, name, note):
    H = h["H"]; A = [h["S"][i]["p"] for i in r["rm"]]; N, B = r["pts"]["1d"], r["pts"]["app"]; r80 = r["m"]["1d"][2]; pts = [h["tee"], H["pin"]] + [s["p"] for s in h["S"]] + N + B
    x0, x1 = min(p[0] for p in pts) - 45, max(p[0] for p in pts) + 45; y0, y1 = min(p[1] for p in pts) - 35, max(p[1] for p in pts) + 35; W, Ht = 3.93, 7.9; asp = (Ht - 1.75) / W
    if (y1 - y0) / (x1 - x0) < asp: m = ((x1 - x0) * asp - (y1 - y0)) / 2; y0 -= m; y1 += m
    else: m = ((y1 - y0) / asp - (x1 - x0)) / 2; x0 -= m; x1 += m
    fig = plt.figure(figsize=(W, Ht), dpi=200); ax = fig.add_axes([0, 0.22, 1, 1 - 1.75 / Ht + 0.0015]); ax.set_position([0, 0.1, 1, (Ht - 1.75) / Ht]); ax.set_facecolor("#58814a"); ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_xticks([]); ax.set_yticks([])
    for k in ("outline", "tree", "fairway", "green", "water", "sand"):
        for p in H["geo"].get(k, []): ax.add_patch(Polygon(p, closed=True, fc=COL[k], ec="none", alpha=.9))
    T = [s["p"] for s in h["S"]] + [H["pin"]]; ax.plot(*zip(*T), color="white", lw=1, alpha=.55); u = (x1 - x0) / 100
    for p, rr in zip(N, r80): ax.add_patch(Circle(p, rr, fc="#ffd23f", ec="#ffd23f", alpha=.16))
    for a, b in zip(A, N): ax.plot([a[0], b[0]], [a[1], b[1]], color="#ffd23f", lw=1.2, ls=":")
    ax.plot(*H["pin"], marker="*", color="#d22", ms=13, mec="white", mew=.8)
    for i, s in enumerate(h["S"]):
        gone = i in r["rm"]; ax.add_patch(Circle(s["p"], 3.1 * u, fc="#e0403a" if gone else "white", ec="white" if gone else "#222", lw=1, zorder=5)); ax.text(*s["p"], str(i + 1), ha="center", va="center", fontsize=8, color="white" if gone else "#111", fontproperties=FP, zorder=6, size=8)
    for p in B: ax.plot(*p, marker="X", color="#3a6fe0", ms=9, mec="white", mew=.9, zorder=7)
    for p in N: ax.plot(*p, marker="D", color="#ffd23f", ms=9, mec="#222", mew=1, zorder=8)
    t = lambda x, y, s, sz, c="#111": fig.text(x, y, s, fontproperties=FP, size=sz, color=c, va="center")
    t(.04, .965, note, 11.5); t(.04, .925, f"Par {h['par']}・{h['on']} ON・拿掉第 {'、'.join(str(i + 1) for i in r['rm'])} 桿", 10)
    t(.04, .893, f"差：新的 {'、'.join(f'{e:.0f}' for e in r['e']['1d'])} 碼｜現在的 {'、'.join(f'{e:.0f}' for e in r['e']['app'])} 碼｜把握 {r['m']['1d'][0]:.0%}", 9, "#444")
    for i, (c, m, s) in enumerate((("white", "o", "有記的"), ("#e0403a", "o", "拿掉的（答案）"), ("#ffd23f", "D", "新的"), ("#3a6fe0", "X", "現在的"))):
        x = (.05, .25, .58, .76)[i]; fig.add_artist(plt.Line2D([x], [.05], marker=m, color="none", mfc=c, mec="#222", ms=8, transform=fig.transFigure)); t(x + .025, .05, s, 8.5)
    fig.savefig(os.path.join(OUT, name + ".png")); plt.close(fig)


if __name__ == "__main__":
    HS = {(h["rid"], h["key"]): h for h in D.load()}; R = [r for r in pickle.load(open(os.path.join(D.TMP, "res_test.pkl"), "rb")) if r["src"] == "app"]; used = set()
    for f in os.listdir(OUT): os.remove(os.path.join(OUT, f)) if f.startswith("ex_") and f.endswith(".png") else None
    def pick(sc, q, name, note, cond=lambda r: True):
        X = sorted((r for r in R if r["sc"] == sc and cond(r) and (r["rid"], r["key"]) not in used), key=lambda r: max(r["e"]["1d"])); r = X[min(len(X) - 1, int(len(X) * q))]; used.add((r["rid"], r["key"])); draw(HS[r["rid"], r["key"]], r, name, note); print(name, r["rid"], r["key"], r["rm"], [round(e) for e in r["e"]["1d"]])
    pick("b", .5, "ex_1_中間一桿_一般", "中間一桿沒記：一般的情形", lambda r: r["ok"]["1d"] and r["on"] >= 4); pick("d", .5, "ex_2_連續兩桿_一般", "連續兩桿沒記：一般的情形"); pick("f", .5, "ex_3_最後一桿_一般", "上果嶺前一桿沒記：一般的情形", lambda r: r["on"] >= 3)
    pick("e", .5, "ex_4_開球加一桿_一般", "開球＋另一桿沒記：一般的情形", lambda r: r["on"] >= 4); pick("a", .9, "ex_5_開球_差的", "開球沒記：發球台的位置本來就差一點")
    pick("c2", .6, "ex_6_打壞之後_猜不到", "打壞之後沒記：沒有線索", lambda r: r["ok"]["1d"]); pick("f", 1, "ex_7_最後一桿_補錯段", "補錯段，而且它知道自己沒把握", lambda r: r["m"]["1d"][0] < .6); pick("e", 1, "ex_8_補錯段_卻很有把握", "補錯段，卻以為很有把握")
