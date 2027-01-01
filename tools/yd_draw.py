# draws the ground between buildings into the 8 cm ground tiles of st_make.py: each measured piece gets its material (asphalt with stalls, concrete slabs, brick, lawn, beds), drawn, no picture used
import sys,os; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; import st_tile as T8, math
P8=.08; N8=2700
def lines(i,j,L8,K,ax=None):
    """painted lines: straight bright strokes the width of a stall line, found in the 2025 aerial. -> [x0,y0,x1,y1,yellow]"""
    f=f'{R}yd/q_{i}_{j}.json'
    if os.path.exists(f): return json.load(open(f))
    hard=np.isin(K[L8],(1,2,7,8)); n=np.bincount(L8.ravel(),minlength=len(K)); hard&=n[L8]*P8*P8>60
    out=[]
    if hard.sum()>8000:
        x0,y1,n8=T8.grid(i,j); A=T8.year('2025',x0,y1,n8); g=np.log(A.astype(np.float32).max(2)+6); th=g-cv2.morphologyEx(g,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))); th=cv2.GaussianBlur(th,(0,0),.7); inn=cv2.erode(hard.astype(np.uint8),np.ones((5,5),np.uint8))>0; z=np.where(inn,np.clip(th/.36,0,1),0); e=cv2.createLineSegmentDetector(0).detect((z*255).astype(np.uint8))[0]
        if e is not None:
            S=[]
            for a,b,c,d in e.reshape(-1,4):
                l=math.hypot(c-a,d-b)
                if l*P8<1.1: continue
                t=np.linspace(0,1,max(4,int(l))); xs,ys=a+(c-a)*t,b+(d-b)*t; nx,ny=-(d-b)/l,(c-a)/l; S.append((l,a,b,c,d,math.atan2(d-b,c-a)%math.pi))
            # both edges of one stroke, and strokes cut by a car, become one
            used=[False]*len(S); S.sort(key=lambda s:-s[0])
            for q,s in enumerate(S):
                if used[q]: continue
                l,a,b,c,d,an=s; ux,uy=(c-a)/l,(d-b)/l; lo,hi=0.,l; of=[0.]; used[q]=True; ch=True
                while ch:
                    ch=False
                    for w in range(q+1,len(S)):
                        if used[w]: continue
                        l2,a2,b2,c2,d2,a_=S[w]; da=abs(a_-an); da=min(da,math.pi-da)
                        if da>.08: continue
                        o1=-(a2-a)*uy+(b2-b)*ux; o2=-(c2-a)*uy+(d2-b)*ux
                        if max(abs(o1),abs(o2))>2.6: continue
                        s1=sorted(((a2-a)*ux+(b2-b)*uy,(c2-a)*ux+(d2-b)*uy))
                        if s1[0]>hi+14 or s1[1]<lo-14: continue
                        lo,hi=min(lo,s1[0]),max(hi,s1[1]); of.append((o1+o2)/2); used[w]=True; ch=True
                m=float(np.mean(of)); ln=(hi-lo)*P8
                if ln<2.2: continue
                xa,ya,xb,yb=a+ux*lo-uy*m,b+uy*lo+ux*m,a+ux*hi-uy*m,b+uy*hi+ux*m; t=np.linspace(.05,.95,40); X=np.clip((xa+(xb-xa)*t).round().astype(int),0,N8-1); Y=np.clip((ya+(yb-ya)*t).round().astype(int),0,N8-1); v=th[Y,X]
                if (v>.1).mean()<.6: continue
                p=A[Y,X][v>.1].astype(float).mean(0); q_=A[np.clip(Y+5,0,N8-1),np.clip(X+5,0,N8-1)].astype(float).mean(0); ye=(p[2]/max(p[0],1))/(q_[2]/max(q_[0],1))>1.35; out.append([round(float(v_),1) for v_ in(xa,ya,xb,yb)]+[int(ye)])
        # a stroke alone is a joint or a shadow edge; two close together are a curb. Stalls stand 2.1 to 3.6 m apart, courts are on paint
        o2=[]
        for q,s in enumerate(out):
            mx,my=(s[0]+s[2])/2,(s[1]+s[3])/2; an=math.atan2(s[3]-s[1],s[2]-s[0]); l=math.hypot(s[2]-s[0],s[3]-s[1]); k=0; bad=False; crt=K[L8[min(N8-1,int(my)),min(N8-1,int(mx))]] in(7,8)
            for w,r in enumerate(out):
                if w==q or abs(math.sin(math.atan2(r[3]-r[1],r[2]-r[0])-an))>.1: continue
                dx,dy=(r[0]+r[2])/2-mx,(r[1]+r[3])/2-my; al=abs(dx*math.cos(an)+dy*math.sin(an)); pe=abs(-dx*math.sin(an)+dy*math.cos(an))*P8; lr=math.hypot(r[2]-r[0],r[3]-r[1])
                if al<(l+lr)/2:
                    if .2<pe<1.3: bad=True
                    for c_ in(1,2,3): k+=2.1*c_<pe<3.6*c_ and al*P8<2.5
            if crt and l*P8>1.5 or not bad and k>=2 and 3<l*P8<14: o2.append(s)
        out=o2
    json.dump(out,open(f,'w')); return out
