# what people_bake.py adds to MakeHuman's own clothes: coats, skirts and dresses, padded jackets, hats, headscarves, glasses, beards, short hair, bags. Units: 10 cm; x to the person's left, y up, z forward
import numpy as np,cv2,math
from scipy.spatial import ConvexHull,cKDTree
hexc=lambda c:np.array([int(c[k:k+2],16) for k in(1,3,5)],np.float32)
def cloth(c,H=192,W=192,k='plain',seed=1,folds=0,c2='#000000'):
    r=np.random.default_rng(seed); y,x=np.mgrid[:H,:W].astype(np.float32); n=cv2.GaussianBlur(r.normal(0,1,(H,W)).astype(np.float32),(0,0),1.)*.9; b=cv2.GaussianBlur(r.normal(0,1,(H,W)).astype(np.float32),(0,0),14)*7; g=1+.05*n+.05*np.clip(b,-2,2)
    if k=='knit': g*=.9+.1*np.sin(x*2*math.pi/6)
    if k=='rib': g*=.86+.14*np.sin(x*2*math.pi/8)
    if folds: t=y/H; ph=np.cumsum(r.normal(0,.05,W))*2; g*=1+folds*t*np.sin(x/W*2*math.pi*9+ph[None,:]*(1+t))
    a=hexc(c)*g[...,None]
    if k=='coat': m=np.abs(x-W*.25)<1.2; a[m]*=.45
    if k=='dots': m=((x%24-12)**2+(y%24-12)**2<14); a[m]=hexc(c2)
    if k=='flower':
        for _ in range(170): cv2.circle(a,(int(r.integers(W)),int(r.integers(H))),int(r.integers(2,5)),tuple(float(v) for v in hexc(c2)*r.uniform(.7,1.1)),-1,cv2.LINE_AA)
    if k=='stripe': a[(y%20)<8]=hexc(c2)*g[(y%20)<8][:,None]
    if k=='check': a*=(1-.28*((x%28)<12)-.2*((y%28)<12))[...,None]
    return np.dstack([a.clip(0,255),np.full((H,W),255.)]).astype(np.uint8)
def sheet(G,im,w,kind,close=True,keep=None):
    # a grid of points (rows, columns, 3) as a part ; w (rows, columns, 6)
    m,n=G.shape[:2]; X=G.reshape(-1,3); N=n if close else n-1; F=[];U=[]; ix=lambda i,j:i*n+j%n; ux=lambda i,j:i*(n+1)+j
    uv=np.array([[j/N,1-i/(m-1)] for i in range(m) for j in range(n+1)]); 
    for i in range(m-1):
        for j in range(N):
            if keep is not None and not keep(X[[ix(i,j),ix(i,j+1),ix(i+1,j+1),ix(i+1,j)]].mean(0)): continue
            F+=[[ix(i,j),ix(i+1,j),ix(i+1,j+1)],[ix(i,j),ix(i+1,j+1),ix(i,j+1)]]; U+=[[ux(i,j),ux(i+1,j),ux(i+1,j+1)],[ux(i,j),ux(i+1,j+1),ux(i,j+1)]]
    return (X,np.array(F),np.array(U),uv,im,w.reshape(-1,6),kind,None)
def rad(P,c,D):   # how far the hull of flat points reaches from c in each direction
    h=ConvexHull(P); e=h.equations; q=D@e[:,:2].T; o=-(e[:,2]+e[:,:2]@c); r=np.where(q>1e-6,o/np.maximum(q,1e-6),1e9).min(1); return np.maximum(r,.05)
TH=lambda n:np.arange(n)/n*2*math.pi
def boxy(c,s,n=3,e=.35):   # a box with rounded edges, as a sheet ball
    m=7; k=14; G=np.zeros((m,k,3)); 
    for i in range(m):
        a=math.pi*(i/(m-1)-.5); 
        for j in range(k):
            b=2*math.pi*j/k; f=lambda v:np.sign(v)*abs(v)**e; G[i,j]=[f(math.cos(a))*f(math.cos(b))*s[0]/2,-f(math.sin(a))*s[1]/2,f(math.cos(a))*f(math.sin(b))*s[2]/2]
    return G+np.array(c)
