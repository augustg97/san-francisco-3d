# paint evidence -> clean strokes: bars and symbols as polygons, thin lines as polylines. raw/st/<i>_<j>.json {bars,sym,white,yel} in local metres
import sys,json,os,pickle; sys.path.insert(0,'/home/user/sf/tools'); import cv2,numpy as np,shapely
from shapely.geometry import LineString,Polygon,box; from shapely.ops import unary_union
cv2.setNumThreads(1); PX=.08; R='/home/user/sf/raw/'
RAIL=None
def rails():
    global RAIL
    if RAIL is None: RAIL=[(j['k'],np.array(j['p']).reshape(-1,2)/20.) for j in json.load(open('/home/user/sf/site/data/rails.json'))]
    return RAIL
def ridge(E,ang,sl,sm=.8,w=1):   # thin bright lines of any direction: strongest answer, its angle index
    n=E.shape[0]; best=np.full((n,n),-9,np.float32); arg=np.zeros((n,n),np.uint8); L=int(3*sl/PX)*2+1; kx=cv2.getGaussianKernel(L,sl/PX,cv2.CV_32F); t=np.arange(-7,8)
    c=np.exp(-(t/ sm)**2/2); c/=c.sum(); s=np.zeros(15); s[(np.abs(t)>=3)&(np.abs(t)<=6)]=1; s/=s.sum(); ky=(c-s).astype(np.float32)
    for k,a in enumerate(ang):
        M=cv2.getRotationMatrix2D((n/2-.5,n/2-.5),np.degrees(a)*-1,1.); m=int(n*.21); M2=M.copy(); M2[:,2]+=m; N=n+2*m
        r=cv2.warpAffine(E,M2,(N,N),flags=cv2.INTER_LINEAR); r=cv2.sepFilter2D(r,cv2.CV_32F,kx,ky.reshape(-1,1)); r=cv2.warpAffine(r,M2,(n,n),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); b=r>best; best[b]=r[b]; arg[b]=k
    return best,arg
def trace(Rz,A,ang,hi,lo,minl):   # follow the crest of each ridge
    n=Rz.shape[0]; th=ang[A]; dx,dy=-np.sin(th),-np.cos(th)*1.; X,Y=np.meshgrid(np.arange(n,dtype=np.float32),np.arange(n,dtype=np.float32)); up=cv2.remap(Rz,(X+dx).astype(np.float32),(Y+dy).astype(np.float32),cv2.INTER_LINEAR); dn=cv2.remap(Rz,(X-dx).astype(np.float32),(Y-dy).astype(np.float32),cv2.INTER_LINEAR); crest=(Rz>=up)&(Rz>=dn)&(Rz>lo)
    c=cv2.dilate(crest.astype(np.uint8),np.ones((3,3),np.uint8)); nl,lb,st,_=cv2.connectedComponentsWithStats(c); ys,xs=np.where(crest); l=lb[ys,xs]; v=Rz[ys,xs]; o=np.argsort(l,kind='stable'); ys,xs,l,v=ys[o],xs[o],l[o],v[o]; cut=np.r_[0,np.where(np.diff(l))[0]+1,len(l)]; out=[]
    from skimage.morphology import skeletonize
    sk=skeletonize(c>0); 
    keep=np.zeros(nl,bool)
    for a,b in zip(cut[:-1],cut[1:]):
        if b-a>=minl/PX*.7 and np.percentile(v[a:b],80)>hi: keep[l[a]]=True
    sk&=keep[lb]; return sk
def chains(sk):   # skeleton pixels -> list of pixel paths between ends and junctions
    P=set(map(tuple,np.argwhere(sk))); nb=lambda p:[(p[0]+i,p[1]+j) for i in(-1,0,1) for j in(-1,0,1) if (i or j) and (p[0]+i,p[1]+j) in P]; N={p:nb(p) for p in P}; node={p for p in P if len(N[p])!=2}; used=set(); out=[]
    for p in node:
        for q in N[p]:
            if (p,q) in used: continue
            c=[p,q]; used|={(p,q),(q,p)}
            while c[-1] not in node:
                nx=[r for r in N[c[-1]] if r!=c[-2]]
                if not nx or (c[-1],nx[0]) in used: break
                used|={(c[-1],nx[0]),(nx[0],c[-1])}; c.append(nx[0])
            out.append(c)
    done={p for c in out for p in c}
    for p in P:
        if p not in done and p not in node:
            c=[p]; done.add(p); q=N[p][0]
            while q not in done:
                c.append(q); done.add(q); r=[z for z in N[q] if z not in done]
                if not r: break
                q=r[0]
            out.append(c)
    return [np.array(c,float) for c in out if len(c)>3]
