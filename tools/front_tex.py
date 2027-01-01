# front_tex.py <front> [final]: photo picture of a front on its relief -> site/blk/f_<front>.jpg + raw/fronts/<front>.npz; without 'final' a gridded preview for writing the relief
import sys; sys.path.insert(0,'/home/user/sf/tools'); from prof import *
import importlib; SPEC=importlib.import_module('front_spec').SPEC; os.makedirs(R+'fronts',exist_ok=True)
def load(k,log=1):
    s=SPEC[k]; w=Wall(s['a'],s['b'],s['h']); w.z0=s.get('z0',w.z0); f=R+f'fronts/{k}_pose.json'; L={p.id:p for p in all_()}
    if os.path.exists(f):
        V=[]
        for i,c,Rm,ex in json.load(open(f)):
            p=L[i]; p.c=np.array(c); p.R=np.array(Rm); p.ex=ex; V.append(((p.c[:2]-w.a)@w.n,(p.c[:2]-w.a)@w.t,p))
    else:
        by=groups(w,s['rigs'],s.get('far',30)); V=pick(w,by,s.get('n',7)); refine(w,V,px=s.get('bapx',.03)); V=[z for z in V if z[2].ex<2.6 and z[2].ne>50]; json.dump([(p.id,p.c.tolist(),p.R.tolist(),float(p.ex)) for _,_,p in V],open(f,'w'))
    return s,w,V
def cyl(s): return next((q for q in s.get('f',[]) if q[0]=='cyl'),None)
def rcyl(q,Z): return q[3]+q[8]*np.clip((Z-q[6])/(q[7]-q[6]),0,1)**1.4
def Dof(s,U,Z):          # offset from the wall line at (u,z)
    U=np.asarray(U,float); Z=np.asarray(Z,float); D=np.full(U.shape,float(s['d']))
    for q in s.get('f',[]):
        k=q[0]
        if k=='box': _,u0,u1,z0,z1,d=q; m=(U>=u0)&(U<u1)&(Z>=z0)&(Z<z1); D[m]=d
        elif k=='bay':                    # canted bay: base line u0..u1, front face c in from each side
            _,u0,u1,z0,z1,d,c=q; base=s['d']; t=np.clip(np.minimum((U-u0)/c,(u1-U)/c),0,1); m=(U>=u0)&(U<u1)&(Z>=z0)&(Z<z1); D[m]=np.maximum(D,base+(d-base)*t)[m]
        elif k=='cyl': _,c,dc,r,z0,z1=q[:6]; R_=rcyl(q,Z); m=(np.abs(U-c)<R_)&(Z>=z0)&(Z<z1); D[m]=np.maximum(D,dc+np.sqrt(np.clip(R_*R_-(U-c)**2,0,None)))[m]
        elif k=='cor':                    # cornice: grows from the wall at z0 to d at z1
            _,u0,u1,z0,z1,d,pw=q; t=np.clip((Z-z0)/(z1-z0),0,1)**pw; m=(U>=u0)&(U<u1)&(Z>=z0); D[m]=(D+d*t)[m]
        elif k=='arch': _,u0,u1,z0,z1,d=q; c=(u0+u1)/2;r=(u1-u0)/2; m=(U>=u0)&(U<u1)&(Z>=z0)&((Z<z1-r)|(np.hypot(U-c,Z-(z1-r))<r)); D[m]=d
        elif k=='awn': _,u0,u1,z0,z1,d=q; m=(U>=u0)&(U<u1)&(Z>=z0)&(Z<z1); D[m]=(s['d']+.08+(d-.08)*np.clip((z1-Z)/(z1-z0-.25),0,1))[m]
    return D
def relief(s,w,px,top):   # the same for every picture cell
    nx=int(w.w/px); nz=int((s['h']+top)/px); u=(np.arange(nx)+.5)*px; z=s['h']+top-(np.arange(nz)+.5)*px; U,Z=np.meshgrid(u,z); return U,Z,Dof(s,U,Z).astype(np.float32)
