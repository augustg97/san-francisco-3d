# painted arrows and words: the traced pieces are compared with the standard marks (arrows, letters 2.4 m tall, bicycles), and where one fits it is drawn clean -> raw/st_marks.json
# st_sym.py            finds the marks; st_mesh.py then uses them
import json,glob,re,sys,pickle,numpy as np,shapely,cv2,collections
from multiprocessing import Pool
from shapely.geometry import Polygon,LineString,Point,box
from shapely import affinity as af
R='/home/user/sf/'; PX=.11
cv2.setNumThreads(1)
# ---------- the marks, x right and y ahead, in metres, middle at 0
def arc(cx,cy,rx,ry,a,b,n=10): t=np.radians(np.linspace(a,b,n)); return [(cx+rx*np.cos(q),cy+ry*np.sin(q)) for q in t]
LT={'I':[[(0,0),(0,1)]],'T':[[(-.5,1),(.5,1)],[(0,0),(0,1)]],'L':[[(-.5,1),(-.5,0),(.5,0)]],'E':[[(.5,1),(-.5,1),(-.5,0),(.5,0)],[(-.5,.52),(.35,.52)]],'F':[[(.5,1),(-.5,1),(-.5,0)],[(-.5,.52),(.35,.52)]],
'H':[[(-.5,0),(-.5,1)],[(.5,0),(.5,1)],[(-.5,.5),(.5,.5)]],'N':[[(-.5,0),(-.5,1),(.5,0),(.5,1)]],'M':[[(-.6,0),(-.6,1),(0,.35),(.6,1),(.6,0)]],'W':[[(-.6,1),(-.35,0),(0,.65),(.35,0),(.6,1)]],'V':[[(-.5,1),(0,0),(.5,1)]],'Y':[[(-.5,1),(0,.48),(.5,1)],[(0,.48),(0,0)]],'X':[[(-.5,0),(.5,1)],[(-.5,1),(.5,0)]],'K':[[(-.5,0),(-.5,1)],[(.5,1),(-.5,.42)],[(-.22,.56),(.5,0)]],'A':[[(-.5,0),(0,1),(.5,0)],[(-.3,.3),(.3,.3)]],
'O':[arc(0,.72,.5,.28,0,180)+arc(0,.28,.5,.28,180,360)+[(.5,.72)]],'D':[[(-.5,0),(-.5,1),(0,1)]+arc(0,.7,.5,.3,90,0)+arc(0,.3,.5,.3,0,-90)+[(-.5,0)]],'P':[[(-.5,0),(-.5,1),(0,1)]+arc(0,.76,.5,.24,90,-90)+[(-.5,.52)]],'R':[[(-.5,0),(-.5,1),(0,1)]+arc(0,.76,.5,.24,90,-90)+[(-.5,.52)],[(0,.52),(.5,0)]],
'B':[[(-.5,0),(-.5,1),(0,1)]+arc(0,.77,.45,.23,90,-90)+[(-.5,.54)],[(0,.54)]+arc(0,.27,.5,.27,90,-90)+[(-.5,0)]],'U':[[(-.5,1),(-.5,.28)]+arc(0,.28,.5,.28,180,360)+[(.5,1)]],'C':[arc(0,.72,.5,.28,15,180)+arc(0,.28,.5,.28,180,345)],'G':[arc(0,.72,.5,.28,15,180)+arc(0,.28,.5,.28,180,360)+[(.5,.45),(.05,.45)]],'S':[arc(0,.75,.5,.25,10,180)+arc(0,.75,.5,.25,180,270)[1:]+arc(0,.25,.5,.25,90,0)+arc(0,.25,.5,.25,0,-170)],
'2':[arc(0,.74,.5,.26,170,0)+[(.45,.6),(-.5,0),(.5,0)]],'5':[[(.45,1),(-.45,1),(-.5,.56)]+arc(0,.32,.5,.32,120,-160)],'1':[[(-.25,.8),(0,1),(0,0)]],'0':[arc(0,.72,.5,.28,0,180)+arc(0,.28,.5,.28,180,360)+[(.5,.72)]]}
def word(w,W=.46,H=2.44,gap=.17):
    o=[];x=0
    for c in w:
        k=W*(.25 if c=='I' else 1.2 if c in 'MW' else 1); g=shapely.union_all([LineString([(a*W,b*.75) for a,b in l]).buffer(.055,cap_style='flat',join_style='round') for l in LT[c]]); g=af.scale(g,1,H/.86,origin=(0,0)); o.append(af.translate(g,x+k/2,0)); x+=k+gap
    g=shapely.union_all(o); a,b,c,d=g.bounds; return af.translate(g,-(a+c)/2,-(b+d)/2)
