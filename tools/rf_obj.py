# what stands on each roof, read from the laser scan: raised edges, boxes, pipes ... -> raw/roof/obj_<n>.pkl. usage: rf_obj.py part parts | rf_obj.py show <row>...
import sys,math; sys.path.insert(0,'/home/user/sf/tools'); from rf_lib import *
from scipy import ndimage as nd
from skimage.segmentation import watershed
S=shapes(); MH,ID,DS,VG=grid('mh'),grid('mid'),grid('dsm'),grid('veg'); OUT=R+'roof/'; os.makedirs(OUT,exist_ok=True)
def axis(ring):
    c=np.array(ring+ring[:1]); d=np.diff(c,axis=0); l=np.hypot(*d.T); a=np.arctan2(d[:,1],d[:,0]); k=np.arange(0,90,.5)*np.pi/180; return float(k[int(np.argmax([(l*np.abs(np.cos(2*(a-t)))**24).sum() for t in k]))])
def rect(px,ax):
    "px (x,y) cell centres; the box along the building's lines unless another angle is clearly tighter -> cx,cy,l,w,ang, fill"
    best=None
    for t in [ax]+[ax+math.radians(v) for v in range(10,90,10)]:
        c,s=math.cos(t),math.sin(t); u=px[:,0]*c+px[:,1]*s; v=-px[:,0]*s+px[:,1]*c; u0,u1,v0,v1=u.min()-C/2,u.max()+C/2,v.min()-C/2,v.max()+C/2
        if len(u)>40: u0,u1=np.percentile(u,[1.5,98.5])+np.array([-C/2,C/2]); v0,v1=np.percentile(v,[1.5,98.5])+np.array([-C/2,C/2])
        ar=(u1-u0)*(v1-v0)*(1 if best is None else 1.18)
        if best is None or ar<best[0]: um,vm=(u0+u1)/2,(v0+v1)/2; best=(ar,um*c-vm*s,um*s+vm*c,u1-u0,v1-v0,t)
    _,x,y,l,w,t=best
    if w>l: l,w,t=w,l,t+math.pi/2
    return x,y,l,w,(t+math.pi)%math.pi,len(px)*C*C/max(l*w,1e-3)
def rel(i):
    "height over the roof's own slab, for one building row"
    o=S.get(i)
    if not o or not(o['r'] or o['t']): return None
    P=np.array([p for _,rs in o['r'] for p in rs[0]]+[v[:2] for t in o['t'] for v in t[1]]); c0,r0=int((P[:,0].min()-X0)/C)-8,int((Y1-P[:,1].max())/C)-8; c1,r1=int((P[:,0].max()-X0)/C)+9,int((Y1-P[:,1].min())/C)+9
    c0,r0=max(0,c0),max(0,r0); q=(slice(r0,r1),slice(c0,c1)); m=np.array(ID[q])==i; h=np.array(MH[q]); d=np.array(DS[q])
    if m.sum()<60: return None
    # the slab: a smooth surface through the cells that lie near the modelled level
    lev=np.zeros(m.shape,np.int32); 
    for k,(y,rs) in enumerate(o['r']):
        g=np.zeros(m.shape,np.uint8); cv2.fillPoly(g,[np.round(np.array([((x-X0)/C-c0-.5)*16,((Y1-v)/C-r0-.5)*16] if 0 else [[((x-X0)/C-c0-.5)*16,((Y1-v)/C-r0-.5)*16] for x,v in r])).astype(np.int32) for r in rs],1,cv2.LINE_8,4); lev[(g>0)&m&(np.abs(h-y)<.3)]=k+1
    base=h.copy(); flat=lev>0
    for k in range(1,len(o['r'])+1):
        L=lev==k
        if L.sum()<20: continue
        y=o['r'][k-1][0]; z=d-y; g=L&(np.abs(z)<.45)
        if g.sum()<12: continue
        f=np.zeros_like(z); s=min(14,max(4,math.sqrt(L.sum())/5)); e=np.median(z[g]); f[:]=e
        for it in range(5):
            w=nd.gaussian_filter(g.astype(np.float32),s); f=np.where(w>1e-3,nd.gaussian_filter(np.where(g,z,0).astype(np.float32),s)/np.maximum(w,1e-3),e); g=L&(z-f<(.1 if it else .2))&(z-f>-.35)
            if g.sum()<12: break
        base[L]=(y+f)[L]
    return dict(o=o,m=m,lev=lev,flat=flat,base=base,r=np.where(m,d-base,0).astype(np.float32),d=d,c0=c0,r0=r0,q=q)
def parapets(E,k,ring,y,hole=0):
    "raised edge along each side of one level: [x0,y0,x1,y1,height,width]"
    r,m,d,lev=E['r'],E['m'],E['d'],E['lev']; out=[]; n=len(ring); H,W=r.shape; a=sum(ring[j][0]*ring[(j+1)%n][1]-ring[(j+1)%n][0]*ring[j][1] for j in range(n)); sg=(1 if a>0 else -1)*(-1 if hole else 1) # toward the roof, also round a hole
    at=lambda A,x,v: nd.map_coordinates(A,[(Y1-v)/C-E['r0']-.5,(x-X0)/C-E['c0']-.5],order=0,mode='nearest')
    for j in range(n):
        p,q=np.array(ring[j]),np.array(ring[(j+1)%n]); L=math.hypot(*(q-p))
        if L<.6: out.append(None); continue
        t=(q-p)/L; nn=np.array([-t[1],t[0]])*sg; u=np.arange(.15,L,.25); o=np.arange(-.6,1.9,.125); X=p[0]+t[0]*u[:,None]+nn[0]*o; V=p[1]+t[1]*u[:,None]+nn[1]*o; z=at(d,X,V)-y; 
        outside=np.median(z[:,:1]); near=z[:,2:12].max(1); inner=np.median(z[:,15:],1); step=near-np.maximum(inner,-.2); 
        if np.mean(z[:,0]>.9)>.6: out.append([0,0]); continue     # a taller part of the house stands here
        on=step>.14; h=float(np.median(step[on])) if on.mean()>.55 else 0.; wd=float(np.median((z[:,2:16]-np.maximum(inner,-.2)[:,None]>h*.5).sum(1)[on])*.125) if h else 0
        out.append([round(min(h,2.6),2),round(wd,2)])
    return out
