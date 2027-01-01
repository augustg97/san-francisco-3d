# one street picture free of cars: the yearly aerials are aligned, evened in color, and each spot takes the value the years agree on
import cv2,numpy as np,sys
N=sys.argv[1]; R=f'/home/user/sf/raw/air25/{N}_'; Y=[('2025',1.6),('2024',1.5),('2023',1.3),('2022',1.2),('2021',1),('2020',1),('2019',.8),('2018',.7),('2017',.6)]
I=[(cv2.imread(R+f'p{y}_rgb8cm.png'),w,y) for y,w in Y]; I=[(a,w,y) for a,w,y in I if a is not None and (a.max(-1)==0).mean()<.02]; ref=I[0][0].astype(np.float32); hs,ws=ref.shape[:2]
hp=lambda a:(lambda g:g-cv2.GaussianBlur(g,(0,0),12))(cv2.cvtColor(a.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)); S=[];W=[]
from pickle import load; import shapely
for a,w,y in I:
    dx,dy={'2017':(1,0),'2018':(2,-2),'2019':(0,-1),'2021':(1,-1),'2022':(1,-1),'2023':(0,-2)}.get(y,(0,0)); a=cv2.warpAffine(a,np.float32([[1,0,-dx],[0,1,-dy]]),(ws,hs),borderMode=cv2.BORDER_REPLICATE).astype(np.float32); print(y,round(dx*.06,2),round(dy*.06,2)); S.append(a);W.append(w)
# even out: match local brightness of road (30 m window, median-like through log mean) to 2025..2023 average
L=[cv2.resize(np.log(a+8),(ws//40,hs//40),interpolation=cv2.INTER_AREA) for a in S]; L=[cv2.GaussianBlur(l,(0,0),9) for l in L]; T=np.median(L[:5],0)
S=np.stack([np.clip(np.exp(np.log(a+8)+cv2.resize((T-l).astype(np.float32),(ws,hs)))-8,0,255).astype(np.uint8) for a,l in zip(S,L)]); W=np.array(W,np.float32)
O=np.zeros_like(S[0]); SD=np.zeros((hs,ws),np.float32)
for i in range(0,hs,512):
    s=S[:,i:i+512]; l=s.astype(np.float32).mean(-1); od=np.argsort(l,0); c=W[od].cumsum(0); ix=(c>=c[-1]*.5).argmax(0); O[i:i+512]=np.take_along_axis(np.take_along_axis(s,od[...,None],0),ix[None,...,None],0)[0]
    SD[i:i+512]=np.median(np.abs(l-np.take_along_axis(np.take_along_axis(l,od,0),ix[None],0)),0)
cv2.imwrite(R+'clean.png',O); cv2.imwrite(R+'sd.png',np.clip(SD*4,0,255).astype(np.uint8)); np.save(R+'years.npy',S)
