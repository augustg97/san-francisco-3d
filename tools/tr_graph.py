# the city's traffic as a graph: lanes, turns, signals, stop signs, sidewalks, crossings, bus routes -> raw/traffic/traffic.json
# inputs: meta.json streets, curb edges, traced paint, parked cars (site/data), and from data.sf.gov (raw/traffic): signals, stops, signs, speed, lines, muni, mstops
import os,json,pickle,math,collections,glob,re,sys,numpy as np,shapely
from shapely.geometry import LineString,Point,Polygon,box
from scipy.spatial import cKDTree
R='/home/user/sf/'; FULL=bool(os.environ.get('TR_FULL')); T=R+('raw/traffic_full/' if FULL else 'raw/traffic/'); BX=(-1016,-430,640,900) if not FULL else (-1385,-1035,1690,1170); BB=Polygon([(-1016,-430),(20,-430),(640,170),(640,900),(-1016,900)]) if not FULL else shapely.box(*BX); J=lambda f:json.load(open(f)); rd=lambda v,n=2:np.round(np.asarray(v,float),n).tolist()
M=np.array(J(R+'raw/fit.json')); xy=lambda c:(np.c_[np.atleast_2d(c)[:,0]+122.407,np.atleast_2d(c)[:,1]-37.789,np.ones(len(np.atleast_2d(c)))]@M)[:,:2]
meta=J(R+'site/data/meta.json'); ST=J(R+'site/data/street.json'); G=meta['grid']; Z=np.array(G['z'],float).reshape(G['ny'],G['nx'])/10
def gz(p):
    p=np.atleast_2d(p); u=np.clip((p[:,0]-G['x0'])/G['s'],0,G['nx']-1.001); v=np.clip((p[:,1]-G['y0'])/G['s'],0,G['ny']-1.001); i,j=u.astype(int),v.astype(int); u,v=u-i,v-j
    return Z[j,i]*(1-u)*(1-v)+Z[j,i+1]*u*(1-v)+Z[j+1,i]*(1-u)*v+Z[j+1,i+1]*u*v
