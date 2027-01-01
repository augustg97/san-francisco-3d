# every tree in the scan: crowns cut out of the canopy, then named from the city's street tree list
# -> site/real/canopy.json  [x dm, y dm, base dm, height dm, radius dm, kind, tint]
import sys,json,re,cv2; sys.path.insert(0,'/home/user/sf/tools')
import numpy as np, pyarrow.parquet as pq, shapely
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.segmentation import watershed
from geo import xy
G='/home/user/sf/raw/g/'; X0,Y1=-1400,1180
half=lambda n,f:f(np.load(G+n,mmap_mode='r'))
import os
CA='/tmp/half.npz'
if not os.path.exists(CA):
    f=lambda n,op,bad: op.reduce([np.where((q:=np.asarray(np.load(G+n,mmap_mode='r')[a::2,b::2]))<-50,bad,q) for a in(0,1) for b in(0,1)])
    D5=f('top.npy',np.maximum,-99).astype(np.float32); L5=f('last.npy',np.minimum,999).astype(np.float32)
    B=f('mid.npy',np.maximum,-1)>=0 if 0 else np.maximum.reduce([np.load(G+'mid.npy',mmap_mode='r')[a::2,b::2] for a in(0,1) for b in(0,1)])>=0
    v=np.load(G+'veg.npy'); V=(v[::2,::2].astype(np.uint16)+v[1::2,::2]+v[::2,1::2]+v[1::2,1::2]).astype(np.float32)
    T=cv2.resize(np.load(G+'dtm.npy').astype(np.float32),(V.shape[1],V.shape[0])); np.savez(CA,D5=D5,L5=L5,B=B,V=V,T=T)
