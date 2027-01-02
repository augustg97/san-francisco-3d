#!/usr/bin/env python3
"""cut corners: the slanted bit of wall beside a front, which stayed a plain wall of another material and read as a slit, gets the
front's own wall, cornice and bands (no windows). Keys end in c; running it again starts over. Runs after fr_rest.py bare.
   python3 tools/fr_corner.py"""
import json,os,sys,math,base64,gzip,collections
import numpy as np, shapely
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'; sys.path.insert(0,R+'tools')
from cityfile import packed
B=json.load(open(R+'site/data/buildings.json')); alive=set(json.load(open(R+'raw/alive.json'))); r3=lambda v:round(float(v),3)
L=[f for f in packed() if not str(f['k']).endswith('c')]; by=collections.defaultdict(list); [by[f['b']].append(f) for f in L]
P={i:np.array(b[16],float).reshape(-1,2)/10 for i,b in enumerate(B) if i in alive and len(b[16])>=6}; K=list(P); S=[shapely.Polygon(P[i]).buffer(0) for i in K]; T=shapely.STRtree(S); out=[]; turn=[]
for n,i in enumerate(K):
    if i not in by: continue
    p=P[i]
    for a,e in zip(p,np.roll(p,-1,0)):
        l=np.hypot(*(e-a))
        if not 1<=l<3.3: continue
        t=(e-a)/l; nn=np.array([t[1],-t[0]]); m=(a+e)/2
        if S[n].contains(shapely.Point(m+nn*.05)): a,e,t,nn=e,a,-t,-nn
        best=None
        for f in by[i]:
            fa,fe=np.array(f['a']),np.array(f['e']); d=(fe-fa)/np.hypot(*(fe-fa)); q=abs((m-fa)@np.array([d[1],-d[0]])); u=(m-fa)@d
            if -.3<u<np.hypot(*(fe-fa))+.3 and q<1.2: best=None; break   # a front runs along it already
            g=min(np.hypot(*(fe-a)),np.hypot(*(fa-e))); w=math.degrees(math.acos(np.clip(d@t,-1,1)))
            if g<.45 and 12<w<75 and (best is None or g<best[0]): best=(g,f,w)
        else:
            if best is None: continue
            ray=shapely.LineString([m+nn*.3,m+nn*2.5])
            if any(S[j].intersects(ray) for j in T.query(ray)): continue
            f=best[1]; q={k:json.loads(json.dumps(v)) for k,v in f.items() if k not in('_u','fl','pt','W','co','g','x','tr')}; x=[]
            for o in f['x']:
                o=json.loads(json.dumps(o))
                if o[0]=='run' and o[3]-o[2]>.6*math.dist(f['a'],f['e']): o[2:4]=[0,r3(l)]; x.append(o)
                elif o[0]=='crown' and o[2]-o[1]>.5*math.dist(f['a'],f['e']): o[1:3]=[0,r3(l)]; x.append(o)
                elif o[0]=='lines' and o[2]-o[1]>.5*math.dist(f['a'],f['e']): o[1:3]=[0,r3(l)]; x.append(o)
            q.update(k=f'{len(out)}c',b=i,a=a.round(2).tolist(),e=e.round(2).tolist(),est=1,W=[],co=[],g=[],x=x,tr=[0,r3(l),0,0]); out.append(q); turn.append(best[2])
print(len(out),'corners',np.histogram(turn,[12,30,45,60,75])[0],'pieces of detail',sum(len(q['x']) for q in out))
if 'dry' not in sys.argv: json.dump({'z':base64.b64encode(gzip.compress(json.dumps(L+out,separators=(',',':'),ensure_ascii=False).encode(),9,mtime=0)).decode()},open(R+'site/data/fronts.json','w'))
