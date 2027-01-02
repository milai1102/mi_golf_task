# 今天的記錄／規劃與補記過去的日子：切換、儲存、補記的位置估計、記錄不估計、匯出；過去的比賽只能看、按「修改」才能改；規劃時走到球場不會自己切成上場（2026-12-23 四顆大鍵）
# 用法：modes.py [dark|light] [寬度]
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
H1 = sec['data'][CI]['layouts'][0]['holes'][0]
def ll(p):
    lat0, lon0, a, b, c, d, e, f = H1['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
TEE = ll(H1['tee']); MID = ll([(H1['tee'][0] + H1['pin'][0]) / 2, (H1['tee'][1] + H1['pin'][1]) / 2])
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/modes_{SCH}{W}_"
ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
async def to_day(pg, d, kind="past"):
    """過去的日子：成績「＋ 補記一場」走 #open（tests/flow.py 驗）；這裡的測試在「看作者的資料」下跑，#open 會改用預覽，所以直接寫 reopen.js 打開補記／正式那一天會寫的模式（kind：add＝補登、past＝過去的比賽）"""
    await pg.evaluate("([d,kind])=>{const o=JSON.parse(localStorage.getItem('mi-caddie-days')||'{}');const t=new Date().toLocaleDateString('sv');localStorage.setItem('mi-caddie-mode',JSON.stringify({day:t,mode:o[d]&&o[d].holes&&Object.keys(o[d].holes).length?'live':'post',d:d,man:true,onc:false,k:kind}));localStorage.setItem('mi-caddie-last',JSON.stringify({day:t,at:'map',t:Date.now(),v:String(REPORT.ver||'')}));setTimeout(()=>location.reload(),0)}", [d, kind]); await pg.wait_for_timeout(2000)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": 25.03, "longitude": 121.56, "accuracy": 8})
        await __import__("cadlib").author(ctx)   # 公開網站沒有作者的紀錄（PR #360）
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/caddie.html"); await pg.wait_for_timeout(800)
        day = await pg.evaluate("()=>new Date().toLocaleDateString('sv')")
        y1 = await pg.evaluate("()=>{const d=new Date();d.setDate(d.getDate()-1);return d.toLocaleDateString('sv')}")
        y2 = await pg.evaluate("()=>{const d=new Date();d.setDate(d.getDate()-2);return d.toLocaleDateString('sv')}")
        # 以前模擬的紀錄（昨天）＋昨天的正式紀錄
        await pg.evaluate("""([ci,day,y1,tee])=>{localStorage.clear();localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,day]));localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.__cad_planadd='1';
          localStorage.setItem('mi-caddie-sim',JSON.stringify({day:y1,holes:{'楊梅|0|2':{s:[{p:tee,c:'H',t:1,l:'T'}],pen:0,putts:2,on:3}}}));
          localStorage.setItem('mi-caddie-days',JSON.stringify({[y1]:{day:y1,holes:{'楊梅|0|1':{s:[{p:tee,c:'一號木桿',t:1,l:'T'}],pen:0,putts:2,on:3}}}}))}""", [CI, day, y1, H1['tee']])
        await pg.reload(); await pg.wait_for_timeout(2500)
        st = await pg.evaluate("()=>({mode:(b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode')), post:JSON.parse(localStorage.getItem('mi-caddie-post')||'{}'), sim:localStorage.getItem('mi-caddie-sim'), msg:document.querySelector('.cad-msg').textContent, cls:document.querySelector('.cad-here').className, host:document.querySelector('.cad-sim,.cad-view')?document.querySelector('.cad-view')?'view':'sim':''})")
        check("舊模擬資料搬到補登（標 sim）", st['post'].get(y1, {}).get('from') == 'sim' and st['sim'] is None)
        check("離開球場、今天沒紀錄 → 自動規劃，不跳訊息", st['mode'].startswith('規劃') and st['msg'] == '', st)
        await pg.screenshot(path=O + "1view.png")
        async def add(c):
            await pg.click(".cad-add"); await pg.wait_for_timeout(150); await pg.locator(f'.cad-sheet .clubs3 button[data-c="{c}"]').first.click(); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(400)
        # 預覽：可以記（練習用），存在預覽自己的地方，不進正式、不匯出
        await add("1W"); await add("H")
        st = await pg.evaluate("()=>({v:JSON.parse(localStorage.getItem('mi-caddie-view')||'{}'), live:localStorage.getItem('mi-caddie-shots'), post:JSON.parse(localStorage.getItem('mi-caddie-post')||'{}')})")
        vs = (st['v'].get('holes') or {}).get('楊梅|0|1', {}).get('s', [])
        check("預覽可以新增一桿（存在預覽、估位置）", len(vs) == 2 and all(z.get('est') for z in vs) and vs[0]['p'] != vs[1]['p'], vs)
        check("預覽的桿不進正式／補登", not st['live'] and day not in st['post'], st['post'].keys())
        await pg.screenshot(path=O + "1view.png")
        m = await pg.locator(".cad-map").bounding_box()
        await pg.mouse.click(m["x"] + m["width"] * 0.3, m["y"] + m["height"] * 0.35); await pg.wait_for_timeout(500)
        check("預覽點空白會問補一桿", '補一桿' in await pg.inner_text('.cad-map'))
        await pg.screenshot(path=O + "1ask.png")
        await pg.locator(".cad-msg .askb:not(.ok)").click(); await pg.wait_for_timeout(300)
        check("規劃沒有計分卡（使用者 2026-12-22）", not await pg.locator(".cad-card").is_visible())
        await pg.reload(); await pg.wait_for_timeout(1500)
        n = await pg.evaluate("()=>Object.keys(JSON.parse(localStorage.getItem('mi-caddie-view')||'{}').holes||{}).length")
        check("預覽紀錄重新整理後還在", n == 1, n)
        exp = await pg.evaluate("()=>{return (b=>{const e=document.querySelector('.cad-here'),d=b.dataset.m!=='view'?document.querySelector('.cad-course .dt').dataset.d:e.hidden?'':[...e.querySelector('span').childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join('');return b.dataset.m==='live'?'上場記錄':(b.querySelector('.nm').textContent+' '+d).trim()})(document.querySelector('.cad-mode'))}")
        # 模式選單
        await __import__("cadlib").open_course(pg); await pg.screenshot(path=O + "2sheet.png")
        txt = await pg.inner_text(".cad-sheet")
        check("換球場：直接開選球場，沒有球桿距離、日期、預覽／正式／補登", "選球場" in txt and "球桿距離" not in txt and not any(k in txt for k in ["日期", "預覽", "正式", "補登"]), txt.replace("\n", " ")[:200])
        await pg.click(".cad-sheet .bksq"); await pg.wait_for_timeout(200); await __import__("cadlib").sheet_cxl(pg); await to_day(pg, y2, "add")
        md = await __import__("cadlib").mode(pg); check("補登（兩天前）：「補登」、球場名後面「M/D」、直接能記", md.startswith("補登 ") and "/" in md and "第 1 桿" in await pg.inner_text(".cad-add"), md)
        await pg.screenshot(path=O + "3post.png")
        # 補登：第一桿在發球台、第二桿沿路線估
        await add("1W"); await add("H")
        await pg.wait_for_timeout(200); await pg.screenshot(path=O + "4est.png")
        s = await pg.evaluate("day=>JSON.parse(localStorage.getItem('mi-caddie-post'))[day].holes['楊梅|0|1'].s", y2)
        d12 = ((s[1]['p'][0] - s[0]['p'][0]) ** 2 + (s[1]['p'][1] - s[0]['p'][1]) ** 2) ** .5 if len(s) > 1 else 0
        check("補記第一桿在發球台（估）", len(s) == 2 and s[0]['p'] == [round(v) for v in H1['tee']] and s[0].get('est') and s[0].get('l') == 'T', s)
        check("補記第二桿不疊在發球台、標估", len(s) == 2 and d12 > 50 and s[1].get('est'), d12)
        check("補記不存 GPS", all('f' not in z and 'g' not in z for z in s))
        tag = await pg.evaluate("()=>[...document.querySelectorAll('.cad-tag')].map(e=>e.textContent).join('/')")
        check("小字寫（估）", '估' in tag, tag)
        # 長按一個位置再加一桿 → 放在長按的位置、不標估
        await pg.mouse.move(m["x"] + m["width"] * 0.5, m["y"] + m["height"] * 0.3); await pg.mouse.down(); await pg.wait_for_timeout(650); await pg.mouse.up(); await pg.wait_for_timeout(300)
        await add("A")
        s = await pg.evaluate("day=>JSON.parse(localStorage.getItem('mi-caddie-post'))[day].holes['楊梅|0|1'].s", y2)
        check("長按後加的桿放在長按位置、不估", len(s) == 3 and not s[2].get('est'), s[2] if len(s) > 2 else s)
        # 過去的正式
        await to_day(pg, y1)
        md = await __import__("cadlib").mode(pg); cls = await pg.get_attribute(".cad-here", "data-m")
        check("過去的一天（有正式紀錄）：「過去」、球場名後面「M/D」", md.startswith("過去 ") and "/" in md and "past" in cls, (md, cls))
        check("過去的比賽只能看：右上角是「修改」、沒有記錄成績、沒有刪除", "修改" in await pg.inner_text(".cad-add") and not await pg.locator(".cad-finb").is_visible() and not await pg.locator(".cad-here").is_visible())
        await pg.screenshot(path=O + "5past.png")
        await pg.click(".cad-card"); await pg.wait_for_timeout(300); hd = await pg.inner_text(".cad-sheet"); await pg.screenshot(path=O + "6round.png")
        check("過去那天的成績表", "1 洞" in hd and "照打的順序" in hd, hd.replace("\n", " ")[:120]); await pg.click(".cad-sheet .hd .x")
        # 匯出
        await pg.evaluate("()=>navigator.clipboard&&0")
        pk = await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-post'));return Object.keys(o)}")
        check("補記存成日期", y2 in pk and y1 in pk, pk)
        # 規劃時走到球場：不自己切成上場（2026-12-23）；左上角 → 上場記錄才是
        G = __import__("cadlib"); await G.go_mode(pg, "view"); await ctx.set_geolocation({"latitude": TEE[0], "longitude": TEE[1], "accuracy": 6}); await pg.wait_for_timeout(1500); await ctx.set_geolocation({"latitude": TEE[0] + 0.00001, "longitude": TEE[1], "accuracy": 6}); await pg.wait_for_timeout(1500)
        md = await G.mode(pg); check("規劃時到了球場：還是規劃、寫不算成績", md == "規劃" and "不算成績" in await pg.inner_text(".cad-here"), md)
        await G.go_mode(pg, "live"); md = await G.mode(pg); msg = await pg.inner_text(".cad-msg"); check("左上角 → 上場記錄：上場、楊梅", md.startswith("上場記錄") and "楊梅" in await pg.inner_text(".cad-course"), (md, msg))
        await pg.screenshot(path=O + "7arrive.png")
        # 正式：同一個位置打兩桿 → 都用 GPS，不估
        await pg.wait_for_timeout(3500)
        await add("1W"); await pg.wait_for_timeout(300); await add("H"); await pg.wait_for_timeout(1500)
        s = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes['楊梅|0|1'].s")
        check("記錄兩桿同位置，不估", len(s) == 2 and s[0]['p'] == s[1]['p'] and not s[1].get('est') and s[1].get('f'), [(z['p'], z.get('est'), bool(z.get('f'))) for z in s])
        msgw = await pg.evaluate("()=>{const e=document.querySelector('.cad-msg');return e.textContent?e.className:''}")
        # 正式時不會自動切回預覽
        await ctx.set_geolocation({"latitude": 25.03, "longitude": 121.56, "accuracy": 8}); await pg.click(".cad-here"); await pg.wait_for_timeout(1500)
        check("離開球場不會自動從記錄切走", (await __import__("cadlib").mode(pg)).startswith("上場記錄"))
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
