# red transit and green bike lanes: the coloured patches of all tiles (…_hot.png) followed along each street and joined to whole lanes -> raw/st_lanes.json
import json,glob,re,cv2,numpy as np
from collections import Counter
R='/home/user/sf/raw/'; S=.32; W,H=int(3216/S)+2,int(2416/S)+2; G=np.zeros((H,W),np.uint8); X0,Y1=-1408,-1050+2408
for f in glob.glob(R+'st/*_hot.png'):
    i,j=map(int,re.findall(r'(\d+)_(\d+)_hot',f)[0]); a=cv2.imread(f,0)[25:650,25:650]; x=round((-1400+200*i-X0)/S); y=round((Y1-(-1050+200*j+200))/S); q=G[y:y+625,x:x+625]; q[:]=np.maximum(q,a[:q.shape[0],:q.shape[1]])
O=[]; C=Counter()
for name,w,rw,p,a,b,ow,ped in json.load(open('/home/user/sf/site/data/meta.json'))['streets']:
    if ped or w<6 or name in('Macondray Lane','2nd Street','6th Street'): continue
    P=np.array(p,float).reshape(-1,2)/10; d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; L=d[-1]
    if L<18: continue
    u=np.arange(0,L,1.); x=np.interp(u,d,P[:,0]); y=np.interp(u,d,P[:,1]); tx=np.gradient(x); ty=np.gradient(y); l=np.hypot(tx,ty); tx/=l; ty/=l; o=np.arange(-w/2+.2,w/2-.1,.25)
    X=x[:,None]-ty[:,None]*o; Y=y[:,None]+tx[:,None]*o; k,m=((Y1-Y)/S).astype(int).clip(0,H-1),((X-X0)/S).astype(int).clip(0,W-1); T=G[k,m]
    for g in(1,2):
        Z=T==g; mn,mx=(2.4,9) if g==1 else (1.2,4.5); used=np.zeros(len(o),bool)
        for _ in range(3):
            q=Z.mean(0)*(~used); B=q>max(.16,.45*q.max()); 
            if q.max()<.2: break
            c=int(q.argmax()); s=e=c
            while s>0 and B[s-1]: s-=1
            while e<len(o)-1 and B[e+1]: e+=1
            used[max(0,s-3):e+4]=True; wd=(e-s+1)*.25
            if wd<mn-.6 or wd>mx: continue
            r=Z[:,s:e+1].mean(1)>.5; n=int(r.sum())
            if n<14 or n<.22*L: continue
            I=np.flatnonzero(r); cut=np.flatnonzero(np.diff(I)>45); seg=np.split(I,cut+1); lo,hi=o[s]-.05,o[e]+.05
            if wd<mn: lo,hi=(lo+hi-mn)/2,(lo+hi+mn)/2
            for t in seg:
                if len(t)<8: continue
                z=np.arange(t[0],t[-1]+1,4); z=np.unique(np.r_[z,t[-1]]); A=np.c_[x[z]-ty[z]*lo,y[z]+tx[z]*lo]; D=np.c_[x[z]-ty[z]*hi,y[z]+tx[z]*hi][::-1]; O.append(dict(g=g-1,n=name,p=np.vstack([A,D]).round(2).tolist())); C[(name,'red' if g==1 else 'green')]+=t[-1]-t[0]
json.dump(O,open(R+'st_lanes.json','w')); print(len(O),'lanes'); print({f'{k[0]} {k[1]}':int(v) for k,v in C.most_common()})
