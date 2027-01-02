# all traced paint -> one file of triangles that lie on the 10 m ground triangles: site/st/paint.json
import json,glob,os,re,gzip,base64,numpy as np,shapely,mapbox_earcut as ec
from shapely.geometry import Polygon,LineString,box
R='/home/user/sf/raw/st/'; X0,Y0,GS=-1400,-1050,10
PB=box(-1015,69,-825,259)
def whole(B):   # zebra crossings with bars missing or cut where a car always stood: the row is filled at its own spacing
    P=[]
    for b in B:
        q=np.array(b['q']); e=[q[1]-q[0],q[2]-q[1]]; k=int(np.hypot(*e[1])>np.hypot(*e[0])); d=e[k]/(np.hypot(*e[k])+1e-9); P.append([*q.mean(0),np.arctan2(d[1],d[0])%np.pi,np.hypot(*e[k]),np.hypot(*e[1-k]),b['m']])
    P=np.array(P).reshape(-1,6); n=len(P); G=list(range(n))
    def f(i):
        while G[i]!=i: i=G[i]
        return i
    big=(P[:,3]>1.7)&(P[:,3]<6.5)&(P[:,4]>.22)
    for i in range(n):
        for j in range(i):
            if not(big[i] and big[j]): continue
            g=P[j,:2]-P[i,:2]; da=abs((P[i,2]-P[j,2]+np.pi/2)%np.pi-np.pi/2); d=np.array([np.cos(P[i,2]),np.sin(P[i,2])]); al=abs(g@d); ac=abs(g[0]*d[1]-g[1]*d[0])
            if da<.12 and ac<4.6 and al<.3+.3*ac and abs(P[i,3]-P[j,3])<.9: G[f(i)]=f(j)
    sz=np.bincount([f(i) for i in range(n)],minlength=n) if n else []; near=lambda i:(np.hypot(*(P[:,:2]-P[i,:2]).T)<2.6).sum()
    drop={i for i in range(n) if P[i,4]>.33 and P[i,3]<4.5*P[i,4] and sz[f(i)]<3 and near(i)<4}; add=[]   # a short wide patch on its own is concrete or a car, not paint
    for r in set(map(f,range(n))):
        I=[i for i in range(n) if f(i)==r]
        if len(I)<4: continue
        Q=P[I]; a=np.median(Q[:,2]) if np.ptp(Q[:,2])<1 else Q[0,2]; d=np.array([np.cos(a),np.sin(a)]); e=np.array([-d[1],d[0]]); u=Q[:,:2]@d; v=Q[:,:2]@e; o=np.argsort(v); u,v,Q=u[o],v[o],Q[o]; g=np.diff(v); g=g[(g>.6)&(g<1.9)]
        if len(g)<2: continue
        p=np.median(g); W=np.median(Q[:,4]); L=np.median(Q[:,3])
        if np.mean(np.abs(g-p)<.22)<.6 or p<W*1.25: continue
        c=np.polyfit(v,u,1); new=[]
        for x,y in zip(v[:-1],v[1:]):
            k=int(round((y-x)/p))
            if 2<=k<=4 and abs((y-x)/k-p)<.2: new+=[x+(y-x)*t/k for t in range(1,k)]
        # shorter bits lying where a full bar belongs give way to it
        for z in new:
            w=np.polyval(c,z); m=float(np.median(Q[:,5])); h=lambda s,t:(d*s+e*t).round(3).tolist(); add.append(dict(q=[h(w-L/2,z-W/2),h(w+L/2,z-W/2),h(w+L/2,z+W/2),h(w-L/2,z+W/2)],m=m))
            for i in range(n):
                if i not in I and abs(P[i,:2]@e-z)<W*.8 and abs(P[i,:2]@d-w)<L/2+.2 and P[i,3]<L*.8: drop.add(i)
    return [b for i,b in enumerate(B) if i not in drop]+add,len(add)
import pickle; RD=shapely.from_wkb(pickle.load(open('/home/user/sf/raw/street.pkl','rb'))[0]); shapely.prepare(RD)
ED=RD.boundary; shapely.prepare(ED); _m=[t for t in json.load(open('/home/user/sf/site/data/meta.json'))['streets'] if not t[7]]; _s=np.vstack([np.c_[(p[:-1]+p[1:])/2,np.arctan2(*(p[1:]-p[:-1]).T[::-1])] for t in _m for p in [np.vstack([a+(b-a)*np.linspace(0,1,max(2,int(np.hypot(*(b-a))/8)))[:,None] for a,b in zip(np.array(t[3],float).reshape(-1,2)[:-1]/10,np.array(t[3],float).reshape(-1,2)[1:]/10)])] if len(p)>1]); from scipy.spatial import cKDTree; _k=cKDTree(_s[:,:2])
def along(p):   # a straight mark that runs with its street
    d=p[-1]-p[0]; l=np.hypot(*d); L=np.hypot(*np.diff(p,axis=0).T).sum(); a=_s[_k.query(p.mean(0))[1],2]; return l>.98*L and abs(np.sin(np.arctan2(d[1],d[0])-a))<.13
