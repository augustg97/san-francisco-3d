# Market Street: the city's curb file has no curbs there, so the sidewalks run out to the brick edge traced in the aerials (raw/market_kerb.json)
import json,re,numpy as np,shapely
from shapely.geometry import Polygon,LineString,box
from shapely.ops import unary_union
R='/home/user/sf/'
_t=np.array([.719,.695]); _t/=np.hypot(*_t); _a=np.arctan2(_t[1],_t[0])+.0125; O=np.array([612.,106.])+np.array([-_t[1],_t[0]])*-5.5; T=np.array([np.cos(_a),np.sin(_a)]); N=np.array([-T[1],T[0]])
P=lambda u,v:O+T*np.asarray(u)[...,None]+N*np.asarray(v)[...,None]
def lines():
    k=json.load(open(R+'raw/market_kerb.json')); o={}
    for s in 'NS':
        q=np.array(k[s]); v=q[:,1]; w=np.pad(v,3,mode='edge'); v=np.median(np.stack([w[i:i+len(v)] for i in range(7)]),0); w=np.pad(v,2,mode='edge'); v=np.mean([w[i:i+len(v)] for i in range(5)],0); o[s]=(q[:,0],v)
    return o
def fix(road,walk,lots):
    M=json.load(open(R+'site/data/meta.json')); st=[s for s in M['streets'] if not s[7] and s[1]>3 and not s[0].startswith('Market')]; import collections; W=collections.defaultdict(list)
    for s in st: W[s[0]].append(s[1])
    cross=[]
    for s in st:
        p=np.array(s[3],float).reshape(-1,2)/10; w=min(s[1],float(np.median(W[s[0]]))*1.05); cross.append(LineString(p).buffer(w/2+.2,cap_style='flat'))
    cross=unary_union(cross); L=lines(); add=[]
    for s,far in(('N',21),('S',-25)):
        u,v=L[s]; pl=Polygon(np.vstack([P(u,v),P(u[::-1],np.full(len(u),far) if s=='S' else np.full(len(u),far))])); band=pl.intersection(road).buffer(.05).difference(cross).buffer(-1.5).buffer(1.5,quad_segs=6)
        add+= [g for g in getattr(band,'geoms',[band]) if g.area>14]
    A=unary_union(add).difference(lots.buffer(-.1)); print('market sidewalks',round(A.area),'m2',len(add),'pieces'); road=road.difference(A).buffer(-.2).buffer(.2).simplify(.06); walk=walk.union(A.buffer(.05)).difference(road).buffer(0)
    # corners where the crossing paint shows the road is wider than the curb file has it: Drumm (both sides) and Main
    X=unary_union([Polygon(p) for p in([(924.5,437),(926.6,420),(934,425),(932,442)],[(940.5,456),(941,438),(945.5,436.6),(949.5,441.5),(946,455)],[(930.5,403),(938,411),(940.2,408),(940,396.5),(936,396)])]).difference(lots.buffer(.3)); Y=road.union(X); return Y.union(Y.intersection(X.buffer(5)).buffer(.7).buffer(-.7)).difference(lots).buffer(0),walk.difference(X).buffer(0)
