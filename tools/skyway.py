# The raised freeway (I-80 Skyway, its ramps and the bus ramps) out of the laser scan: deck outline, deck heights, side walls, columns, lane dashes -> site/data/skyway.json
# run from raw/: python3 ../tools/skyway.py   (needs g/top.npy, g/dtm.npy, lines.json)
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import json,numpy as np,cv2,geo
from scipy import ndimage as nd
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union,triangulate
from shapely.strtree import STRtree
x0,x1,y0,y1=150,1700,-1050,90; R=2
def grid(f):
    a=np.load(f,mmap_mode='r'); k=a.shape[1]/3100
    return np.array(a[int((1180-y1)*k):int((1180-y0)*k),int((x0+1400)*k):int((x1+1400)*k)]).astype(np.float32)
q=grid('g/top.npy'); bad=q<-50; q=np.where(bad,-99,q); q=np.maximum.reduce([q[a::2,b::2] for a in(0,1) for b in(0,1)]); H,W=q.shape
g=cv2.resize(grid('g/dtm.npy'),(W,H),interpolation=cv2.INTER_LINEAR)
PX=lambda a:np.c_[(np.asarray(a)[:,0]-x0)*R,(y1-np.asarray(a)[:,1])*R]
# centre lines with the deck height read along them
KEEP=lambda n:'I-80' in n or 'LOOP' in n
L=[]
for r in json.load(open('lines.json')):
    n=r['streetname']
    if not KEEP(n): continue
    c=(r.get('line') or r.get('the_geom') or r.get('geometry'))['coordinates']; c=c[0] if isinstance(c[0][0],list) else c
    l=LineString(geo.xy(c)); d=np.arange(0,l.length,3.); p=np.array([l.interpolate(t).coords[0] for t in d]); L.append([n,p])
ls=grid('g/last.npy'); ls=np.where((ls<-50)|(ls>900),999,ls); ls=np.minimum.reduce([ls[a::2,b::2] for a in(0,1) for b in(0,1)]); solid=nd.uniform_filter(((np.abs(q-ls)<.8)|(ls>900)).astype(np.float32),5)>.35
ii=nd.distance_transform_edt(q<-50,return_distances=False,return_indices=True); q=q[ii[0],ii[1]]
yy,xx=np.mgrid[0:H,0:W]; h=q-g; EL=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))
def read(u):
    z=[]
    for a,b in u:
        i,j=int(b),int(a)
        if 4<=i<H-4 and 4<=j<W-4: w=q[i-4:i+5,j-4:j+5]; w=w[w>-50]; z.append(np.median(w) if len(w)>8 else np.nan)
        else: z.append(np.nan)
    z=np.array(z); ok=~np.isnan(z)
    if ok.sum()<4: return None
    k=np.arange(len(z)); z=np.interp(k,k[ok],z[ok]); return nd.gaussian_filter1d(nd.median_filter(z,9,mode='nearest'),3,mode='nearest')
def snap(p): # the city's line can run beside the ramp: move it sideways onto the nearest flat raised surface
    t=np.gradient(p,axis=0); t/=np.hypot(*t.T)[:,None]+1e-9; nn=np.c_[-t[:,1],t[:,0]]; o=np.zeros(len(p))
    def hh(c):
        a,b=PX([c])[0]; i,j=int(b),int(a)
        if not(6<=i<H-6 and 6<=j<W-6): return 0
        w=h[i-4:i+5,j-4:j+5]; zz=q[i-4:i+5,j-4:j+5]; return np.median(w) if np.subtract(*np.percentile(zz,[85,15]))<1 and 3<np.median(w)<24 else 0
    for i in range(len(p)):
        for d in(0,2,-2,4,-4,6,-6,8,-8,10,-10,12,-12):
            if hh(p[i]+nn[i]*d)>0 and (i==0 or abs(d-o[i-1])<5 or abs(d)<5): o[i]=d; break
    return p+nn*nd.gaussian_filter1d(nd.median_filter(o,9),3)[:,None]
def paintz(LL):
    zc=np.full((H,W),-99,np.float32); near=np.full((H,W),1e9,np.float32)
    for u,z,rad in LL:
        rad*=R
        for (a,b),h_ in zip(u,z):
            i0,i1,j0,j1=max(0,int(b-rad)),min(H,int(b+rad)),max(0,int(a-rad)),min(W,int(a+rad))
            if i0>=i1 or j0>=j1: continue
            d=np.hypot(yy[i0:i1,j0:j1]-b,xx[i0:i1,j0:j1]-a); s=near[i0:i1,j0:j1]; m=(d<rad)&(d<s); s[m]=d[m]; zc[i0:i1,j0:j1][m]=h_
    return zc
