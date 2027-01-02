# things for walkers to do: shop doors, windows, bus stops, benches, each tied to the sidewalk beside it -> adds "spots" to traffic.json
# door: go in, stay, come out. window: stand and look. bus: wait, board, get off. sit: a place on a bench. usage: python3 tools/tr_spots.py raw/traffic/traffic.json [...]
import json,sys,gzip,base64,numpy as np
from scipy.spatial import cKDTree
R='/home/user/sf/'; F=json.loads(gzip.decompress(base64.b64decode(json.load(open(R+'site/data/fronts.json'))['z']))); D=json.load(open(R+'site/data/street.json'))
for f in sys.argv[1:]:
    t=json.load(open(f)); X0,Y0,X1,Y1=t['area']; P=[];own=[]
    for w in t['walks']:
        p=np.array(w['pts'],float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]
        if d[-1]<8: continue
        s=np.linspace(1,d[-1]-1,max(2,int(d[-1]/.5))); q=np.c_[[np.interp(s,d,p[:,k]) for k in range(3)]].T; g=np.gradient(q[:,:2],axis=0); g/=np.hypot(*g.T)[:,None]+1e-9; P.append(np.c_[q,s,g]); own+=[(w['id'],w['w'])]*len(s)
    P=np.vstack(P); T=cKDTree(P[:,:2]); O=[]
    def spot(k,x,y,yaw,q,far,away=None,cap=99,**o):
        if not(X0<x<X1 and Y0<y<Y1): return
        d,i=T.query([x,y]); 
        if d>far: return
        v=P[i,:2]-[x,y]; wid,hw=own[i][0],own[i][1]/2
        if away is not None and d>.8 and v@away/d<.75: return   # the sidewalk has to lie in front of the door
        O.append(dict(k=k,walk=wid,at=round(float(P[i,3]),2),x=round(float(x),2),y=round(float(y),2),z=round(float(P[i,2]),2),yaw=round(float(np.angle(np.exp(1j*yaw))),3),q=round(float(q),2),cap=cap,**o))
    nf=0
    for x in F:
        if not x.get('g') or x.get('up'): continue
        a,e=np.array(x['a']),np.array(x['e']); L=np.hypot(*(e-a)); 
        if L<2: continue
        u=(e-a)/L; n=np.array([u[1],-u[0]]); at=lambda v,o:a+u*v+n*o; sg=any(z and z[0]=='sg' for z in x.get('x',[])); yi=np.arctan2(-n[1],-n[0]); nf+=1
        for g in x['g']:
            o=g[5] if len(g)>5 and isinstance(g[5],dict) else {}
            if g[0]=='s' and o.get('d') and isinstance(o['d'],list):
                dd=o['d'] if isinstance(o['d'][0],list) else [o['d']]
                for z in dd[:2]: spot('door',*at((z[0]+z[1])/2,.15),yi,1 if sg else .5,6,n)
                wide=[(g[1],dd[0][0]),(dd[0][1],g[2])]
            elif g[0]=='s': wide=[(g[1],g[2])]
            elif g[0]=='n': spot('door',*at((g[1]+g[2])/2,.25),yi,.35,6,n); wide=[]
            else:
                if g[0]=='d' and g[2]-g[1]<2.2: spot('door',*at((g[1]+g[2])/2,.2),yi,.12,6,n)
                wide=[]
            if sg and g[3]<1.3:
                for p,q in wide:
                    if q-p>1.4: spot('window',*at((p+q)/2,.75),yi,.5,5,n,cap=2)
    for x,y,a in D['bench']: 
        spot('sit',x,y,a+np.pi/2,.8,6,cap=2)
    LN={l['id']:np.array(l['pts'],float) for l in t['lanes']}; nb=0
    for s in t['stops']:
        if s['kind']!='bus' or s['lane'] not in LN: continue
        p=LN[s['lane']]; d=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; z=min(s['at'],d[-1]); c=np.array([np.interp(z,d,p[:,k]) for k in range(2)]); b=np.array([np.interp(min(z+1,d[-1]),d,p[:,k])-np.interp(max(0,z-1),d,p[:,k]) for k in range(2)]); b/=np.hypot(*b)+1e-9; r=np.array([b[1],-b[0]])
        j=[i for i in T.query_ball_point(c+b*3+r*6,7) if (P[i,:2]-c)@r>1.5]
        if not j: continue
        i=min(j,key=lambda i:abs((P[i,:2]-c)@b-4)+.3*((P[i,:2]-c)@r)); hw=own[i][1]/2; q=P[i,:2]-r*max(0,hw-.35)   # near the curb, by the front door
        O.append(dict(k='bus',walk=own[i][0],at=round(float(P[i,3]),2),x=round(float(q[0]),2),y=round(float(q[1]),2),z=round(float(P[i,2]),2),yaw=round(float(np.arctan2(-r[1]-b[1]*.5,-r[0]-b[0]*.5)),3),q=.7,cap=7,lane=s['lane'],s=round(float(z),1))); nb+=1
    t['spots']=O; json.dump(t,open(f,'w'),separators=(',',':')); import collections; print(f,nf,'fronts',dict(collections.Counter(o['k'] for o in O)),'spots, stops',sum(s['kind']=='bus' for s in t['stops']))
