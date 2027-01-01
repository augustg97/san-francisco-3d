# depth of a street wall from several photos of the same drive (plane sweep), then a sharp composite picture.
import sys; sys.path.insert(0,'/home/user/sf/tools'); from fronts import *
def zn(a,k): m=cv2.blur(a,(k,k)); s=cv2.blur(a*a,(k,k))-m*m; return m,np.sqrt(np.maximum(s,0)+4.)
def sgm(C,p1=.06,p2=.35):
    H,W,D=C.shape; S=np.zeros_like(C)
    def run(X):                      # along axis 0
        L=np.empty_like(X); L[0]=X[0]
        for i in range(1,len(X)):
            q=L[i-1]; m=q.min(-1,keepdims=True); up=np.concatenate([q[:,1:],np.full_like(q[:,:1],9)],1)+p1; dn=np.concatenate([np.full_like(q[:,:1],9),q[:,:-1]],1)+p1; L[i]=X[i]+np.minimum(np.minimum(q,m+p2),np.minimum(up,dn))-m
        return L
    S+=run(C); S+=run(C[::-1])[::-1]; T=C.transpose(1,0,2); S+=run(T).transpose(1,0,2); S+=run(T[::-1])[::-1].transpose(1,0,2); return S
def groups(w,tags=None,far=30):
    by={}
    for d,u,p in w.views(far):
        if tags and p.tag not in tags: continue
        if u<-1.1*d or u>w.w+1.1*d: continue
        by.setdefault(p.tag,[]).append((d,u,p))
    return by
def depth(w,by,px=.06,ds=np.arange(-1.2,2.41,.06),nv=7,k=9,log=1):
    vol=None; wt=None
    for t,l in by.items():
        l=sorted(l,key=lambda z:z[1]); sel=[]
        for z in l:                  # keep views at least 1.2 m apart
            if all(np.hypot(z[1]-q[1],z[0]-q[0])>1.2 for q in sel): sel.append(z)
        if len(sel)<3: continue
        c0=np.array([z[1] for z in sel]); 
        if len(sel)>nv: sel=[sel[i] for i in np.argsort(np.abs(c0-w.w/2)+np.array([z[0] for z in sel])*.3)[:nv]]
        if log: print(t,[(round(z[1]),round(z[0])) for z in sel])
        N=len(sel); V=[]
        P0=w.pts(px); ims=[z[2].img().astype(np.float32).mean(-1) for z in sel]
        for z in sel: del z[2]._i
        for di,dd in enumerate(ds):
            P=P0+np.r_[w.n*dd,0].astype(np.float32); A=[];O=[]
            for (d,u,p),im in zip(sel,ims):
                p.H,p.W=im.shape; U,Vv,n=p.uv(P); A.append(cv2.remap(im,U,Vv,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)); 
                if di==0: O.append(mask(p,P))
            if di==0: OK=O
            Z=[]
            for a in A: m,s=zn(a,k); Z.append((a-m)/s)
            cs=[]
            for i in range(N):
                for j in range(i+1,min(N,i+3)):
                    c=1-cv2.blur(Z[i]*Z[j],(k,k)); c[~(OK[i]&OK[j])]=1.; cs.append(np.clip(c,0,1.2))
            cs=np.sort(np.stack(cs),0); V.append(cs[:max(2,int(len(cs)*.55))].mean(0))
        V=np.stack(V,-1); vol=V if vol is None else np.minimum(vol,V)*.6+.4*(vol+V)/2
    if vol is None: return None,None
    S=sgm(vol.astype(np.float32)); i=S.argmin(-1); conf=1-np.take_along_axis(vol,i[...,None],-1)[...,0]; return ds[i],conf
if __name__=='__main__':
    WL={'1305s':((-953.2,173.8),(-925.9,178.0),20.5),'1305e':((-925.9,178),(-929.9,202.5),20.5),'1297s':((-907,180.7),(-883.3,183.8),14.5),'1297w':((-911.3,204.8),(-907,180.7),14.5)}
    k=sys.argv[1]; a,b,h=WL[k]; w=Wall(a,b,h); by=groups(w,sys.argv[2:] or None); D,c=depth(w,by); np.savez(f'/tmp/s/dep_{k}.npz',D=D,c=c)
    v=cv2.applyColorMap(np.clip((D+1.2)/3.6*255,0,255).astype(np.uint8),cv2.COLORMAP_TURBO); cv2.imwrite(f'/tmp/s/dep_{k}.jpg',np.hstack([v,cv2.cvtColor((np.clip(c,0,1)*255).astype(np.uint8),cv2.COLOR_GRAY2BGR)]))
