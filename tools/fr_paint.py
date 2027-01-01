# the paint of each wall, read from its photo surface: colour, bands, stains, without windows, signs, awnings and most of the shadows as straight-edged fields -> raw/paint/<k>.json {p:[[u0,u1,z0,z1,colour]..]}
# fr_paint.py all k/n | fr_paint.py <front> ...
import os; [os.environ.setdefault(k,"1") for k in("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")]
import sys,json,math,cv2,numpy as np,gzip,base64; cv2.setNumThreads(1)
R='/home/user/sf/raw/'; S=R+'skin/'; OUT=R+'paint/'; os.makedirs(OUT,exist_ok=True); PP=10; LW=np.float32([.2126,.7152,.0722])
lin=lambda c:np.where(c/255.<.04045,c/255./12.92,((c/255.+.055)/1.055)**2.4).astype(np.float32); srgb=lambda l:(np.where(l<.0031308,l*12.92,1.055*np.maximum(l,1e-6)**(1/2.4)-.055)*255).clip(0,255).astype(np.uint8)
hx=lambda c:lin(np.array([int(c[k:k+2],16) for k in(1,3,5)],float))
def fronts():
    j=json.load(open('/home/user/sf/site/data/fronts.json')); return json.loads(gzip.decompress(base64.b64decode(j['z'])))
def mask(f,U,Z):
    # weight of each spot as bare wall
    M=np.ones((len(Z),len(U)),np.float32)
    def r(u0,u1,z0,z1,v=0.,g=.1): 
        a,b=np.searchsorted(Z,(z0-g,z1+g)); c,d=np.searchsorted(U,(u0-g,u1+g)); M[a:b,c:d]=np.minimum(M[a:b,c:d],v)
    st=f.get('w',{}).get('st',1); tg=.2 if st in(3,4) else .12
    for a,b,c,d,*_ in f.get('W',[]): r(a/100,b/100,c/100-.08,d/100+(.2 if st in(2,5) else 0),g=tg)
    for u0,u1,k,o in f['co']:
        if k=='b':
            for a,b in o.get('F',[]): r(u0,u1,a,b,g=.16)
            for q in(o.get('z0'),o.get('z1')):
                if q is not None: r(u0,u1,q-.25,q+.25,g=.1)
        else:
            for i in(o.get('fl') or range(len(f.get('fl',[])))): a,b=f['fl'][i]; r(u0,u1,a,b,g=tg)
    for k,u0,u1,z0,z1,*o in f['g']: r(u0,u1,-1.2,z1,g=.12 if k!='n' else .3)
    for x in f['x']:
        if x[0]=='aw': r(x[1],x[2],x[3]-.9,x[4],g=.25)
        elif x[0]=='sign': r(x[1],x[2],x[3],x[4],g=.2)
        elif x[0]=='crown': r(x[1],x[2],x[3]-1.3*x[5],x[3]+1,g=0)
        elif x[0]=='run': r(x[2],x[3],x[1]+x[4][0][1],x[1]+x[4][-1][1],g=.05)
        elif x[0]=='fe': r(x[1],x[2],x[3][0]-.3,x[3][-1]+1.1,.12,.05)
        elif x[0]=='blade': r(x[1]-.3,x[1]+.3,x[2],x[3],g=.1)
    M[Z<.12]=0; return M
def tree(Y,W,U,Z,L):
    # straight-edged fields of paint: cut the wall where it tells two paints apart best
    F=np.dstack([Y[...,0]*.45,Y[...,1:]*2.2]).astype(np.float64); h,w=W.shape; I=lambda a:np.pad(a.cumsum(0).cumsum(1),((1,0),(1,0))); w0=I(W); s0=[I(W*F[...,c]) for c in range(3)]; 
    def S(a,b,c,d): return w0[b,d]-w0[a,d]-w0[b,c]+w0[a,c],np.array([q[b,d]-q[a,d]-q[b,c]+q[a,c] for q in s0])
    leaves=[(0,h,0,w)]; mn=max(4,int(.45*PP))
    while len(leaves)<14:
        best=None
        for n,(a,b,c,d) in enumerate(leaves):
            wt,st=S(a,b,c,d)
            if wt<30: continue
            for ax,lo,hi in((0,a,b),(1,c,d)):
                for q in range(lo+mn,hi-mn+1):
                    p1=(a,q,c,d) if ax==0 else (a,b,c,q); p2=(q,b,c,d) if ax==0 else (a,b,q,d); w1,s1=S(*p1); w2,s2=wt-w1,st-s1
                    if min(w1,w2)<14: continue
                    m1,m2=s1/w1,s2/w2; g=((m1-m2)**2).sum()*w1*w2/wt; ch=np.abs(m1[1:]-m2[1:]).max()/2.2; lu=abs(m1[0]-m2[0])/.45
                    if ch<.08 and lu<.6: continue
                    if best is None or g>best[0]: best=(g,n,p1,p2)
        if best is None or best[0]<5.: break
        leaves[best[1]:best[1]+1]=[best[2],best[3]]
    return leaves
