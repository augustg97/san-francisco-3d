import sys; sys.path.insert(0,'/home/user/sf/tools')
from geo import *
from PIL import Image,ImageDraw,ImageFilter
n=Image.open('air.png'); o=Image.open('/home/user/sf/site/real/roof_s.jpg').convert('RGB')
OX0,OY0,OW,OH=-1240,-600,2800,1444.21; R=.5
c=n.crop((int((OX0-X0)/R),int((Y1-(OY0+OH))/R),int((OX0-X0+OW)/R),int((Y1-OY0)/R))).resize(o.size).filter(ImageFilter.GaussianBlur(1)); o=o.filter(ImageFilter.GaussianBlur(1))
a=np.asarray(c,float)[::5,::5].reshape(-1,3)/255; b=np.asarray(o,float)[::5,::5].reshape(-1,3)/255
def ft(q): r,g,bl=q.T; return np.stack([np.ones(len(q)),r,g,bl,r*r,g*g,bl*bl,r*g,g*bl,r*bl,r**3,g**3,bl**3],1)
W,_,_,_=np.linalg.lstsq(ft(a),b,rcond=None); print('colour fit err',np.abs(ft(a)@W-b).mean())
N=np.asarray(n,np.float32).reshape(-1,3)/255; O=np.empty_like(N)
for i in range(0,len(N),4000000): O[i:i+4000000]=ft(N[i:i+4000000])@W
O=(np.clip(O,0,1)*255).astype(np.uint8).reshape(n.size[1],n.size[0],3); im=Image.fromarray(O)
im.filter(ImageFilter.UnsharpMask(1.2,60,2)).save('../out/real/roof.jpg',quality=80,optimize=True,progressive=True); im.resize((3100,2230),Image.LANCZOS).save('../out/real/roof_s.jpg',quality=80,optimize=True)
rows=json.load(open('rows.json')); g=im.resize((4650,3345),Image.LANCZOS); d=ImageDraw.Draw(g); k=1.5
for r in rows:
    P=Polygon(np.array(r[16]).reshape(-1,2)/10).buffer(0); lean=1.5
    for q in getattr(P.buffer(lean),'geoms',[P.buffer(lean)]):
        if not q.is_empty: d.polygon([((x-X0)*k,(Y1-y)*k) for x,y in q.exterior.coords],fill=(94,93,87))
g.save('../out/real/ground.jpg',quality=72,optimize=True,progressive=True)