def one(i):
    E=rel(i)
    if E is None: return None
    o,m,r,lev=E['o'],E['m'],E['r'],E['lev']; big=max(o['r'],key=lambda t:abs(sum(t[1][0][j][0]*t[1][0][j-1][1]-t[1][0][j-1][0]*t[1][0][j][1] for j in range(len(t[1][0])))))[1][0] if o['r'] else [v[:2] for v in o['t'][0][1]][:4]; ax=axis(list(big))
    par=[[parapets(E,k+1,rg,y,q>0) for q,rg in enumerate(rs)] for k,(y,rs) in enumerate(o['r'])]
    # cells of the raised edge itself
    edge=np.zeros(m.shape,np.uint8)
    for (y,rs),pp in zip(o['r'],par):
        for rg,pr in zip(rs,pp):
            for j,p in enumerate(pr):
                if p and p[0]>.1: a,b=rg[j],rg[(j+1)%len(rg)]; cv2.line(edge,(round(((a[0]-X0)/C-E['c0']-.5)*16),round(((Y1-a[1])/C-E['r0']-.5)*16)),(round(((b[0]-X0)/C-E['c0']-.5)*16),round(((Y1-b[1])/C-E['r0']-.5)*16)),1,max(2,int(2*(p[1]+.15)/C)),cv2.LINE_8,4)
    inn=cv2.erode(m.astype(np.uint8),np.ones((3,3)))>0; lo=np.where(E['flat'],.13,.4); hi=np.array(MH[E['q']]); hi=np.maximum(hi,E['base']); jump=(cv2.dilate(hi.astype(np.float32),np.ones((5,5)))-E['base']>.8)|(cv2.dilate(E['d'].astype(np.float32),np.ones((3,3)))-E['base']>14)
    M=(r>lo)&inn&~((edge>0)&(r<2.6))&~jump; M&=r<14
    lab,n=nd.label(M,np.ones((3,3))); ob=[]
    if n:
        g=cv2.morphologyEx(np.where(M,r,0).astype(np.float32),cv2.MORPH_GRADIENT,np.ones((3,3))); sz=np.bincount(lab.ravel()); sl=nd.find_objects(lab)
        for k in range(1,n+1):
            if sz[k]<2: continue
            s=sl[k-1]; L=lab[s]==k; parts=[L]
            if sz[k]>30: # several things that touch: one piece per flat top
                top=L&(g[s]<.28); ml,mn=nd.label(top); ms=np.bincount(ml.ravel()); keep=[v for v in range(1,mn+1) if ms[v]>=5]
                if len(keep)>1: mk=np.where(np.isin(ml,keep),ml,0); ws=watershed(g[s],mk,mask=L); parts=[ws==v for v in keep]
            for P in parts:
                c=int(P.sum())
                if c<2: continue
                v,u=np.nonzero(P); rr=r[s][P]; px=np.c_[X0+(u+s[1].start+E['c0']+.5)*C,Y1-(v+s[0].start+E['r0']+.5)*C]; x,y,l,w,t,fl=rect(px,ax); h=float(np.percentile(rr,92 if c>12 else 100)); 
                vg=float((np.array(VG[E['q']][s])[P]>0).mean()); mid=float(np.median(rr)); pf=float(np.mean(rr>h-.15)); A_=np.c_[px-px.mean(0),np.ones(c)]; co=np.linalg.lstsq(A_,rr,rcond=None)[0] if c>5 else np.zeros(3); res=float(np.std(rr-A_@co)) if c>5 else 0
                if min(l,w)<.55 and (l>4*w or l>1.6) and vg>.45 and h>.5: # thin and seen through: a rail, a screen or the edge of something
                    if not(l>1.9 and .7<h<2.4): continue
                if h<.2 and c<5 or max(l,w)>3 and fl<.3 and h<.35: continue
                ob.append([round(x,2),round(y,2),round(l,2),round(w,2),round(t,3),round(h,2),round(float(np.median(E['base'][s][P])),2),round(fl,2),c,round(vg,2),round(mid,2),round(pf,2),round(float(co[0]),3),round(float(co[1]),3),round(res,3),int(np.median(lev[s][P]))])
    return dict(i=i,ax=ax,par=par,ob=ob)
if __name__=='__main__':
    if sys.argv[1]=='show':
        for a in sys.argv[2:]:
            q=one(int(a)); print(a,round(q['ax'],2),q['par'],len(q['ob'])); [print(' ',v) for v in q['ob']]
    else:
        a,n=int(sys.argv[1]),int(sys.argv[2]); pickle.dump({i:q for i in sorted(S)[a::n] if (q:=one(i))},open(OUT+f'obj_{a}.pkl','wb')); print(a,'done')
