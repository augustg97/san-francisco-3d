# fine alignment of the photos that see one wall: feature matches on the wall picture, then a small bundle adjustment
import sys; sys.path.insert(0,'/home/user/sf/tools'); from fronts import *
from scipy.optimize import least_squares; from scipy.sparse import lil_matrix
def refine(w,views,px=.03,log=1,top=1.5,far_off=2.4):
    P=w.pts(px,top=top); sift=cv2.SIFT_create(5000,contrastThreshold=.02); F=[]
    for d,u,p in views:
        im,_=p.sample(P); ok=mask(p,P).astype(np.uint8); del p._i; g=cv2.createCLAHE(3.,(8,8)).apply(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)); k,de=sift.detectAndCompute(g,ok*255); xy=np.array([q.pt for q in k],np.float32).reshape(-1,2); de=np.sqrt(de/(de.sum(1,keepdims=True)+1e-6)); F.append((xy,de.astype(np.float32),np.array([q.size for q in k])))
    n=len(views); par={}
    def find(a):
        while par.setdefault(a,a)!=a: par[a]=par[par[a]]; a=par[a]
        return a
    cnt=np.zeros((n,n),int); bf=cv2.BFMatcher()
    for i in range(n):
        for j in range(i+1,n):
            if len(F[i][0])<20 or len(F[j][0])<20: continue
            m=bf.knnMatch(F[i][1],F[j][1],k=2); a=np.array([(q[0].queryIdx,q[0].trainIdx) for q in m if len(q)==2 and q[0].distance<.8*q[1].distance]).reshape(-1,2).astype(int)
            if len(a)<12: continue
            dl=(F[j][0][a[:,1]]-F[i][0][a[:,0]])*px; med=np.median(dl[(abs(dl)<1.5).all(1)],0) if (abs(dl)<1.5).all(1).sum()>8 else None
            if med is None: continue
            bx=abs(views[i][1]/views[i][0]-views[j][1]/views[j][0])*far_off+.25; ok=(abs(dl[:,1]-med[1])<.35)&(abs(dl[:,0])<bx+.4); a=a[ok]
            if len(a)<10: continue
            cnt[i,j]=len(a)
            for s,t in a: par[find((i,int(s)))]=find((j,int(t)))
    tr={}
    for k in list(par): tr.setdefault(find(k),[]).append(k)
    T=[v for v in tr.values() if 2<=len(v) and len({a for a,_ in v})==len(v)]; T.sort(key=lambda v:-len(v)); T=T[:2500]
    if log: print('matches',cnt.sum(1)+cnt.sum(0),'tracks',len(T))
    if len(T)<30: return None
    vi=[];ti=[];B=[]                      # bearings in camera frames
    for t,v in enumerate(T):
        for a,k in v:
            x,y=F[a][0][k]; W3=w.a+w.t*((x+.5)*px); q=np.array([*W3,w.z0+w.h+top-(y+.5)*px]); p=views[a][2]; d=(q-p.c)@p.R.T; vi.append(a); ti.append(t); B.append(d/np.linalg.norm(d))
    vi=np.array(vi);ti=np.array(ti);B=np.array(B); C0=np.array([z[2].c for z in views]); R0=np.array([z[2].R for z in views]); K=np.array([z[2].W/2/np.pi for z in views])
    # start points: closest approach of the rays
    def tri(C,Rs,w8):
        D=np.einsum('ij,ijk->ik',B,Rs[vi]); A=np.eye(3)[None]-D[:,:,None]*D[:,None,:]; M=np.zeros((len(T),3,3));y=np.zeros((len(T),3)); np.add.at(M,ti,A*w8[:,None,None]); np.add.at(y,ti,np.einsum('ijk,ik->ij',A,C[vi])*w8[:,None]); n3=np.r_[w.n,0]; M+=.0006*np.outer(n3,n3)+1e-6*np.eye(3); y+=.0006*np.outer(np.full(len(T),n3@np.r_[w.a,0]+.2),n3); return np.linalg.solve(M,y[...,None])[...,0]
    X=tri(C0,R0,np.ones(len(vi)))
    def rodv(r):
        th=np.linalg.norm(r,axis=1)[:,None,None]+1e-12; k=np.zeros((len(r),3,3)); k[:,0,1]=-r[:,2];k[:,0,2]=r[:,1];k[:,1,0]=r[:,2];k[:,1,2]=-r[:,0];k[:,2,0]=-r[:,1];k[:,2,1]=r[:,0]; return np.eye(3)+np.sin(th)/th*k+(1-np.cos(th))/th**2*(k@k)
    def un(v): r=v[:3*n].reshape(n,3)*.01; c=v[3*n:6*n].reshape(n,3)*.1; return r,c,v[6*n:].reshape(-1,3)
    def res(v):
        r,c,x=un(v); Rs=np.einsum('nij,njk->nik',rodv(r),R0); d=np.einsum('ij,ikj->ik',x[ti]-(C0+c)[vi],Rs[vi]); d/=np.linalg.norm(d,axis=1)[:,None]; e=np.cross(d,B)*K[vi][:,None]; return np.r_[e.ravel(),(r/.012).ravel()*1.5,(c/.10).ravel()*1.5]
    m=3*len(vi); S=lil_matrix((m+6*n,6*n+3*len(T)),dtype=int); ix=np.arange(len(vi))
    for q in range(3):
        for s in range(3): S[3*ix+q,3*vi+s]=1; S[3*ix+q,3*n+3*vi+s]=1; S[3*ix+q,6*n+3*ti+s]=1
    for q in range(6*n): S[m+q,q]=1
    v=np.r_[np.zeros(6*n),X.ravel()]
    r=least_squares(res,v,jac_sparsity=S,loss='soft_l1',f_scale=1.5,max_nfev=25,x_scale=1.,method='trf'); rr,cc,x=un(r.x); e=np.linalg.norm(res(r.x)[:m].reshape(-1,3),axis=1); e0=np.linalg.norm(res(v)[:m].reshape(-1,3),axis=1)
    Rs=np.einsum('nij,njk->nik',rodv(rr),R0)
    if log: print('error px',np.percentile(e0,[50,80]).round(2),'->',np.percentile(e,[50,80]).round(2),'move',np.abs(cc).max(0).round(2),'turn',np.degrees(np.abs(rr).max()).round(2))
    for i,(d,u,p) in enumerate(views): p.c=C0[i]+cc[i]; p.R=Rs[i]; p.ex=np.median(e[vi==i]) if (vi==i).any() else 9; p.ne=int((vi==i).sum())
    ok=e<4; dp=((x-np.r_[w.a,0])[:,:2]@w.n); return dict(depth=dp,u=(x[:,:2]-w.a)@w.t,z=x[:,2]-w.z0,e=e,vi=vi,ti=ti)
