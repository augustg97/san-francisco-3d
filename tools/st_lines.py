# lane lines as the city paints them: traced bits of paint that run with a street are gathered block by block, each line gets one smooth course,
# is read as solid or broken, and is drawn clean from end to end -> raw/st_lines.json {lines:[{p,k:solid|dash,c,m}], drop:{"i_j":{white:[],yel:[],bars:[],sym:[]}}}
# st_mesh.py draws the lines and leaves the dropped bits out. usage: python3 tools/st_lines.py
import json,glob,re,pickle,numpy as np,shapely
from shapely.geometry import LineString,Point,Polygon
from scipy.spatial import cKDTree
R='/home/user/sf/'; S=json.load(open(R+'site/data/meta.json'))['streets']
RD=shapely.from_wkb(pickle.load(open(R+'raw/street.pkl','rb'))[0]); shapely.prepare(RD)
MK=json.load(open(R+'raw/st_cross_market.json'))+json.load(open(R+'raw/st_cross.json')); Z=[Polygon(o['zone']).buffer(.3) for o in MK if 'zone' in o]+[LineString(o['stop']).buffer(.5) for o in MK if 'stop' in o]; ZT=shapely.STRtree(Z)
PER,DASH=7.32,2.13   # California's broken line in town: 7 feet of paint, 17 feet of gap
Q=[];ID=[]           # samples x,y,direction,color(1 yellow),contrast ; id of the bit each belongs to
IT=[]                # (tile,kind,index,length,center)
tiny=[]
def add(t,k,n,p,c,m):
    L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
    if L[-1]<.6: return
    g=np.linspace(0,L[-1],max(2,int(round(L[-1]/.5))+1)); q=np.c_[np.interp(g,L,p[:,0]),np.interp(g,L,p[:,1])]; k_=min(4,len(q)-1); a=np.array([np.arctan2(*(q[min(len(q)-1,i+k_)]-q[max(0,i-k_)])[::-1]) for i in range(len(q))])
    Q.append(np.c_[q,a,np.full(len(q),c),np.full(len(q),m)]); ID.append(np.full(len(q),len(IT))); IT.append((t,k,n,float(L[-1]),q.mean(0)))
for f in sorted(glob.glob(R+'raw/st/*_paint.json')):
    i,j=map(int,re.findall(r'(\d+)_(\d+)_paint',f)[0]); d=json.load(open(f)); t=f'{i}_{j}'
    for c,k in((0,'white'),(1,'yel')):
        for n,l in enumerate(d[k]):
            if len(l['p'])>1: add(t,k,n,np.array(l['p'],float),c,l['v'])
    def slim(q):
        q=np.array(q,float); e=[q[1]-q[0],q[2]-q[1]]; l=[np.hypot(*v) for v in e]; k=int(l[1]>l[0]); return (q.mean(0),e[k]/(l[k]+1e-9),l[k],l[1-k])
    for n,b in enumerate(d['bars']):
        c,v,l,w=slim(b['q'])
        if w<.5 and l<=1 and not len(ZT.query(Point(c),'within')): tiny.append((t,'bars',n))
        if w<.5 and 1<l<5: add(t,'bars',n,np.array([c-v*l/2,c+v*l/2]),0,b['m'])
    for n,s in enumerate(d['sym']):
        r=[Polygon(q).buffer(0) for q in s['r'] if len(q)>3]
        if len(r)!=1: continue
        g=r[0].minimum_rotated_rectangle
        if g.geom_type!='Polygon' or r[0].area<.5*g.area: continue
        c,v,l,w=slim(np.array(g.exterior.coords)[:4])
        if w<.5 and l<=.8: tiny.append((t,'sym',n))
        if w<.5 and .8<l<5: add(t,'sym',n,np.array([c-v*l/2,c+v*l/2]),0,s['m'])