def band(P,w,ax):  # a strap along points P, width w across ax
    P=np.array(P); ax=np.array(ax,float); ax=ax/np.linalg.norm(ax,axis=-1,keepdims=True); return np.stack([P-ax*w/2,P+ax*w/2],1)
def slope(P,c0):   # weights of cloth that hangs below the hips
    return P
def wear(p,V,parts,JV,wf,hs,BM_body):
    out=[]; J=lambda k:V[JV[k]].mean(0); arm=wf[:,3]>.3; body=BM_body; torso=body[~arm[body]&(hs[body]<.4)]
    C=[q for q in parts if q[6]=='cloth']; pts=np.concatenate([V[torso]]+[q[0][(q[5][:,3]<.3)] for q in C]); hip=J('l-upper-leg')[1]; kn=J('l-knee')[1]; an=J('l-ankle')[1]; sh=J('l-shoulder')[1]; seed=int(p['cm']*7+p['age']); r_=np.random.default_rng(seed)
    if p.get('coat') and p.get('_tint') and p.get('top'):
        z=p['_tint'](C[0][4],p['top']); z=z[...,:3][z[...,3]>128].reshape(-1,3); l=z.mean(1); z=z[l>np.percentile(l,30)]; p['coat']=('#%02x%02x%02x'%tuple(int(v) for v in np.median(z,0)),p['coat'][1])
    def tail(y0,y1,c,k,flare,off,c2='#ffffff',m=9,n=30,folds=.1,wav=.03):
        T=TH(n); D=np.stack([np.cos(T),np.sin(T)],1); G=np.zeros((m,n,3)); w=np.zeros((m,n,6)); pr=None
        for i in range(m):
            t=i/(m-1); y=y0+(y1-y0)*t; S=pts[np.abs(pts[:,1]-y)<.4][:,[0,2]]
            if len(S)<8: r=pr
            else: ce=np.array([0,(S[:,1].min()+S[:,1].max())/2]); r=rad(S,ce,D)
            r=r+off*(.55+.45*min(1,t*3)); r=r if pr is None else np.maximum(r,pr*.985); pr=r; q=r+flare*t+wav*t*r*np.sin(T*7+seed)
            G[i]=np.stack([ce[0]+D[:,0]*q,np.full(n,y),ce[1]+D[:,1]*q],1); s=np.clip((hip+.4-y)/max(.5,hip+.4-kn),0,1); w[i,:,0]=.72*s*s*(3-2*s); w[i,:,5]=np.clip(G[i,:,0]/1.1,-1,1)
        out.append(sheet(G,cloth(c,H=192,W=420,k=k,seed=seed,folds=folds,c2=c2),w,'extra'))
    if p.get('coat'): c,l=p['coat']; tail(hip+.75,kn+(hip-kn)*(1-l),c,'coat',.35,.16,folds=.07)
    if p.get('skirt'): c,l,k,c2=(list(p['skirt'])+['plain','#ffffff'])[:4]; tail(hip+1.0,(hip+(kn-hip)*l) if l<=1 else kn+(an-kn)*(l-1),c,k,.55 if l<1.2 else .8,.08,c2,m=11,folds=.16,wav=.045)
    eye=(J('l-eye')+J('r-eye'))/2; Hd=body[hs[body]>.6]; HP=V[Hd]; ce=np.array([0,eye[1]+.25,HP[HP[:,1]>eye[1]][:,2].mean()]); d=HP-ce; R=np.linalg.norm(d,axis=1); tr=cKDTree(d/R[:,None]); hair=.14 if p.get('hair') else .05
    def skull(D,add):
        _,i=tr.query(D.reshape(-1,3),k=10); r=np.sort(R[i],1)[:,-3].reshape(D.shape[:-1]); return cv2.GaussianBlur(np.tile(r,(1,3)).astype(np.float32),(0,0),1.6)[:,r.shape[1]:2*r.shape[1]]+add
    if p.get('hat'):
        k,c=p['hat'][:2]; n,m=28,8; T=TH(n); lo=np.where(np.sin(T)>0,math.radians(14 if k!='beanie' else 9),math.radians(-16 if k=='beanie' else -2)); lo=lo*np.abs(np.sin(T))+math.radians(2)*(1-np.abs(np.sin(T))); G=np.zeros((m,n,3)); D=np.zeros((m,n,3))
        for i in range(m): e=lo+(math.pi/2-.02-lo)*(1-(i/(m-1))); D[i]=np.stack([np.cos(e)*np.cos(T),np.sin(e),np.cos(e)*np.sin(T)],1)
        rr=skull(D,hair+(.1 if k=='beanie' else .07)); 
        rr[0]=rr[1].mean(); rr=rr*(1.02 if k!='beanie' else 1)
        G=ce+D*rr[...,None]; w=np.zeros((m,n,6)); out.append(sheet(G,cloth(c,k='rib' if k=='beanie' else 'plain',seed=seed),w,'hat'))
        if k=='beanie': E=np.stack([ce+D[-2]*(rr[-2]+.05)[:,None],ce+D[-1]*(rr[-1]+.07)[:,None]]); E[0,:,1]+=.12; out.append(sheet(E,cloth(c,k='rib',seed=seed),np.zeros((2,n,6)),'hat'))
        else:
            q=G[-1]; f=np.clip((np.sin(T)-.45)/.55,0,1)**.5 if k=='cap' else np.ones(n); L=.78 if k=='cap' else .95 if k=='sun' else .5; dr=np.stack([np.cos(T),np.zeros(n),np.sin(T)],1); b=np.stack([q,q+dr*(f*L*.55)[:,None]+[0,-.05,0],q+dr*(f*L)[:,None]+np.stack([0*T,-.16*f if k!='bucket' else -.42*f,0*T],1)]); out.append(sheet(b,cloth(p['hat'][2] if len(p['hat'])>2 else c,seed=seed),np.zeros((3,n,6)),'hat'))
    if p.get('scarf'):
        c=p['scarf']; n,m=30,16; T=TH(n); D=np.stack([np.cos(T),np.sin(T)],1); top=HP[:,1].max()+.1; chin=J('jaw')[1]-.35; bot=sh-.55; A=np.concatenate([V[body[~arm[body]]]]+[q[0][q[5][:,3]<.3] for q in C]); G=np.zeros((m,n,3)); ys=np.r_[top-np.array([0,.06,.2,.42,.7]),np.linspace(top-1.05,bot,m-5)]; pr=None
        for i,y in enumerate(ys):
            S=A[np.abs(A[:,1]-min(y,top-.25))<.22][:,[0,2]]; S=S[np.abs(S[:,0])<1.15]; c_=np.array([0,(S[:,1].min()+S[:,1].max())/2]); r=rad(S,c_,D)+.13; 
            if y>top-.7: a=max(0,(top-y)/.7); r=r*math.sqrt(max(.0009,1-(1-a)**2))
            if y<chin: r=np.minimum(np.maximum(r,(pr if pr is not None else r)*.93),1.5)
            pr=r; e=max(0,(chin-y)/(chin-bot)); G[i]=np.stack([c_[0]+D[:,0]*r*(1+.12*e),np.full(n,y)+e*(.55*np.abs(D[:,0])-.35),c_[1]+D[:,1]*r*(1+.05*e)],1)
        face=lambda q:not(q[2]>ce[2]+.25 and abs(q[0])<.72 and chin+.02<q[1]<eye[1]+.62)
        out.append(sheet(G,cloth(c,seed=seed,folds=.05),np.zeros((m,n,6)),'hat',keep=face))
    if p.get('glasses'):
        c,dark=p['glasses']; im=np.zeros((64,64,4),np.uint8); cv2.ellipse(im,(32,32),(27,26),0,0,360,(*map(int,hexc('#0b0c0e' if dark else c)),255),-1 if dark else 5,cv2.LINE_AA); im[...,3]=np.where(im[...,3]>100,255,0)
        if dark: cv2.ellipse(im,(24,22),(12,6),-20,0,360,(70,80,92,255),-1)
        solid=cloth(c,32,32)
        for s,q in((1,'l-eye'),(-1,'r-eye')):
            e=J(q); near=HP[(np.hypot(HP[:,0]-e[0],HP[:,1]-e[1])<.3)]; z=near[:,2].max()+.03; a,b=.27,.23; G=np.array([[[e[0]-a,e[1]+b-.03,z],[e[0]+a,e[1]+b-.03,z]],[[e[0]-a,e[1]-b-.03,z],[e[0]+a,e[1]-b-.03,z]]]); G[...,2]-=np.abs(G[...,0]-e[0]+0)*0+np.maximum(0,(G[...,0]*s-abs(e[0])))*.35
            q_=sheet(G,im,np.zeros((2,2,6)),'lens',close=False); q_[3][:]=[[0,1],[1,1],[1,1],[0,0],[1,0],[1,0]]; out.append(q_)
            x=e[0]+s*a; hx=np.abs(HP[np.abs(HP[:,1]-e[1])<.2][:,0]).max()+.03; zb=HP[np.abs(HP[:,1]-e[1])<.2][:,2]; T_=np.array([[x,e[1]+.05,z-.1],[s*hx,e[1]+.04,z-.55],[s*hx,e[1],ce[2]-.1]]); out.append(sheet(np.stack([T_+[0,.03,0],T_-[0,.03,0]]),solid,np.zeros((2,3,6)),'cloth0',close=False))
        l,r=J('l-eye'),J('r-eye'); z=HP[(np.abs(HP[:,0])<.12)&(np.abs(HP[:,1]-eye[1])<.15)][:,2].max()+.04; B=np.array([[r[0]+.24,eye[1]+.06,z-.03],[0,eye[1]+.09,z],[l[0]-.24,eye[1]+.06,z-.03]]); out.append(sheet(np.stack([B+[0,.025,0],B-[0,.025,0]]),solid,np.zeros((2,3,6)),'cloth0',close=False))
    if p.get('pack'):
        c=p['pack']; k=(sh-hip)/5.; y=sh-2.2*k; S=pts[np.abs(pts[:,1]-y)<1.3]; zb=S[np.abs(S[:,0])<1][:,2].min(); s=(2.7*k,4.1*k,1.35*k); G=boxy((0,y,zb-s[2]/2+.12),s); out.append(sheet(G,cloth(c,seed=seed,k='plain'),np.zeros((*G.shape[:2],6)),'cloth0')); G=boxy((0,y-.75*k,zb-s[2]-.02),(2.1*k,1.9*k,.5*k)); out.append(sheet(G,cloth(c,seed=seed+3),np.zeros((*G.shape[:2],6)),'cloth0'))
        for sx in(.95*k,-.95*k):
            Q=pts[np.abs(pts[:,0]-sx)<.35]; Q=Q[(Q[:,1]>sh-3.6*k)][:,[2,1]]; h=ConvexHull(Q); P=Q[h.vertices]; P=P[np.argsort(np.arctan2(P[:,1]-(sh-1.5*k),P[:,0]-Q[:,0].mean()))]; a=np.arctan2(P[:,1]-(sh-1.5*k),P[:,0]-Q[:,0].mean()); P=P[(a>-1.05)&(a<2.5)]; o=P-[Q[:,0].mean(),sh-1.5*k]; P=P+o/np.linalg.norm(o,axis=1)[:,None]*.07
            if len(P)>3: L=np.stack([np.full(len(P),sx),P[:,1],P[:,0]],1); out.append(sheet(band(L,.42*k,[1,0,0]).transpose(1,0,2),cloth(c,64,64,seed=seed),np.zeros((2,len(P),6)),'cloth0',close=False))
    if p.get('cross'):
        c=p['cross']; k=(sh-hip)/5.; s=-1; a=np.array([s*1.0*k,sh+.1]); b=np.array([-s*1.45*k,hip+.35]); u=(b-a)/np.linalg.norm(b-a); nrm=np.array([u[1],-u[0]]); Q=pts[np.abs((pts[:,:2]-a)@nrm)<.3]; t=(Q[:,:2]-a)@u; Z=np.stack([t,Q[:,2]],1); Z=Z[(t>-.6)&(t<np.linalg.norm(b-a)+.1)]; h=ConvexHull(Z); P=Z[h.vertices]; m0=P.mean(0); P=P[np.argsort(np.arctan2(P[:,1]-m0[1],P[:,0]-m0[0]))]; o=P-m0; P=P+o/np.linalg.norm(o,axis=1)[:,None]*.07; L=np.c_[a+P[:,:1]*u,P[:,1]]; L=np.vstack([L,L[:1]]); out.append(sheet(band(L,.3*k,[nrm[0],nrm[1],0]).transpose(1,0,2),cloth(c,64,64,seed=seed),np.zeros((2,len(L),6)),'cloth0',close=False))
        S=pts[np.abs(pts[:,1]-hip-.1)<.5]; x=np.abs(S[:,0]).max(); G=boxy((-s*(x+.12*k),hip-.05*k,-.45*k),(.6*k,1.7*k,2.3*k)); out.append(sheet(G,cloth(c,seed=seed+5),np.zeros((*G.shape[:2],6)),'cloth0'))
    return out