def join(S,gap,lat,da):   # chain straight pieces that carry on into each other, longest first
    from scipy.spatial import cKDTree
    S=[np.array(s) for s in S if len(s)>1]
    if not S: return []
    S.sort(key=lambda s:-np.hypot(*(s[-1]-s[0]))); T=cKDTree(np.array([e for s in S for e in(s[0],s[-1])])); used=np.zeros(len(S),bool); out=[]; ca=np.cos(da)
    for i in range(len(S)):
        if used[i]: continue
        used[i]=True; a=S[i]
        for turn in(0,1):
            while True:
                p=a[-1]; d=p-a[-2]; k=len(a)-2
                while k>0 and np.hypot(*(p-a[k]))<.4: k-=1
                d=p-a[k]; d=d/(np.hypot(*d)+1e-9); best=None
                for m in T.query_ball_point(p,gap):
                    j=m>>1
                    if used[j]: continue
                    t=S[j][::-1] if m&1 else S[j]; g=t[0]-p; k=1
                    while k<len(t)-1 and np.hypot(*(t[k]-t[0]))<.4: k+=1
                    v=t[k]-t[0]; v=v/(np.hypot(*v)+1e-9); al=g@d; la=abs(g[0]*d[1]-g[1]*d[0])
                    if al>-.3 and la<lat+.05*max(al,0) and v@d>ca and (best is None or al+3*la<best[0]): best=(al+3*la,j,t)
                if best is None: break
                used[best[1]]=True; a=np.vstack([a,best[2]])
            a=a[::-1]
        out.append(a)
    return out
