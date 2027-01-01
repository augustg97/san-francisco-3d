# the city's surveyed curb lines turned into road and sidewalk areas (falls back to the earlier estimate where a block's line is broken)
import json,numpy as np,shapely
from shapely.geometry import LineString,Polygon,Point
from shapely.ops import unary_union,polygonize
from scipy.spatial import cKDTree
def curbroad(road,walk,lots,land,REG,M):
    L=lambda c:np.c_[np.array(c,float)[:,0]+122.407,np.array(c,float)[:,1]-37.789,np.ones(len(c))]@M
    C=[];I=[]
    for r in json.load(open('/home/user/sf/raw/curb/emxt-b6yg.json')):
        g=r['the_geom']
        for c in([g['coordinates']] if g['type']=='LineString' else g['coordinates']): (I if r['layer']=='ISLANDS' else C).append(LineString(L(c)))
    ring=[Polygon(l.coords).buffer(0) for l in C if l.is_ring]; op=[l for l in C if not l.is_ring and l.length>.5]
    E=[];ow=[]
    for i,l in enumerate(op): E+= [l.coords[0],l.coords[-1]]; ow+=[(i,0),(i,1)]
    E=np.array(E); D=sorted([(float(np.hypot(*(E[a]-E[b]))),a,b) for a,b in cKDTree(E).query_pairs(45)]); used=set(); con=[]
    for d,a,b in D:
        if a in used or b in used: continue
        s=LineString([E[a],E[b]])
        if d>8 and s.intersection(lots).length>.35*d+3: continue
        used|={a,b}; con.append(s)
    P=[p for p in polygonize(unary_union(op+con))]; P=[p for p in P if p.area>60 and p.intersection(lots).area>.3*p.area]
    V=unary_union([p for p in ring if p.area<150000]+P).buffer(0); isl=unary_union([Polygon(l.coords).buffer(0) for l in I if len(l.coords)>3])
    N=land.intersection(REG).difference(V); U=lots.intersection(REG).difference(V.buffer(.5)).buffer(-1).buffer(1)
    left=unary_union([g for g in getattr(U,'geoms',[U]) if g.area>25]); keep=left.buffer(9).intersection(walk.union(lots).buffer(.02)).union(left)
    al=road.intersection(V).buffer(-1.05).buffer(1.05,join_style='mitre'); al=unary_union([g for g in getattr(al,'geoms',[al]) if g.area>45])
    cor=road.union(walk).buffer(4)
    r=N.difference(keep).difference(isl).union(al).difference(lots.buffer(.6)).intersection(cor).buffer(-.25).buffer(.25).simplify(.05); r=unary_union([g for g in getattr(r,'geoms',[r]) if g.area>30])
    w=road.union(walk).union(isl.intersection(cor)).difference(r).difference(lots.buffer(-.1)).buffer(-.12).buffer(.12).simplify(.05).difference(r)
    print('curb blocks',len(ring)+len(P),'left to the estimate',round(left.area),'road',round(road.area),'->',round(r.area),'walk',round(walk.area),'->',round(w.area)); return r,w
if __name__=='__main__':
    import pickle,cv2; from shapely.geometry import box
    M=np.array(json.load(open('/home/user/sf/raw/fit.json'))); G=[shapely.from_wkb(b) for b in pickle.load(open('/home/user/sf/raw/street_est.pkl','rb'))]; REG=box(-1400,-1050,1700,1180); r,w=curbroad(*G,REG,M)
    im=np.full((2230,3100,3),255,np.uint8); f=lambda c:np.round((np.array(c)-[-1400,1180])*[1,-1]*8).astype(np.int32)
    def dr(g,c):
        for q in getattr(g,'geoms',[g]):
            if q.geom_type=='Polygon': cv2.fillPoly(im,[f(q.exterior.coords)]+[f(h.coords) for h in q.interiors],c,cv2.LINE_AA,3)
    dr(w,(200,215,215)); dr(r,(110,110,110)); dr(r.difference(G[0].buffer(1.5)),(60,60,220)); dr(G[0].difference(r.buffer(1.5)),(220,120,60)); cv2.imwrite('/tmp/s/rd.png',cv2.resize(im,None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA))