def patch(s,im,px,top):   # copy clean wall over what stands in front of it, with soft edges
    H,W=im.shape[:2]; im=im.astype(np.float32)
    for q in s.get('p',[]):
        if q[0] in('mir','fill','tint'):   # mir: u0 u1 z0 z1 axis (a cheek the photos never saw, from its twin); fill: plain wall from a clean box; tint: pull a paint colour to another
            u0,u1,z0,z1=q[1:5]; x0,x1=max(0,int(u0/px)),min(W,int(u1/px)); y0,y1=max(0,int((s['h']+top-z1)/px)),min(H,int((s['h']+top-z0)/px)); X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1))
            if q[0]=='tint': b=im[y0:y1,x0:x1]; m=np.clip((b[...,0]-b[...,2]+2)/8,0,1)*np.clip((150-b.mean(2))/40,0,1); m=cv2.GaussianBlur(m.astype(np.float32),(0,0),2)[...,None]; im[y0:y1,x0:x1]=b*(1-m)+m*b.mean(2,keepdims=True)*np.float32(q[5]); continue
            if q[0]=='mir': mx,my=(2*q[5]/px-X-1),Y
            else: a,b,c,d=q[5:9]; w_,h_=(b-a)/px,(d-c)/px; tri=lambda v,n:np.abs((v/n)%2-1)*n; mx=a/px+tri(X-x0,w_); my=(s['h']+top-d)/px+tri(Y-y0,h_)
            src=cv2.remap(im,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR); fe=max(1,int(.05/px)); e=np.minimum(np.minimum(X-x0+(x0==0)*9999,x1-1-X+(x1==W)*9999),np.minimum(Y-y0,y1-1-Y+(y1==H)*9999)); a_=np.clip(e/fe,0,1)[...,None].astype(np.float32); im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-a_)+src*a_; continue
        u0,u1,z0,z1,du,dz=q
        if du==0 and dz==0: continue
        x0,x1=max(0,int(u0/px)),min(W,int(u1/px)); y0,y1=max(0,int((s['h']+top-z1)/px)),min(H,int((s['h']+top-z0)/px)); X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); src=cv2.remap(im,(X+du/px).astype(np.float32),(Y-dz/px).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        fe=int(.12/px); e=np.minimum(np.minimum(X-x0+(x0==0)*9999,x1-1-X+(x1==W)*9999),np.minimum(Y-y0,y1-1-Y+(y1==H)*9999)); a=np.clip(e/fe,0,1)[...,None].astype(np.float32)
        if x0==0: a=np.clip(np.minimum(x1-1-X,np.minimum(Y-y0,y1-1-Y))/fe,0,1)[...,None].astype(np.float32)
        im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-a)+src*a
    return im
