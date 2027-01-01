# fronts described by a picture model (raw/cards2/ans.jsonl) -> site/data/fronts.json in place of the looks borrowed from a neighbor; the rest gets a look of its own (vary)
# base copy: raw/ss/fronts_typed.json (written by sg_put.py); a second run starts from it again
import json,gzip,base64,math,os,sys,re,random,collections,shutil,glob
R='/home/user/sf/raw/'; P='/home/user/sf/site/data/fronts.json'; BK=R+'ss/fronts_typed.json'; sys.path.insert(0,'/home/user/sf/tools')
if not os.path.exists(BK): shutil.copy(P,BK)
import numpy as np; from pano import ground
G=json.load(open(R+'groups.json')); BL=json.load(open('/home/user/sf/site/data/buildings.json')); FR=json.loads(gzip.decompress(base64.b64decode(json.load(open(BK))['z'])))
MAT=dict(brick=0,stucco=1,stone=2,concrete=3,granite=5,tile=6,solid_brick=7,wood_siding=8,paint=9,metal=10); GOODS=set('hardware grocery clothes cafe salon plants office dine bar jewel gift herbs bakery laundry rack gallery books phone bank gym slats curtain paper film empty'.split()); FACE=dict(sans=5,condensed=1,serif=11,slab=9,script=14,zh=19)
r2=lambda v:round(float(v),3); hx=lambda c,d='#8a8580':c.lower() if isinstance(c,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',c) else d; num=lambda *v:all(isinstance(x,(int,float)) and math.isfinite(x) for x in v); lum=lambda c:sum(int(c[k:k+2],16)*w for k,w in((1,.3),(3,.59),(5,.11)))
def art(t,w,h,c,st):
    lat=not re.search(r'[\u3000-\u9fff]',t); f=FACE.get(st,5); f=19 if not lat else 5 if f==19 else f; H=h*.5 if h<.9 else min(h*.42,.5); W=min(w*.9,H*(.62 if f==1 else .78)*len(t)*(1 if lat else 1.35)); 
    if W<H*.42*len(t): H=max(.07,W/(len(t)*.5))
    return [['t',t,round(w*125),round(h*125),round(H*250),round(W*250),c,f,0,0]]
CL=re.compile(r'\b(MD|DDS|PhD|Esq|Attorney)\b|leas(e|ing)\b|^rent$|for (rent|sale)|available|vacant|\bSF\b|^sf-|full building|^(space|cbre|newmark|go|gar|h|l|y|n\. clark.*)$|realty|real estate|^\W*(\+?1 )?\(?\d{3}\)?[- ]\d{3}',re.I)
PR=re.compile('('+json.load(open(R+'private_signs.json'))['name']+')',re.I); ODD=re.compile(r'f\*ck|[★◆♥♡→←↓↑□■●▲▼′″*~]')
def words(t): t=ODD.sub(' ',str(t or '')); t=re.sub(r'\s+',' ',t).strip(); return '' if CL.search(t) or PR.search(t) or len(t)>44 else t
ONE=set('column ornament lamp ac pipe flag blade'.split())
def shift(a,f):   # every position along the wall goes through f
    X=lambda v:f(v) if num(v) else v; a=json.loads(json.dumps(a))
    for q in(a.get('W') or [])+(a.get('bays') or []):
        if isinstance(q,list) and len(q)>1: q[0],q[1]=X(q[0]),X(q[1])
    for q in a.get('S') or []:
        if isinstance(q,dict):
            for h in 'lr': q[h]=X(q.get(h))
            if isinstance(q.get('door'),list) and len(q['door'])>1: q['door'][:2]=[X(v) for v in q['door'][:2]]
    for q in a.get('F') or []:
        if isinstance(q,list) and len(q)>2 and q[0]!='quoins':
            q[1]=X(q[1])
            if q[0] not in ONE: q[2]=X(q[2])
    return a
def ongrid(a):   # Astra stretched some answers of part 1 to the wall's length; "at" names parts as [place in the answer, place on the photo's grid]
    P=sorted([p for p in a.get('at') or [] if isinstance(p,list) and len(p)==2 and num(*p)])
    if not P: return a
    (r0,g0),(r1,g1)=P[0],P[-1]; k=(g1-g0)/(r1-r0) if r1-r0>2.5 else 1.
    if not .7<k<1.45: k=1.; r0,g0=(r0+r1)/2,(g0+g1)/2
    return a if abs(g0-r0)<.25 and abs(g1-r1)<.25 else shift(a,lambda v:g0+(v-r0)*k)
def settle(a,L):   # a photo placed too far left or right: everything moves with the building's own ends
    e=a.get('edge')
    if not(isinstance(e,list) and len(e)==2): return a
    l,r=[v if num(v) else None for v in e]; k=1.
    if l is None and r is None: return a
    if l is not None and r is not None:
        if L<29.5 and .8<(r-l)/L<1.25: k=L/(r-l)
        elif abs(r-L)<abs(l): l=None   # only one end can be right
    x0=l if l is not None else r-L
    if abs(x0)<.12 and abs(k-1)<.02 or abs(x0)>6: return a
    return shift(a,lambda v:(v-x0)*k)
def lift(a,dz):   # the sheets count from the sidewalk at the front's start, the page from the lowest point of its sidewalk
    if abs(dz)<.02: return a
    a=json.loads(json.dumps(a)); Z=lambda v:v+dz if num(v) else v
    for q in(a.get('W') or [])+(a.get('bays') or []):
        if isinstance(q,list) and len(q)>3: q[2],q[3]=Z(q[2]),Z(q[3])
    for q in a.get('bays') or []:
        if isinstance(q,list) and len(q)>7 and isinstance(q[7],list): q[7]=[[Z(v) for v in x] if isinstance(x,list) else x for x in q[7]]
    for q in a.get('S') or []:
        if isinstance(q,dict): q['b'],q['t']=Z(q.get('b') or 0),Z(q.get('t'))
    for k in('ground','up'):
        if isinstance(a.get(k),list) and a[k]: a[k][0]=Z(a[k][0])
    TWO={'awning':(3,4),'sign':(3,4),'column':(2,3),'quoins':(2,3),'pipe':(2,3),'blade':(2,3),'ornament':(2,),'lamp':(2,),'ac':(2,),'flag':(2,),'cornice':(3,),'band':(3,),'balcony':(3,),'canopy':(3,)}
    for q in a.get('F') or []:
        if isinstance(q,list) and q:
            if q[0]=='fire_escape' and len(q)>3 and isinstance(q[3],list): q[3]=[Z(v) for v in q[3]]
            else:
                for i in TWO.get(q[0],(3,4)):
                    if len(q)>i: q[i]=Z(q[i])
    return a
PAR=json.load(open(R+'par.json')) if os.path.exists(R+'par.json') else {}   # laser heights of the wall's top edge above the front's top, just inside the wall (tools/fr_par.py)
def raised(f):   # a front ends where the laser sees its parapet end; its cornice goes up with it
    p=PAR.get(str(f['k']))
    if f.get('cut') or not p or not(p[0]>.3 and p[2]<2.6 and p[2]-p[0]<.5): return f
    d=r2(p[1]); f=json.loads(json.dumps(f)); H=f['top']; f['top']=r2(H+d); f['_u']=d
    for x in f.get('x') or []:
        if x[0]=='crown' and abs(x[3]-H)<.4: x[3]=r2(x[3]+d)
    for c in f.get('co') or []:
        if c[2]=='b' and c[3].get('rt'): c[3]['z1']=r2(c[3]['z1']+d)   # a bay under the cornice grows up to it
    return f
def build(f,a):
    g=G[int(f['k'])]; L=g['l']; a=lift(settle(ongrid(a),L),g['g0']-f['z0']); H=f['top']; H0=H-f.get('_u',0); A,E=np.array(g['a']),np.array(g['e']); t=(E-A)/L; n=np.array([t[1],-t[0]]); z0=f['z0']; gu=lambda u:(lambda p:float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0]))(A+t*float(np.clip(u,.2,L-.2))+n*1.2)-z0
    W_=a.get('wall') or ['stucco','#b8b0a2']; q=dict(k=f['k'],b=f['b'],a=f['a'],e=f['e'],d=f['d'],z0=f['z0'],top=f['top'],m=[MAT.get(W_[0],1),hx(W_[1])],t=hx(a.get('trim'),'#d8d2c4'),sc=hx(a.get('sash'),'#3a3a38')); q['m'][1]=tame(q['m'][1])
    w=a.get('win') or {}; q['w']={'st':int(w.get('frame',1)) if w.get('frame',1) in range(6) else 1,'k':w.get('kind') if w.get('kind') in('dh','fx','sl','tr','grid') else 'dh','r':.13}
    big=L>31; rep=lambda X,i,j:X
    def span(l,r,m=.12): l,r=max(l,m),min(r,L-m); return (l,r) if r-l>.25 else None
    S=[]; 
    for s in a.get('S') or []:
        if not(isinstance(s,dict) and num(s.get('l'),s.get('r'),s.get('t'))): continue
        p=span(s['l'],s['r']); 
        if not p: continue
        l,r=p; z=gu((l+r)/2); lo=min(gu(l),gu(r)); b=float(s.get('b') or 0); tp=min(float(s['t']),H-.25)
        # the model counts from the sidewalk at the grid's zero; the page keeps the true ground at each opening
        b=lo+.05 if abs(b-z)<.5 or s['type'] in('shop','garage') else max(b,lo+.02); tp=max(tp,z+1.95); ty=s.get('type')
        if tp>H-.15 or tp-b<.3 or any(l<x[2]-.05 and r>x[1]+.05 for x in S): continue
        if ty=='shop':
            bs=s.get('base') or [.45,'#5a554e']; o=dict(b=[r2(np.clip(bs[0]+z-lo,.05,1.4)),hx(bs[1])],f=hx(s.get('frame'),'#2b2d2f')); d=s.get('door')
            if isinstance(d,list) and len(d)>1 and num(d[0],d[1]) and d[0]>l-.2 and d[1]<r+.2 and .6<d[1]-d[0]<2.6: o['d']=[r2(max(d[0],l+.03)),r2(min(d[1],r-.03)),r2(np.clip(d[2] if len(d)>2 and num(d[2]) else .3,0,1.6)),'g' if len(d)<4 or d[3]!=0 else 0]
            tr=s.get('transom')
            if num(tr) and .2<tr<tp-z-1.9: o['tr']=r2(tr)
            o['w']=s.get('goods') if s.get('goods') in GOODS else 'office'; S.append(['s',r2(l),r2(r),r2(b),r2(tp),o])
        elif ty=='entry': S.append(['n',r2(l),r2(r),r2(b),r2(tp),{k:v for k,v in dict(ar=int(bool(s.get('arched'))),r=r2(np.clip(s.get('recess') or .3,.1,1.6)),cw=.16,steps=int(np.clip(s.get('steps') or 0,0,12)) or None,c=hx(s.get('door'),'#4a3a2c'),k=s.get('kind') if s.get('kind') in('g','gp','w','p') else 'gp').items() if v is not None}])
        elif ty=='garage': S.append(['r',r2(l),r2(r),r2(b),r2(tp),dict(c=hx(s.get('color')),**({'k':'roll'} if s.get('kind')=='roll' else {}))])
        elif ty in('door','gate','louver'): S.append(['d',r2(l),r2(r),r2(b),r2(tp),dict(k='p',c=hx(s.get('color')))] if ty!='louver' else ['r',r2(l),r2(r),r2(max(b,float(s.get('b') or 0))),r2(tp),dict(c=hx(s.get('color')),k='roll')])
    hit=lambda l,r,b,t_,M:any(l<x[1]-.03 and r>x[0]+.03 and b<x[3]-.03 and t_>x[2]+.03 for x in M); SB=[(x[1],x[2],x[3],x[4]) for x in S]
    gd=a.get('ground'); gz=None
    if isinstance(gd,list) and len(gd)>2 and num(gd[0]) and 1.5<gd[0]<H-.4: gz=q['gz']=r2(gd[0]); q['gm']=[MAT.get(gd[1],1),tame(hx(gd[2]))]
    co=[]; X=[]
    for c in a.get('bays') or []:
        try: l,r,b,t_,d,ch,m,F,*o=c
        except Exception: continue
        if not num(l,r,b,t_,d,ch): continue
        l,r=max(l,.04),min(r,L-.04); t_=min(t_,H+.05); F=[[r2(u),r2(v)] for u,v in (x for x in F if isinstance(x,list) and len(x)==2 and num(*x)) if u>b+.1 and v<t_ and v-u>.5]
        if r-l<1. or t_-b<1.5 or not F or b<2.2 or any(l<x[1]-.03 and r>x[0]+.03 for x in co): continue
        bt=[x for x in SB if x[0]<r and x[1]>l]; b=max(b,min([b]+[x[3]+.1 for x in bt if x[3]>b-.0])) if 0 else max([b]+[x[3]+.08 for x in bt if x[3]<b+1.2]); F=[x for x in F if x[0]>b+.1]
        if not F: continue
        m=int(np.clip(m or 3,1,5)); ch=float(np.clip(ch,0,(r-l)*.34)); co.append([r2(l),r2(r),'b',dict(z0=r2(b),z1=r2(min(H+.05,t_+(f.get('_u',0) if t_>H0-.5 else 0))),d=r2(np.clip(d or .8,.3,1.3)),ch=r2(ch),n=m,F=F,**({'rt':1} if t_>H0-.5 else {}),**({'bm':[tame(hx(o[0])),9]} if o and hx(o[0],'') and hx(o[0])!=q['m'][1] else {}))])
    CB=[(c[0],c[1],c[3]['z0'],c[3]['z1']) for c in co]; W=[]
    for w_ in a.get('W') or []:
        if not(isinstance(w_,list) and len(w_)>3 and num(*w_[:4])): continue
        l,r,b,t_=w_[:4]; p=span(l,r,.08); t_=min(t_,H-.18)
        if not p or t_-b<.3 or b<.1: continue
        l,r=p
        if hit(l,r,b,t_,SB) or hit(l,r,b,t_,CB) or hit(l,r,b,t_,[(x[0]/100,x[1]/100,x[2]/100,x[3]/100) for x in W]): continue
        W.append([round(l*100),round(r*100),round(b*100),round(t_*100),int(np.clip(w_[4] if len(w_)>4 and num(w_[4]) else 1,1,14)),1 if len(w_)>5 and w_[5] else 0])
    up=a.get('up'); W0=max((w[3] for w in W),default=0)/100
    if isinstance(up,list) and len(up)>2 and num(*up[:3]) and 2.4<up[1]<6 and .6<up[2]<up[1] and W:
        rows=collections.defaultdict(list); [rows[round(w[2]/40)].append(w) for w in W if w[2]>250]; top_=rows[max(rows,key=lambda k:(len(rows[k])>=max(map(len,rows.values()))*.6,k))] if rows else []; z=up[0]
        while z<W0-.3: z+=up[1]
        while top_ and z+up[2]<H-.5 and len(W)<900:
            W+=[[w[0],w[1],round(z*100),round((z+up[2])*100),w[4],0] for w in top_ if not hit(w[0]/100,w[1]/100,z,z+up[2],CB)]; z+=up[1]
    elif W and not co and len({round(w[2]/60) for w in W if w[2]>250})>3:
        f_=[x for x in a.get('F') or [] if isinstance(x,list) and x and x[0] not in('cornice','fire_escape')]; hi=[w[2] for w in W if w[2]>250]; z0=min(hi)/100; pitch=(max(hi)/100-z0)/max(1,len({round(v/60) for v in hi})-1); gap=H0-W0
        if gap>max(2.6,pitch*.85) and gap<pitch*1.5: k_=min(1.08,(H0-1.9-z0)/(W0-z0)); W[:]=[w if w[2]<250 else [w[0],w[1],round((z0+(w[2]/100-z0)*k_)*100),round((z0+(w[2]/100-z0)*k_)*100)+w[3]-w[2],*w[4:]] for w in W]
    for x in a.get('F') or []:
        try:
            k=x[0]
            if k=='cornice':
                l,r=max(0,x[1]),min(L,x[2]); 
                if r-l<1 or not num(x[3]): continue
                top=x[3] if x[3]<H0-1.2 else H+.05; X.append(['crown',0 if l<.5 else r2(l),r2(L if r>L-.5 else r),r2(top),x[4] if x[4] in('cl','sm','cap') else 'sm',r2(np.clip(x[5] if num(x[5]) else .7,.3,1.4)),*([hx(x[6])] if len(x)>6 and hx(x[6],'') else [])])
            elif k=='band':
                z=x[3]; h=float(np.clip(x[4],.08,.7)); 
                if 1<z<H-.5 and min(L,x[2])-max(0,x[1])>.15 and not hit(x[1]+.1,x[2]-.1,z,z+h,CB): X.append(['run',r2(z),r2(max(0,x[1])),r2(min(L,x[2])),[[0,0],[.05,r2(h*.12)],[.07,r2(h*.5)],[.12,r2(h*.66)],[.14,r2(h*.95)],[0,r2(h)]],*([hx(x[5])] if len(x)>5 and hx(x[5],'') else [])])
            elif k=='fire_escape':
                F=[r2(v) for v in sorted(x[3]) if 2.6<v<H-1]; p=span(x[1],x[2])
                if F and p and p[1]-p[0]>1.2: X.append(['fe',r2(p[0]),r2(p[1]),F,hx(x[4],'#3a3a3a'),0,0])
            elif k=='awning':
                p=span(x[1],x[2],.03); b,t_=x[3],min(x[4],H-.1)
                if not p or t_-b<.25 or b<1.9: continue
                w=words(x[7]); c=hx(x[8],'#f0ece2'); X.append(['cl',r2(p[0]),r2(p[1]),r2(b),r2(t_),r2(np.clip(x[5],.5,1.5)),hx(x[6],'#4a4a4a'),art(w,p[1]-p[0],min(.5,(t_-b)*.5),c,x[9] if len(x)>9 else '') if w else [],0])
            elif k=='sign':
                p=span(x[1],x[2],.03); b,t_=x[3],min(x[4],H+.4); w=words(x[6])
                if not p or t_-b<.12 or b<.3 or not w: continue
                bg=hx(x[5],''); kind='box' if bg else 'let'; c=hx(x[7],'#f0ece2'); X.append(['sg',kind,r2(p[0]),r2(p[1]),r2(b),r2(t_),bg or q['m'][1],art(w,p[1]-p[0],t_-b,c,x[8] if len(x)>8 else ''),.1,.08])
            elif k in NEW: more(X,x,L,H,q,W,S,co,gu)
        except Exception as ex: BAD[repr(ex)[:60]]+=1
    if not any(x[0]=='crown' for x in X) and H>5: X.append(['crown',0,r2(L),r2(H+.05),'cap',1])
    if big: X=[x for x in X if x[0]!='crown']+[[*x[:2],r2(L),*x[3:]] if x[0]=='crown' else x for x in X if x[0]=='crown']
    q['W']=W; q['co']=co; q['g']=sorted(S,key=lambda x:x[1]); q['x']=X
    for k_ in ('tr','cut'):
        if k_ in f: q[k_]=f[k_]
    return q
