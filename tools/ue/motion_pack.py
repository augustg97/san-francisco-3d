import json
r=json.load(open('/tmp/mo.raw')); print(r['s'],r['log'],str(r['out'])[:200])
m=json.loads(r['out']); print({k:len(v) if hasattr(v,'__len__') else v for k,v in m.items()})
P=json.load(open('/tmp/uo/places.json')); K=P['kinds']; print('kinds missing',{c[0] for c in m['cars'] if f"b1_{c[0]}" not in K})
for c in m['cars']: c[0]=c[0] if f'b1_{c[0]}' in K else 23
drop=[i for i,p in enumerate(P['places']) if p[0].startswith('b1_') and not any(abs(p[13]-925-x)<.2 and abs(130-p[15]-y)<.2 for k,x,y in m['parked'])]
m['remove']=drop; m.pop('parked'); print('b1 places',sum(p[0].startswith('b1_') for p in P['places']),'moving ones to take out',len(drop)); print(m['cars'][0][:2],[v for v in m['cars'][0][2] if v][:1],[v for v in m['cable'][0][1] if v][:1],m['signal'][:4])
have=[0,1,2,3,4,5,6,7,8,9,10,11,12,14,20,27,33,41,48,55,62,70,85,99]; kid={11,12,14,33,41}
for f in m['folk']:
    if f[0] not in have:
        k=f[0]%32 in {11,12,13,14,30} or f[0] in {32,33,34,35,37,38,39,40,41,42}; L=[h for h in have if (h in kid)==k]; f[0]=L[f[0]*7%len(L)]
json.dump(m,open('/tmp/uo/motion.json','w'),separators=(',',':')); import os; print(os.path.getsize('/tmp/uo/motion.json')//1000,'KB')