def pw(p,x): p=np.array(p,float); return np.interp(x,p[:,0],p[:,1])
def mesh(s,w,top,px,nx,nz):       # few triangles: grid lines only where the relief bends
    e=.012; us={0,w.w}; zs={0.,s['h']+top}; c=cyl(s)
    step=lambda S,*v: [S.update((x-e,x+e)) for x in v]
    for q in s.get('f',[]):
        k=q[0]
        if k=='cyl': [us.add(q[1]+q[3]*np.sin(t)) for t in np.linspace(-1.5,1.5,13)]; [us.add(q[1]+1.45*q[3]*np.sin(t)) for t in (-1.4,-1.1,1.1,1.4)]; step(zs,q[4]); zs.update(np.linspace(q[6],q[7],5))
        else: step(us,q[1],q[2]); step(zs,q[3],q[4])
        if k=='bay': us.update((q[1]+q[6],q[2]-q[6]))
        if k=='cor': zs.update(np.linspace(q[3],q[4],4))
        if k=='arch': r=(q[2]-q[1])/2; us.update(np.linspace(q[1],q[2],9)); zs.update(q[4]-r+r*np.sin(np.linspace(0,1.5,5)))
        if k=='awn': zs.add(q[3]+.25)
    T=s['t'] if isinstance(s['t'],list) else [(0,s['t']),(w.w,s['t'])]; us.update(p[0] for p in T); zs.add(min(p[1] for p in T)); L=s.get('lim',[(0,99,0,w.w)])
    for l in L[1:]: step(zs,l[0])
    for l in L: us.update(x for x in l[2:] if not isinstance(x,tuple))
    if L[-1][2:] and not isinstance(L[-1][3],tuple): us.add(max(w.w,L[-1][3]))
    def uni(S): S=sorted(S); o=[S[0]]; [o.append(x) for x in S[1:] if x-o[-1]>.006]; return np.array(o)
    u=uni(us); z=uni(z_ for z_ in zs if -.1<=z_<=max(p[1] for p in T)+.01); z=np.unique(np.r_[z,max(p[1] for p in T)]); U,Z=np.meshgrid(u,z); UL=np.zeros_like(Z); UR=np.zeros_like(Z)
    for z0,z1,a,b in L:
        m=(Z>=z0)&(Z<z1); f=lambda x: c[1]+x[1]*rcyl(c,Z)*.7071 if isinstance(x,tuple) else np.full(Z.shape,x); UL[m]=f(a)[m]; UR[m]=f(b)[m]
    U=np.clip(U,UL,UR); Z=np.minimum(Z,pw(T,U)); D=Dof(s,U,Z); tu=s.get('tu',(0.02,w.w-.02)); W_=nx*px; H_=nz*px; uvu=np.clip(U,*tu)/W_; uvv=1-(s['h']+top-Z)/H_
    ny,nx_=U.shape; P=[];I=[]; V=np.dstack([U,Z,D,uvu,uvv]).reshape(-1,5); id_=lambda j,i:j*nx_+i; vs=[*V]
    def quad(a,b,c_,d):
        for t in ((a,b,c_),(a,c_,d)):
            p=np.array([vs[i][:3] for i in t]); 
            if np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))>2e-4: I.append(t)
    for j in range(ny-1):
        for i in range(nx_-1): quad(id_(j,i),id_(j,i+1),id_(j+1,i+1),id_(j+1,i))
    def back(line,rev):               # close the top and the ends back into the building
        base=len(vs)
        for q in line: v=vs[q].copy(); v[2]=s['d']-1.2; vs.append(v)
        for k in range(len(line)-1): a=(line[k],line[k+1],base+k+1,base+k); quad(*(a if not rev else a[::-1]))
    b0=len(vs); back([id_(ny-1,i) for i in range(nx_)],0); cap=s.get('cap',(1,1))
    for v in vs[b0:]: v[4]-=.25/H_
    if cap[0] and not isinstance(L[-1][2],tuple): back([id_(j,0) for j in range(ny)],1)
    if cap[1] and not isinstance(L[-1][3],tuple): back([id_(j,nx_-1) for j in range(ny)],0)
    return np.array(vs),np.array(I)
