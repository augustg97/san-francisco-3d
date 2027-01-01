# fronts whose outline zigzags (bays in the footprint) fall through fr_groups.py: runs of uncovered outline pieces -> further fronts at the end of raw/groups.json
import json,math,numpy as np,cv2,sys; sys.path.insert(0,'/home/user/sf/tools'); from pano import ground
R='/home/user/sf/raw/'; G=json.load(open(R+'groups.json')); G=[g for g in G if not g.get('zz')]; B=json.load(open('/home/user/sf/site/data/buildings.json')); M=json.load(open('/home/user/sf/site/data/meta.json')); X0,Y0,S=-1450,-1100,4
box=np.zeros((2350*S,3200*S),'int32')-1; polys=[]
for b in B:
    P=np.array(b[16],float).reshape(-1,2)/10 if b[16] else None; polys.append(P)
    if P is not None: cv2.fillPoly(box,[np.round((P-[X0,Y0])*S).astype('int32')],b[0])
road=np.zeros(box.shape,'uint8')
for q in M['streets']:
    L=q.get('p') or q.get('l') if isinstance(q,dict) else next(v for v in q if isinstance(v,list)); L=np.array(L,float).reshape(-1,2)/10; cv2.polylines(road,[np.round((L-[X0,Y0])*S).astype('int32')],False,1,5)
def rd(p): x,y=int((p[0]-X0)*S),int((p[1]-Y0)*S); return 0<=y<road.shape[0] and 0<=x<road.shape[1] and road[y,x]>0
def at(p): x,y=int((p[0]-X0)*S),int((p[1]-Y0)*S); return box[y,x] if 0<=y<box.shape[0] and 0<=x<box.shape[1] else -1
by={}; [by.setdefault(g['b'],[]).append(g) for g in G]; new=[]
def cov(b,p,q):
    for g in by.get(b,[]):
        a,e=np.array(g['a']),np.array(g['e']); t=(e-a)/g['l']; n=np.array([t[1],-t[0]]); f=[((r-a)@t,(r-a)@n) for r in(p,q)]
        if all(-1.3<u<g['l']+1.3 and -1.9<o<2.3 for u,o in f): return True
    return False
for b,P in zip(B,polys):
    if P is None or len(P)<4: continue
    if len(P)>1 and np.allclose(P[0],P[-1]): P=P[:-1]
    ar=.5*np.sum(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1]); P=P if ar>0 else P[::-1]   # ring runs so that outside is on the right of a->e
    n=len(P); f=[]
    for i in range(n):
        p,q=P[i],P[(i+1)%n]; l=np.hypot(*(q-p)); 
        if l<.15: f.append(1); continue
        t=(q-p)/l; o=np.array([t[1],-t[0]]); m=(p+q)/2; f.append(int(all(at(m+o*k) in(-1,b[0]) for k in(1.5,3,5,7.5)) and at(m+o*6)==-1 and not cov(b[0],p,q)))
    if sum(f)==0 or sum(f)==n and n<5: continue
    s=next((i for i in range(n) if not f[i]),0); i=s; runs=[]; cur=[]
    for k in range(n+1):
        j=(s+k)%n
        if k<n and f[j]: cur.append(j)
        elif cur: runs.append(cur); cur=[]
    for r in runs:
        V=np.array([P[r[0]]]+[P[(j+1)%n] for j in r])
        def split(V):
            # cut where the run turns a corner
            if len(V)<2 or np.hypot(*(V[-1]-V[0]))<3: 
                if len(V)<4: return []
            c=V[-1]-V[0]; l=np.hypot(*c); 
            if l>1e-6:
                t=c/l; o=(V-V[0])@np.array([t[1],-t[0]])
                if np.abs(o).max()<=2.: return [V] if l>=3 else []
                k=int(np.abs(o).argmax()); k=min(max(k,1),len(V)-2)
            else: k=len(V)//2
            return split(V[:k+1])+split(V[k:]) if len(V)>2 else []
        for V2 in split(V):
            c=V2[-1]-V2[0]; t=c/np.hypot(*c); nn=np.array([t[1],-t[0]]); o=(V2-V2[0])@nn; sg=np.hypot(*(V2[1:]-V2[:-1]).T); mo=(o[1:]+o[:-1])/2; al=np.abs(((V2[1:]-V2[:-1])@t))/np.maximum(sg,1e-6)>.97; off=float(np.median(np.repeat(mo[al],np.maximum(1,(sg[al]*4).astype(int))))) if al.any() else float(np.percentile(o,30)); off=min(off,float(np.percentile(o,60)))
            a,e=V2[0]+nn*off,V2[-1]+nn*off; l=float(np.hypot(*(e-a))); g=[float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0]) for p in(a+nn*1.2+t*.4,e+nn*1.2-t*.4,(a+e)/2+nn*1.2)]; w=0
            while w<45 and at((a+e)/2+nn*(w+1.5))in(-1,b[0]): w+=1.5
            if not any(rd((a+e)/2+nn*k) for k in np.arange(0,min(w+1,28),.5)): continue
            sib=[q for q in by.get(b[0],[])]; top=max([q['top'] for q in sib],default=b[3]+b[2]) if sib else b[3]+b[2]
            if len(sib)>1: top=min(sib,key=lambda q:np.hypot(*((np.array(q['a'])+q['e'])/2-(a+e)/2)))['top']
            if top-min(g)<2.5: continue
            new.append(dict(b=b[0],a=a.round(2).tolist(),e=e.round(2).tolist(),l=round(l,2),top=round(top,2),tw=round(top,2),g0=round(min(g),2),g1=round(max(g),2),main=1 if w>9 else 0,pc=[[0,round(l,2),0,round(top,2)]],w=round(w,1),zz=1))
print(len(G),'+',len(new),'main',sum(g['main'] for g in new),'length',round(sum(g['l'] for g in new))); print([ (g['a'],g['e'],g['l'],g['main']) for g in new if g['b'] in(851,)]); json.dump(G+new,open(R+'groups.json','w'),separators=(',',':'))
