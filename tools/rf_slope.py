# sloping roofs as true planes: the scan's mesh of each pitched roof is taken apart into flat faces that meet in straight ridges, hips and valleys -> site/real/shape.json
# starts from raw/shape-before-planes.json (what pack_shapes.py wrote). rf_slope.py [row,row..]  (with rows: only reports)
import sys,json,gzip,base64,time,math; sys.path.insert(0,'/home/user/sf/tools'); import numpy as np,shapely,warnings; from scipy import ndimage as nd; from shapely.geometry import Polygon,LineString,Point; from shapely.ops import unary_union; from rasterio.features import shapes as vec,rasterize; from rasterio.transform import Affine; from multiprocessing import Pool; import shapes as SH
warnings.filterwarnings('ignore'); R=.25; SRC='/home/user/sf/raw/shape-before-planes.json'; DST='/home/user/sf/site/real/shape.json'; KEEP={1835,5561,5254}
def read():
    j=json.load(open(SRC)); u=np.frombuffer(gzip.decompress(base64.b64decode(j['z'])),np.uint8); n=j['n']; a=(u[:n].astype(np.uint16)|u[n:].astype(np.uint16)<<8).astype(np.int16).astype(int).tolist(); i=0; out=[]
    while i<n:
        s=i; row=a[i]; i+=1; i+=1+a[i]*7; k=a[i]; i+=1
        for _ in range(k):
            m=a[i+1]; i+=2
            for _ in range(m): i+=1+a[i]*2
        head=a[s:i]; k=a[i]; i+=1; T=[]
        for _ in range(k):
            y0=a[i]; v=a[i+1]; V=np.array(a[i+2:i+2+v*3]).reshape(-1,3); i+=2+v*3; f=a[i]; F=np.array(a[i+1:i+1+f*3]).reshape(-1,3); i+=1+f*3; e=a[i]; E=np.array(a[i+1:i+1+e*2]).reshape(-1,2); i+=1+e*2; T.append((y0,V,F,E))
        out.append((row,head,T))
    return j,out
def planes(Z,m,rng):
    "flat faces by repeated random tries; each a,b,c with z=a*u+b*v+c"
    h,w=Z.shape; v,u=np.mgrid[:h,:w]*R; n=7; f=lambda a:nd.uniform_filter(a,n,mode='nearest'); z=Z-Z[m].mean(); mu=(n*n-1)/12*R*R; mz=f(z); ga=(f(u*z)-f(u)*mz)/mu; gb=(f(v*z)-f(v)*mz)/mu; res=np.sqrt(np.maximum(0,f(z*z)-mz*mz-(ga*ga+gb*gb)*mu)); good=m&(res<.14+.06*np.hypot(ga,gb))&nd.binary_erosion(m,iterations=2); free=good.copy(); out=[]; total=m.sum()
    while len(out)<40 and free.sum()>max(50,.01*total):
        y,x=np.nonzero(free); best=(0,None)
        for q in rng.choice(len(y),min(70,len(y)),replace=False):
            a,b=ga[y[q],x[q]],gb[y[q],x[q]]; c=Z[y[q],x[q]]-a*u[y[q],x[q]]-b*v[y[q],x[q]]; d=(np.abs(a*u[y,x]+b*v[y,x]+c-Z[y,x])<.16)&(np.hypot(ga[y,x]-a,gb[y,x]-b)<.22); s=d.sum()
            if s>best[0]: best=(s,d)
        if best[0]<40: break
        d=best[1]
        for _ in range(3):
            A=np.c_[u[y,x][d],v[y,x][d],np.ones(d.sum())]; co=np.linalg.lstsq(A,Z[y,x][d],rcond=None)[0]; e=np.abs(co[0]*u[y,x]+co[1]*v[y,x]+co[2]-Z[y,x]); d=(e<.17)&(np.hypot(ga[y,x]-co[0],gb[y,x]-co[1])<.25)
            if d.sum()<40: break
        if d.sum()<40: free[y[best[1]],x[best[1]]]=0; continue
        k=np.zeros_like(m); k[y[d],x[d]]=1; lb,q=nd.label(nd.binary_closing(np.pad(k,3),np.ones((5,5)))[3:-3,3:-3]); sz=nd.sum(k,lb,range(1,q+1)); ok=np.isin(lb,1+np.nonzero(sz>=40)[0])&k
        free&=~k
        if ok.sum()>=40: out.append((co,ok))
    return out,(u,v)
