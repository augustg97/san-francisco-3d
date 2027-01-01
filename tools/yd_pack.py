# the yards' fences, sheds, decks and parked cars of all tiles -> site/data/yards.json (flat lists of whole numbers)
import sys; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; import math,os; from yd_alb import ALL
C=[];F=[];B=[]
for i,j in ALL:
    f=f'{R}yd/o_{i}_{j}.json'
    if os.path.exists(f): o=json.load(open(f)); C+=o['c']; F+=o['f']; B+=o['b']
S=json.load(open('/home/user/sf/site/data/street.json'))['cars']; from scipy.spatial import cKDTree; K=cKDTree(np.array([s[:2] for s in S])); C=[c for c in C if K.query(c[:2])[0]>2.6]   # already on the street's list
k=lambda v:int(round(v*10)); q=lambda a:int(round(a*100)); ok=[]; G={}
for f in F:   # the same line drawn from both tiles or both lots
    m=((f[0]+f[2])/2,(f[1]+f[3])/2); key=(round(m[0]/2),round(m[1]/2)); an=math.atan2(f[3]-f[1],f[2]-f[0])
    if any(abs(math.sin(an-a))<.2 and math.hypot(m[0]-x,m[1]-y)<1.2 for u in(-1,0,1) for v in(-1,0,1) for x,y,a in G.get((key[0]+u,key[1]+v),[])): continue
    G.setdefault(key,[]).append((*m,an)); ok.append(f)
json.dump(dict(c=[v for c in C for v in(k(c[0]),k(c[1]),q(c[2]),c[3])],f=[v for f in ok for v in(*map(k,f[:5]),f[5])],b=[v for b in B for v in(k(b[0]),k(b[1]),k(b[2]),k(b[3]),q(b[4]),k(b[5]),b[6],'acbwgvBGs.'.index(b[7]) if b[7] in 'acbwgvBGs.' else 9)]),open('/home/user/sf/site/data/yards.json','w'),separators=(',',':'))
print(len(C),'cars',len(ok),'fences',round(sum(math.hypot(f[2]-f[0],f[3]-f[1]) for f in ok)/1000,1),'km',len(B),'boxes',os.path.getsize('/home/user/sf/site/data/yards.json')//1000,'KB')