def tame(c):   # daylight paint: no wall is darker than soot
    r=[int(c[k:k+2],16) for k in(1,3,5)]; m=max(r); return c if m>=46 else '#%02x%02x%02x'%tuple(int(v*46/max(m,1)) for v in r)
BAD=collections.Counter()
NEW=set('column pilaster lines quoins panel patch gable pent balcony canopy ornament lamp ac pipe flag mural blade'.split())
def more(X,x,L,H,q,W,S,co,gu):   # the parts that the second brief (raw/cards3) asks for
    k=x[0]; C=lambda i:[hx(x[i])] if len(x)>i and hx(x[i],'') else []; lim=lambda l,r:(r2(max(0,l)),r2(min(L,r))); O=[(w[0]/100,w[1]/100,w[2]/100,w[3]/100) for w in W]+[(s[1],s[2],s[3],s[4]) for s in S]+[(c[0],c[1],c[3]['z0'],c[3]['z1']) for c in co]
    def free(l,r,b,t):   # the widest strip of it that no opening crosses
        cut=sorted((o[0]-.06,o[1]+.06) for o in O if o[0]<r-.03 and o[1]>l+.03 and o[2]<t-.1 and o[3]>b+.1); u=l; best=(0,0)
        for a,e in [*cut,(r,r)]:
            if a-u>best[1]-best[0]: best=(u,min(a,r))
            u=max(u,e)
        return best
    if k=='column':
        u,b,t,d=x[1:5]; d=float(np.clip(d,.12,1.1)); b=max(b,gu(u)) if b<.6 else b; t=min(t,H)
        if 0<u<L and t-b>1.2 and not any(o[0]<u-d*.2 and o[1]>u+d*.2 and o[2]<t-.3 and o[3]>b+.3 for o in O): X.append(['col',r2(u),r2(b),r2(t),r2(d),*C(5)])
    elif k=='pilaster':
        l,r=lim(x[1],x[2]); b,t=x[3],min(x[4],H-.05); b=gu((l+r)/2)-.1 if b<.5 else b; l,r=free(l,r,b,t)
        if .14<r-l<2.5 and t-b>.8: X.append(['pil',r2(l),r2(r),r2(b),r2(t),*C(5)])
    elif k=='lines':
        l,r=lim(x[1],x[2]); b,t=max(0,x[3]),min(x[4],H-.1)
        if r-l>.4 and t-b>.4: X.append(['lines',l,r,r2(b),r2(t),r2(np.clip(x[5],.2,1.6)),'hv' if x[6]=='hv' else 'h'])
    elif k=='quoins':
        b,t=max(0,x[2]),min(x[3],H-.3)
        if t-b>1:
            for s in x[1]: X.append(['quo',0 if s=='l' else r2(L),1 if s=='l' else -1,r2(b),r2(t),*C(4)])
    elif k=='panel':
        l,r=lim(x[1],x[2]); b,t=x[3],min(x[4],H-.05)
        if r-l>.25 and t-b>.15 and not any(o[0]<r-.05 and o[1]>l+.05 and o[2]<t-.05 and o[3]>b+.05 for o in O): X.append(['pan',l,r,r2(b),r2(t),*C(5)])
    elif k=='patch':
        l,r=lim(x[1],x[2]); b,t=max(-.4,x[3] if x[3]>.3 else -.4),min(x[4],H)
        if r-l>.1 and t-b>.1 and hx(x[6],''): X.insert(0,['pat',l,r,r2(b),r2(t),tame(hx(x[6])),MAT.get(x[5],q['m'][0])])
    elif k=='gable':
        l,r=lim(x[1],x[2]); t=min(x[4],H+3.5); b=H-.02
        if r-l>1 and t-H>.35: X.append(['gab',l,r,r2(b),r2(t),x[5] if x[5] in('step','round') else 'point',*C(6)])
    elif k=='pent':
        l,r=lim(x[1],x[2])
        if r-l>.6 and min(x[4],H)-x[3]>.15 and x[3]>2: X.append(['pent',l,r,r2(x[3]),r2(min(x[4],H)),r2(np.clip(x[5],.2,1.6)),x[6] if x[6] in('shingle','metal') else 'tile',*C(7)])
    elif k=='balcony':
        l,r=lim(x[1],x[2])
        if r-l>.7 and 2.2<x[3]<H-1: X.append(['bal',l,r,r2(x[3]),r2(np.clip(x[4],.3,2)),x[5] if x[5] in('solid','glass') else 'bars',*C(6)])
    elif k=='canopy':
        l,r=lim(x[1],x[2])
        if r-l>.6 and x[3]>2.1: X.append(['can',l,r,r2(min(x[3],H-.3)),r2(np.clip(x[4],.06,.8)),r2(np.clip(x[5],.3,2.6)),*C(6)])
    elif k=='ornament':
        if 0<x[1]<L and x[2]<H+2: X.append(['orn',r2(x[1]),r2(x[2]),r2(np.clip(x[3],.15,1.8)),x[4] if x[4] in('shield','swag','keystone') else 'round',*C(5)])
    elif k=='lamp':
        if 0<x[1]<L and 1.5<x[2]<H: X.append(['lamp',r2(x[1]),r2(x[2]),*C(3)])
    elif k=='ac':
        if .3<x[1]<L-.3 and 1.8<x[2]<H: X.append(['ac',r2(x[1]),r2(x[2])])
    elif k=='pipe':
        b,t=max(0,x[2]),min(x[3],H)
        if .05<x[1]<L-.05 and t-b>.8 and not any(o[0]<x[1]<o[1] and o[2]<t-.1 and o[3]>b+.1 for o in O): X.append(['pipe',r2(x[1]),r2(b),r2(t),*C(4)])
    elif k=='flag':
        c=[hx(v) for v in x[3:6] if hx(v,'')]
        if 0<x[1]<L and 2.2<x[2]<H and c: X.append(['flag',r2(x[1]),r2(x[2]),*c])
    elif k=='mural':
        l,r=lim(x[1],x[2]); c=[hx(v) for v in x[5:9] if hx(v,'')]
        if r-l>.8 and x[4]-x[3]>.8 and len(c)>1: X.insert(0,['mural',l,r,r2(max(0,x[3])),r2(min(x[4],H)),*c])
    elif k=='blade':
        w=words(x[6]); b,t=x[2],min(x[3],H+2); d=float(np.clip(x[4],.3,2.4))
        if w and 0<x[1]<L and b>2 and t-b>.25:
            up=(t-b)/d>2.4 and len(w)>3; col_=hx(x[7],'#f0ece2'); f=FACE.get(x[8] if len(x)>8 else '',5); f={11:1,9:4,14:5}.get(f,0); T=w.split(' ')
            if up: n=len(w.replace(' ','')); T=list(w.replace(' ','')) if n*.9*d*.62<(t-b) else T
            h=min(.86/len(T)*1.0,.9*d/(t-b)*1.25/max(1,max(map(len,T))*.62)) if T else .3
            X.append(['blade',r2(x[1]),r2(b),r2(t),r2(d),hx(x[5],'#2a2c2e'),[[v,.5,r2((i+.5)/len(T)),r2(h),col_,f] for i,v in enumerate(T)]])
