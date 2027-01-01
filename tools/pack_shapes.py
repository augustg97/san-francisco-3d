# walls, roofs and sloping roofs for the page -> site/real/shape.json ; heights and grounds in site/data/buildings.json
import json,sys,os,gzip,base64,time,numpy as np,shapely,warnings
from multiprocessing import Pool
from shapely.geometry import Polygon,LineString,MultiPolygon
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree
from shapely.ops import unary_union,linemerge
from rasterio.features import rasterize
from rasterio.transform import Affine
import shapes as SH
warnings.filterwarnings('ignore')
X0,Y1,R=-1400,1180,.25; A=Affine(R,0,X0,0,-R,Y1); SZ=(8920,12400)
F='/home/user/sf/site/data/buildings.json'; B=json.load(open(F))[:6982]; M=json.load(open('/home/user/sf/site/data/meta.json'))
S={int(k):v for k,v in json.load(open('/home/user/sf/raw/shapes.json')).items()}
P={b[0]:Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(0) for b in B if len(b[16])>5}
heroes=[Polygon([(M['sft'][0]+30*np.cos(a),M['sft'][1]+30*np.sin(a)) for a in np.linspace(0,6.28,40)]),Polygon(np.array(M['f181']).reshape(-1,2)/10).buffer(1),Polygon([(M['tap'][0]+26*np.cos(a),M['tap'][1]+26*np.sin(a)) for a in np.linspace(0,6.28,40)]),Polygon(np.array(M['transit']).reshape(-1,2)/10)]
# extra pieces the old survey lacks
ids=list(P); T=STRtree([P[i] for i in ids]); NEW=[]; EX=[]
for p,n,a in json.load(open('/home/user/sf/raw/newfp.json')):
    g=Polygon(p).buffer(0)
    if g.is_empty or any(h.intersection(g).area>.3*g.area for h in heroes): continue
    r=SH.one((0,p,None))
    if r[2] is None or not r[2] or r[2][-1][0]<2.6: continue
    near=[(g.buffer(1.6).intersection(P[ids[i]]).area,ids[i]) for i in T.query(g.buffer(2))]; near=max(near) if near else (0,0)
    if near[0]>6 and a<1500: EX.append((near[1],r,g))
    else: NEW.append((n,r,g))
print('extra pieces',len(EX),'new rows',len(NEW),[(n[0],round(n[2].area)) for n in NEW if n[0]])
for n,r,g in NEW:
    i=len(B); q=big=max(SH.polys(g),key=lambda q:q.area); B.append([i,'',0,0,0,'',0,0,0,0,0,'','','',-1,-1,np.round(np.array(q.exterior.simplify(.3).coords)[:-1]*10).astype(int).ravel().tolist(),n,10,0,0]); S[i]=list(r[1:]); P[i]=q
for k,r,g in EX: S[k]=[S[k][0],S[k][1]+[['+',r[1],l] for l in r[2]],S[k][2],S[k][3]+[['+',r[1],t] for t in r[4]]] if len(S[k])==4 else S[k]
# overlapping rows: the taller covering row wins
gone={}; T=STRtree([P[i] for i in P]); ids=list(P); top=lambda i:max([l[0] for l in S[i][1] if l[0]!='+']+[0])
for i in ids:
    if i not in S or not S[i][1]: gone[i]=-1; continue
    if any(h.intersection(P[i]).area>.55*P[i].area for h in heroes): gone[i]=-1; continue
    for j in T.query(P[i]):
        j=ids[j]
        if j==i or j in gone or j not in S: continue
        if P[i].intersection(P[j]).area>.7*P[i].area and (P[j].area,j)>(P[i].area,i): gone[i]=j; break
for i in gone:
    j=gone[i]
    while j in gone and gone[j]>=0: j=gone[j]
    gone[i]=j
    if j>=0 and B[i][12]==B[j][12]:
        for k in(4,5,6,7,8,9,10,11,17): B[j][k]=B[j][k] or B[i][k]
