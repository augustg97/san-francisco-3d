# city aerial photos at 6 cm for a local box, one picture per year -> raw/air25/<name>_<year>.png in local metres (row 0 = north). args: name x0 y0 x1 y1 years...
import json,math,sys,os,io,urllib.request,numpy as np,concurrent.futures as cf,cv2
from PIL import Image
R='/home/user/sf/raw/'; M=np.array(json.load(open(R+'fit.json'))); Mi=np.linalg.inv(M[:2]); name=sys.argv[1]; x0,y0,x1,y1=map(float,sys.argv[2:6]); Z=21; n=2**Z; PX=.06
def ll(x,y): p=(np.stack([np.ravel(x),np.ravel(y)],1)-M[2])@Mi; return p[:,0]-122.407,p[:,1]+37.789
def tile(lon,lat): s=np.sin(np.radians(lat)); return (lon+180)/360*n,(.5-np.log((1+s)/(1-s))/(4*math.pi))*n
W,H=round((x1-x0)/PX),round((y1-y0)/PX); X,Y=np.meshgrid(x0+(np.arange(W)+.5)*PX,y1-(np.arange(H)+.5)*PX); tx,ty=tile(*ll(X,Y)); tx=tx.reshape(H,W);ty=ty.reshape(H,W); a,b,c,d=int(tx.min()),int(ty.min()),int(tx.max())+1,int(ty.max())+1
def get(k):
    yr,i,j=k
    for t in range(4):
        try: return k,np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(f'https://tile.sf.gov/api/tiles/{yr}/{Z}/{i}/{j}',timeout=40).read())).convert('RGB'))
        except Exception as e: err=e
    print(k,err); return k,None
for yr in sys.argv[6:]:
    im=np.zeros(((d-b)*256,(c-a)*256,3),np.uint8)
    for (y,i,j),v in cf.ThreadPoolExecutor(16).map(get,[(yr,i,j) for i in range(a,c) for j in range(b,d)]):
        if v is not None and v.shape[0]!=256: v=cv2.resize(v,(256,256),interpolation=cv2.INTER_AREA)
        if v is not None: im[(j-b)*256:(j-b+1)*256,(i-a)*256:(i-a+1)*256]=v
    o=cv2.remap(im,((tx-a)*256-.5).astype(np.float32),((ty-b)*256-.5).astype(np.float32),cv2.INTER_CUBIC); Image.fromarray(o).save(R+f'air25/{name}_{yr}.png'); print(yr,o.shape,flush=True)
