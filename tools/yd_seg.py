# the ground between buildings as flat pieces: what each piece is made of and its own color.  raw/yd/l_<i>_<j>.png (piece numbers), p_<i>_<j>.json (pieces: [kind, B, G, R]), h_<i>_<j>.npz (what stands there, from the scan)
# kinds: a asphalt  c concrete, stone  b brick  w wood, bark  g lawn  v planting  B blue court  G green court  s soil
import sys; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; import re,os; from scipy import ndimage as nd
cv2.setNumThreads(1)
def up(name,i,j,inter=cv2.INTER_LINEAR):
    D=scan(name,i,j); x0,y1=rc(i,j); r0=int(round((1180-y1)*4)); c0=int(round((x0+1400)*4)); n=N//2; o=np.full((n,n),np.nan,np.float32); a,b=max(r0,0),min(r0+n,D.shape[0]); c,d=max(c0,0),min(c0+n,D.shape[1]); o[a-r0:b-r0,c-c0:d-c0]=D[a:b,c:d]; return o
def dtm(i,j): # smooth ground, for where no shot reached the ground
    D=scan('dtm',i,j); x0,y1=rc(i,j); r0=int(round(1180-y1)); c0=int(round(x0+1400)); a=np.clip(np.arange(r0,r0+216),0,D.shape[0]-1); b=np.clip(np.arange(c0,c0+216),0,D.shape[1]-1); q=np.asarray(D[a][:,b],np.float32); return cv2.resize(q,(N//2,N//2),interpolation=cv2.INTER_LINEAR)
def big(a): return cv2.resize(a.astype(np.float32),(N,N),interpolation=cv2.INTER_LINEAR)
LL=None
def lots(i,j):
    global LL
    if LL is None: import pickle; LL=[shapely.from_wkb(b) for _,b in pickle.load(open(R+'yd/lots.pkl','rb'))]
    x0,y1=rc(i,j); bx=shapely.box(x0,y1-216,x0+216,y1); m=np.zeros((N,N),np.int32)
    for k,g in enumerate(LL):
        if g.intersects(bx):
            for q in getattr(g,'geoms',[g]):
                if q.geom_type=='Polygon': cv2.fillPoly(m,[px(q.exterior.coords,i,j)],k+1,cv2.LINE_8,4)
    return m
def one(a,dbg=False):
    i,j=a; A=cv2.imread(f'{R}yd/b_{i}_{j}.png').astype(np.float32); s=cv2.imread(f'{R}yd/s_{i}_{j}.png',0).astype(np.float32)/255; C=street(i,j); F=foot(i,j)>0; has=A.sum(2)>6; Y=(C==0)&~F&has
    if Y.sum()<200: return None
    rd=(C==1)&(s<.05)&has; sp=A.max(2)-A.min(2); mr=float(np.median(A.mean(2)[rd&(sp<40)])) if (rd&(sp<40)).sum()>2000 else 112.; w=np.median(A[rd&(sp<40)],0) if (rd&(sp<40)).sum()>2000 else np.float32([128,140,138]); wb=w.mean()/w; E=np.clip(A*wb,1,255)   # street asphalt is grey
    d,g_=up('dsm',i,j),up('gnd',i,j); q_=dtm(i,j); g_=np.where(np.isfinite(g_)&(g_<500)&(np.abs(g_-q_)<1.5),g_,q_); d=np.where(np.isfinite(d)&(d<900),d,g_); h0=np.nan_to_num(d-g_); l_=up('last',i,j); l0=np.where(np.isfinite(l_)&(l_>-500),l_-g_,h0); h=big(h0)
    l=cv2.GaussianBlur(E,(0,0),.9).sum(2)/3+1; sm=cv2.bilateralFilter(cv2.medianBlur(E.astype(np.uint8),5),9,22,4).astype(np.float32); dk=cv2.medianBlur(E.astype(np.uint8),9).astype(np.float32); sm=sm*(1-s[...,None])+cv2.GaussianBlur(dk,(0,0),2)*s[...,None]
    t=sm.sum(2)/3+1; ex=(2*sm[...,1]-sm[...,0]-sm[...,2])/t/3; rb=(sm[...,2]-sm[...,0])/t; lg=np.log(l); tx=np.sqrt(np.maximum(cv2.blur(lg*lg,(11,11))-cv2.blur(lg,(11,11))**2,0)); exb=cv2.GaussianBlur(ex,(0,0),3); txb=cv2.GaussianBlur(tx,(0,0),4)
    rough=big(cv2.blur((np.abs(h0-l0)>.35).astype(np.float32),(5,5))); veg=(exb>.045+.03*s)|((h>1.6)&(rough>.4)&(exb>.005)); veg&=Y
    tree=veg&(h>1.7); lawn=veg&~tree&(txb<.13)&(h<.6)&(exb>.05); plant=veg&~lawn
    op=lambda m,k:cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))>0; cl=lambda m,k:cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))>0
    lawn=op(cl(lawn,9),17)&Y; plant=op(cl(plant,15),11)&Y&~lawn
    stand=op((h>.55)&~F,5)&Y   # cars, sheds, walls: the ground under them comes from beside them
    G=Y&~plant&~lawn; use=G&~stand&~cv2.dilate((tree|(h>2.5)).astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
    use&=(s<.06)|(s>.94)
    if use.sum()<300: use=G
    lab=cv2.cvtColor(np.clip(sm,0,255).astype(np.uint8),cv2.COLOR_BGR2LAB).astype(np.float32); sh=s>.5; E8=E.copy()
    # the shade has a cast of its own: its paving is brought to the tone of sunlit paving
    lt=use&~sh; sd=use&sh; ref=np.median(lab[lt],0) if lt.sum()>1500 else np.float32([135,128,128]); ref[1:]=128+np.clip(ref[1:]-128,-3,3); far=cv2.resize(cv2.blur(cv2.resize((lab*sd[...,None]),(216,216),interpolation=cv2.INTER_AREA),(41,41)),(N,N)); cnt=cv2.resize(cv2.blur(cv2.resize(sd.astype(np.float32),(216,216),interpolation=cv2.INTER_AREA),(41,41)),(N,N)); m_=far/np.maximum(cnt,1e-3)[...,None]
    off=np.where(cnt[...,None]>.004,ref-m_,0); off[...,0]=np.clip(off[...,0],-60,60)*.75; lab+=off*s[...,None]; lab[...,1:]=128+(lab[...,1:]-128)*(1-.45*s[...,None]); E=cv2.cvtColor(np.clip(lab,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR).astype(np.float32)
    W_=np.float32([.55,1.5,1.5]); V=(lab*W_)[use]
    L=np.zeros((N,N),np.int32); P=[]
    if len(V)>300:
        K=min(9,2+len(V)//4000); cv2.setRNGSeed(3); q=V[np.random.default_rng(1).permutation(len(V))[:9000]]; _,_,ce=cv2.kmeans(q,K,None,(3,40,.2),3,cv2.KMEANS_PP_CENTERS)
        # join centers that look the same
        ce=list(ce)
        while len(ce)>1:
            D=[(np.linalg.norm(ce[a_]-ce[b_]),a_,b_) for a_ in range(len(ce)) for b_ in range(a_)]; m=min(D)
            if m[0]>9: break
            ce[m[2]]=(ce[m[1]]+ce[m[2]])/2; ce.pop(m[1])
        ce=np.float32(ce); best=np.full((N,N),-1,np.float32); who=np.zeros((N,N),np.int32); ds=((lab*W_)[:,:,None]-ce)**2; raw=ds.sum(3).argmin(2); sg=3.2
        for k in range(len(ce)):
            z=cv2.GaussianBlur(((raw==k)&use).astype(np.float32),(0,0),sg)+.03*cv2.GaussianBlur(((raw==k)&use).astype(np.float32),(0,0),22); m=z>best; best[m]=z[m]; who[m]=k
        # pieces under 2.5 m2 go to their neighbors
        keep=np.zeros((N,N),bool)
        for k in range(len(ce)):
            n,lb,st,_=cv2.connectedComponentsWithStats(((who==k)&G).astype(np.uint8),connectivity=4); ok=st[:,4]>=160; ok[0]=False; keep|=ok[lb]
        if keep.any(): ix=nd.distance_transform_edt(~keep,return_distances=False,return_indices=True); who=who[ix[0],ix[1]]
        # a yard has one floor, sometimes two: pieces are taken lot by lot; wide open ground (squares, parks, school yards) keeps its own pattern
        LT=lots(i,j); n0,lb0,st0,_=cv2.connectedComponentsWithStats(G.astype(np.uint8),connectivity=4); wide=st0[:,4]*PX*PX>1500; U=(LT.astype(np.int64)*100000+lb0)*G; ids,inv=np.unique(U,return_inverse=True); inv=inv.reshape(N,N); bb=nd.find_objects(inv+1)
        for q,sl in zip(ids,bb):
            if q==0 or sl is None: continue
            sl=tuple(slice(max(0,z.start-1),z.stop+1) for z in sl); m=U[sl]==q; ar=int(m.sum())
            if ar<12: continue
            big_=wide[int(q%100000)] and ar*PX*PX>220; w_=np.bincount(who[sl][m&use[sl]],minlength=len(ce)) if (m&use[sl]).sum()>30 else np.bincount(who[sl][m],minlength=len(ce)); od=np.argsort(-w_); sel=[od[0]]
            for z in od[1:]:
                if w_[z]>(.05 if big_ else .3)*w_.sum() and w_[z]*PX*PX>(18 if big_ else 16) and min(np.linalg.norm(ce[z]-ce[y]) for y in sel)>(12 if big_ else 18): sel.append(z)
                if len(sel)>=(6 if big_ else 2): break
            M=np.stack([cv2.GaussianBlur(((who[sl]==z)&m).astype(np.float32),(0,0),3.5 if big_ else 7) for z in sel]); M[0]+=1e-4; wh=M.argmax(0)
            for c_,z in enumerate(sel):
                y=(wh==c_)&m; n,lb,st,_=cv2.connectedComponentsWithStats(y.astype(np.uint8),connectivity=8)
                for c in range(1,n):
                    if c_ and st[c,4]*PX*PX<(20 if big_ else 16): wh[lb==c]=0
            for c_,z in enumerate(sel):
                y=(wh==c_)&m
                if not y.any(): continue
                u=y&use[sl]&(who[sl]==z); lit=u&(s[sl]<.1); v=lit if lit.sum()>max(60,.08*y.sum()) else u if u.sum()>30 else y; P.append([0,*np.median(E[sl][v],0),int(y.sum()),float(s[sl][y].mean()),float(txb[sl][v].mean())]); L[sl][y]=len(P)
    for m,k in((plant,'v'),(lawn,'g')):
        n,lb,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8),connectivity=4)
        for c in range(1,n):
            x,y,w_,h_,ar=st[c]; sl=np.s_[y:y+h_,x:x+w_]; q=lb[sl]==c; P.append([k,*np.median(E[sl][q],0),int(ar),0,0]); L[sl][q]=len(P)
    n,lb,st,_=cv2.connectedComponentsWithStats((Y|(C>0)).astype(np.uint8),connectivity=4)
    for c in range(1,n):
        x,y,w_,h_,ar=st[c]
        if ar*PX*PX>70: continue
        sl=np.s_[y:y+h_,x:x+w_]; m=(lb[sl]==c)&(L[sl]>0)
        if not m.any() or (plant|lawn)[sl][m].mean()>.3: continue
        v=float(np.clip(np.median(E[sl][m].mean(1)),92,160)); P.append([0,v*.985,v,v*1.01,int(ar),0,0]); L[sl][m]=len(P)
    for p in P:
        if p[0]: continue
        b,g,r=p[1:4]; m=(b+g+r)/3; sat=(max(b,g,r)-min(b,g,r))/m; sh=p[5]
        if sh>.6: sat*=.5; 
        if sat>.3 and b>r*1.2 and b>=g*.95: k='B'
        elif sat>.28 and g>r*1.15 and g>b: k='G'
        elif r>g*1.16 and r>b*1.25 and sat>.24 and m<165: k='b'
        elif r>b*1.22 and m<mr*.95: k='s'
        elif m<mr*.97: k='a'
        else: k='c'
        p[0]=k
    cv2.imwrite(f'{R}yd/l_{i}_{j}.png',L.astype(np.uint16)); json.dump([[p[0]]+[round(float(v),2) for v in p[1:]] for p in P],open(f'{R}yd/p_{i}_{j}.json','w')); np.savez_compressed(f'{R}yd/h_{i}_{j}.npz',h=h0.astype(np.float16),l=l0.astype(np.float16),tree=np.packbits(tree),plant=np.packbits(plant))
    if dbg:
        o=np.full((N,N,3),235,np.uint8); pal=np.array([[235,235,235]]+[({'v':(40,90,50),'g':(70,160,80)}.get(p[0]) or p[1:4]) for p in P],np.float32); o=pal[L]; o[C==1]=(90,90,90); o[C==2]=(170,170,170); cv2.imwrite(f'/tmp/s/seg{i}_{j}.jpg',np.hstack([cv2.resize(np.where(Y[...,None],E,E*.3+150)[64:1664,64:1664].astype(np.uint8),(1000,1000),interpolation=cv2.INTER_AREA),cv2.resize(o[64:1664,64:1664].astype(np.uint8),(1000,1000),interpolation=cv2.INTER_AREA)]),[1,90])
    return i,j,len(P)
if __name__=='__main__':
    from multiprocessing import Pool; from yd_alb import ALL
    if sys.argv[1]=='all':
        with Pool(4) as P:
            for r in P.imap_unordered(one,ALL): print(r,flush=True)
    else:
        for a in sys.argv[1:]: print(one(tuple(map(int,a.split('_'))),True))