Q=np.vstack(Q);ID=np.concatenate(ID); print(len(IT),'bits',len(Q),'samples')
inz=np.zeros(len(Q),bool); pt=shapely.points(Q[:,:2]); a,b=ZT.query(pt,'intersects'); inz[a]=1   # paint inside a crosswalk is no lane line
# every sample belongs to the nearest street that runs the same way
C=[];seg=[]
ST={}
for k,t in enumerate(S):
    if t[7]: continue
    P=np.array(t[3],float).reshape(-1,2)/10; d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; L=d[-1]
    if L<20: continue
    u=np.arange(0,L+.01,1.); c=np.c_[np.interp(u,d,P[:,0]),np.interp(u,d,P[:,1])]; g=np.c_[np.interp(u+4,d,P[:,0])-np.interp(u-4,d,P[:,0]),np.interp(u+4,d,P[:,1])-np.interp(u-4,d,P[:,1])]; g/=np.hypot(*g.T)[:,None]+1e-9; ST[k]=(u,c,g,L); C.append(np.c_[c,g]); seg+=[(k,i) for i in range(len(u))]
C=np.vstack(C);seg=np.array(seg); T=cKDTree(C[:,:2]); D,I=T.query(Q[:,:2],k=24,distance_upper_bound=13)
I[~np.isfinite(D)]=0; cs=np.abs(C[I][:,:,2]*np.cos(Q[:,2])[:,None]+C[I][:,:,3]*np.sin(Q[:,2])[:,None]); ok=np.isfinite(D)&(cs>.985); has=ok.any(1)&~inz; f=ok.argmax(1); NN=I[np.arange(len(Q)),f]
own=np.where(has,seg[NN,0],-1); at=seg[NN,1]
v=Q[:,:2]-C[NN,:2]; off=v[:,0]*-C[NN,3]+v[:,1]*C[NN,2]; al=at+v[:,0]*C[NN,2]+v[:,1]*C[NN,3]
used=np.zeros(len(Q),bool); OUT=[]; stat=dict(solid=0,dash=0)
def course(s,o,L):   # smooth course of a line: straight where the block is straight
    b,a=np.polyfit(s,o,1) if np.ptp(s)>18 else (0,np.median(o)); r=o-(a+b*s)
    for _ in range(3):
        k=np.abs(r)<max(.12,2*np.median(np.abs(r)))
        if k.sum()<4 or np.ptp(s[k])<18: break
        b,a=np.polyfit(s[k],o[k],1); r=o-(a+b*s)
    if np.median(np.abs(r))<.16 or np.ptp(s)<40: return lambda x:a+b*x
    kn=np.arange(s.min(),s.max()+10,10); y=np.array([np.median(o[np.abs(s-x)<9]) if (np.abs(s-x)<9).any() else np.nan for x in kn]); g=np.isfinite(y); y=np.interp(kn,kn[g],y[g]); y=np.convolve(np.pad(y,1,'edge'),[.25,.5,.25],'valid'); return lambda x:np.interp(x,kn,y)
def runs(s,gap):   # covered stretches, holes up to gap closed
    s=np.sort(s); k=np.flatnonzero(np.diff(s)>gap); return [(s[a],s[b]) for a,b in zip(np.r_[0,k+1],np.r_[k,len(s)-1])]
