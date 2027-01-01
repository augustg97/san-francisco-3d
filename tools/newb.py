exec(open('/home/user/sf/tools/explore.py').read().split("print(len(P))")[0])
par={p['blklot']:p for p in json.load(open('parcels.json'))}
pm=collections.defaultdict(list)
for p in json.load(open('permits.json')):
    if 'new construction' in (p.get('permit_type_definition') or '') and (p.get('issued_date') or '')>'2007': pm[p['block']+p['lot']].append(p)
from shapely.strtree import STRtree
gs=[g.buffer(0) for f,g in P]; T=STRtree(gs)
seen=set()
for l,ps in sorted(pm.items()):
    if l not in par: 
        cand=[k for k in par if k[:4]==l[:4]]; loc=None
        tag='RETIRED'; g=None
    else: g=Polygon(xy(shape(par[l]['shape']).geoms[0].exterior.coords)); tag=''
    if g is not None:
        q=g.centroid
        if not(-1400<q.x<1700 and -1050<q.y<1180): continue
    for p in ps[:3]:
        h=[(round(float(P[i][0]['hgt_median_m'])),round(P[i][1].area)) for i in T.query(g) if gs[i].intersection(g).area>.5*gs[i].area] if g is not None else None
        print(l,tag,p['street_number'],p['street_name'],(p.get('issued_date')or'')[:4],p['status'],'st',p.get('number_of_proposed_stories'),p.get('proposed_use'),round(g.area) if g is not None else '',h,(p.get('description')or'')[:60])
