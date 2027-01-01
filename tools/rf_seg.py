# names every quarter metre of roof: fixed picture features (yolo11s, first layers) + the scan's height, and a small head trained on the hand-named sheets. rf_seg.py train | part parts
import sys,re,time; sys.path.insert(0,'/home/user/sf/tools'); import torch,torch.nn as nn,torch.nn.functional as Fn; from rf_mosaic import *
CL='u f v s p h d c t g k q'.split(); D='/home/user/sf/tools/rf_lab/'; K=16; G=4 # px a metre in, cells a metre out
_bb=None
def feats(N): # N HxWx3 uint8, sides a multiple of 32 -> features at 4 cells a metre
    global _bb
    if _bb is None:
        from ultralytics import YOLO
        _bb=YOLO('/home/user/sf/raw/ml/yolo11s.pt').model.model[:7].eval()
    x=torch.from_numpy(N.copy()).permute(2,0,1)[None].float()/255; o=[]; h=x
    with torch.inference_mode():
        for i,m in enumerate(_bb):
            h=m(h)
            if i in(0,2,4,6): o.append(h)
        s=(N.shape[0]*G//K,N.shape[1]*G//K); raw=Fn.avg_pool2d(x,K//G); mx=Fn.max_pool2d(x,K//G); mn=-Fn.max_pool2d(-x,K//G); big=Fn.avg_pool2d(Fn.pad(raw,(8,8,8,8),mode='replicate'),17,1); o=[Fn.avg_pool2d(o[0],2) if 0 else Fn.interpolate(o[0],s,mode='area')]+[Fn.interpolate(t,s,mode='bilinear',align_corners=False) for t in o[1:]]
        return torch.cat(o+[raw*3,mx*3,mn*3,big*3,(raw-big)*6],1)[0].half()
class Head(nn.Module):
    def __init__(s,c,n=len(CL)+1,w=72):
        super().__init__(); s.b=nn.BatchNorm2d(c,affine=False); s.a=nn.Conv2d(c,w,1); s.c1=nn.Conv2d(w,w,3,padding=1); s.c2=nn.Conv2d(w,w,3,padding=2,dilation=2); s.c3=nn.Conv2d(w,w,3,padding=4,dilation=4); s.o=nn.Conv2d(w*2,n,1); s.d=nn.Dropout2d(.25)
    def forward(s,x):
        x=s.d(Fn.relu(s.a(s.b(x)))); y=x+Fn.relu(s.c1(x)); y=y+Fn.relu(s.c2(y)); y=y+Fn.relu(s.c3(y)); return s.o(torch.cat([x,y],1))
def frame(x0,y0,S_,ax,lim=None): # square of S_ metres turned by ax about its middle -> net picture
    g=S_*.72; cx,cy=x0+S_/2,y0+S_/2; im,r,sh,idb=mosaic(cx-g,cy-g,cx+g,cy+g,K); N=net_in(im,r,sh,idb)
    if lim: 
        W_=N.shape[0]; h=int(lim/2*K); M=np.zeros(N.shape[:2],np.uint8); M[W_//2-h:W_//2+h,W_//2-h:W_//2+h]=1; N=N*M[...,None]
    W=S_*K; U,V=np.meshgrid((np.arange(W)+.5-W/2)/K,(W/2-np.arange(W)-.5)/K); c,s=math.cos(ax),math.sin(ax); X=U*c-V*s; Y=U*s+V*c; return cv2.remap(N,((X+g)*K-.5).astype(np.float32),((g-Y)*K-.5).astype(np.float32),1),cx,cy
def sets():
    T=json.load(open(D+'tiles.json')); out=[]
    for ln in open(D+'labels.txt'):
        m=re.match(r'T(\d+): (.*)',ln)
        if not m: continue
        n=int(m[1]); x0,y0=T[n]; C_=json.load(open(D+f'c{n}.json')); ID=np.array(grid('mid')[int((Y1-y0-32)/C):int((Y1-y0)/C),int((x0-X0)/C):int((x0+32-X0)/C)]); ids,ct=np.unique(ID,return_counts=True); A_=0j
        for i,c in zip(ids,ct):
            if i>=0 and (e:=O.one(int(i))): A_+=c*np.exp(4j*e['ax'])
        ax=(np.angle(A_)/4)%(math.pi/2) if A_ else 0; B=[]
        for it in m[2].split(';'):
            c,v=it.split(); v=[float(t) for t in v.split(',')]
            if len(v)==1: o=C_[int(v[0])]; B.append((c,o[0]-x0,o[1]-y0,o[2],o[3],o[4]))
            else: B.append((c,*v,ax))
        out.append((n,x0,y0,ax,B))
    return out
def data():
    X=[];Y=[];I=[]; S_=46
    for n,x0,y0,ax,B in sets():
        for q in range(4):
            a=ax+q*math.pi/2; N,cx,cy=frame(x0-7,y0-7,S_,a,32); W=S_*G; c,s=math.cos(a),math.sin(a); L=np.zeros((W,W),np.int64); L[cv2.resize(N.max(2),(W,W),interpolation=cv2.INTER_AREA)<4]=-1
            for cl,x,y,l,w,t in sorted(B,key=lambda b:-b[3]*b[4]):
                P=[]
                for u,v in((-1,-1),(1,-1),(1,1),(-1,1)): X_=x0+x+u*l/2*math.cos(t)-v*w/2*math.sin(t)-cx; Y_=y0+y+u*l/2*math.sin(t)+v*w/2*math.cos(t)-cy; P.append(((X_*c+Y_*s+S_/2)*G-.5,(S_/2-(-X_*s+Y_*c))*G-.5))
                M=np.zeros((W,W),np.uint8); cv2.fillPoly(M,[np.round(np.array(P)*16).astype(np.int32)],1,cv2.LINE_8,4); L[(M>0)&(L>=0)]=CL.index(cl)+1
            N=N[:S_*K//32*32,:S_*K//32*32]; W2=N.shape[0]*G//K; X.append(feats(N)); Y.append(torch.from_numpy(L[:W2,:W2])); I.append(n)
        print(n,end=' ',flush=True)
    return torch.stack(X),torch.stack(Y),np.array(I)
if __name__=='__main__' and sys.argv[1]=='feat':
    t=time.time(); X,Y,I=data(); torch.save((X,Y,I),R+'roof/seg_data.pt'); print(X.shape,time.time()-t,torch.bincount(Y[Y>=0].ravel()).tolist())
if __name__=='__main__' and sys.argv[1]=='train':
    X,Y,I=torch.load(R+'roof/seg_data.pt',weights_only=False); torch.manual_seed(int(sys.argv[3]) if len(sys.argv)>3 else 0); val=np.isin(I,[8,17,26]) if sys.argv[2]=='val' else np.zeros(len(I),bool); tr=np.nonzero(~val)[0]; H=Head(X.shape[1]); cnt=torch.bincount(Y[Y>=0].ravel(),minlength=len(CL)+1).float(); wt=(cnt.sum()/(cnt+400)).pow(.38); wt=wt/float(wt[0]); opt=torch.optim.AdamW(H.parameters(),2.5e-3,weight_decay=.02); T0=time.time(); B=4; ep=int(sys.argv[4]) if len(sys.argv)>4 else 14; st=ep*(len(tr)//B); sch=torch.optim.lr_scheduler.OneCycleLR(opt,4e-3,total_steps=st+1); H.train()
    for e in range(ep):
        np.random.shuffle(tr); ls=0
        for b in range(len(tr)//B):
            j=tr[b*B:b*B+B]; x=X[j].float(); y=Y[j]
            if np.random.rand()<.5: x=x.flip(3); y=y.flip(2)
            l=Fn.cross_entropy(H(x),y,wt,ignore_index=-1,label_smoothing=.03); opt.zero_grad(); l.backward(); opt.step(); sch.step(); ls+=l.item()
        print(e,round(ls/(len(tr)//B),3),round(time.time()-T0),flush=True)
    H.eval(); torch.save(H.state_dict(),R+f'roof/seg_{sys.argv[2]}.pt')
    if val.any():
        with torch.inference_mode():
            j=np.nonzero(val)[0]; p=torch.cat([H(X[[v]].float()).softmax(1) for v in j]); y=Y[j]; q=p.argmax(1); cm=torch.zeros(len(CL)+1,len(CL)+1,dtype=torch.long)
            for a,b in zip(y[y>=0],q[y>=0]): cm[a,b]+=1
            print('   '+' '.join('%5s'%c for c in['-']+CL)); [print('%2s '%(['-']+CL)[k],' '.join('%5d'%v for v in cm[k])) for k in range(len(cm)) if cm[k].sum()]
def whole(i,H): # class maps of one building in its own frame: (classes, v, u) at 4 cells a metre, and the frame
    e=O.one(i); E=O.rel(i); ax=e['ax']; yy,xx=np.nonzero(E['m']); px=X0+(xx+E['c0']+.5)*C; py=Y1-(yy+E['r0']+.5)*C; c,s=math.cos(ax),math.sin(ax); u=px*c+py*s; v=-px*s+py*c; u0,v0=u.min()-2,v.min()-2; Wm,Hm=u.max()+2-u0,v.max()+2-v0; T=48; st=40; nu=max(1,math.ceil((Wm-T)/st)+1) if Wm>T else 1; nv=max(1,math.ceil((Hm-T)/st)+1) if Hm>T else 1; P=np.zeros((len(CL)+1,int(Hm*G)+2,int(Wm*G)+2),np.float32); w_=np.zeros(P.shape[1:],np.float32)
    mx_=max(Wm,Hm); small=T if mx_>32 else 32 if mx_>24 else 24
    for a in range(nu):
        for b in range(nv):
            uc=u0+(Wm/2 if nu==1 else T/2+a*(Wm-T)/(nu-1)); vc=v0+(Hm/2 if nv==1 else T/2+b*(Hm-T)/(nv-1)); S_=small if nu==nv==1 else T; cx,cy=uc*c-vc*s,uc*s+vc*c; N,_,_=frame(cx-S_/2,cy-S_/2,S_,ax)
            with torch.inference_mode(): p=H(feats(N)[None].float()).softmax(1)[0].numpy()
            n=p.shape[1]; uu=np.round((uc-S_/2-u0)*G).astype(int); vv=np.round((vc+S_/2-v0)*G).astype(int)  # left edge, top edge (v up)
            r=np.arange(n); cu=uu+r; cv_=vv-1-r; A=(cu>=0)&(cu<P.shape[2]); B=(cv_>=0)&(cv_<P.shape[1]); m=2 if S_==T and nu*nv>1 else 0
            if m: A&=(r>=m*G*(a>0))&(r<n-m*G*(a<nu-1)); B&=(r>=m*G*(b<nv-1))&(r<n-m*G*(b>0))
            P[:,cv_[B][:,None],cu[A][None]]+=p[:,np.nonzero(B)[0][:,None],np.nonzero(A)[0][None]]; w_[cv_[B][:,None],cu[A][None]]+=1
    P/=np.maximum(w_,1); return e,E,P,(ax,u0,v0)
def name(i,H):
    e,E,P,(ax,u0,v0)=whole(i,H); c,s=math.cos(ax),math.sin(ax); Q=[]; hh,ww=P.shape[1:]; occ=np.zeros((hh,ww),np.uint8)
    for o in e['ob']:
        pts=[]
        for a,b in((-1,-1),(1,-1),(1,1),(-1,1)): X=o[0]+a*o[2]/2*math.cos(o[4])-b*o[3]/2*math.sin(o[4]); Y=o[1]+a*o[2]/2*math.sin(o[4])+b*o[3]/2*math.cos(o[4]); pts.append(((X*c+Y*s-u0)*G-.5,(-X*s+Y*c-v0)*G-.5))
        M=np.zeros((hh,ww),np.uint8); cv2.fillPoly(M,[np.round(np.array(pts)*16).astype(np.int32)],1,cv2.LINE_8,4); m=M>0
        if not m.any(): m[min(hh-1,max(0,int(pts[0][1]))),min(ww-1,max(0,int(pts[0][0])))]=1
        Q.append(P[:,m].mean(1)); occ|=M
    # the building's own cells in this frame
    v,u=np.mgrid[:hh,:ww]; uu=u0+(u+.5)/G; vv=v0+(v+.5)/G; X=uu*c-vv*s; Y=uu*s+vv*c; col=((X-X0)/C).astype(int)-E['c0']; row=((Y1-Y)/C).astype(int)-E['r0']; ok=(col>=0)&(row>=0)&(col<E['m'].shape[1])&(row<E['m'].shape[0]); own=np.zeros((hh,ww),bool); own[ok]=E['m'][row[ok],col[ok]]; bs=np.zeros((hh,ww),np.float32); bs[ok]=E['base'][row[ok],col[ok]]; rr=np.zeros((hh,ww),np.float32); rr[ok]=E['r'][row[ok],col[ok]]
    T=P.argmax(0); K_=[]
    for cl,th in(('p',.5),('s',.55)):
        k=CL.index(cl)+1; M=((P[k]>th)&own).astype(np.uint8); M=cv2.morphologyEx(M,cv2.MORPH_CLOSE if cl=='p' else cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); n,lb,st,_=cv2.connectedComponentsWithStats(M,connectivity=4)
        for q in range(1,n):
            g=lb==q; a=g.sum()/G/G
            if a<(3 if cl=='p' else .35): continue
            yy,xx=np.nonzero(g); u_0,u_1=np.percentile(uu[g],[1,99]); v_0,v_1=np.percentile(vv[g],[1,99]); l,w=u_1-u_0+.2,v_1-v_0+.2; um,vm=(u_0+u_1)/2,(v_0+v_1)/2; A_=np.c_[uu[g]-um,vv[g]-vm,np.ones(g.sum())]; co=np.linalg.lstsq(A_,(bs+rr)[g],rcond=None)[0]
            K_.append([cl,round(um*c-vm*s,2),round(um*s+vm*c,2),round(float(l),2),round(float(w),2),round(ax,3),round(float(np.percentile(rr[g],80)),2),round(float(np.median(bs[g])),2),round(float(P[k][g].mean()),2),round(float(a/(l*w)),2),round(float(co[0]),3),round(float(co[1]),3),round(float(occ[g].mean()),2)])
    return np.array(Q,np.float32).reshape(-1,len(CL)+1),K_
if __name__=='__main__' and sys.argv[1] not in('feat','train'):
    a,n=int(sys.argv[1]),int(sys.argv[2]); torch.set_num_threads(1); H=Head(torch.load(R+'roof/seg_all.pt')['a.weight'].shape[1]); H.load_state_dict(torch.load(R+'roof/seg_all.pt')); H.eval(); f=R+f'roof/cls_{a}.pkl'; Z=pickle.load(open(f,'rb')) if os.path.exists(f) else {}; t0=time.time(); L=[i for i in sorted(O.S)[a::n] if i not in Z]; XY={i:(lambda p:(int((p[0]+1500)//90),p[1]))((O.S[i]['r'][0][1][0][0] if O.S[i]['r'] else O.S[i]['t'][0][1][0])) if O.S[i]['r'] or O.S[i]['t'] else (0,0) for i in L}
    done={i for f_ in range(n) if os.path.exists(R+f'roof/cls_{f_}.pkl') for i in pickle.load(open(R+f'roof/cls_{f_}.pkl','rb'))}; A_=sorted((i for i in O.S if i not in done),key=lambda i:(lambda p:(int((p[0]+1500)//60),p[1]))((O.S[i]['r'][0][1][0][0] if O.S[i]['r'] else O.S[i]['t'][0][1][0])) if O.S[i]['r'] or O.S[i]['t'] else (0,0)); L=A_[len(A_)*a//n:len(A_)*(a+1)//n] # neighbours one after the other, so that their heights are at hand
    for j,i in enumerate(L):
        try: Z[i]=name(i,H) if O.one(i) else None
        except Exception as x: print(i,repr(x),flush=True); Z[i]=None
        if j%60==59: pickle.dump(Z,open(f+'~','wb')); os.replace(f+'~',f); print(len(Z),round((time.time()-t0)/(j+1),2),flush=True)
    pickle.dump(Z,open(f,'wb')); print('done',len(Z))
