# picture + relief of every front -> site/blk/f_<front>.webp and site/data/fronts.json
import sys; sys.path.insert(0,'/home/user/sf/tools'); from front_spec import SPEC
import numpy as np,cv2,json,os
R='/home/user/sf/raw/fronts/'; O='/home/user/sf/site/'; out=[]
def lin(c): c=c/255.; return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
for k,s in SPEC.items():
    if not os.path.exists(R+k+'.npz'): print('missing',k); continue
    q=np.load(R+k+'.npz'); im=cv2.imread(R+k+'.png'); v=q['v']; a,t,n=q['a'],q['t'],q['n']; H,W=im.shape[:2]
    if k.endswith('w'): f=np.array([.9,1.,1.2]); im=np.clip((lin(im.astype(float))*f),0,1); im=np.uint8(np.where(im<.0031308,im*12.92,1.055*im**(1/2.4)-.055)*255)   # morning shade is blue
    px=s['px']; Hh=s['h']+s.get('top',1.2); T=s['t'] if isinstance(s['t'],list) else [(0,s['t']),(99,s['t'])]; T=np.array(T,float); zt=np.interp((np.arange(W)+.5)*px,T[:,0],T[:,1])-.13; r=np.clip(((Hh-zt)/px).astype(int),0,H-1)
    for x in range(W):                    # no sky above the cornice: the trim carries on
        im[:r[x],x]=np.median(im[r[x]:r[x]+max(2,int(.05/px)),x],0)
    top=np.percentile(1-v[:,4],3); m=np.zeros((H,W),bool); m[int(H*max(0,(1-v[:,4].max()))+H*.05):int(H*.72),int(W*max(.03,v[:,3].min())):int(W*min(.97,v[:,3].max()))]=1
    L=lin(im[m].astype(float)); p=np.percentile(L@[.07,.72,.21],93); g=float(np.clip(.62/p,.7,3.2)); av=np.clip(L.mean(0)*g,0,1)[::-1]
    P=np.c_[a[0]+t[0]*v[:,0]+n[0]*v[:,2],a[1]+t[1]*v[:,0]+n[1]*v[:,2],float(q['z0'])+v[:,1]]
    cv2.imwrite(O+f'blk/f_{k}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,90])
    out.append(dict(k=k,b=s['row'],a=[*map(float,s['a'])],e=[*map(float,s['b'])],d=s['d'],z0=round(float(q['z0']),2),g=round(g,2),c=[round(float(x),3) for x in av],fe=s.get('fe',[]),p=np.round(P*100).astype(int).ravel().tolist(),uv=np.round(np.c_[v[:,3],v[:,4]]*8192).astype(int).ravel().tolist(),i=q['i'].ravel().tolist()))
    print(k,im.shape,'gain',round(g,2),'tris',len(q['i']),os.path.getsize(O+f'blk/f_{k}.webp')//1024,'KB')
json.dump(out,open(O+'data/fronts.json','w'),separators=(',',':')); print(os.path.getsize(O+'data/fronts.json')//1024,'KB json')
