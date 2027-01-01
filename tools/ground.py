import sys; sys.path.insert(0,'/home/user/sf/tools')
from geo import *
import shapely,gzip,base64,mapbox_earcut as ec
from shapely.geometry.polygon import orient
from PIL import Image
rows=json.load(open('rows.json')); FP=[Polygon(np.array(r[16]).reshape(-1,2)/10).buffer(0) for r in rows]; TF=STRtree(FP)
OM=json.load(open('orig_meta.json'))
P=json.load(open('parcels.json')); seen=set(); L=[]
for p in P:
    if p['mapblklot'] in seen: continue
    seen.add(p['mapblklot']); g=geom(p['shape'])
    if g.intersects(REG): L.append(g)
lots=unary_union(L).buffer(.2).buffer(-.2); print('lots',round(lots.area))
SH=[(700,1300),(835,1112),(985,930),(1090,800),(1255,640),(1330,520),(1660,-10),(1800,-330),(1960,-700),(2200,-1200)]
land=Polygon(SH+[(2200,-1300),(-1700,-1300),(-1700,1300)])
FULL={'ST':'Street','AVE':'Avenue','AV':'Avenue','PL':'Place','ALY':'Alley','CT':'Court','LN':'Lane','WAY':'Way','TER':'Terrace','BLVD':'Boulevard','DR':'Drive','PLZ':'Plaza','STPS':'Steps','PSGE':'Passage','RD':'Road','SQ':'Square'}
def nm(l):
    s=l.get('street') or l.get('streetname') or ''; w=[re.sub(r'^0','',x).lower() if re.match(r'\d',x) else x.capitalize() for x in s.split()]; s=' '.join(w).replace("O'farrell",'O’Farrell').replace('Ofarrell','O’Farrell').replace('Mcallister','McAllister')
    return (s+' '+FULL.get(l.get('st_type') or '',(l.get('st_type') or '').capitalize())).strip()
S=[]
for l in json.load(open('lines.json')):
    if l['layer'] in('PAPER','PAPER_FWYS','FREEWAYS') or not l.get('active',True): continue
    q=l['line']; cs=[q['coordinates']] if q['type']=='LineString' else q['coordinates']
    for c in cs:
        ln=LineString(xy(c)).simplify(.25)
        if not ln.intersects(REG) or ln.length<3: continue
        a=ln.interpolate(.5,normalized=True); w=[]
        for t in(.3,.5,.7):
            q0=ln.interpolate(t,normalized=True); w.append(q0.distance(lots)*2)
        rw=float(np.median(w)); 
        n=nm(l); ped=l['layer']=='STREETS_PEDESTRI' or 'Steps' in n or l['layer']=='UPROW'
        if n.startswith('Market'): rw=36.6
        if 'Embarcadero' in n: rw=46
        rw=min(rw,46); sw=7.8 if rw>33 else 4.4 if rw>24 else 3.9 if rw>19 else 2.7 if rw>14 else 1.8 if rw>9 else 1.1 if rw>5.2 else 0
        S.append(dict(n=n,l=ln,rw=rw,hw=max(0,rw/2-sw) if not ped and rw>5.2 else 0,ped=ped,cl=l.get('classcode'),ow=l.get('oneway'),a=l.get('f_node_cnn'),b=l.get('t_node_cnn'),tun='Tunnel' in n))
