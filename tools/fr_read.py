# fronts described by a picture model (raw/cards2/ans.jsonl) -> site/data/fronts.json in place of the looks borrowed from a neighbor; the rest gets a look of its own (vary)
# base copy: raw/ss/fronts_typed.json (written by sg_put.py); a second run starts from it again
import json,gzip,base64,math,os,sys,re,random,collections,shutil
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
def words(t): t=re.sub(r'\s+',' ',str(t or '')).strip(); return '' if CL.search(t) or len(t)>44 else t
def build(f,a):
    g=G[int(f['k'])]; L=g['l']; H=g['top']-g['g0']; A,E=np.array(g['a']),np.array(g['e']); t=(E-A)/L; n=np.array([t[1],-t[0]]); z0=g['g0']; gu=lambda u:(lambda p:float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0]))(A+t*float(np.clip(u,.2,L-.2))+n*1.2)-z0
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
        if tp>H-.15 or any(l<x[2]-.05 and r>x[1]+.05 for x in S): continue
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
        m=int(np.clip(m or 3,1,5)); ch=float(np.clip(ch,0,(r-l)*.34)); co.append([r2(l),r2(r),'b',dict(z0=r2(b),z1=r2(t_),d=r2(np.clip(d or .8,.3,1.3)),ch=r2(ch),n=m,F=F,**({'rt':1} if t_>H-.5 else {}),**({'bm':[tame(hx(o[0])),9]} if o and hx(o[0],'') and hx(o[0])!=q['m'][1] else {}))])
    CB=[(c[0],c[1],c[3]['z0'],c[3]['z1']) for c in co]; W=[]
    for w_ in a.get('W') or []:
        if not(isinstance(w_,list) and len(w_)>3 and num(*w_[:4])): continue
        l,r,b,t_=w_[:4]; p=span(l,r,.08); t_=min(t_,H-.18)
        if not p or t_-b<.3 or b<.1: continue
        l,r=p
        if hit(l,r,b,t_,SB) or hit(l,r,b,t_,CB) or hit(l,r,b,t_,[(x[0]/100,x[1]/100,x[2]/100,x[3]/100) for x in W]): continue
        W.append([round(l*100),round(r*100),round(b*100),round(t_*100),int(np.clip(w_[4] if len(w_)>4 and num(w_[4]) else 1,1,14)),1 if len(w_)>5 and w_[5] else 0])
    for x in a.get('F') or []:
        try:
            k=x[0]
            if k=='cornice':
                l,r=max(0,x[1]),min(L,x[2]); 
                if r-l<1 or not num(x[3]): continue
                top=x[3] if x[3]<H-1.2 else H+.05; X.append(['crown',0 if l<.5 else r2(l),r2(L if r>L-.5 else r),r2(top),x[4] if x[4] in('cl','sm','cap') else 'sm',r2(np.clip(x[5] if num(x[5]) else .7,.3,1.4)),*([hx(x[6])] if len(x)>6 and hx(x[6],'') else [])])
            elif k=='band':
                z=x[3]; h=float(np.clip(x[4],.08,.7)); 
                if 1<z<H-.5 and not hit(x[1]+.1,x[2]-.1,z,z+h,CB): X.append(['run',r2(z),r2(max(0,x[1])),r2(min(L,x[2])),[[0,0],[.05,r2(h*.12)],[.07,r2(h*.5)],[.12,r2(h*.66)],[.14,r2(h*.95)],[0,r2(h)]],*([hx(x[5])] if len(x)>5 and hx(x[5],'') else [])])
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
        except Exception as ex: BAD[repr(ex)[:60]]+=1
    if not any(x[0]=='crown' for x in X) and H>5: X.append(['crown',0,r2(L),r2(H+.05),'cap',1])
    if big: X=[x for x in X if x[0]!='crown']+[[*x[:2],r2(L),*x[3:]] if x[0]=='crown' else x for x in X if x[0]=='crown']
    q['W']=W; q['co']=co; q['g']=sorted(S,key=lambda x:x[1]); q['x']=X
    if 'tr' in f: q['tr']=f['tr']
    return q
def tame(c):   # daylight paint: no wall is darker than soot
    r=[int(c[k:k+2],16) for k in(1,3,5)]; m=max(r); return c if m>=46 else '#%02x%02x%02x'%tuple(int(v*46/max(m,1)) for v in r)
BAD=collections.Counter()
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
if __name__=='__main__':
    A={}
    p=R+'cards2/ans.jsonl'
    for l in open(p) if os.path.exists(p) else []:
        try: a=json.loads(l); A[str(a['id'])]=a
        except Exception: BAD['line']+=1
    out=[]; c=collections.Counter(); own={}
    for f in FR:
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
    b=json.dumps(out,separators=(',',':'),ensure_ascii=False).encode(); json.dump({'z':base64.b64encode(gzip.compress(b,9,mtime=0)).decode()},open(P,'w')); print(dict(c),BAD,os.path.getsize(P)//1000,'KB')