def straight(p):   # a traced line that kinks is cut at the kink; the pieces that run with their street stay, each drawn straight
    p=np.array(p,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
    if L[-1]<5: return [p]
    g=np.arange(0,L[-1]+.01,.5); q=np.c_[np.interp(g,L,p[:,0]),np.interp(g,L,p[:,1])]; k=min(6,len(q)//3); A=q[k:-k]-q[:-2*k]; B=q[2*k:]-q[k:-k]; t=np.degrees(np.abs(np.angle((B[:,0]+1j*B[:,1])/(A[:,0]+1j*A[:,1]+1e-9))))
    if t.max()<8.5: return [p]
    c=[0]; o=[]
    for i in np.argsort(-t):
        if t[i]<8.5: break
        if all(abs(i+k-x)>=4 for x in c): c.append(int(i+k))
    c=sorted(c+[len(q)-1])
    for u,v in zip(c,c[1:]):
        w=q[u:v+1]
        if v-u<4: continue
        m=w.mean(0); d=np.linalg.svd(w-m)[2][0]; x=(w-m)@d; r=np.array([m+d*x.min(),m+d*x.max()])
        if along(r): o.append(r)
    return o
hd=[];buf=[];tot=0;filled=0
MK=json.load(open('/home/user/sf/raw/st_cross_market.json')); MZ=shapely.union_all([Polygon(o['zone']).buffer(0) for o in MK if 'zone' in o]); XR=MK+[o for o in (json.load(open('/home/user/sf/raw/st_cross.json')) if os.path.exists('/home/user/sf/raw/st_cross.json') else []) if 'zone' not in o or not MZ.intersects(Polygon(o['zone']).buffer(0))]; import pickle; RD=shapely.from_wkb(pickle.load(open('/home/user/sf/raw/street.pkl','rb'))[0]); shapely.prepare(RD)
for o in XR:
    if 'zone' in o: o['z']=Polygon(o['zone']).buffer(0)
    o['c']=o['z'].centroid if 'z' in o else shapely.Point(o['stop'][0]) if 'stop' in o else None
def parts(g): return [q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon' and q.area>.0015]
# arrows and words in their standard shapes (st_sym.py) take the place of what was traced; of the rest only clean strokes stay
import sys; sys.path.insert(0,'/home/user/sf/tools'); import st_sym
MA=[st_sym.shape(q) for q in json.load(open('/home/user/sf/raw/st_marks.json'))]; ME=[g.convex_hull.buffer(.3) for g in MA]; MT=shapely.STRtree(ME); print('marks',len(MA))
def ugly(s):
    r=[Polygon(q).buffer(0) for q in s['r'] if len(q)>3]
    if not r: return True
    g=max(r,key=lambda q:q.area)
    if any(ME[i].intersection(g).area>.45*g.area for i in MT.query(g)): return True
    b=g.minimum_rotated_rectangle
    if b.geom_type!='Polygon' or not b.area: return True
    c=np.array(b.exterior.coords); w=sorted((np.hypot(*(c[1]-c[0])),np.hypot(*(c[2]-c[1])))); return not(g.area/b.area>.7 and w[0]<.42 and w[1]>1.1 and len(r)==1)
LI=json.load(open('/home/user/sf/raw/st_lines.json')); LG=[LineString(l['p']) for l in LI['lines']]; LT=shapely.STRtree(LG)   # clean lane lines (st_lines.py)
for f in sorted(glob.glob(R+'*_paint.json')):
    i,j=map(int,re.findall(r'(\d+)_(\d+)_paint',f)[0]); x0,y0=X0+i*200,Y0+j*200; T=box(x0,y0,x0+200,y0+200); d=json.load(open(f)); G=[]
    for k,n in LI['drop'].get(f'{i}_{j}',{}).items(): n=set(n); d[k]=[z for m,z in enumerate(d[k]) if m not in n]
    ins=lambda g:x0<=g.centroid.x<x0+200 and y0<=g.centroid.y<y0+200
    d['bars'],k_=whole(d['bars']); filled+=k_
    for b in d['bars']:
        g=Polygon(b['q']).buffer(0)
        if ins(g): G.append((g,0,b['m']))
    cs=np.array([np.mean(s['r'][0],0) for s in d['sym'] if s['r']]).reshape(-1,2)
    for s in d['sym']:
        if ugly(s): continue
        r=[Polygon(q).buffer(0) for q in s['r'] if len(q)>3]
        if not r: continue
        r.sort(key=lambda q:-q.area); g=r[0]
        for q in r[1:]: g=g.symmetric_difference(q)
        if g.area>.35 and ED.distance(g.centroid)<2.1: continue   # the parking lane
        if g.area>2.8 or g.area>1.5 and g.area/g.minimum_rotated_rectangle.area>.62 and len(r)>1: continue   # a car that stood there every year
        if g.area<.45:   # a small mark on its own is a stain, not part of a word
            e=np.hypot(*(cs-np.array(g.centroid.coords[0])).T) if len(cs) else np.array([]); 
            if (e<1.6).sum()<3: continue
        if ins(g): G.append((g,0,s['m']))
    for c,k in((0,'white'),(1,'yel')):
        for l in [dict(l,p=w) for l in d[k] if len(l['p'])>1 for w in straight(l['p'])]:
            c_=c; q=np.array(l['p'])
            if c==1 and np.hypot(*np.diff(q,axis=0).T).sum()<5.5:   # yellow lines are long; a short one is a lane dash or a stain
                if not along(q): continue
                c_=0
            if c==0 and l['v']<.14 and np.hypot(*np.diff(np.array(l['p']),axis=0).T).sum()<2.6: continue
            g=LineString(l['p']).buffer(.055,cap_style='flat',join_style='mitre',mitre_limit=2).intersection(T); G.append((g,c_,min(.5,l['v']*1.6)))
    for n in LT.query(T,'intersects'):
        l=LI['lines'][n]; y=l['c'] and l['k']=='solid'; g=LG[n]
        for h in ((shapely.offset_curve(g,.11),shapely.offset_curve(g,-.11)) if y else (g,)): G.append((h.buffer(.05 if y else .06,cap_style='flat',join_style='mitre',mitre_limit=2).intersection(T).intersection(RD),l['c'],float(np.clip(l['m']*1.6,.2,.5))))
    for q,e in zip(MA,ME):
        if ins(q): G=[(g,c,m) for g,c,m in G if not(g.area<6 and e.intersection(g).area>.5*g.area)]; G.append((q,0,.3))
    # a lane dash that was read both as white and as yellow stays white
    wh=shapely.union_all([g for g,c,m in G if c==0 and g.area<6]).buffer(.3); G=[(g,c,m) for g,c,m in G if not(c==1 and g.area<1.2 and g.intersection(wh).area>.15*g.area)]
    # whole crosswalks and stop lines take the place of what was traced there
    Z=[o for o in XR if o['c'] is not None and o['c'].distance(T)<30]; cut=shapely.union_all([o['z'].buffer(.25) for o in Z if 'z' in o]+[LineString(o['stop']).buffer(.45) for o in Z if 'stop' in o])
    if not cut.is_empty: G=[(g.difference(cut),c,m) for g,c,m in G if g.intersection(cut).area<.5*g.area]
    for o in Z:
        if not ins(o['c']): continue
        c=int(bool(o.get('y'))); m=float(np.clip(o.get('con',.2)*1.5,.16,.4))
        for b in o.get('bars',[]): G.append((Polygon(b).intersection(RD),c,m))
        for l in o.get('lines',[]): G.append((LineString(l).buffer(.15 if o['k']=='lines' else .1,cap_style='flat').intersection(RD),c,m))
        if 'stop' in o: G.append((LineString(o['stop']).buffer(.15,cap_style='flat').intersection(RD),0,.28))
    V=[];A=[]
    for g,c,m in G:
        w=float(np.clip(1-(m-.08)/.34,0,1))
        for q in parts(g.difference(PB) if g.intersects(PB) else g):
            a,b,e,h=q.bounds
            for u in range(int((a-X0)//GS),int((e-X0)//GS)+1):
                for v in range(int((b-Y0)//GS),int((h-Y0)//GS)+1):
                    x,y=X0+u*GS,Y0+v*GS
                    for t in(Polygon([(x,y),(x+GS,y),(x+GS,y+GS)]),Polygon([(x,y),(x+GS,y+GS),(x,y+GS)])):
                        if not q.intersects(t): continue
                        for p in parts(q.intersection(t)):
                            p=shapely.set_precision(p,1e-4) if 0 else p; rr=[np.array(p.exterior.coords)[:-1]]+[np.array(z.coords)[:-1] for z in p.interiors]; P=np.vstack(rr); ix=ec.triangulate_float64(P,np.cumsum([len(z) for z in rr]).astype(np.uint32)).reshape(-1,3); t3=P[ix]; u_=t3[:,1]-t3[:,0]; v_=t3[:,2]-t3[:,0]; s=u_[:,0]*v_[:,1]-u_[:,1]*v_[:,0]; t3[s<0]=t3[s<0][:,::-1]; t3=t3[np.abs(s)>1e-5].reshape(-1,2); V.append(t3); A.append(np.full(len(t3),c|int(w*255)<<1))
    if not V: continue
    V=np.vstack(V); A=np.concatenate(A); q=np.c_[np.clip(np.round((V-[x0-20,y0-20])*200),0,65535),A].astype(np.uint16); hd+=[i|j<<6,len(q),0]; buf.append(q.tobytes()); tot+=len(q)
b=np.array([len(hd)//3,0]+hd,np.uint32).tobytes()+b''.join(buf); z=base64.b64encode(gzip.compress(b,9)).decode(); json.dump({'z':z},open('/home/user/sf/site/st/paint.json','w')); print(len(hd)//3,'tiles',tot//3,'triangles',filled,'bars filled',len(z)//1000,'KB')
