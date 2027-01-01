# building shapes from the laser scan: every footprint is cut into the levels its roof really has -> raw/shapes.json
import json,sys,numpy as np,warnings
from multiprocessing import Pool
from scipy import ndimage as nd
from shapely.geometry import Polygon,MultiPolygon,shape
from shapely.affinity import affine_transform,rotate
from shapely.ops import unary_union
from rasterio.features import shapes as vec, rasterize
from rasterio.transform import Affine
warnings.filterwarnings('ignore')
G='/home/user/sf/raw/g/'; X0,Y1,R=-1400,1180,.25
D=np.load(G+'dsm.npy',mmap_mode='r'); T=np.load(G+'dtm.npy')
import shapely
from scipy.spatial import Delaunay
from pydelatin import Delatin
fix=lambda g: shapely.set_precision(g.buffer(0),.01).buffer(0)
def polys(g): return [q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>.5]
def dtm(x,y): return T[np.clip(((Y1-y)).astype(int),0,T.shape[0]-1),np.clip((x-X0).astype(int),0,T.shape[1]-1)]
def axis(P):
    c=np.array(P.exterior.coords); d=np.diff(c,axis=0); l=np.hypot(*d.T); a=np.arctan2(d[:,1],d[:,0]); k=np.arange(0,90,.5)*np.pi/180
    s=[(l*np.abs(np.cos(2*(a-t)))**24).sum() for t in k]; return k[int(np.argmax(s))]
def levels(z,amin):
    # peaks of the height histogram, by area
    lo,hi=z.min()-1,z.max()+1; n=int((hi-lo)/.2)+1; h=np.histogram(z,bins=n,range=(lo,lo+n*.2))[0].astype(float); s=nd.gaussian_filter1d(h,2); c=lo+(np.arange(n)+.5)*.2
    pk=[i for i in range(n) if s[i]>0 and s[i]==s[max(0,i-5):i+6].max()]; pk=[(c[i],h[max(0,i-3):i+4].sum()) for i in pk]; pk=[p for p in pk if p[1]*R*R>=amin]
    out=[]
    for v,a in pk:
        if out and v-out[-1][0]<1.1:
            if a>out[-1][1]: out[-1]=(v,a)
        else: out.append((v,a))
    while len(out)>14: j=min(range(len(out)),key=lambda j:out[j][1]); out.pop(j)
    return [v for v,_ in out]
def slopes(Z,m):
    # pixels lying on a tilted plane: windowed least squares over 2.25 m
    n=9; f=lambda a: nd.uniform_filter(a,n,mode='nearest'); h,w=Z.shape; v,u=np.mgrid[0:h,0:w]*R; z=Z-Z[m].mean(); z=z.astype(np.float64); u=u-u.mean(); v=v-v.mean(); k=(n*n-1)/12/n*n if 0 else R*R*(n*n-1)/12
    mz=f(z); a=(f(u*z)-f(u)*mz)/k; b=(f(v*z)-f(v)*mz)/k; res=np.sqrt(np.maximum(0,f(z*z)-mz*mz-(a*a+b*b)*k)); s=np.hypot(a,b)
    ok=(s>.17)&(s<3.2)&(res<.13+.05*s)&m
    raw=ok=nd.binary_opening(ok,np.ones((3,3))); ok=nd.binary_dilation(ok,iterations=4)&m; sq=np.ones((9,9)); ok=nd.binary_closing(np.pad(ok,10),sq)[10:-10,10:-10]&m; ok=nd.binary_opening(ok,np.ones((7,7)))
    lab,q=nd.label(ok)
    if not q: return ok
    ids=range(1,q+1); c=nd.sum(ok,lab,ids)*R*R; fr=nd.mean(raw,lab,ids); rg=np.array([np.subtract(*np.percentile(Z[lab==i],[95,5])) for i in ids]); return np.isin(lab,1+np.where((c>max(28,.03*m.sum()*R*R))&(fr>.5)&(rg>1.1))[0])
