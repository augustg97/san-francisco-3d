# one stretch of a front taken from a single photo: fr_patch.py <front> <u0> <u1> <z0> <z1> [photo no | show]  (z above the front's foot)
import sys,math,json,os; sys.path.insert(0,'/home/user/sf/tools'); import fr_blade as B, fr_skin as K, cv2, numpy as np; from fr_shot import fetch
k=sys.argv[1]; u0,u1,z0,z1=map(float,sys.argv[2:6]); mode=sys.argv[6] if len(sys.argv)>6 else 'show'
f=[f for f in K.fronts() if f['k']==k][0]; a,e=np.array(f['a']),np.array(f['e']); L=math.dist(a,e); t=(e-a)/L; n=np.array([t[1],-t[0]]); c=a+t*(u0+u1)/2
I=[]
for i in range(len(B.IDS)):
    d=B.XY[i]-c; o=d@n; s=abs(d@t)
    if 5<o<26 and s<o*.8: I.append((s/o+abs(o-11)*.05,i,o))
I.sort(); print(len(I)); T=[]; q=40; j=json.load(open(K.OUT+k+'.json'))['b']; cur=cv2.imread(K.OUT+k+'_b.webp',-1); p=cur.shape[0]/(j[1]-j[0])
def rect(i,dep,u0,u1,z0,z1,q):
    Q=B.Q[B.IDS[i]]; pn=B.Pano(Q,B.pose(Q)[0]); g=fetch(B.IDS[i]); pn._i=cv2.imread(g); pn.H,pn.W=pn._i.shape[:2]; os.remove(g)
    def at(dep,dz=0,du=0):
        U,Z=np.meshgrid(u0+(np.arange(int((u1-u0)*q))+.5)/q,z1-(np.arange(int((z1-z0)*q))+.5)/q); X=np.dstack([a[0]+t[0]*(U+du)+n[0]*dep,a[1]+t[1]*(U+du)+n[1]*dep,Z+dz+f['z0']]); return pn.sample(X)[0]
    return at
if mode=='show':
    for r,(s,i,o) in enumerate(I[:14]):
        try: im=rect(i,f['d'],u0,u1,z0,z1,q)(f['d'])
        except Exception as x: print(i,repr(x)[:90]); continue
        im=np.clip(im,0,255).astype(np.uint8); cv2.putText(im,f"{i} s{s:.2f} o{o:.0f} {B.Q[B.IDS[i]]['creator']['username']}",(4,14),0,.45,(255,255,255),1); T.append(im)
    y0,y1=int((j[1]-z1)*p),int((j[1]-z0)*p); T.append(cv2.resize(cur[y0:y1,int(u0*p):int(u1*p),:3],T[0].shape[1::-1]))
    if len(T)%2: T.append(T[0]*0)
    cv2.imwrite('/tmp/s/patch.jpg',np.vstack([np.hstack(T[m:m+2]) for m in range(0,len(T),2)]))
else:
    at=rect(int(mode),0,u0,u1,z0,z1,p); y0,x0=int(round((j[1]-z1)*p)),int(round(u0*p)); b=None
    for dep in np.arange(-1.5,1.6,.1):
        for dz in np.arange(-.4,.45,.1):
            for du in np.arange(-.6,.65,.1):
                im=np.clip(at(dep,dz,du),0,255).astype(np.uint8); g=cv2.cvtColor(im,6).astype(np.float32); h=cv2.cvtColor(cur[y0:y0+im.shape[0],x0:x0+im.shape[1],:3],6).astype(np.float32); m=np.ones(g.shape,bool); m[:, int(1.6*p):-int(1.6*p)]=0; g,h=g[m],h[m]; s=float(np.corrcoef(g,h)[0,1])
                if b is None or s>b[0]: b=(s,dep,dz,du,im)
    print(b[:4]); A=cv2.imread(K.OUT+k+'_a.webp',-1); ja=json.load(open(K.OUT+k+'.json')).get('a')
    G=None
    for nm,IM,J_ in(('b',cur,j),('a',A,ja)):
        if IM is None or not J_: continue
        p=IM.shape[0]/(J_[1]-J_[0]); hi=min(z1,J_[1]); lo=max(z0 if nm=='b' else z0-1.6,J_[0]); at=rect(int(mode),0,u0,u1,lo,hi,p); im=np.clip(at(*b[1:4]),0,255).astype(np.float32); y0,x0=int(round((J_[1]-hi)*p)),int(round(u0*p)); C=IM[y0:y0+im.shape[0],x0:x0+im.shape[1],:3].astype(np.float32); im=im[:C.shape[0],:C.shape[1]]; im=(im/255)**2.2; C=(C/255)**2.2
        if G is None: e_=int(1.6*p); m=np.zeros(im.shape[:2],bool); m[:,:e_]=m[:,-e_:]=1; G=np.clip(C[m].mean(0)/im[m].mean(0),.5,3.5); print('gain',G)
        im=(np.clip(im*G,0,1))**(1/2.2)*255; C=C**(1/2.2)*255; X=np.arange(im.shape[1]); r=int(.8*p); w=np.repeat(np.minimum(1,np.minimum(X+1,im.shape[1]-X)/r)[None],im.shape[0],0).astype(np.float32); Y=np.arange(im.shape[0])
        if hi<J_[1]-.3: w*=np.minimum(1,(Y+1)/r)[:,None]
        if nm=='a': w*=np.minimum(1,(im.shape[0]-Y)/r)[:,None]
        IM[y0:y0+im.shape[0],x0:x0+im.shape[1],:3]=C*(1-w[...,None])+im*w[...,None]; cv2.imwrite(K.OUT+f'{k}_{nm}.webp',IM,[cv2.IMWRITE_WEBP_QUALITY,93])
    a_=cv2.resize(A[...,:3],(cur.shape[1],A.shape[0]*cur.shape[1]//A.shape[1])); cv2.imwrite('/tmp/s/patch.jpg',cv2.resize(np.vstack([cur[...,:3],a_]),None,fx=2,fy=2))
