"""範例影片的第一步（docs/2026-12/2026-12-21_範例影片.md）。python3 composite.py 輸出.mp4 tag:hit:pitch:roll:pre:post ...  把幾段原始錄影的那幾秒接成一段（重新壓縮成 1080x1920 30fps），再寫 MIsw（每一段的仰角 ser）"""
import json, subprocess, sys
out, specs = sys.argv[1], [s.split(":") for s in sys.argv[2:]]
import os
HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.environ.get("DEMO_IN", os.path.join(HERE, "../../data/swing/inbox/swing_20261221_%s_原始_z70.mp4"))
args, fl, t, ser, segs = ["ffmpeg", "-y", "-v", "error"], [], 0.0, [], []
for i, (tag, hit, p, r, pre, post) in enumerate(specs):
    hit, p, r, pre, post = float(hit), float(p), float(r), float(pre), float(post)
    args += ["-ss", "%.3f" % (hit - pre), "-t", "%.3f" % (pre + post), "-i", IN % tag]
    fl.append("[%d:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[v%d];[%d:a]aresample=48000[a%d]" % (i, i, i, i))
    segs.append(dict(tag=tag, at=round(t, 3), hit=round(t + pre, 3), d=pre + post))
    k = 0.0
    while k <= pre + post: ser.append([round(t + k, 2), p, r]); k += 0.25
    t += pre + post
n = len(specs)
fc = ";".join(fl) + ";" + "".join("[v%d][a%d]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a]" % n
args += ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-c:a", "aac", "-b:a", "192k", out]
subprocess.run(args, check=True)
info = {"v": 1, "app": "mi_golf_task", "zoom": 0.7, "demo": segs, "tilt": {"pitch": ser[0][1], "roll": ser[0][2], "n": len(ser), "ser": ser}}
subprocess.run(["python3", os.path.join(HERE, "misw.py"), out, json.dumps(info)], check=True)
print(json.dumps(segs))