def arrow(): return shapely.union_all([box(-.15,-1.45,.15,.35),Polygon([(-.5,.3),(0,1.45),(.5,.3)])])
def turn(s=1):   # stem that bends, with its head beside it
    c=LineString([(1.02,-1.1),(1.0,-.6)]+arc(-.05,-.6,1.05,1.0,0,62,12)[1:]).buffer(.15,cap_style='flat'); c=LineString([(.95,-1.15),(.93,-.75),(.82,-.3),(.58,.1),(.25,.42),(-.15,.62)]).buffer(.15,cap_style='flat'); h=Polygon([(-1.15,.72),(-.42,1.2),(-.42,.22)]); g=shapely.union_all([c,h]); return g if s>0 else af.scale(g,-1,1,origin=(0,0))
def both(s=1):   # ahead or turn
    g=shapely.union_all([af.translate(arrow(),.35,0),LineString([(.35,-.75),(.2,-.35),(-.1,-.12),(-.4,-.05)]).buffer(.14,cap_style='flat'),Polygon([(-1.1,0),(-.38,.5),(-.38,-.55)])]); return g if s>0 else af.scale(g,-1,1,origin=(0,0))
def chev(y): return LineString([(-.5,y),(0,y+.55),(.5,y)]).buffer(.13,cap_style='flat',join_style='mitre')
def bike():
    w=lambda x:Point(x,0).buffer(.28).difference(Point(x,0).buffer(.17)); b=shapely.union_all([w(-.42),w(.42),LineString([(-.42,0),(-.2,.5),(.28,.5),(.42,0)]).buffer(.05),LineString([(-.2,.5),(0,0),(.28,.5)]).buffer(.05),Point(.12,1.02).buffer(.13),LineString([(-.2,.55),(-.08,.95),(.28,.62)]).buffer(.08)]); return b
def sharrow(): return shapely.union_all([af.translate(af.scale(bike(),.58,1,origin=(0,0)),0,-1.0),chev(.35),chev(.9)])
W1='STOP ONLY BUS TAXI KEEP CLEAR LEFT RIGHT TURN SIGNAL AHEAD PED XING SLOW SCHOOL LANE WAIT BIKE MUNI'.split()
T={'ahead':arrow(),'left':turn(1),'right':turn(-1),'aheadleft':both(1),'aheadright':both(-1),'sharrow':sharrow(),**{w:word(w) for w in W1}}
def ras(g,n):   # polygon -> mask, n = half size in pixels (x,y)
    m=np.zeros((2*n[1]+1,2*n[0]+1),np.float32)
    for q in getattr(g,'geoms',[g]):
        if q.geom_type!='Polygon': continue
        z=np.zeros_like(m,np.uint8); f=lambda c:np.int32((np.c_[np.array(c)[:,0]/PX+n[0],n[1]-np.array(c)[:,1]/PX])*16); cv2.fillPoly(z,[f(q.exterior.coords)]+[f(h.coords) for h in q.interiors],1,cv2.LINE_8,4); m=np.maximum(m,z)
    return m
