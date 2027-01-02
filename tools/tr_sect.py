# cross-section of every street block in the traffic area: curbs, parked sides, painted lane lines -> raw/traffic/sect.json
import os,json,glob,re,pickle,numpy as np,shapely
from shapely.geometry import LineString,Point
R='/home/user/sf/'; FULL=bool(os.environ.get('TR_FULL')); BX=(-1016,-430,640,900) if not FULL else (-1385,-1035,1690,1170); G=40
RD=shapely.from_wkb(pickle.load(open(R+'raw/street.pkl','rb'))[0]).intersection(shapely.box(BX[0]-80,BX[1]-80,BX[2]+80,BX[3]+80)); shapely.prepare(RD); ED=RD.boundary; shapely.prepare(ED)
S=[t for t in json.load(open(R+'site/data/meta.json'))['streets']]
cars=np.array([c[:3] for c in json.load(open(R+'site/data/street.json'))['cars']],float)
W=[];Y=[]
for f in glob.glob(R+'raw/st/*_paint.json'):
    i,j=map(int,re.findall(r'(\d+)_(\d+)_paint',f)[0]); x0,y0=-1400+i*200,-1050+j*200
    if x0+200<BX[0]-50 or x0>BX[2]+50 or y0+200<BX[1]-50 or y0>BX[3]+50: continue
    d=json.load(open(f))
    for k,o in(('white',W),('yel',Y)):
        for l in d[k]:
            p=np.array(l['p'],float)
            if len(p)>1:
                n=max(1,int(np.hypot(*np.diff(p,axis=0).T).sum()/.5)); q=np.array([LineString(p).interpolate(s/n,normalized=True).coords[0] for s in range(n+1)]); t=np.gradient(q,axis=0); o.append(np.c_[q,t/(np.hypot(*t.T)[:,None]+1e-9)])
W=np.vstack(W);Y=np.vstack(Y); print(len(S),len(W),len(Y))
out=[]
for k,t in enumerate(S):
    P=np.array(t[3],float).reshape(-1,2)/10; d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; L=d[-1]
    if L<8 or t[6] and False: continue
    u=np.arange(0,L+.01,2.); C=np.c_[np.interp(u,d,P[:,0]),np.interp(u,d,P[:,1])]
    if not ((C[:,0]>BX[0]-G)&(C[:,0]<BX[2]+G)&(C[:,1]>BX[1]-G)&(C[:,1]<BX[3]+G)).any(): continue
    T=np.gradient(C,axis=0); T/=np.hypot(*T.T)[:,None]+1e-9; N=np.c_[-T[:,1],T[:,0]]
    def prof(s):
        o=[]
        for c,n in zip(C,N):
            g=LineString([c,c+s*n*16]).intersection(ED); o.append(Point(c).distance(g) if not g.is_empty else np.nan) if RD.contains(Point(c)) else o.append(np.nan)
        return np.array(o)
    l,r=prof(1),prof(-1); mid=(u>min(14,L*.25))&(u<L-min(14,L*.25)); med=lambda a:float(np.nanmedian(a[mid])) if np.isfinite(a[mid]).any() else None
    def rel(Q,ang):   # offset (left +) and place along of points that run with the street
        tr=shapely.STRtree(shapely.points(Q[:,:2])) if 0 else None
        e=(Q[:,0]>C[:,0].min()-12)&(Q[:,0]<C[:,0].max()+12)&(Q[:,1]>C[:,1].min()-12)&(Q[:,1]<C[:,1].max()+12); Q=Q[e]
        if not len(Q): return np.zeros((0,3))
        D=((Q[:,None,:2]-C[None])**2).sum(2); i=D.argmin(1); v=Q[:,:2]-C[i]; of=(v*N[i]).sum(1); al=(v*T[i]).sum(1); ok=(np.abs(al)<1.5)
        if Q.shape[1]==4: cs=np.abs((Q[:,2:]*T[i]).sum(1)); ok&=cs>.985
        else: cs=np.abs(np.cos(Q[:,2]-np.arctan2(T[i,1],T[i,0])))
        return np.c_[of,u[i],cs][ok]
    def peaks(q):
        q=q[(q[:,1]>12)&(q[:,1]<L-12)]; o=[]
        if len(q)<6: return o
        h,e=np.histogram(q[:,0],np.arange(-14,14.01,.1)); h=np.convolve(h,np.ones(5),'same')
        while h.max()>=max(8,.1*(L-24)*2): i=h.argmax(); c=(e[i]+e[i+1])/2; o.append([round(float(q[np.abs(q[:,0]-c)<.3,0].mean()),2),int(h[i])]); h[max(0,i-9):i+10]=0
        return sorted(o)
    w,y=rel(W,1),rel(Y,1); c=rel(cars,0); lm,rm=med(l),med(r); pk=[]
    for s,b in((1,lm),(-1,rm)):
        z=c[(c[:,0]*s>0)&(c[:,0]*s<14)] if b else c[:0]; par=z[z[:,2]>.9]; an=z[z[:,2]<=.9]; pk.append([len(par),len(an),round(float(b-np.median(par[:,0]*s)),2) if len(par) else None])
    out.append(dict(i=k,n=t[0],ow=t[1],w=t[2],a=t[4],b=t[5],L=round(float(L),1),ped=t[6],tun=t[7],l=lm and round(lm,2),r=rm and round(rm,2),pk=pk,wl=peaks(w),yl=peaks(y)))
json.dump(out,open(R+('raw/traffic_full/' if FULL else 'raw/traffic/')+'sect.json','w'))
for o in out:
    if o['w']>=8: print(o['i'],o['n'][:14],'ow',o['ow'],'w',o['w'],'L',o['L'],'l/r',o['l'],o['r'],'pk',o['pk'],'W',o['wl'],'Y',o['yl'])
