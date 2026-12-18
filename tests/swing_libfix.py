"""影片庫存壞的檔讀回來會自己修（2026-12-18 上場：錄影保險救回來的兩段整段黑畫面）。
用法：python3 tests/swing_libfix.py 分段的錄影.mp4（做法見 tests/swing_mem.py 開頭；約 1 分鐘）
iPhone 把「重排的檔頭＋原始錄影的幾百個小片段」存進 IndexedDB 時，每個小片段被存成它所在的那一整塊；讀回來大小對得上、內容全錯位。
這裡在 Chromium 上照那個樣子做一份壞的原始錄影塞回影片庫，重新載入網頁之後 LIB.file() 要：
  1. 原始錄影大小和存的時候不一樣（有 meta.raw）→ 修好；
  2. 舊的紀錄沒有 meta.raw，靠 mp4Sane 看出內容不對 → 修好；
  3. 修之前照原本的讀法接起來的檔，mp4Sane 要說是壞的（確認測的真的是那種壞法）；
  4. 正常的一段讀回來 mp4Sane 是好的、不修。
（dur 是影片元件讀到的長度，只印出來：Playwright 的 Chromium 沒有 H.264，會是 -1）
檔案會暫時複製到網站根目錄的 __libfix.mp4（連結的話，網站在沙箱裡可能讀不到），跑完刪掉。SWING_PORT 指定網站的埠（預設 8765）。"""
import asyncio, sys, os, shutil
from playwright.async_api import async_playwright
SRC = os.path.abspath(sys.argv[1]); ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); LNK = os.path.join(ROOT, "__libfix.mp4")
URL = "http://localhost:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765")

ADD = """async()=>{const r=await fetch(new URL('../__libfix.mp4',location.href));const u=new Uint8Array(await r.arrayBuffer());const parts=[];let p=0;
  while(p+8<=u.length){const sz=((u[p]<<24)|(u[p+1]<<16)|(u[p+2]<<8)|u[p+3])>>>0;const t=String.fromCharCode(u[p+4],u[p+5],u[p+6],u[p+7]);if(sz<8)break;parts.push([p,sz,t]);p+=sz}
  const chunks=[];let s=0;for(const [a,z,t] of parts){if(t==='moof'&&a>s){chunks.push(u.slice(s,a));s=a}}chunks.push(u.slice(s));
  const ST=window.__swing,f0=new File([new Blob(chunks.map(c=>new Blob([c])),{type:'video/mp4'})],'camera_x.mp4',{type:'video/mp4'});
  const out=[];for(const when of [1800000000000,1800000001000,1800000002000]){const m=await ST.lib.add({file:f0,when,secs:20,zoom:1,cuts:[],live:null,fps:30,pf:null});out.push(m.id)}
  /* 做壞的原始錄影：假的檔頭（ftyp＋mdat 開頭）＋每一塊錄影重複兩次（iPhone 存小片段時整塊重複） */
  const fake=new Uint8Array(24);const dv=new DataView(fake.buffer);dv.setUint32(0,16);fake.set([102,116,121,112],4);fake.set([105,115,111,109],8);dv.setUint32(16,0x7fffffff);fake.set([109,100,97,116],20);
  const bad=new Blob([fake].concat(chunks.flatMap(c=>[c,c])),{type:'video/mp4'});
  const db=await new Promise(r=>{const q=indexedDB.open('mi-swing-lib',1);q.onsuccess=()=>r(q.result)});
  const meta=id=>new Promise(r=>{const g=db.transaction(['meta']).objectStore('meta').get(id);g.onsuccess=()=>r(g.result)});
  const m1=await meta(out[1]),m2=await meta(out[2]);if(!m1.pieces)return {err:'沒有 pieces（影片庫沒有存原始錄影）'};
  delete m2.raw;
  await new Promise((r,j)=>{const t=db.transaction(['meta','blob'],'readwrite');t.objectStore('blob').put(bad,out[1]);t.objectStore('blob').put(bad,out[2]);t.objectStore('meta').put(m2);t.oncomplete=r;t.onerror=j});
  return {ids:out,raw:m1.raw,bad:bad.size,size:m1.size}}"""

CHK = """async ids=>{const ST=window.__swing,res=[];const db=await new Promise(r=>{const q=indexedDB.open('mi-swing-lib',1);q.onsuccess=()=>r(q.result)});
  for(const id of ids){const x=await new Promise(r=>{const t=db.transaction(['meta','blob']);const a=t.objectStore('meta').get(id),b=t.objectStore('blob').get(id),c=t.objectStore('blob').get('h'+id);t.oncomplete=()=>r({M:a.result,R:b.result,H:c.result})});
    const naive=new File([x.H].concat(x.M.pieces.map(([a,l])=>x.R.slice(a,a+l))),'n.mp4',{type:'video/mp4'}),s0=await ST.saneOf(naive);
    const f=await ST.lib.file(id),s1=f?await ST.saneOf(f):null;
    const dur=f?await new Promise(r=>{const v=document.createElement('video');v.muted=true;v.src=URL.createObjectURL(f);v.onloadedmetadata=()=>r(v.duration);v.onerror=()=>r(-1)}):null;
    res.push({id,naive:s0.ok,why:s0.why,read:!!f,ok:s1&&s1.ok,size:f&&f.size,dur})}
  return {res,log:(ST.dbg||[]).filter(l=>/影片庫的檔內容不對|影片庫修檔|重建影片/.test(l)).map(l=>l.slice(0,240))}}"""

async def main():
    if os.path.lexists(LNK): os.remove(LNK)
    shutil.copyfile(SRC, LNK); bad = 0
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 393, "height": 740})
            await ctx.add_init_script("try{localStorage.setItem('mi-swing-debug','1')}catch(e){}"); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(URL); await pg.evaluate("()=>Promise.all(['mi-swing-lib','mi-swing-rec'].map(n=>new Promise(r=>{const q=indexedDB.deleteDatabase(n);q.onsuccess=q.onerror=q.onblocked=()=>r()})))")
            await pg.reload(); await pg.wait_for_timeout(1500)
            a = await pg.evaluate(ADD); print("存進影片庫", a)
            if a.get("err"): print("ERR", a["err"]); sys.exit(1)
            await pg.reload(); await pg.wait_for_timeout(1500)
            r = await pg.evaluate(CHK, a["ids"])
            for k, x in enumerate(r["res"]):
                name = ["正常的一段", "壞的（有 raw）", "壞的（舊紀錄沒有 raw）"][k]
                want_naive = k == 0
                good = x["read"] and x["ok"] is True and (x["naive"] is True) == want_naive
                print(("OK " if good else "NG ") + name, x)
                bad += 0 if good else 1
            for l in r["log"]: print("   ", l)
            if errs: print("pageerror", errs); bad += 1
            await b.close()
    finally:
        os.remove(LNK)
    print("結果", "全部通過" if not bad else "%d 項不對" % bad); sys.exit(1 if bad else 0)
asyncio.run(main())
