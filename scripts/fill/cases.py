"""出考題：把「每一桿都有記」的洞拿掉幾桿，變成忘了記的樣子。答案（拿掉的位置）和題目分開放。

情境（每一種各自算成績）
  a 開球沒記　b 中間一桿沒記　c 打壞之後那附近沒記（c1 打壞的那一桿本身、c2 打壞之後的下一桿）　d 連續兩桿沒記　e 開球＋另外一桿　f 上果嶺前的最後一桿
  g 混合：照 MIX 的比重加權（開球最多）　z 一桿都沒記、只輸入成績（不算在混合裡）
除了 z，至少要留下一桿記到的。題目裡看得到：剩下的桿（位置、球桿、時間）、幾 ON、推桿、第一推步數、推桿開始的位置和時間、標準桿、球場檔、別場的球桿碼數。
看不到：拿掉的桿的任何東西、原本是第幾桿（重新編號）、上一桿的落點或距離（那就是拿掉那一桿的位置）、記到的球位（手機上忘了開球時，第一筆會被標成發球台）。
"""
import data as D

MIX = {"a": .45, "c1": .05, "c2": .15, "b": .10, "f": .10, "e": .10, "d": .05}
NAMES = {"a": "開球沒記", "b": "中間一桿沒記", "c": "打壞那附近沒記", "d": "連續兩桿沒記", "e": "開球＋另一桿", "f": "上果嶺前最後一桿", "g": "混合（開球最多）", "z": "一桿都沒記"}


def mishits(h, cl):
    """打壞：不到平常碼數的 70%，也不到離旗桿的 70%（切球桿不算）。"""
    S = h["S"]; out = []
    for i in range(len(S) - 1):
        d = D.dist(S[i]["p"], S[i + 1]["p"]); c = S[i]["c"]
        if c in cl and c not in D.CHIP and d < 0.7 * cl[c] and d < 0.7 * D.dist(S[i]["p"], h["H"]["pin"]): out.append(i)
    return out


def cases(h, cl):
    """一洞的全部考題：[(情境, 拿掉的第幾桿…)]。"""
    n = h["on"]; out = []
    if h["tee_ok"] and n >= 2: out.append(("a", (0,)))
    out += [("b", (i,)) for i in range(1, n - 1)]
    for i in mishits(h, cl):
        if i: out.append(("c1", (i,)))
        out.append(("c2", (i + 1,)))
    out += [("d", (i, i + 1)) for i in range(1, n - 1)]
    if h["tee_ok"]: out += [("e", (0, i)) for i in range(1, n)] if n >= 3 else []
    if n >= 2: out.append(("f", (n - 1,)))
    if n >= 2 and h["tee_ok"]: out.append(("z", tuple(range(n))))
    return out


def question(h, rm, time=None):
    """題目：只放程式看得到的東西。"""
    return {"tee": h["tee"], "pin": h["H"]["pin"], "path": h["H"]["path"], "geo": h["H"]["geo"], "par": h["par"], "on": h["on"], "pen": 0, "putts": h["putts"], "steps": h["steps"], "pp": h["pp"], "ppt": h["ppt"], "time": time,
            "shots": [{"p": s["p"], "c": s["c"], "t": s["t"]} for i, s in enumerate(h["S"]) if i not in rm]}


def answer(h, rm):
    """答案：拿掉的位置、正確的分法（第 0 段＝第一筆之前）。"""
    al = [0] * (len(h["S"]) - len(rm) + 1); g = 0
    for i in range(len(h["S"])):
        if i in rm: al[g] += 1
        else: g += 1
    return [h["S"][i]["p"] for i in rm], tuple(al)
