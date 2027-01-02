# a measured sheet for each front: the photos that show it best, squared up, with a meter grid, for a big picture model -> raw/cards3/out/f<front>.jpg, raw/cards3/meta/<front>.json
# fr_sheets.py <part> <parts>   (fr_cards.py was the first version, for the fronts behind trees)
import sys,json,os,datetime,time,gzip,base64; sys.path.insert(0,'/home/user/sf/tools')
import fr_shot as S, fr_pose as P; from fr_shot import *; from concurrent.futures import ThreadPoolExecutor; from scipy.spatial import cKDTree
C_=R+'cards3/'; [os.makedirs(C_+d,exist_ok=True) for d in('out','meta')]; G=json.load(open(R+'groups.json')); cv2.setNumThreads(1)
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
FR={f['k']:f for f in json.loads(gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z'])))}
LONG='long' in sys.argv; KEYS=next((a[5:] for a in sys.argv if a.startswith('keys=')),'')   # keys=<file>: a list of front numbers
if LONG: FR={f['k']:f for f in json.load(open(R+'long_fronts.json'))}   # the pieces of long fronts (fr_long.py)
def geo(gi):
    g=G[gi]; f=FR[str(gi)]; top=f['top'] if f.get('cut') else g['top']-g['g0']; A,E=np.array(g['a']),np.array(g['e']); Ln=g['l']; t=(E-A)/Ln; n=np.array([t[1],-t[0]]); u0=-1.; u1=min(Ln,30)+1; z0=g['g0']-.6; z1=g['g0']+min(top+1.2,43); k=min(54,(590 if z1-z0<22 else 800)/(z1-z0),850/(u1-u0))
    return u0,u1,z0,z1,k,lambda s:(lambda uu,zz:np.dstack([A[0]+t[0]*uu,A[1]+t[1]*uu,zz]))(*np.meshgrid(np.arange(u0,u1,1/s),np.arange(z1,z0,-1/s))),top
def rank(a):
    gi,cs=a; B=[]; Wl=geo(gi)[5](5)
    for q in cs:
        try:
            P.solve(q); ps,p=pose(q)
            if p[4]>4.5: continue
            Pn=Pano(q,ps); m=D.mask(q['id'],2048); Pn.H,Pn.W=1024,2048; u,v,_=Pn.uv(Wl); mm=cv2.remap(m,np.float32(u),np.float32(v),cv2.INTER_NEAREST,borderMode=cv2.BORDER_WRAP); H_=mm.shape[0]; vis=np.isin(mm,(0,3)); lo=vis[int(H_*.55):-3,5:-5].mean(); hi=vis[int(H_*.06):int(H_*.55),5:-5].mean(); B.append((lo*.5+hi*.5-.03*len(B),q,lo,hi))
        except Exception: pass
    B=sorted([b for b in B if b[0]>.18],key=lambda b:-b[0]); return B[:2 if B and B[0][0]>.72 else 3]
def draw(gi,B):
    u0,u1,z0,z1,k,grid,top=geo(gi); g=G[gi]; L=g['l']; out=[]; T=[]; Wk=grid(k); za=z1-g['g0']
    for s,q,lo,hi in B:
        try:
            ps,p=pose(q); Pn=Pano(q,ps); Pn._i=cv2.imread(f"/tmp/mly/{q['id']}.jpg"); Pn.H,Pn.W=Pn._i.shape[:2]; p=Pn.sample(Wk)[0]
        except Exception as ex: print('!',gi,repr(ex)[:90],flush=True); continue
        out.append([q['id'],q['creator']['username'],q['captured_at'],round(float(lo),2),round(float(hi),2)]); h,w=p.shape[:2]; c=np.full((h+26,w+34,3),255,np.uint8); gr=np.percentile(p,97); p=np.clip(p*(min(1.9,235/max(gr,60))),0,255).astype(np.uint8); q_=p.copy(); st=1 if k>26 else 2
        for v in range(0,int(L)+1,st): x=int((v-u0)*k); cv2.line(q_,(x,0),(x,h),(255,255,255) if v%5 else (0,255,255),1)
        for v in range(0,int(top)+1,st): y=int((za-v)*k); cv2.line(q_,(0,y),(w,y),(255,255,255) if v%5 else (0,255,255),1)
        p=cv2.addWeighted(p,.74,q_,.26,0)
        for x in(int((0-u0)*k),int((L-u0)*k)): cv2.line(p,(x,0),(x,h),(0,0,255),2)
        y=int((za-top)*k); cv2.line(p,(0,y),(w,y),(0,0,255),1); c[:h,34:]=p
        for v in range(0,int(L)+1,st): cv2.putText(c,str(v),(34+int((v-u0)*k)-5,h+18),0,.45,(0,0,0),1,16)
        for v in range(0,int(top)+1,st): cv2.putText(c,str(v),(4,int((za-v)*k)+5),0,.45,(0,0,0),1,16)
        T.append(c)
    if T: cv2.imwrite(C_+f'out/f{gi}.jpg',np.hstack(T) if T[0].shape[1]*len(T)<2000 else np.vstack(T),[1,78])
    json.dump(dict(ph=out,top=round(top,2)),open(C_+f'meta/{gi}.json','w')); return len(out)
if __name__=='__main__':
    k,n=int(sys.argv[1]),int(sys.argv[2]); OLD={}; [OLD.__setitem__(a['id'],a) for a in map(json.loads,open(R+'cards2/ans.jsonl'))]; J=[int(k) for k in json.load(open(KEYS))] if KEYS else [int(k) for k in FR] if LONG else [int(k) for k,f in FR.items() if k.isdigit() and k not in('2136','2487','2469') and (k not in OLD or f['top']>23 and not f.get('est'))]; J.sort(key=lambda i:(G[i]['a'][0]//150,G[i]['a'][1])); J=J[len(J)*k//n:len(J)*(k+1)//n]; J=[i for i in J if not os.path.exists(C_+f'meta/{i}.json')]; L=setup(); J=[(i,cands(G[i],*L,n=5)) for i in J]; P.roofs(); t=time.time(); print(len(J),flush=True); c=0
    for b in range(0,len(J),30):
        B=J[b:b+30]
        with ThreadPoolExecutor(16) as T: list(T.map(D.raw,{q['id'] for _,cs in B for q in cs}))
        t1=time.time(); K=[(a[0],rank(a)) for a in B]; t2=time.time(); I={q['id'] for _,r in K for _,q,_,_ in r}
        with ThreadPoolExecutor(12) as T: list(T.map(fetch,I))
        t3=time.time(); c+=sum(draw(*x)>0 for x in K); [os.path.exists(f'/tmp/mly/{i}.jpg') and os.remove(f'/tmp/mly/{i}.jpg') for i in I]; print(b+len(B),c,'%.0fs'%(time.time()-t),'%.0f %.0f %.0f'%(t2-t1,t3-t2,time.time()-t3),flush=True)
