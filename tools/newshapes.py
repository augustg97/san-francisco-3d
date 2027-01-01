# structures the scan shows that no footprint covers -> raw/newfp.json
import json,numpy as np,pyarrow.parquet as pq,shapely
from scipy import ndimage as nd
from shapely.geometry import Polygon,shape
from shapely.strtree import STRtree
from rasterio.features import shapes as vec, rasterize
from rasterio.transform import Affine
from geo import xy,big
G='/home/user/sf/raw/g/'; X0,Y1=-1400,1180
D=np.load(G+'dsm.npy',mmap_mode='r'); V=np.load(G+'veg.npy',mmap_mode='r'); T=np.load(G+'dtm.npy'); A=Affine(1,0,X0,0,-1,Y1)
d=np.median(np.asarray(D[2::4]).reshape(2230,3100,4),2)-T; v=np.asarray(V).reshape(2230,4,3100,4).sum((1,3)); np.save(G+'ndsm1.npy',d.astype(np.float32)); np.save(G+'veg1.npy',v)
B=json.load(open('/home/user/sf/site/data/buildings.json')); P=[(Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(1.2),1) for b in B if len(b[16])>5]
M=json.load(open('/home/user/sf/site/data/meta.json')); P.append((Polygon(np.array(M['transit']).reshape(-1,2)/10).buffer(3),1)); P.append((Polygon([(M['sft'][0]+40*np.cos(a),M['sft'][1]+40*np.sin(a)) for a in np.linspace(0,6.28,40)]),1))
f=rasterize(P,out_shape=d.shape,transform=A)>0
m=(d>2.8)&~f&(nd.uniform_filter((v>3).astype(float),5)<.35); m=nd.binary_opening(m,np.ones((4,4)))
from shapely.ops import unary_union
from shapely.geometry import LineString
ov=pq.read_table('/home/user/sf/raw/ov/building.parquet',columns=['geometry','names','class']).to_pylist(); og=[]
for o in ov:
    q=shapely.from_wkb(o['geometry']); q=max(q.geoms,key=lambda a:a.area) if q.geom_type=='MultiPolygon' else q; og.append(big(Polygon(xy(np.array(q.exterior.coords))).buffer(0)))
TR=STRtree(og); have=unary_union([p.buffer(-1.2) for p,_ in P]); FW=[]
for o in pq.read_table('/home/user/sf/raw/ov/segment.parquet').to_pylist():
    if o['class'] in('motorway','trunk') or o['subclass']=='link':
        l=LineString(xy(np.array(shapely.from_wkb(o['geometry']).coords))); lv=max([r['value'] or 0 for r in (o['level_rules'] or [])]+[0]); FW.append((l,lv,o['class'],(o['names'] or {}).get('primary')))
fw=unary_union([l.buffer(9) for l,lv,c,n in FW if c=='motorway' or 'I 80' in str(n) or lv>0 and c!='trunk']); print('fw',fw.area)
fm=(d>2.8)&(rasterize([(fw,1)],out_shape=d.shape,transform=A)>0)
OUT=[]; done=set()
for s,_ in vec((m&~fm).astype(np.uint8),mask=m&~fm,transform=A):
    g=shape(s)
    if g.area<45 or g.intersection(fw.buffer(6)).area>.3*g.area: continue
    c=[(og[i].intersection(g).area,int(i)) for i in TR.query(g)]; c=max(c) if c else (0,-1)
    if c[0]>.4*g.area:
        if c[1] in done: continue
        done.add(c[1]); q=og[c[1]].difference(have.buffer(.3)); o=ov[c[1]]
    else: q=g.buffer(.7).simplify(.9); o=dict(names=None)
    q=q.buffer(-1).buffer(1)
    for z in (q.geoms if hasattr(q,'geoms') else [q]):
        if z.area<40: continue
        hh=d[(rasterize([(z,1)],out_shape=d.shape,transform=A)>0)] if z.area>400 else np.array([9]); 
        if (hh>2.5).mean()<.3: continue
        OUT.append([np.round(np.array(z.exterior.coords)[:-1],1).tolist(),(o['names'] or {}).get('primary') or '',round(z.area)])
print(len(OUT),sum(o[2] for o in OUT)); json.dump(OUT,open('/home/user/sf/raw/newfp.json','w')); np.save(G+'fw.npy',fm)
