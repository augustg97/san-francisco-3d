import json,re,numpy as np
from shapely.geometry import shape
from shapely.ops import unary_union
B=json.load(open('/home/user/sf/site/data/buildings.json')); F=json.load(open('/home/user/sf/raw/foot.json'))
by={}
for f in F: by.setdefault(f['mblr'][2:],[]).append(f)
from collections import Counter
c=Counter(b[12] for b in B)
A=[];X=[]
for b in B:
    p=b[12]
    if c[p]==1 and len(by.get(p,[]))==1:
        g=shape(by[p][0]['shape']); 
        q=np.array(b[16]).reshape(-1,2)/10
        from shapely.geometry import Polygon
        P=Polygon(q)
        if P.is_valid and P.area>150: A.append([g.centroid.x+122.407,g.centroid.y-37.789,1]); X.append([P.centroid.x,P.centroid.y])
A=np.array(A);X=np.array(X)
m=np.ones(len(A),bool)
for _ in range(6):
    M,_,_,_=np.linalg.lstsq(A[m],X[m],rcond=None); r=np.hypot(*(A@M-X).T); m=r<max(.3,np.median(r)*3)
print(len(A),m.sum(),np.median(r),r[m].max()); print(M.tolist())
json.dump(M.tolist(),open('/home/user/sf/raw/fit.json','w'))
