# direction of the sun in the aerial photo, from the shadows the laser surface would throw
import numpy as np,json,sys
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
from multiprocessing import Pool
G='/home/user/sf/raw/g/'; X0,Y1=-1400,1180
D=np.load(G+'dsm.npy',mmap_mode='r'); T=np.load(G+'dtm.npy'); h,w=2230//2,3100//2
S=np.asarray(D[2::8,2::8]).astype(np.float32)[:h,:w]; t=np.asarray(T[::2,::2]).astype(np.float32)[:h,:w]; S=np.where(np.isfinite(S),S,t); H=S-t
A=np.asarray(Image.open('/home/user/sf/raw/air.png').convert('L').resize((w,h),Image.BOX)).astype(np.float32)
def shadow(S,az,el,cell,mx=260):
    dx,dy=np.sin(az)/np.tan(el)/cell,-np.cos(az)/np.tan(el)/cell  # metres of ground per metre of height, towards the sun (columns, rows)
    st=max(1.,cell/max(1e-3,np.hypot(dx,dy)*cell)); M=np.zeros(S.shape,bool); hh,ww=S.shape; z=st
    while z<mx:
        c,r=int(round(dx*z)),int(round(dy*z)); a=np.full(S.shape,-99,np.float32); a[max(0,-r):hh-max(0,r),max(0,-c):ww-max(0,c)]=S[max(0,r):hh-max(0,-r),max(0,c):ww-max(0,-c)]; M|=a>S+z+.6; z+=st
    return M
gr=H<1.5
def score(a):
    az,el,s=a; sl=np.s_[:,:1200] if s==0 else np.s_[:,1260:]
    m=shadow(S,np.radians(az),np.radians(el),2)[sl]; g=gr[sl]; q=A[sl]; p=m[g]; return round(float(np.corrcoef(p,q[g])[0,1]),4),az,el,s
if __name__=='__main__':
    with Pool(4) as p:
        for s in(0,1):
            R=sorted(p.map(score,[(az,el,s) for az in range(80,281,20) for el in(35,45,55,65)]))[:4]; print(s,R)
            _,az,el,_=R[0]; print(s,sorted(p.map(score,[(a,e,s) for a in range(az-15,az+16,5) for e in range(el-8,el+9,4)]))[:4],flush=True)