def bake(f):
    k=f['k']; p=S+k
    if not os.path.exists(p+'.json'): return 'none'
    J=json.load(open(p+'.json'))
    if not J: return 'none'
    L=math.dist(f['a'],f['e']); top=min(f['top'],42.)+.2; lo,hi=-.6,top; w,h=max(6,round(L*PP)),max(6,round((hi-lo)*PP)); U=(np.arange(w)+.5)*L/w; Z=lo+(np.arange(h)+.5)*(hi-lo)/h
    A=np.zeros((h,w,3),np.float32); C=np.zeros((h,w),np.float32)
    for q in 'ba':
        if q not in J or not os.path.exists(f'{p}_{q}.webp'): continue
        im=cv2.imread(f'{p}_{q}.webp',cv2.IMREAD_UNCHANGED)[::-1]; al=im[...,3]/255. if im.shape[2]==4 else np.ones(im.shape[:2]); im=lin(im[...,2::-1].astype(np.float32)); H,W=im.shape[:2]; z0,z1=J[q][:2]; pu=np.arange(W)/W*L+.5*L/W; pz=z0+(np.arange(H)+.5)*(z1-z0)/H
        m=mask(f,pu,pz)*np.where(al>.75,1.,.12).astype(np.float32); y=np.log(np.maximum(im,.003)); g=max(3,int(H/(z1-z0)*.22)|1); b=np.dstack([cv2.medianBlur(((y[...,c]+6)*36).clip(0,255).astype(np.uint8),min(g,31)) for c in range(3)]).astype(np.float32)/36-6
        i0,i1=np.searchsorted(Z,(z0,z1)); n=i1-i0
        if n<2: continue
        a=cv2.resize(b*m[...,None],(w,n),interpolation=cv2.INTER_AREA).reshape(n,w,3); c=cv2.resize(m,(w,n),interpolation=cv2.INTER_AREA).reshape(n,w); A[i0:i1]=a/np.maximum(c,1e-3)[...,None]; C[i0:i1]=c
    C[C<.3]=0
    if (C>0).mean()<.05: return 'covered'
    lum=np.log(np.maximum(np.exp(A)@LW,1e-4)); ch=A-lum[...,None]; Y=np.dstack([lum,ch[...,0],ch[...,2]]); ok=C>0; g0=float(np.median(lum[ok])); Y[~ok]=np.median(Y[ok],0); Y[...,0]=np.clip(Y[...,0],g0-1.6,g0+1.2)
    LV=tree(Y,C,U,Z,L); out=[]
    for a,b,c,d in LV:
        q=C[a:b,c:d]>.3
        if q.sum()<14: v=None
        else:
            v=np.median(A[a:b,c:d][q],0); l=math.log(max(1e-4,float(np.exp(v)@LW))); v=v-l+(g0+(l-g0)*.88); r=np.abs(ch[a:b,c:d][q]-np.median(ch[a:b,c:d][q],0)).max(-1); mu=float(np.percentile(r,80)); v=(('#%02x%02x%02x'%tuple(int(t) for t in srgb(np.exp(v)))),mu)
        out.append([a,b,c,d,v,float(q.sum())])
    for o in out:   # a field that shows no bare wall takes the paint beside it
        if o[4] is None: n=min((q for q in out if q[4]),key=lambda q:max(0,q[2]-o[3],o[2]-q[3])+2*max(0,q[0]-o[1],o[0]-q[1]),default=None); o[4]=(n[4][0],0) if n else None
    out=[o for o in out if o[4]]
    # the same paint in more or less light becomes one again
    hv=lambda c:(lambda q:(math.log(max(1e-4,float(q@LW))),np.log(np.maximum(q,3e-3))-math.log(max(1e-4,float(q@LW)))))(hx(c)); out.sort(key=lambda o:-o[5]); K=[]
    for o in out:
        l,c=hv(o[4][0]); up=lo+(o[0]+o[1])/2*(hi-lo)/h>(f.get('gz') or 4.6); m=next((q for q in K if q[2]==up and np.abs(q[1]-c).max()<(.2 if up else .12) and abs(q[0]-l)<(.75 if up else .42)),None)
        if m is None: K.append([l,c,up,o[4][0]])
        else: o[4]=(m[3],o[4][1])
    if not out: return 'covered'
    zz=lambda i:round(lo+i*(hi-lo)/h,2) if 0<i<h else (-9 if i<=0 else 99); uu=lambda i:round(i*L/w,2) if 0<i<w else (-9 if i<=0 else 999)
    json.dump(dict(p=[[uu(c),uu(d),zz(a),zz(b),v[0]] for a,b,c,d,v,n in out],mur=[round(o[4][1],2) for o in out]),open(OUT+k+'.json','w')); return 'ok'
if __name__=='__main__':
    FR=fronts()
    if sys.argv[1]=='all': a,b=map(int,sys.argv[2].split('/')); FR=FR[a::b]
    else: FR=[f for f in FR if f['k'] in sys.argv[1:]]
    c={}
    for f in FR:
        try: r=bake(f)
        except Exception as e: r='err'; print(f['k'],repr(e)[:200])
        c[r]=c.get(r,0)+1
    print(c)
