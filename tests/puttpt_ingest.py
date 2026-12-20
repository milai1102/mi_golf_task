# 開始推桿（pp）：手機的格式 → data/raw/caddie（src/ingest_caddie.one）→ 場次檔 → merge_shots：上果嶺那一桿的距離用推桿起點，不再當成到旗桿
import json, os, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["MI_CADDIE_OUT"] = tempfile.mkdtemp(); sys.path.insert(0, os.path.join(R, "src"))
import ingest_caddie as IC
C = IC.caddie_courses()["楊梅"]; L = C["layouts"][0]; H = L["holes"][0]; ll = H["ll"]
f = lambda x, y: list(IC.px_to_ll(ll, x, y)) + [5, 1]
v = {"on": 2, "putts": 2, "steps": 5, "s": [{"c": "一號木桿", "t": 1000, "p": H["tee"], "f": f(*H["tee"]), "l": "T"}, {"c": "A杆", "t": 2000, "p": H["pin"], "f": f(H["pin"][0], H["pin"][1] + 60)}],
     "pp": {"p": [H["pin"][0], H["pin"][1] + 10], "f": f(H["pin"][0], H["pin"][1] + 10), "t": 3000}}
dst = IC.one({}, {"day": "2026-01-03", "holes": {f"楊梅|0|{H['h']}": v}})
o = json.load(open(dst)); hh = list(o["holes"].values())[0]
ok = hh.get("pp") and hh["pp"]["pos"] == "gps" and len(hh["shots"]) == 2
print(("OK  " if ok else "BAD ") + "pp 轉進 data/raw/caddie、不算一桿", hh.get("pp"))
v2 = dict(v); v2.pop("pp"); dst = IC.one({}, {"day": "2026-01-04", "holes": {f"楊梅|0|{H['h']}": v2}})
print(("OK  " if "pp" not in list(json.load(open(dst))["holes"].values())[0] else "BAD ") + "沒有 pp 的舊紀錄照舊")
sys.exit(0 if ok else 1)
