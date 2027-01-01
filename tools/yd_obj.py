# what stands in the yards and lots, from the 2023 scan: parked cars, fences on the lot lines, sheds, decks, walls and boxes -> raw/yd/o_<i>_<j>.json
#   cars [x,y,angle,kind]   fences [x0,y0,x1,y1,height,measured 0/1]   boxes [x,y,l,w,angle,h,touches a house 0/1,ground kind]
import sys; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; import math,pickle,os; from scipy import ndimage as nd; from scipy.spatial import cKDTree
cv2.setNumThreads(1); n=N//2; LL=None
def rect(m): # mask -> center, long, short, angle (math, y up)
    p=np.argwhere(m)[:,::-1].astype(np.float32); (cx,cy),(w,h),a=cv2.minAreaRect(p); w+=1; h+=1; a=math.radians(a)
    if h>w: w,h=h,w; a+=math.pi/2
    return cx+.5,cy+.5,w*.25,h*.25,(-a)%math.pi,len(p)/(w*h)
def one(t):
    global LL
    i,j=t; f=f'{R}yd/h_{i}_{j}.npz'
    if not os.path.exists(f): return i,j,0
    if LL is None: LL=[shapely.from_wkb(b) for _,b in pickle.load(open(R+'yd/lots.pkl','rb'))]
    z=np.load(f); h=z['h'].astype(np.float32); l=z['l'].astype(np.float32); un=lambda k:np.unpackbits(z[k])[:N*N].reshape(N,N)[::2,::2]>0; tree,plant=un('tree'),un('plant'); L=cv2.imread(f'{R}yd/l_{i}_{j}.png',-1)[::2,::2].astype(int); P=json.load(open(f'{R}yd/p_{i}_{j}.json')); K=np.array(['.']+[p[0] for p in P])[L]; F=foot(i,j)[::2,::2]>0; C=street(i,j)[::2,::2]
    x0,y1=rc(i,j); W=lambda u,v:(round(x0+u*.25,2),round(y1-v*.25,2)); own=lambda x,y:-1400+200*i<=x<-1200+200*i and -1050+200*j<=y<-850+200*j
    Y=L>0; veg=tree|plant|(np.abs(h-l)>.5); F1=cv2.dilate(F.astype(np.uint8),np.ones((3,3),np.uint8))>0; cars=[]; cm=np.zeros((n,n),np.uint8); op=lambda m,k:cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((k,k),np.uint8))
    ar=np.array([0]+[p[4] for p in P])[L]*PX*PX; can=Y&np.isin(K,list('acs'))&(ar>45)&~F1
    b=op((h>.6)&(h<2.7)&~tree&can,3); q,lb,st,_=cv2.connectedComponentsWithStats(b,connectivity=4)
    def put(cx,cy,a,m,hh): cars.append([*W(cx,cy),round(a,2),0 if hh<1.6 else 1 if hh<2.02 else 2]); cv2.ellipse(cm,(int(cx),int(cy)),(11,6),-math.degrees(a),0,360,1,-1)
    for c in range(1,q):
        x,y,w,e,A=st[c]; A*=.0625
        if A<4.5 or A>420: continue
        s=np.s_[y:y+e,x:x+w]; m=lb[s]==c; cx,cy,ln,wd,a,fl=rect(m); hh=float(np.percentile(h[s][m],93))
        if 3.5<ln<5.8 and 1.45<wd<2.4 and fl>.66 and 1.2<hh<2.5: put(x+cx,y+cy,a,m,hh); continue
        if A<9: continue
        t_=((h[s]>1.12)&m).astype(np.uint8); q2,l2,s2,_=cv2.connectedComponentsWithStats(t_,connectivity=4); G=[]   # a row of cars touching each other: the cabins stand apart
        for k in range(1,q2):
            if not 1.6<s2[k,4]*.0625<8.5: continue
            m2=l2==k; u,v,lo,sh,a2,f2=rect(m2); hh=float(np.percentile(h[s][m2],90))
            if 1.5<lo<5 and 1<sh<2.1 and f2>.66 and 1.2<hh<2.4: G.append((u,v,a2,lo/sh,hh,m2))
        if not G or sum(g[5].sum() for g in G)*.0625<.28*A: continue
        vv=sum(g[3]*np.exp(2j*g[2]) for g in G if g[3]>1.3) if any(g[3]>1.3 for g in G) else None
        if vv is None: continue
        am=float(np.angle(vv)/2)%math.pi
        for g in G: put(x+g[0],y+g[1],g[2] if g[3]>1.6 else am,g[5],g[4])
    cars=[c for c in cars if own(c[0],c[1])]; ok=[]
    for c in cars:
        if all(math.hypot(c[0]-d[0],c[1]-d[1])>2.1 for d in ok): ok.append(c)
    # fences
    tb=shapely.box(x0,y1-216,x0+216,y1); LT=np.zeros((n,n),np.int32); G=[]
    for k,g in enumerate(LL):
        if g.intersects(tb):
            G.append(g)
            for p in getattr(g,'geoms',[g]):
                if p.geom_type=='Polygon': cv2.fillPoly(LT,[px(p.exterior.coords,i,j)//2],k+1,cv2.LINE_8,4)
    _,cb,cs,_=cv2.connectedComponentsWithStats(Y.astype(np.uint8),connectivity=4); wide=(cs[:,4]*.0625>1500); wide[0]=False; wide=wide[cb]
    at=lambda A,x,y:A[np.clip(((y1-y)*4).astype(int),0,n-1),np.clip(((x-x0)*4).astype(int),0,n-1)]; fen=[]; done=np.zeros((n,n),np.uint8); mid=(h>.9)&(h<3.4)&~tree
    for g in G:
        for p in getattr(g,'geoms',[g]):
            if p.geom_type!='Polygon': continue
            co=np.array(p.simplify(.25).exterior.coords)[:,:2]
            for a,b_ in zip(co[:-1],co[1:]):
                d=b_-a; ln=float(np.hypot(*d))
                if ln<1.5: continue
                d=d/ln; nn=np.array([-d[1],d[0]]); t_=np.arange(.25,ln,.5); q=a+d*t_[:,None]; A_,B_=q+nn*.9,q-nn*.9; ins=(q[:,0]>x0+1)&(q[:,0]<x0+215)&(q[:,1]<y1-1)&(q[:,1]>y1-215)
                la,lb_=at(LT,*A_.T),at(LT,*B_.T); good=ins&at(Y,*A_.T)&at(Y,*B_.T)&(la!=lb_)&~at(F,*q.T)&(at(done,*q.T)==0)
                e=np.flatnonzero(np.diff(np.r_[0,good.astype(int),0]))
                for u,v in zip(e[::2],e[1::2]):
                    if v-u<4: continue
                    r=q[u:v]; of=np.arange(-1,1.01,.25); M_=np.stack([at(mid,*(r+nn*o).T) for o in of]); sc=M_.sum(1)-abs(of)*.3; bo=of[sc.argmax()]; w_=r+nn*bo; hv=np.max([at(h*mid,*(r+nn*o).T) for o in(bo-.25,bo,bo+.25)],0); se=hv>0; sh=se.mean(); wd=at(wide,*r.T).mean()>.5
                    c_=np.array([at(h,*(r+nn*o).T) for o in(-.5,0,.5)]).max(0); cl=((c_<.5)&~at(veg,*r.T)).mean()
                    if sh>.35: H=float(np.clip(np.median(hv[se]),1,3)); ms=1
                    elif cl>.45 or wd: continue
                    else: H=1.85; ms=0
                    z0,z1=w_[0]-d*.25,w_[-1]+d*.25
                    cv2.line(done,tuple(int(v_) for v_ in((z0[0]-x0)*4,(y1-z0[1])*4)),tuple(int(v_) for v_ in((z1[0]-x0)*4,(y1-z1[1])*4)),1,5)
                    c0=(z0+z1)/2
                    if own(*c0): fen.append([*np.round(z0,2).tolist(),*np.round(z1,2).tolist(),round(H,2),ms])
    # everything else that is solid
    rem=(h>.4)&(h<5.5)&~veg&Y&~F1&(cm==0)&(cv2.dilate(done,np.ones((3,3),np.uint8))==0); rem=op(rem,4); q,lb,st,_=cv2.connectedComponentsWithStats(rem,connectivity=4); bx=[]; dF=cv2.distanceTransform((~F).astype(np.uint8),cv2.DIST_L2,3)*.25
    for c in range(1,q):
        x,y,w,e,A=st[c]; A*=.0625
        if A<1 or A>140: continue
        s=np.s_[y:y+e,x:x+w]; m=lb[s]==c; cx,cy,ln,wd,a,fl=rect(m)
        v=h[s][m]; X_=W(x+cx,y+cy)
        if not own(*X_): continue
        if fl>.62 and v.std()<.55 and wd>.6: bx.append([*X_,round(ln,2),round(wd,2),round(a,3),round(float(np.median(v)),2),int(dF[s][m].min()<.8),str(K[y+int(cy),x+int(cx)])])
        elif A>3:   # uneven: cut by height into two or three parts
            for lo,hi in((.4,1.5),(1.5,2.8),(2.8,5.5)):
                m2=op((m&(h[s]>=lo)&(h[s]<hi)),4); k2,l2,s2,_=cv2.connectedComponentsWithStats(m2,connectivity=4)
                for k in range(1,k2):
                    if s2[k,4]*.0625<1.2: continue
                    u=l2==k; c1,c2,l1,w1,a1,f1=rect(u)
                    if f1>.58 and w1>.6: bx.append([*W(x+c1,y+c2),round(l1,2),round(w1,2),round(a1,3),round(float(np.median(h[s][u])),2),int(dF[s][u].min()<.8),str(K[y+int(c2),x+int(c1)])])
    json.dump(dict(c=ok,f=fen,b=bx),open(f'{R}yd/o_{i}_{j}.json','w')); return i,j,len(ok),len(fen),len(bx)
if __name__=='__main__':
    from multiprocessing import Pool; from yd_alb import ALL
    if sys.argv[1]=='all':
        with Pool(3) as Q:
            for r in Q.imap_unordered(one,ALL): print(r,flush=True)
    else:
        for a in sys.argv[1:]: print(one(tuple(map(int,a.split('_')))))