def face(row,t,rng):
    y0,V,F,E=t; P=V/10.; q=unary_union([Polygon(P[f][:,:2]).buffer(.004,join_style=2) for f in F]).buffer(-.004,join_style=2); q=max(SH.polys(q),key=lambda g:g.area); 
    if q.area<12: return None
    q=Polygon(q.exterior,[r for r in q.interiors if Polygon(r).area>3]).simplify(.06); th=SH.axis(q); c=q.centroid; ct,st=math.cos(th),math.sin(th); fw=lambda x,y:((x-c.x)*ct+(y-c.y)*st,-(x-c.x)*st+(y-c.y)*ct); bk=lambda u,v:(c.x+u*ct-v*st,c.y+u*st+v*ct)
    Q=shapely.transform(q,lambda a:np.c_[fw(a[:,0],a[:,1])]); x0,b0,x1,b1=Q.bounds; x0-=1;b0-=1; w,h=int((x1-x0)/R)+5,int((b1-b0)/R)+5; A=Affine(R,0,x0,0,R,b0); m=rasterize([(Q,1)],out_shape=(h,w),transform=A,fill=0,dtype=np.uint8)>0
    vv,uu=np.mgrid[:h,:w]; uu=x0+(uu+.5)*R; vv=b0+(vv+.5)*R; x,y=bk(uu,vv); Z=nd.map_coordinates(DS(x,y),[((SH.Y1-y)/R-.5)-ORG[0],((x-SH.X0)/R-.5)-ORG[1]],order=1,mode='nearest').astype(float); Z=nd.median_filter(Z,3)
    in_=nd.binary_erosion(m,iterations=2); in_=in_ if in_.sum()>60 else m; ix=nd.distance_transform_edt(~in_,return_distances=False,return_indices=True); Z=Z[tuple(ix)]
    L,(U,W)=planes(Z,m,rng)
    if not L: return None
    C=[]
    for co,ok in L: near=nd.distance_transform_edt(~ok)*R; e=np.minimum(np.abs(co[0]*U+co[1]*W+co[2]-Z),.7); C.append(nd.uniform_filter(np.where(near<4,e+.02*near,.7+.1*near),5,mode='nearest'))
    C=np.array(C); lab=C.argmin(0)
    for _ in range(3): # crumbs join the neighbour that fits best
        ch=0
        for k in range(len(L)):
            lb,n=nd.label(lab==k)
            if not n: continue
            sz=nd.sum(np.ones_like(Z),lb,range(1,n+1))*R*R
            for j in np.nonzero(sz<4)[0]:
                g=lb==j+1; ring=nd.binary_dilation(g)&~g; nb=np.unique(lab[ring]); nb=nb[nb!=k]
                if len(nb): lab[g]=nb[np.argmin([C[b][g].mean() for b in nb])]; ch=1
        if not ch: break
    H=np.zeros_like(Z)
    for k,(co,_) in enumerate(L): g=lab==k; H[g]=(co[0]*U+co[1]*W+co[2])[g]
    d=np.abs(H-Z)[in_]; fit=(d<.3).mean()
    if fit<.72: return None
    ids=[k for k in range(len(L)) if (lab==k).any()]; G=[]; GK=[]
    for s,k in vec(lab.astype(np.int16),transform=A,connectivity=4): G.append(shape_(s)); GK.append(int(k))
    G=list(shapely.coverage_simplify(np.array(G),.55)); pc={k:(L[k][0][0],L[k][0][1],L[k][0][2]-L[k][0][0]*(x0+.5*R)-L[k][0][1]*(b0+.5*R)) for k in ids}; zat=lambda k,p:pc[k][0]*p[0]+pc[k][1]*p[1]+pc[k][2]
    # boundary points slide to where their faces truly meet
    at={}
    for g,k in zip(G,GK):
        for r in[g.exterior]+list(g.interiors):
            for p in r.coords[:-1]: at.setdefault((round(p[0],3),round(p[1],3)),set()).add(k)
    mv={}
    for p,ks in at.items():
        ks=sorted(ks)
        if len(ks)<2: continue
        M=[];B=[]
        for a in ks[1:]: A0,A1=pc[ks[0]],pc[a]; n=math.hypot(A0[0]-A1[0],A0[1]-A1[1]); 
        rows=[(pc[ks[0]][0]-pc[a][0],pc[ks[0]][1]-pc[a][1],pc[a][2]-pc[ks[0]][2]) for a in ks[1:]]; M=np.array([r[:2] for r in rows]); B=np.array([r[2] for r in rows])-M@np.array(p); s=np.linalg.lstsq(M,B,rcond=.15)[0]
        if np.hypot(*s)<.9: mv[p]=(round(p[0]+s[0],3),round(p[1]+s[1],3))
    def shift(r): 
        o=[]
        for p in r.coords[:-1]:
            p=(round(p[0],3),round(p[1],3)); p=mv.get(p,p)
            if not o or math.hypot(o[-1][0]-p[0],o[-1][1]-p[1])>.02: o.append(p)
        return o
    N=[]
    for g,k in zip(G,GK):
        e=shift(g.exterior)
        if len(e)<3: continue
        n=Polygon(e,[s for s in map(shift,g.interiors) if len(s)>2])
        if not n.is_valid: n=g
        n=shapely.set_precision(n.intersection(Q.buffer(0)),.05)
        for z in SH.polys(n): N.append((z,k))
    un=unary_union([n for n,_ in N]); gap=Q.difference(un).area; over=sum(n.area for n,_ in N)-un.area
    if gap>.03*Q.area+.5 or over>.03*Q.area+.5: # fall back to the faces as first drawn
        N=[(z,k) for g,k in zip(G,GK) for z in SH.polys(shapely.set_precision(g.intersection(Q),.05))]
    # every corner that lies on a neighbour's side becomes a corner there too, so no cracks open
    pts=np.array(sorted({(round(p[0],2),round(p[1],2)) for n,_ in N for r in[n.exterior]+list(n.interiors) for p in r.coords[:-1]})); tr=shapely.STRtree(shapely.points(pts))
    def dense(r):
        o=[]; c_=[(round(p[0],2),round(p[1],2)) for p in r.coords]
        for a,b in zip(c_[:-1],c_[1:]):
            s=LineString([a,b]); o.append(a); j=[i for i in tr.query(s.buffer(.07)) if s.distance(Point(pts[i]))<.06 and tuple(pts[i])!=a and tuple(pts[i])!=b]; o+=[tuple(pts[i]) for i in sorted(j,key=lambda i:math.hypot(pts[i][0]-a[0],pts[i][1]-a[1])) if .05<s.project(Point(pts[i]))<s.length-.05]
        return o
    VV=[];VI={};FF=[];use={}; hs={}; fc=[]
    for n,k in N:
        g=Polygon(dense(n.exterior),[dense(r) for r in n.interiors])
        if not g.is_valid: g=n
        T_=[x for x in shapely.constrained_delaunay_triangles(g).geoms if x.area>.01]
        for t_ in T_:
            p=[(round(a,2),round(b,2)) for a,b in list(t_.exterior.coords)[:3]]; p=p if (p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[1][1]-p[0][1])*(p[2][0]-p[0][0])>0 else p[::-1]; fc.append((p,k))
            for a in p: hs.setdefault(a,{})[k]=zat(k,a)
    def hgt(p,k): # faces that nearly meet share one height
        v=hs[p][k]; o=[z for z in hs[p].values() if abs(z-v)<.45]; return float(np.mean(o))
    for p,k in fc: FF.append([ (a,round(hgt(a,k),2)) for a in p])
    out=[]; 
    def vid(a,z): key=(a,z); 
    def vid(a,z):
        x_,y_=bk(*a); key=(round(x_*10),round(y_*10),round(z*10))
        if key not in VI: VI[key]=len(VV); VV.append(key)
        return VI[key]
    edges={}
    for f in FF:
        I=[vid(*q_) for q_ in f]
        if len(set(I))<3: continue
        out.append(I)
        for (a,za),(b,zb) in zip(f,f[1:]+f[:1]): edges.setdefault((a,b),[]).append((za,zb))
    rim=[]; bd=Q.boundary
    for (a,b),z in edges.items():
        o=edges.get((b,a)); za,zb=z[0]
        if o: 
            oa,ob=o[0][1],o[0][0]
            if za+zb>oa+ob+.12: # a step between two faces: a small upright wall
                A_,B_,C_,D_=vid(a,za),vid(b,zb),vid(b,ob),vid(a,oa); out+=[t_ for t_ in([A_,D_,B_],[B_,D_,C_]) if len(set(t_))==3]
        elif bd.distance(Point((a[0]+b[0])/2,(a[1]+b[1])/2))<.3: rim.append((vid(a,za),vid(b,zb)))
    rim=[r for r in rim if r[0]!=r[1]]
    V_=np.array(VV); y=min(y0,int(np.percentile(V_[:,2],1))) if len(V_) else y0
    return y,V_,np.array(out),np.array(rim),fit,len(ids)
