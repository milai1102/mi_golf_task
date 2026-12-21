"""範例影片的第一步（docs/2026-12/2026-12-21_範例影片.md）：把幾段網頁錄的原始錄影各取一桿，接成一段，交給 export.py 用網站自己的「全部 N 桿」存。
python3 composite.py 輸出_z70.mp4 原檔@擊球秒@前@後 ...
重新壓縮成 1080x1920・30 格（CRF 14），再寫 MIsw：仰角照每一段原檔錄影時記的（tilt.ser 換到新檔的時間），每一桿的地平線用它自己那一段的"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
from swing_meta import find
out, specs = sys.argv[1], [s.split("@") for s in sys.argv[2:]]
args, fl, t, ser, segs, extra = ["ffmpeg", "-y", "-v", "error"], [], 0.0, [], [], []
hasA = lambda p: b"audio" in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", p], capture_output=True).stdout
for i, (src, hit, pre, post) in enumerate(specs):
    hit, pre, post = float(hit), float(pre), float(post)
    m = find(src).get("MIsw"); tl = (json.loads(m).get("tilt") if m else None) or {}
    args += ["-ss", "%.3f" % (hit - pre), "-t", "%.3f" % (pre + post), "-i", src]
    if hasA(src): fl.append("[%d:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[v%d];[%d:a]aresample=48000[a%d]" % (i, i, i, i))
    else: extra.append((i, pre + post)); fl.append("[%d:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[v%d]" % (i, i))
    segs.append(dict(src=os.path.basename(src), srcHit=hit, at=round(t, 3), hit=round(t + pre, 3), d=pre + post))
    if tl.get("ser"):
        ser += [[round(t + q[0] - (hit - pre), 2), q[1], q[2]] for q in tl["ser"] if hit - pre <= q[0] <= hit + post]
    elif tl.get("pitch") is not None:
        k = 0.0
        while k <= pre + post: ser.append([round(t + k, 2), tl["pitch"], tl.get("roll", 0)]); k += 0.25
    t += pre + post
n = len(specs)
for j, (i, d) in enumerate(extra): args += ["-f", "lavfi", "-t", "%.3f" % d, "-i", "anullsrc=r=48000:cl=stereo"]; fl.append("[%d:a]anull[a%d]" % (n + j, i))
fc = ";".join(fl) + ";" + "".join("[v%d][a%d]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a]" % n
args += ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-c:a", "aac", "-b:a", "192k", out]
subprocess.run(args, check=True)
info = {"v": 1, "app": "mi_golf_task", "zoom": 0.7, "demo": segs}
if ser: info["tilt"] = {"pitch": None, "roll": None, "n": len(ser), "ser": ser}  # 整段不給仰角：沒有記仰角的那一段就照沒有仰角算（天空、草地）
subprocess.run(["python3", os.path.join(HERE, "misw.py"), out, json.dumps(info)], check=True)
print(json.dumps(segs, ensure_ascii=False))
