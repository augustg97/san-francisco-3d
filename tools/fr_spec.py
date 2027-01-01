# reads what was found in the pictures of a front and writes its description for site/real-build.js -> raw/spec/<front>.json
import os; [os.environ.setdefault(k,"1") for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")]
import sys,json,os,cv2,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); from pano import R,ground
from collections import defaultdict
G=json.load(open(R+'groups.json')); BL=json.load(open('/home/user/sf/site/data/buildings.json')); PX=.02
W,B,D,S,A,T,F,GA,C,M=range(10)
cv2.setNumThreads(1)
def lin(c): c=np.asarray(c,float)/255; return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
def hexc(l): l=np.clip(np.nan_to_num(np.asarray(l,float),nan=.4),0,1); s=np.where(l<.0031308,l*12.92,1.055*l**(1/2.4)-.055); return '#%02x%02x%02x'%tuple(int(round(v*255)) for v in s)
lum=lambda c: float(np.dot(c,[.2126,.7152,.0722]))
def med(v,w=None):
    v=np.asarray(v,float)
    if w is None: return float(np.median(v))
    k=np.argsort(v); c=np.cumsum(np.asarray(w,float)[k]); return float(v[k][np.searchsorted(c,c[-1]/2)])
def iou(a,b):
    x=min(a[1],b[1])-max(a[0],b[0]); y=min(a[3],b[3])-max(a[2],b[2])
    if x<=0 or y<=0: return 0,0
    i=x*y; p=(a[1]-a[0])*(a[3]-a[2]); q=(b[1]-b[0])*(b[3]-b[2]); return i/(p+q-i),i/min(p,q)
