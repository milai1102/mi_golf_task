# 檢查球場簡圖每一洞「圖有沒有對齊」：旗桿在果嶺裡（或 15 碼內）、發球台→旗桿的路線在球洞範圍（島）裡、果嶺在範圍裡。
# 起因（2026-12-19）：揚昇 11、16 洞在使用者的 iPhone 上島畫小了、跑到路線外面——那次是畫圖的 bug（terrain3.js 的縮圖比例），
# 不是資料；這支檢查確保資料本身沒問題，之後改格式、補資料都先跑。
# 用法：python3 scripts/course_model/check_align.py [球場簡稱,…]   （先跑 build_report.py；照網頁同一套轉法 node scripts/course_model/caddie_dump.js）
# 打過的球場（data/rounds 有場次檔）一定要零問題，有問題 exit 1。
import json, os, subprocess, sys, csv, glob
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
X = json.loads(subprocess.run(['node', os.path.join(R, 'scripts/course_model/caddie_dump.js'), os.path.join(R, 'reports/caddie.html')], capture_output=True, text=True, check=True).stdout)
names = {r['name_zh']: r['short'] for r in csv.DictReader(open(os.path.join(R, 'data/raw/course_names.csv'), encoding='utf-8'))}
played = set()
for f in glob.glob(os.path.join(R, 'data/rounds/*.csv')):
    z = os.path.basename(f)[11:-4]
    z = z.replace('_', ' ')
    if z in names: played.add(names[z])
    for k in X['data']:
        if z[:len(k['short'])] == k['short'] or (k.get('name') and z[:4] == k['name'][:4]): played.add(k['short'])
only = sys.argv[1].split(',') if len(sys.argv) > 1 else None
def inpoly(pt, pl):
    ins = False; j = len(pl) - 1
    for i in range(len(pl)):
        x1, y1 = pl[i]; x2, y2 = pl[j]
        if (y1 > pt[1]) != (y2 > pt[1]) and pt[0] < (x2 - x1) * (pt[1] - y1) / (y2 - y1) + x1: ins = not ins
        j = i
    return ins
def dseg(p, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; t = 0 if not (dx or dy) else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return ((p[0] - ax - t * dx) ** 2 + (p[1] - ay - t * dy) ** 2) ** .5
def dpoly(p, pl): return 0 if inpoly(p, pl) else min(dseg(p, pl[i - 1], pl[i]) for i in range(len(pl)))
def polys(g):
    o = g or []
    return [p for p in o if p and not isinstance(p[0][0], list)] if o and not isinstance(o[0][0][0], list) else [q for p in o for q in p]
bad = []; n = 0; skipped = 0
for C in X['data']:
    if only and C['short'] not in only: continue
    for L in C['layouts']:
        for H in L['holes']:
            if H.get('nopos') or H.get('sch') or H.get('unk') or not H.get('pin'): skipped += 1; continue
            g = X['geo'].get(L['cid'], {}).get(str(H['h']), {}); k = H.get('k') or 1; n += 1; why = []
            out = polys(g.get('outline')); grn = polys(g.get('green')); pin = H['pin'][:2]; path = H['path']
            if grn:   # geo 裡的 green 含鄰洞的果嶺：只看離旗桿最近的那一塊
                grn.sort(key=lambda p: dpoly(pin, p)); d = dpoly(pin, grn[0]) * k; grn = grn[:1]
                if d > 15: why.append(f'旗桿離果嶺 {d:.0f} 碼')
            if out:
                for nm, pt in [('發球台', H['tee']), ('旗桿', pin)] + [(f'路線點{i}', q) for i, q in enumerate(path[1:-1], 1)]:
                    d = min(dpoly(pt, p) for p in out) * k
                    if d > (15 if nm == '發球台' else 0) and not any(inpoly(pt, p) for p in out): why.append(f'{nm}在範圍外 {d:.0f} 碼')
                for p in grn:
                    c = [sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)]
                    if not any(inpoly(c, o) for o in out): why.append('果嶺在範圍外'); break
            if why: bad.append((C['short'], L['label'] if 'label' in L else L['cid'], H['h'], '；'.join(why)))
print(f'檢查 {n} 洞（略過沒有位置／示意洞 {skipped} 洞），不合格 {len(bad)} 洞')
for c, l, h, w in bad: print(('【打過】' if c in played else '        ') + f'{c} {l} 第{h}洞：{w}')
sys.exit(1 if any(c in played for c, *_ in bad) else 0)