def clean(m):
    m=m.astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,EL(11)); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,EL(9))
    hl,k=nd.label(m==0); s=nd.sum(m==0,hl,range(1,k+1)); m[np.isin(hl,1+np.where(s<400)[0])]=1
    lb,k=nd.label(m); s=nd.sum(m,lb,range(1,k+1)); return np.isin(lb,1+np.where(s>1600)[0]).astype(np.uint8)
def level(m,zc):
    z=np.where((m>0)&(q>-50)&(np.abs(q-zc)<1.5),q,np.nan); w=~np.isnan(z); v=np.nan_to_num(z); lo=nd.percentile_filter(np.where(w,v,999),30,size=9); ok=(lo<900)&w; a=nd.gaussian_filter(np.where(ok,lo,0),5); b=nd.gaussian_filter(ok.astype(np.float32),5)
    ii=nd.distance_transform_edt(b<.02,return_distances=False,return_indices=True); zs=np.where(b<.02,0,a/np.maximum(b,1e-6)); return zs[ii[0],ii[1]]
l=LineString([(752,-202),(770,-207),(790,-214),(815,-223),(840,-234),(870,-260)]); L.append(['BUS LOOP',np.array([l.interpolate(t).coords[0] for t in np.arange(0,l.length,3.)])]) # the city's list leaves out the last stretch to the Transit Center
OUT=[];LA=[];LB=[];LE=[]
for n,p in L:
    if 'LOOP' in n: p=p[p[:,1]<-196]
    if 'RAMP' in n or 'LOOP' in n: p=snap(p)
    u=PX(p); z=read(u)
    if z is None: continue
    OUT.append((n,p,z)); LA.append((u,z,17 if 'BOUND' in n else 7.5))
    if 'BOUND' in n: LE.append((u,z,11))
    if 'WESTB' in n: # the upper deck stands beside and partly over the lower one, 12 m to the northwest
        t=np.gradient(p,axis=0); t/=np.hypot(*t.T)[:,None]; nn=np.c_[-t[:,1],t[:,0]]; nn*=np.where(nn[:,1:]>0,1,-1); u2=PX(p+nn*12); z2=read(u2)
        if z2 is not None:
            k=(z2-z>1.2)&(z2-z<12)
            if k.sum()>20: z2=np.interp(np.arange(len(z2)),np.where(k)[0],z2[k]); LB.append((u2[k],z2[k],16)); OUT.append(('UP BOUND',(p+nn*12)[k],z2[k]))
zA,zB,zE=paintz(LA),paintz(LB),paintz(LE)
# the deck is one smooth surface with a sharp drop on both sides: grow it from the lines
st=nd.maximum_filter(q,3)-nd.minimum_filter(q,3); near=nd.distance_transform_edt(~np.any([cv2.polylines(np.zeros((H,W),np.uint8),[np.int32(PX(p))],False,1,2)>0 for n,p,z in OUT],axis=0))<34*R
q5=cv2.medianBlur(q,5); st=nd.maximum_filter(q5,3)-nd.minimum_filter(q5,3); fl=(st<.6)&(h>1.3)&(h<62)&near&solid; lb,k=nd.label(fl); seed=np.zeros(k+1,int)
for n,p,z in OUT:
    for (a,b),z_ in zip(PX(p),z):
        i,j=int(b),int(a)
        if 0<=i<H and 0<=j<W and abs(q[i,j]-z_)<1: seed[lb[i,j]]+=1