def mirror(f):
    L=math.dist(f['a'],f['e']); u=lambda v:r2(L-v); q=json.loads(json.dumps(f)); q['W']=[[round(L*100)-w[1],round(L*100)-w[0],*w[2:]] for w in q['W']]
    for c in q['co']: c[0],c[1]=u(c[1]),u(c[0])
    for g in q['g']:
        g[1],g[2]=u(g[2]),u(g[1])
        for k in('d','d2'):
            if isinstance(g[5].get(k),list): g[5][k][:2]=[u(g[5][k][1]),u(g[5][k][0])]
    for x in q['x']:
        if x[0] in('fe','aw'): x[1],x[2]=u(x[2]),u(x[1])
        elif x[0]=='crown' and (x[1]>.01 or x[2]<L-.01): x[1],x[2]=u(x[2]),u(x[1]); len(x)>8 and x.__setitem__(slice(7,9),[x[8],x[7]])
        elif x[0]=='run' and (x[2]>.01 or x[3]<L-.01): x[2],x[3]=u(x[3]),u(x[2])
    return q
OK={'fe','aw','crown','run'}
def vary(f,pool):   # still no photo: same kind of building, its own order of parts, and a paint that neighbors of that material wear
    rnd=random.Random(int(f['k'])*7919); q=json.loads(json.dumps(f)); q['x']=[x for x in q['x'] if x[0] not in('sg','cl','sign','blade','out','poly','arc','disc','box','let','gate')]
    if rnd.random()<.5 and 'pt' not in q and 'tr' not in q and all(x[0] in OK for x in q['x']): q=mirror(q)
    m=((f['a'][0]+f['e'][0])/2,(f['a'][1]+f['e'][1])/2); C=sorted((math.hypot(p[0]-m[0],p[1]-m[1]),p) for p in pool if p[2]==f['m'][0] and p[5]!=f['b']); C=[p for d,p in C[:14] if d<260]
    if C and 'pt' not in q:
        p=rnd.choice(C); q['m']=[p[2],p[3]]; q['t'],q['sc']=p[4]
        for c in q['co']: c[3].pop('bm',None)
        if 'gm' in q and p[6]: q['gm']=p[6]
    return q
