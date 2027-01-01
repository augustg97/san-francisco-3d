# relief of a front as vertical runs: one depth profile along the wall for the upper floors, one for the ground floor, one up the cornice
import sys; sys.path.insert(0,'/home/user/sf/tools'); from relief import *; from wallba import refine
WL={'1305s':((-953.2,173.8),(-925.9,178.0),20.5,4.6),'1305e':((-925.9,178),(-929.9,202.5),20.5,4.6),'1297s':((-908,180.6),(-883.3,184.4),14.5,4.4),'1297w':((-911.3,204.8),(-907.6,181.2),14.5,4.4),'1195w':((-902.2,156.5),(-900.1,142.6),7,3),'1195n':((-890.7,158.2),(-902.2,156.5),7,3)}
def vol(w,sel,px,ds,k=9):
    P0=w.pts(px); ims=[]; N=len(sel); V=[]
    for z in sel: ims.append(z[2].img().astype(np.float32).mean(-1)); del z[2]._i
    OK=[mask(z[2],P0) for z in sel]
    for dd in ds:
        P=P0+np.r_[w.n*dd,0].astype(np.float32); Z=[]
        for (d,u,p),im in zip(sel,ims):
            p.H,p.W=im.shape; U,Vv,n=p.uv(P); a=cv2.remap(im,U,Vv,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); m,s=zn(a,k); Z.append((a-m)/s)
        cs=[]
        for i in range(N):
            for j in range(i+1,min(N,i+3)):
                c=1-cv2.blur(Z[i]*Z[j],(k,k)); c[~(OK[i]&OK[j])]=1.; cs.append(np.clip(c,0,1.1))
        cs=np.sort(np.stack(cs),0); V.append(cs[:max(2,int(len(cs)*.5))].mean(0))
    return np.stack(V,-1)
def dp(C,p1,p2,s1=1):
    n,D=C.shape; L=C.copy(); B=np.zeros((n,D),int); I=np.arange(D)
    for i in range(1,n):
        q=L[i-1]; best=q.copy(); arg=I.copy()
        for s in(1,2):
            for sg in(-1,1):
                r=np.full(D,1e9); 
                if sg>0: r[s:]=q[:-s]
                else: r[:-s]=q[s:]
                r=r+p1*s; m=r<best; best=np.where(m,r,best); arg=np.where(m,I-sg*s,arg)
        j=q.argmin(); m=q[j]+p2<best; best=np.where(m,q[j]+p2,best); arg=np.where(m,j,arg); L[i]=C[i]+best; B[i]=arg
    o=np.zeros(n,int); o[-1]=L[-1].argmin()
    for i in range(n-1,0,-1): o[i-1]=B[i,o[i]]
    return o
def pick(w,by,n=7):
    V=[]
    for t,l in by.items():
        l.sort(key=lambda z:np.hypot(z[0],z[1]-w.w/2)); s=[]
        for z in l:
            if all(np.hypot(z[1]-q[1],z[0]-q[0])>1.2 for q in s): s.append(z)
        V+=s[:n]
    return V
if __name__=='__main__':
    k=sys.argv[1]; a,b,h,g0=WL[k]; w=Wall(a,b,h); by=groups(w,sys.argv[2:] or None); V=pick(w,by); r=refine(w,V); print([(p.tag[:5],round(p.ex,2),p.ne) for _,_,p in V])
    V=[z for z in V if z[2].ex<2.5 and z[2].ne>60]; px=.06; ds=np.arange(-2.6,2.0,.06); C=None
    for t in {z[2].tag for z in V}:
        s=sorted([z for z in V if z[2].tag==t],key=lambda z:z[1])
        if len(s)>=3: v=vol(w,s,px,ds); C=v if C is None else np.minimum(C,v)
    z=w.h+2-(np.arange(C.shape[0])+.5)*px; f=lambda m: np.minimum(C[m],.9).mean(0); up=f((z>g0+.3)&(z<w.h-1.9)); gr=f((z>.9)&(z<g0-.6)); np.savez(f'/tmp/s/prof_{k}.npz',C=C.astype(np.float16),ds=ds,z=z)
    n=lambda A:(A-np.median(A,1,keepdims=True))
    pu=ds[dp(n(up)*10,.05,1.2)]; pg=ds[dp(n(gr)*10,.05,1.2)]; print('upper',[round(float(q),2) for q in pu[::8]]); print('ground',[round(float(q),2) for q in pg[::8]])
    im=lambda A,p:cv2.resize(np.dstack([np.uint8(np.clip((n(A)+.35)/.5,0,1)*255)]*3).transpose(1,0,2)[::-1],None,fx=2,fy=4,interpolation=cv2.INTER_NEAREST)
    o=[]
    for A,p in((up,pu),(gr,pg)):
        i=im(A,p)
        for x,v in enumerate(p): cv2.circle(i,(x*2,int((len(ds)-1-(v-ds[0])/.06)*4)+2),1,(0,0,255),-1)
        o.append(i)
    cv2.imwrite(f'/tmp/s/prof_{k}.png',np.vstack(o))
