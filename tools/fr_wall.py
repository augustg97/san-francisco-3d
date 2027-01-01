# two more things read from the photos: the paint of bays apart from the wall behind them, and where the wall is brick -> raw/wall/<k>.json {bay:[[number,colour,dE]..], wall:colour, br:[[u,z,chance]..]}
# fr_wall.py all k/n | fr_wall.py <front> ...
import os; [os.environ.setdefault(k,"1") for k in("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")]
import sys,json,math,cv2,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import fr_paint as FP; cv2.setNumThreads(1)
R='/home/user/sf/raw/'; H=R+'hi/'; OUT=R+'wall/'; os.makedirs(OUT,exist_ok=True)
hx=lambda c:'#%02x%02x%02x'%tuple(int(v) for v in c)
def lab(c): return cv2.cvtColor(np.float32([[c]])/255,cv2.COLOR_RGB2LAB)[0,0]
def mode(px,L):
    """the most common paint among the pixels: the middle of the fullest cell in lightness and hue, among the lighter ones"""
    lo,hi=np.percentile(L[:,0],[12,92]); q=(L[:,0]>=lo)&(L[:,0]<=hi); px,L=px[q],L[q]; k=np.round(L/[9,7,7]).astype(int); _,i,n=np.unique(k,axis=0,return_inverse=True,return_counts=True); c=np.median(L[i.ravel()==n.argmax()],0); m=np.abs((L-c)*[.7,1,1]).max(1)<8; return np.median(px[m],0),m.mean()
def bays(f):
    k=f['k']; B=[(i,c) for i,c in enumerate(f['co']) if c[2]=='b' and c[3].get('F')]
    if not B or not os.path.exists(FP.S+k+'_b.webp'): return {}
    J=json.load(open(FP.S+k+'.json')); L=math.dist(f['a'],f['e']); px={}; gz=f.get('gz') or 4.6
    for q in 'ba':
        p=f'{FP.S}{k}_{q}.webp'
        if q not in J or not os.path.exists(p): continue
        im=cv2.imread(p,cv2.IMREAD_UNCHANGED)[::-1]; al=im[...,3]>190 if im.shape[2]==4 else np.ones(im.shape[:2],bool); im=im[...,2::-1]; h,w=im.shape[:2]; z0,z1=J[q][:2]; U=(np.arange(w)+.5)/w*L; Z=z0+(np.arange(h)+.5)*(z1-z0)/h; M=(FP.mask(f,U,Z)>.6)&al&(Z[:,None]>gz+.3)&(Z[:,None]<f['top']-1.3); A=np.full(w,-1)
        for i,c in B: A[(U>c[0]-.12)&(U<c[1]+.12)]=-2; A[(U>c[0]+.25)&(U<c[1]-.25)]=i
        z_=np.zeros((h,w),bool)
        for i,c in B: z_|=(Z[:,None]>c[3]['z0']+.2)&(Z[:,None]<c[3]['z1']-.2)&(A[None]==i)
        N=np.where(z_,A[None],np.where(A[None]==-1,-1,-9)); l=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_RGB2LAB)
        for i in [-1]+[b[0] for b in B]:
            m=M&(N==i)
            if m.sum()>25: px.setdefault(i,[]).append((im[m],l[m]))
    C={i:mode(np.concatenate([a for a,_ in v]).astype(float),np.concatenate([b for _,b in v]))[0] for i,v in px.items()}
    if -1 not in C or len(C)<2: return {}
    w=lab(C[-1]); return dict(wall=hx(C[-1]),bay=[[i,hx(C[i]),round(float(np.linalg.norm((lab(C[i])-w)*[.7,1,1])),1)] for i,_ in B if i in C])
NW=None
def net():
    global NW
    if NW is None:
        import torch; torch.set_num_threads(1); from ultralytics import YOLO
        m=YOLO(R+'best.pt' if os.path.exists(R+'best.pt') else next(os.path.join(d,'best.pt') for d,_,F in os.walk(R) if 'best.pt' in F)).model.eval().float().model; n=np.load(R+'brickm/norm.npz'); l=np.load(R+'brickm/lr.npz'); NW=(torch,m,n['mu'],n['sd'],l['w'],float(l['b']))
    return NW
fr=np.fft.rfftfreq(64,1/80); w_=np.hanning(64)[None,None,:].astype(np.float32)
def brick(f):
    k=f['k']; im=cv2.imread(H+k+'.webp') if os.path.exists(H+k+'.webp') else None
    if im is None: return []
    T_,m,mu,sd,wt,b=net(); lo,hi,_=json.load(open(H+k+'.json')); h,w=im.shape[:2]; L=math.dist(f['a'],f['e']); M=FP.mask(f,(np.arange(w)+.5)*L/w,lo+(np.arange(h)+.5)/80)[::-1]; g=np.log(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)+12); g=g-cv2.GaussianBlur(g,(1,21),5); mi=cv2.erode(M,np.ones((64,64),np.uint8),anchor=(0,0)); P=[(y,x) for y in range(0,h-64,32) for x in range(0,w-64,32) if mi[y,x]>.9 and hi-(y+32)/80>.9]
    if not P: return []
    if len(P)>140: P=[P[i] for i in np.random.RandomState(1).permutation(len(P))[:140]]
    X=np.stack([im[y:y+64,x:x+64] for y,x in P]); T=np.stack([g[y:y+64,x:x+64] for y,x in P]).reshape(len(P),64,8,8).mean(3).transpose(0,2,1)*w_; Q=(np.abs(np.fft.rfft(T,axis=2))**2).sum(1); bg=np.median(Q[:,(fr>=8)&(fr<=30)],1)+1e-6; S=np.c_[Q[:,(fr>=12.4)&(fr<=16.4)].max(1)/bg,Q[:,(fr>=6.2)&(fr<=11.3)].max(1)/bg,T.std((1,2))]
    with T_.no_grad():
        t=T_.from_numpy(X[...,::-1].copy()).permute(0,3,1,2).float()/255; e=[]
        for j in range(3): t=m[j](t); e+=[t.mean((2,3)),t.std((2,3))]
        E=T_.cat(e,1).numpy()
    G=((np.c_[E,np.log(S+1e-3)]-mu)/sd).clip(-5,5); p=1/(1+np.exp(-(G@wt+b))); return [[round((x+32)/w*L,2),round(hi-(y+32)/80,2),round(float(q),2)] for (y,x),q in zip(P,p)]
def job(f): j=bays(f); j['br']=brick(f); return j
if __name__=='__main__':
    F={f['k']:f for f in FP.fronts()}
    if sys.argv[1]=='all':
        a,n=map(int,sys.argv[2].split('/')); c=0
        for i,k in enumerate(sorted(F)):
            if i%n!=a or os.path.exists(OUT+k+'.json') or F[k].get('est'): continue
            try: j=job(F[k])
            except Exception as e: j={'br':[]}; print(k,repr(e)[:160],flush=True)
            json.dump(j,open(OUT+k+'.json','w')); c+=1
            if c%200==0: print(c,flush=True)
        print('end',c)
    else:
        for k in sys.argv[1:]: j=job(F[k]); b=j.pop('br'); print(k,j,len(b),'tiles; brick above the shops',round(np.mean([t[2]>.6 for t in b if t[1]>(F[k].get('gz') or 4.6)] or [0]),2),'below',round(np.mean([t[2]>.6 for t in b if t[1]<=(F[k].get('gz') or 4.6)] or [0]),2))
