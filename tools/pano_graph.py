# tie the photos to each other by the cracks and paint they share, then solve all positions together. -> raw/pose_<creator>.json
import sys; sys.path.insert(0,'/home/user/sf/tools')
from pano import *
from multiprocessing import Pool
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.spatial import cKDTree
cv2.setNumThreads(1); TAGS=dict(a.split('=') for a in sys.argv[1:]); PX=.05; r=9.5; n=int(2*r/PX)|1
Q={q['id']:q for q in json.load(open(R+'mly_pilot.json'))}; F=[dict(f,tag=t,H=float(h)) for t,h in TAGS.items() for f in json.load(open(R+f'fit_{t}.json'))]
yaw=lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
G=(np.arange(n)-n//2)*PX; GX,GY=np.meshgrid(G,-G)
def hp(g): g=g.astype(np.float32); a=g-cv2.GaussianBlur(g,(0,0),9); d=np.sqrt(cv2.GaussianBlur(a*a,(0,0),18))+3; return np.clip(a/d,-2.5,2.5)
def top(i):  # north-up road picture around the start pose, 5 cm
    f=F[i]; p=Pano(Q[f['id']]); p.R=p.R@yaw(f.get('a0',0)).T; im=cv2.cvtColor(p.img(),cv2.COLOR_BGR2GRAY); c=np.array([f['x0'],f['y0'],0.]); c[2]=ground(c[:1,None],c[1:2,None])[0,0]+f['H']; X,Y=c[0]+GX,c[1]+GY
    d=(np.dstack([X,Y,ground(X,Y)])-c)@p.R.T; lon=np.arctan2(d[...,0],d[...,2]); lat=np.arcsin(-d[...,1]/np.linalg.norm(d,axis=-1)); g=cv2.remap(cv2.GaussianBlur(im,(0,0),1.2*im.shape[1]/7680),((lon/(2*np.pi)+.5)*im.shape[1]-.5).astype(np.float32),((.5-lat/np.pi)*im.shape[0]-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    m=(np.hypot(GX,GY)>.8)&(np.hypot(GX,GY)<r)&rigmask(f['tag'],lon,lat); return hp(g).astype(np.float16),m
def pair(z):
    i,j=z; (a,ma),(b,mb)=TP[i],TP[j]; dx,dy=F[j]['x0']-F[i]['x0'],F[j]['y0']-F[i]['y0']; best=None; same=F[i]['cl']==F[j]['cl']; K=int((.5 if same else 1.6)/PX) if 'a0' not in F[i] else 9
    a=(a*ma).astype(np.float32); ma=ma.astype(np.float32)
    for t in np.radians([-.3,-.15,0,.15,.3] if same else [-2.4,-1.6,-.8,0,.8,1.6,2.4] if 'a0' not in F[i] else [-.5,-.25,0,.25,.5]):
        # sample b in a's frame: ground point g (rel to a) -> rel to b = Rot(-t)(g-(dx,dy))
        c,s=np.cos(t),np.sin(t); A=np.float32([[c,s,0],[-s,c,0]]); ctr=n//2; off=np.array([dx/PX,-dy/PX]); A[:,2]=np.array([ctr,ctr])-A[:,:2]@(np.array([ctr,ctr])+off)
        bw=cv2.warpAffine((b*mb).astype(np.float32),A,(n,n),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); mw=cv2.warpAffine(mb.astype(np.float32),A,(n,n),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP); mm=mw*ma
        ys,xs=np.where(mm>0)
        if len(ys)*PX*PX<25: return None
        bp=cv2.copyMakeBorder(bw,K,K,K,K,cv2.BORDER_CONSTANT); o=cv2.matchTemplate(bp,a,cv2.TM_CCORR_NORMED,mask=mm); _,v,_,l=cv2.minMaxLoc(o)
        if best is None or v>best[0]: best=(v,l,t,float(o.std()))
    v,l,t,sd=best
    if 0 in l or 2*K in l: return None
    sx,sy=(l[0]-K)*PX,-(l[1]-K)*PX  # b seems shifted by (sx,sy): j really sits at -(shift) from start
    return i,j,dx-sx,dy-sy,t+F[j].get('a0',0)-F[i].get('a0',0),v
if __name__=='__main__':
    # start pose: smooth track offset, plus the sure matches
    IT=os.environ.get('IT'); PV=json.load(open(R+'pose_all.json')) if IT else {}
    from itertools import groupby
    F.sort(key=lambda f:(f['seq'],str(f['cl']),f['t']))
    for k,g in groupby(F,key=lambda f:(f['seq'],f['cl'])):
        g=list(g); t=np.arange(len(g)); base=np.array([[f['px'],f['py']] for f in g]); w=np.array([max(0,f['v']-.17)*(np.hypot(f['dx']-f['px'],f['dy']-f['py'])<1.6) for f in g]); d=np.array([[f['dx'],f['dy']] for f in g])-base
        for i,f in enumerate(g):
            kk=w*np.exp(-((t-i)/9.)**2); o=(kk[:,None]*d).sum(0)/(kk.sum()+.02); f['x0']=f['x']-f['dx']+base[i,0]+o[0]; f['y0']=f['y']-f['dy']+base[i,1]+o[1]
    if IT:
        for f in F: f['x0'],f['y0'],f['a0']=PV[f['id']][:3]
    with Pool(4) as P: TP=P.map(top,range(len(F)),chunksize=4)
    P0=np.array([[f['x0'],f['y0']] for f in F]); pr=sorted(cKDTree(P0).query_pairs(8.)); ix=[(i,j) for i,j in pr if not(F[i]['cl']==F[j]['cl'] and abs(i-j)>4 and abs(i-j)<12)]; print('pairs',len(ix),flush=True)
    with Pool(4) as P: E=[e for e in P.imap(pair,ix,chunksize=16) if e]
    v=np.array([e[5] for e in E]); print('score',np.percentile(v,[10,30,50,70,90]).round(2)); json.dump([F,[[float(q) for q in e] for e in E]],open(R+f'graph_all.json','w'))
