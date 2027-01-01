import numpy as np
from sunfind import *
import cv2
S1=cv2.resize(np.where(np.isfinite(D),D,cv2.resize(T.astype(np.float32),(12400,8920))),(3100,2230),interpolation=cv2.INTER_NEAREST).astype(np.float32); t1=T.astype(np.float32); A1=np.asarray(Image.open('/home/user/sf/raw/air.png').convert('L').resize((3100,2230),Image.BOX)).astype(np.float32); g1=(S1-t1)<.6
def sc(a):
    az,el,r,c=a; P=260; r0,r1,c0,c1=max(0,r-P),min(2230,r+500+P),max(0,c-P),min(3100,c+500+P); m=shadow(S1[r0:r1,c0:c1],np.radians(az),np.radians(el),1)[r-r0:r-r0+500,c-c0:c-c0+500]; g=g1[r:r+500,c:c+500]; q=np.log(A1[r:r+500,c:c+500]+4)
    return round(float(np.corrcoef(m[g],q[g])[0,1]),4),az,el
if __name__=='__main__':
    with Pool(4) as p:
        for r,c in((500,1500),(500,2000),(1000,1500),(1000,1000),(1300,2050),(700,2650),(1200,2550),(1600,2500)):
            z=c>2400; R=sorted(p.map(sc,[(az,el,r,c) for az in (range(158,177,4) if z else range(219,237,3)) for el in (range(62,79,4) if z else range(54,69,3))]))[0]; R=sorted(p.map(sc,[(R[1]+i,R[2]+j,r,c) for i in(-2,-1,0,1,2) for j in(-2,-1,0,1,2)]))[:2]; print(r,c,R,flush=True)
