# sheets for the sign readers -> raw/ss/out/s###.jpg, t###.jpg (hanging signs) and names.json (ids per sheet, shop names registered in the building)
import sys,json,cv2,os,re,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); import fr_sign as S; from ss_sheet import fit; from multiprocessing import Pool
R='/home/user/sf/raw/ss/'; O=R+'out/'; os.makedirs(O,exist_ok=True)
def put(S_,im,x,y): S_[y:y+im.shape[0],x:x+im.shape[1]]=im
def wide(a):
    n,ids=a; W,H,G=744,176,92; S_=np.full((6*(H+G+36),2*(W+10),3),255,np.uint8)
    for m,i in enumerate(ids):
        x=(m%2)*(W+10)+5; y=(m//2)*(H+G+36)+2; cv2.rectangle(S_,(x-3,y-1),(x+W+3,y+H+G+31),(170,170,170),1); cv2.putText(S_,i,(x+3,y+21),0,.7,(0,0,200),2,16)
        p,d=(cv2.imread(R+f'c/{i}_{t}.png') for t in 'pd')
        if p is not None: put(S_,fit(p,W,H),x,y+27)
        if d is not None: put(S_,fit(d,W,G-4),x,y+27+H+4)
    cv2.imwrite(O+f's{n:03d}.jpg',S_,[cv2.IMWRITE_JPEG_QUALITY,88])
def tall(a):
    n,ids=a; W,H=368,330; S_=np.full((4*(H+34),4*(W+8),3),255,np.uint8)
    for m,i in enumerate(ids):
        x=(m%4)*(W+8)+4; y=(m//4)*(H+34)+2; cv2.rectangle(S_,(x-3,y-1),(x+W+2,y+H+30),(170,170,170),1); cv2.putText(S_,i,(x+3,y+21),0,.7,(0,0,200),2,16)
        for k,t in enumerate('pd'): put(S_,fit(cv2.imread(R+f'c/{i}_{t}.png'),W//2-3,H),x+k*(W//2+1),y+27)
    cv2.imwrite(O+f't{n:03d}.jpg',S_,[cv2.IMWRITE_JPEG_QUALITY,88])
if __name__=='__main__':
    L=json.load(open(R+'list.json')); pos={f['k']:f['a'] for f in S.FP.fronts()}; L=[x for x in L if os.path.exists(R+f'c/{x[0]}_p.png')]; L.sort(key=lambda x:(round(pos.get(x[0].split('-')[0],[0,0])[0]/120),pos.get(x[0].split('-')[0],[0,0])[1],x[0])); nm={}; sh={}
    for x in L:
        nm[x[0]]=[t for t in S.tenants(x[1]) if isinstance(t,str) and not S.person(t)][:8]
    W=[(i//12,[x[0] for x in L[i:i+12]]) for i in range(0,len(L),12)]
    a=json.load(open('/home/user/sf/raw/blade/blades.json')); b=json.load(open('/home/user/sf/site/data/blades.json')); A=[cv2.imread(f'/home/user/sf/raw/blade/b{k}.webp',-1) for k in range(a['n'])]; B=[cv2.imread(f'/home/user/sf/site/real/b{k}.webp',-1) for k in range(b['n'])]; T=[]
    def cut(M,q,c):
        i=M[q[0]][q[2]:q[2]+q[4],q[1]:q[1]+q[3]]; 
        if i.shape[2]==4: m=i[...,3:]/255.; i=(i[...,:3]*m+255*(1-m)).astype(np.uint8)
        cv2.imwrite(c,i)
    for n,(p,q) in enumerate(zip(a['s'],b['s'])):
        for s,k in(('l',8),('r',9)):
            if s=='r' and p[9]==p[8]: continue
            i=f'B{n}{s}'; cut(A,p[k],R+f'c/{i}_p.png'); cut(B,q[k],R+f'c/{i}_d.png'); T.append(i)
    Z=[(i//16,T[i:i+16]) for i in range(0,len(T),16)]
    with Pool(4) as P: P.map(wide,W,chunksize=4); P.map(tall,Z,chunksize=2)
    json.dump({**{f's{n:03d}':{i:nm[i] for i in v} for n,v in W},**{f't{n:03d}':{i:[] for i in v} for n,v in Z}},open(O+'names.json','w'),ensure_ascii=False,indent=0); print(len(L),len(W),len(T),len(Z))
