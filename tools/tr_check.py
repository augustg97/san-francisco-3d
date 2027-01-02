# is the graph sound? ids, joints, ways out, curbs, houses
import os,json,collections,numpy as np,shapely,pickle
from shapely.geometry import LineString,box
R='/home/user/sf/'; d=json.load(open(R+('raw/traffic_full/' if os.environ.get('TR_FULL') else 'raw/traffic/')+'traffic.json')); X={x['id']:x for x in d['lanes']+d['turns']}; C={x['id'] for x in d['crossings']}; W={x['id'] for x in d['walks']}|C; J={x['id']:x for x in d['junctions']}
e=collections.Counter(); gap=0
for x in X.values():
    for n in x['next']:
        if n not in X: e['next missing']+=1; continue
        gap=max(gap,np.hypot(*(np.array(x['pts'][-1][:2])-X[n]['pts'][0][:2])))
    if not x['next'] and not x.get('edge_out'): e['dead end']+=1
    for k in('yield','conf'): e[k+' missing']+=sum(i not in X for i in x.get(k,[]))
    e['cross missing']+=sum(i not in C for i in x.get('cross',[]))
    p=np.array(x['pts'])[:,:2]; s=np.hypot(*np.diff(p,axis=0).T); e['long step']+=int(s.max()>5.05); e['nan']+=int(not np.isfinite(np.array(x['pts'])).all())
fed={n for x in X.values() for n in x['next']}; e['unfed']=sum(1 for i,x in X.items() if i not in fed and not x.get('edge_in'))
for w in d['walks']+d['crossings']: e['walk link missing']+=sum(i not in W for i in w['next']+w['prev'])
for i,t in {t['id']:t for t in d['turns']}.items(): e['yield both ways']+=sum(i in X[y].get('yield',[]) for y in t['yield'])
RD=shapely.from_wkb(pickle.load(open(R+'raw/street.pkl','rb'))[0]).intersection((box(-1400,-1060,1700,1200) if os.environ.get('TR_FULL') else box(-1100,-450,700,960))); shapely.prepare(RD)
off=[(x.get('name'),x.get('m'),round(LineString(np.array(x['pts'])[:,:2]).buffer(.9).difference(RD).area,1),[round(v) for v in x['pts'][len(x['pts'])//2][:2]]) for x in X.values() if not x.get('tunnel')]; off=sorted([o for o in off if o[2]>1],key=lambda o:-o[2]); print('cars over the curb (m2):',len(off),off[:25])
wo=[(w['name'],round(LineString(np.array(w['pts'])[:,:2]).intersection(RD).length,1),[round(v) for v in w['pts'][len(w['pts'])//2][:2]]) for w in d['walks']]; wo=sorted([o for o in wo if o[1]>12],key=lambda o:-o[1]); print('walks on the road (m):',len(wo),wo[:12])
print(dict(e),'largest joint gap m',round(float(gap),3)); print('green waves, routes',[(r['route'],r['dir']) for r in d['routes']])
