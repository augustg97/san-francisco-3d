# match knowthis.place address pages to buildings by position
import json,sys,collections
sys.path.insert(0,'/home/user/sf/tools'); import os; os.chdir('/home/user/sf/raw')
from geo import xy
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
F=json.load(open('/home/user/sf/raw/kt_addr.json')); B=json.load(open('/home/user/sf/site/data/buildings.json'))
P=[];K=[]
for i,b in enumerate(B):
    c=b[16]
    if len(c)>=6:
        p=Polygon([(c[k]/10,c[k+1]/10) for k in range(0,len(c),2)])
        P.append(p.buffer(0) if not p.is_valid else p); K.append(i)
T=STRtree(P); out={}
X=xy([f['geometry']['coordinates'] for f in F])
for f,(x,y) in zip(F,X):
    q=Point(x,y); j=T.nearest(q); d=P[j].distance(q)
    if d<12: out[f['properties']['p']]=(K[j],round(d,1),f['properties']['t'],f['properties'].get('s'))
json.dump(out,open('/home/user/sf/raw/kt_match.json','w')); print(len(out),len({v[0] for v in out.values()}))
print(collections.Counter(k.split('/')[2] for k in out).most_common())
print([ (k,v) for k,v in out.items() if 'sutter-street/10' in k][:8])