def cuts(k,g):   # the parts that must all be there
    if k in W1:
        a,b,c,d=g.bounds; n=len(k); return [g.intersection(box(a+(c-a)*i/n,b,a+(c-a)*(i+1)/n,d)) for i in range(n)]
    if k=='ahead': return [g.intersection(box(-9,.3,9,9)),g.intersection(box(-9,-9,9,.3))]
    if k=='sharrow': return [g.intersection(box(-9,.3,9,.85)),g.intersection(box(-9,.85,9,9)),g.intersection(box(-9,-9,9,.3))]
    if k in('left','right'): return list(g.geoms)
    s=1 if k=='aheadleft' else -1; return [g.intersection(box(-9,.55,9,9)),g.intersection(box(-9,-9,9,-.6)),g.intersection(box(*(sorted((-9*s,-.4*s))[0],-.6,sorted((-9*s,-.4*s))[1],.55)))]
CV=dict(ahead=.64,left=.5,right=.5,aheadleft=.56,aheadright=.56,sharrow=.42); OT=dict(ahead=.34,left=.34,right=.34,aheadleft=.3,aheadright=.3,sharrow=.33)
KN=[]
for k,g in T.items():
    for sx in((.94,1.08) if k in W1 else (.93,1.08)):
        for sy in((1,) if k in W1 else (.96,)):
            for flip in(0,1):
                if flip and k in('NO','SHARROW') and False: continue
                q=af.scale(g,sx,sy,origin=(0,0)); q=af.rotate(q,180,origin=(0,0)) if flip else q; a,b,c,d=q.bounds; n=(int(max(-a,c)/PX)+4,int(max(-b,d)/PX)+4); m=ras(q,n); ring=cv2.dilate(m,np.ones((7,7)))-cv2.dilate(m,np.ones((3,3))); hole=1-cv2.dilate(m,np.ones((3,3))); hole=np.where(ring>0,1,hole*.5); hole*=(cv2.dilate(m,np.ones((11,11)))>0); KN.append((k,sx,sy,flip,m/m.sum(),hole/m.sum(),m.sum()*PX*PX,[(lambda z:z/max(1,z.sum()))(ras(af.rotate(af.scale(c_,sx,sy,origin=(0,0)),180*flip,origin=(0,0)),n)) for c_ in cuts(k,g)]))
