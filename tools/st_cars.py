# parked cars of the 2025 aerial: along every kerb a 2.2 m strip is unrolled, cars are placed where it is busy, with the colour of their roofs.  st_cars.py i j [view.png]
import sys,json,cv2,numpy as np,shapely,pickle
from shapely.geometry.polygon import orient
R='/home/user/sf/raw/'; PX=.08; DS=.2
road=shapely.from_wkb(pickle.load(open(R+'street.pkl','rb'))[0])
def run(i,j):
    f=f'{R}st/{i}_{j}_'; now=cv2.imread(f+'now.png'); C=cv2.imread(f+'C.png',0); x0,y1=-1408+200*i,-1050+200*j+208; D=(now.astype(np.float32)-128)/90; g=D.mean(-1); hp=g-cv2.GaussianBlur(g,(0,0),5); en=np.sqrt(cv2.GaussianBlur(hp*hp,(0,0),4)); ex=2*D[...,1]-D[...,0]-D[...,2]; ex=cv2.GaussianBlur(ex,(0,0),6)
    S=lambda a,x,y:cv2.remap(a,((x-x0)/PX-.5).astype(np.float32),((y1-y)/PX-.5).astype(np.float32),1,borderValue=0)
    core=shapely.box(x0+8,y1-208,x0+208,y1-8); out=[]; rg=road.intersection(core.buffer(14))
    for q in getattr(rg,'geoms',[rg]):
        if q.geom_type!='Polygon' or q.area<30: continue
        q=orient(q,1.)
        for ring in [q.exterior]+list(q.interiors):
            L=ring.length
            if L<8: continue
            s=np.arange(0,L,DS); P=shapely.get_coordinates(shapely.line_interpolate_point(shapely.simplify(ring,.25),np.minimum(s,shapely.simplify(ring,.25).length))); n=len(P); k=8
            t=np.roll(P,-k,0)-np.roll(P,k,0); t/=np.hypot(*t.T)[:,None]+1e-9; a=np.unwrap(np.arctan2(t[:,1],t[:,0])); m=15; bend=np.abs(np.roll(a,-m)-np.roll(a,m)); bend=np.minimum(bend,np.abs(bend-2*np.pi)); N=np.c_[-t[:,1],t[:,0]]   # inward: the road is on the left of a ccw ring
            ed=np.minimum.reduce([np.abs(P[:,0]-(x0-6)),np.abs(P[:,0]-(x0+222)),np.abs(P[:,1]-(y1+6)),np.abs(P[:,1]-(y1-222))])<.4
            V=np.arange(.25,2.2,.1); X=P[:,0,None]+N[:,0,None]*V; Y=P[:,1,None]+N[:,1,None]*V; E=S(en,X,Y); G=S(ex,X,Y); W=np.arange(2.7,3.7,.1); far=np.median(S(g,P[:,0,None]+N[:,0,None]*W,P[:,1,None]+N[:,1,None]*W),1); dev=np.abs(S(g,X,Y)-far[:,None]); gr=G.mean(1)
            Eo=np.median(S(en,P[:,0,None]+N[:,0,None]*W,P[:,1,None]+N[:,1,None]*W),1); Q_=lambda v:cv2.blur(v[:,None].astype(np.float32),(1,9)).ravel(); gn=1+np.clip(-Q_(far)-.3,0,.9)*1.1; eo=Q_(Eo); EE=[Q_(S(en,X-N[:,0,None]*z,Y-N[:,1,None]*z).mean(1)) for z in(0,.45,.9,-.35)]; wide=[cv2.blur(e[:,None],(1,71)).ravel()-(.012 if z else 0) for z,e in enumerate(EE)]; pick=np.argmax(wide,0); ei=np.stack(EE)[pick,np.arange(n)]*gn; eo=eo*gn; sc=np.clip((ei-.85*eo)/.085,-.5,1.6)*.7+np.clip(Q_(dev.mean(1))/.35,0,1.2)*.35-.62; sc-=.5*np.clip((eo-.09)/.05,0,2); bad=(bend>.16)|ed|(S(C.astype(np.float32),X[:,8:9],Y[:,8:9]).ravel()<.5); bad|=S(C.astype(np.float32),(P[:,0]+N[:,0]*5)[:,None],(P[:,1]+N[:,1]*5)[:,None]).ravel()!=1; tree=gr>.1; sc[tree]=.04; sc[bad]=-3
            # best row of cars, 4.2 to 5.6 m long, at least .5 m apart
            c=np.r_[0,sc.cumsum()]; Ls=np.arange(21,29); best=np.zeros(n+1); bk=np.zeros(n+1,int); gap=3; edge=np.abs(np.r_[0,np.diff(cv2.GaussianBlur(sc[None].astype(np.float32),(0,0),1.5)[0]),0])
            for u in range(1,n+1):
                best[u]=best[u-1]; bk[u]=0
                for l in Ls:
                    if u<l: break
                    v=c[u]-c[u-l]-3.2+3*(edge[u]+edge[u-l])-.12*abs(l-23.5); w=best[max(0,u-l-gap)]+v
                    if v>0 and w>best[u]: best[u]=w; bk[u]=l
            u=n
            while u>0:
                if not bk[u]: u-=1; continue
                l=bk[u]; b=(u-l,u); mid=(b[0]+b[1])//2; o=1.12; p=P[mid]+N[mid]*o
                if core.contains(shapely.Point(p)):
                    r=slice(b[0]+l//3,b[1]-l//4); VV=np.arange(.75,1.5,.1)-(0,.45,.9,-.35)[int(np.bincount(pick[b[0]:b[1]]).argmax())]; XX=P[r,0,None]+N[r,0,None]*VV; YY=P[r,1,None]+N[r,1,None]*VV; col=np.stack([np.median(S(D[...,ch],XX,YY)) for ch in range(3)]); sh=min(0.,float(np.median(far[b[0]:b[1]]))); col=np.clip(118*np.exp(col-sh*.9),14,238); tr=bool(tree[b[0]:b[1]].mean()>.5); out.append([round(p[0],2),round(p[1],2),round(float(np.arctan2(*t[mid][::-1])),3),round(l*DS,1),int(col[2])<<16|int(col[1])<<8|int(col[0]) if not tr else -1])
                u=max(0,b[0]-gap)
    json.dump(out,open(f+'cars.json','w')); return out,x0,y1
if __name__=='__main__':
    import time; T=time.time(); i,j=int(sys.argv[1]),int(sys.argv[2]); o,x0,y1=run(i,j); print(i,j,len(o),'cars',round(time.time()-T,1),'s')
    if len(sys.argv)>3:
        sys.argv=['x']; sys.path.insert(0,'/home/user/sf/tools'); from st_tile import year
        a=year('2025',x0,y1,2700)
        for x,y,t,l,c in o:
            d=np.array([np.cos(t),np.sin(t)]); e=np.array([-d[1],d[0]]); q=np.array([d*l/2+e*.93,d*l/2-e*.93,-d*l/2-e*.93,-d*l/2+e*.93])+[x,y]; cv2.polylines(a,[np.round((q-[x0,y1])*[16/PX,-16/PX]).astype(np.int32)],True,(0,0,255) if c>=0 else (0,255,255),1,cv2.LINE_AA,4); z=np.round((np.array([x,y])-[x0,y1])*[1/PX,-1/PX]).astype(int); cv2.circle(a,tuple(int(v) for v in z),4,(c&255,c>>8&255,c>>16) if c>=0 else (0,255,255),-1)
        cv2.imwrite('/tmp/s/cars.png',a[800:1800,900:2100])
