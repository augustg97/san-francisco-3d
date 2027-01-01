# all photo positions together: a linear problem, solved again and again with doubtful links losing weight
import sys,json,numpy as np,scipy.sparse as sp; from scipy.sparse.linalg import spsolve
R='/home/user/sf/raw/'; F,E=json.load(open(R+'graph_all.json')); N=len(F); P0=np.array([[f['x0'],f['y0'],f.get('a0',0)] for f in F]); TH=float(sys.argv[1]) if len(sys.argv)>1 else .2
E=np.array([e for e in E if e[5]>(TH if F[int(e[0])]['cl']!=F[int(e[1])]['cl'] else TH*.75)]); I,J=E[:,0].astype(int),E[:,1].astype(int); we=np.clip((E[:,5]-.12)/.2,.1,2)/.04
S=np.array([i for i in range(N-1) if F[i]['cl']==F[i+1]['cl'] and F[i]['seq']==F[i+1]['seq']]); raw=np.array([[f['x']-f['dx'],f['y']-f['dy']] for f in F]); D=raw[S+1]-raw[S]; sl=np.hypot(*D.T); ws=1/(.03+.03*np.minimum(sl,10))
U=np.array([i for i,f in enumerate(F) if f['v']>.2 and np.hypot(f['x']-f['px']-raw[i,0],f['y']-f['py']-raw[i,1])<1.6]); u=np.array([[F[i]['x'],F[i]['y'],np.radians(F[i]['yaw'])] for i in U]); wu=np.array([min(2,(F[i]['v']-.15)/.1) for i in U])/.12
import os
if os.path.exists(R+'chk.json'):
    CK=json.load(open(R+'chk.json')); PV=json.load(open(R+'pose_all.json')); U=[];u=[];wu=[]; P1=np.array([PV[f['id']][:3] for f in F])
    for i,f in enumerate(F):
        c=CK.get(f['id'])
        if c and c[0]>.14 and c[0]>1.1*c[4]: U.append(i); x,y=P1[i][:2]; u.append([x+c[1],y+c[2],c[3]]); wu.append(min(2,(c[0]-.1)/.08)/.07)
    U=np.array(U);u=np.array(u);wu=np.array(wu); P0=P1; xt=np.array([F[i]['cl']!=F[j]['cl'] for i,j in zip(I,J)]); we=we*np.where(xt,.35,1)
def inc(a,b,n): r=np.arange(n); return sp.csr_matrix((np.r_[-np.ones(n),np.ones(n)],(np.r_[r,r],np.r_[a,b])),(n,N))
AE,AS,AU=inc(I,J,len(I)),inc(S,S+1,len(S)),sp.csr_matrix((np.ones(len(U)),(np.arange(len(U)),U)),(len(U),N)); Id=sp.identity(N); p=P0.copy(); re=np.ones(len(E)); ru=np.ones(len(U)); rs=np.ones(len(S))
for it in range(40):
    for c in range(3):
        A=sp.vstack([sp.diags((we*np.sqrt(re)) if c<2 else 200*np.sqrt(re))@AE,sp.diags((ws*np.sqrt(rs)) if c<2 else np.full(len(S),300.))@AS,sp.diags((wu if c<2 else wu*4)*np.sqrt(ru))@AU,Id*(.3 if c<2 else 40)]).tocsr()
        b=np.concatenate([E[:,2+c]*(we if c<2 else 200)*np.sqrt(re),(D[:,c]*ws*np.sqrt(rs)) if c<2 else np.zeros(len(S)),u[:,c]*(wu if c<2 else wu*4)*np.sqrt(ru),(P0[:,c]*.3) if c<2 else np.zeros(N)])
        p[:,c]=spsolve((A.T@A).tocsc(),A.T@b)
    a=np.hypot(*((AE@p)[:,:2]-E[:,2:4]).T); q=np.hypot(*(AU@p-u)[:,:2].T); s=np.hypot(*((AS@p)[:,:2]-D).T); k=max(.1,1.*.85**it); ka=max(.25,2.5*.85**it); re=(k*k/(k*k+a*a))**2; ru=(ka*ka/(ka*ka+q*q))**2; rs=(.3**2/(.3**2+s*s))**2
ok=a<.2; print('links',len(a),'kept',ok.sum(),'median cm',round(np.median(a[ok])*100,1),'| anchors',len(q),'kept',(q<.5).sum(),round(np.median(q[q<.5])*100,1),'| moved',np.percentile(np.hypot(*(p-P0)[:,:2].T),[50,90,99]).round(2),'yaw',np.degrees(np.percentile(p[:,2],[2,50,98])).round(2))
n=np.zeros(N); np.add.at(n,I[ok],1); np.add.at(n,J[ok],1); tg=np.array([f['tag'] for f in F])
for t in dict.fromkeys(tg): x=ok&((tg[I]==t)^(tg[J]==t)); print(' ',t,(tg==t).sum(),'cross links kept',x.sum(),'of',((tg[I]==t)^(tg[J]==t)).sum(),'no link',((n==0)&(tg==t)).sum())
json.dump({F[i]['id']:[float(p[i,0]),float(p[i,1]),float(p[i,2]),F[i]['H'],F[i]['tag'],F[i]['v']] for i in range(N)},open(R+'pose_all.json','w'))
