import sys,json,numpy as np,cv2; sys.path.insert(0,'/home/user/sf/tools'); from pano import ground; from lotwarp import warp; import shapely
from shapely.geometry import Point
P=np.load('/tmp/s/pil.npy'); P=P[(P[:,0]>-1016)&(P[:,0]<-824)&(P[:,1]>68)&(P[:,1]<260)]; P=P[:len(P)//1000*1000]; h=P[:,2]-ground(P[:,0].reshape(-1,1000),P[:,1].reshape(-1,1000)).ravel(); S=json.load(open('/home/user/sf/raw/shapes.json')); ROWS=json.load(open('/home/user/sf/raw/rows.json'))
F=json.load(open('/tmp/s/furn.json')); x0,y0,x1,y1=map(float,sys.argv[1:5]); k=float(sys.argv[5]); g=cv2.imread('/home/user/sf/site/blk/g.jpg'); s=g.shape[0]/192; W=int((x1-x0)*k);H=int((y1-y0)*k)
A=np.float32([[s/k,0,(x0+1016)*s],[0,s/k,(260-y1)*s]]); im=cv2.warpAffine(g,A,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); im=(im*.55).astype(np.uint8)
xy=lambda x,y:(int((x-x0)*k),int((y1-y)*k))
m=(h>2.2)&(h<13)&(P[:,0]>x0)&(P[:,0]<x1)&(P[:,1]>y0)&(P[:,1]<y1)
for x,y,z in np.c_[P[m,:2],h[m]]:
    c=cv2.applyColorMap(np.uint8([[min(255,(z-2)/9*255)]]),cv2.COLORMAP_JET)[0,0].tolist(); cv2.circle(im,xy(x,y),1,c,-1)
def pt(p): q=warp(Point(*p)); return q.x,q.y
C={'m48z-6ji4':(255,255,255),'8vzz-qzz9':(0,255,255),'5buk-jp7b':(0,255,0),'hn4j-6fx5':(255,0,255),'i28k-bkz6':(0,128,255),'jtgq-b7c5':(255,128,0)}
i=0
for f,c in C.items():
    for p,r in F[f]:
        try: p=pt(p)
        except Exception as e: pass
        if not(x0<p[0]<x1 and y0<p[1]<y1): continue
        q=xy(*p); cv2.drawMarker(im,q,c,cv2.MARKER_TILTED_CROSS,9,1); t=(r.get('legend','')[:22]+'|'+r.get('sign_support','')[:9]) if f=='m48z-6ji4' else r.get('post_id','')[-4:]+r.get('meter_type','') if f=='8vzz-qzz9' else f[:3]; cv2.putText(im,t,(q[0]+5,q[1]-3+(i%3)*9),0,.33,c,1); i+=1
for x in range(int(x0//10*10),int(x1),10): cv2.putText(im,str(x),(xy(x,0)[0],10),0,.4,(0,0,255),1); cv2.line(im,(xy(x,0)[0],0),(xy(x,0)[0],H),(70,70,70),1)
for y in range(int(y0//10*10),int(y1),10): cv2.putText(im,str(y),(0,xy(0,y)[1]),0,.4,(0,0,255),1); cv2.line(im,(0,xy(0,y)[1]),(W,xy(0,y)[1]),(70,70,70),1)
cv2.imwrite(sys.argv[6],im)