z=np.load(CA); D5,L5,B,V,T=[z[k] for k in('D5','L5','B','V','T')]; H,W=[2*k for k in T.shape]
meta=json.load(open('/home/user/sf/site/data/meta.json')); tr=np.array(meta['transit']).reshape(-1,2)/10
dk=np.zeros(T.shape,np.uint8); cv2.fillPoly(dk,[np.int32(np.c_[(tr[:,0]-X0)*2,(Y1-tr[:,1])*2])],1); dk=dk>0
base=T.copy(); q=np.where(dk&(L5>24.5)&(L5<33),L5,99).astype(np.float32); low=cv2.erode(q,np.ones((15,15))); low=np.where(low>90,26.6,low); base[dk]=cv2.blur(low.astype(np.float32),(13,13))[dk]
C=D5-base; far=nd.distance_transform_edt(~(B&~dk))*.5
dens=cv2.blur((V>0).astype(np.float32),(5,5))
print('deck level',np.percentile(base[dk],[5,50,95]),'canopy on deck',(dk&(C>2)&(C<14)).mean()/dk.mean())
ok=(dens>.55)&(C>1.8)&(C<38)&((far>1.1)|dk); ok=nd.binary_opening(ok,np.ones((3,3)))
S=cv2.GaussianBlur(np.where(ok,C,0).astype(np.float32),(0,0),1.3)
# taller trees have wider crowns, so look for tops in a window that grows with height
mx=np.zeros_like(ok); 
for lo,hi,r in((1.8,6,3),(6,10,4),(10,16,5),(16,40,6)):
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,)*2); mx|=(S>=cv2.dilate(S,k)-1e-6)&(S>lo)&(S<=hi)
mx&=ok; lab,n=nd.label(mx); lb=watershed(-S,lab,mask=ok); ix=np.arange(1,n+1)
A=nd.sum(ok,lb,ix)*.25; cy,cx=np.array(nd.center_of_mass(np.maximum(S,.1),lb,ix)).T; ht=nd.maximum(C,lb,ix); ht=np.minimum(ht,nd.maximum(S,lb,ix)*1.35); 
x=X0+(cx+.5)/2; y=Y1-(cy+.5)/2; r=np.sqrt(A/np.pi); fw=nd.maximum(far,lb,ix); keep=(A>=3)&(ht>2.2)&((fw>2.2)|(A>14)); x,y,r,ht=[a[keep] for a in(x,y,r,ht)]
bz=nd.map_coordinates(base,[(Y1-y)*2,(x-X0)*2],order=1,mode='nearest'); on=nd.map_coordinates(dk.astype(float),[(Y1-y)*2,(x-X0)*2],order=0)>.5
import pickle; road_=shapely.from_wkb(pickle.load(open('/home/user/sf/raw/street.pkl','rb'))[0]).buffer(-1.2); shapely.prepare(road_)
ART=np.array([o[1:3] for o in json.load(open('/home/user/sf/site/real/green.json'))['ob'] if o[0] in(1,2)])/10; da=cKDTree(ART).query(np.c_[x,y])[0]
nope=((shapely.contains_xy(road_,x,y))&(r<2.4))|(da<2.6)|((ht/np.maximum(r,.3)>6.5)&(ht>6))
x,y,r,ht,bz,on=[a[~nope] for a in(x,y,r,ht,bz,on)]; print('poles and statues dropped',nope.sum())
print('crowns',len(x),'on the deck',on.sum(),'h',np.percentile(ht,[5,25,50,75,95]),'r',np.percentile(r,[5,25,50,75,95]))
# kinds: 0 plane 1 dense evergreen 2 feather palm 3 redwood 4 narrow cone 5 airy (eucalyptus, olive, acacia) 6 glossy dark (magnolia, laurel) 7 fan palm
KIND=[(2,'Phoenix can|Phoenix dact|Jubaea|Butia'),(8,'Syagrus|Archont|Howea'),(7,'Washingtonia|Trachycarpus|Brahea|Cordyline|Dracaena|Livistona'),(3,'Sequoia|Metaseq|Cedrus|Pinus|Cupress|Araucaria|Picea|Abies|Juniperus|Podocarpus|Taxodium'),(4,'Pyrus call|Ginkgo|Liquidambar|Liriodendron|Carpinus|Populus|Lophostemon|Tilia|Quercus robur|Acer rubrum'),(5,'Eucalyptus|Corymbia|Olea|Acacia|Schinus|Callistemon|Melaleuca|Lyonothamnus|Maytenus|Arbutus|Koelreuteria|Gleditsia|Albizia|Prunus|Acer p|Betula|Lagunaria|Fraxinus|Ulmus parv|Robinia|Geijera|Agonis'),(6,'Magnolia|Laurus|Ligustrum|Eriobotrya|Pittosporum|Metrosideros|Ceratonia|Rhamnus|Tristaniopsis|Prunus carol|Afrocarpus|Photinia'),(1,'Ficus'),(0,'Platanus|Acer|Ulmus|Quercus|Aesculus|Zelkova')]
def kind(s):
    for k,p in KIND:
        if re.search(p,s): return k
cen=[]
for t in json.load(open('/home/user/sf/raw/trees.json')):
    s=t.get('species') or ''
    if t.get('planttype')!='Tree' or re.search('Planting|Stump|Potential|Paved|Asphalt',s) or not t.get('longitude'): continue
    p=xy([[float(t['longitude']),float(t['latitude'])]])[0]; k=kind(s)
    try: d=float(t.get('mapdbh') or 5)
    except: d=5
    cen.append((p[0],p[1],-1 if k is None else k,d))
nc=len(cen)
for t in pq.read_table('/home/user/sf/raw/ov/land.parquet').to_pylist():
    if t['class']!='tree': continue
    g=dict(t['source_tags'] or []); s=' '.join(g.get(k,'') for k in('species','genus','taxon')); k=kind(s.replace('Phoenix','Phoenix can'))
    if k is None and g.get('leaf_type')=='palm': k=2
    if k is None and g.get('leaf_type')=='needleleaved': k=3
    p=shapely.from_wkb(t['geometry']); p=xy([[p.x,p.y]])[0]; cen.append((p[0],p[1],-1 if k is None else k,0))
