# true overhead picture of the city: photo colours put back where they belong with the laser surface, shadows lifted, detail from the laser -> raw/ortho.png
import numpy as np,json,cv2,time
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
from sunfind import shadow
t0=time.time(); say=lambda *a: print(round(time.time()-t0),*a,flush=True); G='/home/user/sf/raw/g/'; X0,Y1=-1400,1180; W,H=8192,5893; PX=3100/W
rs=lambda a,it=cv2.INTER_AREA: cv2.resize(a,(W,H),interpolation=it)
I=np.load(G+'int.npy').astype(np.float32); D=np.load(G+'dsm.npy').astype(np.float32); T=cv2.resize(np.load(G+'dtm.npy').astype(np.float32),(12400,8920)); ID=np.load(G+'mid.npy'); V=cv2.resize(np.load(G+'veg1.npy').astype(np.float32),(W,H)); 
D=np.where(np.isfinite(D),D,T); hag=np.clip(D-T,0,None)
ok=(I>0).astype(np.float32); den=rs(cv2.GaussianBlur(ok,(0,0),1.1)); L=rs(cv2.GaussianBlur(I*ok,(0,0),1.1))/np.maximum(den,1e-3); L[den<.02]=np.nan; L=(L/45000).astype(np.float32); m=np.isnan(L); L[m]=0; w=(~m).astype(np.float32); L=np.where(m,cv2.GaussianBlur(L,(0,0),5)/np.maximum(cv2.GaussianBlur(w,(0,0),5),1e-3),L)
h=rs(hag,cv2.INTER_NEAREST); id_=rs(ID,cv2.INTER_NEAREST); say('grids')
x=(X0+(np.arange(W)+.5)*PX).astype(np.float32)[None]; y=(Y1-(np.arange(H)+.5)*2230/H).astype(np.float32)[:,None]; s1=x<1050
kx=np.where(s1,.00024*(x+265),.00024*(x-1150)); ky=np.where(s1,.036,-.01)
dx,dy=kx*h,ky*h; R={}; mdl=lambda a:((.00024*(a[5]+265),.036) if a[5]<1050 else (.00024*(a[5]-1150),-.01))
rx,ry=np.zeros(7200,np.float32),np.zeros(7200,np.float32)
for a in json.load(open('/home/user/sf/raw/offs.json')):
    k=mdl(a); u,v=a[1]-k[0]*a[4],a[2]-k[1]*a[4]
    if a[3]>.55 and abs(u)<4 and abs(v)<4: rx[int(a[0])],ry[int(a[0])]=u,v
dx=dx+np.where(id_>=0,rx[np.maximum(id_,0)],0); dy=dy+np.where(id_>=0,ry[np.maximum(id_,0)],0)
A=np.asarray(Image.open('/home/user/sf/raw/air.png').convert('RGB')).astype(np.float32)/255; A=A**2.2
mx=((x+dx-X0)/.5-.5).astype(np.float32); my=((Y1-(y+dy))/.5-.5).astype(np.float32); C=cv2.remap(A,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); say('sampled')
# hidden behind something taller, seen from the plane (1 m grid)
S=cv2.resize(D,(3100,2230),interpolation=cv2.INTER_NEAREST); hh=cv2.resize(hag,(3100,2230),interpolation=cv2.INTER_NEAREST); xx=(X0+np.arange(3100)+.5); KX=np.where(xx<1050,.00024*(xx+265),.00024*(xx-1150)); KY=np.where(xx<1050,.036,-.01); oc=np.zeros(S.shape,bool); cols=np.arange(3100)
rows=np.arange(2230)
for z in range(4,240,3):
    # the thing in front stands nearer the point below the plane
    cc=np.clip(np.round(cols-KX*z).astype(int),0,3099)
    q=S[:,cc]; r=int(round(.036*z)); q=np.roll(q,-r,0); oc|=q>S+z+1.5
def bands(f,el):
    M=np.zeros(S.shape,bool)
    for r in range(0,2230,186):
        a,b=max(0,r-270),min(2230,r+186+270); M[r:r+186]=shadow(S[a:b],np.radians(f(r+93)),np.radians(el),1)[r-a:r-a+186]
    return M
