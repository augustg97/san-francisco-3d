# Trader Joe's (1401 California) from many photos: every photo is laid on the wall, lined up on a reference per part of the building, and the middle value kept, which drops trees, poles and cars
import sys; sys.path.insert(0,'/home/user/sf/tools')
import fr_blade as B, fr_skin as K, cv2, numpy as np, math, os, pickle
from fr_shot import fetch
f=[f for f in K.fronts() if f['k']=='2136'][0]; a,e=np.array(f['a']),np.array(f['e']); L=math.dist(a,e); t=(e-a)/L; n=np.array([t[1],-t[0]]); q=40; u_0,u_1,z_0,z_1=-2,L+2,-1.5,15
def lay(i):
    Q=B.Q[B.IDS[i]]; pn=B.Pano(Q,B.pose(Q)[0]); g=fetch(B.IDS[i]); pn._i=cv2.imread(g); pn.H,pn.W=pn._i.shape[:2]; os.remove(g)
    U,Z=np.meshgrid(np.arange(u_0,u_1,1/q),np.arange(z_1,z_0,-1/q)); X=np.dstack([a[0]+t[0]*U+n[0]*f['d'],a[1]+t[1]*U+n[1]*f['d'],Z+f['z0']]); return np.clip(pn.sample(X)[0],0,255).astype(np.uint8)
if __name__=='__main__':
    I=[]
    for i in range(len(B.IDS)):
        d=B.XY[i]-(a+t*L/2); o=d@n; s=d@t
        if 10<o<24 and abs(s)<24: I.append((abs(s)*.1+abs(o-17)*.1,i,round(float(o)),round(float(s))))
    I.sort(); print(len(I),I[:22]); O={}
    for r in I[:22]:
        try: O[r[1]]=lay(r[1])
        except Exception as x: print(r,repr(x)[:80])
    pickle.dump(O,open('/tmp/tjo.pkl','wb')); print(len(O),next(iter(O.values())).shape)
