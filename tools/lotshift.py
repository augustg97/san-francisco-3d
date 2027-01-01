# the city's parcel and curb layers sit up to a few metres off the building footprints (which match the scan and the aerials): find each block's shift
import json,numpy as np,pickle,shapely
from scipy.ndimage import distance_transform_edt
from shapely.geometry import Polygon
road,walk,lots,land=[shapely.from_wkb(b) for b in pickle.load(open('/home/user/sf/raw/street_est.pkl','rb'))]
def pts(gs,step=.4):
    P=[]
    for g in gs:
        c=np.array(g.exterior.coords)
        for a,b in zip(c[:-1],c[1:]):
            l=np.hypot(*(b-a))
            if l<3: continue
            k=int(l/step); t=(np.arange(k)+.5)/k; P.append(a+(b-a)*t[:,None])
    return np.vstack(P) if P else np.zeros((0,2))
R=json.load(open('/home/user/sf/raw/rows.json')); FP=[Polygon(np.array(r[16]).reshape(-1,2)/10).buffer(0) for r in R]; FP=[g for g in FP if g.geom_type=='Polygon' and g.area>40]
W=shapely.union_all([g.buffer(.4) for g in FP]).buffer(-.4); B=pts(getattr(W,'geoms',[W]))
X0,Y0,X1,Y1=-1450,-1100,1750,1230; s=.2; H,Wd=int((Y1-Y0)/s),int((X1-X0)/s); m=np.ones((H,Wd),bool); k=((B-[X0,Y0])/s).astype(int); ok=(k>=0).all(1)&(k[:,0]<Wd)&(k[:,1]<H); m[k[ok,1],k[ok,0]]=0; D=distance_transform_edt(m).astype(np.float32)*s; E=np.exp(-(D/.55)**2)
def at(P): q=((P-[X0,Y0])/s).astype(int); return E[np.clip(q[:,1],0,H-1),np.clip(q[:,0],0,Wd-1)]
G=np.arange(-6,6.01,.2); GX,GY=np.meshgrid(G,G)
def grid(P,prior=None,w=.0):
    S=np.array([[at(P+[a,b]).mean() for a in G] for b in G])
    if prior is not None: S=S-w*np.minimum(((GX-prior[0])**2+(GY-prior[1])**2),25)
    j,i=np.unravel_index(S.argmax(),S.shape); return np.array([G[i],G[j]]),S[j,i]-np.median(S),S
bl=[g for g in lots.geoms if g.area>200]; C=np.array([g.centroid.coords[0] for g in bl]); Ps=[pts([g]) for g in bl]; Ps=[p[::max(1,len(p)//500)] for p in Ps]
T=[grid(p) if len(p)>40 else (np.zeros(2),0,None) for p in Ps]; d=np.array([t[0] for t in T]); q=np.array([t[1] for t in T]); L=np.array([len(p) for p in Ps])
good=(q>.22)&(L>150)&(np.hypot(*(d-[-.8,1.2]).T)<5)
for it in range(3):                                   # neighbours give the starting guess, each block then settles on its own fronts
    out=[]
    for i in range(len(bl)):
        r=np.hypot(*(C-C[i]).T); w=np.exp(-(r/170)**2)*good*q*(np.arange(len(bl))!=i); o=np.argsort(r)[:40]; o=o[w[o]>0]
        out.append(np.array([np.median(np.repeat(d[o,k],np.maximum(1,(w[o]*20).astype(int)))) for k in(0,1)]) if len(o) else np.array([-.8,1.2]))
    pr=np.array(out); nd=[]
    for i in range(len(bl)):
        S=T[i][2]
        if S is None: nd.append(pr[i]); continue
        S=S-.012*np.minimum((GX-pr[i,0])**2+(GY-pr[i,1])**2,25); j,k=np.unravel_index(S.argmax(),S.shape); nd.append(np.array([G[k],G[j]]))
    d=np.array(nd)
print('blocks',len(bl),'good',good.sum(),'median',np.median(d,0),'p5/p95',np.percentile(d,[5,95],0).round(1).tolist())
for i in range(len(bl)):
    if abs(C[i,0]+914)<130 and abs(C[i,1]-168)<110: print(C[i].round(),d[i].round(1),'prior',pr[i].round(1),round(float(q[i]),2),round(bl[i].area))
pickle.dump([(shapely.to_wkb(g),d[i].tolist()) for i,g in enumerate(bl)],open('/home/user/sf/raw/lotshift.pkl','wb'))
