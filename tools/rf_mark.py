# a marking sheet: photo with numbered finds beside the relief, metres along the edges. rf_mark.py <n> ; centres in tools/rf_lab/tiles.json
import sys; sys.path.insert(0,'/home/user/sf/tools'); from rf_mosaic import *; import rf_cand as K
D='/home/user/sf/tools/rf_lab/'; T=json.load(open(D+'tiles.json')); n=int(sys.argv[1]); x0,y0=T[n]; S_=32; k=30; x1,y1=x0+S_,y0+S_
im,r,sh,idb=mosaic(x0,y0,x1,y1,k); L=[]
for i in np.unique(idb):
    if i<0: continue
    v=K.one(int(i))
    if not v: continue
    for o,*_ in v[0]:
        if x0<o[0]<x1 and y0<o[1]<y1 and not(o[16]==0 and o[8]<4 and o[5]<.3) and not(o[16]>0 and o[2]*o[3]<.4) and not(o[9]>.6 and min(o[2],o[3])<.45): L.append([round(float(t),3) for t in o])
L.sort(key=lambda o:(-round(o[1]/4),o[0])); json.dump(L,open(D+f'c{n}.json','w'))
a=cv2.applyColorMap((np.clip(r/3,0,1)*225+20).astype(np.uint8),cv2.COLORMAP_TURBO); a=(a*.4+sh[...,None]*255*.6); a[idb<0]*=.4; a=a.astype(np.uint8); im=np.clip(im*1.15,0,255).astype(np.uint8); im[idb<0]=(im[idb<0]*.5).astype(np.uint8)
CL={0:(60,255,60),1:(255,255,0),2:(80,160,255)}
for j,o in enumerate(L):
    c,s=math.cos(o[4]),math.sin(o[4]); p=np.array([((o[0]+u*o[2]/2*c-v*o[3]/2*s-x0)*k,(y1-o[1]-u*o[2]/2*s-v*o[3]/2*c)*k) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]).astype(np.int32); q=CL[int(o[16])]
    cv2.polylines(im,[p],1,q,1,cv2.LINE_AA); cv2.polylines(a,[p],1,(255,255,255),1)
    X,Y=int(p[:,0].max())+1,int(p[:,1].min())+8; X=min(X,S_*k-22); cv2.putText(im,str(j),(X,Y),0,.38,(0,0,0),3,cv2.LINE_AA); cv2.putText(im,str(j),(X,Y),0,.38,q,1,cv2.LINE_AA)
for b in(im,a):
    for v in range(4,S_,4): cv2.putText(b,str(v),(v*k-8,10),0,.38,(0,0,255),1,cv2.LINE_AA); cv2.putText(b,str(v),(0,S_*k-v*k+4),0,.38,(0,0,255),1,cv2.LINE_AA); cv2.line(b,(v*k,12),(v*k,18),(0,0,255),1); cv2.line(b,(18,S_*k-v*k),(24,S_*k-v*k),(0,0,255),1)
cv2.imwrite(f'/tmp/s/m{n}.png',np.hstack([im,a])); print(n,len(L))
