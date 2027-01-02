# ledges that ran straight across doors, shop windows or windows: cut to the wall between them (a ledge read from a parked car's roof or an awning edge often sits there)
import json,gzip,base64,collections
P='/home/user/sf/site/data/fronts.json'; j=json.load(open(P)); F=json.loads(gzip.decompress(base64.b64decode(j['z']))); c=collections.Counter(); ex=[]
for f in F:
    G=[(g[1],g[2],g[3],g[4]) for g in f.get('g') or [] if len(g)>4 and all(isinstance(v,(int,float)) for v in g[1:5])]+[(w[0]/100,w[1]/100,w[2]/100,w[3]/100) for w in f.get('W') or []]
    if not G: continue
    X=[]; hit=0
    for q in f['x']:
        if q[0]!='run' or len(q)<5: X.append(q); continue
        z,a,b=q[1:4]; h=max(p[1] for p in q[4]); C=sorted((u0-.06,u1+.06) for u0,u1,z0,z1 in G if z0+.12<z+h*.5<z1-.12 and u1>a and u0<b)
        if not C: X.append(q); continue
        hit=1; c['runs']+=1; u=a
        for u0,u1 in C+[(b,b)]:
            if u0-u>.25: X.append([q[0],z,round(u,2),round(u0,2)]+q[4:]); c['pieces']+=1
            u=max(u,u1)
    if hit: f['x']=X; c['fronts']+=1; ex.append(f['k'])
j['z']=base64.b64encode(gzip.compress(json.dumps(F,separators=(',',':')).encode(),9,mtime=0)).decode(); json.dump(j,open(P,'w')); print(dict(c),ex[:12])
