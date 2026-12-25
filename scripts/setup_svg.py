"""「手機怎麼架」的示意圖 reports/howto/setup.svg（影片頁第一次開相機、使用說明共用；使用者 2026-12-26）。
照透視算出每一樣東西的位置：手機在球的正後方 3 公尺、腰的高度，鏡頭、球、目標一直線。人形用相機畫面那一個（camera.js 的 SILA）。
用法：python3 scripts/setup_svg.py"""
import math, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, H = 780, 640
C = (1.75, 1.95, -2.9); YAW, PIT, F = math.radians(-13.5), math.radians(-13), 760; CX, CY = 462, 304
def P(x, y, z):
    x, y, z = x - C[0], y - C[1], z - C[2]; x, z = x * math.cos(YAW) - z * math.sin(YAW), x * math.sin(YAW) + z * math.cos(YAW); y, z = y * math.cos(PIT) - z * math.sin(PIT), y * math.sin(PIT) + z * math.cos(PIT)
    return CX + F * x / z, CY - F * y / z
f = lambda p: "%.1f,%.1f" % p
sil = [float(v) for v in re.search(r"const SILA = \[([^\]]+)\]", open(os.path.join(R, "src/web/swing/camera.js"), encoding="utf-8").read()).group(1).split(",")]; sil = list(zip(sil[::2], sil[1::2]))
o = []; a = o.append
hz = P(0, C[1], 4000)[1]; far = [P(x, 0, 75) for x in range(-70, 60, 3)]
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="-apple-system,\'PingFang TC\',\'Noto Sans TC\',\'Noto Sans CJK TC\',sans-serif" font-weight="800">')
a('<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bfdcef"/><stop offset="1" stop-color="#eaf4f2"/></linearGradient><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9ccb78"/><stop offset=".35" stop-color="#7db95c"/><stop offset="1" stop-color="#5fa046"/></linearGradient></defs>')
a(f'<rect width="{W}" height="{H}" fill="url(#s)"/><rect y="{hz:.0f}" width="{W}" height="{H-hz:.0f}" fill="url(#g)"/>')
for i, (x, _) in enumerate(p for p in ((k * 34 - 20, 0) for k in range(25))): a(f'<ellipse cx="{x}" cy="{hz+2:.0f}" rx="{26+(i*7)%13}" ry="{13+(i*5)%9}" fill="{("#4f8a43","#5c9a4b","#467d3d")[i%3]}"/>')
a(f'<rect y="{hz+3:.0f}" width="{W}" height="26" fill="#9ccb78"/>')
# 球道、發球墊
a('<path d="M' + " L".join(f(P(*q)) for q in ((-5, 0, 9), (6, 0, 9), (9, 0, 70), (-9, 0, 70))) + 'Z" fill="#a9d786" opacity=".7"/>')
a('<path d="M' + " L".join(f(P(*q)) for q in ((-1.75, 0, 2.1), (.75, 0, 2.1), (.75, 0, 3.9), (-1.75, 0, 3.9))) + 'Z" fill="#4c8f3b" opacity=".55"/>')
# 旗子
b, t = P(0, 0, 42), P(0, 3.6, 42); a(f'<line x1="{b[0]:.1f}" y1="{b[1]:.1f}" x2="{t[0]:.1f}" y2="{t[1]:.1f}" stroke="#fff" stroke-width="4"/><path d="M{t[0]:.1f} {t[1]:.1f}l34 11-34 11z" fill="#e5383b"/>')
# 直線：手機 → 球 → 目標
q0, q1 = P(0, 0, .1), P(0, 0, 41); 
for c, w in (("#1b3a12", 9), ("#ffe24a", 5)): a(f'<line x1="{q0[0]:.1f}" y1="{q0[1]:.1f}" x2="{q1[0]:.1f}" y2="{q1[1]:.1f}" stroke="{c}" stroke-width="{w}" stroke-dasharray="16 11" stroke-linecap="round" opacity="{.45 if w==9 else 1}"/>')
# 人：SILA，單位身高，原點在兩腳中間；球在右邊 0.52 個身高
ft, hd = P(-.52 * 1.72, 0, 3), P(-.52 * 1.72, 1.72, 3); u = (ft[1] - hd[1]); pts = [(ft[0] + x * u, ft[1] + y * u) for x, y in sil]
a(f'<ellipse cx="{ft[0]:.0f}" cy="{ft[1]+2:.0f}" rx="{u*.2:.0f}" ry="{u*.035:.0f}" fill="#1b3a12" opacity=".35"/>')
n = len(pts); d = "M%.1f %.1f" % ((pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2) + "".join("Q%.1f %.1f %.1f %.1f" % (*pts[i], (pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2) for i in range(n)) + "Z"
ball = P(0, .03, 3); hand = (ft[0] + .163 * u, ft[1] - .567 * u); a(f'<line x1="{hand[0]:.1f}" y1="{hand[1]:.1f}" x2="{ball[0]-5:.1f}" y2="{ball[1]:.1f}" stroke="#26302a" stroke-width="4" stroke-linecap="round"/><path d="{d}" fill="#26302a"/>')
a(f'<circle cx="{ball[0]:.1f}" cy="{ball[1]:.1f}" r="15" fill="none" stroke="#fff" stroke-width="3"/><circle cx="{ball[0]:.1f}" cy="{ball[1]:.1f}" r="6.5" fill="#fff" stroke="#26302a" stroke-width="1.5"/>')
# 腳架和手機（背面朝我們的是螢幕）
top, base = P(0, 1.0, 0), P(0, 0, 0); k = (base[1] - top[1])
a(f'<ellipse cx="{base[0]:.0f}" cy="{base[1]+4:.0f}" rx="92" ry="17" fill="#1b3a12" opacity=".3"/>')
hub = P(0, .72, 0)
for q in ((-.34, 0, -.16), (.36, 0, -.12), (-.02, 0, .5)): e = P(*q); a(f'<line x1="{hub[0]:.1f}" y1="{hub[1]:.1f}" x2="{e[0]:.1f}" y2="{e[1]:.1f}" stroke="#1d2420" stroke-width="9" stroke-linecap="round"/>')
a(f'<line x1="{hub[0]:.1f}" y1="{hub[1]:.1f}" x2="{top[0]:.1f}" y2="{top[1]:.1f}" stroke="#1d2420" stroke-width="11" stroke-linecap="round"/>')
pw, ph = 66, 128; x, y = top[0] - pw / 2, top[1] - ph * .62
a(f'<rect x="{x:.1f}" y="{y:.1f}" width="{pw}" height="{ph}" rx="12" fill="#1d2420"/><rect x="{x+5:.1f}" y="{y+5:.1f}" width="{pw-10}" height="{ph-10}" rx="8" fill="#dff0d6"/><rect x="{x+5:.1f}" y="{y+ph*.5:.1f}" width="{pw-10}" height="{ph*.5-5:.1f}" rx="6" fill="#7db95c"/>')
uu = 48; fx, fy = x + pw * .32, y + ph * .84; a('<path d="M' + " L".join("%.1f %.1f" % (fx + p[0] * uu, fy + p[1] * uu) for p in sil) + f'Z" fill="#26302a"/><circle cx="{fx+.52*uu:.1f}" cy="{fy:.1f}" r="3" fill="#fff"/>')
# 標註：深底白字
def tag(cx, cy, t, s=30, an="middle"):
    w = sum(s if ord(c) > 255 else s * .6 for c in t) + 30; x = cx - w / 2 if an == "middle" else cx
    a(f'<rect x="{x:.0f}" y="{cy-s*.78:.0f}" width="{w:.0f}" height="{s*1.56:.0f}" rx="12" fill="#142810" opacity=".9"/><text x="{x+w/2:.0f}" y="{cy+s*.36:.0f}" font-size="{s}" fill="#fff" text-anchor="middle">{t}</text>')
m0, m1 = P(.62, 0, .15), P(.62, 0, 2.95); a(f'<g stroke="#fff" stroke-width="4" stroke-linecap="round"><line x1="{m0[0]:.0f}" y1="{m0[1]:.0f}" x2="{m1[0]:.0f}" y2="{m1[1]:.0f}"/>' + "".join(f'<line x1="{p[0]-13:.0f}" y1="{p[1]:.0f}" x2="{p[0]+13:.0f}" y2="{p[1]:.0f}"/>' for p in (m0, m1)) + '</g>')
mm = P(.62, 0, 1.2); tag(mm[0] + 16, mm[1], "3 公尺", 32, "l")
hx = base[0] - 128; a(f'<g stroke="#fff" stroke-width="4" stroke-linecap="round"><line x1="{hx:.0f}" y1="{base[1]:.0f}" x2="{hx:.0f}" y2="{top[1]:.0f}"/><line x1="{hx-13:.0f}" y1="{base[1]:.0f}" x2="{hx+13:.0f}" y2="{base[1]:.0f}"/><line x1="{hx-13:.0f}" y1="{top[1]:.0f}" x2="{hx+13:.0f}" y2="{top[1]:.0f}"/></g>'); tag(hx, top[1] - 36, "腰的高度", 28)
tag(t[0], t[1] - 34, "目標", 28)
a('</svg>'); open(os.path.join(R, "reports/howto/setup.svg"), "w", encoding="utf-8").write("\n".join(o) + "\n"); print({k: tuple(round(v) for v in P(*q)) for k, q in dict(phone=(0, 1, 0), base=(0, 0, 0), ball=(0, 0, 3), flag=(0, 0, 42)).items()}, "地平線", round(hz))