if __name__=='__main__':
    from relief import *
    WL={'1305s':((-953.2,173.8),(-925.9,178.0),20.5),'1305e':((-925.9,178),(-929.9,202.5),20.5),'1297s':((-907,180.7),(-883.3,183.8),14.5),'1297w':((-911.3,204.8),(-907,180.7),14.5)}
    k=sys.argv[1]; a,b,h=WL[k]; w=Wall(a,b,h); by=groups(w,sys.argv[2:] or None); V=[]
    for t,l in by.items():
        l.sort(key=lambda z:np.hypot(z[0],z[1]-w.w/2)); s=[]
        for z in l:
            if all(np.hypot(z[1]-q[1],z[0]-q[0])>1.2 for q in s): s.append(z)
        V+=s[:8]
    r=refine(w,V); print([(p.tag[:5],round(p.ex,2),p.ne) for _,_,p in V]); print('depths',np.percentile(r['depth'],[5,25,50,75,95]).round(2))
    D,c=depth(w,{t:[z for z in V if z[2].tag==t] for t in by}); np.savez(f'/tmp/s/dep_{k}.npz',D=D,c=c)
    v=cv2.applyColorMap(np.clip((D+1.2)/3.6*255,0,255).astype(np.uint8),cv2.COLORMAP_TURBO); cv2.imwrite(f'/tmp/s/dep_{k}.jpg',np.hstack([v,cv2.cvtColor((np.clip(c,0,1)*255).astype(np.uint8),cv2.COLOR_GRAY2BGR)]))
