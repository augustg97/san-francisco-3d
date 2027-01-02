"""The city around the detailed area, step 2: boxes for the buildings, a 25 m ground grid and pier decks -> site/real/ring.json + ring.bin. Run from raw/ after ring_get.py.
Each outline becomes one upright box (its tightest rectangle) or, where that fits badly, several, split across the long side."""
import json,pickle,time,base64,gzip,numpy as np,rasterio,shapely,pyarrow.parquet as pq,collections
from shapely.geometry import Polygon,box,MultiPolygon
from shapely.strtree import STRtree
from rasterio.windows import from_bounds
from scipy import ndimage as nd
from ring_get import xy,M
t0=time.time(); REG=box(-1400,-1050,1700,1180); fj=json.load(open('../site/real/far.json')); AX,AY,AW,AH=fj['m']; AREA=box(AX,AY,AX+AW,AY+AH)
F=pickle.load(open('ring/foot.pkl','rb')); P=[]
for g0,h,hm,L in F.values():
    for c in L:
        p=Polygon(c)
        if not p.is_valid: p=p.buffer(0)
        if p.geom_type=='MultiPolygon': p=max(p.geoms,key=lambda q:q.area)
        if p.area>18 and h>2: P.append((p,min(h*.55+min(hm,h*1.5)*.45 if h<25 else h,300)))
n0=len(P); T=STRtree([p for p,_ in P]); G=shapely.from_wkb(pq.read_table('ring/building.parquet').column('geometry').to_numpy(zero_copy_only=False)); D=pq.read_table('ring/building.parquet').to_pydict(); add=0; tall=0
tr=lambda g:shapely.transform(g,lambda c:xy(c))
G=tr(G)
for g,h,nf in zip(G,D['height'],D['num_floors']):
    hh=h or (nf*3.3+1 if nf else None)
    for p in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
        if p.area<30: continue
        q=T.query(p,predicate='intersects'); cov=sum(P[i][0].intersection(p).area for i in q)/p.area if len(q) else 0
        if cov<.35: P.append((p,hh or min(12,4+p.area**.5/3))); add+=1
        elif hh and hh>30 and hh>1.5*max((P[i][1] for i in q if P[i][0].intersection(p).area>.5*P[i][0].area),default=1e9):  # a tower that replaced a low building
            for i in q:
                if P[i][0].intersection(p).area>.5*P[i][0].area: P[i]=(P[i][0],0)
            P.append((p,hh)); tall+=1
print(n0,'surveyed',add,'newer',tall,'replaced by towers',round(time.time()-t0),'s')
# towers that the page already models one by one
B=[]
def rect(p):
    r=p.minimum_rotated_rectangle
    if r.geom_type!='Polygon': return None
    c=np.array(r.exterior.coords)[:4]; u=c[1]-c[0]; v=c[2]-c[1]; a,b=np.hypot(*u),np.hypot(*v)
    if a<b: u,v,a,b=v,u,b,a
    return c.mean(0),a,b,np.arctan2(u[1],u[0]),p.area/max(a*b,1e-6)
def cut(p,h,k=0):
    if p.area<14: return
    r=rect(p)
    if r is None: return
    c,a,b,w,f=r
    if f>.84 or k>3 or a*b-p.area<25:
        s=1 if f>.84 else f**.5; B.append((c[0],c[1],a*(1 if s==1 else s),b*(1 if s==1 else s),w,h)); return
    d=np.array([np.cos(w),np.sin(w)]); m=np.array([-d[1],d[0]])
    best=None
    for ax,l,o in ((d,a,m),(m,b,d)):
        for q in (.3,.5,.7):
            e=c+ax*l*(q-.5); H=lambda s:Polygon([e+o*400,e-o*400,e-o*400+ax*s*400,e+o*400+ax*s*400]); A=[p.intersection(H(s)) for s in (1,-1)]; w_=sum((lambda r:r[1]*r[2] if r else 0)(rect(z)) for z in A if z.area>1)
            if best is None or w_<best[0]: best=(w_,A)
    for z in best[1]:
        for y in (z.geoms if hasattr(z,'geoms') else [z]):
            if y.geom_type=='Polygon': cut(y,h,k+1)
