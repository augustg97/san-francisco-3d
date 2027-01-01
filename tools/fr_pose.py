# exact place of each picked photo by its skyline -> raw/pose2/<id>.json [x,y,yaw offset,height,cost,share of sky seen,raw x,raw y]
import sys; sys.path.insert(0,'/home/user/sf/tools'); from sky import *
os.makedirs(R+'pose2',exist_ok=True); HT={'marker_geo1':2.45,'GoProMAX3M':2.22,'networklanman':2.0,'milam':1.93,'andreymaznyak':3.05}; G8=np.arange(-7,8)
def solve(q,h=None):
    f=R+f"pose2/{q['id']}.json"
    if os.path.exists(f): return json.load(open(f))
    H=roofs(); m=D.mask(q['id'],1440)
    if m is None: return None
    a,b=q['computed_geometry']['coordinates']; c=local(a,b); o=observed(m,rod(q['computed_rotation'])); ok=float(np.isfinite(o).mean()); u=q['creator']['username']; hs=[h or HT.get(u,2.3)]; ks=np.arange(-14,15); bx,by=c[0],c[1]; z0=float(ground(np.float32([[bx]]),np.float32([[by]]))[0,0])
    if ok<.06: r=[bx,by,0,hs[0],9,ok,c[0],c[1]]
    else:
        o2=o[::2]; C,K=grid(H,o2,bx,by,z0+hs[0],G8,1.,ks//2,np.radians(6),NA//2,220.); C=C+np.radians(.02)*np.hypot(*np.meshgrid(G8,G8)); y,x=np.unravel_index(C.argmin(),C.shape); bx+=G8[x]; by+=G8[y]
        for st in(.4,.13): 
            z=float(ground(np.float32([[bx]]),np.float32([[by]]))[0,0]); g=np.arange(-3,4); C,K=grid(H,o,bx,by,z+hs[0],g,st,ks,np.radians(3),NA,220.); y,x=np.unravel_index(C.argmin(),C.shape); bx+=g[x]*st; by+=g[y]*st; k=int(K[y,x])
        if u not in HT:
            best=(1e9,)
            for hh in np.arange(1.6,3.3,.15):
                cc,kk=cost(o,prof(H,bx,by,z+hh,NA,220.),ks,np.radians(3)); best=min(best,(cc,hh,int(kk)))
            hs=[best[1]]; k=best[2]; C[y,x]=best[0]
        r=[bx,by,k*.5,hs[0],float(np.degrees(C[y,x])),ok,c[0],c[1]]
    r=[round(float(v),3) for v in r]; json.dump(r,open(f,'w')); return r
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor; import time
    Q=json.load(open(R+'picked.json')); ids=sys.argv[1:] or [l.strip() for l in sys.stdin if l.strip()]; ids=[i for i in ids if i in Q and not os.path.exists(R+f'pose2/{i}.json')]; roofs(); t=time.time(); print(len(ids),flush=True)
    for s in range(0,len(ids),400):
        B=ids[s:s+400]
        with ThreadPoolExecutor(24) as P: list(P.map(D.raw,B))
        with ProcessPoolExecutor(4) as P: list(P.map(solve,[Q[i] for i in B],chunksize=8))
        print(s+len(B),'%.0fs'%(time.time()-t),flush=True)
