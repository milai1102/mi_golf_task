import json,subprocess,sys,numpy as np
from scipy import ndimage as ndi
w,h=720,1280
def run(n):
    d=json.load(open(f'ball_model/data/tracks_cam_{n}.json')); p=f'data/swing/cam_{n}.mp4'
    for si,s in enumerate(d['swings']):
        hit=s['hit']; o=s['o']
        raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{hit-0.3:.3f}","-i",p,"-t","3.0","-vf","fps=30,format=gray","-f","rawvideo","-"],capture_output=True).stdout
        G=np.frombuffer(raw,np.uint8).reshape(-1,h,w).astype(np.int16); bg=G[:7].max(0); C=[]
        for i in range(10,len(G)):
            dd=G[i]-bg; m=dd>=14; m[int(o['y']*h-0.08*h):]=False; lab,k=ndi.label(m); out=[]
            if k:
                idx=np.arange(1,k+1); ar=ndi.sum(m,lab,idx); pk=ndi.maximum(dd,lab,idx); cm=ndi.center_of_mass(m,lab,idx); sl=ndi.find_objects(lab)
                for q in range(k):
                    if not(2<=ar[q]<=40) or pk[q]<30: continue
                    hh=sl[q][0].stop-sl[q][0].start; ww=sl[q][1].stop-sl[q][1].start
                    if max(hh,ww)>16 or ar[q]<0.3*hh*ww: continue
                    out.append((cm[q][1],cm[q][0],int(ar[q]),int(pk[q])))
            C.append(out)
        # 串：相鄰格距離 <= 0.03H
        chains=[]
        for fi,out in enumerate(C):
            for c in out:
                best=None;bd=1e9
                for ch in chains:
                    l=ch[-1]
                    if l[0]==fi or fi-l[0]>3: continue
                    dist=np.hypot(c[0]-l[1],c[1]-l[2])/(fi-l[0])
                    if dist<=0.03*h and dist<bd: bd=dist;best=ch
                if best is not None: best.append((fi,)+c)
                else: chains.append([(fi,)+c])
        tee=np.array([o['x']*w,o['y']*h]); res=[]
        for ch in chains:
            if len(ch)<7: continue
            ch=[c for c in ch if c[0]-ch[0][0]<=24]
            if len(ch)<7: continue
            P=np.array([[c[1],c[2]] for c in ch]); T=np.array([(c[0]+10-9)/30 for c in ch])
            if T[0]>0.6: continue
            best=None
            for dl in (-0.066,-0.033,0,0.033,0.066,0.1):
                tt=T-dl
                if tt.min()<=0.01: continue
                for k in np.arange(8,150,2.0):
                    a=1/(1+k*tt); vp=((1-a)[:,None]*(P-tee*a[:,None])).sum(0)/((1-a)**2).sum()
                    r=np.sqrt((((vp*(1-a)[:,None]+tee*a[:,None])-P)**2).sum(1).mean())
                    if best is None or r<best[0]: best=(r,k,dl,vp)
            if best is None: continue
            r,k,dl,vp=best; mv=np.hypot(*(P[0]-P[-1]))/h
            res.append((r/h,len(ch),k,dl,vp[0]/w,vp[1]/h,T[0],T[-1],mv,P[0][0]/w,P[0][1]/h))
        res=[q for q in res if q[0]<0.006 and q[8]>0.015 and q[5]<o['y']-0.1]
        res.sort(key=lambda q:q[0]/np.sqrt(q[1]))
        print(f'== cam_{n} #{si} tee ({o["x"]:.2f},{o["y"]:.2f}) 合格的串: {len(res)}')
        for q in res[:5]: print(f"   殘差 {q[0]:.4f}H n{q[1]} k={q[2]:.0f}/s 時間差 {q[3]:+.3f} 收斂點 ({q[4]:.3f},{q[5]:.3f}) t+{q[6]:.2f}..{q[7]:.2f} 移動 {q[8]:.3f}H 起 ({q[9]:.3f},{q[10]:.3f})")
for n in sys.argv[1:]: run(n)
