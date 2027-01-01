# place 360 photos by their skyline: where the sky meets roofs in the photo against the roofs of the laser scan.
import sys; sys.path.insert(0,'/home/user/sf/tools'); import numpy as np,json,cv2,math,os
from numba import njit
import mly_det as D
from pano import local,rod,ground
R='/home/user/sf/raw/'; NA=720; EL=np.radians(np.arange(2,86,.25))
_H=None
def roofs():
    global _H
    if _H is None:
        f=R+'g/roofmax.npy'
        if not os.path.exists(f):
            m=np.load(R+'g/mid.npy',mmap_mode='r'); h=np.load(R+'g/dsm.npy',mmap_mode='r'); v=np.load(R+'g/veg.npy',mmap_mode='r'); a=np.where(np.asarray(m)>=0,np.asarray(h),-99).astype(np.float32); a[np.isnan(a)]=-99; np.save(f,a)
        _H=np.load(f)
    return _H
def observed(m,Rm):  # elevation of the skyline by true direction; nan where a tree, pole or nothing sure stands there
    az=(np.arange(NA)+.5)/NA*2*np.pi; A,E=np.meshgrid(az,EL); d=np.dstack([np.cos(A)*np.cos(E),np.sin(A)*np.cos(E),np.sin(E)])@Rm.T
    lon=np.arctan2(d[...,0],d[...,2]); lat=np.arcsin(np.clip(-d[...,1],-1,1)); h,w=m.shape
    s=m[np.clip(((.5-lat/np.pi)*h).astype(int),0,h-1),((lon/(2*np.pi)+.5)*w).astype(int)%w]      # (el,az)
    sky=(s==1)|(s==7); n=len(EL); top=sky[-8:].mean(0)>.5; ns=~sky; i=n-1-np.argmax(ns[::-1],0); c=s[i,np.arange(NA)]; e=EL[i]+np.radians(.125)
    b3=np.array([(s[max(0,k-6):k+1,a]==3).mean() for a,k in enumerate(i)])
    e[~(top&(c==3)&(b3>.8)&ns.any(0))]=np.nan; return e
@njit(cache=True,fastmath=True)
def prof(H,x,y,z,na,rmax):
    o=np.zeros(na,np.float32); hh,ww=H.shape
    for a in range(na):
        t=(a+.5)/na*2*math.pi; cx=math.cos(t)*4; cy=math.sin(t)*4; X=(x+1400)*4; Y=(1180-y)*4; r=1.5; b=-9.
        while r<rmax:
            i=int(Y-cy*r); j=int(X+cx*r)
            if i<0 or j<0 or i>=hh or j>=ww: break
            q=(H[i,j]-z)/r
            if q>b: b=q
            r+=.2 if r<30 else (.4 if r<80 else 1.)
        o[a]=math.atan(b)
    return o
@njit(cache=True,fastmath=True)
def cost(o,p,ks,cap):  # best turn
    n=len(o); best=1e9; bk=0
    for k in ks:
        s=0.;c=0
        for a in range(n):
            if o[a]==o[a]:
                d=abs(o[a]-p[(a+k)%n]); s+=d if d<cap else cap; c+=1
        if c and s/c<best: best=s/c; bk=k
    return best,bk
@njit(cache=True,fastmath=True,parallel=False)
def grid(H,o,x0,y0,z,G,step,ks,cap,na,rmax):
    n=len(G); C=np.zeros((n,n),np.float32); K=np.zeros((n,n),np.int32)
    for i in range(n):
        for j in range(n):
            p=prof(H,x0+G[j]*step,y0+G[i]*step,z,na,rmax); c,k=cost(o,p,ks,cap); C[i,j]=c; K[i,j]=k
    return C,K
