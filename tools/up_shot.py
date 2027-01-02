# straight-on pictures of the upper walls picked by up_pick.py -> raw/up/<building>_<k>.jpg and raw/up_meta.json {name: [width m, height m, photo, by, distance, pose cost]}
import sys,json,os,time; sys.path.insert(0,'/home/user/sf/tools'); import fr_pose as P; from fr_shot import *; from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
os.makedirs(R+'up',exist_ok=True); B=json.load(open('/home/user/sf/site/data/buildings.json')); Q={q['id']:q for n in('mly_box','mly_mid') for q in json.load(open(R+n+'.json'))}
def one(j):
    i,L=j; f=f'/tmp/mly/{i}.jpg'; o=[]
    if not os.path.exists(f): return o
    try:
        P.solve(Q[i]); ps,p=pose(Q[i])
        if p[4]<=4:
            Pn=Pano(Q[i],ps); Pn._i=cv2.imread(f); Pn.H,Pn.W=Pn._i.shape[:2]; c=np.array(p[:2])
            for b,k,w in L:
                a,e=np.array(w[:2]),np.array(w[2:]); l=np.hypot(*(e-a)); t=(e-a)/l; n=np.array([t[1],-t[0]]); H=B[b][2]; z=B[b][3]; W=min(l,42.); u=np.clip((c-a)@t,W/2,l-W/2); px=max(.045,(H+4)/900); U=np.arange(u-W/2-1,u+W/2+1,px); Z=np.arange(z+H+3,z-1,-px); uu,zz=np.meshgrid(U,Z)
                im,_=Pn.sample(np.dstack([a[0]+t[0]*uu,a[1]+t[1]*uu,zz]),cv2.INTER_AREA); cv2.imwrite(R+f'up/{b}_{k}.jpg',im,[1,88]); o.append((f'{b}_{k}',[round(float(W+2),1),round(H+4,1),i,Q[i]['creator']['username'],round(float((c-a)@n),1),p[4]]))
    except Exception as x: print('!',i,repr(x)[:100],flush=True)
    os.remove(f); return o
if __name__=='__main__':
    MF=R+'up_meta.json'; meta=json.load(open(MF)) if os.path.exists(MF) else {}; J={}
    for b,v in json.load(open(R+'up_pick.json')).items():
        for k,(s,i,w) in enumerate(v):
            if f'{b}_{k}' not in meta: J.setdefault(i,[]).append((int(b),k,w))
    J=list(J.items()); J=J[:int(sys.argv[1])] if len(sys.argv)>1 else J; print(len(J),'photos',flush=True); P.roofs(); t=time.time()
    for s in range(0,len(J),90):
        A=J[s:s+90]
        with ThreadPoolExecutor(24) as T: list(T.map(D.raw,[i for i,_ in A])); list(T.map(fetch,[i for i,_ in A]))
        with ProcessPoolExecutor(4) as T: [meta.update(dict(o)) for o in T.map(one,A,chunksize=4)]
        json.dump(meta,open(MF,'w')); print(s+len(A),len(meta),'%.0fs'%(time.time()-t),flush=True)