print('other lot',[(i,B[i][17] or B[i][11],B[i][2],j,B[j][17] or B[j][11],B[j][2]) for i,j in gone.items() if j>=0 and B[i][12]!=B[j][12] and B[i][2]>8])
print('gone',len(gone),[ (i,B[i][17] or B[i][11],B[i][2]) for i in sorted(gone) if B[i][2]>12][:60])
rd=lambda f:np.array(f,float).reshape(-1,2)/10
mk=lambda ps:MultiPolygon([q for p in ps for q in SH.polys(Polygon(rd(p[0]),[rd(h) for h in p[1:] if len(h)>5]).buffer(0))]).buffer(0)
G={}  # row -> list of stacks (ground, [(top, geometry)])
for i in S:
    if i in gone: continue
    g=S[i][0]; st=[(g,[(l[0],mk(l[1])) for l in S[i][1] if l[0]!='+'])]
    for l in S[i][1]:
        if l[0]=='+': st.append((l[1],[(l[2][0],mk(l[2][1]))]))
    G[i]=st
MH=np.full(SZ,-99,np.float32); ID=np.full(SZ,-1,np.int32); sh=[]
for i,st in G.items():
    for g,L in st:
        for t,s in L: sh.append((g+t,i,s))
sh.sort(key=lambda q:q[0]); tm=time.time()
for a in range(0,len(sh),4000):
    c=sh[a:a+4000]; r=rasterize([(s,k+1) for k,(t,i,s) in enumerate(c) if not s.is_empty],out_shape=SZ,transform=A,fill=0,dtype=np.int32); m=r>0; v=np.array([0]+[t for t,_,_ in c],np.float32)[r[m]]; q=np.array([0]+[i for _,i,_ in c])[r[m]]; o=v>=MH[m]; w=np.where(m); MH[w[0][o],w[1][o]]=v[o]; ID[w[0][o],w[1][o]]=q[o]
print('raster',round(time.time()-tm))
def lines(g): return [q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='LineString' and q.length>.25]
def walls(i):
    out=[]
    for g,L in G[i]:
        rings=[]
        for t,s in L:
            rs=[]
            for q in SH.polys(s): q=orient(q,1.); rs+=[LineString(q.exterior.coords)]+[LineString(h.coords) for h in q.interiors]
            rings.append(rs)
        bd=[unary_union(r).buffer(.13) if r else Polygon() for r in rings]
        for k,(t,s) in enumerate(L):
            segs=[]
            for r in rings[k]:
                c=list(r.coords); segs+=[LineString([a,b]) for a,b in zip(c[:-1],c[1:]) if a!=b]
            for sg in segs:
                own=lines(sg.difference(bd[k+1])) if k+1<len(L) else [sg]
                for ow in own:
                    rem=[ow]
                    for j in range(k-1,-1,-1):
                        nx=[]
                        for q in rem:
                            for o in lines(q.difference(bd[j])): out.append((o,g+L[j][0]-1.3,g+t,sg))
                            nx+=lines(q.intersection(bd[j]))
                        rem=nx
                    out+=[(o,-1e3,g+t,sg) for o in rem]
    W=[]
    for l,z0,z1,sg in out:
        a,b=np.array(l.coords[0]),np.array(l.coords[-1]); f=np.subtract(sg.coords[-1],sg.coords[0]); a,b=(b,a) if np.dot(b-a,f)<0 else (a,b); d=np.hypot(*(b-a)); 
        if d<.3: continue
        # orientation kept from the ring; outside is to the right of a counter-clockwise edge
        n=np.array([b[1]-a[1],a[0]-b[0]])/d; m=max(1,int(d/.5)); u=(np.arange(m)+.5)/m; p=a+(b-a)*u[:,None]+n*.7; c=np.clip(((p[:,0]-X0)/R).astype(int),0,SZ[1]-1); r=np.clip(((Y1-p[:,1])/R).astype(int),0,SZ[0]-1)
        h=MH[r,c].copy(); o=ID[r,c]; h[(o==i)|(o<0)]=-99
        s=0; runs=[]
        for e in range(1,m+1):
            if e==m or abs(h[e]-h[s])>1.2: runs.append([s,e,float(np.median(h[s:e]))]); s=e
        k=0
        while k<len(runs) and len(runs)>1:
            if (runs[k][1]-runs[k][0])*d/m<1.2:
                j=k-1 if k else 1; lo,hi=min(k,j),max(k,j); runs[lo]=[runs[lo][0],runs[hi][1],runs[j][2]]; runs.pop(hi); k=0
            else: k+=1
        for s,e,hn in runs:
            if hn>=z1-.4: continue
            nb=hn>-90; zb=max(z0,hn-1.) if nb else z0
            if z1-zb<.5: continue
            W.append([*np.round((a+(b-a)*s/m)*10).astype(int).tolist(),*np.round((a+(b-a)*e/m)*10).astype(int).tolist(),int(round(max(-3000,zb*10))),int(round(z1*10)),1 if nb else 0])
    return W
