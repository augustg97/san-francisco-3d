# the upper walls of tall buildings that only have a guessed look: which street photo shows each best -> raw/up_pick.json
import json,gzip,base64,re,sys,numpy as np,shapely; from shapely.geometry import Polygon,LineString; from scipy.spatial import cKDTree
sys.path.insert(0,'/home/user/sf/tools'); from pano import *; S_='/home/user/sf/site/'
B=json.load(open(S_+'data/buildings.json')); F=json.loads(gzip.decompress(base64.b64decode(json.load(open(S_+'data/fronts.json'))['z'])))
T=set(map(int,re.findall(r'(?:[{,]|^)\s*(\d+): \[\d',open(S_+'real-facades.js').read(),re.M)))|{5561,5592,1365,389,1835,2085,5645,5709,5254,6587,6586,6641,6224}
top={}; [top.__setitem__(f['b'],max(top.get(f['b'],0),f['z0']+f['top'])) for f in F]
P=[Polygon(np.array(b[16],float).reshape(-1,2)/10).buffer(0) if isinstance(b[16],list) and len(b[16])>5 else None for b in B]; ok=[i for i,p in enumerate(P) if p is not None and not p.is_empty]; tr=shapely.STRtree([P[i] for i in ok])
W=[i for i in ok if i not in T and B[i][2]>14 and B[i][3]+B[i][2]-top.get(i,B[i][3])>5]; print('walls above the fronts without a look of their own:',len(W))
L={q['id']:q for n in('mly_box','mly_mid') for q in json.load(open(R+n+'.json'))}; L=list(L.values()); C=np.array([q['computed_geometry']['coordinates'] for q in L]); X=np.c_[C[:,0]+122.407,C[:,1]-37.789,np.ones(len(C))]@M; who=np.array([q['creator']['username'] for q in L]); yr=np.array([q['captured_at']/31557600000+1970 for q in L])
Q={'marker_geo1':0,'andreymaznyak':0,'WavyPanels':.35,'GoProMAX3M':.45,'compassdata':.4,'mhorwege':.4,'CartographDots':.5,'networklanman':.6,'richardhh':.5,'milam':.8,'pedestrian_mapping':.8,'stephenaquino':.7,'eneerhut':.6,'DonWhite':.6}
q=np.array([Q.get(w,9) for w in who])+np.where(yr<2020,2,0); k=np.where(q<8)[0]; X=X[k]; q=q[k]; K=cKDTree(X[:,:2]); out={}
def clear(i,c,w,zt):   # does another building stand between the camera and the upper wall?
    l=LineString([c,w])
    for j in tr.query(l):
        j=ok[j]
        if j==i: 
            if l.intersection(P[i]).length>1.5: return False
            continue
        if P[j].intersection(P[i]).area>.4*min(P[i].area,P[j].area): continue   # the same house twice, or its foot
        x=l.intersection(P[j])
        if x.is_empty: continue
        d=l.project(shapely.Point(x.representative_point()))/l.length; z0=B[i][3]+2
        if B[j][3]+B[j][2]>z0+(zt-z0)*d: return False
    return True
for i in W:
    p=shapely.geometry.polygon.orient(P[i] if P[i].geom_type=='Polygon' else max(P[i].geoms,key=lambda g:g.area)).simplify(.5); c=np.array(p.exterior.coords); H=B[i][2]; z=B[i][3]; lo=max(0,top.get(i,z)-z); R_=[]
    for a,e in zip(c[:-1],c[1:]):
        l=np.hypot(*(e-a))
        if l<7: continue
        t=(e-a)/l; n=np.array([t[1],-t[0]]); m=(a+e)/2; I=np.array(K.query_ball_point(m,min(150,25+H*1.3)),int)
        if not len(I): continue
        d=X[I][:,:2]-m; o=d@n; u=d@t; g=(o>6)&(abs(u)<o*.75+l*.3); I,o,u=I[g],o[g],u[g]; want=np.clip(H*.8,12,60); sc=q[I]+abs(u)/o*1.4+abs(np.log(o/want))*.9-min(l,30)/30*.9
        for j in np.argsort(sc)[:40]:
            if clear(i,X[I[j]][:2],m+n*.2,z+lo+(H-lo)*.7): R_.append((round(float(sc[j]),2),L[k[I[j]]]['id'],[round(float(v),2) for v in(*a,*e)])); break
    R_.sort()
    if R_: out[i]=R_[:2]
json.dump(out,open(R+'up_pick.json','w')); print(len(out),'with a photo;',len({r[1] for v in out.values() for r in v}),'photos'); big=sorted((i for i in W if i not in out),key=lambda i:-B[i][2]*P[i].area); print('none for',len(big),[(i,B[i][1] or B[i][11],B[i][2]) for i in big[:12]])