sh1=bands(lambda r:234.5-.007*r,63); sh2=bands(lambda r:162.2+.004*r,70); sh=np.where(xx[None]<1050,sh1,sh2); say('shadow',sh.mean(),'hidden',oc.mean())
def guided(C,L,w,r,eps):
    b=lambda q: cv2.blur(q,(r,r)); n=b(w); mI=b(L*w)/n; vI=b(L*L*w)/n-mI*mI; out=np.empty_like(C)
    for k in range(C.shape[2]):
        mC=b(C[...,k]*w)/n; cov=b(L*C[...,k]*w)/n-mI*mC; a=cov/(vI+eps); q=mC-a*mI; out[...,k]=b(a)*L+b(q)
    return out,n
up=lambda m: cv2.resize(m.astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR)
sm=cv2.GaussianBlur(up(sh),(0,0),1.2); om=up(oc)
# how much darker shade is, from plain ground; two strips
sea=rs(D,cv2.INTER_NEAREST)<2.2; gr=~sea&(h<.5)&(om<.05)&(V<.1)
KS=[]
for s,sl in((0,np.s_[:,:int(2450/PX)]),(1,np.s_[:,int(2450/PX):])):
    g=gr[sl]; lit=g&(sm[sl]<.02); dk=g&(sm[sl]>.98); a=np.median(C[sl][lit][::7],0); b=np.median(C[sl][dk][::7],0); k=a/b; print('lift',s,k.round(2),a.round(3),b.round(3)); k=np.clip(k,1,5)
    KS.append(k)
KK=np.where(s1[...,None],KS[0],KS[1]).astype(np.float32); near=cv2.dilate(((sm>.02)&(sm<.98)).astype(np.uint8),np.ones((35,35)))>0; near|=cv2.blur(sm,(3,3))>.02
w0=((om<.1)&(~near)&~((V>.18)&(h>2.2))).astype(np.float32)+1e-4; P_,_=guided((C@np.float32([.3,.59,.11]))[...,None],L,w0,241,1e-3); P_=np.clip(P_[...,0],.03,.9); lc=cv2.GaussianBlur(C@np.float32([.3,.59,.11]),(0,0),1.1); kl=KK@np.float32([.3,.59,.11]); rat=np.log(np.clip(lc/P_,.01,9)); lk=np.log(kl); pr=1/(1+np.exp((rat+lk*.55)*4)); s2=np.where(near,np.clip(sm*.45+pr*.75-.1,0,1),sm); s2=np.clip((cv2.GaussianBlur(s2.astype(np.float32),(0,0),.9)-.5)*2.4+.5,0,1); sm=np.where(sea,sm*0,s2).astype(np.float32)
C*=1+(KK-1)*sm[...,None]; g_=(C@np.float32([.3,.59,.11]))[...,None]*np.float32([1.02,1,.95]); ds=(sm*np.where(s1,.55,.9))[...,None].astype(np.float32); C=C*(1-ds)+g_*ds
C=np.clip(C,0,1.1); edge=cv2.GaussianBlur((np.abs(cv2.Laplacian(np.clip(h,0,60),cv2.CV_32F))>2.5).astype(np.float32),(0,0),1.5); pen=np.clip(4*sm*(1-sm),0,1)
tree=(V>.18)&(h>2.2)&(id_<0); hot=(id_<0)&(h>1.3)
wt=(1-np.clip(om*1.5,0,1))*(1-.9*np.clip(edge*2,0,1))*(1-.85*pen); wt[tree]=.0; wt[hot]*=.05; wt=np.clip(wt,.002,1).astype(np.float32); say('weights')
# guided filter: the photo's colour carried on the laser picture's lines
F,n=guided(C,L,wt,9,2e-4); 
for r in(31,121):
    F2,n2=guided(C,L,wt,r,1e-3); f=np.clip(1-n*6,0,1)[...,None]; F=F*(1-f)+F2*f; n=n2
say('guided'); c=np.clip(wt*1.2-.15,0,1)[...,None]*.5; c=cv2.GaussianBlur(c[...,0],(0,0),1)[...,None]; F=F*(1-c)+C*c; F=np.clip(F,.004,1)
np.save('/home/user/sf/raw/g/tree.npy',tree)
o=(np.clip(F,0,1)**(1/2.2)*255).astype(np.uint8); Image.fromarray(o).save('/home/user/sf/raw/ortho.png',compress_level=1); say('done',o.mean((0,1)))