print('segments',len(S),'widths',np.percentile([s['rw'] for s in S],[5,25,50,75,95]))
road=unary_union([s['l'].buffer(s['hw'],quad_segs=4) for s in S if s['hw']>0 and not s['tun']]); road=road.buffer(3.6,quad_segs=3).buffer(-3.6,quad_segs=3)
deck=unary_union([g.buffer(9) for g in FP if not land.contains(g.centroid)])
road=road.difference(lots.buffer(.9)).intersection(land).intersection(REG).buffer(-.3).buffer(.3).simplify(.12)
cor=unary_union([s['l'].buffer(s['rw']/2+3,quad_segs=3) for s in S if not s['tun']]).union(deck)
walk=cor.intersection(land.union(deck)).intersection(REG).difference(lots.buffer(-.1)).difference(road).buffer(-.15).buffer(.15).simplify(.08).difference(road)
import pickle,subprocess; pickle.dump([shapely.to_wkb(q) for q in(road,walk,lots,land)],open('street_est.pkl','wb')); print('road',round(road.area),'walk',round(walk.area))
subprocess.run([sys.executable,'/home/user/sf/tools/realign.py'],check=True); road,walk,lots,land=[shapely.from_wkb(b) for b in pickle.load(open('street.pkl','rb'))]
from market import fix; road,walk=fix(road,walk,lots); pickle.dump([shapely.to_wkb(q) for q in(road,walk,lots,land)],open('street.pkl','wb'))
# cut along the terrain triangles so the surfaces lie flat on the ground
TR=[]
for j in range(ny-1):
    for i in range(nx-1):
        x,y=X0+GS*i,Y0+GS*j; TR+= [Polygon([(x,y),(x+GS,y),(x+GS,y+GS)]),Polygon([(x,y),(x+GS,y+GS),(x,y+GS)])]
TR=np.array(TR)
def cut(g):
    parts=np.array([q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>.2]); T=STRtree(TR); a,b=T.query(parts,predicate='intersects'); R=shapely.intersection(parts[a],TR[b]); out=[]
    for r in R:
        for q in (r.geoms if hasattr(r,'geoms') else [r]):
            if q.geom_type!='Polygon' or q.area<.01: continue
            v=[np.array(q.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in q.interiors]; V=np.vstack(v); ix=ec.triangulate_float64(V,np.cumsum([len(x) for x in v]).astype(np.uint32)); out.append(V[ix])
    return np.vstack(out)
rt,wt=cut(road),cut(walk); K=[]
TRL=STRtree(TR)
for q in (road.geoms if hasattr(road,'geoms') else [road]):
    q=orient(q,1.0)
    for ring in [q.exterior]+list(q.interiors):
        c=np.array(ring.coords)
        for a,b in zip(c[:-1],c[1:]):
            d=np.hypot(*(b-a)); 
            if d<.05: continue
            m=(a+b)/2; n_=np.array([b[1]-a[1],a[0]-b[0]])/d
            if not walk.contains(Point(m+n_*.4)) if d>1.5 else False: continue
            ts=[0,1]+[t for k in(0,1) for t in ((np.arange(np.ceil(min(a[k],b[k])/GS)*GS,max(a[k],b[k]),GS)-a[k])/(b[k]-a[k]) if abs(b[k]-a[k])>1e-6 else [])]
            ts=sorted(t for t in ts if 0<=t<=1)
            for s,t in zip(ts[:-1],ts[1:]):
                if (t-s)*d>.05: K+= [a+(b-a)*s,a+(b-a)*t]
kt=np.array(K); print('tris',len(rt)//3,len(wt)//3,'kerb',len(kt)//2)
q=lambda v:np.clip(np.round((v-[X0,Y0])*20),0,65535).astype(np.uint16)
buf=np.array([len(rt),len(wt),len(kt)],np.uint32).tobytes()+q(rt).tobytes()+q(wt).tobytes()+q(kt).tobytes()
json.dump({'z':base64.b64encode(gzip.compress(buf,9)).decode()},open('../site/real/ground.json','w')); print('ground',len(buf)/1e6,'MB raw')

m=json.load(open('../site/data/meta.json')); m['grid']={'x0':X0,'y0':Y0,'s':GS,'nx':nx,'ny':ny,'z':np.round(Z*10).astype(int).ravel().tolist()}; json.dump(m,open('../site/data/meta.json','w'),separators=(',',':'),ensure_ascii=False)
