"""MI 球場簡圖格式（.txt）的讀寫。格式說明在 docs/guide/course_model.md。

一行一樣東西：「種類 屬性… | 座標 | 來源 可信度 | 備註」，欄位用「|」隔開，後面的欄位可以省略。
座標是「緯度,經度」一組，組和組之間用空白隔開（WGS84）。# 開頭是註解。

    course 揚昇
    name 揚昇高爾夫鄉村俱樂部
    hole 3 par=4
    tee 白 yd=339 | 24.881624,121.154295 | gps high
    pin | 24.884423,121.154207
    green | 24.88447,121.15412 24.88452,121.15428 24.88438,121.15433 24.88433,121.15418
"""
import re

COURSE_KEYS = ("course", "name", "garmin", "region", "source", "nine", "note", "mi-course")
POINT = ("tee", "pin")
LINE = ("route",)
POLY = ("green", "fairway", "sand", "water", "tree", "outline", "ob", "teebox")
TEXT = ("todo", "info")
KINDS = POINT + LINE + POLY + TEXT + ("frame",)
SRCS = ("gps", "garmin", "osm", "aerial_auto", "scorecard", "inferred", "manual")
CONF = ("high", "mid", "low")
DEF_CONF = {"gps": "high", "garmin": "high", "manual": "high", "scorecard": "mid", "osm": "mid", "aerial_auto": "low", "inferred": "low"}


def _tokens(head):
    kind, *rest = head.split()
    attrs, words = {}, []
    for t in rest:
        if "=" in t: k, v = t.split("=", 1); attrs[k] = v
        else: words.append(t)
    return kind, attrs, words


def _coords(s):
    out = []
    for t in s.split():
        a, b = t.split(",")
        out.append([float(a), float(b)])
    return out


def parse(text):
    M = {"course": "", "name": "", "garmin": [], "region": "", "sources": [], "nines": [], "notes": [], "holes": []}
    hole = None
    for ln, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"): continue
        f = [x.strip() for x in line.split("|")]
        kind = f[0].split()[0]
        rest = f[0][len(kind):].strip()
        try:
            if kind == "mi-course": M["version"] = rest
            elif kind in ("course", "name", "region"): M[kind] = rest
            elif kind == "garmin": M["garmin"] += rest.split()
            elif kind == "note" and hole is None: M["notes"].append(rest)
            elif kind == "note": hole["items"].append({"kind": "info", "attrs": {}, "words": [], "note": line[4:].strip()})
            elif kind == "source": M["sources"].append({"id": rest, "text": f[1] if len(f) > 1 else "", "license": f[2] if len(f) > 2 else ""})
            elif kind == "nine":
                _, at, w = _tokens(f[0]); M["nines"].append({"label": w[0] if w else "", **at})
            elif kind == "hole":
                _, at, w = _tokens(f[0])
                hole = {"n": int(w[0]), "par": int(at.pop("par")) if "par" in at else None, "nine": at.pop("nine", ""), "attrs": at, "items": []}
                M["holes"].append(hole)
            elif kind in KINDS:
                if hole is None: raise ValueError("要先有 hole 那一行")
                _, at, w = _tokens(f[0])
                it = {"kind": kind, "attrs": at, "words": w}
                if kind in TEXT: it["note"] = line[len(kind):].strip(); it["words"] = []; it["attrs"] = {}; hole["items"].append(it); continue
                if kind == "frame":
                    it["coords"] = _coords(f[1]); hole["items"].append(it); continue
                it["coords"] = _coords(f[1]) if len(f) > 1 and f[1] else []
                sc = (f[2].split() if len(f) > 2 else []) or ["manual"]
                it["src"] = sc[0]; it["conf"] = sc[1] if len(sc) > 1 else DEF_CONF.get(sc[0], "mid")
                it["note"] = f[3] if len(f) > 3 else ""
                if it["src"] not in SRCS: raise ValueError(f"來源 {it['src']} 不認得（{', '.join(SRCS)}）")
                if it["conf"] not in CONF: raise ValueError(f"可信度 {it['conf']} 不認得（high／mid／low）")
                need = 1 if kind in POINT else 2 if kind in LINE else 3
                if len(it["coords"]) < need: raise ValueError(f"{kind} 至少要 {need} 個點")
                hole["items"].append(it)
            else: raise ValueError(f"不認得的種類 {kind}")
        except Exception as ex:
            raise ValueError(f"第 {ln} 行：{ex}：{raw[:80]}")
    return M


def _c(v, nd): return f"{round(v[0], nd):.{nd}f}".rstrip("0").rstrip(".") + "," + f"{round(v[1], nd):.{nd}f}".rstrip("0").rstrip(".")


def dump(M):
    L = [f"mi-course {M.get('version', '1')}", f"course {M['course']}"]
    if M.get("name"): L.append(f"name {M['name']}")
    if M.get("garmin"): L.append("garmin " + " ".join(M["garmin"]))
    if M.get("region"): L.append(f"region {M['region']}")
    for s in M.get("sources", []): L.append(f"source {s['id']} | {s.get('text', '')} | {s.get('license', '')}".rstrip(" |"))
    for n in M.get("nines", []): L.append("nine " + " ".join([n["label"]] + [f"{k}={v}" for k, v in n.items() if k != "label" and v != ""]))
    for t in M.get("notes", []): L.append(f"note {t}")
    for H in M["holes"]:
        L.append("")
        at = ([f"par={H['par']}"] if H.get("par") else []) + ([f"nine={H['nine']}"] if H.get("nine") else []) + [f"{k}={v}" for k, v in H.get("attrs", {}).items()]
        L.append(" ".join(["hole", str(H["n"])] + at))
        for it in H["items"]:
            head = " ".join([it["kind"]] + it.get("words", []) + [f"{k}={v}" for k, v in it.get("attrs", {}).items()])
            if it["kind"] in TEXT: L.append(f"{head} {it.get('note', '')}".rstrip()); continue
            nd = 7 if it["kind"] in POINT + ("frame",) else 6
            cs = " ".join(_c(p, nd) for p in it["coords"])
            if it["kind"] == "frame": L.append(f"{head} | {cs}"); continue
            s = f"{head} | {cs} | {it.get('src', 'manual')} {it.get('conf', 'mid')}"
            if it.get("note"): s += f" | {it['note']}"
            L.append(s)
    return "\n".join(L) + "\n"


def load(path): return parse(open(path, encoding="utf-8").read())


def items(H, kind): return [it for it in H["items"] if it["kind"] == kind]


def one(H, kind):
    v = items(H, kind); return v[0] if v else None
