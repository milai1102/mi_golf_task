"""每一洞的盤點與合理性檢查（2026-12-19）：桿弟的新球洞圖只畫這一洞，所以每一洞要有什麼、哪些是猜的、哪裡不合理，一洞一列。

    python3 scripts/course_model/audit.py <簡稱> …  [--md 輸出.md] [--json 輸出.json]

檢查：發球台（幾色、來源）、旗桿、路線（直線或有轉折）、果嶺（推論的？旗桿在不在果嶺上）、球道、沙坑、水、樹林、球洞範圍；
路線長 vs 計分卡（最短 −10% 到最長 +10%）、發球台／旗桿在不在範圍裡、發球台在水裡、路線有幾成穿過樹林（> 15% 列出來）。
分級：complete＝發球台、旗桿、範圍都有、碼數對得上、沒有 todo、旗桿不是推的、路線穿過樹林 ≤ 15%；none＝沒有位置；其他 partial。
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmt
from common import OUT, YD, Local, dist_m, inside, polyline_len

WEAK = ("inferred",)


def _xy(lc, poly): return [lc.xy(*q) for q in poly]


def route_in_trees(line, trees, step=4.0):
    """路線（發球台後 20 公尺到旗桿前 15 公尺）上取點，落在樹林裡的比例。"""
    lc = Local(*line[0]); xy = _xy(lc, line); T = [_xy(lc, t) for t in trees]
    L = sum(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in zip(xy, xy[1:]))
    pts = []; d = 20.0
    while d < L - 15:
        acc = 0.0
        for a, b in zip(xy, xy[1:]):
            s = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            if acc + s >= d: t = (d - acc) / (s or 1); pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); break
            acc += s
        d += step
    if not pts: return 0.0
    return sum(1 for p in pts if any(inside(p, t) for t in T)) / len(pts)


def hole_row(M, H):
    g = lambda k: [it for it in fmt.items(H, k) if it.get("coords")]
    tees, pin, rt = g("tee"), fmt.one(H, "pin"), fmt.one(H, "route")
    lab = f"{H['nine']}{H['n']}"
    R = {"hole": lab, "par": H.get("par"), "card": fmt.card_yd(M, H) or {}, "issues": [], "todo": [t["note"] for t in fmt.items(H, "todo")]}
    if not pin and not rt:
        R["grade"] = "none"; R["issues"].append("沒有位置"); return R
    line = rt["coords"] if rt else ([tees[0]["coords"][0], pin["coords"][0]] if tees and pin else None)
    R["tee"] = f"{len(tees)}（{'、'.join(sorted({(t['words'][0] if t.get('words') else '?') for t in tees}))}）" + (f" {tees[0]['src']} {tees[0]['conf']}" if tees else "")
    R["pin"] = f"{pin['src']} {pin['conf']}" if pin else "—"
    R["route"] = ("轉折 " if rt and len(rt["coords"]) > 2 else "直線 ") + (f"{polyline_len(line) / YD:.0f} 碼" if line else "")
    greens = [x for x in g("green") if "far" not in x.get("attrs", {})]
    R["green"] = "/".join(sorted({x["src"] for x in greens})) or "—"
    for k in ("fairway", "sand", "water", "tree", "outline"):
        v = g(k); R[k] = (f"{len(v)} " + "/".join(sorted({x["src"] for x in v}))) if v else "—"
    if not tees: R["issues"].append("沒有發球台")
    if pin and pin["src"] in WEAK: R["issues"].append("旗桿是推的")
    if pin and greens and not any(inside(pin["coords"][0], x["coords"]) for x in greens):
        dmin = min(min(dist_m(pin["coords"][0], q) for q in x["coords"]) for x in greens)
        if dmin > 3: R["issues"].append(f"旗桿不在果嶺上（離果嶺邊 {dmin:.0f} 公尺）")
    if not greens: R["issues"].append("沒有果嶺")
    elif all(x["src"] in WEAK for x in greens): R["issues"].append("果嶺是推的（橢圓）")
    if line and R["card"]:
        L = polyline_len(line) / YD; lo, hi = min(R["card"].values()), max(R["card"].values())
        if not 0.9 * lo <= L <= 1.1 * hi: R["issues"].append(f"路線 {L:.0f} 碼 vs 計分卡 {lo}–{hi}")
    if not R["card"]: R["issues"].append("沒有計分卡碼數")
    ol = g("outline")
    if not ol: R["issues"].append("沒有球洞範圍")
    else:
        if all(x["src"] in WEAK for x in ol): R["issues"].append("範圍是推的帶子")
        for nm, p in (("發球台", tees[0]["coords"][0] if tees else None), ("旗桿", pin["coords"][0] if pin else None)):
            if p and not any(inside(p, x["coords"]) for x in ol): R["issues"].append(f"{nm}不在範圍裡")
    if tees and any(inside(tees[0]["coords"][0], w["coords"]) for w in g("water")): R["issues"].append("發球台在水裡")
    tr = [x["coords"] for x in g("tree") if len(x["coords"]) >= 3]
    if line and tr:
        f = route_in_trees(line, tr); R["tree_on_route"] = round(f, 2)
        if f > 0.15: R["issues"].append(f"路線 {f:.0%} 在樹林裡")
    if H.get("par") and H["par"] >= 4 and not g("fairway"): R["issues"].append("沒有球道（畫圖沿路線推）")
    low = [k for k in ("tee", "pin") if (fmt.one(H, k) or {}).get("conf") == "low"]
    if low: R["issues"].append("可信度低：" + "、".join({"tee": "發球台", "pin": "旗桿"}[k] for k in low))
    hard = [i for i in R["issues"] if not i.startswith(("沒有球道", "果嶺是推的", "可信度低"))]
    R["grade"] = "complete" if not hard and not R["todo"] and tees and pin and ol else "partial"
    return R


def audit(short):
    M = fmt.load(os.path.join(OUT, f"{short}.txt"))
    rows = [hole_row(M, H) for H in M["holes"]]
    srcs = sorted({it.get("src") for H in M["holes"] for it in H["items"] if it.get("src")})
    return {"course": short, "name": M.get("name"), "holes": len(rows), "srcs": srcs,
            "complete": sum(r["grade"] == "complete" for r in rows), "partial": sum(r["grade"] == "partial" for r in rows),
            "none": sum(r["grade"] == "none" for r in rows), "rows": rows, "notes": M.get("notes", [])}


def md(A):
    L = [f"### {A['course']}（{A['name']}）", "", f"{A['holes']} 洞：完整 {A['complete']}、部分 {A['partial']}、沒有位置 {A['none']}。來源：{', '.join(A['srcs'])}", "",
         "| 洞 | par | 發球台 | 旗桿 | 路線 | 果嶺 | 球道 | 沙坑 | 水 | 樹林 | 範圍 | 問題 / todo |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in A["rows"]:
        if r["grade"] == "none":
            L.append(f"| {r['hole']} | {r['par'] or '?'} | — | — | — | — | — | — | — | — | — | **沒有位置**；" + "；".join(r["todo"]) + " |"); continue
        L.append("| " + " | ".join(str(x) for x in (r["hole"], r["par"] or "?", r["tee"], r["pin"], r["route"], r["green"], r["fairway"], r["sand"], r["water"], r["tree"], r["outline"],
                                                       ("✓ " if r["grade"] == "complete" else "") + "；".join(r["issues"] + r["todo"]))) + " |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    a = sys.argv[1:]; mdo = jso = None
    if "--md" in a: i = a.index("--md"); mdo = a[i + 1]; del a[i:i + 2]
    if "--json" in a: i = a.index("--json"); jso = a[i + 1]; del a[i:i + 2]
    As = [audit(s) for s in a]
    for A in As: print(f"{A['course']}: {A['holes']} 洞 完整 {A['complete']} 部分 {A['partial']} 沒有位置 {A['none']}")
    if mdo: open(mdo, "w", encoding="utf-8").write("\n".join(md(A) for A in As))
    if jso: json.dump(As, open(jso, "w"), ensure_ascii=False, indent=1)
