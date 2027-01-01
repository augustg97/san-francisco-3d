import json,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
G='/home/user/sf/raw/g/'; X0,Y1,R=-1400,1180,.25
D=np.load(G+'dsm.npy',mmap_mode='r'); T=np.load(G+'dtm.npy'); B=json.load(open('/home/user/sf/site/data/buildings.json'))
bad=[];rat=[]
for b in B:
    p=np.array(b[16]).reshape(-1,2)/10
    if len(p)<3: continue
    c0,r0=int((p[:,0].min()-X0)/R),int((Y1-p[:,1].max())/R); c1,r1=int((p[:,0].max()-X0)/R)+1,int((Y1-p[:,1].min())/R)+1
    if c0<0 or r0<0 or c1>=D.shape[1] or r1>=D.shape[0]: continue
    m=Image.new('1',(c1-c0,r1-r0)); ImageDraw.Draw(m).polygon([((x-X0)/R-c0,(Y1-y)/R-r0) for x,y in p],fill=1); m=np.asarray(m)
    if m.sum()<20: continue
    m2=nd.binary_erosion(m,iterations=3); m=m2 if m2.sum()>40 else m
    z=np.asarray(D[r0:r1,c0:c1])[m]; g=T[r0//4:r1//4+1,c0//4:c1//4+1].min(); q=np.percentile(z,[10,50,90,99]); rat.append((b[0],b[2],b[3],round(g,1),*[round(v-b[3],1) for v in q],m.sum()*R*R,b[17] or b[11]))
A=[r for r in rat if abs(r[5]-r[1])>max(3,.15*r[1])]
print(len(rat),'differ',len(A)); 
print('gone',[(r[0],r[1],r[5],r[-1]) for r in rat if r[7]<.4*r[1] and r[1]>5][:60])
print('taller',[(r[0],r[1],r[4:8],r[-1]) for r in rat if r[5]>1.4*r[1]+5][:80])
print('bigdiff tall',[(r[0],r[1],r[4:8],r[-1]) for r in sorted(rat,key=lambda r:-r[1])[:90] ])
print('gnd diff',np.percentile([r[3]-r[2] for r in rat],[1,5,50,95,99]))
