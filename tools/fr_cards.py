# fronts that the small reader could not read: the three photos that show each one best, squared up with a ruler, for a big picture model -> raw/cards/p/<front>_<n>.jpg, raw/cards/meta/<front>.json
# fr_cards.py <part> <parts>
import sys,json,os,datetime,time; sys.path.insert(0,'/home/user/sf/tools')
import fr_shot as S, fr_pose as P; from fr_shot import *; from concurrent.futures import ThreadPoolExecutor; from scipy.spatial import cKDTree
C_=R+'cards2/'; [os.makedirs(C_+d,exist_ok=True) for d in('p','meta')]; G=json.load(open(R+'groups.json')); cv2.setNumThreads(1)
def setup():
    L={}
    for n in('mly_box.json','mly_mid.json'): L.update({q['id']:q for q in json.load(open(R+n))})
    L=[q for q in L.values() if q.get('is_pano')]; C=np.array([q['computed_geometry']['coordinates'] for q in L]); X=(np.c_[C[:,0]+122.407,C[:,1]-37.789,np.ones(len(C))]@M)[:,:2]
    W={'marker_geo1':0,'andreymaznyak':0,'WavyPanels':.3,'GoProMAX3M':.4,'compassdata':.4,'mhorwege':.4,'CartographDots':.5,'networklanman':.5,'richardhh':.5,'milam':.5,'pedestrian_mapping':.6,'stephenaquino':.6,'eneerhut':.6,'DonWhite':.6}
    yr=np.array([datetime.date.fromtimestamp(q['captured_at']/1000).year for q in L]); w=np.array([W.get(q['creator']['username'],1.2) for q in L])+np.where(yr<2018,1.5,np.where(yr<2020,.6,0)); return L,X,w,cKDTree(X)
SA=np.array([g['a'] for g in G]); SE=np.array([g['e'] for g in G]); SH=np.array([g['top']-g['g0'] for g in G]); SB=np.array([g['b'] for g in G])
def free(p,g,A,E):   # no other building stands between the photo and the wall (two of three rays)
    c=(A+E)/2; k=(np.hypot(*((SA+SE)/2-c).T)<60)&(SH>3.5)&(SB!=g['b']); a,e=SA[k],SE[k]; r=e-a; n_=0
    for f in(.2,.5,.8):
        q=A+(E-A)*f; d=q-p; q=p+d*.97; d=q-p; D_=d[0]*r[:,1]-d[1]*r[:,0]; D_=np.where(np.abs(D_)<1e-9,1e-9,D_); w=a-p; s=(w[:,0]*r[:,1]-w[:,1]*r[:,0])/D_; u=(w[:,0]*d[1]-w[:,1]*d[0])/D_; n_+=not((s>.03)&(s<1)&(u>0)&(u<1)).any()
    return n_>=2
def cands(g,L,X,w,T,n=7):
    a,e=np.array(g['a']),np.array(g['e']); Ln=g['l']; t=(e-a)/Ln; nn=np.array([t[1],-t[0]]); H=g['top']-g['g0']; c=(a+e)/2; I=np.array(T.query_ball_point(c,42),int)
    if not len(I): return []
    d=X[I]-c; o=d@nn; u=d@t; ok=(o>2.5)&(o<38)&(np.abs(u)<o*1.4+Ln*.5+2); I,o,u=I[ok],o[ok],u[ok]
    if not len(I): return []
    sc=w[I]+np.maximum(0,np.abs(u)-Ln*.3)/o*1.2+np.abs(np.log(o/np.clip(H*.75,6,16)))*.7; r=[]; 
    for j in np.argsort(sc):
        if all(np.hypot(*(X[I[j]]-X[k]))>2.2 or abs(w[I[j]]-w[k])>.05 for k in r) and free(X[I[j]],g,a,e): r.append(I[j])
        if len(r)>=n: break
    return [L[k] for k in r]
