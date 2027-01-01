# what every object was named, drawn over the photo: rf_peek.py x0 y0 size out.png
import sys; A_=sys.argv; sys.argv=[A_[0]]; import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import rf_pack as K
from rf_mosaic import *
x0,y0,s=float(A_[1]),float(A_[2]),float(A_[3]); k=int(900/s); im,r,sh,idb=mosaic(x0,y0,x0+s,y0+s,k); im=np.clip(im*1.2,0,255).astype(np.uint8); a=np.repeat((sh*255)[...,None],3,2).astype(np.uint8)
COLS=dict(u=(80,255,80),f=(255,255,0),v=(200,200,200),s=(255,80,255),p=(255,80,0),h=(0,165,255),d=(0,255,255),c=(0,0,255),t=(128,0,255),g=(0,180,0),k=(140,180,255),q=(160,160,90),x=(255,255,255),r=(90,90,255),m=(0,0,160))
a_=K.OUT; i=0; n=0
while i<len(a_):
    row=a_[i]; X,Y=a_[i+2]/10,a_[i+3]/10; nl=a_[i+4]; i+=5
    for _ in range(nl): i+=2; e=a_[i]; i+=1+3*e
    nt=a_[i]; i+=1+2*nt; no=a_[i]; i+=1
    for _ in range(no):
        c=K.CL[a_[i]]; x,y,l,w,t,h=X+a_[i+1]/100,Y+a_[i+2]/100,a_[i+3]/100,a_[i+4]/100,a_[i+5]/1e4,a_[i+6]/100; i+=11
        if x0<x<x0+s and y0<y<y0+s:
            n+=1; cs,sn=math.cos(t),math.sin(t); p=np.array([((x+u*l/2*cs-v*w/2*sn-x0)*k,(y0+s-y-u*l/2*sn-v*w/2*cs)*k) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]).astype(np.int32)
            for b in(im,a): cv2.polylines(b,[p],1,COLS[c],1,cv2.LINE_AA); cv2.putText(b,c,(int(p[:,0].max())+1,int(p[:,1].min())+8),0,.42,COLS[c],1,cv2.LINE_AA)
cv2.imwrite(A_[4],np.hstack([im,a])); print(n)