def carried(p,out):
    # a bag that hangs from the lowered right or left hand and swings with the arm ; out: the posed parts
    if not p.get('bag'): return []
    k_,c,s=p['bag']; X,F,U,uv,im,w,k,hd=next(q for q in out if q[6]=='skin'); m=(w[:,4]>.97)&(w[:,5]*s>.5); H=X[m]; y=H[:,1].min(); H=H[H[:,1]<y+1.0]; c0=np.array([H[:,0].mean(),y+.35,H[:,2].mean()]); wt=lambda G:np.tile([0,0,0,1,1,s],(*G.shape[:2],1)).astype(float); r=[]
    sz={'tote':(.55,3.0,2.9),'shop':(1.0,3.1,2.4),'brief':(.7,2.6,3.6)}[k_]; drop={'tote':1.9,'shop':1.0,'brief':.45}[k_]; q=p['cm']/172; sz=[v*q for v in sz]; drop*=q; cy=c0[1]-drop-sz[1]/2; G=boxy((c0[0]+s*.12,cy,c0[2]),sz,e=.22); r.append(sheet(G,cloth(c,seed=9,k='plain'),wt(G),'cloth0')); t=cy+sz[1]/2-.1
    for d in(-1,1): P=np.array([[c0[0]+s*.12,t,c0[2]-sz[2]*.28],[c0[0],c0[1]-.05,c0[2]-.25],[c0[0],c0[1]+.03,c0[2]],[c0[0],c0[1]-.05,c0[2]+.25],[c0[0]+s*.12,t,c0[2]+sz[2]*.28]])+[d*.05,0,0]; G=band(P,.14,[1,0,0]).transpose(1,0,2); r.append(sheet(G,cloth(p.get('strap',c),32,32),wt(G),'cloth0',close=False))
    return r
