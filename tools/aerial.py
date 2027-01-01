import sys; sys.path.insert(0,'/home/user/sf/tools')
from geo import *
from PIL import Image,ImageFilter,ImageEnhance
from scipy import ndimage as nd
W0,S0,DX,DY=-122.4240,37.7780,.0038,.0023; tw,th=1115,851
M_=np.zeros((th*10,tw*10,3),np.uint8)
for i in range(10):
    for j in range(10): M_[(9-j)*th:(10-j)*th,i*tw:(i+1)*tw]=np.asarray(Image.open(f'naip/{i}_{j}.jpg').convert('RGB'))
R=.5; w,h=int((X1-X0)/R),int((Y1-Y0)/R)
X,Y=np.meshgrid(X0+(np.arange(w)+.5)*R,Y1-(np.arange(h)+.5)*R)
A=Mi; lon=(X-M[2,0])*A[0,0]+(Y-M[2,1])*A[1,0]-122.407; lat=(X-M[2,0])*A[0,1]+(Y-M[2,1])*A[1,1]+37.789
cx=(lon-W0)/DX*tw-.5; cy=(S0+10*DY-lat)/DY*th-.5
out=np.stack([nd.map_coordinates(M_[...,k],[cy,cx],order=1,mode='nearest') for k in range(3)],-1).astype(np.uint8)
im=Image.fromarray(out); im.save('/home/user/sf/raw/air.png',compress_level=1); print(im.size, out.mean((0,1)))
# compare georeference with the shipped mosaic
o=Image.open('/home/user/sf/site/real/roof_s.jpg').convert('L'); print(o.size); OX0,OY0,OW,OH=-1240,-600,2800,1444.21
o=np.asarray(o.resize((2800,1444)),float)
n=np.asarray(im.convert('L').crop((int((OX0-X0)/R),int((Y1-(OY0+OH))/R),int((OX0-X0+OW)/R),int((Y1-OY0)/R))).resize((2800,1444)),float)
for (y0,x0) in ((200,300),(200,2000),(900,300),(900,2000),(600,1200)):
    a=o[y0:y0+400,x0:x0+500];b=n[y0:y0+400,x0:x0+500]; f=np.fft.ifft2(np.fft.fft2(a-a.mean())*np.conj(np.fft.fft2(b-b.mean()))).real; k=np.unravel_index(f.argmax(),f.shape); print((y0,x0),[(q+s//2)%s-s//2 for q,s in zip(k,f.shape)], f.max()/np.sqrt(((a-a.mean())**2).sum()*((b-b.mean())**2).sum()))
Image.fromarray(np.hstack([o[600:1000,1200:1800],n[600:1000,1200:1800]]).astype(np.uint8)).save('/tmp/cmp.png')
