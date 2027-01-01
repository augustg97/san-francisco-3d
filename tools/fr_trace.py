# lettering and logos of a sign, traced from its picture into clean outlines: flat paints with sharp edges, the light on the sign taken out
import cv2,numpy as np
def lab(c): return cv2.cvtColor(np.clip(np.asarray(c,np.float32)/255.,0,1),cv2.COLOR_RGB2LAB)
def rgbh(l): v=(cv2.cvtColor(np.float32([[l]]),cv2.COLOR_LAB2RGB)[0,0].clip(0,1)*255).round().astype(int); return '#%02x%02x%02x'%tuple(int(t) for t in v)
def dom(x,n=3000):   # the paint that covers most
    v=x.reshape(-1,3); v=v[::max(1,len(v)//n)]; q=np.round(v/[7,7,7]).astype(int); k,i,c=np.unique(q,axis=0,return_inverse=True,return_counts=True); i=i.ravel(); m=k[c.argmax()]; near=np.abs(q-m).max(1)<=1; return np.median(v[near],0)
def trace(im,ppm=80,up=3,kmax=4,bg=None,thr=.5):
    # im RGB. -> dict(bg, L=[[colour,[poly,..]],..], q quality 0 good, fg share) ; poly points in pixels of im, outer rings and holes together (even-odd)
    h,w=im.shape[:2]
    if min(h,w)<8: return None
    x=lab(cv2.bilateralFilter(im,5,18,2)); b=dom(x) if bg is None else np.float32(bg); 
    # light over the board: where it is bare, how bright it is; twice, so that letters do not count
    s=max(h*.35,8); f=np.zeros((h,w),np.float32)
    for _ in range(3):
        d=x-b; d[...,0]-=f; bare=((np.abs(d[...,1:]).max(-1)<9)&(np.abs(d[...,0])<13)).astype(np.float32); wt=cv2.GaussianBlur(bare,(0,0),s); f=np.where(wt>.02,cv2.GaussianBlur((x[...,0]-b[0])*bare,(0,0),s)/np.maximum(wt,.02),0).clip(-30,30)
    y=x.copy(); y[...,0]-=f; e=np.sqrt(((y-b)*[.8,1.15,1.15]*1.).__pow__(2).sum(-1)); fgm=e>14; share=float(fgm.mean())
    if share<.012: return dict(bg=b,L=[],q=0.,fg=share)
    core=cv2.erode(fgm.astype(np.uint8),np.ones((3,3),np.uint8))>0; pts=y[core] if core.sum()>60 else y[e>max(14,np.percentile(e[fgm],55))]; pts=np.float32(pts[::max(1,len(pts)//4000)])
    if len(pts)<12: return None
    C=[np.median(pts,0)]
    if len(pts)>150:
        for k in range(2,kmax+1):
            r,lb,ct=cv2.kmeans(pts,k,None,(3,30,.2),3,cv2.KMEANS_PP_CENTERS); n=np.bincount(lb.ravel(),minlength=k)/len(pts); dd=min([np.abs((ct[i]-ct[j])*[.55,1,1]).max() for i in range(k) for j in range(i)]); db=np.abs((ct-b)*[.8,1.2,1.2]).max(1).min()
            if n.min()>.07 and dd>17 and db>11: C=list(ct)
    # a paint that only mixes the board with another one is that one's blurred rim
    W_=np.float32([.8,1.1,1.1]); C=[c for i,c in enumerate(C) if not any(j!=i and .15<((c-b)*W_)@((o-b)*W_)/(((o-b)*W_)@((o-b)*W_))<.86 and np.linalg.norm((c-b)*W_-(o-b)*W_*(((c-b)*W_)@((o-b)*W_)/(((o-b)*W_)@((o-b)*W_))))<15 for j,o in enumerate(C))] or C
    C=np.float32(C); Y=cv2.resize(y,(w*up,h*up),interpolation=cv2.INTER_CUBIC); g_=cv2.GaussianBlur(Y,(0,0),max(2.,min(9.,h*up*.045))); Y=Y+.95*(Y-g_)
    C=np.float32([(lambda z:c if len(z)<20 else np.median(z[np.argsort(-(((z-b)*W_)@((c-b)*W_)))[:max(10,int(len(z)*.35))]],0))(pts[np.abs(pts-c).max(1)<22]) for c in C]); A=np.vstack([b[None],C]).astype(np.float32)
    # each spot lies between the board and one paint: how far along
    best=np.full(Y.shape[:2],1e9,np.float32); lab_=np.zeros(Y.shape[:2],np.uint8); T=np.zeros(Y.shape[:2],np.float32)
    for j,c in enumerate(C):
        v=(c-b)*np.float32([.8,1.1,1.1]); t=((Y-b)*np.float32([.8,1.1,1.1])@v)/(v@v); r=(((Y-b)*np.float32([.8,1.1,1.1])-np.clip(t,0,1.15)[...,None]*v)**2).sum(-1); k=r<best; best[k]=r[k]; lab_[k]=j+1; T[k]=t[k]
    if len(C)>1: lab_=cv2.medianBlur(lab_,5)
    lab_[T<thr]=0; T=cv2.GaussianBlur(T,(3,3),0); L=[]; n=0; mn=max(3.,(ppm*.012)**2*1.)*up*up
    for j in range(1,len(C)+1):
        m=((lab_==j)&(T>thr)).astype(np.uint8); 
        if len(C)>1: m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((up,up),np.uint8))
        cs,hr=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
        if hr is None: continue
        P=[]
        for c in cs:
            if cv2.contourArea(c)<mn: continue
            q=c[:,0].astype(np.float32); 
            if len(q)>14:    # the pixel steps go, corners stay
                k_=np.float32([1,2,3,2,1]); k_/=k_.sum(); z=np.vstack([q[-2:],q,q[:2]]); s_=np.stack([np.convolve(z[:,a],k_,'valid') for a in(0,1)],1); q=np.float32(s_)
            q=cv2.approxPolyDP(q[:,None],.55,True)[:,0]
            if len(q)>2: P.append((q+.5)/up); n+=len(q)
        if P: L.append([C[j-1],P])
    # how well the flat drawing meets the picture
    D=np.zeros((h*up,w*up,3),np.float32)+b
    for c,P in L: m=np.zeros((h*up,w*up),np.uint8); cv2.fillPoly(m,[np.round(p*up-.5).astype(np.int32) for p in P],1); D[m>0]=c
    D=cv2.resize(D,(w,h),interpolation=cv2.INTER_AREA); er=np.sqrt((((D-y)*[.8,1.1,1.1])**2).sum(-1)); con=max(float(np.linalg.norm((c-b)*[.8,1.1,1.1])) for c in C); return dict(bg=b,L=L,q=float(er.mean()/max(con,8)),con=con,fg=share,n=n)
def draw(t,h,w,s=2):
    o=np.zeros((h*s,w*s,3),np.uint8); hx=lambda l:tuple(int(rgbh(l)[k:k+2],16) for k in(1,3,5)); o[:]=hx(t['bg'])
    for c,P in t['L']: cv2.fillPoly(o,[np.round(p*s*8).astype(np.int32) for p in P],hx(c),cv2.LINE_AA,3)
    return o
