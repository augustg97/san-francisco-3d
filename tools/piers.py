# The 10 m height grid sags to the water beside pier decks, so piers looked flooded: lift the sunken points next to drawn ground to the deck beside them. Run from raw/ after ground.py.
import json,pickle,shapely,numpy as np
from scipy import ndimage as nd
M=json.load(open('../site/data/meta.json')); g=M['grid']; z=np.array(g['z'],float).reshape(g['ny'],g['nx'])
road,walk,lots,land=[shapely.from_wkb(b) for b in pickle.load(open('street.pkl','rb'))]; G=shapely.unary_union([road,walk,lots]); inner=land.buffer(-22)
X,Y=np.meshgrid(g['x0']+g['s']*np.arange(g['nx']),g['y0']+g['s']*np.arange(g['ny'])); P=shapely.points(X,Y)
near=(shapely.distance(G,P)<14.2)&~shapely.contains(inner,P)&(X>600); low=near&(z<27); good=~low&(z>=27)&(z<50)
d,ii=nd.distance_transform_edt(~good,return_indices=True); z2=np.where(low,np.maximum(z,z[ii[0],ii[1]]),z); z2=np.where(low,np.clip(z2,30,38),z2)
g['z']=[int(round(v)) for v in z2.ravel()]; json.dump(M,open('../site/data/meta.json','w'),separators=(',',':'),ensure_ascii=False); print(int(low.sum()),'points lifted')
d=json.load(open('../site/data/skyway.json'))
# the decks themselves: raised, flat, over water and outside the drawn ground -> "p" in site/data/skyway.json (so run this after skyway.py)
import cv2
from shapely.geometry import Polygon
R=2; X0=600; Y1=1180
def grid(f): a=np.load(f,mmap_mode='r'); k=a.shape[1]/3100; return np.array(a[:,int((X0+1400)*k):]).astype(np.float32)
q=grid('g/top.npy'); q=np.maximum.reduce([np.where(q<-50,-9,q)[a::2,b::2] for a in(0,1) for b in(0,1)]); H,W=q.shape
PX=lambda a:np.int32(np.c_[(np.asarray(a)[:,0]-X0)*R,(Y1-np.asarray(a)[:,1])*R])
def fill(g):
    m=np.zeros((H,W),np.uint8)
    for p in(g.geoms if hasattr(g,'geoms') else[g]):
        if p.geom_type=='Polygon' and p.bounds[2]>X0:
            t=np.zeros_like(m); cv2.fillPoly(t,[PX(p.exterior.coords)],1)
            if p.interiors: cv2.fillPoly(t,[PX(r.coords) for r in p.interiors],0)
            m|=t
    return m
gm=fill(shapely.unary_union([road,walk]))|fill(land); sea=fill(land.buffer(-3))==0
B=json.load(open('../site/data/buildings.json')); SH=json.load(open('../site/real/shape.json'))['gone']
over=[(b[0],Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(0),b) for b in B if b[16] and str(b[0]) not in SH]; over=[o for o in over if o[1].bounds[2]>X0 and o[1].area and not land.contains(o[1].centroid)]
q5=cv2.medianBlur(q,5); st=nd.maximum_filter(q5,5)-nd.minimum_filter(q5,5); flat=(st<.5)&(q5>2.3)&(q5<4.9); el=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))
m=((flat&sea)|((fill(shapely.unary_union([o[1].buffer(1) for o in over]))>0)&sea)).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,el(13)); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,el(7)); m[gm>0]=0
hl,k=nd.label((m|gm)==0); hs=nd.sum(hl>0,hl,range(1,k+1)); m[np.isin(hl,1+np.where(hs<500*R*R)[0])]=1
lb,n=nd.label(m); s=nd.sum(m,lb,range(1,n+1)); touch=set(np.unique(lb[cv2.dilate(gm,el(9))>0])); m=np.isin(lb,[i for i in range(1,n+1) if s[i-1]>60*R*R and i in touch]).astype(np.uint8); from shapely.geometry import LineString,Point
P14=LineString([(1359,441),(1516,555.5)]).buffer(2.4).union(Point(1516,555.5).buffer(5)); m=(m|fill(P14))&(gm==0); m2=cv2.dilate(m,el(5)) # Pier 14 is narrower than the filter
cs,hi=cv2.findContours(m2,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]; f=lambda c:np.c_[X0+(c[:,0,0]+.5)/R,Y1-(c[:,0,1]+.5)/R]
for i,c in enumerate(cs):
    if hi[0][i][3]>=0: continue
    p=Polygon(f(c),[f(cs[j]) for j in range(len(cs)) if hi[0][j][3]==i and len(cs[j])>30]).buffer(0).simplify(.8)
    for p in(p.geoms if hasattr(p,'geoms') else[p]):
        if p.area<60: continue
        z=q5[(fill(p)>0)&flat]; z=float(np.median(z)) if len(z)>60 else 3.4; out.append([round(z*10)]+[[round(v*10) for xy in r.coords[:-1] for v in xy] for r in[p.exterior,*p.interiors]]); print(round(p.area),'m2 at',round(z,1),[round(v) for v in p.centroid.coords[0]])
print('standing on nothing:',[(i,b[1],b[2],[round(v) for v in p.centroid.coords[0]]) for i,p,b in over if fill(p).sum() and (m2|gm)[fill(p)>0].mean()<.5])
d['p']=out; json.dump(d,open('../site/data/skyway.json','w'),separators=(',',':'))
im=np.zeros((H,W,3),np.uint8); im[...,1]=np.clip(q*12,0,255); im[...,0]=gm*120; im[...,2]=m*220
for i,p,b in over: cv2.polylines(im,[PX(p.exterior.coords)] if p.geom_type=='Polygon' else [PX(u.exterior.coords) for u in p.geoms],True,(255,255,255),2)
cv2.imwrite('/tmp/wf.png',cv2.resize(im[:2600],None,fx=.45,fy=.45,interpolation=3))
