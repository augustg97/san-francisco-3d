# another look for the fronts that no photo showed well: photos from further off, more aslant, of more sources, none tried before -> raw/pick.json (only those fronts), raw/picked.json
import json,os,sys,datetime,numpy as np; from scipy.spatial import cKDTree
sys.path.insert(0,'/home/user/sf/tools'); from pano import *
L={}
for n in('mly_box.json','mly_mid.json'): L.update({q['id']:q for q in json.load(open(R+n))})
L=list(L.values()); C=np.array([q['computed_geometry']['coordinates'] for q in L]); X=(np.c_[C[:,0]+122.407,C[:,1]-37.789,np.ones(len(C))]@M)[:,:2]; who=np.array([q['creator']['username'] for q in L]); pa=np.array([bool(q.get('is_pano')) for q in L]); yr=np.array([datetime.date.fromtimestamp(q['captured_at']/1000).year for q in L]); ids=np.array([q['id'] for q in L])
Q={'marker_geo1':0,'andreymaznyak':0,'WavyPanels':.3,'GoProMAX3M':.4,'compassdata':.4,'mhorwege':.4,'CartographDots':.5,'networklanman':.5,'richardhh':.5,'milam':.7,'pedestrian_mapping':.7,'stephenaquino':.7,'eneerhut':.6,'DonWhite':.6}; q=np.array([Q.get(w,1.2) for w in who])+np.where(yr<2018,2,np.where(yr<2020,.8,0)); k=pa&(q<4); X,ids,q,who=X[k],ids[k],q[k],who[k]; T=cKDTree(X)
G=json.load(open(R+'groups.json')); old=json.load(open(R+'pick_1.json')); tried={}
f=R+'pick_tried.json'; tried=json.load(open(f)) if os.path.exists(f) else {}
out={}
for n in os.listdir(R+'spec'):
    s=json.load(open(R+'spec/'+n)); i=n[:-5]
    if not s.get('est'): continue
    g=G[int(i)]; a,e=np.array(g['a']),np.array(g['e']); Ln=g['l']; t=(e-a)/Ln; nn=np.array([t[1],-t[0]]); H=g['top']-g['g0']; ns=max(1,int(np.ceil(Ln/12))); bad=set(tried.get(i,[])); R_=[]
    for s_ in range(ns):
        uc=(s_+.5)*Ln/ns; c=a+t*uc; I=np.array(T.query_ball_point(c,40),int)
        if not len(I): continue
        d=X[I]-c; o=d@nn; u=d@t; ok=(o>2.2)&(o<36)&(abs(u)<o*1.5+3)&~np.isin(ids[I],list(bad)); I,o,u=I[ok],o[ok],u[ok]
        if not len(I): continue
        sc=q[I]+abs(u)/o*1.3+np.abs(np.log(o/np.clip(H*.75,6,16)))*.8+np.isin(ids[I],[r[1] for r in old.get(i,[])])*(.6); j=I[np.argmin(sc)]; m=int(np.argmin(sc)); R_.append([s_,str(ids[j]),round(float(uc+u[m]),1),round(float(o[m]),1),round(float(sc[m]),2)])
    if R_: out[i]=R_; tried[i]=list(bad|{r[1] for r in R_})
json.dump(out,open(R+'pick.json','w')); json.dump(tried,open(f,'w')); S={r[1] for v in out.values() for r in v}; json.dump({z['id']:z for z in L if z['id'] in S},open(R+'picked.json','w')); print(len(out),'fronts',len(S),'photos')
for i in out:
    for d in('rc_meta','fdet','fdet_e','fdet_f','ocr'):
        p=R+f'{d}/{i}.json'
        if os.path.exists(p): os.remove(p)