HAND={'1305s','2136','2136L','2136R','2487','2469'}   # fronts modelled by hand
SG={'sg','cl','let','sign','blade','aw'}; at_=lambda x:(x[2],x[3],x[4],x[5]) if x[0]=='sg' else (x[1]-.3,x[1]+.3,x[2],x[3]) if x[0]=='blade' else (x[1],x[2],x[3],x[4])
def signs(f,q):   # signs already set in type from sharp photo pieces stay; the new reading adds those that were missed
    X=[x for x in q['x'] if x[0] not in SG]; old=[x for x in f['x'] if x[0] in SG]; new=[x for x in q['x'] if x[0] in SG]; L=math.dist(f['a'],f['e']); S=q['g']; keep=[]
    flat=lambda x:x[0] in('cl','aw') and not any(y[0]=='cl' and y[1]<x[2]-.1 and y[2]>x[1]+.1 and min(y[4],x[4])-max(y[3],x[3])>.3*(x[4]-x[3]) for y in new) and any(y[0]=='sg' and min(y[3],x[2])-max(y[2],x[1])>.5*(y[3]-y[2]) and y[4]<x[4]+.6 and y[5]>x[3]-.6 for y in new)
    n_=sum(map(flat,old)); BAD['awning that is a flat sign']+=n_; old=[x for x in old if not flat(x)]   # read once as an awning, now seen as letters on the wall
    for x in old:
        l,r,b,t=at_(x); lit=x[0]!='sg' or x[1] in('box','let')
        if not lit:   # lettering on glass needs the glass
            if not any(g[0] in 'sn' and g[1]<l+.1 and g[2]>r-.1 and g[3]<b+.1 and g[4]>t-.1 for g in S): continue
        keep.append(x)
    n0=len(keep)
    for x in new:
        l,r,b,t=at_(x)
        def stands(y,own):   # in the way: covers a good part of the new one; two new ones only when they truly overlap
            o=at_(y); g=-.06 if own else .6; w=min(o[1],r)-max(o[0],l)
            return w>.35*(r-l) and o[2]<t+g and o[3]>b-g and (x[0]!='blade' or y[0]=='blade')
        if not any(stands(y,i>=n0) for i,y in enumerate(keep)): keep.append(x)
    q['x']=X+keep; return q
