# modelled windows, bays and escapes moved onto the ones seen in the front's photo surface (a small shift and stretch along the wall, a small shift up or down)
import cv2,json,math,os,numpy as np
def rects(f,lo=5.6):
    R=[]
    for w in f.get('W',[]) : R.append([w[0]/100,w[1]/100,w[2]/100,w[3]/100,1])
    fl=f.get('fl',[])
    for c in f.get('co',[]):
        o=c[3] if len(c)>3 else {}
        if c[2]=='b': R.append([c[0],c[1],o.get('z0',fl[0][0] if fl else 6),o.get('z1',fl[-1][1] if fl else 9),1.5])
        else:
            for i in o.get('fl',range(len(fl))):
                if i<len(fl): R.append([c[0],c[1],fl[i][0],fl[i][1],1])
    return [r for r in R if r[3]>lo+.4]
def fit(p,I,f):
    if 'b' not in I: return None
    R=rects(f)
    if len(R)<3: return None
    im=cv2.imread(p+'_b.webp')
    if im is None: return None
    z0,z1=I['b'][:2]; q=im.shape[0]/(z1-z0); L=math.dist(f['a'],f['e']); H,W=im.shape[:2]; qu=W/L
    y=cv2.GaussianBlur(np.log(cv2.cvtColor(im,6).astype(np.float32)+12),(0,0),1.6); gx=np.abs(cv2.Sobel(y,5,1,0,ksize=3)); gy=np.abs(cv2.Sobel(y,5,0,1,ksize=3))
    gx=np.minimum(gx/(gx.mean()+1e-6),4); gy=np.minimum(gy/(gy.mean()+1e-6),4); cx=np.vstack([np.zeros((1,W)),np.cumsum(gx,0)]); cy=np.hstack([np.zeros((H,1)),np.cumsum(gy,1)])   # sums along lines
    r=np.array(R); r=r[(r[:,0]>.2)&(r[:,1]<L-.2)] if ((r[:,0]>.2)&(r[:,1]<L-.2)).sum()>2 else r; w=r[:,4]
    def sc(a,b,dz):   # a, b: shift at the two ends
        m=lambda u:np.clip(np.round((u+a+(b-a)*u/L)*qu).astype(int),0,W-1); x0,x1=m(r[:,0]),m(r[:,1]); t=np.clip(np.round((z1-r[:,3]-dz)*q).astype(int),0,H-2); d=np.clip(np.round((z1-np.maximum(r[:,2],z0+.1)-dz)*q).astype(int),1,H-1); d=np.maximum(d,t+1); x2=np.maximum(x1,x0+1)
        s=((cx[d,x0]-cx[t,x0])+(cx[d,x1]-cx[t,x1]))/(2*(d-t)); v=((cy[t,x2]-cy[t,x0])+(cy[d,x2]-cy[d,x0]))/(2*(x2-x0)); return float(((s+.6*v)*w).sum()/w.sum())
    base=sc(0,0,0); best=(base,0,0,0)
    if len(r)<6 or base>2: return round(base,2),round(base,2),0,0,0,len(r)
    pen=lambda a,b,dz:.05*abs(a)+.05*abs(b)+.08*abs(dz)
    for dz in np.arange(-.6,.61,.2):
        for a in np.arange(-1.4,1.41,.2):
            for b in np.arange(-1.4,1.41,.2):
                if abs(a-b)>1.3: continue
                s=sc(a,b,dz)-pen(a,b,dz)
                if s>best[0]: best=(s,a,b,dz)
    c=best
    for dz in (-.1,0,.1):
        for a in(-.1,0,.1):
            for b in(-.1,0,.1):
                v=(c[1]+a,c[2]+b,c[3]+dz); s=sc(*v)-pen(*v)
                if s>best[0]: best=(s,*v)
    return (round(base,2),)+tuple(round(float(v),2) for v in best)+(len(r),)
def go(a): 
    f,p,I=a
    try: return f['k'],fit(p,I,f)
    except Exception as e: return f['k'],repr(e)
def move(f,a,b,dz):   # everything above the street level, and the ground floor of a front made by hand
    L=math.dist(f['a'],f['e']); m=lambda u:round(u+a+(b-a)*u/L,3); f['W']=[[round(100*m(w[0]/100)),round(100*m(w[1]/100)),round(w[2]+100*dz),round(w[3]+100*dz),*w[4:]] if w[3]>560 else w for w in f.get('W',[])]
    if 'fl' in f: f['fl']=[[round(x+dz,3),round(y+dz,3)] for x,y in f['fl']]
    for c in f.get('co',[]):
        c[0],c[1]=m(c[0]),m(c[1]); o=c[3] if len(c)>3 else {}
        for q in('z0','z1'):
            if q in o: o[q]=round(o[q]+dz,3)
        if 'F' in o: o['F']=[[x+dz,y+dz] for x,y in o['F']]
    for x in f['x']:
        if x[0]=='fe': x[1],x[2],x[3]=m(x[1]),m(x[2]),[round(z+dz,3) for z in x[3]]
def moveall(f,a,b,dz):   # a front made by hand: every ornament, sign and shop too
    move(f,a,b,dz); L=math.dist(f['a'],f['e']); m=lambda u:round(u+a+(b-a)*u/L,3); d=lambda z,z1=None:round(z+(dz if z>1.7 else 0),3)
    for g in f.get('g',[]):
        g[1],g[2]=m(g[1]),m(g[2]); o=g[5] if len(g)>5 else {}
        if g[0]!='n': g[4]=d(g[4])
        if 'd' in o and isinstance(o['d'],list): o['d'][0],o['d'][1]=m(o['d'][0]),m(o['d'][1])
        for q in o.get('p',[]) if isinstance(o.get('p'),list) else []: q[0],q[1]=m(q[0]),m(q[1])
    for x in f['x']:
        k=x[0]
        if k in('box','sign','gate'): x[1],x[2]=m(x[1]),m(x[2]); t=dz-.12 if k=='sign' else dz; x[3],x[4]=[round(z+(t if z>1.7 else 0),3) for z in x[3:5]]
        elif k=='run': x[1]=d(x[1])
        elif k in('disc','arc'): x[1],x[2]=m(x[1]),d(x[2])
        elif k=='poly': x[1]=[[m(u),d(z)] for u,z in x[1]]
        elif k=='out': x[2]=m(x[2])
if __name__=='__main__':
    import sys,gzip,base64,random; from concurrent.futures import ProcessPoolExecutor
    F=json.loads(gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z']))); S='/home/user/sf/raw/skin/'; J=[(f,S+f['k'],json.load(open(S+f['k']+'.json'))) for f in F if not f.get('est') and os.path.exists(S+f['k']+'.json')]; J=[j for j in J if j[2]]; N=len(J); 
    if len(sys.argv)>1: random.seed(4); J=random.sample(J,int(sys.argv[1]))
    with ProcessPoolExecutor(4) as T: r=dict(T.map(go,J,chunksize=10))
    print(N,[x for x in r.values() if isinstance(x,str)][:3]); o={k:v for k,v in r.items() if isinstance(v,tuple) and v[1]>v[0]+.55 and v[1]>1.45*v[0] and v[5]>=6}; json.dump(o,open('/home/user/sf/raw/fits.json','w')); print(len(o),sorted(o.items(),key=lambda x:-x[1][1]/x[1][0])[:14])