def shape_(s): return shapely.geometry.shape(s)
ORG=[0,0]
def DS(x,y):
    r0,c0=max(0,int((SH.Y1-y.max())/R)-3),max(0,int((x.min()-SH.X0)/R)-3); ORG[:]=[r0,c0]; return np.asarray(SH.D[r0:int((SH.Y1-y.min())/R)+4,c0:int((x.max()-SH.X0)/R)+4])
def job(a):
    row,k,t=a
    try: return row,k,face(row,t,np.random.default_rng(row*7+k))
    except Exception as e: import traceback; return row,k,traceback.format_exc()[-400:]
if __name__=='__main__':
    j,O=read(); only=set(map(int,sys.argv[1].split(','))) if len(sys.argv)>1 else None; J=[(r,k,t) for r,h,T in O for k,t in enumerate(T) if r not in KEEP and (only is None or r in only)]; t0=time.time()
    with Pool(1 if only else 3) as p: X={(r,k):x for r,k,x in p.imap_unordered(job,J,chunksize=4)}
    er=[(k,x) for k,x in X.items() if isinstance(x,str)]; ok=[k for k,x in X.items() if isinstance(x,tuple)]; print('parts',len(J),'as planes',len(ok),'kept',len(J)-len(ok)-len(er),'errors',len(er),round(time.time()-t0),'s'); [print(k,x) for k,x in er[:3]]
    print('triangles',sum(len(t[2]) for r,k,t in J),'->',sum(len(X[k][2]) for k in ok)+sum(len(t[2]) for r,k,t in J if (r,k) not in ok)); 
    if only: [print(k,'fit',round(X[k][4],2),'faces',X[k][5],'tri',len(X[k][2]),'rim',len(X[k][3])) for k in ok]
    out=[]; flat=[]
    for r,h,T in O:
        out+=h+[len(T)]
        for k,t in enumerate(T):
            x=X.get((r,k)); 
            if isinstance(x,tuple) and len(x[2]): t=x[:4]; flat.append(r*10+k)
            y0,V,F,E=t[:4]; out+=[int(y0),len(V)]+np.asarray(V).ravel().tolist()+[len(F)]+np.asarray(F).ravel().tolist()+[len(E)]+np.asarray(E).ravel().tolist()
    a=np.array(out,np.int64); assert np.abs(a).max()<32768; a=a.astype(np.int16); raw=a.view(np.uint8).reshape(-1,2).T.tobytes(); j.update(n=len(a),flat=flat,z=base64.b64encode(gzip.compress(raw,9,mtime=0)).decode()); json.dump(j,open(DST if not only else '/tmp/shape-test.json','w')); print(len(a),len(j['z'])/1e6,'MB')
