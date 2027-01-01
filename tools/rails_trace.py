# cable car tracks: rough centre lines snapped to the aerial by their profile (two rails 1.067 m apart, slot between)
import cv2,numpy as np,json
from scipy.interpolate import splprep,splev
R='/home/user/sf/raw/air25/hyde_'; S=np.load(R+'years.npy',mmap_mode='r'); med=cv2.imread(R+'clean.png',0).astype(np.float32)
lg=np.log(med+12); hp=lg-cv2.GaussianBlur(lg,(0,0),14)
def at(x,y): return cv2.remap(hp,((np.asarray(x)+1080)/.06-.5).astype(np.float32),((300-np.asarray(y))/.06-.5).astype(np.float32),cv2.INTER_LINEAR)
def res(P,ds=.5):
    P=np.array(P,float); 
    if len(P)==2: n=int(np.hypot(*(P[1]-P[0]))/ds); return P[0]+(P[1]-P[0])*np.linspace(0,1,n)[:,None]
    t,_=splprep(P.T,s=.02*len(P),k=3); u=np.linspace(0,1,4000); q=np.array(splev(u,t)).T; l=np.r_[0,np.hypot(*np.diff(q,axis=0).T).cumsum()]; k=np.linspace(0,l[-1],int(l[-1]/ds)); return np.c_[np.interp(k,l,q[:,0]),np.interp(k,l,q[:,1])]
D={'calN':[(-1078,143.3),(-790,188.2)],'calS':[(-1078,140.3),(-790,185.2)],'west':[(-934.2,240+43.7),(-927.3,240),(-923.1,215),(-918.9,186.5),(-918.45,181),(-918.7,177.5),(-919.6,175),(-921,172.5),(-922.1,171),(-923.8,169.5),(-926.2,168),(-928.2,167),(-931.2,166.2),(-935.8,165.35)],'east':[(-931.3,240+43.7),(-924.4,240),(-920.2,215),(-915.6,186.5),(-914.3,181),(-912.9,178),(-910.5,175.5),(-908.2,173.5),(-905.8,172.2),(-903.8,171.6),(-901.8,171.3),(-899.8,171.2),(-896.5,171.3)]}
T=np.arange(-2.2,2.21,.06); out={}
def prof(q):
    d=np.gradient(q,axis=0); d/=np.hypot(*d.T)[:,None]; n=np.c_[-d[:,1],d[:,0]]; return at(q[:,0,None]+n[:,0,None]*T,q[:,1,None]+n[:,1,None]*T),n
for k in('calN','calS'):
    b=None
    for a0 in np.arange(-3,3.01,.1):
        for a1 in np.arange(-3,3.01,.1) if False else [a0+z for z in np.arange(-1,1.01,.1)]:
            P=[(D[k][0][0],D[k][0][1]+a0),(D[k][1][0],D[k][1][1]+a1)]; q=res(P,1.5); q=q[(q[:,0]<-945)|(q[:,0]>-890)]; p,_=prof(q); m=np.clip(p,-.4,.4).mean(0); g=lambda o:m[np.argmin(np.abs(T-o))]; s=-(g(.53)+g(-.53))*.5-g(0)+.5*(g(.27)+g(-.27))+.5*(g(.85)+g(-.85))
            if b is None or s>b[0]: b=(s,P,m)
    print(k,round(float(b[0]),3),np.round(b[1],2).tolist()); print(' ',(b[2][::4]*100).round().astype(int).tolist()); out[k]=np.array(b[1])
json.dump({k:np.round(res(v if k not in out else out[k]),3).tolist() for k,v in D.items()},open('/home/user/sf/raw/rails_hyde.json','w'))
im=cv2.LUT(cv2.imread(R+'clean.png'),np.clip((np.arange(256)-70)*2.4,0,255).astype(np.uint8)); c=im[int((300-245)/.06):int((300-161)/.06),int((-937+1080)/.06):int((-890+1080)/.06)]; c=cv2.resize(c,None,fx=2,fy=2)
for k,v in json.load(open('/home/user/sf/raw/rails_hyde.json')).items(): cv2.polylines(c,[np.round((np.array(v)-[-937,245])*[1/.03,-1/.03]).astype(np.int32)],False,(0,0,255),1,cv2.LINE_AA)
cv2.imwrite('/tmp/s/t3.png',c[1750:])