class Pic:
    def __init__(s,i,m,g): 
        s.s,s.k,s.u0,s.z1,s.id,s.uc,s.oc,s.who,s.t,s.cost,s.zc=m[:11]; s.im=cv2.imread(R+f'rc2/{i}_{s.s}_{s.k}.jpg')[...,::-1]; s.m=cv2.imread(R+f'rc2/{i}_{s.s}_{s.k}_m.png',0); s.h,s.w=s.im.shape[:2]; s.f=1.; s.du=0.
        ns=max(1,int(np.ceil(g['l']/12))); w=g['l']/ns; s.a,s.e=s.s*w,(s.s+1)*w
    # picture place (on the footprint line) <-> wall place (d metres out)
    def set(s,d,du): s.f=(s.oc-d)/s.oc; s.du=du
    def uz(s,u,z): return s.uc+(u-s.uc)*s.f+s.du, s.zc+(z-s.zc)*s.f
    def px(s,u,z): u=s.uc+(u-s.du-s.uc)/s.f; z=s.zc+(z-s.zc)/s.f; return (u-s.u0)/PX,(s.z1-z)/PX
    def box(s,b,g=0):
        x0,y1=s.px(b[0]-g,b[2]-g); x1,y0=s.px(b[1]+g,b[3]+g); return [int(np.clip(round(v),0,l)) for v,l in((x0,s.w),(x1,s.w),(y0,s.h),(y1,s.h))]
    def hid(s,b):  # share of a wall rectangle that something stands in front of
        x0,x1,y0,y1=s.box(b); q=s.m[y0//4:max(y1//4,y0//4+1),x0//4:max(x1//4,x0//4+1)]
        if not q.size or x1-x0<3 or y1-y0<3: return 1.
        return float(np.isin(q,(1,2,4,5,6,10)).mean())
def fuse(L,th=.4,mn=.75):
    L=sorted(L,key=lambda b:-b[4]); out=[]
    for b in L:
        for c in out:
            i,m=iou(c['b'],b)
            if i>th or m>mn: c['L'].append(b); break
        else: out.append(dict(b=b[:4],L=[b]))
    r=[]
    for c in out:
        q=[b for b in c['L'] if iou(c['b'],b)[0]>.3] or c['L'][:1]; w=np.array([b[4]**2 for b in q]); v=(np.array([b[:4] for b in q])*w[:,None]).sum(0)/w.sum(); p={}
        for b in c['L']: p[b[5]]=max(p.get(b[5],0),b[4])
        r.append(dict(b=v.tolist(),c=1-np.prod([1-x for x in p.values()]),n=len(p),P=sorted(p,key=lambda j:-p[j])))
    return r
def offset(P,dets):
    # how far the wall stands from the footprint line, from how the windows shift between pictures
    X=defaultdict(list)
    for j,c,q,u0,u1,z0,z1 in dets:
        if c==W and q>.35: X[j].append((u0,u1,z0,z1))
    best=(1e9,-.3,{j:0. for j in range(len(P))}); J=[j for j in X if len(X[j])>1]
    for d in np.arange(-1.6,.61,.1):
        cost=.06*(d+.3)**2; du={j:0. for j in range(len(P))}; n=0
        for a in range(len(J)):
            for b in range(a+1,len(J)):
                p,q=P[J[a]],P[J[b]]; p.set(d,0); q.set(d,0); A_=np.array([[*p.uz(w[0],w[2]),*p.uz(w[1],w[3])] for w in X[J[a]]]); B_=np.array([[*q.uz(w[0],w[2]),*q.uz(w[1],w[3])] for w in X[J[b]]]); bb=None
                for s in np.arange(-.9,.91,.1):
                    e=np.abs(A_[:,None]-B_[None]-np.array([s,0,s,0])).max(-1); k=e.min(1); z=np.minimum(k,.5).mean()
                    if bb is None or z<bb[0]: bb=(z,s)
                cost+=bb[0]; n+=1
                if a==0: du[J[b]]=bb[1]
        if n and cost/n<best[0]: best=(cost/n,d,du)
    if best[0]>.6: 
        for p in P: p.set(-.3,0)
        return -.3
    m=np.mean([best[2][j] for j in J]) if J else 0
    for j,p in enumerate(P): p.set(best[1],best[2][j]-m if j in J else 0)
    return float(best[1])
def patch(P,b,j=None,g=0):
    L=[P[k] for k in ([j] if j is not None else range(len(P)))]; o=[]
    for p in L:
        x0,x1,y0,y1=p.box(b,g)
        if x1-x0>2 and y1-y0>2: o.append((p.hid(b),p.im[y0:y1,x0:x1]))
    return min(o,key=lambda q:q[0])[1] if o else None
def bpx(P,b,j):
    p=P[j]; x0,x1,y0,y1=p.box(b)
    if x1-x0<3 or y1-y0<3: return None
    m=np.repeat(np.repeat(np.isin(p.m[y0//4:y1//4+1,x0//4:x1//4+1],(0,3)),4,0),4,1)[y0%4:,x0%4:][:y1-y0,:x1-x0]; v=p.im[y0:y1,x0:x1][:m.shape[0],:m.shape[1]][m]
    return v if len(v)>60 else None
def own_hi(p,ok,F,hi):   # a front in the shade is judged by its own bright trim, not by the sunlit house next door
    if F is None: return hi
    x0,x1,y0,y1=p.box((max(F[0],p.a),min(F[1],p.e),F[2],F[3])); v=p.im[y0:y1,x0:x1][ok[y0:y1,x0:x1]][::5]
    return max(hi*.42,min(hi,float(np.percentile(lin(v)@[.2126,.7152,.0722],97.5))*1.05)) if len(v)>1500 else hi
def light(P,F=None):
    # linear colour gain of each picture: its bright trim and pavement decide
    g=[]
    for p in P:
        ok=np.kron(np.isin(p.m,(0,3)),np.ones((4,4),bool))[:p.h,:p.w]; ok=np.pad(ok,((0,p.h-ok.shape[0]),(0,p.w-ok.shape[1]))); v=lin(p.im[ok][::7]) if ok.sum()>5000 else np.full((10,3),.4); l=v@[.2126,.7152,.0722]; hi=np.percentile(l,97.5); hi=own_hi(p,ok,F,hi); md=np.median(l); gr=np.kron(p.m==8,np.ones((4,4),bool))[:p.h,:p.w]; gr=np.pad(gr,((0,p.h-gr.shape[0]),(0,p.w-gr.shape[1]))); pv=np.median(lin(p.im[gr][::9])@[.2126,.7152,.0722]) if gr.sum()>4000 else 0; ref=max(hi,.14,min(pv*1.7,.8)); q=v[l>=np.percentile(l,85)].mean(0); wb=lum(q)/np.maximum(q,1e-3); wb=1+(np.clip(wb,.6,1.6)-1)*.28*float(np.clip((2.2-q.max()/max(q.min(),1e-3))/.8,0,1)); g.append(wb*np.clip(.74/ref,.8,3.6))
    return g
def main_colour(px):
    px=px[(px.max(1)>.006)]
    if len(px)<30: return None
    if len(px)>3000: px=px[::len(px)//3000+1]
    l=px@[.2126,.7152,.0722]; k=l>.012
    if k.sum()>200:   # a wall and its trim, signs or panels differ in hue: the hue that covers most is the wall
        q=px[k]; c=np.float32(q/q.sum(1,keepdims=True)); _,lb,ct=cv2.kmeans(c[:,:2].copy(),3,None,(3,20,1e-4),2,cv2.KMEANS_PP_CENTERS); lb=lb.ravel(); id_=np.arange(3)
        for a_ in range(3):
            for b_ in range(a_):
                if np.abs(ct[a_]-ct[b_]).max()<.035: id_[a_]=id_[b_]
        lb=id_[lb]; ct_=[(lb==j_).sum()*(1.25 if j_ in id_ and np.ptp(c[lb==j_].mean(0))>.12 else 1.) if (lb==j_).any() else 0 for j_ in range(3)]; w0=int(np.argmax(ct_)); m0=np.median(q[lb==w0],0); h0=m0/m0.sum()
        for j_ in set(lb.tolist())-{w0}:   # the same paint in the sun is brighter and a little warmer
            m1=np.median(q[lb==j_],0); h1=m1/m1.sum()
            if (lb==j_).mean()>.15 and lum(m1)>1.9*lum(m0) and np.abs(h1-h0).max()<.085 and h1[0]>=h0[0]-.01: w0=j_; m0=m1
        px=q[lb==w0]
    l=px@[.2126,.7152,.0722]; q_=np.percentile(l,[25,45,70,86,95])
    if q_[3]>2.1*q_[1] and q_[3]>.12:   # part sun, part shade: the sunlit part shows the paint
        k=(l>q_[2])&(l<q_[4]); hi_=np.median(px[k],0); lo_=np.median(px[l<q_[1]],0); hue=lambda c:np.maximum(c,1e-3)/np.maximum(c,1e-3).sum()
        if np.abs(hue(hi_)-hue(lo_)).max()<.085: return hi_     # the same paint in both
    k=(l>np.percentile(l,25))&(l<np.percentile(l,80)); return np.median(px[k],0)
def snap(v,w,tol):
    # close numbers become one
    k=np.argsort(v); v=np.array(v,float); w=np.array(w,float); o=v.copy(); i=0
    while i<len(k):
        j=i
        while j+1<len(k) and v[k[j+1]]-v[k[i]]<tol and v[k[j+1]]-v[k[j]]<tol*.6: j+=1
        q=k[i:j+1]; o[q]=med(v[q],w[q]); i=j+1
    return o
def lines(st,axis):
    # strong bars inside a stack of equal window pictures: places 0..1 along the axis
    g=st.astype(float); a=np.abs(np.diff(g,axis=axis)).mean(1-axis); return a
def bars(P,wins,w,h):
    n=0; acc=0; H_,W_=64,64
    for q in wins[:24]:
        im=patch(P,q['b'],q['P'][0])
        if im is None or min(im.shape[:2])<12: continue
        z=cv2.resize(im,(W_,H_),interpolation=cv2.INTER_AREA).astype(float)@[.3,.59,.11]; z=(z-z.mean())/(z.std()+4); acc=acc+z; n+=1
    if not n: return None
    return acc/n
def nsash(a,w,h):
    # upright bars: 1..5 lights; and whether a rail crosses at the middle
    if a is None: return max(1,round(w/1.0)),1
    c=a[12:-12].mean(0); r=a[:,14:-14].mean(1); best=(0,1)
    def score(p,l,w_): 
        i=int(round(p*63)); return l[max(0,i-w_):i+w_+1].max()-.5*(l[max(0,i-8):max(1,i-4)].mean()+l[i+5:i+9].mean()) if 4<i<59 else 0
    for n in range(2,6):
        if w/n<.42 or w/n>1.9: continue
        s=np.mean([score(k/n,c,2) for k in range(1,n)]); 
        if s>.3 and s>best[0]*1.05: best=(s,n)
    n=best[1]
    if n==1 and w>2.1: n=max(2,round(w/1.15))
    rail=max(score(p,r,2) for p in(.42,.47,.5,.53,.58)); return n,rail
def arch(P,q):
    # the corners at the head look like the wall and unlike the opening
    b=q['b']; im=patch(P,[b[0],b[1],b[2],b[3]],q['P'][0])
    if im is None or min(im.shape[:2])<20: return 0
    h,w=im.shape[:2]; z=lin(im); r=max(1,int(w*.035)); at=lambda x,y: np.median(z[max(0,int(y*w)-r):int(y*w)+r+1,max(0,int(x*w)-r):int(x*w)+r+1].reshape(-1,3),0); up=patch(P,[b[0]+.2,b[1]-.2,b[3]+.1,b[3]+.3],q['P'][0])
    if up is None or h<w*.7: return 0
    u=np.median(lin(up).reshape(-1,3),0); n=lambda a,b_: float(np.abs(np.log((a+.02)/(b_+.02))).mean()); g_=at(.5,.3); c=[at(.12,.07),at(.88,.07)]; d=[at(.12,.32),at(.88,.32)]
    return int(max(n(x,u) for x in c)<.3 and n(g_,u)>.45 and max(n(x,g_) for x in d)<.55 and n(at(.5,.1),g_)<.6)
def ocr_text(P,b,cache={}):
    return None
def r2(v): return round(float(v),2)
def spec(i,ocr=None):
    g=G[i]; L=g['l']; a,e=np.array(g['a']),np.array(g['e']); t=(e-a)/L; n=np.array([t[1],-t[0]]); meta=json.load(open(R+f'rc_meta/{i}.json')) if os.path.exists(R+f'rc_meta/{i}.json') else []; dets=json.load(open(R+f'fdet/{i}.json')) if meta and os.path.exists(R+f'fdet/{i}.json') else []
    P=[Pic(i,m,g) for m in meta]
    if not P: return None
    top=g['tw'] if abs(g['tw']-g['top'])<1.2 else g['top']; gu=lambda u:(lambda p:float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0]))(a+t*u+n*1.2); gs=np.array([gu(u) for u in np.linspace(.3,L-.3,9)]); gz=lambda u: float(np.interp(u,np.linspace(.3,L-.3,9),gs)); gmin,gmax=float(gs.min()),float(gs.max()); H=top-gmin
    d=offset(P,dets); by=defaultdict(list)
    for j,c,q,u0,u1,z0,z1 in dets:
        p=P[j]; x0,y0=p.uz(u0,z0); x1,y1=p.uz(u1,z1); m=(x0+x1)/2; w=q*(1 if p.a-1.<=m<=p.e+1. else .55)
        if c==S and y0>gz(np.clip(m,0,L))+2.4: c=W; w=max(w,.36) if q>.3 else w     # a band of glass on an upper floor
        if c==W and q>.19 and (x1-x0)*(y1-y0)>7 and x1-x0<13: w=max(w,.36)          # big panes are read with less certainty
        if x1>-.3 and x0<L+.3: by[c].append((x0,x1,y0,y1,w,j))
    lead={}
    for sg in {p.s for p in P}:
        J=[j for j,p in enumerate(P) if p.s==sg]; sc={}
        for j in J:
            p=P[j]; m_=(p.a,p.e); q=[b for b in by[W] if b[5]==j and m_[0]-.3<(b[0]+b[1])/2<m_[1]+.3 and (H<40 or b[2]<gmax+13)]+[b for c_ in(S,D,GA,A) for b in by[c_] if b[5]==j and m_[0]-.3<(b[0]+b[1])/2<m_[1]+.3 and b[4]>.4]; hid_=p.hid((max(0,p.a),min(L,p.e),gmax+3 if H>6 else gmin,top-.4)); sc[j]=sum(b[4] for b in q)*(1-.5*hid_)+.8*(1-hid_)-(.12*p.cost)
        lead[sg]=max(sc,key=sc.get)
    def pickd(c):
        o=[]
        for sg,j in lead.items():
            p=P[j]; A_=[b for b in by[c] if b[5]==j and p.a-.12<=(b[0]+b[1])/2<=p.e+.12]; o+=A_
            for b in by[c]:
                if b[5]!=j and P[b[5]].s==sg and p.a<=(b[0]+b[1])/2<=p.e and b[4]>.3:
                    k=any(iou(b,x)[0]>.45 for x in A_)
                    if k: o.append((*b[:4],b[4]*.35,b[5]))     # agrees: only firms it up
                    elif (p.hid(b[:4])>.35 or c in(S,D,GA,A,T) and b[4]>.55) and all(iou(b,x)[1]<.25 for x in A_): o.append(b)
        if c in(S,D,GA,A,T):   # what one picture shows whole, though its middle lies on the next stretch of wall
            for j,cc,q,u0,u1,z0,z1 in dets:
                p=P[j]
                if cc!=c or q<.42 or u0<p.u0+.15 or u1>p.u0+p.w*.02-.15: continue
                x0,y0=p.uz(u0,z0); x1,y1=p.uz(u1,z1); b=(x0,x1,y0,y1,q,j); m=(x0+x1)/2
                if not 0<m<L or p.a-.12<=m<=p.e+.12 or c==S and y0>gz(m)+2.4: continue
                if all(iou(b,x)[1]<.3 for x in o): o.append(b)
        return o
    seen=lambda b: min((p.hid(b) for p in P if p.a-3<(b[0]+b[1])/2<p.e+3),default=1.)
    # ---- bays
    bays=[]
    for q in fuse(pickd(B),.3,.5):
        b=q['b']
        if q['c']<.38 or b[1]-b[0]<1. or b[1]-b[0]>7.5 or (b[0]+b[1])/2<-.2 or (b[0]+b[1])/2>L+.2 or b[3]-b[2]<1.6: continue
        bays.append(q)
    bays.sort(key=lambda q:q['b'][0])
    for x,y in zip(bays,bays[1:]):
        if x['b'][1]>y['b'][0]: m=(x['b'][1]+y['b'][0])/2; x['b'][1]=m-.05; y['b'][0]=m+.05
    # ---- windows
    w=[q for q in fuse(pickd(W),.3,.42) if q['c']>.3 and -.15<(q['b'][0]+q['b'][1])/2<L+.15 and q['b'][3]<top+.4 and q['b'][3]-q['b'][2]>.35 and q['b'][1]-q['b'][0]>.25]
    sh=[q for q in fuse(pickd(S),.35,.6) if q['c']>.3 and 0<(q['b'][0]+q['b'][1])/2<L]; dr=[q for q in fuse(pickd(D),.35,.7) if q['c']>.3 and 0<(q['b'][0]+q['b'][1])/2<L]; ga=[q for q in fuse(pickd(GA),.35,.7) if q['c']>.33 and 0<(q['b'][0]+q['b'][1])/2<L]; low=lambda q:q['b'][2]<gz((q['b'][0]+q['b'][1])/2)+2.1
    sh=[q for q in sh if low(q)]; dr=[q for q in dr if low(q)]; ga=[q for q in ga if low(q)]
    for q in fuse(pickd(GA),.35,.7):   # a glazed garage door reads as a window too
        b=q['b']; m=(b[0]+b[1])/2
        if .14<q['c']<=.33 and 0<m<L and 2.<b[1]-b[0]<6.6 and 1.6<b[3]-b[2]<3.4 and b[2]<gz(m)+.8 and any(iou(b,x['b'])[0]>.6 for x in w): ga.append(dict(q,c=.9))
    for lst in(sh,dr,ga): 
        for q in lst: w=[x for x in w if iou(x['b'],q['b'])[1]<.5 or (x['c']>q['c']*1.4)]
    ga=[q for q in ga if all(iou(q['b'],x['b'])[1]<.5 or q['c']>x['c'] for x in dr+sh)]; dr=[q for q in dr if all(iou(q['b'],x['b'])[1]<.5 for x in ga)]; sh=[q for q in sh if all(iou(q['b'],x['b'])[1]<.6 for x in ga)]
    # windows drop what lies mostly behind a sign or awning
    inbay=lambda q: next((k for k,b in enumerate(bays) if b['b'][0]-.1<(q['b'][0]+q['b'][1])/2<b['b'][1]+.1 and b['b'][2]-.2<(q['b'][2]+q['b'][3])/2<b['b'][3]+.3),None)
    rows=[]
    for q in sorted(w,key=lambda q:-q['c']*(q['b'][3]-q['b'][2])):
        b=q['b']
        for r in rows:
            o=min(b[3],r['z1'])-max(b[2],r['z0'])
            if o>.55*min(b[3]-b[2],r['z1']-r['z0']): r['L'].append(q); break
        else: rows.append(dict(z0=b[2],z1=b[3],L=[q]))
    rows.sort(key=lambda r:r['z0'])
    for r in rows:
        for c,tol in((2,.3),(3,.3)):
            v=snap([q['b'][c] for q in r['L']],[q['c'] for q in r['L']],tol)
            for q,x in zip(r['L'],v): q['b'][c]=float(x)
        r['z0']=med([q['b'][2] for q in r['L']],[q['c'] for q in r['L']]); r['z1']=med([q['b'][3] for q in r['L']],[q['c'] for q in r['L']])
    for q in w: q['bay']=inbay(q)
    flat=[q for q in w if q['bay'] is None]; cols=[]
    for q in sorted(flat,key=lambda q:-q['c']):
        m=(q['b'][0]+q['b'][1])/2; ww=q['b'][1]-q['b'][0]
        for c in cols:
            if abs(c['m']-m)<.28 and .7<ww/c['w']<1.42: c['L'].append(q); break
        else: cols.append(dict(m=m,w=ww,L=[q]))
    for c in cols:
        if len(c['L'])>1:
            u0=med([q['b'][0] for q in c['L']],[q['c'] for q in c['L']]); u1=med([q['b'][1] for q in c['L']],[q['c'] for q in c['L']])
            for q in c['L']: q['b'][0],q['b'][1]=u0,u1
            c['u']=(u0,u1)
        else: c['u']=tuple(c['L'][0]['b'][:2])
    # openings that trees and poles hide: a column goes on through the floors, and the hidden half follows the seen one
    esc=[q[:4] for q in by[F] if q[4]>.36]
    def veil(b):   # share hidden; what hangs behind the ladders and rails of a fire escape counts as hidden too
        a_=max((max(0,min(b[1],e_[1])-max(b[0],e_[0]))/(b[1]-b[0]) for e_ in esc if min(b[3],e_[3]+1.9)-max(b[2],e_[2]-.3)>.5*(b[3]-b[2])),default=0); return max(seen(b),.75 if a_>.6 else .45 if a_>.3 else 0)
    full=[r for r in rows if len(r['L'])>=2 or len(rows)<3 or cols and r['z1']-r['z0']>.9 and np.mean([veil((*c['u'],r['z0'],r['z1'])) for c in cols])>.45]; occ=[]
    def free(b,pad=.12): return all(min(b[1]+pad,q['b'][1])<=max(b[0]-pad,q['b'][0]) or min(b[3],q['b'][3])<=max(b[2],q['b'][2]) for q in flat+sh+dr+ga+occ) and all(min(b[1],q['b'][1])<=max(b[0],q['b'][0])+.05 or min(b[3],q['b'][3])<=max(b[2],q['b'][2]) for q in bays) and b[0]>.1 and b[1]<L-.1
    def add(b,why):
        if free(b): occ.append(dict(b=list(b),c=.3,P=[0],n=0,bay=None,why=why))
    for r in full:
        rf=[q for q in r['L'] if q['bay'] is None]
        if not rf and not any(q['bay'] is not None for q in r['L']): continue
        for c in cols:
            if len(c['L'])<1 or c['w']>4: continue
            R_=[q for q in rows if any(x is y for x in q['L'] for y in c['L'])]
            if not R_: continue
            b=(c['u'][0],c['u'][1],r['z0'],r['z1']); hh=med([q['b'][3]-q['b'][2] for q in c['L']])
            if hh<.6*(r['z1']-r['z0']): continue
            h_=veil(b); share=len(c['L'])/max(1,len(full))
            if h_>.4 and (len(c['L'])>1 or h_>.6) or share>=.6 and h_>.12: add(b,'col')
    # a regular grid with a gap: the reader missed one behind a ladder, a flag or a wire
    if len(full)>2 and sum(len(r['L']) for r in full)>8:
        upper=[r for r in full if r['z0']>gmax+3.2]; nc=max((len(r['L']) for r in upper),default=0)
        for c in cols:
            L_=[r for r in upper if any(x is y for x in r['L'] for y in c['L'])]
            if len(upper)<3 or len(L_)<max(2,.5*len(upper)) or c['w']>4: continue
            for r in upper:
                b=(c['u'][0],c['u'][1],r['z0'],r['z1'])
                if r not in L_ and len(r['L'])>=.5*nc and .7<(r['z1']-r['z0'])/med([q['b'][3]-q['b'][2] for q in c['L']])<1.4: add(b,'grid')
    vis=np.array([seen((u-.4,u+.4,max(gmax+4,gmin+4),min(top-1,gmin+16))) if top-1>gmax+5 else 0 for u in np.arange(.5,L,1.)])
    vis2=np.array([veil((u-.4,u+.4,max(gmax+4,gmin+4),min(top-1,gmin+16))) if top-1>gmax+5 else 0 for u in np.arange(.5,L,1.)])
    if len(vis2) and (vis2>.6).mean()>.2:
        for r in full:
            for q in [q for q in r['L'] if q['bay'] is None]:
                b=(L-q['b'][1],L-q['b'][0],q['b'][2],q['b'][3])
                if veil(b)>.6: add(b,'mirror')
        for q in list(bays):
            b=[L-q['b'][1],L-q['b'][0],q['b'][2],q['b'][3]]
            if seen(b)>.55 and all(min(b[1],x['b'][1])<=max(b[0],x['b'][0]) for x in bays): bays.append(dict(b=b,c=.4,P=q['P'],n=0,m=1)); w+=[dict(q2,b=[L-q2['b'][1],L-q2['b'][0],*q2['b'][2:]],bay=len(bays)-1,L=0) for q2 in w if q2['bay'] is not None and bays[q2['bay']] is q]
    flat+=occ
    # ---- colours
    gn=light(P,(.1,L-.1,gmax+.6,top-.4)); ex=[q['b'] for q in w+sh+dr+ga+occ]; wall=[]; low_=[]; edge=[]
    gfz=min([r['z0'] for r in rows if r['z0']>gmax+2.6 and len(r['L'])>1] or [gmax+4.])-.7
    for p,gg in zip(P,gn):
        x0,x1,y0,y1=p.box((max(.1,p.a),min(L-.1,p.e),gmin,top-.9)); ok=np.zeros((p.h,p.w),bool); ok[y0:y1,x0:x1]=1; mm=np.repeat(np.repeat(np.isin(p.m,(0,3)),4,0),4,1); mm=np.pad(mm,((0,max(0,p.h-mm.shape[0])),(0,max(0,p.w-mm.shape[1])))) [:p.h,:p.w]; ok&=mm
        for b in ex: q=p.box(b,.2); ok[q[2]:q[3],q[0]:q[1]]=0
        for k in(F,A,T,C):
            for b in by[k]:
                if b[4]>.25: q=p.box(b[:4],.05); ok[q[2]:q[3],q[0]:q[1]]=0
        yg=int(np.clip(p.px(0,gfz)[1],0,p.h)); u=ok.copy(); u[yg:]=0; l_=ok.copy(); l_[:yg]=0
        if u.sum()>2500: c=main_colour(lin(p.im[u][::5])*gg); wall.append((min(u.sum(),60000),c))
        if l_.sum()>2500: c=main_colour(lin(p.im[l_][::5])*gg); low_.append((min(l_.sum(),60000),c))
    def mix(X):   # pictures that disagree are not averaged into a color nobody painted
        X=[(w_,np.maximum(c,1e-3)) for w_,c in X if c is not None and w_>0]
        if not X: return None
        D_=lambda a_,b_: float(np.abs(np.log((a_+.03)/(b_+.03))).mean()); m_=min(X,key=lambda x:sum(w_*D_(x[1],c) for w_,c in X))[1]; Y=[(w_,c) for w_,c in X if D_(c,m_)<.35]
        return sum(w_*c for w_,c in Y)/sum(w_ for w_,_ in Y)
    wc=mix(wall); lc=mix(low_); wc=wc if wc is not None else lc if lc is not None else np.array([.5,.46,.38]); wc=np.maximum(wc,1e-3); wc=wc*np.clip((.36/lum(wc))**(.14*float(np.clip(1.6-2.4*(1-wc.min()/wc.max()),0,1))),.9,1.45); wc=lum(wc)+(wc-lum(wc))*1.18; wc=np.clip(wc,.02,.82)
    # trim: a ring just outside the windows, and the sash just inside them
    ring=[];sash=[];glass=[]
    for q in sorted(w,key=lambda q:-q['c'])[:20]:
        b=q['b']; j=q['P'][0]; p=P[j]
        if p.hid(b)>.15 or b[1]-b[0]<.5: continue
        for lo,hi,dst in((.03,.1,ring),(-.09,-.03,sash)):
            v=[]
            for s in([b[0]-hi,b[0]-lo,b[2]+.2,b[3]-.2],[b[1]+lo,b[1]+hi,b[2]+.2,b[3]-.2],[b[0]+.2,b[1]-.2,b[3]+lo,b[3]+hi]):
                x=patch(P,s,j)
                if x is not None: v.append(np.percentile(lin(x).reshape(-1,3),60,axis=0)*gn[j])
            if v: dst.append(np.median(v,0))
    rc=np.median(ring,0) if ring else wc; sc=np.median(sash,0) if sash else wc; dist=lambda a_,b_: float(np.abs(np.log((np.maximum(a_,0)+.03)/(np.maximum(b_,0)+.03))).mean()); casing=len(ring)>1 and dist(rc,wc)>.22
    cl=[]
    cr=[q for q in fuse(by[C],.2,.5) if q['c']>.3 and q['b'][3]>top-2.6]; ti=[q for q in fuse(by[M],.2,.5) if q['c']>.35 and q['b'][3]>top-2.6]
    for q in cr:
        b=q['b']; x=bpx(P,[max(.2,b[0]),min(L-.2,b[1]),b[2]+.1*(b[3]-b[2]),b[3]-.25*(b[3]-b[2])],q['P'][0])
        if x is not None: cl.append(np.percentile(lin(x).reshape(-1,3),78,axis=0)*gn[q['P'][0]])
    tc=np.median(cl,0) if cl else rc if casing else np.clip(wc*1.12,0,.85); 
    if tc[2]>tc[0]*1.25 and wc[2]<wc[0]*1.15: tc=wc*1.12
    tc=np.clip(tc,.02,.85)
    # ---- windows: how many lights, rails, arches
    kinds=defaultdict(list)
    for q in w: b=q['b']; kinds[(round((b[1]-b[0])/.35),round((b[3]-b[2])/.5))].append(q)
    for q in occ: q['nn']=None
    for k,qs in kinds.items():
        ww=med([q['b'][1]-q['b'][0] for q in qs]); hh=med([q['b'][3]-q['b'][2] for q in qs]); nn,rail=nsash(bars(P,sorted(qs,key=lambda q:-q['c']),ww,hh),ww,hh); ar=np.mean([arch(P,q) for q in qs[:12]]) if ww>.6 else 0
        for q in qs: q['nn']=nn; q['rail']=rail; q['ar']=int(ar>.6)
    bld=BL[g['b']]; yr=bld[4] or (1975 if bld[2]>60 else 1915); old=yr<1946; rail=med([q.get('rail',0) for q in w]) if w else 0
    kind='dh' if (rail>.12 or old and rail>-.15) else 'sl' if yr>1946 and yr<2000 and w and med([q['b'][1]-q['b'][0] for q in w])>1.3 else 'fx'
    return dict(i=i,g=g,P=P,L=L,H=H,d=d,top=top,gmin=gmin,gmax=gmax,gz=gz,gs=gs,rows=rows,w=w,flat=flat,occ=occ,bays=bays,sh=sh,dr=dr,ga=ga,by=by,cr=cr,ti=ti,wc=wc,lc=lc,tc=tc,rc=rc,sc=sc,casing=casing,kind=kind,old=old,yr=yr,gn=gn,seen=seen,gfz=gfz,vis=vis)

# ---------------------------------------------------------------- the description
import re,glob
REC={}
def tenants(b):
    if not REC:
        for f in glob.glob('/home/user/sf/site/data/r/*.json'): REC.update(json.load(open(f)))
    r=REC.get(BL[b][12]) or {}; o=[]
    for l in r.get('t',[]): o+=[re.sub(r', since \d+$|, [a-z ]+(, since \d+)?$','',x) for x in l]
    return [x for x in o if 2<len(x)<40]
def shop_lots(c=[]):
    if not c: c.append({q['parcelnumber'].replace('-','') for q in json.load(open(R+'city/rzkk-54yv.json')) if q.get('parcelnumber')})
    return c[0]
norm=lambda s: re.sub(r'[^a-z0-9]','',s.lower().replace('&','and'))
def lev(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a):
        c=[i+1]
        for j,y in enumerate(b): c.append(min(p[j+1]+1,c[-1]+1,p[j]+(x!=y)))
        p=c
    return p[-1]
WK=[('grocery','market|grocer|liquor|deli|food|7-eleven|mart|produce|wine|cvs|walgreen|pharmac|convenien'),('cafe','cafe|coffee|restaurant|pizza|grill|kitchen|bar|thai|sushi|bakery|donut|tea|ramen|pho|taqueria|burger|noodle|bistro|diner|dim sum|eatery|curry|bbq|boba|creperie|cantina|pub|tavern|lounge|starbucks|peet'),('salon','salon|barber|hair|nail|spa|beauty|wax|massage|lash|brow'),('clothes','boutique|cloth|apparel|fashion|shoe|tailor|vintage|clean|laundr|fabric|jewel|gift|souvenir|dress|leather'),('hardware','hardware|repair|paint|auto|cycle|bike|supply|electr|phone|print|frame|lock'),('plants','flor|flower|plant|garden'),('office','realty|real estate|bank|office|insurance|clinic|dental|medical|school|center|gallery|studio|church|hotel|law|travel|tax|union|theat')]
def ware(s,k):
    for w,r in WK:
        if re.search(r'\b(%s)'%r,s.lower()): return w
    return k
PERSON=re.compile(r'\b(m\.?d|d\.?d\.?s|attorney|law offices? of|dr|drs|esq|cpa|optometr\w*|dentist\w*|physician\w*|acupunctur\w*|notary|for (sale|lease|rent)|available|leasing|vacan\w*|no parking|parking only|warning|private|call|www|http)\b|\d{3}[- .]\d{4}|\.com',re.I)
def words(i):
    f=R+f'ocr/{i}.json'; return json.load(open(f)) if os.path.exists(f) else []
def seg_colour(p,b,gg):
    x=patch([p],b)
    if x is None: return None,None
    v=lin(x).reshape(-1,3); l=v@[.2126,.7152,.0722]; bg=np.median(v,0); hi=v[l>=np.percentile(l,95)].mean(0); lo=v[l<=np.percentile(l,5)].mean(0); fg=hi if lum(hi)-lum(bg)>.6*(lum(bg)-lum(lo)) else lo; return bg*gg,fg*gg
C2=lambda v:int(round(v*100))
# lapped boards show as fine level lines every 8 to 17 cm
def siding(P,by):
    best=[]; W,H=30,64; w=np.hanning(H); fr=np.fft.rfftfreq(256,.02); band=(fr>1/.17)&(fr<1/.085); wide=fr>2
    for j,p in enumerate(P):
        im=cv2.cvtColor(p.im,cv2.COLOR_BGR2GRAY).astype('f4') if p.im.dtype==np.uint8 else p.im.mean(2).astype('f4'); mk=np.kron(np.isin(p.m,(0,3)),np.ones((4,4),bool)); mk=np.pad(mk,((0,max(0,p.h-mk.shape[0])),(0,max(0,p.w-mk.shape[1]))))[:p.h,:p.w].astype('f4')
        for k in by:
            if k==B: continue
            for b in by[k]:
                if b[5]==j: q=p.box(b[:4],.12); mk[q[2]:q[3],q[0]:q[1]]=0
        hp=im-cv2.blur(im,(1,15)); q=hp/(np.sqrt(cv2.blur(hp*hp,(1,41)))+2)
        for y in range(0,p.h-H,40):
            for x in range(0,p.w-W,40):
                if mk[y:y+H,x:x+W].mean()<.97: continue
                r=q[y:y+H,x:x+W].mean(1); f=np.abs(np.fft.rfft(r*w,256))**2; best.append((f[band].max()/(f[wide].mean()+1e-6)*min(1,r.std()/.25),1/fr[band][f[band].argmax()]))
    if len(best)<12: return False
    t=np.array(best); t=t[t[:,0]>=np.median(t[:,0])]; return bool(np.median(t[:,0])>5.6 and t[:,1].std()<.026)
def build(i,mat=None):
    s=spec(i)
    if s is None: return None
    g,P,L,top,gz,wc,tc,by,gn=s['g'],s['P'],s['L'],s['top'],s['gz'],s['wc'],s['tc'],s['by'],s['gn']; z0=s['gmin']; Z=lambda z:r2(z-z0); H=top-z0; b=BL[g['b']]; col=lambda j,box,q=50:(lambda x: None if x is None else np.percentile(lin(x).reshape(-1,3),q,axis=0)*gn[j])(patch([P[j]],box)); hs=lambda q,i=b[0]: 0
    layer=mat if mat is not None else (0 if wc[0]>1.45*wc[1] and wc[0]>1.7*wc[2] and wc[1]<2.*wc[2] and lum(wc)<.25 and lum(wc)>.03 else 3 if not s['old'] and H>14 else 8 if s['yr']<1919 and H<14.6 and (b[5] or '')[:3] not in ('Ind','War') and (s['bays'] or L<9.5) or siding(P,by) else 1)
    f=dict(b=g['b'],a=[r2(v) for v in g['a']],e=[r2(v) for v in g['e']],d=r2(np.clip(s['d'],-1.1,.25)),z0=r2(z0),top=Z(top),m=[layer,hexc(np.clip(wc*(1.12 if layer==0 else 1.),.015,.85))],t=hexc(tc),sc=hexc(np.clip(s['sc'],.02,.85)))
    if s['casing']: f['w']=dict(st=3 if layer in(1,8) else 4 if False else 3,cw=.12,t=hexc(np.clip(s['rc'],.02,.85)))
    else: f['w']=dict(st=(2 if layer==0 else 1) if s['old'] else 0)
    f['w'].update(k=s['kind'],r=.2 if layer in(0,2) else .13 if s['old'] else .1); W_=[]; X=[]; g_=[]
    # ---- crown
    cov=lambda Q: sum(min(q['b'][1],L)-max(q['b'][0],0) for q in Q)/L; crown=None; ch=0
    mx,my=(g['a'][0]+g['e'][0])/2,(g['a'][1]+g['e'][1])/2; hot=float((tc.max()-tc.min())/max(tc.max(),1e-3)); china=-260<mx<135 and 190<my<800
    if china and (s['ti'] and cov(s['ti'])>.3 or s['cr'] and cov(s['cr'])>.4 and hot>.62 and top>gz(L/2)+5): crown='pag'; ch=1.15
    elif s['ti'] and cov(s['ti'])>.35: crown='mis'; ch=1.1
    elif s['cr'] and cov(s['cr'])>.3:
        h=med([q['b'][3]-q['b'][2] for q in s['cr']]); 
        if h>.75: crown='cl'; k=float(np.clip(h/1.75,.42,1.35)); ch=1.27*k
        else: crown='sm'; k=float(np.clip(h/.75,.6,1.1)); ch=.64*k
    wt=max([q['b'][3] for q in s['flat'] if q['b'][3]<top-.5]+[P[q['P'][0]].zc+(q['b'][3]-P[q['P'][0]].zc)*(1-.85/P[q['P'][0]].oc)+.1 for q in s['w'] if q['bay'] is not None and q['c']>.35 and q['b'][3]<top+.2] or [0]); wt=min(wt,top-.45); 
    if crown in('cl','sm') and wt+.12>top-ch: k*=max(.45,(top-wt-.12)/ch); ch=top-wt-.12
    # ---- bays
    co=[]; bx=[]
    for k_,q in enumerate(s['bays']):
        b0=q['b']; j=q['P'][0]; p=P[j]; D0=.85 if b0[1]-b0[0]>1.8 else .55; sh=lambda u:p.uc+(u-p.uc)*(1-D0/p.oc); zs=lambda z:p.zc+(z-p.zc)*(1-D0/p.oc); sh2=lambda u:p.uc+(u-p.uc)*(1-.5*D0/p.oc); u0,u1=max(.02,sh2(b0[0])),min(L-.02,sh2(b0[1])); m=(u0+u1)/2; ww=u1-u0
        if ww<.9: continue
        ws=[x for x in s['w'] if x['bay']==k_]; R_=[]
        for r in s['rows']:
            z=[x for x in ws if min(x['b'][3],r['z1'])-max(x['b'][2],r['z0'])>.5*(x['b'][3]-x['b'][2])]
            if z: v=(zs(med([x['b'][2] for x in z])),zs(med([x['b'][3] for x in z])));
            elif b0[2]<r['z0'] and b0[3]>r['z1'] and len(r['L'])>1: v=(r['z0'],r['z1'])
            else: continue
            if not R_ or v[0]>R_[-1][1]+.35: R_.append(v)
        bz0,bz1=zs(b0[2]),zs(b0[3])
        if not R_: n_=max(1,round((bz1-bz0)/3.1)); R_=[(bz0+.75+k2*(bz1-bz0)/n_,bz0+2.4+k2*(bz1-bz0)/n_) for k2 in range(n_)]
        if len(R_)>1: # a floor that was missed
            st=med(np.diff([r[0] for r in R_])); Q=[R_[0]]
            for r in R_[1:]:
                if st>2.4 and r[0]-Q[-1][0]>1.7*st: Q.append((Q[-1][0]+(r[0]-Q[-1][0])/2,Q[-1][1]+(r[1]-Q[-1][1])/2))
                Q.append(r)
            R_=Q
        cen=[x for x in ws if abs((x['b'][0]+x['b'][1])/2-(b0[0]+b0[1])/2)<.27*(b0[1]-b0[0])]; sd=[x for x in ws if x not in cen]; pr=defaultdict(int)
        for x in cen: pr[round(x['b'][2],1)]+=x.get('nn') or 1
        n_=int(np.clip(round(med(list(pr.values()))) if pr else round(ww*.6/1.1),1,4)); mw=med([x['b'][1]-x['b'][0] for x in cen]) if cen else ww*.5; sq=not sd and cen and mw*max(1,len(cen)/max(1,len(pr)))>.68*(b0[1]-b0[0]); chf=.05 if sq else float(np.clip((ww-mw*max(1,round(len(cen)/max(1,len(pr))))-.5)/2,.35,.75)) if cen else .5
        zt=max(R_[-1][1]+.45,min(bz1,top-.2)); rt=zt>top-1.7-ch*.5; z_=min(bz0,R_[0][0]-.5); z_=max(z_,s['gz'](m)+(2.2 if R_[0][0]-s['gz'](m)>3 else .1))
        if rt: zt=top-ch
        zt=min(max(zt,R_[-1][1]+.1),top-.1)
        for x in s['flat']:   # the bay ends above the window under it
            if x['b'][0]<u1-.2 and x['b'][1]>u0+.2 and (x['b'][2]+x['b'][3])/2<z_ and x['b'][3]>z_-.12: z_=min(x['b'][3]+.12,R_[0][0]-.15)
        sr=[r['z0'] for r in s['rows'] if len(r['L'])>1]; df=[v for v in np.diff(sorted(sr)) if 2.4<v<4.6]; st=float(med(df)) if df else 3.15
        while R_ and R_[-1][1]+st<zt-.15 and len(R_)<14: R_.append((R_[-1][0]+st,R_[-1][1]+st))     # storeys nobody saw
        while R_ and R_[0][0]-st>z_+.35 and len(R_)<14: R_.insert(0,(R_[0][0]-st,R_[0][1]-st))
        if zt<R_[-1][1]+.1: R_=[r for r in R_ if r[1]+.1<zt]
        if not R_: continue
        BX_={}   # the bay's own paint, and the panels between its windows
        mids=[((b0[0]+b0[1])/2-.22*(b0[1]-b0[0]),(b0[0]+b0[1])/2+.22*(b0[1]-b0[0]),x1+.38,x2-.38) for x1,x2 in zip([v[1] for v in R_],[v[0] for v in R_][1:]) if x2-x1>1.05]
        sp=[c for c in (col(j,(q0,q1,p.zc+(a0-p.zc)/(1-D0/p.oc),p.zc+(a1-p.zc)/(1-D0/p.oc))) for q0,q1,a0,a1 in mids) if c is not None]
        dd=lambda a_,b_: float(np.abs(np.log((np.maximum(a_,0)+.03)/(np.maximum(b_,0)+.03))).mean())
        if len(sp)>1 and max(dd(x,np.median(sp,0)) for x in sp)<.2:
            sp=np.median(sp,0); hue=lambda c:np.maximum(c,1e-3)/np.maximum(c,1e-3).sum(); far=lambda a_,b_:dd(a_,b_)>.33 and (np.abs(hue(a_)-hue(b_)).max()>.05 or dd(a_,b_)>.55)
            if far(sp,wc):
                if np.abs(hue(sp)-hue(wc)).max()>.09 and lum(sp)>.03: BX_=dict(pf=hexc(np.clip(sp,.02,.8)))
                elif lum(sp)>1.25*lum(wc): BX_=dict(bm=[9,hexc(np.clip(sp,.02,.82))])
        co.append([r2(u0),r2(u1),'b',dict(BX_,z0=Z(z_),z1=Z(zt),d=D0,ch=r2(chf),n=n_,F=[[Z(a_),Z(b_)] for a_,b_ in R_],**(dict(rt=1,cap=0) if rt and crown else {}))]); bx.append((u0,u1,z_,zt))
    # ---- windows
    for q in sorted(s['flat'],key=lambda q:(round(q['b'][2],1),q['b'][0])):
        u0,u1,a_,b_=q['b']; u0=max(u0,.1); u1=min(u1,L-.1); a_=max(a_,gz((u0+u1)/2)+.12); b_=min(b_,top-.25)
        if u1-u0<.3 or b_-a_<.35 or any(min(u1,x[1])-max(u0,x[0])>.25*(u1-u0) and min(b_,x[3])-max(a_,x[2])>.2 for x in bx): continue
        nn=q.get('nn')
        if not nn: near=[x for x in s['w'] if x.get('nn') and abs((x['b'][1]-x['b'][0])-(u1-u0))<.15]; nn=near[0]['nn'] if near else max(1,round((u1-u0)/1.1)); q['ar']=near[0]['ar'] if near else 0
        W_.append([C2(u0),C2(u1),C2(a_-z0),C2(b_-z0),int(nn),q.get('ar',0)])
    # rows go on above what the picture shows
    if H>43 and W_:
        hi=max(w[3] for w in W_)/100; rz=sorted({w[2] for w in W_}); 
        if hi<H-6 and len(rz)>3:
            st=med(np.diff(rz)); lastr=max(rz,key=lambda z:(sum(w[2]==z for w in W_),z)); tmpl=[w for w in W_ if w[2]==lastr]
            if st>200: 
                z=max(rz)+st
                while z/100+2.6<H: W_+=[[w[0],w[1],int(z),int(z+w[3]-w[2]),w[4],w[5]] for w in tmpl]; z+=st
    # ---- fire escapes
    fe=[q for q in fuse(by[F],.3,.6) if q['c']>.36 and q['b'][1]>0 and q['b'][0]<L]; fg=[]
    for q in sorted(fe,key=lambda q:q['b'][2]):
        p=P[q['P'][0]]; u=[p.uc+(v-p.uc)*(1-.6/p.oc) for v in q['b'][:2]]; z=q['b'][2]+.08
        for x in fg:
            if min(u[1],x['u'][1])-max(u[0],x['u'][0])>.5*min(u[1]-u[0],x['u'][1]-x['u'][0]): x['L'].append((z,*u,q)); break
        else: fg.append(dict(u=u,L=[(z,*u,q)]))
    for x in fg:
        zz=[]
        for z,*_ in sorted(x['L'],key=lambda v:v[0]):
            sl=[r['z0'] for r in s['rows'] if abs(r['z0']-.3-z)<.6]; z=min(sl,key=lambda v:abs(v-.3-z))-.3 if sl else z
            if z<gz(np.clip(x['u'][0],0,L))+2.4: continue
            if not zz or z-zz[-1]>1.9: zz.append(z)
        if len(zz)>1:
            st=min(np.diff(zz)); o=[zz[0]]
            for z in zz[1:]:
                n_=round((z-o[-1])/st) if st>2.3 else 1; o+=[o[-1]+(z-o[-1])*k3/n_ for k3 in range(1,n_+1)]
            zz=o
        u0=med([v[1] for v in x['L']]); u1=med([v[2] for v in x['L']])
        if not zz or u1-u0<1.2: continue
        if u1-u0>6: m=(u0+u1)/2; u0,u1=m-3,m+3
        q=x['L'][0][3]; c=None
        one=len(zz)==1; X.append(['fe',r2(max(-.1,u0)),r2(min(L+.1,u1)),[Z(z) for z in zz],hexc(np.clip(tc*.8,.02,.7)) if lum(tc)>.35 and hash_(g['b'])%3==0 else '#1e2022',0 if one else 1,0 if one else r2(max(0,top-zz[-1]+.9))]); 
    # ---- shops, doors, garages
    ow=words(i); nm=tenants(g['b']); used=set(); T_=[]
    def text(bb):
        L_=[o for o in ow if bb[0]-.25<(o[2]+o[3])/2<bb[1]+.25 and bb[2]-.2<(o[4]+o[5])/2<bb[3]+.2]; L_.sort(key=lambda o:-(o[5]-o[4])**2*min(len(o[0]),9)); 
        for o in L_: used.add(id(o))
        return L_
    items=[]
    biz=b[12] in shop_lots() or bool(nm) or any(k_ in str(b[5]) for k_ in('etail','ommerc','otel','ffice'))
    for q in s['sh']:
        w_=q['b'][1]-q['b'][0]
        if biz or q['c']>.62 or any(o[2]<q['b'][1] and o[3]>q['b'][0] and o[1]>.8 and len(o[0])>4 for o in ow): items.append(['s',*q['b'],q])
        elif 2.1<w_<6.5 and q['b'][2]-gz((q['b'][0]+q['b'][1])/2)<1.1: items.append(['r',*q['b'],q])     # nobody trades here: a dark garage door
    for q in s['ga']: items.append(['r',*q['b'],q])
    for q in s['dr']: items.append(['d',*q['b'],q])
    # the foot of a big building downtown: where the picture is dark as glass, or hidden, the wall is a glazed lobby between piers
    if g['a'][0]>-420 and (H>24 or H>7 and any(k_ in str(b[5]) for k_ in('etail','ommerc','otel','ffice','ixed'))) and L>5:
        busy=sorted([(it[1],it[2]) for it in items if it[4]-gz((it[1]+it[2])/2)>1.6]+[(q['b'][0],q['b'][1]) for q in s['w'] if q['b'][2]<gz((q['b'][0]+q['b'][1])/2)+2.6]); u=.5; gaps=[]
        for a_,b_ in busy+[(L-.5,L)]:
            if a_-u>3.4: gaps.append((u+.25,a_-.25))
            u=max(u,b_)
        for a_,b_ in gaps:
            n_=max(1,round((b_-a_)/5.6)); st=(b_-a_)/n_
            for k_ in range(n_):
                u0=a_+k_*st+.35; u1=u0+st-.7; z=gz((u0+u1)/2); bb=(u0,u1,z+1.,z+3.2); j_=next((j for j in range(len(P)) if P[j].a<=u0+.6 and P[j].e>=u1-.6),None); hid=s['seen'](bb)
                if j_ is None or z+4.4>top: continue
                c=col(j_,bb,50); hi=col(j_,bb,85)
                if hid>.55 or c is not None and lum(c)<.55*lum(wc) and lum(c)<.2: items.append(['s',u0,u1,z+.25,min(z+3.9,top-.6),dict(b=[u0,u1,z+.25,z+3.9],c=.3,P=[j_],n=0,lob=1)])
    for it in items: it[1]=max(.12,it[1]); it[2]=min(L-.12,it[2]); it[4]=min(it[4],top-.35)
    items=[it for it in items if it[2]-it[1]>.5]; shops=[it for it in items if it[0]=='s']; shops.sort(key=lambda it:it[1]); M_=[]
    for it in shops:
        if M_ and it[1]<M_[-1][2]+.05 and min(it[4],M_[-1][4])-max(it[3],M_[-1][3])>1: M_[-1][2]=max(it[2],M_[-1][2]); M_[-1][3]=min(it[3],M_[-1][3]); M_[-1][4]=max(M_[-1][4],it[4])
        elif M_ and it[1]<M_[-1][2]: continue
        else: M_.append(it)
    shops=M_; doors=sorted([it for it in items if it[0]=='d'],key=lambda it:it[1]); gar=[it for it in items if it[0]=='r']; names=[]
    for it in shops:
        z=gz((it[1]+it[2])/2); lo=min(gz(it[1]),gz(it[2])); q=it[5]; free=s['seen']((it[1],it[2],z+.1,max(z+.3,it[3])))<.5 if it[3]>z+.35 else True; bh=float(np.clip(it[3]-z,.12,1.2)) if free else .45; a_=lo+.06; b_=float(np.clip(it[4],z+2.0,z+4.6)); o=dict(b=[r2(bh+z-lo),0]); D_=[]
        for dd in list(doors):
            m=(dd[1]+dd[2])/2
            if it[1]-.35<m<it[2]+.35 and dd[2]-dd[1]<2.4: D_.append(dd); doors.remove(dd); it[1]=min(it[1],dd[1]-.05); it[2]=max(it[2],dd[2]+.05)
        it[1]=max(.12,it[1]); it[2]=min(L-.12,it[2])
        if not D_ and it[2]-it[1]>3.6 and not any(abs((dd[1]+dd[2])/2-(it[1]+it[2])/2)<(it[2]-it[1])/2+1.4 for dd in doors): u=it[2]-1.15 if hash_(g['b']+len(g_))%2 else it[1]+.1; D_=[[0,u,u+1.02]]
        for k3,dd in enumerate(D_[:2]): o['d2' if k3 else 'd']=[r2(max(it[1]+.03,dd[1])),r2(min(it[2]-.03,dd[2])),.3+.35*(hash_(g['b']+k3)%2),'g']
        c=None; j=q['P'][0]; v=[col(j,bb) for bb in((it[1]-.02,it[1]+.09,it[3]+.4,it[4]-.2),(it[1]+.2,it[2]-.2,it[4]-.1,it[4]+.02))]; v=[x for x in v if x is not None]
        if v: c=np.clip(min(v,key=lum),.012,.6); o['f']=hexc(c)
        o['b'][1]=hexc(np.clip((s['lc'] if s['lc'] is not None else wc)*.75,.015,.6)) if bh>.3 else o.get('f','#2b2d2f')
        if b_-z>3.3: o['tr']=r2(min(.95,b_-z-2.35))
        g_.append(['s',r2(it[1]),r2(it[2]),Z(a_),Z(b_),o]); names.append((it,o))
    for it in doors:
        z=gz((it[1]+it[2])/2); q=it[5]; w_=it[2]-it[1]; rs=it[3]-z; vis_=s['seen']((it[1],it[2],z,z+.8))<.4; st=int(np.clip(round(rs/.17),0,7)) if vis_ and rs>.25 else 0; b_=float(np.clip(it[4],z+2.05,z+5.2)); c=col(q['P'][0],(it[1]+.2*w_,it[2]-.2*w_,it[3]+.3,it[3]+1.)); dark=c is None or lum(c)<.05; ar=arch(P,q) if w_>.9 else 0
        if any(min(it[2],x[2])-max(it[1],x[1])>.1 for x in g_): continue
        if w_>1.35 or ar or st or b_-z>3.1: g_.append(['n',r2(it[1]),r2(it[2]),Z(z+.02),Z(b_),dict(ar=ar,r=1.1 if dark else .35,cw=.22 if s['old'] else 0,tl=9,**(dict(steps=st) if st else {}),**({} if dark else dict(c=hexc(np.clip(c,.02,.7)),f=hexc(np.clip(c*.8,.02,.7)))))])
        else: g_.append(['d',r2(it[1]),r2(it[2]),Z(z+.02),Z(b_),dict(k='gp' if hash_(g['b'])%3 else 'p',c=hexc(np.clip(c,.02,.7)) if not dark else '#33281f')])
    for it in gar:
        z=min(gz(it[1]),gz(it[2])); q=it[5]; c=col(q['P'][0],(it[1]+.2,it[2]-.2,it[3]+.5,it[4]-.3)); c=np.clip(c,.02,.8) if c is not None else np.array([.5,.48,.44])
        if any(min(it[2],x[2])-max(it[1],x[1])>.1 for x in g_): continue
        g_.append(['r',r2(it[1]),r2(it[2]),Z(z+.02),Z(float(np.clip(it[4],z+2.,z+4.6))),dict(c=hexc(c),**(dict(k='roll') if it[2]-it[1]>3.4 or 'ffice' in str(b[5]) or 'ndustr' in str(b[5]) else {}))])
    gt=max([x[4] for x in g_] or [0])
    def clash(w): return any(min(w[1]/100,x[2])-max(w[0]/100,x[1])>.05 and min(w[3]/100,x[4])-max(w[2]/100,x[3])>.05 for x in g_)
    W_=[w for w in W_ if not clash(w)]
    # ---- awnings and signs
    aw=[];sg=[]
    for q in fuse(by[A],.3,.6):
        b0=q['b']
        if q['c']<.33 or b0[1]<.2 or b0[0]>L-.2 or b0[1]-b0[0]<.7: continue
        p=P[q['P'][0]]; k3=1-.9/p.oc; u0,u1=[p.uc+(v-p.uc)*k3 for v in b0[:2]]; zb=p.zc+(b0[2]-p.zc)*k3; zt=b0[3]; u0=max(-.05,u0); u1=min(L+.05,u1); z=gz(np.clip((u0+u1)/2,0,L)); zb=max(zb,z+2.05); h=float(np.clip(zt-zb,.45,2.)); bg,fg=seg_colour(p,(b0[0]+.1,b0[1]-.1,b0[2]+.1*h,b0[3]-.15*h),gn[q['P'][0]])
        if bg is None or u1-u0<.6 or zb>z+7: continue
        aw.append(dict(b=(u0,u1,zb,zb+h),bg=np.clip(bg,.012,.8),fg=np.clip(fg,.01,.9),raw=b0,j=q['P'][0]))
    for q in fuse(by[T],.35,.7):
        b0=q['b']; 
        if q['c']<.33 or b0[1]<0 or b0[0]>L or (b0[3]-b0[2])*(b0[1]-b0[0])<.12 or s['seen'](b0)>.5 or b0[2]<gz(np.clip(b0[0],0,L))+1.6: continue
        bg,fg=seg_colour(P[q['P'][0]],b0,gn[q['P'][0]])
        if bg is not None: sg.append(dict(b=b0,bg=np.clip(bg,.012,.85),fg=np.clip(fg,.01,.95),j=q['P'][0]))
    for o in ow:   # lettering that stands on the wall without a board the reader saw
        h_=o[5]-o[4]; w_=o[3]-o[2]; m_=(o[2]+o[3])/2; z=gz(np.clip(m_,0,L)); t_=re.sub('[^A-Za-z]','',o[0])
        if o[1]<.8 or h_<.2 or w_<.9 or len(t_)<4 or not .3<m_<L-.3 or not 2.2<o[4]-z<9 or PERSON.search(o[0]) or h_>1.3: continue
        if not biz and (o[1]<.85 or len(t_)<8) or o[1]<.87 and len(t_)<12 and not any(lev(norm(o[0]),norm(x))<=len(norm(x))*.3 or norm(x)[:6] in norm(o[0]) for x in nm if len(norm(x))>3): continue
        b0=[max(.05,o[2]-.18),min(L-.05,o[3]+.18),o[4]-.12,o[5]+.12]
        if any(iou(b0,y['b'])[1]>.3 for y in sg) or any(iou(b0,y['raw'])[1]>.3 for y in aw) or any(iou(b0,y['b'])[1]>.5 for y in s['w']+s['sh']): continue
        bg,fg=seg_colour(P[0],b0,gn[0])
        for j_ in range(len(P)):
            if P[j_].a<=m_<=P[j_].e: bg,fg=seg_colour(P[j_],b0,gn[j_]); break
        if bg is not None: sg.append(dict(b=b0,bg=np.clip(bg,.012,.85),fg=np.clip(fg,.01,.95),j=0))
    def name(bb,wide):
        t_=[o for o in text(bb) if o[1]>.72 and (len(norm(o[0]))>2 or len(re.findall(r'[\u4e00-\u9fff]',o[0]))>1) and not PERSON.search(o[0])]; s_=norm(''.join(o[0] for o in t_))
        for x in nm:
            y=norm(x)
            if len(y)>3 and s_ and (y in s_ or len(s_)>5 and s_ in y or any(lev(norm(o[0]),y)<=len(y)*.3 for o in t_)): return [(x.upper() if t_[0][0].isupper() else x)]
        r=[o[0].strip() for o in t_ if o[1]>.86 and re.fullmatch(r"[A-Za-z0-9&'’.,!\- ]+",o[0].strip()) and re.search('[A-Za-z]{3}',o[0])]; r+=[re.sub(r'[^\u4e00-\u9fff]','',o[0]) for o in t_ if o[1]>.84 and len(re.findall(r'[\u4e00-\u9fff]',o[0]))>1 and len(re.findall(r'[\u4e00-\u9fff]',o[0]))>.7*len(o[0].strip()) and (len(re.findall(r'[\u4e00-\u9fff]',o[0]))>3 or re.search('[店館馆行樓楼堂餐市場场會会社廠厂園园軒轩記记銀银書书茶餅饼]',o[0]))]; return r[:2]
    for x in aw:
        t_=name(x['raw'],1); X.append(['aw',*map(r2,x['b'][:2]),Z(x['b'][2]),Z(x['b'][3]),r2(np.clip((x['b'][3]-x['b'][2])*.95,.65,1.25)),hexc(x['bg']),(' '.join(t_) if len(' '.join(t_))<27 else t_[0])[:34] if t_ else '',dict(c=hexc(x['fg']))]); x['t']=t_
    for x in sg:
        b0=x['b']; h=b0[3]-b0[2]; w_=b0[1]-b0[0]; t_=name(b0,w_>h); x['t']=t_
        if any(iou(b0,y['raw'])[1]>.5 for y in aw): continue
        if h>1.5*w_ and h>.9: 
            if t_: X.append(['blade',r2(np.clip((b0[0]+b0[1])/2,.15,L-.15)),Z(b0[2]),Z(b0[3]),r2(np.clip(w_,.5,1.1)),hexc(x['bg']),[[c_,.5,(k3+.5)/len(t_[0]),.8/len(t_[0]),hexc(x['fg']),0] for k3,c_ in enumerate(t_[0][:16])] if len(t_[0])<17 else []])
            continue
        if not t_ and (w_<1.2 or h<.3): continue
        u0,u1=max(.03,b0[0]),min(L-.03,b0[1]); 
        if u1-u0<.3: continue
        X.append(['sign',r2(u0),r2(u1),Z(b0[2]),Z(b0[3]),.1,hexc(x['bg']),[[t_[0][:34],.5,.52 if len(t_)<2 else .36,.62 if len(t_)<2 else .4,hexc(x['fg']),0]]+([[t_[1][:44],.5,.76,.22,hexc(x['fg']),0]] if len(t_)>1 else []) if t_ else [],'box',.08])
    for it,o in names:
        near=' '.join(' '.join(x.get('t') or []) for x in aw+sg if x['b'][1]>it[1]-.5 and x['b'][0]<it[2]+.5); o['w']=ware(near+' '+(' '.join(nm) if len(shops)==1 else ''),['generic','cafe','clothes','office'][hash_(g['b']+int(it[1]*3))%4]); 
        if hash_(g['b']+7)%3==0: o['bl']=r2(.15+.1*(hash_(g['b'])%4))
    # ---- shops that parked cars or trees hid: under an awning or a name sign, or where the city lists a shop and nothing of the ground floor was seen
    if (biz or any(x.get('t') and x['b'][1]-x['b'][0]>2.4 for x in aw)) and g['main'] and L>2.6:
        def free_(u0,u1):
            F_=[(max(.15,u0),min(L-.15,u1))]
            for x in g_: F_=[p_ for c_,d_ in F_ for p_ in((c_,min(d_,x[1]-.12)),(max(c_,x[2]+.12),d_)) if p_[1]-p_[0]>1.3]
            return sorted(F_,key=lambda p_:p_[0]-p_[1])
        new=[]
        for x in aw+[y for y in sg if (y.get('t') or y['b'][1]-y['b'][0]>2.2) and y['b'][3]-y['b'][2]<1.6*(y['b'][1]-y['b'][0])]:
            u0,u1,zb=x['b'][0],x['b'][1],x['b'][2]; z=gz(np.clip((u0+u1)/2,0,L))
            if not 1.9<zb-z<5.2 or sum(max(0,min(u1,y[2])-max(u0,y[1])) for y in g_)>.3*(u1-u0): continue
            e_=.45 if x in sg else 0; F_=free_(u0-e_,u1+e_)
            if F_ and (s['seen']((F_[0][0],F_[0][1],z+.5,z+2.))>.3 or x in aw and u1-u0>2.4): new.append((*F_[0],min(zb,z+3.6))); g_.append(['s',*F_[0],0,0,{}])
        g_=[y for y in g_ if y[4]]
        if not new and not any(y[0]=='s' for y in g_) and (b[12] in shop_lots() or nm):
            F_=free_(0,L); z=gz(L/2)
            if F_ and F_[0][1]-F_[0][0]>2.4 and s['seen']((*F_[0],z+.4,z+2.3))>.55: c_,d_=F_[0]; new.append((c_,min(d_,c_+6.5),z+2.9))
        for u0,u1,zt in new:
            z=gz((u0+u1)/2); lo=min(gz(u0),gz(u1)); o=dict(b=[r2(.45+z-lo),hexc(np.clip((s['lc'] if s['lc'] is not None else wc)*.75,.015,.6))],f='#2b2d2f'); zt=min(zt,top-.35)
            if zt-z<2: continue
            if not any(y[0] in 'dn' and y[1]<u1+1.5 and y[2]>u0-1.5 for y in g_): v=u1-1.15 if hash_(g['b']+len(g_))%2 else u0+.1; o['d']=[r2(v),r2(v+1.02),.45,'g']
            if zt-z>3.1: o['tr']=r2(min(.95,zt-z-2.35))
            o['w']=ware(' '.join(nm) if len(new)==1 else '',['generic','cafe','clothes','office'][hash_(g['b']+int(u0*3))%4]); g_.append(['s',r2(u0),r2(u1),Z(lo+.06),Z(zt),o])
        if new: W_=[w for w in W_ if not clash(w)]; gt=max([x[4] for x in g_] or [0])
    # ---- ground floor of another colour, belts, crown
    gfz=Z(s['gfz']); lc=s['lc']; bb0=min([x[2] for x in bx]+[1e9])-z0
    if g_ and gt+.25<gfz+.8 and lc is not None and float(np.abs(np.log((lc+.03)/(wc+.03))).mean())>.24 and H>gfz+2: f['gz']=r2(min(max(gt+.3,gfz-.15),bb0-.05 if bx else 1e9)); f['gm']=[layer if lc[0]>1.45*lc[1] else 9 if any(x[0]=='s' for x in g_) else layer if layer!=0 else 1,hexc(np.clip(lc,.015,.8))]
    if s['old'] and H>7 and gt<gfz+.3 and not any(gfz-.2<w[3]/100 and gfz+.25>w[2]/100 for w in W_) and gfz<bb0: X.append(['run',r2(gfz),0,r2(L),[[0,0],[.06,.03],[.08,.1],[.16,.16],[.18,.24],[0,.29]]])
    if crown=='pag': X.append(['crown',0,r2(L),Z(top)+.2,'pag',1,'#c79a2c' if tc[0]>1.3*tc[2] and tc[1]>.62*tc[0] else '#2c5f45' if hash_(g['b'])%3 else '#8a3a28'])
    elif crown=='mis': X.append(['crown',0,r2(L),Z(top)+.15,'mis',1])
    elif crown: X.append(['crown',0,r2(L),Z(top)+(.12 if crown=='cl' else .04),crown,r2(k)])
    elif H>5: X.append(['crown',0,r2(L),Z(top)+.05,'cap',1])
    # high walls: the photos see the upper floors too steeply, so only the base is modelled and the painted wall goes on above
    nf=max(1,(H-4.5)/3.7); fl_=len({round(w[2]/150) for w in W_ if w[2]/100>gfz-.5}|{round(a_/1.5) for c in co for a_,_ in c[3]['F']}); nw=len([w for w in W_ if w[2]/100>gfz-.5])+sum(len(c[3]['F'])*2 for c in co)
    if H>42 or H>21 and (fl_<.6*nf or nw<.3*nf*L/2.6):
        zc=float(np.clip(max(gfz+.15,gt+.55),4.4,11.)); W_=[w for w in W_ if w[3]/100<zc-.25]; co=[]; keep=[]
        for x in X:
            k_=x[0]; hi={'run':1,'crown':3,'blade':3,'sign':4,'aw':4}.get(k_); 
            if k_ in('crown','fe') or hi and x[hi]>zc-.05 and k_!='blade': continue
            keep.append(x)
        X=keep+[['run',r2(zc-.34),0,r2(L),[[0,0],[.05,.03],[.07,.1],[.14,.16],[.16,.24],[.02,.34]]]]; f['top']=f['cut']=r2(zc); f.pop('gz',None) if f.get('gz',0)>zc-.4 else 0
        if lc is not None: f['m']=[layer if layer!=8 else 1,hexc(np.clip(lc,.015,.85))]; f.pop('gz',None); f.pop('gm',None)
    f['W']=W_; f['co']=co; f['g']=g_; f['x']=X; f['h']=r2(float(np.mean(s['vis']>.6)) if len(s['vis']) else 0); return f
def hash_(n): n=(int(n)*2654435761)&0xffffffff; return (n>>7)^(n>>19)
def job(i):
    try:
        f=build(i)
        if f: json.dump(f,open(R+f'spec/{i}.json','w'),separators=(',',':'),ensure_ascii=False)
        return i,None
    except Exception as ex:
        import traceback; return i,traceback.format_exc()[-400:]
if __name__=='__main__':
    os.makedirs(R+'spec',exist_ok=True); from concurrent.futures import ProcessPoolExecutor; I=[int(x) for x in sys.argv[1:]] or sorted(int(os.path.basename(f)[:-5]) for f in glob.glob(R+'fdet/*.json')); er=0
    if not sys.argv[1:]:   # only what is new since the last run; ALL=1 also redoes what an older version of this program wrote
        mt=lambda f: os.path.getmtime(f) if os.path.exists(f) else 0
        I=[i for i in I if max(mt(__file__) if 'ALL' in os.environ else 0,mt(R+f'fdet/{i}.json'),mt(R+f'ocr/{i}.json'))>mt(R+f'spec/{i}.json')]
    tenants(0)
    with ProcessPoolExecutor(4) as EX:
        for i,e in EX.map(job,I,chunksize=8):
            if e: er+=1; (er<4) and print(i,e)
    print(len(I),'fronts',er,'errors')
