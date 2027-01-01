import pickle,cv2,numpy as np,json
S,al=pickle.load(open('/tmp/tjs.pkl','rb')); med=np.median(S,0).astype(np.float32); one=S[1].astype(np.float32)
# lettering: one sharp photo, softly blended in
H,W=med.shape[:2]; m=np.zeros((H,W),np.float32); m[272:384,900:1452]=1; m=cv2.GaussianBlur(m,(0,0),6)[...,None]; A=med*(1-m)+one*m
q=40; u=lambda v:(v+2)*q; z=lambda v:(15-v)*q
src=np.float32([[265,79],[1549,101],[1538,389],[265,371]]); dst=np.float32([[u(4.6),z(12.95)],[u(36.7),z(12.95)],[u(36.7),z(5.65)],[u(4.6),z(5.65)]])
R=cv2.warpPerspective(A,cv2.getPerspectiveTransform(src,dst),(W,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE); sh=lambda x:(np.clip(x,0,1)**(1/2.2)*255).astype(np.uint8); I=sh(R); 
V=I.copy()
for k in range(0,15): cv2.putText(V,str(k),(2,int(z(k))+5),0,.5,(0,255,255),1); cv2.line(V,(20,int(z(k))),(W,int(z(k))),(0,255,255),1)
for k in range(0,42,4): cv2.line(V,(int(u(k)),0),(int(u(k)),H),(255,255,0),1); cv2.putText(V,str(k),(int(u(k)),12),0,.5,(0,0,255),1)
cv2.imwrite('/tmp/s/tjf.jpg',V); np.save('/tmp/tjR.npy',R)
P=cv2.getPerspectiveTransform(src,dst); w_=lambda X:cv2.warpPerspective(X.astype(np.float32),P,(W,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
s4,s1=w_(S[4]),w_(S[1]); 
# left wing from the photo with no tree before it
x1=int(u(4.55)); y1,y2=int(z(10.2)),int(z(5.35)); R[y1:y2,int(u(-1)):x1]=s4[y1:y2,int(u(-1)):x1]
y1,y2=int(z(5.35)),int(z(2.6)); x0,x1=int(u(2.0)),int(u(6.9)); R[y1:y2,x0:x1]=s1[y1:y2,x0:x1]; a0,a1=int(u(3.7)),int(u(5.8)); T=np.concatenate([s1[y1:y2,a0:a1],s1[y1:y2,a0:a1][:,::-1]],1); T=np.concatenate([T]*3,1); x1=int(u(6.7)); X0=int(u(-1)); R[y1:y2,X0:x1]=T[:,-(x1-X0):]
R[int(z(8.0)):int(z(5.75)),int(u(3.35)):int(u(4.52))]=R[int(z(8.0)):int(z(5.75)),int(u(3.35))-86:int(u(4.52))-86]
# the street and sidewalk below the wall's foot are the page's own: the wall's last row runs down
for x in range(W):
    uu=x/q-2; b=np.interp(uu,[0,4,7,11,20.9,21,26,28,31.5,32.5,37.8,41],[3.15,3.1,3.0,2.95,2.6,2.55,2.35,1.95,1.75,1.75,1.25,1.05])+.12; y=int(z(b)); R[y:,x]=R[y-6:y,x].mean(0)
R[int(z(3.2)):]=cv2.GaussianBlur(R[int(z(3.2)):],(0,0),.6)
G=np.float32([1.2,1.2,1.2]); 
def cut(k,ua,ub,za,zb,l,top=None):
    im=sh(R*G)[int(round(z(zb))):int(round(z(za))),int(round(u(ua))):int(round(u(ub)))].copy()
    if top is not None: r=int(round((zb-top)*q)); im[:r]=im[r+2:r+4].mean(0).astype(np.uint8)
    cv2.imwrite(f'/home/user/sf/raw/skin/{k}_{l}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,94]); return im
Lw=41.1847
for k,ua,ub,top in(('2136L',0,4.6,9.7),('2136',4.6,36.7,12.95),('2136R',36.7,Lw,10.45)):
    cut(k,ua,ub,-.6,5.75,'a'); cut(k,ua,ub,5.45,top+.7,'b',top if k!='2136' else None); json.dump({'a':[-.6,5.75,.9],'b':[5.45,round(top+.7,2),.9]},open(f'/home/user/sf/raw/skin/{k}.json','w')); open(f'/home/user/sf/raw/skin/{k}.done','w').write('ok')
cv2.imwrite('/tmp/s/tjf.jpg',sh(R*G))
