#!/usr/bin/env python3
"""street-facing walls that the front groups miss (back buildings, garages, walls behind an open lot) -> raw/bare.json.
A piece counts when it is at least 3.3 m long, nothing stands within 7.5 m before its middle, a street's center line lies
within 19 m and no front runs along it. tools/fr_rest.py bare then gives each one a front.
   python3 tools/fr_bare.py && python3 tools/fr_rest.py bare"""
import json,os,sys,math,collections
import numpy as np, shapely
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'; sys.path.insert(0,R+'tools')
from cityfile import packed
from pano import ground
B=json.load(open(R+'site/data/buildings.json')); alive=set(json.load(open(R+'raw/alive.json'))); M=json.load(open(R+'site/data/meta.json'))
by=collections.defaultdict(list); [by[f['b']].append(f) for f in packed()]
gz=lambda x,y:float(ground(np.float32([[x]]),np.float32([[y]]))[0,0])
def covered(b,a,e):
    n=0
    for t in np.linspace(.06,.94,9):
        p=a+(e-a)*t
        for f in by[b]:
            fa,fe=np.array(f['a']),np.array(f['e']); l=np.hypot(*(fe-fa)); d=(fe-fa)/l
            if -.3<(p-fa)@d<l+.3 and abs((p-fa)@np.array([d[1],-d[0]]))<2.5: n+=1; break
    return n>=4
P={i:np.array(b[16],float).reshape(-1,2)/10 for i,b in enumerate(B) if i in alive and len(b[16])>=6}; K=list(P); S=[shapely.Polygon(P[i]).buffer(0) for i in K]; T=shapely.STRtree(S)
st=[shapely.LineString(np.array(s[3],float).reshape(-1,2)/10) for s in M['streets'] if len(s[3])>3]; ST=shapely.STRtree(st); out=[]
for n,i in enumerate(K):
    p=P[i]; q=[p[0]]   # merge corners that hardly turn
    for k in range(1,len(p)):
        nx=p[(k+1)%len(p)]; u=p[k]-q[-1]; v=nx-p[k]
        if abs(u[0]*v[1]-u[1]*v[0])>.06*np.hypot(*u)*np.hypot(*v)+1e-9: q.append(p[k])
    for a,e in zip(q,q[1:]+q[:1]):
        l=np.hypot(*(e-a))
        if l<3.3: continue
        t=(e-a)/l; nn=np.array([t[1],-t[0]]); m=(a+e)/2
        if S[n].contains(shapely.Point(m+nn*.3)): a,e,t,nn=e,a,-t,-nn
        d=st[ST.nearest(shapely.Point(m))]; c=d.distance(shapely.Point(m)); z=d.interpolate(d.project(shapely.Point(m)))
        if c>19 or (np.array([z.x,z.y])-m)@nn<.6*c: continue
        ray=shapely.LineString([m+nn*.35,m+nn*7.5])
        if any(S[j].intersects(ray) for j in T.query(ray)): continue
        if covered(i,a,e): continue
        g0,g1=sorted([gz(*(a+nn)),gz(*(e+nn))]); out.append(dict(b=i,a=a.round(2).tolist(),e=e.round(2).tolist(),l=round(float(l),2),top=round(B[i][2]+B[i][3],2),g0=round(g0,2),g1=round(g1,2),main=int(c<13),w=14 if c<13 else 7,c=round(c,1)))
json.dump(out,open(R+'raw/bare.json','w')); print(len(out),'bare walls',round(sum(g['l'] for g in out)),'m')
