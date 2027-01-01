# second pass: street, sidewalk and lots each get the year that shows bare, sunlit ground. -> <name>_bare.png and <name>_ok.png (sure = white)
import cv2,numpy as np,sys,pickle,shapely,json
N,X0,Y1=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); PX=.06; R=f'/home/user/sf/raw/air25/{N}_'; S=np.load(R+'years.npy',mmap_mode='r'); n,H,W=S.shape[:3]; YW=np.array([1.6,1.5,1.3,1.2,1,1,.8,.7,.6],np.float32)[:n]
road,walk,lots,land=[shapely.from_wkb(b) for b in pickle.load(open('/home/user/sf/raw/street.pkl','rb'))]
def ras(g,m,v):
    g=g.intersection(shapely.box(X0-5,Y1-H*PX-5,X0+W*PX+5,Y1+5)); f=lambda c:np.round((np.array(c)-[X0,Y1])*[1/PX,-1/PX]*16).astype(np.int32)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type=='Polygon': 
            t=np.zeros((H,W),np.uint8); cv2.fillPoly(t,[f(q.exterior.coords)]+[f(h.coords) for h in q.interiors],1,shift=4); m[t>0]=v
C=np.zeros((H,W),np.uint8); ras(walk,C,2); ras(road,C,1)
B=np.zeros((H,W),np.uint8); rows=json.load(open('/home/user/sf/raw/rows.json')); FP=[shapely.Polygon(np.array(r[16]).reshape(-1,2)/10).buffer(0) for r in rows]; bx=shapely.box(X0,Y1-H*PX,X0+W*PX,Y1); ras(shapely.unary_union([g for g in FP if g.intersects(bx)]),B,1); C[(C==0)&(B==0)]=3
med=cv2.imread(R+'clean.png').astype(np.float32); sd=cv2.imread(R+'sd.png',0)/4.; O=med.copy(); K=np.zeros((H,W),np.float32)
def nblur(a,m,s):
    d=lambda x:cv2.GaussianBlur(cv2.resize(x,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),s/8); m=m.astype(np.float32); w=d(m)+1e-6; q=d(a*m[...,None])/w[...,None]; return cv2.resize(q,(W,H)),cv2.resize(w,(W,H))
