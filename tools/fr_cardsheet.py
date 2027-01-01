# one picture per front for the model: its photos with a meter grid -> raw/cards2/out/f<front>.jpg and fronts.json (size, year, use)
import json,os,glob,cv2,numpy as np; from multiprocessing import Pool
R='/home/user/sf/raw/'; C_=R+'cards2/'; O=C_+'out/'; os.makedirs(O,exist_ok=True); G=json.load(open(R+'groups.json')); BL=json.load(open('/home/user/sf/site/data/buildings.json'))
def sheet(f):
    i=int(os.path.basename(f)[:-5]); m=json.load(open(f)); g=G[i]; P=[cv2.imread(C_+f'p/{i}_{n}.jpg') for n in range(len(m['ph']))]; P=[p for p in P if p is not None]
    if not P: return None
    k=m['k']; u0,z0,z1=m['u0'],m['z0'],m['z1']; top=g['top']-g['g0']; L=g['l']; h,w=P[0].shape[:2]; T=[]
    for p in P:
        c=np.full((h+26,w+34,3),255,np.uint8); gr=np.percentile(p,97); p=np.clip(p*(min(1.9,235/max(gr,60))),0,255).astype(np.uint8); q=p.copy()
        st=1 if k>26 else 2
        for v in range(0,int(L)+1,st): x=int((v-u0)*k); cv2.line(q,(x,0),(x,h),(255,255,255) if v%5 else (0,255,255),1)
        for v in range(0,int(top)+1,st): y=int((z1-v)*k); cv2.line(q,(0,y),(w,y),(255,255,255) if v%5 else (0,255,255),1)
        p=cv2.addWeighted(p,.72,q,.28,0)
        for x in(int((0-u0)*k),int((L-u0)*k)): cv2.line(p,(x,0),(x,h),(0,0,255),2)
        y=int((z1-top)*k); cv2.line(p,(0,y),(w,y),(0,0,255),1); c[:h,34:]=p
        for v in range(0,int(L)+1,st): cv2.putText(c,str(v),(34+int((v-u0)*k)-5,h+18),0,.45,(0,0,0),1,16)
        for v in range(0,int(top)+1,st): cv2.putText(c,str(v),(4,int((z1-v)*k)+5),0,.45,(0,0,0),1,16)
        T.append(c)
    a=np.hstack(T) if w*len(T)<2000 else np.vstack(T); cv2.imwrite(O+f'f{i}.jpg',a,[1,84]); b=BL[g['b']]
    return i,dict(width=round(L,2),height=round(top,2),built=b[4],use=b[5],seen=max(x[3]+x[4] for x in m['ph'])/2)
if __name__=='__main__':
    with Pool(2) as P: r=[x for x in P.map(sheet,glob.glob(C_+'meta/*.json')) if x]
    json.dump(dict(r),open(O+'fronts.json','w')); print(len(r),sum(x[1]['width']>30 for x in r))