for k,(u,c,g,L) in ST.items():
    J=np.flatnonzero(own==k)
    if len(J)<4: continue
    t=S[k]; one=bool(t[6]); free=np.ones(len(J),bool); s=al[J]; o=off[J]; LN=[]
    while True:
        # the strongest line still there, allowed to lean a little against the map's center line
        best=(0,)
        for b in (0,.004,-.004,.008,-.008,.014,-.014,.02,-.02):
            z=o-b*(s-L/2); h,e=np.histogram(z[free],np.arange(-13,13.01,.1)); h=np.convolve(h,np.ones(4),'same'); i=h.argmax(); sc=h[i]-abs(b)*60
            if sc>best[0]: best=(sc,(e[i]+e[i+1])/2,b)
        if best[0]<8: break
        q=free&(np.abs(o-best[2]*(s-L/2)-best[1])<.35)
        if q.sum()<8: break
        F=course(s[q],o[q],L); q=free&(np.abs(o-F(s))<.32)
        if q.sum()<6: free&=~(np.abs(o-best[1])<.35); continue
        near=free&(np.abs(o-F(s))<.75); free&=~near; LN.append((F,s[q],J[q],J[near]))
    # yellow parts the two directions: one yellow course per two-way street (a second one only for a middle lane between two), on a one-way street only its edge
    med_=lambda l:float(np.median(l[0](l[1]))); ys=sorted([l for l in LN if Q[l[2],3].mean()>.4 and abs(med_(l))<(4.5 if not one else 9)],key=lambda l:-len(l[1])); YL=[]
    if ys:
        if one: y=ys[0]; YL=[y] if all(med_(l)>=med_(y)-.5 for l in LN) or all(med_(l)<=med_(y)+.5 for l in LN) else []
        else: YL=[ys[0]]+[l for l in ys[1:] if len(l[1])>.5*len(ys[0][1]) and 2.4<abs(med_(l)-med_(ys[0]))<4.2][:1]
    def reach(F,a,sg,far):   # on to the crosswalk or stop line, if one comes within reach
        for z in np.arange(0,far,.5):
            x=a+sg*z
            if x<0 or x>L: return a
            i=min(max(x,0),L); q=Point(np.interp(i,u,c[:,0])-np.interp(i,u,g[:,1])*F(x),np.interp(i,u,c[:,1])+np.interp(i,u,g[:,0])*F(x))
            if len(ZT.query(q,'within')): return x
        return a
    KL=[]   # broken rows keep a lane's distance: of two rows closer than that the longer one stays
    for l in sorted(LN,key=lambda l:-len(np.unique((l[1]/.5).round()))-(1e4 if any(l is y for y in YL) else 0)):
        r=runs(l[1],2.2); sol=sum(b-a for a,b in r if b-a>7)
        w=[abs(float(np.median(l[0](l[1])-m[0](l[1])))) for m in KL if min(l[1].max(),m[1].max())-max(l[1].min(),m[1].min())>.3*np.ptp(l[1])]
        if w and min(w)<(1.1 if sol>12 else 2.3): used[l[3]]=1; continue
        KL.append(l)
    LN=KL
    for F,sq,jq,jn in LN:
        cov=len(np.unique((sq/.5).round()))*.5; ext=np.ptp(sq); yel=Q[jq,3].mean(); ids=set(ID[jq]); m=float(np.median(Q[jq,4])); mo=float(np.median(F(sq)))
        if len(ids)<2 and cov<9: continue          # one short bit on its own says nothing
        if ext<14: continue
        sol=[(a,b) for a,b in runs(sq,2.2) if b-a>7]; ln=sum(b-a for a,b in sol)
        LNo=dict(st=k,off=mo,cov=cov,ext=ext,yel=yel,ids=ids,m=m); used[jn]=1
        col=int(any(jq is l[2] for l in YL))
        if not col and yel>.7 and ext<25: continue      # a short yellow stroke off the middle: a rail, a curb's shine
        def put(a,b,kind):
            x=np.linspace(a,b,max(2,int((b-a)/3)+1)); i=np.clip(x,0,L); p=np.c_[np.interp(i,u,c[:,0]),np.interp(i,u,c[:,1])]; n=np.c_[-np.interp(i,u,g[:,1]),np.interp(i,u,g[:,0])]; OUT.append(dict(p=(p+n*F(x)[:,None]).round(3).tolist() if np.ndim(F(x)) else (p+n*F(x)).round(3).tolist(),k=kind,c=col,m=round(m,3),st=k)); stat['solid' if kind=='solid' else 'dash']+=b-a
        if ln>.45*ext or col:   # a solid line, worn in places
            r=[x for x in runs(sq,18 if ln>.6*ext else 11) if x[1]-x[0]>5]
            for n,(a,b) in enumerate(r): put(reach(F,a,-1,18) if n==0 else a,reach(F,b,1,18) if n==len(r)-1 else b,'solid')
            continue
        for a,b in sol: put(a,b,'solid')
        r=[(a,b) for a,b in runs(sq,1.2) if not any(a>=x-.1 and b<=y+.1 for x,y in sol)]
        if len(r)<2: 
            for a,b in r: put(a,max(b,a+1.5),'solid')
            continue
        x=np.array([(a+b)/2 for a,b in r]); ph=np.angle(np.exp(2j*np.pi*x/PER).sum())/(2*np.pi)*PER; res=np.abs((x-ph+PER/2)%PER-PER/2); fit=(res<1.2).mean()
        lo,hi=x.min(),x.max()
        if fit>.55:   # the dashes keep the city's spacing: the row is completed between its first and last one
            e0,e1=reach(F,lo,-1,30),reach(F,hi,1,30); lo=e0+2.5 if e0<lo else lo-PER*1.1; hi=e1-2.5 if e1>hi else hi+PER*1.1
            for y in np.arange(ph+PER*np.ceil((lo-ph)/PER),hi,PER):
                if 3<y<L-3 and not any(a-.5<y<b+.5 for a,b in sol): put(y-DASH/2,y+DASH/2,'dash')
        else:
            w=np.clip(np.median([b-a for a,b in r])+.3,1.6,3)
            for y in x: put(y-w/2,y+w/2,'dash')
