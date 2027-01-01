# 用高度圖算法線、反射攝影棚的燈箱，畫出金屬的桿頭（不用 GPU）
import numpy as np, sys
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as G
N=12; W,H=100*N,92*N; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); rng=np.random.default_rng(3)
def M(k): return np.asarray(Image.open(f"m_{k}.png").convert("L"),np.float32)/255
def rnd(m,r,h):                                            # 圓角凸起
    d=np.minimum(edt(m>.5)/r,1); return h*np.sqrt(np.maximum(0,1-(1-d)**2))
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def env(R,rough):                                          # 攝影棚：上面大柔光箱、左右兩片柔光、前面淡淡的補光、地面反光；邊上有一條暗線，金屬才看得出厚度
    x,y,z=R; s=.06+rough*.7
    top=ss(.18-s,.18+s*1.3,-y); left=ss(.22-s,.30+s*1.2,-x)*.75; right=ss(.45-s,.55+s,x)*.38; fill=ss(.2,1,z)*.50
    edge=np.exp(-((np.hypot(x,y)-.93)/(.05+s*.3))**2)*.55; floor=ss(.30-s,.45+s,y)*.34; dark=np.exp(-((y-.30)/(.10+s*.8))**2)*.34
    return np.clip(.10+.92*top+left*(1-.5*top)+right+fill+floor-dark-edge*.6,0.03,2.0)
