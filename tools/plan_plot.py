import sys; sys.path.insert(0,'/home/user/sf/tools'); from front_tex import *
k=sys.argv[1]; s,w,V=load(k); V=[z for z in V if not sys.argv[2:] or z[2].tag[:2] in sys.argv[2:]]; px=.06; ds=np.arange(-2.8,1.6,.06); C=None
for t in {z[2].tag for z in V}:
    q=sorted([z for z in V if z[2].tag==t],key=lambda z:z[1]); 
    if len(q)>=3: v=vol(w,q,px,ds); C=v if C is None else np.minimum(C,v)
z=w.h+2-(np.arange(C.shape[0])+.5)*px; n=lambda A:(A-np.median(A,1,keepdims=True)); o=[]
for lo,hi in((s['h']-3.,s['h']-.3),(5.8,s['h']-3),(3.8,5.6),(.8,3.6)):
    A=n(np.minimum(C[(z>lo)&(z<hi)],.9).mean(0)); i=np.uint8(np.clip((A+.3)/.45,0,1)*255).T[::-1]; i=cv2.cvtColor(cv2.resize(i,None,fx=2.4,fy=2.6,interpolation=cv2.INTER_LINEAR),cv2.COLOR_GRAY2BGR)
    for x in range(0,int(w.w)+1): c=int(x/px*2.4); cv2.line(i,(c,0),(c,i.shape[0]),(0,200,255) if x%5==0 else (0,110,140),1)
    for d in np.arange(-2.5,1.6,.5): c=int((len(ds)-1-(d-ds[0])/.06)*2.6); cv2.line(i,(0,c),(i.shape[1],c),(255,120,0),1); cv2.putText(i,f'{d:.1f}',(1,c-1),0,.33,(0,0,255),1)
    o.append(i)
cv2.imwrite(f'/tmp/s/pp_{k}.png',np.vstack(o))
