"""第二階段實驗（2026-12-14）：從球座出發、在天空那一段找往上走的小點（球），只是離線探針，不是網站的程式。
用法：python3 scripts/ball_model/sky_track_probe.py 原始影片 擊球秒數 輸出圖.jpg"""
import cv2,numpy as np,json,sys
f=sys.argv[1]; hit=float(sys.argv[2]); outp=sys.argv[3]
cap=cv2.VideoCapture(f); fps=cap.get(5) or 30; t0=hit-0.6
cap.set(cv2.CAP_PROP_POS_MSEC,t0*1000); F=[];C3=[]
for i in range(int(fps*1.8)):
  ok,im=cap.read()
  if not ok:break
  C3.append(im); F.append(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.int16))
TS=[t0+i/fps for i in range(len(F))]; H,W=F[0].shape
ih=int(0.6*fps)
pre=np.median(np.stack(F[:5]),axis=0); post=np.median(np.stack(F[-5:]),axis=0)
# tee: small blob in ball area that disappears
x0,x1,y0,y1=int(.45*W),int(.78*W),int(.7*H),int(.92*H)
d=np.abs(pre-post)[y0:y1,x0:x1].astype(np.uint8)
n,lab,st,cen=cv2.connectedComponentsWithStats((d>30).astype(np.uint8))
cands=[(s[4],c) for s,c in zip(st[1:],cen[1:]) if 15<=s[4]<=600 and max(s[2],s[3])<=40 and min(s[2],s[3])>=4]
tee=None
if cands:
  cands.sort(key=lambda x:-x[0]); c=cands[0][1]; tee=(c[0]+x0,c[1]+y0)
print('tee',tee and (round(tee[0]/W,3),round(tee[1]/H,3)), len(cands))
# moving mask: large changes (person/club) -> dilate
pts=[]
for i in range(ih-1,len(F)-3):
  if TS[i]>hit+1.0:break
  nb=np.median(np.stack([F[i-3],F[i-2],F[i+2],F[i+3]]),axis=0)
  D=np.clip(np.abs(F[i]-nb),0,255).astype(np.uint8)
  m=(D>16).astype(np.uint8)
  n,lab,st,cen=cv2.connectedComponentsWithStats(m)
  big=np.zeros_like(m)
  for j,s in enumerate(st[1:],1):
    if s[4]>250: big[lab==j]=1
  big=cv2.dilate(big,np.ones((31,31),np.uint8))
  for s,c in zip(st[1:],cen[1:]):
    if 3<=s[4]<=120 and max(s[2],s[3])<=18 and not big[int(c[1]),int(c[0])] and (tee is None or c[1]<tee[1]+5):
      pts.append((c[0],c[1],TS[i]-hit,i))
print('cands',len(pts))
P=np.array(pts)
best=None
if tee is not None and len(P):
  rng=np.random.default_rng(1)
  for k in range(6000):
    a,b=P[rng.integers(len(P))],P[rng.integers(len(P))]
    if a[3]==b[3]: continue
    if a[3]>b[3]: a,b=b,a
    # line through a,b ; must pass near tee when extended back
    v=np.array([b[0]-a[0],b[1]-a[1]]); L=np.hypot(*v)
    if L<5 or v[1]>0: continue
    if abs(np.degrees(np.arctan2(v[0],-v[1])))>30: continue
    u=v/L; nrm=np.array([-u[1],u[0]])
    if abs((np.array(tee)-a[:2])@nrm)>25: continue
    rel=P[:,:2]-a[:2]; perp=np.abs(rel@nrm)
    ok=perp<8; Q=P[ok]
    al=(Q[:,:2]-np.array(tee))@u
    # monotone along with time; one per frame
    fr={}
    for q,s in zip(Q,al):
      if s<10: continue
      fr.setdefault(int(q[3]),[]).append((s,q))
    seq=sorted(fr.items()); chain=[];last=-1e9
    for fi,lst in seq:
      lst=[x for x in lst if x[0]>last+1]
      if not lst: continue
      s,q=min(lst,key=lambda x:x[0]); chain.append(q); last=s
    sc=sum(1 for q in chain if np.hypot(q[0]-tee[0],q[1]-tee[1])>200)
    if sc>=4 and (best is None or sc>best[2]): best=(u,chain,sc)
img=C3[ih].copy()
if tee: cv2.circle(img,(int(tee[0]),int(tee[1])),14,(0,255,255),2)
for q in pts: cv2.circle(img,(int(q[0]),int(q[1])),2,(255,0,255),-1)
if best:
  for q in best[1]: cv2.circle(img,(int(q[0]),int(q[1])),7,(0,0,255),2)
  print('track',len(best[1]),'ang',round(np.degrees(np.arctan2(best[0][0],-best[0][1])),1),[(round(q[2],2),int(q[0]),int(q[1])) for q in best[1]][:12])
cv2.imwrite(outp,cv2.resize(img[int(.2*H):int(.95*H)],None,fx=0.4,fy=0.4))
