# grading of the overhead picture: pavements lose the false tints left by lifted shadows, lawns keep their green
import numpy as np,cv2
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
a=np.asarray(Image.open('/home/user/sf/raw/ortho.png')).astype(np.float32)/255; H,W=a.shape[:2]; w=np.float32([.3,.59,.11])
z=np.load('/tmp/half.npz'); bd=cv2.resize(z['B'].astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST); gm=1-cv2.GaussianBlur(cv2.dilate(bd,np.ones((3,3))).astype(np.float32),(0,0),1)
gn=cv2.resize(cv2.imread('/home/user/sf/site/real/cls.png'),(W,H)).astype(np.float32)/255; green=np.clip((gn[...,1]+gn[...,2])*1.6,0,1)
l=a@w; seam=((a[...,0]-a[...,2]>.1)&(l>.62)).astype(np.uint8); seam=cv2.dilate(seam,np.ones((5,5))).astype(np.float32)*gm*(1-green); m=np.clip(cv2.GaussianBlur(seam,(0,0),1.2),0,1)[...,None]
sm=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); sg=cv2.resize(1-seam,(W//4,H//4),interpolation=cv2.INTER_AREA)[...,None]; f=cv2.GaussianBlur(sm*sg,(0,0),6)/(cv2.GaussianBlur(sg,(0,0),6)[...,None]+1e-3); f=cv2.resize(f,(W,H)); a=a*(1-m)+f*m
l=(a@w)[...,None]; c=a-l; mag=np.abs(c).max(-1); red=np.clip((c[...,0]-.05)/.06,0,1); k=np.clip((mag-.05)/.12,0,1)*.6+.22; import pickle,shapely; st=np.zeros((H,W),np.uint8); S=8
for g in pickle.load(open('/home/user/sf/raw/street.pkl','rb'))[:2]:
    for q in getattr((g_:=shapely.from_wkb(g)),'geoms',[g_]): cv2.fillPoly(st,[np.int32(np.c_[(np.array(r.coords)[:,0]+1400)*W/3100,(1180-np.array(r.coords)[:,1])*H/2230]*S) for r in [q.exterior,*q.interiors]],1,cv2.LINE_8,3)
lot=1-cv2.GaussianBlur(st.astype(np.float32),(0,0),2); warm=np.clip((c[...,0]-.012)/.03,0,1)*lot; k=np.maximum(k,warm*1.25+lot*.45*0); k=np.maximum(np.maximum(k,red),green*1.15)*gm+(1-gm)*1.0
a=(l+c*k[...,None])*(np.float32([1.03,1.,.94])*(1-gm[...,None])+gm[...,None]); a=a*1.12-.12*(1-a)*1.2; b=cv2.GaussianBlur(a,(0,0),1.4); a=np.clip(a+(a-b)*.7,0.03,.97); im=Image.fromarray((a*255).astype(np.uint8))
im.save('/home/user/sf/site/real/ortho.jpg',quality=74,optimize=True,progressive=True); im.resize((4096,2946),Image.LANCZOS).save('/home/user/sf/site/real/ortho_s.jpg',quality=78,optimize=True)