cen=np.array(cen); print('listed',nc,'mapped',len(cen)-nc)
in_=(cen[:,0]>X0+4)&(cen[:,0]<1696)&(cen[:,1]>-1046)&(cen[:,1]<Y1-4); cen=cen[in_]
kd=cKDTree(np.c_[x,y]); K=np.full(len(x),-1); used=np.zeros(len(x),bool); add=[]
dd,ii=kd.query(cen[:,:2]); o=np.argsort(dd-(cen[:,2]>=0)*.6)
for j in o:
    i=ii[j]
    if dd[j]<max(2.6,r[i]+1.2):
        if K[i]<0 and cen[j,2]>=0: K[i]=cen[j,2]
        if not used[i] and dd[j]<2.5: used[i]=1
    elif cen[j,3]>0 and cen[j,3]<=5: add.append(j)          # a young tree the scan could not see
print('crowns with a species',(K>=0).sum(),'young trees added',len(add))
# the rest by shape: tall and narrow in parks are redwoods; very tall broad crowns are eucalyptus
sl=ht/np.maximum(r,.5); inp=np.zeros(len(x),bool); PK={}
for t in pq.read_table('/home/user/sf/raw/ov/land_use.parquet').to_pylist():
    n=(t['names'] or {}).get('primary') or ''
    g=shapely.from_wkb(t['geometry'])
    if t['subtype']=='park' or 'Redwood' in n:
        for q in getattr(g,'geoms',[g]):
            P=shapely.Polygon(xy(np.array(q.exterior.coords)[:,:2].tolist())); m=shapely.contains_xy(P,x,y); inp|=m; PK[n]=PK.get(n,0)+int(m.sum())
            if 'Transamerica' in n: K[m&(ht>9)]=3
print({k:v for k,v in PK.items() if v>3})
rnd=np.random.default_rng(7); u=rnd.random(len(x)); un=K<0
K[un&(ht>15)&(sl>4.6)&~on]=3; un=K<0
kd2=cKDTree(cen[cen[:,2]>=0][:,:2]); kk=cen[cen[:,2]>=0][:,2]; d2,i2=kd2.query(np.c_[x,y]); near=un&(d2<14)&~inp&~on; K[near]=kk[i2[near]]; un=K<0
K[un]=np.where(ht[un]>13,5,np.where(u[un]<.35,0,np.where(u[un]<.6,1,np.where(u[un]<.8,6,5))))
# palms keep palm proportions; a palm label on a wide low crown is a neighbor's
bad=np.isin(K,[2,7,8])&(sl<1.1); K[bad]=1
out=[[int(round(a*10)),int(round(b*10)),int(round(c*10)),int(round(h*10)),int(round(q*10)),int(k),int(v*100)] for a,b,c,h,q,k,v in zip(x,y,bz,ht,r,K,u)]
for j in add:
    a,b=cen[j,:2]; i=min(int((Y1-b)*2),T.shape[0]-1),min(int((a-X0)*2),T.shape[1]-1)
    if B[i]: continue
    out.append([int(a*10),int(b*10),int(T[i]*10),int(24+cen[j,3]*4),9+int(cen[j,3]*1.2),int(cen[j,2] if cen[j,2]>=0 else 0),int(rnd.random()*100)])
json.dump({'t':sum(out,[])},open('/home/user/sf/site/real/canopy.json','w'),separators=(',',':')); print('trees',len(out),np.bincount(K.astype(int)),len(json.dumps(sum(out,[]),separators=(',',':')))//1000,'kB')
I=cv2.cvtColor(cv2.resize(cv2.imread('/home/user/sf/site/real/ortho_s.jpg'),(W//2//1,H//2//1)),cv2.COLOR_BGR2RGB)
col=[(80,255,80),(0,170,60),(255,220,60),(255,60,60),(80,200,255),(200,255,140),(180,80,255),(255,150,0),(255,255,255)]
for a,b,c,h,q,k,v in out: cv2.circle(I,(int((a/10-X0)*2),int((Y1-b/10)*2)),max(2,int(q/5)),col[k],1)
cv2.imwrite('/tmp/tr.png',I[...,::-1])
