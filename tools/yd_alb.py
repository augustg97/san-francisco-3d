# the ground without its shadows: the sun of the 2025 flight is found per 200 m tile from the scan's own shadows, and the shaded side is brought up by what the street asphalt tells.  raw/yd/b_<i>_<j>.png (color), s_<i>_<j>.png (shade)
import sys; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; import glob,re,os
import sunfind
def shadow(S,az,el,cell,mx): return sunfind.shadow(S,az,el,cell,min(mx,.8*min(S.shape)*cell*np.tan(el)))
cv2.setNumThreads(1)
def dsm(i,j,pad,step): # scan heights around a tile, cells of .25*step m
    D=scan('dsm',i,j); x0,y1=rc(i,j); r0=int((1180-y1)*4)-pad; c0=int((x0+1400)*4)-pad; n=N//2+2*pad; o=np.full((n,n),np.nan,np.float32)   # rows run from north to south
    a,b=max(r0,0),min(r0+n,D.shape[0]); c,d=max(c0,0),min(c0+n,D.shape[1]); o[a-r0:b-r0,c-c0:d-c0]=D[a:b,c:d]; g=np.nanmin(o) if np.isfinite(o).any() else 0; return np.where(np.isfinite(o),o,g)[step//2::step,step//2::step]
GK=None
if os.path.exists(R+'yd/gain.json'): GK=np.float32(json.load(open(R+'yd/gain.json')))
def one(a):
    i,j=a; A=air(i,j); C=street(i,j); F=foot(i,j)>0
    if A is None: return
    l=np.log(cv2.GaussianBlur(A,(0,0),1).astype(np.float32).mean(2)+3); g=~F&(A.sum(2)>0); q=cv2.resize(l,(216,216),interpolation=cv2.INTER_AREA); gq=(cv2.resize(g.astype(np.float32),(216,216),interpolation=cv2.INTER_AREA)>.9)&(cv2.resize((C==1).astype(np.float32),(216,216),interpolation=cv2.INTER_AREA)>.9)
    if gq.sum()<400: gq=cv2.resize(g.astype(np.float32),(216,216),interpolation=cv2.INTER_AREA)>.9
    S=dsm(i,j,240*4//4*1,4); p=240//4; 
    def sc(az,el): m=shadow(S,np.radians(az),np.radians(el),1,200)[p:p+216,p:p+216]; m=m[:216,:216]; return -np.corrcoef(m[gq],q[gq])[0,1] if 20<m[gq].sum()<gq.sum()-20 else -1
    R_=max((sc(az,el),az,el) for az in range(100,261,16) for el in range(28,76,8)); 
    for st in(8,4,2): R_=max([R_]+[(sc(R_[1]+u*st,R_[2]+v*st/2),R_[1]+u*st,R_[2]+v*st/2) for u in(-1,0,1) for v in(-1,0,1) if u or v])
    S2=dsm(i,j,240,1); M=shadow(S2,np.radians(R_[1]),np.radians(R_[2]),.25,200)[240:240+N//2,240:240+N//2].astype(np.float32); M=cv2.resize(M,(N,N),interpolation=cv2.INTER_LINEAR)
    # the edge in the picture decides within a metre and a half of the computed one
    sure=cv2.GaussianBlur(M,(0,0),6); rd=(C==1)&g&(np.abs(A[...,2].astype(int)-A[...,1])<12+A[...,1]*.12); lo,hi=(np.median(l[rd&(sure>.97)]) if (rd&(sure>.97)).sum()>500 else None),(np.median(l[rd&(sure<.03)]) if (rd&(sure<.03)).sum()>500 else None)
    k=np.float32([2.6,3.2,3.6])
    if lo is not None and hi is not None and hi-lo>.5: k=np.float32([np.median(A[...,c][rd&(sure<.03)])/max(1,np.median(A[...,c][rd&(sure>.97)])) for c in range(3)])
    if GK is not None: k=GK if lo is None or hi is None or hi-lo<=.5 else np.clip(k,GK*.72,GK*1.38)**.6*GK**.4; k=k*(1+.0*k)
    dl=float(np.log(k.mean())); big=cv2.GaussianBlur(l,(0,0),1.5); loc=cv2.blur(np.where(sure<.1,l,0),(161,161))/np.maximum(cv2.blur((sure<.1).astype(np.float32),(161,161)),.02); loc=np.where(cv2.blur((sure<.1).astype(np.float32),(161,161))>.03,loc,hi if hi is not None else 4.6)
    s=np.clip((loc-big)/dl*1.1-.12,0,1)*.55+.45*np.clip(sure*1.5-.25,0,1); s=np.where(sure>.97,1,np.where(sure<.02,0,np.clip((s-.5)*3+.5,0,1))).astype(np.float32)
    o=A.astype(np.float32)*(1+(k-1)*s[...,None]); cv2.imwrite(f'{R}yd/b_{i}_{j}.png',np.clip(o,0,255).astype(np.uint8)); cv2.imwrite(f'{R}yd/s_{i}_{j}.png',(s*255).astype(np.uint8)); return i,j,[round(float(v),2) for v in R_],k.round(2).tolist()
ALL=sorted(tuple(map(int,re.findall(r'(\d+)_(\d+)_C',f)[0])) for f in glob.glob(R+'st/*_C.png'))
if __name__=='__main__':
    from multiprocessing import Pool; L=ALL if sys.argv[1]=='all' else [tuple(map(int,a.split('_'))) for a in sys.argv[1:]]
    O=[]
    with Pool(4) as P:
        for r in P.imap_unordered(one,L): O.append(r); print(r,flush=True)
    json.dump([r for r in O if r],open(R+'yd/sun.json','w'),default=float)
