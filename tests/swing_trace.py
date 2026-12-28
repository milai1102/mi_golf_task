"""軌跡的畫法（trace.js）：火球飛過去，前面的尾巴慢慢不見。直接在畫布上畫一條算好的線，看每一刻的像素。
SWING_PORT=9480 python3 tests/swing_trace.py"""
import asyncio, os
from playwright.async_api import async_playwright
URL = "http://127.0.0.1:%s/reports/swing.html" % os.environ.get("SWING_PORT", "8765"); fails = []
def check(n, ok, x=""):
    print("  OK " if ok else "  XX ", n, "" if ok else x); ok or fails.append(n)
JS = """()=>{const ST=window.__swing,W=720,H=1280,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d',{willReadFrequently:true});
const mk=(fly,gnd)=>{const pts=[];for(let i=0;i<=60;i++){const u=i/60;pts.push({t:10+u*fly,x:.55-.1*u+.12*u*u,y:.78-1.5*u*(1-u)-.2*u,e:u>.4?1:0,d:u*150})}return {tj:true,pts,gnd:gnd?{hor:.55,y0:.78}:null,q:{}}};
const shot=(B,t)=>{g.clearRect(0,0,W,H);const n=ST.ballPaint(g,B,t,0,0,W,H,W);const d=g.getImageData(0,0,W,H).data;return {n,a:(u,r)=>{const p=B.pts[Math.round(u*60)];let m=0;for(let y=-r;y<=r;y++)for(let x=-r;x<=r;x++)m=Math.max(m,d[4*(Math.round(p.y*H+y)*W+Math.round(p.x*W+x))+3]);return m},any:()=>{let k=0;for(let i=3;i<d.length;i+=4)if(d[i]>8)k++;return k},grey:()=>{let k=0;for(let i=0;i<d.length;i+=4)if(d[i+3]>90&&Math.abs(d[i]-d[i+2])<20&&d[i]<120)k++;return k},white:()=>{let k=0;for(let i=0;i<d.length;i+=4)if(d[i+3]>150&&d[i]>235&&d[i+1]>235&&d[i+2]>235)k++;return k}}};
const R={};for(const [k,fly] of [['long',5.4],['chip',1.2]]){const B=mk(fly,1),L=B.pts[60].t,o=R[k]={};let s=shot(B,9);o.before=s.any();s=shot(B,10+.12*fly);o.early=[s.a(.06,3),s.a(.12,3)];s=shot(B,10+.85*fly);o.late=[s.a(.03,3),s.a(.15,3),s.a(.7,3),s.a(.85,3)];o.grey=s.grey();o.w0=s.white();s=shot(B,L+.5);o.ring=s.white();s=shot(B,L+3.5);o.gone=[s.a(.1,3),s.a(.5,3),s.a(.8,3)];o.ring2=s.white()}
const N=mk(.5,0);let s=shot(N,10.6+.05);R.cut=[s.a(1,3),s.white()];s=shot(N,14);R.cutGone=s.any();
const B=mk(5.4,1),t0=performance.now();for(let i=0;i<200;i++)ST.ballPaint(g,B,10+i*.025,0,0,W,H,W);g.getImageData(0,0,1,1);R.ms=(performance.now()-t0)/200;return R}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 393, "height": 793}); er = []; pg.on("pageerror", lambda e: er.append(str(e))); await pg.goto(URL); await pg.wait_for_timeout(800); r = await pg.evaluate(JS)
        for k in ("long", "chip"):
            o = r[k]; check(k + "：還沒打出去什麼都不畫", o["before"] == 0, o); check(k + "：剛飛出去，線和火球都清楚", min(o["early"]) > 200, o)
            check(k + "：快落下時，前面的尾巴不見、後面的還在", o["late"][0] < 20 and o["late"][1] < 60 and o["late"][2] > 120 and o["late"][3] > 200, o); check(k + "：沒有灰色的影子線", o["grey"] == 0, o)
            check(k + "：落地後有白色的落點圈，尾巴全部不見、圈還在", o["ring"] > 20 and o["ring2"] > 20 and max(o["gone"]) < 5, o)
        check("只看到出手那一段的：不畫落點圈，最後整條不見", r["cut"][1] == 0 and r["cutGone"] == 0, r); print("  每畫一次 %.2f 毫秒" % r["ms"]); check("沒有程式錯誤", not er, er); await b.close()
    print("全部通過" if not fails else "失敗 %d 項" % len(fails)); raise SystemExit(bool(fails))
asyncio.run(main())
