"""暫存區合成一個檔寫進 OPFS 的記憶體（使用者 2026-12-21：好幾段拼成一個檔，不要先進記憶體）。
    python3 tests/swing_joindisk.py [每段 MB=200] [段數=3]     # 先在專案根目錄開 python3 -m http.server（SWING_PORT，預設 8765）。約 1 分鐘
做法：在網頁裡用同一塊 1 MB 拼出 3 段×200 MB 的檔（Blob 只是參照，不佔記憶體），交給 ST.toDisk（和暫存區合成用的同一個），
寫的時候每 0.2 秒量網頁那個程序（renderer）的 RSS（/proc，ArrayBuffer 算在裡面；Linux 才量得到）；寫完比大小、抽幾個地方逐位元組比，最後刪掉。
驗收：寫得出來、內容一樣、網頁程序的 RSS 高點比開始時多不到 120 MB（一次一塊 16 MB；對照：整個讀進記憶體會多 600 MB）。"""
import asyncio, sys, os, json, time, tempfile, glob
from playwright.async_api import async_playwright
MB = int(sys.argv[1]) if len(sys.argv) > 1 else 200; K = int(sys.argv[2]) if len(sys.argv) > 2 else 3
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765"); fails = []
def check(name, cond, extra=""):
    print(("  OK  " if cond else "  XX  ") + name + ("" if cond else f"  → {extra}"))
    if not cond: fails.append(name)
async def main():
    async with async_playwright() as p:
        ud = tempfile.mkdtemp(prefix="joindisk_"); ctx = await p.chromium.launch_persistent_context(ud, viewport={"width": 393, "height": 740}); pg = ctx.pages[0] if ctx.pages else await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        def kids():
            ps = {}
            for d in glob.glob("/proc/[0-9]*"):
                try: st = open(d + "/stat").read().rsplit(")", 1)[1].split(); cl = open(d + "/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", "ignore"); ps[int(d[6:])] = (int(st[1]), cl)
                except Exception: pass
            root = [q for q, (pp, cl) in ps.items() if ud in cl and "--type=" not in cl]; out = set(root); ch = True
            while ch:
                ch = False
                for q, (pp, cl) in ps.items():
                    if pp in out and q not in out: out.add(q); ch = True
            return [q for q in out if "--type=renderer" in ps[q][1]]
        def rss():
            t = 0
            for q in kids():
                try: t += int([l for l in open("/proc/%d/status" % q) if l.startswith("VmRSS")][0].split()[1]) / 1024
                except Exception: pass
            return t
        await pg.goto(URL); await pg.wait_for_timeout(800)
        async def mem(): return rss()
        await pg.evaluate("([mb,k])=>{const u=new Uint8Array(1048576);for(let i=0;i<u.length;i++)u[i]=(i*131+7)&255;const one=new Blob([u]);const parts=[];for(let s=0;s<k;s++){const tag=new Blob([new Uint8Array([s,s,s,s])]);parts.push(tag);for(let i=0;i<mb;i++)parts.push(one)}window.__big=new File(parts,'swing_test_join_'+Date.now()+'.mp4',{type:'video/mp4'})}", [MB, K])
        await pg.evaluate("()=>{if(window.gc)gc()}"); await pg.wait_for_timeout(500); m0 = await mem(); peak = m0
        t0 = time.time(); await pg.evaluate("()=>{window.__r=null;window.__p=0;window.__swing.toDisk(window.__big,f=>{window.__p=f}).then(r=>{window.__r=r||{why:'null'}},e=>{window.__r={why:String(e)}})}")
        while True:
            await asyncio.sleep(0.2); peak = max(peak, await mem())
            if await pg.evaluate("()=>!!window.__r"): break
            if time.time() - t0 > 600: break
        dt = time.time() - t0; r = await pg.evaluate("()=>({why:window.__r&&window.__r.why,size:window.__r&&window.__r.file&&window.__r.file.size,disk:window.__r&&window.__r.disk,ms:window.__r&&window.__r.ms})")
        same = await pg.evaluate("async()=>{const a=window.__big,b=window.__r&&window.__r.file;if(!b)return false;const N=a.size,at=[0,1048570,Math.floor(N/3),Math.floor(N/2)+12345,N-4096];for(const o of at){const x=new Uint8Array(await a.slice(o,o+4096).arrayBuffer()),y=new Uint8Array(await b.slice(o,o+4096).arrayBuffer());if(x.length!==y.length)return false;for(let i=0;i<x.length;i++)if(x[i]!==y[i])return false}return true}")
        tot = MB * K
        check("%d 段×%d MB＝%d MB 寫進 OPFS 的一個檔（%.1f 秒、%.0f MB/s）：大小對、抽五個地方逐位元組一樣" % (K, MB, tot, dt, tot / max(dt, 0.01), ), r["size"] == tot * 1048576 + 4 * K and same, r)
        check("寫的時候網頁程序的 RSS 高點 %.0f MB，開始時 %.0f MB，多 %.0f MB（< 120）" % (peak, m0, peak - m0), peak - m0 < 120 and m0 > 0, (m0, peak))
        ok = await pg.evaluate("async n=>{try{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('rec');await d.removeEntry(n);return true}catch(e){return String(e)}}", r["disk"] or "")
        check("刪掉暫存的檔", ok is True, ok); check("沒有程式錯誤", not errs, errs)
        print("全部通過" if not fails else f"失敗 {len(fails)} 項：{fails}"); await ctx.close(); import shutil; shutil.rmtree(ud, ignore_errors=True)
asyncio.run(main())