# a street of three or more lanes whose paint the pictures don't show (resurfaced, trees, traffic) gets the lines its lanes need, at the lane edges of the traffic map
LAY={o['i']:o for o in pickle.load(open(R+'raw/traffic_full/graph.pkl','rb'))['S']}; have={}
for l in OUT: have.setdefault(l['st'],[]).append(l)
ne=[0,0]
for k,o in LAY.items():
    if k not in ST or o.get('tun') or len(o['lay'])<2: continue
    u,c,g,L=ST[k]; lay=sorted(o['lay']); H=[]
    for l in have.get(k,[]):
        q=np.array(l['p']); m=q.mean(0); i=np.argmin(((c-m)**2).sum(1)); H+=[((m-c[i])@np.array([-g[i,1],g[i,0]]),l['c'])]
    for A,B in zip(lay,lay[1:]):
        e=(A[0]+A[1]/2+B[0]-B[1]/2)/2
        if B[0]-A[0]>5.5 or any(abs(h-e)<2.2 for h,_ in H): continue
        opp=A[2]!=B[2]
        if opp and o['w']<12: continue
        ne[opp]+=1; z=[x for x in np.arange(2,L-2,.5) if len(ZT.query(Point(c[int(x)]-0+np.array([-g[int(x),1],g[int(x),0]])*e),'within'))]; lo=max([x for x in z if x<L/2],default=9)+.6; hi=min([x for x in z if x>L/2],default=L-9)-.6
        at_=lambda x:[float(np.interp(x,u,c[:,0])-np.interp(x,u,g[:,1])*e),float(np.interp(x,u,c[:,1])+np.interp(x,u,g[:,0])*e)]
        if hi-lo<8: continue
        if opp: OUT.append(dict(p=[at_(x) for x in np.linspace(lo,hi,max(2,int((hi-lo)/4)))],k='solid',c=1,m=.2,st=k,est=1))
        else:
            for x in np.arange(lo+1.5,hi-DASH,PER): OUT.append(dict(p=[at_(x),at_(x+DASH)],k='dash',c=0,m=.2,st=k,est=1))
print('lines without traced paint: lane',ne[0],'middle',ne[1])
# what is left and crooked goes: bits of a cleaned line, and short strokes that run with no street and have no company
OT=shapely.STRtree([LineString(l['p']) for l in OUT]); drop={}; cnt=np.bincount(ID,minlength=len(IT)); us=np.bincount(ID,used,minlength=len(IT)); iz=np.bincount(ID,inz,minlength=len(IT)); cen=np.array([i[4] for i in IT]); ang=np.array([Q[ID==0][0,2]]*len(IT)); fi=np.r_[0,np.flatnonzero(np.diff(ID))+1]; ang=np.array([np.angle(np.exp(2j*Q[a:b,2]).sum())/2 for a,b in zip(fi,np.r_[fi[1:],len(Q)])]); KT=cKDTree(cen); nd=dict(line=0,stray=0)
with_st=np.bincount(ID,own>=0,minlength=len(IT))/cnt
for n,(t,k,i,l,c) in enumerate(IT):
    if iz[n]>.5*cnt[n]: continue
    if us[n]>.5*cnt[n] or l<5 and len(OT.query(Point(c),'dwithin',distance=.6)): nd['line']+=1
    else:
        if k=='sym' and l>1.7 and with_st[n]<.5 or k=='bars' and (with_st[n]<.5 or l>4): continue
        near=[q for q in KT.query_ball_point(c,5) if q!=n and us[q]<.5*cnt[q] and abs(np.sin(ang[q]-ang[n]))<.12]
        if l>=9 or len(near)>=3: continue
        nd['stray']+=1
    drop.setdefault(t,{}).setdefault(k,[]).append(i)
for t,k,n in tiny: drop.setdefault(t,{}).setdefault(k,[]).append(n)
json.dump(dict(lines=OUT,drop=drop),open(R+'raw/st_lines.json','w')); print(len(OUT),'pieces',{k:round(v) for k,v in stat.items()},'m; dropped',nd)
