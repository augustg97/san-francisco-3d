# upright posts in the laser scan along the streets -> raw/st_poles.npy: x,y,height,arm dx,arm dy,arm length,score,crown,road distance
import numpy as np,cv2,pickle,shapely,sys,time
from scipy import ndimage as N
R='/home/user/sf/raw/'; from scipy.spatial import cKDTree; c=.25; B=[.5,1.2,2,2.8,3.6,4.4,5.4,6.4,7.4,8.4,9.6,11,13]; k3=np.ones((3,3),np.uint8); box=lambda a,n:cv2.boxFilter(a.astype(np.float32),-1,(n,n),normalize=False)
ST=[shapely.from_wkb(b) for b in pickle.load(open(R+'street.pkl','rb'))]
def BAND(X0,Y0,n):   # the strip from 0.7 m on the road side of the kerb to 1.9 m behind it
    r=np.zeros((n,n),np.uint8); g=ST[0].intersection(shapely.box(X0-5,Y0-5,X0+n*c+5,Y0+n*c+5)); f=lambda q:np.round((np.array(q)[:,:2]-[X0,Y0])*16/c-8).astype(np.int32)
    for q in getattr(g,'geoms',[g]):
        if q.geom_type=='Polygon' and q.area>.01: t=np.zeros((n,n),np.uint8); cv2.fillPoly(t,[f(q.exterior.coords)]+[f(h.coords) for h in q.interiors],1,shift=4); r|=t
    return ((cv2.distanceTransform(1-r,cv2.DIST_L2,5)*c<1.9)&(cv2.distanceTransform(r,cv2.DIST_L2,5)*c<.7)).astype(np.uint8)
def block(P,X0,Y0,S):
    X0-=5;Y0-=5; n=int((S+10)/c); ix=((P[:,0]-X0)/c).astype(int); iy=((P[:,1]-Y0)/c).astype(int); ib=np.digitize(P[:,2],B)-1; ok=(ib>=0)&(ib<len(B)-1); sh=(len(B)-1,n,n); G=np.bincount(np.ravel_multi_index((ib[ok],iy[ok],ix[ok]),sh),minlength=np.prod(sh)).reshape(sh)
    ring=np.zeros((n,n),np.float32); hit=[]
    for b in range(sh[0]):
        o=(G[b]>0).astype(np.uint8); near=cv2.dilate(o,k3); hit.append(near)
        if b<8: ring+=(box(o,9)-box(o,3))*near
    hit=np.stack(hit); lowc=hit[1:7].sum(0); cur=np.zeros((n,n),int); gap=np.full((n,n),-2,int); alive=np.ones((n,n),bool)
    for b in range(sh[0]): h=hit[b]>0; gap=np.where(h,0,gap+1); alive&=gap<2; cur+=(alive&h)
    cnt=box(G[:9].sum(0),3); m=cv2.resize(BAND(X0,Y0,n),(n,n)); sc=np.where((m>0)&(lowc>=2)&(cur>=2),cur*3+np.minimum(cnt,60)*.1-ring/np.maximum(cur,1)*1.6,0).astype(np.float32); yy,xx=np.where((sc>=cv2.dilate(sc,np.ones((7,7),np.uint8))-1e-4)&(sc>3.2))
    if not len(yy): return []
    T=cKDTree(P[:,:2])
    C=np.c_[X0+(xx+.5)*c,Y0+(yy+.5)*c]; out=[]
    for (cx,cy) in C:
        if not(X0+5<=cx<X0+5+S and Y0+5<=cy<Y0+5+S): continue
        q=P[T.query_ball_point((cx,cy),3.4)]
        d=np.hypot(q[:,0]-cx,q[:,1]-cy); s=q[(d<.45)&(q[:,2]>.6)]
        if len(s)<6: continue
        m=np.median(s[:,:2],0); d=np.hypot(*(q[:,:2]-m).T); s=q[d<.3]
        if len(s)<6: continue
        z=np.sort(s[:,2]); z=z[z>.5]; g=np.where(np.diff(z)>1.9)[0]; h=z[g[0]] if len(g) else z[-1]
        if h<1.9: continue
        core=(d<.3)&(q[:,2]<h); lev=np.unique((q[core&(q[:,2]>1.8),2]/.5).astype(int)); fill=len(lev)/max(1,(h-1.8)/.5); around=((d>.5)&(d<1.4)&(q[:,2]>1.4)&(q[:,2]<min(h,6))).sum(); a=q[(d>.5)&(q[:,2]>h-1.5)&(q[:,2]<h+1.6)]; crown=((d>.6)&(d<2.2)&(q[:,2]>3)).sum(); arm=(0,0,0)
        if 2<len(a):
            v=a[:,:2]-m; r=np.hypot(*v.T); u=(v/r[:,None]).mean(0); arm=(*(u if np.hypot(*u)>.6 else (0,0)),np.percentile(r,92))
        out.append([*m,h,*arm,fill,around,crown,len(s)])
    return out
if __name__=='__main__':
    from multiprocessing import Pool; t0=time.time(); S=250; bl={}
    for k in range(3):
        P=np.load(f'{R}st_pts_{k}.npy',mmap_mode='r')
        for a in range(0,len(P),4000000):
            q=np.array(P[a:a+4000000,:3]); q=q[(q[:,2]>.5)&(q[:,2]<13)]; g=((q[:,0]+1400)//S).astype(int)*100+((q[:,1]+1050)//S).astype(int); o=np.argsort(g,kind='stable'); q=q[o]; g=g[o]; u,f=np.unique(g,return_index=True)
            for v,x,y in zip(u,f,np.r_[f[1:],len(g)]): bl.setdefault(int(v),[]).append(q[x:y])
    print('read',round(time.time()-t0,1))
    jobs=[(np.concatenate(v),-1400+k//100*S,-1050+k%100*S,S) for k,v in bl.items()]; del bl
    with Pool(3) as p: out=[r for l in p.starmap(block,jobs,1) for r in l]
    out=np.array(out); o=np.argsort(-out[:,6]*np.minimum(out[:,2],6)); T2=cKDTree(out[:,:2]); dead=np.zeros(len(out),bool); keep=[]
    for i in o:
        if dead[i]: continue
        keep.append(i); dead[T2.query_ball_point(out[i,:2],.8)]=True
    out=out[keep]; np.save(R+'st_poles.npy',out); print(len(out),round(time.time()-t0,1))
