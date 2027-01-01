# the real surface of each modelled front: photos of it laid straight over the model (every point read where the camera saw it, bays and awnings included), cars, trees and people taken out, evened light
# -> raw/skin/<front>.npz-like pair: <front>_a.webp (street level) <front>_b.webp (above); alpha 255 seen, 128 filled in, 0 nothing
import os; [os.environ.setdefault(k,"1") for k in("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")]
import sys,json,math,cv2,numpy as np,gzip,base64; sys.path.insert(0,'/home/user/sf/tools'); import fr_spec as F; from fr_spec import R,lin,lum
cv2.setNumThreads(1); OUT=R+'skin/'; os.makedirs(OUT,exist_ok=True); ZS=5.6; PA,PB=40,20; HID=(1,2,4,5,6,10); LW=np.array([.2126,.7152,.0722])
def fronts():
    j=json.load(open('/home/user/sf/site/data/fronts.json')); return json.loads(gzip.decompress(base64.b64decode(j['z'])))
def key(f): return 2486 if f['k']=='1305s' else int(f['k'])
def srgb(l): l=np.clip(l,0,1); return np.where(l<.0031308,l*12.92,1.055*l**(1/2.4)-.055)*255
def margin(f,x,m=1.2):
    # signs and awnings were measured on another picture and can end up to a metre short: their depth reaches on, at most half way to the neighbour
    nb=[q for q in f['x'] if q is not x and q[0] in('aw','sign') and min(q[4],x[4])-max(q[3],x[3])>.1]; return [max(0,min([m]+[g for g in G_])) for G_ in ([(x[1]-q[2])/2 for q in nb if q[1]<x[1]],[(q[1]-x[2])/2 for q in nb if q[2]>x[2]])]
def depth(f,U,Z):
    # how far out of the wall plane the model stands at each point
    D=np.zeros((len(Z),len(U)),np.float32); r=lambda u0,u1,z0,z1:(slice(*np.searchsorted(Z,(z0,z1))),slice(*np.searchsorted(U,(u0,u1))))
    rv=f.get('w',{}).get('r',.2)
    for a,b,c,d,*_ in f.get('W',[]): D[r(a/100,b/100,c/100,d/100)]=-rv
    for k,u0,u1,z0,z1,*o in f['g']: D[r(u0,u1,z0-.6,z1)]=-(.12 if k=='s' else (o[0] if o else {}).get('r',.2) if k!='r' else .22)
    for u0,u1,k,o in f['co']:
        if k!='b': continue
        d,ch=o.get('d',.8),o.get('ch',.5); s=r(u0,u1,o['z0'],o['z1']); u=U[s[1]]; D[s]=np.minimum(d,np.minimum(u-u0,u1-u)/max(ch,.02)*d)[None]
    T=np.zeros_like(D)
    for x in f['x']:
        if x[0]=='aw':
            u0,u1,z0,z1,d=x[1:6]; ml,mr=margin(f,x); u0-=ml; u1+=mr; o=x[8] if len(x)>8 and isinstance(x[8],dict) else {}; zf=z0+o.get('v',.28); s=r(u0,u1,z0,z1); z=Z[s[0]]; D[s]=np.where(z<zf,d,d*np.clip((z1-z)/max(z1-zf,.05),0,1))[:,None]; T[s]=1
        elif x[0]=='sign': ml,mr=margin(f,x); s=r(x[1]-ml,x[2]+mr,x[3],x[4]); D[s]=np.maximum(D[s],x[5]); T[s]=1
        elif x[0]=='crown' and x[4]!='cap': s=r(x[1],x[2],x[3]-.45*x[5],x[3]+.3); D[s]=.7*x[5]
        elif x[0]=='run': h=x[4]; s=r(x[2],x[3],x[1]+h[0][1],x[1]+h[-1][1]); D[s]=np.maximum(D[s],max(q[0] for q in h)*.6)
    return D,T
