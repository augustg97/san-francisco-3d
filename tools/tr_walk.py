# second half of the traffic graph: sidewalks, crossings, green waves, cable cars, buses, parking -> raw/traffic/traffic.json
import os,json,pickle,math,collections,heapq,numpy as np,shapely,sys
sys.argv=['x']; from shapely.geometry import LineString,Point,Polygon,box
from scipy.spatial import cKDTree
R='/home/user/sf/'; T=R+('raw/traffic_full/' if os.environ.get('TR_FULL') else 'raw/traffic/'); g=pickle.load(open(T+'graph.pkl','rb')); S,LN,TU,JU,SIGS,leg,NP,TR,SID,major,GR=[g[k] for k in 'S LN TU JU SIGS leg NP TR SID major GR'.split()]
src=open(R+'tools/tr_graph.py').read(); exec(src[src.index("FULL=bool("):src.index("# ---------- blocks")],globals())
ALL={x['id']:x for x in LN+TU}; sgn={n:SIGS[i] for j,i in SID.items() for n in GR[j]}; inside=lambda p:BB.contains(Point(p[0],p[1]))
B=[]
for r in J(R+'site/data/buildings.json'):
    q=r[16] if isinstance(r,list) and len(r)>16 else None
    if q and len(q)>=6 and not isinstance(q[0],list):
        p=np.array(q,float).reshape(-1,2)/10
        if inside(p[0]): B.append(Polygon(p).buffer(0))
HB=shapely.union_all(B); shapely.prepare(HB); HE=HB.boundary; shapely.prepare(HE); print('houses',len(B))

# ---------- sidewalks between corners where two real streets meet
wide=lambda s:not s['tun'] and s['rw']>=12.8 and s['w']>=6.5; WS=[k for k,s in enumerate(S) if wide(s)]; wl=collections.defaultdict(list)
for k in WS: wl[S[k]['a']].append((k,0)); wl[S[k]['b']].append((k,1))
def leg_dir(k,e):
    P=S[k]['P'] if e==0 else S[k]['P'][::-1]; q=cut(P,0,min(S[k]['L'],9)); d=q[-1]-q[0]; return d/np.hypot(*d)
def corner(n):
    D=[leg_dir(k,e) for k,e in wl[n]]; return any(abs(a[0]*b[1]-a[1]*b[0])>.45 for a in D for b in D)
CN={n for n in wl if corner(n)}; used=set(); CH=[]
for k0 in WS:
    if k0 in used: continue
    used.add(k0); c=[(k0,1)]
    for fr in(1,0):
        while 1:
            k,d=c[0] if fr else c[-1]; n=(S[k]['a'] if d>0 else S[k]['b']) if fr else (S[k]['b'] if d>0 else S[k]['a'])
            o=[(q,e) for q,e in wl[n] if q not in used]
            if n in CN or len(o)!=1: break
            q,e=o[0]; used.add(q); dq=(1 if e==1 else -1) if fr else (1 if e==0 else -1); c.insert(0,(q,dq)) if fr else c.append((q,dq))
    P=np.vstack([S[k]['P'][::d] for k,d in c]); P=P[np.r_[True,np.hypot(*np.diff(P,axis=0).T)>.01]]; k,d=c[0]; a=S[k]['a'] if d>0 else S[k]['b']; k,d=c[-1]; b=S[k]['b'] if d>0 else S[k]['a']
    l=np.average([S[k]['l' if d>0 else 'r'] for k,d in c],weights=[S[k]['L'] for k,_ in c]); r=np.average([S[k]['r' if d>0 else 'l'] for k,d in c],weights=[S[k]['L'] for k,_ in c]); CH.append(dict(c=c,P=P,a=a,b=b,l=l,r=r,name=S[c[0][0]]['n'],hw=(l+r)/2))
at=collections.defaultdict(list)
for i,c in enumerate(CH): at[c['a']].append((i,0)); at[c['b']].append((i,1))
def ray(C,N,G,far):
    o=np.full(len(C),np.nan)
    for i,(c,n) in enumerate(zip(C,N)):
        x=LineString([c,c+n*far]).intersection(G)
        if not x.is_empty: o[i]=Point(c).distance(x)
    return o
med=lambda a,k=5:np.array([np.nanmedian(a[max(0,i-k):i+k+1]) if np.isfinite(a[max(0,i-k):i+k+1]).any() else np.nan for i in range(len(a))])
for c in CH:
    C=res(c['P'],3.); t=np.gradient(C,axis=0); t/=np.hypot(*t.T)[:,None]; N=np.c_[-t[:,1],t[:,0]]; c['C']=C; c['t']=t; c['side']={}
    for s,cb in((1,c['l']),(-1,c['r'])):
        h=np.array([Point(p).distance(q) if not (q:=LineString([p,p+n*s*16]).intersection(ED)).is_empty and RD.contains(Point(p)) else np.nan for p,n in zip(C,N)]); h=np.where(np.abs(h-cb)<2.6,h,np.nan); h=med(h); h=np.where(np.isfinite(h),h,cb)
        f=ray(C,N*s,HE,20)-h; f=np.where((f>1.2)&(f<8),f,np.nan); f=med(f,8); f=np.where(np.isfinite(f),f,3.3); o=h+np.clip(.6*f,1.1,np.maximum(1.1,f-.75)); o=np.convolve(np.pad(o,3,'edge'),np.ones(7)/7,'valid'); c['side'][s]=dict(o=o,cb=float(np.median(h)),w=float(np.clip(np.median(f)-1.1,1,4)),pts=C+N*s*o[:,None])