n=0
for p,h in P:
    c=p.representative_point()
    if h<2 or REG.contains(c) or not AREA.contains(c): continue
    n+=1; cut(p.simplify(.6),h)
B=np.array(B); print(n,'buildings',len(B),'boxes, tallest',B[:,5].max().round(),round(time.time()-t0),'s')
# ground, 25 m
S=25; nx,ny=int(AW//S)+1,int(AH//S)+1; X,Y=np.meshgrid(AX+S*np.arange(nx),AY+S*np.arange(ny)); Mi=np.linalg.inv(M[:2]); ll=(np.c_[X.ravel(),Y.ravel()]-M[2])@Mi; lo,la=ll[:,0]-122.407,ll[:,1]+37.789
d=rasterio.open('dem.tif'); W=from_bounds(lo.min()-.001,la.min()-.001,lo.max()+.001,la.max()+.001,d.transform).round_offsets().round_lengths(); k=max(1,round(12/(d.res[1]*111000))); z=d.read(1,window=W,out_shape=(int(W.height//k),int(W.width//k)),resampling=rasterio.enums.Resampling.average); tf=d.window_transform(W); z=np.where(np.isfinite(z)&(z>-50),z,0)
c=((lo-tf.c)/tf.a)/k-.5; r=((la-tf.f)/tf.e)/k-.5; Z=nd.map_coordinates(z,[r,c],order=1,mode='nearest').reshape(ny,nx); land=nd.binary_opening(Z>.7); Z=np.where(land,np.maximum(Z,1.6),-3.)
print('ground',nx,ny,'dem',round(d.res[1]*111000,1),'m, highest',Z.max().round())
# piers outside the detailed area
I=pq.read_table('ring/infrastructure.parquet').to_pydict(); pr=[]
for g,cl in zip(I['geometry'],I['class']):
    if cl!='pier': continue
    p=shapely.transform(shapely.from_wkb(g),lambda c:xy(c))
    if p.geom_type not in('Polygon','MultiPolygon'): continue
    for q in (p.geoms if p.geom_type=='MultiPolygon' else [p]):
        q=q.difference(REG.buffer(6)).intersection(AREA)
        for y in (q.geoms if hasattr(q,'geoms') else [q]):
            if y.geom_type=='Polygon' and y.area>300: y=y.simplify(.8); pr.append([[round(v*10) for v in np.array(R.coords)[:-1].ravel()] for R in [y.exterior,*y.interiors]])
print(len(pr),'pier decks')
# boxes by tiles of 600 m, each value in its own run of bytes
C=600; key=((B[:,1]-AY)//C).astype(int)*100+((B[:,0]-AX)//C).astype(int); o=np.lexsort((B[:,0],key)); B=B[o]; key=key[o]; u,at=np.unique(key,return_index=True)
q=np.stack([np.round((B[:,0]-AX)*8),np.round((B[:,1]-AY)*6.5),np.clip(np.round(B[:,2]*10),1,65535),np.clip(np.round(B[:,3]*10),1,65535),np.round((B[:,4]%np.pi)/np.pi*65535),np.round(B[:,5]*10)]).astype('<u2')
raw=b''.join((lambda b:b[:,0].tobytes()+b[:,1].tobytes())(v.view(np.uint8).reshape(-1,2)) for v in q)+np.round(Z*4).astype('<i2').tobytes(); z=gzip.compress(raw,9)
open('../site/real/ring.bin','wb').write(z); json.dump({'n':len(B),'at':at.tolist()+[len(B)],'nx':nx,'ny':ny,'s':S,'o':[AX,AY],'p':pr},open('../site/real/ring.json','w'),separators=(',',':')); print(len(z)/1e6,'MB',round(time.time()-t0),'s')