def align(f,i,P,L,z0,top,d0):
    # the pictures checked against each other: how far each patch of wall truly lies behind the model's plane, and how far each picture is off
    q=10; lo,hi=-.6,top+.35; w,h=max(4,round(L*q)),max(4,round((hi-lo)*q)); U=(np.arange(w)+.5)/q; Z=lo+(np.arange(h)+.5)/q; n=len(P); off=np.zeros((n,2)); E=np.zeros((h,w),np.float32)
    if n<2: return U,Z,E,off
    D,_=depth(f,U,Z); uu,zz=np.meshgrid(U,Z+z0); I=[]
    for p in P:
        g=cv2.blur(np.log(p.im@np.float32(LW)*(1/255)+.03).astype(np.float32),(5,5)); m=np.isin(p.m,HID); m=cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)); I.append((g,cv2.resize(m,(p.w,p.h),interpolation=cv2.INTER_NEAREST).astype(np.float32)))
    def warp(j,e):
        p=P[j]; k=(p.oc-(d0+D-e))/p.oc; u=p.uc+(uu-p.du-off[j,0]-p.uc)/k; z=p.zc+(zz-off[j,1]-p.zc)/k; x,y=((u-p.u0)/.02).astype(np.float32),((p.z1-z)/.02).astype(np.float32); a=cv2.remap(I[j][0],x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); m=(cv2.remap(I[j][1],x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=1.)<.3)&(np.abs(uu-p.uc)/p.oc<1.8)
        m=m.astype(np.float32); bl=lambda v:cv2.blur(v,(13,13)); a=a-bl(a*m)/np.maximum(bl(m),.05); return np.clip(a,-1.2,1.2)*m,m
    pr=[(a,b) for a in range(n) for b in range(a+1,n)]
    def ncc(A,B,win):
        x=cv2.boxFilter(A[0]*B[0],-1,win,normalize=False); y=cv2.boxFilter(A[0]**2*B[1],-1,win,normalize=False); v=cv2.boxFilter(B[0]**2*A[1],-1,win,normalize=False); c=cv2.boxFilter(A[1]*B[1],-1,win,normalize=False); return x/np.sqrt(np.maximum(y*v,1e-3)),(c>win[0]*win[1]*.35)&(y>.004*c)&(v>.004*c)
    def shift():
        W=[warp(j,E) for j in range(n)]; dn=[p.oc+2*abs(p.uc-(p.a+p.e)/2) for p in P]; todo=sorted(range(n),key=lambda j:dn[j]); done=[todo.pop(0)]; mv=np.zeros((n,2)); R=8
        while todo:
            sc=[(max((float((W[j][1]*W[t][1]).sum()) for t in done)),j) for j in todo]; _,j=max(sc); todo.remove(j); A=np.zeros((h,w),np.float32); M=A.copy()
            for t in done: sh=np.float32([[1,0,mv[t,0]*q],[0,1,mv[t,1]*q]]); a=cv2.warpAffine(W[t][0],sh,(w,h)); m=cv2.warpAffine(W[t][1],sh,(w,h)); A+=a*(M<.5); M=np.maximum(M,m)
            b,m=W[j]; best=(-9,0,0); c0=None
            for dz in range(-5,6):
                for du in range(-R,R+1):
                    ya,yb=slice(max(0,dz),h+min(0,dz)),slice(max(0,-dz),h+min(0,-dz)); xa,xb=slice(max(0,du),w+min(0,du)),slice(max(0,-du),w+min(0,-du)); mm=M[ya,xa]*m[yb,xb]
                    if mm.sum()<300: continue
                    x=A[ya,xa]*b[yb,xb]; c=float(x.sum()/np.sqrt(max(1e-6,(A[ya,xa]**2*m[yb,xb]).sum()*(b[yb,xb]**2*M[ya,xa]).sum()))); 
                    if du==dz==0: c0=c
                    c-=.004*(abs(du)+abs(dz))
                    if c>best[0]: best=(c,du,dz)
            if best[0]>.25 and (c0 is None or best[0]>c0+.03): mv[j]=best[1]/q,best[2]/q
            done.append(j)
        return mv
    es=np.r_[np.arange(-1.2,0,.3),np.arange(0,5.1,.3)]
    for it in range(2):
        if it or n>1:
            far=[(a,b) for a,b in pr if abs(P[a].uc-P[b].uc)>1.2]
            if far:
                gl=float(np.clip(f.get('gz') or 4.2,2.6,6.5)); bands=[(Z<gl),(Z>=gl)]; V=np.zeros((len(es),2)); N_=np.zeros(2)     # ground floor and the floors above, each one flat distance, so that straight lines stay straight
                for t,e in enumerate(es):
                    W=[warp(j,e) for j in range(n)]
                    for q_,bm in enumerate(bands):
                        if bm.sum()<8: continue
                        c=k=0.
                        for a,b in far:
                            A,B=W[a],W[b]; m=A[1][bm]*B[1][bm]
                            if m.sum()<350: continue
                            c+=float((A[0][bm]*B[0][bm]).sum()/np.sqrt(max(1e-6,float((A[0][bm]**2*m).sum())*float((B[0][bm]**2*m).sum()))))*float(m.sum())**.5; k+=float(m.sum())**.5
                        V[t,q_]=c/k if k else 0; N_[q_]=max(N_[q_],k)
                z=int(np.argmin(np.abs(es))); E=np.zeros((h,w),np.float32); T_=[]
                for q_,bm in enumerate(bands):
                    v=V[:,q_]-.012*np.abs(es); t=int(v.argmax()); T_.append((round(float(es[t]),1),V[z,q_].round(2),V[t,q_].round(2)))
                    if N_[q_] and V[t,q_]>.2 and V[t,q_]>V[z,q_]+.05: E[bm]=es[t]
                if os.environ.get('DBG'): print('   bands',gl,T_)
        off+=shift()
    return U,Z,E,off
