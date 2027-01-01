# moves the street layers onto the buildings: curb-based road/walk/lots (raw/street.pkl) and the centre lines, widths and route in site/data/meta.json. Reads raw/street_est.pkl and raw/meta_old.json, so it can be run again.
import json,pickle,shapely,numpy as np,os,shutil,sys; sys.path.insert(0,'/home/user/sf/tools'); os.chdir('/home/user/sf/raw')
from shapely.geometry import box,LineString; from curbs import curbroad; from lotwarp import warp
if not os.path.exists('meta_old.json'): shutil.copy('../site/data/meta.json','meta_old.json')
M=np.array(json.load(open('fit.json'))); G=[shapely.from_wkb(b) for b in pickle.load(open('street_est.pkl','rb'))]; REG=box(-1400,-1050,1700,1180); r,w=curbroad(*G,REG,M)
sg=lambda g:shapely.segmentize(g,12); R,W,LT=[warp(sg(g)).buffer(0) for g in(r,w,G[2])]; R=R.intersection(REG)
# corner bulb-outs at California & Hyde that are newer than the survey (traced from the aerials)
P=shapely.Polygon; add=[P([(-931,176),(-931,174.6),(-925,175.3),(-922.6,175.9),(-921.7,177.2),(-921.6,179.6),(-922.6,186),(-926,186)]),P([(-911,196),(-910.9,186),(-909.5,180.6),(-908.2,178.4),(-906,177.4),(-902,177.6),(-896,178.4),(-896,181),(-906,181),(-908,196)]),P([(-930,152),(-930,156.4),(-924,157.2),(-920.6,156.9),(-918.9,155.5),(-918.2,153),(-917.6,149.5),(-921,149.5),(-922,152)]),P([(-905.3,150),(-905.4,157.2),(-904.4,158.8),(-902.4,159.4),(-896,160.3),(-890,161.2),(-890,158),(-901,156),(-902,150)])]
A=shapely.union_all(add); near=box(-945,140,-885,200); cut=R.intersection(near).difference(A); R=R.difference(near).union(cut).buffer(.01)
W=W.union(R.buffer(1.2).difference(R)).union(A.difference(LT.buffer(-.1))).difference(R).intersection(REG); W=shapely.union_all([g for g in getattr(W,'geoms',[W]) if g.area>1]).simplify(.03).difference(R); R=R.simplify(.03)
pickle.dump([shapely.to_wkb(q) for q in(R,W,LT,G[3])],open('street.pkl','wb')); print('road',round(R.area),'walk',round(W.area))
m=json.load(open('meta_old.json')); shapely.prepare(R); nw=[]
sh=lambda p:np.round(shapely.get_coordinates(warp(LineString(np.array(p,float).reshape(-1,2)/10)))*10).astype(int).ravel().tolist()
for s in m['streets']:
    n,wd,rw,p,a,b,ow,ped=s; s[3]=sh(p)
    if wd and not ped:                      # the real width between curbs, measured at a few places
        l=LineString(np.array(s[3]).reshape(-1,2)/10); v=[]
        for t in(.25,.35,.45,.55,.65,.75):
            c=np.array(l.interpolate(t,normalized=True).coords[0]); d=np.array(l.interpolate(min(1,t+.02),normalized=True).coords[0])-c; q=np.hypot(*d)
            if q<1e-6: continue
            k=np.array([-d[1],d[0]])/q; x=LineString([c-k*24,c+k*24]).intersection(R); g=[z for z in getattr(x,'geoms',[x]) if z.length>1 and z.distance(shapely.Point(c))<1.5]
            if g: v.append(max(g,key=lambda z:z.length).length)
        if len(v)>2:
            z=float(np.median(v)); 
            if .55*wd<z<1.7*wd: nw.append(z-wd); s[1]=round(z,1)
print('widths changed by',np.percentile(nw,[5,50,95]).round(1),len(nw),'of',len(m['streets']))
m['route']=np.array(sh(np.array(m['route']).ravel())).reshape(-1,2).tolist()
for r_ in m['rails']:
    q=np.array(r_).reshape(-1,2)/10; k=(abs(q[:,0]+914)<60)&(abs(q[:,1]-168)<60)
    if k.any(): print('rail',q[k].tolist()[:8])
json.dump(m,open('../site/data/meta.json','w'),separators=(',',':'),ensure_ascii=False)