def good(f,a,q):   # is the new reading at least as full as what stands there?
    n=len(q['W'])+3*len(q['co'])+len(q['g']); o=len(f['W'])+3*len(f['co'])+len(f['g']); c=a.get('conf') or 0
    return c>=.45 and (n>=o*.5 or c>=.75) and (n>0 or c>=.7)
if __name__=='__main__':
    A={}; N3={}
    for p in sorted(glob.glob(R+'cards3/ans/*.jsonl')):
        for l in open(p):
            try: a=json.loads(l); N3.setdefault(str(a['id']),{}).update(a)
            except Exception: BAD['line']+=1
    p=R+'cards2/ans.jsonl'
    for l in open(p) if os.path.exists(p) else []:
        try: a=json.loads(l); A[str(a['id'])]=a
        except Exception: BAD['line']+=1
    out=[]; c=collections.Counter(); own={}
    for f in map(raised,FR):
        a=N3.get(str(f['k']))
        if a and a.get('v')=='ok' and f['k'] not in HAND:
            try: q=build(f,a)
            except Exception as ex: BAD['build '+repr(ex)[:50]]+=1; q=None
            if q and f.get('est') and (a.get('conf') or 0)>=.3: out.append(q); c['read new']+=1; continue
            if q and not f.get('est') and good(f,a,q): out.append(signs(f,q)); c['read again']+=1; continue
            c['kept']+=1
        a=A.get(str(f['k'])) if f.get('est') else None
        if a and a.get('v')=='ok' and (a.get('conf') or 0)>=.3:
            q=build(f,a); empt=not q['W'] and not q['co'] and not q['g'] and G[int(f['k'])]['main'] and a.get('conf',0)<.6
            if not empt: out.append(q); c['read']+=1; continue
        out.append(f)
    pool=[((f['a'][0]+f['e'][0])/2,(f['a'][1]+f['e'][1])/2,f['m'][0],f['m'][1],(f['t'],f['sc']),f['b'],f.get('gm')) for f in out if not f.get('est') and len(f['W'])+3*len(f['co'])>2]
    wall={}; [wall.setdefault(f['b'],f) for f in sorted((f for f in out if not f.get('est')),key=lambda f:-math.dist(f['a'],f['e']))]
    for i,f in enumerate(out):
        if not f.get('est'): continue
        a=A.get(str(f['k'])); q=vary(f,pool); o=wall.get(f['b'])
        if o and o['m'][0]==q['m'][0]: q['m']=list(o['m']); q['t'],q['sc']=o['t'],o['sc']; c['same house']+=1
        elif a and a.get('wall') and hx(a['wall'][1],''): q['m']=[MAT.get(a['wall'][0],q['m'][0]),tame(hx(a['wall'][1]))]; c['color read']+=1
        else: c['varied']+=1
        out[i]=q
    [f.pop('_u',0) for f in out]
    from fr_tidy import tidy; tidy(out,HAND)
    b=json.dumps(out,separators=(',',':'),ensure_ascii=False).encode(); json.dump({'z':base64.b64encode(gzip.compress(b,9,mtime=0)).decode()},open(P,'w')); print(dict(c),BAD,os.path.getsize(P)//1000,'KB')
