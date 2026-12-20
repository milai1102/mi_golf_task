# 每一場都打得開（使用者 2026-12-20：點霧峰也打不開）。把作者資料每一場（用「用作者的資料當範例」）、
# 有 ~/golf_private/mi_golf_history_*.json 時也把它每一場（放進 mi-hist，當成使用者自己手機的資料）用 #open=日期|球場 打開，檢查：
#   沒有「對不上」的訊息、洞數對、每洞的桿數和成績頁一樣多、有 GPS 的場次不是每一桿都在原地、沒有 JS 錯誤。
# 私人備份只在檔案存在時跑；輸出只印日期和球場簡稱，不印內容。
# 用法：REO_URL=http://localhost:埠/reports/ python3 tests/allopen.py [dark|light] [寬度]
import asyncio, glob, json, os, sys, urllib.parse
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
BASE = os.environ.get("REO_URL", "http://localhost:8765/reports/")
O = "/tmp/golf_tests/allopen/"; os.makedirs(O, exist_ok=True)
PRIV = sorted(glob.glob(os.path.expanduser('~/golf_private/mi_golf_history_*.json')))
GET = """()=>{const av=JSON.parse(localStorage.getItem('mi-caddie-avview')||'null');const post=JSON.parse(localStorage.getItem('mi-caddie-post')||'{}');
 const live=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');const days=JSON.parse(localStorage.getItem('mi-caddie-days')||'{}');
 return {msg:REOPEN.last&&REOPEN.last.msg,ok:REOPEN.last&&REOPEN.last.ok,av:av&&av.holes,post:post,days:days}}"""
async def new_ctx(b):
    ctx = await b.new_context(viewport={"width": W, "height": 800}, color_scheme=SCH, timezone_id="Asia/Taipei")
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
    return ctx, pg, errs
def hole_n(x): return len({(h[2], h[1]) for h in x['h']})
GAP = {('大崗山', 15), ('Long Bien', 9)}   # 球場資料本身缺這一洞（大崗山「左」只有 14 洞、Long Bien C 只有 8 洞），指定洞退回第 1 洞
async def run(b, label, rounds, setup):
    ctx, pg, errs = await new_ctx(b); notes = []
    await pg.goto(BASE + "index.html"); await pg.evaluate("()=>{localStorage.clear();localStorage.__cad_noask=1}")
    await setup(pg); bad = []
    for i, x in enumerate(rounds):
        d, sh = x['key'].split('|'); n_ = hole_n(x); gh = ((x.get('x') or {}).get('gps') or {}).get('holes') or []; gps = bool(gh); rowk = {h[0]: (h[2], h[1]) for h in x['h']}
        last = {}
        for g in gh: last[rowk.get(g['n'], g['n'])] = len(g['shots'])
        ns = sum(last.values())
        await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html#open=" + urllib.parse.quote(f"{d}|{sh}", safe=""))
        try: await pg.wait_for_function("([d,s])=>window.REOPEN&&REOPEN.last&&REOPEN.last.date===d&&REOPEN.last.short===s", arg=[d, sh], timeout=15000)
        except Exception: pass
        await pg.wait_for_timeout(600)
        q = await pg.evaluate(GET)
        hs = q['av'] or ((q['post'].get(d) or {}).get('holes')) or ((q['days'].get(d) or {}).get('holes')) or {}
        shots = [s for h in hs.values() for s in h.get('s', [])]; pos = {tuple(s['p']) for s in shots if s.get('p')}
        why = []
        if q['msg']: why.append('訊息:' + q['msg'][:30])
        if len(hs) != n_: why.append(f'洞數 {len(hs)}/{n_}')
        if len(shots) < ns: why.append(f'桿數 {len(shots)}/{ns}')
        if gps and shots and len(pos) <= 2: why.append(f'位置都在原地 {len(pos)}')
        lastrow = x['h'][-1]; hn = lastrow[1]
        await pg.goto("about:blank"); await pg.goto(BASE + "caddie.html#open=" + urllib.parse.quote(f"{d}|{sh}|{lastrow[2]}|{hn}", safe=""))
        try: await pg.wait_for_selector('.cad-hole', timeout=15000)
        except Exception: pass
        await pg.wait_for_timeout(1500)
        ht = (await pg.evaluate("()=>(document.querySelector('.cad-hole')||{textContent:''}).textContent.replace(/\\s+/g,'')"))
        want = hn - 9 if ('/' in lastrow[2] and hn > 9) else hn
        if not ht.startswith(f"第{want}洞"):
            if (sh, hn) in GAP: notes.append((d, sh, f"球場資料沒有第 {hn} 洞（資料缺洞，不算失敗）"))
            else: why.append(f"指定洞 {want} 卻停在 {ht[:6]}")
        if why: bad.append((d, sh, why))
        if i % 10 == 0: print(f"  {label} {i+1}/{len(rounds)}", flush=True)
    print(f"{label}：{len(rounds)} 場，失敗 {len(bad)}")
    for n_ in notes: print("NOTE", *n_)
    for b_ in bad: print("BAD ", *b_)
    if errs: print("BAD JS 錯誤", errs[:3])
    await ctx.close(); return not bad and not errs
async def main():
    res = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        AVJ = json.load(open(R0 + 'reports/author_data.json', encoding='utf-8'))
        async def av_setup(pg):
            await pg.reload(); await pg.wait_for_timeout(500)
            await pg.locator(".lfirst .lfc button.go").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1500)
        res.append(await run(b, "作者資料範例", AVJ['rounds'], av_setup))
        if PRIV:
            H = open(PRIV[-1], encoding='utf-8').read(); P = json.loads(H)
            async def priv_setup(pg):
                await pg.evaluate("(h)=>localStorage.setItem('mi-hist',JSON.stringify(LOCAL.fromFile(JSON.parse(h))))", H); await pg.reload(); await pg.wait_for_timeout(500)
            res.append(await run(b, "私人備份", P['rounds'], priv_setup))
        await b.close()
    print("全部通過" if all(res) else "有失敗"); sys.exit(0 if all(res) else 1)
asyncio.run(main())