def comp(s,w,V,px,top,D,keep=5):
    P=w.pts(px,top=top); P=P[:D.shape[0],:D.shape[1]]; P[...,:2]+=w.n*D[...,None]; P=P.astype(np.float32); gz_,gx=np.gradient(cv2.GaussianBlur(D,(0,0),2),px); N=np.dstack([w.n[0]-w.t[0]*gx,w.n[1]-w.t[1]*gx,gz_]); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    I=[];Q=[]; order={t:i for i,t in enumerate(s['rigs'])}
    for d,u,p in V:
        im,n=p.sample(P); v=(p.c-P)/n[...,None]; cs=np.clip((v*N).sum(-1),0,1); q=cs**1.5/n*(p._i.shape[1]/7680); q[~mask(p,P)]=0; q*=s.get('wt',{}).get(p.tag,1.); del p._i; I.append(im.astype(np.float32)); Q.append(q.astype(np.float32))
    I=np.array(I);Q=np.array(Q); Q=np.array([cv2.GaussianBlur(q,(0,0),.25/px) for q in Q])*(Q>0); ref=int(np.argmax([q.sum() for q in Q]))
    for i in range(len(I)):               # one exposure for all, measured where both see the wall
        if i!=ref: m=(Q[i]>0)&(Q[ref]>0)&(I[i].min(-1)>12)&(I[ref].max(-1)<248)&(I[ref].min(-1)>12); 
        if i!=ref and m.sum()>999: I[i]*=np.exp(np.median(np.log(I[ref][m]/I[i][m]),0))
    K=min(keep,len(I)); o=np.argsort(-Q,0)[:K]; T=np.take_along_axis(I,o[...,None],0); q=np.take_along_axis(Q,o,0); lo=np.array([cv2.GaussianBlur(t,(0,0),.05/px) for t in T]); med=np.median(np.where((q>0)[...,None],lo,np.nan),0) if 0 else np.median(lo,0)
    e=np.abs(lo-med).mean(-1); e=np.array([cv2.GaussianBlur(x,(0,0),.12/px) for x in e]); sc=q/(q.max(0)+1e-9)*np.exp(-(e/14)**2)+q*1e-6; lab=np.take_along_axis(o,sc.argmax(0)[None],0)[0].astype(np.uint8)
    for _ in range(3): lab=cv2.medianBlur(lab,2*int(.2/px)+1 if 2*int(.2/px)+1<255 else 253)
    W=np.array([(lab==i).astype(np.float32) for i in range(len(I))])*(Q>0); out=0
    # two bands: colour blends wide, detail blends narrow
    a=np.array([cv2.GaussianBlur(x,(0,0),.35/px) for x in W])+1e-6; b=np.array([cv2.GaussianBlur(x,(0,0),.02/px) for x in W])+1e-6; a/=a.sum(0); b/=b.sum(0)
    for i in range(len(I)): l=cv2.GaussianBlur(I[i],(0,0),.35/px); out=out+l*a[i][...,None]+(I[i]-l)*b[i][...,None]
    return np.clip(out,0,255),lab
if __name__=='__main__':
    k=sys.argv[1]; fin='final' in sys.argv
    if 'mesh' in sys.argv:
        s=SPEC[k]; w=Wall(s['a'],s['b'],s['h']); w.z0=s.get('z0',w.z0); q=np.load(R+f'fronts/{k}.npz'); H,W=cv2.imread(R+f'fronts/{k}.png').shape[:2]; v,I=mesh(s,w,s.get('top',1.2),s['px'],W,H); np.savez_compressed(R+f'fronts/{k}.npz',v=v,i=I,z0=w.z0,a=w.a,t=w.t,n=w.n); print(k,'mesh',len(v),len(I)); sys.exit()
    s,w,V=load(k); px=s['px'] if fin else .03; top=s.get('top',1.2); U,Z,D=relief(s,w,px,top); im,lab=comp(s,w,V,px,top,D,s.get('keep',5)); print(k,im.shape,len(V),[(p.tag[:5],p.id[-5:],round(p.ex,2)) for _,_,p in V])
    if fin: im8=patch(s,im,px,top).astype(np.uint8); cv2.imwrite(R+f'fronts/{k}.png',im8); v,I=mesh(s,w,top,px,im.shape[1],im.shape[0]); np.savez_compressed(R+f'fronts/{k}.npz',v=v,i=I,z0=w.z0,a=w.a,t=w.t,n=w.n); print('mesh',len(v),len(I))
    else:
        im=patch(s,im,px,top); g=im.astype(np.uint8).copy(); H=g.shape[0]
        for x in range(0,int(w.w)+1): c=int(x/px); cv2.line(g,(c,0),(c,H),(0,255,255) if x%5==0 else (0,160,160),1); cv2.putText(g,str(x),(c+2,10),0,.38,(0,0,255),1)
        for z in range(0,int(s['h']+top)+1): c=int((s['h']+top-z)/px); cv2.line(g,(0,c),(g.shape[1],c),(0,255,255) if z%5==0 else (0,160,160),1); cv2.putText(g,str(z),(1,c-2),0,.38,(0,0,255),1)
        cv2.imwrite(f'/tmp/s/g_{k}.jpg',g); cv2.imwrite(f'/tmp/s/p_{k}.jpg',im.astype(np.uint8))
