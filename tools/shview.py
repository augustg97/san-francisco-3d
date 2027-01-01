import json,sys,numpy as np
from PIL import Image,ImageDraw
G='/home/user/sf/raw/g/'; X0,Y1,R=-1400,1180,.25
O=json.load(open('/home/user/sf/raw/shapes.json')); D=np.load(G+'dsm.npy',mmap_mode='r'); T=np.load(G+'dtm.npy')
xa,ya,w,h,out=*map(float,sys.argv[1:5]),sys.argv[5]; c0,r0=int((xa-X0)/R),int((Y1-ya)/R); n,m=int(w/R),int(h/R)
Z=np.asarray(D[r0:r0+m,c0:c0+n]); g=np.repeat(np.repeat(T[r0//4:r0//4+m//4,c0//4:c0//4+n//4],4,0),4,1); im=Image.fromarray(g.astype(np.float32),mode='F'); d=ImageDraw.Draw(im)
for k,(gr,L,_,TT) in O.items():
    for t,P in L:
        for q in P:
            f=[[((q_[i]/10-xa)/R,(ya-q_[i+1]/10)/R) for i in range(0,len(q_),2)] for q_ in q]
            if not any(-50<a<n+50 and -50<b<m+50 for a,b in f[0]): continue
            if len(f[0])>2:
                if len(f)==1: d.polygon(f[0],fill=gr+t)
                else:
                    mk=Image.new('1',im.size); e=ImageDraw.Draw(mk); e.polygon(f[0],fill=1); [e.polygon(x,fill=0) for x in f[1:] if len(x)>2]; im.paste(gr+t,(0,0),mk)
a_=np.array(im)
import scipy.interpolate as si
for k,(gr,L,_,TT) in O.items():
    for t0,V,F,rim in TT:
        V=np.array(V).reshape(-1,3)/10; q=np.c_[(V[:,0]-xa)/R,(ya-V[:,1])/R]
        if q[:,0].max()<0 or q[:,0].min()>n or q[:,1].max()<0 or q[:,1].min()>m: continue
        import matplotlib.tri as mt
        x0,x1,y0,y1=max(0,int(q[:,0].min())),min(n,int(q[:,0].max())+1),max(0,int(q[:,1].min())),min(m,int(q[:,1].max())+1); f=mt.LinearTriInterpolator(mt.Triangulation(q[:,0],q[:,1],np.array(F).reshape(-1,3)),V[:,2]+gr); X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); z=f(X,Y); s=a_[y0:y1,x0:x1]; s[~z.mask]=z.data[~z.mask]
im=a_
def sh(z): gy,gx=np.gradient(z); return np.clip(np.clip(120+np.clip(gy*60-gx*60,-90,90),0,255)*.6+np.clip(z-z.min(),0,150)/150*110,0,255).astype(np.uint8)
Image.fromarray(np.hstack([sh(Z),sh(np.asarray(im))])).save(out)
