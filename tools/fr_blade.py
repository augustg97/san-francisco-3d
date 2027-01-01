# Signs that stand out from the wall, found in the air: Mapillary's outlines of shop signs in all placed photos around a front vote on small cubes of space; a blade sign is a thin upright plate of votes.
import os; [os.environ.setdefault(k,"1") for k in("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")]
import sys,json,math,glob,cv2,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); import fr_pose as FP, mly_det as D, fr_skin as K; from fr_shot import pose; from scipy import ndimage as nd; cv2.setNumThreads(1)
R='/home/user/sf/raw/'; Q=json.load(open(R+'picked.json')); W=2048; SG=('object--sign--store','object--banner','object--sign--advertisement'); ST=.12
from pano import Pano,local
IDS=[i for i in Q if os.path.exists(R+f'det/{i}.json') and os.path.exists(R+f'pose2/{i}.json')]; XY=np.array([local(*Q[i]['computed_geometry']['coordinates'])[:2] for i in IDS]); C={}
def shot(i):
    if i in C: return C[i]
    r=None
    try:
        q=Q[i]; 
        ps,p=pose(q)
        if p[4]<=4:
            m=np.zeros((W//2,W),np.uint8); n=0; G=[]
            for v,g in D.raw(i):
                if isinstance(v,str) and v in SG:
                    for r_ in D.rings(g): cv2.fillPoly(m,[np.int32(np.round(r_*[W,W//2]))],1); n+=1; G.append(r_)
            pn=Pano(q,ps); pn.W,pn.H=W,W//2; r=(pn,m,G) if n else (pn,None,G)
    except Exception as e: r=None
    if len(C)>900: C.clear()
    C[i]=r; return r
def frame(f):
    a,e=np.array(f['a']),np.array(f['e']); L=math.dist(a,e); t=(e-a)/L; return a,t,np.array([t[1],-t[0]])
def outline(pn,G,a,t,n,r,z0):
    # the outline round the sign's middle in one photo, laid on the plane of the sign: (n,2) of outward distance and height
    c=np.r_[a+t*r['u']+n*sum(r['o'])/2,z0+sum(r['z'])/2]; best=None; P0=a+t*r['u']
    for g in G:
        if len(g)<3 or np.ptp(g[:,0])>.3: continue
        lon=(g[:,0]-.5)*2*np.pi; lat=(.5-g[:,1])*np.pi; d=np.stack([np.cos(lat)*np.sin(lon),-np.sin(lat),np.cos(lat)*np.cos(lon)],-1)@pn.R; k=d[:,:2]@t; b=(P0-pn.c[:2])@t; 
        if (np.abs(k)<1e-3).any(): continue
        q=b/k
        if (q<.5).any() or (q>60).any(): continue
        X=pn.c+d*q[:,None]; o=(X[:,:2]-P0)@n; z=X[:,2]-z0; h=np.stack([o,z],-1).astype(np.float32); j=cv2.pointPolygonTest(h.reshape(-1,1,2),(float(sum(r['o'])/2),float(sum(r['z'])/2)),True)
        if j>-.35 and (best is None or j>best[0]): best=(j,h)
    return None if best is None else best[1]
def bb(h): return np.array([h[:,0].min(),h[:,0].max(),h[:,1].min(),h[:,1].max()])
def iou(p,q):
    w=min(p[1],q[1])-max(p[0],q[0]); h=min(p[3],q[3])-max(p[2],q[2]); i=max(w,0)*max(h,0); return i/((p[1]-p[0])*(p[3]-p[2])+(q[1]-q[0])*(q[3]-q[2])-i)
def views(f,r):
    # its size by the middle of all side views, and the best photo of each face
    a,t,n=frame(f); c=np.r_[a+t*r['u']+n*sum(r['o'])/2,f['z0']+sum(r['z'])/2]; I=np.argsort(np.hypot(*(XY-c[:2]).T))[:70]; V=[]
    for i in I:
        s=shot(IDS[i])
        if s is None or s[1] is None: continue
        d=s[0].c-c; k=d[:2]@t; o=d[:2]@n; l=np.linalg.norm(d)
        if o<0.5 or l>22 or abs(k)/l<.42: continue
        h=outline(s[0],s[2],a,t,n,r,f['z0'])
        if h is None: continue
        b=bb(h)
        if not(.3<b[1]-b[0]<3 and .3<b[3]-b[2]<9 and b[0]>-.9): continue
        V.append([abs(k)/l/max(l,3.5)*(1.25 if Q[IDS[i]]['creator']['username']=='marker_geo1' else 1),'l' if k<0 else 'r',IDS[i],b,h])
    if len(V)<2: return None
    M=np.array([[iou(v[3],w[3]) for w in V] for v in V]); j=int(M.sum(1).argmax()); K_=[v for v,m in zip(V,M[j]) if m>.5]
    if len(K_)<2 or len(K_)<.34*len(V): return None
    B=np.median([v[3] for v in K_],0); out={}
    for v in K_:
        sz=(v[3][1]-v[3][0])/(B[1]-B[0]),(v[3][3]-v[3][2])/(B[3]-B[2])
        q=v[0]*(1-min(.6,abs(np.log(sz[0])))*1.2)*(1-min(.6,abs(np.log(sz[1]))))
        if v[1] not in out or out[v[1]][0]<q: out[v[1]]=[q,v[2],v[3].round(3).tolist(),v[4].round(3).tolist()]
    b=B.copy(); w=b[1]-b[0]; b[0]=max(b[0],.04); b[1]=b[0]+w; return dict(b=b.round(2).tolist(),n=len(K_),v={k:v[1:] for k,v in out.items()})
def face(f,r,v,P=72):
    # the sign's own outline fills the picture; outside it is clear
    from fr_shot import fetch
    p=fetch(v[0]); pn=Pano(Q[v[0]],pose(Q[v[0]])[0]); pn._i=cv2.imread(p); return crop(f,r,v,pn,P)
def crop(f,r,v,pn,P=72):
    a,t,n=frame(f); pn.H,pn.W=pn._i.shape[:2]; o0,o1,z0,z1=v[1]; B=r['b']; sc=min(1,300/(P*(B[3]-B[2]))); w,h=max(8,int((B[1]-B[0])*P*sc)),max(8,int((B[3]-B[2])*P*sc)); q=2; o=o0+(np.arange(w*q)+.5)/(w*q)*(o1-o0); o=o if r['sd']=='l' else o[::-1]; z=z1-(np.arange(h*q)+.5)/(h*q)*(z1-z0); oo,zz=np.meshgrid(o,z); X=np.stack([a[0]+t[0]*r['u']+n[0]*oo,a[1]+t[1]*r['u']+n[1]*oo,f['z0']+zz],-1); im=pn.sample(X)[0]
    H=np.array(v[2],np.float32); px=np.stack([(H[:,0]-o0)/(o1-o0)*w*q,(z1-H[:,1])/(z1-z0)*h*q],-1); px[:,0]=px[:,0] if r['sd']=='l' else w*q-px[:,0]; m=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(m,[np.int32(px)],255)
    hu=cv2.convexHull(np.int32(px)); 
    if cv2.contourArea(np.float32(px))>.86*cv2.contourArea(np.float32(hu)): m[:]=0; cv2.fillPoly(m,[hu],255)
    l=im[m>0]; g=float(np.clip(205/max(40,np.percentile(l.max(-1),90)),.85,1.7)) if len(l) else 1; im=np.clip(im*g,0,255).astype(np.uint8)
    return cv2.resize(np.dstack([im,m]),(w,h),interpolation=cv2.INTER_AREA)
def find(f,dbg=0):
    a,e=np.array(f['a']),np.array(f['e']); L=math.dist(a,e); t=(e-a)/L; n=np.array([t[1],-t[0]]); mid=(a+e)/2+n*6; d=np.hypot(*(XY-mid).T); I=np.argsort(d); S=[]
    for i in I[:60]:
        if d[i]>L/2+22: break
        s=shot(IDS[i]); 
        if s is None: continue
        o=(s[0].c[:2]-a)@n
        if 2.5<o<24: S.append(s)
        if len(S)>=16: break
    if len(S)<4: return []
    us=np.arange(-.3,L+.31,ST); Z=np.arange(f['z0']+2.2,f['z0']+min(f['top']+2,19.),ST); O=np.arange(.06,2.5,ST); u,z,o=np.meshgrid(us,Z,O,indexing='ij'); P=np.stack([a[0]+t[0]*u+n[0]*o,a[1]+t[1]*u+n[1]*o,z],-1).reshape(-1,3).astype(np.float32); V=np.zeros(len(P),np.float32); N=np.zeros(len(P),np.float32)
    for pn,m,_ in S:
        x,y,r=pn.uv(P); w=np.clip((26-r)/14,0,1)
        if m is not None: V+=w*m[np.clip((y+.5).astype(int),0,W//2-1),(x+.5).astype(int)%W]
        N+=w
    v=(V/np.maximum(N,1e-3)).reshape(u.shape); v[(V.reshape(u.shape)<2.)]=0; out=[]
    for th in (.45,.58,.7,.8):
        l,c=nd.label(v>th)
        for q,b in enumerate(nd.find_objects(l)):
            g=l[b]==q+1; du,dz,do=[k*ST for k in g.shape]
            if du>1.02 or do<.45 or dz<.4 or do>2.3 or O[b[2].start]>.7 or g.sum()/g.size<.38 or du>.45+.7*max(do,dz): continue
            w=v[b]*g; uc=float((w.sum((1,2))*us[b[0]]).sum()/w.sum()); pr=g.any(0); zz=np.where(pr.mean(1)>.4)[0]; oo=np.where(pr.mean(0)>.4)[0]
            if len(zz)<3 or len(oo)<3: continue
            r=dict(u=round(uc,2),z=[round(float(Z[b[1]][zz[0]]-f['z0']-ST/2),2),round(float(Z[b[1]][zz[-1]]-f['z0']+ST/2),2)],o=[round(float(O[b[2]][oo[0]]-ST/2),2),round(float(O[b[2]][oo[-1]]+ST/2),2)],s=round(float(w.sum()/g.sum()),2),n=len(S),v=round(float(V.reshape(u.shape)[b][g].mean()),1))
            if not any(abs(r['u']-k['u'])<.8 and min(r['z'][1],k['z'][1])>max(r['z'][0],k['z'][0]) for k in out): out.append(r)
    return out
def crops():
    # photo by photo: each is fetched once, cut and thrown away again
    from fr_shot import fetch; from concurrent.futures import ThreadPoolExecutor
    os.makedirs(R+'blade',exist_ok=True); FR={f['k']:f for f in K.fronts()}; A={}; [A.update(json.load(open(g))) for g in glob.glob(R+'blades_[0-9].json')]; by={}
    for k,L in A.items():
        for j,r in enumerate(L):
            for sd,v in r['v'].items():
                if not os.path.exists(R+f'blade/{k}_{j}_{sd}.png'): by.setdefault(v[0],[]).append((k,j,sd,r,v))
    print(len(A),'fronts',len(by),'photos',flush=True)
    def do(i):
        try:
            p=fetch(i); 
            if not p: return
            pn=Pano(Q[i],pose(Q[i])[0]); pn._i=cv2.imread(p); os.remove(p)
            for k,j,sd,r,v in by[i]: cv2.imwrite(R+f'blade/{k}_{j}_{sd}.png',crop(FR[k],dict(r,sd=sd),v,pn))
        except Exception as e: print(i,repr(e)[:100],flush=True)
    with ThreadPoolExecutor(6) as ex:
        for n,_ in enumerate(ex.map(do,by)):
            if n%100==0: print(n,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='crop': crops(); sys.exit()
    ids=sys.argv[1:]; FR=K.fronts(); OUT={}
    if ids[0]=='all': k,n=map(int,ids[1].split('/')); J=sorted(FR,key=lambda f:(round(f['a'][0]/60),f['a'][1]))[len(FR)*k//n:len(FR)*(k+1)//n]
    else: J=[f for f in FR if f['k'] in ids]
    for c,f in enumerate(J):
        r=find(f,ids[0]!='all' and len(ids)<6)
        r=[dict(x,**w) for x in r for w in [views(f,x)] if w]; g=[]
        for x in sorted(r,key=lambda x:-x['n']):     # one sign found twice
            if not any(abs(x['u']-y['u'])<1.2 and iou(x['b'],y['b'])>.3 for y in g): g.append(x)
        r=g
        if r: OUT[f['k']]=r
        if ids[0]!='all': r and print(f['k'],r,flush=True)
        elif c%200==0: print(c,len(J),len(OUT),flush=True); json.dump(OUT,open(R+f'blades_{k}.json','w'))
    if ids[0]=='all': json.dump(OUT,open(R+f'blades_{k}.json','w')); print('end',len(OUT))