def puff(q,N,k):   # a padded jacket: the top swells between its seams
    X=q[0].copy(); w=q[5]; m=np.clip(1-w[:,0]*4,0,1); F=q[1]; n=np.zeros_like(X); f=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]); 
    for j in range(3): np.add.at(n,F[:,j],f)
    n/=np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]; X+=n*(k*m*(.75+.25*np.sin(X[:,1]*7)))[:,None]; return (X,)+q[1:]
def face_paint(im,V,bf,bu,uv,JV,hc,beard=0,buzz=0):
    # beard and close-cropped hair, painted on the skin where they grow
    J=lambda k:V[JV[k]].mean(0); eye=(J('l-eye')+J('r-eye'))/2; ear=0; X=V; S=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); f=np.zeros(len(V)); H_,W_=im.shape[:2]
    fr=V[np.unique(bf)]; q=fr[np.abs(fr[:,1]-eye[1])<.4]; zf=q[:,2].max(); zb=q[:,2].min(); zm=(zf+zb)/2; q=fr[(fr[:,1]<eye[1]-.4)&(np.abs(fr[:,0])<.2)&(fr[:,2]>zf-.55)]; chin=q[:,1].min(); mo=np.array([0,chin+.37*(eye[1]-chin),zf]); eh=eye[1]-mo[1]
    if beard:
        lo=chin-.18; b=S(lo-.15,lo+.1,X[:,1])*S(zm-.05,zm+.2,X[:,2]); up=mo[1]+eh*.33+S(.35,.75,np.abs(X[:,0]))*eh*.45; b*=1-S(up-.05,up+.08,X[:,1]); lip=np.exp(-((X[:,0]/.3)**4+((X[:,1]-mo[1]+.02)/.125)**4)); b*=1-np.clip(lip*1.3,0,1); b*=(np.abs(X[:,1]-eye[1])<3); f=np.maximum(f,b*beard)
    if buzz:
        line=eye[1]+eh*.95-S(0,1,(zf-X[:,2])/(zf-zb))*eh*1.9; f=np.maximum(f,S(line-.04,line+.12,X[:,1])*buzz)
    if not f.any(): return im
    m=np.zeros((H_,W_),np.float32); 
    for t,u in zip(bf,bu):
        v=f[t].mean()
        if v>.02: cv2.fillPoly(m,[np.round(np.c_[uv[u,0]*W_,(1-uv[u,1])*H_]).astype(np.int32)],float(v))
    m=cv2.GaussianBlur(m,(0,0),W_/260); n=np.random.default_rng(3).normal(0,1,(H_,W_)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),.8)*1.2; m=np.clip(m*(1+.22*n),0,.94)[...,None]; o=im.astype(np.float32).copy(); o[...,:3]=o[...,:3]*(1-m)+hexc(hc)*(.8+.2*n[...,None]).clip(.3,1.6)*m; return o
