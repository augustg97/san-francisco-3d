# paint colour of every curb piece, from the city's curb zone map -> adds 'k' (one digit per piece) to site/real/ground.json. 0 plain 1 red 2 yellow 3 white 4 green 5 blue 6 dropped (driveway or ramp)
import json,base64,gzip,numpy as np,sys; sys.path.insert(0,'/home/user/sf/tools')
from shapely.geometry import LineString; from scipy.spatial import cKDTree; from lotwarp import warp
M=np.array(json.load(open('/home/user/sf/raw/fit.json'))); d=json.load(open('/home/user/sf/raw/curb/atn5-adnf.json')); F='/home/user/sf/site/real/ground.json'
def cls(s):
    s=(s or '').lower()
    if 'driveway' in s or 'ramp' in s: return 6
    if 'blue' in s or 'disab' in s or 'accessible' in s: return 5
    if 'passenger' in s or 'white' in s or 'taxi' in s or 'valet' in s: return 3
    if 'commercial' in s or 'loading' in s or 'yellow' in s: return 2
    if 'green' in s or 'short' in s: return 4
    if 'no stopping' in s or 'no parking' in s or 'red' in s or 'hydrant' in s or 'bus' in s or 'transit' in s or 'tow' in s or 'daylight' in s: return 1
    return 0
P=[];C=[];T=[]
for q in d:
    g=q.get('shape')
    if not g: continue
    for c in([g['coordinates']] if g['type']=='LineString' else g['coordinates']):
        a=np.c_[np.array(c,float)[:,0]+122.407,np.array(c,float)[:,1]-37.789,np.ones(len(c))]@M
        if len(a)<2 or abs(a[0,0])>1800 or abs(a[0,1])>1400: continue
        l=LineString(a); k=max(1,int(l.length/.5)); pts=np.array([l.interpolate((i+.5)/k,normalized=True).coords[0] for i in range(k)]); P.append(pts); c0=cls(q.get('cz_primary_curb_policy')); c0=0 if c0==1 and float(q.get('length_ft') or 0)>42 and 'No Parking' in q['cz_primary_curb_policy'] else c0; C+= [c0]*k; t=a[-1]-a[0]; t=t/(np.hypot(*t)+1e-9); T+= [t]*k
P=np.vstack(P); C=np.array(C); T=np.array(T); import shapely; P=shapely.get_coordinates(warp(shapely.multipoints(P)))
j=json.load(open(F)); buf=gzip.decompress(base64.b64decode(j['z'])); nr,nw,nk=np.frombuffer(buf,np.uint32,3); q=np.frombuffer(buf,np.uint16,offset=12).reshape(-1,2)[nr+nw:]/20+[-1400,-1050]; a,b=q[::2],q[1::2]; m=(a+b)/2; t=(b-a)/(np.hypot(*(b-a).T)[:,None]+1e-9)
D,J=cKDTree(P).query(m,k=6,distance_upper_bound=3.2); o=np.zeros(len(m),int)
for i in range(6):
    ok=(D[:,i]<3.2); jj=np.where(ok,J[:,i],0); al=ok&(abs((T[jj]*t).sum(1))>.8)&(o==0); o[al]=C[jj[al]]+10
o=np.where(o>=10,o-10,0); j['k']=''.join(map(str,o)); json.dump(j,open(F,'w')); print(np.bincount(o),len(m))
