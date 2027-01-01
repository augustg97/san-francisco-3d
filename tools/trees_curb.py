# Tree tops were found from above, and street crowns lean over the road: stand every trunk on the sidewalk it grows from.
# Trees in listed medians stay. Runs once on site/real/canopy.json; the untouched copy is raw/canopy0.json.
import json,os,sys,pickle,shutil,numpy as np,shapely
from scipy.spatial import cKDTree
R='/home/user/sf/'; F=R+'site/real/canopy.json'; O=R+'raw/canopy0.json'
if not os.path.exists(O): shutil.copy(F,O)
road,walk,lots,land=[shapely.from_wkb(b) for b in pickle.load(open(R+'raw/street.pkl','rb'))]
d=json.load(open(O)); T=np.array(d['t']).reshape(-1,7); P=T[:,:2]/10; g=shapely.points(P); shapely.prepare(road); shapely.prepare(lots)
M=json.load(open(R+'site/data/meta.json')); mid=[];nm=[]
for s in M['streets']:
    if s[7]: continue
    Q=np.array(s[3]).reshape(-1,2)/10
    for u,v in zip(Q[:-1],Q[1:]):
        n=max(1,int(np.hypot(*(v-u))/3))
        for k in range(n): mid.append(u+(v-u)*(k+.5)/n); nm.append(s[0])
K=cKDTree(mid); sys.path.insert(0,R+'tools')
import re
os.chdir(R+'raw'); from geo import xy
med=[xy([[float(t['longitude']),float(t['latitude'])]])[0] for t in json.load(open(R+'raw/trees.json')) if 'Median' in (t.get('siteinfo') or '') and t.get('longitude')]; KM=cKDTree(med)
B=road.boundary; dd=shapely.distance(g,B); inr=shapely.contains_xy(road,P[:,0],P[:,1]); ins=dd; dm=KM.query(P)[0]; dc,ic=K.query(P)
OUT=P.copy(); drop=np.zeros(len(T),bool); n=dict(kept=0,moved=0,dropped=0)
near=(~inr)&(dd<.55); 
for i in np.nonzero(inr|near)[0]:
    st=nm[ic[i]]
    if inr[i] and dd[i]>1.6 and (dm[i]<7 or st in('The Embarcadero',) and dd[i]>3 or T[i,5] in(2,7,8) and dc[i]<4): n['kept']+=1; continue   # a planted median
    r=T[i,4]/10
    if dd[i]>max(3.2,r*1.05+.6) or 'Tunl' in st: drop[i]=1; n['dropped']+=1; continue        # nothing to stand on
    a=np.array(shapely.line_interpolate_point(B,shapely.line_locate_point(B,g[i])).coords[0]); v=(a-P[i]) if inr[i] else (P[i]-a); l=np.hypot(*v)
    if l<.02: drop[i]=1; n['dropped']+=1; continue
    v/=l; q=a+v*.75
    if shapely.contains_xy(road,*q): q=a+v*.4
    if shapely.contains_xy(lots,*q): q=a+v*.35
    OUT[i]=q; n['moved']+=1
# two tops that came down on one trunk keep the larger
o=np.argsort(-T[:,4]*T[:,3]); k=cKDTree(OUT); mv=np.hypot(*(OUT-P).T)>.01; gone=0
for i in o:
    if drop[i]: continue
    for j in k.query_ball_point(OUT[i],2.4):
        if j!=i and not drop[j] and (mv[i] or mv[j]) and T[j,4]*T[j,3]<=T[i,4]*T[i,3]: drop[j]=1; gone+=1
T[:,0]=np.round(OUT[:,0]*10); T[:,1]=np.round(OUT[:,1]*10); d['t']=T[~drop].ravel().tolist()
json.dump(d,open(F,'w'),separators=(',',':')); print(len(T),'->',int((~drop).sum()),n,'merged',gone,'mean move',np.hypot(*(OUT-P).T)[mv].mean().round(2)); print({s:int(c) for s,c in __import__('collections').Counter(nm[ic[i]] for i in np.nonzero(inr&~drop&~mv)[0]).most_common(12)})
