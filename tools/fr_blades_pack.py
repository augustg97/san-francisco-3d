# the signs that stand out from the walls -> site/skin/b<n>.webp and site/data/blades.json : per sign x,y at the wall, wall direction, outward from,to, height from,to (above sea), colour of its edge, sheet, picture boxes of both faces
import sys,json,glob,os,math,cv2,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); import fr_skin as K; from PIL import Image
R='/home/user/sf/raw/'; FR={f['k']:f for f in K.fronts()}; A={}; [A.update(json.load(open(g))) for g in sorted(glob.glob(R+'blades_[0-9].json'))]; IM=[]; L=[]
for k in sorted(A,key=lambda k:(round(FR[k]['a'][0]/300),FR[k]['a'][1])):
    f=FR[k]; a,e=np.array(f['a']),np.array(f['e']); t=(e-a)/math.dist(a,e)
    for j,r in enumerate(A[k]):
        F={sd:cv2.imread(R+f'blade/{k}_{j}_{sd}.png',-1) for sd in 'lr'}; F={s:i for s,i in F.items() if i is not None}
        if not F: continue
        b=r['b']; w=a+t*r['u']
        # the same sign found from two neighboring fronts
        if any(math.hypot(q['w'][0]-w[0],q['w'][1]-w[1])<1.3 and min(q['z'][1],f['z0']+b[3])-max(q['z'][0],f['z0']+b[2])>.4*(b[3]-b[2]) for q in L[-400:]): continue
        i=next(iter(F.values())); m=i[...,3]>128; ed=m&~cv2.erode(m.astype(np.uint8),np.ones((7,7),np.uint8)).astype(bool); c=np.median(i[ed][:,:3],0) if ed.any() else [60,60,60]
        L.append(dict(k=k,w=w,z=[f['z0']+b[2],f['z0']+b[3]],s=[round(float(v),2) for v in(w[0],w[1],math.atan2(t[1],t[0]),b[0],b[1],f['z0']+b[2],f['z0']+b[3])]+[int(c[2])<<16|int(c[1])<<8|int(c[0])],F=F))
def crisp(i): # contrast of the lettering at one size, inside the outline
    m=cv2.erode((i[...,3]>128).astype(np.uint8),np.ones((5,5),np.uint8))>0; g=cv2.cvtColor(i[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32); d=cv2.GaussianBlur(g,(0,0),1)-cv2.GaussianBlur(g,(0,0),5); return (float(d[m].std()) if m.sum()>200 else 0)*min(1,m.mean()/.45)
B1=0
for q in L:
    F=q['F']
    if len(F)==2:
        c={s:crisp(i) for s,i in F.items()}; b=max(c,key=c.get); o='lr'[b=='l']
        if c[o]<.45*c[b]: del F[o]; B1+=1
print(B1,'signs show their clear side twice')
W=4096; H=2048; sh=[[]]; x=y=rh=0
for q in sorted(L,key=lambda q:-max(i.shape[0] for i in q['F'].values())):
    q['r']={}
    for sd,i in q['F'].items():
        h,w=i.shape[:2]
        if x+w+4>W: x=0; y+=rh+4; rh=0
        if y+h+4>H: sh.append([]); x=y=rh=0
        sh[-1].append((x+2,y+2,i)); q['r'][sd]=[len(sh)-1,x+2,y+2,w,h]; x+=w+4; rh=max(rh,h)
for n,S in enumerate(sh):
    a=np.zeros((H,W,4),np.uint8)
    for x,y,i in S:
        m=i[...,3]>100; _,l=cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL)
        if m.any(): f=np.zeros((l.max()+1,3),np.uint8); f[l[m]]=i[m][:,:3]; i=np.dstack([f[l],i[...,3]])
        p=cv2.copyMakeBorder(i,2,2,2,2,cv2.BORDER_REPLICATE); p[:2,:,3]=p[-2:,:,3]=0; p[:,:2,3]=p[:,-2:,3]=0; p[2:-2,2:-2]=i; a[y-2:y-2+p.shape[0],x-2:x-2+p.shape[1]]=p
    Image.fromarray(cv2.cvtColor(a,cv2.COLOR_BGRA2RGBA)).save(f'/home/user/sf/site/skin/b{n}.webp',quality=78,method=5,exact=True)
[os.remove(g) for g in glob.glob('/home/user/sf/site/skin/b*.webp') if int(os.path.basename(g)[1:-5])>=len(sh)]
json.dump(dict(n=len(sh),W=W,H=H,s=[q['s']+[q['r'].get('l') or q['r']['r'],q['r'].get('r') or q['r']['l']] for q in L]),open('/home/user/sf/site/data/blades.json','w'),separators=(',',':')); print(len(L),'signs',len(sh),'sheets',[os.path.getsize(f'/home/user/sf/site/skin/b{n}.webp')>>10 for n in range(len(sh))])