def cls(c):
    O=med.copy(); K=np.zeros((H,W),np.float32)
    m=C==c; l=med.mean(-1); sat=med.max(-1)-med.min(-1); g=m&(sd<9); lo,hi=np.percentile(l[g],[30,92]) if c!=3 else (95,190); g&=(l>lo)&(l<hi)&(sat<45); P,w=nblur(med,g,3/PX/2); P2,_=nblur(med,g,14/PX); a=np.clip(w*6,0,1)[...,None]; P=P*a+P2*(1-a)
    ys,xs=np.where(m); v=np.stack([s[ys,xs] for s in S]).astype(np.float32); p=P[ys,xs]; ex=v[...,1]*2-v[...,0]-v[...,2]; ww=YW[:,None]*(ex<26)  # leaves out
    sc=np.zeros(v.shape[:2],np.float32)
    for i in range(n):
        for k in range(n): sc[i]+=ww[k]*np.exp(-(((v[i]-v[k])**2).sum(-1))/(15**2*2.))
        sc[i]=sc[i]*(ww[i]>0)+(3.2 if c!=3 else 2.6)*np.exp(-((v[i]-p)**2).sum(-1)/(24**2*2.))*(ww[i]>0)
    # agree with neighbours: smooth the scores a little
    T=np.zeros((n,H,W),np.float32); T[:,ys,xs]=sc; T=np.stack([cv2.GaussianBlur(t,(0,0),1.4) for t in T]); b=T[:,ys,xs].argmax(0); O[ys,xs]=v[b,np.arange(len(b))]; d=np.sqrt(((O[ys,xs]-p)**2).sum(-1)); votes=np.zeros(len(b),np.float32)
    for k in range(n): votes+=ww[k]*np.exp(-(((O[ys,xs]-v[k])**2).sum(-1))/(15**2*2.))
    K[ys,xs]=np.clip(np.maximum(np.exp(-(d/42)**2),(votes-2.6)/2.4*(sd[ys,xs]<14)),0,1); print(c,m.sum(),round(lo),round(hi),flush=True)
    pl=p.mean(-1); vl=v.mean(-1); o=O[ys,xs]; k_=K[ys,xs]
    fill=np.zeros((H,W),bool); fill[ys,xs]=k_<=.35
    dk=np.zeros((H,W),np.uint8); dk[ys,xs]=(o.mean(-1)<pl-30); dk=cv2.morphologyEx(dk,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); nl,lb,st,_=cv2.connectedComponentsWithStats(dk,connectivity=4)
    big=(st[:,4]>1.1/PX/PX)|(np.maximum(st[:,2],st[:,3])>2.2/PX); big[0]=False; fill|=cv2.dilate((big[lb]).astype(np.uint8),np.ones((7,7),np.uint8))>0
    o=np.where(fill[ys,xs][:,None],p,o)
    if c!=2:
        up=vl>pl+(20 if c==1 else 24); ye=(v[...,2]-v[...,0]>38)&(vl>pl+4)&(v[...,2]-v[...,1]<34); br=(up&((v.max(-1)-v.min(-1))<48))|ye; lit=vl>pl-34; wb=(ww*br).sum(0); wl=(ww*lit).sum(0); rw=(ww*br)[:4].sum(0); pt=((wb>2.3)&(wb>.5*wl))|(rw>2.7)
        G_=np.zeros((H,W),np.uint8); G_[ys,xs]=((wb>.7*wl)&(wb>3))|(rw>.93*(ww*lit)[:4].sum(0))&(rw>4); G_=cv2.morphologyEx(G_,cv2.MORPH_OPEN,np.ones((2,2),np.uint8)); M=np.zeros((H,W),np.uint8); M[ys,xs]=pt; M=cv2.morphologyEx(M,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)); el=lambda d:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(d/PX)|1,)*2)
        M[cv2.dilate(cv2.erode(M,el(.8)),el(1.7))>0]=0
        side=cv2.dilate(((C!=c)&(C>0)).astype(np.uint8),el(5.)) if c==1 else (B==0).astype(np.uint8); T=cv2.dilate(cv2.erode(M,el(.44)),el(1.1))*side; M[T>0]=0; M[G_>0]=1; M[cv2.dilate(cv2.erode(M,el(.95)),el(2.))>0]=0
        nl,lb,st,_=cv2.connectedComponentsWithStats(M); keep=st[:,4]>40; keep[0]=False; M=keep[lb]; pt=M[ys,xs]
        # paint value: mean of the brightest agreeing years, recent first
        q=(ww*br)[...,None]; pv=(v*q).sum(0)/np.maximum(q.sum(0),1e-3); pt&=wb>.5; PT=pt; PV=pv; o_=o.copy()
        # what is still bright but not paint goes back to bare ground
        o=np.where((o.mean(-1)>pl+16)[:,None],p,o); KP=np.zeros((H,W),bool); KP[ys,xs]=pt; near=cv2.dilate(KP.astype(np.uint8),np.ones((3,3),np.uint8))[ys,xs]>0; o=np.where((near&(o.mean(-1)>pl+7))[:,None],p,o)
        full=np.maximum(150,np.percentile(PV[pt].mean(-1),70)) if pt.any() else 200; q=v[:4].astype(np.float32).mean(-1); qw=(ww[:4]*(vl[:4]>pl-34)); soft=(q*qw).sum(0)/np.maximum(qw.sum(0),1e-3); cov=np.clip((soft-pl-4)/(full-pl-4),0,1)*near; weak=pt&(cov<.42); o=np.where(weak[:,None],PV,o); yel=near*np.clip(((PV[:,2]-PV[:,0])-(p[:,2]-p[:,0]))/45,0,1)
    O[ys,xs]=o; K[ys,xs]=np.where(fill[ys,xs],0,k_)
    return ys,xs,O[ys,xs],K[ys,xs],(cov if c!=2 else 0),(yel if c!=2 else 0)
cv2.setNumThreads(1)
from multiprocessing import Pool
PA=np.zeros((H,W,3),np.float32)
with Pool(3) as P:
    for ys,xs,o,k,cv_,ye_ in P.imap_unordered(cls,(1,2,3)): O[ys,xs]=o; K[ys,xs]=k; PA[ys,xs,0]=cv_; PA[ys,xs,1]=ye_
cv2.imwrite(R+'bare.png',np.clip(O,0,255).astype(np.uint8)); cv2.imwrite(R+'ok.png',(K*255).astype(np.uint8)); cv2.imwrite(R+'cls.png',C)
cv2.imwrite(R+'paint.png',np.clip(PA*255,0,255).astype(np.uint8))