def tin(Z,M,A):
    # a light mesh over a sloping roof, with its rim, in the building's own frame
    out=[]; Zs=nd.gaussian_filter(nd.median_filter(Z,5),1.)
    for s,_ in vec(M.astype(np.uint8),mask=M,transform=A):
        P=fix(shape(s).simplify(.45)); 
        for q in polys(P):
            q=Polygon(q.exterior,[r for r in q.interiors if Polygon(r).area>6])
            if q.area<15: continue
            r0,c0=int((A.f-q.bounds[3])/R),int((q.bounds[0]-A.c)/R); r1,c1=int((A.f-q.bounds[1])/R)+1,int((q.bounds[2]-A.c)/R)+1; r0=max(0,r0);c0=max(0,c0); S=Zs[r0:r1+1,c0:c1+1]
            if min(S.shape)<4: continue
            sm=M[r0:r1+1,c0:c1+1]; e_=nd.binary_erosion(sm,iterations=3); e_=e_ if e_.sum()>30 else sm; ix=nd.distance_transform_edt(~e_,return_distances=False,return_indices=True); S=S[tuple(ix)].astype(np.float32)
            t=Delatin(S,max_error=.28,max_points=1500); V=t.vertices[:,:2]; X=A.c+(c0+V[:,0]+.5)*R; Y=A.f-(r0+V[:,1]+.5)*R
            inn=shapely.contains_xy(q.buffer(-.45),X,Y); pts=[[a,b] for a,b in zip(X[inn],Y[inn])]; seg=[]
            for ring in [q.exterior]+list(q.interiors):
                c=[]; e=np.array(ring.coords)
                for a,b in zip(e[:-1],e[1:]):
                    k=max(1,int(np.hypot(*(b-a))/1.1)); c+=[a+(b-a)*i/k for i in range(k)]
                o=len(pts); pts+=[list(p) for p in c]; seg+=[[o+i,o+(i+1)%len(c)] for i in range(len(c))]
            V=np.unique(np.round(np.array(pts),3),axis=0); F=Delaunay(V).simplices; C=V[F].mean(1); F=F[shapely.contains_xy(q,C[:,0],C[:,1])]; e1=V[F[:,1]]-V[F[:,0]]; e2=V[F[:,2]]-V[F[:,0]]; cr=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; F=F[np.abs(cr)>.02]; cr=cr[np.abs(cr)>.02]; F[cr<0]=F[cr<0][:,::-1]
            if not len(F): continue
            zz=S[np.clip(((A.f-V[:,1])/R-r0).astype(int),0,S.shape[0]-1),np.clip(((V[:,0]-A.c)/R-c0).astype(int),0,S.shape[1]-1)]
            out.append((q,np.c_[V,zz],F,float(np.percentile(S[sm],1))))
    return out