def geo(g):
    A,E=np.array(g['a']),np.array(g['e']); Ln=g['l']; t=(E-A)/Ln; n=np.array([t[1],-t[0]]); u0=-1.; u1=min(Ln,30)+1; z0=g['g0']-.6; z1=min(g['top']+1.2,g['g1']+22); k=min(56,620/(z1-z0),900/(u1-u0))
    return u0,u1,z0,z1,k,lambda s:(lambda uu,zz:np.dstack([A[0]+t[0]*uu,A[1]+t[1]*uu,zz]))(*np.meshgrid(np.arange(u0,u1,1/s),np.arange(z1,z0,-1/s)))
def rank(a):
    gi,cs=a; B=[]; Wl=geo(G[gi])[5](5)
    for q in cs:
        try:
            P.solve(q); ps,p=pose(q)
            if p[4]>4.5: continue
            Pn=Pano(q,ps); m=D.mask(q['id'],2048); Pn.H,Pn.W=1024,2048; u,v,_=Pn.uv(Wl); mm=cv2.remap(m,np.float32(u),np.float32(v),cv2.INTER_NEAREST,borderMode=cv2.BORDER_WRAP); H_=mm.shape[0]; vis=np.isin(mm,(0,3)); lo=vis[int(H_*.55):-3,5:-5].mean(); hi=vis[int(H_*.06):int(H_*.55),5:-5].mean(); B.append((lo*.5+hi*.5-.03*len(B),q,lo,hi))
        except Exception: pass
    return sorted([b for b in B if b[0]>.18],key=lambda b:-b[0])[:3]
def draw(gi,B):
    u0,u1,z0,z1,k,grid=geo(G[gi]); out=[]; Wk=grid(k)
    for s,q,lo,hi in B:
        try:
            ps,p=pose(q); Pn=Pano(q,ps); Pn._i=cv2.imread(f"/tmp/mly/{q['id']}.jpg"); Pn.H,Pn.W=Pn._i.shape[:2]; cv2.imwrite(C_+f'p/{gi}_{len(out)}.jpg',Pn.sample(Wk)[0],[1,88]); out.append([q['id'],q['creator']['username'],q['captured_at'],round(float(lo),2),round(float(hi),2)])
        except Exception as ex: print('!',gi,repr(ex)[:90],flush=True)
    json.dump(dict(u0=u0,u1=u1,z0=z0-G[gi]['g0'],z1=z1-G[gi]['g0'],k=k,ph=out),open(C_+f'meta/{gi}.json','w')); return len(out)
if __name__=='__main__':
    k,n=int(sys.argv[1]),int(sys.argv[2]); J=sorted(map(int,json.load(open(R+'pick.json')))); J.sort(key=lambda i:(G[i]['a'][0]//150,G[i]['a'][1])); J=J[len(J)*k//n:len(J)*(k+1)//n]; J=[i for i in J if not os.path.exists(C_+f'meta/{i}.json')]; L=setup(); J=[(i,cands(G[i],*L,n=5)) for i in J]; P.roofs(); t=time.time(); print(len(J),flush=True); c=0
    for b in range(0,len(J),30):
        B=J[b:b+30]
        with ThreadPoolExecutor(16) as T: list(T.map(D.raw,{q['id'] for _,cs in B for q in cs}))
        t1=time.time(); K=[(a[0],rank(a)) for a in B]; t2=time.time(); I={q['id'] for _,r in K for _,q,_,_ in r}
        with ThreadPoolExecutor(12) as T: list(T.map(fetch,I))
        t3=time.time(); c+=sum(draw(*x)>0 for x in K); [os.path.exists(f'/tmp/mly/{i}.jpg') and os.remove(f'/tmp/mly/{i}.jpg') for i in I]; print(b+len(B),c,'%.0fs'%(time.time()-t),'%.0f %.0f %.0f'%(t2-t1,t3-t2,time.time()-t3),flush=True)
