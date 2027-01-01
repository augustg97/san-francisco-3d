# plan_zone.py <front> d0 d1 z0,z1 [z0,z1 ...]: plan-view match cost for chosen height bands -> /tmp/s/pz_<front>.png (depth lines every 0.5 m)
import sys; sys.path.insert(0,'/home/user/sf/tools'); from front_tex import *
k=sys.argv[1]; d0,d1=map(float,sys.argv[2:4]); Zs=[tuple(map(float,a.split(','))) for a in sys.argv[4:]]; s,w,V=load(k); px=.06; ds=np.arange(d0,d1,.08); C=None
for t in {z[2].tag for z in V}:
    q=sorted([z for z in V if z[2].tag==t],key=lambda z:z[1])
    if len(q)>=3: v=vol(w,q,px,ds); C=v if C is None else np.minimum(C,v)
z=w.h+2-(np.arange(C.shape[0])+.5)*px; o=[]; K=max(1.,min(2.4,1500/C.shape[1]))
for lo,hi in Zs:
    A=np.minimum(C[(z>lo)&(z<hi)],.9).mean(0); A=A-np.median(A,1,keepdims=True); i=np.uint8(np.clip((A+.3)/.45,0,1)*255).T[::-1]; i=cv2.cvtColor(cv2.resize(i,None,fx=K,fy=3,interpolation=cv2.INTER_LINEAR),cv2.COLOR_GRAY2BGR)
    for x in range(0,int(w.w)+1): c=int(x/px*K); cv2.line(i,(c,0),(c,i.shape[0]),(0,200,255) if x%5==0 else (0,110,140),1)
    for d in np.arange(np.ceil(d0*2)/2,d1,.5): c=int((len(ds)-1-(d-ds[0])/.08)*3); cv2.line(i,(0,c),(i.shape[1],c),(255,120,0),1); cv2.putText(i,f'{d:.1f}',(1,c-1),0,.33,(0,0,255),1)
    cv2.putText(i,f'{lo}-{hi}',(60,14),0,.5,(0,0,255),1); o.append(i)
cv2.imwrite(f'/tmp/s/pz_{k}.png',np.vstack(o))
