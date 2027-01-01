# pictures of every front, piece by piece: raw/rc/<front>_<piece>_<k>.jpg with u0,z1 in raw/rc_meta/<front>.json; nearest to California & Hyde first
import sys,json,os,time; sys.path.insert(0,'/home/user/sf/tools')
import fr_shot as S, fr_pose as P; from fr_shot import *; from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
os.makedirs(R+'rc2',exist_ok=True); os.makedirs(R+'rc_meta',exist_ok=True); G=json.load(open(R+'groups.json')); PK={int(k):v for k,v in json.load(open(R+'pick.json')).items()}; Q=json.load(open(R+'picked.json')); HMAX=42.
def one(job):
    # one photo and all the front pieces it serves
    i,L=job; f=f'/tmp/mly/{i}.jpg'; out=[]
    if not os.path.exists(f): return out
    try:
        q=Q[i]; P.solve(q); ps,p=pose(q); 
        if p[4]>4: return out
        Pn=Pano(q,ps); Pn._i=cv2.imread(f); Pn.H,Pn.W=Pn._i.shape[:2]; m=D.mask(i,2048)
        for gi,s,k in L:
            g=G[gi]; ns=max(1,int(np.ceil(g['l']/12))); w=g['l']/ns; u0=s*w-(1.5 if s==0 else 3.5); u1=(s+1)*w+(1.5 if s==ns-1 else 3.5); a,e=np.array(g['a']),np.array(g['e']); t=(e-a)/g['l']; n=np.array([t[1],-t[0]]); z0=g['g0']-.6; z1=min(g['top']+UPZ,g['g1']+HMAX); U=np.arange(u0,u1,PX)+PX/2; Z=np.arange(z1,z0,-PX)-PX/2; uu,zz=np.meshgrid(U,Z); W=np.dstack([a[0]+t[0]*uu,a[1]+t[1]*uu,zz]); im,d=Pn.sample(W); u,v,_=Pn.uv(W[::4,::4]); mm=cv2.remap(m,u*(2048/Pn.W),v*(1024/Pn.H),cv2.INTER_NEAREST,borderMode=cv2.BORDER_WRAP); nm=f'{gi}_{s}_{k}'; cv2.imwrite(R+f'rc2/{nm}.jpg',im,[1,82]); cv2.imwrite(R+f'rc2/{nm}_m.png',mm); Z2=np.arange(g['g1']+6.5,g['g0']-.3,-.0125); U2=np.arange(u0,u1,.0125); uu,zz=np.meshgrid(U2,Z2); cv2.imwrite(R+f'rc2/{nm}_g.jpg',Pn.sample(np.dstack([a[0]+t[0]*uu,a[1]+t[1]*uu,zz]))[0],[1,80]); o=(np.array(p[:2])-a); out.append([gi,s,k,round(u0,3),round(z1,3),i,round(float(o@t),2),round(float(o@n),2),q['creator']['username'],q['captured_at'],p[4],round(float(ps['c'][2]),2)])
    except Exception as ex: print('!',i,repr(ex)[:120],flush=True)
    os.remove(f); return out
if __name__=='__main__':
    x0,x1,y0,y1=map(float,sys.argv[1:5]); CX,CY=-920,170; I=[i for i in PK if x0<=G[i]['a'][0]<x1 and y0<=G[i]['a'][1]<y1 and not os.path.exists(R+f'rc_meta/{i}.json')]; I.sort(key=lambda i:np.hypot(G[i]['a'][0]-CX,G[i]['a'][1]-CY)); SEC=len(sys.argv)>6
    if SEC:   # second look: another photo for the pieces that something hides in the first one
        I=[]; NEED={}
        for i in PK:
            f=R+f'rc_meta/{i}.json'
            if not os.path.exists(f) or not(x0<=G[i]['a'][0]<x1 and y0<=G[i]['a'][1]<y1): continue
            m=json.load(open(f)); sg={r[0]:0 for r in m}; two={r[0] for r in m if r[1]>0}; n_=set()
            for r in m:
                k=cv2.imread(R+f'rc2/{i}_{r[0]}_{r[1]}_m.png',0)
                if k is None or r[0] in two: continue
                H=k.shape[0]; c=k[int(H*.12):int(H*.8),k.shape[1]//8:-k.shape[1]//8]
                if (~np.isin(c,(0,3))).mean()>.22: n_.add(r[0])
            n_|={r[0] for r in PK[i]}-set(sg)
            fd=R+f'fdet/{i}.json'
            if os.path.exists(fd):   # nothing readable in the first photo: it probably looks past the front
                c_={}
                for d in json.load(open(fd)):
                    if d[2]>.35: c_[d[0]]=c_.get(d[0],0)+1
                n_|={r[0] for j_,r in enumerate(m) if c_.get(j_,0)<2 and r[0] not in two}
            if n_: I.append(i); NEED[i]=n_
        I.sort(key=lambda i:np.hypot(G[i]['a'][0]-CX,G[i]['a'][1]-CY))
    print(len(I),'fronts',flush=True); t=time.time(); P.roofs()
    for b in range(0,len(I),120):
        B=I[b:b+120]; J={}
        for gi in B:
            c={}
            for s,i,u,o,sc in PK[gi]:
                k=c.get(s,0)
                if SEC:
                    if s in NEED[gi] and k in(1,2): J.setdefault(i,[]).append((gi,s,k))
                elif k<1: J.setdefault(i,[]).append((gi,s,k))
                c[s]=k+1
        with ThreadPoolExecutor(24) as T: list(T.map(D.raw,J)); list(T.map(fetch,J))
        with ProcessPoolExecutor(int(sys.argv[5]) if len(sys.argv)>5 else 3) as T: r=[z for o in T.map(one,J.items(),chunksize=4) for z in o]
        M={gi:json.load(open(R+f'rc_meta/{gi}.json')) if SEC else [] for gi in B}; [M[z[0]].append(z[1:]) for z in r]; [json.dump(v,open(R+f'rc_meta/{k}.json','w')) for k,v in M.items()]
        if SEC: [os.path.exists(R+f'{d}/{gi}.json') and os.remove(R+f'{d}/{gi}.json') for gi in B for d in('fdet','ocr')]
        print(b+len(B),len(J),'photos',len(r),'pictures','%.0fs'%(time.time()-t),flush=True)
