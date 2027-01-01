# street levels at 80 px a metre, for tracing signs -> raw/hi/<k>.webp (z -0.6 .. min(6.35, top+.1)), hidden spots from the filled skin.  fr_hi.py all k/n | <front> ...
import sys; sys.path.insert(0,'/home/user/sf/tools'); import fr_skin as K; from fr_skin import *; import time
K.ZS=6.2; K.PA=80; OH=R+'hi/'; os.makedirs(OH,exist_ok=True)
def bake(f):
    q=dict(f); q['top']=min(f['top'],6.25); c=K.compose(q,key(f))
    if c is None or c[1][0] is None: return 'none'
    s,res=c; res=[res[0]]; r=res[0]; im,ok,(lo,hi),D,U,Z=r
    v=im[ok][::37]@np.float32(LW) if ok.any() else np.zeros(1); h=float(np.percentile(v,96)); ex=min(1.9,.5/h) if h<.5 else max(.6,.85/h) if h>.85 else 1.
    a=srgb(soft(im*ex)).astype(np.uint8); H,W=ok.shape; J=json.load(open(OUT+f"{f['k']}.json")) if os.path.exists(OUT+f"{f['k']}.json") else {}
    base=np.zeros_like(a)
    for n in 'ba':
        if n not in J: continue
        b=cv2.imread(OUT+f"{f['k']}_{n}.webp")[::-1,:,::-1]; z0,z1=J[n][:2]; i0,i1=int(round((z0-lo)*80)),int(round((z1-lo)*80)); b=cv2.resize(b,(W,i1-i0),interpolation=cv2.INTER_CUBIC); j0,j1=max(0,i0),min(H,i1)
        if j1>j0: base[j0:j1]=b[j0-i0:j1-i0]
    m=cv2.erode(ok.astype(np.uint8),np.ones((3,3),np.uint8))[...,None]>0; o=np.where(m,a,base); cv2.imwrite(OH+f"{f['k']}.webp",o[::-1,:,::-1],[cv2.IMWRITE_WEBP_QUALITY,92]); json.dump([round(lo,3),round(hi,3),round(float(ok.mean()),2)],open(OH+f"{f['k']}.json",'w')); return 'ok'
if __name__=='__main__':
    FR=[f for f in fronts() if not f.get('est') and f['k'][-1].isdigit()]
    if sys.argv[1]=='all':
        k,n=map(int,sys.argv[2].split('/')); cx,cy=-915,170; J=[f for f in sorted(FR,key=lambda f:math.hypot(f['a'][0]-cx,f['a'][1]-cy)) if any(g[0] in 's' for g in f['g']) or any(x[0] in('aw','sign') for x in f['x'])]; W=float(os.environ.get('MAXL','999')); J=[f for f in J if math.dist(f['a'],f['e'])<=W][k::n]
    else: J=[f for f in FR if f['k'] in sys.argv[1:]]
    t=time.time(); c={}
    for m,f in enumerate(J):
        if sys.argv[1]=='all' and os.path.exists(OH+f"{f['k']}.done"): continue
        try: r=bake(f)
        except Exception as e: r='err'; print(f['k'],repr(e)[:160],flush=True)
        open(OH+f"{f['k']}.done",'w').write(r); c[r]=c.get(r,0)+1
        if int(open('/proc/self/statm').read().split()[1])*4096>1.3e9: os.execv(sys.executable,[sys.executable]+sys.argv)   # memory grows with every wide front: begin afresh
        if m%50==0: print(m,len(J),c,round(time.time()-t),flush=True)
    print('end',c,round(time.time()-t))
