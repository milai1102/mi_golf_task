"""檢查考題沒有漏出答案：把拿掉的那幾桿改成亂的（位置移 300 碼、球桿換掉、時間改掉），題目、球桿碼數、發球台、猜的結果要一個字都不變；
再把「留下來的桿」打亂，成績要變得很差（不然就是答案從別的地方漏進來）。"""
import copy, json, math, random
import numpy as np
import data as D, cases as C, fit, fill as F

HS = D.load(); random.seed(3); pick = random.sample([h for h in HS if h["on"] >= 3], 120); n = bad = 0; e0, e1 = [], []
for h in pick:
    past = [x for x in HS if x["rid"] < h["rid"]] or [x for x in HS if x["rid"] != h["rid"]]; cl = fit.clubs_of(past); tm = F.PRM["time"]
    for sc, rm in C.cases(h, cl)[:6]:
        q = C.question(h, rm, tm); h2 = copy.deepcopy(h)
        for i in rm: h2["S"][i] = {"p": (h["S"][i]["p"][0] + 300, h["S"][i]["p"][1] - 200), "c": "60度", "t": 1.0, "l": "B"}
        D.loo_tee([h2 if x is h else copy.copy(x) for x in HS], None, None)                                     # 發球台也重算一次：用的是別場的開球點
        q2 = C.question(h2, rm, tm); n += 1
        bad += json.dumps(q) != json.dumps(q2) or F.fill(q, cl) != F.fill(q2, cl)
        ans, al = C.answer(h, rm); z = F.fill(q, cl); e0.append(np.mean([math.dist(a, b["p"]) for a, b in zip(ans, z["pts"])]))
        o = random.choice([x for x in pick if x["on"] == h["on"] and x is not h] or [h]); ans, _ = C.answer(o, rm)                                      # 拿別的洞的答案來對
        r = lambda X, a: ((a[0] - X["H"]["tee"][0]), (a[1] - X["H"]["tee"][1]))
        e1.append(np.mean([math.dist(r(o, a), r(h, b["p"])) for a, b in zip(ans, z["pts"])]))
print("考題", n, "改了拿掉的桿、結果跟著變的", bad, "｜誤差中位", round(float(np.median(e0))), "｜拿別洞的答案來對", round(float(np.median(e1))))
