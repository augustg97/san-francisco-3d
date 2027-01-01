# parks, plazas and gardens: a ground class map, finer ground, and everything that stands in them
# -> site/real/cls.png, cls_s.png (R lawn, G planting, B water), site/real/green.json
import sys,json,cv2,pickle,gzip,base64; sys.path.insert(0,'/home/user/sf/tools')
from geo import *
import pyarrow.parquet as pq, shapely
from scipy import ndimage as nd
OV='/home/user/sf/raw/ov/'; z=np.load('/tmp/half.npz'); D5,L5,B,V,T=[z[k] for k in('D5','L5','B','V','T')]; H,W=T.shape
rd=lambda k:pq.read_table(OV+k+'.parquet').to_pylist()
def loc(r):
    g=shapely.from_wkb(r['geometry']); return shapely.transform(g,lambda c:xy(c)).buffer(0) if 'Polygon' in g.geom_type else shapely.transform(g,lambda c:xy(c))
def polys(g): return [q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon' and q.area>.3]
def fill(im,g,v=1):
    S=16
    for q in polys(g): cv2.fillPoly(im,[np.int32(np.round(np.c_[(np.array(r.coords)[:,0]-X0)*2,(Y1-np.array(r.coords)[:,1])*2]*S)) for r in [q.exterior,*q.interiors]],v,cv2.LINE_8,4)
road,walk,lots,land=[shapely.from_wkb(b) for b in pickle.load(open('../raw/street.pkl' if 0 else '/home/user/sf/raw/street.pkl','rb'))]; st=unary_union([road,walk]).buffer(.6)
meta=json.load(open('/home/user/sf/site/data/meta.json')); tr=Polygon(np.array(meta['transit']).reshape(-1,2)/10).buffer(0)
dkm=np.zeros((H,W),np.uint8); fill(dkm,tr); dkm=dkm>0
q=np.where(dkm&(L5>24.5)&(L5<33),L5,99).astype(np.float32); low=cv2.erode(q,np.ones((9,9))); low=np.where(low>90,26.6,low); deck=cv2.blur(low.astype(np.float32),(9,9))
LU,LA,IN,WA,SG=[rd(k) for k in('land_use','land','infrastructure','water','segment')]
box_=REG
grass=np.zeros((H,W),np.uint8); plant=grass.copy(); park=grass.copy(); hard=grass.copy(); wat=grass.copy(); fine=[]; NP=[]
for r in LU+LA:
    c=r['class']; g=loc(r) if 'geometry' in r else None
    if g is None or not g.intersects(box_) or 'Polygon' not in g.geom_type or g.area>9e4: continue
    n=(r['names'] or {}).get('primary') or ''; su=r.get('surface') or dict(r['source_tags'] or []).get('surface') or ''
    if c in('park','dog_park','plaza','recreation_ground','flowerbed','garden','grass','playground','pitch') or 'Plaza' in n or 'Square' in n or 'Garden' in n: fine.append(g); 
    if c in('park','dog_park'): fill(park,g); NP.append((n,round(g.area)))
    if c in('grass','grassland') or c=='pitch' and su in('grass',''and'x'): fill(grass,g)
    if c in('garden','flowerbed','shrubbery','scrub','forest','wood','plant_nursery','allotments') and g.area<9000: fill(plant,g)
    if c in('playground','pitch','plaza','pedestrian','sand') and su!='grass': fill(hard,g)
WT=[]
for r in WA+[i for i in IN if i['class']=='fountain']:
    g=loc(r)
    if not g.intersects(box_) or 'Polygon' not in g.geom_type or g.area>9000: continue
    if r['class']=='swimming_pool' or not land.contains(g): continue
    fill(wat,g); WT.append(g)
path=np.zeros((H,W),np.uint8); ST=[]
for r in SG:
    if r.get('class') not in('footway','steps','path','pedestrian','cycleway') or r.get('subclass') in('sidewalk','crosswalk'): continue
    g=loc(r)
    if not g.intersects(box_): continue
    w={'steps':3.2,'pedestrian':5}.get(r['class'],2.6); 
    for q in getattr(g,'geoms',[g]):
        fill(path,q.buffer(w/2,cap_style='flat'))
        if r['class']=='steps' and lots.contains(q.interpolate(.5,normalized=True)): ST.append((q,w))
# what the picture and the scan say about ground nobody mapped
im=cv2.resize(cv2.imread('/home/user/sf/raw/air.png' if 0 else '/home/user/sf/site/real/ortho.jpg'),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32); b_,g_,r_=cv2.split(cv2.GaussianBlur(im,(0,0),1.2)); ex=(2*g_-r_-b_)/(r_+g_+b_+1)
S_=np.zeros((H,W),np.uint8); fill(S_,st); S_=S_>0; bare=~B&~S_; hgt=D5-T
if '-v' in sys.argv: print('green index in mapped lawns',np.percentile(ex[(grass>0)&bare],[10,50,90]),'plazas',np.percentile(ex[(hard>0)&bare],[10,50,90]))
gr=(ex>np.where(park>0,.045,.1))&bare&(hard==0); gr=nd.binary_opening(gr,np.ones((3,3)))
soft=(park>0)&(grass==0)&(plant==0)&(hard==0)&(path==0)
rough=cv2.blur(((D5-L5)>.25).astype(np.float32),(5,5)); tall=(hgt>.35)&(hgt<2.4)
grass|=(gr&~tall&(plant==0)&((park>0)|True)).astype(np.uint8); plant|=(gr&tall|soft&(ex>.012)).astype(np.uint8)&(1-grass)
plant[(path>0)&(ex<.09)]=0; grass[(path>0)&(ex<.09)]=0; 
for a in(grass,plant): a[wat>0]=0; a[~(bare|dkm)]=0
on=dkm; 
plant=cv2.morphologyEx(plant,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); grass=cv2.morphologyEx(cv2.morphologyEx(grass,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); plant[grass>0]=0
C=np.dstack([cv2.GaussianBlur(a.astype(np.float32)*255,(0,0),.75) for a in(wat,plant,grass)]).astype(np.uint8)  # B,G,R order for cv2
C[C<8]=0; C=(C//8*8); cv2.imwrite('/home/user/sf/site/real/cls.png',C,[cv2.IMWRITE_PNG_COMPRESSION,9]); cv2.imwrite('/home/user/sf/site/real/cls_s.png',cv2.resize(C,(W//2,H//2),interpolation=cv2.INTER_AREA)//8*8,[cv2.IMWRITE_PNG_COMPRESSION,9])
print('lawn',grass.sum()/4,'m2 planting',plant.sum()/4,'water',wat.sum()/4)
if '-c' in sys.argv:
    k=lambda x,y,r=80:np.s_[int((Y1-y-r)*2):int((Y1-y+r)*2),int((x-X0-r)*2):int((x-X0+r)*2)]
    cv2.imwrite('/tmp/c.png',cv2.vconcat([cv2.hconcat([cv2.resize(np.uint8(im[k(*p)]),(480,480)) for p in Q]) if i%2==0 else cv2.hconcat([cv2.resize(C[k(*p)],(480,480)) for p in Q]) for i,Q in enumerate(sum([[q,q] for q in[[(-45,-172),(1000,560),(1080,600)],[(640,-370),(-470,190),(880,470)]]],[]))])); sys.exit()
# finer ground: 2 m steps inside parks and plazas, blending to the coarse ground at the street
F=unary_union(fine).intersection(lots.buffer(.1)).difference(st).difference(tr).intersection(box_.buffer(-12)); tl=nd.gaussian_filter(T,1.1); m=np.zeros((H,W),np.uint8); fill(m,F.buffer(-.3))
ed=np.clip(nd.distance_transform_edt(m)*.5/1.5,0,1).astype(np.float32); cells=[]; hs=[]; GN=5
fx=np.arange(GN+1)*GS/GN
samp=lambda a,x,y:nd.map_coordinates(a,[(Y1-y)*2-.5,(x-X0)*2-.5],order=1,mode='nearest')
for j in range(ny-1):
    for i in range(nx-1):
        x0,y0=X0+i*GS,Y0+j*GS; r0,c0=int((Y1-y0-GS)*2),int((x0-X0)*2)
        if not m[r0:r0+GS*2,c0:c0+GS*2].any(): continue
        xx,yy=np.meshgrid(x0+fx,y0+fx); u=np.tile(fx/GS,(GN+1,1)); v=u.T; a,b,c,e=Z[j,i],Z[j,i+1],Z[j+1,i],Z[j+1,i+1]; co=np.where(u>=v,a+(b-a)*u+(e-b)*v,a+(e-c)*u+(c-a)*v)
        w=samp(ed,xx,yy); h=co*(1-w)+samp(tl,xx,yy)*w; cells.append(j*nx+i); hs.append(np.round(h*50))
print('fine cells',len(cells),'span',np.min(hs)/50,np.max(hs)/50)
hz=np.array(hs,np.int16).ravel()
# the park above the transit center, clipped to its edge
import mapbox_earcut as ec
dv=[];s=3
x0,y0,x1,y1=tr.bounds; X_=np.arange(x0,x1+s,s); Y_=np.arange(y0,y1+s,s)
for X in X_:
    for Y in Y_:
        for t in([(X,Y),(X+s,Y),(X+s,Y+s)],[(X,Y),(X+s,Y+s),(X,Y+s)]):
            for q in polys(Polygon(t).intersection(tr)):
                p=np.array(q.exterior.coords)[:-1]; ix=ec.triangulate_float64(p,np.array([len(p)],np.uint32)); p=p[ix]; dv.append(np.c_[p,samp(deck,p[:,0],p[:,1])])
dv=np.vstack(dv); dq=np.round((dv-[X0,Y0,0])*20).astype(np.uint16)
# things that stand there
def hgtat(x,y,lev=0):
    p=Point(x,y); 
    if tr.contains(p) and lev!=-1: return float(samp(deck,np.array([x]),np.array([y]))[0])
    k=int((Y1-y)*2),int((x-X0)*2); return float(samp(tl,np.array([x]),np.array([y]))[0])
OB=[]; KI={'bench':0,'artwork':1,'fountain':2,'waste_basket':3,'street_lamp':4,'picnic_table':5,'bollard':6,'drinking_water':7,'bicycle_parking':8}
PF=unary_union([F.buffer(3),tr]); shapely.prepare(PF); TB=STRtree([q for q in [Polygon(np.array(r[16]).reshape(-1,2)/10).buffer(0) for r in json.load(open('/home/user/sf/site/data/buildings.json')) if len(r[16])>5]])
def inside(p): return any(TB.geometries[k].contains(p) for k in TB.query(p))
LN=[]
for r in IN:
    c=r['class']; g=None
    if c in KI:
        g=loc(r); p=g.centroid
        if not box_.contains(p) or not PF.contains(p) and c not in('artwork','fountain') or inside(p) and not tr.contains(p): continue
        t=dict(r['source_tags'] or []); d=t.get('direction'); 
        if c=='artwork' and(t.get('artwork_type') in('mural','painting','photograph','bust','mosaic','labyrinth') or t.get('indoor')=='yes'): continue
        try: a=float(d)
        except: a={'N':0,'E':90,'S':180,'W':270,'NE':45,'SE':135,'SW':225,'NW':315}.get(d,-1)
        L=0
        if c=='bench' and g.geom_type=='LineString': a_,b_=np.array(g.coords)[[0,-1]]; L=float(np.hypot(*(b_-a_))); a=float(np.degrees(np.arctan2(*(b_-a_)))%360)+90
        OB.append([KI[c],round(p.x*10),round(p.y*10),round(hgtat(p.x,p.y)*10),round(a),round(L*10),(r['names'] or {}).get('primary') or '' if c in('artwork','fountain') else ''])
    elif c in('hedge','fence','retaining_wall','wall','handrail','bollard'):
        g=loc(r); g=g.boundary if 'Polygon' in g.geom_type else g; g=g.intersection(PF.intersection(box_))
        for q in getattr(g,'geoms',[g]):
            if q.geom_type!='LineString' or q.length<1.5: continue
            q=q.segmentize(3.0); P=np.array(q.coords); LN.append([['hedge','fence','retaining_wall','wall','handrail','bollard'].index(c),[[round(x*10),round(y*10),round(hgtat(x,y)*10)] for x,y in P]])
sg=[]
for q,w in ST:
    if tr.contains(q) or not box_.contains(q) or q.length<1.2 or q.length>70: continue
    P=np.array(q.segmentize(1.5).coords); h=[hgtat(*p,-1) for p in P]
    if abs(h[-1]-h[0])<.5: continue
    sg.append([round(w*10),[[round(x*10),round(y*10),round(k*10)] for (x,y),k in zip(P,h)]])
# shrubs, where the map says planting and the scan found something low, plus a scatter to fill the beds
rng=np.random.default_rng(3); yy,xx=np.where(plant>0); o=rng.permutation(len(yy)); occ=np.zeros((H,W),bool); SH=[]; hb=np.where(dkm,D5-deck,hgt)
for k in o:
    y,x=yy[k],xx[k]
    if occ[y,x]: continue
    h=float(hb[y,x]); h=h if .3<h<2.6 else float(.35+.6*rng.random()); r=2 if h<.8 else 3
    occ[max(0,y-r):y+r+1,max(0,x-r):x+r+1]=1; SH.append([x*5+rng.integers(0,5),y*5+rng.integers(0,5),0,int(h*20)])
    if len(SH)>16000: break
SH=np.array(SH); hs_=np.where(dkm[SH[:,1]//5,SH[:,0]//5],deck[SH[:,1]//5,SH[:,0]//5],tl[SH[:,1]//5,SH[:,0]//5]); SH[:,2]=np.round(hs_*20)
buf=np.array([len(cells),len(dq),len(SH)],np.uint32).tobytes()+np.array(cells,np.uint32).tobytes()+hz.tobytes()+dq.tobytes()+np.clip(SH,0,65535).astype(np.uint16).tobytes()
J={'n':GN,'z':base64.b64encode(gzip.compress(buf,9)).decode(),'ob':OB,'ln':LN,'st':sg}; json.dump(J,open('/home/user/sf/site/real/green.json','w'),separators=(',',':'),ensure_ascii=False)
print('deck tris',len(dq)//3,'shrubs',len(SH),'objects',np.bincount([o[0] for o in OB]),'lines',len(LN),'stairs',len(sg)); print([o[6] for o in OB if o[0]==1][:60]); print(sorted(NP,key=lambda a:-a[1])[:30])