def block(a):
    i,pts,S=a; P=np.array(pts,float).reshape(-1,2)/10; L=np.hypot(*(P[-1]-P[0]))
    if L<8 or max(LineString([P[0],P[-1]]).distance(Point(p)) for p in P)>1.5: return []
    d=(P[-1]-P[0])/L; n=np.array([d[1],-d[0]]); hw=9; w,h=int(2*hw/PX),int((L+6)/PX); im=np.zeros((h,w),np.float32); z=np.zeros((h,w),np.uint8)
    f=lambda c:(lambda v:np.int32(np.c_[(v@n+hw)/PX,(L+3-v@d)/PX]*16))(np.array(c)-P[0])
    for r in S: cv2.fillPoly(z,[f(q) for q in r],1,cv2.LINE_8,4)
    im=cv2.GaussianBlur(z.astype(np.float32),(0,0),.6); o=[]
    if im.sum()<60: return []
    F0=cv2.copyMakeBorder(im,50,50,50,50,cv2.BORDER_CONSTANT,value=0)
    rows=np.nonzero((cv2.copyMakeBorder(im,50,50,50,50,cv2.BORDER_CONSTANT,value=0)).sum(1)>1)[0]; cutp=np.r_[0,np.nonzero(np.diff(rows)>30)[0]+1,len(rows)]; segs=[(max(0,rows[a]-25),rows[b-1]+26) for a,b in zip(cutp[:-1],cutp[1:])]
    for (r0,r1),(k,sx,sy,fl,m,hole,ar,pt) in ((g,K_) for g in segs for K_ in KN):
        F=F0[r0:r1]
        if m.shape[0]>F.shape[0] or m.shape[1]>F.shape[1]: continue
        A=cv2.matchTemplate(F,m,cv2.TM_CCORR); B=cv2.matchTemplate(F,hole.astype(np.float32),cv2.TM_CCORR); s=A-.6*B
        th=.36
        while 1:
            _,v,_,(x,y)=cv2.minMaxLoc(s)
            if v<th or len(o)>4000: break
            px=(x+m.shape[1]//2-50)*PX-hw; py=L+3-(r0+y+m.shape[0]//2-50)*PX; c=P[0]+n*px+d*py; w_=F[y:y+m.shape[0],x:x+m.shape[1]]; cv=[float((w_*z_).sum()) for z_ in pt]; ot=float(B[y,x]); s[max(0,y-7):y+8,max(0,x-7):x+8]=-1
            if min(cv)>CV.get(k,.47) and ot<OT.get(k,.24): o.append((float(v)*.5+min(cv)*.4+min(.12,.02*ar)-.2*ot,k,sx,sy,fl,float(c[0]),float(c[1]),px,py,i))
    o.sort(reverse=True); K=[]   # the best one at each place
    for q in o:
        if all(np.hypot((q[7]-p[7])/1.6,(q[8]-p[8])/2.1)>1 for p in K): K.append(q)
    ang=float(np.arctan2(d[1],d[0])); return [(*q[:7],ang) for q in K]
def main():
    meta=json.load(open(R+'site/data/meta.json')); SY=[]
    for f in sorted(glob.glob(R+'raw/st/*_paint.json')):
        d=json.load(open(f)); SY+=[[np.array(q) for q in s['r'] if len(q)>3] for s in d['sym']]
    Z=shapely.union_all([Polygon(o['zone']).buffer(.3) for f in('raw/st_cross.json','raw/st_cross_market.json') for o in json.load(open(R+f)) if 'zone' in o]); shapely.prepare(Z); SY=[s for s in SY if s and not Z.contains(Point(s[0].mean(0)))]; t=shapely.STRtree([Polygon(s[0]).buffer(0) for s in SY]); J=[]
    for i,s in enumerate(meta['streets']):
        if s[1]<4.4 or len(s[3])<4: continue
        l=LineString(np.array(s[3],float).reshape(-1,2)/10).buffer(11); J.append((i,s[3],[SY[k] for k in t.query(l)]))
    if len(sys.argv)>1: J=J[::int(sys.argv[1])]
    with Pool(4) as p: O=[q for o in p.imap_unordered(block,J,8) for q in o]
    _V['g']=[shapely.union_all([Polygon(s[0]).buffer(0)]).difference(shapely.union_all([Polygon(h).buffer(0) for h in s[1:]])) if len(s)>1 else Polygon(s[0]).buffer(0) for s in SY]; _V['t']=shapely.STRtree(_V['g']); print('candidates',len(O))
    with Pool(4) as p: O=[q for q in p.imap_unordered(verify,O,16) if q]
    TH={**{w:.53 for w in W1},'MUNI':.63,'BIKE':.63,'LANE':.6,'BUS':.57,'ahead':.66,'left':.54,'right':.54,'aheadleft':.59,'aheadright':.59,'sharrow':.62}; ends=np.array([(l['pts'][-1][0],l['pts'][-1][1]) for l in json.load(open(R+'raw/traffic/traffic.json'))['lanes'] if l.get('stop') and l['stop']['type']=='stop'])
    def ok(q):   # a worn STOP counts where a stop sign stands
        return q[0]>=TH[q[1]] or q[1]=='STOP' and q[0]>.36 and np.hypot(*(ends-np.array(q[5:7])).T).min()<11
    O=[q for q in O if ok(q)]
    # which way the traffic goes: a bike mark looks the same both ways in the traces, so the street decides; a weak arrow against a one-way street is no arrow
    S=[(*a,*b,t[6]) for t in json.load(open(R+'site/data/meta.json'))['streets'] for p in [np.array(t[3],float).reshape(-1,2)/10] for a,b in zip(p[:-1],p[1:])]; S=np.array(S,float); SA=S[:,:2]; SV=S[:,2:4]-SA; SL=np.maximum(np.hypot(*SV.T),1e-6); SU=SV/SL[:,None]
    def way(q):
        h=q[7]+(np.pi if q[4] else 0); d=np.array(q[5:7])-SA; t=np.clip((d*SU).sum(1),0,SL); i=np.hypot(*(d-SU*t[:,None]).T).argmin(); u=SU[i]; w=S[i][4]; c=u@[np.cos(h),np.sin(h)]; side=u[0]*d[i][1]-u[1]*d[i][0]
        if abs(c)<.8 or not w and abs(side)<.7: return 1
        return c*w>0 if w else (side<0)==(c>0)
    N=[]
    for q in O:
        if not way(q):
            if q[1]=='sharrow': q=[*q[:4],not q[4],*q[5:]]
            elif q[0]<.7: continue
        N.append(q)
    O=N
    O.sort(reverse=True); K=[]; g=collections.defaultdict(list)
    for q in O:
        c=(int(q[5]//4),int(q[6]//4))
        if any(np.hypot(q[5]-p[5],q[6]-p[6])<1.7 for a in(-1,0,1) for b in(-1,0,1) for p in g[(c[0]+a,c[1]+b)]): continue
        K.append(q); g[c].append(q)
    K=[[float(v) if isinstance(v,np.floating) else v for v in q] for q in K]; json.dump(K,open(R+'raw/st_marks.json','w')); print(len(K),collections.Counter(q[1] for q in K).most_common()); print('score',np.percentile([q[0] for q in K],[10,50,90]).round(2))
def sil(k): return shapely.union_all([c.convex_hull for c in (shapely.union_all(cuts(k,T[k])[:2]),cuts(k,T[k])[2])]) if k=='sharrow' else T[k]
_V={}
def verify(q):   # overlap of the traced paint with the mark, at its best small shift
    s,k,sx,sy,fl,x,y,a=q; t,GM=_V['t'],_V['g']; c=Point(x,y); N=shapely.union_all([GM[i] for i in t.query(c.buffer(2.6))]); N=af.rotate(af.translate(N,-x,-y),-(np.degrees(a)-90+(180 if fl else 0)),origin=(0,0)); best=(0,)
    for zx in((.94,1.,1.07) if k in W1 else (.92,1.,1.08)):
        for zy in(.96,1.04):
            g=af.scale(sil(k),zx,zy,origin=(0,0)).buffer(.03); e=g.envelope.buffer(.22,join_style='mitre'); M=N.intersection(e.buffer(.3)) 
            for dx in(-.12,0,.12):
                for dy in(-.15,0,.15):
                    h=af.translate(g,dx,dy); i=h.intersection(M).area; u=h.area+M.intersection(af.translate(e,dx,dy)).area-i; v=i/u
                    if v>best[0]: best=(v,zx,zy,dx,dy)
    if best[0]<.3: return None
    v,zx,zy,dx,dy=best; r=a-np.pi/2+(np.pi if fl else 0); return [round(v,3),k,zx,zy,fl,x+dx*np.cos(r)-dy*np.sin(r),y+dx*np.sin(r)+dy*np.cos(r),a]
def shape(q):   # a found mark as polygons in page metres
    s,k,sx,sy,fl,x,y,a=q; g=af.scale(T[k],sx if k not in W1 else max(1.,sx),sy if k not in W1 else 1,origin=(0,0)); g=af.rotate(g,np.degrees(a)-90+(180 if fl else 0),origin=(0,0)); return af.translate(g,x,y)
if __name__=='__main__': main()
