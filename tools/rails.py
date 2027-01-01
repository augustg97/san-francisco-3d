# track centre lines: traced at California & Hyde, map lines elsewhere bent to meet them -> site/data/rails.json [{k:1 cable car | 0 streetcar, p:[dm...]}]
import json,numpy as np
from shapely.geometry import LineString,Point; from shapely.ops import unary_union,substring; from shapely import segmentize
R='/home/user/sf/'; T=json.load(open(R+'raw/rails_hyde.json')); m=json.load(open(R+'raw/meta_old.json'))
N=[[-1185,126.03],[-1078,142.94],[-790,188.44]]; S=[[-1185,122.45],[-1078,139.36],[-790,184.86]]
E=[[-931.3,283.7],[-924.4,240],[-920.2,215],[-918.7,205],[-916.2,190],[-914.6,183],[-912.8,178.8],[-910.3,175.8],[-908.0,173.85],[-905.7,172.55],[-903.7,172.0],[-901.7,171.7],[-899.7,171.55],[-896,171.6],[-890,172.7]]
w=np.array(T['west'],float); w[(w[:,1]>174)&(w[:,1]<183),0]+=.2; W=w[::6].tolist()
def smooth(p,n=140):
    from scipy.interpolate import splprep,splev
    p=np.array(p,float); t,_=splprep(p.T,s=.004*len(p),k=3); return np.array(splev(np.linspace(0,1,n),t)).T
tr=[LineString(N),LineString(S),LineString(smooth(E)),LineString(smooth(W))]; U=unary_union([l.buffer(2.1) for l in tr]); ends=[np.array(l.coords[i]) for l in tr[:2] for i in(0,-1)]+[np.array(tr[2].coords[0]),np.array(tr[3].coords[0])]
out=[]
for r in m['rails']:
    l=LineString(np.array(r).reshape(-1,2)/10); street=None
    for g in getattr(l.difference(U),'geoms',[l.difference(U)]):
        if g.length<8 or g.length<16 and g.distance(tr[2])<4: continue
        c=np.array(segmentize(g,4).coords); 
        for e in ends:                          # bend the last 40 m so the two sources meet
            for i in(0,-1):
                d=e-c[i]
                if np.hypot(*d)<6:
                    s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; s=s if i==0 else s[-1]-s; f=np.clip(1-s/40,0,1)[:,None]; tdir=(c[1]-c[0]) if i==0 else (c[-1]-c[-2]); tdir/=np.hypot(*tdir); n=np.array([-tdir[1],tdir[0]]); c=c+n*(d@n)*f; c=np.vstack([e,c]) if i==0 else np.vstack([c,e])
        out.append(c)
out+= [np.array(segmentize(l,3).coords) for l in tr]
def kind(c):
    x,y=c.mean(0); a,b=c[0],c[-1]; mk=abs((x-612)*.695-(y-106)*.719); return 0 if (mk<19 and y<560) or x>980 or (y<-40 and x>330) else 1
J=[{'k':kind(c),'p':np.round(c*20).astype(int).ravel().tolist()} for c in out]; json.dump(J,open(R+'site/data/rails.json','w'),separators=(',',':')); print(len(J),[(j['k'],len(j['p'])//2,[v//20 for v in j['p'][:2]],[v//20 for v in j['p'][-2:]]) for j in J])