def job(i):
    try: return i,walls(i)
    except Exception as e: return i,str(e)
if __name__=='__main__':
    tm=time.time()
    with Pool(4) as p: RW=dict(p.imap_unordered(job,list(G),chunksize=60))
    er=[(k,v) for k,v in RW.items() if isinstance(v,str)]; print('walls',round(time.time()-tm),'s',sum(len(v) for v in RW.values() if not isinstance(v,str)),'errors',er[:4],len(er))
    out=[]; 
    for i in sorted(G):
        w=RW[i] if not isinstance(RW[i],str) else []; g=S[i][0]; b=B[i]; ar=P[i].area
        tops=[(t,s.area) for t,s in G[i][0][1]]; big_=[t for t,a in tops if a>.1*ar] or [tops[-1][0]] if tops else [b[2]]; b[2]=round(max(big_),1); b[3]=round(g,1)
        out+=[i,len(w)]+[v for q in w for v in q]
        cp=[(gg+t,q) for gg,L in G[i] for t,s in L for q in SH.polys(s)]; out.append(len(cp))
        for z,q in cp:
            rs=[q.exterior]+list(q.interiors); out+=[int(round(z*10)),len(rs)]
            for r in rs: c=np.round(np.array(orient(Polygon(r)).exterior.coords)[:-1]*10).astype(int).ravel().tolist(); out+=[len(c)//2]+c
        tt=[(t[1],t[2]) if t[0]=='+' else (g,t) for t in S[i][3]]; out.append(len(tt))
        for gg,(t0,V,Fc,rim) in tt: V=np.array(V).reshape(-1,3); V[:,2]+=int(round(gg*10)); out+=[int(round((gg+t0)*10)),len(V)]+V.ravel().tolist()+[len(Fc)//3]+list(map(int,Fc))+[len(rim)//2]+list(map(int,rim))
    for i in gone: B[i][3]=round(S[i][0],1) if i in S else B[i][3]
    a=np.array(out,np.int64); print('range',a.min(),a.max(),len(a)/1e6,'M numbers'); a=a.astype(np.int16)
    # low bytes and high bytes apart: packs better
    raw=a.view(np.uint8).reshape(-1,2).T.tobytes(); z=gzip.compress(raw,9); json.dump({'n':len(a),'gone':{int(k):int(v) for k,v in gone.items()},'z':base64.b64encode(z).decode()},open('/home/user/sf/site/real/shape.json','w')); print('file',os.path.getsize('/home/user/sf/site/real/shape.json')/1e6,'MB')
    json.dump(B,open(F,'w'),separators=(',',':'),ensure_ascii=False); np.save('/home/user/sf/raw/g/mh.npy',MH); np.save('/home/user/sf/raw/g/mid.npy',ID)
