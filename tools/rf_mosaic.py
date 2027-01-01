# the 2025 aerial with every roof moved to where it truly stands, beside the scan's height over the slab; for finding things, never shown on the page
import sys,math; sys.path.insert(0,'/home/user/sf/tools'); from rf_lib import *; import rf_obj as O
REG={int(k):v for a in range(4) for k,v in json.load(open(R+f'roof/reg_{a}.json')).items()}; _g=np.array([[v[4],v[5],v[0],v[1],v[2],v[3]] for v in REG.values()]); _c={}
FIX={1356:(2.,4.25)} # read by eye
def shift(i,x,y):
    if i in FIX: return FIX[i]
    v=REG.get(i)
    if v and v[2]>.42: return v[0],v[1]
    h=v[3] if v else 12; d=np.hypot(_g[:,0]-x,_g[:,1]-y); m=(d<160)&(_g[:,4]>.5)&(np.abs(_g[:,5]-h)<max(8,.35*h))
    return (float(np.median(_g[m,2])),float(np.median(_g[m,3]))) if m.sum()>2 else ((v[0],v[1]) if v and v[2]>.3 else (.25,.25))
def rel(i):
    if i not in _c: 
        if len(_c)>400: _c.clear()
        _c[i]=O.rel(i)
    return _c[i]
def crop(n,r0,c0,h,w,z): # a window that may hang over the edge of the scan
    A=grid(n); o=np.full((h,w),z,A.dtype); a,b,c,d=max(0,r0),min(A.shape[0],r0+h),max(0,c0),min(A.shape[1],c0+w)
    if b>a and d>c: o[a-r0:b-r0,c-c0:d-c0]=A[a:b,c:d]
    return o
def mosaic(x0,y0,x1,y1,k=16):
    "-> aerial BGR, height over slab, hillshade, building id ; north up, k px a metre"
    W,H=round((x1-x0)*k),round((y1-y0)*k); c0,r0=int(round((x0-X0)/C)),int(round((Y1-y1)/C)); w,h=int(round((x1-x0)/C)),int(round((y1-y0)/C)); ID=crop('mid',r0,c0,h,w,-1); D=crop('dsm',r0,c0,h,w,0); r=np.zeros((h,w),np.float32); g=10
    A_=aerial(x0-g,y0-g,x1+g,y1+g,k); X,Y=np.meshgrid(np.arange(W,dtype=np.float32)+g*k,np.arange(H,dtype=np.float32)+g*k); idb=cv2.resize(ID.astype(np.float32),(W,H),interpolation=cv2.INTER_NEAREST).astype(int)
    for i in np.unique(ID):
        if i<0: continue
        m=ID==i; yy,xx=np.nonzero(m); dx,dy=shift(int(i),x0+xx.mean()*C,y1-yy.mean()*C); b=idb==i; X[b]+=dx*k; Y[b]-=dy*k; E=rel(int(i))
        if E is None: continue
        a0,b0=E['c0']-c0,E['r0']-r0; s=E['r']; u0,v0=max(0,a0),max(0,b0); u1,v1=min(w,a0+s.shape[1]),min(h,b0+s.shape[0]); q=(slice(v0,v1),slice(u0,u1)); mm=m[q]; r[q][mm]=s[v0-b0:v1-b0,u0-a0:u1-a0][mm]
    gy,gx=np.gradient(D,C); sh=np.clip((1-gx*.5+gy*.5)/np.sqrt(1+gx*gx+gy*gy)*.6,0,1); up=lambda a,f=cv2.INTER_LINEAR: cv2.resize(a.astype(np.float32),(W,H),interpolation=f)
    return cv2.remap(A_,X,Y,1,borderMode=cv2.BORDER_REPLICATE),up(r),up(sh),idb
def net_in(im,r,sh,idb): # what the finder sees: brightness, height, relief
    L=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); L=np.clip(L*1.1,0,255); f=np.where(idb>=0,1.,.45); return np.dstack([L*f,np.clip(r/3.,0,1)**.6*255*(idb>=0),sh*255*f]).astype(np.uint8)
