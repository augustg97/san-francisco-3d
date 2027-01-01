# place each 360 photo on the map: its view of the road is matched to the city's 6 cm aerial photos. -> raw/fit_<creator>.json
import sys; sys.path.insert(0,'/home/user/sf/tools')
from pano import *
from multiprocessing import Pool
cv2.setNumThreads(1)
WHO=sys.argv[1]; BX=(-1080,40,-790,300); PX=.12
def hp(g,m=None):
    g=g.astype(np.float32); s=1.1/PX; a=g-cv2.GaussianBlur(g,(0,0),s); d=np.sqrt(cv2.GaussianBlur(a*a,(0,0),s*2.2))+4; return np.clip(a/d,-2.5,2.5)
def ref():
    o=0
    for y,w in(('p2025_rgb8cm',1),('p2024_rgb8cm',.8),('p2023_rgb8cm',.7),('p2022_rgb',.5)):
        im=cv2.imread(R+f'air25/hyde_{y}.png',0); im=cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); o=o+w*hp(im)
    return o/3
REF=ref()
def patch(p,c,Rm,r=13,px=PX):
    n=int(2*r/px)|1; X,Y=np.meshgrid((np.arange(n)-n//2)*px,-(np.arange(n)-n//2)*px); P=np.dstack([c[0]+X,c[1]+Y,ground(c[0]+X,c[1]+Y)]); d=(P-c)@Rm.T; 
    lon=np.arctan2(d[...,0],d[...,2]); lat=np.arcsin(-d[...,1]/np.linalg.norm(d,axis=-1)); im=p.small
    u=((lon/(2*np.pi)+.5)*im.shape[1]-.5).astype(np.float32); v=((.5-lat/np.pi)*im.shape[0]-.5).astype(np.float32); g=cv2.remap(im,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    rr=np.hypot(X,Y); m=((rr<r-.3)&(rr>.8)&rigmask(WHO,lon,lat)).astype(np.float32); return hp(g),m
def yaw(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
H0=float(os.environ.get('H0',2.45)); YA=np.radians(np.arange(-1.6,1.61,.8)); S=14; K=int(S/PX); GN=117; GC=GN//2; GP=2*S/GN
def prep(q):
    p=Pano(q)
    if not(BX[0]+3<p.c[0]<BX[2]-3 and BX[1]+3<p.c[1]<BX[3]-3): return None
    im=p.img(); p.small=cv2.cvtColor(cv2.resize(im,(3840,1920),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY); p._i=None; return p
def score(p,cx,cy,h,a,k):
    c=np.array([cx,cy,ground(np.array([[cx]]),np.array([[cy]]))[0,0]+h]); t,m=patch(p,c,p.R@yaw(a).T); n=t.shape[0]//2; fy=(BX[3]-cy)/PX-.5; fx=(cx-BX[0])/PX-.5; s=n+k
    W=cv2.warpAffine(REF.astype(np.float32),np.float32([[1,0,s-fx],[0,1,s-fy]]),(2*s+1,2*s+1)); return cv2.matchTemplate(W,t.astype(np.float32),cv2.TM_CCORR_NORMED,mask=m)
def coarse(q):
    p=prep(q)
    if p is None: return None
    return np.stack([cv2.resize(score(p,p.c[0],p.c[1],H0,a,K),(GN,GN),interpolation=cv2.INTER_AREA) for a in YA]).astype(np.float32)
def fine(z):
    q,dx,dy,a=z; p=prep(q); x,y=p.c[:2]; best=(-1,x+dx,y+dy,H0,a); k=int(.6/PX)
    for dh,da,it in((.16,.8,2),(.08,.3,2),(.04,.12,1)):
        for _ in range(it):
            v,bx,by,h,a=best
            for hh in(h-dh,h,h+dh):
                if abs(hh-H0)>.45: continue
                for aa in(a-np.radians(da),a,a+np.radians(da)):
                    o=score(p,bx,by,hh,aa,k); _,w,_,l=cv2.minMaxLoc(o); lx,ly=l; sx=sy=0
                    if 0<lx<2*k and 0<ly<2*k:
                        A=o[ly,lx-1],o[ly,lx],o[ly,lx+1]; B=o[ly-1,lx],o[ly,lx],o[ly+1,lx]; sx=.5*(A[0]-A[2])/(A[0]-2*A[1]+A[2]-1e-9); sy=.5*(B[0]-B[2])/(B[0]-2*B[1]+B[2]-1e-9)
                    if w>best[0]: best=(w,bx+(lx-k+sx)*PX,by-(ly-k+sy)*PX,hh,aa)
    v,bx,by,h,a=best; return dict(id=p.id,t=p.t,seq=q['sequence'],cl=(q.get('sfm_cluster')or{}).get('id'),v=float(v),dx=float(bx-x),dy=float(by-y),x=float(bx),y=float(by),h=float(h),yaw=float(np.degrees(a)),px=float(dx),py=float(dy))
def hscan(q):
    p=prep(q)
    if p is None: return None
    o=[]
    for h in np.arange(1.2,3.65,.2):
        v=max(cv2.minMaxLoc(score(p,p.c[0],p.c[1],h,a,int(9/PX)))[1] for a in np.radians([-1.2,0,1.2])); o.append(v)
    return o
if __name__=='__main__':
    if len(sys.argv)>2:
        L=items(WHO); L=L[::max(1,len(L)//60)]
        with Pool(4) as P: o=np.array([z for z in P.map(hscan,L) if z])
        h=np.arange(1.2,3.65,.2); g=o.max(1); k=np.argsort(-g)[:14]; print(WHO,'best',[(round(h[o[i].argmax()],1),round(float(g[i]),2)) for i in k]); sys.exit()
    L=items(WHO)
    L.sort(key=lambda q:(q['sequence'],str((q.get('sfm_cluster')or{}).get('id')),q['captured_at']))
    with Pool(4) as P:
        C=P.map(coarse,L,chunksize=4); L=[q for q,c in zip(L,C) if c is not None]; C=[c for c in C if c is not None]; J=[]
        key=lambda q:(q['sequence'],(q.get('sfm_cluster')or{}).get('id')); i=0
        from scipy import ndimage as nd
        gx,gy=np.meshgrid(np.arange(GN)-GC,np.arange(GN)-GC); pr=-.0006*np.hypot(gx,gy)*GP
        while i<len(L):
            j=i
            while j<len(L) and key(L[j])==key(L[i]): j+=1
            E=[nd.gaussian_filter(c.max(0),.6)+pr for c in C[i:j]]; T=[E[0]]; B=[]; mv=[(a,b) for a in(-1,0,1) for b in(-1,0,1)]
            for e in E[1:]:
                st=np.stack([np.roll(T[-1],m,(0,1))-.03*(abs(m[0])+abs(m[1])) for m in mv]); B.append(st.argmax(0)); T.append(st.max(0)+e)
            y,x=np.unravel_index(T[-1].argmax(),(GN,GN)); path=[(y,x)]
            for b in B[::-1]: m=mv[b[y,x]]; y,x=(y-m[0])%GN,(x-m[1])%GN; path.append((y,x))
            for k,(y,x) in enumerate(path[::-1]): J.append((L[i+k],(x-GC)*GP,-(y-GC)*GP,float(YA[C[i+k][:,y,x].argmax()])))
            i=j
        F=P.map(fine,J,chunksize=4)
    json.dump(F,open(R+f'fit_{WHO}.json','w'))
    for z in F[::max(1,len(F)//50)]: print(z['seq'][:4],str(z['cl'])[-4:],round(z['x']),round(z['y']),'v%.2f win %.1f %.1f d %.2f %.2f h %.2f yaw %.2f'%(z['v'],z['px'],z['py'],z['dx'],z['dy'],z['h'],z['yaw']))