def own_face(rng,NM,k=1.):
    # small changes to skull, nose, mouth, cheeks, chin, eyes: no two faces alike
    t={}; g=lambda s:[n for n in NM if n.split('/')[-1]==s]
    PA=[('head-scale-horiz',.35),('head-scale-vert',.3),('head-scale-depth',.25),('chin-height',.5),('chin-width',.55),('chin-prominent',.4),('chin-jaw-drop',.4),('forehead-scale-vert',.4),('forehead-temple',.4),('nose-scale-horiz',.4),('nose-scale-vert',.45),('nose-scale-depth',.4),('nose-hump',.6),('nose-point',.4),('nose-nostrils-width',.4),('mouth-scale-horiz',.45),('mouth-scale-vert',.4),('mouth-upperlip-height',.5),('mouth-lowerlip-height',.5),('mouth-trans',.3),('neck-scale-horiz',.4),('neck-scale-vert',.3)]
    UP=('more','incr','max','up','out','convex'); DN=('less','decr','min','down','in','concave')
    for b,a in PA:
        q=[n for n in NM if n.split('/')[-1].startswith(b+'-') and n.split('/')[-1][len(b)+1:] in UP+DN]
        if q: n=q[rng.integers(len(q))]; t[n]=float(rng.uniform(.15,1)*a*k)
    for b,a in(('eye-size',.45),('eye-height2',.4),('eye-corner1',.4),('eye-corner2',.4),('eye-eyefold-angle',.4),('eye-move',.25),('eye-bag',.35),('cheek-bones',.5),('cheek-volume',.55),('ear-size',.5),('ear-wing',.5)):
        q=[n for n in NM if n.split('/')[-1].startswith('l-'+b+'-')]
        if q: n=q[rng.integers(len(q))]; v=float(rng.uniform(.15,1)*a*k); t[n]=v; m=n.replace('/l-','/r-'); t[m]=v
    s=['head-oval','head-round','head-rectangular','head-square','head-triangular','head-invertedtriangular','head-diamond']; n=g(s[rng.integers(len(s))]); 
    if n: t[n[0]]=float(rng.uniform(.15,.6)*k)
    return t
