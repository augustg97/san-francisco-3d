# coarse terrain and one aerial sheet for the bay around the detailed area -> real/far.jpg, real/far.json
import numpy as np,json,rasterio,base64,gzip,os; from PIL import Image; from scipy import ndimage as nd
from rasterio.windows import from_bounds
W0,S0,E0,N0=-122.56,37.66,-122.30,37.92;K=6
im=Image.new('RGB',(560*K,700*K))
for i in range(K):
    for j in range(K): im.paste(Image.open(f'far/{i}_{j}.jpg').resize((560,700)),(i*560,(K-1-j)*700))
d=rasterio.open('dem.tif'); NX,NY=200,250
z=d.read(1,window=from_bounds(W0,S0,E0,N0,d.transform),out_shape=(NY*4,NX*4)); z=np.where(np.isfinite(z)&(z>-50),z,0)
land=z>.6; land=nd.binary_opening(land,iterations=1); 
A=np.asarray(im,float)/255
# haze gathers in the photographs; lift out the seams a little and match the colour of the near sheet
B=np.asarray(Image.open('../out/real/ground.jpg').convert('RGB').resize((775,558)),float)/255
L=np.asarray(Image.fromarray((land*255).astype('uint8')).resize(im.size,Image.BILINEAR),float)/255
near=A[int((.92-.80)/.26*4200*1):,:][:1]  # placeholder row, sizes only
x=lambda lon:int((lon-W0)/(E0-W0)*im.width); y=lambda lat:int((N0-lat)/(N0-S0)*im.height)
s=A[y(37.798):y(37.780),x(-122.422):x(-122.398)].reshape(-1,3); g=B.mean((0,1))/s.mean(0); print('gain',g)
A=np.clip(A*g,0,1); R=np.dstack([A,L]); 
im2=Image.fromarray((A*255).astype('uint8')).resize((2048,2560),Image.LANCZOS); im2.save('../out/real/far.jpg',quality=80)
zz=z.reshape(NY,4,NX,4); lf=land.reshape(NY,4,NX,4).mean((1,3)); h=np.where(lf>.35,np.maximum(1,zz.max((1,3))*.3+zz.mean((1,3))*.7),-6)[::-1]
mw,ms,me_,mn=-122.46,37.745,-122.375,37.830; mi=Image.new('RGB',(512*5,648*5))
for i in range(5):
    for j in range(5): mi.paste(Image.open(f'far/m{i}_{j}.jpg').resize((512,648)),(i*512,(4-j)*648))
mi=Image.fromarray((np.clip(np.asarray(mi,float)/255*g,0,1)*255).astype('uint8')); mi.resize((2048,2592),Image.LANCZOS).save('../out/real/mid.jpg',quality=76)
M=np.array(json.load(open('fit.json'))['M'] if 'M' in open('fit.json').read()[:20] else json.load(open('fit.json')),float).reshape(3,2)
f=lambda lo,la:(np.array([lo+122.407,la-37.789,1])@M).tolist()
o,e,n=f(W0,S0),f(E0,S0),f(W0,N0)
b=np.round(h*2).astype('<i2').tobytes(); q0,q1=f(mw,ms),f(me_,mn); json.dump({'m':[round(q0[0],1),round(q0[1],1),round(q1[0]-q0[0],1),round(q1[1]-q0[1],1)],'nx':NX,'ny':NY,'o':o,'e':[e[0]-o[0],e[1]-o[1]],'n':[n[0]-o[0],n[1]-o[1]],'z':base64.b64encode(gzip.compress(b,9)).decode()},open('../out/real/far.json','w'))
print(o,e,n,os.path.getsize('../out/real/far.jpg'),os.path.getsize('../out/real/far.json'),h.max())
