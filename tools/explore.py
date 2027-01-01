import json,numpy as np,collections,rasterio
from shapely.geometry import shape,Polygon,MultiPolygon
from shapely.strtree import STRtree
M=np.array(json.load(open('fit.json')))
def xy(c): c=np.asarray(c,float)[:,:2]; return np.c_[c[:,0]+122.407,c[:,1]-37.789,np.ones(len(c))]@M
B=json.load(open('../site/data/buildings.json')); old=[Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(0) for b in B]
F=json.load(open('foot.json')); X0,Y0,X1,Y1=-1400,-1050,1700,1180
P=[]
for f in F:
    for r in f['shape']['coordinates']:
        g=Polygon(xy(r[0]),[xy(h) for h in r[1:]]); P.append((f,g))
print(len(P)); inn=[(f,g) for f,g in P if X0<g.centroid.x<X1 and Y0<g.centroid.y<Y1]; print('in',len(inn))
t=STRtree(old); new=[];ov=0
for f,g in inn:
    g=g.buffer(0)
    a=sum(g.intersection(old[i]).area for i in t.query(g))
    if a/g.area>.25: ov+=1
    else: new.append((f,g))
print('overlap',ov,'new',len(new)); print('pts',sum(len(g.simplify(.35).exterior.coords) if g.geom_type=='Polygon' else 0 for f,g in new))
print('small',sum(g.area<25 for f,g in new),'nohgt',sum('hgt_median_m' not in f for f,g in new))
roll=collections.defaultdict(list)
for r in json.load(open('roll.json')): roll[r['parcel_number']].append(r)
d=rasterio.open('dem.tif'); print(d.crs,d.res)
G=json.load(open('../site/data/meta.json'))['grid']; Mi=np.linalg.inv(M[:2])
def dem(x,y):
    ll=(np.c_[x,y]-M[2])@Mi; return np.array([v[0] for v in d.sample(np.c_[ll[:,0]-122.407,ll[:,1]+37.789])])
gx,gy=np.meshgrid(G['x0']+20*np.arange(G['nx']),G['y0']+20*np.arange(G['ny'])); z=np.array(G['z'])/10; dz=dem(gx.ravel(),gy.ravel())
print('dem diff',np.percentile(dz-z,[1,10,50,90,99]))
# new since 2010
ys=[]
par={}
for p in json.load(open('parcels.json')): par[p['blklot']]=p
byb=collections.defaultdict(set)
yr={}
for k,rs in roll.items():
    if k not in par: continue
    m=par[k]['mapblklot']
    for r in rs:
        try: yr.setdefault(m,[]).append(int(r.get('year_property_built') or 0))
        except: pass
c=0
for m,v in yr.items():
    y=max(set(v),key=v.count)
    if y>=2009 and m in par:
        g=shape(par[m]['shape']); g=Polygon(xy(g.geoms[0].exterior.coords)); q=g.centroid
        if X0<q.x<X1 and Y0<q.y<Y1:
            c+=1; has=any(o.contains(q) for o in old); print(m,y,par[m].get('from_address_num'),par[m].get('street_name'),round(g.area),len(v),'have' if has else 'NEW')
print(c)
