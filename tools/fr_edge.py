# Street corners: where the photo runs past the wall, continue the wall's own texture to the corner.
# usage: fr_edge.py [apply]   needs raw/skin; run after fr_skin.py, before fr_atlas.py. Writes raw/edges.json
import json,gzip,base64,math,os,sys
import numpy as np
from PIL import Image,ImageDraw
from collections import defaultdict
S='/home/user/sf/raw/skin/'
F=json.loads(gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z'])))
HAND={'2136','2136L','2136R','2487','2469'}
def box(im,w):                       # running mean over w columns
    c=np.cumsum(np.pad(im,((0,0),(1,0),(0,0))),1); return (c[:,w:]-c[:,:-w])/w
def edge(im,m,lo=.12,hi=1.7,c0=None):    # im: wall end at column 0; gives (cut in m, share of rows with a border there, foreign share)
    H,W=im.shape[:2]
    if W<m*3.2: hi=min(hi,W/m*.3)
    w=max(2,int(.12*m)); B=box(im,w); n=B.shape[1]
    r=im[int(H*.1):]; B=B[int(H*.1):]
    D=np.abs(B[:,w+1:]-B[:,:-w-1]).max(-1)          # column i: border between i+w and i+w+1
    t=max(1,int(.1*m)); a,b=int(lo*m),int(hi*m)
    if c0 is not None: a,b=max(a,int((c0-.5)*m)),min(b,int((c0+.5)*m))
    best=None
    for c in range(a,max(b,a+1)):
        i=c-w
        if i<0 or i>=D.shape[1]: continue
        f=(D[:,max(0,i-t):i+t+1].max(1)>26).mean()
        u=np.median(r[:,:c],1); v=r[:,c+1:c+1+int(.7*m)]
        g=(np.minimum(np.abs(u[:,None]-v).max(-1).min(1),99)>20).mean()     # rows whose outer colour does not occur just inside
        s=f*.5+g*.5
        if best is None or s>best[0]+.015: best=(s,c/m,f,g)
    return best
def ends():
    E=defaultdict(list)
    for f in F:
        if f.get('sk') and f['sk'][1] and f['k'] not in HAND:
            dx,dy=f['e'][0]-f['a'][0],f['e'][1]-f['a'][1]; L=math.hypot(dx,dy)
            if L<3: continue
            for s,p in((0,f['a']),(1,f['e'])): E[f['b']].append((f['k'],s,p,(dx/L,dy/L),L))
    seen=set()
    for b,l in E.items():
        for a in l:
            for c in l:
                if a[0]!=c[0] and (a[0],a[1]) not in seen and math.dist(a[2],c[2])<=1.6 and abs(a[3][0]*c[3][0]+a[3][1]*c[3][1])<=.5:
                    seen.add((a[0],a[1])); yield a[0],a[1],a[4]
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
def mend(im,s,c):
    o=im[:,::-1].copy() if s else im.copy(); c=min(c+1,o.shape[1]//2); o[:,:c]=o[:,c:2*c][:,::-1]
    return o[:,::-1] if s else o
if __name__=='__main__':
    R=[]
    for k,s,L in ends():
        if not os.path.exists(S+k+'_b.webp'): continue
        im=load(S+k+'_b.webp')
        if im.shape[0]/(im.shape[1]/L)<1.5: continue
        e=edge(im[:,::-1] if s else im,im.shape[1]/L)
        if e: R.append([round(float(e[0]),3),k,s,L,round(e[1],2),round(float(e[2]),2),round(float(e[3]),2)])
    R.sort(reverse=True); json.dump(R,open('/home/user/sf/raw/edges.json','w'))
    print(len(R),[sum(1 for r in R if r[0]>t) for t in(.9,.8,.7,.6,.5)])
    if 'apply' in sys.argv:
        na=nb=0; done=json.load(open('/home/user/sf/raw/edges_done.json')) if os.path.exists('/home/user/sf/raw/edges_done.json') else []
        def save(im,p): Image.fromarray(im.clip(0,255).astype('uint8')).save(p,'WEBP',quality=88,method=4)
        for sc,k,s,L,cut,f,g in R:
            if sc<.8 or g<.7 or [k,s] in done: continue
            p=S+k+'_b.webp'; im=load(p); m=im.shape[1]/L; save(mend(im,s,int((cut+.17)*m)),p); nb+=1; done.append([k,s])
            p=S+k+'_a.webp'
            if not os.path.exists(p): continue
            im=load(p); m=im.shape[1]/L; e=edge(im[:,::-1] if s else im,m,c0=cut)
            if e and e[0]>.66 and e[3]>.6: save(mend(im,s,int((e[1]+.12)*m)),p); na+=1
        json.dump(done,open('/home/user/sf/raw/edges_done.json','w')); print('mended',nb,'street level',na)
