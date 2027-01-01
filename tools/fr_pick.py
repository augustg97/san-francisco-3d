# which street photos show each front best: raw/pick.json {group index: [[photo id, u, distance], ...]}
import json,numpy as np,sys,os,datetime
from scipy.spatial import cKDTree
sys.path.insert(0,'/home/user/sf/tools'); from pano import *
L={q['id']:q for q in json.load(open(R+'mly_box.json'))}
if os.path.exists(R+'mly_mid.json'): L.update({q['id']:q for q in json.load(open(R+'mly_mid.json'))})
L=list(L.values()); C=np.array([q['computed_geometry']['coordinates'] for q in L]); X=np.c_[C[:,0]+122.407,C[:,1]-37.789,np.ones(len(C))]@M; who=np.array([q['creator']['username'] for q in L]); ids=np.array([q['id'] for q in L]); yr=np.array([datetime.date.fromtimestamp(q['captured_at']/1000).year for q in L])
# sharpness and age of each source: lower is better
Q={'marker_geo1':0,'andreymaznyak':0,'WavyPanels':.35,'GoProMAX3M':.45,'compassdata':.4,'mhorwege':.4,'CartographDots':.5,'networklanman':.6,'richardhh':.5,'milam':.8,'pedestrian_mapping':.8,'stephenaquino':.7,'eneerhut':.6,'DonWhite':.6}
q=np.array([Q.get(w,9) for w in who])+np.where(yr<2020,3,0); k=q<8; X,who,ids,q=X[k],who[k],ids[k],q[k]; T=cKDTree(X); G=json.load(open(R+'groups.json')); out={}
for i,g in enumerate(G):
    a,e=np.array(g['a']),np.array(g['e']); L_=g['l']; t=(e-a)/L_; n=np.array([t[1],-t[0]]); H=g['top']-g['g0']; ns=max(1,int(np.ceil(L_/12))); R_=[]
    for s in range(ns):
        uc=(s+.5)*L_/ns; c=a+t*uc; I=np.array(T.query_ball_point(c,32),int)
        if not len(I): continue
        d=X[I]-c; o=d@n; u=d@t; want=np.clip(H*.75,8,16); ok=(o>3.2)&(o<30)&(abs(u)<o*.8+2); I,o,u=I[ok],o[ok],u[ok]
        if not len(I): continue
        sc=q[I]+abs(u)/o*1.6+np.abs(np.log(o/want))*.9; seen={}
        for j in np.argsort(sc):
            w=who[I[j]]
            if seen.get(w,0)>=(2 if w in('marker_geo1','andreymaznyak') else 1): continue
            seen[w]=seen.get(w,0)+1; R_.append([s,str(ids[I[j]]),round(float(uc+u[j]),1),round(float(o[j]),1),round(float(sc[j]),2)])
            if sum(seen.values())>=3: break
    if R_: out[i]=R_
json.dump(out,open(R+'pick.json','w')); S={r[1] for v in out.values() for r in v}; json.dump({q['id']:q for q in L if q['id'] in S},open(R+'picked.json','w'))
print(len(out),'of',len(G),'fronts;',len(S),'photos')
from collections import Counter; W=dict(zip(ids,who)); print(Counter(W[s] for s in S)); c=np.array([G[int(i)]['a'] for i in out]); print('nob/tl',sum((c[:,0]<-330)),)
