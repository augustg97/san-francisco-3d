# match every placed photo to the car-free street picture; good matches become anchors for one more solve. -> raw/chk.json
import sys; sys.path.insert(0,'/home/user/sf/tools'); A=sys.argv; sys.argv=['x','marker_geo1']; import pano_fit as pf; from pano_fit import *; sys.argv=A
C1=cv2.imread(R+'air25/hyde_clean.png',0); C2=cv2.imread(R+'air25/hyde_bare.png',0); h2=lambda c:cv2.resize(c,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); pf.REF=(.5*hp(h2(C1))+.5*hp(h2(C2)))
CL=cv2.resize(cv2.imread(R+'air25/hyde_cls.png',0),None,fx=.5,fy=.5,interpolation=cv2.INTER_NEAREST); OUT=((CL==0)).astype(np.uint8)
PO=json.load(open(R+'pose_all.json')); Q={q['id']:q for q in json.load(open(R+'mly_pilot.json'))}
def one(k):
    x,y,a,h,t,v=PO[k]; pf.WHO=t; p=prep(Q[k])
    if p is None: return k,None
    kk=int(1.8/PX); best=(-1,)
    for da in np.radians([-.5,0,.5]):
        o=pf.score(p,x,y,h,a+da,kk); _,w,_,l=cv2.minMaxLoc(o)
        if w>best[0]:
            q=o.copy(); cv2.circle(q,l,5,-1.,-1); best=(float(w),(l[0]-kk)*PX,-(l[1]-kk)*PX,float(a+da),float(q.max()),float(o[kk-2:kk+3,kk-2:kk+3].max()))
    return k,best
if __name__=='__main__':
    ks=[k for k in PO if -1035<PO[k][0]<-835 and 60<PO[k][1]<290] if len(A)<2 else list(PO)
    with Pool(4) as P: r=dict(P.map(one,ks,chunksize=8))
    json.dump(r,open(R+'chk.json','w')); r={k:v for k,v in r.items() if v}; tg={}
    for k,v in r.items(): tg.setdefault(PO[k][4],[]).append(v)
    for t,v in tg.items(): v=np.array(v); d=np.hypot(v[:,1],v[:,2]); s=(v[:,0]>1.12*v[:,4])&(v[:,0]>.15); print(t,len(v),'score',np.percentile(v[:,0],[20,50,80]).round(2),'sure',s.sum(),'shift of sure',np.percentile(d[s],[50,80]).round(2) if s.any() else '')