size=np.bincount(lb.ravel()); print('grown from',[(int(size[i]/R/R),int(seed[i])) for i in range(1,k+1) if seed[i]>5])
okc=(seed>5)&(seed*3*R*R*3>size*.25); okc[0]=False; grown=okc[lb]; grown=cv2.dilate(grown.astype(np.uint8),EL(3))>0
zN=paintz([(u,z,min(r_,9)) for u,z,r_ in LA])
mB=clean((grown|(zB>-50)&(np.abs(q-zB)<.7)&solid&(h>3))&(zB>-50)&(np.abs(q-zB)<1.6)); mA=clean((grown&(mB==0))|((zN>-50)&(np.abs(q-zN)<.7)&(h>1.5)&(mB==0))|((zE>-50)&(mB>0)))
zA=np.where(grown&(mB==0),q,zA); sA,sB=level(mA,zA),level(mB,zB); print('upper deck',mB.sum()/R/R,'m2, others',mA.sum()/R/R)
at=lambda a:lambda x,y:float(nd.map_coordinates(a,[[(y1-y)*R],[(x-x0)*R]],order=1,mode='nearest')[0]); G=at(g)
def smooth(c):
    c=c[:,0].astype(float); c=np.c_[nd.gaussian_filter1d(c[:,0],5,mode='wrap'),nd.gaussian_filter1d(c[:,1],5,mode='wrap')]; return np.c_[x0+(c[:,0]+.5)/R,y1-(c[:,1]+.5)/R]
def outline(m):
    cs,hi=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); P=[]
    for i,c in enumerate(cs):
        if hi[0][i][3]>=0 or len(c)<60: continue
        holes=[smooth(cs[j]) for j in range(len(cs)) if hi[0][j][3]==i and len(cs[j])>40]; P.append(Polygon(smooth(c),holes).buffer(0).simplify(.3))
    P=unary_union(P); return [p for p in(P.geoms if hasattr(P,'geoms') else[P]) if p.area>300]
CUT=(xx/R+x0-1657)*.64636+(y1-yy/R+104)*.76304<-338 # past this the bridge's own model goes on (real-bridge.js)
mA=mA*CUT
LV=[(outline(mA),at(sA)),(outline(mB),at(sB))]; P=[p for l in LV for p in l[0]]; print(len(P),'pieces',[round(p.area) for p in P])
V=[];T=[];ix={}
def vid(x,y,lv):
    k=(round(x*20),round(y*20),lv)
    if k not in ix: ix[k]=len(V); V.append((x,y,LV[lv][1](x,y)))
    return ix[k]
