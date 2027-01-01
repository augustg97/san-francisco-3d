# the people's pictures on one sheet; colours run on past each piece so that small copies stay clean
import cv2,sys,numpy as np; Z=int(sys.argv[1])
A=np.zeros((2048,4096,4),np.uint8)
for n in range(32):
    a=cv2.imread(f'/home/user/sf/raw/people/{Z*32+n}.png',-1); m=(a.sum(-1)==0).astype(np.uint8); _,l=cv2.distanceTransformWithLabels(m,cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); f=np.zeros((l.max()+1,4),np.uint8); f[l[m==0]]=a[m==0]; a=f[l]; y,x=n//8*512,n%8*512; A[y:y+512,x:x+512]=a
from PIL import Image
Image.fromarray(cv2.cvtColor(A,cv2.COLOR_BGRA2RGBA)).save(f'/home/user/sf/site/real/people{Z}.webp',quality=80,method=5,exact=True)
import os; print(os.path.getsize(f'/home/user/sf/site/real/people{Z}.webp'))