def simp(c,tol): return np.array(LineString(c).simplify(tol).coords)
def run(i,j,x0=None,y1=None):
    f=f'{R}st/{i}_{j}_'; E=cv2.imread(f+'E.png').astype(np.float32); W=(E[...,0]-60)/160; Yl=(E[...,1]-60)/160; C=cv2.imread(f+'C.png',0); n=W.shape[0]
    if x0 is None: x0,y1=-1400+i*200-8,-1050+(j+1)*200+8
    road=(C==1).astype(np.uint8); inn=cv2.distanceTransform(road,cv2.DIST_L2,3)*PX; W=np.where(road>0,W,0); Yl=np.where(road>0,Yl,0)
    far=np.clip((inn-2.4)/.4,0,1); Wr=(E[...,2]-60)/160; Yr=(cv2.imread(f+'Y.png',0).astype(np.float32)-60)/160; W=np.maximum(W,cv2.GaussianBlur(Wr,(0,0),.7)*far*(road>0)); Yl=np.maximum(Yl,cv2.GaussianBlur(Yr,(0,0),.7)*far*(road>0)); rl=np.zeros((n,n),np.uint8); px=lambda p:np.round((np.asarray(p)-[x0,y1])*[16/PX,-16/PX]).astype(np.int32)
    for k,p in rails(): cv2.polylines(rl,[px(p)],False,1,int(1.5/PX),shift=4)
    xy=lambda c:np.c_[x0+(c[:,1]+.5)*PX,y1-(c[:,0]+.5)*PX]
    Wp=np.clip(W-np.clip(Yl-W*.4,0,1)*.6,-.3,.8)
    # wide marks: bars, arrows, letters
    up=cv2.resize(cv2.GaussianBlur(Wp,(0,0),.7),(2*n,2*n),interpolation=cv2.INTER_CUBIC); loc=cv2.resize(cv2.dilate(cv2.GaussianBlur(Wp,(0,0),1.),np.ones((9,9))),(2*n,2*n)); m0=((up>.16)&(up>loc*.5)).astype(np.uint8); P2=PX/2; bars=[];sym=[]; inn2=cv2.resize(inn,(2*n,2*n)); taken=np.zeros((2*n,2*n),np.uint8)
    for ps in(0,1):
        m=cv2.morphologyEx(m0,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))) if ps==0 else m0*(cv2.dilate(taken,np.ones((3,3),np.uint8))==0); nl,lb,st,ce=cv2.connectedComponentsWithStats(m,connectivity=4); sel=np.zeros(nl,np.uint8); core=cv2.distanceTransform(m,cv2.DIST_L2,3)*P2; thick=np.zeros(nl,np.float32); np.maximum.at(thick,lb.ravel(),core.ravel())
        for q in range(1,nl):
            x,y,w,h,a=st[q]; A=a*P2*P2
            if A<.09 or A>14 or thick[q]<.085: continue
            s=lb[y:y+h,x:x+w]==q; v=up[y:y+h,x:x+w][s]; edge=np.median(inn2[y:y+h,x:x+w][s]); md=np.median(v)
            if md<.2: continue
            cs,_=cv2.findContours(cv2.copyMakeBorder(s.astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); c=max(cs,key=cv2.contourArea)[:,0]-1; (cx,cy),(rw,rh),an=cv2.minAreaRect(c.astype(np.float32)); rw=(rw+1)*P2;rh=(rh+1)*P2; lo,sh=max(rw,rh),min(rw,rh); fill=A/(rw*rh+1e-9); onr=rl[min(n-1,int(ce[q][1]/2)),min(n-1,int(ce[q][0]/2))]
            if ps==0 and lo/sh<9 and fill>(.58 if lo>1.6 else .7) and .2<sh<1.25 and .6<lo<9 and (edge>.35 or md>.35 and lo>1.4) and lo/sh>1.25 and edge>.25 and (lo>1.35 or edge>2.7 and md>.24):
                b=cv2.boxPoints(((cx+x,cy+y),(max(.1,rw/P2-1.2),max(.1,rh/P2-1.2)),an)); bars.append([(x0+(p[0]+.5)*P2,y1-(p[1]+.5)*P2) for p in b]+[float(md)]); sel[q]=1
            elif ps==1 and md>.24 and .16<A<9 and max(w,h)*P2<7.5 and edge>1.9 and not onr and fill>.16 and thick[q]>.1:
                pr=[]
                for c in cs:
                    if len(c)<8: continue
                    z=c[:,0].astype(float)-1; k=cv2.getGaussianKernel(7,1.5).ravel(); z=np.stack([np.convolve(np.r_[z[-3:,d],z[:,d],z[:3,d]],k,'valid') for d in(0,1)],1); z=cv2.approxPolyDP(z.astype(np.float32),.55,True)[:,0]
                    if len(z)>2: pr.append(np.c_[x0+(z[:,0]+x+.5)*P2,y1-(z[:,1]+y+.5)*P2].round(3).tolist())
                if pr: sym.append(dict(r=pr,a=round(A,2),m=float(md),fill=float(fill))); sel[q]=1
        taken|=sel[lb]
        if ps==0 and bars: # bars that run into each other: cut them apart along the direction of their neighbours
            B=np.array([np.array(b[:4]).mean(0) for b in bars]); L=[max((np.subtract(b[1],b[0]),np.subtract(b[2],b[1])),key=lambda e:np.hypot(*e)) for b in bars]; lon=np.array([np.hypot(*e) for e in L]); rest=m0*(cv2.dilate(taken,np.ones((3,3),np.uint8))==0); nl,lb,st,ce=cv2.connectedComponentsWithStats(rest,connectivity=4); add=[]
            for q in np.where((st[1:,4]*P2*P2>.5)&(st[1:,4]*P2*P2<30))[0]+1:
                x,y,w,h,a=st[q]; c=np.array([x0+ce[q][0]*P2,y1-ce[q][1]*P2]); d=np.hypot(*(B-c).T); near=np.where((d<6)&(lon>1.5))[0]
                if len(near)<2: continue
                e=L[near[d[near].argmin()]]; an=np.degrees(np.arctan2(-e[1],e[0])); N=int(np.hypot(w,h))+30; M=cv2.getRotationMatrix2D((x+w/2,y+h/2),an,1); M[:,2]+=[N/2-x-w/2,N/2-y-h/2]; z=cv2.warpAffine((lb[max(0,y-0):y+h,x:x+w]==q).astype(np.uint8)*255,M@np.vstack([[1,0,x],[0,1,y],[0,0,1]]),(N,N)); z=cv2.morphologyEx((z>127).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((1,7),np.uint8)); z=cv2.morphologyEx(z,cv2.MORPH_OPEN,np.ones((4,int(1.3/P2)),np.uint8)); k,l2,s2,_=cv2.connectedComponentsWithStats(z,connectivity=4); iM=cv2.invertAffineTransform(M); ok=False
                for r in range(1,k):
                    X,Y,w2,h2,a2=s2[r]
                    if not(.2<h2*P2<1.1 and w2*P2>1.3) or a2/(w2*h2)<.5: continue
                    hh=min(h2,a2/w2*1.05); Y+= (h2-hh)/2; p=np.array([[X,Y],[X+w2,Y],[X+w2,Y+hh],[X,Y+hh]],float)@iM[:,:2].T+iM[:,2]; add.append([(x0+(u[0]+.5)*P2,y1-(u[1]+.5)*P2) for u in p]+[.3]); ok=True
                if ok: taken[y:y+h,x:x+w]|=(lb[y:y+h,x:x+w]==q).astype(np.uint8)
            bars+=add
    wd=cv2.dilate(cv2.resize(taken,(n,n),interpolation=cv2.INTER_AREA),np.ones((3,3),np.uint8)); out=dict(bars=[],sym=sym,white=[],yel=[])
    ang=np.arange(36)*np.pi/36
    for name,F,hi,lo in(('white',np.where(wd>0,0,np.clip(Wp,-.12,.42)),.085,.045),('yel',np.clip(Yl,-.1,.35),.07,.04)):
        F=np.where((inn>.3),F,0).astype(np.float32); Rz,A=ridge(F,ang,.55,1. if name=='yel' else .8); Rz[inn<.45]=0
        th=ang[A]
        if name=='white' and rl.any(): # rails and slots are not paint
            for k,p in rails():
                q=px(p); 
                for a,b in zip(p[:-1],p[1:]):
                    d=b-a; l=np.hypot(*d)
                    if l<.01 or not(x0-20<a[0]<x0+240 and y1-240<a[1]<y1+20): continue
                    t=np.zeros((n,n),np.uint8) if 0 else None
                T=np.zeros((n,n),np.float32); 
                for a,b in zip(p[:-1],p[1:]): 
                    if x0-30<a[0]<x0+250 and y1-250<a[1]<y1+30: d=b-a; cv2.line(T,tuple(px(a).tolist()),tuple(px(b).tolist()),1+float(np.arctan2(d[1],d[0])%np.pi),int(1.9/PX),shift=4)
                df=np.abs((th-(T-1)+np.pi/2)%np.pi-np.pi/2); Rz[(T>0)&(df<.4)]=0
        sk=trace(Rz,A,ang,hi,lo,1.0); S=[]
        for c in chains(sk):
            w=max(3,min(9,len(c)//3)); w=min(w,6); c=np.stack([np.convolve(np.pad(c[:,d],w,mode='reflect',reflect_type='odd'),np.ones(2*w+1)/(2*w+1),'valid') for d in(0,1)],1); s=simp(xy(c),.05); S.append(s)
        S=join(S,1.0,.14,.2); keep=[]
        for s in S:
            l=LineString(s)
            if l.length<.9 or l.length<2.2 and name=='yel': continue
            k=np.array([l.interpolate(u).coords[0] for u in np.arange(0,l.length,.2)]); r=np.round((k-[x0,y1])*[1/PX,-1/PX]-.5).astype(int).clip(0,n-1); e=inn[r[:,1],r[:,0]]; v=Rz[r[:,1],r[:,0]]
            md=float(np.median(v)); ed=float(np.median(e)); need=.115 if name=='white' else .06
            if ed<2.6: need+=.05*(2.6-ed)
            if ed<.75 and l.length>2: need+=.12
            if md<need or (l.length<2 and md<need*1.3): continue
            keep.append((s,float(l.length),float(np.median(v)),float(np.median(e)),float(np.std(e))))
        out[name]=[dict(p=simp(s,.06).round(3).tolist(),l=round(a,2),v=round(b,3),e=round(c,2),s=round(d,2)) for s,a,b,c,d in keep]
    out['bars']=[dict(q=[[round(u,3) for u in p] for p in b[:4]],m=round(b[4],2)) for b in even(bars)]; json.dump(out,open(f+'paint.json','w'),default=float); return out
def even(B):   # bars of one crosswalk: one angle, one width, ends on two straight lines
    if len(B)<3: return B
    P=[]
    for b in B:
        q=np.array(b[:4]); e=[q[1]-q[0],q[2]-q[1]]; k=int(np.hypot(*e[1])>np.hypot(*e[0])); d=e[k]/np.hypot(*e[k]); a=np.arctan2(d[1],d[0])%np.pi; P.append([*q.mean(0),a,np.hypot(*e[k]),np.hypot(*e[1-k]),b[4]])
    P=np.array(P); n=len(P); G=list(range(n))
    def f(i):
        while G[i]!=i: i=G[i]
        return i
    for i in range(n):
        for j in range(i):
            g=P[j,:2]-P[i,:2]; da=abs((P[i,2]-P[j,2]+np.pi/2)%np.pi-np.pi/2); d=np.array([np.cos(P[i,2]),np.sin(P[i,2])]); al=abs(g@d); ac=abs(g[0]*d[1]-g[1]*d[0])
            if da<.3 and ac<2.6 and al<1.1 and min(P[i,3],P[j,3])>1.1: G[f(i)]=f(j)
    out=[]
    for r in set(map(f,range(n))):
        I=[i for i in range(n) if f(i)==r]
        if len(I)<3: out+=[B[i] for i in I]; continue
        Q=P[I]; w=Q[:,3]; a0=Q[w.argmax(),2]; dl=(Q[:,2]-a0+np.pi/2)%np.pi-np.pi/2; o=np.argsort(dl); a=a0+dl[o][(w[o].cumsum()>=w.sum()/2).argmax()]; d=np.array([np.cos(a),np.sin(a)]); e=np.array([-d[1],d[0]]); u=Q[:,:2]@d; v=Q[:,:2]@e; W=np.median(Q[:,4]); L=np.percentile(Q[:,3],70)
        lo=u-Q[:,3]/2; hi=u+Q[:,3]/2
        def fit(y,s):
            ok=np.ones(len(y),bool); c=np.array([0,np.median(y)])
            for _ in range(4):
                if ok.sum()>=4 and np.ptp(v[ok])>3: c=np.polyfit(v[ok],y[ok],1); c=c if abs(c[0])<.35 else np.array([0,np.median(y[ok])])
                else: c=np.array([0,np.median(y[ok])])
                z=y-np.polyval(c,v); ok=np.abs(z)<.3
                if ok.sum()<2: ok[:]=True; break
            return np.polyval(c,v)
        A,Z=fit(lo,0),fit(hi,1)
        for k in range(len(I)):
            p=lo[k] if lo[k]>A[k]+.55 else A[k]; q=hi[k] if hi[k]<Z[k]-.55 else Z[k]; w=np.clip(Q[k,4],W*.85,W*1.15); c=lambda s,t:tuple((d*s+e*t).tolist()); out.append([c(p,v[k]-w/2),c(q,v[k]-w/2),c(q,v[k]+w/2),c(p,v[k]+w/2),Q[k,5]])
    return out
def draw(i,j,x0,y1,win,fn,k=1.5):
    f=f'{R}st/{i}_{j}_'; o=json.load(open(f+'paint.json')); a=cv2.imread(f+'m.png'); n=a.shape[0]; X,Y,w,h=win; r=slice(int((y1-Y)/PX),int((y1-Y+h)/PX)); c=slice(int((X-x0)/PX),int((X-x0+w)/PX)); a=cv2.resize(a[r,c],None,fx=k,fy=k); b=(a*.35).astype(np.uint8); g=lambda p:np.round((np.asarray(p)-[X,Y])*[16*k/PX,-16*k/PX]).astype(np.int32)
    for q in o['bars']: cv2.fillPoly(b,[g(q['q'])],(255,255,255),cv2.LINE_AA,4)
    for q in o['sym']: cv2.fillPoly(b,[g(z) for z in q['r']],(255,160,120),cv2.LINE_AA,4)
    for q in o['white']: cv2.polylines(b,[g(q['p'])],False,(120,255,120) if q['v']>.12 else (90,140,250),max(1,int(.12*k/PX)),cv2.LINE_AA,4)
    for q in o['yel']: cv2.polylines(b,[g(q['p'])],False,(0,220,255),max(1,int(.12*k/PX)),cv2.LINE_AA,4)
    cv2.imwrite(fn,np.hstack([a,b]))
if __name__=='__main__':
    import time; t=time.time(); a=sys.argv
    if a[1]=='t': o=run(0,0,-1024,268); draw(0,0,-1024,268,(-945,192,64,72),'/tmp/s/t.png',1.)
    else: i,j=int(a[1]),int(a[2]); o=run(i,j); draw(i,j,-1408+200*i,-842+200*j,tuple(map(float,a[3:7])),a[7],float(a[8])) if len(a)>7 else 0
    print({k:len(v) for k,v in o.items()},round(time.time()-t,1),'s')
