# fronts longer than 30 m were read from a 30 m picture and stood blank beyond it: the rest becomes fronts of its own, up to 30 m each -> groups added to raw/groups.json, raw/long.json {new front: [the long one, from, to]}, raw/long_fronts.json (empty fronts to start from)
import json,gzip,base64,math,os,sys,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); from pano import ground
R='/home/user/sf/raw/'; G=json.load(open(R+'groups.json')); N0=14211; G=G[:N0]; FT=json.load(open(R+'fronts_feet.json')) if os.path.exists(R+'fronts_feet.json') else {}
F=json.loads(gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z']))); F=[FT.get(f['k'],f) if f.get('up') else f for f in F]; LG={}; O=[]; gz=lambda p:float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0]); r=lambda v,n=2:round(float(v),n); tot=0
for f in F:
    a,e=np.array(f['a']),np.array(f['e']); L=float(np.hypot(*(e-a))); k=f['k']
    if L<33 or not k.isdigit() or int(k)>=N0: continue
    us=[g[2] for g in f.get('g') or [] if len(g)>4 and isinstance(g[2],(int,float))]+[w[1]/100 for w in f.get('W') or []]+[c[1] for c in f.get('co') or []]
    if us and max(us)>31.5: continue
    t=(e-a)/L; n=np.array([t[1],-t[0]]); m=max(1,round((L-30)/28)); m=m if (L-30)/m<=31 else m+1; w=(L-30)/m
    for i in range(m):
        u0=30+i*w; A,E=a+t*u0,a+t*(u0+w); g=dict(G[int(k)]); H=g['top']
        g.update(a=[r(v) for v in A],e=[r(v) for v in E],l=r(w),g0=r(gz(A+t*.3+n*1.2)),g1=r(gz(E-t*.3+n*1.2)),pc=[[0.,r(w),0.,H]]); q=dict(f); z0=min(g['g0'],g['g1']); d=f['z0']-z0; nk=str(len(G))
        for x in('co','g','x','W','gz','gm','tr','pt','est','blade'): q.pop(x,None)
        q.update(k=nk,a=g['a'],e=g['e'],z0=r(z0),top=r(f['top']+d),W=[],co=[],g=[],x=[],est=1); 
        if f.get('cut'): q['cut']=r(f['cut']+d)
        G.append(g); LG[nk]=[k,r(u0),r(u0+w)]; O.append(q); tot+=w
json.dump(G,open(R+'groups.json','w')); json.dump(LG,open(R+'long.json','w')); json.dump(O,open(R+'long_fronts.json','w')); print(len(LG),'new fronts for',len({v[0] for v in LG.values()}),'long ones,',round(tot),'m; cut',sum('cut' in q for q in O))
