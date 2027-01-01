# Mapillary's own outlines of cars, trees, sky... in a photo: det(id) -> [(class, [ring (n,2) in 0..1, ...])]; cached in raw/det/<id>.json
import json,urllib.request,base64,os,time,numpy as np
R='/home/user/sf/raw/'; os.makedirs(R+'det',exist_ok=True)
def _vi(b,i):
    v=s=0
    while 1:
        c=b[i]; i+=1; v|=(c&127)<<s; s+=7
        if c<128: return v,i
def _msg(b):
    i=0
    while i<len(b):
        k,i=_vi(b,i); f,w=k>>3,k&7
        if w==0: v,i=_vi(b,i)
        elif w==2: n,i=_vi(b,i); v=b[i:i+n]; i+=n
        elif w==5: v=b[i:i+4]; i+=4
        else: v=b[i:i+8]; i+=8
        yield f,v
def rings(g):
    out=[]
    for f,l in _msg(base64.b64decode(g)):
        if f!=3: continue
        ext=4096; F=[]
        for f2,v in _msg(l):
            if f2==5: ext=v
            if f2==2: F.append(v)
        for q in F:
            for f3,v in _msg(q):
                if f3!=4: continue
                G=[];i=0
                while i<len(v): a,i=_vi(v,i); G.append(a)
                x=y=0;i=0;r=[]
                while i<len(G):
                    c,n=G[i]&7,G[i]>>3; i+=1
                    if c==7:
                        if len(r)>2: out.append(np.array(r,np.float32)/ext)
                        r=[]; continue
                    if c==1 and len(r)>2: out.append(np.array(r,np.float32)/ext)
                    if c==1: r=[]
                    for _ in range(n): a,b=G[i],G[i+1]; i+=2; x+=(a>>1)^-(a&1); y+=(b>>1)^-(b&1); r.append((x,y))
    return out
def raw(i):
    f=R+f'det/{i}.json'
    if os.path.exists(f): return json.load(open(f))
    for t in range(5):
        try: d=json.load(urllib.request.urlopen(f'https://graph.mapillary.com/{i}/detections?fields=value,geometry',timeout=60))['data']; break
        except Exception as e: time.sleep(1+t); d=None
    if d is None: return None
    d=[(q['value'],q['geometry']) for q in d]; json.dump(d,open(f,'w')); return d
CL={'nature--sky':1,'nature--vegetation':2,'construction--structure--building':3,'object--vehicle':4,'human':5,'object--support':6,'object--street-light':6,'object--traffic-light':6,'object--traffic-sign':6,'object--wire-group':7,'object--banner':0,'object--sign':3,'construction--flat':8,'construction--barrier':9,'object':10}
def cls(v):
    for k in sorted(CL,key=len,reverse=True):
        if v.startswith(k): return CL[k]
    return 0
def mask(i,W=2048):
    import cv2
    d=raw(i)
    if d is None: return None
    m=np.zeros((W//2,W),np.uint8); L=[(cls(v),rings(g)) for v,g in d]
    for o in(8,3,1,9,2,4,10,5,6,7):
        for c,rr in L:
            if c==o and rr: cv2.fillPoly(m,[np.int32(np.round(r*[W,W//2])) for r in rr],c)
    return m
