# the people's pictures on one sheet; colours run on past each piece so that small copies stay clean
import cv2,sys,numpy as np; Z=int(sys.argv[1])
A=np.zeros((2048,4096,4),np.uint8)
import json; from scipy.spatial import cKDTree
def scalp(a,n): # skin under hair takes the hair's colour, or it shines through the gaps between strands
    d=json.load(open(f'/home/user/sf/raw/people/{n}.json')); v=np.array(d['v'],float).reshape(-1,3); u=np.array(d['u'],float).reshape(-1,2)*a.shape[0]; k=np.array(d['k']); ix=np.array(d['i']).reshape(-1,3); h=np.unique(ix[k[ix[:,0]]==5]); 
    if len(h)<50: return a
    F=ix[(k[ix[:,0]]==0)&(v[ix][:,:,1].min(1)>v[:,1].max()-.3)]; c=v[np.unique(F)]; c=np.array([(c[:,0].min()+c[:,0].max())/2,v[:,1].max()-.1,(c[:,2].min()+c[:,2].max())/2]); H=v[h]; q=np.round(u[h]).astype(int).clip(0,a.shape[0]-1); t=a[q[:,1],q[:,0]]; col=np.median(t[t[:,3]>200][:,:3],0) if (t[:,3]>200).any() else np.median(t[:,:3],0)
    T=cKDTree((H-c)/np.linalg.norm(H-c,axis=1,keepdims=True)); R=np.linalg.norm(H-c,axis=1); P=v[F.ravel()]-c; r=np.linalg.norm(P,axis=1); D,j=T.query(P/r[:,None],k=6); ey=v[k==3].mean(0)-c; ey[1]=0; ey/=np.linalg.norm(ey); e=P/r[:,None]; over=(((R[j]>r[:,None]-.004)&(D<.13)).sum(1)>=3)&~((e@ey>.6)&(e[:,1]<.45)); w=over.reshape(-1,3).all(1); m=np.zeros(a.shape[:2],np.uint8)
    for f in F[w]: cv2.fillConvexPoly(m,np.round(u[f]).astype(np.int32),255)
    m=cv2.GaussianBlur(m,(0,0),1.2)[...,None]/255.; a=a.copy(); a[...,:3]=(a[...,:3]*(1-m)+col*m*.9).astype(np.uint8); return a
for n in range(32):
    a=cv2.imread(f'/home/user/sf/raw/people/{Z*32+n}.png',-1); a=scalp(a,Z*32+n); m=(a.sum(-1)==0).astype(np.uint8); _,l=cv2.distanceTransformWithLabels(m,cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); f=np.zeros((l.max()+1,4),np.uint8); f[l[m==0]]=a[m==0]; a=f[l]; y,x=n//8*512,n%8*512; A[y:y+512,x:x+512]=a
from PIL import Image
from scipy.ndimage import distance_transform_edt; import numpy as np
for y in range(0,A.shape[0],512): # under see-through strands stands the nearest hair's own colour: no white fringe in the smaller pictures
    for x in range(0,A.shape[1],512): c=A[y:y+512,x:x+512]; q=distance_transform_edt(c[...,3]<215,return_distances=False,return_indices=True); c[...,:3]=c[q[0],q[1],:3]
Image.fromarray(cv2.cvtColor(A,cv2.COLOR_BGRA2RGBA)).save(f'/home/user/sf/site/real/people{Z}.webp',quality=80,method=5,exact=True)
import os; print(os.path.getsize(f'/home/user/sf/site/real/people{Z}.webp'))