S=8
for lv,p in[(i,p) for i,l in enumerate(LV) for p in l[0]]:
    a,b,c,d=p.bounds
    for i in range(int(a//S),int(c//S)+1):
        for j in range(int(b//S),int(d//S)+1):
            e=p.intersection(box(i*S,j*S,i*S+S,j*S+S))
            for f in(e.geoms if hasattr(e,'geoms') else[e]):
                if f.geom_type!='Polygon' or f.area<.02: continue
                for t in triangulate(f):
                    if f.buffer(.01).contains(t.representative_point()):
                        c3=list(t.exterior.coords)[:3]; s=(c3[1][0]-c3[0][0])*(c3[2][1]-c3[0][1])-(c3[2][0]-c3[0][0])*(c3[1][1]-c3[0][1]); T+= [vid(*u,lv) for u in(c3 if s>0 else c3[::-1])]
E=[]
for Z,p in[(l[1],p) for l in LV for p in l[0]]:
    for r in[p.exterior,*p.interiors]:
        l=LineString(r.coords); c=[]; C=list(r.coords)
        for (ax,ay),(bx,by) in zip(C[:-1],C[1:]):
            n=max(1,int(np.hypot(bx-ax,by-ay)/8)); c+=[(ax+(bx-ax)*k/n,ay+(by-ay)*k/n) for k in range(n)]
        e=[]
        for x,y in c: z_=Z(x,y); e+=[round(x*10),round(y*10),round(z_*10),round(G(x,y)*10)]
        ccw=Polygon(r).exterior.is_ccw; E.append([int(ccw==(r is p.exterior) ),e])
UU=[unary_union(l[0]) for l in LV]
# columns: a pair under a cap every 30 m, never in a roadway
ST=[(LineString(np.array(s[3]).reshape(-1,2)/10),s[1]/2+1.) for s in json.load(open('../site/data/meta.json'))['streets'] if not s[7]]; tr=STRtree([a.buffer(b) for a,b in ST]); road=tr.geometries
free=lambda x,y:len(tr.query(Point(x,y),predicate='intersects'))==0
K=[];done=[]
for n,p,zl in OUT:
    d=14; lv=int(n[:2]=='UP'); U=UU[lv]; Z=LV[lv][1]
    for i in range(2,len(p)-2):
        d+=3
        if d<27: continue
        t=p[i+1]-p[i-1]; t/=np.hypot(*t); nn=np.array([-t[1],t[0]]); ln=LineString([p[i]-nn*22,p[i]+nn*22]).intersection(U); ln=[a for a in(ln.geoms if hasattr(ln,'geoms') else[ln]) if a.length and a.distance(Point(p[i]))<.5]
        if not ln: continue
        a,b=np.array(ln[0].coords[0]),np.array(ln[0].coords[-1]); wd=np.hypot(*(b-a)); c=(a+b)/2; zz=Z(*c); gg=G(*c)
        if wd<5 or zz-gg<5 or any(np.hypot(*(c-o))<17 for o in done): continue
        N=1 if wd<11 else 2 if wd<26 else 3; u=(b-a)/wd; cc=[c] if N==1 else [a+u*(3+(wd-6)*k/(N-1)) for k in range(N)]
        if not all(free(*o) for o in cc): continue
        K.append([round(float(o)*10) for o in(c[0],c[1],zz,wd)]+[round(float(np.arctan2(u[1],u[0]))*1000)]+[round(float(o)*10) for s in cc for o in(s[0],s[1],G(*s))]); done.append(c); d=0
# lane dashes along the two carriageways
D=[]
for n,p,zl in OUT:
    lanes=[-7.2,-3.6,0,3.6,7.2] if 'BOUND' in n else [0] if 'TRANSBAY' in n else []
    l=LineString(p); lv=int(n[:2]=='UP'); U=UU[lv].buffer(-2.2)
    if l.length<20: continue
    for t in np.arange(2,l.length-4,12.):
        a=np.array(l.interpolate(t).coords[0]);b=np.array(l.interpolate(t+3).coords[0]); u=(b-a)/3; nn=np.array([-u[1],u[0]])
        for o in lanes:
            c=a+nn*o
            if U.contains(Point(c)) and not any(np.hypot(*(c-np.array(k[:2])/10))<1.6 for k in D[-60:]): D.append([round(float(c[0])*10),round(float(c[1])*10),round(float(np.arctan2(u[1],u[0]))*1000),round(LV[lv][1](*c)*10)])
# the way the traffic takes off and onto the bridge: westbound on the upper deck, eastbound below
def way(names,z_at):
    c=[]
    for k in names: c+=[tuple(o) for o in k]
    l=LineString(c).simplify(.5); q_=[l.interpolate(t).coords[0] for t in np.arange(0,l.length,12)]; q_=np.array(q_); q_=nd.gaussian_filter1d(q_,2,axis=0,mode='nearest'); z=nd.gaussian_filter1d(np.array([z_at(*o) for o in q_]),1.5,mode='nearest'); return sum([[round(float(x)*10),round(float(y)*10),round(float(h_)*10)] for (x,y),h_ in zip(q_,z)],[])
cut=lambda p:p[((p[:,0]-1657)*.64636+(p[:,1]+104)*.76304)<-338]
wb=[o for o in OUT if o[0]=='I-80 WESTBOUND']; f_=lambda x,y:next(o[1] for o in wb if np.hypot(*(o[1][0]-[x,y]))<9); up=next(o[1] for o in OUT if o[0]=='UP BOUND' and np.hypot(*(o[1][0]-[1239,-528]))<30)
off=lambda p,d:p+d*np.array([-.69,.724])
inB=lambda x,y:mB[min(H-1,max(0,int((y1-y)*R))),min(W-1,max(0,int((x-x0)*R)))]>0
WB=way([off(cut(f_(1659,-105)),1),off(f_(1323,-467)[2:-4],5),up[6:]],lambda x,y:LV[1][1](x,y) if inB(x,y) else LV[0][1](x,y))
V=[[round(x*10),round(y*10),round(z_*10)] for x,y,z_ in V]
json.dump({'v':sum(V,[]),'t':T,'e':E,'k':K,'d':sum(D,[]),'w':WB},open('../site/data/skyway.json','w'),separators=(',',':'))
print(len(V),'points',len(T)//3,'triangles',len(K),'bents',len(D),'dashes',os.path.getsize('../site/data/skyway.json')//1024,'KB')
im=np.zeros((H,W,3),np.uint8); im[...,1]=np.clip(h*4,0,255)
for p in P: cv2.polylines(im,[np.int32(PX(np.array(r.coords))) for r in[p.exterior,*p.interiors]],True,(0,0,255),3)
for k in K:
    for i in range(5,len(k),3): cv2.circle(im,tuple(np.int32(PX([[k[i]/10,k[i+1]/10]])[0])),4,(0,255,255),-1)
cv2.imwrite('/tmp/vi.png',im[::2,::2])
