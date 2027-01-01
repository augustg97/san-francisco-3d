# each block side gets its own offset to its building fronts; warp(g) moves parcel/curb geometry by the offsets of the nearby sides
import numpy as np,pickle,shapely,json
from scipy.spatial import cKDTree
def sides(E_at,blocks):
    S=[]
    for wkb,d in blocks:
        g=shapely.from_wkb(wkb).simplify(1.2); c=np.array(g.exterior.coords); d=np.array(d)
        if not g.exterior.is_ccw: c=c[::-1]
        for a,b in zip(c[:-1],c[1:]):
            l=np.hypot(*(b-a))
            if l<14: continue
            t=(b-a)/l; n=np.array([t[1],-t[0]])
            for k in range(max(1,round(l/55))):          # long sides in pieces
                K=max(1,round(l/55)); p0,p1=a+(b-a)*k/K,a+(b-a)*(k+1)/K; P=p0+(p1-p0)*np.linspace(0,1,120)[:,None]; o=np.arange(-7,7.01,.1); pr=float(d@n)
                v=np.array([E_at(P+n*q).mean() for q in o]); v=np.convolve(v,[.25,.5,.25],'same'); s=v-.008*np.minimum((o-pr)**2,20); i=s[2:-2].argmax()+2; S.append([*((p0+p1)/2),*n,o[i],v[i],pr,l/K,*p0,*p1])
    return np.array(S)
_S=None
def warp(g):
    global _S
    if _S is None: _S=np.array(json.load(open('/home/user/sf/raw/lotsides.json')))
    S=_S; 
    def f(p):
        p=np.asarray(p,float)[:,:2]; out=p.copy()
        for i in range(0,len(p),20000):
            q=p[i:i+20000]; T=cKDTree(S[:,:2]); D,J=T.query(q,k=18); A=S[J]; a=A[...,8:10]; b=A[...,10:12]; u=((q[:,None]-a)*(b-a)).sum(-1)/((b-a)**2).sum(-1); r=np.hypot(*np.moveaxis(q[:,None]-(a+(b-a)*np.clip(u,0,1)[...,None]),-1,0))
            w=np.clip((A[...,5]-.12)/.3,.03,1)/(1+(r/7)**2)**1.5; n=A[...,2:4]; o=A[...,4]; pr=np.array([-.8,1.2]); lam=.02
            M=np.einsum('ij,ijk,ijl->ikl',w,n,n)+lam*np.eye(2); y=np.einsum('ij,ijk->ik',w*o,n)+lam*pr; out[i:i+20000]=q+np.linalg.solve(M,y[...,None])[...,0]
        return out
    return shapely.transform(g,f)
if __name__=='__main__':
    from shapely.geometry import Polygon; from scipy.ndimage import distance_transform_edt
    exec(open('/home/user/sf/tools/lotshift.py').read().split("G=np.arange")[0].split('road,walk')[0]); 
    src=open('/home/user/sf/tools/lotshift.py').read(); exec(src[src.index('def pts'):src.index('G=np.arange')])
    S=sides(at,pickle.load(open('/home/user/sf/raw/lotshift.pkl','rb'))); json.dump(np.round(S,3).tolist(),open('/home/user/sf/raw/lotsides.json','w'))
    print(len(S),'offset minus block',np.percentile(S[:,4]-S[:,6],[5,25,50,75,95]).round(2),'match',np.percentile(S[:,5],[5,25,50,75]).round(2))
    for r in S:
        if abs(r[0]+914)<60 and abs(r[1]-166)<60: print(r[:8].round(2))
