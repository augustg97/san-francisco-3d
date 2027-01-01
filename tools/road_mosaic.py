# road and sidewalk picture from the posed 360 photos, tile by tile. usage: road_mosaic.py x0 y0 x1 y1 px outdir
import sys; sys.path.insert(0,'/home/user/sf/tools')
from pano import *
from multiprocessing import Pool
from collections import OrderedDict
cv2.setNumThreads(1); RM=12.; TS=16.; SS=8
yaw=lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
NEW={'marker_geo1':1.,'andreymaznyak':1.,'milam@2025':.8,'networklanman@2022-12-08':.3,'GoProMAX3M@2022-06-08':.22}
def load():
    Q={q['id']:q for q in json.load(open(R+'mly_pilot.json'))}; o=[]; CK=json.load(open(R+'chk.json')) if os.path.exists(R+'chk.json') else {}
    for k,(x,y,a,h,t,v) in json.load(open(R+'pose_all.json')).items():
        c=CK.get(k)
        if c and c[5]<.72*c[0]: continue
        p=Pano(Q[k]); g=ground(np.array([[x]]),np.array([[y]]))[0,0]; p.c=np.array([x,y,g+h]); p.R=p.R@yaw(a).T; p.tag=t; p.new=NEW[t]; o.append(p)
    return o
_L=OrderedDict()
def image(p):
    if p.id in _L: _L.move_to_end(p.id); return _L[p.id]
    im=cv2.imread(R+'mly/'+p.id+'.jpg'); p.H,p.W=im.shape[:2]; _L[p.id]=im
    if len(_L)>14: _L.popitem(last=False)
    return im