ln=lambda p:float(np.hypot(*np.diff(p,axis=0).T).sum())
def res(p,s):   # even steps
    p=np.asarray(p,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; k=np.r_[True,np.diff(d)>1e-6]; p,d=p[k],d[k]; n=max(1,int(math.ceil(d[-1]/s))); g=np.linspace(0,d[-1],n+1); return np.c_[np.interp(g,d,p[:,0]),np.interp(g,d,p[:,1])]
def cut(p,a,b):   # the piece from a to b metres along
    p=np.asarray(p,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; f=lambda u:np.array([np.interp(u,d,p[:,0]),np.interp(u,d,p[:,1])]); return np.vstack([f(a)]+[p[i] for i in range(len(p)) if a+.05<d[i]<b-.05]+[f(b)])
def off(p,o):   # parallel line, left +
    p=np.asarray(p,float); t=np.gradient(p,axis=0) if len(p)>2 else np.repeat(p[1:]-p[:1],2,0); t/=np.hypot(*t.T)[:,None]+1e-9; return p+np.c_[-t[:,1],t[:,0]]*np.reshape(o,(-1,1))
RD=shapely.from_wkb(pickle.load(open(R+'raw/street.pkl','rb'))[0]).intersection(BB.buffer(90)); shapely.prepare(RD); ED=RD.boundary; shapely.prepare(ED)

if FULL:   # inland of the Embarcadero, whose curbs are not good enough yet
    _e=[LineString(np.array(t[3],float).reshape(-1,2)/10) for t in meta['streets'] if t[0]=='The Embarcadero']; BB=BB.difference(shapely.union_all(_e).buffer(24)); BB=max(getattr(BB,'geoms',[BB]),key=lambda q:q.area); BB=Polygon(BB.exterior); shapely.prepare(BB)
# ---------- blocks
S=[]
for i,t in enumerate(meta['streets']):
    P=np.array(t[3],float).reshape(-1,2)/10
    if t[7] or t[1]<4.4 or FULL and t[0]=='The Embarcadero' or not LineString(P).intersects(BB): continue
    S.append(dict(i=i,n=t[0],w=t[1],rw=t[2],P=P,a=t[4],b=t[5],ow=t[6],tun='Tunl' in t[0]))
_e=collections.defaultdict(list); [(_e[(s['n'],s['a'])].append(s),_e[(s['n'],s['b'])].append(s)) for s in S]
def twice(s):   # drawn a second time as two shorter pieces
    far=lambda q,n:q['b'] if q['a']==n else q['a']
    return any(q is not s and h is not s and h is not q and far(q,s['a'])!=s['b'] and {h['a'],h['b']}=={far(q,s['a']),s['b']} and abs(ln(q['P'])+ln(h['P'])-ln(s['P']))<.04*ln(s['P']) and q['ow']*(1 if q['a']==s['a'] else -1)==s['ow']==h['ow']*(1 if h['b']==s['b'] else -1) for q in _e[(s['n'],s['a'])] for h in _e[(s['n'],s['b'])])
_d=[s for s in S if twice(s)]; print('drawn twice',[(s['n'],s['i'],s['P'][0].round().tolist()) for s in _d]); S=[s for s in S if not any(s is q for q in _d)]
sig0={x['n'] for x in ST['sig']}; pp={}
for s in S: pp[s['a']]=s['P'][0]; pp[s['b']]=s['P'][-1]
kk=list(pp); AL={}
for i,j in cKDTree([pp[k] for k in kk]).query_pairs(6.5):   # one corner drawn with two node numbers
    a,b=kk[i],kk[j]
    if any({s['a'],s['b']}=={a,b} for s in S): continue
    a,b=(a,b) if a in sig0 or b not in sig0 else (b,a); AL[b]=a
al=lambda n:al(AL[n]) if n in AL else n
for s in S: s['a'],s['b']=al(s['a']),al(s['b'])
print('joined corners',len(AL))
while 1:   # dead ends have no way out
    c=collections.Counter(n for s in S for n in(s['a'],s['b'])); inside=lambda p:BB.contains(Point(p[0],p[1]))
    k=[s for s in S if not(c[s['a']]==1 and inside(s['P'][0]) or c[s['b']]==1 and inside(s['P'][-1]))]
    if len(k)==len(S): break
    S=k
sig={s['n']:s for s in ST['sig']}; real={al(int(float(s['cnn']))) for s in J(T+'signals.json') if s.get('type')=='SIGNAL' and 'cnn' in s}; flash={al(int(float(s['cnn']))) for s in J(T+'signals.json') if s.get('type')=='FLASHER' and 'cnn' in s}
SIG={n for s in S for n in(s['a'],s['b']) if n in sig or n in real}
NP={}
for s in S: NP[s['a']]=s['P'][0]; NP[s['b']]=s['P'][-1]
leg=collections.defaultdict(list)
for k,s in enumerate(S): leg[s['a']].append((k,0)); leg[s['b']].append((k,1))
wide=lambda s:not s['tun'] and s['rw']>=12.8 and s['w']>=6.5
STOP=collections.defaultdict(set)   # node -> headings that stop
def head(d): return 'NESW'[int(round((math.degrees(math.atan2(d[0],d[1]))-8.5)/90))%4]   # the grid leans about 8.5 degrees
for s in J(T+'stops.json'):
    if 'shape' in s and 'cnn' in s and s.get('st_facing'): STOP[al(int(float(s['cnn'])))].add(s['st_facing'][0])
major={n for n in leg if n in SIG or STOP.get(n) or n in flash or sum(1 for k,e in leg[n] if wide(S[k]))>2 and len({S[k]['n'] for k,e in leg[n] if wide(S[k])})>1}

# ---------- chains of blocks with one cross-section
used=set(); CH=[]
for k0 in range(len(S)):
    if k0 in used: continue
    used.add(k0); c=[(k0,1)]
    for front in(0,1):
        while 1:
            k,d=c[0] if front else c[-1]; s=S[k]; n=(s['a'] if d>0 else s['b']) if front else (s['b'] if d>0 else s['a'])
            if n in major: break
            o=[(q,e) for q,e in leg[n] if q not in used and S[q]['n']==s['n'] and abs(S[q]['w']-s['w'])<3]
            if len(o)!=1: break
            q,e=o[0]; dq=(1 if e==1 else -1) if front else (1 if e==0 else -1)
            if S[q]['ow']*dq!=s['ow']*d: break
            used.add(q); c.insert(0,(q,dq)) if front else c.append((q,dq))
    CH.append(c)
mark=[[],[]]
for f in glob.glob(R+'raw/st/*_paint.json'):
    i,j=map(int,re.findall(r'(\d+)_(\d+)_paint',f)[0]); x0,y0=-1400+i*200,-1050+j*200
    if not box(x0,y0,x0+200,y0+200).intersects(BB.buffer(30)): continue
    d=J(f)
    for k,o in(('white',0),('yel',1)):
        for l in d[k]:
            if len(l['p'])>1 and ln(np.array(l['p'],float))>1: q=res(l['p'],.5); t=np.gradient(q,axis=0); mark[o].append(np.c_[q,t/(np.hypot(*t.T)[:,None]+1e-9)])
mark=[np.vstack(m) for m in mark]; cars=np.array([c[:3] for c in ST['cars']],float); cars=np.c_[cars[:,:2],np.cos(cars[:,2]),np.sin(cars[:,2])]
RED=shapely.union_all([Polygon(q['p']).buffer(0) for q in J(R+'raw/st_lanes.json')]); shapely.prepare(RED)
def sect(P):
    L=ln(P); C=res(P,2.); t=np.gradient(C,axis=0); t/=np.hypot(*t.T)[:,None]; N=np.c_[-t[:,1],t[:,0]]; u=np.linspace(0,L,len(C)); tr=cKDTree(C)
    def side(s):
        o=[]
        for c,n in zip(C,N):
            if not RD.contains(Point(c)): continue
            g=LineString([c,c+s*n*15]).intersection(ED)
            if not g.is_empty: o.append(Point(c).distance(g))
        return float(np.percentile(o,40)) if o else None
    def rel(Q,cs):
        d,i=tr.query(Q[:,:2],distance_upper_bound=13); k=np.isfinite(d)&(i<len(C)); Q,i=Q[k],i[k]; v=Q[:,:2]-C[i]; k=(np.abs((v*t[i]).sum(1))<1.3)&(np.abs((Q[:,2:]*t[i]).sum(1))>cs)&(u[i]>min(10,L/4))&(u[i]<L-min(10,L/4)); return np.c_[(v*N[i]).sum(1),u[i]][k]
    def peaks(q):
        if len(q)<8: return []
        h,e=np.histogram(q[:,0],np.arange(-13,13.01,.1)); h=np.convolve(h,np.ones(5),'same').astype(float); o=[]; full=max(10,L-20)*2
        while h.max()>.1*full: i=h.argmax(); c=(e[i]+e[i+1])/2; o.append((float(q[np.abs(q[:,0]-c)<.3,0].mean()),min(1,h[i]/full*2))); h[max(0,i-9):i+10]=0
        return o
    l,r=side(1),side(-1); c=rel(cars,.9); pk=[float(np.sum((c[:,0]*s>b-2.3)&(c[:,0]*s<b+.6))*5.9/max(20,L-20)) if b else 0 for s,b in((1,l),(-1,r))]
    return l,r,pk,peaks(rel(mark[0],.985)),peaks(rel(mark[1],.985))
def layout(l,r,pk,W,Y,ow):   # lane middles, left +: list of (offset, width, direction)
    best=None; PL=[2.15] if pk[0]>.12 else [0,2.15]; PR=[2.15] if pk[1]>.12 else [0,2.15]
    for a in PL:
        for b in PR:
            x0,x1=-r+b,l-a; tw=x1-x0
            if tw<2.3: continue
            pc=(.25 if a and pk[0]<=.12 else 0)+(.25 if b and pk[1]<=.12 else 0)
            def fit(E,base):
                c=base
                for w in np.diff(E): c+=abs(w-3.25)/.7+(6 if w<2.45 and len(E)>2 else 0)
                c/=max(1,len(E)-1); 
                for o,v in W:
                    if E[0]-.4<o<E[-1]+.4: c+=1.6*v*min(1,np.abs(E-o).min()/.9)
                return c
            if ow:
                for n in range(1,6):
                    E=np.linspace(x0,x1,n+1); q=fit(E,pc+.05*n)
                    if best is None or q<best[0]: best=(q,[((E[i]+E[i+1])/2,E[i+1]-E[i],ow) for i in range(n)],a,b)
            else:
                m=(x0+x1)/2; yc=[o for o,v in Y if abs(o-m)<1.6 and v>.15 and min(o-x0,x1-o)>2.5]; c=min(yc,key=lambda o:abs(o-m)) if yc else m
                for n in range(1,3 if x1-x0<16 else 4):
                    for k in range(1,3 if x1-x0<16 else 4):
                        E=np.r_[np.linspace(x0,c,n+1),np.linspace(c,x1,k+1)[1:]]; q=fit(E,pc+.05*(n+k)+.6*abs(n-k)+sum(3*max(0,2.6-w) for w in np.diff(E)))
                        if best is None or q<best[0]: best=(q,[((E[i]+E[i+1])/2,E[i+1]-E[i],1 if i<n else -1) for i in range(n+k)],a,b)
    return best
_g=collections.defaultdict(list); [_g[s['n']].append(s) for s in S if s['ow']]; TWIN=[]
def halves(c,P,ow,l,r,Y):   # two one-way lines drawn in one roadway (Market Street): each keeps to its own half
    if not ow or not l or not r: return l,r
    own={S[k]['i'] for k,_ in c}; o=[]; L=ln(P); g=LineString(P)
    for f_ in(.25,.5,.75):
        m=np.array(g.interpolate(f_*L).coords[0]); m2=np.array(g.interpolate(f_*L+1).coords[0]); t=m2-m; t/=np.hypot(*t); N=np.array([-t[1],t[0]])
        for q in _g[S[c[0][0]]['n']]:
            if q['i'] in own: continue
            h=LineString(q['P']); z=h.project(Point(m)); 
            if not 1<z<h.length-1: continue
            v=np.array(h.interpolate(z+.5).coords[0])-np.array(h.interpolate(z-.5).coords[0]); e=np.array(h.interpolate(z).coords[0])-m
            if (v@t)*q['ow']*ow<-.9 and abs(e@N)<30: o.append(float(e@N))
    if not o: return l,r
    for k,d in c: S[k]['inner']=S[k]['ow']   # the side toward the other half: nobody walks along there
    o=[v for v in o if abs(v)<16]
    if not o: return l,r
    off_=float(np.median(o)); 
    if not -r-1.5<off_<l+1.5 and not(abs(off_)<2): return l,r   # a curb stands between them
    if l+r>18.5: l,r=(l,16-l) if ow>0 and l<14 else (16-r,r) if ow<0 and r<14 else (l,r)   # the mouth of a side street counted in: measure from the far curb
    m=(l-r)/2; y=[a for a,v in Y if abs(a-m)<1.8 and v>.2]; m=min(y,key=lambda a:abs(a-m)) if y else m; TWIN.append((S[c[0][0]]['n'],S[c[0][0]]['i'],ow,round(l,1),round(r,1),round(off_,1),[(round(a,1),round(v,1)) for a,v in Y],round(l+r,1),round(m,1)))
    for k,d in c: S[k]['full']=max(l,r)
    return (m-.1,r) if ow>0 else (l,-(m+.1))
for c in CH:
    P=np.vstack([(S[k]['P'] if d>0 else S[k]['P'][::-1]) for k,d in c]); P=P[np.r_[True,np.hypot(*np.diff(P,axis=0).T)>.01]]; s=S[c[0][0]]; ow=s['ow']*c[0][1]; l,r,pk,W,Y=sect(P); l,r=halves(c,P,ow,l,r,Y)
    if s['n']=='The Embarcadero' and l and r: l,r=min(l,5.6),min(r,5.6)   # its median is missing from the curb map in places
    if s['tun'] or not l or not r or l+r<3 or l+r>27: l=r=s['w']/2*.55 if s['tun'] else min(s['w'],s['rw']*.6)/2 if s['w']<12 else s['w']/2
    l,r=min(l,11),min(r,11); q=layout(l,r,pk,W,Y,ow)
    if q is None: m=(l-r)/2; q=(9,[(m,l+r,ow)] if ow else [(m-.25*(l+r),(l+r)/2,1),(m+.25*(l+r),(l+r)/2,-1)],0,0)
    if not ow and q[0]<9 and len(q[1])==2 and min(w for _,w,_ in q[1])<2.35:   # too narrow for two cars: half each, or one direction in an alley
        a,b=q[2],q[3]; x0,x1=-r+b,l-a; tw=x1-x0; q=(q[0],[((x0+x1)/2-tw/4,tw/2,1),((x0+x1)/2+tw/4,tw/2,-1)] if tw>=4.6 or s['w']>=10 else [((x0+x1)/2,tw,1)],a,b)
        if len(q[1])==1:
            for k,d in c: S[k]['ow']=d
    for k,d in c: S[k].update(lay=[(o*d,w,(e*d)) for o,w,e in q[1]],l=l if d>0 else r,r=r if d>0 else l,pkL=(q[2],q[3])[::d],cost=q[0],occ=pk[::d])
for s in S:
    if s['ow']==0 and len(s['lay'])==2 and s['lay'][1][0]-s['lay'][0][0]<2.5: m=(s['lay'][0][0]+s['lay'][1][0])/2; s['lay']=[(m-1.25,2.4,s['lay'][0][2]),(m+1.25,2.4,s['lay'][1][2])]
print('one roadway, two lines',TWIN)
for s in S: s['lay'].sort(key=lambda a:a[0]); s['L']=ln(s['P'])
for c in CH:   # a short piece with more lanes than the street has on either side takes its neighbour's
    if sum(S[k]['L'] for k,_ in c)>70: continue
    s=S[c[0][0]]; nb=[(q,e,n,ss) for k,d in c for n,ss in((S[k]['a'],0),(S[k]['b'],1)) for q,e in leg[n] if S[q]['n']==s['n'] and q not in [x for x,_ in c] and abs(S[q]['ow'])==abs(s['ow'])]
    if not nb: continue
    q,e,n,ss=max(nb,key=lambda x:len(S[x[0]]['lay'])); m=len(S[q]['lay'])
    if len(s['lay'])>m:
        for k,d in c:
            f_=1 if (S[k]['P'][-1]-S[k]['P'][0])@(S[q]['P'][-1]-S[q]['P'][0])>0 else -1; S[k]['lay']=sorted([(o*f_,w,x*f_) for o,w,x in S[q]['lay']])
if 'look' in sys.argv:
    for c in CH:
        s=S[c[0][0]]
        if s['w']>=8: print(s['n'][:16],round(sum(S[k]['L'] for k,_ in c)),'ow',s['ow'],'l/r %.1f %.1f'%(s['l'],s['r']),'pk',s['pkL'],'cost %.1f'%s['cost'],[(round(float(a),1),round(float(b),1),e) for a,b,e in s['lay']],[S[k]['i'] for k,_ in c])
    sys.exit()

# ---------- cable car tracks
RL=[np.array(r['p'],float).reshape(-1,2)/20 for r in J(R+'site/data/rails.json')]; f=lambda x,y:next((q for q in RL if math.hypot(q[0][0]-x,q[0][1]-y)<1.5),np.zeros((0,2)))
TR={'Ce':np.vstack([f(-1185,122.45),f(-790,184.85),f(59.7,322.2)]),'Cw':np.vstack([f(943.1,467.6),f(-8.5,315.3),f(-1185,126.05)[::-1]])}
for c in J(R+'raw/cable_lines.json'): TR[c['k']]=np.array(c['p'],float).reshape(-1,2)
tp=[res(p,1.) for p in TR.values()]; tk=cKDTree(np.vstack(tp)); td=np.vstack([(lambda t:t/(np.hypot(*t.T)[:,None]+1e-9))(np.gradient(p,axis=0)) for p in tp])
for s in S:   # the car lane over a track sits on the track
    C=res(cut(s['P'],s['L']*.25,s['L']*.75),3.) if s['L']>12 else s['P']; t=C[-1]-C[0]; t/=np.hypot(*t); N=np.array([-t[1],t[0]]); new=[]; s['cable']=0
    lo,hi=-s['r']+s['pkL'][1]*.95+1.05,s['l']-s['pkL'][0]*.95-1.05; fx=[]
    for o in np.arange(-s['r'],s['l'],.4):   # the tracks that run along this block
        D,i=tk.query(C+N*o); v=td[i]@t; ok=(D<.45)&(abs(v)>.8)
        if ok.mean()>.5:
            f_=(float(np.median((tk.data[i[ok]]-C[ok])@N)),1 if np.median(v[ok])>0 else -1)
            if all(abs(f_[0]-g_[0])>1.2 for g_ in fx): fx.append(f_)
    if not fx: continue
    s['cable']=1; A=[[o,w,e,0] for o,w,e in s['lay']]
    for o,e in fx:
        k=[a for a in A if a[2]==e and not a[3]]
        if k: a=min(k,key=lambda a:abs(a[0]-o)); a[0]=o; a[3]=1
        else: A.append([o,2.8,e,2])   # only the cable car here: others keep clear of it
    A.sort(key=lambda a:(-a[2],a[0])) if not s['ow'] and all(a[3]!=2 for a in A) else A.sort(key=lambda a:a[0])
    fi=[i for i,a in enumerate(A) if a[3]]
    for i in range(fi[-1]+1,len(A)): A[i][0]=max(A[i][0],A[i-1][0]+2.5)
    for i in range(fi[0]-1,-1,-1): A[i][0]=min(A[i][0],A[i+1][0]-2.5)
    for i in range(1,len(A)):
        if fi[0]<i<fi[-1] and not A[i][3]: A[i][0]=(A[i-1][0]+A[i+1][0])/2 if A[i+1][0]-A[i-1][0]>4.9 else 99
    for a in [a for a in A if not a[3]]:
        over=max(a[0]-hi,lo-a[0]); n_=sum(1 for b in A if b[2]==a[2] and b[3]!=2 and b[0]<90)
        if a[0]>90 or over>.35:
            if n_>1 or a[0]>90: A.remove(a)
            else: a[0]=min(max(a[0],lo),hi)
    s['lay']=sorted([(a[0],min(a[1],3.1),a[2]) for a in A if a[3]!=2],key=lambda a:a[0])
    if 'cab' in sys.argv: print(s['n'],s['P'][0].round(),'room %.1f %.1f'%(lo,hi),'tracks',[(round(o,1),e) for o,e in fx],'lanes',[(round(o,1),e) for o,_,e in s['lay']])

# ---------- junctions: blocks too short for a lane of their own belong to the junction
hw=lambda s:max(2,(s['l']+s['r'])/2); un={n:n for n in leg}
def fd(n):
    while un[n]!=n: n=un[n]
    return n
def leg_dir(k,e):
    P=S[k]['P'] if e==0 else S[k]['P'][::-1]; q=cut(P,0,min(S[k]['L'],9)); d=q[-1]-q[0]; return d/np.hypot(*d)
XC=[(np.array(Polygon(o['zone']).buffer(0).centroid.coords[0]),Polygon(o['zone']).buffer(0)) for o in J(R+'raw/st_cross.json') if o['k']!='none' and 'zone' in o]; xt=cKDTree([c for c,_ in XC])
def setback(k,e):   # from the node to just before the crosswalk, and where the crosswalk lies
    s=S[k]; n=s['a'] if e==0 else s['b']; d=leg_dir(k,e); c=0; big=0
    for q,f_ in leg[n]:
        if q==k: continue
        g=leg_dir(q,f_)
        if abs(d[0]*g[1]-d[1]*g[0])>.45: c=max(c,hw(S[q])+abs(S[q]['l']-S[q]['r'])/2,S[q].get('full',0)); big|=wide(S[q])
        elif S[q].get('full') and abs(d[0]*g[1]-d[1]*g[0])>.25 and d@g>0 and S[q]['n']!=s['n']: c=max(c,min(26,S[q]['full']/abs(d[0]*g[1]-d[1]*g[0])))   # Geary or Ellis running into Market at a slant
    if n not in major: return c+(.9 if wide(s) else 3.4),(c+1.7 if not wide(s) and c else None)
    x=None; P0=NP[n]; best=9
    for i in xt.query_ball_point(P0+d*(c+2.6),8):
        q,z=XC[i]; v=q-P0; u=v@d; lat=abs(v[0]*d[1]-v[1]*d[0])
        if lat<4.5 and c-1<u<c+8:
            w=np.array(z.exterior.coords)-P0; us=w@d; la=w@np.array([-d[1],d[0]])
            if np.ptp(la)>np.ptp(us) and np.ptp(us)<8 and abs(u-c-2.6)<best: best=abs(u-c-2.6); x=(u,us.max())
    return (x[1]+.9,x[0]) if x else (c+4.9,c+2.4)
for s in S: s['sb']=None
for k,s in enumerate(S): s['sb']=[setback(k,0),setback(k,1)]
DROP=set()
for k,s in enumerate(S):
    if s['L']<s['sb'][0][0]+s['sb'][1][0]+2.5: DROP.add(k); a,b=fd(s['a']),fd(s['b']); un[a]=b if (b in major or a not in major) else un[a]; un[b]=a if un[a]==a and a!=b else un[b]
GR=collections.defaultdict(set)
for n in leg: GR[fd(n)].add(n)
JN=collections.defaultdict(list)
for k,s in enumerate(S):
    if k not in DROP: JN[fd(s['a'])].append((k,0)); JN[fd(s['b'])].append((k,1))

# ---------- lanes
SPD={}
for l in J(T+'lines.json'):
    try: SPD[(int(float(l['f_node_cnn'])),int(float(l['t_node_cnn'])))]=int(float(l['cnn']))
    except KeyError: pass
LIM={int(float(s['cnn'])):int(float(s['speedlimit'])) for s in J(T+'speed.json') if 'cnn' in s and s.get('speedlimit')}
V=lambda s:LIM.get(SPD.get((s['a'],s['b'])) or SPD.get((s['b'],s['a'])),0)
LN=[]; IN=collections.defaultdict(list); OUT=collections.defaultdict(list); short=lambda p:LineString(p)
def z3(p,tun=None):
    h=gz(p)
    if tun is not None: h=np.interp(np.linspace(0,1,len(p)),[0,1],tun)
    return np.c_[p,h]
for k,s in enumerate(S):
    if k in DROP: continue
    L=s['L']; a,b=s['sb'][0][0],L-s['sb'][1][0]; lim=V(s); v=(lim or (25 if wide(s) else 15))*.447; 
    if not wide(s): v=min(v,5.5)
    row={1:[],-1:[]}
    for o,w,e in s['lay']:
        p=off(res(s['P'],2.),o); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; p=cut(p,a*d[-1]/L,b*d[-1]/L); p=p if e>0 else p[::-1]
        g=LineString(p).intersection(BB); g=max(getattr(g,'geoms',[g]),key=lambda q:q.length)
        if g.is_empty or g.length<3: continue
        q=np.array(g.coords); oa,ob=[not inside(NP[x]) for x in((s['a'],s['b']) if e>0 else (s['b'],s['a']))]; e0=oa or np.hypot(*(q[0]-p[0]))>.05; e1=ob or np.hypot(*(q[-1]-p[-1]))>.05; q=res(q,4.5)
        if not s['tun'] and LineString(q).buffer(.95).difference(RD).area>.6:   # where the curb comes in, the lane gives way
            q=res(q,1.5); m=np.zeros(len(q)); t=np.gradient(q,axis=0); t/=np.hypot(*t.T)[:,None]; N=np.c_[-t[:,1],t[:,0]]
            for i_,c_ in enumerate(q):
                for s_ in(1,-1):
                    u_=LineString([c_-N[i_]*s_*2.5,c_+N[i_]*s_*1.25]).intersection(RD)
                    if not u_.is_empty and RD.contains(Point(c_-N[i_]*s_*2)): x_=max((np.array(v)-c_)@N[i_]*s_ for h_ in getattr(u_,'geoms',[u_]) for v in h_.coords); m[i_]-=s_*max(0,1.2-x_)
            k_=np.r_[[max(m[max(0,i-3):i+4],key=abs) for i in range(len(m))]]; k_=np.convolve(np.pad(k_,4,'edge'),np.ones(9)/9,'valid'); q=q+N*k_[:,None]; q=np.array(LineString(q).simplify(.05).coords); q=res(q,4.5)
        mid=LineString(q); bus=(not s['cable'] or len([1 for x in s['lay'] if x[2]==e])>1) and RED.intersection(mid).length>.5*mid.length if not RED.is_empty else False
        z=(gz(s['P'][0])[0],gz(s['P'][-1])[0])[::1 if e>0 else -1] if s['tun'] else None
        l=dict(id=len(LN),kind='bus' if bus else 'car',pts=z3(q,z),w=min(w,5),v=v,next=[],left=None,right=None,name=s['n'],stop=None,k=k,e=e,o=o)
        if e0: l['edge_in']=True
        if e1: l['edge_out']=True
        if e0 or e1: l['edge']=True
        if s['tun']: l['tunnel']=True
        LN.append(l); row[e].append(l)
    for e,A in row.items():   # from left to right as the driver sees them
        A.sort(key=lambda l:-l['o']*e)
        for i,l in enumerate(A):
            l['i'],l['n']=i,len(A); l['left']=A[i-1]['id'] if i else None; l['right']=A[i+1]['id'] if i+1<len(A) else None
        if not A: continue
        for l in A:
            if 'edge_out' not in l: IN[(k,1 if e>0 else 0)].append(l)
            if 'edge_in' not in l: OUT[(k,0 if e>0 else 1)].append(l)



def room():
    by=collections.defaultdict(list)
    for l in LN: by[l['k']].append(l)
    for A in by.values():
        for it in range(3):
            for l in A:
                for m in A:
                    if m is l or len(m['pts'])<2: continue
                    o=m['o']-l['o']
                    if abs(o)>4.5: continue
                    need=min(2.5,abs(o)); q=m['pts'][:,:2]; g=LineString(q)
                    if g.distance(LineString(l['pts'][:,:2]))>need-.12: continue
                    p=res(l['pts'][:,:2],3.); d=(p[-1]-p[0])/np.hypot(*(p[-1]-p[0])); N=np.array([-d[1],d[0]])*l['e']; sh=np.zeros(len(p))
                    for i,c in enumerate(p): w=(np.array(g.interpolate(g.project(Point(c))).coords[0])-c)@N*np.sign(o); sh[i]=-np.sign(o)*max(0,need-w)*.55 if abs(w)<6 else 0
                    sh=np.convolve(np.pad(sh,3,'edge'),np.ones(7)/7,'valid'); p=p+N*sh[:,None]; l['pts']=np.c_[res(p,4.5),np.zeros(len(res(p,4.5)))]; z=l['pts'][:,:2]; l['pts'][:,2]=gz(z)
room()
def trim(A,d,end):   # every lane of this leg ends (or starts) d meters earlier
    for l in A:
        q=l['pts']; L=ln(q[:,:2])
        if L<d+6: return False
    for l in A:
        q=l['pts'][:,:2]; L=ln(q); q=cut(q,0,L-d) if end else cut(q,d,L); z=l['pts'][:,2]; u=np.linspace(0,1,len(q)); l['pts']=np.c_[q,gz(q) if not l.get('tunnel') else np.interp(u,np.linspace(0,1,len(z)),z)]
    return True
def both(t,d):   # a leg with its lanes in and out
    a=[l for l in IN.get(t,[])]; b=[l for l in OUT.get(t,[])]; ok=all(ln(l['pts'][:,:2])>d+6 for l in a+b)
    if ok: trim(a,d,1); trim(b,d,0)
    return ok
NT=0; NJ=0
for j,E in JN.items():   # lanes of two streets that lie on each other near the corner, or a straight way on that would jump sideways: the lanes end sooner
    for it in range(9):
        hit=set(); TT=[(t,[(l,1) for l in IN.get(t,[])]+[(l,0) for l in OUT.get(t,[])]) for t in E]; end=lambda l,e:(lambda q,L:LineString(cut(q,max(0,L-14),L) if e else cut(q,0,min(14,L))))(l['pts'][:,:2],ln(l['pts'][:,:2]))
        Q=[(t,[(end(l,e),l,e) for l,e in A]) for t,A in TT if A]
        for x in range(len(Q)):
            for y in range(x+1,len(Q)):
                if S[Q[x][0][0]]['tun']!=S[Q[y][0][0]]['tun']: continue
                if any(g.distance(h)<1.9 for g,_,_ in Q[x][1] for h,_,_ in Q[y][1]): hit|={Q[x][0],Q[y][0]}
        for t,A in Q:
            for g,l,e in A:
                if not e: continue
                p=np.array(g.coords); d=p[-1]-p[-2] if len(p)>1 else None; d=d/np.hypot(*d); c=[]
                for t2,B in Q:
                    if t2==t: continue
                    for h,m,e2 in B:
                        if e2: continue
                        q=np.array(h.coords); v=q[1]-q[0]; v=v/np.hypot(*v)
                        if v@d>.9: w=q[0]-p[-1]; c.append((abs(w[0]*d[1]-w[1]*d[0]),float(w@d),t2))
                if c:
                    lat,D,t2=min(c)
                    if lat>.5 and D<3.6*lat and D<16: hit|={t,t2}
        if not hit: break
        r=[both(t,1.5) for t in hit]; NT+=sum(r); NJ+=it==0
        if not any(r): break
print('lanes cut back near corners',NJ,NT)
# ---------- turn rules from the city's signs
NO=collections.defaultdict(list); MUST=collections.defaultdict(set); BUSY=[]
for s in J(T+'signs.json'):
    c=s['sign_code']; t=s.get('legend','').upper()
    if s.get('status_code') not in('IS','PI') or 'shape' not in s or not re.match(r'R3-|R13|R33|R10-11',c): continue
    m=re.search(r'(NORTH|SOUTH|EAST|WEST)BOUND',s.get('corner_side_facing','')); p=xy(s['shape']['coordinates'])[0]
    if not m: continue
    n=al(int(float(s['cnn']))) if s.get('cnn') else 0
    if n not in leg:
        c_=[(math.hypot(*(NP[q]-p)),q) for q in major]; d,n=min(c_) if c_ else (99,0)
        if d>32: continue
    h=m[1][0]; tm=re.findall(r'(\d{1,2})(?::(\d\d))?\s*([AP])M?\s*-\s*(\d{1,2})(?::(\d\d))?\s*([AP])M?',t); hr=[[int(a)%12+(12 if x=='P' else 0),int(b)%12+(12 if y=='P' else 0)] for a,_,x,b,_,y in tm] or None
    red='ON RED' in t
    if 'NO TURNS' in t: NO[(n,h)]+=[('L',red,hr),('R',red,hr)]
    elif 'NO TURN ON RED' in t: NO[(n,h)]+=[('L',True,hr),('R',True,hr)]
    elif 'NO LEFT TURN' in t: NO[(n,h)].append(('L',red,hr))
    elif 'NO RIGHT TURN' in t: NO[(n,h)].append(('R',red,hr))
    elif 'MUST TURN RIGHT' in t or 'RIGHT TURN ONLY' in t: MUST[(n,h)].add('R')
    elif 'MUST TURN LEFT' in t or 'LEFT TURN ONLY' in t: MUST[(n,h)].add('L')

# ---------- junctions: control and turns
CY=60.; SCR={('Kearny','Clay'),('Kearny','Jackson'),('Kearny','Washington'),('Stockton','Sacramento'),('Montgomery','Bush'),('Montgomery','California'),('Stockton','Clay'),('Stockton','Washington'),('Stockton','Jackson')}
SIGS=[]; SID={}; AXN={}; AXD={}; TU=[]; JU=[]
def streets(j): return {S[k]['n'].split()[0] for n in GR[j] for k,_ in leg[n]}
for j in JN:
    ns=[n for n in GR[j] if n in SIG]
    if not ns or not any(inside(NP[n]) for n in GR[j]): continue
    n=ns[0]; m=sig.get(n); nm=streets(j); scr=any(a in nm and b in nm for a,b in SCR)
    if not BB.contains(Point(NP[n][0],NP[n][1])): pass
    a=m['a'] if m else math.atan2(*leg_dir(*leg[n][0])[::-1]); q=(m['x'],m['y']) if m else NP[n]
    # the directions that meet here; each gets a green of its own (three on Columbus Avenue, which cuts across the grid)
    dn=collections.defaultdict(complex)
    for k,e in JN[j]:
        if IN.get((k,e)): h=leg_dir(k,e); dn[S[k]['n']]+=np.exp(2j*math.atan2(h[1],h[0]))
    grp=[]
    for nn,z in sorted(dn.items(),key=lambda x:abs(math.sin(np.angle(x[1])/2-a))):
        t=np.angle(z)/2
        for g in grp:
            if abs(math.sin(t-g[0]))<.45: g[1].append(nn); break
        else: grp.append((t,[nn]))
    AXN[j]={nn:min(i,2) for i,g in enumerate(grp) for nn in g[1]}; AXD[len(SIGS)]=[g[0] for g in grp][:3]; tri=len(grp)>2
    if tri: print('three greens',sorted(nm),[g[1] for g in grp])
    SID[j]=len(SIGS); SIGS.append(dict(id=len(SIGS),cnn=n,x=q[0],y=q[1],a=a,cycle=CY,off=0.,green=[[0,14],[20,34],[40,54]] if tri else [[0,18],[22.5,40.5]] if scr else [[0,25.5],[30,55.5]],yellow=3.5,allred=1.,**({'people':[45,60]} if scr and not tri else {}),dirs=[round(float(z),3) for z in AXD[len(SIGS)]],name=' & '.join(sorted(nm)[:3]),j=j))
def bez(A,ta,B,tb):
    D=np.hypot(*(B-A)); c=float(ta@tb); h=D*(.36 if c>.5 else .552*(1/1.414)*1.0); t=np.linspace(0,1,41)[:,None]; p=(1-t)**3*A+3*(1-t)**2*t*(A+ta*h)+3*(1-t)*t*t*(B-tb*h)+t**3*B; return res(p,1. if c<.97 else 2.5)
dv=lambda p:(p[-1]-p[0])/np.hypot(*(p[-1]-p[0])); ed=lambda l,a:dv(l['pts'][:,:2][-2:] if a else l['pts'][:,:2][:2])
for j,E in JN.items():
    if not any(inside(NP[n]) for n in GR[j]): continue
    jn=dict(id=len(JU),type='free',sig=SID.get(j),nodes=sorted(GR[j]),turns=[],lanes=[]); JU.append(jn); ctl=[]
    for k,e in E:
        A=IN.get((k,e),[])
        if not A: continue
        n=S[k]['a'] if e==0 else S[k]['b']; h=-leg_dir(k,e); hd=head(h); ax=None; typ=None
        if j in SID: ax=AXN[j].get(S[k]['n'],0); typ='signal'
        elif hd in STOP.get(n,()) : typ='stop'
        elif not wide(S[k]) and any(wide(S[q]) for q,_ in E): typ='stop'
        elif n in flash: typ='stop'   # Powell at California: a flashing red and the cable cars' own signal tower
        elif S[k]['n'].startswith('Mason') and math.hypot(NP[n][0]+391,NP[n][1]-564)<16: typ='stop'   # the cable car swings across here
        ctl.append(typ); O=[]
        for q,f_ in E:
            B=OUT.get((q,f_),[])
            if not B or q==k: continue
            g=leg_dir(q,f_); c=float(h@g); x=float(h[0]*g[1]-h[1]*g[0]); O.append((math.atan2(x,c),q,B))
        mv={}
        for an,q,B in O:
            m='S' if abs(an)<.62 else 'L' if an>0 else 'R'
            if abs(an)>(1.9 if S[q]['n']==S[k]['n'] else 2.6): continue   # no U-turns
            if m=='S' and m in mv and abs(mv[m][0][0])<=abs(an): m='L' if an>mv[m][0][0] else 'R'
            mv.setdefault(m,[]).append((an,q,B))
        ban={m for m,red,hr in NO[(n,hd)] if not red and not hr}; tim={m:hr for m,red,hr in NO[(n,hd)] if not red and hr}; nr={m for m,red,hr in NO[(n,hd)] if red}
        if len(set(mv)-ban)>0: mv={m:x for m,x in mv.items() if m not in ban}
        nl=len(A); mu=MUST[(n,hd)]; use={m:[] for m in mv}
        for i in range(nl):
            if 'S' in mv and not(nl>1 and('R' in mu and i==nl-1 and 'R' in mv or 'L' in mu and i==0 and 'L' in mv)): use['S'].append(i)
        if 'S' not in mv and 'L' in mv and 'R' in mv and nl>1: use['L']=list(range((nl+1)//2)); use['R']=list(range(nl//2,nl))
        elif 'S' not in mv and len(mv)==1: use[next(iter(mv))]=list(range(nl))
        else:
            if 'L' in mv: use['L']=[0]
            if 'R' in mv: use['R']=[nl-1]
        for l in A:
            l['stop']=dict(at=round(float(ln(l['pts'][:,:2])),2),type=typ,sig=SID.get(j),ax=ax) if typ else None
        jn['lanes']+=[l['id'] for l in A]
        for m,X in mv.items():
            for an,q,B in X:
                B=[b for b in B if b['kind']!='bus'] or B; nb=len(B); I=use[m]
                for t_,i in enumerate(I):
                    l=A[i]
                    if m=='S':   # keep to the lane that lies ahead
                        p,t=l['pts'][-1,:2],ed(l,1); la=[abs((b['pts'][0,:2]-p)@np.array([-t[1],t[0]])) for b in B]; c=int(np.argmin(la))
                        if la[c]>3.4 and len(I)>1 and any(x['m']=='S' and x['from']==l['id'] for x in TU): continue
                        c=[c]
                    elif m=='L': c=[min(t_,nb-1)]
                    else: c=[max(0,nb-1-(len(I)-1-t_))]
                    for ci in c:
                        b=B[ci]; P=bez(l['pts'][-1,:2],ed(l,1),b['pts'][0,:2],ed(b,0)); tt=dict(id=0,kind='turn',pts=P,w=min(l['w'],b['w'],3.4),v=min(l['v'],b['v']) if m=='S' else min(l['v'],{'L':6.2,'R':4.6}[m]),next=[b['id']],left=None,right=None,name=l['name'],stop=None,m=m,j=jn['id'],to=b['id'],ax=ax,sig=SID.get(j),typ=typ,wd=wide(S[k]),**{'from':l['id']})
                        if m!='S' and typ=='signal': tt['onred']=(m=='R' or (S[k]['ow']!=0 and S[q]['ow']!=0)) and m not in nr
                        if m in tim: tt['closed']=tim[m]
                        TU.append(tt); jn['turns'].append(tt)
    def link(l,b,m,q0):
        k=l['k']; typ=l['stop'] and l['stop']['type']; P=bez(l['pts'][-1,:2],ed(l,1),b['pts'][0,:2],ed(b,0)); tt=dict(id=0,kind='turn',pts=P,w=min(l['w'],b['w'],3.4),v=min(l['v'],b['v']) if m=='S' else min(l['v'],{'L':6.2,'R':4.6}[m]),next=[b['id']],left=None,right=None,name=l['name'],stop=None,m=m,j=jn['id'],to=b['id'],ax=l['stop'] and l['stop']['ax'],sig=SID.get(j),typ=typ,wd=wide(S[k]),**{'from':l['id']}); TU.append(tt); jn['turns'].append(tt)
    has={t['from'] for t in jn['turns']}; got={t['to'] for t in jn['turns']}
    for k,e in E:
        for l in IN.get((k,e),[]):
            if l['id'] in has: continue
            sib=[t for t in jn['turns'] if LN[t['from']]['k']==k]
            if not sib: continue
            t=min(sib,key=lambda t:(abs(LN[t['from']]['i']-l['i']),t['m']!='S')); X=[LN[t['to']]]+[b for q,f_ in E for b in OUT.get((q,f_),[]) if b['k']==LN[t['to']]['k'] and b['id'] not in got]; link(l,min(X,key=lambda b:np.hypot(*(b['pts'][0,:2]-l['pts'][-1,:2]))) if t['m']=='S' else X[0],t['m'],0)
        for b in OUT.get((k,e),[]):
            if b['id'] in {t['to'] for t in jn['turns']}: continue
            sib=[t for t in jn['turns'] if LN[t['to']]['k']==k]
            if not sib: continue
            t=min(sib,key=lambda t:(t['m']!='S',abs(LN[t['to']]['i']-b['i']))); link(LN[t['from']],b,t['m'],0)
    jn['type']='signal' if j in SID else 'allway' if ctl and all(c=='stop' for c in ctl) and len(ctl)>1 else 'stop' if 'stop' in ctl else 'free'
for i,t in enumerate(TU): t['id']=len(LN)+i; LN[t['from']]['next'].append(t['id'])

# ---------- lanes with no way on, or that lead nowhere, go
ALL={x['id']:x for x in LN+TU}
while 1:
    ok={i for i,x in ALL.items() if x.get('edge_out')}; rev=collections.defaultdict(list)
    for i,x in ALL.items():
        for n in x['next']: rev[n].append(i)
    q=list(ok)
    while q:
        for p in rev[q.pop()]:
            if p not in ok: ok.add(p); q.append(p)
    fr={i for i,x in ALL.items() if x.get('edge_in')}; q=list(fr)
    while q:
        for p in ALL[q.pop()]['next']:
            if p in ALL and p not in fr: fr.add(p); q.append(p)
    bad=set(ALL)-(ok&fr)
    if not bad: break
    for i in bad: del ALL[i]
    for x in ALL.values(): x['next']=[n for n in x['next'] if n in ALL]
LOST=[x for x in LN if x['id'] not in ALL]; LN=[x for x in LN if x['id'] in ALL]; TU=[x for x in TU if x['id'] in ALL]
for x in LN:
    for s_ in('left','right'):
        if x[s_] not in ALL: x[s_]=None
for j in JU: j['turns']=[t for t in j['turns'] if t['id'] in ALL]; j['lanes']=[i for i in j['lanes'] if i in ALL]

# ---------- who gives way to whom
for jn in JU:
    X=jn['turns']; L=[LineString(t['pts']) for t in X]
    for t in X: t['conf']=[]; t['yield']=[]
    for a in range(len(X)):
        for b in range(a):
            t,u=X[a],X[b]
            if t['from']==u['from'] or L[a].distance(L[b])>1.7: continue
            if t['m']=='S'==u['m'] and ALL[t['from']]['k']==ALL[u['from']]['k'] and t['to']!=u['to']: continue
            t['conf'].append(u['id']); u['conf'].append(t['id'])
            for p,q in((t,u),(u,t)):   # p gives way to q
                opp=ALL[p['from']]['k']!=ALL[q['from']]['k']
                if not opp: 
                    continue
                if jn['type']=='signal': y=p['ax']==q['ax'] and p['m']=='L' and q['m']!='L'
                elif jn['type']=='allway': y=False
                else:
                    r=lambda z:(z['typ']=='stop',not z['wd']); y=r(p)>r(q) or r(p)==r(q) and p['m']=='L' and q['m']!='L'
                if y: p['yield'].append(q['id'])
pickle.dump(dict(S=S,LN=LN,TU=TU,JU=JU,SIGS=SIGS,JN=dict(JN),GR=dict(GR),leg=dict(leg),NP=NP,DROP=DROP,major=major,TR=TR,SID=SID,LOST=LOST),open(T+'graph.pkl','wb'))
c=collections.Counter; print('blocks',len(S),'inside junctions',len(DROP),'lanes',len(LN),c(x['kind'] for x in LN),'dropped',len(LOST),c(x['name'] for x in LOST).most_common(12)); print('turns',len(TU),c(t['m'] for t in TU),'on red',sum(bool(t.get('onred')) for t in TU),'timed',sum('closed' in t for t in TU)); print('junctions',c(j['type'] for j in JU),'signals',len(SIGS),'edge in/out',sum('edge_in' in l for l in LN),sum('edge_out' in l for l in LN)); print('must',len(MUST),'no',len(NO)); print('speeds',c(round(l['v']/.447) for l in LN))
R_=[]
for t in TU:
    p=t['pts']; d=np.diff(p,axis=0); a=np.unwrap(np.arctan2(d[:,1],d[:,0])); s_=np.hypot(*d.T); k_=np.abs(np.diff(a))/((s_[1:]+s_[:-1])/2); R_.append((1/max(k_.max() if len(k_) else 0,1e-3)))
R_=np.array(R_); print('tightest turn radius m',np.sort(R_)[:12].round(1),'under 3.5:',[(t['name'],ALL[t['to']]['name'],t['m'],round(float(r),1),t['pts'][0].round(0).tolist()) for t,r in zip(TU,R_) if r<3.2][:20])
