# lanes that run side by side closer than two vehicles are wide
import json,sys,numpy as np; from shapely.geometry import LineString; from shapely.strtree import STRtree
d=json.load(open(('raw/traffic_full/' if __import__('os').environ.get('TR_FULL') else 'raw/traffic/')+'traffic.json')); L=d['lanes']; G=[LineString([p[:2] for p in x['pts']]) for x in L]; t=STRtree(G); n=0; tot={}
for i,x in enumerate(L):
    for j in t.query(G[i].buffer(2.1)):
        y=L[j]
        if j<=i: continue
        if y['id'] in x.get('on',[]) or x['id'] in y.get('on',[]) or y['id'] in x['next'] or x['id'] in y['next']: continue
        need=2.2 if 'cable' in (x['kind'],y['kind']) else 2.0
        s=np.arange(.5,G[i].length,.5); D=np.array([G[j].distance(G[i].interpolate(u)) for u in s]); m=D<need
        if m.sum()*.5<2: continue
        u=s[np.argmin(D)]; a=np.diff([G[i].interpolate(u+k).coords[0] for k in (-.4,.4)],axis=0)[0]; v=G[j].project(G[i].interpolate(u)); b=np.diff([G[j].interpolate(max(0,v+k)).coords[0] for k in (-.4,.4)],axis=0)[0]; c=a@b/np.hypot(*a)/max(1e-6,np.hypot(*b)); k=(x['kind'],y['kind'],'same' if c>.8 else 'against' if c<-.8 else 'cross'); tot[k]=tot.get(k,0)+1
        if 'v' in sys.argv: print(k,x['id'],y['id'],x.get('name') or x.get('line'),'|',y.get('name') or y.get('line'),'len',m.sum()*.5,'min',round(D.min(),2),[round(q) for q in G[i].interpolate(u).coords[0]])
print(tot)