BX=(-1080.,300.); APX=.06
def tile(z):
    X0,Y1,px=z; n=int(round(TS/px)); pad=int(round(1.2/px)); N=n+2*pad; X,Y=np.meshgrid(X0+(np.arange(-pad,n+pad)+.5)*px,Y1-(np.arange(-pad,n+pad)+.5)*px); G=np.dstack([X,Y,ground(X,Y)]); cx,cy=X0+TS/2,Y1-TS/2
    T=cv2.remap(BARE,((X-BX[0])/APX-.5).astype(np.float32),((BX[1]-Y)/APX-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); T=np.clip(T,4,255)
    lo=lambda a,s:cv2.GaussianBlur(a,(0,0),s/px); sm=lambda a:cv2.resize(a,(N//6,N//6),interpolation=cv2.INTER_AREA); up=lambda a:cv2.resize(a,(N,N),interpolation=cv2.INTER_LINEAR)
    Ts=sm(T); tl=np.log(Ts+6); T3=cv2.GaussianBlur(tl.mean(-1),(0,0),2.2/px/6); num=np.zeros((N,N,3),np.float32); den=np.zeros((N,N),np.float32)
    near=[p for p in PS if abs(p.c[0]-cx)<TS/2+RM-1 and abs(p.c[1]-cy)<TS/2+RM-1]
    sx,sy=np.meshgrid(X0+(np.arange(6)+.5)*TS/6,Y1-(np.arange(6)+.5)*TS/6); use=set()
    if near:
        sc=np.array([np.where(np.hypot(sx-p.c[0],sy-p.c[1])<RM-1,p.new/(np.hypot(sx-p.c[0],sy-p.c[1])**2+6),0).ravel() for p in near])
        for q in range(36):
            k=0; seen={}
            for i in np.argsort(-sc[:,q]):
                if sc[i,q]<=0 or k>=6: break
                if seen.get(near[i].tag,0)>=3: continue
                seen[near[i].tag]=seen.get(near[i].tag,0)+1; use.add(int(i)); k+=1
        use=sorted(use,key=lambda i:-sc[i].sum())[:18]
    for i in use:
        p=near[i]; im=image(p); d=(G-p.c)@p.R.T; nn=np.linalg.norm(d,axis=-1); lon=np.arctan2(d[...,0],d[...,2]); lat=np.arcsin(-d[...,1]/nn); r=np.hypot(X-p.c[0],Y-p.c[1])
        g=cv2.remap(im,((lon/(2*np.pi)+.5)*p.W-.5).astype(np.float32),((.5-lat/np.pi)*p.H-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP).astype(np.float32); g=np.clip(g,1,255)
        m=((r<RM)&(r>.7)&rigmask(p.tag,lon,lat)).astype(np.float32); m=cv2.erode(m,np.ones((7,7))); w=(np.clip((RM-r)/3,0,1)*p.new/(r**2+3)*m).astype(np.float32)
        if m.mean()<.02: continue
        gs=sm(g); ms=sm(m); l=np.log(gs+6); bl=lambda a:cv2.GaussianBlur(a*ms,(0,0),2.2/px/6)/(cv2.GaussianBlur(ms,(0,0),2.2/px/6)+1e-3); lm=l.mean(-1); e=(lm-bl(lm))-(tl.mean(-1)-bl(tl.mean(-1))); ch=np.abs((l[...,2]-l[...,0])-(tl[...,2]-tl[...,0])-bl((l[...,2]-l[...,0])-(tl[...,2]-tl[...,0])))
        k9=np.ones((3,3)); e=cv2.erode(np.abs(e).astype(np.float32),k9); ch=cv2.erode(ch.astype(np.float32),k9); ag=np.exp(-(cv2.GaussianBlur(e,(0,0),1.1)/.16)**2-(cv2.GaussianBlur(ch,(0,0),1.1)/.09)**2); ag=cv2.erode(ag.astype(np.float32),k9)
        lg=np.log(gs+4)*ms[...,None]; S_=.45/px/6; gl=up((cv2.GaussianBlur(lg,(0,0),S_)/(cv2.GaussianBlur(ms,(0,0),S_)[...,None]+1e-3)).astype(np.float32)); det=np.exp(np.clip(np.log(g+4)-gl,-1.3,1.3))
        a_=up(ag.astype(np.float32)); q=np.where(a_>.4,(w*40)**4*a_**3,0); num+=np.log(det)*q[...,None]; den+=q
    D=num/np.maximum(den,1e-9)[...,None]; conf=np.clip(den*4e2,0,1); conf=lo(cv2.erode(conf,np.ones((9,9))),.06); o=np.exp(up(cv2.GaussianBlur(np.log(Ts+4),(0,0),.45/px/6)))*np.exp(D)-4
    o=T*(1-conf[...,None])+o*conf[...,None]; c=slice(pad,pad+n); return X0,Y1,np.clip(o[c,c],0,255).astype(np.uint8),(conf[c,c]*255).astype(np.uint8)
if __name__=='__main__':
    PS=load(); BARE=cv2.imread(R+'air25/hyde_bare.png'); med=cv2.imread(R+'air25/hyde_clean.png')
    for x0,y0,x1,y1 in [(-905,171.4,-896.6,177.6)]:
        i=slice(int((300-y1)/.06),int((300-y0)/.06)); j=slice(int((x0+1080)/.06),int((x1+1080)/.06)); BARE[i,j]=med[i,j]
    X0,Y0,X1,Y1,px=map(float,sys.argv[1:6]); os.makedirs(sys.argv[6],exist_ok=True); nx,ny=int(np.ceil((X1-X0)/TS)),int(np.ceil((Y1-Y0)/TS)); J=[(X0+i*TS,Y1-j*TS,px) for j in range(ny) for i in range(nx)]
    n=int(TS/px); O=np.zeros((ny*n,nx*n,3),np.uint8); C=np.zeros((ny*n,nx*n),np.uint8)
    with Pool(4) as P:
        for r in P.imap_unordered(tile,J,chunksize=2): i,j=round((r[0]-X0)/TS),round((Y1-r[1])/TS); O[j*n:j*n+n,i*n:i*n+n]=r[2]; C[j*n:j*n+n,i*n:i*n+n]=r[3]
    cv2.imwrite(sys.argv[6]+'/all.png',O); cv2.imwrite(sys.argv[6]+'/conf.png',C); print(O.shape,len(J),C.mean()/255)
