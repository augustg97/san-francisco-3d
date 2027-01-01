# names the ground: asphalt a, concrete and stone c, brick b, wood w, lawn g, planting v, soil s, blue and green courts B G, car k, other thing r.  yd_rf.py train
import sys,json,re,pickle; sys.path.insert(0,'/home/user/sf/tools'); from yd_sheet import *
CL='acbwgvsBGkr'
def box(a,k): return cv2.blur(a,(k,k))
def feats(A,ij,win=None):   # A the aerial of a whole tile at 12.5 cm -> N x N x F
    f=A.astype(np.float32)+2; l=f.mean(2); lg=np.log(l); c=f/l[...,None]; i,j=ij; x0,y1=rc(i,j)
    def sc(n):
        g=scan(n,i,j); k=g.shape[0]; X=np.clip(((x0+(np.arange(N)+.5)*PX+1400)*4).astype(int),0,g.shape[1]-1); Y=np.clip(((1180-y1+(np.arange(N)+.5)*PX)*4).astype(int),0,k-1); return np.asarray(g[Y.min():Y.max()+1,X.min():X.max()+1])[Y-Y.min()][:,X-X.min()].astype(np.float32)
    h=sc('dsm')-sc('gnd'); la=sc('last')-sc('gnd'); it=sc('int'); h=np.nan_to_num(h); la=np.nan_to_num(la); it=np.nan_to_num(it)
    gx=cv2.Sobel(lg,cv2.CV_32F,1,0); gy=cv2.Sobel(lg,cv2.CV_32F,0,1); gr=np.hypot(gx,gy); b5,b17,b65=box(lg,5),box(lg,17),box(lg,65); ex=2*c[...,1]-c[...,0]-c[...,2]; rb=c[...,2]-c[...,0]
    F=[lg,b5,b17,b65,lg-b17,b5-b65,box(ex,5),box(ex,17),box(rb,5),box(rb,17),box(ex,65),box(rb,65),box(gr,5),box(gr,13),box(gr,41),np.sqrt(np.maximum(box(lg*lg,13)-box(lg,13)**2,0)),np.clip(h,-1,12),box(np.clip(h,-1,12),13),np.clip(la,-1,8),box(it,9),box(np.abs(h-la),13),cv2.dilate(l,np.ones((9,9)))-cv2.erode(l,np.ones((9,9)))]
    return np.stack(F,-1)
def data():
    S=json.load(open(R+'yd/lab.json')); X=[];Y=[];I=[]; rng=np.random.default_rng(0)
    for ln in open(B_+'tools/yd_lab/labels.txt'):
        n,rest=ln.split(' ',1); q,i,j,u,v=S[int(n)]; A=air(i,j); F=feats(A,(i,j)); G=cv2.GaussianBlur(A,(0,0),1).astype(np.float32); M=masks((i,j))
        for p in rest.split(';'):
            c,*P=p.split()
            for z in P:
                x,y=map(float,z.split(',')); cx,cy=int(u+x/PX),int(v+y/PX); yy,xx=np.mgrid[cy-14:cy+15,cx-14:cx+15]; k=(yy>=0)&(xx>=0)&(yy<N)&(xx<N); yy,xx=yy[k],xx[k]; r=np.hypot(yy-cy,xx-cx)<(7 if c in'kr' else 14); d=np.abs(G[yy,xx]-G[cy,cx]).sum(1)<(200 if c in 'vkr' else 30)
                k=r&d; yy,xx=yy[k],xx[k]; s=rng.permutation(len(yy))[:60]; X.append(F[yy[s],xx[s]]); Y+= [CL.index(c)]*len(s); I+=[int(n)]*len(s)
    return np.concatenate(X),np.array(Y),np.array(I)
if __name__=='__main__' and sys.argv[1]=='train':
    from sklearn.ensemble import ExtraTreesClassifier as E; X,Y,I=data(); print(X.shape,np.bincount(Y))
    mk=lambda:E(160,min_samples_leaf=6,max_features=6,class_weight='balanced_subsample',n_jobs=4,random_state=1); ok=np.zeros(len(Y)); pr=np.zeros(len(Y),int)
    for f in range(4): t=I%4!=f; pr[~t]=mk().fit(X[t],Y[t]).predict(X[~t])
    print('held-out sheets:',(pr==Y).mean().round(3)); cm=np.zeros((11,11),int); np.add.at(cm,(Y,pr),1); print('   '+'    '.join(CL)); print(cm)
    m=mk().fit(X,Y); pickle.dump(m,open(R+'yd/rf.pkl','wb'))