# corner points: where the two walks meet
CO=[]; CX=[]; end={}   # (chain,end,side seen outward: +1 left) -> corner id
def sideof(i,e,s): return s if e==0 else -s   # left when walking away from the node
for n,E in at.items():
    if n not in CN: 
        for i,e in E:
            for s in(1,-1): p=CH[i]['side'][sideof(i,e,s)]['pts'][0 if e==0 else -1]; end[(i,e,s)]=len(CO); CO.append(p)
        continue
    D=[]
    for i,e in E:
        P=CH[i]['C'] if e==0 else CH[i]['C'][::-1]; m=min(len(P)-1,max(2,int(10//3))); d=P[m]-P[0]; d/=np.hypot(*d); D.append((math.atan2(d[1],d[0]),i,e,d))
    D.sort(key=lambda x:x[0]); m=len(D)
    def line(i,e,s,d):
        sd=CH[i]['side'][sideof(i,e,s)]; q=sd['pts'] if e==0 else sd['pts'][::-1]; return q[min(len(q)-1,5)],d
    for x in range(m):
        _,i,e,d=D[x]; a2,i2,e2,d2=D[(x+1)%m]; gap=(a2-D[x][0])%(2*math.pi) or 2*math.pi; p,u=line(i,e,1,d); q,v=line(i2,e2,-1,d2); den=u[0]*v[1]-u[1]*v[0]
        if gap<2.7 and abs(den)>.35:
            t_=((q-p)[0]*v[1]-(q-p)[1]*v[0])/den; c=p+u*t_
        else: s1=CH[i]['side'][sideof(i,e,1)]['pts'][0 if e==0 else -1]; s2=CH[i2]['side'][sideof(i2,e2,-1)]['pts'][0 if e2==0 else -1]; c=(s1+s2)/2
        if np.hypot(*(c-NP[n]))>26: c=(p+q)/2
        end[(i,e,1)]=end[(i2,e2,-1)]=len(CO); CO.append(c)
from shapely.ops import nearest_points
def curbed(r):   # where the line of the walk runs over the road (a bulge, a slanted corner), it goes around along the curb
    if LineString(r).intersection(RD).length<1.5: return r
    q=res(r,2.); o=[]
    for i,c in enumerate(q):
        P_=Point(c)
        if 0<i<len(q)-1 and RD.contains(P_):
            b=np.array(nearest_points(P_,ED)[1].coords[0]); d=np.hypot(*(b-c))
            if .01<d<9:
                n_=b+(b-c)/d*.9
                if not RD.contains(Point(n_)) and not HB.contains(Point(n_)): c=n_
        o.append(c)
    o=np.array(o); k=np.r_[True,np.hypot(*np.diff(o,axis=0).T)>.3]; k[-1]=True; o=o[k]
    if len(o)>4: m=o.copy(); m[1:-1]=(o[:-2]+2*o[1:-1]+o[2:])/4; o=m
    return o if ln(o)<1.6*ln(r)+4 else r
CARS=shapely.union_all([LineString(l['pts'][:,:2]).buffer(1.25) for l in LN+TU if not l.get('tunnel')]); shapely.prepare(CARS); nw=0   # no walk where cars drive
W=[]
def add(k,pts,a,b,**x): W.append(dict(id=len(W),kind=k,pts=pts,a=a,b=b,**x)); return W[-1]
cl=lambda p:LineString(p).intersection(BB)
for i,c in enumerate(CH):
    for s in(1,-1):
        if sum(S[k]['L'] for k,d in c['c'] if S[k].get('inner',0)*d==s)>.5*sum(S[k]['L'] for k,_ in c['c']): continue   # between the two halves of a divided street
        sd=c['side'][s]; a,b=end[(i,0,s)],end[(i,1,-s)]; q=sd['pts']; A,Bq=CO[a],CO[b]; t=c['t']; u=(q-A)@t[0]; v=(Bq-q)@t[-1]; q=q[(u>2.5)&(v>2.5)]; p=np.vstack([A,q,Bq]) if len(q) else np.vstack([A,Bq])
        gq=cl(p); gq=max(getattr(gq,'geoms',[gq]),key=lambda z:z.length)
        if gq.is_empty or gq.length<4: continue
        r=np.array(gq.coords); ea,eb=np.hypot(*(r[0]-p[0]))>.05,np.hypot(*(r[-1]-p[-1]))>.05; r=res(LineString(r).simplify(.06).coords,6) if len(r)>2 else res(r,6); r=curbed(r)
        if LineString(r).intersection(CARS).length>1: nw+=1; continue
        add('walk',r,None if ea else a,None if eb else b,w=sd['w'],name=c['name'],ch=i,side=s,edge=bool(ea or eb))
g2=pickle.load(open(T+'graph.pkl','rb'))
sb={}
for k,s in enumerate(S): sb[(k,0)]=s['sb'][0]; sb[(k,1)]=s['sb'][1]
for n in CN:
    if not inside(NP[n]): continue
    for i,e in at[n]:
        c=CH[i]; k=c['c'][0][0] if e==0 else c['c'][-1][0]; kd=c['c'][0][1] if e==0 else c['c'][-1][1]; ke=(0 if kd>0 else 1) if e==0 else (1 if kd>0 else 0); x=sb[(k,ke)][1]
        P=c['C'] if e==0 else c['C'][::-1]
        if x is None or ln(P)<x+2: continue
        o=cut(P,x-.6,x+.6); m=o.mean(0); d=o[-1]-o[0]; d/=np.hypot(*d); N=np.array([-d[1],d[0]]); hl=[]
        for s in(1,-1):
            q=LineString([m,m+N*s*16]).intersection(ED); hl.append(Point(m).distance(q) if not q.is_empty else c['side'][sideof(i,e,s)]['cb'])
        hl=[min(h,c['side'][sideof(i,e,s)]['cb']+1.5) for h,s in zip(hl,(1,-1))]; a,b=end[(i,e,-1)],end[(i,e,1)]; p=np.array([CO[a],m-N*(hl[1]+.45),m+N*(hl[0]+.45),CO[b]]); D=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; sg=sgn.get(n); road=hl[0]+hl[1]
        y=dict(w=3.,sig=None,ax=None,at=[float(D[1]),float(D[2])],road=float(road),name=c['name'],type='signal' if sg else 'open')
        if sg:
            h=math.atan2(d[1],d[0]); DR=sg['dirs']; ga=max(range(len(DR)),key=lambda i:abs(math.sin(h-DR[i]))) if len(DR)>1 else 1; y.update(sig=sg['id'],ax=ga); G0=sg.get('people') or sg['green'][ga]; k3=min(range(len(DR)),key=lambda i:abs(math.sin(h-DR[i]))) if len(DR)>2 else 0; G0=[[20,54],[40,74],[0,34]][k3] if len(DR)>2 else G0; y['walk']=[G0[0],round(max(G0[0]+5,G0[1]-road/1.07),1)]
        add('cross',p,a,b,**y)
nb=collections.defaultdict(list)
for w in W:
    for c in(w['a'],w['b']):
        if c is not None: nb[c].append(w['id'])
for w in W: w['prev']=[i for i in nb[w['a']] if i!=w['id']] if w['a'] is not None else []; w['next']=[i for i in nb[w['b']] if i!=w['id']] if w['b'] is not None else []
# ---------- straight on over an alley: both lanes lean so that they meet without a kink
LI={l['id']:l for l in LN}
def lean(l,end,v,n=14.):
    p=l['pts']; d=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; n=min(n,d[-1]*.45); u=np.clip(((d-d[-1]+n) if end else (n-d))/n,0,1); p[:,:2]+=(u*u*(3-2*u))[:,None]*v
OLD={l['id']:np.array(l['pts'],float) for l in LN}
for _ in range(2):
    for t in TU:
        a,b=LI[t['from']],LI[t['to']]
        if t['m']!='S' or ln(t['pts'][:,:2])>6: continue
        A,B=a['pts'][-1,:2],b['pts'][0,:2]; d=a['pts'][-1,:2]-a['pts'][-2,:2]; d=d/np.hypot(*d); N=np.array([-d[1],d[0]]); o=float((B-A)@N)
        if .12<abs(o)<2: a['pts']=np.array(a['pts'],float); b['pts']=np.array(b['pts'],float); a['pts']=np.c_[res(a['pts'][:,:2],3.),np.zeros(len(res(a['pts'][:,:2],3.)))]; lean(a,True,N*o/2); b['pts']=np.c_[res(b['pts'][:,:2],3.),np.zeros(len(res(b['pts'][:,:2],3.)))]; lean(b,False,-N*o/2)
TRK=shapely.union_all([LineString(q) for q in TR.values()])
for _ in range(3):   # a lane that leaned into its neighbour goes back
    for l in LN:
        g_=LineString(l['pts'][:,:2]); o_=LineString(OLD[l['id']][:,:2])
        nb_=[LineString(LI[i]['pts'][:,:2]) for i in(l['left'],l['right']) if i is not None]
        if any(g_.distance(x)<min(2.4,o_.distance(x)-.05) for x in nb_) or (1.3<g_.hausdorff_distance(TRK.intersection(g_.buffer(4)))and g_.distance(TRK)<2.4 and g_.distance(TRK)<o_.distance(TRK)-.1): l['pts']=OLD[l['id']].copy()
for l in LN:
    if not l.get('tunnel'): l['pts'][:,2]=gz(l['pts'][:,:2])
for t in TU:   # the turns follow the ends that moved
    a,b=LI[t['from']]['pts'][-1,:2],LI[t['to']]['pts'][0,:2]; p=t['pts']; u=np.linspace(0,1,len(p))[:,None]; p[:,:2]+=(a-p[0,:2])*(1-u)+(b-p[-1,:2])*u
# ---------- people keep clear of bodies that swing round the corner
from scipy.spatial import cKDTree as _K
TP=np.vstack([res(t['pts'][:,:2],.5) for t in TU if t['m']!='S']); CT=np.vstack([res(LineString(q).intersection(BB).coords if LineString(q).intersection(BB).geom_type=='LineString' else q,.5) for q in TR.values()]); KT,KC=_K(TP),_K(CT); TL=shapely.STRtree([LineString(t['pts'][:,:2]) for t in TU])
def clear(p):
    for _ in range(3):
        for K,Q,need in((KT,TP,2.5),(KC,CT,2.9)):
            d,i=K.query(p)
            if d<need and d>.3: p=p+(p-Q[i])/d*min(need-d,1.2)
    return p
for w in W:
    P_=w['pts'][:,:2]; 
    if w['kind']=='cross': q=[clear(P_[0]),P_[1],P_[2],clear(P_[3])] if len(P_)==4 else P_; w['pts']=np.array(q); continue
    l_=LineString(P_); hit=[l_.project(l_.intersection(TL.geometries[i]).centroid) for i in TL.query(l_) if TL.geometries[i].intersects(l_)]; L_=l_.length; us=np.unique(np.r_[l_.project(Point(P_[0])),np.cumsum(np.r_[0,np.hypot(*np.diff(P_,axis=0).T)]),np.arange(1.5,min(L_,15),1.5),L_-np.arange(1.5,min(L_,15),1.5)]); us=us[(us>=0)&(us<=L_)]
    w['pts']=np.array([(lambda c:clear(c) if all(abs(u-h)>4.5 for h in hit) and (u<15 or u>L_-15) else c)(np.array(l_.interpolate(u).coords[0])) for u in us])
xs=[(w['id'],LineString(w['pts'][1:3])) for w in W if w['kind']=='cross']; xt=shapely.STRtree([l for _,l in xs])
for t in TU: l=LineString(t['pts'][:,:2]); t['cross']=sorted(xs[i][0] for i in xt.query(l) if xs[i][1].intersects(l))

# ---------- green waves: each signal's start shifted so that a car at 20 mph meets green after green
idx={s['id']:i for i,s in enumerate(SIGS)}; EG=[]; byk={}
for l in LN:
    if l['stop'] and l['stop']['type']=='signal': byk.setdefault((l['k'],l['e']),l)
pri={'Bush':4,'Pine':4,'Kearny':3,'Geary':3,'Post':2.5,'Sutter':2.5,'Hyde':2,'Leavenworth':2,'Jones':1.5,'Taylor':1.5,'Mason':1.5,'Sacramento':1.5,'Clay':1.5,'Grant':1.2}
for t in LN:   # from a signal along straight turns to the next one
    if not t['stop'] or t['stop']['type']!='signal' or t['i']: continue
    d=0; x=t; seen=0
    while seen<12:
        n=next((ALL[i] for i in x['next'] if ALL[i].get('m','S')=='S'),None) if x['kind']!='turn' else ALL[x['next'][0]]
        if n is None: break
        d+=ln(n['pts'][:,:2]); x=n; seen+=1
        if x['kind']!='turn' and x.get('stop'):
            if x['stop']['type']=='signal': EG.append((t['stop']['sig'],t['stop']['ax'],x['stop']['sig'],x['stop']['ax'],d,pri.get(t['name'].split()[0],1)*(1 if S[t['k']]['ow'] else .45)))
            break
rng=np.random.default_rng(3); a,ax,b,bx,d,w=[np.array(z) for z in zip(*EG)]; g0=np.array([[g[0] for g in (s['green']+s['green'])[:3]] for s in SIGS]); best=None; CY=60.; tt=d/8.9+1.5
for tr in range(40):   # light i: local clock = clock + off
    th=rng.uniform(0,CY,len(SIGS))
    for it in range(60):
        for i in rng.permutation(len(SIGS)):
            z=0
            m=b==i; z+=(w[m]*np.exp(2j*np.pi*((th[a[m]]-g0[a[m],ax[m]])-tt[m]+g0[i][bx[m]])/CY)).sum(); m=a==i; z+=(w[m]*np.exp(2j*np.pi*((th[b[m]]-g0[b[m],bx[m]])+tt[m]+g0[i][ax[m]])/CY)).sum()
            if abs(z)>1e-9: th[i]=np.angle(z)/(2*np.pi)*CY%CY
        if it>15 and it%15==0: pass
    e=((th[a]-g0[a,ax])-tt-(th[b]-g0[b,bx])+CY/2)%CY-CY/2; c=(w*(1-np.cos(2*np.pi*e/CY))).sum()
    if best is None or c<best[0]: best=(c,th.copy(),e)
    if tr>12 and tr%4==0 and False: break
for s,o in zip(SIGS,best[1]): s['off']=round(float(o),1)
e=np.abs(best[2]); print('green waves: links',len(EG),'within 8 s',round(float((w*(e<8)).sum()/w.sum()),2)); nm={}
for (i,_,j,_,_,_),q in zip(EG,best[2]): pass

# ---------- cable cars
CB=[]; XY=cKDTree(np.array([t['pts'][:,:2][len(t['pts'])//2] for t in LN+TU])); carl=[(x['id'],LineString(x['pts'][:,:2]),x) for x in LN+TU]; ct=shapely.STRtree([l for _,l,_ in carl]); MS=[]
for s in J(T+'mstops.json'):
    p=xy([float(s['longitude']),float(s['latitude'])])[0]
    if inside(p): MS.append((p,s['stopname'].split(' NW')[0].split(' SE')[0].split(' NE')[0].split(' SW')[0].split(' E-')[0].split(' W-')[0].split(' N-')[0].split(' S-')[0],s))
STP=[]; LINE={'Ce':'C','Cw':'C','ho':'PH','hi':'PH','mo':'PM','mi':'PM'}; cabst=set()
for key,P in TR.items():
    gq=LineString(P).intersection(BB); gs=[q for q in getattr(gq,'geoms',[gq]) if q.length>30]
    for q in gs:
        q=np.array(q.coords); L=ln(q); l=LineString(q); ss=[]
        for c_ in LN:   # the cable car stops where the cars beside it stop
            if not c_['stop']: continue
            k_=LineString(c_['pts'][:,:2]); e_=k_.interpolate(c_['stop']['at'])
            if l.distance(e_)>4.6: continue
            u=l.project(e_); t=np.array(l.interpolate(min(L,u+2)).coords[0])-np.array(l.interpolate(max(0,u-2)).coords[0]); z_=np.array(k_.coords[-1])-np.array(k_.interpolate(max(0,k_.length-4)).coords[0])
            if t@z_/np.hypot(*t)/np.hypot(*z_)>.9:
                n_=0   # not where the track already swings across the lanes that come the other way
                while n_<14 and any(x.distance(l.interpolate(u))<2.45 and (lambda v:v@t<-.5*np.hypot(*v)*np.hypot(*t))(np.array(x.coords[-1])-np.array(x.coords[0])) for x in (LineString(o_['pts'][:,:2]) for o_ in LN if o_['n'] and np.hypot(*(o_['pts'][0,:2]-np.array(l.interpolate(u).coords[0])))<25)): u-=1; n_+=1
            if t@z_/np.hypot(*t)/np.hypot(*z_)>.9: ss.append((u,c_['stop']['type'],c_['stop'].get('sig'),c_['stop'].get('ax',0)))
        ss=sorted((x for x in ss if 4<x[0]<L-4),key=lambda a:a[0]); ss=[x for n_,x in enumerate(ss) if not n_ or x[0]-ss[n_-1][0]>7]; cu=[0]+[x[0] for x in ss]+[L]; pr=None
        for i in range(len(cu)-1):
            if cu[i+1]-cu[i]<.5: continue
            p=res(cut(q,cu[i],cu[i+1]),1.5); y=dict(id=0,kind='cable',pts=z3(p) if 'z3' in globals() else np.c_[p,gz(p)],w=2.6,v=4.25,next=[],left=None,right=None,name=LINE[key],line=key,stop=dict(at=round(ln(p),2),type=ss[i][1],**({'sig':ss[i][2],'ax':ss[i][3]} if ss[i][1]=='signal' else {})) if i<len(ss) else None)
            if i==0: y['edge_in']=y['edge']=True
            if i==len(cu)-2: y['edge_out']=y['edge']=True
            tw=next((c for c in CB if np.hypot(*(c['pts'][0,:2]-p[0]))<.8 and np.hypot(*(c['pts'][-1,:2]-p[-1]))<.8 and LineString(c['pts'][:,:2]).hausdorff_distance(LineString(p))<1),None)
            if tw is not None:   # both Powell lines run on this track
                if pr and tw['id'] not in pr['next']: pr['next'].append(tw['id'])
                pr=tw; tw['line']='P'; continue
            if pr and np.hypot(*(pr['pts'][-1,:2]-p[0]))>.01: p[0]=pr['pts'][-1,:2]; y['pts'][0]=pr['pts'][-1]
            y['id']=max(ALL)+1; ALL[y['id']]=y; CB.append(y)
            if pr: pr['next'].append(y['id'])
            pr=y; lp=LineString(p); on=[];cf=[]
            for k in ct.query(lp.buffer(1.95)):
                i_,l_,x=carl[k]; z=l_.intersection(lp.buffer(1.95))
                if z.is_empty: continue
                m=np.array(l_.interpolate(l_.project(z.centroid)).coords[0]); f=lambda l_,pt:(lambda u:np.array(l_.interpolate(min(l_.length,u+1)).coords[0])-np.array(l_.interpolate(max(0,u-1)).coords[0]))(l_.project(Point(pt))); c=f(l_,m)@f(lp,m)/4
                (on if c>.9 and z.length>2.5 else cf).append(i_)
            y['on']=sorted(on); y['conf']=sorted(cf); y['cross']=sorted(xs[i][0] for i in xt.query(lp) if xs[i][1].intersects(lp))
            for p_,n_,s_ in MS:
                u=lp.project(Point(p_)); D=lp.distance(Point(p_)); v=p_-np.array(lp.interpolate(u).coords[0]); t=np.array(lp.interpolate(min(lp.length,u+1)).coords[0])-np.array(lp.interpolate(max(0,u-1)).coords[0]); lat=(v[0]*t[1]-v[1]*t[0])/np.hypot(*t)
                if D<11 and lat>-1 and 1<u<lp.length-.5: STP.append(dict(kind='cable',lane=y['id'],at=round(u,1),name=n_)); cabst.add(s_['stopid'])
for q_ in [q_ for q_ in STP if q_['kind']=='cable']:   # never standing across a junction: then at the line before it
    y=ALL[q_['lane']]; pv=[c for c in CB if y['id'] in c['next']]
    if not pv: continue
    lp=LineString(y['pts'][:,:2]); u0=min([v for v in (lp.project(Point(ALL[i]['pts'][0,:2])) for i in y['on'] if i in {x['id'] for x in LN}) if v>3] or [14])
    if q_['at']-8.6<u0:
        q_['lane']=pv[0]['id']; q_['at']=round(ln(pv[0]['pts'][:,:2])-.5,1)
        for c in pv[1:]: STP.append(dict(q_,lane=c['id'],at=round(ln(c['pts'][:,:2])-.5,1)))
_g=[LineString(t['pts'][:,:2]) for t in TU]; _t=shapely.STRtree(_g)
for q_ in [q_ for q_ in STP if q_['kind']=='cable']:   # on the long stretches too: the body stays out of the crossing street
    y=ALL[q_['lane']]; lp=LineString(y['pts'][:,:2]); iv=[]
    for i in _t.query(lp):
        if not _g[i].intersects(lp): continue
        for h_ in getattr(_g[i].intersection(lp.buffer(1.5)),'geoms',[_g[i].intersection(lp.buffer(1.5))]):
            if not h_.is_empty: v=[lp.project(Point(c)) for c in h_.coords]; iv.append((min(v)-1.5,max(v)+1.5))
    for _ in range(4):
        b_=[a for a,b in iv if a<q_['at'] and b>q_['at']-8.8]
        if not b_ or min(b_)<10: break
        q_['at']=round(min(b_)-.3,1)
_s={}; STP=[_s.setdefault((q_['lane'],round(q_['at']/6)),q_) for q_ in STP if (q_['lane'],round(q_['at']/6)) not in _s]
for y in CB:   # end points meet, and tracks that join or cross
    for n in y['next']: z=ALL[n]; z['pts'][0]=y['pts'][-1]
for y in CB:
    a=LineString(y['pts'][:,:2])
    for z in CB:
        if z is y or z['id'] in y['next'] or y['id'] in z['next']: continue
        b=LineString(z['pts'][:,:2])
        if a.distance(b)>1.95: continue
        h=b.intersection(a.buffer(1.95)); m=h.centroid; f=lambda l_:(lambda u:np.array(l_.interpolate(min(l_.length,u+1)).coords[0])-np.array(l_.interpolate(max(0,u-1)).coords[0]))(l_.project(m)); (y['on'] if f(a)@f(b)/4>.8 and h.length>6 else y['conf']).append(z['id'])
for y in CB:   # where a track swings across the end of a lane that comes the other way: that lane stops before it, the cable car waits for who is there
    b=LineString(y['pts'][:,:2]); y['near']=[]
    for l in ALL.values():
        if l in CB or 'stop' not in l or l['id'] in y['on'] or l['id'] in y['conf']: continue
        gl=LineString(l['pts'][:,:2])
        if gl.distance(b)>2.2: continue
        y['near'].append(l['id']); u=np.arange(0,gl.length,.5); D=np.array([b.distance(gl.interpolate(v)) for v in u]); h=u[D<2.4]
        if l['stop'] and len(h) and h[0]>gl.length-14 and h[0]>8: l['stop']['at']=min(l['stop']['at'],round(float(h[0])-.4,1)); print('stops earlier',l['name'],l['stop'])
# ---------- buses
adj={}
for x in LN+TU: adj[x['id']]=[(n,0) for n in x['next'] if n in ALL]+([(x[s],12) for s in('left','right') if x.get(s) is not None] if x['kind']!='turn' else [])
RT=[]; smp={i:res(ALL[i]['pts'][:,:2],6) for i in adj}
for r in J(T+'muni.json'):
    if r['route_name'] in('C','PH','PM','T') or r['route_name'].endswith(('X','OWL')): continue
    P=np.vstack([xy(q) for q in r['shape']['coordinates']]); gq=LineString(P).intersection(BB); gs=[q for q in getattr(gq,'geoms',[gq]) if q.length>60]
    for q in gs:
        kd=cKDTree(res(q.coords,2.)); A=np.array(q.coords); co={i:ln(p)*(1+(kd.query(p)[0].mean()/4)**2)+(0 if ALL[i].get('kind')=='turn' else 1.5*(ALL[i]['n']-1-ALL[i]['i'])) for i,p in smp.items()}
        st=[i for i in adj if ALL[i].get('edge_in') and np.hypot(*(smp[i][0]-A[0]))<34]; en={i for i in adj if ALL[i].get('edge_out') and np.hypot(*(smp[i][-1]-A[-1]))<34}
        if not st or not en: print('no edge',r['route_name'],r['direction'],A[0].round(),A[-1].round(),len(st),len(en)); continue
        for i in en: co[i]+=4*np.hypot(*(smp[i][-1]-A[-1]))
        D={i:co[i]+3*np.hypot(*(smp[i][0]-A[0])) for i in st}; pv={}; h=[(D[i],i) for i in st]; heapq.heapify(h); f=None
        while h:
            c,i=heapq.heappop(h)
            if c>D[i]: continue
            if i in en: f=i; break
            for n,z in adj[i]:
                if c+z+co[n]<D.get(n,1e18): D[n]=c+z+co[n]; pv[n]=i; heapq.heappush(h,(D[n],n))
        if f is None: print('no way',r['route_name'],r['direction'],A[0].round(),A[-1].round()); continue
        p=[f]
        while p[-1] in pv: p.append(pv[p[-1]])
        p=p[::-1]; dv_=max(kd.query(np.vstack([smp[i] for i in p]))[0]); min(ALL[i]['w'] for i in p)<2.5 or dv_>20 and print('far',r['route_name'],r['direction'],[(ALL[i]['name'],ALL[i].get('m'),smp[i][0].round().tolist()) for i in p if kd.query(smp[i])[0].max()>20]); RT.append(dict(route=r['route_name'],dir=r['direction'],lanes=p,_d=dv_))
buslane={i for r in RT for i in r['lanes']}
for p_,n_,s_ in MS:
    if s_['stopid'] in cabst: continue
    best=None
    for x in LN:
        l=LineString(x['pts'][:,:2]); D=l.distance(Point(p_))
        if D>9 or x['i']!=x['n']-1: continue
        u=l.project(Point(p_)); t=np.array(l.interpolate(min(l.length,u+1)).coords[0])-np.array(l.interpolate(max(0,u-1)).coords[0]); v=p_-np.array(l.interpolate(u).coords[0])
        if v[0]*t[1]-v[1]*t[0]>0 and 2<u<l.length-1 and (best is None or D<best[0]): best=(D,x['id'],u)
    if best and best[1] in {i for i in buslane}|{ALL[i].get('right') for i in buslane}: STP.append(dict(kind='bus',lane=best[1],at=round(best[2],1),name=n_,routes=sorted({r['route'] for r in RT if best[1] in r['lanes'] or ALL[best[1]].get('left') in r['lanes']})))
# ---------- parking places beside the outer lanes
PK=[]; ol=[(x,LineString(x['pts'][:,:2])) for x in LN if x['i'] in(0,x['n']-1)]; ot=shapely.STRtree([l for _,l in ol])
for i,c in enumerate(ST['cars']):
    p=Point(c[0],c[1])
    if not inside(c): continue
    b=None
    for k in ot.query(p.buffer(7)):
        x,l=ol[k]; D=l.distance(p); u=l.project(p)
        if D>6.5 or not 1<u<l.length-1: continue
        t=np.array(l.interpolate(min(l.length,u+1)).coords[0])-np.array(l.interpolate(max(0,u-1)).coords[0]); v=np.array(c[:2])-np.array(l.interpolate(u).coords[0]); rt=v[0]*t[1]-v[1]*t[0]>0
        if rt and x['i']!=x['n']-1 or not rt and (x['i']!=0 or S[x['k']]['ow']==0): continue
        if b is None or D<b[0]: b=(D,dict(lane=x['id'],at=round(u,1),side='right' if rt else 'left',off=round(D,2),car=i))
    if b: PK.append(b[1])

# ---------- stop lines out of reach of a long bus or a cable car that swings by
bt={i for r_ in RT for i in r_['lanes']}; sw=[(t,LineString(t['pts'][:,:2]),3.1 if t['id'] in bt else 1.95) for t in TU if t['m']!='S']
for l in LN:
    if not l['stop'] or l['stop']['at']<14: continue
    k_=LineString(l['pts'][:,:2]); c_=k_.interpolate(k_.length-4); nx_=set(l['next']); near_=[(g_,n_) for t,g_,n_ in sw if t['id'] not in nx_ and t['from']!=l['id'] and t['to']!=l['id'] and LI[t['from']]['name']!=l['name'] and g_.distance(c_)<16]; a0_=l['stop']['at']
    while a0_-l['stop']['at']<5 and any(g_.distance(k_.interpolate(l['stop']['at']))<n_ for g_,n_ in near_): l['stop']['at']=round(l['stop']['at']-.5,2)
# ---------- write and check
for t in TU:   # heights that meet the lanes at both ends
    p=t['pts'][:,:2]; h=gz(p); u=np.linspace(0,1,len(p)); a,b=ALL[t['from']]['pts'][-1,2],ALL[t['to']]['pts'][0,2]; t['pts']=np.c_[p,h+(a-h[0])*(1-u)+(b-h[-1])*u]
def clean(x,keys): return {k:(rd(x[k],2) if k=='pts' else x[k]) for k in keys if k in x and x[k] is not None or k in('left','right','stop')}
lk='id kind pts w v next left right name stop edge edge_in edge_out tunnel on near conf cross line'.split(); tk='id kind pts w v next name m from to sig ax onred closed yield conf cross j'.split()
for x in LN+TU+CB: x['w']=round(float(x['w']),2); x['v']=round(float(x['v']),2)
def wz(w): return rd(np.c_[w['pts'],gz(w['pts'])+.15],2)
_al=[LineString(l['pts'][:,:2]) for l in LN+TU if not l.get('tunnel')]; _at=shapely.STRtree(_al); nx=0
for w in W:   # the road part of a crossing reaches as far as cars really drive
    if w['kind']!='cross': continue
    gl=LineString(np.asarray(w['pts'])[:,:2]); a,b=w['at']; s_=[]
    for i in _at.query(gl,predicate='intersects'):
        q=gl.intersection(_al[i]); s_+=[gl.project(Point(c)) for h in getattr(q,'geoms',[q]) for c in h.coords]
    if s_:
        a2,b2=max(.4,min(a,min(s_)-1.35)),min(gl.length-.4,max(b,max(s_)+1.35)); nx+=(a2<a-.05 or b2>b+.05); w['at']=[round(float(a2),2),round(float(b2),2)]
print('crossings widened',nx,'walks left out',nw)
out=dict(about='San Francisco traffic graph; page metres (x east, y north, z up). Sources: City and County of San Francisco open data (signals, stop signs, street signs, speed limits, Muni routes and stops), painted lines and parked cars of San Francisco in 3D.',area=BX,
 lanes=[clean(x,lk) for x in LN+CB],turns=[{k:v for k,v in clean(t,tk).items() if k not in('left','right','stop')} for t in TU],
 signals=[{k:(round(float(v),3) if k in('x','y','a') else v) for k,v in s.items() if k!='j'} for s in SIGS],
 junctions=[dict(id=j['id'],type=j['type'],sig=j['sig'],lanes=j['lanes'],turns=[t['id'] for t in j['turns']]) for j in JU if j['turns']],
 walks=[dict(id=w['id'],pts=wz(w),w=round(w['w'],2),name=w['name'],prev=w['prev'],next=w['next'],**({'edge':True} if w['edge'] else {})) for w in W if w['kind']=='walk'],
 crossings=[dict(id=w['id'],pts=wz(w),w=w['w'],at=rd(w['at']),sig=w['sig'],ax=w['ax'],type=w['type'],prev=w['prev'],next=w['next'],**({'walk':w['walk']} if 'walk' in w else {})) for w in W if w['kind']=='cross'],
 stops=STP,routes=[dict(route=r['route'],dir=r['dir'],lanes=r['lanes']) for r in RT],parks=PK)
json.dump(out,open(T+'traffic.json','w'),separators=(',',':'),ensure_ascii=False); g.update(WK=W,CB=CB,RT=RT,SIGS=SIGS,STP=STP,LN=LN,TU=TU); pickle.dump(g,open(T+'graph2.pkl','wb'))
import os; print('bytes',os.path.getsize(T+'traffic.json'),{k:len(v) for k,v in out.items() if isinstance(v,list)}); print('routes',[(r['route'],r['dir'],len(r['lanes']),round(float(r['_d']),1)) for r in RT]); print('stops',collections.Counter(s['kind'] for s in STP)); print([ (w['name'],round(w['w'],1)) for w in W if w['kind']=='walk'][:6])
