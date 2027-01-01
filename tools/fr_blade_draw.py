# the hanging signs as drawings: each face is cut into a few flat paints with clean edges, in its true outline, and drawn anew at higher sharpness
# raw/blade/b*.webp + blades.json -> site/real/b*.webp + site/data/blades.json      fr_blade_draw.py [test n]
import sys,json,cv2,numpy as np; from fr_trace import lab,rgbh; R='/home/user/sf/raw/blade/'; O='/home/user/sf/site/'
K=1.6; UP=4
def draw(im,al):
    h,w=im.shape[:2]; m=(al>127).astype(np.uint8)
    if m.sum()<200: return None
    x=im.copy(); far=cv2.inpaint(x,1-m,2,cv2.INPAINT_TELEA) if (1-m).sum() else x
    d=cv2.fastNlMeansDenoisingColored(far[...,::-1].copy(),None,3,6,3,9)[...,::-1]; d=cv2.bilateralFilter(np.ascontiguousarray(d),5,14,1.6); y=lab(d)
    # light over the face: the slow part of its brightness, evened out
    f=cv2.GaussianBlur(y[...,0]*m,(0,0),max(w,h)*.22)/np.maximum(cv2.GaussianBlur(m.astype(np.float32),(0,0),max(w,h)*.22),.05); f=f-np.median(f[m>0]); y[...,0]-=.6*f
    v=y[m>0]; W=np.float32([.75,1.2,1.2]); s=np.float32(v[::max(1,len(v)//5000)]*W); cv2.setRNGSeed(5); _,l,c=cv2.kmeans(s,10,None,(3,30,.3),4,cv2.KMEANS_PP_CENTERS); n=np.bincount(l.ravel(),minlength=10).astype(float); C=[[c[i],n[i]] for i in range(10) if n[i]>.008*n.sum()]
    while len(C)>2:   # paints that hardly differ are one paint
        D=[(np.linalg.norm(a[0]-b[0]),i,j) for i,a in enumerate(C) for j,b in enumerate(C) if i<j]; e,i,j=min(D)
        if e>11: break
        a,b=C[i],C[j]; C[i]=[(a[0]*a[1]+b[0]*b[1])/(a[1]+b[1]),a[1]+b[1]]; C.pop(j)
    # a paint that lies between two others and only runs along their edges is blur
    c=np.float32([q[0] for q in C]); Y=cv2.resize(y*W,(w*UP,h*UP),interpolation=cv2.INTER_CUBIC); g=cv2.GaussianBlur(Y,(0,0),UP*1.6); Y=Y+.9*(Y-g)
    lb=np.argmin(((Y[:,:,None]-c[None,None])**2).sum(-1),2).astype(np.uint8); keep=list(range(len(c)))
    for i in range(len(c)):
        q=(lb==i).astype(np.uint8); core=cv2.erode(q,np.ones((UP*2+1,)*2,np.uint8)).sum()/max(1,q.sum())
        if core<.06 and len(keep)>2 and any(np.linalg.norm(c[i]-(c[a]+np.clip((c[i]-c[a])@(c[b]-c[a])/max(1e-3,((c[b]-c[a])**2).sum()),0,1)*(c[b]-c[a])))<11 for a in keep for b in keep if a!=i and b!=i and a<b): keep.remove(i)
    if len(keep)<len(c): lb=np.array(keep,np.uint8)[np.argmin(((Y[:,:,None]-c[keep][None,None])**2).sum(-1),2)]
    lb=cv2.medianBlur(lb,UP+1)
    for i in keep:   # crumbs
        k,q,st,_=cv2.connectedComponentsWithStats((lb==i).astype(np.uint8)); 
        for t in range(1,k):
            if st[t,4]<UP*UP*3:
                z=q[max(0,st[t,1]-2):st[t,1]+st[t,3]+2,max(0,st[t,0]-2):st[t,0]+st[t,2]+2]==t; r=lb[max(0,st[t,1]-2):st[t,1]+st[t,3]+2,max(0,st[t,0]-2):st[t,0]+st[t,2]+2]; o=r[~z]
                if o.size: r[z]=np.bincount(o).argmax()
    out=np.zeros((h*UP,w*UP,3),np.uint8); far_=lb[::UP,::UP]
    for i in keep:
        z=(far_==i)&(m>0); p=np.median(im[z],0) if z.sum()>4 else None
        if p is None: q=c[i]/W; p=np.array([int(rgbh(q)[a:a+2],16) for a in(1,3,5)])
        out[lb==i]=p
    A=cv2.GaussianBlur(cv2.resize(al,(w*UP,h*UP),interpolation=cv2.INTER_CUBIC),(0,0),UP*.8); s=(max(4,round(w*K)),max(4,round(h*K))); out=cv2.resize(out,s,interpolation=cv2.INTER_AREA); A=cv2.resize(A,s,interpolation=cv2.INTER_AREA); A=np.clip((A.astype(np.float32)-96)*4,0,255).astype(np.uint8); return np.dstack([out,A])
if __name__=='__main__':
    D=json.load(open(R+'blades.json')); S=[cv2.cvtColor(cv2.imread(R+f'b{i}.webp',-1),cv2.COLOR_BGRA2RGBA) for i in range(D['n'])]; F={}
    for s in D['s']:
        for q in s[8:10]: F.setdefault(tuple(q),None)
    test=int(sys.argv[2]) if len(sys.argv)>2 else 0; keys=sorted(F,key=lambda q:(-q[4],q)); print(len(keys),'faces')
    if test: keys=keys[::max(1,len(keys)//test)][:test]
    for q in keys: k,x,y,w,h=q; c=S[k][y:y+h,x:x+w]; F[q]=draw(np.ascontiguousarray(c[...,:3]),np.ascontiguousarray(c[...,3]))
    if test:
        T=[]
        for q in keys:
            k,x,y,w,h=q; o=F[q]; H=300; t=np.full((H,360,3),200,np.uint8)
            for j,p in enumerate((S[k][y:y+h,x:x+w],o)):
                if p is None: continue
                r=min(H/p.shape[0],175/p.shape[1]); p=cv2.resize(p,(max(1,int(p.shape[1]*r)),max(1,int(p.shape[0]*r))),interpolation=cv2.INTER_AREA if r<1 else cv2.INTER_CUBIC); a=p[...,3:]/255.; t[:p.shape[0],j*180:j*180+p.shape[1]]=(p[...,:3]*a+200*(1-a)).astype(np.uint8)
            T.append(t)
        cv2.imwrite('/tmp/k/bl.png',np.vstack([np.hstack(T[i:i+5]) for i in range(0,len(T)//5*5,5)])[...,::-1]); sys.exit()
    N=4096; sh=[]; x=y=2; rh=0; pos={}; sh.append(np.zeros((N,N,4),np.uint8))
    for q in keys:
        o=F[q]
        if o is None: continue
        h,w=o.shape[:2]
        if x+w+4>N: x=2; y+=rh+4; rh=0
        if y+h+4>N: sh.append(np.zeros((N,N,4),np.uint8)); x=y=2; rh=0
        sh[-1][y:y+h,x:x+w]=o; pos[q]=[len(sh)-1,x,y,w,h]; x+=w+4; rh=max(rh,h)
    H=N
    if len(sh)==1: H=-(-(y+rh+4)//256)*256
    s_=[]
    for s in D['s']:
        l,r=[pos.get(tuple(q)) for q in s[8:10]]
        if not l and not r: continue
        s_.append([*s[:8],l or r,r or l])
    for i,a in enumerate(sh):
        a=a[:H]; m=(a[...,3]>0).astype(np.uint8); rgb=a[...,:3].copy()   # colour runs a little past the outline, so that no dark rim shows
        for _ in range(3): k=cv2.dilate(rgb,np.ones((3,3),np.uint8)); rgb=np.where(m[...,None]>0,rgb,k); m=cv2.dilate(m,np.ones((3,3),np.uint8))
        cv2.imwrite(O+f'real/b{i}.webp',cv2.cvtColor(np.dstack([rgb,a[...,3]]),cv2.COLOR_RGBA2BGRA),[cv2.IMWRITE_WEBP_QUALITY,88])
    json.dump(dict(n=len(sh),W=N,H=H,s=s_),open(O+'data/blades.json','w'),separators=(',',':')); print(len(sh),'sheets',H,len(s_),'signs')
