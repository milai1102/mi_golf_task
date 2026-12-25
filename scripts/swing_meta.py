"""把錄影頁存出來的影片檔裡寫的資料倒出來：MIsw（每一桿的時間、目標、鏡頭、哪一洞 loc、備註 note，JSON）和 MIlg（存檔當下的除錯紀錄，文字）。
用法：python3 scripts/swing_meta.py 影片.mp4 [更多影片…] [--log 只印紀錄] [--json 只印 MIsw]
兩個都寫在 moov/udta 裡（src/web/swing/clip.js 的 mp4Cut）。沒有就寫「沒有」——從 iPhone 相簿再匯出的檔案有沒有留著 udta 還沒有實機確認。"""
import sys, struct, json
def boxes(b, p, end):
    while p + 8 <= end:
        sz, t = struct.unpack(">I4s", b[p:p + 8]); hd = 8
        if sz == 1: sz = struct.unpack(">Q", b[p + 8:p + 16])[0]; hd = 16
        elif sz == 0: sz = end - p
        if sz < hd: return
        yield t.decode("latin1"), p + hd, p + sz; p += sz
def find(path):
    out = {}
    with open(path, "rb") as f:
        f.seek(0, 2); n = f.tell(); p = 0
        while p + 8 <= n:
            f.seek(p); h = f.read(16); sz, t = struct.unpack(">I4s", h[:8]); hd = 8
            if sz == 1: sz = struct.unpack(">Q", h[8:16])[0]; hd = 16
            elif sz == 0: sz = n - p
            if sz < hd: break
            if t == b"moov":
                f.seek(p); m = f.read(sz)
                for t1, a, e in boxes(m, hd, len(m)):
                    if t1 == "udta":
                        for t2, a2, e2 in boxes(m, a, e):
                            if t2 in ("MIsw", "MIlg"): out[t2] = m[a2:e2].decode("utf-8", "replace")
            p += sz
    return out
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; only = "log" if "--log" in sys.argv else "json" if "--json" in sys.argv else None
    if not a: print(__doc__); sys.exit(1)
    for path in a:
        r = find(path); print("==", path)
        if only != "log":
            mi = json.loads(r["MIsw"]) if "MIsw" in r else None
            if mi and (mi.get("club") or mi.get("cnt")): print("球桿、次數：", mi.get("club"), mi.get("cnt"))
            locs = [x for x in dict.fromkeys([(mi or {}).get("loc")] + [c.get("loc") for c in (mi or {}).get("clips") or []]) if x]
            if locs: print("哪一洞：", "、".join(locs))   # 從桿弟按「錄影」錄的（2026-12-25）
            if mi and mi.get("note"): print("備註：", mi["note"])   # 使用者在回看寫的（2026-12-21）
            print("MIsw:", json.dumps(mi, ensure_ascii=False, indent=1) if mi is not None else "沒有")
        if only != "json":
            print("MIlg（%d 行）:" % (r["MIlg"].count("\n") + 1) if "MIlg" in r else "MIlg: 沒有"); print(r.get("MIlg", ""))
