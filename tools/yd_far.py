# after yd_seg and st_make: the drawn lots go into the picture used from afar (site/real/ortho_s.jpg) and their lawns and beds into the class map (site/real/cls.png, cls_s.png)
# starts from raw/ortho_s0.jpg and raw/cls0.png, kept copies of the two as they were before the yards were drawn
import sys,os,shutil; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; from yd_alb import ALL
S='/home/user/sf/site/real/'
for a,b in(('ortho_s.jpg','ortho_s0.jpg'),('cls.png','cls0.png')):
    if not os.path.exists(R+b): shutil.copy(S+a,R+b)
O=cv2.imread(R+'ortho_s0.jpg'); C=cv2.imread(R+'cls0.png')[...,:3]; H,W=O.shape[:2]; h,w=C.shape[:2]; print(O.shape,C.shape)
def cover(img,w_,h_,sx,sy,x0,y1,px_):   # resample a tile picture (x0,y1 upper left, px_ m) onto the big grid; -> slice, values
    a=max(0,int((x0+1400)/sx)); b=min(w_,int(np.ceil((x0+1400+img.shape[1]*px_)/sx))); c=max(0,int((1180-y1)/sy)); d=min(h_,int(np.ceil((1180-y1+img.shape[0]*px_)/sy)))
    M=np.float32([[sx/px_,0,(a*sx-1400-x0+sx/2)/px_-.5],[0,sy/px_,(y1-1180+c*sy+sy/2)/px_-.5]]); k=max(1,int(round(sx/px_))); f=cv2.blur(img,(k,k)); return np.s_[c:d,a:b],cv2.warpAffine(f,M,(b-a,d-c),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
for i,j in ALL:
    f=f'{R}yd/l_{i}_{j}.png'
    if not os.path.exists(f): continue
    L=cv2.imread(f,-1); P=json.load(open(f'{R}yd/p_{i}_{j}.json')); k=np.array(['']+[p[0] for p in P])[L]; x0,y1=rc(i,j); L[:64]=L[:,:64]=0; L[-64:]=0; L[:,-64:]=0; In=np.zeros(L.shape,np.float32); In[64:-64,64:-64]=1
    t=cv2.imread(f'{R}st_c/c_{i}_{j}.jpg').astype(np.float32); z=.125/.127; t=cv2.warpAffine(t,np.float32([[z,0,-6.4/.127],[0,z,-6.4/.127]]),L.shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    s,v=cover(t,W,H,3100/W,2230/H,x0,y1,.125); _,m=cover((L>0).astype(np.float32),W,H,3100/W,2230/H,x0,y1,.125); a=np.clip(m*1.6-.3,0,1)[...,None]; O[s]=np.round(O[s]*(1-a)+v*a).astype(np.uint8)
    s,y=cover((L>0).astype(np.float32),w,h,.5,.5,x0,y1,.125); g=cover((k=='g').astype(np.float32),w,h,.5,.5,x0,y1,.125)[1]; p=cover((k=='v').astype(np.float32),w,h,.5,.5,x0,y1,.125)[1]
    U=(L>0).astype(np.uint8); nn,lb,st,_=cv2.connectedComponentsWithStats(U,connectivity=4); wd=st[:,4]*PX*PX>1500; wd[0]=False; wd=cover(wd[lb].astype(np.float32),w,h,.5,.5,x0,y1,.125)[1]>.5
    c=C[s].astype(np.float32)/255; og,op=c[...,2],c[...,1]; on=y>.5     # in parks the mapped lawns and beds stay
    ng=np.where(wd,np.maximum(og,g*(op<.5)),g); np_=np.where(wd,np.where(og>.5,op,np.maximum(op,p)),p); c[...,2]=np.where(on,ng,og); c[...,1]=np.where(on,np_,op); C[s]=np.round(np.clip(c,0,1)*255).astype(np.uint8)
cv2.imwrite(S+'ortho_s.jpg',O,[1,88,2,1]); q=np.round(np.round(C/255*31)*255/31).astype(np.uint8); cv2.imwrite(S+'cls.png',q,[16,9]); z=cv2.resize(C,(w//2,h//2),interpolation=cv2.INTER_AREA); cv2.imwrite(S+'cls_s.png',np.round(np.round(z/255*31)*255/31).astype(np.uint8),[16,9])
for f in('ortho_s.jpg','cls.png','cls_s.png'): print(f,os.path.getsize(S+f)//1000,'KB')