def shade(h,alb,f0,metal,rough,ao=1.0,k=1.0):
    h=G(h,2.2); gy,gx=np.gradient(h*k); n=np.stack([-gx,-gy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=0)
    R=np.stack([2*n[2]*n[0],2*n[2]*n[1],2*n[2]**2-1]); e=env(R,rough); fr=(1-n[2])**4
    dif=np.clip(.55+.45*(-n[1]*.8-n[0]*.35+n[2]*.35),0,1.3)
    occ=np.clip(1-ao*np.clip((G(h,26)-h)/60,0,.75),.25,1)
    spec=(f0+(1-f0)*fr[None])*e[None]; base=alb*dif[None]*(1-metal)[None]
    return (base+spec)*occ[None]
def col(c): return np.array([int(c[i:i+2],16)/255 for i in (1,3,5)],np.float32)[:,None,None]**2.2
def mix(a,b,m): return a*(1-m)+b*m
def brushed(a,s=1.0):
    t=rng.normal(size=(H,W)).astype(np.float32); c,sn=np.cos(a),np.sin(a)
    from scipy.ndimage import rotate
    t=rotate(t,np.degrees(a),reshape=False,mode="wrap"); t=G(t,(1.1,60)); t=rotate(t,-np.degrees(a),reshape=False,mode="wrap"); return t/t.std()*s
def neck(dark):
    m=M("neck"); cx=79*N; hw=6.4*N; u=np.clip((xx-cx)/hw,-1,1); h=hw*np.sqrt(np.maximum(0,1-u**2)); return m,h
def finish(name,rgb,a):
    if name!="putter": a=a*(1-ss(81*N,90*N,yy))                        # 桿身往下淡掉，不要像被切斷
    rgb=np.clip(rgb,0,None); rgb=rgb*(1+.16*rgb)/(1+.42*rgb)*1.02; rgb=np.clip(rgb,0,1)**(1/2.2); rgb=np.clip(rgb+.20*(rgb-.60)*(1-np.abs(2*rgb-1))*1.6+.015,0,1)
    S=lambda dy,dx: np.pad(a,((dy,0),(dx,0)))[:H,:W]; sh=G(S(int(3.2*N),int(.6*N)),2.4*N)*.32; sh2=G(S(int(.9*N),0),.8*N)*.24; s=np.clip(sh+sh2,0,.6)*(1-a)*(1 if name=="putter" else 1-ss(74*N,86*N,yy)); A=a+s
    out=np.where(A>1e-4,rgb*a/np.maximum(A,1e-4),0); im=np.dstack([*out,A]); im=Image.fromarray((np.clip(im,0,1)*255+.5).astype(np.uint8),"RGBA")
    im=im.resize((400,368),Image.LANCZOS); im.save(f"{name}.png"); im.save(f"{name}.webp",quality=88,method=6)
def rings(rgb,h,m,y0=78,dark="#0c0f11"):                   # 桿頸的套環
    for y,t,c in ((y0,5,dark),(y0+1.3,1.1,"#1f9d55"),(y0+3.4,.7,"#e8edf0")):
        b=m*((yy>=y*N)&(yy<(y+t)*N)); u=np.clip((xx-79*N)/(6.4*N),-1,1); l=.35+.9*np.exp(-((u+.38)/.2)**2)+.25*np.exp(-((u-.7)/.15)**2); rgb=mix(rgb,col(c)*l[None]*1.25+.02,b[None])
    return rgb
def body(kind):
    B=M(kind); steel=col("#e9edf0"); Z=np.zeros((H,W),np.float32); one=np.ones((H,W),np.float32)
    if kind in("wood","hybrid"):
        I=M(kind+"_in"); C=M(kind+"_crown"); K=M(kind+"_skirt"); i=G(I,1.2)
        h=rnd(B,150 if kind=="wood" else 120,125 if kind=="wood" else 95)+rnd(B,26,18)-G(I*16,2.0)+rnd(I,70,34)
        step=rnd(C,22,16); h=h+step; gl=np.exp(-(((xx/N-36)/25)**2+((yy/N-(24 if kind=="wood" else 31))/(8 if kind=="wood" else 6))**2))*i*(1-.55*G(C,3))
        c=((xx/ N*1.15).astype(int)+(yy/N*1.15).astype(int))%2; c2=G(c.astype(np.float32),1.3)
        rough=mix(one*.16,one*.05,i); alb=mix(steel*0+.02,(col("#15191d")+c2[None]*.035*(1-G(C,2))[None]),i[None]); f0=mix(steel*.86,one[None]*.055+c2[None]*.02*(1-G(C,2))[None],i[None]); met=mix(one,Z,i)
        alb=mix(alb,col("#0f6b3a"),(G(K,1)*I)[None]); f0=mix(f0,col("#35b874")*.55,(G(K,1)*I)[None])
        rgb=shade(h,alb,f0,met,rough); sw=ss(0,1,1-np.abs((xx/N-.9*(yy/N)-26)/15))*i; rgb=rgb*(1-.58*i[None])+ (gl*.50+sw*.040)[None]
        g=np.clip(1-edt(1-(I>.5))/4,0,1)*(1-I); rgb*=1-.55*G(g,1)[None]
    if kind=="iron":                                           # 全銀、薄刀背：中間挖淺淺一塊（緞面），下面一條厚的亮面
        I=M("iron_in"); T=M("iron_top"); i=G(I,1.5); br=brushed(.27,1)
        Q=np.exp(-(((xx/N-46)/27)**4+((yy/N-47)/15)**4)); calm=1-.72*G(Q,8)      # 桿名後面的線條、紋路淡掉，邊緣慢慢過渡
        h=rnd(B,40,42)+rnd(B,220,18)-G(I,4)*26*calm+rnd(I,120,10)*calm+G(T,3)*6*calm+br*.04*i*calm
        rough=mix(.15*one,.40*one,i); f0=mix(steel*.95,col("#dfe4e8")*.98,i[None]); rgb=shade(h,steel*0+.02,f0,one,rough,ao=1.15); rgb*=1+.16*i[None]
    if kind=="wedge":
        S=M("wedge_sole"); T=M("wedge_top"); br=brushed(-.42,1); s=G(S,2)
        Q=np.exp(-(((xx/N-47)/32)**4+((yy/N-41)/16)**4)); calm=1-.8*G(Q,8)
        h=rnd(B,52,48)+rnd(B,260,30)+G(T,3)*9*calm+rnd(S,40,30)*(.35+.65*calm)-G(S,5)*8; mil=np.sin((xx*.42+yy*.91)/N*2*np.pi/1.25)*.16*(1-s)*(1-G(T,2))*calm; h=h+mil+br*.05*s
        rough=mix(.27*one,.17*one,s); alb=steel*0+.02; f0=col("#f4f6f7")*1.06*one[None]; rgb=shade(h,alb,f0,one,rough,ao=1.0)
    if kind=="putter":
        I=M("putter_in"); br=brushed(0,1); i=G(I,1.5); pm=M("pneck"); u=np.clip((xx-76.5*N)/(5.5*N),-1,1); nh=5.5*N*np.sqrt(np.maximum(0,1-u**2))
        rgb_n=shade(nh,steel*0+.02,steel*.9,one,.12*one); rgb_n=rings(np.roll(rgb_n,0),nh,pm,9) if False else rgb_n
        h=rnd(B,34,36)+rnd(B,150,16)-G(I,3)*10+np.sin(yy/N*2*np.pi/1.7)*.22*i+br*.05*(1-i); rough=mix(.17*one,.33*one,i); rgb=shade(h,steel*0+.02,mix(steel*.9,col("#aeb6bb"),i[None]),one,rough)
        r=np.abs(xx-47*N)/N; rgb=mix(rgb,col("#15803d")*1.2+0*rgb,(G((r<.55)*(yy<50*N)*1.,.8)*B)[None])
        b=G(B,.8); n_=G(pm,.8); rgb=mix(rgb_n,rgb,b[None]); finish("putter",rgb,np.maximum(b,n_*ss(3*N,16*N,yy))); return
    nm,nh=neck(kind in("wood","hybrid")); dk=kind in("wood","hybrid"); rn=shade(nh,col("#101316")*one[None] if dk else steel*0+.02,(one[None]*.07 if dk else steel*.92),(Z if dk else one),(.06 if dk else .10)*one); rn=rings(rn,nh,nm)
    b=G(B,.8); n_=G(nm*(yy>64*N),.8); t=ss(66*N,73*N,yy)*n_; rgb=mix(rgb,rn,np.maximum(t,(1-b)*n_)[None]); finish(kind,rgb,np.maximum(b,n_))
for k in (sys.argv[1:] or ("wood","hybrid","iron","wedge","putter")): body(k)
