# one 200 m tile: every year's aerial on one 8 cm grid -> bare ground colour, white and yellow paint evidence. raw/st/<i>_<j>.npz
import sys; sys.path.insert(0,'/home/user/sf/tools')
from air_tiles import *; import cv2,os
cv2.setNumThreads(1); PX=.08; T=200; PAD=8; X0,Y0=-1400,-1050; Y=[('2025',1.6),('2024',1.5),('2023',1.3),('2022',1.2),('2021',1.),('2020',1.),('2019',.8),('2018',.7),('2017',.6)]
ST=[shapely.from_wkb(b) for b in pickle.load(open(R+'street.pkl','rb'))]
def grid(i,j): x0,y1=X0+i*T-PAD,Y0+(j+1)*T+PAD; n=round((T+2*PAD)/PX); return x0,y1,n
def ras(g,x0,y1,n,v,m=None):
    m=np.zeros((n,n),np.uint8) if m is None else m; g=g.intersection(shapely.box(x0-3,y1-n*PX-3,x0+n*PX+3,y1+3)); f=lambda c:np.round((np.array(c)[:,:2]-[x0,y1])*[16/PX,-16/PX]).astype(np.int32)
    for q in getattr(g,'geoms',[g]):
        if q.geom_type=='Polygon' and q.area>.01: t=np.zeros((n,n),np.uint8); cv2.fillPoly(t,[f(q.exterior.coords)]+[f(h.coords) for h in q.interiors],1,shift=4); m[t>0]=v
    return m
