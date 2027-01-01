# where each roof stands in the aerial photo: slide the laser picture of the roof over the photo -> raw/offs.json
import json,numpy as np,cv2,os
from multiprocessing import Pool
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
os.chdir('/home/user/sf/raw'); X0,Y1=-1400,1180; R=.5
AER=np.asarray(Image.open('/home/user/sf/raw/air.png').convert('L')).astype(np.float32)
I=np.load('g/int.npy',mmap_mode='r'); ID=np.load('g/mid.npy',mmap_mode='r')
B=json.load(open('/home/user/sf/site/data/buildings.json')); GN=json.load(open('/home/user/sf/site/real/shape.json'))['gone']
def job(b):
    i,h=b[0],b[2]
    if str(i) in GN or len(b[16])<6 or h<9: return None
    P=np.array(b[16]).reshape(-1,2)/10; x0,y0=P.min(0); x1,y1=P.max(0)
    if (x1-x0)*(y1-y0)<120: return None
    c0,c1=int((x0-X0)/R),int((x1-X0)/R)+1; r0,r1=int((Y1-y1)/R),int((Y1-y0)/R)+1
    if c0<0 or r0<0: return None
    a=np.asarray(I[r0*2:r1*2,c0*2:c1*2]); m=np.asarray(ID[r0*2:r1*2,c0*2:c1*2])==i
    if a.shape[0]<16 or a.shape[1]<16 or a.shape[0]%2 or a.shape[1]%2 or m.sum()<400: return None
    ok=(a>0)&m; w=cv2.GaussianBlur(ok.astype(np.float32),(0,0),1.2); g=cv2.GaussianBlur(np.where(ok,a,0).astype(np.float32),(0,0),1.2)/np.maximum(w,1e-3); 
    g=g.reshape(g.shape[0]//2,2,-1,2).mean((1,3)); mk=(m.reshape(m.shape[0]//2,2,-1,2).mean((1,3))>.6).astype(np.float32); mk=cv2.erode(mk,np.ones((3,3)))
    if mk.sum()<60: return None
    s=int((.24*h+4)/R); A=AER[max(0,r0-s):r1+s,max(0,c0-s):c1+s]
    if A.shape!=(r1-r0+2*s,c1-c0+2*s): return None
    q=cv2.matchTemplate(A,g.astype(np.float32),cv2.TM_CCOEFF_NORMED,mask=mk); q[~np.isfinite(q)]=-1
    v=np.unravel_index(q.argmax(),q.shape); return [i,round((v[1]-s)*R,2),round(-(v[0]-s)*R,2),round(float(q.max()),3),h,round((x0+x1)/2),round((y0+y1)/2),int(mk.sum())]
if __name__=='__main__':
    with Pool(4) as p: O=[o for o in p.map(job,B,chunksize=30) if o]
    json.dump(O,open('offs.json','w')); a=np.array(O); print(len(a)); 
    t=a[(a[:,4]>45)&(a[:,3]>.55)]; print(len(t)); np.set_printoptions(suppress=True,linewidth=160)
    for x in range(-1400,1700,390):
        for y in range(-1050,1180,560):
            q=t[(t[:,5]>=x)&(t[:,5]<x+390)&(t[:,6]>=y)&(t[:,6]<y+560)]
            if len(q)>2: print(x,y,len(q),'dx/h %.3f±%.3f dy/h %.3f±%.3f'%(np.median(q[:,1]/q[:,4]),np.std(q[:,1]/q[:,4]),np.median(q[:,2]/q[:,4]),np.std(q[:,2]/q[:,4])))
