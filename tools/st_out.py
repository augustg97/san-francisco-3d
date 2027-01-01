# bare ground of each tile -> raw/st_c/c_<i>_<j>.jpg (st_pack.py then packs them), 1600 px over 203.2 m, colour carried on past the kerb so edges never show black.  st_out.py i j | st_out.py index
import sys,cv2,numpy as np,os,json,glob
R='/home/user/sf/raw/st/'; O='/home/user/sf/raw/st_c/'; os.makedirs(O,exist_ok=True)
LN=json.load(open('/home/user/sf/raw/st_lanes.json')) if os.path.exists('/home/user/sf/raw/st_lanes.json') else None
def one(i,j,hotonly=False):
    a=cv2.imread(f'{R}{i}_{j}_g.png').astype(np.float32); C=cv2.imread(f'{R}{i}_{j}_C.png',0); m=cv2.erode((C>0).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32); f=a*m[...,None]; o=a.copy(); w=m.copy(); acc=f.copy(); den=m.copy()
    # keep texture, patches and joints; take out what cars, trees and shade left behind: wide dark blots are pressed toward the bare tone, stray colour goes, painted lanes stay
    n=a.shape[0]; h4=n//4; dn=lambda q:cv2.resize(q,(h4,h4),interpolation=cv2.INTER_AREA); up=lambda q:cv2.resize(q,(n,n),interpolation=cv2.INTER_LINEAR); lg=np.log(a+4); out=np.zeros_like(a); lane=np.zeros((n,n),np.float32)
    for c in(1,2):
        mk=((C==c)&(m>0)).astype(np.float32)
        if mk.sum()<200: continue
        L=lg.mean(-1); md=dn(mk)
        def mb(v,sg): w=cv2.GaussianBlur(md,(0,0),sg); q=dn(v*(mk if v.ndim==2 else mk[...,None])); q=cv2.GaussianBlur(q,(0,0),sg); return up(q/(w[...,None] if v.ndim==3 else w).clip(1e-3))
        ref=mb(L,55); med=float(np.median(L[mk>0])); lo=mb(L,1.6)-ref; fine=L-ref-lo; k,g=((.13,.15) if c==1 else (.05,.09)); Lo=med+(ref-med)*(.6 if c==1 else .3)+k*np.tanh(lo/g)+np.clip(fine,-.35,.3)*(1. if c==1 else .8)
        ch=lg-L[...,None]; cl=mb(ch,1.6); r=cl[...,2]-(cl[...,0]+cl[...,1])/2; gr=cl[...,1]-(cl[...,0]+cl[...,2])/2; hot=((r>.11)|(gr>.055)).astype(np.uint8) if c==1 else np.zeros((n,n),np.uint8); hot[mk==0]=0; hs=cv2.resize(hot,(h4,h4),interpolation=cv2.INTER_NEAREST); hs=cv2.morphologyEx(hs,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); hs=cv2.morphologyEx(hs,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); nl,lb,st,_=cv2.connectedComponentsWithStats(hs)
        
        if c==1:
            hr=cv2.resize(cv2.GaussianBlur(r,(0,0),6)-cv2.GaussianBlur(gr,(0,0),6),(h4,h4),interpolation=cv2.INTER_AREA); cv2.imwrite(f'{R}{i}_{j}_hot.png',np.where(hs>0,np.where(hr>0,1,2),0).astype(np.uint8)*(md>0))
            if hotonly: return
        ok=np.array([False]+[st[q,4]*.1024>28 and max(st[q,2],st[q,3])*.32>9 for q in range(1,nl)]); ln=up(cv2.GaussianBlur(ok[lb].astype(np.float32),(0,0),.8)); red=(cv2.GaussianBlur(r,(0,0),20)>cv2.GaussianBlur(gr,(0,0),20))[...,None]
        if LN is not None:   # whole lanes, laid along the street (st_lanes.py)
            M=[np.zeros((n,n),np.uint8),np.zeros((n,n),np.uint8)]
            for q in LN if c==1 else []: cv2.fillPoly(M[q['g']],[(((np.array(q['p'])-[-1408+200*i,-1050+200*j+208])*[12.5*16,-12.5*16]).round().astype(np.int32))],1,cv2.LINE_8,4)
            ln=cv2.GaussianBlur(np.maximum(*M).astype(np.float32),(0,0),1.5)*mk; red=(M[1]==0)[...,None]
        lane+=ln*mk; tg=np.where(red,np.float32([-.34,-.28,.4]),np.float32([-.1,.2,-.28]))*(1-.35*np.clip(fine/.2,0,1))[...,None]; v=np.exp((Lo-.12*ln)[...,None]+ch.clip(-.6,.6)*.22+tg*ln[...,None])-4; out+=v*mk[...,None]
    a=np.where(m[...,None]>0,out,a); f=a*m[...,None]; acc=f.copy(); den=m.copy()
    s=1
    for sg in(2,6,20,60):
        h=max(1,sg//3); z=lambda q:cv2.resize(cv2.GaussianBlur(cv2.resize(q,None,fx=1/h,fy=1/h,interpolation=cv2.INTER_AREA),(0,0),sg/h),(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR); wt=10.**(-2*s); acc+=z(f)*wt; den+=z(m)*wt; s+=1
    e=acc/(den[...,None]+1e-12); e[den<1e-9]=100; o=np.where(m[...,None]>0,a,e)*1.42; c=o[80:2620,80:2620]; c=cv2.resize(np.clip(c,0,255).astype(np.uint8),(1600,1600),interpolation=cv2.INTER_AREA); cv2.imwrite(f'{O}c_{i}_{j}.jpg',c,[cv2.IMWRITE_JPEG_QUALITY,84,cv2.IMWRITE_JPEG_OPTIMIZE,1]); print(i,j,os.path.getsize(f'{O}c_{i}_{j}.jpg')//1000,'KB')
if __name__=='__main__' and sys.argv[1]!='index': one(int(sys.argv[1]),int(sys.argv[2]),len(sys.argv)>3)
json.dump(dict(t=sorted(os.path.basename(f)[2:-4] for f in glob.glob(O+'c_*.jpg'))),open(O+'index.json','w'))