def build(P,keep=None):
    P=P.buffer(0); P=max(polys(P),key=lambda q:q.area); th=axis(P); c=P.centroid; ct,st=np.cos(th),np.sin(th)
    Q=affine_transform(P,[ct,st,-st,ct,-(c.x*ct+c.y*st),c.x*st-c.y*ct]); x0,y0,x1,y1=Q.bounds; w,h=int((x1-x0)/R)+3,int((y1-y0)/R)+3; A=Affine(R,0,x0-R,0,-R,y1+R)
    u,v=np.meshgrid(x0-R+(np.arange(w)+.5)*R,y1+R-(np.arange(h)+.5)*R); x=c.x+u*ct-v*st; y=c.y+u*st+v*ct
    j=np.clip(((x-X0)/R).astype(int),0,D.shape[1]-1); i=np.clip(((Y1-y)/R).astype(int),0,D.shape[0]-1); Z=np.asarray(D[i.min():i.max()+1,j.min():j.max()+1])[i-i.min(),j-j.min()]
    b=np.array([P.exterior.interpolate(t,normalized=True).coords[0] for t in np.linspace(0,1,24,endpoint=False)]); g=float(np.median(dtm(b[:,0],b[:,1])))
    m=rasterize([(Q,1)],out_shape=(h,w),transform=A,fill=0,dtype=np.uint8)>0; inn=nd.binary_erosion(m,iterations=2) if m.sum()>500 else m
    if inn.sum()<16: return g,[],0,[]
    if keep: Z=np.where(Z>g+keep,g,Z)
    # outside the wall line the roof edge value carries on, so walls stay on the footprint
    idx=nd.distance_transform_edt(~inn,return_distances=False,return_indices=True); Z=Z[tuple(idx)]; Z=nd.median_filter(Z,5)
    area=m.sum()*R*R; TN=[]
    SL=slopes(Z,m)&(Z>g+2.5)
    if SL.any():
        TN=tin(Z,SL,A); Z=Z.copy()
        for q,V,F,t0 in TN: Z[(rasterize([(q,1)],out_shape=(h,w),transform=A,fill=0,dtype=np.uint8)>0)&m]=t0
    L=levels(Z[inn],max(5,.0025*area)); 
    if not L: L=[float(np.median(Z[inn]))]
    out=[]; prev=None; mod=np.full(Z.shape,g)
    for k,z in enumerate(L):
        if z<g+2 : continue
        lo=max([g]+[q for q in L[:k]]); cut=(lo+z)/2 if k else -1e9
        if k and lo<g+2: cut=min(cut,g+2.2) if z>g+4 else cut
        M=(Z>cut)&m
        sq=np.ones((5,5),bool)
        if min(M.shape)>14: M=nd.binary_closing(np.pad(M,6),sq)[6:-6,6:-6]&m; M=nd.binary_opening(M,sq)
        lab,n=nd.label(M); 
        if n: s=nd.sum(M,lab,range(1,n+1)); M=np.isin(lab,1+np.where(s*R*R>=5)[0])
        lab,n=nd.label(~M&m); 
        if n: s=nd.sum(np.ones(M.shape),lab,range(1,n+1)); M|=np.isin(lab,1+np.where(s*R*R<5)[0])
        if not M.any(): continue
        S=unary_union([shape(s).simplify(.42) for s,vv in vec(M.astype(np.uint8),mask=M,transform=A)]).buffer(0)
        base=prev if prev is not None else Q
        S=fix(S); base=fix(base); N=base.difference(S).buffer(-.5,join_style=2).buffer(.5,join_style=2,mitre_limit=2); S=base.difference(N) if N.area>.02*base.area or N.area>6 else base
        S=S.buffer(-.35,join_style=2).buffer(.35,join_style=2,mitre_limit=2).intersection(base).simplify(.15); S=MultiPolygon(polys(S)) 
        S=MultiPolygon([Polygon(q.exterior,[r for r in q.interiors if Polygon(r).area>4]) for q in S.geoms if q.area>4]).buffer(0)
        if S.is_empty: continue
        r=rasterize([(S,1)],out_shape=(h,w),transform=A,fill=0,dtype=np.uint8)>0; top=float(np.median(Z[r&(Z>cut)])) if (r&(Z>cut)).any() else z
        nxt=[q for q in L if q>z]; own=r&(Z>cut)&((Z<(z+nxt[0])/2) if nxt else True); top=float(np.median(Z[own])) if own.sum()>10 else z
        if out and abs(out[-1][0]-top)<.6 : continue
        out.append((top,S)); prev=S; mod[r]=top
    res=float(np.sqrt(np.mean((mod-Z)[inn]**2)))
    back=lambda s: affine_transform(s,[ct,-st,st,ct,c.x,c.y])
    TT=[]
    for q,V,F,t0 in TN:
        u,v=V[:,0].copy(),V[:,1].copy(); W=np.c_[c.x+u*ct-v*st,c.y+u*st+v*ct,V[:,2]]
        # the rim: edges used once, with the roof below them
        E={}; 
        for f in F:
            for a,b in((f[0],f[1]),(f[1],f[2]),(f[2],f[0])): E[(a,b)]=1
        rim=[(int(a),int(b)) for a,b in E if (b,a) not in E]; TT.append((W,F,t0,rim))
    return g,[(t,back(s)) for t,s in out],res,TT
def one(a):
    k,p,keep=a
    try: g,L,res,TT=build(Polygon(p),keep)
    except Exception as e: return k,0,None,str(e)
    q=lambda r:np.round(np.array(r.coords)[:-1]*10).astype(int).ravel().tolist()
    return k,round(g,1),[[round(t-g,1),[[q(z.exterior)]+[q(i) for i in z.interiors] for z in polys(s)]] for t,s in L],round(res,2),[[round(t0-g,1),np.round((V-[0,0,g])*[10,10,10]).astype(int).ravel().tolist(),F.ravel().tolist(),[i for e in rim for i in e]] for V,F,t0,rim in TT]
if __name__=='__main__':
    B=json.load(open('/home/user/sf/site/data/buildings.json')); J=[(b[0],np.array(b[16]).reshape(-1,2)/10,None) for b in B if len(b[16])>5]
    if len(sys.argv)>1: s=set(map(int,sys.argv[1].split(','))); J=[j for j in J if j[0] in s]
    with Pool(4) as p: O=p.map(one,J,chunksize=40)
    bad=[o for o in O if o[2] is None]; print(len(O),'bad',bad[:5]); O={o[0]:o[1:] for o in O if o[2] is not None}
    json.dump(O,open('/home/user/sf/raw/shapes.json','w'),separators=(',',':')); r=np.array([o[2] for o in O.values()]); print('roofs',sum(len(o[3]) for o in O.values()),'of',sum(1 for o in O.values() if o[3]),'tris',sum(len(t[2])//3 for o in O.values() for t in o[3])); print('levels',np.bincount([len(o[1]) for o in O.values()]),'polys',sum(len(l[1]) for o in O.values() for l in o[1]),'pts',sum(len(q)//2 for o in O.values() for l in o[1] for z in l[1] for q in z),'res',np.percentile(r,[50,75,90,95,99]),len(json.dumps(O))/1e6,'MB')