def year(yr,x0,y1,n):
    f=f'{R}air8/p{yr}_rgb8cm.db'
    if not os.path.exists(f): return None
    db=sqlite3.connect('file:'+f+'?mode=ro',uri=True,timeout=60); u=x0+(np.arange(0,n+63,64)+.5)*PX; v=y1-(np.arange(0,n+63,64)+.5)*PX; U,V=np.meshgrid(u,v); tx,ty=t_of(np.c_[U.ravel(),V.ravel()]); a,b,c,d=int(tx.min()),int(ty.min()),int(tx.max())+1,int(ty.max())+1; im=np.zeros(((d-b)*256,(c-a)*256,3),np.uint8); k=0
    for i,j,q in db.execute('select i,j,d from t where i>=? and i<? and j>=? and j<?',(a,c,b,d)):
        if q:
            t=cv2.imdecode(np.frombuffer(q,np.uint8),1)
            if t is not None:
                if t.shape[0]!=256: t=cv2.resize(t,(256,256),interpolation=cv2.INTER_AREA)
                im[(j-b)*256:(j-b+1)*256,(i-a)*256:(i-a+1)*256]=t; k+=1
    db.close()
    if not k: return None
    # the map from grid to tiles is linear over 200 m to well under a pixel
    s=lambda q,o:cv2.resize(((q.reshape(U.shape)-o)*256-.5).astype(np.float32),None,fx=1,fy=1); A=np.c_[U.ravel()-x0,V.ravel()-y1,np.ones(U.size)]; cx=np.linalg.lstsq(A,(tx-a)*256-.5,rcond=None)[0]; cy=np.linalg.lstsq(A,(ty-b)*256-.5,rcond=None)[0]
    H=np.array([[cx[0]*PX,-cx[1]*PX,cx[2]+cx[0]*.5*PX-cx[1]*.5*PX],[cy[0]*PX,-cy[1]*PX,cy[2]+cy[0]*.5*PX-cy[1]*.5*PX]]); return cv2.warpAffine(im,H,(n,n),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
def bl(a,s,k=8):  # wide blur at reduced size
    h,w=a.shape[:2]; return cv2.resize(cv2.GaussianBlur(cv2.resize(a,(w//k,h//k),interpolation=cv2.INTER_AREA),(0,0),s/k),(w,h),interpolation=cv2.INTER_LINEAR)
def run(i,j,save=True):
    x0,y1,n=grid(i,j); C=ras(ST[1],x0,y1,n,2); ras(ST[0],x0,y1,n,1,C); road=C==1
    if (C>0).mean()<.002: return None
    S=[];W=[];ref=None
    for yr,w in Y:
        a=year(yr,x0,y1,n)
        if a is None: continue
        g=np.log(a.astype(np.float32).mean(-1)+12); g=np.clip(g-cv2.GaussianBlur(g,(0,0),9),-.5,.5)*(C>0)
        if ref is None: ref=g; win=cv2.createHanningWindow((n,n),cv2.CV_32F)
        else:
            (dx,dy),r=cv2.phaseCorrelate(ref,g,win)
            if r>.02 and np.hypot(dx,dy)<9: a=cv2.warpAffine(a,np.float32([[1,0,dx],[0,1,dy]]),(n,n),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
        S.append(a);W.append(w)
    S=np.stack(S); k=len(S); W=np.array(W,np.float32); m=C>0; ys,xs=np.where(m); V=np.log(S[:,ys,xs].astype(np.float32)+10)  # k,N,3
    # even the years out over 12 m so that shadow and exposure drop away
    full=np.zeros((n,n,3),np.float32); mf=m.astype(np.float32); den=bl(mf,150)+1e-3
    for q in range(k): full[:]=0; full[ys,xs]=V[q]; V[q]-=(bl(full,150)/den[...,None])[ys,xs]
    o=np.argsort(V.mean(-1),0); cw=W[o].cumsum(0); ix=(cw>=cw[-1]*.5).argmax(0); N=np.arange(len(ys)); med=V[o[ix,N],N]
    # bare surface: masked wide blur of the calm middle tones, road and walk apart
    P=np.zeros_like(med); lum=med.mean(-1); sd=np.median(np.abs(V.mean(-1)-lum),0)
    for c in(1,2):
        s=C[ys,xs]==c
        if s.sum()<50: continue
        l=lum[s]; lo,hi=np.percentile(l,[22,88]); g=s&(lum>lo)&(lum<hi)&(sd<.13)&((2*med[:,1]-med[:,0]-med[:,2])<.07); f=np.zeros((n,n,3),np.float32); w=np.zeros((n,n),np.float32); f[ys[g],xs[g]]=med[g]; w[ys[g],xs[g]]=1; o1=0;d1=0
        for sg,wt in((10,1),(28,.12),(90,.01),(400,1e-4)): a=bl(w,sg,4 if sg<20 else 8)*wt; o1=o1+(bl(f,sg,4 if sg<20 else 8)*wt)[ys,xs]; d1=d1+a[ys,xs]
        P[s]=(o1/(d1[:,None]+1e-9))[s]
    D=V-P; dl=D.mean(-1); yb=D[...,2]-D[...,0]     # brightness and yellowness over the bare ground
    lit=(dl>-.3); ww=W[:,None]*lit; tot=ww.sum(0); wr=ww*W[:,None]**1.3
    def vote(e):  # weighted 45th percentile of the evidence over the years that see the ground
        o=np.argsort(e,0); c=wr[o,N].cumsum(0); return e[o[(c>=c[-1]*.4).argmax(0),N],N]*np.clip((tot-1.2)/1.5,0,1)
    white=vote(np.where(yb<.16,dl,dl*.4)); ev=np.minimum(yb*1.6,dl+.25); yel=vote(ev)
    r2=[0,1] if k>1 else [0,0]; ew=np.where(yb<.16,dl,dl*.4); rw=np.where(tot>1.2,np.minimum(ew[r2[0]],ew[r2[1]]),0); ry=np.where(tot>1.2,np.minimum(ev[r2[0]],ev[r2[1]]),0)   # paint that both of the last two years show, or thin fresh paint on clear road in the newest
    t=np.zeros((n,n),np.float32); t[ys,xs]=(np.abs(dl[0])<.13); q=cv2.blur(t,(25,25))/(cv2.blur(mf,(25,25))+1e-6); calm=np.clip((q-.68)/.1,0,1)[ys,xs]; rw=np.maximum(rw,np.minimum(ew[0],.4)*calm); ry=np.maximum(ry,np.minimum(ev[0],.4)*calm)
    # ground colour: the year nearest to what most agree on and to the bare tone
    sc=np.zeros((k,len(ys)),np.float32); ex=2*D[...,1]-D[...,0]-D[...,2]; wg=W[:,None]*(ex<.12)
    for a in range(k):
        for b in range(k): sc[a]+=wg[b]*np.exp(-((V[a]-V[b])**2).sum(-1)/(.12**2*2))
        sc[a]+=3*np.exp(-(D[a]**2).sum(-1)/(.18**2*2)); sc[a]*=ex[a]<.12
    t=np.zeros((n,n),np.float32)
    for a in range(k): t[ys,xs]=sc[a]; sc[a]=cv2.GaussianBlur(t,(0,0),1.2)[ys,xs]
    b=sc.argmax(0); G=V[b,N]; dG=G-P; dd=dG.mean(-1); bad=np.zeros((n,n),np.uint8); bad[ys,xs]=(dd<-.2)|(np.abs(dG-dd[:,None]).max(-1)>.2)&(C[ys,xs]==2)
    nl,lb,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(bad,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),connectivity=4); big=(st[:,4]>1./PX/PX)|(np.maximum(st[:,2],st[:,3])>2/PX); big[0]=False; f=big[lb].astype(np.uint8); f=cv2.dilate(f,np.ones((7,7),np.uint8)); f[ys,xs]|=(dd>.1).astype(np.uint8); a=cv2.GaussianBlur(cv2.dilate(f,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.2)[ys,xs,None]; G=G*(1-a)+P*a
    gi=np.zeros((n,n,3),np.uint8); gi[ys,xs]=np.clip(np.exp(G+np.log(110.))-10,0,255); E=np.zeros((n,n,3),np.float32); E[ys,xs]=np.c_[white,yel,rw]; Er=np.zeros((n,n),np.float32); Er[ys,xs]=ry; md=np.zeros((n,n,3),np.uint8); md[ys,xs]=np.clip(np.exp(med+np.log(90.))-10,0,255)
    v0=np.zeros((n,n),np.float32); v0[ys,xs]=dl[0]; out=dict(g=gi,Y=np.clip(Er*160+60,0,255).astype(np.uint8),E=np.clip(E*160+60,0,255).astype(np.uint8),C=C,m=md,now=np.clip(D[0]*90+128,0,255).astype(np.uint8),k=k)
    now=np.zeros((n,n,3),np.uint8); now[ys,xs]=out['now']; out['now']=now
    if save:
        os.makedirs(R+'st',exist_ok=True)
        for q in('g','E','Y','m','now','C'): a=out[q]; cv2.imwrite(f'{R}st/{i}_{j}_{q}.png',a,[cv2.IMWRITE_PNG_COMPRESSION,2])
    return out
if __name__=='__main__':
    t=time.time(); i,j=map(int,sys.argv[1:3]); o=run(i,j); print(i,j,o and o['k'],round(time.time()-t,1),'s')
