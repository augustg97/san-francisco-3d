# after rf_pack.py: a box that reaches over the building's outline is cut back to it (raw/rf_out.json holds the outlines as the page has them)
import json,gzip,base64,math,collections,numpy as np,shapely,shapely.geometry as G
P='/home/user/sf/site/data/roofs.json'; J=json.load(open(P)); n=J['n']; raw=np.frombuffer(gzip.decompress(base64.b64decode(J['z'])),np.uint8); a=(raw[:n].astype(np.uint16)|raw[n:].astype(np.uint16)<<8).astype(np.int16).astype(np.int64)
OUT={int(k):v for k,v in json.load(open('/home/user/sf/raw/rf_out.json')).items()}; o=[]; i=0; C=collections.Counter(); CL='ufvsphdctgkqxrm'
def box(x,y,l,w,t): c,s=math.cos(t),math.sin(t); return [(x+c*l/2*e-s*w/2*f,y+s*l/2*e+c*w/2*f) for e,f in((1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1),(0,1))]
def over(R,b): return [0 if R.covers(p) else R.distance(p) for p in map(G.Point,b)]
while i<n:
    j=i+4; X,Y=a[i+2]/10,a[i+3]/10; bi=int(a[i]); k=a[j]; j+=1
    for _ in range(k): j+=2; q=a[j]; j+=1+3*q
    k=a[j]; j+=1+2*k; o+=a[i:j].tolist(); k=int(a[j]); j+=1; N=[]; R=None
    if bi in OUT and len(OUT[bi])>2: R=G.Polygon(OUT[bi]).buffer(0)
    for _ in range(k):
        v=a[j:j+11].tolist(); j+=11; x,y,l,w,t=X+v[1]/100,Y+v[2]/100,v[3]/100,v[4]/100,v[5]/1e4
        if R is not None and CL[v[0]] not in 'rm':
            d=over(R,box(x,y,l,w,t)); m=max(d)
            if .45<m<6 and R.distance(G.Point(x,y))<1:
                l0,w0=l,w; c,s=math.cos(t),math.sin(t)
                while max(d)>.12 and min(l,w)>.4:
                    best=None
                    for L,W,sx,sy in((l-.2,w,-.1,0),(l-.2,w,.1,0),(l,w-.2,0,-.1),(l,w-.2,0,.1)):
                        x1,y1=x+c*sx-s*sy,y+s*sx+c*sy; D=over(R,box(x1,y1,L,W,t)); z=sum(D)+.02*(L<l)*w+.02*(W<w)*l
                        if best is None or z<best[0]: best=(z,x1,y1,L,W,D)
                    _,x,y,l,w,d=best
                if l*w<.3*l0*w0 or min(l,w)<.35: C['dropped '+CL[v[0]]]+=1; continue
                v[1:5]=[round((x-X)*100),round((y-Y)*100),round(l*100),round(w*100)]; C['cut '+CL[v[0]]]+=1
        N.append(v)
    o.append(len(N)); [o.extend(v) for v in N]; i=j
b=np.array(o,np.int64).astype(np.int16).astype(np.uint16); z=gzip.compress(np.concatenate([(b&255).astype(np.uint8),(b>>8).astype(np.uint8)]).tobytes(),9,mtime=0); json.dump({'n':len(b),'z':base64.b64encode(z).decode()},open(P,'w')); print(n,len(b),dict(C))