KN={k:n+1 for n,k in enumerate('acbwgvBGs')}   # a1 c2 b3 w4 g5 v6 B7 G8 s9
def axis(i,j):
    F=foot(i,j); e,_=cv2.findContours(F,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE); z=0j
    for c in e:
        c=c[:,0].astype(float); d=np.roll(c,-1,0)-c; l=np.hypot(*d.T); z+=(l*np.exp(4j*np.arctan2(d[:,1],d[:,0])))[l>12].sum()
    return float(np.angle(z)/4)
def draw(i,j,c,X,Y,vn,fb):
    f=f'{R}yd/l_{i}_{j}.png'
    if not os.path.exists(f): return c
    L=cv2.imread(f,-1); P=json.load(open(f'{R}yd/p_{i}_{j}.json')); L8=cv2.resize(L,(N8,N8),interpolation=cv2.INTER_NEAREST).astype(np.int32); m=L8>0
    if not m.any(): return c
    K=np.array([0]+[KN[p[0]] for p in P]); col=np.zeros((len(P)+1,3),np.float32); rs=np.random.default_rng(i*50+j)
    for n,p in enumerate(P,1):
        b,g,r=p[1:4]; v=(b+g+r)/3; k=p[0]; t=np.float32([b,g,r])/max(v,1)
        if k=='a': v=np.clip(92+(v-92)*.55,74,118); t=1+(t-1)*.35
        elif k=='c': v=np.clip(148+(v-148)*.6,112,178); t=(1+(t-1)*.3)*np.float32([.985,1,1.01])
        elif k=='b': v=np.clip(105+(v-105)*.6,80,140); t=np.float32([.72,.82,1.46])*.6+t*.4
        elif k in'ws': v=np.clip(v,55,95); t=np.float32([.72,.95,1.33])
        elif k=='g': v=rs.uniform(68,84); t=np.float32([.62,1.33,1.05])
        elif k=='v': v=rs.uniform(46,58); t=np.float32([.72,1.16,1.12])
        elif k=='B': v=np.clip(v,80,140); t=1+(t-1)*1.5
        elif k=='G': v=np.clip(v,70,130); t=1+(t-1)*1.5
        col[n]=v*t
    Q=lines(i,j,L8,K); hit=np.zeros(len(P)+1,int)
    for xa,ya,xb,yb,ye in Q: hit[L8[min(N8-1,int((ya+yb)/2)),min(N8-1,int((xa+xb)/2))]]+=1
    fo=f'{R}yd/o_{i}_{j}.json'; nc=np.zeros(len(P)+1,int); x0_,y1_=rc(i,j)                         # a yard where cars stand is paved for them
    for x_,y_,*_ in (json.load(open(fo))['c'] if os.path.exists(fo) else []): nc[L8[min(N8-1,max(0,int((y1_-y_)/P8))),min(N8-1,max(0,int((x_-x0_)/P8)))]]+=1
    for n,p in enumerate(P,1):
        if p[0]=='c' and (hit[n]>=5 or nc[n]>=3) and p[4]*PX*PX>150: K[n]=1; v=float(np.clip(sum(p[1:4])/3*.8,88,124)); col[n]=np.float32([v,v*1.005,v])
    k=K[L8]; C=col[L8]; C=cv2.GaussianBlur(C,(0,0),.8); g1=vn(X/.11,Y/.11,1); g2=vn(X/.31,Y/.31,2); slow=fb(X,Y,9,3); mid=fb(X,Y,2.3,5); W=.05*slow+.05*mid+.03*g1+.025*g2
    a=k==1; W=np.where(a,W+.03*mid-.10*np.clip(vn(X/1.9,Y/1.9,6)-.55,0,1),W)
    lv=(k==5)|(k==6); W=np.where(lv,.16*fb(X,Y,1.1,4)+.12*g1+.1*g2+.08*slow,W); W=np.where((k==4)|(k==9),.12*fb(X,Y,.9,4)+.08*g1+.06*slow,W)
    th=axis(i,j); ca,sa=math.cos(th),math.sin(th); U=X*ca-Y*sa; V=X*sa+Y*ca                     # slabs follow the buildings; each piece has its own size
    sz=rs.choice([1.2,1.5,1.5,2.4,3.],len(P)+1).astype(np.float32)[L8]; of=rs.uniform(0,3,len(P)+1).astype(np.float32)[L8]; fu=np.abs((U+of)/sz%1-.5)*sz; fv=np.abs((V+of)/sz%1-.5)*sz; jt=np.exp(-((sz/2-np.maximum(fu,fv))/.045)**2); tn=vn(np.floor((U+of)/sz)*7.3+.5,np.floor((V+of)/sz)*5.1+.5,2)
    W=np.where(k==2,W-.16*jt+.045*tn,W)
    bw=np.abs(V/.3%1-.5); W=np.where(k==3,W+.05*(bw>.42)*-1.6+.07*vn(np.floor(U/.3)*3.7+.5,np.floor(V/.3)*9.1+.5,4),W)
    # edge between two pieces: a dark joint, and dirt along walls
    e=cv2.morphologyEx(L8.astype(np.float32),cv2.MORPH_GRADIENT,np.ones((3,3)))>0; W-=.13*cv2.GaussianBlur((e&m&~lv).astype(np.float32),(0,0),.9)
    Fw=cv2.resize(foot(i,j),(N8,N8),interpolation=cv2.INTER_NEAREST); dw=cv2.distanceTransform(1-Fw,cv2.DIST_L2,3)*P8; W-=.13*np.exp(-dw/.35)*~lv
    o=C*np.exp(W)[...,None]
    if a.any():                                                                                   # cracks and oil
        cr=np.abs(vn(X/3.7+.35*vn(X/.9,Y/.9,1),Y/3.7+.35*vn(X/.9,Y/.9,2),5)); ck=np.exp(-(cr/.012)**2)*(vn(X/11,Y/11,7)>.05); o*=(1-.28*ck*a)[...,None]
    M=np.zeros((N8,N8,2),np.uint8)
    for xa,ya,xb,yb,ye in Q: z=np.zeros((N8,N8),np.uint8) if 0 else None; ch=int(ye); q=M[...,ch].copy(); cv2.line(q,(int(xa*16),int(ya*16)),(int(xb*16),int(yb*16)),255,1,cv2.LINE_AA,4); M[...,ch]=q
    if Q:
        M=cv2.GaussianBlur(cv2.dilate(M,np.ones((2,2),np.uint8)),(0,0),.5).astype(np.float32)/255; wr=np.clip(1.05-.5*np.clip(vn(X/.5,Y/.5,3)+.1,0,1)-.25*np.clip(g1,0,1),.25,1)
        for ch,pc in((0,(214,220,222)),(1,(70,170,214))): w=(M[...,ch]*wr*.9*np.isin(k,(1,2,7,8)))[...,None]; o=o*(1-w)+np.float32(pc)*w
    return np.where(m[...,None],o,c)
