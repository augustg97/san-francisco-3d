# look.py out.jpg x y tag fov  tx,ty,label ...  : panorama view from the photo nearest (x,y), toward each target, with a ruler pole drawn at it
import sys; sys.path.insert(0,'/home/user/sf/tools'); from pv import *
o,x,y,tag,fov=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4],float(sys.argv[5]); L=[p for p in all_() if p.tag.startswith(tag)]; p=min(L,key=lambda p:np.hypot(p.c[0]-x,p.c[1]-y)); print(p.id,p.c.round(2),p.tag)
S=760; f=S/2/np.tan(np.radians(fov/2)); out=[]
for a in sys.argv[6:]:
    q=a.split(','); t=np.array([float(q[0]),float(q[1])]); th=np.arctan2(t[1]-p.c[1],t[0]-p.c[0]); pit=np.radians(float(q[3]) if len(q)>3 else 12); F=np.array([np.cos(th)*np.cos(pit),np.sin(th)*np.cos(pit),np.sin(pit)]); Rr=np.array([np.sin(th),-np.cos(th),0]); U=np.cross(Rr,F)
    X,Y=np.meshgrid(np.arange(S)-S/2+.5,S/2-np.arange(S)-.5); D=F+X[...,None]/f*Rr+Y[...,None]/f*U; im,_=p.sample((p.c+D*30).astype(np.float32)); im=np.clip(im,0,255).astype(np.uint8).copy()
    for a2 in sys.argv[6:]:
        q2=a2.split(','); b=np.array([float(q2[0]),float(q2[1])]); g=float(ground(np.float32([[b[0]]]),np.float32([[b[1]]]))[0,0]); pr=None
        for z in range(0,11):
            v=np.array([*b,g+z])-p.c; d=v@F
            if d<.3: pr=None; continue
            c=(int(S/2+v@Rr/d*f),int(S/2-v@U/d*f)); cv2.circle(im,c,2,(0,0,255) if z%5==0 else (0,255,255),-1)
            if z==0: cv2.putText(im,q2[2],(c[0]+4,c[1]),0,.5,(0,0,255),2)
    out.append(im)
n=min(3,len(out)); 
while len(out)%n: out.append(np.zeros_like(out[0]))
cv2.imwrite(o,np.vstack([np.hstack(out[i:i+n]) for i in range(0,len(out),n)]))
