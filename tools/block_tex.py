# street picture of a block for the page: ground color (paint taken off), paint coverage, tracks. 8 cm.
import cv2,numpy as np,json,sys
from shapely.geometry import LineString,Point; from shapely.ops import unary_union; import shapely
X0,Y0,X1,Y1=-1016,68,-824,260; AX,AY,P=-1080,300,.06; R='/home/user/sf/raw/air25/hyde_'; O='/home/user/sf/site/blk/'; import os; os.makedirs(O,exist_ok=True)
a=cv2.imread(R+'bare.png').astype(np.float32); pa=cv2.imread(R+'paint.png').astype(np.float32)/255; med=cv2.imread(R+'clean.png').astype(np.float32); H,W=a.shape[:2]
ix=lambda x0,y0,x1,y1:(slice(int((AY-y1)/P),int((AY-y0)/P)),slice(int((x0-AX)/P),int((x1-AX)/P)))
# lettering kept as the years agree on it
for b in [(-904.6,171.2,-896.6,177.2)]:
    i=ix(*b); m=med[i].mean(-1); g=np.percentile(m,30); c=np.clip((m-g-12)/(np.percentile(m,97)-g-12),0,1); pa[i][...,0]=c; pa[i][...,1]=0; bg=a[i]; bg[...]=np.where((m>g+10)[...,None],np.median(med[i][m<g+8],0),med[i])
# drop leftovers of parked cars along the curbs, away from the crossings
M=np.array(json.load(open('/home/user/sf/raw/fit.json'))); L=lambda c:np.c_[np.array(c,float)[:,0]+122.407,np.array(c,float)[:,1]-37.789,np.ones(len(c))]@M
near=np.zeros((H,W),np.uint8)
for r in json.load(open('/home/user/sf/raw/curb/emxt-b6yg.json')):
    g=r['the_geom']; 
    for c in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']): cv2.polylines(near,[np.round((L(c)-[AX,AY])*[1/P,-1/P]).astype(np.int32)],False,255,int(5.2/P))
cx=np.zeros((H,W),np.uint8); cv2.circle(cx,(int((-914+1080)/P),int((300-171)/P)),int(17/P),255,-1); pa[(near>0)&(cx==0)]*=0
cls=cv2.imread(R+'cls.png',0); pa[cls==0]=0; pa[(cls==2)&(cx==0)]=0
W_=np.array([1.075,1.0,1.0]); g=a.copy(); rd=(cls==1); mu=np.median(g[rd],0); g*=(mu.mean()/mu); print('road grey',mu)
# speckle left by the year picking
g8=g.astype(np.uint8); g8=cv2.bilateralFilter(cv2.medianBlur(g8,3),5,22,2.); d=cv2.resize(g8,None,fx=1/8,fy=1/8,interpolation=cv2.INTER_AREA)
i=ix(X0,Y0,X1,Y1); n=int((X1-X0)/.08); cv2.imwrite(O+'g.jpg',cv2.resize(g8[i],(n,n),interpolation=cv2.INTER_AREA),[1,88]); q=cv2.GaussianBlur(pa,(0,0),.7); cv2.imwrite(O+'p.png',cv2.resize((np.clip(q[i],0,1)*255).astype(np.uint8),(n,n),interpolation=cv2.INTER_AREA)[...,[2,1,0]]); print(n,os.path.getsize(O+'g.jpg'),os.path.getsize(O+'p.png'))