def compose(f,i,T=None):
    s=F.spec(i)
    if not s: return None
    P=s['P']; L=math.dist(f['a'],f['e']); z0=f['z0']; top=min(f['top'],42.); gn=s['gn']; d0=f['d']; LV=[]; gz=f.get('gz') or 0
    G=[cv2.imread(R+f'rc2/{i}_{p.s}_{p.k}_g.jpg') for p in P]; zg=F.G[i]['g1']+6.5; hx=lambda c:lin(np.array([int(c[k:k+2],16) for k in(1,3,5)])); wall=[[[],[]] for _ in P]
    ONE=[[x[1],x[2],x[3],x[4]] for x in f['x'] if x[0] in('sign','aw') and x[2]-x[1]<16]+[[q[0],q[1],q[2]-z0,q[3]-z0] for q in s['by'][F.T] if q[4]>.3 and q[1]-q[0]<14]+[[g[1],g[2],g[3],g[4]] for g in f['g'] if g[2]-g[1]<4.5]
    ONE.sort(); k=0
    while k<len(ONE):     # words of one sign, and one sign seen twice, belong together
        m=next((n for n in range(len(ONE)) if n!=k and min(ONE[k][3],ONE[n][3])-max(ONE[k][2],ONE[n][2])>.3*min(ONE[k][3]-ONE[k][2],ONE[n][3]-ONE[n][2]) and max(ONE[k][0],ONE[n][0])-min(ONE[k][1],ONE[n][1])<.7 and max(ONE[k][1],ONE[n][1])-min(ONE[k][0],ONE[n][0])<13),None)
        if m is None: k+=1; continue
        a_,b_=ONE[k],ONE[m]; ONE=[q for n,q in enumerate(ONE) if n not in(k,m)]+[[min(a_[0],b_[0]),max(a_[1],b_[1]),min(a_[2],b_[2]),max(a_[3],b_[3])]]; k=0
    AU,AZ,AE,AO=align(f,i,P,L,z0,top,d0)
    if os.environ.get('DBG'): print(f['k'],'E',np.percentile(AE,(5,50,95)).round(2),'off',AO.round(2).tolist())
    for lo,hi,ppm in((-.6,min(ZS+.15,top+.1),PA),(ZS-.15,top+.35,PB)):
        if hi-lo<.3: LV.append(None); continue
        w,h=max(4,round(L*ppm)),max(4,round((hi-lo)*ppm)); U=(np.arange(w)+.5)*L/w; Z=lo+(np.arange(h)+.5)*(hi-lo)/h; D,_=depth(f,U,Z); flat=np.abs(D)<.03; D=cv2.blur(D,(3,3))-cv2.remap(AE,*np.meshgrid((U*10-.5).astype(np.float32),((Z+.6)*10-.5).astype(np.float32)),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); uu,zz=np.meshgrid(U,Z+z0); S=[]; up=np.repeat((Z>=gz)[:,None],w,1)
        for j,p in enumerate(P):
            k=(p.oc-(d0+D))/p.oc; u=p.uc+(uu-p.du-AO[j,0]-p.uc)/k; z=p.zc+(zz-AO[j,1]-p.zc)/k; x2=((u-p.u0)/.02).astype(np.float32); y2=((p.z1-z)/.02).astype(np.float32); ins=(x2>2)&(x2<p.w-3)&(y2>2)&(y2<p.h-3)
            if ins.mean()<.01: S.append(None); continue
            g=G[j] if ppm==PA else None
            if g is not None: x,y=((u-p.u0)/.0125).astype(np.float32),((zg-z)/.0125).astype(np.float32); src=g[...,::-1]
            else: x,y=x2,y2; src=p.im
            sc=(1/ppm)/(.0125 if g is not None else .02)
            if sc>1.4: q=int(round(sc)); src=cv2.blur(src,(q,q))
            a=lin(cv2.remap(src,x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)).astype(np.float32)*np.float32(gn[j]); m=np.isin(p.m,HID+(7,)); zr=p.z1-(np.arange(p.m.shape[0])+.5)*.08; m&=~((p.m==10)&(zr>F.G[i]['g1']+2.4)[:,None]); m=cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8))
            hid=cv2.remap(m.astype(np.float32),x2/4,y2/4,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=1.); ob=np.abs(uu-p.uc)/p.oc; mid=np.clip((np.minimum(uu-p.a,p.e-uu)+.6)/1.2,-1,1); bad=(hid>.35)|~ins|(ob>1.75)
            sco=1.-.35*ob-.03*p.oc+.3*mid-.25*p.k-3*(hid>.35); sco=np.where(ob>1.75,-3.,sco); S.append((np.where(ins,cv2.blur(sco.astype(np.float32),(ppm//4|1,ppm//4|1))-3*(hid>.35),-9.).astype(np.float32),a)); V=flat&~bad
            for q,mm in enumerate((V&up,V&~up)):
                if mm.any(): wall[j][q].append(a[mm][::max(1,int(mm.sum()//6000))]*1.)
        # a sign, a shopfront or a door comes from one picture, so that no lettering is cut in two
        for bx in ONE:
            # the box was drawn on another picture and can be a metre off, so a sign takes a wide margin, up to half way to its neighbour
            ml=mr=.3
            if bx[3]>2.7 and bx[1]-bx[0]>1.2:
                nb=[q for q in ONE if q is not bx and q[3]>2.7 and min(q[3],bx[3])-max(q[2],bx[2])>.15]; ml=max(.1,min([1.2]+[(bx[0]-q[1])/2 for q in nb if q[0]<bx[0]])); mr=max(.1,min([1.2]+[(q[0]-bx[1])/2 for q in nb if q[1]>bx[1]]))
            y0,y1=np.searchsorted(Z,(bx[2]-(.12 if ml<.35 else .3),bx[3]+(.12 if ml<.35 else .3))); x0,x1=np.searchsorted(U,(bx[0]-ml,bx[1]+mr))
            if y1-y0<3 or x1-x0<3: continue
            q=[(-9. if v is None else float((v[0][y0:y1:2,x0:x1:2]>-2.2).mean()*3+np.clip(v[0][y0:y1:2,x0:x1:2],-1,2).mean())) for v in S]; j=int(np.argmax(q))
            if q[j]>-8:
                S[j][0][y0:y1,x0:x1]+=np.where(S[j][0][y0:y1,x0:x1]>-2.2,1.5,0)
                o_=S[j][0][y0:y1,x0:x1]>-2.2
                if o_.mean()>.6: [v[0].__setitem__((slice(y0,y1),slice(x0,x1)),np.where(o_,-9.,v[0][y0:y1,x0:x1])) for n,v in enumerate(S) if v is not None and n!=j]
        LV.append([S,(lo,hi),D,U,Z])
    # each picture on its own: the wall in it gets the wall color of the model
    gg=[None]*len(P)
    for j in range(len(P)):
        ac=[]
        for q,c in enumerate((f['m'][1],f['gm'][1] if gz and 'gm' in f else None)):
            px=np.concatenate(wall[j][q]) if wall[j][q] else np.zeros((0,3))
            if c and len(px)>700:
                md=F.main_colour(px)
                if md is not None: ac.append((len(px),np.log(np.clip(hx(c)/np.maximum(md,2e-3),.25,5))))
        if ac: w=np.array([q[0] for q in ac],float); g=np.exp((np.array([q[1] for q in ac])*w[:,None]).sum(0)/w.sum()); l=lum(g); gg[j]=np.clip(l*(g/l)**.4,.35,3.4)
    K=[g for g in gg if g is not None]; df=np.exp(np.mean(np.log(K),0)) if K else np.ones(3); gg=[df if g is None else g for g in gg]; res=[]
    cor=weld(LV,gg,L)
    for lv,v in enumerate(LV):
        if v is None: res.append(None); continue
        S,zr,D,U,Z=v; J=[j for j in range(len(S)) if S[j] is not None]
        if not J: res.append(None); continue
        A=np.stack([S[j][0] for j in J]); b=A.argmax(0); ok=A.max(0)>-2.2; W=np.stack([cv2.blur((b==n).astype(np.float32),(5,5)) for n in range(len(J))])*(A>-2.2); W/=np.maximum(W.sum(0),1e-4); im=sum(W[n][...,None]*S[j][1]*cor(lv,j,b.shape) for n,j in enumerate(J)); res.append([im.astype(np.float32),ok,zr,D,U,Z])
    return s,res
def cut(K,Y):
    # which picture each spot comes from: seams run where the pictures agree, so words and windows stay whole (graph cut, one picture at a time)
    from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import maximum_flow,breadth_first_order
    n,h,w=K.shape; b=K.argmax(0); N=h*w; un=-np.clip(K,-6,9)*60; id_=np.arange(N).reshape(h,w); E=[((slice(0,h),slice(0,w-1)),(slice(0,h),slice(1,w))),((slice(0,h-1),slice(0,w)),(slice(1,h),slice(0,w)))]
    P,Q=(np.concatenate([id_[e[q]].ravel() for e in E]) for q in(0,1)); Yf=Y.reshape(n,N,3); uf=un.reshape(n,N); valid=(K>-5).reshape(n,N)
    def pair(a,c): return np.where(a==c,0,20+700*np.where(valid[a,P]&valid[c,P],np.abs(Yf[a,P]-Yf[c,P]).mean(-1),.12)+700*np.where(valid[a,Q]&valid[c,Q],np.abs(Yf[a,Q]-Yf[c,Q]).mean(-1),.12))
    lab=b.ravel().copy(); use=[j for j in range(n) if (lab==j).any()]; r=np.arange(N)
    if len(use)<2: return b
    for _ in range(2):
        old=lab.copy()
        for a in use:
            A=pair(lab[P],lab[Q]); B=pair(lab[P],a+0*P); C=pair(a+0*P,lab[Q])    # x=0 keeps, x=1 takes a
            # E = A + (C-A)x + (0-C)y + (B+C-A)(1-x)y
            t0=uf[lab,r].copy(); t1=uf[a,r].copy(); np.add.at(t1,P,C-A); np.add.at(t1,Q,-C); cap=np.maximum(B+C-A,0); m=np.minimum(t0,t1); t0-=m; t1-=m
            # x=1 sits on the source side: cutting source->p costs t0 (stays 0), cutting p->sink costs t1; the edge q->p is cut when q=1, p=0
            I=np.concatenate([np.full(N,N),r,Q]); J=np.concatenate([r,np.full(N,N+1),P]); V=np.concatenate([t0,t1,cap]); g=csr_matrix((np.round(V).astype(np.int32),(I,J)),(N+2,N+2)); g.sum_duplicates(); f=maximum_flow(g,N,N+1,method='dinic').flow; res=(g-f); res.data=np.maximum(res.data,0); res.eliminate_zeros(); o=breadth_first_order(res,N,return_predecessors=False); o=o[o<N]; lab[o]=a
        if (lab==old).all(): break
    return lab.reshape(h,w)
def weld(LV,gg,L):
    # one even light over the pictures of a front: slopes come from the pictures, steps at their seams go
    from scipy.sparse import coo_matrix,diags; from scipy.sparse.linalg import spsolve
    w=max(3,round(L*6)); n=len(gg); Y=[]; K=[]; H=[]
    for v in LV:
        if v is None: H.append(0); continue
        S,(lo,hi),*_=v; h=max(1,round((hi-lo)*6)); H.append(h); y=np.zeros((n,h,w,3),np.float32); k=np.full((n,h,w),-9.,np.float32)
        for j in range(n):
            if S[j] is None: continue
            ok=(S[j][0]>-2.2).astype(np.float32); c=cv2.resize(ok,(w,h),interpolation=cv2.INTER_AREA); q=cv2.resize(np.log(np.maximum(S[j][1],.003))*ok[...,None],(w,h),interpolation=cv2.INTER_AREA)/np.maximum(c,.01)[...,None]; y[j]=q.reshape(h,w,3)+np.log(gg[j]); k[j]=np.where(c>.5,cv2.resize(np.maximum(S[j][0],-3),(w,h),interpolation=cv2.INTER_AREA),-9.)
        Y.append(y); K.append(k)
    Y=np.concatenate(Y,1); K=np.concatenate(K,1); h=Y.shape[1]; b=cut(K,Y); ok=K.max(0)>-5; id_=np.arange(h*w).reshape(h,w); y0=np.take_along_axis(Y,b[None,...,None],0)[0]; c={}
    used=[j for j in range(n) if (ok&(b==j)).any()]
    if len(used)>1:
        I=[];J_=[];G_=[];wt=[]
        for dy,dx in((0,1),(1,0)):
            A=(slice(0,h-dy),slice(0,w-dx)); B=(slice(dy,h),slice(dx,w)); m=ok[A]&ok[B]; ba,bb=b[A],b[B]; g=np.zeros((*m.shape,3)); cn=np.zeros(m.shape)
            for src in(ba,bb):
                ya=np.take_along_axis(Y[(slice(None),*A)],src[None,...,None],0)[0]; yb=np.take_along_axis(Y[(slice(None),*B)],src[None,...,None],0)[0]; v=(np.take_along_axis(K[(slice(None),*A)],src[None],0)[0]>-5)&(np.take_along_axis(K[(slice(None),*B)],src[None],0)[0]>-5); g+=np.where(v[...,None],yb-ya,0); cn+=v
            g/=np.maximum(cn,1)[...,None]; q=m; I.append(id_[A][q]); J_.append(id_[B][q]); G_.append(g[q]); wt.append(np.where(cn[q]>0,1.,.15))
        I,J_,G_,wt=np.concatenate(I),np.concatenate(J_),np.concatenate(G_),np.concatenate(wt); N=h*w; e=len(I); r=np.arange(e); D=coo_matrix((np.r_[-np.ones(e),np.ones(e)],(np.r_[r,r],np.r_[I,J_])),(e,N)).tocsr(); lam=np.where(ok.ravel(),.004,1.); M=D.T@diags(wt)@D+diags(lam); x=spsolve(M.tocsc(),D.T@(wt[:,None]*G_)+lam[:,None]*y0.reshape(N,3)).reshape(h,w,3)
        for j in used:
            v=(K[j]>-5); d=np.where(v[...,None],x-Y[j],0).astype(np.float32); vv=v.astype(np.float32); sg=2.; d=cv2.GaussianBlur(d,(0,0),sg)/np.maximum(cv2.GaussianBlur(vv,(0,0),sg),.03)[...,None]; c[j]=np.clip(d,-1.6,1.6)
    off=np.cumsum([0]+H)
    for lv,v in enumerate(LV):
        if v is None: continue
        for j in range(n):
            if v[0][j] is not None: q=(b[off[lv]:off[lv+1]]==j).astype(np.float32); v[0][j][0][:]+=np.where(v[0][j][0]>-2.2,3*cv2.resize(q,(v[0][j][0].shape[1],v[0][j][0].shape[0]),interpolation=cv2.INTER_LINEAR),0)
    def cor(lv,j,sh):
        g=np.float32(gg[j])
        if j not in c: return g
        return np.exp(cv2.resize(c[j][off[lv]:off[lv+1]],(sh[1],sh[0]),interpolation=cv2.INTER_LINEAR))*g
    return cor
def tone(f,res):   # heavy shade is lifted a little, both levels by one common measure
    q=6; R_=[r for r in res if r is not None]
    if not R_: return
    L=math.dist(f['a'],f['e']); w=max(2,round(L*q)); lo=min(r[2][0] for r in R_); hi=max(r[2][1] for r in R_); h=max(2,round((hi-lo)*q)); Y=np.zeros((h,w),np.float32); K=np.zeros((h,w),np.float32); zc=lo+(np.arange(h)+.5)/q
    for r in R_:
        n=max(1,round((r[2][1]-r[2][0])*q)); k=r[1].astype(np.float32); y=np.log(np.maximum(r[0]@np.float32(LW),.004)).astype(np.float32); y=cv2.resize(y*k,(w,n),interpolation=cv2.INTER_AREA).reshape(n,w); k=cv2.resize(k,(w,n),interpolation=cv2.INTER_AREA).reshape(n,w); o=round((r[2][0]-lo)*q); n=min(n,h-o); Y[o:o+n]+=y[:n]; K[o:o+n]+=k[:n]
    b=cv2.GaussianBlur(Y,(0,0),1.3*q)/np.maximum(cv2.GaussianBlur(K,(0,0),1.3*q),.03); g=b[K>.5]
    if not len(g): return
    b=-.4*np.clip(b-np.median(g),-1.4,1.2)
    for r in R_:
        H,W=r[1].shape; ys=((r[2][0]+(np.arange(H)+.5)*(r[2][1]-r[2][0])/H-lo)*q-.5).astype(np.float32); xs=((np.arange(W)+.5)*w/W-.5).astype(np.float32); r[0]=r[0]*np.exp(cv2.remap(b.astype(np.float32),*np.meshgrid(xs,ys),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))[...,None]
def soft(x): return np.where(x<.75,x,.75+.25*np.tanh((x-.75)/.25))
def fill(net,rgb,ok,sc=1.):
    # only the hidden spots and what surrounds them go through the network
    import torch
    H,W=ok.shape; m=cv2.dilate((~ok).astype(np.uint8),np.ones((5,5),np.uint8)); out=rgb.copy(); q=max(1,int(20/sc)); n,lb,st,_=cv2.connectedComponentsWithStats(cv2.dilate(m,np.ones((q,q),np.uint8)))
    for c in range(1,n):
        x,y,w,h=st[c][:4]; M_=int(60/sc); x0,x1,y0,y1=max(0,x-M_),min(W,x+w+M_),max(0,y-M_),min(H,y+h+M_); a=out[y0:y1,x0:x1]; mm=m[y0:y1,x0:x1]
        if not mm.any(): continue
        if mm.sum()<2500 or cv2.distanceTransform(mm,cv2.DIST_L2,3).max()<6: k=(mm*(lb[y0:y1,x0:x1]==c)).astype(np.uint8); out[y0:y1,x0:x1]=cv2.inpaint(a.copy(),k,4,cv2.INPAINT_TELEA); continue    # wires and specks need no network
        h_,w_=a.shape[:2]; s=min(sc,640/max(h_,w_)); h,w=max(16,int(math.ceil(h_*s/8))*8),max(16,int(math.ceil(w_*s/8))*8); t=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA); k=(cv2.resize(mm.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)>.02).astype(np.float32); py,px=max(0,(64-h+7)//8*8),max(0,(64-w+7)//8*8); t=np.pad(t,((0,py),(0,px),(0,0)),'edge'); k=np.pad(k,((0,py),(0,px)))
        with torch.inference_mode(),torch.autocast('cpu',torch.bfloat16): o=net(torch.from_numpy(t).permute(2,0,1)[None].float()/255,torch.from_numpy(k)[None,None])[0].permute(1,2,0).float().numpy()
        o=cv2.resize((o[:h,:w]*255).clip(0,255).astype(np.float32),(w_,h_),interpolation=cv2.INTER_CUBIC); g=np.maximum(cv2.GaussianBlur(mm.astype(np.float32),(0,0),1.2),mm)[...,None]*(lb[y0:y1,x0:x1]==c)[...,None]; out[y0:y1,x0:x1]=np.clip(a*(1-g)+o*g,0,255).astype(np.uint8)
    return out
def bake(f,net):
    i=key(f); c=compose(f,i)
    if c is None: return 'none'
    s,res=c; ar=sum(r[1].size/(PA if q==0 else PB)**2 for q,r in enumerate(res) if r) or 1e9; seen=sum(r[1].sum()/(PA if q==0 else PB)**2 for q,r in enumerate(res) if r)/ar
    if seen<.5: return 'hidden'
    if all(float(np.percentile(p.im[::9,::9].max(-1),90))<38 for p in s['P']): return 'dark'
    tone(f,res); info={}; q=np.concatenate([r[0][r[1]][::37]@np.float32(LW) for r in res if r and r[1].any()]); hi=float(np.percentile(q,96)); ex=min(1.9,.5/hi) if hi<.5 else max(.6,.85/hi) if hi>.85 else 1.
    for r in res:
        if r: r[0]=r[0]*ex
    for r,n in zip(res,'ab'):
        if r is None: continue
        im,ok,(lo,hi),D,U,Z=r
        if ok.mean()<(.55 if n=='b' else .42): continue
        a=srgb(soft(im)).astype(np.uint8)
        if np.median(a[ok].max(-1))<16: continue
        a[~ok]=0; g=fill(net,a,ok,.5 if n=='a' else .8) if net else a; al=np.where(ok,255,128).astype(np.uint8); al=cv2.blur(al,(5,5)); o=np.dstack([g[...,::-1],al])[::-1]; cv2.imwrite(OUT+f"{f['k']}_{n}.webp",o,[cv2.IMWRITE_WEBP_QUALITY,93]); info[n]=[round(lo,3),round(hi,3),round(float(ok.mean()),2)]
    json.dump(info,open(OUT+f"{f['k']}.json",'w')); return 'ok'
if __name__=='__main__':
    # fr_skin.py <front ids>  or  fr_skin.py all k/n  (nearest to cx,cy first; the finished ones are left alone)
    import lama,torch,time; torch.set_num_threads(int(os.environ.get('TT','1'))); net=lama.net(); FR=[f for f in fronts() if not f.get('est')]
    if sys.argv[1]=='all':
        k,n=map(int,sys.argv[2].split('/')); cx,cy=map(float,os.environ.get('CXY','-915,170').split(',')); rad=float(os.environ.get('RAD','1e9')); ds=lambda f:math.hypot((f['a'][0]+f['e'][0])/2-cx,(f['a'][1]+f['e'][1])/2-cy); J=[f for f in sorted(FR,key=ds) if ds(f)<rad][k::n]
    else: J=[f for f in FR if f['k'] in sys.argv[1:]]
    t=time.time(); c={}
    for m,f in enumerate(J):
        if sys.argv[1]=='all' and os.path.exists(OUT+f"{f['k']}.done"): continue
        try: r=bake(f,net)
        except Exception as e: r='err'; print(f['k'],repr(e)[:160],flush=True)
        open(OUT+f"{f['k']}.done",'w').write(r); c[r]=c.get(r,0)+1
        if m%20==0: print(m,len(J),c,round(time.time()-t),flush=True)
    print('end',c,round(time.time()-t))
