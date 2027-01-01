import sys; sys.path.insert(0,'/home/user/sf/tools')
from build_b import *
from shapely.geometry import Point
T={'706 Mission':'3706276','415 Natoma':'3725129','Avery 450 Folsom':'3737042','MIRA':'3740036','LUMINA':'3746008','LINE 950 Market':'0342042'}
for n,m in T.items():
    g=G.get(m); print(n,m,g and round(g.area),[(r[0],r[2],r[4],round(e.area),r[12]) for r,e in zip(rows,ex) if g and e.intersection(g).area>30])
for q in ('FOLSOM','HARRISON','HOWARD','1ST','MISSION'):
    pass
for (s,n) in (('FOLSOM',500),('HARRISON',401),('FOLSOM',160),('HARRISON',425),('HOWARD',530),('HOWARD',1),('MISSION',706),('5TH',160),('SPEAR',270)):
    for x in byaddr[s]:
        if x[0]<=n<=x[1]: print(s,n,x[2],round(G[x[2]].area),[(r[2],r[4],round(e.area)) for r,e in zip(rows,ex) if e.intersection(G[x[2]]).area>30])
print([(r[11],r[2],r[4]) for r in rows[1842:] if r[2]>75])
